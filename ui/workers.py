from __future__ import annotations

from collections.abc import Callable
from threading import Event

from PySide6.QtCore import QObject, QRunnable, Signal, Slot


class WorkSignals(QObject):
    progress = Signal(str)
    completed = Signal(object)
    failed = Signal(str)


class Work(QRunnable):
    def __init__(self, action: Callable[[Event, Callable[[str], None]], object]):
        super().__init__()
        self.action = action
        self.signals = WorkSignals()
        self.cancel = Event()

    @Slot()
    def run(self):
        try:
            result = self.action(self.cancel, self.signals.progress.emit)
        except Exception as error:
            self.signals.failed.emit(str(error) or type(error).__name__)
        else:
            self.signals.completed.emit(result)
