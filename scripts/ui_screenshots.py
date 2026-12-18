"""Abre la aplicación y guarda una captura de cada herramienta (control de calidad)."""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication

from pdfusion.app import create_application
from pdfusion.ui.main_window import MainWindow


def main() -> None:
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "capturas"
    output.mkdir(parents=True, exist_ok=True)
    app = create_application(sys.argv[:1])
    window = MainWindow()
    window.show()
    app.processEvents()
    for index, spec in enumerate(window._page_specs):
        window._select_page(index)
        for _ in range(6):
            app.processEvents()
            time.sleep(0.05)
        path = output / f"{index + 1:02d}-{spec['key']}.png"
        window.grab().save(str(path))
        print(path)
    window.close()


if __name__ == "__main__":
    main()
