from pathlib import Path

from PySide6.QtCore import QSignalBlocker, Signal
from PySide6.QtWidgets import (
    QColorDialog, QComboBox, QFileDialog, QFormLayout, QHBoxLayout,
    QLineEdit, QTabWidget, QVBoxLayout, QWidget,
)

from core.mascot import Mood
from core.skin_presets import DEFAULT_SKIN_KEY
from core.skins import IMPORT_IMAGE_TYPES, PoseImport, Skin
from ui.controls import button, label
from utils.i18n import tr


MOOD_NAMES = {
    Mood.IDLE: "待机", Mood.SCANNING: "扫描", Mood.SURPRISED: "惊讶",
    Mood.HAPPY: "开心", Mood.WARNING: "警告",
}


class LocalFile(QLineEdit):
    def __init__(self, extensions: set[str], name: str):
        super().__init__()
        self.path = None
        self.extensions = extensions
        self.setReadOnly(True)
        self.setAcceptDrops(True)
        self.setAccessibleName(name)

    def select(self, path: Path | None):
        self.path = path
        self.setText(path.name if path else "")
        self.setToolTip(str(path) if path else "")

    def _dropped_path(self, event):
        urls = event.mimeData().urls()
        if len(urls) == 1 and urls[0].isLocalFile():
            path = Path(urls[0].toLocalFile())
            if path.suffix.casefold() in self.extensions:
                return path
        return None

    def dragEnterEvent(self, event):
        if self._dropped_path(event):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        self.dragEnterEvent(event)

    def dropEvent(self, event):
        path = self._dropped_path(event)
        if path:
            self.select(path)
            event.acceptProposedAction()
        else:
            event.ignore()

    def browse(self):
        suffixes = " ".join("*" + suffix for suffix in sorted(self.extensions))
        filename, _ = QFileDialog.getOpenFileName(
            self, self.accessibleName(), "", tr("支持的文件 ({0})", suffixes),
            options=QFileDialog.Option.DontUseNativeDialog,
        )
        if filename:
            self.select(Path(filename))


class PoseFields(QWidget):
    def __init__(self):
        super().__init__()
        layout = QFormLayout(self)
        self.image = LocalFile(IMPORT_IMAGE_TYPES, tr("选择 PNG 或 GIF 立绘"))
        self.image.setPlaceholderText(tr("拖入 PNG / GIF，或沿用模板立绘"))
        layout.addRow(tr("立绘"), self._row(self.image))

    def _row(self, field: LocalFile) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        choose = button(tr("选择文件"))
        choose.clicked.connect(field.browse)
        reset = button(tr("沿用"))
        reset.clicked.connect(lambda: field.select(None))
        layout.addWidget(field, 1)
        layout.addWidget(choose)
        layout.addWidget(reset)
        return row

    def reset(self):
        self.image.select(None)

    def changes(self) -> PoseImport:
        return PoseImport(self.image.path)


class SkinEditor(QWidget):
    save_requested = Signal(str, str, str, object)

    def __init__(self):
        super().__init__()
        self.available = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 7, 0, 0)
        layout.addWidget(label(tr("自定义角色 / 替换立绘"), "brand"))
        layout.addWidget(label(tr("选择或拖入本地 PNG / GIF 立绘。")))
        form = QFormLayout()
        self.template = QComboBox()
        self.template.setMinimumContentsLength(12)
        self.template.currentIndexChanged.connect(self._template_changed)
        form.addRow(tr("角色模板"), self.template)
        name_and_color = QHBoxLayout()
        self.name = QLineEdit()
        self.name.setMaxLength(60)
        self.name.setPlaceholderText(tr("自定义皮肤名称"))
        self.name.setAccessibleName(tr("自定义皮肤名称"))
        self.color = QLineEdit()
        self.color.setPlaceholderText("#1E88E5")
        self.color.setMaxLength(7)
        self.color.setFixedWidth(95)
        self.color.setAccessibleName(tr("皮肤主题色"))
        color_picker = button(tr("选颜色"))
        color_picker.clicked.connect(self._color_picker)
        name_and_color.addWidget(self.name, 1)
        name_and_color.addWidget(self.color)
        name_and_color.addWidget(color_picker)
        form.addRow(tr("名称与主题色"), name_and_color)
        layout.addLayout(form)
        self.states = QTabWidget()
        self.fields = {}
        for mood, caption in MOOD_NAMES.items():
            self.fields[mood] = PoseFields()
            self.states.addTab(self.fields[mood], tr(caption))
        layout.addWidget(self.states)
        self.save = button(tr("保存并切换"), True)
        self.save.clicked.connect(self._save)
        layout.addWidget(self.save)

    def _color_picker(self):
        from PySide6.QtGui import QColor

        selected = QColorDialog.getColor(
            QColor(self.color.text()), self, tr("选择主题色"), QColorDialog.ColorDialogOption.DontUseNativeDialog
        )
        if selected.isValid():
            self.color.setText(selected.name().upper())

    def _template_changed(self):
        key = self.template.currentData()
        if key is None:
            return
        skin = self.available[key or DEFAULT_SKIN_KEY]
        self.name.setText(skin.name if key.startswith("external:") else
                          tr("{0} · 自定义", skin.display_name[:52]) if key else "")
        self.color.setText(skin.accent)
        for fields in self.fields.values():
            fields.reset()

    def refresh(self, skins: dict[str, Skin], active: str):
        previous = self.template.currentData()
        self.available = skins
        with QSignalBlocker(self.template):
            self.template.clear()
            self.template.addItem(tr("新建角色 · 使用默认台词"), "")
            for key, skin in skins.items():
                self.template.addItem(skin.display_name, key)
            picked = previous if previous == "" or previous in skins else active
            self.template.setCurrentIndex(self.template.findData(picked))
        if picked != previous:
            self._template_changed()

    def select(self, key: str):
        index = self.template.findData(key)
        if index == self.template.currentIndex():
            self._template_changed()
        else:
            self.template.setCurrentIndex(index)

    def _save(self):
        key = self.template.currentData() or DEFAULT_SKIN_KEY
        changes = {mood: fields.changes() for mood, fields in self.fields.items()}
        self.save_requested.emit(key, self.name.text(), self.color.text(), changes)
