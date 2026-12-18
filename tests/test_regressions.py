from __future__ import annotations

from pathlib import Path

import pytest
from pypdf import PdfReader, PdfWriter

from pdfusion.core import (
    OutputPathError,
    get_pdf_info,
    has_pdf_signatures,
    remove_password,
    sign_pdf_certificate,
)
from pdfusion.core.utils import clean_file_stem, validate_output_pdf


def _owner_only_encrypted(source: Path, destination: Path) -> Path:
    writer = PdfWriter(clone_from=str(source))
    writer.encrypt(user_password="", owner_password="admin", algorithm="AES-256")
    with open(destination, "wb") as handle:
        writer.write(handle)
    return destination


def test_get_pdf_info_detects_owner_only_encryption(
    sample_pdf: Path, tmp_path: Path
) -> None:
    protected = _owner_only_encrypted(sample_pdf, tmp_path / "solo-permisos.pdf")
    info = get_pdf_info(protected)
    assert info.encrypted is True
    assert info.locked is False
    assert info.pages == 3

    output = tmp_path / "abierto.pdf"
    result = remove_password(protected, "", output)
    assert result.details["was_encrypted"] is True
    assert not PdfReader(str(output)).is_encrypted


def test_clean_file_stem_handles_windows_reserved_and_long_names() -> None:
    assert clean_file_stem("CON") == "CON_"
    assert clean_file_stem("nul.pdf") == "nul_"
    assert clean_file_stem("  mi:archivo?.PDF  ") == "mi_archivo_"
    long_name = clean_file_stem("a" * 300)
    assert len(long_name) <= 120
    assert clean_file_stem(" . . ") == "documento"


def test_output_path_cannot_be_an_existing_directory(tmp_path: Path) -> None:
    folder = tmp_path / "carpeta.pdf"
    folder.mkdir()
    with pytest.raises(OutputPathError):
        validate_output_pdf(folder)


def test_has_pdf_signatures_detects_pades(
    sample_pdf: Path, certificate_material: dict[str, object], tmp_path: Path
) -> None:
    assert has_pdf_signatures(sample_pdf) is False
    signed = tmp_path / "firmado.pdf"
    sign_pdf_certificate(
        sample_pdf,
        signed,
        certificate_material["pfx"],
        certificate_material["password"],
    )
    assert has_pdf_signatures(signed) is True
