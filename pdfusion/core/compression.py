"""Compresión de PDF conservando el texto y la estructura del documento."""

from __future__ import annotations

import os
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from .errors import (
    InvalidPdfError,
    OutputPathError,
    PasswordRequiredError,
    PdfFusionError,
)
from .pdf_ops import OperationResult, _open_pymupdf
from .provenance import mark_pdf_document, mark_pdf_file
from .utils import atomic_output, human_size, validate_input_pdf, validate_output_pdf


@dataclass(frozen=True)
class CompressionProfile:
    """Ajustes de compresión que entiende el núcleo."""

    key: str
    name: str
    summary: str
    dpi: int | None = None
    quality: int | None = None
    grayscale: bool = False

    @property
    def is_lossless(self) -> bool:
        return self.dpi is None


COMPRESSION_PROFILES: dict[str, CompressionProfile] = {
    "light": CompressionProfile(
        key="light",
        name="Ligera",
        summary="Sin pérdida. Optimiza la estructura, fuentes e imágenes.",
    ),
    "balanced": CompressionProfile(
        key="balanced",
        name="Equilibrada",
        summary="Recomendada. Imágenes a 150 ppp con calidad 75.",
        dpi=150,
        quality=75,
    ),
    "strong": CompressionProfile(
        key="strong",
        name="Fuerte",
        summary="Máxima reducción. Imágenes a 100 ppp con calidad 55.",
        dpi=100,
        quality=55,
    ),
    "custom": CompressionProfile(
        key="custom",
        name="Personalizada",
        summary="Tú eliges resolución, calidad y conversión a escala de grises.",
    ),
}


def resolve_compression_profile(
    key: str = "balanced",
    *,
    dpi: int | None = None,
    quality: int | None = None,
    grayscale: bool = False,
) -> CompressionProfile:
    """Devuelve un perfil validado, resolviendo los valores personalizados."""

    if key not in COMPRESSION_PROFILES:
        raise PdfFusionError("Perfil de compresión desconocido.")
    if key != "custom":
        return COMPRESSION_PROFILES[key]

    custom_dpi = 120 if dpi is None else int(dpi)
    custom_quality = 65 if quality is None else int(quality)
    if not 72 <= custom_dpi <= 300:
        raise PdfFusionError("La resolución debe estar entre 72 y 300 ppp.")
    if not 20 <= custom_quality <= 95:
        raise PdfFusionError("La calidad debe estar entre 20 y 95.")
    return CompressionProfile(
        key="custom",
        name="Personalizada",
        summary="Ajustes personalizados.",
        dpi=custom_dpi,
        quality=custom_quality,
        grayscale=bool(grayscale),
    )


def _write_candidate(
    source: Path,
    destination: Path,
    *,
    dpi: int | None,
    quality: int | None,
    grayscale: bool,
) -> None:
    doc = _open_pymupdf(source)
    try:
        if doc.needs_pass:
            raise PasswordRequiredError(
                f"«{source.name}» está protegido con contraseña. "
                "Quítale la contraseña antes de comprimirlo."
            )
        if doc.page_count == 0:
            raise InvalidPdfError("El PDF no contiene páginas.")
        if dpi is not None and quality is not None:
            doc.rewrite_images(
                dpi_threshold=dpi + 1,
                dpi_target=dpi,
                quality=quality,
                lossy=True,
                lossless=True,
                bitonal=True,
                color=True,
                gray=True,
                set_to_gray=grayscale,
            )
        try:
            doc.subset_fonts()
        except Exception:
            # La optimización de fuentes es opcional: algunos PDF tienen
            # fuentes dañadas o no incrustadas y no deben impedir la salida.
            pass
        mark_pdf_document(doc, "compress")
        doc.save(
            destination,
            garbage=4,
            clean=True,
            deflate=True,
            deflate_images=True,
            deflate_fonts=True,
            compression_effort=100,
        )
    finally:
        doc.close()


def compress_pdf(
    input_path: str | os.PathLike[str],
    output_path: str | os.PathLike[str],
    profile: str | CompressionProfile = "balanced",
    *,
    dpi: int | None = None,
    quality: int | None = None,
    grayscale: bool = False,
) -> OperationResult:
    """Comprime un PDF y garantiza que el resultado nunca sea más grande.

    Se prueban varios candidatos (el perfil elegido y una optimización sin
    pérdida) y se conserva el más pequeño. Si ninguno mejora el original,
    se guarda una copia intacta para no perjudicar al usuario.
    """

    source = validate_input_pdf(input_path)
    output = validate_output_pdf(output_path, input_paths=(source,))
    if isinstance(profile, CompressionProfile):
        resolved = profile
        if resolved.key == "custom":
            resolved = resolve_compression_profile(
                "custom",
                dpi=resolved.dpi,
                quality=resolved.quality,
                grayscale=resolved.grayscale,
            )
    else:
        resolved = resolve_compression_profile(
            profile, dpi=dpi, quality=quality, grayscale=grayscale
        )

    original_size = source.stat().st_size

    # (etiqueta, dpi, calidad, escala de grises)
    attempts: list[tuple[str, int | None, int | None, bool]] = [
        ("sin pérdida", None, None, False)
    ]
    if resolved.dpi is not None:
        attempts.append(
            (
                resolved.name.casefold(),
                resolved.dpi,
                resolved.quality,
                resolved.grayscale,
            )
        )
        if resolved.key == "strong":
            balanced = COMPRESSION_PROFILES["balanced"]
            attempts.append(
                (balanced.name.casefold(), balanced.dpi, balanced.quality, False)
            )

    work_dir = output.parent
    candidate_paths: list[Path] = []
    try:
        candidates: list[tuple[int, str, Path | None]] = []
        for index, (label, attempt_dpi, attempt_quality, attempt_gray) in enumerate(attempts):
            candidate = work_dir / f".{output.name}.{uuid.uuid4().hex}.{index}.tmp"
            candidate_paths.append(candidate)
            try:
                _write_candidate(
                    source,
                    candidate,
                    dpi=attempt_dpi,
                    quality=attempt_quality,
                    grayscale=attempt_gray,
                )
            except PasswordRequiredError:
                raise
            except PdfFusionError:
                raise
            except Exception:
                # Un candidato concreto puede fallar por una imagen o fuente
                # extraña; se intenta el siguiente antes de rendirse.
                try:
                    candidate.unlink(missing_ok=True)
                except OSError:
                    pass
                continue
            if candidate.exists() and candidate.stat().st_size > 0:
                candidates.append((candidate.stat().st_size, label, candidate))

        if not candidates:
            raise PdfFusionError(
                "No se pudo comprimir el PDF. Prueba con el perfil Ligera "
                "o comprueba que el archivo no esté dañado."
            )

        selected_size, selected_label, selected_path = min(
            candidates, key=lambda item: item[0]
        )
        keep_original = selected_size >= original_size
        if keep_original:
            selected_size = original_size
            selected_label = "copia sin cambios"

        with atomic_output(output) as temp_path:
            if keep_original:
                shutil.copyfile(source, temp_path)
                mark_pdf_file(temp_path, "compress")
            else:
                assert selected_path is not None
                shutil.copyfile(selected_path, temp_path)

        final_size = output.stat().st_size
        saved = original_size - final_size
        if saved > 0:
            percent = saved / original_size * 100
            percent_text = f"{percent:.1f}".replace(".", ",")
            message = (
                f"Tamaño reducido un {percent_text} % "
                f"({human_size(original_size)} → {human_size(final_size)})."
            )
            if selected_label == "sin pérdida":
                message += " Compresión sin pérdida."
        else:
            message = (
                "No se pudo reducir más el tamaño; se conservó una copia "
                "sin cambios del PDF original."
            )
        return OperationResult(
            outputs=(output,),
            pages_processed=0,
            message=message,
            input_size=original_size,
            output_size=final_size,
            details={
                "profile": resolved.key,
                "strategy": selected_label,
                "percent_saved": (saved / original_size * 100) if original_size else 0.0,
            },
        )
    except PdfFusionError:
        raise
    except OSError as exc:
        raise OutputPathError(f"No se pudo escribir el archivo comprimido: {exc}") from exc
    except Exception as exc:
        raise PdfFusionError(f"No se pudo comprimir el PDF: {exc}") from exc
    finally:
        for candidate in candidate_paths:
            try:
                candidate.unlink(missing_ok=True)
            except OSError:
                pass
