"""Genera los iconos de la aplicación a partir del logotipo vectorial."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
# En Windows se usa la plataforma nativa para que Qt cargue las fuentes del
# sistema (Segoe UI) al dibujar el logotipo; en otros sistemas, modo headless.
os.environ.setdefault(
    "QT_QPA_PLATFORM", "windows" if sys.platform == "win32" else "offscreen"
)

from PIL import Image
from PySide6.QtWidgets import QApplication

from pdfusion.ui.icons import logo_pixmap


def main() -> None:
    app = QApplication.instance() or QApplication([])
    resources = ROOT / "pdfusion" / "resources"
    resources.mkdir(parents=True, exist_ok=True)
    png_path = resources / "icon.png"
    ico_path = resources / "icon.ico"
    pixmap = logo_pixmap(512, dpr=1.0)
    if not pixmap.save(str(png_path), "PNG"):
        raise RuntimeError("No se pudo guardar icon.png")
    image = Image.open(png_path).convert("RGBA")
    image.save(
        ico_path,
        format="ICO",
        sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)],
    )
    print(f"Iconos generados: {png_path.name}, {ico_path.name}")


if __name__ == "__main__":
    main()
