"""Punto de entrada de la aplicación de escritorio."""

from __future__ import annotations

import logging
import sys
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from .app_info import APP_ID, APP_NAME, APP_VERSION, RESOURCE_DIR
from .core.signature_store import app_data_dir
from .ui.main_window import MainWindow
from .ui.theme import apply_theme


def _configure_logging() -> None:
    handlers: list[logging.Handler] = []
    # En compilaciones --windowed sys.stderr puede ser None.
    if sys.stderr is not None:
        handlers.append(logging.StreamHandler())
    try:
        log_path = app_data_dir() / "pdfusion.log"
        handlers.append(
            RotatingFileHandler(
                log_path,
                maxBytes=1_000_000,
                backupCount=3,
                encoding="utf-8",
                delay=True,
            )
        )
    except OSError:
        pass
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )


def _install_excepthook() -> None:
    def handle_exception(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        logging.getLogger("pdfusion").error(
            "Error no controlado",
            exc_info=(exc_type, exc_value, exc_traceback),
        )
        try:
            detail = "".join(
                traceback.format_exception_only(exc_type, exc_value)
            ).strip()
            QMessageBox.critical(
                None,
                "Error inesperado",
                f"{APP_NAME} encontró un error inesperado.\n\n"
                f"{detail}\n\nPuedes cerrar la aplicación y volver a intentarlo.",
            )
        except Exception:
            pass

    sys.excepthook = handle_exception


def create_application(argv: list[str] | None = None) -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName(APP_ID)
    app.setApplicationVersion(APP_VERSION)
    icon_path = RESOURCE_DIR / "icon.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))
    apply_theme(app)
    return app


def main(argv: list[str] | None = None) -> int:
    _configure_logging()
    _install_excepthook()
    app = create_application(argv)
    window = MainWindow()
    window.show()
    return app.exec()
