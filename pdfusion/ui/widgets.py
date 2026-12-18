"""Componentes reutilizables de la interfaz."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from ..core import PdfInfo, PdfFusionError, get_pdf_info, human_size
from .icons import badge_pixmap, icon_pixmap


def label(
    text: str = "",
    *,
    object_name: str | None = None,
    wrap: bool = False,
    parent: QWidget | None = None,
) -> QLabel:
    widget = QLabel(text, parent)
    if object_name:
        widget.setObjectName(object_name)
    widget.setWordWrap(wrap)
    if wrap:
        widget.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return widget


class Card(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(24, 21, 24, 22)
        self.body.setSpacing(12)


def add_card_heading(
    card: Card, eyebrow: str, title: str, helper: str | None = None
) -> None:
    header = QVBoxLayout()
    header.setContentsMargins(0, 0, 0, 0)
    header.setSpacing(4)
    header.addWidget(label(eyebrow.upper(), object_name="eyebrow"))
    title_label = label(title, object_name="cardTitle", wrap=True)
    header.addWidget(title_label)
    if helper:
        header.addWidget(label(helper, object_name="helper", wrap=True))
    card.body.addLayout(header)
    card.body.addSpacing(2)


class ElidedLabel(QLabel):
    """Etiqueta de una línea que recorta el texto con puntos suspensivos."""

    def __init__(
        self,
        text: str = "",
        *,
        mode: Qt.TextElideMode = Qt.TextElideMode.ElideMiddle,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__("", parent)
        self._full_text = text
        self._elide_mode = mode
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setToolTip(text)
        self._refresh()

    def setFullText(self, text: str) -> None:
        self._full_text = text
        self.setToolTip(text)
        self._refresh()

    def fullText(self) -> str:
        return self._full_text

    def resizeEvent(self, event) -> None:  # noqa: N802 - API de Qt
        super().resizeEvent(event)
        self._refresh()

    def _refresh(self) -> None:
        available = max(0, self.width() - 2)
        if available <= 0:
            text = self._full_text
        else:
            text = self.fontMetrics().elidedText(
                self._full_text, self._elide_mode, available
            )
        super().setText(text)


class NoticeBox(QFrame):
    def __init__(
        self,
        text: str = "",
        *,
        kind: str = "info",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("noteBox" if kind == "warning" else "infoBox")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 14, 10)
        layout.setSpacing(9)
        self._icon = QLabel()
        self._icon.setFixedSize(20, 20)
        self._icon.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.addWidget(self._icon)
        self.label = label(
            text,
            object_name="noteText" if kind == "warning" else "infoText",
            wrap=True,
        )
        layout.addWidget(self.label, 1)
        self._apply_kind(kind)

    def setText(self, text: str) -> None:
        self.label.setText(text)

    def set_kind(self, kind: str) -> None:
        self._apply_kind(kind)
        for widget in (self, self.label):
            widget.style().unpolish(widget)
            widget.style().polish(widget)
        self.update()

    def _apply_kind(self, kind: str) -> None:
        self._kind = kind
        warning = kind == "warning"
        self.setObjectName("noteBox" if warning else "infoBox")
        self.label.setObjectName("noteText" if warning else "infoText")
        color = "#B45309" if warning else "#475569"
        icon_kind = "warning" if warning else "info"
        self._icon.setPixmap(icon_pixmap(icon_kind, color, 18))


class FileDropZone(QFrame):
    """Zona para arrastrar archivos o abrir el diálogo del sistema."""

    filesDropped = Signal(list)

    def __init__(
        self,
        *,
        multiple: bool = False,
        title: str = "Arrastra tu PDF aquí",
        subtitle: str = "o elige un archivo desde tu equipo",
        button_text: str = "Elegir archivo",
        dialog_title: str = "Seleccionar documento PDF",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.multiple = multiple
        self.dialog_title = dialog_title
        self.setObjectName("dropZone")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setAcceptDrops(True)
        self.setMinimumHeight(142)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 15, 18, 15)
        layout.setSpacing(5)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.icon = QLabel()
        self.icon.setPixmap(
            badge_pixmap("file", background="#FEF3C7", foreground="#0F172A", size=42)
        )
        self.icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.icon, 0, Qt.AlignmentFlag.AlignHCenter)

        self.title = label(title, object_name="dropTitle")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title)

        self.subtitle = label(subtitle, object_name="dropSubtitle")
        self.subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.subtitle)

        self.button = QPushButton(button_text)
        self.button.setObjectName("softButton")
        self.button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.button.clicked.connect(self.browse)
        layout.addSpacing(3)
        layout.addWidget(self.button, 0, Qt.AlignmentFlag.AlignHCenter)

        self._active = False

    def _set_active(self, active: bool) -> None:
        if self._active == active:
            return
        self._active = active
        self.setProperty("active", active)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def _local_pdfs(self, mime) -> list[str]:
        if not mime.hasUrls():
            return []
        paths: list[str] = []
        for url in mime.urls():
            if not url.isLocalFile():
                continue
            candidate = Path(url.toLocalFile())
            if candidate.is_file() and candidate.suffix.lower() == ".pdf":
                paths.append(str(candidate))
        return paths

    def dragEnterEvent(self, event) -> None:  # noqa: N802
        if self._local_pdfs(event.mimeData()):
            event.acceptProposedAction()
            self._set_active(True)
        else:
            event.ignore()

    def dragMoveEvent(self, event) -> None:  # noqa: N802
        if self._local_pdfs(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event) -> None:  # noqa: N802
        self._set_active(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event) -> None:  # noqa: N802
        paths = self._local_pdfs(event.mimeData())
        self._set_active(False)
        if not paths:
            event.ignore()
            return
        event.acceptProposedAction()
        self.filesDropped.emit(paths if self.multiple else paths[:1])

    def browse(self) -> None:
        if self.multiple:
            paths, _selected_filter = QFileDialog.getOpenFileNames(
                self,
                self.dialog_title,
                "",
                "Documentos PDF (*.pdf)",
            )
            if paths:
                self.filesDropped.emit(paths)
        else:
            path, _selected_filter = QFileDialog.getOpenFileName(
                self,
                self.dialog_title,
                "",
                "Documentos PDF (*.pdf)",
            )
            if path:
                self.filesDropped.emit([path])


class PdfFileField(QWidget):
    """Selector de un PDF con arrastrar y soltar y ficha de archivo."""

    fileSelected = Signal(str)
    cleared = Signal()
    filesRejected = Signal(str)

    def __init__(
        self,
        *,
        title: str = "Arrastra tu PDF aquí",
        subtitle: str = "o elige un archivo desde tu equipo",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._path = ""
        self._info: PdfInfo | None = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.drop_zone = FileDropZone(title=title, subtitle=subtitle)
        self.drop_zone.filesDropped.connect(self._handle_files)
        layout.addWidget(self.drop_zone)

        self.selected_panel = QFrame()
        self.selected_panel.setObjectName("selectedFile")
        self.selected_panel.setAttribute(
            Qt.WidgetAttribute.WA_StyledBackground, True
        )
        panel_layout = QHBoxLayout(self.selected_panel)
        panel_layout.setContentsMargins(14, 12, 14, 12)
        panel_layout.setSpacing(12)

        self.file_icon = QLabel()
        self.file_icon.setFixedSize(44, 44)
        self.file_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        panel_layout.addWidget(self.file_icon)

        text_column = QVBoxLayout()
        text_column.setContentsMargins(0, 0, 0, 0)
        text_column.setSpacing(3)
        self.name_label = ElidedLabel()
        self.name_label.setObjectName("fileName")
        self.meta_label = label("", object_name="fileMeta")
        text_column.addWidget(self.name_label)
        text_column.addWidget(self.meta_label)
        panel_layout.addLayout(text_column, 1)

        self.change_button = QPushButton("Cambiar")
        self.change_button.setObjectName("smallSecondaryButton")
        self.change_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.change_button.clicked.connect(self.browse)
        panel_layout.addWidget(self.change_button)

        self.clear_button = QPushButton("Quitar")
        self.clear_button.setObjectName("smallGhostButton")
        self.clear_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_button.clicked.connect(self.clear)
        panel_layout.addWidget(self.clear_button)

        self.selected_panel.hide()
        layout.addWidget(self.selected_panel)

    def browse(self) -> None:
        self.drop_zone.browse()

    def _handle_files(self, paths: list[str]) -> None:
        if not paths:
            return
        self.set_path(paths[0])

    def set_path(self, path: str | Path) -> bool:
        candidate = Path(path).expanduser()
        try:
            candidate = candidate.resolve()
            if candidate.suffix.lower() != ".pdf" or not candidate.is_file():
                raise PdfFusionError("Selecciona un archivo con extensión .pdf.")
            info = get_pdf_info(candidate)
        except PdfFusionError as exc:
            self.filesRejected.emit(str(exc))
            QMessageBox.warning(self, "Archivo no válido", str(exc))
            return False

        self._path = str(candidate)
        self._info = info
        self.name_label.setFullText(candidate.name)
        self.name_label.setToolTip(str(candidate))
        if info.locked:
            self.meta_label.setText(
                f"Protegido con contraseña · {human_size(info.file_size)}"
            )
            self.file_icon.setPixmap(
                badge_pixmap(
                    "lock",
                    background="#FFF4E5",
                    foreground="#D97706",
                    size=42,
                    radius=12,
                )
            )
        else:
            self.meta_label.setText(
                f"{info.pages} {'página' if info.pages == 1 else 'páginas'} · "
                f"{human_size(info.file_size)}"
            )
            self.file_icon.setPixmap(
                badge_pixmap(
                    "file",
                    background="#FEF3C7",
                    foreground="#0F172A",
                    size=42,
                    radius=12,
                )
            )
        self.drop_zone.hide()
        self.selected_panel.show()
        self.fileSelected.emit(str(candidate))
        return True

    def clear(self) -> None:
        if not self._path:
            return
        self._path = ""
        self._info = None
        self.selected_panel.hide()
        self.drop_zone.show()
        self.cleared.emit()

    def current_path(self) -> str:
        return self._path

    def info(self) -> PdfInfo | None:
        return self._info

    def setEnabled(self, enabled: bool) -> None:  # noqa: N802
        super().setEnabled(enabled)


class PathField(QWidget):
    """Campo de ruta con diálogo nativo para archivo o carpeta."""

    pathChanged = Signal(str)

    def __init__(
        self,
        *,
        mode: str = "save_pdf",
        placeholder: str = "",
        dialog_title: str = "Seleccionar archivo",
        file_filter: str = "Documento PDF (*.pdf)",
        default_dir: str | Path = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.mode = mode
        self.dialog_title = dialog_title
        self.file_filter = file_filter
        self.default_dir = str(default_dir)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(placeholder)
        self.edit.setClearButtonEnabled(mode != "folder")
        self.edit.textChanged.connect(self.pathChanged.emit)
        layout.addWidget(self.edit, 1)
        self.button = QPushButton("Examinar…")
        self.button.setObjectName("secondaryButton")
        self.button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.button.clicked.connect(self.browse)
        layout.addWidget(self.button)

    def browse(self) -> None:
        current = self.edit.text().strip()
        start = current or self.default_dir
        if self.mode == "folder":
            if start and not Path(start).is_dir():
                start = str(Path(start).parent)
            folder = QFileDialog.getExistingDirectory(
                self, self.dialog_title, start
            )
            if folder:
                self.edit.setText(folder)
        elif self.mode == "open":
            path, _selected = QFileDialog.getOpenFileName(
                self, self.dialog_title, start, self.file_filter
            )
            if path:
                self.edit.setText(path)
        else:
            path, _selected = QFileDialog.getSaveFileName(
                self,
                self.dialog_title,
                start,
                self.file_filter,
                options=QFileDialog.Option.DontConfirmOverwrite,
            )
            if path:
                if not path.lower().endswith(".pdf"):
                    path += ".pdf"
                self.edit.setText(path)

    def setText(self, text: str) -> None:  # noqa: N802
        self.edit.setText(text)

    def text(self) -> str:
        return self.edit.text().strip()

    def setPlaceholderText(self, text: str) -> None:  # noqa: N802
        self.edit.setPlaceholderText(text)


class PasswordField(QWidget):
    textChanged = Signal(str)

    def __init__(
        self, placeholder: str = "Contraseña del PDF", parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.edit = QLineEdit()
        self.edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.edit.setPlaceholderText(placeholder)
        self.edit.setClearButtonEnabled(False)
        self.edit.textChanged.connect(self.textChanged.emit)
        layout.addWidget(self.edit, 1)
        self.toggle_button = QPushButton("Mostrar")
        self.toggle_button.setObjectName("ghostButton")
        self.toggle_button.setFixedWidth(86)
        self.toggle_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_button.clicked.connect(self._toggle)
        layout.addWidget(self.toggle_button)

    def _toggle(self) -> None:
        if self.edit.echoMode() == QLineEdit.EchoMode.Password:
            self.edit.setEchoMode(QLineEdit.EchoMode.Normal)
            self.toggle_button.setText("Ocultar")
        else:
            self.edit.setEchoMode(QLineEdit.EchoMode.Password)
            self.toggle_button.setText("Mostrar")

    def text(self) -> str:
        return self.edit.text()

    def clear(self) -> None:
        self.edit.clear()


class ActionBar(QFrame):
    def __init__(self, button_text: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("actionBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(32, 12, 32, 14)
        layout.setSpacing(16)
        self.status_label = QLabel("")
        self.status_label.setObjectName("footerStatus")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label, 1)
        self.button = QPushButton(button_text)
        self.button.setObjectName("primaryButton")
        self.button.setMinimumWidth(186)
        self.button.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.button, 0, Qt.AlignmentFlag.AlignVCenter)
        self._idle_text = button_text
        self._busy = False

    def set_status(self, text: str, state: str = "normal") -> None:
        self.status_label.setText(text)
        if self.status_label.property("state") != state:
            self.status_label.setProperty("state", state)
            self.status_label.style().unpolish(self.status_label)
            self.status_label.style().polish(self.status_label)
            self.status_label.update()

    def set_busy(self, busy: bool, text: str = "Procesando…") -> None:
        self._busy = busy
        if busy:
            self.button.setText(text)
            self.button.setEnabled(False)
        else:
            self.button.setText(self._idle_text)
            self.set_status("", "normal")

    def is_busy(self) -> bool:
        return self._busy


class ResultCard(QFrame):
    """Tarjeta verde de confirmación con accesos directos al resultado."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("resultCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(16, 14, 16, 14)
        outer.setSpacing(12)

        self.icon = QLabel()
        self.icon.setPixmap(
            badge_pixmap(
                "check",
                background="#10B981",
                foreground="#0F172A",
                size=42,
                radius=21,
            )
        )
        self.icon.setFixedSize(42, 42)
        outer.addWidget(self.icon, 0, Qt.AlignmentFlag.AlignTop)

        text_column = QVBoxLayout()
        text_column.setContentsMargins(0, 0, 0, 0)
        text_column.setSpacing(4)
        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        title_row.setSpacing(8)
        self.title_label = label("", object_name="resultTitle", wrap=True)
        title_row.addWidget(self.title_label, 0)
        self.badge_label = label("", object_name="resultBadge")
        self.badge_label.hide()
        title_row.addWidget(self.badge_label, 0)
        title_row.addStretch(1)
        text_column.addLayout(title_row)
        self.detail_label = label("", object_name="resultDetail", wrap=True)
        text_column.addWidget(self.detail_label)
        outer.addLayout(text_column, 1)

        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(8)
        self.open_file_button = QPushButton("Abrir PDF")
        self.open_file_button.setObjectName("successButton")
        self.open_file_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_file_button.clicked.connect(self._open_file)
        buttons.addWidget(self.open_file_button)
        self.open_folder_button = QPushButton("Abrir carpeta")
        self.open_folder_button.setObjectName("smallSecondaryButton")
        self.open_folder_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_folder_button.clicked.connect(self._open_folder)
        buttons.addWidget(self.open_folder_button)
        outer.addLayout(buttons)

        self._file_path: Path | None = None
        self._folder_path: Path | None = None
        self.hide()

    def show_success(
        self,
        title: str,
        detail: str,
        *,
        file_path: str | Path | None = None,
        folder_path: str | Path | None = None,
        badge: str | None = None,
    ) -> None:
        self.title_label.setText(title)
        self.detail_label.setText(detail)
        self._file_path = Path(file_path) if file_path else None
        self._folder_path = Path(folder_path) if folder_path else None
        self.open_file_button.setVisible(
            self._file_path is not None and self._file_path.is_file()
        )
        self.open_folder_button.setVisible(
            self._folder_path is not None and self._folder_path.is_dir()
        )
        if badge:
            self.badge_label.setText(badge)
            self.badge_label.show()
        else:
            self.badge_label.hide()
        self.show()
        self.updateGeometry()

    def clear_result(self) -> None:
        self.hide()
        self._file_path = None
        self._folder_path = None

    def _open_file(self) -> None:
        if self._file_path is not None:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._file_path))):
                QMessageBox.information(
                    self, "No se pudo abrir", "No se encontró una aplicación para abrir el PDF."
                )

    def _open_folder(self) -> None:
        if self._folder_path is not None:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._folder_path))):
                QMessageBox.information(
                    self, "No se pudo abrir", "No se pudo abrir la carpeta de salida."
                )
