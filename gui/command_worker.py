"""Очередь и выполнение команд. Про виджеты этот модуль ничего не знает."""
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from PySide6.QtCore import QObject, Qt, Signal

MAX_PENDING = 10


@dataclass
class CommandResult:
    command: str
    state: str  # success / warning / error
    message: str
    data: dict | None = None
    seconds: float = 0.0
    intent: str = ""


def init_com():
    """pycaw (громкость) требует инициализации COM в своём потоке."""
    try:
        import comtypes
        comtypes.CoInitialize()
    except (ImportError, OSError):
        pass


class CommandWorker(QObject):
    finished = Signal(object)      # CommandResult
    changed = Signal(str, int)     # что выполняется, сколько ждёт
    _done = Signal(object)         # мост из рабочего потока в поток GUI

    def __init__(self, handler, parent=None):
        super().__init__(parent)
        self.handler = handler
        self.pending = deque()
        self.future = None
        self.current = ""
        self.closed = False
        self.pool = ThreadPoolExecutor(max_workers=1, initializer=init_com)
        self._done.connect(self._on_done, Qt.ConnectionType.QueuedConnection)

    def submit(self, command: str) -> bool:
        if self.closed or len(self.pending) >= MAX_PENDING:
            return False
        self.pending.append(command)
        self._start_next()
        self._notify()
        return True

    def cancel_pending(self) -> int:
        count = len(self.pending)
        self.pending.clear()
        self._notify()
        return count

    def shutdown(self):
        """Ожидающие команды отменяем, начатую даём закончить."""
        self.closed = True
        self.pending.clear()
        self.pool.shutdown(wait=True, cancel_futures=True)

    def _start_next(self):
        if self.future or not self.pending:
            return
        self.current = self.pending.popleft()
        self.future = self.pool.submit(self._run, self.current)
        self.future.add_done_callback(
            lambda f: f.cancelled() or self._done.emit(f.result())
        )

    def _on_done(self, result):
        if self.closed:
            return
        self.future, self.current = None, ""
        self._start_next()
        self._notify()
        self.finished.emit(result)

    def _notify(self):
        self.changed.emit(self.current, len(self.pending))

    def _run(self, command: str) -> CommandResult:
        """Рабочий поток. Всегда возвращает результат, даже при сбое."""
        started = time.perf_counter()
        data, intent = None, ""
        try:
            result = self.handler(command)
            status, message = result["status"], result["message"]
            if status == "EXECUTED":
                state = "success"
                intent = result.get("intent", "")
                data = result.get("execution", {}).get("data")
            elif status == "EXECUTION_ERROR":
                state = "error"
            else:
                state = "warning"
                if status == "CHOOSE":
                    data = {"choices": result["choices"]}
                if status == "CHAT":
                    message = "Болтать я пока не умею, только выполнять команды."
        except Exception as error:
            state, message = "error", f"Внутренняя ошибка: {error}"

        return CommandResult(command, state, message, data,
                             time.perf_counter() - started, intent)
