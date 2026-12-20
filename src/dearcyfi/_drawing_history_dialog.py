import dearcygui as dcg


class DrawingHistoryDialog:
    def __init__(self, chart) -> None:
        self.chart = chart
        self.window = None
        self._disposed = False
        self._open()

    def _open(self) -> None:
        if self.window is not None:
            try:
                self.window.focus()
                return
            except Exception:
                pass
        self.window = dcg.Window(
            self.chart.context,
            label="Drawing History",
            width=520,
            height=620,
            collapsible=True,
            show=True,
        )
        self.refresh()

    def refresh(self) -> None:
        if self._disposed or self.window is None:
            return
        self.window.delete_children()
        with self.window:
            dcg.Text(self.chart.context, value="Active Tools")
            for tool in self.chart.tools:
                marker = "*" if tool.tool_id in self.chart._selected_tool_ids else " "
                summary = getattr(tool, "source_geometry", "")
                dcg.Text(
                    self.chart.context,
                    value=f"{marker} {tool.tool_id} | {tool.tool_kind} | {summary}",
                )
                dcg.Button(
                    self.chart.context,
                    label=f"Delete {tool.tool_id}",
                    callback=lambda _sender=None, _target=None, tool_id=tool.tool_id:
                        self.chart.delete_drawing(tool_id),
                )
            dcg.Button(
                self.chart.context,
                label="Delete All Tools",
                callback=lambda: self.chart.remove_all_boxes(),
            )
            dcg.Separator(self.chart.context)
            dcg.Text(self.chart.context, value="History")
            dcg.Text(self.chart.context, value="* Initial state")
            history = self.chart._drawing_history
            for index, entry in enumerate(history.entries, 1):
                marker = "*" if index == history.position else (" " if index < history.position else "-")
                dcg.Button(
                    self.chart.context,
                    label=f"{marker} {index}. {entry.label}",
                    callback=lambda _sender=None, _target=None, position=index:
                        self.chart.jump_to(position),
                )
            dcg.Button(
                self.chart.context,
                label="Undo",
                callback=lambda: self.chart.undo(),
            )
            dcg.Button(
                self.chart.context,
                label="Redo",
                callback=lambda: self.chart.redo(),
            )
            dcg.Button(
                self.chart.context,
                label="Clear History",
                callback=lambda: self.chart.clear_history(),
            )

    def dispose(self) -> None:
        if self._disposed:
            return
        self._disposed = True
        if self.window is not None:
            try:
                self.window.delete_item()
            except Exception:
                pass
        self.window = None
