"""Paleta, tipografía y hoja de estilos de ENTIC-PDF.

Identidad corporativa basada en la guía de estilo 60-30-10 «Cyber-Confidence»:
- 60 % Cyber Slate (#0F172A): fondos oscuros y texto principal.
- 30 % Digital Mist (#F8FAFC): superficies claras y tarjetas.
- 10 % ENTIC Yellow (#FACC15): color del logo y botones de acción.
- Tech Charcoal (#475569) para textos secundarios.
- Security Mint (#10B981) para éxitos y sellos de confianza.
"""

from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication

# Colores del manual de identidad
CYBER_SLATE = "#0F172A"
DIGITAL_MIST = "#F8FAFC"
ENTIC_YELLOW = "#FACC15"
TECH_CHARCOAL = "#475569"
SECURITY_MINT = "#10B981"

BG = DIGITAL_MIST
SURFACE = "#FFFFFF"
TEXT = CYBER_SLATE
MUTED = TECH_CHARCOAL
PRIMARY = ENTIC_YELLOW
PRIMARY_DARK = "#EAB308"
SUCCESS = SECURITY_MINT
WARNING = "#D97706"
DANGER = "#DC2626"
SIDEBAR = CYBER_SLATE

STYLESHEET = """
* {
    font-family: "Segoe UI", "Segoe UI Variable", sans-serif;
}
QWidget {
    color: #0F172A;
    font-size: 13px;
}
QMainWindow, QWidget#appRoot, QWidget#contentRoot {
    background-color: #F8FAFC;
}
QWidget#sidebar {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #0F172A, stop:0.55 #131F34, stop:1 #0B1220);
    border-right: 1px solid #1E293B;
}
QLabel#brandTitle {
    color: #F8FAFC;
    font-size: 19px;
    font-weight: 700;
}
QLabel#brandSubtitle {
    color: #94A3B8;
    font-size: 11px;
}
QLabel#sidebarSection {
    color: #64748B;
    font-size: 10px;
    font-weight: 700;
    padding-left: 14px;
}
QPushButton#navButton {
    background-color: transparent;
    color: #CBD5E1;
    border: none;
    border-left: 3px solid transparent;
    border-radius: 10px;
    text-align: left;
    padding: 11px 14px 11px 11px;
    font-size: 14px;
    font-weight: 500;
}
QPushButton#navButton:hover {
    background-color: rgba(248, 250, 252, 0.06);
    color: #F8FAFC;
}
QPushButton#navButton:checked {
    background-color: rgba(250, 204, 21, 0.14);
    border-left: 3px solid #FACC15;
    color: #F8FAFC;
    font-weight: 600;
}
QFrame#sidebarInfo {
    background-color: rgba(248, 250, 252, 0.04);
    border: 1px solid rgba(16, 185, 129, 0.28);
    border-radius: 13px;
}
QLabel#sidebarInfoTitle {
    color: #F8FAFC;
    font-size: 12px;
    font-weight: 600;
}
QLabel#sidebarInfoText {
    color: #94A3B8;
    font-size: 11px;
}
QLabel#sidebarVersion {
    color: #64748B;
    font-size: 11px;
}
QFrame#headerBar {
    background: transparent;
}
QLabel#pageTitle {
    color: #0F172A;
    font-size: 26px;
    font-weight: 700;
}
QLabel#pageSubtitle {
    color: #475569;
    font-size: 13px;
}
QFrame#localBadge {
    background-color: #ECFDF5;
    border: 1px solid #A7F3D0;
    border-radius: 15px;
}
QLabel#localBadgeText {
    color: #065F46;
    font-size: 12px;
    font-weight: 600;
}
QFrame#card {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 16px;
}
QLabel#eyebrow {
    color: #475569;
    font-size: 10px;
    font-weight: 700;
}
QLabel#cardTitle {
    color: #0F172A;
    font-size: 16px;
    font-weight: 600;
}
QLabel#helper {
    color: #475569;
    font-size: 12px;
}
QLabel#sectionLabel {
    color: #334155;
    font-size: 12px;
    font-weight: 600;
}
QLabel#fileName {
    color: #0F172A;
    font-size: 14px;
    font-weight: 600;
}
QLabel#fileMeta {
    color: #475569;
    font-size: 12px;
}
QLabel#fieldLabel {
    color: #334155;
    font-size: 12px;
    font-weight: 600;
}
QFrame#dropZone {
    background-color: #F8FAFC;
    border: 1.5px dashed #CBD5E1;
    border-radius: 13px;
}
QFrame#dropZone:hover, QFrame#dropZone[active="true"] {
    background-color: #FEFCE8;
    border-color: #FACC15;
}
QLabel#dropTitle {
    color: #0F172A;
    font-size: 14px;
    font-weight: 600;
}
QLabel#dropSubtitle {
    color: #475569;
    font-size: 11px;
}
QPushButton#softButton {
    background-color: #FEF9C3;
    color: #0F172A;
    border: 1px solid #FDE047;
    border-radius: 8px;
    padding: 7px 14px;
    font-weight: 600;
    font-size: 12px;
}
QPushButton#softButton:hover {
    background-color: #FEF08A;
    border-color: #FACC15;
}
QFrame#selectedFile {
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 13px;
}
QPushButton#primaryButton {
    background-color: #FACC15;
    color: #0F172A;
    border: 1px solid #EAB308;
    border-radius: 10px;
    padding: 11px 24px;
    font-size: 14px;
    font-weight: 700;
}
QPushButton#primaryButton:hover {
    background-color: #FDE047;
    border-color: #FACC15;
}
QPushButton#primaryButton:pressed {
    background-color: #EAB308;
    border-color: #CA8A04;
}
QPushButton#primaryButton:disabled {
    background-color: #E2E8F0;
    border-color: #E2E8F0;
    color: #94A3B8;
}
QPushButton#secondaryButton {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 9px;
    padding: 9px 16px;
    font-size: 13px;
    font-weight: 600;
}
QPushButton#secondaryButton:hover {
    border-color: #94A3B8;
    background-color: #F1F5F9;
}
QPushButton#secondaryButton:pressed {
    background-color: #E2E8F0;
}
QPushButton#secondaryButton:disabled {
    color: #94A3B8;
    background-color: #F8FAFC;
    border-color: #E2E8F0;
}
QPushButton#smallSecondaryButton {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 5px 11px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#smallSecondaryButton:hover {
    border-color: #94A3B8;
    background-color: #F1F5F9;
}
QPushButton#smallGhostButton {
    background-color: transparent;
    color: #475569;
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 5px 9px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#smallGhostButton:hover {
    background-color: #F1F5F9;
    color: #0F172A;
}
QPushButton#ghostButton {
    background-color: transparent;
    color: #475569;
    border: 1px solid transparent;
    border-radius: 9px;
    padding: 8px 12px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#ghostButton:hover {
    background-color: #F1F5F9;
    color: #0F172A;
}
QPushButton#linkButton {
    background-color: transparent;
    border: none;
    color: #0F172A;
    padding: 4px 6px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#linkButton:hover {
    color: #475569;
}
QPushButton#successButton {
    background-color: #10B981;
    color: #0F172A;
    border: 1px solid #059669;
    border-radius: 8px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 700;
}
QPushButton#successButton:hover {
    background-color: #34D399;
    border-color: #10B981;
}
QPushButton#successButton:pressed {
    background-color: #059669;
}
QPushButton#iconButton {
    background-color: transparent;
    border: none;
    border-radius: 7px;
    padding: 5px;
}
QPushButton#iconButton:hover {
    background-color: #F1F5F9;
}
QPushButton#iconButton:disabled {
    background-color: transparent;
}
QPushButton#segmentButton {
    background-color: transparent;
    color: #475569;
    border: 1px solid transparent;
    border-radius: 9px;
    padding: 9px 16px;
    font-size: 13px;
    font-weight: 600;
}
QPushButton#segmentButton:hover {
    background-color: #F1F5F9;
    color: #0F172A;
}
QPushButton#segmentButton:checked {
    background-color: #FEF9C3;
    color: #0F172A;
    border-color: #FDE047;
}
QLineEdit, QSpinBox, QComboBox {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 9px;
    padding: 8px 11px;
    min-height: 20px;
    font-size: 13px;
    selection-background-color: #FEF08A;
    selection-color: #0F172A;
}
QLineEdit:hover, QSpinBox:hover, QComboBox:hover {
    border-color: #94A3B8;
}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
    border: 1.5px solid #EAB308;
}
QLineEdit:disabled, QSpinBox:disabled, QComboBox:disabled {
    background-color: #F1F5F9;
    color: #94A3B8;
    border-color: #E2E8F0;
}
QLineEdit[echoMode="2"] {
    letter-spacing: 1px;
}
QComboBox::drop-down {
    border: none;
    width: 28px;
}
QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 4px;
    selection-background-color: #FEF08A;
    selection-color: #0F172A;
    outline: 0;
}
QCheckBox, QRadioButton {
    color: #334155;
    font-size: 13px;
    spacing: 8px;
}
QCheckBox:hover, QRadioButton:hover {
    color: #0F172A;
}
QRadioButton {
    font-weight: 600;
}
QFrame#profileCard {
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
}
QFrame#profileCard:hover {
    border-color: #CBD5E1;
    background-color: #FFFFFF;
}
QFrame#profileCard[selected="true"] {
    background-color: #FEFCE8;
    border: 1.5px solid #FACC15;
}
QRadioButton#profileRadio {
    background: transparent;
    font-weight: 600;
    font-size: 13px;
    color: #0F172A;
}
QFrame#subPanel {
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
}
QLabel#sliderValue {
    color: #0F172A;
    font-weight: 700;
    font-size: 12px;
}
QFrame#noteBox {
    background-color: #FEFCE8;
    border: 1px solid #FDE68A;
    border-radius: 10px;
}
QLabel#noteText {
    color: #713F12;
    font-size: 12px;
}
QFrame#infoBox {
    background-color: #F1F5F9;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
}
QLabel#infoText {
    color: #334155;
    font-size: 12px;
}
QSlider::groove:horizontal {
    height: 6px;
    background-color: #E2E8F0;
    border-radius: 3px;
}
QSlider::sub-page:horizontal {
    background-color: #FACC15;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    width: 16px;
    height: 16px;
    margin: -5px 0;
    border-radius: 8px;
    background-color: #FFFFFF;
    border: 2px solid #EAB308;
}
QSlider::handle:horizontal:hover {
    background-color: #FEFCE8;
}
QFrame#resultCard {
    background-color: #ECFDF5;
    border: 1px solid #A7F3D0;
    border-radius: 15px;
}
QLabel#resultTitle {
    color: #065F46;
    font-size: 15px;
    font-weight: 700;
}
QLabel#resultDetail {
    color: #475569;
    font-size: 12px;
}
QLabel#resultBadge {
    background-color: #D1FAE5;
    color: #065F46;
    border-radius: 10px;
    padding: 5px 10px;
    font-weight: 700;
    font-size: 12px;
}
QFrame#actionBar {
    background-color: #FFFFFF;
    border-top: 1px solid #E2E8F0;
}
QLabel#footerStatus {
    color: #475569;
    font-size: 12px;
}
QLabel#footerStatus[state="success"] {
    color: #047857;
    font-weight: 600;
}
QLabel#footerStatus[state="warning"] {
    color: #B45309;
    font-weight: 600;
}
QLabel#footerStatus[state="error"] {
    color: #B91C1C;
    font-weight: 600;
}
QFrame#fileRow {
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 11px;
}
QLabel#fileIndex {
    color: #0F172A;
    background-color: #FEF3C7;
    border-radius: 10px;
    font-size: 12px;
    font-weight: 700;
}
QListWidget#fileList {
    background: transparent;
    border: none;
    outline: 0;
}
QListWidget#fileList::item {
    border: none;
    padding: 0px;
}
QListWidget#fileList::item:selected {
    background: transparent;
}
QTabWidget#signTabs::pane {
    border: none;
    background: transparent;
    margin-top: 8px;
}
QTabWidget#signTabs QTabBar::tab {
    background-color: transparent;
    color: #475569;
    border: none;
    border-radius: 9px;
    padding: 9px 16px;
    margin-right: 6px;
    font-size: 13px;
    font-weight: 600;
}
QTabWidget#signTabs QTabBar::tab:hover {
    background-color: #F1F5F9;
    color: #0F172A;
}
QTabWidget#signTabs QTabBar::tab:selected {
    background-color: #FEF9C3;
    color: #0F172A;
}
QScrollArea {
    border: none;
    background: transparent;
}
QScrollArea > QWidget > QWidget {
    background: transparent;
}
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px 2px 2px 0;
}
QScrollBar::handle:vertical {
    background: #CBD5E1;
    min-height: 30px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background: #94A3B8;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}
QScrollBar:horizontal {
    height: 0px;
}
QToolTip {
    background-color: #0F172A;
    color: #F8FAFC;
    border: none;
    padding: 5px 8px;
    border-radius: 6px;
    font-size: 12px;
}
QMessageBox {
    background-color: #FFFFFF;
}
QMessageBox QLabel {
    color: #1E293B;
    font-size: 13px;
}
QMessageBox QPushButton {
    min-width: 86px;
    padding: 7px 16px;
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    color: #0F172A;
    font-size: 13px;
    font-weight: 600;
}
QMessageBox QPushButton:hover {
    background-color: #F1F5F9;
}
"""


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    palette = app.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor(BG))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(TEXT))
    palette.setColor(QPalette.ColorRole.Base, QColor(SURFACE))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#F1F5F9"))
    palette.setColor(QPalette.ColorRole.Text, QColor(TEXT))
    palette.setColor(QPalette.ColorRole.Button, QColor(SURFACE))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(TEXT))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(PRIMARY))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(CYBER_SLATE))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(CYBER_SLATE))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(DIGITAL_MIST))
    app.setPalette(palette)
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(STYLESHEET)
