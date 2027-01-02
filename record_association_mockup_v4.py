"""V4: native curved association links with screen-space bend and shape bias.

All records, aligned delta candles and timing decoration come from V3. No
production renderer, provider or notebook integration is added. Requires the
DearCyGui build exposing DrawPlotLink.bend_ratio and DrawPlotLink.curve_references;
there is no straight-link fallback or Python endpoint projection.

Run: .venv-dcg/Scripts/python.exe record_association_mockup_v4.py
Smoke: same command with --smoke --screenshot record-association-v4-curved.png
"""
import argparse
from importlib.metadata import version
from pathlib import Path
from time import sleep

import dearcygui as dcg

from record_association_mockup_v3 import Mockup as ReceiptMockup, smoke as receipt_smoke


class _HoverDrawTracker(dcg.CustomHandler):
    """Collect only this frame's drawn hit regions, then inspect after the plot.

    Like DearCyFi's _DrawnHoverCondition, never trust hidden children's stale
    hover state. Native buttons pick one winner; projected bounds retain all
    geometrically overlapping candidates without claiming click ownership.
    """

    def __init__(self, context, app):
        super().__init__(context)
        self.app = app
        self.drawn = []
        self.ready = False

    def check_can_bind(self, item):
        return isinstance(item, (dcg.DrawInvisibleButton, dcg.Plot))

    def check_status(self, item):
        return True

    def run(self, item):
        if isinstance(item, dcg.DrawInvisibleButton):
            self.drawn.append(item)
        else:
            self.app.refresh_hover(self.drawn)
            self.drawn.clear()
            self.ready = True


class _InspectionCondition(dcg.CustomHandler):
    def __init__(self, context, app):
        super().__init__(context)
        self.app = app

    def check_can_bind(self, item):
        return isinstance(item, dcg.Plot)

    def check_status(self, item):
        tracker = self.app.hover_tracker
        drawn, tracker.ready = tracker.ready, False
        return drawn and self.app.tooltips and bool(self.app.hovered_records)


class Mockup(ReceiptMockup):
    default_bend_px = 60.0
    default_curve_bias = .5
    default_bend_ratio = .15

    def __init__(self, context):
        self.bend_px = self.default_bend_px
        self.curve_bias = self.default_curve_bias
        self.bend_ratio = self.default_bend_ratio
        self.adaptive_bend = True
        self.outward = True
        self.curve_groups = []
        self.curve_updates = 0
        self._curve_source_state = None
        self.records = dict(self.records)
        self.tooltips = True
        self.hover_targets = {}
        self.hovered_records = ()
        self.interval_records = ()
        self.hover_key = None
        self.hover_text = ""
        self.tooltip_text = None
        self.hover_tracker = _HoverDrawTracker(context, self)
        super().__init__(context)
        self.plot.handlers = [*self.plot.handlers, self.hover_tracker]
        self.tooltip_condition = _InspectionCondition(context, self)
        with dcg.Tooltip(context, parent=self.plot.parent, target=self.plot,
                         condition_from_handler=self.tooltip_condition, delay=0.) as self.tooltip:
            self.tooltip_text = dcg.Text(context, value="")

    def build_controls(self):
        super().build_controls()
        context = self.controls.context
        with self.controls.window:
            self.tooltip_control = dcg.Checkbox(context, before=self.group_control,
                label="Record tooltips", value=self.tooltips,
                callback=lambda s, t, v: self.set_tooltips(v))
            dcg.Text(context, before=self.group_control,
                value="Hover bodies, wicks, quotes or dots: all overlaps and interval revisions, not clicks.")
            self.adaptive_control = dcg.Checkbox(context, before=self.group_control,
                label="Adaptive bend", value=self.adaptive_bend,
                callback=lambda s, t, v: self.set_curve(adaptive_bend=v))
            self.outward_control = dcg.Checkbox(context, before=self.group_control,
                label="Bow away from group", value=self.outward,
                callback=lambda s, t, v: self.set_curve(outward=v))
            self.ratio_control = dcg.Slider(context, before=self.group_control,
                label="Bend / endpoint distance cap", min_value=0., max_value=.4,
                value=self.bend_ratio, callback=lambda s, t, v: self.set_curve(bend_ratio=v))
            self.bend_control = dcg.Slider(context, before=self.group_control,
                label="Curve bend / maximum (screen px; signed)", min_value=-160., max_value=160.,
                value=self.bend_px, callback=lambda s, t, v: self.set_curve(bend_px=v))
            self.bias_control = dcg.Slider(context, before=self.group_control,
                label="Curve bias (0=first end, 1=second end)", min_value=0., max_value=1.,
                value=self.curve_bias, callback=lambda s, t, v: self.set_curve(curve_bias=v))
            with dcg.HorizontalLayout(context, before=self.group_control):
                self.flip_button = dcg.Button(context, label="Flip bow", enabled=not self.outward,
                    callback=lambda *_: self.set_curve(bend_px=-self.bend_px))
                dcg.Button(context, label="Straight links",
                    callback=lambda *_: self.set_curve(bend_px=0.))
                dcg.Button(context, label="Reset curve", callback=self.reset_curve)
            dcg.Text(context, before=self.group_control,
                value="Adaptive: min(maximum bend, ratio x screen distance); outward: native group centroid.")
            dcg.Text(context, before=self.group_control,
                value="Both off: manual signed bend. Bias and exact record anchors stay unchanged.")
        self.plot.label = "Adaptive outward associations: premium / SPY / delta"

    def set_curve(self, *, bend_px=None, curve_bias=None, bend_ratio=None,
                  adaptive_bend=None, outward=None):
        # Style-only updates: native drawing owns all endpoint projection.
        for name, value, control in [
                ("bend_px", bend_px, self.bend_control),
                ("curve_bias", curve_bias, self.bias_control),
                ("bend_ratio", bend_ratio, self.ratio_control),
                ("adaptive_bend", adaptive_bend, self.adaptive_control),
                ("outward", outward, self.outward_control)]:
            if value is not None:
                setattr(self, name, value)
                control.value = value
        self.ratio_control.enabled = self.adaptive_bend
        self.flip_button.enabled = not self.outward
        self.apply_curve()
        self.context.viewport.wake()

    def group_references(self, members):
        points, axes = [], []
        for rid in members:
            if self.available(rid) != "resolved":
                continue
            time, y, axis, _ = self.records[rid]
            if self.sources[axis].show and self.sources[axis].enabled:
                points.append((self.x(time), y))
                axes.append((dcg.Axis.X1, (dcg.Axis.Y1, dcg.Axis.Y2, dcg.Axis.Y3)[axis]))
        return tuple(points), tuple(axes)

    def apply_curve(self):
        self.curve_updates += 1
        for members, links in self.curve_groups:
            references = self.group_references(members) if self.outward else ((), ())
            for link in links:
                link.configure(bend_px=self.bend_px, curve_bias=self.curve_bias,
                    bend_ratio=self.bend_ratio if self.adaptive_bend else None,
                    curve_references=references)

    def reset_curve(self, *_):
        self.set_curve(bend_px=self.default_bend_px, curve_bias=self.default_curve_bias,
                       bend_ratio=self.default_bend_ratio, adaptive_bend=True, outward=True)

    def rebuild(self):
        self.clear_hover()
        self.hover_targets = {}
        self.hover_tracker.drawn.clear()
        self.curve_groups = []
        super().rebuild()
        # Match V3's exact declared-edge construction order, not coordinates.
        # References use every eligible member, including highlight-only repeats.
        links = iter(self.links)
        for members, edges, _ in self.groups.values():
            group_links = [next(links) for left, right in edges
                           if self.available(left) == self.available(right) == "resolved"]
            self.curve_groups.append((members, group_links))
        self.apply_curve()
        for rid, (time, y, axis, kind) in self.records.items():
            if self.available(rid) != "resolved":
                continue
            x = self.x(time)
            if kind == "candle":
                opening, high, low, close = self.candle_values[rid]
                regions = [("body", (x-self.candle_half_width, min(opening, close)),
                            (x+self.candle_half_width, max(opening, close))),
                           ("wick", (x, low), (x, high))]
            elif kind == "quote":
                regions = [("quote", (x, y-.04), (x, y+.04))]
            else:
                regions = [("point", (x, y), (x, y))]
            for part, p1, p2 in regions:
                self.hover_targets[rid, part] = dcg.DrawInvisibleButton(self.context,
                    parent=self.sources[axis], p1=p1, p2=p2, min_side=8., button=0,
                    capture_mouse=False, no_input=True, user_data=(rid, part), handlers=[self.hover_tracker])

    def set_tooltips(self, enabled):
        self.tooltips = enabled
        self.tooltip_control.value = enabled
        self.clear_hover()
        self.context.viewport.wake()

    def clear_hover(self):
        self.hover_key = None
        self.hovered_records = self.interval_records = ()
        self.hover_text = ""
        self.hover_tracker.ready = False
        if self.tooltip_text is not None:
            self.tooltip_text.value = ""

    def record_visible(self, rid):
        if self.available(rid) != "resolved":
            return False
        axis = self.records[rid][2]
        source = self.sources[axis]
        return source.show and source.enabled and (self.plot.Y1, self.plot.Y2, self.plot.Y3)[axis].enabled

    def refresh_hover(self, drawn):
        if (not self.tooltips or not self.plot.state.hovered
                or any(source.legend_state.hovered for source in (*self.sources, self.meta))
                or not self.plot.X1.min <= self.plot.X1.mouse_coord <= self.plot.X1.max
                or not self.plot.Y1.min <= self.plot.Y1.mouse_coord <= self.plot.Y1.max):
            self.clear_hover()
            return
        mouse_x, mouse_y = self.context.get_mouse_position()
        hits = {}
        for button in drawn:
            rid, part = button.user_data
            if not self.record_visible(rid):
                continue
            x, y = button.state.pos_to_viewport
            width, height = button.state.rect_size
            if x <= mouse_x <= x + width and y <= mouse_y <= y + height:
                hits.setdefault(rid, []).append(part)
        intervals = {(self.records[rid][2], self.intervals[rid]) for rid in hits if rid in self.intervals}
        related = tuple(rid for rid in self.records if rid not in hits and rid in self.intervals
                        and (self.records[rid][2], self.intervals[rid]) in intervals
                        and self.record_visible(rid))
        key = tuple((rid, tuple(parts)) for rid, parts in hits.items()), related
        if key == self.hover_key:
            return
        self.hover_key = key
        self.hovered_records, self.interval_records = tuple(hits), related
        lines = [f"Under pointer: {len(hits)} record(s); other same-source interval records: {len(related)}",
                 "Synthetic fixture; geometric overlap is not an association or record identity."]
        for rid in (*hits, *related):
            tag = "under pointer: " + "/".join(hits[rid]) if rid in hits else "same interval; not under pointer"
            lines.extend(self.describe_record(rid, tag))
        self.hover_text = "\n".join(lines)
        self.tooltip_text.value = self.hover_text

    def describe_record(self, rid, tag):
        time, y, axis, kind = self.records[rid]
        name = ("Option premium candle" if rid == "option-candle" else
                "Projected delta candle (supplied scenario)" if rid == "delta-candle" else
                "Projected delta midpoint (supplied scenario)" if rid == "greek-mid" else
                "SPY candle" if kind == "candle" else
                "Option quote" if kind == "quote" else "Broker delta (supplied synthetic)")
        lines = [f"\n{rid} | {name} | {tag}", f"  Series: {self.sources[axis].label}; Y{axis+1}"]
        if rid in self.calculation_times:
            lines.append(f"  Source-aligned X={time:g}s; calculation={self.calculation_times[rid]:g}s")
        else:
            lines.append(f"  Receipt={time:g}s; plotted X={self.x(time):g}s; value={y:g}")
        if kind == "candle":
            opening, high, low, close = self.candle_values[rid]
            lines.append(f"  O={opening:g} H={high:g} L={low:g} C={close:g}")
            lo, hi = self.intervals[rid]
            count = sum(self.record_visible(other) and self.records[other][2] == axis
                        and self.intervals.get(other) == (lo, hi) for other in self.records)
            lines.append(f"  Source interval=[{lo:g}, {hi:g}]; {count} visible record(s) in this series/interval")
            revision = {"c-early": "early", "c-late": "revised", "c-repeat": "identical-payload repeat; distinct ID"}.get(rid)
            if revision:
                lines.append(f"  Revision: {revision}")
        groups = [gid for gid, (members, _, _) in self.groups.items() if rid in members]
        lines.append("  Groups: " + ("; ".join(groups) if groups else "none (unused source record)"))
        for gid in groups:
            neighbors = [right if left == rid else left for left, right in self.groups[gid][1]
                         if rid in (left, right)]
            lines.append("  Declared links: " + (", ".join(neighbors) if neighbors else "none (highlight only)"))
        return lines

    def gate(self, *_):
        super().gate()
        # Only discrete source visibility changes refresh references. Native
        # drawing handles changing axis transforms and disabled reference axes.
        state = tuple((source.show, source.enabled) for source in self.sources)
        if state != self._curve_source_state:
            self._curve_source_state = state
            self.apply_curve()


def smoke(context, app):
    import numpy as np

    # Reuse the fixture's native lifecycle, shading, hollow-body, hidden/stale,
    # independent-axis, gap, midpoint and exact aligned-anchor checks once.
    receipt_smoke(context, app)

    def frames():
        for _ in range(6):
            context.inject_mouse_pos(-10, -10)
            context.viewport.render_frame()
            app.controls.render()
            sleep(.01)

    def image():
        return np.asarray(context.viewport.framebuffer.read()).copy()

    def anchors():
        return [(tuple(link.p1), tuple(link.p2), link.p1_axes, link.p2_axes)
                for link in app.links]

    def assert_shape():
        assert all(link.bend_px == app.bend_px and link.curve_bias == app.curve_bias
                   and link.bend_ratio == (app.bend_ratio if app.adaptive_bend else None)
                   for link in app.links)
        for members, group_links in app.curve_groups:
            expected = app.group_references(members) if app.outward else ((), ())
            assert all(link.curve_references == expected for link in group_links)
        assert app.flip_button.enabled == (not app.outward)
        assert app.ratio_control.enabled == app.adaptive_bend

    app.delta_view()
    app.reset_curve()
    app.set_curve(adaptive_bend=False, outward=False)
    frames()
    original_data = dict(app.records)
    original_candles = dict(app.candle_values)
    links, refreshes, endpoints = list(app.links), app.refreshes, anchors()
    assert_shape()
    assert app.meta.ignore_fit
    curved = image()
    app.set_curve(bend_px=0.)
    frames()
    assert_shape()
    straight = image()
    assert np.count_nonzero(np.any(curved != straight, axis=2)) > 100
    assert app.links == links and app.refreshes == refreshes and anchors() == endpoints

    # Both bend signs and the full bias range are rendered; changing the bias
    # must change the curve rather than merely storing a UI value.
    images = {}
    for bend in (-60., 60.):
        for bias in (0., .5, 1.):
            app.set_curve(bend_px=bend, curve_bias=bias)
            frames()
            assert_shape()
            assert app.links == links and app.refreshes == refreshes and anchors() == endpoints
            images[bend, bias] = image()
        assert np.count_nonzero(np.any(images[bend, 0.] != images[bend, 1.], axis=2)) > 100
    assert np.count_nonzero(np.any(images[-60., .5] != images[60., .5], axis=2)) > 100
    app.set_curve(bend_px=0., curve_bias=0.)
    frames()
    assert np.array_equal(image(), straight)
    app.set_curve(curve_bias=1.)
    frames()
    assert np.array_equal(image(), straight)
    app.reset_curve()

    # Four independent policy combinations, reversible without recreating
    # links or losing the stored manual shape. Native paths must actually differ.
    app.set_curve(bend_px=-60., curve_bias=.25, bend_ratio=.15)
    policies = {}
    for adaptive in (False, True):
        for outward in (False, True):
            app.set_curve(adaptive_bend=adaptive, outward=outward)
            frames()
            assert_shape()
            assert app.bend_px == -60. and app.curve_bias == .25 and app.bend_ratio == .15
            assert app.links == links and app.refreshes == refreshes and anchors() == endpoints
            policies[adaptive, outward] = image()
    assert np.count_nonzero(np.any(policies[False, False] != policies[True, False], axis=2)) > 100
    assert np.count_nonzero(np.any(policies[True, False] != policies[True, True], axis=2)) > 100
    app.set_curve(bend_ratio=0.)
    frames()
    zero_ratio = image()
    app.set_curve(bend_px=0.)
    frames()
    assert np.array_equal(zero_ratio, image())
    app.reset_curve()

    # Independent axis navigation retains the same native link objects and
    # source anchors; Python never reprojects their endpoints on a render hook.
    updates = app.curve_updates
    for axis, lo, hi in [(app.plot.Y1, 1.7, 2.9), (app.plot.Y2, 500.8, 503.2),
                         (app.plot.Y3, .3, .7), (app.plot.X1, 112., 128.),
                         (app.plot.X1, 114., 130.)]:
        axis.configure(min=lo, max=hi, no_initial_fit=True)
        context.viewport.render_frame()
        assert app.curve_updates == updates
        frames()
        assert app.links == links and app.refreshes == refreshes and anchors() == endpoints
        assert app.curve_updates == updates
        assert_shape()
    context.viewport.configure(width=1150, height=940)
    context.viewport.render_frame()
    frames()
    assert app.curve_updates == updates and anchors() == endpoints
    context.viewport.configure(width=1250, height=980)
    assert app.records == original_data and app.candle_values == original_candles

    # Even a large visible bow contributes no extra fitted extent on any axis.
    fits = []
    for bend in (0., 160.):
        app.set_curve(bend_px=bend)
        for axis in (app.plot.X1, app.plot.Y1, app.plot.Y2, app.plot.Y3):
            axis.fit()
        frames()
        fits.append([(axis.min, axis.max) for axis in
                     (app.plot.X1, app.plot.Y1, app.plot.Y2, app.plot.Y3)])
    assert np.allclose(fits[0], fits[1])

    # Existing fixture rebuild paths must retain the chosen curve style.
    app.set_curve(bend_px=-45., curve_bias=.25, bend_ratio=.12,
                  adaptive_bend=False, outward=True)
    for name, value in [("hidden_source", True), ("hidden_source", False),
                        ("stale", True), ("stale", False),
                        ("midpoint", False), ("midpoint", True),
                        ("collapsed", True), ("collapsed", False)]:
        app.change(name, value)
        frames()
        assert_shape()
    assert len(app.links) == 9
    assert app.bend_ratio == .12 and not app.adaptive_bend and app.outward

    # Source legend changes refresh group references once, without rebuilding.
    current_links, current_refreshes = list(app.links), app.refreshes
    app.sources[1].enabled = False
    frames()
    assert_shape()
    assert all(axes[1] != dcg.Axis.Y2 for link in app.links
               for axes in link.curve_references[1])
    app.sources[1].enabled = True
    frames()
    assert_shape()
    assert app.links == current_links and app.refreshes == current_refreshes

    # Native probe: both group sides, center tie, unavailable references,
    # ratio cap, short and coincident endpoints, without source-data mutations.
    app.delta_view()
    probe = dcg.DrawPlotLink(context, parent=app.meta, p1=(116., 2.15), p2=(122., 2.35),
        p1_axes=(dcg.Axis.X1, dcg.Axis.Y1), p2_axes=(dcg.Axis.X1, dcg.Axis.Y1),
        bend_px=60., bend_ratio=.15, color=(255, 255, 255, 255), thickness_px=3.)

    def probe_image(**settings):
        probe.configure(**settings)
        frames()
        return image()

    positive = probe_image(bend_px=60.)
    negative = probe_image(bend_px=-60.)
    above = probe_image(curve_references=(((119., 2.45),), ((dcg.Axis.X1, dcg.Axis.Y1),)))
    below = probe_image(curve_references=(((119., 2.05),), ((dcg.Axis.X1, dcg.Axis.Y1),)))
    assert np.array_equal(above, positive) and np.array_equal(below, negative)
    tie = probe_image(curve_references=(((119., 2.25),), ((dcg.Axis.X1, dcg.Axis.Y1),)))
    assert np.array_equal(tie, positive)
    assert np.array_equal(probe_image(curve_references=((), ())), negative)
    assert np.array_equal(probe_image(curve_references=(((float("nan"), 2.25),),
        ((dcg.Axis.X1, dcg.Axis.Y1),))), negative)
    app.plot.Y2.enabled = False
    disabled = probe_image(curve_references=(((119., 502.),), ((dcg.Axis.X1, dcg.Axis.Y2),)))
    assert np.array_equal(disabled, probe_image(curve_references=((), ())))
    app.plot.Y2.enabled = True
    fixed = probe_image(bend_ratio=None)
    assert np.array_equal(fixed, probe_image(bend_ratio=1.e6))
    short = probe_image(p2=(116.02, 2.15), bend_ratio=.15)
    short_fixed = probe_image(bend_ratio=None)
    assert np.count_nonzero(np.any(short != short_fixed, axis=2)) > 50
    coincident = probe_image(p2=probe.p1, bend_ratio=.15)
    assert np.array_equal(coincident, probe_image(bend_px=0.))
    probe.delete_item()

    # Exercise a real slider gesture in the controls viewport and its callback.
    app.controls.open(visible=False)
    app.controls.context.viewport.retrieve_framebuffer = True
    frames()
    position = app.bend_control.state.pos_to_viewport
    size = app.bend_control.state.rect_size
    assert size[0] > 0 and size[1] > 0
    point = (position[0] + min(100., size[0] / 2), position[1] + size[1] / 2)
    controls = app.controls.context
    controls.inject_mouse_pos(*point)
    controls.inject_mouse_down(dcg.MouseButton.LEFT)
    app.controls.render()
    controls.inject_mouse_pos(*point)
    controls.inject_mouse_up(dcg.MouseButton.LEFT)
    app.controls.render()
    frames()
    assert app.bend_px != -45. and app.bend_control.value == app.bend_px
    assert_shape()
    app.reset_curve()
    frames()
    for control, name in [(app.adaptive_control, "adaptive_bend"), (app.outward_control, "outward")]:
        for expected in (False, True):
            position, size = control.state.pos_to_viewport, control.state.rect_size
            point = (position[0] + 8., position[1] + size[1] / 2)
            controls.inject_mouse_pos(*point)
            controls.inject_mouse_down(dcg.MouseButton.LEFT)
            app.controls.render()
            controls.inject_mouse_pos(*point)
            controls.inject_mouse_up(dcg.MouseButton.LEFT)
            app.controls.render()
            frames()
            assert getattr(app, name) == expected
            assert app.bend_px == 60. and app.curve_bias == .5 and app.bend_ratio == .15
            assert_shape()
    app.controls.hide()
    hover_smoke(context, app)
    print(f"PASS V4 (DearCyGui {version('dearcygui')}): native adaptive/outward framebuffer "
          "comparison, all toggle combinations and gestures, short/long/coincident links, "
          "group sides/ties/unavailable references, both bend signs, bias 0/0.5/1, "
          "unchanged anchors, independent axes/X/resize with zero Python shape updates, "
          "fit exclusion, rebuild/visibility persistence and native bend-slider gesture.", flush=True)


def hover_smoke(context, app):
    import numpy as np
    from PIL import Image

    def frames(point=(-10., -10.)):
        for _ in range(6):
            context.inject_mouse_pos(*point)
            context.viewport.render_frame()
            app.controls.render()
            sleep(.01)

    def center(rid, part):
        button = app.hover_targets[rid, part]
        x, y = button.state.pos_to_viewport
        width, height = button.state.rect_size
        return x + width / 2, y + height / 2

    app.delta_view()
    frames()
    links, updates = list(app.links), app.curve_updates
    for rid in ("q2", "a2", "greek-mid"):
        frames(center(rid, "quote" if rid == "q2" else "point"))
        assert rid in app.hovered_records and rid in app.hover_text
        assert app.tooltip.state.visible and app.tooltip_text.state.visible
    assert "Broker delta" in app.describe_record("a2", "under pointer")[0]
    frames(center("a2", "point"))
    assert "Declared links: q2" in app.hover_text
    assert app.links == links and app.curve_updates == updates

    # Hollow bodies overlap across independent Y scales at the same X. Both
    # records must be identified, not whichever native button wins hover.
    left = app.hover_targets["option-candle", "body"].state
    right = app.hover_targets["delta-candle", "body"].state
    lo = [max(left.pos_to_viewport[i], right.pos_to_viewport[i]) for i in (0, 1)]
    hi = [min(left.pos_to_viewport[i]+left.rect_size[i], right.pos_to_viewport[i]+right.rect_size[i])
          for i in (0, 1)]
    assert all(hi[i] > lo[i] for i in (0, 1))
    point = tuple((lo[i]+hi[i])/2 for i in (0, 1))
    frames(point)
    assert {"option-candle", "delta-candle"} <= set(app.hovered_records)
    assert "Y1" in app.hover_text and "Y3" in app.hover_text
    assert app.tooltip.state.visible
    Image.fromarray(np.asarray(context.viewport.framebuffer.read())[::-1]).save("record-association-v4-overlap-tooltip.png")
    app.change("hollow_bodies", False)
    frames(point)
    assert {"option-candle", "delta-candle"} <= set(app.hovered_records)
    app.change("hollow_bodies", True)
    frames()
    # Hover regions must not steal a normal left-button chart pan. Establish
    # the hovered window before pressing, as a real mouse gesture does.
    frames(point)
    before_pan = app.plot.X1.min
    context.inject_mouse_pos(*point)
    context.inject_mouse_down(dcg.MouseButton.LEFT)
    context.viewport.render_frame()
    for offset in (15., 30., 45.):
        context.inject_mouse_pos(point[0]+offset, point[1])
        context.viewport.render_frame()
    context.inject_mouse_pos(point[0]+45., point[1])
    context.inject_mouse_up(dcg.MouseButton.LEFT)
    context.viewport.render_frame()
    frames()
    assert not np.isclose(app.plot.X1.min, before_pan)

    # A wick-only hit still lists all three revisions, not deduplicated values.
    app.select(None, None, "minute 60 / revisions")
    app.view(True)
    frames()
    button = app.hover_targets["c-late", "wick"]
    x, y = button.state.pos_to_viewport
    point = (x + button.state.rect_size[0]/2, y + 2.)
    frames(point)
    assert "c-late" in app.hovered_records
    assert {"c-early", "c-repeat"} <= set(app.interval_records)
    assert "identical-payload repeat; distinct ID" in app.hover_text
    assert "3 visible record(s)" in app.hover_text
    Image.fromarray(np.asarray(context.viewport.framebuffer.read())[::-1]).save("record-association-v4-revision-tooltip.png")

    # Explicit alternate synthetic input, not a renderer offset: two identical
    # observations at the exact same receipt/OHLC retain separate record IDs.
    original = app.records["c-repeat"]
    app.records["c-repeat"] = app.records["c-late"]
    app.rebuild()
    frames()
    frames(center("c-late", "body"))
    assert {"c-late", "c-repeat"} <= set(app.hovered_records)
    assert "c-early" in app.interval_records
    app.records["c-repeat"] = original
    app.rebuild()
    frames()
    point = center("c-late", "body")
    frames(point)
    app.sources[1].enabled = False
    frames(point)
    assert not app.hovered_records and not app.tooltip.state.visible
    app.sources[1].enabled = True
    frames(point)
    assert "c-late" in app.hovered_records
    app.plot.Y2.enabled = False
    frames(point)
    assert not app.hovered_records and not app.tooltip.state.visible
    app.plot.Y2.enabled = True
    frames()
    frames(center("c-late", "body"))
    app.change("hidden_source", True)
    frames(point)
    assert not app.hovered_records and not app.tooltip.state.visible
    app.change("hidden_source", False)
    app.delta_view()
    frames()
    point = center("q2", "quote")
    frames(point)
    app.change("stale", True)
    frames(point)
    assert "q2" not in app.hovered_records and "q2" not in app.interval_records
    app.change("stale", False)
    frames()
    point = center("a2", "point")
    frames(point)
    app.set_tooltips(False)
    frames(point)
    assert not app.hovered_records and not app.tooltip.state.visible
    app.set_tooltips(True)
    frames(point)
    assert "a2" in app.hovered_records
    app.meta.show = False
    frames(point)
    assert "a2" in app.hovered_records  # Source inspection is independent.
    app.meta.show = True
    frames()
    assert not app.hovered_records and not app.tooltip.state.visible
    for name, value in [("collapsed", True), ("collapsed", False), ("midpoint", False), ("midpoint", True)]:
        app.change(name, value)
        app.delta_view()
        frames()
        frames(center("a2", "point"))
        assert "a2" in app.hovered_records and app.tooltip.state.visible
    frames()
    assert all(button.no_input and not button.capture_mouse and not button.children
               for button in app.hover_targets.values())
    print("PASS V4 hover: quotes/scalars/midpoint, hollow/filled cross-axis overlap, wick revisions, "
          "exactly coincident identical repeats, source/axis/stale cleanup, tooltip toggle, "
          "meta independence, collapse/mode rebuild and actual native tooltip rendering.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    views = parser.add_mutually_exclusive_group()
    views.add_argument("--overview", action="store_true")
    views.add_argument("--close-up", action="store_true", help="Minute-60 revision close-up")
    views.add_argument("--delta-candle", action="store_true", help="Aligned delta close-up (default)")
    parser.add_argument("--screenshot", type=Path)
    args = parser.parse_args()
    context = dcg.Context()
    app = Mockup(context)
    context.viewport.initialize(title="Association mockup V4 / native curved links",
        width=1250, height=980, visible=not args.smoke, always_submit_to_gpu=True)
    context.viewport.wait_for_input = False
    context.viewport.retrieve_framebuffer = bool(args.smoke or args.screenshot)
    try:
        if args.smoke:
            smoke(context, app)
        if args.overview:
            app.select(None, None, "None")
            app.view(False)
        elif args.close_up:
            app.select(None, None, "minute 60 / revisions")
            app.view(True)
        else:
            app.delta_view()
        for _ in range(6):
            context.inject_mouse_pos(-10, -10)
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
