"""Almacenamiento local opcional de la última firma dibujada."""

from __future__ import annotations

import os
from pathlib import Path

from ..app_info import APP_ID


def app_data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    if base:
        folder = Path(base) / APP_ID
    else:  # pragma: no cover - otros sistemas
        folder = Path.home() / ".local" / "share" / "entic_pdf_suite"
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return folder


def saved_signature_path() -> Path:
    return app_data_dir() / "firma.png"


def load_saved_signature() -> bytes | None:
    try:
        path = saved_signature_path()
        if path.is_file():
            data = path.read_bytes()
            return data or None
    except OSError:
        pass
    return None


def save_signature(data: bytes) -> None:
    try:
        saved_signature_path().write_bytes(data)
    except OSError:
        pass


def clear_saved_signature() -> None:
    try:
        saved_signature_path().unlink(missing_ok=True)
    except OSError:
        pass
