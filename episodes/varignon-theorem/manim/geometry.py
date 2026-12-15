import json
import os
from pathlib import Path

import numpy as np
from manim import (
    Circle,
    Create,
    DashedLine,
    Dot,
    FadeIn,
    FadeOut,
    LaggedStart,
    Line,
    Polygon,
    Scene,
    Text,
    UpdateFromAlphaFunc,
    VGroup,
    config,
    smooth,
)

INK = '#0A0D12'
WHITE = '#F6F8FC'
OUTLINE = '#8393A7'
PAPER = '#172331'
MINT = '#75D6BB'
GOLD = '#FFD17A'
BLUE = '#75C8F3'

config.background_color = INK
config.frame_width = 9
config.frame_height = 7.9


def scene_point(x, y):
    return np.array([(x - 450) / 100, (395 - y) / 100, 0.0])


VERTICES = np.array([scene_point(180, 142), scene_point(718, 210),
                     scene_point(778, 585), scene_point(122, 650)])
DRAG_TARGET = scene_point(315, 95)
LABEL_OFFSETS = np.array([[-.29, .32, 0], [.27, .31, 0],
                          [.33, -.23, 0], [-.28, -.24, 0]])


def side_midpoints(vertices):
    return (vertices + np.roll(vertices, -1, axis=0)) / 2


def fill_shape(points, color, opacity, layer):
    return Polygon(*points, stroke_width=0, fill_color=color,
                   fill_opacity=opacity).set_z_index(layer)


def outer_shape(vertices):
    return Polygon(*vertices, stroke_color=OUTLINE, stroke_width=4.5,
                   fill_color=PAPER, fill_opacity=.67).set_z_index(-5)


def inner_edges(midpoints):
    return VGroup(*(
        Line(start, end, color=MINT, stroke_width=6).set_z_index(3)
        for start, end in zip(midpoints, np.roll(midpoints, -1, axis=0))
    ))


def vertex_dots(vertices):
    return VGroup(*(Dot(point, radius=.047, color=OUTLINE) for point in vertices)).set_z_index(5)


def midpoint_dots(points):
    return VGroup(*(
        Dot(point, radius=.073, color=MINT, stroke_color=INK, stroke_width=1.8)
        for point in points
    )).set_z_index(6)


def corner_fill(vertices, midpoints, corner, color, opacity):
    return fill_shape((vertices[corner], midpoints[corner], midpoints[corner - 1]),
                      color, opacity, -1)


def corner_pair(vertices, midpoints, corners, color, opacity):
    return VGroup(*(corner_fill(vertices, midpoints, corner, color, opacity) for corner in corners))


def triangle_partition(tip, first, second, color):
    """The three midsegments tile one triangle with four congruent triangles."""
    left = (tip + first) / 2
    right = (tip + second) / 2
    base = (first + second) / 2
    tiles = VGroup(
        fill_shape((tip, left, right), color, .14, -2),
        fill_shape((left, first, base), color, .115, -2),
        fill_shape((right, base, second), color, .115, -2),
        fill_shape((left, base, right), color, .22, -2),
    )
    lines = VGroup(
        Line(left, base, color=color, stroke_width=3.2, stroke_opacity=.79),
        Line(base, right, color=color, stroke_width=3.2, stroke_opacity=.79),
    ).set_z_index(2)
    return VGroup(tiles, lines)


def slide_centered(alpha):
    vertices = VERTICES.copy()
    vertices[0] += alpha * (DRAG_TARGET - VERTICES[0])
    # Keep the bounding box centered as the top vertex moves.
    vertices[:, 1] += (VERTICES[:, 1].max() - vertices[:, 1].max()) / 2
    return vertices


class MidpointProof(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.end = timeline['maxFrames'] + 3
        self.clock = 0
        self.midpoints = side_midpoints(VERTICES)

        self.outer = outer_shape(VERTICES)
        self.vertices = vertex_dots(VERTICES)
        self.dots = midpoint_dots(self.midpoints)
        self.fill = fill_shape(self.midpoints, MINT, .20, -3)
        self.edges = inner_edges(self.midpoints)
        self.labels = VGroup(*(
            Text(letter, font='Arial', weight='BOLD', color=WHITE)
            .set_height(.26).move_to(vertex + offset)
            for letter, vertex, offset in zip('ABCD', VERTICES, LABEL_OFFSETS)
        )).set_z_index(6)
        self.add(self.outer, self.vertices)

        self.question()
        self.parallel_sides()
        self.half_area()
        self.drag_corner()
        self.wait_to(self.end)

    def wait_to(self, frame):
        if frame > self.clock:
            self.wait((frame - self.clock) / self.fps)
            self.clock = frame

    def play_frames(self, frames, *animations):
        self.play(*animations, run_time=frames / self.fps, rate_func=smooth)
        self.clock += frames

    def window(self, cue):
        start = self.cues[cue]
        return min((frame for frame in self.cues.values() if frame > start), default=self.end) - start

    def at(self, cue, *animations, frames=19):
        self.wait_to(self.cues[cue])
        self.play_frames(min(frames, self.window(cue)), *animations)

    def question(self):
        self.at('midpoints', LaggedStart(*(FadeIn(dot, scale=.45) for dot in self.dots), lag_ratio=.22))
        self.at('connect', *(Create(side) for side in self.edges), FadeIn(self.fill), frames=21)
        self.at('predict', self.fill.animate.set_fill(opacity=.25), frames=13)
        self.at('half', self.fill.animate.set_fill(opacity=.51), frames=21)

    def highlight_edges(self, edges, color, *, inactive_opacity=.44):
        return tuple(
            side.animate.set_stroke(color=color, opacity=1, width=6.7) if index in edges
            else side.animate.set_stroke(color=MINT, opacity=inactive_opacity, width=5)
            for index, side in enumerate(self.edges)
        )

    def diagonal(self, first, second, color):
        return DashedLine(VERTICES[first], VERTICES[second], dash_length=.13,
                          dashed_ratio=.59, color=color, stroke_width=4.3).set_z_index(1)

    def parallel_sides(self):
        self.ac = self.diagonal(0, 2, GOLD)
        self.bd = self.diagonal(1, 3, BLUE)
        self.at('first-diagonal', FadeIn(self.labels), Create(self.ac),
                self.fill.animate.set_fill(opacity=.095), *self.highlight_edges((0,), GOLD))

        # Shrink a copy of ABC about B. Its moving base ends exactly at the midsegment.
        a, b, c, _ = VERTICES
        triangle = np.array([b, a, c])

        def ghost_shape(scale, line_opacity):
            points = b + scale * (triangle - b)
            return VGroup(
                fill_shape(points, GOLD, .16 + .52 * (1 - scale), -1),
                Line(points[1], points[2], color=GOLD, stroke_width=6.5,
                     stroke_opacity=line_opacity).set_z_index(2),
            )

        ghost = ghost_shape(1, 0)
        self.at('top-triangle', FadeIn(ghost), frames=20)

        half_sides = VGroup(*(
            Line(b, point, color=GOLD, stroke_width=5.6, stroke_opacity=.86).set_z_index(2)
            for point in self.midpoints[:2]
        ))
        self.at('shrink', *(Create(side) for side in half_sides), frames=47)

        def shrink_shape(shape, alpha):
            shape.become(ghost_shape(1 - alpha / 2, min(1, 3 * alpha)))

        self.at('scale-triangle', UpdateFromAlphaFunc(ghost, shrink_shape), FadeOut(half_sides), frames=100)
        self.at('short-edge', self.edges[0].animate.set_stroke(width=8.7), frames=17)
        self.at('matching-edge', *self.highlight_edges((0, 2), GOLD), frames=17)
        self.at('second-diagonal', FadeOut(ghost), self.ac.animate.set_stroke(opacity=.40),
                Create(self.bd), *self.highlight_edges((1, 3), BLUE), frames=22)
        self.at('parallel-pairs', self.ac.animate.set_stroke(opacity=.72), *(
            side.animate.set_stroke(color=(GOLD, BLUE)[index % 2], opacity=1, width=6.7)
            for index, side in enumerate(self.edges)
        ), frames=17)

    def partition(self, corners, diagonal, color):
        return VGroup(*(
            triangle_partition(VERTICES[corner], VERTICES[diagonal[0]], VERTICES[diagonal[1]], color)
            for corner in corners
        ))

    def half_area(self):
        ac_partition = self.partition((1, 3), (0, 2), GOLD)
        bd_partition = self.partition((0, 2), (1, 3), BLUE)
        self.amber = corner_pair(VERTICES, self.midpoints, (1, 3), GOLD, .59)
        self.sky = corner_pair(VERTICES, self.midpoints, (0, 2), BLUE, .59)

        self.at('first-quarter',
            FadeOut(self.bd), self.ac.animate.set_stroke(opacity=1),
            self.fill.animate.set_fill(opacity=0), *self.highlight_edges((0, 2), GOLD, inactive_opacity=0),
            frames=23,
        )
        self.at('four-pieces',
            LaggedStart(*(FadeIn(triangle) for triangle in ac_partition), lag_ratio=.35),
            frames=41,
        )
        self.at('yellow-corners', FadeIn(self.amber), frames=17)
        self.at('second-quarter',
            FadeOut(self.ac), FadeIn(self.bd), FadeOut(ac_partition),
            self.amber.animate.set_fill(opacity=.13), *self.highlight_edges((1, 3), BLUE, inactive_opacity=0),
            LaggedStart(*(FadeIn(triangle) for triangle in bd_partition), lag_ratio=.35),
            frames=23,
        )
        self.at('blue-corners', FadeIn(self.sky), frames=17)

        self.at('subtract', FadeOut(self.bd), FadeOut(bd_partition),
                self.amber.animate.set_fill(opacity=.46), self.sky.animate.set_fill(opacity=.46),
                *(edge.animate.set_stroke(color=MINT, opacity=.64, width=5) for edge in self.edges),
                frames=24)
        self.at('middle-left', self.amber.animate.set_fill(opacity=.32),
                self.sky.animate.set_fill(opacity=.32),
                self.fill.animate.set_fill(opacity=.51),
                *(edge.animate.set_stroke(color=MINT, opacity=1, width=6) for edge in self.edges),
                frames=24)

    def drag_corner(self):
        self.wait_to(self.cues['drag'])
        self.remove(self.outer, self.vertices, *self.dots, self.fill, *self.edges, self.amber, self.sky)

        def dragged_geometry(alpha):
            vertices = slide_centered(alpha)
            midpoints = side_midpoints(vertices)
            ring = Circle(radius=.16 + .09 * alpha, color=WHITE, stroke_width=3,
                          stroke_opacity=.7 * np.sin(np.pi * alpha)).move_to(vertices[0]).set_z_index(7)
            return VGroup(
                outer_shape(vertices), vertex_dots(vertices), midpoint_dots(midpoints),
                fill_shape(midpoints, MINT, .51, -3), inner_edges(midpoints),
                corner_pair(vertices, midpoints, (1, 3), GOLD, .32),
                corner_pair(vertices, midpoints, (0, 2), BLUE, .32), ring,
            )

        def move_labels(labels, alpha):
            for label, point, offset in zip(labels, slide_centered(alpha), LABEL_OFFSETS):
                label.move_to(point + offset)

        geometry = dragged_geometry(0)
        self.add(geometry)
        self.play_frames(min(70, self.window('drag')),
                         UpdateFromAlphaFunc(geometry, lambda group, alpha: group.become(dragged_geometry(alpha))),
                         UpdateFromAlphaFunc(self.labels, move_labels))
