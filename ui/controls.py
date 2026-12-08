from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QLabel, QPushButton, QTableWidget, QTableWidgetItem


def size_label(size: int) -> str:
    value = abs(size)
    sign = "−" if size < 0 else ""
    for unit, scale in (("GB", 10 ** 9), ("MB", 10 ** 6), ("KB", 10 ** 3)):
        if value >= scale:
            return f"{sign}{value / scale:,.2f} {unit}"
    return f"{sign}{value:,} B"


def label(text: str = "", role: str = "subtitle") -> QLabel:
    widget = QLabel(text)
    widget.setObjectName(role)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setWordWrap(True)
    return widget


def button(text: str, primary: bool = False) -> QPushButton:
    result = QPushButton(text)
    if primary:
        result.setObjectName("primary")
    return result


def table(columns: list[str]) -> QTableWidget:
    result = QTableWidget(0, len(columns))
    result.setHorizontalHeaderLabels(columns)
    result.verticalHeader().setVisible(False)
    result.setAlternatingRowColors(True)
    result.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    result.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    result.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    result.horizontalHeader().setStretchLastSection(True)
    return result


def put(table_widget: QTableWidget, row: int, column: int, text: str) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    item.setToolTip(text)
    table_widget.setItem(row, column, item)
    return item
