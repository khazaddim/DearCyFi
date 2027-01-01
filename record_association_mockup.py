"""Standalone native association visual prototype; no DearCyFi/provider imports.

Run: .venv-dcg/Scripts/python.exe record_association_mockup.py
Check: same command with --smoke --screenshot <path.png>
First-pass choices: plain cross-axis links, hollow member rings/body outlines,
all groups visible, inspection emphasis only, Y1 data-space valuation segments
with adjustable length. Tick extent is decoration, not an uncertainty interval.
The 60..180 second gap can be removed/restored without changing source times.
Mockup only: identity/status fixtures are explicit, not a production binding API.
"""
import argparse
from pathlib import Path
from time import sleep

import dearcygui as dcg

COLORS = [(90, 205, 230, 255), (245, 185, 90, 255), (185, 135, 235, 255), (120, 225, 150, 255)]
AXES = [dcg.Axis.Y1, dcg.Axis.Y2, dcg.Axis.Y3]
# Exact IDs; early/repeat candles intentionally coincide in time and content.
RECORDS = {
    "q1": (12, 2.16, 0, "quote"), "q-unused": (14, 2.19, 0, "quote"),
    "q2": (39, 2.34, 0, "quote"), "q3": (193, 2.26, 0, "quote"),
    "c-early": (0, 500.8, 1, "candle"),
    "c-late": (0, 501.4, 1, "candle"),
    "c-repeat": (0, 501.4, 1, "candle"),
    "c2": (30, 502.1, 1, "candle"), "c3": (180, 501.7, 1, "candle"),
    "a1": (18, .46, 2, "estimate"), "a2": (44, .53, 2, "estimate"),
    "a3": (200, .49, 2, "estimate"), "greek-mid": (44, .51, 2, "midpoint"),
    "option-candle": (30, 2.40, 0, "candle"),
    "delta-candle": (30, .50, 2, "candle"),
}
# Supplied synthetic O/H/L/C scenarios, NOT a model calculation or observed
# intrainterval Greek extrema. All three records describe the same interval.
CANDLE_VALUES = {
    "option-candle": (2.20, 2.50, 2.10, 2.40),
    "c2": (501.98, 502.50, 501.75, 502.10),
    "delta-candle": (.45, .56, .41, .50),
}
GROUPS = {
    "quote/candle": (["q1", "c-early", "a1"], [("q1", "c-early"), ("q1", "a1")], 20),
    "revision/repeat": (["q2", "c-late", "c-repeat", "a2", "greek-mid"],
                        [("q2", "c-late"), ("c-late", "a2"), ("a2", "greek-mid")], 46),
    "missing early": (["q3", "c-missing", "c3", "a3"],
                      [("q3", "c-missing"), ("q3", "c3"), ("c3", "a3")], 205),
    "delta candle": (["option-candle", "c2", "delta-candle"],
                     [("option-candle", "delta-candle"), ("c2", "delta-candle")], 30),
}


class ControlsWindow:
    """Separate native viewport; close hides it and preserves widget state."""

    def __init__(self, workspace):
        self.workspace = workspace
        self.context = dcg.Context()
        self.context.queue = workspace.context.queue
        self.initialized = False
        self.shown = False
        self.open_requested = False
        self.window = dcg.Window(self.context, parent=self.context.viewport,
                                 primary=True, label="Association controls and information")

    def open(self, visible=True):
        if not self.initialized:
            self.context.viewport.initialize(title="Association controls and information", width=800, height=780,
                                             visible=visible, close_callback=self.hide, always_submit_to_gpu=True)
            self.context.viewport.wait_for_input = False
            self.initialized = True
        self.shown = True
        self.context.running = True
        self.window.show = True
        self.context.viewport.visible = visible
        self.context.viewport.wake()

    def hide(self, *_):
        if self.initialized:
            self.shown = False
            self.context.running = True
            self.window.show = False
            self.context.viewport.visible = False
            self.workspace.context.viewport.wake()

    def request_open(self, *_):
        # Widget callbacks run on the queue worker; native initialization must
        # stay on the context-creation/render thread.
        self.open_requested = True

    def render(self):
        if self.open_requested:
            self.open_requested = False
            self.open()
        if self.initialized:
            self.context.viewport.render_frame()

    def destroy(self):
        if self.initialized:
            self.context.viewport.destroy()
            self.initialized = False


class Mockup:
    records = RECORDS
    groups = GROUPS
    candle_values = CANDLE_VALUES
    candle_half_width = 2

    def __init__(self, context):
        self.context = context
        self.collapsed = False
        self.inspected = "None"
        self.length = .5
        self.thickness = 1.5
        self.hidden_source = False
        self.stale = False
        self.midpoint = True
        self.labels = False
        self.refreshes = 0
        self.links = []
        self.ticks = []
        self.controls = ControlsWindow(self)
        with dcg.Window(context, primary=True, label="Record association design / first pass"):
            self.controls_button = dcg.Button(context, label="Controls and information", callback=self.controls.request_open)
            with dcg.Plot(context, label="Associations: premium / SPY / delta", width=-1, height=-1) as self.plot:
                self.sources = [dcg.DrawInPlot(context, label=label, axes=(dcg.Axis.X1, axis))
                                for label, axis in zip(["Option quotes", "SPY candles", "Analytics"], AXES)]
                # Native legend hides this owner and all its children as one item.
                self.meta = dcg.DrawInPlot(context, label="Record associations", ignore_fit=True)
                self.highlight_layers = [dcg.DrawInPlot(context, axes=(dcg.Axis.X1, axis), ignore_fit=True)
                                         for axis in AXES]
                for source in [*self.sources, self.meta]:
                    source.no_legend = False
            self.plot.X1.label = "Synthetic elapsed seconds (original receipts / candle intervals)"
            for axis, label in zip([self.plot.Y1, self.plot.Y2, self.plot.Y3],
                                   ["Premium USD/share", "SPY USD/share", "Delta (supplied)"]):
                axis.enabled = True
                axis.label = label
        self.build_controls()
        # Visibility gating only; never recompute coordinates on a render callback.
        self.plot.handlers = [dcg.RenderHandler(context, callback=self.gate),
                              dcg.MouseClickHandler(context, button=dcg.MouseButton.LEFT, callback=self.legend_click)]
        self.rebuild()
        self.view(False)

    def build_controls(self):
        context = self.controls.context
        with self.controls.window:
            dcg.Text(context, value="Synthetic records; selected together, not broker valuation evidence.")
            with dcg.HorizontalLayout(context):
                dcg.Button(context, label="Overview", callback=lambda *_: self.view(False))
                dcg.Button(context, label="Close-up", callback=lambda *_: self.view(True))
                dcg.Button(context, label="Hide controls", callback=self.controls.hide)
            self.group_control = dcg.Combo(context, label="Inspect exact group", items=["None", *self.groups],
                                           value="None", callback=self.select)
            dcg.Button(context, label="Clear emphasis", callback=lambda *_: self.select(None, None, "None"))
            self.length_control = dcg.Slider(context, label="Tick length (Y1 units)", min_value=.05, max_value=1.5,
                                            value=self.length, callback=lambda s, t, v: self.change("length", v))
            dcg.Slider(context, label="Link thickness (px)", min_value=.5, max_value=5., value=self.thickness,
                       callback=lambda s, t, v: self.change("thickness", v))
            self.visibility = dcg.Checkbox(context, label="Show association meta-series", value=True,
                                           callback=lambda s, t, v: setattr(self.meta, "show", v))
            dcg.Checkbox(context, label="Collapse real gap", callback=lambda s, t, v: self.change("collapsed", v))
            dcg.Checkbox(context, label="Hide SPY source", callback=lambda s, t, v: self.change("hidden_source", v))
            dcg.Checkbox(context, label="Stale quote binding", callback=lambda s, t, v: self.change("stale", v))
            dcg.Checkbox(context, label="Greek midpoint", value=True, callback=lambda s, t, v: self.change("midpoint", v))
            self.label_control = dcg.Checkbox(context, label="Exact ID labels", callback=lambda s, t, v: self.change("labels", v))
            dcg.Text(context, value="Tick length is decorative; pan/zoom Y2 and Y3 independently.")
            dcg.Text(context, value="Delta at t=30: supplied O=.45 H=.56 L=.41 C=.50.")
            dcg.Text(context, value="Scenario glyph, not measured Greek extrema; links anchor at closes.")
            dcg.Text(context, value="Fixed gap projection only: this mockup has no primary collapse registration.")
            with dcg.ChildWindow(context, height=180, width=-1):
                self.status = dcg.Text(context, value="")

    def x(self, source_time):
        return source_time - 120 if self.collapsed and source_time >= 180 else source_time

    def available(self, rid):
        if rid not in self.records:
            return "missing record"
        axis = self.records[rid][2]
        if axis == 1 and self.hidden_source:
            return "hidden source"
        if axis == 0 and self.stale:
            return "stale binding"
        if rid == "greek-mid" and not self.midpoint:
            return "midpoint disabled"
        return "resolved"

    def change(self, name, value):
        setattr(self, name, value)
        self.rebuild()
        if name == "collapsed":
            self.view(False)

    def select(self, sender, target, value):
        self.inspected = value
        self.group_control.value = value
        self.rebuild()

    def view(self, close):
        self.plot.X1.configure(min=-5 if not close else -3,
                               max=(100 if self.collapsed else 220) if not close else 55, no_initial_fit=True)
        for axis, lo, hi in [(self.plot.Y1, 1.65, 2.85), (self.plot.Y2, 500, 503), (self.plot.Y3, .38, .6)]:
            axis.configure(min=lo, max=hi, no_initial_fit=True)

    def rebuild(self):
        self.refreshes += 1
        self.links = []
        self.ticks = []
        self.decorations = []
        self.meta.children = []
        for layer in self.highlight_layers:
            layer.children = []
        for source in self.sources:
            source.children = []
        self.sources[1].show = not self.hidden_source
        for rid, (time, y, axis, kind) in self.records.items():
            if rid == "greek-mid" and not self.midpoint:
                continue
            x = self.x(time)
            with self.sources[axis]:
                if kind == "quote":
                    dcg.DrawLine(self.context, p1=(x, y-.04), p2=(x, y+.04), color=COLORS[axis], thickness=-2)
                elif kind == "candle":
                    opening, high, low, close = self.candle_values.get(rid, (y-.12, y+.4, y-.35, y))
                    dcg.DrawLine(self.context, p1=(x, low), p2=(x, high), color=COLORS[axis], thickness=-1)
                    dcg.DrawRect(self.context, pmin=(x-self.candle_half_width, min(opening, close)), pmax=(x+self.candle_half_width, max(opening, close)),
                                 color=COLORS[axis], fill=COLORS[axis])
                else:
                    # Anchor in data space; draw the marker in screen pixels.
                    with dcg.DrawingScale(self.context, origin=(x, y), no_parent_scaling=True,
                                          no_global_scaling=True):
                        dcg.DrawCircle(self.context, center=(0, 0), radius=-3,
                                       color=COLORS[axis], fill=COLORS[axis], thickness=-1)
        diagnostics = []
        with self.meta:
            for index, (gid, (members, edges, time)) in enumerate(self.groups.items()):
                color = COLORS[index % len(COLORS)]
                emphasized = gid == self.inspected
                tick = dcg.DrawLine(self.context, p1=(self.x(time), 2.25-self.length/2),
                                    p2=(self.x(time), 2.25+self.length/2), color=color,
                                    thickness=-(3 if emphasized else 1.5))
                self.ticks.append(tick)
                for rid in members:
                    reason = self.available(rid)
                    details = f"; supplied O/H/L/C={self.candle_values[rid]}" if rid in self.candle_values else ""
                    diagnostics.append(f"{gid}/{rid}: {reason}{details}")
                    if reason != "resolved":
                        continue
                    time, y, axis, kind = self.records[rid]
                    with dcg.DrawingList(self.context, parent=self.highlight_layers[axis]) as owner:
                        dcg.DrawCircle(self.context, center=(self.x(time), y), radius=-(9 if emphasized else 6),
                                       color=color, thickness=-2)
                        if kind == "candle":
                            opening, _, _, close = self.candle_values.get(rid, (y-.12, y+.4, y-.35, y))
                            dcg.DrawRect(self.context, pmin=(self.x(time)-self.candle_half_width, min(opening, close)),
                                         pmax=(self.x(time)+self.candle_half_width, max(opening, close)), color=color, thickness=-2)
                        if self.labels:
                            dcg.DrawText(self.context, pos=(self.x(time), y), text=rid, color=color, size=-14)
                    self.decorations.append((owner, [rid]))
                for left, right in edges:
                    if self.available(left) != "resolved" or self.available(right) != "resolved":
                        continue
                    t1, y1, a1, _ = self.records[left]
                    t2, y2, a2, _ = self.records[right]
                    link = dcg.DrawPlotLink(self.context, p1=(self.x(t1), y1), p2=(self.x(t2), y2),
                                            p1_axes=(dcg.Axis.X1, AXES[a1]), p2_axes=(dcg.Axis.X1, AXES[a2]),
                                            color=color, thickness_px=self.thickness+(1 if emphasized else 0))
                    self.links.append(link)
                    self.decorations.append((link, [left, right]))
        selected = self.groups if self.inspected == "None" else {self.inspected: self.groups[self.inspected]}
        self.status.value = "\n".join(line for line in diagnostics if any(line.startswith(gid + "/") for gid in selected))

    def legend_click(self, *_):
        for source in [*self.sources, self.meta]:
            if source.legend_state.hovered:
                source.enabled = not source.enabled
        self.gate()

    def gate(self, *_):
        for item, members in self.decorations:
            item.show = self.meta.show and self.meta.enabled and all(self.sources[self.records[rid][2]].show and self.sources[self.records[rid][2]].enabled
                            and [self.plot.Y1, self.plot.Y2, self.plot.Y3][self.records[rid][2]].enabled for rid in members)


def smoke(context, app):
    def frames():
        for _ in range(5):
            context.inject_mouse_pos(-10, -10)
            context.viewport.render_frame()
            app.controls.render()
            sleep(.01)
    frames()
    position = app.controls_button.state.pos_to_viewport
    size = app.controls_button.state.rect_size
    point = (position[0] + size[0] / 2, position[1] + size[1] / 2)
    context.inject_mouse_pos(*point)
    context.inject_mouse_down(dcg.MouseButton.LEFT)
    context.viewport.render_frame()
    context.inject_mouse_pos(*point)
    context.inject_mouse_up(dcg.MouseButton.LEFT)
    context.viewport.render_frame()
    frames()
    assert app.controls.initialized and app.controls.shown
    app.controls.hide()
    app.controls.open(visible=False)
    frames()
    app.length_control.value = .75
    app.change("length", .75)
    app.select(None, None, "delta candle")
    app.controls.hide()
    frames()
    app.controls.open(visible=False)
    frames()
    assert app.controls.shown and app.length_control.value == .75
    assert app.group_control.value == "delta candle" and app.length == .75
    app.controls.hide()
    app.select(None, None, "None")
    frames()
    original = {rid: tuple(data) for rid, data in RECORDS.items()}
    assert len(app.links) == 9
    app.select(None, None, "delta candle")
    frames()
    delta_links = [link for link in app.links if tuple(link.p2) == (30, .50)]
    assert {tuple(link.p1) for link in delta_links} == {(30, 2.40), (30, 502.10)}
    assert all(link.p2_axes == (dcg.Axis.X1, dcg.Axis.Y3) for link in delta_links)
    delta_body = [item for item in app.sources[2].children if isinstance(item, dcg.DrawRect)]
    assert any(tuple(item.pmin) == (28, .45) and tuple(item.pmax) == (32, .50) for item in delta_body)
    assert "supplied O/H/L/C" in app.status.value
    app.select(None, None, "None")
    app.change("length", 1.2)
    frames()
    assert abs(app.ticks[0].p2[1] - app.ticks[0].p1[1] - 1.2) < 1e-6
    app.select(None, None, "revision/repeat")
    frames()
    assert len(app.links) == 9
    app.select(None, None, "None")
    app.change("hidden_source", True)
    frames()
    assert len(app.links) == 3
    app.change("hidden_source", False)
    app.change("stale", True)
    frames()
    assert len(app.links) == 4
    app.change("stale", False)
    app.change("midpoint", False)
    frames()
    assert len(app.links) == 8
    app.change("midpoint", True)
    app.change("collapsed", True)
    frames()
    assert app.x(193) == 73 and app.x(39) == 39
    app.change("collapsed", False)
    frames()
    assert original == RECORDS
    links = list(app.links)
    count = app.refreshes
    app.plot.Y2.configure(min=499, max=505)
    app.plot.Y3.configure(min=.3, max=.8)
    app.plot.X1.configure(min=-10, max=240)
    frames()
    assert app.links == links and app.refreshes == count
    app.meta.show = False
    frames()
    assert all(not item.show for item, _ in app.decorations)
    app.meta.show = True
    app.meta.enabled = False
    frames()
    assert all(not item.show for item, _ in app.decorations)
    app.meta.enabled = True
    app.sources[1].enabled = False
    frames()
    assert all(not item.show for item, members in app.decorations if any(RECORDS[rid][2] == 1 for rid in members))
    app.sources[1].enabled = True
    app.change("length", .5)
    app.length_control.value = .5
    app.view(False)
    frames()
    print("PASS: native frames, all-group inspection/clear, tick length, hidden/stale/missing members, midpoint mode, gap restore, transform-only item stability and whole-series show.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--screenshot", type=Path)
    parser.add_argument("--controls-screenshot", type=Path, help="Capture the separate controls window")
    parser.add_argument("--close-up", action="store_true")
    parser.add_argument("--delta-candle", action="store_true", help="Inspect the synchronized supplied delta candle example")
    args = parser.parse_args()
    context = dcg.Context()
    if not hasattr(dcg, "DrawPlotLink"):
        raise RuntimeError("This mockup requires custom DearCyGui with native DrawPlotLink")
    app = Mockup(context)
    context.viewport.initialize(title="Record association mockup", width=1250, height=980,
                                visible=not args.smoke, always_submit_to_gpu=True)
    context.viewport.wait_for_input = False
    context.viewport.retrieve_framebuffer = bool(args.screenshot)
    try:
        if args.smoke:
            smoke(context, app)
        else:
            for _ in range(8):
                context.viewport.render_frame()
        if args.close_up or args.delta_candle:
            app.select(None, None, "delta candle" if args.delta_candle else "revision/repeat")
            app.change("labels", True)
            app.label_control.value = True
            app.view(True)
            for _ in range(6):
                context.viewport.render_frame()
        if args.screenshot:
            import numpy as np
            from PIL import Image
            Image.fromarray(np.asarray(context.viewport.framebuffer.read())[::-1]).save(args.screenshot)
        if args.controls_screenshot:
            import numpy as np
            from PIL import Image
            app.controls.open(visible=not args.smoke)
            app.controls.context.viewport.retrieve_framebuffer = True
            for _ in range(6):
                app.controls.render()
            Image.fromarray(np.asarray(app.controls.context.viewport.framebuffer.read())[::-1]).save(args.controls_screenshot)
        if not args.smoke:
            while context.running:
                context.viewport.render_frame()
                app.controls.render()
                sleep(.01)
    finally:
        app.controls.destroy()
        context.viewport.destroy()


if __name__ == "__main__":
    main()
