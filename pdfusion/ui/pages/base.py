"""Utilidades compartidas por las páginas de herramientas."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from PySide6.QtWidgets import QMessageBox, QWidget

from ...core import has_pdf_signatures


def suggested_output(input_path: str | Path, suffix: str) -> str:
    source = Path(input_path)
    return str(source.with_name(f"{source.stem}{suffix}.pdf"))


def update_auto_output(
    field, auto_value: str, input_path: str | Path | None, suffix: str
) -> str:
    """Actualiza la ruta de salida solo si el usuario no la ha personalizado."""

    if input_path is None:
        if auto_value and field.text() == auto_value:
            field.setText("")
            return ""
        return auto_value
    candidate = suggested_output(input_path, suffix)
    if not field.text() or (auto_value and field.text() == auto_value):
        field.setText(candidate)
        return candidate
    return auto_value


def confirm_overwrite(parent: QWidget, path: str | Path) -> bool:
    target = Path(path)
    if not target.exists():
        return True
    answer = QMessageBox.question(
        parent,
        "Reemplazar archivo",
        f"«{target.name}» ya existe.\n\n¿Quieres reemplazarlo?",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    return answer == QMessageBox.StandardButton.Yes


def confirm_invalidates_signatures(
    parent: QWidget, paths: Iterable[str | Path]
) -> bool:
    """Advierte si alguno de los PDF de entrada ya contiene firmas digitales."""

    if not any(has_pdf_signatures(path) for path in paths):
        return True
    answer = QMessageBox.question(
        parent,
        "Firmas digitales existentes",
        "El documento contiene firmas digitales. Esta operación reescribe el "
        "PDF y las firmas existentes dejarán de ser válidas.\n\n"
        "¿Quieres continuar de todos modos?",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    return answer == QMessageBox.StandardButton.Yes
