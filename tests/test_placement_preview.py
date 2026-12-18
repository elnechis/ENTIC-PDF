from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPixmap, QWheelEvent
from PySide6.QtWidgets import QApplication

from pdfusion.app import create_application
from pdfusion.ui.pages.sign_page import SignPage
from pdfusion.ui.placement_preview import SignaturePlacementWidget


@pytest.fixture(scope="module")
def app() -> QApplication:
    return create_application(["pdfusion-tests"])


def _page_pixmap(width: int = 400, height: int = 600) -> QPixmap:
    pixmap = QPixmap(width, height)
    pixmap.fill(QColor("#FFFFFF"))
    return pixmap


def _signature_pixmap() -> QPixmap:
    pixmap = QPixmap(160, 60)
    pixmap.fill(QColor(220, 30, 40, 220))
    return pixmap


def _make_widget(app: QApplication) -> SignaturePlacementWidget:
    widget = SignaturePlacementWidget()
    widget.resize(500, 400)
    widget.set_page_pixmap(_page_pixmap())
    widget.show()
    app.processEvents()
    return widget


def _mouse_event(
    event_type: QEvent.Type,
    position: QPointF,
    *,
    button: Qt.MouseButton,
    buttons: Qt.MouseButtons,
) -> QMouseEvent:
    return QMouseEvent(
        event_type,
        position,
        position,
        button,
        buttons,
        Qt.KeyboardModifier.NoModifier,
    )


def _wheel_event(
    position: QPointF, *, delta: int, control: bool
) -> QWheelEvent:
    modifiers = (
        Qt.KeyboardModifier.ControlModifier
        if control
        else Qt.KeyboardModifier.NoModifier
    )
    return QWheelEvent(
        position,
        position,
        QPoint(0, 0),
        QPoint(0, delta),
        Qt.MouseButton.NoButton,
        modifiers,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )


def test_zoom_levels_and_reset(app: QApplication) -> None:
    widget = _make_widget(app)
    seen: list[float] = []
    widget.zoomChanged.connect(seen.append)
    try:
        assert widget.zoom_factor() == 1.0
        assert widget.can_zoom_in()
        assert not widget.can_zoom_out()

        widget.zoom_in()
        assert widget.zoom_factor() == 1.25
        assert widget.can_zoom_out()
        assert seen[-1] == 1.25

        for _ in range(20):
            widget.zoom_in()
        assert widget.zoom_factor() == widget.MAX_ZOOM
        assert not widget.can_zoom_in()

        widget.zoom_out()
        assert widget.zoom_factor() == 3.0

        widget.reset_zoom()
        assert widget.zoom_factor() == 1.0
        assert not widget.can_zoom_out()
        assert seen[-1] == 1.0
    finally:
        widget.close()


def test_zoom_keeps_anchor_point(app: QApplication) -> None:
    widget = _make_widget(app)
    try:
        widget._update_rects()
        old = widget._page_rect
        anchor = old.center() + QPointF(35, 25)
        rel_x = (anchor.x() - old.left()) / old.width()
        rel_y = (anchor.y() - old.top()) / old.height()

        widget.set_zoom_factor(3.0, anchor)
        widget._update_rects()
        new = widget._page_rect
        mapped = QPointF(
            new.left() + rel_x * new.width(),
            new.top() + rel_y * new.height(),
        )
        assert mapped.x() == pytest.approx(anchor.x(), abs=0.8)
        assert mapped.y() == pytest.approx(anchor.y(), abs=0.8)
    finally:
        widget.close()


def test_panning_moves_page_when_zoomed(app: QApplication) -> None:
    widget = _make_widget(app)
    try:
        widget.set_zoom_factor(2.5, QPointF(250, 200))
        widget._update_rects()
        before = widget._page_rect.topLeft()
        start = QPointF(250, 200)
        end = start + QPointF(30, 15)

        widget.mousePressEvent(
            _mouse_event(
                QEvent.Type.MouseButtonPress,
                start,
                button=Qt.MouseButton.LeftButton,
                buttons=Qt.MouseButton.LeftButton,
            )
        )
        assert widget._panning
        widget.mouseMoveEvent(
            _mouse_event(
                QEvent.Type.MouseMove,
                end,
                button=Qt.MouseButton.NoButton,
                buttons=Qt.MouseButton.LeftButton,
            )
        )
        widget.mouseReleaseEvent(
            _mouse_event(
                QEvent.Type.MouseButtonRelease,
                end,
                button=Qt.MouseButton.LeftButton,
                buttons=Qt.MouseButton.NoButton,
            )
        )
        assert not widget._panning
        widget._update_rects()
        assert widget._page_rect.left() == pytest.approx(
            before.x() + 30, abs=0.8
        )
        assert widget._page_rect.top() == pytest.approx(
            before.y() + 15, abs=0.8
        )
    finally:
        widget.close()


def test_ctrl_wheel_zooms_but_plain_wheel_does_not(app: QApplication) -> None:
    widget = _make_widget(app)
    try:
        plain = _wheel_event(QPointF(250, 200), delta=120, control=False)
        widget.wheelEvent(plain)
        assert widget.zoom_factor() == 1.0

        zoomed = _wheel_event(QPointF(250, 200), delta=120, control=True)
        widget.wheelEvent(zoomed)
        assert widget.zoom_factor() == 1.25

        back = _wheel_event(QPointF(250, 200), delta=-120, control=True)
        widget.wheelEvent(back)
        assert widget.zoom_factor() == 1.0
    finally:
        widget.close()


def test_new_page_resets_zoom_and_zoom_requires_page(
    app: QApplication,
) -> None:
    widget = _make_widget(app)
    try:
        widget.set_zoom_factor(2.0)
        assert widget.zoom_factor() == 2.0
        widget.set_page_pixmap(_page_pixmap(300, 500))
        assert widget.zoom_factor() == 1.0
        assert widget.can_zoom_in()

        widget.set_zoom_factor(2.0)
        widget.set_page_pixmap(None)
        assert not widget.has_page()
        assert widget.zoom_factor() == 1.0
        assert not widget.can_zoom_in()
        assert not widget.can_zoom_out()
    finally:
        widget.close()


def test_drag_signature_at_zoom_updates_placement(app: QApplication) -> None:
    widget = _make_widget(app)
    try:
        widget.set_signature_pixmap(_signature_pixmap())
        widget.set_zoom_factor(2.0, QPointF(250, 200))
        widget._update_rects()
        before = widget.placement()
        start = widget._signature_rect.center()
        end = start + QPointF(-30, -20)

        widget.mousePressEvent(
            _mouse_event(
                QEvent.Type.MouseButtonPress,
                start,
                button=Qt.MouseButton.LeftButton,
                buttons=Qt.MouseButton.LeftButton,
            )
        )
        assert widget._dragging
        widget.mouseMoveEvent(
            _mouse_event(
                QEvent.Type.MouseMove,
                end,
                button=Qt.MouseButton.NoButton,
                buttons=Qt.MouseButton.LeftButton,
            )
        )
        widget.mouseReleaseEvent(
            _mouse_event(
                QEvent.Type.MouseButtonRelease,
                end,
                button=Qt.MouseButton.LeftButton,
                buttons=Qt.MouseButton.NoButton,
            )
        )
        assert not widget._dragging
        after = widget.placement()
        assert after.x < before.x
        assert after.y < before.y
        assert 0.0 <= after.x <= 1.0
        assert 0.0 <= after.y <= 1.0
    finally:
        widget.close()


def test_sign_page_zoom_controls(
    app: QApplication, sample_pdf: Path
) -> None:
    page = SignPage()
    page.resize(720, 760)
    page.show()
    app.processEvents()
    try:
        assert not page.zoom_in_button.isEnabled()
        assert not page.zoom_out_button.isEnabled()
        assert not page.zoom_fit_button.isEnabled()
        assert page.zoom_value_label.text() == "100 %"

        page.file_field.set_path(str(sample_pdf))
        app.processEvents()
        assert page.placement.has_page()
        assert page.zoom_in_button.isEnabled()
        assert not page.zoom_out_button.isEnabled()
        assert not page.zoom_fit_button.isEnabled()

        page.zoom_in_button.click()
        app.processEvents()
        assert page.placement.zoom_factor() > 1.0
        assert page.zoom_value_label.text() != "100 %"
        assert page.zoom_out_button.isEnabled()
        assert page.zoom_fit_button.isEnabled()

        page.zoom_fit_button.click()
        app.processEvents()
        assert page.placement.zoom_factor() == 1.0
        assert page.zoom_value_label.text() == "100 %"
        assert not page.zoom_out_button.isEnabled()
    finally:
        page.close()
