from PySide6.QtWidgets import QPlainTextEdit, QVBoxLayout, QWidget

from core.history import History
from ui.controls import label, put, size_label, table
from utils.i18n import tr


class HistoryPage(QWidget):
    def __init__(self, history: History):
        super().__init__()
        self.history = history
        self.events = []
        layout = QVBoxLayout(self)
        layout.addWidget(label(tr("清理日志"), "title"))
        self.summary = label()
        layout.addWidget(self.summary)
        self.rows = table([tr("时间"), tr("操作"), tr("处理量"), tr("结果")])
        self.rows.itemSelectionChanged.connect(self._details)
        layout.addWidget(self.rows, 2)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        layout.addWidget(self.details, 1)

    def refresh(self):
        self.events = self.history.events()
        totals = self.history.totals()
        self.summary.setText(tr("累计处理 {0} · 好感度 {1} · 等级 {2}", size_label(totals.processed_bytes), totals.affinity, totals.level))
        self.rows.setRowCount(len(self.events))
        for row, (_, time, action, summary, processed) in enumerate(self.events):
            for column, value in enumerate((time, tr(action), size_label(processed), tr(summary))):
                put(self.rows, row, column, value)
        self._details()

    def _details(self):
        row = self.rows.currentRow()
        if row < 0 or row >= len(self.events):
            self.details.clear()
            return
        details = self.history.details(self.events[row][0])
        self.details.setPlainText("\n".join(
            f"{tr('已处理' if ok else '未处理')}  {line}" for ok, line in details
        ))
