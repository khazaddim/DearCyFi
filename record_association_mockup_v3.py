"""V3: tastytrade-shaped RECEIPT-coordinate inspection, not interval remapping.

All data are synthetic. Candle interval timestamps and quote source times can
exist separately from receipts; broker valuation time remains unknown. Host
valuation centers are minute-aligned. Bands default to +/-5 seconds, with dotted
+/-2-second policy reference boundaries. These references do not enforce matching.
Run: .venv-dcg/Scripts/python.exe record_association_mockup_v3.py --close-up
"""
import argparse
from pathlib import Path
from time import sleep

import dearcygui as dcg

from record_association_mockup import COLORS
from record_association_mockup_v2 import Mockup as TimingMockup


class Mockup(TimingMockup):
    hollow_bodies = True
    default_window_width = 10.0
    candle_half_width = .35
    records = {
        "q1": (59.1, 2.16, 0, "quote"), "q-unused": (66.0, 2.19, 0, "quote"),
        "c-early": (58.8, 500.8, 1, "candle"),
        "c-late": (61.1, 501.4, 1, "candle"),
        "c-repeat": (63.4, 501.4, 1, "candle"),
        "a1": (60.7, .46, 2, "estimate"),
        "q2": (118.7, 2.34, 0, "quote"),
        "option-candle": (120.8, 2.40, 0, "candle"),
        "c2": (119.3, 502.10, 1, "candle"),
        "a2": (121.2, .53, 2, "estimate"),
        "delta-candle": (122.4, .50, 2, "candle"),
        "greek-mid": (122.4, .51, 2, "midpoint"),
        "q3": (298.9, 2.26, 0, "quote"),
        "c3": (301.5, 501.7, 1, "candle"),
        "a3": (303.6, .49, 2, "estimate"),
    }
    candle_values = {
        "c-early": (500.70, 501.20, 500.45, 500.80),
        "c-late": (500.70, 501.55, 500.45, 501.40),
        "c-repeat": (500.70, 501.55, 500.45, 501.40),
        "option-candle": (2.20, 2.50, 2.10, 2.40),
        "c2": (501.98, 502.50, 501.75, 502.10),
        "delta-candle": (.45, .56, .41, .50),
        "c3": (501.58, 502.10, 501.35, 501.70),
    }
    groups = {
        "minute 60 / revisions": (["q1", "c-early", "c-late", "c-repeat", "a1"],
            [("q1", "c-early"), ("q1", "c-late"), ("c-late", "a1")], 60),
        "minute 120 / delta": (["q2", "option-candle", "c2", "a2", "delta-candle", "greek-mid"],
            [("q2", "a2"), ("option-candle", "delta-candle"), ("c2", "delta-candle"),
             ("delta-candle", "greek-mid")], 120),
        "minute 300 / missing early": (["q3", "c-missing", "c3", "a3"],
            [("q3", "c-missing"), ("q3", "c3"), ("c3", "a3")], 300),
    }
    intervals = {"c-early": (0, 60), "c-late": (0, 60), "c-repeat": (0, 60),
                 "option-candle": (60, 120), "c2": (60, 120), "c3": (240, 300),
                 "delta-candle": (60, 120)}

    def build_controls(self):
        super().build_controls()
        for item in self.controls.window.children:
            if isinstance(item, dcg.Text) and (item.value.startswith("Delta at t=30") or
                                               item.value.startswith("V2 replaces")):
                item.show = False
        with self.controls.window:
            self.hollow_control = dcg.Checkbox(self.controls.context, before=self.group_control,
                label="Hollow candle bodies", value=self.hollow_bodies,
                callback=lambda s, t, v: self.change("hollow_bodies", v))
            dcg.Button(self.controls.context, before=self.group_control, label="Delta receipt close-up",
                       callback=self.delta_view)
            dcg.Text(self.controls.context, before=self.group_control,
                     value="RECEIPT VIEW: centers 60/120/300s; outer +/-5s; dashed boundaries +/-2s.")
            dcg.Text(self.controls.context, before=self.group_control,
                     value="Candle interval time is metadata, not X here. Broker valuation unknown.")
        self.plot.X1.label = "Synthetic receipt / calculation time (seconds); host valuation centers minute-aligned"
        self.sources[0].label = "Option quotes / candles"
        self.sources[2].label = "Supplied delta / broker analytics"

    def x(self, time):
        # Remove empty 140..260 source seconds; preserve receipts in self.records.
        return time - 120 if self.collapsed and time >= 260 else time

    def view(self, close):
        self.plot.X1.configure(min=53 if close else 45,
                               max=67 if close else (200 if self.collapsed else 315), no_initial_fit=True)
        for axis, lo, hi in [(self.plot.Y1, 1.9, 2.65), (self.plot.Y2, 500.3, 502.7), (self.plot.Y3, .38, .6)]:
            axis.configure(min=lo, max=hi, no_initial_fit=True)

    def delta_view(self, *_):
        self.select(None, None, "minute 120 / delta")
        self.view(True)
        self.plot.X1.configure(min=113, max=127, no_initial_fit=True)

    def rebuild(self):
        super().rebuild()
        # These standalone source rectangles are candle bodies only. Leave
        # association outlines and background timing bands independently styled.
        for source in self.sources:
            for item in source.children:
                if isinstance(item, dcg.DrawRect):
                    item.fill = 0 if self.hollow_bodies else item.color
                    item.thickness = -1.5
        self.reference_lines = []
        lo, hi = sorted((self.plot.Y1.min, self.plot.Y1.max))
        with self.background:
            for index, (_, (_, _, time)) in enumerate(self.groups.items()):
                for boundary in (time-2, time+2):
                    self.reference_lines.append(dcg.DrawLine(self.context,
                        p1=(self.x(boundary), lo), p2=(self.x(boundary), hi),
                        color=(*COLORS[index][:3], 100), thickness=-1, pattern=self.dotted))
        lines = []
        for gid, (members, _, center) in self.groups.items():
            if self.inspected != "None" and self.inspected != gid:
                continue
            for rid in members:
                if rid not in self.records:
                    lines.append(f"{gid}/{rid}: missing")
                    continue
                receipt, _, _, _ = self.records[rid]
                offset = receipt-center
                zone = "within +/-2s" if abs(offset) <= 2 else "outside +/-2s"
                interval = f"; source interval={self.intervals[rid]}" if rid in self.intervals else ""
                lines.append(f"{gid}/{rid}: receipt/calculation={receipt:.1f}s; offset={offset:+.1f}s; {zone}{interval}; {self.available(rid)}")
        self.status.value = "\n".join(lines)
        self.gate()

    def update_band_bounds(self):
        super().update_band_bounds()
        lo, hi = sorted((self.plot.Y1.min, self.plot.Y1.max))
        for line in getattr(self, "reference_lines", ()):
            if line.p1[1] != lo or line.p2[1] != hi:
                line.p1 = (line.p1[0], lo)
                line.p2 = (line.p2[0], hi)

    def gate(self, *_):
        super().gate()
        for line in getattr(self, "reference_lines", ()):
            line.show = self.show_guides


def smoke(context, app):
    import numpy as np
    def frames():
        for _ in range(6):
            context.inject_mouse_pos(-10, -10)
            context.viewport.render_frame()
            app.controls.render()
            sleep(.01)
    frames()
    def bodies():
        return [item for source in app.sources for item in source.children if isinstance(item, dcg.DrawRect)]
    assert bodies() and all(dcg.color_as_int(item.fill) == 0 for item in bodies())
    original_data = dict(app.records)
    app.change("hollow_bodies", False)
    frames()
    assert all(dcg.color_as_int(item.fill) == dcg.color_as_int(item.color) for item in bodies())
    app.change("hollow_bodies", True)
    frames()
    assert app.records == original_data and len(app.links) == 9
    markers = [item for source in app.sources for item in source.children if isinstance(item, dcg.DrawingScale)]
    assert markers and all(item.no_parent_scaling and item.no_global_scaling for item in markers)
    assert all(item.children[0].radius == -3 for item in markers)
    assert all(dcg.color_as_int(item.fill) == 0 and item.thickness == -1.5 for item in bodies())
    assert app.windows == [(55, 60, 65), (115, 120, 125), (295, 300, 305)]
    assert [line.p1[0] for line in app.reference_lines] == [58, 62, 118, 122, 298, 302]
    assert len(app.links) == 9
    assert app.records["c-late"][0] != app.records["c-repeat"][0]
    assert app.candle_values["c-late"] == app.candle_values["c-repeat"]
    for _, (members, _, center) in app.groups.items():
        assert center % 60 == 0
        assert all(abs(app.records[rid][0]-center) <= 5 for rid in members if rid in app.records)
    app.select(None, None, "minute 60 / revisions")
    frames()
    assert "outside +/-2s" in app.status.value and "source interval=(0, 60)" in app.status.value
    app.delta_view()
    frames()
    assert app.plot.X1.min == 113 and app.plot.X1.max == 127
    assert any(tuple(link.p1) == (120.8, 2.40) and tuple(link.p2) == (122.4, .50) for link in app.links)
    app.select(None, None, "None")
    for lo, hi in [(1.9, 2.65), (-2, 4)]:
        links, refreshes = list(app.links), app.refreshes
        app.plot.Y1.configure(min=lo, max=hi)
        frames()
        assert all(line.p1[1] == lo and line.p2[1] == hi for line in app.reference_lines)
        assert app.links == links and app.refreshes == refreshes
    app.change("collapsed", True)
    frames()
    assert app.guides[2].p1[0] == 180 and app.records["c3"][0] == 301.5
    app.change("collapsed", False)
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
    app.meta.show = False
    frames()
    assert not app.background.show
    app.meta.show = True
    app.view(True)
    frames()
    shaded = np.asarray(context.viewport.framebuffer.read()).copy()
    app.change("show_bands", False)
    frames()
    plain = np.asarray(context.viewport.framebuffer.read()).copy()
    changed = np.any(shaded != plain, axis=2)
    assert np.count_nonzero(changed.any(axis=1)) > shaded.shape[0]*.65
    app.change("show_bands", True)
    app.controls.open(visible=False)
    frames()
    app.controls.hide()
    print("PASS V3: minute centers, +/-5s windows and +/-2s references, clustered receipts, revision repeats, delta edges, hidden/stale/mode states, full-height framebuffer shading, transforms and gap restore.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--close-up", action="store_true")
    parser.add_argument("--delta-candle", action="store_true")
    parser.add_argument("--screenshot", type=Path)
    args = parser.parse_args()
    context = dcg.Context()
    app = Mockup(context)
    context.viewport.initialize(title="Association mockup V3 / clustered receipts", width=1250, height=980,
                                visible=not args.smoke, always_submit_to_gpu=True)
    context.viewport.wait_for_input = False
    context.viewport.retrieve_framebuffer = bool(args.smoke or args.screenshot)
    try:
        if args.smoke:
            smoke(context, app)
        app.view(args.close_up)
        if args.delta_candle:
            app.delta_view()
        for _ in range(6):
            context.viewport.render_frame()
        if args.screenshot:
            from PIL import Image
            import numpy as np
            Image.fromarray(np.asarray(context.viewport.framebuffer.read())[::-1]).save(args.screenshot)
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
