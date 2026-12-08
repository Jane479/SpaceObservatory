from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ui.controls import button, label
from ui.dialogs import notice
from utils.i18n import tr


AFDIAN_URL = "https://afdian.com/a/Jane478"


class AboutPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(label(tr("关于与支持"), "title"))
        layout.addWidget(label(tr("空间观测站"), "brand"))
        layout.addWidget(label(tr("免费的 Windows 便携工具。查看 C 盘空间、找出大文件，预览后清理缓存。")))
        layout.addWidget(label(tr("支持简体中文和 English。源代码采用 GPL-3.0-only 许可。")))
        layout.addWidget(label(tr("GitHub 仓库链接将在发布后提供。")))

        layout.addSpacing(10)
        layout.addWidget(label(tr("制作皮肤"), "brand"))
        layout.addWidget(label(tr("在「外观」中选择角色模板，为五种状态导入 PNG 或 GIF，保存后即可切换。")))

        layout.addSpacing(10)
        layout.addWidget(label(tr("支持与赞助"), "brand"))
        layout.addWidget(label(tr("赞助完全自愿，所有功能免费开放。")))
        actions = QHBoxLayout()
        sponsor = button(tr("前往爱发电"), primary=True)
        sponsor.setToolTip(AFDIAN_URL)
        sponsor.clicked.connect(self._open_sponsor)
        actions.addWidget(sponsor)
        actions.addStretch()
        layout.addLayout(actions)
        layout.addStretch()

    def _open_sponsor(self):
        if not QDesktopServices.openUrl(QUrl(AFDIAN_URL)):
            notice(self, tr("无法打开赞助主页"), AFDIAN_URL, error=True)
