import json
import os
from itertools import combinations
from pathlib import Path

import numpy as np
from manim import (
    Circle, Create, DashedVMobject, Dot, FadeIn, FadeOut, Flash, LaggedStart,
    Line, Polygon, Scene, Transform, VGroup, config, smooth,
)


INK = '#0C1322'
MINT = '#7DE9C0'
GOLD = '#FFC873'
WHITE = '#F2F5FC'
MUTED = '#9CACCB'
AVATAR_COLORS = ('#F2F5FC', '#B6C9F4', '#F4D5E9', '#ADDBDF', '#D8C6F4', '#B9D9B1')

MINT_SPOKES = ((0, 2), (0, 3), (0, 4))
CASE_MINT = ((0, 2), (0, 4), (2, 4))
CASE_GOLD = ((2, 3), (3, 4), (2, 4))
PENTAGON = ((0, 1), (1, 2), (2, 3), (3, 4), (0, 4))
STAR = ((0, 2), (1, 3), (2, 4), (0, 3), (1, 4))
BRIGHT_PAIRS = frozenset(MINT_SPOKES + ((1, 2), (1, 4), (2, 4), (3, 5)))
PREVIEW_PAIRS = ((1, 2), (4, 5))
FOCUS_POSITIONS = {0: (0, 2.65), 2: (2.15, -.82), 3: (0, -2.63), 4: (-2.15, -.82)}

config.background_color = INK
config.frame_width = 9
config.frame_height = 7.6


def point(x, y):
    return np.array([x, y, 0.0])


def ring_points(count, radius, center=(0, 0)):
    return [
        point(center[0] + radius * np.sin(index * 2 * np.pi / count),
              center[1] + radius * np.cos(index * 2 * np.pi / count))
        for index in range(count)
    ]


def table(radius):
    return VGroup(
        Circle(radius=radius + .10, stroke_color='#22304A', stroke_width=2).set_fill('#101A2C', 1),
        Circle(radius=radius - .11, stroke_color='#23324D', stroke_width=1.6),
    ).set_z_index(0)


def guest(index, location, scale=1):
    token = Circle(radius=.273, stroke_color='#5C719B', stroke_width=3.8).set_fill('#1D2A43', 1)
    head = Dot(point(0, .064), radius=.061, color=AVATAR_COLORS[index])
    shoulders = Polygon(point(-.105, -.118), point(-.074, -.055), point(0, -.039),
                        point(.074, -.055), point(.105, -.118)).set_fill(AVATAR_COLORS[index], 1)
    shoulders.set_stroke(width=0)
    return VGroup(token, head, shoulders).scale(scale).move_to(location).set_z_index(6)


def ring(location, color, scale=1):
    return Circle(radius=.358 * scale, stroke_color=color, stroke_width=3.8).move_to(location).set_z_index(5)


def connection(points, pair, color, width=6, opacity=1):
    a, b = (points[index] for index in pair)
    line = Line(a, b).set_stroke(color, width=width, opacity=opacity)
    if color == GOLD:
        line = DashedVMobject(line, num_dashes=max(4, round(line.get_length() / .22)), dashed_ratio=.61)
        line.set_stroke(color, width=width, opacity=opacity)
    return line.set_z_index(2)


def triangle_fill(points, vertices, color):
    return Polygon(*(points[index] for index in vertices)).set_fill(color, .14).set_stroke(width=0).set_z_index(1)


class SixPersonParty(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.frame = 0
        self.six_guests()
        self.pick_one()
        self.possible_triangles()
        self.five_guests()
        self.wait_until(timeline['maxFrames'] + 3)

    def wait_until(self, target):
        if target > self.frame:
            self.wait((target - self.frame) / self.fps)
            self.frame = target

    def at(self, cue, *animations, frames=18, delay=0):
        self.wait_until(self.cues[cue] + delay)
        self.play(*animations, run_time=frames / self.fps, rate_func=smooth)
        self.frame += frames

    def six_guests(self):
        self.points = ring_points(6, 2.53)
        self.place_settings = [guest(index, xy) for index, xy in enumerate(self.points)]
        self.table = table(2.53)
        self.add(self.table, *self.place_settings)
        first, second = [connection(self.points, pair, MUTED, width=5, opacity=.78)
                         for pair in PREVIEW_PAIRS]
        self.at('pairs', Create(first), frames=18)
        self.at('pairs', Create(second), delay=31, frames=18)

        self.edges = {
            pair: connection(self.points, pair, MINT if pair in BRIGHT_PAIRS else GOLD,
                             width=5.5, opacity=.66)
            for pair in combinations(range(6), 2)
        }
        self.at('legend', FadeOut(first), FadeOut(second), frames=13)
        self.at('mint-key', LaggedStart(*(Create(line) for pair, line in self.edges.items()
                                          if pair in BRIGHT_PAIRS), lag_ratio=.09), frames=22)
        self.at('gold-key', LaggedStart(*(Create(line) for pair, line in self.edges.items()
                                          if pair not in BRIGHT_PAIRS), lag_ratio=.07), frames=22)

    def pick_one(self):
        self.hub_ring = ring(self.points[0], WHITE)
        self.at('pick', FadeIn(self.hub_ring, scale=.78),
                *(FadeOut(line) for pair, line in self.edges.items() if 0 not in pair),
                self.table[0].animate.set_stroke(opacity=.43).set_fill(opacity=.43),
                self.table[1].animate.set_stroke(opacity=.43), frames=18)
        spokes = {pair: line for pair, line in self.edges.items() if 0 in pair}
        self.at('five-links', *(line.animate.set_opacity(1) for line in spokes.values()), frames=15)
        self.at('three-links',
                *(spokes[pair].animate.set_stroke(width=8.5) for pair in MINT_SPOKES),
                *(spokes[pair].animate.set_opacity(.25) for pair in spokes if pair not in MINT_SPOKES),
                frames=18)

        focused = list(self.points)
        for index, position in FOCUS_POSITIONS.items():
            focused[index] = point(*position)
        self.at('mint', FadeOut(self.table), FadeOut(self.place_settings[1]), FadeOut(self.place_settings[5]),
                *(FadeOut(spokes[pair]) for pair in spokes if pair not in MINT_SPOKES),
                *(self.place_settings[index].animate.move_to(focused[index]) for index in (0, 2, 3, 4)),
                self.hub_ring.animate.move_to(focused[0]),
                *(Transform(spokes[pair], connection(focused, pair, MINT, width=8.5)) for pair in MINT_SPOKES),
                frames=22)
        self.points = focused
        self.spokes = {pair: spokes[pair] for pair in MINT_SPOKES}
        self.endpoint_rings = {index: ring(focused[index], MINT) for index in (2, 3, 4)}
        self.at('endpoints', LaggedStart(*(FadeIn(accent, scale=.70) for accent in self.endpoint_rings.values()),
                                         lag_ratio=.22), frames=24)

    def possible_triangles(self):
        mint_base = connection(self.points, (2, 4), MINT, width=9)
        mint_fill = triangle_fill(self.points, (0, 2, 4), MINT)
        mint_question = connection(self.points, (2, 4), MUTED, width=3, opacity=.51)
        self.at('case-one', Create(mint_question), frames=20)
        self.at('close-mint', FadeOut(mint_question), Create(mint_base), FadeIn(mint_fill),
                self.spokes[(0, 3)].animate.set_opacity(.22),
                self.place_settings[3].animate.set_opacity(.37), FadeOut(self.endpoint_rings[3]), frames=22)

        gold_edges = [connection(self.points, pair, GOLD, width=8) for pair in CASE_GOLD]
        gold_fill = triangle_fill(self.points, (2, 3, 4), GOLD)
        self.at('case-two', FadeOut(mint_base), FadeOut(mint_fill),
                self.spokes[(0, 3)].animate.set_opacity(1),
                self.place_settings[3].animate.set_opacity(1), FadeIn(self.endpoint_rings[3]), frames=17)
        self.at('close-gold', FadeIn(gold_fill), self.hub_ring.animate.set_stroke(opacity=.32),
                *(line.animate.set_opacity(.31) for line in self.spokes.values()),
                *(accent.animate.set_stroke(GOLD) for accent in self.endpoint_rings.values()),
                LaggedStart(*(Create(line) for line in gold_edges), lag_ratio=.21), frames=24)

        swapped_spokes = [connection(self.points, pair, GOLD, width=7.0, opacity=.45)
                           for pair in MINT_SPOKES]
        swapped_edges = [connection(self.points, pair, MINT, width=8.5) for pair in CASE_GOLD]
        swapped_fill = triangle_fill(self.points, (2, 3, 4), MINT)
        self.at('swap', FadeOut(gold_fill), *(FadeOut(line) for line in gold_edges),
                *(FadeOut(line) for line in self.spokes.values()),
                *(FadeIn(line) for line in (*swapped_spokes, *swapped_edges)),
                FadeIn(swapped_fill),
                *(accent.animate.set_stroke(MINT) for accent in self.endpoint_rings.values()),
                frames=21, delay=12)
        self.case_objects = [
            self.hub_ring, *self.endpoint_rings.values(),
            *(self.place_settings[index] for index in (0, 2, 3, 4)),
            *swapped_edges, *swapped_spokes, swapped_fill,
        ]

    def five_guests(self):
        points = ring_points(5, 2.35, (0, .12))
        small_table = table(2.35).move_to(point(0, .12))
        guests = [guest(index, location) for index, location in enumerate(points)]
        self.at('five-guests', *(FadeOut(obj) for obj in self.case_objects), FadeIn(small_table),
                LaggedStart(*(FadeIn(obj, scale=.67) for obj in guests), lag_ratio=.11), frames=23)

        pentagon = {pair: connection(points, pair, MINT, width=7) for pair in PENTAGON}
        star = {pair: connection(points, pair, GOLD, width=7) for pair in STAR}
        self.at('neighbors', Create(pentagon[(0, 1)]), Create(pentagon[(0, 4)]), frames=20)
        self.at('pentagon', LaggedStart(*(Create(line) for pair, line in pentagon.items()
                                         if 0 not in pair), lag_ratio=.16), frames=23)
        self.at('star', LaggedStart(*(Create(line) for line in star.values()), lag_ratio=.13), frames=23)

        left = ring_points(5, 1.56, (-2.05, .12))
        right = ring_points(5, 1.56, (2.05, .12))
        copies = [obj.copy() for obj in guests]
        self.add(*copies)
        self.at('no-triangle', FadeOut(small_table),
                *(obj.animate.scale(.74).move_to(location) for obj, location in zip(guests, left)),
                *(obj.animate.scale(.74).move_to(location) for obj, location in zip(copies, right)),
                *(Transform(line, connection(left, pair, MINT, width=7)) for pair, line in pentagon.items()),
                *(Transform(line, connection(right, pair, GOLD, width=7)) for pair, line in star.items()),
                frames=24)

        self.at('verdict',
                Flash(point(-2.05, .12), color=MINT, line_length=.12, flash_radius=1.81, num_lines=8),
                Flash(point(2.05, .12), color=GOLD, line_length=.12, flash_radius=1.81, num_lines=8),
                frames=21)
