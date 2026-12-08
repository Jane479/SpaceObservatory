from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QProgressBar, QSpinBox, QTabWidget, QVBoxLayout, QWidget

from core.cleanup import Candidate
from core.disk_scan import DiskReport
from ui.controls import button, label, put, size_label, table
from utils.i18n import tr


class DiskPage(QWidget):
    scan_requested = Signal()
    reveal_requested = Signal(object)
    delete_requested = Signal(object, bool)

    def __init__(self):
        super().__init__()
        self.report = None
        self.visible: list[Candidate] = []
        layout = QVBoxLayout(self)
        layout.addWidget(label(tr("C 盘空间分析"), "title"))
        tools = QHBoxLayout()
        start = button(tr("扫描 C 盘"), True)
        start.clicked.connect(self.scan_requested)
        tools.addWidget(start)
        self.status = label(tr("扫描将跳过无权限路径和目录联接。"))
        tools.addWidget(self.status, 1)
        layout.addLayout(tools)
        tabs = QTabWidget()
        self.directories = table([tr("一级目录"), tr("逻辑大小"), tr("占已扫描空间")])
        tabs.addTab(self.directories, tr("目录排行"))
        radar = QWidget()
        radar_layout = QVBoxLayout(radar)
        filters = QHBoxLayout()
        self.query = QLineEdit()
        self.query.setPlaceholderText(tr("筛选文件名、扩展名或路径"))
        self.query.setClearButtonEnabled(True)
        self.query.textChanged.connect(self.refresh_files)
        self.minimum = QSpinBox()
        self.minimum.setRange(0, 1_000_000)
        self.minimum.setSuffix(" MB")
        self.minimum.valueChanged.connect(self.refresh_files)
        filters.addWidget(self.query, 1)
        filters.addWidget(label(tr("最小大小")))
        filters.addWidget(self.minimum)
        radar_layout.addLayout(filters)
        self.files = table([tr("文件名"), tr("文件大小"), tr("完整路径")])
        radar_layout.addWidget(self.files, 1)
        actions = QHBoxLayout()
        for caption, handler in (
            (tr("打开所在位置"), lambda item: self.reveal_requested.emit(item.path)),
            (tr("移入回收站"), lambda item: self.delete_requested.emit(item, False)),
            (tr("彻底删除"), lambda item: self.delete_requested.emit(item, True)),
        ):
            control = button(caption)
            control.clicked.connect(lambda checked=False, handler=handler: self._selected(handler))
            actions.addWidget(control)
        actions.addStretch()
        radar_layout.addLayout(actions)
        tabs.addTab(radar, tr("Top 100 大文件"))
        layout.addWidget(tabs, 1)

    def _selected(self, handler):
        row = self.files.currentRow()
        if 0 <= row < len(self.visible):
            handler(self.visible[row])

    def show_report(self, report: DiskReport):
        self.report = report
        observed = sum(size for _, size in report.directories)
        status = tr("{0:,} 个文件 · {1} · 跳过 {2:,} 项", report.file_count, size_label(observed), report.skipped)
        self.status.setText((tr("已取消，显示部分结果 · ") if report.cancelled else "") + status)
        self.directories.setRowCount(len(report.directories))
        for row, (path, size) in enumerate(report.directories):
            put(self.directories, row, 0, tr("C 盘根目录的文件") if not path.name else str(path))
            put(self.directories, row, 1, size_label(size))
            percentage = size / observed * 100 if observed else 0
            progress = QProgressBar()
            progress.setRange(0, 1000)
            progress.setValue(round(percentage * 10))
            progress.setFormat(f"{percentage:.1f}%")
            self.directories.setCellWidget(row, 2, progress)
        self.refresh_files()

    def refresh_files(self):
        query = self.query.text().strip().casefold()
        limit = self.minimum.value() * 10 ** 6
        candidates = self.report.large_files if self.report else ()
        self.visible = [item for item in candidates
                        if item.stamp.size >= limit and query in str(item.path).casefold()]
        self.files.setRowCount(len(self.visible))
        for row, entry in enumerate(self.visible):
            put(self.files, row, 0, entry.path.name)
            put(self.files, row, 1, size_label(entry.stamp.size))
            put(self.files, row, 2, str(entry.path))
