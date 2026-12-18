"""Datos e identidad de la aplicación."""

from __future__ import annotations

import sys
from pathlib import Path

from . import __version__

APP_NAME = "ENTIC-PDF"
# Identificador estable de la aplicación. No cambiarlo entre actualizaciones:
# la carpeta de datos locales (firma recordada, registros) depende de él.
APP_ID = "ENTIC_PDF_Suite"
COMPANY_NAME = "ENTIC Consultant S.A.S."
APP_VERSION = __version__


def _resource_dir() -> Path:
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        return base / "resources"
    return Path(__file__).resolve().parent / "resources"


RESOURCE_DIR = _resource_dir()
