import json
import math
import os
from pathlib import Path

import numpy as np
from manim import (
    Create,
    DashedLine,
    Dot,
    FadeIn,
    FadeOut,
    Line,
    Polygon,
    Rectangle,
    Scene,
    Text,
    UpdateFromAlphaFunc,
    VGroup,
    VMobject,
    config,
    smooth,
)

INK = '#0A0D12'
WHITE = '#F6F8FC'
OUTLINE = '#8393A7'
GUIDE = '#708299'
COLORS = ('#FFD17A', '#B7ABF5', '#75C8F3')
LABELS = ('d₁', 'd₂', 'd₃')
TOP = 581 - 280 * math.sqrt(3)
BASE = 581
STACK_X = 741
STACK_WIDTH = 67
BRACKET_X = 810

config.background_color = INK
config.frame_width = 9
config.frame_height = 8


def to_scene(x, y):
    """Convert proof-video pixels to Manim's centered, upward coordinate system."""
    return np.array([(x - 450) / 100, (400 - y) / 100, 0.0])


VERTICES = np.array([to_scene(355, TOP), to_scene(75, BASE), to_scene(635, BASE)])
APEX, LEFT_CORNER, RIGHT_CORNER = VERTICES
SIDES = ((LEFT_CORNER, RIGHT_CORNER), (RIGHT_CORNER, APEX), (APEX, LEFT_CORNER))


def perpendicular_foot(point, start, end):
    span = end - start
    return start + span * np.dot(point - start, span) / np.dot(span, span)


def distance_segments(point):
    return tuple((perpendicular_foot(point, start, end), point) for start, end in SIDES)


def stack_intervals(point):
    """Return the three exact base-to-top intervals in color order."""
    bottom = LEFT_CORNER[1]
    intervals = []
    for foot, endpoint in distance_segments(point):
        top = bottom + np.linalg.norm(endpoint - foot)
        intervals.append((bottom, top))
        bottom = top
    return tuple(intervals)


def stroke(start, end, color, width):
    return Line(start, end, color=color, stroke_width=width)


def marker(point):
    return VGroup(
        Dot(point, radius=0.177, color=WHITE, fill_opacity=0.16),
        Dot(point, radius=0.098, color=WHITE),
    ).set_z_index(7)


def right_angle(foot, toward_side, toward_point, color, size=.16, width=2.9):
    along = toward_side / np.linalg.norm(toward_side)
    away = toward_point / np.linalg.norm(toward_point)
    return VMobject(color=color, stroke_width=width).set_points_as_corners(
        [foot + size * along, foot + size * (along + away), foot + size * away]
    )


def measurements(point, *, show_marks=False):
    lines = VGroup()
    marks = VGroup()
    for (start, end), (foot, endpoint), color in zip(SIDES, distance_segments(point), COLORS):
        lines.add(stroke(foot, endpoint, color, 6.2))
        marks.add(right_angle(foot, end - start, endpoint - foot, color))
    if not show_marks:
        marks.set_stroke(opacity=0)
    return VGroup(lines, marks).set_z_index(4)


def tag(text, center, color=WHITE, height=.31):
    return Text(text, font='Arial', weight='BOLD', color=color).set_height(height).move_to(center)


def proof_labels(point):
    offsets = (to_scene(415, 400), to_scene(463, 428), to_scene(432, 426))
    return VGroup(*(
        tag(label, (foot + endpoint) / 2 + offset, color)
        for label, (foot, endpoint), color, offset in zip(LABELS, distance_segments(point), COLORS, offsets)
    )).set_z_index(6)


def side_ticks(color=WHITE):
    ticks = VGroup()
    for start, end in SIDES:
        center = (start + end) / 2
        span = end - start
        normal = np.array([-span[1], span[0], 0]) / np.linalg.norm(span)
        ticks.add(stroke(center - .103 * normal, center + .103 * normal, color, 4.3))
    return ticks.set_z_index(5)


def side_labels():
    centers = (to_scene(355, 612), to_scene(532, 318), to_scene(179, 318))
    return VGroup(*(tag('s', center, color, .28) for center, color in zip(centers, COLORS))).set_z_index(6)


def stack_band(bottom, top, color):
    x = to_scene(STACK_X, 400)[0]
    return Rectangle(
        width=STACK_WIDTH / 100,
        height=top - bottom,
        stroke_color=INK,
        stroke_width=2.4,
        fill_color=color,
        fill_opacity=1,
    ).move_to([x, (bottom + top) / 2, 0])


def stack_bands(point):
    return VGroup(*(
        stack_band(bottom, top, color)
        for (bottom, top), color in zip(stack_intervals(point), COLORS)
    )).set_z_index(3)


def stack_label_position(bottom, top):
    return np.array([to_scene(STACK_X + 6, 400)[0], (bottom + top) / 2, 0])


def stack_tags(point):
    return VGroup(*(
        tag(label, stack_label_position(bottom, top), INK, .245)
        for (bottom, top), label in zip(stack_intervals(point), LABELS)
    )).set_z_index(5)


def height_comparison():
    guides = VGroup(*(
        DashedLine(to_scene(left, y), to_scene(BRACKET_X - 12, y),
                   dash_length=.078, dashed_ratio=.52, color=GUIDE, stroke_width=1.8)
        for left, y in ((373, TOP), (650, BASE))
    ))
    rail = VGroup(
        stroke(to_scene(BRACKET_X, TOP), to_scene(BRACKET_X, BASE), WHITE, 2.8),
        *(stroke(to_scene(BRACKET_X - 11, y), to_scene(BRACKET_X + 11, y), WHITE, 2.8)
          for y in (TOP, BASE)),
    )
    return VGroup(guides, rail).set_z_index(2)


def whole_altitude():
    foot = to_scene(355, BASE)
    height = DashedLine(foot, APEX, dash_length=.105, dashed_ratio=.59,
                        color=WHITE, stroke_width=3.6)
    angle = right_angle(foot, RIGHT_CORNER - foot, APEX - foot, WHITE, size=.18)
    return VGroup(height, angle, tag('H', to_scene(388, 235))).set_z_index(5)


def align_segment(source, target):
    """Translate and rotate a copy in place while preserving its length."""
    start, end = source.get_start_and_end()
    midpoint = (start + end) / 2
    span = end - start
    angle = math.atan2(span[1], span[0])
    turn = math.pi / 2 - angle
    turn = (turn + math.pi) % (2 * math.pi) - math.pi
    half = np.linalg.norm(span) / 2

    def update(line, alpha):
        center = (1 - alpha) * midpoint + alpha * target
        theta = angle + alpha * turn
        arm = half * np.array([math.cos(theta), math.sin(theta), 0])
        line.put_start_and_end_on(center - arm, center + arm)

    return UpdateFromAlphaFunc(source, update)


class VivianiProof(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.cue_order = tuple(self.cues.values())
        self.end = timeline['maxFrames'] + 3
        self.clock = 0

        self.point = to_scene(310, 378)
        self.show_marks = False
        self.lines = measurements(self.point)
        self.dot = marker(self.point)
        self.outline = Polygon(
            *VERTICES, stroke_color=OUTLINE, stroke_width=3.4,
            fill_color='#111A26', fill_opacity=.7,
        ).set_z_index(-4)
        self.add(self.outline, self.lines, self.dot)

        self.question()
        self.demonstration()
        self.proof()
        self.closing()
        self.wait_to(self.end)

    def wait_to(self, frame):
        if frame > self.clock:
            self.wait((frame - self.clock) / self.fps)
            self.clock = frame

    def play_frames(self, frames, *animations):
        if frames < 1:
            raise ValueError('Overlapping spoken cues in Viviani proof.')
        self.play(*animations, run_time=frames / self.fps, rate_func=smooth)
        self.clock += frames

    def window(self, cue):
        start = self.cues[cue]
        return next((frame for frame in self.cue_order if frame > start), self.end) - start

    def at(self, cue, *animations, frames=16):
        self.wait_to(self.cues[cue])
        self.play_frames(min(frames, self.window(cue)), *animations)

    def move_dot(self, destination):
        origin = self.point
        self.point = destination

        def position(alpha):
            return origin + alpha * (destination - origin)

        def update_measurements(lines, alpha):
            lines.become(measurements(position(alpha), show_marks=self.show_marks))

        return (
            UpdateFromAlphaFunc(self.lines, update_measurements),
            UpdateFromAlphaFunc(self.dot, lambda dot, alpha: dot.move_to(position(alpha))),
        )

    def move_stack(self, origin, destination):
        def position(alpha):
            return origin + alpha * (destination - origin)

        def update_bands(bands, alpha):
            bands.become(stack_bands(position(alpha)))

        def update_tags(tags, alpha):
            for label, (bottom, top) in zip(tags, stack_intervals(position(alpha))):
                label.move_to(stack_label_position(bottom, top))

        return (
            UpdateFromAlphaFunc(self.bands, update_bands),
            UpdateFromAlphaFunc(self.stack_labels, update_tags),
        )

    def question(self):
        self.at('open', *self.move_dot(to_scene(355, 336)), frames=51)
        ticks = side_ticks()
        self.at('equal-sides', FadeIn(ticks), frames=13)
        self.show_marks = True
        self.at('distances', FadeOut(ticks), self.lines[1].animate.set_stroke(opacity=1), frames=14)
        self.at('slide', *self.move_dot(to_scene(355, 512)), frames=54)

    def demonstration(self):
        self.wait_to(self.cues['stack'])
        colors = self.lines[0].copy().set_z_index(6)
        self.add(colors)
        intervals = stack_intervals(self.point)
        window = self.window('stack')
        flight = min(31, max(1, window - 10))
        x = to_scene(STACK_X, 400)[0]
        self.play_frames(flight, *(
            align_segment(line, np.array([x, (bottom + top) / 2, 0]))
            for line, (bottom, top) in zip(colors, intervals)
        ))

        self.bands = stack_bands(self.point)
        self.stack_labels = stack_tags(self.point)
        expansion = min(10, window - flight)
        if expansion:
            self.play_frames(expansion, FadeIn(self.bands), FadeIn(self.stack_labels), FadeOut(colors))
        else:
            self.remove(colors)
            self.add(self.bands, self.stack_labels)

        self.comparison = height_comparison()
        self.at('height', FadeIn(self.comparison[0]), Create(self.comparison[1]), frames=20)
        destination = to_scene(418, 334)
        moving_stack = self.move_stack(self.point, destination)
        self.at('move-again', *self.move_dot(destination), *moving_stack, frames=42)

    def proof(self):
        self.at('why', FadeOut(self.bands), FadeOut(self.stack_labels), FadeOut(self.comparison),
                *self.move_dot(to_scene(322, 394)), frames=27)
        self.joins = VGroup(*(stroke(self.point, corner, OUTLINE, 3.1) for corner in VERTICES)).set_z_index(2)
        self.at('connect', *(Create(join) for join in self.joins), frames=21)

        self.parts = VGroup(*(
            Polygon(start, end, self.point, stroke_width=0, fill_color=color, fill_opacity=.235)
            for (start, end), color in zip(SIDES, COLORS)
        )).set_z_index(-2)
        self.at('little', FadeIn(self.parts), frames=19)
        self.dist_labels = proof_labels(self.point)
        self.at('little-heights', FadeIn(self.dist_labels), frames=18)

        self.sides = VGroup(*(stroke(start, end, color, 5.1) for (start, end), color in zip(SIDES, COLORS)))
        self.sides.set_z_index(1)
        self.ticks = side_ticks()
        self.base_labels = side_labels()
        self.at('bases', FadeIn(self.sides), FadeIn(self.ticks), FadeIn(self.base_labels), frames=21)

        self.at('each-area', self.parts.animate.set_fill(opacity=.31), frames=20)
        self.at('sum-areas', self.parts.animate.set_fill(opacity=.25), frames=20)
        self.altitude = whole_altitude()
        self.at('big-area', Create(self.altitude[0]), FadeIn(self.altitude[1:]),
                self.parts.animate.set_fill(opacity=.105), self.joins.animate.set_opacity(.55), frames=25)

    def closing(self):
        self.bands = stack_bands(self.point)
        self.stack_labels = stack_tags(self.point)
        self.comparison = height_comparison()
        self.at(
            'theorem',
            FadeOut(self.parts), FadeOut(self.joins), FadeOut(self.sides), FadeOut(self.ticks),
            FadeOut(self.dist_labels), FadeOut(self.base_labels), FadeOut(self.altitude),
            FadeIn(self.bands), FadeIn(self.stack_labels), FadeIn(self.comparison),
            frames=23,
        )
        destination = to_scene(276, 435)
        moving_stack = self.move_stack(self.point, destination)
        self.at('recap', *self.move_dot(destination), *moving_stack, frames=48)
