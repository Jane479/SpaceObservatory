from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication


def apply_theme(app: QApplication, accent: str) -> None:
    color = QColor(accent)
    luminance = 0.299 * color.red() + 0.587 * color.green() + 0.114 * color.blue()
    ink = "#261e38" if luminance > 159 else "#ffffff"
    stylesheet = """
        QWidget { color: #35284b; font-size: 14px; }
        QMainWindow, QDialog { background: #f6f3fb; }
        QWidget#rail, QWidget#portrait, QFrame#card {
            background: #fcfaff; border: 1px solid #e9e0f4; border-radius: 19px;
        }
        QLabel#title { font-size: 27px; font-weight: 700; color: #302144; }
        QLabel#subtitle { color: #635673; font-size: 13px; }
        QLabel#brand { font-size: 17px; font-weight: 700; color: #382952; }
        QLabel#bubble {
            background: rgba(255, 255, 255, 235); border: 1px solid #ece4f4;
            border-radius: 16px; padding: 13px; color: #49365e; min-height: 52px;
        }
        QLabel#mascotBubble {
            background: #ffffff; border: 1px solid #e9e3f1;
            border-left: 3px solid @ACCENT; border-radius: 12px;
            padding: 13px 14px; color: #49365e; min-height: 40px;
        }
        QLabel#figure { font-size: 25px; font-weight: 700; color: #382952; }
        QLabel#alert { background: #fff0f0; color: #8c2950; border-radius: 10px; padding: 9px; }
        QPushButton {
            background: #fff; border: 1px solid #ded4eb; border-radius: 9px;
            padding: 8px 14px; color: #423251;
        }
        QPushButton:hover { background: #efe7fb; border-color: @ACCENT; }
        QPushButton:disabled { background: #f1edf5; color: #746a7f; }
        QPushButton#primary, QPushButton#nav:checked {
            background: @ACCENT; border: 1px solid @ACCENT; color: @INK; font-weight: 650;
        }
        QPushButton#nav { text-align: left; padding: 10px 13px; }
        QPushButton#dialogue { border: 0; padding: 0; background: transparent; }
        QLineEdit, QComboBox, QSpinBox {
            background: #ffffff; border: 1px solid #ded4eb; border-radius: 8px;
            padding: 7px; selection-background-color: @ACCENT;
        }
        QScrollArea#skinEditorScroll, QWidget#skinEditorContent { background: transparent; border: 0; }
        QTabWidget::pane {
            border: 1px solid #e7deef; border-radius: 8px; background: #fcfaff;
        }
        QTabBar::tab {
            background: #eee7f6; border: 1px solid #e7deef;
            border-top-left-radius: 6px; border-top-right-radius: 6px; padding: 5px 12px;
        }
        QTabBar::tab:selected { background: #fcfaff; border-bottom-color: #fcfaff; font-weight: 650; }
        QTableWidget, QPlainTextEdit {
            background: #fff; alternate-background-color: #faf6ff; border: 1px solid #e5dcef;
            border-radius: 10px; gridline-color: #ede6f3; selection-background-color: #dfd2fa;
            selection-color: #302144;
        }
        QHeaderView::section {
            background: #eee7f7; border: 0; color: #49375c; padding: 8px; font-weight: 650;
        }
        QProgressBar {
            background: #efe8f6; border: 0; border-radius: 6px; height: 17px; text-align: center;
        }
        QProgressBar::chunk { background: @ACCENT; border-radius: 6px; }
        QSlider::groove:horizontal { height: 5px; background: #e9e0f1; border-radius: 2px; }
        QSlider::handle:horizontal {
            background: @ACCENT; width: 13px; margin: -4px 0; border-radius: 6px;
        }
        QAbstractButton:focus, QLineEdit:focus, QComboBox:focus { outline: 1px solid @ACCENT; }
    """
    app.setStyleSheet(stylesheet.replace("@ACCENT", accent).replace("@INK", ink))
