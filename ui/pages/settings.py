from PySide6.QtCore import QSignalBlocker, Signal
from PySide6.QtWidgets import (
    QComboBox, QFormLayout, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget,
)

from core.skins import Skin
from ui.controls import button, label
from ui.pages.skin_editor import SkinEditor
from utils.i18n import LANGUAGES, tr


def language_picker() -> QComboBox:
    picker = QComboBox()
    picker.setAccessibleName("语言 / Language")
    for key, name in LANGUAGES.items():
        picker.addItem(name, key)
    return picker


class SettingsPage(QWidget):
    skin_changed = Signal(str)
    reload_requested = Signal()

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.addWidget(label(tr("外观"), "title"))
        form = QFormLayout()
        self.language = language_picker()
        language_line = QHBoxLayout()
        language_line.addWidget(self.language)
        language_line.addWidget(label(tr("重新启动后生效")))
        language_line.addStretch()
        form.addRow(label(tr("语言")), language_line)
        skin_line = QHBoxLayout()
        self.skins = QComboBox()
        self.skins.currentIndexChanged.connect(self._skin_selected)
        skin_line.addWidget(self.skins, 1)
        reload = button(tr("重载皮肤列表"))
        reload.clicked.connect(self.reload_requested)
        skin_line.addWidget(reload)
        form.addRow(label(tr("看板娘皮肤")), skin_line)
        layout.addLayout(form)
        self.info = label()
        layout.addWidget(self.info)
        self.editor = SkinEditor()
        scroll = QScrollArea()
        scroll.setObjectName("skinEditorScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        content = QWidget()
        content.setObjectName("skinEditorContent")
        scroll_layout = QVBoxLayout(content)
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        scroll_layout.addWidget(self.editor)
        scroll_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)

    def _skin_selected(self):
        key = self.skins.currentData()
        if key:
            self.skin_changed.emit(key)

    def refresh(self, skins: dict[str, Skin], active: str, errors: tuple[str, ...]):
        with QSignalBlocker(self.skins):
            self.skins.clear()
            for key, skin in skins.items():
                self.skins.addItem(f"{skin.display_name} · {tr(skin.author)}", key)
            self.skins.setCurrentIndex(self.skins.findData(active))
        self.info.setText("\n".join(errors) if errors else tr("外部皮肤放入程序旁的 assets\\skins，重载后即可切换。"))
        self.editor.refresh(skins, active)
