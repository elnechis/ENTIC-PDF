"""Lienzo para dibujar una firma manuscrita con el ratón o lápiz."""

from __future__ import annotations

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from .icons import draw_icon


class SignatureCanvas(QWidget):
    changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(250, 168)
        self.setMaximumHeight(168)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setMouseTracking(True)
        self._pen_color = QColor("#0F172A")
        self._pen_width = 4.0
        self._strokes: list[tuple[QColor, float, list[QPointF]]] = []
        self._current: tuple[QColor, float, list[QPointF]] | None = None
        self._drawing = False
        self._image: QImage | None = None
        self._image_png: bytes | None = None

    # --------------------------------------------------------------- API
    def has_content(self) -> bool:
        return self._image is not None or bool(self._strokes) or self._current is not None

    def is_image_mode(self) -> bool:
        return self._image is not None

    def set_pen_color(self, color: str | QColor) -> None:
        self._pen_color = QColor(color)

    def set_pen_width(self, width: float) -> None:
        self._pen_width = float(width)

    def set_image_png(self, png_bytes: bytes) -> bool:
        image = QImage()
        if not image.loadFromData(png_bytes, "PNG") or image.isNull():
            return False
        self._image = image
        self._image_png = bytes(png_bytes)
        self._strokes.clear()
        self._current = None
        self._drawing = False
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.update()
        self.changed.emit()
        return True

    def clear(self) -> None:
        self._strokes.clear()
        self._current = None
        self._drawing = False
        self._image = None
        self._image_png = None
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.update()
        self.changed.emit()

    def export_png(self) -> bytes | None:
        if self._image is not None and self._image_png is not None:
            return self._image_png
        strokes: list[tuple[QColor, float, list[QPointF]]] = list(self._strokes)
        if self._current is not None:
            strokes.append(self._current)
        if not strokes:
            return None
        factor = max(2.0, float(self.devicePixelRatioF()) * 1.5)
        image = QImage(
            max(1, int(round(self.width() * factor))),
            max(1, int(round(self.height() * factor))),
            QImage.Format.Format_ARGB32_Premultiplied,
        )
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.scale(factor, factor)
        self._paint_strokes(painter, strokes)
        painter.end()
        array = QByteArray()
        buffer = QBuffer(array)
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        image.save(buffer, "PNG")
        buffer.close()
        return bytes(array)

    # ----------------------------------------------------------- pintura
    def _paint_strokes(
        self,
        painter: QPainter,
        strokes: list[tuple[QColor, float, list[QPointF]]],
    ) -> None:
        for color, width, points in strokes:
            if not points:
                continue
            pen = QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            if len(points) == 1:
                painter.setBrush(color)
                painter.drawEllipse(points[0], width / 2.0, width / 2.0)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                continue
            path = QPainterPath(points[0])
            for point in points[1:]:
                path.lineTo(point)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
        border_color = QColor("#FACC15") if self.has_content() else QColor("#CBD5E1")
        painter.setBrush(QColor("#FFFFFF"))
        painter.setPen(
            QPen(
                border_color,
                1.4,
                Qt.PenStyle.SolidLine if self.has_content() else Qt.PenStyle.DashLine,
            )
        )
        painter.drawRoundedRect(rect, 13, 13)

        if self._image is not None:
            inner = rect.adjusted(18, 14, -18, -14)
            scaled = self._image.scaled(
                inner.size().toSize(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            x = inner.left() + (inner.width() - scaled.width()) / 2.0
            y = inner.top() + (inner.height() - scaled.height()) / 2.0
            painter.drawImage(QPointF(x, y), scaled)
            painter.end()
            return

        strokes: list[tuple[QColor, float, list[QPointF]]] = list(self._strokes)
        if self._current is not None:
            strokes.append(self._current)
        if strokes:
            self._paint_strokes(painter, strokes)
            painter.end()
            return

        # Estado vacío: icono, guía y texto
        painter.setPen(Qt.PenStyle.NoPen)
        icon_rect = QRectF(0, 0, 36, 36)
        icon_rect.moveCenter(QPointF(rect.center().x(), rect.center().y() - 22))
        painter.save()
        painter.translate(icon_rect.topLeft())
        draw_icon(painter, "sign", "#94A3B8", 36)
        painter.restore()
        font = QFont(self.font())
        font.setPointSize(10)
        painter.setFont(font)
        painter.setPen(QColor("#64748B"))
        painter.drawText(
            QRectF(rect.left(), rect.center().y() + 4, rect.width(), 26),
            Qt.AlignmentFlag.AlignCenter,
            "Dibuja tu firma aquí",
        )
        painter.setPen(QPen(QColor("#E2E8F0"), 1.2, Qt.PenStyle.DotLine))
        line_y = rect.center().y() + 38
        painter.drawLine(QPointF(rect.left() + 34, line_y), QPointF(rect.right() - 34, line_y))
        painter.end()

    # ------------------------------------------------------------ ratón
    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton or self._image is not None:
            return
        point = event.position()
        if not self.rect().contains(point.toPoint()):
            return
        self._current = (QColor(self._pen_color), self._pen_width, [point])
        self._drawing = True
        self.update()
        event.accept()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if not self._drawing or self._current is None:
            return
        point = event.position()
        if point.x() < 2 or point.y() < 2 or point.x() > self.width() - 2 or point.y() > self.height() - 2:
            return
        self._current[2].append(point)
        self.update()
        event.accept()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton or not self._drawing:
            return
        if self._current is not None:
            self._current[2].append(event.position())
            self._strokes.append(self._current)
            self._current = None
        self._drawing = False
        self.update()
        self.changed.emit()
        event.accept()

    def resizeEvent(self, event) -> None:  # noqa: N802
        old = event.oldSize()
        new = event.size()
        if old.width() > 0 and old.height() > 0 and (
            old.width() != new.width() or old.height() != new.height()
        ):
            sx = new.width() / float(old.width())
            sy = new.height() / float(old.height())
            if abs(sx - 1.0) > 1e-6 or abs(sy - 1.0) > 1e-6:
                width_scale = min(sx, sy)
                scaled: list[tuple[QColor, float, list[QPointF]]] = []
                for color, width, points in self._strokes:
                    scaled.append(
                        (
                            color,
                            width * width_scale,
                            [QPointF(point.x() * sx, point.y() * sy) for point in points],
                        )
                    )
                self._strokes = scaled
                if self._current is not None:
                    color, width, points = self._current
                    self._current = (
                        color,
                        width * width_scale,
                        [QPointF(point.x() * sx, point.y() * sy) for point in points],
                    )
        super().resizeEvent(event)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(320, 168)
