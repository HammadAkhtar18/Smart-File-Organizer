from __future__ import annotations
from collections.abc import Callable
from PySide6.QtCore import QObject, QRunnable, Signal

class WorkerSignals(QObject):
    finished = Signal(object)
    error = Signal(str)

class Worker(QRunnable):
    def __init__(self, function: Callable[[], object]) -> None:
        super().__init__(); self.function = function; self.signals = WorkerSignals()
    def run(self) -> None:
        try: self.signals.finished.emit(self.function())
        except Exception as error: self.signals.error.emit(str(error))
