"""Ventana principal de ENTIC-PDF."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..app_info import APP_NAME, RESOURCE_DIR
from .icons import icon_pixmap, logo_pixmap, make_icon
from .pages.compress_page import CompressPage
from .pages.merge_page import MergePage
from .pages.sign_page import SignPage
from .pages.split_page import SplitPage
from .pages.unlock_page import UnlockPage
from .widgets import label

PAGE_SPECS = [
    {
        "title": "Unir PDF",
        "subtitle": "Combina varios documentos en un solo archivo, en el orden que quieras.",
        "icon": "merge",
        "factory": MergePage,
        "key": "unir",
    },
    {
        "title": "Dividir PDF",
        "subtitle": "Extrae páginas o separa el documento en varios archivos.",
        "icon": "split",
        "factory": SplitPage,
        "key": "dividir",
    },
    {
        "title": "Firmar PDF",
        "subtitle": "Firma con tu trazo, una imagen o un certificado digital.",
        "icon": "sign",
        "factory": SignPage,
        "key": "firmar",
    },
    {
        "title": "Quitar contraseña",
        "subtitle": "Desbloquea tus PDF y elimina el cifrado sin salir de tu equipo.",
        "icon": "unlock",
        "factory": UnlockPage,
        "key": "desbloquear",
    },
    {
        "title": "Comprimir PDF",
        "subtitle": "Reduce el peso del archivo conservando el texto nítido.",
        "icon": "compress",
        "factory": CompressPage,
        "key": "comprimir",
    },
]


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("mainWindow")
        self._page_specs = PAGE_SPECS
        self._nav_buttons: list[QPushButton] = []
        self._pages: list[QWidget] = []

        self.setWindowTitle(f"{APP_NAME} — Suite PDF corporativa")
        icon_path = RESOURCE_DIR / "icon.ico"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))
        else:  # pragma: no cover - recurso generado en el empaquetado
            self.setWindowIcon(QIcon(logo_pixmap(128, dpr=1.0)))

        central = QWidget()
        central.setObjectName("appRoot")
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.setCentralWidget(central)

        root.addWidget(self._build_sidebar())
        root.addWidget(self._build_content(), 1)

        self._select_page(0)
        self._set_initial_geometry()

    # ------------------------------------------------------------- sidebar
    def _build_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(248)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 22, 18, 18)
        layout.setSpacing(0)

        brand_row = QHBoxLayout()
        brand_row.setContentsMargins(4, 0, 0, 0)
        brand_row.setSpacing(11)
        logo = QLabel()
        logo.setPixmap(logo_pixmap(42))
        logo.setFixedSize(42, 42)
        brand_row.addWidget(logo)
        brand_text = QVBoxLayout()
        brand_text.setContentsMargins(0, 0, 0, 0)
        brand_text.setSpacing(1)
        brand_text.addWidget(label(APP_NAME, object_name="brandTitle"))
        brand_text.addWidget(
            label("Suite PDF corporativa", object_name="brandSubtitle")
        )
        brand_row.addLayout(brand_text)
        brand_row.addStretch(1)
        layout.addLayout(brand_row)
        layout.addSpacing(30)

        layout.addWidget(label("HERRAMIENTAS", object_name="sidebarSection"))
        layout.addSpacing(10)
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        for index, spec in enumerate(self._page_specs):
            button = QPushButton(spec["title"])
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setAutoExclusive(False)
            button.setIcon(
                make_icon(spec["icon"], "#9FB3CF", "#FFFFFF", 21)
            )
            button.setIconSize(QSize(21, 21))
            button.setMinimumHeight(46)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(
                lambda _checked=False, position=index: self._select_page(position)
            )
            self.nav_group.addButton(button, index)
            self._nav_buttons.append(button)
            layout.addWidget(button)
            layout.addSpacing(5)

        layout.addStretch(1)

        info_card = QFrame()
        info_card.setObjectName("sidebarInfo")
        info_card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(14, 13, 14, 13)
        info_layout.setSpacing(6)
        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        title_row.setSpacing(7)
        shield = QLabel()
        shield.setPixmap(icon_pixmap("shield-check", "#5EEAD4", 18))
        shield.setFixedSize(18, 18)
        title_row.addWidget(shield)
        title_row.addWidget(
            label("100 % local y privado", object_name="sidebarInfoTitle")
        )
        title_row.addStretch(1)
        info_layout.addLayout(title_row)
        info_layout.addWidget(
            label(
                "Tus documentos se procesan en este equipo y nunca se envían a Internet.",
                object_name="sidebarInfoText",
                wrap=True,
            )
        )
        layout.addWidget(info_card)
        layout.addSpacing(12)
        version = label(f"Versión {__version__}", object_name="sidebarVersion")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)
        return sidebar

    # ------------------------------------------------------------- contenido
    def _build_content(self) -> QWidget:
        content = QWidget()
        content.setObjectName("contentRoot")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QFrame()
        header.setObjectName("headerBar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(32, 24, 32, 8)
        header_layout.setSpacing(14)

        text_column = QVBoxLayout()
        text_column.setContentsMargins(0, 0, 0, 0)
        text_column.setSpacing(3)
        self.title_label = label("", object_name="pageTitle")
        self.subtitle_label = label("", object_name="pageSubtitle", wrap=True)
        text_column.addWidget(self.title_label)
        text_column.addWidget(self.subtitle_label)
        header_layout.addLayout(text_column, 1)

        local_badge = QFrame()
        local_badge.setObjectName("localBadge")
        local_badge.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        badge_layout = QHBoxLayout(local_badge)
        badge_layout.setContentsMargins(11, 6, 13, 6)
        badge_layout.setSpacing(6)
        badge_icon = QLabel()
        badge_icon.setPixmap(icon_pixmap("shield-check", "#0F766E", 16))
        badge_icon.setFixedSize(16, 16)
        badge_layout.addWidget(badge_icon)
        badge_layout.addWidget(
            label("100 % local · sin conexión", object_name="localBadgeText")
        )
        header_layout.addWidget(
            local_badge, 0, Qt.AlignmentFlag.AlignTop
        )
        layout.addWidget(header)

        self.stack = QStackedWidget()
        self.stack.setObjectName("pagesStack")
        for spec in self._page_specs:
            page = spec["factory"]()
            self._pages.append(page)
            self.stack.addWidget(page)
        layout.addWidget(self.stack, 1)
        return content

    # ------------------------------------------------------------- navegación
    def _select_page(self, index: int) -> None:
        if index < 0 or index >= len(self._page_specs):
            return
        self.stack.setCurrentIndex(index)
        for button_index, button in enumerate(self._nav_buttons):
            button.setChecked(button_index == index)
        spec = self._page_specs[index]
        self.title_label.setText(spec["title"])
        self.subtitle_label.setText(spec["subtitle"])
        self.setWindowTitle(f"{APP_NAME} — {spec['title']}")

    def _set_initial_geometry(self) -> None:
        self.setMinimumSize(980, 650)
        screen = QGuiApplication.primaryScreen()
        if screen is None:  # pragma: no cover
            self.resize(1240, 820)
            return
        available = screen.availableGeometry()
        width = min(1260, max(980, available.width() - 64))
        height = min(840, max(650, available.height() - 64))
        self.resize(width, height)
        frame = self.frameGeometry()
        frame.moveCenter(available.center())
        self.move(frame.topLeft())
