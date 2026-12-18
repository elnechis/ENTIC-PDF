from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest

from pdfusion import __version__
from pdfusion.core import (
    compress_pdf,
    get_pdf_provenance,
    merge_pdfs,
    remove_password,
    sign_pdf_certificate,
    sign_pdf_visual,
    split_pdf,
)
from tests.conftest import make_transparent_signature_png


def _info_has_mark(path: Path) -> bool:
    with pymupdf.open(path) as doc:
        kind, value = doc.xref_get_key(-1, "Info")
        if kind != "xref":
            return False
        info_xref = int(value.split()[0])
        key_kind, key_value = doc.xref_get_key(info_xref, "ENTICPDF")
        return key_kind == "string" and key_value.startswith("ENTIC-PDF/")


def test_plain_pdf_has_no_provenance(sample_pdf: Path) -> None:
    assert get_pdf_provenance(sample_pdf) is None
    assert not _info_has_mark(sample_pdf)


def test_merge_embeds_invisible_provenance_without_touching_content(
    sample_pdf: Path, second_pdf: Path, tmp_path: Path
) -> None:
    output = tmp_path / "unido.pdf"
    merge_pdfs([sample_pdf, second_pdf], output)

    mark = get_pdf_provenance(output)
    assert mark is not None
    assert mark.app == "ENTIC-PDF"
    assert mark.version == __version__
    assert mark.operation == "merge"
    assert mark.mark_id
    assert mark.edited_at.endswith("Z")
    assert _info_has_mark(output)
    with pymupdf.open(output) as doc:
        assert "Muestra - pagina 1" in doc[0].get_text()
        assert doc.metadata["producer"] == f"ENTIC-PDF {__version__}"
        assert "ENTIC-PDF:editado" in doc.metadata["keywords"]
        # La marca es metadatos: no añade texto ni dibujos visibles.
        assert len(doc[0].get_images(full=True)) == 0


def test_merge_generates_unique_marks(sample_pdf: Path, second_pdf: Path, tmp_path: Path) -> None:
    first = tmp_path / "primero.pdf"
    second = tmp_path / "segundo.pdf"
    merge_pdfs([sample_pdf, second_pdf], first)
    merge_pdfs([sample_pdf, second_pdf], second)
    first_mark = get_pdf_provenance(first)
    second_mark = get_pdf_provenance(second)
    assert first_mark is not None and second_mark is not None
    assert first_mark.mark_id != second_mark.mark_id


def test_split_marks_each_output(sample_pdf: Path, tmp_path: Path) -> None:
    result = split_pdf(sample_pdf, tmp_path / "salida", "Muestra", mode="each_page")
    marks = [get_pdf_provenance(path) for path in result.outputs]
    assert all(mark is not None and mark.operation == "split" for mark in marks)
    assert len({mark.mark_id for mark in marks if mark is not None}) == len(marks)


def test_compression_marks_output_and_keeps_size_guarantee(
    sample_pdf: Path, tmp_path: Path
) -> None:
    output = tmp_path / "comprimido.pdf"
    result = compress_pdf(sample_pdf, output, "light")
    assert result.output_size <= result.input_size
    mark = get_pdf_provenance(output)
    assert mark is not None and mark.operation == "compress"
    assert _info_has_mark(output)


def test_unlock_marks_output(sample_pdf: Path, tmp_path: Path) -> None:
    from pypdf import PdfReader, PdfWriter

    protected = tmp_path / "protegido.pdf"
    writer = PdfWriter(clone_from=str(sample_pdf))
    writer.encrypt(user_password="secreto", owner_password="admin", algorithm="AES-256")
    with open(protected, "wb") as handle:
        writer.write(handle)
    output = tmp_path / "abierto.pdf"
    remove_password(protected, "secreto", output)
    assert not PdfReader(str(output)).is_encrypted
    mark = get_pdf_provenance(output)
    assert mark is not None and mark.operation == "unlock"


def test_visual_signature_marks_output(sample_pdf: Path, tmp_path: Path) -> None:
    output = tmp_path / "firmado.pdf"
    sign_pdf_visual(sample_pdf, output, make_transparent_signature_png())
    mark = get_pdf_provenance(output)
    assert mark is not None and mark.operation == "sign_visual"


def test_certificate_signature_marks_output_and_preserves_previous_signature(
    sample_pdf: Path, certificate_material: dict[str, object], tmp_path: Path
) -> None:
    first = tmp_path / "primera.pdf"
    second = tmp_path / "segunda.pdf"
    sign_pdf_certificate(
        sample_pdf,
        first,
        certificate_material["pfx"],
        certificate_material["password"],
    )
    first_mark = get_pdf_provenance(first)
    assert first_mark is not None and first_mark.operation == "sign_certificate"

    sign_pdf_certificate(
        first,
        second,
        certificate_material["pfx"],
        certificate_material["password"],
    )
    second_mark = get_pdf_provenance(second)
    assert second_mark is not None and second_mark.operation == "sign_certificate"
    assert second_mark.mark_id != first_mark.mark_id

    from pyhanko.pdf_utils.reader import PdfFileReader

    with open(second, "rb") as handle:
        reader = PdfFileReader(handle)
        assert len(reader.embedded_signatures) == 2


@pytest.mark.parametrize(
    ("operation", "expected"),
    [
        ("merge", "merge"),
        ("sign visual!", "sign_visual_"),
    ],
)
def test_operation_names_are_sanitized(operation: str, expected: str) -> None:
    from pdfusion.core.provenance import new_provenance

    mark = new_provenance(operation)
    assert mark.operation == expected
    assert mark.token.startswith(f"ENTIC-PDF/{__version__}/{expected}/")
