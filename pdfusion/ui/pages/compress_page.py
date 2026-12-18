"""Página para reducir el tamaño de un PDF."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QRadioButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ...core import (
    COMPRESSION_PROFILES,
    compress_pdf,
)
from ..widgets import (
    ActionBar,
    Card,
    NoticeBox,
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


class ProfileCard(QFrame):
    """Tarjeta seleccionable con un botón de radio y una descripción."""

    def __init__(
        self,
        key: str,
        radio: QRadioButton,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.key = key
        self.radio = radio
        self.setObjectName("profileCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 11, 14, 12)
        layout.setSpacing(4)
        layout.addWidget(radio)
        description = label(
            COMPRESSION_PROFILES[key].summary, object_name="helper", wrap=True
        )
        description.setContentsMargins(24, 0, 0, 0)
        layout.addWidget(description)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.radio.setChecked(True)
        super().mousePressEvent(event)


class CompressPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._summary = None
        self._auto_output = ""
        self._profile_key = "balanced"
        self._profile_cards: dict[str, ProfileCard] = {}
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
            "Elige el PDF que quieres comprimir",
            "El texto y la estructura se conservan; las imágenes se optimizan según el perfil.",
        )
        self.file_field = PdfFileField()
        self.file_field.fileSelected.connect(self._on_file_selected)
        self.file_field.cleared.connect(self._on_file_cleared)
        input_card.body.addWidget(self.file_field)
        layout.addWidget(input_card)

        # --- Perfiles ---------------------------------------------------------
        profile_card = Card()
        add_card_heading(
            profile_card,
            "Paso 2 · Compresión",
            "Elige cuánto quieres reducir",
            "Un perfil más fuerte produce un archivo más ligero y con menos detalle.",
        )
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        self.profile_group = QButtonGroup(self)
        self.profile_group.setExclusive(True)
        for index, key in enumerate(("light", "balanced", "strong", "custom")):
            radio = QRadioButton(COMPRESSION_PROFILES[key].name)
            radio.setObjectName("profileRadio")
            card = ProfileCard(key, radio, profile_card)
            self._profile_cards[key] = card
            self.profile_group.addButton(radio, index)
            grid.addWidget(card, index // 2, index % 2)
            radio.toggled.connect(
                lambda checked, current_key=key: self._on_profile_toggled(
                    current_key, checked
                )
            )
        profile_card.body.addLayout(grid)

        # --- Ajustes personalizados ------------------------------------------
        self.custom_panel = QFrame()
        self.custom_panel.setObjectName("subPanel")
        self.custom_panel.setAttribute(
            Qt.WidgetAttribute.WA_StyledBackground, True
        )
        custom_layout = QVBoxLayout(self.custom_panel)
        custom_layout.setContentsMargins(16, 13, 16, 14)
        custom_layout.setSpacing(10)

        self.dpi_slider = QSlider(Qt.Orientation.Horizontal)
        self.dpi_slider.setRange(72, 300)
        self.dpi_slider.setValue(120)
        self.dpi_slider.setPageStep(10)
        self.dpi_value = QLabel("120 ppp")
        self.dpi_value.setObjectName("sliderValue")
        self.dpi_value.setFixedWidth(76)
        self.dpi_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.dpi_slider.valueChanged.connect(self._on_custom_changed)
        custom_layout.addLayout(
            self._slider_row("Resolución", self.dpi_slider, self.dpi_value)
        )

        self.quality_slider = QSlider(Qt.Orientation.Horizontal)
        self.quality_slider.setRange(20, 95)
        self.quality_slider.setValue(65)
        self.quality_slider.setPageStep(5)
        self.quality_value = QLabel("65 / 100")
        self.quality_value.setObjectName("sliderValue")
        self.quality_value.setFixedWidth(76)
        self.quality_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.quality_slider.valueChanged.connect(self._on_custom_changed)
        custom_layout.addLayout(
            self._slider_row("Calidad JPEG", self.quality_slider, self.quality_value)
        )
        custom_layout.addWidget(
            label(
                "Más resolución y calidad significan más detalle, pero también más peso.",
                object_name="helper",
                wrap=True,
            )
        )
        self.grayscale_check = QCheckBox("Convertir el documento a escala de grises")
        self.grayscale_check.toggled.connect(self._on_custom_changed)
        custom_layout.addWidget(self.grayscale_check)
        self.custom_panel.hide()
        profile_card.body.addWidget(self.custom_panel)
        profile_card.body.addWidget(
            NoticeBox(
                "La compresión reescribe el archivo. Las firmas digitales que "
                "ya tuviera el PDF dejarán de ser válidas.",
                kind="warning",
            )
        )
        layout.addWidget(profile_card)

        # --- Salida -----------------------------------------------------------
        output_card = Card()
        add_card_heading(
            output_card,
            "Paso 3 · Salida",
            "Guarda el PDF comprimido",
            "El archivo original no se modifica. Si no se puede reducir, se guarda una copia intacta.",
        )
        self.output_field = PathField(
            mode="save_pdf",
            placeholder="Ruta del PDF comprimido",
            dialog_title="Guardar PDF comprimido",
        )
        self.output_field.pathChanged.connect(self._on_output_changed)
        output_card.body.addWidget(self.output_field)
        layout.addWidget(output_card)
        layout.addStretch(1)

        self.scroll_area.setWidget(content)
        root.addWidget(self.scroll_area, 1)

        self.action_bar = ActionBar("Comprimir PDF")
        self.action_bar.button.clicked.connect(self._start_compress)
        root.addWidget(self.action_bar)

        # Selección inicial sin disparar el manejador antes de tiempo.
        self._profile_cards["balanced"].radio.setChecked(True)
        self._apply_profile_styles()
        self._update_action_state()

    @staticmethod
    def _slider_row(
        title: str, slider: QSlider, value_label: QLabel
    ) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        text = label(title, object_name="fieldLabel")
        text.setFixedWidth(104)
        row.addWidget(text)
        row.addWidget(slider, 1)
        row.addWidget(value_label)
        return row

    # --------------------------------------------------------------- archivo
    def _on_file_selected(self, path: str) -> None:
        self._summary = self.file_field.info()
        self.result_card.clear_result()
        self._auto_output = update_auto_output(
            self.output_field, self._auto_output, path, "_comprimido"
        )
        self._update_action_state()

    def _on_file_cleared(self) -> None:
        self._summary = None
        self.result_card.clear_result()
        self._auto_output = update_auto_output(
            self.output_field, self._auto_output, None, "_comprimido"
        )
        self._update_action_state()

    def _on_output_changed(self, _text: str) -> None:
        self.result_card.clear_result()
        self._update_action_state()

    def _on_profile_toggled(self, key: str, checked: bool) -> None:
        if not checked:
            return
        self._profile_key = key
        self.result_card.clear_result()
        self._apply_profile_styles()
        self.custom_panel.setVisible(key == "custom")
        self._update_action_state()

    def _apply_profile_styles(self) -> None:
        for key, card in self._profile_cards.items():
            card.setProperty("selected", key == self._profile_key)
            card.style().unpolish(card)
            card.style().polish(card)
            card.update()

    def _on_custom_changed(self, *_args) -> None:
        self.dpi_value.setText(f"{self.dpi_slider.value()} ppp")
        self.quality_value.setText(f"{self.quality_slider.value()} / 100")
        self.result_card.clear_result()
        self._update_action_state()

    # --------------------------------------------------------------- acciones
    def _update_action_state(self, *, announce: bool = True) -> None:
        if self._busy:
            self.action_bar.button.setEnabled(False)
            return
        has_input = bool(self.file_field.current_path())
        locked = bool(self._summary and self._summary.locked)
        has_output = bool(self.output_field.text())
        self.action_bar.button.setEnabled(has_input and not locked and has_output)
        if not announce:
            return
        if not has_input:
            self.action_bar.set_status(
                "Elige un PDF para comprimir.", "normal"
            )
        elif locked:
            self.action_bar.set_status(
                "Este PDF está protegido. Quita la contraseña antes de comprimirlo.",
                "warning",
            )
        elif not has_output:
            self.action_bar.set_status(
                "Elige dónde guardar el PDF comprimido.", "warning"
            )
        elif self._profile_key == "custom":
            self.action_bar.set_status(
                f"Ajustes personalizados: {self.dpi_slider.value()} ppp, "
                f"calidad {self.quality_slider.value()}.",
                "normal",
            )
        else:
            self.action_bar.set_status(
                f"Se aplicará el perfil {COMPRESSION_PROFILES[self._profile_key].name}.",
                "normal",
            )

    def _start_compress(self) -> None:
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
        profile = self._profile_key
        kwargs = {}
        if profile == "custom":
            kwargs = {
                "dpi": self.dpi_slider.value(),
                "quality": self.quality_slider.value(),
                "grayscale": self.grayscale_check.isChecked(),
            }
        self._busy = True
        self.result_card.clear_result()
        self.action_bar.set_busy(True, "Comprimiendo…")
        self.action_bar.set_status(
            "Optimizando imágenes y fuentes, espera un momento…", "normal"
        )
        run_task(
            compress_pdf,
            input_path,
            output_text,
            profile,
            on_success=self._compress_done,
            on_error=self._compress_error,
            **kwargs,
        )

    def _compress_done(self, result) -> None:
        self._busy = False
        self.action_bar.set_busy(False)
        saved = int(result.saved_bytes)
        percent = float(result.details.get("percent_saved", 0.0))
        title = "PDF comprimido" if saved > 0 else "No se pudo reducir más"
        badge = None
        if saved > 0:
            badge = f"−{percent:.1f} %".replace(".", ",")
        self.result_card.show_success(
            title,
            f"{result.message}\nGuardado en: {result.output.name}",
            file_path=result.output,
            folder_path=result.output.parent,
            badge=badge,
        )
        self._update_action_state()
        self.action_bar.set_status(
            "Listo. El PDF comprimido se guardó correctamente.", "success"
        )
        QTimer.singleShot(
            0, lambda: self.scroll_area.verticalScrollBar().setValue(0)
        )

    def _compress_error(self, message: str) -> None:
        self._busy = False
        self.action_bar.set_busy(False)
        self.result_card.clear_result()
        self._update_action_state()
        self.action_bar.set_status(
            "No se pudo comprimir. Revisa el mensaje.", "error"
        )
        QMessageBox.warning(self, "No se pudo comprimir", message)
