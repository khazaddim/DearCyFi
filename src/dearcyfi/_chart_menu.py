"""DearCyGui snapshot dialog; workers never read or write GUI objects."""

import logging
import os
from _thread import LockType
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock

import dearcygui as dcg

from ._chart_document import ChartPersistenceError, read_document, write_document
from ._chart_state import capture_chart, restore_validated_chart

log = logging.getLogger(__name__)
_file_workers = ThreadPoolExecutor(max_workers=2, thread_name_prefix="dearcyfi-snapshot")


class _Cancelled(Exception):
    pass


@dataclass
class _Request:
    path: Path
    overwrite: bool = False
    _lock: LockType = field(default_factory=Lock)
    _cancelled: bool = False
    _committing: bool = False

    def publish(self, action):
        with self._lock:
            if self._cancelled:
                raise _Cancelled
            self._committing = True
        action()

    def cancel(self) -> bool:
        with self._lock:
            if self._committing:
                return False
            self._cancelled = True
            return True


def _save_file(request, document):
    if not request.overwrite and os.path.lexists(request.path):
        raise FileExistsError(str(request.path))
    write_document(request.path, document, overwrite=request.overwrite, publish=request.publish)


class ChartFileMenu:
    def __init__(self, chart):
        self.chart = chart
        self.window = None
        self.request = None
        self.confirm_path = None
        self.path = None
        self._picker = None

    def show(self, *, save: bool) -> None:
        if self.window is not None:
            self.window.focus()
            return
        self.save = save
        self.action_label = "Save Chart" if save else "Open Chart"
        context = self.chart.context
        with dcg.Window(
            context, parent=context.viewport, label=self.action_label, modal=True,
            has_close_button=False, width=480, autosize=True,
        ) as self.window:
            self.path_text = dcg.Text(context, value="", wrap=450)
            self.status = dcg.Text(context, value="", wrap=450)
            self.action = dcg.Button(context, label="Choose File...", callback=self._choose_file)
            self.cancel = dcg.Button(context, label="Cancel", callback=self._cancel)
        self._choose_file()
        context.viewport.wake(full_refresh=True)

    def _choose_file(self) -> None:
        if self.window is None or self.request is not None or self._picker is not None:
            return
        self.confirm_path = None
        token = self._picker = object()
        self.action.enabled = False
        self.status.value = "Choose a snapshot file..."
        context = self.chart.context
        submit_selection = getattr(context.queue, "submit_threadsafe", context.queue.submit)
        dialog = dcg.os.show_save_file_dialog if self.save else dcg.os.show_open_file_dialog
        try:
            dialog(
                context,
                callback=lambda paths: submit_selection(self._selected, token, paths),
                default_location=str(self.path) if self.path is not None else None,
                allow_multiple_files=False,
                filters=[("DearCyFi Chart", "json"), ("All Files", "*")],
                title=self.action_label,
            )
        except Exception as exc:
            self._picker = None
            self._failed(exc)
        context.viewport.wake(full_refresh=True)

    def _selected(self, token, paths) -> None:
        if self.window is None or self._picker is not token:
            return
        self._picker = None
        if not paths:
            self._cancel()
            return
        try:
            if len(paths) != 1:
                raise ValueError("Select exactly one snapshot file.")
            target = Path(os.path.abspath(Path(paths[0]).expanduser()))
            if self.save and not target.suffix:
                target = target.with_suffix(".json")
        except (OSError, TypeError, ValueError, RuntimeError) as exc:
            self._failed(exc)
            return
        self.path = target
        self.path_text.value = str(target)
        if self.save:
            self._submit()
        else:
            self._confirm(target, "Replace this chart?", "Replace Chart")

    def _submit(self) -> None:
        if self.window is None or self.request is not None or self._picker is not None:
            return
        confirmed = self.confirm_path is not None
        target = self.confirm_path if confirmed else self.path
        if target is None:
            return
        if not self.save and not confirmed:
            self._confirm(target, "Replace this chart?", "Replace Chart")
            return
        request = _Request(target, overwrite=self.save and confirmed)
        self.request = request
        self.action.enabled = False
        self.status.value = f"{'Saving' if self.save else 'Reading'} {target}..."
        queue = self.chart.context.queue
        try:
            if self.save:
                document = capture_chart(self.chart, validate=False)
                future = _file_workers.submit(_save_file, request, document)
            else:
                future = _file_workers.submit(read_document, target)
        except Exception as exc:
            self._failed(exc)
            return
        submit_completion = getattr(queue, "submit_threadsafe", queue.submit)
        future.add_done_callback(lambda result: submit_completion(self._finish, request, result))
        self.chart.context.viewport.wake(full_refresh=True)

    def _finish(self, request, result) -> None:
        if self.window is None or self.request is not request:
            return
        try:
            document = result.result()
            if not self.save:
                restore_validated_chart(self.chart, document, publish=request.publish)
        except FileExistsError as exc:
            if self.save and not request.overwrite:
                self.request = None
                self._confirm(request.path, "Overwrite the existing file?", "Overwrite")
            else:
                self._failed(exc)
            return
        except _Cancelled:
            return
        except Exception as exc:
            self._failed(exc)
            return
        self._dismiss()
        self.chart._set_status(f"{'Saved' if self.save else 'Opened'} chart: {request.path}")

    def _confirm(self, target, question, action):
        self.confirm_path = target
        self.action.enabled = True
        self.action.label = action
        self.action.callback = self._submit
        self.status.value = f"{question}\n{target}"
        self.chart.context.viewport.wake(full_refresh=True)

    def _failed(self, exc):
        if not isinstance(exc, (ChartPersistenceError, OSError, ValueError)):
            log.error("Chart snapshot operation failed", exc_info=exc)
        self.request = None
        self.confirm_path = None
        self.action.enabled = True
        self.action.label = "Choose File..."
        self.action.callback = self._choose_file
        self._error(f"Could not {'save' if self.save else 'open'} chart: {exc}")

    def _error(self, message):
        self.status.value = message
        self.chart.context.viewport.wake(full_refresh=True)
        self.chart._set_status(message)

    def _cancel(self) -> None:
        if self.window is None:
            return
        if self.request is not None and not self.request.cancel():
            self.status.value = "Finishing the chart operation..."
            self.chart.context.viewport.wake(full_refresh=True)
            return
        self._dismiss()
        self.chart._set_status(f"{self.action_label} canceled.")

    def _dismiss(self):
        self.window.delete_item()
        self.window = self.request = self.confirm_path = None
        self._picker = None
        self.path_text = self.status = self.action = self.cancel = None
        self.chart.context.viewport.wake(full_refresh=True)
