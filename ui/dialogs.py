from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QMessageBox, QVBoxLayout, QWidget

from core.history import ReportCard
from ui.controls import button, label, size_label
from utils.i18n import tr


def confirm(parent: QWidget, heading: str, message: str, advanced: bool = False) -> bool:
    dialog = QMessageBox(parent)
    dialog.setWindowTitle(tr(heading))
    dialog.setTextFormat(Qt.TextFormat.PlainText)
    dialog.setText(message)
    dialog.setIcon(QMessageBox.Icon.Warning if advanced else QMessageBox.Icon.Question)
    action = dialog.addButton(tr("确认继续"), QMessageBox.ButtonRole.AcceptRole)
    cancel = dialog.addButton(tr("取消"), QMessageBox.ButtonRole.RejectRole)
    dialog.setDefaultButton(cancel)
    dialog.setEscapeButton(cancel)
    dialog.exec()
    return dialog.clickedButton() is action


def notice(parent: QWidget, heading: str, message: str, error: bool = False) -> None:
    dialog = QMessageBox(parent)
    dialog.setWindowTitle(tr(heading))
    dialog.setTextFormat(Qt.TextFormat.PlainText)
    dialog.setText(message)
    dialog.setIcon(QMessageBox.Icon.Warning if error else QMessageBox.Icon.Information)
    dialog.addButton(QMessageBox.StandardButton.Ok)
    dialog.exec()


def war_report(parent: QWidget, card: ReportCard, congratulation: str, skin_name: str) -> None:
    dialog = QDialog(parent)
    dialog.setWindowTitle(tr("清理战报"))
    dialog.setMinimumWidth(485)
    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(24, 24, 24, 24)
    layout.setSpacing(14)
    layout.addWidget(label(tr("清理战报"), "title"))
    metrics = QHBoxLayout()
    for value, caption in (
        (size_label(card.result.processed_bytes), tr("本次处理量")),
        (size_label(card.result.free_change), tr("C 盘余量变化")),
    ):
        block = QVBoxLayout()
        block.addWidget(label(value, "figure"))
        block.addWidget(label(caption))
        metrics.addLayout(block)
    layout.addLayout(metrics)
    layout.addWidget(label(tr("C 盘可用空间　{0} → {1}", size_label(card.result.free_before), size_label(card.result.free_after))))
    layout.addWidget(label(tr("好感度 +{0}　等级 {1}　累计处理 {2}", card.affinity_gain, card.total.level, size_label(card.total.processed_bytes))))
    if card.result.failures:
        layout.addWidget(label(tr("{0} 项未处理，原因见清理日志。", len(card.result.failures)), "alert"))
    layout.addWidget(label(f"{skin_name}：{congratulation}", "bubble"))
    close = button(tr("收下战报"), True)
    close.clicked.connect(dialog.accept)
    layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
    dialog.exec()
