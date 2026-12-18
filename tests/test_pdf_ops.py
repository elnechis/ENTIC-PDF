from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest
from pypdf import PdfReader, PdfWriter

from pdfusion.core import (
    IncorrectPasswordError,
    InvalidPdfError,
    OutputPathError,
    PageRangeError,
    PasswordRequiredError,
    get_pdf_info,
    merge_pdfs,
    parse_page_ranges,
    remove_password,
    render_page_png,
    split_pdf,
)


def page_count(path: Path) -> int:
    with pymupdf.open(path) as document:
        return document.page_count


def extract_text(path: Path) -> list[str]:
    with pymupdf.open(path) as document:
        return [page.get_text() for page in document]


def test_get_pdf_info(sample_pdf: Path) -> None:
    info = get_pdf_info(sample_pdf)
    assert info.pages == 3
    assert info.encrypted is False
    assert info.locked is False
    assert info.file_size > 0
    assert info.title


def test_get_pdf_info_rejects_invalid_file(tmp_path: Path) -> None:
    broken = tmp_path / "roto.pdf"
    broken.write_text("esto no es un pdf", encoding="utf-8")
    with pytest.raises(InvalidPdfError):
        get_pdf_info(broken)


def test_render_page_png(sample_pdf: Path) -> None:
    data = render_page_png(sample_pdf, 1, target_width=500)
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    import io

    from PIL import Image

    with Image.open(io.BytesIO(data)) as image:
        assert image.width == 500
        assert image.height > 500
    with pytest.raises(PageRangeError):
        render_page_png(sample_pdf, 99)


def test_merge_pdfs(sample_pdf: Path, second_pdf: Path, tmp_path: Path) -> None:
    output = tmp_path / "unido.pdf"
    result = merge_pdfs([sample_pdf, second_pdf], output)
    assert result.output == output
    assert result.pages_processed == 5
    assert output.exists()
    assert page_count(output) == 5
    text = "\n".join(extract_text(output))
    assert "Muestra" in text and "Anexo" in text
    assert text.index("Muestra - pagina 1") < text.index("Anexo - pagina 1")


def test_merge_requires_distinct_output(sample_pdf: Path) -> None:
    with pytest.raises(OutputPathError):
        merge_pdfs([sample_pdf], sample_pdf)


def test_merge_can_output_without_extension(
    sample_pdf: Path, second_pdf: Path, tmp_path: Path
) -> None:
    result = merge_pdfs([sample_pdf, second_pdf], tmp_path / "resultado")
    assert result.output.name == "resultado.pdf"


def test_merge_rejects_encrypted_input(
    sample_pdf: Path, tmp_path: Path
) -> None:
    protected = tmp_path / "protegido.pdf"
    writer = PdfWriter(clone_from=str(sample_pdf))
    writer.encrypt(user_password="secreto", owner_password="admin", algorithm="AES-256")
    with open(protected, "wb") as handle:
        writer.write(handle)
    with pytest.raises(PasswordRequiredError):
        merge_pdfs([protected, sample_pdf], tmp_path / "salida.pdf")


def test_parse_page_ranges() -> None:
    groups = parse_page_ranges("1-3, 5, 8-6", 10)
    assert [group.label for group in groups] == ["1-3", "5", "8-6"]
    assert groups[0].pages == (0, 1, 2)
    assert groups[1].pages == (4,)
    assert groups[2].pages == (7, 6, 5)
    assert parse_page_ranges("todas", 4)[0].pages == (0, 1, 2, 3)
    with pytest.raises(PageRangeError):
        parse_page_ranges("0-2", 5)
    with pytest.raises(PageRangeError):
        parse_page_ranges("1-99", 5)
    with pytest.raises(PageRangeError):
        parse_page_ranges("", 5)
    with pytest.raises(PageRangeError):
        parse_page_ranges("1-2,", 5)


def test_split_selection(sample_pdf: Path, tmp_path: Path) -> None:
    folder = tmp_path / "salida"
    result = split_pdf(
        sample_pdf, folder, "Muestra", mode="selection", ranges="3, 1"
    )
    assert len(result.outputs) == 1
    assert result.outputs[0].name == "Muestra_seleccion.pdf"
    assert result.pages_processed == 2
    text = extract_text(result.outputs[0])
    assert "pagina 3" in text[0] and "pagina 1" in text[1]


def test_split_each_page(sample_pdf: Path, tmp_path: Path) -> None:
    folder = tmp_path / "por-pagina"
    result = split_pdf(sample_pdf, folder, "Muestra", mode="each_page")
    assert len(result.outputs) == 3
    assert [path.name for path in result.outputs] == [
        "Muestra_pagina_001.pdf",
        "Muestra_pagina_002.pdf",
        "Muestra_pagina_003.pdf",
    ]
    assert all(page_count(path) == 1 for path in result.outputs)
    assert result.pages_processed == 3


def test_split_by_ranges_uses_unique_names(sample_pdf: Path, tmp_path: Path) -> None:
    folder = tmp_path / "rangos"
    first = split_pdf(sample_pdf, folder, "Muestra", mode="ranges", ranges="1-2, 3")
    second = split_pdf(sample_pdf, folder, "Muestra", mode="ranges", ranges="1-2, 3")
    assert [path.name for path in first.outputs] == [
        "Muestra_paginas_1-2.pdf",
        "Muestra_paginas_3.pdf",
    ]
    assert [path.name for path in second.outputs] == [
        "Muestra_paginas_1-2 (2).pdf",
        "Muestra_paginas_3 (2).pdf",
    ]
    assert page_count(first.outputs[0]) == 2


def test_split_invalid_range_leaves_no_files(sample_pdf: Path, tmp_path: Path) -> None:
    folder = tmp_path / "invalidos"
    with pytest.raises(PageRangeError):
        split_pdf(sample_pdf, folder, "Muestra", mode="ranges", ranges="1-99")
    assert not list(folder.glob("*.pdf"))


def _encrypted_copy(source: Path, destination: Path, user: str = "secreto", owner: str = "admin") -> None:
    writer = PdfWriter(clone_from=str(source))
    writer.encrypt(user_password=user, owner_password=owner, algorithm="AES-256")
    with open(destination, "wb") as handle:
        writer.write(handle)


def test_remove_password_with_user_password(
    sample_pdf: Path, tmp_path: Path
) -> None:
    protected = tmp_path / "con-clave.pdf"
    _encrypted_copy(sample_pdf, protected)
    info = get_pdf_info(protected)
    assert info.encrypted and info.locked
    output = tmp_path / "sin-clave.pdf"
    result = remove_password(protected, "secreto", output)
    assert result.pages_processed == 3
    assert output.exists()
    reader = PdfReader(str(output))
    assert not reader.is_encrypted
    assert len(reader.pages) == 3
    assert "Muestra" in extract_text(output)[0]


def test_remove_password_rejects_wrong_password(
    sample_pdf: Path, tmp_path: Path
) -> None:
    protected = tmp_path / "con-clave.pdf"
    _encrypted_copy(sample_pdf, protected)
    output = tmp_path / "no-debe-existir.pdf"
    with pytest.raises(IncorrectPasswordError):
        remove_password(protected, "incorrecta", output)
    assert not output.exists()


def test_remove_password_with_owner_password(
    sample_pdf: Path, tmp_path: Path
) -> None:
    protected = tmp_path / "con-clave.pdf"
    _encrypted_copy(sample_pdf, protected)
    output = tmp_path / "sin-clave.pdf"
    remove_password(protected, "admin", output)
    assert not PdfReader(str(output)).is_encrypted


def test_remove_password_accepts_blank_password_when_allowed(
    sample_pdf: Path, tmp_path: Path
) -> None:
    protected = tmp_path / "solo-permisos.pdf"
    writer = PdfWriter(clone_from=str(sample_pdf))
    writer.encrypt(user_password="", owner_password="admin", algorithm="AES-128")
    with open(protected, "wb") as handle:
        writer.write(handle)
    output = tmp_path / "abierto.pdf"
    remove_password(protected, "", output)
    assert not PdfReader(str(output)).is_encrypted


def test_remove_password_on_unencrypted_pdf(
    sample_pdf: Path, tmp_path: Path
) -> None:
    output = tmp_path / "copia.pdf"
    result = remove_password(sample_pdf, "", output)
    assert result.details["was_encrypted"] is False
    assert page_count(output) == page_count(sample_pdf)
    assert extract_text(output) == extract_text(sample_pdf)
    from pdfusion.core import get_pdf_provenance

    mark = get_pdf_provenance(output)
    assert mark is not None and mark.operation == "unlock"
    assert get_pdf_provenance(sample_pdf) is None


def test_remove_password_rejects_same_output(
    sample_pdf: Path, tmp_path: Path
) -> None:
    protected = tmp_path / "con-clave.pdf"
    _encrypted_copy(sample_pdf, protected)
    with pytest.raises(OutputPathError):
        remove_password(protected, "secreto", protected)
