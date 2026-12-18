from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest
from PIL import Image

from pdfusion.core import (
    PasswordRequiredError,
    PdfFusionError,
    SignatureError,
    VisualPlacement,
    normalize_signature_image,
    sign_pdf_certificate,
    sign_pdf_visual,
)
from pdfusion.core import signing as signing_module
from tests.conftest import make_transparent_signature_png


def test_normalize_signature_crops_and_keeps_alpha() -> None:
    raw = make_transparent_signature_png()
    normalized = normalize_signature_image(raw)
    with Image.open(__import__("io").BytesIO(normalized)) as image:
        assert image.mode == "RGBA"
        assert image.width < 410
        assert image.height < 170
        assert image.getpixel((2, 2))[3] > 0


def test_normalize_signature_with_white_background() -> None:
    import io

    image = Image.new("RGB", (300, 120), "white")
    for x in range(40, 260):
        for y in range(50, 70):
            image.putpixel((x, y), (10, 10, 10))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=90)
    normalized = normalize_signature_image(buffer.getvalue(), remove_white=True)
    with Image.open(io.BytesIO(normalized)) as result:
        assert result.mode == "RGBA"
        assert result.getpixel((0, 0))[3] < 20
        assert result.width < 300
        assert result.height < 120


def test_normalize_signature_rejects_empty() -> None:
    import io

    buffer = io.BytesIO()
    Image.new("RGBA", (100, 50), (0, 0, 0, 0)).save(buffer, format="PNG")
    with pytest.raises(SignatureError):
        normalize_signature_image(buffer.getvalue())
    with pytest.raises(SignatureError):
        normalize_signature_image(b"no es imagen")


def _find_color_bounds(pixmap: pymupdf.Pixmap, predicate) -> tuple[int, int, int, int]:
    xs: list[int] = []
    ys: list[int] = []
    for y in range(pixmap.height):
        for x in range(pixmap.width):
            if predicate(pixmap.pixel(x, y)):
                xs.append(x)
                ys.append(y)
    assert xs, "No se encontró el color esperado en la página"
    return min(xs), min(ys), max(xs), max(ys)


def _is_red(pixel) -> bool:
    r, g, b = pixel[:3]
    return r > 180 and g < 90 and b < 100


def _is_green(pixel) -> bool:
    r, g, b = pixel[:3]
    return g > 130 and r < 100 and b < 120


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_visual_signature_placement_and_rotation(
    tmp_path: Path, rotation: int
) -> None:
    source = tmp_path / "base.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=400, height=600)
    page.insert_text((20, 40), "Documento base")
    page.set_rotation(rotation)
    doc.save(source)
    doc.close()

    output = tmp_path / f"firmado-{rotation}.pdf"
    result = sign_pdf_visual(
        source,
        output,
        make_transparent_signature_png(),
        pages=[0],
        placement=VisualPlacement(x=0.1, y=0.1, width=0.3),
    )
    assert result.pages_processed == 1
    assert output.exists()

    with pymupdf.open(output) as signed_doc:
        signed_page = signed_doc[0]
        page_width, page_height = signed_page.rect.width, signed_page.rect.height
        pix = signed_page.get_pixmap(matrix=pymupdf.Matrix(1, 1), alpha=False)
        red_box = _find_color_bounds(pix, _is_red)
        green_box = _find_color_bounds(pix, _is_green)
        expected_left = round(page_width * 0.1)
        expected_top = round(page_height * 0.1)
        expected_width = round(page_width * 0.3)
        assert red_box[0] == pytest.approx(expected_left, abs=3)
        assert red_box[1] == pytest.approx(expected_top, abs=3)
        assert red_box[2] - red_box[0] == pytest.approx(expected_width, abs=4)
        # La marca verde debe quedar arriba a la izquierda, no girada.
        assert green_box[0] < (red_box[0] + red_box[2]) / 2
        assert green_box[1] < (red_box[1] + red_box[3]) / 2


def test_visual_signature_on_specific_pages(sample_pdf: Path, tmp_path: Path) -> None:
    output = tmp_path / "firmado.pdf"
    result = sign_pdf_visual(
        sample_pdf,
        output,
        make_transparent_signature_png(),
        pages=[0, 2],
    )
    assert result.pages_processed == 2
    with pymupdf.open(output) as document:
        counts = [
            1 if document[i].get_images(full=True) else 0 for i in range(document.page_count)
        ]
        assert counts == [1, 0, 1]


def test_visual_signature_defaults_to_last_page(sample_pdf: Path, tmp_path: Path) -> None:
    output = tmp_path / "firmado.pdf"
    result = sign_pdf_visual(sample_pdf, output, make_transparent_signature_png())
    assert result.pages_processed == 1
    with pymupdf.open(output) as document:
        assert not document[0].get_images(full=True)
        assert document[2].get_images(full=True)


def test_visual_signature_validation(sample_pdf: Path, tmp_path: Path) -> None:
    with pytest.raises(PdfFusionError):
        sign_pdf_visual(
            sample_pdf, tmp_path / "salida.pdf", make_transparent_signature_png(), pages=[9]
        )
    with pytest.raises(PdfFusionError):
        sign_pdf_visual(
            sample_pdf, tmp_path / "salida.pdf", make_transparent_signature_png(), pages=[]
        )
    with pytest.raises(PdfFusionError):
        sign_pdf_visual(sample_pdf, sample_pdf, make_transparent_signature_png())


def test_visual_signature_rejects_encrypted_pdf(tmp_path: Path) -> None:
    import io

    from reportlab.pdfgen import canvas
    from pypdf import PdfWriter

    plain = tmp_path / "base.pdf"
    pdf = canvas.Canvas(str(plain))
    pdf.drawString(72, 720, "Protegido")
    pdf.save()
    protected = tmp_path / "protegido.pdf"
    writer = PdfWriter(clone_from=str(plain))
    writer.encrypt(user_password="secreto", owner_password="admin", algorithm="AES-256")
    with open(protected, "wb") as handle:
        writer.write(handle)
    with pytest.raises(PasswordRequiredError):
        sign_pdf_visual(protected, tmp_path / "salida.pdf", make_transparent_signature_png())


def test_certificate_signature_visible(
    sample_pdf: Path, certificate_material: dict[str, object], tmp_path: Path
) -> None:
    output = tmp_path / "certificado.pdf"
    result = sign_pdf_certificate(
        sample_pdf,
        output,
        certificate_material["pfx"],
        certificate_material["password"],
        signer_name="Ana Perez",
        reason="Revision documental",
        visible=True,
    )
    assert output.exists()
    assert result.details["visible"] is True
    with pymupdf.open(output) as document:
        assert document.page_count == 3
        assert document.get_sigflags() == 3

    from pyhanko.pdf_utils.reader import PdfFileReader

    with open(output, "rb") as handle:
        reader = PdfFileReader(handle)
        signatures = reader.embedded_signatures
        assert len(signatures) == 1
        assert signatures[0].field_name == "FirmaDigital"
        assert signatures[0].sig_object["/Reason"] == "Revision documental"


def test_certificate_signature_invisible(
    sample_pdf: Path, certificate_material: dict[str, object], tmp_path: Path
) -> None:
    output = tmp_path / "certificado-invisible.pdf"
    result = sign_pdf_certificate(
        sample_pdf,
        output,
        certificate_material["pfx"],
        certificate_material["password"],
        visible=False,
        page_index=0,
    )
    assert output.exists()
    assert result.details["visible"] is False
    with pymupdf.open(output) as document:
        images_before = len(document[0].get_images(full=True))
        assert images_before == 0
    from pyhanko.pdf_utils.reader import PdfFileReader

    with open(output, "rb") as handle:
        signatures = PdfFileReader(handle).embedded_signatures
        assert len(signatures) == 1


def test_certificate_signature_twice_uses_unique_fields(
    sample_pdf: Path, certificate_material: dict[str, object], tmp_path: Path
) -> None:
    first = tmp_path / "primera.pdf"
    second = tmp_path / "segunda.pdf"
    sign_pdf_certificate(
        sample_pdf,
        first,
        certificate_material["pfx"],
        certificate_material["password"],
        visible=True,
    )
    sign_pdf_certificate(
        first,
        second,
        certificate_material["pfx"],
        certificate_material["password"],
        visible=True,
    )
    from pyhanko.pdf_utils.reader import PdfFileReader

    with open(second, "rb") as handle:
        reader = PdfFileReader(handle)
        assert len(reader.embedded_signatures) == 2
    with pymupdf.open(second) as document:
        assert document.page_count == 3


def test_certificate_signature_wrong_password(
    sample_pdf: Path, certificate_material: dict[str, object], tmp_path: Path
) -> None:
    output = tmp_path / "no.pdf"
    with pytest.raises(SignatureError):
        sign_pdf_certificate(
            sample_pdf,
            output,
            certificate_material["pfx"],
            "incorrecta",
        )
    assert not output.exists()


def test_certificate_signature_rejects_encrypted_pdf(
    sample_pdf: Path, certificate_material: dict[str, object], tmp_path: Path
) -> None:
    from pypdf import PdfWriter

    protected = tmp_path / "protegido.pdf"
    writer = PdfWriter(clone_from=str(sample_pdf))
    writer.encrypt(user_password="secreto", owner_password="admin", algorithm="AES-256")
    with open(protected, "wb") as handle:
        writer.write(handle)
    with pytest.raises(PasswordRequiredError):
        sign_pdf_certificate(
            protected,
            tmp_path / "salida.pdf",
            certificate_material["pfx"],
            certificate_material["password"],
        )
