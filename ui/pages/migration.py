from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QLineEdit, QVBoxLayout, QWidget

from core.migration import MigrationResult, sources
from ui.controls import button, label
from utils.paths import WindowsPaths
from utils.i18n import tr


class MigrationPage(QWidget):
    prepare_requested = Signal(object, object)
    reclaim_requested = Signal(object)

    def __init__(self, paths: WindowsPaths):
        super().__init__()
        self.paths = paths
        self.result = None
        layout = QVBoxLayout(self)
        layout.addWidget(label(tr("大目录迁移"), "title"))
        layout.addWidget(label(tr("把下载或聊天接收目录迁到 D 盘。原路径通过目录联接继续使用。")))
        form = QFormLayout()
        self.source = QComboBox()
        form.addRow(label(tr("源目录")), self.source)
        destination = QHBoxLayout()
        self.target = QLineEdit()
        self.target.setReadOnly(True)
        self.target.setPlaceholderText(tr("选择 D 盘已有父目录"))
        pick = button(tr("浏览"))
        pick.clicked.connect(self._pick)
        destination.addWidget(self.target, 1)
        destination.addWidget(pick)
        form.addRow(label(tr("目标父目录")), destination)
        layout.addLayout(form)
        actions = QHBoxLayout()
        refresh = button(tr("刷新源目录"))
        refresh.clicked.connect(self.refresh)
        self.check = button(tr("检查容量和文件占用"), True)
        self.check.clicked.connect(self._prepare)
        actions.addWidget(refresh)
        actions.addWidget(self.check)
        actions.addStretch()
        layout.addLayout(actions)
        self.status = label(tr("请先退出微信、QQ 和其他正在使用源目录的应用。"))
        layout.addWidget(self.status)
        self.release = button(tr("释放 C 盘备份空间"))
        self.release.setVisible(False)
        self.release.clicked.connect(lambda: self.reclaim_requested.emit(self.result))
        layout.addWidget(self.release)
        layout.addStretch()
        self.refresh()

    def _pick(self):
        options = QFileDialog.Option.ShowDirsOnly | QFileDialog.Option.DontUseNativeDialog
        picked = QFileDialog.getExistingDirectory(self, tr("选择 D 盘目标父目录"), "D:/", options)
        if picked:
            self.target.setText(picked)
            self.check.setEnabled(self.source.count() > 0)

    def _prepare(self):
        source = self.source.currentData()
        if source and self.target.text():
            self.prepare_requested.emit(source, Path(self.target.text()) / source.name)

    def refresh(self):
        self.source.clear()
        for title, path in sources(self.paths):
            self.source.addItem(f"{title} · {path}", path)
        self.check.setEnabled(self.source.count() > 0 and bool(self.target.text()))

    def completed(self, result: MigrationResult):
        self.result = result
        self.status.setText(tr("迁移完成。D 盘副本：{0}\nC 盘备份：{1}\n请先确认应用可从原路径正常读写，再释放备份空间。", result.destination, result.backup))
        self.release.setVisible(True)
        self.refresh()

    def reclaimed(self, text: str):
        self.result = None
        self.release.setVisible(False)
        self.status.setText(text)
