"""Página para unir varios PDF."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ...core import PdfInfo, PdfFusionError, get_pdf_info, human_size, merge_pdfs
from ..icons import make_icon
from ..widgets import (
    ActionBar,
    Card,
    ElidedLabel,
    FileDropZone,
    PathField,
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


class MergePage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._files: list[Path] = []
        self._infos: dict[str, PdfInfo] = {}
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
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(32, 20, 32, 18)
        content_layout.setSpacing(16)

        self.result_card = ResultCard()
        content_layout.addWidget(self.result_card)

        # --- Paso 1: archivos -------------------------------------------------
        files_card = Card()
        add_card_heading(
            files_card,
            "Paso 1 · Archivos",
            "Selecciona los PDF que quieres unir",
            "Se unirán en el orden de la lista. Usa las flechas para cambiarlo.",
        )
        self.drop_zone = FileDropZone(
            multiple=True,
            title="Arrastra aquí tus PDF",
            subtitle="Puedes soltar varios a la vez o elegirlos desde tu equipo",
            button_text="Añadir archivos",
            dialog_title="Seleccionar PDF para unir",
        )
        self.drop_zone.filesDropped.connect(self._add_paths)
        files_card.body.addWidget(self.drop_zone)

        self.list_header = QWidget()
        list_header_layout = QHBoxLayout(self.list_header)
        list_header_layout.setContentsMargins(2, 2, 2, 0)
        list_header_layout.setSpacing(8)
        self.summary_label = label("", object_name="helper")
        list_header_layout.addWidget(self.summary_label, 1)
        self.clear_all_button = QPushButton("Vaciar lista")
        self.clear_all_button.setObjectName("linkButton")
        self.clear_all_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_all_button.clicked.connect(self._clear_all)
        list_header_layout.addWidget(self.clear_all_button)
        self.list_header.hide()
        files_card.body.addWidget(self.list_header)

        self.file_list = QListWidget()
        self.file_list.setObjectName("fileList")
        self.file_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.file_list.setVerticalScrollMode(
            QListWidget.ScrollMode.ScrollPerPixel
        )
        self.file_list.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.file_list.setSpacing(4)
        self.file_list.hide()
        files_card.body.addWidget(self.file_list)
        content_layout.addWidget(files_card)

        # --- Paso 2: salida ---------------------------------------------------
        output_card = Card()
        add_card_heading(
            output_card,
            "Paso 2 · Salida",
            "¿Dónde guardamos el resultado?",
            "Puedes escribir una ruta o elegirla con el botón Examinar.",
        )
        self.output_field = PathField(
            mode="save_pdf",
            placeholder="Ruta del PDF unido",
            dialog_title="Guardar PDF unido",
        )
        self.output_field.pathChanged.connect(self._on_output_changed)
        output_card.body.addWidget(self.output_field)
        content_layout.addWidget(output_card)
        content_layout.addStretch(1)

        self.scroll_area.setWidget(content)
        root.addWidget(self.scroll_area, 1)

        self.action_bar = ActionBar("Unir PDF")
        self.action_bar.button.clicked.connect(self._start_merge)
        root.addWidget(self.action_bar)
        self._update_action_state()

    # ------------------------------------------------------------------ datos
    def _key(self, path: Path) -> str:
        return os.path.normcase(str(path))

    def _add_paths(self, paths: list[str]) -> None:
        if self._busy:
            return
        new_files: list[Path] = []
        problems: list[str] = []
        for raw in paths:
            candidate = Path(raw).expanduser()
            try:
                candidate = candidate.resolve()
                if candidate.suffix.lower() != ".pdf" or not candidate.is_file():
                    problems.append(f"«{candidate.name}» no es un PDF válido.")
                    continue
                info = get_pdf_info(candidate)
            except PdfFusionError as exc:
                problems.append(str(exc))
                continue
            if info.locked:
                problems.append(
                    f"«{candidate.name}» está protegido con contraseña. "
                    "Quítale la contraseña antes de unirlo."
                )
                continue
            key = self._key(candidate)
            if any(self._key(existing) == key for existing in self._files) or any(
                self._key(existing) == key for existing in new_files
            ):
                continue
            new_files.append(candidate)
            self._infos[key] = info

        if new_files:
            self._files.extend(new_files)
            self.result_card.clear_result()
            self._auto_output = update_auto_output(
                self.output_field,
                self._auto_output,
                self._files[0],
                "_unido",
            )
            self._rebuild_list()
            self._update_action_state()
            self.action_bar.set_status(
                "Archivos añadidos. Revisa el orden y pulsa Unir PDF.",
                "normal",
            )
        if problems:
            visible = problems[:6]
            extra = (
                f"\n\nY {len(problems) - 6} problema(s) más."
                if len(problems) > 6
                else ""
            )
            QMessageBox.warning(
                self,
                "Algunos archivos no se añadieron",
                "\n".join(visible) + extra,
            )

    def _restore_list_height(self, count: int) -> None:
        if count == 0:
            self.file_list.hide()
            return
        visible_rows = min(count, 5)
        self.file_list.setFixedHeight(visible_rows * 68 - 4)
        self.file_list.show()

    def _rebuild_list(self) -> None:
        self.file_list.clear()
        for index, path in enumerate(self._files):
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, 64))
            row = QFrame()
            row.setObjectName("fileRow")
            row.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(12, 10, 10, 10)
            row_layout.setSpacing(10)

            number = QLabel(str(index + 1))
            number.setObjectName("fileIndex")
            number.setFixedSize(30, 30)
            number.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row_layout.addWidget(number)

            text_column = QVBoxLayout()
            text_column.setContentsMargins(0, 0, 0, 0)
            text_column.setSpacing(2)
            name = ElidedLabel(path.name)
            name.setObjectName("fileName")
            info = self._infos.get(self._key(path))
            meta_text = (
                f"{info.pages} {'página' if info.pages == 1 else 'páginas'} · "
                f"{human_size(info.file_size)}"
                if info
                else human_size(path.stat().st_size)
            )
            meta = label(meta_text, object_name="fileMeta")
            text_column.addWidget(name)
            text_column.addWidget(meta)
            row_layout.addLayout(text_column, 1)

            up_button = self._row_button("up", "Subir", index > 0)
            up_button.clicked.connect(
                lambda _checked=False, position=index: self._move(position, -1)
            )
            row_layout.addWidget(up_button)
            down_button = self._row_button("down", "Bajar", index < len(self._files) - 1)
            down_button.clicked.connect(
                lambda _checked=False, position=index: self._move(position, 1)
            )
            row_layout.addWidget(down_button)
            remove_button = self._row_button("trash", "Quitar", True)
            remove_button.clicked.connect(
                lambda _checked=False, position=index: self._remove(position)
            )
            row_layout.addWidget(remove_button)

            self.file_list.addItem(item)
            self.file_list.setItemWidget(item, row)

        count = len(self._files)
        self._restore_list_height(count)
        self.list_header.setVisible(count > 0)
        if count:
            total_pages = sum(
                self._infos.get(self._key(path), PdfInfo(path, 0, False, False, "", 0)).pages
                for path in self._files
            )
            self.summary_label.setText(
                f"{count} {'archivo' if count == 1 else 'archivos'} · "
                f"{total_pages} {'página' if total_pages == 1 else 'páginas'}"
            )

    def _row_button(self, kind: str, tooltip: str, enabled: bool) -> QPushButton:
        button = QPushButton()
        button.setObjectName("iconButton")
        button.setFixedSize(30, 30)
        button.setIcon(make_icon(kind, "#64748B", size=17))
        button.setIconSize(QSize(17, 17))
        button.setToolTip(tooltip)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setEnabled(enabled)
        return button

    def _move(self, index: int, delta: int) -> None:
        if self._busy:
            return
        target = index + delta
        if target < 0 or target >= len(self._files):
            return
        self._files[index], self._files[target] = self._files[target], self._files[index]
        self.result_card.clear_result()
        self._auto_output = update_auto_output(
            self.output_field, self._auto_output, self._files[0], "_unido"
        )
        self._rebuild_list()
        self._update_action_state()

    def _remove(self, index: int) -> None:
        if self._busy or index < 0 or index >= len(self._files):
            return
        self._files.pop(index)
        self.result_card.clear_result()
        self._auto_output = update_auto_output(
            self.output_field,
            self._auto_output,
            self._files[0] if self._files else None,
            "_unido",
        )
        self._rebuild_list()
        self._update_action_state()

    def _clear_all(self) -> None:
        if self._busy:
            return
        self._files.clear()
        self._infos.clear()
        self.result_card.clear_result()
        self._auto_output = update_auto_output(
            self.output_field, self._auto_output, None, "_unido"
        )
        self._rebuild_list()
        self._update_action_state()

    def _on_output_changed(self, _text: str) -> None:
        self.result_card.clear_result()
        self._update_action_state()

    # --------------------------------------------------------------- acciones
    def _update_action_state(self, *, announce: bool = True) -> None:
        if self._busy:
            self.action_bar.button.setEnabled(False)
            return
        count = len(self._files)
        has_output = bool(self.output_field.text())
        self.action_bar.button.setEnabled(count >= 2 and has_output)
        if not announce:
            return
        if count == 0:
            self.action_bar.set_status(
                "Añade al menos 2 PDF para comenzar.", "normal"
            )
        elif count == 1:
            self.action_bar.set_status(
                "Añade un segundo PDF para poder unir.", "normal"
            )
        elif not has_output:
            self.action_bar.set_status(
                "Elige dónde guardar el PDF unido.", "warning"
            )
        else:
            self.action_bar.set_status(
                f"Se unirán {count} archivos en un solo PDF.", "normal"
            )

    def _start_merge(self) -> None:
        if self._busy or len(self._files) < 2:
            return
        output_text = self.output_field.text()
        if not output_text:
            return
        target = Path(output_text).expanduser()
        if not target.suffix:
            target = target.with_suffix(".pdf")
        if not confirm_overwrite(self, target):
            return
        files = list(self._files)
        if not confirm_invalidates_signatures(self, files):
            return
        self._busy = True
        self.result_card.clear_result()
        self.action_bar.set_busy(True, "Uniendo…")
        self.action_bar.set_status("Uniendo archivos, espera un momento…", "normal")
        run_task(
            merge_pdfs,
            files,
            output_text,
            on_success=self._merge_done,
            on_error=self._merge_error,
        )

    def _merge_done(self, result) -> None:
        self._busy = False
        self.action_bar.set_busy(False)
        self.result_card.show_success(
            "PDF unido correctamente",
            f"{result.message}\nGuardado en: {result.output.name}",
            file_path=result.output,
            folder_path=result.output.parent,
        )
        self._update_action_state()
        self.action_bar.set_status("Listo. El PDF unido se guardó correctamente.", "success")
        QTimer.singleShot(
            0, lambda: self.scroll_area.verticalScrollBar().setValue(0)
        )

    def _merge_error(self, message: str) -> None:
        self._busy = False
        self.action_bar.set_busy(False)
        self.result_card.clear_result()
        self._update_action_state()
        self.action_bar.set_status("No se pudo unir. Revisa el mensaje.", "error")
        QMessageBox.warning(self, "No se pudo unir", message)
