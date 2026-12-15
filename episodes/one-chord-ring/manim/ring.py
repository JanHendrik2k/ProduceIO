import json
import os
from math import hypot
from pathlib import Path

import numpy as np
from manim import (
    Annulus,
    Circle,
    Create,
    Dot,
    FadeIn,
    FadeOut,
    Line,
    MarkupText,
    Polygon,
    RoundedRectangle,
    Scene,
    Text,
    UP,
    UpdateFromAlphaFunc,
    VGroup,
    VMobject,
    config,
    smooth,
)


INK = '#0A0D12'
WHITE = '#F6F8FC'
MUTED = '#B9C5D4'
GOLD = '#FFD17A'
MINT = '#75D6BB'
BLUE = '#80B9FF'
LAVENDER = '#C4B8FA'
CHORD_HIGHLIGHT = '#E3DAFF'

HALF_CHORD = 1.91
CHORD_Y = 1.36
OPENING_HOLE = 1.22
EQUATION_Y = -2.92

config.background_color = INK
config.frame_width = 9
config.frame_height = 8


def point(x, y):
    return np.array([x, y, 0.0])


def center(hole):
    return point(0, CHORD_Y - hole)


def ring_shape(hole):
    # With the chord fixed, its midpoint is always the point of tangency.
    # Pythagoras gives the outer radius from the hole and half-chord lengths.
    radius = hypot(hole, HALF_CHORD)
    if hole > 0:
        fill = Annulus(inner_radius=hole, outer_radius=radius, fill_color=GOLD,
                       fill_opacity=.22, stroke_width=0)
    else:
        fill = Circle(radius=radius, fill_color=GOLD, fill_opacity=.22, stroke_width=0)
    outer = Circle(radius=radius, color=GOLD, stroke_width=4.6)
    inner = Circle(radius=max(hole, .001), color=GOLD, stroke_width=4.0,
                   stroke_opacity=.68 * min(1, hole / .15))
    return VGroup(fill, outer, inner).move_to(center(hole)).set_z_index(-2)


def line(start, end, color, width=5.5):
    return Line(start, end, color=color, stroke_width=width).set_z_index(3)


def measure(value, x, y, color=LAVENDER, *, size=47):
    label = Text(value, font='Arial', weight='BOLD', font_size=size, color=color)
    label.move_to(point(x, y))
    backing = RoundedRectangle(width=label.width + .27, height=label.height + .23,
                               corner_radius=.12, fill_color=INK, fill_opacity=.96,
                               stroke_width=0).move_to(label)
    return VGroup(backing, label).set_z_index(5)


def equation(parts, *, y=EQUATION_Y, size=54):
    markup = ''.join(f'<span foreground="{color}">{content}</span>' for content, color in parts)
    text = MarkupText(markup, font='Arial', weight='BOLD', font_size=size)
    if text.width > 8.0:
        text.scale_to_fit_width(8.0)
    return text.move_to(point(0, y)).set_z_index(6)


class OneChordRing(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.end = timeline['maxFrames'] + 3
        self.clock = 0
        self.hole = OPENING_HOLE
        self.touchpoint = point(0, CHORD_Y)
        self.left = point(-HALF_CHORD, CHORD_Y)
        self.right = point(HALF_CHORD, CHORD_Y)

        self.opening()
        self.compare_rings()
        self.show_triangle()
        self.find_area()
        self.finish_as_disk()
        self.wait_to(self.end)

    def wait_to(self, frame):
        if frame > self.clock:
            self.wait((frame - self.clock) / self.fps, frozen_frame=True)
            self.clock = frame

    def play_frames(self, frames, *animations):
        self.play(*animations, run_time=frames / self.fps, rate_func=smooth)
        self.clock += frames

    def cue_window(self, cue):
        start = self.cues[cue]
        return min((frame for frame in self.cues.values() if frame > start), default=self.end) - start

    def at(self, cue, *animations, frames=21):
        self.wait_to(self.cues[cue])
        self.play_frames(min(frames, self.cue_window(cue)), *animations)

    def opening(self):
        self.ring = ring_shape(self.hole)
        self.left_half = line(self.left, self.touchpoint, LAVENDER)
        self.right_half = line(self.touchpoint, self.right, LAVENDER)
        self.ends = VGroup(*(Dot(end, radius=.060, color=LAVENDER) for end in (self.left, self.right)))
        self.ends.set_z_index(4)
        self.full_measure = measure('10 cm', 0, CHORD_Y + .53)
        self.add(self.ring, self.left_half, self.right_half, self.ends, self.full_measure)

        self.at('measure',
                *(half.animate.set_stroke(color=CHORD_HIGHLIGHT, width=6.7)
                  for half in (self.left_half, self.right_half)),
                *(end.animate.set_color(CHORD_HIGHLIGHT).scale(1.24) for end in self.ends),
                frames=19)

        self.tangent = Dot(self.touchpoint, radius=.078, color=GOLD).set_z_index(4)
        halo = Circle(radius=.25, color=GOLD, stroke_width=3).move_to(self.touchpoint).set_z_index(4)
        self.at('touch', FadeIn(self.tangent, scale=.40), Create(halo),
                *(half.animate.set_stroke(color=LAVENDER, width=5.5)
                  for half in (self.left_half, self.right_half)),
                *(end.animate.set_color(LAVENDER).scale(1 / 1.24) for end in self.ends),
                frames=18)
        fade_frames = min(17, self.cues['reshape'] - self.clock)
        if fade_frames > 0:
            self.play_frames(fade_frames, FadeOut(halo))
        else:
            self.remove(halo)

    def morph_hole(self, target, frames, *animations):
        initial = self.hole

        def interpolate(mobject, alpha):
            mobject.become(ring_shape(initial + (target - initial) * alpha))

        self.play_frames(frames, UpdateFromAlphaFunc(self.ring, interpolate), *animations)
        self.hole = target

    def compare_rings(self):
        self.wait_to(self.cues['reshape'])
        self.morph_hole(2.21, min(72, self.cue_window('reshape')))

    def show_triangle(self):
        origin = center(OPENING_HOLE)
        self.origin_dot = Dot(origin, radius=.065, color=WHITE).set_z_index(4)
        self.inner_radius = line(origin, self.touchpoint, MINT)
        self.inner_label = measure('r', -.36, (origin[1] + CHORD_Y) / 2, MINT, size=47)
        self.wait_to(self.cues['center'])
        self.morph_hole(OPENING_HOLE, min(20, self.cue_window('center') // 2))
        self.play_frames(min(21, self.cues['right-angle'] - self.clock),
                         FadeIn(self.origin_dot), Create(self.inner_radius), FadeIn(self.inner_label))

        size = .22
        self.angle = VMobject(color=WHITE, stroke_width=3.7).set_points_as_corners([
            self.touchpoint + point(0, -size),
            self.touchpoint + point(size, -size),
            self.touchpoint + point(size, 0),
        ]).set_z_index(4)
        self.ticks = VGroup(*(
            line(point(x, CHORD_Y - .094), point(x, CHORD_Y + .094), LAVENDER, width=3.4)
            for x in (-HALF_CHORD / 2, HALF_CHORD / 2)
        )).set_z_index(4)
        self.half_measure = measure('5 cm', HALF_CHORD / 2, CHORD_Y + .42)
        self.at('right-angle', Create(self.angle), FadeIn(self.ticks), frames=17)
        self.at('half-chord', FadeOut(self.full_measure), FadeIn(self.half_measure),
                self.left_half.animate.set_stroke(opacity=.48), frames=20)

        self.outer_radius = line(origin, self.right, BLUE)
        self.outer_label = measure('R', 1.20, .50, BLUE, size=47)
        self.triangle_fill = Polygon(origin, self.touchpoint, self.right, fill_color=BLUE,
                                     fill_opacity=.115, stroke_width=0).set_z_index(-1)
        self.at('outer-radius', FadeIn(self.triangle_fill), Create(self.outer_radius), FadeIn(self.outer_label))

    def find_area(self):
        squares = equation((('R²', BLUE), (' − ', WHITE), ('r²', MINT),
                            (' = ', WHITE), ('(5 cm)²', LAVENDER)))
        self.at('squares', FadeIn(squares, shift=.10 * UP))

        self.area = equation((('πR²', BLUE), (' − ', WHITE), ('πr²', MINT),
                              (' = ', WHITE), ('π(5 cm)²', GOLD)))
        self.at('subtract', FadeOut(squares, shift=.08 * UP), FadeIn(self.area, shift=.10 * UP))

    def finish_as_disk(self):
        self.wait_to(self.cues['collapse'])
        proof = VGroup(self.origin_dot, self.inner_radius, self.inner_label, self.angle, self.ticks,
                       self.outer_radius, self.outer_label, self.triangle_fill)
        self.morph_hole(0, min(145, self.cue_window('collapse')), FadeOut(proof))

        self.at('disk-radius', self.right_half.animate.set_stroke(width=7.3),
                self.half_measure[1].animate.set_color(WHITE), frames=19)

        final_value = equation((('25π cm²', GOLD),), y=-2.0, size=77)
        shift = -.62 * UP
        geometry = VGroup(self.ring, self.left_half, self.right_half, self.ends,
                          self.half_measure, self.tangent)
        self.at('result', geometry.animate.shift(shift), FadeOut(self.area, shift=.12 * UP),
                FadeIn(final_value, shift=.13 * UP), frames=30)
