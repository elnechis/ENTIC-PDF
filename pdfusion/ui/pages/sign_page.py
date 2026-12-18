"""Página para firmar PDF: firma visual dibujada/importada y certificado digital."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ...core import (
    PageRangeError,
    SignatureError,
    normalize_signature_image,
    parse_page_ranges,
    render_page_png,
    sign_pdf_certificate,
    sign_pdf_visual,
)
from ...core.signature_store import (
    clear_saved_signature,
    load_saved_signature,
    save_signature,
)
from ..icons import make_icon
from ..placement_preview import SignaturePlacementWidget
from ..signature_canvas import SignatureCanvas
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


class ColorSwatch(QPushButton):
    def __init__(self, color: str, tooltip: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.color = color
        self.setCheckable(True)
        self.setFixedSize(24, 24)
        self.setToolTip(tooltip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_selected(False)

    def set_selected(self, selected: bool) -> None:
        border = "#0F172A" if selected else "#CBD5E1"
        self.setStyleSheet(
            "QPushButton {"
            f"background-color: {self.color};"
            f"border: 2px solid {border};"
            "border-radius: 12px;"
            "padding: 0px;"
            "}"
            "QPushButton:hover { border-color: #FACC15; }"
        )


class SignPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._page_count = 0
        self._locked = False
        self._current_page = 0
        self._current_file = ""
        self._page_cache: dict[int, QPixmap] = {}
        self._auto_output = ""
        self._signature_png: bytes | None = None
        self._uploaded_raw: bytes | None = None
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
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(32, 20, 32, 18)
        content_layout.setSpacing(16)

        self.result_card = ResultCard()
        content_layout.addWidget(self.result_card)

        # --- Documento y salida ----------------------------------------------
        document_card = Card()
        add_card_heading(
            document_card,
            "Paso 1 · Documento",
            "Elige el PDF y dónde guardarlo",
            "La firma se aplicará solo en las páginas que elijas.",
        )
        self.file_field = PdfFileField()
        self.file_field.fileSelected.connect(self._on_file_selected)
        self.file_field.cleared.connect(self._on_file_cleared)
        document_card.body.addWidget(self.file_field)
        document_card.body.addSpacing(2)
        document_card.body.addWidget(
            label("Guardar como", object_name="fieldLabel")
        )
        self.output_field = PathField(
            mode="save_pdf",
            placeholder="Ruta del PDF firmado",
            dialog_title="Guardar PDF firmado",
        )
        self.output_field.pathChanged.connect(self._on_output_changed)
        document_card.body.addWidget(self.output_field)
        content_layout.addWidget(document_card)

        # --- Firma ------------------------------------------------------------
        signature_card = Card()
        add_card_heading(
            signature_card,
            "Paso 2 · Firma",
            "Crea tu firma y colócala en la página",
            "Puedes dibujarla, importar una imagen o usar un certificado digital.",
        )
        self.tabs = QTabWidget()
        self.tabs.setObjectName("signTabs")
        self.tabs.setDocumentMode(True)
        self.tabs.addTab(self._build_visual_tab(), "Firma visual")
        self.tabs.addTab(self._build_certificate_tab(), "Certificado digital")
        self.tabs.currentChanged.connect(self._on_tab_changed)
        signature_card.body.addWidget(self.tabs)
        content_layout.addWidget(signature_card)
        content_layout.addStretch(1)

        self.scroll_area.setWidget(content)
        root.addWidget(self.scroll_area, 1)

        self.action_bar = ActionBar("Firmar y guardar")
        self.action_bar.button.clicked.connect(self._start_sign)
        root.addWidget(self.action_bar)

        self._load_saved_signature()
        self._update_page_controls()
        self._update_zoom_controls()
        self._update_selection_hint()
        self._update_action_state()

    # ----------------------------------------------------------- pestaña 1
    def _build_visual_tab(self) -> QWidget:
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(18)

        # Columna izquierda: estudio de firma
        left = QWidget()
        left.setFixedWidth(312)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)
        left_layout.addWidget(
            label("Dibuja o importa tu firma", object_name="fieldLabel")
        )
        self.canvas = SignatureCanvas()
        self.canvas.changed.connect(self._on_canvas_changed)
        left_layout.addWidget(self.canvas)

        color_row = QHBoxLayout()
        color_row.setContentsMargins(0, 2, 0, 0)
        color_row.setSpacing(8)
        color_row.addWidget(label("Color", object_name="helper"))
        self.color_group = QButtonGroup(self)
        self.color_group.setExclusive(True)
        self.color_swatches: list[ColorSwatch] = []
        for index, (color, tooltip) in enumerate(
            (
                ("#0F172A", "Tinta negra"),
                ("#1D4ED8", "Tinta azul"),
                ("#B91C1C", "Tinta roja"),
            )
        ):
            swatch = ColorSwatch(color, tooltip)
            self.color_group.addButton(swatch, index)
            self.color_swatches.append(swatch)
            color_row.addWidget(swatch)
        self.color_swatches[0].setChecked(True)
        self.color_swatches[0].set_selected(True)
        self.color_group.buttonClicked.connect(self._on_color_clicked)
        color_row.addStretch(1)
        left_layout.addLayout(color_row)

        thickness_row = QHBoxLayout()
        thickness_row.setContentsMargins(0, 0, 0, 0)
        thickness_row.setSpacing(8)
        thickness_row.addWidget(label("Grosor", object_name="helper"))
        self.pen_slider = QSlider(Qt.Orientation.Horizontal)
        self.pen_slider.setRange(2, 10)
        self.pen_slider.setValue(4)
        self.pen_slider.setFixedWidth(118)
        self.pen_value = QLabel("4 px")
        self.pen_value.setObjectName("sliderValue")
        self.pen_value.setFixedWidth(40)
        self.pen_slider.valueChanged.connect(self._on_pen_changed)
        thickness_row.addWidget(self.pen_slider)
        thickness_row.addWidget(self.pen_value)
        thickness_row.addStretch(1)
        left_layout.addLayout(thickness_row)

        buttons_row = QHBoxLayout()
        buttons_row.setContentsMargins(0, 2, 0, 0)
        buttons_row.setSpacing(8)
        self.clear_signature_button = QPushButton("Limpiar")
        self.clear_signature_button.setObjectName("smallSecondaryButton")
        self.clear_signature_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_signature_button.clicked.connect(self._clear_signature)
        buttons_row.addWidget(self.clear_signature_button)
        self.load_image_button = QPushButton("Usar imagen…")
        self.load_image_button.setObjectName("smallSecondaryButton")
        self.load_image_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.load_image_button.clicked.connect(self._load_signature_image)
        buttons_row.addWidget(self.load_image_button)
        buttons_row.addStretch(1)
        left_layout.addLayout(buttons_row)

        self.remove_white_check = QCheckBox("Quitar fondo claro al importar")
        self.remove_white_check.setChecked(True)
        self.remove_white_check.setEnabled(False)
        self.remove_white_check.setToolTip(
            "Convierte el fondo blanco de una imagen importada en transparente."
        )
        self.remove_white_check.toggled.connect(self._on_remove_white_toggled)
        left_layout.addWidget(self.remove_white_check)

        self.remember_check = QCheckBox("Recordar mi firma en este equipo")
        self.remember_check.toggled.connect(self._on_remember_toggled)
        left_layout.addWidget(self.remember_check)
        left_layout.addWidget(
            label(
                "Se guarda solo en este equipo; puedes desactivarlo cuando quieras.",
                object_name="helper",
                wrap=True,
            )
        )
        left_layout.addStretch(1)
        layout.addWidget(left)

        # Columna derecha: vista previa y colocación
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(8)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(6)
        header_row.addWidget(label("Vista previa de la página", object_name="fieldLabel"))
        header_row.addStretch(1)
        self.prev_button = QPushButton()
        self.prev_button.setObjectName("iconButton")
        self.prev_button.setIcon(make_icon("chevron-left", "#475569", size=18))
        self.prev_button.setIconSize(QSize(18, 18))
        self.prev_button.setFixedSize(30, 30)
        self.prev_button.setToolTip("Página anterior")
        self.prev_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.prev_button.clicked.connect(self._previous_page)
        header_row.addWidget(self.prev_button)
        self.page_label = label("Página —", object_name="helper")
        self.page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.page_label.setMinimumWidth(92)
        header_row.addWidget(self.page_label)
        self.next_button = QPushButton()
        self.next_button.setObjectName("iconButton")
        self.next_button.setIcon(make_icon("chevron-right", "#475569", size=18))
        self.next_button.setIconSize(QSize(18, 18))
        self.next_button.setFixedSize(30, 30)
        self.next_button.setToolTip("Página siguiente")
        self.next_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.next_button.clicked.connect(self._next_page)
        header_row.addWidget(self.next_button)
        right_layout.addLayout(header_row)

        zoom_row = QHBoxLayout()
        zoom_row.setContentsMargins(0, 0, 0, 0)
        zoom_row.setSpacing(4)
        zoom_row.addWidget(label("Zoom", object_name="helper"))
        zoom_row.addSpacing(2)
        self.zoom_out_button = QPushButton()
        self.zoom_out_button.setObjectName("iconButton")
        self.zoom_out_button.setIcon(make_icon("minus", "#475569", size=16))
        self.zoom_out_button.setIconSize(QSize(16, 16))
        self.zoom_out_button.setFixedSize(28, 28)
        self.zoom_out_button.setToolTip(
            "Alejar la vista (Ctrl + rueda del ratón o tecla -)"
        )
        self.zoom_out_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.zoom_out_button.clicked.connect(self._zoom_out)
        zoom_row.addWidget(self.zoom_out_button)
        self.zoom_value_label = QLabel("100 %")
        self.zoom_value_label.setObjectName("sliderValue")
        self.zoom_value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.zoom_value_label.setFixedWidth(48)
        self.zoom_value_label.setToolTip(
            "Nivel de zoom respecto al ajuste a la vista"
        )
        zoom_row.addWidget(self.zoom_value_label)
        self.zoom_in_button = QPushButton()
        self.zoom_in_button.setObjectName("iconButton")
        self.zoom_in_button.setIcon(make_icon("plus", "#475569", size=16))
        self.zoom_in_button.setIconSize(QSize(16, 16))
        self.zoom_in_button.setFixedSize(28, 28)
        self.zoom_in_button.setToolTip(
            "Acercar la vista (Ctrl + rueda del ratón o tecla +)"
        )
        self.zoom_in_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.zoom_in_button.clicked.connect(self._zoom_in)
        zoom_row.addWidget(self.zoom_in_button)
        self.zoom_fit_button = QPushButton("Ajustar")
        self.zoom_fit_button.setObjectName("smallSecondaryButton")
        self.zoom_fit_button.setToolTip(
            "Ajustar la página a la vista (100 %; Ctrl + 0)"
        )
        self.zoom_fit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.zoom_fit_button.clicked.connect(self._reset_zoom)
        zoom_row.addWidget(self.zoom_fit_button)
        zoom_row.addStretch(1)
        right_layout.addLayout(zoom_row)

        self.placement = SignaturePlacementWidget()
        self.placement.setToolTip(
            "Usa los botones de zoom o Ctrl + rueda del ratón. "
            "Con la vista ampliada, arrastra el documento para moverte "
            "y arrastra la firma para colocarla."
        )
        self.placement.zoomChanged.connect(self._on_zoom_changed)
        right_layout.addWidget(self.placement, 1)

        self.selection_hint = label("", object_name="helper", wrap=True)
        right_layout.addWidget(self.selection_hint)

        size_row = QHBoxLayout()
        size_row.setContentsMargins(0, 0, 0, 0)
        size_row.setSpacing(8)
        size_label = label("Tamaño", object_name="fieldLabel")
        size_label.setFixedWidth(92)
        size_row.addWidget(size_label)
        self.size_slider = QSlider(Qt.Orientation.Horizontal)
        self.size_slider.setRange(10, 60)
        self.size_slider.setValue(28)
        self.size_slider.setPageStep(2)
        self.size_value = QLabel("28 %")
        self.size_value.setObjectName("sliderValue")
        self.size_value.setFixedWidth(48)
        self.size_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.size_slider.valueChanged.connect(self._on_size_changed)
        size_row.addWidget(self.size_slider, 1)
        size_row.addWidget(self.size_value)
        right_layout.addLayout(size_row)

        apply_row = QHBoxLayout()
        apply_row.setContentsMargins(0, 0, 0, 0)
        apply_row.setSpacing(8)
        apply_label = label("Aplicar a", object_name="fieldLabel")
        apply_label.setFixedWidth(92)
        apply_row.addWidget(apply_label)
        self.apply_combo = QComboBox()
        self.apply_combo.addItem("Última página", "last")
        self.apply_combo.addItem("Página actual", "current")
        self.apply_combo.addItem("Todas las páginas", "all")
        self.apply_combo.addItem("Páginas específicas", "custom")
        self.apply_combo.currentIndexChanged.connect(self._on_apply_changed)
        apply_row.addWidget(self.apply_combo, 1)
        self.range_edit = QLineEdit()
        self.range_edit.setPlaceholderText("Ej.: 1, 3-5")
        self.range_edit.setClearButtonEnabled(True)
        self.range_edit.setFixedWidth(144)
        self.range_edit.hide()
        self.range_edit.textChanged.connect(self._on_range_spec_changed)
        apply_row.addWidget(self.range_edit)
        right_layout.addLayout(apply_row)

        layout.addWidget(right, 1)
        return tab

    # ----------------------------------------------------------- pestaña 2
    def _build_certificate_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(
            NoticeBox(
                "Firma criptográfica PAdES con tu certificado. La confianza del "
                "certificado depende de que haya sido emitido por una entidad "
                "reconocida por quien recibe el documento.",
                kind="info",
            )
        )

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(10)
        grid.setColumnStretch(1, 1)

        self.cert_field = PathField(
            mode="open",
            placeholder="Ruta de tu certificado .pfx o .p12",
            dialog_title="Seleccionar certificado digital",
            file_filter="Certificados PKCS#12 (*.pfx *.p12);;Todos los archivos (*)",
        )
        self.cert_field.pathChanged.connect(self._on_cert_changed)
        self._add_form_row(grid, 0, "Certificado (.pfx o .p12)", self.cert_field)

        self.cert_password = PasswordField("Contraseña del certificado")
        self.cert_password.textChanged.connect(self._on_cert_aux_changed)
        self._add_form_row(grid, 1, "Contraseña del certificado", self.cert_password)

        self.signer_name_edit = QLineEdit()
        self.signer_name_edit.setPlaceholderText("Ej.: Ana Pérez")
        self.signer_name_edit.textChanged.connect(self._on_cert_aux_changed)
        self._add_form_row(grid, 2, "Nombre visible (opcional)", self.signer_name_edit)

        self.reason_edit = QLineEdit()
        self.reason_edit.setPlaceholderText("Ej.: Aprobación del contrato")
        self.reason_edit.textChanged.connect(self._on_cert_aux_changed)
        self._add_form_row(grid, 3, "Motivo (opcional)", self.reason_edit)
        layout.addLayout(grid)

        visible_row = QHBoxLayout()
        visible_row.setContentsMargins(0, 4, 0, 0)
        visible_row.setSpacing(10)
        self.visible_check = QCheckBox("Mostrar sello visible en el PDF")
        self.visible_check.setChecked(True)
        self.visible_check.toggled.connect(self._on_cert_visibility_changed)
        visible_row.addWidget(self.visible_check)
        visible_row.addSpacing(18)
        visible_row.addWidget(label("Página del sello", object_name="fieldLabel"))
        self.cert_page_spin = QSpinBox()
        self.cert_page_spin.setRange(1, 1)
        self.cert_page_spin.setValue(1)
        self.cert_page_spin.setFixedWidth(74)
        self.cert_page_spin.valueChanged.connect(self._on_cert_aux_changed)
        visible_row.addWidget(self.cert_page_spin)
        visible_row.addStretch(1)
        layout.addLayout(visible_row)

        layout.addWidget(
            label(
                "El sello visible muestra el nombre y la fecha. La firma digital "
                "sigue siendo válida aunque elijas no mostrarlo.",
                object_name="helper",
                wrap=True,
            )
        )
        layout.addStretch(1)
        return tab

    @staticmethod
    def _add_form_row(
        grid: QGridLayout, row: int, text: str, widget: QWidget
    ) -> None:
        field_label = label(text, object_name="fieldLabel")
        field_label.setMinimumWidth(180)
        field_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        grid.addWidget(field_label, row, 0)
        grid.addWidget(widget, row, 1)

    # ----------------------------------------------------- firma / lienzo
    def _on_color_clicked(self, clicked_button) -> None:
        for swatch in self.color_swatches:
            swatch.set_selected(swatch is clicked_button)
        if isinstance(clicked_button, ColorSwatch):
            self.canvas.set_pen_color(clicked_button.color)

    def _on_pen_changed(self, value: int) -> None:
        self.pen_value.setText(f"{value} px")
        self.canvas.set_pen_width(float(value))

    def _on_size_changed(self, value: int) -> None:
        self.size_value.setText(f"{value} %")
        self.placement.set_width_ratio(value / 100.0)
        self.result_card.clear_result()

    # ----------------------------------------------------------------- zoom
    def _zoom_in(self) -> None:
        self.placement.zoom_in()

    def _zoom_out(self) -> None:
        self.placement.zoom_out()

    def _reset_zoom(self) -> None:
        self.placement.reset_zoom()

    def _on_zoom_changed(self, _zoom: float) -> None:
        self._update_zoom_controls()

    def _update_zoom_controls(self) -> None:
        has_page = self.placement.has_page()
        self.zoom_in_button.setEnabled(has_page and self.placement.can_zoom_in())
        self.zoom_out_button.setEnabled(has_page and self.placement.can_zoom_out())
        self.zoom_fit_button.setEnabled(has_page and self.placement.can_zoom_out())
        percent = int(round(self.placement.zoom_factor() * 100))
        self.zoom_value_label.setText(f"{percent} %")

    def _set_preview_pixmap(self, pixmap: QPixmap | None) -> None:
        self.placement.set_page_pixmap(pixmap)
        self._update_zoom_controls()

    def _on_canvas_changed(self) -> None:
        self.result_card.clear_result()
        raw = self.canvas.export_png()
        if raw is None:
            self._signature_png = None
            self._uploaded_raw = None
            self.placement.set_signature_pixmap(None)
            self.remove_white_check.setEnabled(False)
        else:
            try:
                normalized = normalize_signature_image(raw, remove_white=False)
            except SignatureError:
                self._signature_png = None
                self.placement.set_signature_pixmap(None)
            else:
                self._signature_png = normalized
                image = QImage()
                image.loadFromData(normalized, "PNG")
                if image.isNull():
                    self._signature_png = None
                    self.placement.set_signature_pixmap(None)
                else:
                    self.placement.set_signature_pixmap(QPixmap.fromImage(image))
                if not self.canvas.is_image_mode():
                    self._uploaded_raw = None
                self.remove_white_check.setEnabled(self._uploaded_raw is not None)
        self._update_selection_hint()
        self._update_action_state()

    def _clear_signature(self) -> None:
        self._uploaded_raw = None
        self.canvas.clear()

    def _load_signature_image(self) -> None:
        path, _selected = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen de firma",
            "",
            "Imágenes (*.png *.jpg *.jpeg *.webp *.bmp);;Todos los archivos (*)",
        )
        if not path:
            return
        try:
            raw = Path(path).read_bytes()
        except OSError as exc:
            QMessageBox.warning(
                self,
                "No se pudo leer la imagen",
                f"No se pudo abrir el archivo seleccionado.\n\n{exc}",
            )
            return
        self._uploaded_raw = raw
        self._apply_uploaded_image()

    def _apply_uploaded_image(self) -> None:
        if self._uploaded_raw is None:
            return
        try:
            normalized = normalize_signature_image(
                self._uploaded_raw,
                remove_white=self.remove_white_check.isChecked(),
            )
        except SignatureError as exc:
            QMessageBox.warning(self, "Imagen de firma no válida", str(exc))
            return
        if not self.canvas.set_image_png(normalized):
            QMessageBox.warning(
                self,
                "Imagen de firma no válida",
                "No se pudo interpretar la imagen seleccionada.",
            )

    def _on_remove_white_toggled(self, _checked: bool) -> None:
        if self._uploaded_raw is not None and self.canvas.is_image_mode():
            self._apply_uploaded_image()

    def _on_remember_toggled(self, checked: bool) -> None:
        if checked:
            if self._signature_png:
                save_signature(self._signature_png)
        else:
            clear_saved_signature()

    def _load_saved_signature(self) -> None:
        saved = load_saved_signature()
        if not saved:
            return
        try:
            normalized = normalize_signature_image(saved, remove_white=False)
        except SignatureError:
            return
        if self.canvas.set_image_png(normalized):
            self.remember_check.blockSignals(True)
            self.remember_check.setChecked(True)
            self.remember_check.blockSignals(False)

    # ------------------------------------------------------------ páginas
    def _visual_pages(self, *, validate: bool = False) -> list[int] | None:
        if not self._current_file or self._locked or self._page_count <= 0:
            return None
        data = self.apply_combo.currentData()
        if data == "last":
            return [self._page_count - 1]
        if data == "current":
            return [min(self._current_page, self._page_count - 1)]
        if data == "all":
            return list(range(self._page_count))
        spec = self.range_edit.text().strip()
        try:
            groups = parse_page_ranges(spec, self._page_count)
        except PageRangeError:
            if validate:
                raise
            return None
        return [page for group in groups for page in group.pages]

    def _update_selection_hint(self) -> None:
        if not self._current_file:
            self.selection_hint.setText(
                "Elige un PDF para ver sus páginas y colocar la firma."
            )
            return
        if self._locked:
            self.selection_hint.setText(
                "Este PDF está protegido: quita la contraseña antes de firmarlo."
            )
            return
        try:
            pages = self._visual_pages(validate=True)
        except PageRangeError as exc:
            self.selection_hint.setText(str(exc))
            return
        count = len(pages or [])
        if count == 0:
            self.selection_hint.setText("Selecciona al menos una página para firmar.")
        elif count == 1:
            index = (pages or [0])[0]
            self.selection_hint.setText(
                f"Se aplicará en 1 página (página {index + 1})."
            )
        else:
            self.selection_hint.setText(f"Se aplicará en {count} páginas.")

    def _update_page_controls(self) -> None:
        has_pages = self._page_count > 0 and not self._locked
        if has_pages:
            self.page_label.setText(
                f"Página {self._current_page + 1} de {self._page_count}"
            )
        else:
            self.page_label.setText("Página —")
        self.prev_button.setEnabled(has_pages and self._current_page > 0)
        self.next_button.setEnabled(
            has_pages and self._current_page < self._page_count - 1
        )
        self.apply_combo.setEnabled(has_pages)
        self.range_edit.setEnabled(has_pages)
        self.size_slider.setEnabled(True)
        self.cert_page_spin.setRange(1, max(1, self._page_count))
        self.cert_page_spin.setEnabled(
            has_pages and self.visible_check.isChecked()
        )

    def _render_preview(self) -> None:
        if (
            not self._current_file
            or self._locked
            or self._page_count <= 0
        ):
            self._set_preview_pixmap(None)
            return
        cached = self._page_cache.get(self._current_page)
        if cached is not None:
            self._set_preview_pixmap(cached)
            return
        try:
            png = render_page_png(
                self._current_file, self._current_page, target_width=1500
            )
        except Exception:
            self._set_preview_pixmap(None)
            self.action_bar.set_status(
                "No se pudo mostrar la vista previa de la página.", "warning"
            )
            return
        image = QImage.fromData(png, "PNG")
        if image.isNull():
            self._set_preview_pixmap(None)
            self.action_bar.set_status(
                "No se pudo mostrar la vista previa de la página.", "warning"
            )
            return
        if len(self._page_cache) >= 6:
            self._page_cache.clear()
        pixmap = QPixmap.fromImage(image)
        self._page_cache[self._current_page] = pixmap
        self._set_preview_pixmap(pixmap)

    def _previous_page(self) -> None:
        if self._current_page > 0 and not self._locked:
            self._current_page -= 1
            self._update_page_controls()
            self._render_preview()
            self.result_card.clear_result()
            self._update_selection_hint()
            self._update_action_state()

    def _next_page(self) -> None:
        if self._current_page < self._page_count - 1 and not self._locked:
            self._current_page += 1
            self._update_page_controls()
            self._render_preview()
            self.result_card.clear_result()
            self._update_selection_hint()
            self._update_action_state()

    def _on_apply_changed(self, _index: int) -> None:
        is_custom = self.apply_combo.currentData() == "custom"
        self.range_edit.setVisible(is_custom)
        self.result_card.clear_result()
        self._update_selection_hint()
        self._update_action_state()

    def _on_range_spec_changed(self, _text: str) -> None:
        self.result_card.clear_result()
        self._update_selection_hint()
        self._update_action_state()

    # ------------------------------------------------------------- archivo
    def _on_file_selected(self, path: str) -> None:
        info = self.file_field.info()
        self.result_card.clear_result()
        self._locked = bool(info and info.locked)
        self._page_count = info.pages if info and not info.locked else 0
        self._current_file = path
        self._current_page = max(self._page_count - 1, 0)
        self._page_cache.clear()
        self.apply_combo.blockSignals(True)
        self.apply_combo.setCurrentIndex(0)
        self.apply_combo.blockSignals(False)
        self.range_edit.clear()
        self.range_edit.hide()
        self._auto_output = update_auto_output(
            self.output_field, self._auto_output, path, "_firmado"
        )
        if self._page_count > 0:
            self.cert_page_spin.blockSignals(True)
            self.cert_page_spin.setRange(1, self._page_count)
            self.cert_page_spin.setValue(self._page_count)
            self.cert_page_spin.blockSignals(False)
        self._update_page_controls()
        self._render_preview()
        self._update_selection_hint()
        self._update_action_state()

    def _on_file_cleared(self) -> None:
        self.result_card.clear_result()
        self._locked = False
        self._page_count = 0
        self._current_file = ""
        self._current_page = 0
        self._page_cache.clear()
        self.apply_combo.blockSignals(True)
        self.apply_combo.setCurrentIndex(0)
        self.apply_combo.blockSignals(False)
        self.range_edit.clear()
        self.range_edit.hide()
        self._auto_output = update_auto_output(
            self.output_field, self._auto_output, None, "_firmado"
        )
        self.cert_page_spin.blockSignals(True)
        self.cert_page_spin.setRange(1, 1)
        self.cert_page_spin.setValue(1)
        self.cert_page_spin.blockSignals(False)
        self._update_page_controls()
        self._set_preview_pixmap(None)
        self._update_selection_hint()
        self._update_action_state()

    def _on_output_changed(self, _text: str) -> None:
        self.result_card.clear_result()
        self._update_action_state()

    # ------------------------------------------------------ certificado
    def _on_cert_changed(self, _text: str) -> None:
        self.result_card.clear_result()
        self._update_action_state()

    def _on_cert_aux_changed(self, *_args) -> None:
        self.result_card.clear_result()
        self._update_action_state()

    def _on_cert_visibility_changed(self, checked: bool) -> None:
        self.cert_page_spin.setEnabled(
            checked and self._page_count > 0 and not self._locked
        )
        self.result_card.clear_result()
        self._update_action_state()

    def _on_tab_changed(self, _index: int) -> None:
        self.result_card.clear_result()
        self._update_selection_hint()
        self._update_action_state()

    # ------------------------------------------------------------- acciones
    def _update_action_state(self, *, announce: bool = True) -> None:
        if self._busy:
            self.action_bar.button.setEnabled(False)
            return
        has_input = bool(self.file_field.current_path())
        has_output = bool(self.output_field.text())
        visual_tab = self.tabs.currentIndex() == 0
        pages: list[int] | None = None
        page_error = ""

        if visual_tab:
            has_method = self._signature_png is not None
            if has_input and not self._locked:
                try:
                    pages = self._visual_pages(validate=True)
                except PageRangeError as exc:
                    page_error = str(exc)
                    pages = None
            pages_ok = bool(pages)
        else:
            has_method = bool(self.cert_field.text().strip())
            pages_ok = True

        enabled = (
            has_input
            and not self._locked
            and has_output
            and has_method
            and pages_ok
        )
        self.action_bar.button.setEnabled(enabled)
        if not announce:
            return
        if not has_input:
            self.action_bar.set_status("Elige un PDF para firmar.", "normal")
        elif self._locked:
            self.action_bar.set_status(
                "Este PDF está protegido. Quita la contraseña antes de firmarlo.",
                "warning",
            )
        elif not has_output:
            self.action_bar.set_status(
                "Elige dónde guardar el PDF firmado.", "warning"
            )
        elif visual_tab and not has_method:
            self.action_bar.set_status(
                "Dibuja tu firma o importa una imagen para continuar.", "warning"
            )
        elif visual_tab and not pages_ok:
            self.action_bar.set_status(
                page_error or "Escribe las páginas en las que quieres firmar.",
                "warning",
            )
        elif visual_tab:
            count = len(pages or [])
            self.action_bar.set_status(
                f"Se aplicará la firma visual en "
                f"{'1 página' if count == 1 else f'{count} páginas'}.",
                "normal",
            )
        elif not has_method:
            self.action_bar.set_status(
                "Elige tu certificado digital .pfx o .p12.", "warning"
            )
        else:
            self.action_bar.set_status(
                "Se aplicará la firma digital con tu certificado.", "normal"
            )

    def _start_sign(self) -> None:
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

        if self.tabs.currentIndex() == 0:
            signature = self._signature_png
            if not signature:
                return
            try:
                pages = self._visual_pages(validate=True)
            except PageRangeError as exc:
                QMessageBox.warning(self, "Páginas no válidas", str(exc))
                return
            if not pages:
                return
            if not confirm_invalidates_signatures(self, [input_path]):
                return
            self._busy = True
            self.result_card.clear_result()
            self.action_bar.set_busy(True, "Firmando…")
            self.action_bar.set_status(
                "Aplicando la firma en el documento…", "normal"
            )
            placement = self.placement.placement()
            run_task(
                sign_pdf_visual,
                input_path,
                output_text,
                signature,
                pages=pages,
                placement=placement,
                on_success=self._sign_done,
                on_error=self._sign_error,
            )
        else:
            certificate = self.cert_field.text().strip()
            if not certificate:
                return
            visible = self.visible_check.isChecked()
            page_index = self.cert_page_spin.value() - 1
            self._busy = True
            self.result_card.clear_result()
            self.action_bar.set_busy(True, "Firmando…")
            self.action_bar.set_status(
                "Creando la firma digital, espera un momento…", "normal"
            )
            run_task(
                sign_pdf_certificate,
                input_path,
                output_text,
                certificate,
                self.cert_password.text(),
                signer_name=self.signer_name_edit.text().strip() or None,
                reason=self.reason_edit.text().strip() or None,
                page_index=page_index,
                visible=visible,
                on_success=self._sign_done,
                on_error=self._sign_error,
            )

    def _sign_done(self, result) -> None:
        self._busy = False
        self.action_bar.set_busy(False)
        is_certificate = "field_name" in result.details
        if is_certificate:
            title = "Firma digital aplicada"
            badge = "PAdES"
        else:
            title = "PDF firmado correctamente"
            badge = "Firma visual"
            if self.remember_check.isChecked() and self._signature_png:
                save_signature(self._signature_png)
            else:
                clear_saved_signature()
        self.result_card.show_success(
            title,
            f"{result.message}\nGuardado en: {result.output.name}",
            file_path=result.output,
            folder_path=result.output.parent,
            badge=badge,
        )
        self._update_action_state()
        self.action_bar.set_status(
            "Listo. El PDF firmado se guardó correctamente.", "success"
        )
        QTimer.singleShot(
            0, lambda: self.scroll_area.verticalScrollBar().setValue(0)
        )

    def _sign_error(self, message: str) -> None:
        self._busy = False
        self.action_bar.set_busy(False)
        self.result_card.clear_result()
        self._update_action_state()
        self.action_bar.set_status(
            "No se pudo firmar. Revisa el mensaje.", "error"
        )
        QMessageBox.warning(self, "No se pudo firmar", message)
