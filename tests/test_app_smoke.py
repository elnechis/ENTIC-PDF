from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pdfusion
from pdfusion.app import create_application
from pdfusion.app_info import APP_VERSION
from pdfusion.ui.main_window import MainWindow
from pdfusion.ui.theme import STYLESHEET


def test_theme_and_version_are_importable() -> None:
    assert "QMainWindow" in STYLESHEET
    assert APP_VERSION == pdfusion.__version__


def test_main_window_constructs_headless() -> None:
    app = create_application(["pdfusion-tests"])
    window = MainWindow()
    try:
        assert len(window._pages) == 5
        assert window.stack.count() == 5
    finally:
        window.close()
        app.processEvents()
