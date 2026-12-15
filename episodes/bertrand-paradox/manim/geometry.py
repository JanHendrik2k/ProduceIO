import json
import math
import os
from pathlib import Path

import numpy as np
from manim import (
    Arc, Circle, Create, DashedLine, Dot, FadeIn, FadeOut, LaggedStart, Line,
    Polygon, Scene, Text, ValueTracker, VGroup, always_redraw, config, smooth,
)

PAPER = '#080a0d'
WHITE = '#e8e7de'
MUTED = '#697786'
GOLD = '#f6ba63'
TEAL = '#69e0c3'
RADIUS = 3.18
CENTER = np.array([0.0, .12, 0.0])

config.background_color = PAPER
config.frame_width = 9.6
config.frame_height = 8.9


def xy(x, y):
    return CENTER + np.array([x, y, 0.0])


def polar(degrees, radius=RADIUS):
    theta = math.radians(degrees)
    return xy(radius * math.cos(theta), radius * math.sin(theta))


def midpoint_chord(midpoint, color):
    normal = midpoint - CENTER
    distance = np.linalg.norm(normal)
    length = math.sqrt(max(0, RADIUS**2 - distance**2))
    tangent = np.array([-normal[1], normal[0], 0.0]) / distance if distance > 1e-9 else np.array([1, 0, 0])
    return Line(midpoint - length * tangent, midpoint + length * tangent, color=color, stroke_width=5)


def circle(radius=RADIUS, color=WHITE, stroke=3, fill=0):
    return Circle(radius=radius, color=color, stroke_width=stroke, fill_color=color, fill_opacity=fill).move_to(CENTER)


def arc(start, length, color, radius=RADIUS, width=5):
    return Arc(start_angle=math.radians(start), angle=math.radians(length), radius=radius,
               arc_center=CENTER, color=color, stroke_width=width)


def label(value, x, y, color=WHITE, size=34):
    return Text(value, font='Arial', font_size=size, color=color).move_to(xy(x, y))


class BertrandGeometry(Scene):
    def lead(self, frames, *animations):
        self.play(*animations, run_time=frames / self.fps, rate_func=smooth)
        self.clock += frames

    def at(self, cue, *animations, frames=14):
        gap = self.cues[cue] - self.clock
        if gap < 0:
            raise ValueError(f'Geometry overlaps the {cue} cue by {-gap} frames.')
        if gap:
            self.wait(gap / self.fps)
            self.clock += gap
        self.lead(frames, *animations)

    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.cues = timeline['cues']
        self.fps = timeline['fps']
        self.clock = 0
        top, left, right = polar(90), polar(210), polar(330)
        middle = (left + right) / 2
        outline = circle().set_stroke(opacity=.75)
        ghost = VGroup(*[
            Line(polar(start), polar(end), color=shade, stroke_width=3).set_stroke(opacity=.58)
            for start, end, shade in [(103, 254, TEAL), (48, 196, GOLD), (151, 342, MUTED)]
        ])
        self.add(outline)
        self.lead(27, LaggedStart(*[Create(item) for item in ghost], lag_ratio=.27))

        trial = midpoint_chord(xy(0, -.74 * RADIUS), TEAL)
        triangle = Polygon(top, left, right, color=GOLD, stroke_width=3.6, fill_opacity=0)
        reference = Line(left, right, color=GOLD, stroke_width=6)
        self.at('draw', FadeOut(ghost), Create(trial), frames=15)
        self.at('odds', Create(triangle), FadeIn(reference), frames=16)

        center = Dot(CENTER, radius=.058, color=WHITE)
        depth = ValueTracker(.74)
        current_mid = lambda: xy(0, -RADIUS * depth.get_value())
        moving = always_redraw(lambda: midpoint_chord(
            current_mid(), TEAL if depth.get_value() < .5 else MUTED,
        ))
        midpoint = always_redraw(lambda: Dot(current_mid(), radius=.083, color=TEAL))
        guide = always_redraw(lambda: DashedLine(CENTER, current_mid(), color=MUTED, stroke_width=2))
        self.at('shortcut', FadeOut(trial), FadeIn(center, midpoint, moving, guide),
                triangle.animate.set_stroke(opacity=.44), frames=18)
        self.at('slide', depth.animate.set_value(.18), frames=29)

        radials = VGroup(*[Line(CENTER, endpoint, color=MUTED, stroke_width=2.7) for endpoint in (top, left, right)])
        rim_arcs = VGroup(arc(90, 120, MUTED, RADIUS + .16, 3.9),
                          arc(210, 120, GOLD, RADIUS + .16, 5.3),
                          arc(330, 120, MUTED, RADIUS + .16, 3.9))
        big_angle = arc(210, 120, GOLD, .78, 4)
        big_text = label('120°', -.07, -1.05, GOLD)
        self.at('angles', FadeOut(moving, midpoint, guide), FadeIn(radials), frames=12)
        self.at('arcs', LaggedStart(*[Create(item) for item in rim_arcs], lag_ratio=.22),
                Create(big_angle), FadeIn(big_text), frames=20)

        cross = Polygon(CENTER, middle, right, color=GOLD, fill_color=GOLD, fill_opacity=.13, stroke_width=0)
        cross.set_z_index(-1)
        bisector = Line(CENTER, middle, color=TEAL, stroke_width=4.8)
        half_angle = arc(270, 60, GOLD, .78, 4.8)
        small_text = label('60°', .67, -.96, GOLD)
        square_mark = VGroup(
            Line(middle + np.array([0, .22, 0]), middle + np.array([.22, .22, 0]), color=WHITE, stroke_width=2),
            Line(middle + np.array([.22, .22, 0]), middle + np.array([.22, 0, 0]), color=WHITE, stroke_width=2),
        )
        mid_mark = Dot(middle, radius=.058, color=TEAL)
        self.at('bisect', FadeOut(big_angle, big_text, rim_arcs), FadeIn(cross, mid_mark, square_mark, small_text),
                Create(bisector), Create(half_angle), frames=17)
        hypotenuse = Line(CENTER, right, color=GOLD, stroke_width=5)
        radius_label = label('R', 1.73, -.69, GOLD)
        half_label = label('R/2', -.55, -.79, TEAL)
        self.at('cosine', Create(hypotenuse), FadeIn(radius_label, half_label), frames=12)

        target = circle(RADIUS / 2, TEAL, 4, .11).set_z_index(-1)
        self.at('target', FadeOut(radials, triangle, reference, cross, square_mark, half_angle, small_text,
                                 radius_label, hypotenuse, mid_mark),
                Create(target), frames=17)

        endpoint_angle = ValueTracker(25)
        pinned = Dot(top, radius=.09, color=WHITE)
        endpoint = always_redraw(lambda: Dot(polar(endpoint_angle.get_value()), radius=.09, color=GOLD))
        rim_chord = always_redraw(lambda: self.rim_line(top, endpoint_angle.get_value()))
        self.at('rim', FadeOut(bisector, half_label), FadeIn(pinned, endpoint, rim_chord), frames=16)
        self.at('rim-sweep', endpoint_angle.animate.set_value(-108), frames=37)
        winner_arc = arc(210, 120, TEAL, RADIUS + .11, 7.3)
        bounds = VGroup(Dot(left, radius=.075, color=TEAL), Dot(right, radius=.075, color=TEAL))
        rim_triangle = Polygon(top, left, right, color=GOLD, stroke_width=2.6, fill_opacity=0)
        rim_triangle.set_stroke(opacity=.38).set_z_index(-1)
        self.at('rim-arc', Create(winner_arc), FadeIn(bounds, rim_triangle), frames=17)

        radius_line = Line(CENTER, polar(0), color=GOLD, stroke_width=4.5)
        distance = ValueTracker(.73)
        radius_mid = lambda: xy(distance.get_value() * RADIUS, 0)
        radius_dot = always_redraw(lambda: Dot(radius_mid(), radius=.09, color=GOLD))
        self.at('radius', FadeOut(pinned, endpoint, rim_chord, winner_arc, bounds, rim_triangle),
                Create(radius_line), frames=15)
        self.at('distance', FadeIn(radius_dot), frames=10)
        radius_chord = always_redraw(lambda: midpoint_chord(
            radius_mid(), TEAL if distance.get_value() < .5 else MUTED,
        ))
        right_mark = always_redraw(lambda: Polygon(
            radius_mid(), radius_mid() + np.array([.22, 0, 0]), radius_mid() + np.array([.22, .22, 0]),
            radius_mid() + np.array([0, .22, 0]), color=WHITE, stroke_width=2, fill_opacity=0,
        ))
        self.at('right-angle', FadeIn(radius_chord, right_mark), frames=14)
        good_radius = Line(CENTER, polar(0, RADIUS / 2), color=TEAL, stroke_width=7.2)
        self.at('good-half', distance.animate.set_value(.31), Create(good_radius), frames=23)

        selected = xy(.20 * RADIUS, .28 * RADIUS)
        disk_dot = Dot(selected, radius=.092, color=GOLD)
        disk_chord = midpoint_chord(selected, TEAL).set_stroke(opacity=.75)
        self.at('disk', FadeOut(radius_line, radius_dot, radius_chord, right_mark, good_radius),
                FadeIn(disk_dot, disk_chord), frames=15)
        dots = self.scatter()
        self.at('scatter', FadeOut(disk_dot, disk_chord),
                LaggedStart(*[FadeIn(point, scale=.53) for point in dots], lag_ratio=.045), frames=29)
        self.at('area', Create(Line(CENTER, polar(0, RADIUS / 2), color=TEAL, stroke_width=3.2)),
                center.animate.set_color(TEAL), frames=14)

        # Remove the area divider with the other full-size geometry before the comparison.
        remaining = list(self.mobjects)
        icons = self.comparison()
        self.at('compare', FadeOut(*remaining), FadeIn(icons, shift=np.array([0, .20, 0])), frames=18)
        if self.clock < timeline['maxFrames']:
            self.wait((timeline['maxFrames'] - self.clock) / self.fps)

    @staticmethod
    def rim_line(top, theta):
        end = polar(theta)
        distance = np.linalg.norm((top + end) / 2 - CENTER)
        return Line(top, end, color=TEAL if distance < RADIUS / 2 else MUTED, stroke_width=5)

    @staticmethod
    def scatter():
        rng = np.random.default_rng(1889)
        points = []
        for angle, radius in zip(rng.uniform(0, 360, 112), np.sqrt(rng.random(112)) * RADIUS):
            is_inside = radius < RADIUS / 2
            point = Dot(polar(angle, radius), radius=.046 if is_inside else .039,
                        color=TEAL if is_inside else MUTED)
            points.append(point)
        return VGroup(*points)

    @staticmethod
    def comparison():
        radius = .95
        rim = VGroup(circle(radius, WHITE, 3), arc(210, 120, TEAL, radius, 5),
                     Dot(polar(90, radius), radius=.048, color=GOLD))
        segment = VGroup(circle(radius, WHITE, 3), Line(CENTER, polar(0, radius), color=GOLD, stroke_width=3),
                         Line(CENTER, polar(0, radius / 2), color=TEAL, stroke_width=5))
        disk = VGroup(circle(radius, WHITE, 3), circle(radius / 2, TEAL, 4, .25))
        for pictogram, x in zip((rim, segment, disk), (-2.84, 0, 2.84)):
            pictogram.move_to(xy(x, .63))
        return VGroup(rim, segment, disk)
