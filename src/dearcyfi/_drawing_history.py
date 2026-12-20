from __future__ import annotations

import time
import warnings
from dataclasses import dataclass
from typing import Any


class DrawingHistoryCapacityWarning(RuntimeWarning):
    pass


class DrawingHistoryDiscardedWarning(RuntimeWarning):
    pass


@dataclass(frozen=True)
class DrawingChange:
    id: str
    index: int
    before: dict[str, Any] | None
    after: dict[str, Any] | None


@dataclass(frozen=True)
class DrawingHistoryEntry:
    label: str
    time: float
    changes: tuple[DrawingChange, ...]


class DrawingHistory:
    def __init__(self, *, max_entries: int = 1000, warning_threshold: int = 800) -> None:
        if type(max_entries) is not int or max_entries < 0:
            raise ValueError("max_entries must be a non-negative integer")
        if type(warning_threshold) is not int or warning_threshold < 0:
            raise ValueError("warning_threshold must be a non-negative integer")
        self.max_entries = max_entries
        self.warning_threshold = warning_threshold
        self.entries: list[DrawingHistoryEntry] = []
        self.position = 0

    def clear(self) -> None:
        self.entries = []
        self.position = 0

    def record(self, label: str, changes: list[DrawingChange]) -> bool:
        meaningful = [change for change in changes
                      if change.before != change.after]
        if not meaningful:
            return False
        if self.position < len(self.entries):
            self.entries = self.entries[:self.position]
        self.entries.append(DrawingHistoryEntry(
            label=label,
            time=time.time(),
            changes=tuple(meaningful),
        ))
        self.position = len(self.entries)
        if len(self.entries) > self.max_entries:
            drop = len(self.entries) - self.max_entries
            self.entries = self.entries[drop:]
            self.position = len(self.entries)
        if len(self.entries) > self.warning_threshold:
            warnings.warn(
                f"Drawing history has {len(self.entries)} entries; "
                f"the retained limit is {self.max_entries}. "
                "Consider raising max_history_entries.",
                DrawingHistoryCapacityWarning,
            )
        return True

    def undo_available(self) -> bool:
        return self.position > 0

    def redo_available(self) -> bool:
        return self.position < len(self.entries)

    def undo_label(self) -> str | None:
        return self.entries[self.position - 1].label if self.undo_available() else None

    def redo_label(self) -> str | None:
        return self.entries[self.position].label if self.redo_available() else None

    def undo(self) -> bool:
        if not self.undo_available():
            return False
        self.position -= 1
        return True

    def redo(self) -> bool:
        if not self.redo_available():
            return False
        self.position += 1
        return True

    def restore(self, position: int) -> bool:
        if type(position) is not int or position < 0 or position > len(self.entries):
            return False
        self.position = position
        return True

    def capture(self) -> dict[str, Any]:
        return {
            "limit": self.max_entries,
            "position": self.position,
            "entries": [
                {
                    "label": entry.label,
                    "time": entry.time,
                    "changes": [
                        {"id": change.id, "index": change.index,
                         "before": change.before, "after": change.after}
                        for change in entry.changes
                    ],
                }
                for entry in self.entries
            ],
        }

    @classmethod
    def from_capture(cls, value: dict[str, Any]) -> "DrawingHistory":
        history = cls(max_entries=value["limit"])
        for raw_entry in value["entries"]:
            changes = tuple(
                DrawingChange(
                    id=raw_change["id"],
                    index=raw_change["index"],
                    before=raw_change["before"],
                    after=raw_change["after"],
                )
                for raw_change in raw_entry["changes"]
            )
            history.entries.append(DrawingHistoryEntry(
                label=raw_entry["label"],
                time=raw_entry["time"],
                changes=changes,
            ))
        history.position = value["position"]
        return history
