"""Firmas visuales (dibujadas o importadas) y firma digital con certificado."""

from __future__ import annotations

import io
import os
import shutil
import tempfile
import warnings
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Sequence

import pymupdf
from PIL import Image, ImageChops, ImageOps

from .errors import (
    InvalidPdfError,
    OutputPathError,
    PageRangeError,
    PasswordRequiredError,
    PdfFusionError,
    SignatureError,
)
from .pdf_ops import OperationResult, _open_pymupdf
from .provenance import mark_pdf_document, mark_pdf_file
from .utils import atomic_output, validate_input_pdf, validate_output_pdf


@dataclass(frozen=True)
class VisualPlacement:
    """Posición relativa (0-1) de la firma dentro de la página visible."""

    x: float = 0.62
    y: float = 0.72
    width: float = 0.28


def _prepare_image(image: Image.Image, *, max_width: int = 1400) -> Image.Image:
    if image.width > max_width:
        ratio = max_width / float(image.width)
        image = image.resize(
            (max_width, max(1, round(image.height * ratio))),
            Image.Resampling.LANCZOS,
        )
    return image


def _remove_light_background(image: Image.Image) -> Image.Image:
    """Convierte el fondo claro en transparencia con un borde suave."""

    rgba = image.convert("RGBA")
    rgb = rgba.convert("RGB")
    gray = ImageOps.grayscale(rgb)
    # 210 y menos queda opaco; 246 y más desaparece; entre ambos, degradado.
    lut = [
        0 if value >= 246 else 255 if value <= 210 else int(255 * (246 - value) / 36)
        for value in range(256)
    ]
    factor = gray.point(lut)
    alpha = ImageChops.multiply(rgba.getchannel("A"), factor)
    rgba.putalpha(alpha)
    return rgba


def normalize_signature_image(data: bytes, *, remove_white: bool = False) -> bytes:
    """Valida, endereza, recorta y normaliza la imagen de una firma a PNG RGBA."""

    if not data:
        raise SignatureError("No hay ninguna firma para aplicar.")
    try:
        with Image.open(io.BytesIO(data)) as opened:
            width, height = opened.size
            if width <= 0 or height <= 0 or width * height > 50_000_000:
                raise SignatureError(
                    "La imagen de la firma es demasiado grande. Usa una de menor resolución."
                )
            opened.load()
            image = ImageOps.exif_transpose(opened)
            image.load()
    except SignatureError:
        raise
    except Exception as exc:
        raise SignatureError(
            "No se pudo leer la imagen de la firma. Usa PNG, JPG o WebP."
        ) from exc

    rgba = image.convert("RGBA")
    rgba = _prepare_image(rgba)
    if remove_white:
        rgba = _remove_light_background(rgba)

    alpha = rgba.getchannel("A")
    mask = alpha.point(lambda value: 255 if value > 16 else 0)
    box = mask.getbbox()
    if box is None:
        raise SignatureError(
            "La firma está vacía o es demasiado clara. Prueba con otro color o imagen."
        )
    left, top, right, bottom = box
    padding = max(4, int(max(rgba.size) * 0.015))
    crop = (
        max(0, left - padding),
        max(0, top - padding),
        min(rgba.width, right + padding),
        min(rgba.height, bottom + padding),
    )
    cropped = rgba.crop(crop)
    output = io.BytesIO()
    cropped.save(output, format="PNG", optimize=True)
    return output.getvalue()


def _image_size(png_bytes: bytes) -> tuple[int, int]:
    try:
        with Image.open(io.BytesIO(png_bytes)) as image:
            return image.size
    except Exception as exc:  # pragma: no cover - ya se validó antes
        raise SignatureError("La imagen de la firma no es válida.") from exc


def _to_unrotated_rect(
    rect: "pymupdf.Rect", page_width: float, page_height: float, rotation: int
) -> "pymupdf.Rect":
    """Convierte un rectángulo visible (rotado) al espacio de contenido."""

    rot = rotation % 360
    x1, y1, x2, y2 = rect.x0, rect.y0, rect.x1, rect.y1
    if rot == 0:
        return pymupdf.Rect(x1, y1, x2, y2)
    if rot == 90:
        # visible = (uh - uy, ux); por tanto, visible mide uh x uw.
        unrotated_height = page_width
        return pymupdf.Rect(y1, unrotated_height - x2, y2, unrotated_height - x1)
    if rot == 180:
        return pymupdf.Rect(page_width - x2, page_height - y2, page_width - x1, page_height - y1)
    # rot == 270: visible = (uy, uw - ux)
    unrotated_width = page_height
    return pymupdf.Rect(unrotated_width - y2, x1, unrotated_width - y1, x2)


def sign_pdf_visual(
    input_path: str | os.PathLike[str],
    output_path: str | os.PathLike[str],
    signature_png: bytes,
    *,
    pages: Sequence[int] | None = None,
    placement: VisualPlacement | None = None,
) -> OperationResult:
    """Estampa una firma visual en una o varias páginas.

    ``pages`` usa índices 0-based. Si se omite, se firma la última página.
    La firma conserva su proporción y se coloca según coordenadas relativas
    al área visible de cada página, incluso si está rotada.
    """

    source = validate_input_pdf(input_path)
    output = validate_output_pdf(output_path, input_paths=(source,))
    normalized = normalize_signature_image(signature_png, remove_white=False)
    image_width, image_height = _image_size(normalized)
    position = placement or VisualPlacement()

    doc = _open_pymupdf(source)
    try:
        if doc.needs_pass:
            raise PasswordRequiredError(
                f"«{source.name}» está protegido con contraseña. "
                "Quítale la contraseña antes de firmarlo."
            )
        if doc.page_count == 0:
            raise InvalidPdfError("El PDF no contiene páginas.")
        selected_pages = list(pages) if pages is not None else [doc.page_count - 1]
        if not selected_pages:
            raise PageRangeError("Selecciona al menos una página para firmar.")
        cleaned_pages: list[int] = []
        for value in selected_pages:
            index = int(value)
            if index < 0 or index >= doc.page_count:
                raise PageRangeError(
                    f"El PDF tiene {doc.page_count} páginas; la página {index + 1} no existe."
                )
            if index not in cleaned_pages:
                cleaned_pages.append(index)

        width_ratio = min(max(float(position.width), 0.05), 0.95)
        x_ratio = min(max(float(position.x), 0.0), 1.0)
        y_ratio = min(max(float(position.y), 0.0), 1.0)
        aspect = image_height / float(image_width)

        for index in cleaned_pages:
            page = doc.load_page(index)
            page_rect = page.rect
            page_width, page_height = page_rect.width, page_rect.height
            width = page_width * width_ratio
            height = width * aspect
            # Una firma desproporcionadamente alta nunca debe salirse de la página.
            if height > page_height * 0.9:
                height = page_height * 0.9
                width = height / max(aspect, 0.001)
            x = min(max(x_ratio * page_width, 0.0), max(page_width - width, 0.0))
            y = min(max(y_ratio * page_height, 0.0), max(page_height - height, 0.0))
            visible_rect = pymupdf.Rect(x, y, x + width, y + height)
            content_rect = _to_unrotated_rect(
                visible_rect, page_width, page_height, page.rotation
            )
            page.insert_image(
                content_rect,
                stream=normalized,
                keep_proportion=True,
                overlay=True,
                rotate=page.rotation % 360,
            )

        mark_pdf_document(doc, "sign_visual")
        with atomic_output(output) as temp_path:
            doc.save(
                temp_path,
                garbage=3,
                deflate=True,
                deflate_images=True,
                deflate_fonts=True,
            )
    finally:
        doc.close()

    return OperationResult(
        outputs=(output,),
        pages_processed=len(cleaned_pages),
        message=(
            "Firma aplicada correctamente en "
            + ("1 página." if len(cleaned_pages) == 1 else f"{len(cleaned_pages)} páginas.")
        ),
        input_size=source.stat().st_size,
        output_size=output.stat().st_size,
    )


def _unique_field_name(pdf_path: Path, base: str = "FirmaDigital") -> str:
    """Evita chocar con campos de firma que ya existan en el PDF."""

    try:
        from pypdf import PdfReader

        fields = PdfReader(str(pdf_path)).get_fields() or {}
        names = set(fields.keys())
    except Exception:
        names = set()
    if base not in names:
        return base
    for index in range(2, 10_000):
        candidate = f"{base}_{index}"
        if candidate not in names:
            return candidate
    return f"{base}_{datetime.now().strftime('%Y%m%d%H%M%S')}"


def sign_pdf_certificate(
    input_path: str | os.PathLike[str],
    output_path: str | os.PathLike[str],
    pfx_path: str | os.PathLike[str],
    passphrase: str,
    *,
    signer_name: str | None = None,
    reason: str | None = None,
    location: str | None = None,
    page_index: int | None = None,
    visible: bool = True,
) -> OperationResult:
    """Aplica una firma criptográfica (PAdES) usando un certificado .pfx/.p12.

    Si ``visible`` es verdadero se crea un campo de firma visible en la página
    indicada (por defecto la última). Si es falso, la firma es invisible pero
    plenamente verificable.
    """

    source = validate_input_pdf(input_path)
    output = validate_output_pdf(output_path, input_paths=(source,))
    certificate = validate_input_pdf(pfx_path)

    # Comprobaciones previas con PyMuPDF (páginas, cifrado y dimensiones).
    doc = _open_pymupdf(source)
    try:
        if doc.needs_pass:
            raise PasswordRequiredError(
                f"«{source.name}» está protegido con contraseña. "
                "Quítale la contraseña antes de firmarlo digitalmente."
            )
        page_count = doc.page_count
        if page_count == 0:
            raise InvalidPdfError("El PDF no contiene páginas.")
        chosen_page = page_count - 1 if page_index is None else int(page_index)
        if chosen_page < 0 or chosen_page >= page_count:
            raise PageRangeError(
                f"El PDF tiene {page_count} páginas; la página {chosen_page + 1} no existe."
            )
        page = doc.load_page(chosen_page)
        page_width, page_height = page.rect.width, page.rect.height
    finally:
        doc.close()

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
            from pyhanko.pdf_utils.font import SimpleFontEngineFactory
            from pyhanko.pdf_utils.text import TextBoxStyle
            from pyhanko.sign.fields import SigFieldSpec
            from pyhanko.sign.signers import PdfSigner, SimpleSigner
            from pyhanko.sign.signers.pdf_signer import PdfSignatureMetadata
            from pyhanko.stamp import TextStampStyle
    except Exception as exc:  # pragma: no cover - solo si faltan dependencias
        raise PdfFusionError(
            "La firma con certificado no está disponible en esta instalación."
        ) from exc

    try:
        passphrase_bytes = passphrase.encode("utf-8") if passphrase else None
        signer = SimpleSigner.load_pkcs12(
            str(certificate), passphrase=passphrase_bytes
        )
    except Exception as exc:
        raise SignatureError(
            "No se pudo abrir el certificado. Comprueba el archivo .pfx/.p12 "
            "y su contraseña."
        ) from exc

    field_name = _unique_field_name(source)
    metadata = PdfSignatureMetadata(
        field_name=field_name,
        name=(signer_name or "").strip() or None,
        reason=(reason or "").strip() or None,
        location=(location or "").strip() or None,
    )

    stamp_style = None
    field_spec = None
    if visible:
        box_width = min(250.0, max(150.0, page_width * 0.42))
        box_height = min(92.0, max(64.0, page_height * 0.13))
        margin = min(36.0, page_width * 0.06)
        left = max(margin, page_width - margin - box_width)
        bottom = margin
        box = (
            float(left),
            float(bottom),
            float(min(page_width - margin, left + box_width)),
            float(min(page_height - margin, bottom + box_height)),
        )
        field_spec = SigFieldSpec(
            sig_field_name=field_name,
            on_page=chosen_page,
            box=box,
        )
        stamp_style = TextStampStyle(
            border_width=1,
            border_color=(0.18, 0.36, 0.65),
            stamp_text="Firmado digitalmente por %(signer)s\n%(ts)s",
            timestamp_format="%d/%m/%Y %H:%M %Z",
            text_box_style=TextBoxStyle(
                font=SimpleFontEngineFactory("Helvetica", 0.52),
                font_size=9,
                text_color=(0.12, 0.16, 0.22),
            ),
        )
    else:
        field_spec = SigFieldSpec(sig_field_name=field_name, on_page=chosen_page, box=None)

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            # La marca se añade en una revisión incremental previa para que la
            # nueva firma cubra también la procedencia y las firmas existentes
            # sigan siendo válidas.
            with tempfile.TemporaryDirectory(prefix="enticpdf-marca-") as temp_dir:
                marked_input = Path(temp_dir) / "entrada_marcada.pdf"
                shutil.copyfile(source, marked_input)
                mark_pdf_file(marked_input, "sign_certificate")
                with open(marked_input, "rb") as input_file:
                    writer = IncrementalPdfFileWriter(input_file)
                    pdf_signer = PdfSigner(
                        metadata,
                        signer,
                        stamp_style=stamp_style,
                        new_field_spec=field_spec,
                    )
                    with atomic_output(output) as temp_path:
                        with open(temp_path, "wb") as output_file:
                            pdf_signer.sign_pdf(writer, output=output_file)
    except SignatureError:
        raise
    except PdfFusionError:
        raise
    except Exception as exc:
        raise SignatureError(
            "No se pudo aplicar la firma digital. El certificado puede no ser "
            "válido para firmar o el PDF puede estar dañado."
        ) from exc

    return OperationResult(
        outputs=(output,),
        pages_processed=1,
        message="PDF firmado digitalmente con certificado.",
        input_size=source.stat().st_size,
        output_size=output.stat().st_size,
        details={
            "visible": visible,
            "field_name": field_name,
            "page_index": chosen_page,
            "signer": signer.subject_name,
        },
    )
