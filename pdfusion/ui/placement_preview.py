"""Vista previa de la página con una firma arrastrable y zoom."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..core import VisualPlacement
from .icons import draw_icon


class SignaturePlacementWidget(QWidget):
    placementChanged = Signal(float, float)
    zoomChanged = Signal(float)

    MIN_ZOOM = 1.0
    MAX_ZOOM = 4.0
    ZOOM_LEVELS = (1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 4.0)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(330)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._page: QPixmap | None = None
        self._signature: QPixmap | None = None
        self._x_ratio = 0.62
        self._y_ratio = 0.72
        self._width_ratio = 0.28
        self._dragging = False
        self._drag_offset = QPointF()
        self._hovering = False
        self._page_rect = QRectF()
        self._signature_rect = QRectF()
        self._zoom = 1.0
        self._pan = QPointF(0.0, 0.0)
        self._panning = False
        self._pan_anchor = QPointF()
        self._pan_start = QPointF()

    # --------------------------------------------------------------- API
    def set_page_pixmap(self, pixmap: QPixmap | None) -> None:
        changed = pixmap is not self._page
        self._page = pixmap
        self._dragging = False
        self._panning = False
        if changed:
            self._zoom = self.MIN_ZOOM
            self._pan = QPointF(0.0, 0.0)
            self._hovering = False
            self.zoomChanged.emit(self._zoom)
        self._update_cursor()
        self.update()

    def set_signature_pixmap(self, pixmap: QPixmap | None) -> None:
        self._signature = pixmap
        if pixmap is None:
            self._dragging = False
        self._update_cursor()
        self.update()

    def set_width_ratio(self, ratio: float) -> None:
        self._width_ratio = min(max(float(ratio), 0.08), 0.65)
        self.update()

    def placement(self) -> VisualPlacement:
        return VisualPlacement(
            x=self._x_ratio, y=self._y_ratio, width=self._width_ratio
        )

    def has_page(self) -> bool:
        return self._page is not None

    def has_signature(self) -> bool:
        return self._signature is not None

    def zoom_factor(self) -> float:
        return self._zoom

    def can_zoom_in(self) -> bool:
        return self._page is not None and self._zoom < self.MAX_ZOOM - 1e-6

    def can_zoom_out(self) -> bool:
        return self._page is not None and self._zoom > self.MIN_ZOOM + 1e-6

    def can_pan(self) -> bool:
        return self._page is not None and self._zoom > self.MIN_ZOOM + 1e-6

    def set_zoom_factor(
        self, factor: float, anchor: QPointF | None = None
    ) -> None:
        """Cambia el zoom (1.0 = ajustar a la vista) manteniendo un punto fijo."""

        if self._page is None:
            return
        new_zoom = min(max(float(factor), self.MIN_ZOOM), self.MAX_ZOOM)
        if abs(new_zoom - self._zoom) < 1e-4:
            return
        fit_w, fit_h = self._fit_size()
        if fit_w <= 0.0 or fit_h <= 0.0:
            return
        if anchor is None:
            anchor = self._default_zoom_anchor()
        old_rect = self._page_geometry()
        rel_x = (anchor.x() - old_rect.left()) / max(old_rect.width(), 1e-6)
        rel_y = (anchor.y() - old_rect.top()) / max(old_rect.height(), 1e-6)
        self._zoom = new_zoom
        if new_zoom <= self.MIN_ZOOM + 1e-6:
            self._zoom = self.MIN_ZOOM
            self._pan = QPointF(0.0, 0.0)
        else:
            new_w = fit_w * new_zoom
            new_h = fit_h * new_zoom
            center = QRectF(self.rect()).center()
            pan = QPointF(
                anchor.x() - rel_x * new_w + new_w / 2.0 - center.x(),
                anchor.y() - rel_y * new_h + new_h / 2.0 - center.y(),
            )
            self._pan = self._clamp_pan(new_zoom, pan)
        self._dragging = False
        self._hovering = False
        self._update_cursor()
        self.update()
        self.zoomChanged.emit(self._zoom)

    def zoom_in(self, anchor: QPointF | None = None) -> None:
        if self._page is None:
            return
        target = next(
            (
                level
                for level in self.ZOOM_LEVELS
                if level > self._zoom + 1e-4
            ),
            self.MAX_ZOOM,
        )
        self.set_zoom_factor(target, anchor)

    def zoom_out(self, anchor: QPointF | None = None) -> None:
        if self._page is None:
            return
        target = next(
            (
                level
                for level in reversed(self.ZOOM_LEVELS)
                if level < self._zoom - 1e-4
            ),
            self.MIN_ZOOM,
        )
        self.set_zoom_factor(target, anchor)

    def reset_zoom(self) -> None:
        self.set_zoom_factor(self.MIN_ZOOM)

    # ----------------------------------------------------------- geometría
    def _pixmap_logical_size(self, pixmap: QPixmap) -> tuple[float, float]:
        dpr = max(float(pixmap.devicePixelRatio()), 1.0)
        return pixmap.width() / dpr, pixmap.height() / dpr

    def _fit_size(self) -> tuple[float, float]:
        if self._page is None:
            return 0.0, 0.0
        available = QRectF(self.rect()).adjusted(18, 16, -18, -16)
        if available.width() <= 0 or available.height() <= 0:
            return 0.0, 0.0
        pw, ph = self._pixmap_logical_size(self._page)
        if pw <= 0 or ph <= 0:
            return 0.0, 0.0
        scale = min(available.width() / pw, available.height() / ph)
        return pw * scale, ph * scale

    def _clamp_pan(self, zoom: float, pan: QPointF) -> QPointF:
        fit_w, fit_h = self._fit_size()
        if fit_w <= 0.0 or fit_h <= 0.0:
            return QPointF(0.0, 0.0)
        viewport = QRectF(self.rect()).adjusted(3, 3, -3, -3)
        width = fit_w * zoom
        height = fit_h * zoom
        x, y = pan.x(), pan.y()
        if width >= viewport.width():
            limit = (width - viewport.width()) / 2.0
            x = min(max(x, -limit), limit)
        else:
            x = 0.0
        if height >= viewport.height():
            limit = (height - viewport.height()) / 2.0
            y = min(max(y, -limit), limit)
        else:
            y = 0.0
        return QPointF(x, y)

    def _page_geometry(self) -> QRectF:
        fit_w, fit_h = self._fit_size()
        if fit_w <= 0.0 or fit_h <= 0.0:
            return QRectF()
        width = fit_w * self._zoom
        height = fit_h * self._zoom
        pan = self._clamp_pan(self._zoom, self._pan)
        self._pan = pan
        center = QRectF(self.rect()).center() + pan
        return QRectF(
            center.x() - width / 2.0,
            center.y() - height / 2.0,
            width,
            height,
        )

    def _default_zoom_anchor(self) -> QPointF:
        center = QRectF(self.rect()).center()
        self._update_rects()
        signature = self._signature_rect
        if signature.isNull():
            return center
        viewport = QRectF(self.rect()).adjusted(12, 12, -12, -12)
        if viewport.contains(signature.center()):
            return signature.center()
        return center

    def _signature_size_on_page(self, page_rect: QRectF) -> tuple[float, float]:
        aspect = 0.4
        if self._signature is not None:
            sw, sh = self._pixmap_logical_size(self._signature)
            if sw > 0:
                aspect = sh / sw
        width = page_rect.width() * self._width_ratio
        height = width * aspect
        if height > page_rect.height() * 0.9:
            height = page_rect.height() * 0.9
            width = height / max(aspect, 0.001)
        return width, height

    def _update_rects(self) -> None:
        page_rect = self._page_geometry()
        self._page_rect = page_rect
        if page_rect.isNull():
            self._signature_rect = QRectF()
            return
        width, height = self._signature_size_on_page(page_rect)
        x = page_rect.left() + self._x_ratio * page_rect.width()
        y = page_rect.top() + self._y_ratio * page_rect.height()
        x = min(max(x, page_rect.left()), page_rect.right() - width)
        y = min(max(y, page_rect.top()), page_rect.bottom() - height)
        self._signature_rect = QRectF(x, y, width, height)

    # ----------------------------------------------------------- pintura
    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        outer = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        panel = QPainterPath()
        panel.addRoundedRect(outer, 15.0, 15.0)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#F1F5F9"))
        painter.drawPath(panel)

        self._update_rects()
        if self._page is None:
            painter.setPen(QPen(QColor("#CBD5E1"), 1.3, Qt.PenStyle.DashLine))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            placeholder = outer.adjusted(26, 26, -26, -26)
            painter.drawRoundedRect(placeholder, 12, 12)
            icon_rect = QRectF(0, 0, 38, 38)
            icon_rect.moveCenter(QPointF(outer.center().x(), outer.center().y() - 24))
            painter.save()
            painter.translate(icon_rect.topLeft())
            draw_icon(painter, "file", "#94A3B8", 38)
            painter.restore()
            font = QFont(self.font())
            font.setPointSize(10)
            painter.setFont(font)
            painter.setPen(QColor("#64748B"))
            painter.drawText(
                QRectF(outer.left() + 30, outer.center().y() + 2, outer.width() - 60, 44),
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                "Elige un PDF para ver la página",
            )
            painter.end()
            return

        painter.save()
        painter.setClipPath(panel)
        page_rect = self._page_rect
        # Sombra suave
        for offset, alpha in ((5, 10), (3, 16), (1, 22)):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(15, 23, 42, alpha))
            painter.drawRoundedRect(
                page_rect.adjusted(-1, -1, 1, 1).translated(0, offset),
                3,
                3,
            )
        painter.setPen(QPen(QColor("#E2E8F0"), 1.0))
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawRect(page_rect)
        painter.drawPixmap(
            page_rect,
            self._page,
            QRectF(self._page.rect()),
        )

        signature_rect = self._signature_rect
        if self._signature is not None and not signature_rect.isNull():
            if self._hovering or self._dragging:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(
                    QPen(
                        QColor(234, 179, 8, 200),
                        1.3,
                        Qt.PenStyle.DashLine,
                    )
                )
                painter.drawRoundedRect(signature_rect.adjusted(-5, -5, 5, 5), 5, 5)
            painter.setOpacity(0.84 if self._dragging else 0.98)
            painter.drawPixmap(
                signature_rect, self._signature, QRectF(self._signature.rect())
            )
            painter.setOpacity(1.0)
        elif self._signature is None and not signature_rect.isNull():
            # Guía tenue de dónde quedará la firma cuando se dibuje.
            painter.setBrush(QColor(255, 255, 255, 175))
            painter.setPen(QPen(QColor("#94A3B8"), 1.2, Qt.PenStyle.DashLine))
            painter.drawRoundedRect(signature_rect, 5, 5)
            font = QFont(self.font())
            font.setPointSize(8)
            painter.setFont(font)
            painter.setPen(QColor("#64748B"))
            painter.drawText(
                signature_rect, Qt.AlignmentFlag.AlignCenter, "Tu firma aquí"
            )
        painter.restore()
        painter.end()

    # ----------------------------------------------------------- eventos
    def _inside_signature(self, point: QPointF) -> bool:
        if self._signature is None:
            return False
        self._update_rects()
        if self._signature_rect.isNull():
            return False
        return self._signature_rect.adjusted(-7, -7, 7, 7).contains(point)

    def _update_cursor(self) -> None:
        if self._dragging or self._panning:
            cursor = Qt.CursorShape.ClosedHandCursor
        elif self._hovering or self.can_pan():
            cursor = Qt.CursorShape.OpenHandCursor
        else:
            cursor = Qt.CursorShape.ArrowCursor
        self.setCursor(cursor)

    def _start_pan(self, position: QPointF) -> None:
        self._panning = True
        self._pan_anchor = QPointF(position)
        self._pan_start = QPointF(self._pan)
        self._update_cursor()
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            if self._inside_signature(event.position()):
                self._update_rects()
                self._dragging = True
                self._drag_offset = event.position() - self._signature_rect.topLeft()
                self._update_cursor()
                self.update()
                event.accept()
                return
            if self.can_pan() and self.rect().contains(event.position().toPoint()):
                self._start_pan(event.position())
                event.accept()
                return
        elif event.button() == Qt.MouseButton.MiddleButton and self.can_pan():
            self._start_pan(event.position())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._dragging and not self._signature_rect.isNull():
            self._update_rects()
            point = event.position() - self._drag_offset
            page_rect = self._page_rect
            width, height = self._signature_size_on_page(page_rect)
            max_x = max(page_rect.width() - width, 0.0)
            max_y = max(page_rect.height() - height, 0.0)
            clamped_x = min(max(point.x() - page_rect.left(), 0.0), max_x)
            clamped_y = min(max(point.y() - page_rect.top(), 0.0), max_y)
            self._x_ratio = clamped_x / page_rect.width()
            self._y_ratio = clamped_y / page_rect.height()
            self._update_rects()
            self.placementChanged.emit(self._x_ratio, self._y_ratio)
            self.update()
            event.accept()
            return
        if self._panning:
            delta = event.position() - self._pan_anchor
            self._pan = self._clamp_pan(self._zoom, self._pan_start + delta)
            self._hovering = False
            self.update()
            event.accept()
            return
        hovering = self._inside_signature(event.position())
        if hovering != self._hovering:
            self._hovering = hovering
            self._update_cursor()
            self.update()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self._dragging:
            self._dragging = False
            self._hovering = self._inside_signature(event.position())
            self._update_cursor()
            self.update()
            event.accept()
            return
        if self._panning and event.button() in (
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.MiddleButton,
        ):
            self._panning = False
            self._hovering = self._inside_signature(event.position())
            self._update_cursor()
            self.update()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event) -> None:  # noqa: N802
        if self._page is not None and (
            event.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):
            delta = event.angleDelta().y()
            if delta == 0:
                delta = event.pixelDelta().y()
            if delta > 0:
                self.zoom_in(anchor=event.position())
            elif delta < 0:
                self.zoom_out(anchor=event.position())
            event.accept()
            return
        super().wheelEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if self._page is not None:
            key = event.key()
            if key in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
                self.zoom_in()
                event.accept()
                return
            if key == Qt.Key.Key_Minus:
                self.zoom_out()
                event.accept()
                return
            if key == Qt.Key.Key_0:
                self.reset_zoom()
                event.accept()
                return
        super().keyPressEvent(event)

    def resizeEvent(self, event) -> None:  # noqa: N802
        self._pan = self._clamp_pan(self._zoom, self._pan)
        self.update()
        super().resizeEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        if not self._dragging and not self._panning:
            self._hovering = False
            self._update_cursor()
            self.update()
        super().leaveEvent(event)

    def sizeHint(self) -> "QSize":  # noqa: N802
        from PySide6.QtCore import QSize

        return QSize(430, 360)
