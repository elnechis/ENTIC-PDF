"""Iconografía vectorial dibujada con QPainter (sin recursos externos)."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)


def _pen(color: str | QColor, width: float = 1.8) -> QPen:
    return QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


def _page_path(x: float, y: float, w: float, h: float, fold: float = 3.5) -> QPainterPath:
    path = QPainterPath()
    path.moveTo(x, y + 1.2)
    path.quadTo(x, y, x + 1.2, y)
    path.lineTo(x + w - fold, y)
    path.lineTo(x + w, y + fold)
    path.lineTo(x + w, y + h - 1.2)
    path.quadTo(x + w, y + h, x + w - 1.2, y + h)
    path.lineTo(x + 1.2, y + h)
    path.quadTo(x, y + h, x, y + h - 1.2)
    path.closeSubpath()
    return path


def _arrow_head(painter: QPainter, tip: QPointF, angle_deg: float, size: float = 2.5) -> None:
    painter.save()
    painter.translate(tip)
    painter.rotate(angle_deg)
    painter.drawLine(QPointF(0, 0), QPointF(-size, -size * 0.8))
    painter.drawLine(QPointF(0, 0), QPointF(-size, size * 0.8))
    painter.restore()


def draw_icon(painter: QPainter, kind: str, color: str | QColor, size: float = 24.0) -> None:
    """Dibuja un icono en un lienzo virtual de 24 x 24, escalado a ``size``."""

    painter.save()
    scale = size / 24.0
    painter.scale(scale, scale)
    painter.setBrush(Qt.NoBrush)
    painter.setPen(_pen(color, 1.8))

    if kind == "merge":
        # Dos páginas arriba que convergen en una página combinada abajo.
        painter.drawRoundedRect(QRectF(3.0, 2.5, 7.3, 7.5), 1.3, 1.3)
        painter.drawRoundedRect(QRectF(13.7, 2.5, 7.3, 7.5), 1.3, 1.3)
        painter.drawLine(QPointF(8.4, 11.2), QPointF(10.4, 14.0))
        painter.drawLine(QPointF(15.6, 11.2), QPointF(13.6, 14.0))
        painter.drawRoundedRect(QRectF(7.2, 14.0, 9.6, 7.5), 1.4, 1.4)
        painter.drawLine(QPointF(9.6, 17.5), QPointF(14.4, 17.5))
    elif kind == "split":
        painter.drawRoundedRect(QRectF(3.0, 3.2, 7.3, 17.6), 1.3, 1.3)
        painter.drawRoundedRect(QRectF(13.7, 3.2, 7.3, 17.6), 1.3, 1.3)
        painter.setPen(_pen(color, 1.4))
        for y in (6.0, 9.5, 13.0, 16.5, 19.0):
            painter.drawLine(QPointF(12.0, y - 0.9), QPointF(12.0, y + 0.9))
        painter.setPen(_pen(color, 1.8))
        painter.drawLine(QPointF(6.0, 12.0), QPointF(7.8, 12.0))
        painter.drawLine(QPointF(16.2, 12.0), QPointF(18.0, 12.0))
    elif kind == "sign":
        nib = QPainterPath()
        nib.moveTo(5.4, 19.0)
        nib.lineTo(7.5, 12.7)
        nib.lineTo(14.9, 4.5)
        nib.lineTo(19.2, 8.3)
        nib.lineTo(11.9, 16.7)
        nib.closeSubpath()
        painter.drawPath(nib)
        painter.drawLine(QPointF(12.4, 7.5), QPointF(16.4, 11.1))
        painter.drawEllipse(QPointF(9.2, 15.8), 0.8, 0.8)
        baseline = QPainterPath()
        baseline.moveTo(3.6, 21.0)
        baseline.cubicTo(8.0, 19.2, 14.4, 21.8, 20.4, 18.8)
        painter.drawPath(baseline)
    elif kind == "unlock":
        painter.drawRoundedRect(QRectF(4.8, 10.3, 14.4, 10.8), 2.2, 2.2)
        shackle = QPainterPath()
        shackle.moveTo(8.1, 10.3)
        shackle.lineTo(8.1, 6.9)
        shackle.cubicTo(8.1, 1.9, 16.0, 1.9, 16.0, 6.9)
        shackle.lineTo(16.0, 8.1)
        painter.drawPath(shackle)
        painter.drawEllipse(QPointF(12.0, 14.8), 1.25, 1.25)
        painter.drawLine(QPointF(12.0, 16.0), QPointF(12.0, 18.2))
    elif kind == "compress":
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            start = QPointF(12.0 - 8.2 * sx, 12.0 - 8.2 * sy)
            end = QPointF(12.0 - 3.2 * sx, 12.0 - 3.2 * sy)
            painter.drawLine(start, end)
            # orientación de la punta según el cuadrante
            angle = {(1, 1): -45, (-1, 1): 45, (1, -1): -135, (-1, -1): 135}[(sx, sy)]
            _arrow_head(painter, end, angle, 2.6)
    elif kind == "file":
        painter.drawPath(_page_path(5.0, 2.5, 14.0, 19.0, 4.4))
        painter.drawLine(QPointF(9.0, 8.0), QPointF(15.0, 8.0))
        painter.drawLine(QPointF(9.0, 11.4), QPointF(15.0, 11.4))
        painter.drawLine(QPointF(9.0, 14.8), QPointF(13.2, 14.8))
    elif kind == "check":
        painter.setPen(_pen(color, 2.2))
        painter.drawLine(QPointF(4.8, 12.2), QPointF(9.8, 17.2))
        painter.drawLine(QPointF(9.8, 17.2), QPointF(19.4, 7.0))
    elif kind == "circle-check":
        painter.drawEllipse(QPointF(12.0, 12.0), 8.6, 8.6)
        painter.setPen(_pen(color, 2.0))
        painter.drawLine(QPointF(7.8, 12.2), QPointF(10.8, 15.2))
        painter.drawLine(QPointF(10.8, 15.2), QPointF(16.3, 9.2))
    elif kind == "lock":
        painter.drawRoundedRect(QRectF(4.8, 10.3, 14.4, 10.8), 2.2, 2.2)
        shackle = QPainterPath()
        shackle.moveTo(8.1, 10.3)
        shackle.lineTo(8.1, 6.9)
        shackle.cubicTo(8.1, 1.9, 15.9, 1.9, 15.9, 6.9)
        shackle.lineTo(15.9, 10.3)
        painter.drawPath(shackle)
        painter.drawEllipse(QPointF(12.0, 14.8), 1.25, 1.25)
        painter.drawLine(QPointF(12.0, 16.0), QPointF(12.0, 18.2))
    elif kind == "shield-check":
        shield = QPainterPath()
        shield.moveTo(12.0, 2.7)
        shield.lineTo(19.6, 5.4)
        shield.lineTo(19.6, 11.4)
        shield.cubicTo(19.6, 16.0, 16.3, 19.1, 12.0, 21.3)
        shield.cubicTo(7.7, 19.1, 4.4, 16.0, 4.4, 11.4)
        shield.lineTo(4.4, 5.4)
        shield.closeSubpath()
        painter.drawPath(shield)
        painter.drawLine(QPointF(8.7, 11.8), QPointF(11.1, 14.3))
        painter.drawLine(QPointF(11.1, 14.3), QPointF(15.5, 9.6))
    elif kind == "folder":
        folder = QPainterPath()
        folder.moveTo(2.8, 6.8)
        folder.quadTo(2.8, 5.4, 4.2, 5.4)
        folder.lineTo(9.0, 5.4)
        folder.lineTo(11.0, 7.6)
        folder.lineTo(19.8, 7.6)
        folder.quadTo(21.2, 7.6, 21.2, 9.0)
        folder.lineTo(21.2, 17.6)
        folder.quadTo(21.2, 19.0, 19.8, 19.0)
        folder.lineTo(4.2, 19.0)
        folder.quadTo(2.8, 19.0, 2.8, 17.6)
        folder.closeSubpath()
        painter.drawPath(folder)
    elif kind == "close":
        painter.drawLine(QPointF(6.0, 6.0), QPointF(18.0, 18.0))
        painter.drawLine(QPointF(18.0, 6.0), QPointF(6.0, 18.0))
    elif kind == "chevron-left":
        painter.drawLine(QPointF(14.6, 5.6), QPointF(8.4, 12.0))
        painter.drawLine(QPointF(8.4, 12.0), QPointF(14.6, 18.4))
    elif kind == "chevron-right":
        painter.drawLine(QPointF(9.4, 5.6), QPointF(15.6, 12.0))
        painter.drawLine(QPointF(15.6, 12.0), QPointF(9.4, 18.4))
    elif kind == "plus":
        painter.drawLine(QPointF(12.0, 5.0), QPointF(12.0, 19.0))
        painter.drawLine(QPointF(5.0, 12.0), QPointF(19.0, 12.0))
    elif kind == "minus":
        painter.drawLine(QPointF(5.0, 12.0), QPointF(19.0, 12.0))
    elif kind == "image":
        painter.drawRoundedRect(QRectF(3.0, 4.4, 18.0, 15.2), 2.2, 2.2)
        painter.drawEllipse(QPointF(8.2, 9.2), 1.5, 1.5)
        path = QPainterPath()
        path.moveTo(4.6, 17.7)
        path.lineTo(9.8, 12.5)
        path.lineTo(13.1, 15.6)
        path.lineTo(15.6, 13.2)
        path.lineTo(19.6, 17.7)
        painter.drawPath(path)
    elif kind == "warning":
        triangle = QPainterPath()
        triangle.moveTo(12.0, 3.4)
        triangle.lineTo(21.4, 19.6)
        triangle.lineTo(2.6, 19.6)
        triangle.closeSubpath()
        painter.drawPath(triangle)
        painter.drawLine(QPointF(12.0, 9.2), QPointF(12.0, 13.8))
        painter.drawEllipse(QPointF(12.0, 16.6), 0.9, 0.9)
    elif kind == "up":
        painter.drawLine(QPointF(12.0, 19.0), QPointF(12.0, 5.0))
        painter.drawLine(QPointF(12.0, 5.0), QPointF(6.8, 10.2))
        painter.drawLine(QPointF(12.0, 5.0), QPointF(17.2, 10.2))
    elif kind == "down":
        painter.drawLine(QPointF(12.0, 5.0), QPointF(12.0, 19.0))
        painter.drawLine(QPointF(12.0, 19.0), QPointF(6.8, 13.8))
        painter.drawLine(QPointF(12.0, 19.0), QPointF(17.2, 13.8))
    elif kind == "trash":
        painter.drawLine(QPointF(4.5, 7.0), QPointF(19.5, 7.0))
        painter.drawLine(QPointF(9.2, 7.0), QPointF(9.8, 4.4))
        painter.drawLine(QPointF(9.8, 4.4), QPointF(14.2, 4.4))
        painter.drawLine(QPointF(14.2, 4.4), QPointF(14.8, 7.0))
        basket = QPainterPath()
        basket.moveTo(6.4, 7.0)
        basket.lineTo(7.4, 20.0)
        basket.lineTo(16.6, 20.0)
        basket.lineTo(17.6, 7.0)
        painter.drawPath(basket)
        painter.drawLine(QPointF(10.2, 10.4), QPointF(10.6, 16.8))
        painter.drawLine(QPointF(13.8, 10.4), QPointF(13.4, 16.8))
    elif kind == "info":
        painter.drawEllipse(QPointF(12.0, 12.0), 8.7, 8.7)
        painter.drawLine(QPointF(12.0, 10.8), QPointF(12.0, 16.4))
        painter.drawEllipse(QPointF(12.0, 7.8), 0.95, 0.95)
    elif kind == "pen":
        painter.drawLine(QPointF(5.0, 19.2), QPointF(7.1, 13.2))
        painter.drawLine(QPointF(7.1, 13.2), QPointF(15.0, 4.8))
        painter.drawLine(QPointF(15.0, 4.8), QPointF(19.2, 8.8))
        painter.drawLine(QPointF(19.2, 8.8), QPointF(11.5, 16.9))
        painter.drawLine(QPointF(11.5, 16.9), QPointF(5.0, 19.2))
        painter.drawLine(QPointF(13.0, 6.9), QPointF(17.1, 10.8))
    else:
        painter.drawEllipse(QPointF(12.0, 12.0), 8.0, 8.0)
    painter.restore()


def icon_pixmap(kind: str, color: str = "#0F172A", size: int = 24, dpr: float = 3.0) -> QPixmap:
    pixmap = QPixmap(int(size * dpr), int(size * dpr))
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)
    draw_icon(painter, kind, color, float(size))
    painter.end()
    return pixmap


def make_icon(
    kind: str,
    color: str = "#0F172A",
    active_color: str | None = None,
    size: int = 22,
) -> QIcon:
    icon = QIcon()
    icon.addPixmap(icon_pixmap(kind, color, size), QIcon.Mode.Normal, QIcon.State.Off)
    if active_color is not None:
        icon.addPixmap(
            icon_pixmap(kind, active_color, size), QIcon.Mode.Normal, QIcon.State.On
        )
    return icon


def badge_pixmap(
    kind: str,
    *,
    background: str = "#FEF3C7",
    foreground: str = "#0F172A",
    size: int = 44,
    radius: int = 13,
    dpr: float = 2.0,
) -> QPixmap:
    pixmap = QPixmap(int(size * dpr), int(size * dpr))
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(background))
    painter.drawRoundedRect(QRectF(0, 0, size, size), radius, radius)
    icon_size = size * 0.56
    painter.translate((size - icon_size) / 2.0, (size - icon_size) / 2.0)
    draw_icon(painter, kind, foreground, icon_size)
    painter.end()
    return pixmap


def logo_pixmap(size: int = 42, dpr: float = 2.0) -> QPixmap:
    """Logotipo de ENTIC-PDF basado en la marca corporativa ENTIC.

    Combina la etiqueta amarilla con la flecha «Enter» de ENTIC sobre una
    tarjeta Cyber Slate y un sello PDF con borde Security Mint, transmitiendo
    identidad corporativa, acción y confianza documental.
    """

    pixmap = QPixmap(int(size * dpr), int(size * dpr))
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setRenderHint(QPainter.TextAntialiasing, True)
    painter.setRenderHint(QPainter.SmoothPixmapTransform, True)

    # Tarjeta base Cyber Slate con un sutil degradado a Digital Mist oscuro.
    scale = size / 100.0
    painter.scale(scale, scale)
    tile = QLinearGradient(0, 0, 100, 100)
    tile.setColorAt(0.0, QColor("#1E293B"))
    tile.setColorAt(0.45, QColor("#0F172A"))
    tile.setColorAt(1.0, QColor("#0B1220"))
    painter.setPen(Qt.NoPen)
    painter.setBrush(tile)
    painter.drawRoundedRect(QRectF(0, 0, 100, 100), 24, 24)

    painter.setPen(QPen(QColor(248, 250, 252, 28), 0.8))
    painter.setBrush(Qt.NoBrush)
    painter.drawRoundedRect(QRectF(0.6, 0.6, 98.8, 98.8), 23.4, 23.4)

    # Etiqueta amarilla ENTIC (misma silueta y flecha que el logo corporativo).
    painter.save()
    painter.translate(8.0, 7.0)
    painter.scale(47.0 / 100.0, 68.0 / 130.0)

    tag = QPainterPath()
    tag.moveTo(18, 0)
    tag.lineTo(82, 0)
    tag.quadTo(100, 0, 100, 18)
    tag.lineTo(100, 112)
    tag.quadTo(100, 130, 82, 130)
    tag.lineTo(32, 130)
    tag.quadTo(14, 130, 14, 112)
    tag.lineTo(14, 56)
    tag.lineTo(4, 56)
    tag.quadTo(0, 56, 0, 52)
    tag.lineTo(0, 18)
    tag.quadTo(0, 0, 18, 0)
    tag.closeSubpath()

    yellow = QLinearGradient(0, 0, 100, 130)
    yellow.setColorAt(0.0, QColor("#FDE047"))
    yellow.setColorAt(0.35, QColor("#FACC15"))
    yellow.setColorAt(0.72, QColor("#FACC15"))
    yellow.setColorAt(1.0, QColor("#EAB308"))
    painter.setPen(Qt.NoPen)
    painter.setBrush(yellow)
    painter.drawPath(tag)

    # Brillo diagonal sutil para conservar el volumen del logo de marca.
    sheen = QLinearGradient(0, 0, 55, 70)
    sheen.setColorAt(0.0, QColor(255, 255, 255, 110))
    sheen.setColorAt(0.5, QColor(255, 255, 255, 0))
    painter.setBrush(sheen)
    painter.drawPath(tag)

    ink = QColor("#0F172A")
    painter.setPen(
        QPen(ink, 6.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.MiterJoin)
    )
    painter.drawLine(QPointF(79, 22), QPointF(79, 45))
    painter.drawLine(QPointF(79, 45), QPointF(38, 45))
    painter.setPen(Qt.NoPen)
    painter.setBrush(ink)
    painter.drawPolygon(
        QPolygonF([QPointF(16, 45), QPointF(43, 28), QPointF(43, 62)])
    )

    font = QFont("Segoe UI")
    font.setPixelSize(20)
    font.setBold(True)
    font.setItalic(True)
    painter.setFont(font)
    painter.setPen(ink)
    painter.drawText(
        QRectF(8, 86, 86, 30),
        Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
        "ENTIC",
    )
    painter.restore()

    # Sello PDF con borde Security Mint: documento claro y confiable.
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(15, 23, 42, 90))
    painter.drawRoundedRect(QRectF(50.2, 71.6, 42.0, 23.0), 6.5, 6.5)
    badge = QLinearGradient(49, 69, 91, 92)
    badge.setColorAt(0.0, QColor("#FFFFFF"))
    badge.setColorAt(1.0, QColor("#F8FAFC"))
    painter.setBrush(badge)
    painter.setPen(QPen(QColor("#10B981"), 1.6))
    painter.drawRoundedRect(QRectF(49, 69, 42, 23), 6.5, 6.5)

    pdf_font = QFont("Segoe UI")
    pdf_font.setPixelSize(13.5)
    pdf_font.setBold(True)
    painter.setFont(pdf_font)
    painter.setPen(QColor("#0F172A"))
    painter.drawText(
        QRectF(49, 69, 42, 23),
        Qt.AlignmentFlag.AlignCenter,
        "PDF",
    )
    painter.end()
    return pixmap
