"""Ejecución de tareas de PDF en segundo plano para no congelar la ventana."""

from __future__ import annotations

import logging
from typing import Any, Callable

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot

logger = logging.getLogger(__name__)

_ACTIVE_WORKERS: set["Worker"] = set()


class WorkerSignals(QObject):
    finished = Signal(object)
    failed = Signal(str)
    done = Signal()


class Worker(QRunnable):
    def __init__(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> None:
        super().__init__()
        self.setAutoDelete(True)
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.signals = WorkerSignals()

    @Slot()
    def run(self) -> None:
        try:
            result = self.fn(*self.args, **self.kwargs)
        except Exception as exc:
            logger.exception("Error en una tarea de ENTIC-PDF")
            message = str(exc).strip() or "Ocurrió un error inesperado."
            self.signals.failed.emit(message)
        else:
            self.signals.finished.emit(result)
        finally:
            self.signals.done.emit()


def run_task(
    fn: Callable[..., Any],
    *args: Any,
    on_success: Callable[[Any], None],
    on_error: Callable[[str], None],
    on_finished: Callable[[], None] | None = None,
    **kwargs: Any,
) -> Worker:
    """Lanza ``fn`` en el pool global y entrega el resultado en el hilo de UI."""

    worker = Worker(fn, *args, **kwargs)
    worker.signals.finished.connect(on_success)
    worker.signals.failed.connect(on_error)
    if on_finished is not None:
        worker.signals.finished.connect(lambda _result: on_finished())
        worker.signals.failed.connect(lambda _message: on_finished())
    _ACTIVE_WORKERS.add(worker)
    worker.signals.done.connect(lambda: _ACTIVE_WORKERS.discard(worker))
    QThreadPool.globalInstance().start(worker)
    return worker
