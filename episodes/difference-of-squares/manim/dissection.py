import json
import os
from pathlib import Path

import numpy as np
from manim import (
    PI, FadeIn, FadeOut, Line, Rectangle, Scene, Text,
    Transform, UpdateFromAlphaFunc, VGroup, config, smooth,
)

INK = '#080c11'
WHITE = '#f6f8fc'
MUTED = '#a7b5c5'
SLATE = '#455868'
MINT = '#75d6bb'
AMBER = '#ffd17a'
CORAL = '#ff897e'

config.background_color = INK
config.frame_width = 9
config.frame_height = 7.7


def point(x, y):
    return np.array([x, y, 0.0])


def label(text, x, y, height=.36, color=WHITE):
    return Text(text, font='Arial', weight='BOLD', color=color).set_height(height).move_to(point(x, y))


def measure(start, end, text, *, color, label_offset):
    along = (end - start) / np.linalg.norm(end - start)
    cap = .075 * point(-along[1], along[0])
    center = (start + end) / 2 + label_offset
    return VGroup(
        Line(start, end, color=color, stroke_width=2.6, stroke_opacity=.7),
        Line(start - cap, start + cap, color=color, stroke_width=2.6),
        Line(end - cap, end + cap, color=color, stroke_width=2.6),
        label(text, *center[:2], height=.32, color=color),
    )


def slab(width, height, x, y, color, opacity):
    return Rectangle(width=width, height=height, color=color, stroke_width=3.5,
                     fill_color=color, fill_opacity=opacity).move_to(point(x, y))


def number_line(left, middle, right, offset):
    line = Line(point(-3.47, -.22), point(3.47, -.22), color=SLATE, stroke_width=3)
    ends = VGroup()
    for x, value in ((-2.9, left), (2.9, right)):
        ends.add(Line(point(x, -.40), point(x, -.04), color=MINT, stroke_width=4),
                 label(value, x, -.88, height=.50))
    center = VGroup(Line(point(0, -.42), point(0, .02), color=WHITE, stroke_width=4),
                    label(middle, 0, -.88, height=.50, color=MINT))
    left_steps = measure(point(-2.9, .46), point(0, .46), offset,
                         color=CORAL, label_offset=point(0, .45))
    right_steps = left_steps.copy().shift(point(2.9, 0))
    return VGroup(line, ends), VGroup(center, left_steps, right_steps)


class Pieces:
    def __init__(self, side, cut):
        self.side = side
        self.cut = cut
        self.height = side - cut
        self.strip_y = -self.height / 2
        self.corner_x = self.height / 2
        self.square = slab(side, side, 0, 0, MINT, .135)
        self.base = slab(side, self.height, 0, cut / 2, MINT, .135)
        self.strip = slab(self.height, cut, -cut / 2, self.strip_y, AMBER, .44)
        self.corner = slab(cut, cut, self.corner_x, self.strip_y, AMBER, .44)

    def original_width(self, text):
        y = self.side / 2 + .21
        return measure(point(-self.side / 2, y), point(self.side / 2, y), text,
                       color=MINT, label_offset=point(0, .32))

    def original_height(self, text):
        x = -self.side / 2 - .22
        return measure(point(x, -self.side / 2), point(x, self.side / 2), text,
                       color=MINT, label_offset=point(-.40, 0))

    def new_width(self, text):
        half = (self.side + self.cut) / 2
        y = self.height / 2 + .21
        return measure(point(-half, y), point(half, y), text,
                       color=MINT, label_offset=point(0, .32))

    def new_height(self, text):
        x = -(self.side + self.cut) / 2 - .23
        return measure(point(x, -self.height / 2), point(x, self.height / 2), text,
                       color=MINT, label_offset=point(-.57, 0))

    def separate_strip(self, distance):
        return self.strip.animate.shift(point(0, -distance))

    def bottom_guide(self, text, distance):
        x = -self.side / 2 - .23
        y = self.strip_y - distance
        return measure(point(x, y - self.cut / 2), point(x, y + self.cut / 2), text,
                       color=AMBER, label_offset=point(-.32, 0))

    def corner_callout(self, text, distance):
        p = point(self.corner_x + self.cut / 2, self.strip_y - distance)
        knee = p + point(.22, -.20)
        end = knee + point(.14, 0)
        return VGroup(Line(p, knee, color=CORAL, stroke_width=2.7),
                      Line(knee, end, color=CORAL, stroke_width=2.7),
                      label(text, end[0] + .43, end[1], height=.28, color=CORAL))

    def removed_corner(self, text):
        x, y = -.55, -3.00
        square = slab(self.cut, self.cut, x, y, CORAL, .22)
        text_x = x + self.cut / 2 + .63
        return square, label(text, text_x, y, height=.33, color=CORAL)

    def attach(self):
        start = self.strip.get_center().copy()
        end = point(self.side / 2, 0)
        original = self.strip.copy()

        def turn(strip, alpha):
            # Lift the gold strip to the right while it rotates, then settle it flush.
            center = (1 - alpha) * start + alpha * end
            center += point(1.04, -.31) * np.sin(PI * alpha)
            strip.become(original.copy().rotate(-PI * alpha / 2).move_to(center))

        return self.base.animate.shift(point(-self.cut / 2, -self.cut / 2)), UpdateFromAlphaFunc(self.strip, turn)


class DifferenceOfSquares(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.cues = timeline['cues']
        self.fps = timeline['fps']
        self.end = timeline['maxFrames'] + 3
        self.clock = 0

        line, midpoint = number_line('47', '50', '53', '3')
        self.add(line)
        self.at('midpoint', FadeIn(midpoint, shift=point(0, .11)), frames=22)
        example = self.show_example(line, midpoint)
        formula = self.show_general(example)

        question, offsets = number_line('98', '100', '102', '2')
        self.at('challenge', FadeOut(formula), FadeIn(question), frames=19)
        self.at('challenge-distance', FadeIn(offsets, shift=point(0, .11)), frames=22)
        self.wait_to(self.end)

    def wait_to(self, frame):
        if frame > self.clock:
            self.wait((frame - self.clock) / self.fps)
            self.clock = frame

    def play_frames(self, frames, *animations):
        self.play(*animations, run_time=frames / self.fps, rate_func=smooth)
        self.clock += frames

    def at(self, cue, *animations, frames=18):
        start = self.cues[cue]
        self.wait_to(start)
        following = min((mark for mark in self.cues.values() if mark > start), default=self.end)
        self.play_frames(min(frames, following - start), *animations)

    def show_example(self, line, midpoint):
        p = Pieces(side=5.02, cut=5.02 * 3 / 50)
        width = p.original_width('50')
        height = p.original_height('50')
        self.at('start-square', FadeOut(VGroup(line, midpoint)),
                FadeIn(VGroup(p.square, width, height)), frames=21)

        gap = .22
        strip_height = p.bottom_guide('3', gap)
        p.strip.shift(point(0, -gap))
        p.corner.shift(point(0, -gap))
        self.at('cut-strip', FadeOut(p.square), FadeOut(height), FadeIn(p.base),
                FadeIn(VGroup(p.strip, p.corner), shift=point(0, -gap)), FadeIn(strip_height), frames=24)

        callout = p.corner_callout('3 × 3', gap)
        self.at('spot-corner', p.corner.animate.set_stroke(CORAL).set_fill(CORAL, opacity=.55),
                FadeIn(callout), frames=15)
        corner_target, corner_label = p.removed_corner('3 × 3')
        self.at('remove-corner', Transform(p.corner, corner_target), FadeOut(callout),
                FadeIn(corner_label), frames=22)
        self.at('rotate-strip', *p.attach(), FadeOut(strip_height), FadeOut(width), frames=65)

        height = p.new_height('47')
        width = p.new_width('53')
        self.at('dimensions', FadeIn(height), frames=15)
        self.at('side-width', FadeIn(width), frames=15)
        return VGroup(p.base, p.strip, p.corner, corner_label, height, width)

    def show_general(self, example):
        p = Pieces(side=4.78, cut=1.13)
        a = p.original_width('a')
        b = p.bottom_guide('b', 0)
        p.corner.set_stroke(CORAL).set_fill(CORAL, opacity=.45)
        self.at('general', FadeOut(example), FadeIn(VGroup(p.base, p.strip, p.corner, a, b)), frames=18)

        corner_target, corner_label = p.removed_corner('b × b')
        self.wait_to(self.cues['general'] + self.fps)
        self.play_frames(24, Transform(p.corner, corner_target), p.separate_strip(.22), FadeOut(b), FadeIn(corner_label))
        self.at('same-cut', *p.attach(), FadeOut(a), frames=34)
        width = p.new_width('a + b')
        height = p.new_height('a − b')
        self.at('rule', FadeIn(width), FadeIn(height), frames=16)
        return VGroup(p.base, p.strip, p.corner, corner_label, width, height)
