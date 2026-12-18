"""Página para dividir o extraer páginas de un PDF."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QLabel,
    QLineEdit,
    QMessageBox,
    QRadioButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ...core import split_pdf
from ..widgets import (
    ActionBar,
    Card,
    PathField,
    PdfFileField,
    ResultCard,
    add_card_heading,
    label,
)
from ..workers import run_task
from .base import confirm_invalidates_signatures


class SplitPage(QWidget):
    MODE_SELECTION = "selection"
    MODE_EACH_PAGE = "each_page"
    MODE_RANGES = "ranges"

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._mode = self.MODE_SELECTION
        self._page_count = 0
        self._locked = False
        self._auto_folder = ""
        self._auto_base = ""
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
            "Elige el PDF que quieres dividir",
            "Puedes extraer una selección, separar todas las páginas o agrupar por rangos.",
        )
        self.file_field = PdfFileField()
        self.file_field.fileSelected.connect(self._on_file_selected)
        self.file_field.cleared.connect(self._on_file_cleared)
        input_card.body.addWidget(self.file_field)
        layout.addWidget(input_card)

        # --- Modo -------------------------------------------------------------
        options_card = Card()
        add_card_heading(
            options_card,
            "Paso 2 · División",
            "Elige cómo quieres dividir el PDF",
            None,
        )
        self.mode_group = QButtonGroup(self)
        self.mode_group.setExclusive(True)
        self.mode_buttons: dict[str, QRadioButton] = {}
        self._add_mode(
            options_card,
            self.MODE_SELECTION,
            "Un solo PDF con las páginas seleccionadas",
            "Extrae las páginas indicadas y las reúne en un único archivo.",
            checked=True,
        )
        self._add_mode(
            options_card,
            self.MODE_EACH_PAGE,
            "Un PDF independiente por cada página",
            "Crea un archivo por página. Útil para digitalizaciones o anexos.",
        )
        self._add_mode(
            options_card,
            self.MODE_RANGES,
            "Un PDF por cada rango (separados por coma)",
            "Cada grupo se guarda como un archivo distinto. Ejemplo: 1-3, 4-6, 8.",
        )

        self.mode_help = label("", object_name="helper", wrap=True)
        options_card.body.addWidget(self.mode_help)

        self.range_container = QWidget()
        range_layout = QVBoxLayout(self.range_container)
        range_layout.setContentsMargins(0, 2, 0, 0)
        range_layout.setSpacing(6)
        self.range_label = label("Páginas a extraer", object_name="fieldLabel")
        range_layout.addWidget(self.range_label)
        self.ranges_edit = QLineEdit()
        self.ranges_edit.setPlaceholderText("Ej.: 1-3, 5")
        self.ranges_edit.setClearButtonEnabled(True)
        self.ranges_edit.textChanged.connect(self._on_option_changed)
        range_layout.addWidget(self.ranges_edit)
        self.range_help = label(
            "Escribe números de página o rangos separados por comas.",
            object_name="helper",
            wrap=True,
        )
        range_layout.addWidget(self.range_help)
        options_card.body.addWidget(self.range_container)
        layout.addWidget(options_card)

        # --- Salida -----------------------------------------------------------
        output_card = Card()
        add_card_heading(
            output_card,
            "Paso 3 · Salida",
            "Carpeta y nombre de los archivos",
            "Los nombres se generan automáticamente y nunca se sobrescriben.",
        )
        output_card.body.addWidget(label("Carpeta de destino", object_name="fieldLabel"))
        self.folder_field = PathField(
            mode="folder",
            placeholder="Carpeta donde guardar los PDF",
            dialog_title="Elegir carpeta de salida",
        )
        self.folder_field.pathChanged.connect(self._on_option_changed)
        output_card.body.addWidget(self.folder_field)

        output_card.body.addSpacing(2)
        output_card.body.addWidget(label("Nombre base", object_name="fieldLabel"))
        self.base_edit = QLineEdit()
        self.base_edit.setPlaceholderText("Ej.: contrato")
        self.base_edit.setClearButtonEnabled(True)
        self.base_edit.textChanged.connect(self._on_option_changed)
        output_card.body.addWidget(self.base_edit)
        self.name_hint = label("", object_name="helper", wrap=True)
        output_card.body.addWidget(self.name_hint)
        layout.addWidget(output_card)
        layout.addStretch(1)

        self.scroll_area.setWidget(content)
        root.addWidget(self.scroll_area, 1)

        self.action_bar = ActionBar("Dividir PDF")
        self.action_bar.button.clicked.connect(self._start_split)
        root.addWidget(self.action_bar)

        self._refresh_mode_ui()
        self._update_name_hint()
        self._update_action_state()

    # ------------------------------------------------------------------ modo
    def _add_mode(
        self,
        card: Card,
        mode: str,
        title: str,
        description: str,
        *,
        checked: bool = False,
    ) -> None:
        radio = QRadioButton(title)
        radio.setChecked(checked)
        self.mode_group.addButton(radio)
        self.mode_buttons[mode] = radio
        radio.toggled.connect(
            lambda is_checked, current_mode=mode: self._on_mode_toggled(
                current_mode, is_checked
            )
        )
        card.body.addWidget(radio)
        description_label = label(description, object_name="helper", wrap=True)
        description_label.setContentsMargins(24, 0, 0, 2)
        card.body.addWidget(description_label)

    def _on_mode_toggled(self, mode: str, checked: bool) -> None:
        if not checked:
            return
        self._mode = mode
        self.result_card.clear_result()
        self._refresh_mode_ui()
        self._update_name_hint()
        self._update_action_state()

    def _refresh_mode_ui(self) -> None:
        if self._mode == self.MODE_SELECTION:
            self.mode_help.setText(
                "Las páginas se extraerán en el orden en que las escribas."
            )
            self.range_label.setText("Páginas a extraer")
            self.ranges_edit.setPlaceholderText("Ej.: 1-3, 5")
            self.range_help.setText(
                "Usa guiones para rangos y comas para separar grupos. "
                "Ejemplo: 1-3, 5."
            )
            self.range_container.show()
        elif self._mode == self.MODE_RANGES:
            self.mode_help.setText(
                "Cada grupo separado por comas se convertirá en un archivo."
            )
            self.range_label.setText("Rangos (un archivo por grupo)")
            self.ranges_edit.setPlaceholderText("Ej.: 1-3, 4-6, 8")
            self.range_help.setText(
                "Ejemplo: «1-3, 4-6» crea dos PDF, uno con las páginas 1 a 3 "
                "y otro con las páginas 4 a 6."
            )
            self.range_container.show()
        else:
            self.mode_help.setText(
                "Se creará un archivo independiente por cada página del PDF."
            )
            self.range_container.hide()

    # --------------------------------------------------------------- archivo
    def _on_file_selected(self, path: str) -> None:
        info = self.file_field.info()
        self.result_card.clear_result()
        self._locked = bool(info and info.locked)
        self._page_count = info.pages if info and not info.locked else 0
        source = Path(path)
        suggested_folder = str(source.parent)
        if not self.folder_field.text() or self.folder_field.text() == self._auto_folder:
            self.folder_field.setText(suggested_folder)
        self._auto_folder = suggested_folder
        suggested_base = source.stem
        if not self.base_edit.text() or self.base_edit.text() == self._auto_base:
            self.base_edit.setText(suggested_base)
        self._auto_base = suggested_base
        self._update_name_hint()
        self._update_action_state()

    def _on_file_cleared(self) -> None:
        self.result_card.clear_result()
        self._page_count = 0
        self._locked = False
        if self.folder_field.text() == self._auto_folder:
            self.folder_field.setText("")
        if self.base_edit.text() == self._auto_base:
            self.base_edit.setText("")
        self._auto_folder = ""
        self._auto_base = ""
        self._update_name_hint()
        self._update_action_state()

    def _on_option_changed(self, *_args) -> None:
        self.result_card.clear_result()
        self._update_name_hint()
        self._update_action_state()

    def _update_name_hint(self) -> None:
        base = self.base_edit.text().strip() or "documento"
        if self._mode == self.MODE_SELECTION:
            self.name_hint.setText(f"Se creará: {base}_seleccion.pdf")
        elif self._mode == self.MODE_EACH_PAGE:
            self.name_hint.setText(
                f"Se crearán: {base}_pagina_001.pdf, {base}_pagina_002.pdf, …"
            )
        else:
            self.name_hint.setText(
                f"Se crearán: {base}_paginas_1-3.pdf, {base}_paginas_4-6.pdf, …"
            )

    # --------------------------------------------------------------- acciones
    def _update_action_state(self, *, announce: bool = True) -> None:
        if self._busy:
            self.action_bar.button.setEnabled(False)
            return
        has_input = bool(self.file_field.current_path()) and self._page_count > 0
        has_folder = bool(self.folder_field.text())
        has_base = bool(self.base_edit.text().strip())
        needs_ranges = self._mode in (self.MODE_SELECTION, self.MODE_RANGES)
        has_ranges = bool(self.ranges_edit.text().strip()) or not needs_ranges
        self.action_bar.button.setEnabled(
            has_input and has_folder and has_base and has_ranges
        )
        if not announce:
            return
        if not self.file_field.current_path():
            self.action_bar.set_status("Elige un PDF para dividir.", "normal")
        elif self._locked:
            self.action_bar.set_status(
                "Este PDF está protegido. Quita la contraseña antes de dividirlo.",
                "warning",
            )
        elif not has_folder:
            self.action_bar.set_status("Elige la carpeta de destino.", "warning")
        elif not has_base:
            self.action_bar.set_status(
                "Escribe un nombre base para los archivos.", "warning"
            )
        elif not has_ranges:
            self.action_bar.set_status(
                "Escribe las páginas o rangos que quieres usar.", "warning"
            )
        elif self._mode == self.MODE_EACH_PAGE:
            self.action_bar.set_status(
                f"Se crearán {self._page_count} archivos, uno por página.", "normal"
            )
        elif self._mode == self.MODE_SELECTION:
            self.action_bar.set_status(
                "Las páginas indicadas se guardarán en un solo PDF.", "normal"
            )
        else:
            self.action_bar.set_status(
                "Se creará un archivo por cada grupo de páginas.", "normal"
            )

    def _start_split(self) -> None:
        if self._busy or not self.action_bar.button.isEnabled():
            return
        input_path = self.file_field.current_path()
        if not input_path:
            return
        folder = self.folder_field.text()
        base = self.base_edit.text().strip()
        mode = self._mode
        ranges = self.ranges_edit.text().strip()
        if not confirm_invalidates_signatures(self, [input_path]):
            return
        self._busy = True
        self.result_card.clear_result()
        self.action_bar.set_busy(True, "Dividiendo…")
        self.action_bar.set_status("Creando los archivos, espera un momento…", "normal")
        run_task(
            split_pdf,
            input_path,
            folder,
            base,
            mode=mode,
            ranges=ranges,
            on_success=self._split_done,
            on_error=self._split_error,
        )

    def _split_done(self, result) -> None:
        self._busy = False
        self.action_bar.set_busy(False)
        count = len(result.outputs)
        file_path = result.output if count == 1 else None
        self.result_card.show_success(
            "PDF dividido correctamente",
            f"{result.message}\nCarpeta: {result.output.parent}",
            file_path=file_path,
            folder_path=result.output.parent,
        )
        self._update_action_state()
        self.action_bar.set_status(
            "Listo. Los archivos se guardaron correctamente.", "success"
        )
        QTimer.singleShot(
            0, lambda: self.scroll_area.verticalScrollBar().setValue(0)
        )

    def _split_error(self, message: str) -> None:
        self._busy = False
        self.action_bar.set_busy(False)
        self.result_card.clear_result()
        self._update_action_state()
        self.action_bar.set_status("No se pudo dividir. Revisa el mensaje.", "error")
        QMessageBox.warning(self, "No se pudo dividir", message)
