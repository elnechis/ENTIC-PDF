"""Página para eliminar la contraseña de un PDF."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFrame,
    QMessageBox,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ...core import remove_password
from ..widgets import (
    ActionBar,
    Card,
    NoticeBox,
    PasswordField,
    PathField,
    PdfFileField,
    ResultCard,
    add_card_heading,
    label,
)
from ..workers import run_task
from .base import (
    confirm_invalidates_signatures,
    confirm_overwrite,
    update_auto_output,
)


class UnlockPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._summary = None
        self._auto_output = ""
        self._busy = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(32, 20, 32, 18)
        layout.setSpacing(16)

        self.result_card = ResultCard()
        layout.addWidget(self.result_card)

        # --- Archivo ----------------------------------------------------------
        input_card = Card()
        add_card_heading(
            input_card,
            "Paso 1 · Documento",
            "Elige el PDF protegido",
            "Quitaremos su contraseña sin modificar el contenido del documento.",
        )
        self.file_field = PdfFileField()
        self.file_field.fileSelected.connect(self._on_file_selected)
        self.file_field.cleared.connect(self._on_file_cleared)
        input_card.body.addWidget(self.file_field)
        layout.addWidget(input_card)

        # --- Contraseña -------------------------------------------------------
        password_card = Card()
        add_card_heading(
            password_card,
            "Paso 2 · Acceso",
            "Escribe la contraseña del PDF",
            "Puedes usar la contraseña de apertura o la de propietario. "
            "Si el PDF se abre sin pedirla, déjala vacía.",
        )
        password_card.body.addWidget(label("Contraseña", object_name="fieldLabel"))
        self.password_field = PasswordField("Contraseña del PDF")
        self.password_field.textChanged.connect(self._on_password_changed)
        password_card.body.addWidget(self.password_field)
        self.notice = NoticeBox(
            "La contraseña se usa solo en tu equipo para descifrar el archivo. "
            "No se guarda ni se envía a ningún servidor.",
            kind="info",
        )
        password_card.body.addWidget(self.notice)
        layout.addWidget(password_card)

        # --- Salida -----------------------------------------------------------
        output_card = Card()
        add_card_heading(
            output_card,
            "Paso 3 · Salida",
            "Guarda una copia sin contraseña",
            "El archivo original no se modifica.",
        )
        self.output_field = PathField(
            mode="save_pdf",
            placeholder="Ruta del PDF sin contraseña",
            dialog_title="Guardar PDF sin contraseña",
        )
        self.output_field.pathChanged.connect(self._on_output_changed)
        output_card.body.addWidget(self.output_field)
        layout.addWidget(output_card)
        layout.addStretch(1)

        self.scroll_area.setWidget(content)
        root.addWidget(self.scroll_area, 1)

        self.action_bar = ActionBar("Quitar contraseña")
        self.action_bar.button.clicked.connect(self._start_unlock)
        root.addWidget(self.action_bar)
        self._update_action_state()

    # --------------------------------------------------------------- archivo
    def _on_file_selected(self, path: str) -> None:
        self._summary = self.file_field.info()
        self.result_card.clear_result()
        self._auto_output = update_auto_output(
            self.output_field, self._auto_output, path, "_sin_contrasena"
        )
        if self._summary is not None and self._summary.encrypted:
            self.password_field.setEnabled(True)
            self.notice.set_kind("info")
            self.notice.setText(
                "PDF protegido. Escribe su contraseña para guardarlo sin cifrado "
                "ni restricciones de uso."
            )
        else:
            self.password_field.setEnabled(False)
            self.notice.set_kind("info")
            self.notice.setText(
                "Este PDF no está cifrado. No hace falta contraseña: se guardará "
                "una copia sin cambios."
            )
        self._update_action_state()

    def _on_file_cleared(self) -> None:
        self._summary = None
        self.result_card.clear_result()
        self.password_field.clear()
        self.password_field.setEnabled(True)
        self.notice.set_kind("info")
        self.notice.setText(
            "La contraseña se usa solo en tu equipo para descifrar el archivo. "
            "No se guarda ni se envía a ningún servidor."
        )
        self._auto_output = update_auto_output(
            self.output_field, self._auto_output, None, "_sin_contrasena"
        )
        self._update_action_state()

    def _on_output_changed(self, _text: str) -> None:
        self.result_card.clear_result()
        self._update_action_state()

    def _on_password_changed(self, _text: str) -> None:
        self.result_card.clear_result()
        self._update_action_state()

    # --------------------------------------------------------------- acciones
    def _update_action_state(self, *, announce: bool = True) -> None:
        if self._busy:
            self.action_bar.button.setEnabled(False)
            return
        has_input = bool(self.file_field.current_path())
        has_output = bool(self.output_field.text())
        self.action_bar.button.setEnabled(has_input and has_output)
        if not announce:
            return
        if not has_input:
            self.action_bar.set_status(
                "Elige un PDF para quitar su contraseña.", "normal"
            )
        elif not has_output:
            self.action_bar.set_status(
                "Elige dónde guardar el PDF sin contraseña.", "warning"
            )
        elif self._summary is not None and self._summary.encrypted:
            self.action_bar.set_status(
                "El PDF se guardará sin cifrado ni restricciones.", "normal"
            )
        else:
            self.action_bar.set_status(
                "El PDF no está protegido; se creará una copia sin cambios.", "normal"
            )

    def _start_unlock(self) -> None:
        if self._busy or not self.action_bar.button.isEnabled():
            return
        input_path = self.file_field.current_path()
        output_text = self.output_field.text()
        if not input_path or not output_text:
            return
        target = Path(output_text).expanduser()
        if not target.suffix:
            target = target.with_suffix(".pdf")
        if not confirm_overwrite(self, target):
            return
        if not confirm_invalidates_signatures(self, [input_path]):
            return
        self._busy = True
        self.result_card.clear_result()
        self.action_bar.set_busy(True, "Quitando contraseña…")
        self.action_bar.set_status(
            "Descifrando el documento, espera un momento…", "normal"
        )
        run_task(
            remove_password,
            input_path,
            self.password_field.text(),
            output_text,
            on_success=self._unlock_done,
            on_error=self._unlock_error,
        )

    def _unlock_done(self, result) -> None:
        self._busy = False
        self.action_bar.set_busy(False)
        was_encrypted = bool(result.details.get("was_encrypted"))
        self.result_card.show_success(
            "Contraseña eliminada" if was_encrypted else "Copia creada",
            f"{result.message}\nGuardado en: {result.output.name}",
            file_path=result.output,
            folder_path=result.output.parent,
            badge="Sin cifrado" if was_encrypted else None,
        )
        self._update_action_state()
        self.action_bar.set_status(
            "Listo. El PDF se guardó correctamente.", "success"
        )
        QTimer.singleShot(
            0, lambda: self.scroll_area.verticalScrollBar().setValue(0)
        )

    def _unlock_error(self, message: str) -> None:
        self._busy = False
        self.action_bar.set_busy(False)
        self.result_card.clear_result()
        self._update_action_state()
        self.action_bar.set_status(
            "No se pudo quitar la contraseña. Revisa el mensaje.", "error"
        )
        QMessageBox.warning(self, "No se pudo quitar la contraseña", message)
