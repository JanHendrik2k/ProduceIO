import json
import os
from collections import Counter
from pathlib import Path

import numpy as np
from manim import (
    Arrow, Circle, Create, CubicBezier, Dot, FadeIn, FadeOut, Line,
    MoveAlongPath, RoundedRectangle, Scene, Text, Transform, VGroup, VMobject,
    config, linear, smooth,
)


INK = '#091219'
WATER = '#112936'
LAND = '#29433f'
SHORE = '#547067'
BRIDGE = '#ded6b7'
NEUTRAL = '#90a9b0'
WHITE = '#f4f7ee'
MINT = '#78e0bb'
GOLD = '#ffd27e'
BLUE = '#6eb7dc'

config.background_color = INK
config.frame_width = 9
config.frame_height = 7.6

NODES = {'A': (-1.75, 0), 'B': (-.65, -2.45), 'C': (-.65, 2.45), 'D': (2.55, 0)}
EDGES = [('A', 'B'), ('A', 'B'), ('A', 'C'), ('A', 'C'), ('A', 'D'), ('B', 'D'), ('C', 'D')]
ROUTE = (2, 0, 5, 6, 3, 1)
MAP_BRIDGES = (
    ((-2.50, -.70), (-2.33, -1.72)),
    ((-.94, -.63), (-.78, -1.65)),
    ((-2.59, .69), (-2.77, 1.73)),
    ((-.98, .71), (-.83, 1.63)),
    ((-.54, .01), (1.38, .05)),
    ((.92, -1.99), (1.95, -1.08)),
    ((.90, 1.96), (2.04, 1.12)),
)
COASTS = {
    'A': [(-3.24, -.09), (-2.92, -.57), (-2.39, -.77), (-1.86, -.90),
          (-1.33, -.83), (-.94, -.64), (-.56, -.27), (-.54, .16), (-.64, .44),
          (-1.02, .73), (-1.59, .90), (-2.11, .94), (-2.61, .70), (-3.03, .42)],
    'B': [(-4.04, -2.95), (-4.02, -2.15), (-3.50, -1.73), (-2.84, -1.64),
          (-2.32, -1.70), (-1.74, -1.70), (-1.23, -1.58), (-.79, -1.64),
          (-.37, -1.75), (.34, -1.84), (.91, -1.99), (1.36, -2.13),
          (1.60, -2.72), (1.19, -3.15), (.30, -3.24), (-.90, -3.21),
          (-2.18, -3.16), (-3.26, -3.22)],
    'C': [(-4.06, 2.95), (-4.03, 2.19), (-3.53, 1.77), (-2.78, 1.72),
          (-2.17, 1.65), (-1.64, 1.62), (-1.21, 1.58), (-.82, 1.63),
          (-.32, 1.72), (.31, 1.82), (.90, 1.96), (1.39, 2.18),
          (1.67, 2.71), (1.20, 3.14), (.35, 3.23), (-.91, 3.21),
          (-2.15, 3.16), (-3.22, 3.19)],
    'D': [(1.38, .03), (1.62, -.63), (1.95, -1.08), (2.38, -1.52),
          (3.04, -1.77), (3.74, -1.70), (4.03, -1.37), (4.06, -.62),
          (4.02, .09), (4.10, .79), (3.91, 1.41), (3.69, 1.66),
          (3.03, 1.76), (2.43, 1.54), (2.04, 1.12), (1.63, .69)],
}


def p(x, y):
    return np.array([x, y, 0.0])


def graph_paths():
    bends = (-.57, .40, -.36, .55, 0, 0, 0)
    paths = []
    for (first, last), bend in zip(EDGES, bends):
        a, b = p(*NODES[first]), p(*NODES[last])
        d = b - a
        offset = p(-d[1], d[0]) * (bend / np.linalg.norm(d))
        paths.append(CubicBezier(a, a + d / 3 + offset, b - d / 3 + offset, b)
                     .set_stroke(NEUTRAL, width=6).set_z_index(3))
    return paths


def coast(name):
    points = [p(*vertex) for vertex in COASTS[name]]
    return VMobject().set_points_smoothly(points + points[:1]).set_fill(LAND, 1) \
        .set_stroke(SHORE, width=2.5).set_z_index(1)


def water_tile():
    return RoundedRectangle(width=8.48, height=6.88, corner_radius=.48).set_fill(WATER, 1) \
        .set_stroke('#234252', width=2).set_z_index(0)


def water_ripples():
    rows = [(1.11, -.35), (1.26, .46), (.54, .73), (.42, -.73),
            (-3.56, .81), (-3.46, -.97), (-2.20, 1.23), (-2.12, -1.24)]
    return VGroup(*(CubicBezier(p(x - .20, y), p(x - .09, y + .07),
                                p(x + .02, y - .07), p(x + .21, y))
                    .set_stroke('#4a7d91', width=2, opacity=.65).set_z_index(1)
                    for x, y in rows))


def label(value, color=WHITE, size=38):
    return Text(value, font='Helvetica Neue', weight='BOLD', color=color, font_size=size)


def direction_arrow(start, end, color):
    return Arrow(p(*start), p(*end), buff=0, color=color, stroke_width=8,
                 tip_length=.23, max_stroke_width_to_length_ratio=12).set_z_index(4)


class SevenBridges(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.frame = 0

        self.map_and_route()
        self.simplify()
        self.arrive_and_depart()
        self.endpoints()
        self.count_bridges()
        self.at('follow-outro', FadeOut(self.graph), FadeOut(self.counts), frames=12)
        self.wait_until(timeline['maxFrames'] + 3)

    def wait_until(self, frame):
        if frame > self.frame:
            self.wait((frame - self.frame) / self.fps)
            self.frame = frame

    def play_frames(self, frames, *animations, rate_func=smooth):
        self.play(*animations, run_time=frames / self.fps, rate_func=rate_func)
        self.frame += frames

    def at(self, cue, *animations, frames=18):
        self.wait_until(self.cues[cue])
        self.play_frames(frames, *animations)

    def map_and_route(self):
        self.water = VGroup(water_tile(), water_ripples())
        self.land = VGroup(*(coast(name) for name in NODES))
        self.land_labels = VGroup(*(label(name, '#adc1a7', 28).move_to(p(x, y + .34)).set_z_index(5)
                                   for name, (x, y) in NODES.items()))
        self.decks = [Line(p(*start), p(*end), color=BRIDGE, stroke_width=12).set_z_index(3)
                      for start, end in MAP_BRIDGES]
        self.rails = VGroup(*(Line(p(*start), p(*end), color='#080f13', stroke_width=19).set_z_index(2)
                              for start, end in MAP_BRIDGES))
        self.walker = Dot(p(*NODES['C']), radius=.115, color=WHITE, stroke_color=INK, stroke_width=3).set_z_index(7)
        self.add(self.water, self.land, self.rails, *self.decks, self.land_labels, self.walker)

        travel_frames = self.cues['stranded'] - self.cues['attempt']
        region = 'C'
        self.wait_until(self.cues['attempt'])
        for step, edge in enumerate(ROUTE, start=1):
            first, second = EDGES[edge]
            shore_a, shore_b = MAP_BRIDGES[edge]
            if region == first:
                destination, start, end = second, shore_a, shore_b
            else:
                destination, start, end = first, shore_b, shore_a
            path = VMobject().set_points_as_corners([
                p(*NODES[region]), p(*start), p(*end), p(*NODES[destination])
            ])
            trail = Line(p(*start), p(*end), color=MINT, stroke_width=12).set_z_index(4)
            arrival = self.cues['attempt'] + round(step * travel_frames / len(ROUTE))
            self.play_frames(arrival - self.frame, MoveAlongPath(self.walker, path),
                             Create(trail, rate_func=linear), rate_func=linear)
            # Preserve the deck so the map-to-graph transform retains all seven crossings.
            self.decks[edge].set_stroke(MINT)
            self.remove(trail)
            region = destination

        self.unused = next(index for index in range(len(EDGES)) if index not in ROUTE)
        x, y = self.walker.get_center()[:2]
        self.stop_ring = Circle(radius=.21, color=GOLD, stroke_width=3).move_to(p(x, y)).set_z_index(6)
        self.at('stranded', self.decks[self.unused].animate.set_stroke(GOLD, width=15),
                FadeIn(self.stop_ring, scale=.65), frames=13)

    def simplify(self):
        nodes = VGroup(*(Dot(p(x, y), radius=.087, color=WHITE, stroke_color=INK, stroke_width=3)
                         for x, y in NODES.values())).set_z_index(5)
        paths = graph_paths()
        self.at('graph', FadeOut(self.water), FadeOut(self.land, scale=.9),
                FadeOut(self.rails), FadeOut(self.land_labels), FadeOut(self.walker),
                FadeOut(self.stop_ring), FadeIn(nodes, scale=.68),
                *(Transform(deck, path) for deck, path in zip(self.decks, paths)), frames=22)
        self.nodes = nodes
        self.graph = VGroup(*self.decks, self.nodes)
        self.remove(*self.decks, self.nodes)
        self.add(self.graph)

    def arrive_and_depart(self):
        left, center, right = (-3.15, .35), (0, .35), (3.15, .35)
        dots = VGroup(*(Dot(p(*point), radius=.11, color=WHITE).set_z_index(6)
                        for point in (left, center, right)))
        tracks = VGroup(*(Line(p(*a), p(*b), stroke_color=NEUTRAL, stroke_opacity=.42,
                              stroke_width=5).set_z_index(2)
                          for a, b in ((left, center), (center, right))))
        self.pair = VGroup(tracks, dots)
        self.at('pair', FadeOut(self.graph), FadeIn(self.pair), frames=16)
        arrival = direction_arrow((left[0] + .14, .35), (-.16, .35), BLUE)
        departure = direction_arrow((.16, .35), (right[0] - .14, .35), MINT)
        inbound = label('IN', BLUE, 39).move_to(p(-1.59, .91))
        outbound = label('OUT', MINT, 39).move_to(p(1.59, .91))
        self.play_frames(19, Create(arrival), FadeIn(inbound, shift=p(0, .12)))
        self.at('depart', Create(departure), FadeIn(outbound, shift=p(0, .12)), frames=22)
        self.pair.add(arrival, departure, inbound, outbound)

        # The bracket binds the two crossings as one complete visit to the middle dot.
        brace = VGroup(Line(p(-2.88, -.09), p(-2.88, -.30)),
                       Line(p(-2.88, -.30), p(2.88, -.30)),
                       Line(p(2.88, -.30), p(2.88, -.09))).set_stroke(NEUTRAL, width=3)
        visit = label('ONE COMPLETE VISIT', NEUTRAL, 25).move_to(p(0, -.70))
        self.wait_until(self.cues['depart'] + 62)
        self.play_frames(19, Create(brace), FadeIn(visit))
        self.pair.add(brace, visit)
        self.remove(self.pair, arrival, departure, inbound, outbound, brace, visit)
        self.add(self.pair)

    def endpoint_card(self, start):
        panel = RoundedRectangle(width=3.63, height=2.12, corner_radius=.25) \
            .set_fill('#12242c', 1).set_stroke('#36515a', width=2.4)
        heading = label('START' if start else 'FINISH', GOLD, 32).move_to(p(0, .52))
        x = -1.17 if start else 1.17
        spot = Dot(p(x, -.28), radius=.115, color=WHITE).set_z_index(5)
        ring = Circle(radius=.22, color=GOLD, stroke_width=3).move_to(p(x, -.28))
        gap = .27
        ends = (x + gap, -x) if start else (-x, x - gap)
        arrow = direction_arrow((ends[0], -.28), (ends[1], -.28), GOLD)
        return VGroup(panel, heading, ring, arrow, spot)

    def endpoints(self):
        start = self.endpoint_card(start=True)
        finish = self.endpoint_card(start=False).shift(p(2.04, 0))
        self.at('start', FadeOut(self.pair), FadeIn(start, scale=.95), frames=19)
        self.at('finish', start.animate.shift(p(-2.04, 0)), FadeIn(finish), frames=23)
        self.cards = VGroup(start, finish)
        self.remove(start, finish)
        self.add(self.cards)

    def count_bridges(self):
        self.at('count', FadeOut(self.cards), FadeIn(self.graph), frames=19)
        degree = Counter(node for edge in EDGES for node in edge)
        offsets = {'A': (-.73, 0), 'B': (0, -.60), 'C': (0, .62), 'D': (.68, 0)}
        counts = {name: label(str(degree[name]), WHITE, 55).move_to(p(x, y) + p(*offsets[name])).set_z_index(8)
                  for name, (x, y) in NODES.items()}
        self.at('five', FadeIn(counts['A'], scale=.82),
                *(deck.animate.set_stroke(MINT, width=7.5) for edge, deck in zip(EDGES, self.decks)
                  if 'A' in edge), frames=17)
        self.at('three', *(FadeIn(counts[name], scale=.82) for name in 'BCD'),
                *(deck.animate.set_stroke(NEUTRAL, width=6) for deck in self.decks), frames=18)
        rings = VGroup(*(Circle(radius=.19, color=GOLD, stroke_width=3.8).move_to(p(*node)).set_z_index(6)
                         for node in NODES.values()))
        self.at('odd', FadeIn(rings, scale=.8),
                *(number.animate.set_color(GOLD) for number in counts.values()), frames=20)
        self.counts = VGroup(rings, *counts.values())
        self.remove(rings, *counts.values())
        self.add(self.counts)
