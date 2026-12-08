from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QVBoxLayout, QWidget

from core.cleanup import ScanReport
from core.system_tasks import SystemAction
from ui.controls import button, label, put, size_label, table
from utils.i18n import tr


class CleanupPage(QWidget):
    scan_requested = Signal()
    clean_requested = Signal()
    system_requested = Signal(object)
    warning_requested = Signal()

    def __init__(self):
        super().__init__()
        self.report = None
        self.bin_row = None
        layout = QVBoxLayout(self)
        layout.addWidget(label(tr("安全清理"), "title"))
        layout.addWidget(label(tr("先预览各项范围和大小，再选择要处理的文件。")))
        tools = QHBoxLayout()
        self.scan = button(tr("扫描缓存"), True)
        self.scan.clicked.connect(self.scan_requested)
        self.clean = button(tr("处理勾选项"))
        self.clean.clicked.connect(self.clean_requested)
        self.clean.setEnabled(False)
        self.permanent = QCheckBox(tr("彻底删除"))
        self.permanent.toggled.connect(lambda checked: self.warning_requested.emit() if checked else None)
        tools.addWidget(self.scan)
        tools.addWidget(self.clean)
        tools.addStretch()
        tools.addWidget(self.permanent)
        layout.addLayout(tools)
        self.results = table([tr("选择清理项"), tr("类型"), tr("大小"), tr("扫描范围")])
        layout.addWidget(self.results, 1)
        self.info = label(tr("扫描后会显示 C 盘中匹配规则的缓存。"))
        layout.addWidget(self.info)
        layout.addWidget(label(tr("系统深度清理"), "brand"))
        advanced = QHBoxLayout()
        for action in SystemAction:
            control = button(tr(action.value[0]))
            control.clicked.connect(lambda checked=False, action=action: self.system_requested.emit(action))
            advanced.addWidget(control)
        advanced.addStretch()
        layout.addLayout(advanced)

    def show_report(self, report: ScanReport):
        self.report = report
        self.bin_row = len(report.groups) if report.recycle and report.recycle.items else None
        self.results.setRowCount(len(report.groups) + (self.bin_row is not None))
        domains = {"system": tr("常规"), "browser": tr("浏览器"), "messaging": tr("聊天软件"), "developer": tr("开发缓存")}
        for row, group in enumerate(report.groups):
            item = put(self.results, row, 0, tr(group.rule.title))
            item.setCheckState(Qt.CheckState.Checked if group.rule.default else Qt.CheckState.Unchecked)
            put(self.results, row, 1, domains[group.rule.domain])
            put(self.results, row, 2, size_label(group.size))
            put(self.results, row, 3, str(group.rule.root))
        if self.bin_row is not None:
            row = self.bin_row
            put(self.results, row, 0, tr("清空 C 盘回收站")).setCheckState(Qt.CheckState.Checked)
            put(self.results, row, 1, tr("不可恢复"))
            put(self.results, row, 2, size_label(report.recycle.bytes))
            put(self.results, row, 3, tr("当前回收站内 {0:,} 项", report.recycle.items))
        text = tr("匹配缓存 {0} · 跳过 {1:,} 项", size_label(report.size), report.skipped)
        extra = list(report.unavailable)
        if report.recycle_error:
            extra.append(report.recycle_error)
        if extra:
            text += tr(" · {0} 个位置无法访问或读取", len(extra))
            self.info.setToolTip("\n".join(extra))
        else:
            self.info.setToolTip("")
        self.info.setText(text)
        self.clean.setEnabled(self.results.rowCount() > 0)

    def selection(self) -> tuple[list[int], bool, bool]:
        checked = [row for row in range(self.results.rowCount())
                   if self.results.item(row, 0).checkState() == Qt.CheckState.Checked]
        return [row for row in checked if row != self.bin_row], self.bin_row in checked, self.permanent.isChecked()

    def invalidate(self):
        self.report = None
        self.bin_row = None
        self.clean.setEnabled(False)
        self.results.setRowCount(0)
        self.info.setText(tr("请重新扫描获取清理后的缓存列表。"))
