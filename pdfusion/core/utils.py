"""Utilidades compartidas por el núcleo."""

from __future__ import annotations

import os
import re
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .errors import OutputPathError, PdfFusionError

_INVALID_WINDOWS_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def human_size(size: int | float | None) -> str:
    """Devuelve un tamaño legible usando coma decimal."""

    if size is None:
        return "—"
    value = float(size)
    if value < 1024:
        return f"{int(value)} B"
    units = ("KB", "MB", "GB", "TB")
    for unit in units:
        value /= 1024.0
        if value < 1024.0 or unit == units[-1]:
            if value >= 100:
                text = f"{value:.0f}"
            elif value >= 10:
                text = f"{value:.1f}"
            else:
                text = f"{value:.2f}"
            return f"{text.replace('.', ',')} {unit}"
    return f"{int(size)} B"


def validate_input_pdf(path: str | os.PathLike[str]) -> Path:
    """Comprueba que la entrada exista y sea un archivo."""

    candidate = Path(path).expanduser()
    try:
        resolved = candidate.resolve()
    except OSError as exc:  # pragma: no cover - rutas de red defectuosas
        raise OutputPathError("La ruta de entrada no es válida.") from exc
    if not resolved.exists():
        raise OutputPathError(f"No se encontró el archivo «{candidate.name or candidate}».")
    if not resolved.is_file():
        raise OutputPathError(f"«{candidate.name}» no es un archivo PDF.")
    return resolved


def validate_output_pdf(
    path: str | os.PathLike[str],
    *,
    input_paths: tuple[str | os.PathLike[str], ...] = (),
) -> Path:
    """Normaliza una ruta .pdf y evita sobrescribir alguna entrada."""

    candidate = Path(path).expanduser()
    if not candidate.name:
        raise OutputPathError("Elige un nombre para el archivo de salida.")
    if not candidate.suffix:
        candidate = candidate.with_suffix(".pdf")
    if candidate.suffix.lower() != ".pdf":
        raise OutputPathError("El archivo de salida debe tener la extensión .pdf.")
    try:
        resolved = candidate.resolve()
    except OSError as exc:  # pragma: no cover
        raise OutputPathError("La ruta de salida no es válida.") from exc
    parent = resolved.parent
    if not parent.exists():
        raise OutputPathError(f"La carpeta de salida no existe: {parent}")
    if not parent.is_dir():
        raise OutputPathError("La ruta de salida no es una carpeta válida.")
    if resolved.exists() and resolved.is_dir():
        raise OutputPathError(
            "La ruta de salida corresponde a una carpeta, no a un archivo PDF."
        )
    for source in input_paths:
        if _same_path(resolved, Path(source).expanduser()):
            raise OutputPathError(
                "El archivo de salida debe ser distinto del archivo de entrada."
            )
    return resolved


def _same_path(first: Path, second: Path) -> bool:
    try:
        if first.exists() and second.exists() and os.path.samefile(first, second):
            return True
    except OSError:  # pragma: no cover
        pass
    return os.path.normcase(str(first.resolve())) == os.path.normcase(str(second.resolve()))


def ensure_pdf_suffix(path: str | os.PathLike[str]) -> Path:
    """Añade .pdf cuando el usuario escribe un nombre sin extensión."""

    candidate = Path(path)
    if not candidate.suffix:
        candidate = candidate.with_suffix(".pdf")
    return candidate


def unique_path(directory: Path, stem: str, suffix: str = ".pdf") -> Path:
    """Busca un nombre libre sin sobrescribir archivos existentes."""

    candidate = directory / f"{stem}{suffix}"
    if not candidate.exists():
        return candidate
    for index in range(2, 10_000):
        candidate = directory / f"{stem} ({index}){suffix}"
        if not candidate.exists():
            return candidate
    raise PdfFusionError("No hay nombres disponibles para guardar el archivo.")


_WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    "COM1",
    "COM2",
    "COM3",
    "COM4",
    "COM5",
    "COM6",
    "COM7",
    "COM8",
    "COM9",
    "LPT1",
    "LPT2",
    "LPT3",
    "LPT4",
    "LPT5",
    "LPT6",
    "LPT7",
    "LPT8",
    "LPT9",
}
_MAX_FILE_STEM = 120


def clean_file_stem(value: str) -> str:
    """Convierte texto libre en un nombre de archivo seguro para Windows."""

    stem = value.strip()
    if stem.lower().endswith(".pdf"):
        stem = stem[:-4]
    stem = _INVALID_WINDOWS_CHARS.sub("_", stem)
    stem = stem.rstrip(" .")
    if stem.upper() in _WINDOWS_RESERVED_NAMES:
        stem += "_"
    if len(stem) > _MAX_FILE_STEM:
        stem = stem[:_MAX_FILE_STEM].rstrip(" .")
    return stem or "documento"


@contextmanager
def atomic_output(final_path: Path) -> Iterator[Path]:
    """Escribe primero en un temporal y reemplaza al terminar con éxito."""

    temp_path = final_path.with_name(f".{final_path.name}.{uuid.uuid4().hex}.tmp")
    try:
        yield temp_path
        if not temp_path.exists():
            raise PdfFusionError("La operación no generó ningún archivo.")
        try:
            os.replace(temp_path, final_path)
        except OSError as exc:
            raise OutputPathError(
                f"No se pudo guardar «{final_path.name}». Comprueba que la "
                "carpeta exista y que el archivo no esté abierto en otro programa."
            ) from exc
    except OSError as exc:
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:  # pragma: no cover
            pass
        raise OutputPathError(
            f"No se pudo escribir «{final_path.name}». Comprueba que la "
            "carpeta exista y que el archivo no esté abierto en otro programa."
        ) from exc
    except Exception:
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:  # pragma: no cover
            pass
        raise
