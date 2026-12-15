import json
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from manim import (
    Create, DashedLine, Dot, FadeIn, FadeOut, Line, Polygon, Rectangle,
    Scene, Text, Transform, UpdateFromAlphaFunc, VGroup, config, linear, smooth,
)


INK = '#0a1018'
WHITE = '#ecf2f7'
MUTED = '#aabbcc'
GRID = '#344558'
CORAL = '#ff8b78'
BLUE = '#79aaff'
GOLD = '#f4c86f'
PURPLE = '#ba97f3'
MINT = '#76e0bf'
COLORS = (CORAL, BLUE, GOLD, PURPLE)

config.background_color = INK
config.frame_width = 9
config.frame_height = 8.2

PIECE_VERTICES = (
    ((0, 0), (8, 0), (8, 3)),
    ((0, 0), (5, 0), (5, 2)),
    ((0, 0), (5, 0), (5, 1), (3, 1), (3, 2), (0, 2)),
    ((3, 0), (5, 0), (5, 2), (0, 2), (0, 1), (3, 1)),
)
LAYOUT_A = ((0, 0), (8, 3), (8, 0), (8, 1))
LAYOUT_B = ((5, 2), (0, 0), (5, 0), (8, 0))
HOLE = (10, 0)

STEP_CELLS = (
    {(x, 0) for x in range(5)} | {(x, 1) for x in range(3)},
    {(x, 0) for x in range(3, 5)} | {(x, 1) for x in range(5)},
)


def point(x, y):
    return np.array([x, y, 0.0])


@dataclass(frozen=True)
class Grid:
    x: float
    y: float
    cell: float

    def __call__(self, x, y):
        return point(self.x + self.cell * x, self.y + self.cell * y)


MAIN_GRID = Grid(-3.77, -1.40, .58)
FIRST_GRID = Grid(-3.055, .36, .47)
SECOND_GRID = Grid(-3.055, -3.09, .47)


def line(start, end, color=GRID, width=1.4, opacity=1):
    return Line(start, end, color=color, stroke_width=width, stroke_opacity=opacity)


def label(value, position, color=WHITE, height=.27, plate=False):
    text = Text(value, font='Arial', weight='BOLD', color=color)
    text.scale_to_fit_height(height).move_to(position)
    if not plate:
        return text.set_z_index(9)
    background = Rectangle(width=text.width + .23, height=text.height + .17,
                           fill_color=INK, fill_opacity=.94, stroke_width=0).move_to(position)
    return VGroup(background, text).set_z_index(9)


def grid_lines(grid):
    return VGroup(
        *(line(grid(x, 0), grid(x, 5)) for x in range(14)),
        *(line(grid(0, y), grid(13, y)) for y in range(6)),
    )


def tile_lines(index):
    if index < 2:
        run, rise = PIECE_VERTICES[index][-1]
        return [
            *((((x, 0), (x, rise * x / run))) for x in range(1, run)),
            *((((run * y / rise, y), (run, y))) for y in range(1, rise)),
        ]

    cells = STEP_CELLS[index - 2]
    edges = []
    for x, y in sorted(cells):
        if (x + 1, y) in cells:
            edges.append(((x + 1, y), (x + 1, y + 1)))
        if (x, y + 1) in cells:
            edges.append(((x, y + 1), (x + 1, y + 1)))
    return edges


def piece(grid, index, origin, dimmed=False):
    dx, dy = origin

    def place(x, y):
        return grid(dx + x, dy + y)

    color = COLORS[index]
    face = Polygon(
        *(place(*corner) for corner in PIECE_VERTICES[index]),
        fill_color=color, fill_opacity=.16 if dimmed else .34,
        stroke_color=color, stroke_width=4.4, stroke_opacity=.50 if dimmed else 1,
    )
    marks = VGroup(*(line(place(*start), place(*end), color, 1.35, .44)
                     for start, end in tile_lines(index)))
    return VGroup(face, marks)


def measure(start, end, value, label_offset, color=MUTED):
    normal = end - start
    cap = .060 * point(-normal[1], normal[0]) / np.linalg.norm(normal)
    return VGroup(
        line(start, end, color, 2.1, .80),
        line(start - cap, start + cap, color, 2.1),
        line(end - cap, end + cap, color, 2.1),
        label(value, (start + end) / 2 + label_offset, color),
    ).set_z_index(8)


def hole_outline(grid):
    x, y = HOLE
    center = grid(x + .5, y + .5)
    square = Rectangle(
        width=grid.cell, height=grid.cell, stroke_color=MINT,
        stroke_width=5.5, fill_color=MINT, fill_opacity=.10,
    ).move_to(center)
    return square.set_z_index(7)


def pocket(grid, left, width, height):
    back = Rectangle(
        width=grid.cell * width, height=grid.cell * height,
        stroke_width=0, fill_color=MINT, fill_opacity=.20,
    ).move_to(grid(left + width / 2, height / 2))
    cells = VGroup(
        *(line(grid(x, 0), grid(x, height), MINT, 2, .70)
          for x in range(left, left + width + 1)),
        *(line(grid(left, y), grid(left + width, y), MINT, 2, .70)
          for y in range(height + 1)),
    )
    return VGroup(back, cells).set_z_index(4)


def pocket_dimensions(grid, left, width, height):
    return VGroup(
        measure(grid(left, -.22), grid(left + width, -.22), str(width), point(0, -.25)),
        measure(grid(left + width + .27, 0), grid(left + width + .27, height),
                str(height), point(.27, 0)),
    )


class MissingSquare(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.cues = timeline['cues']
        self.fps = timeline['fps']
        self.frame = 0
        self.shuffle_pieces()
        self.compare_slopes()
        self.compare_outlines()
        self.count_pockets()
        self.wait_until(timeline['maxFrames'] + 3)

    def wait_until(self, frame):
        if frame > self.frame:
            self.wait((frame - self.frame) / self.fps, frozen_frame=True)
            self.frame = frame

    def play_frames(self, frames, *animations, rate=smooth):
        self.play(*animations, run_time=frames / self.fps, rate_func=rate)
        self.frame += frames

    def at(self, cue, *animations, frames=20, until=None, rate=smooth):
        self.wait_until(self.cues[cue])
        if until:
            frames = min(frames, self.cues[until] - self.frame)
        self.play_frames(frames, *animations, rate=rate)

    def shuffle_pieces(self):
        grid = MAIN_GRID
        self.opening_grid = grid_lines(grid)
        self.pieces = [piece(grid, index, origin) for index, origin in enumerate(LAYOUT_A)]
        self.add(self.opening_grid, *self.pieces)

        def slide(index, delay, lift):
            item = self.pieces[index]
            start = grid(*LAYOUT_A[index])
            offset = grid(*LAYOUT_B[index]) - start
            resting_center = item.get_center().copy()

            def follow_track(mob, alpha):
                progress = smooth(np.clip((alpha - delay) / .70, 0, 1))
                arc = lift * np.sin(np.pi * progress)
                mob.move_to(resting_center + offset * progress + point(0, arc))

            return UpdateFromAlphaFunc(item, follow_track)

        self.at('slide', slide(0, .07, 1.02), slide(1, 0, .79), slide(2, .24, -.87),
                slide(3, .28, .37), frames=84, until='size', rate=linear)

        dimensions = VGroup(
            measure(grid(0, -.25), grid(13, -.25), '13', point(0, -.33)),
            measure(grid(13.2, 0), grid(13.2, 5), '5', point(.27, 0)),
        )
        self.at('size', FadeIn(dimensions), until='hole')

        self.opening_hole = hole_outline(grid)
        source = grid(HOLE[0] + .5, 0)
        self.hole_marker = VGroup(
            line(source, source + point(0, -.40), MINT, 2.5),
            label('1 × 1', source + point(0, -.61), MINT),
        ).set_z_index(8)
        self.at('hole', FadeOut(dimensions), Create(self.opening_hole),
                FadeIn(self.hole_marker), frames=23, until='question')

    def compare_slopes(self):
        grid = MAIN_GRID
        edge_light = VGroup(
            line(grid(0, 0), grid(5, 2), BLUE, 8),
            line(grid(5, 2), grid(13, 5), CORAL, 8),
        ).set_z_index(6)
        self.at('edge', Create(edge_light), FadeOut(self.opening_hole),
                FadeOut(self.hole_marker), frames=27, until='coral')

        coral_grid = Grid(-3.77, -.29, .47)
        blue_grid = Grid(1.08, -.29, .47)
        coral, blue, gold, purple = self.pieces
        coral_rise = measure(coral_grid(8.27, 0), coral_grid(8.27, 3), '3', point(.27, 0), CORAL)
        coral_run = measure(coral_grid(0, -.31), coral_grid(8, -.31), '8', point(0, -.29), CORAL)
        blue_rise = measure(blue_grid(5.27, 0), blue_grid(5.27, 2), '2', point(.27, 0), BLUE)
        blue_run = measure(blue_grid(0, -.31), blue_grid(5, -.31), '5', point(0, -.29), BLUE)

        self.at('coral', Transform(coral, piece(coral_grid, 0, (0, 0))),
                Transform(blue, piece(blue_grid, 1, (0, 0), dimmed=True)), FadeOut(edge_light),
                FadeOut(gold), FadeOut(purple), FadeOut(self.opening_grid),
                FadeIn(coral_rise), frames=24, until='coral-run')
        self.at('coral-run', FadeIn(coral_run), until='blue')
        self.at('blue', Transform(blue, piece(blue_grid, 1, (0, 0))), FadeIn(blue_rise),
                until='blue-run')
        self.at('blue-run', FadeIn(blue_run), until='steeper')

        comparison = VGroup(
            label('3/8', point(-.96, -1.93), CORAL, .40),
            label('<', point(0, -1.93), MUTED, .32),
            label('2/5', point(.96, -1.93), BLUE, .40),
        )
        self.at('steeper', FadeIn(comparison), until='bend')
        self.slope_diagram = (coral, blue, coral_rise, coral_run, blue_rise, blue_run, comparison)

    def compare_outlines(self):
        grid = Grid(-3.51, -1.48, .54)
        origin, far_corner = grid(0, 0), grid(13, 5)

        def paths(join_x, join_y, left_color, right_color, magnification):
            # Keep the diagonal fixed and multiply only the signed vertical residual.
            reference_y = 5 * join_x / 13
            join = grid(join_x, reference_y + (join_y - reference_y) * magnification)
            return VGroup(
                line(origin, join, left_color, 6.5),
                line(join, far_corner, right_color, 6.5),
                Dot(join, radius=.074, color=WHITE, stroke_color=INK, stroke_width=2),
            ).set_z_index(5)

        reference = DashedLine(origin, far_corner, dash_length=.14, dashed_ratio=.50,
                               stroke_color=WHITE, stroke_width=2.8).set_z_index(6)
        endpoints = VGroup(Dot(origin, radius=.060, color=WHITE),
                           Dot(far_corner, radius=.060, color=WHITE)).set_z_index(7)
        first = paths(8, 3, CORAL, BLUE, 1)
        first_magnified = paths(8, 3, CORAL, BLUE, 12)
        second = paths(5, 2, BLUE, CORAL, 12).set_z_index(6)
        zoom = label('Vertical gap from dashed line ×12', point(0, -2.31), MUTED, .29)

        self.at('bend', *(FadeOut(item) for item in self.slope_diagram), FadeIn(first),
                FadeIn(reference), FadeIn(endpoints), frames=17)
        self.wait_until(self.cues['bend'] + 22)
        self.play_frames(20, Transform(first, first_magnified), FadeIn(zoom))
        self.at('reverse', first.animate.set_opacity(.53), FadeIn(second),
                frames=23, until='count')
        self.outlines = (first, second, reference, endpoints, zoom)

    def count_pockets(self):
        first, second = FIRST_GRID, SECOND_GRID
        first_caption = label('First layout', point(-2.03, 2.26), WHITE, .29)
        second_caption = label('After the swap', point(-1.88, -1.08), WHITE, .29)
        triangles = VGroup(
            *(piece(grid, index, layout[index]) for grid, layout in
              ((first, LAYOUT_A), (second, LAYOUT_B)) for index in range(2)),
        )
        grids = VGroup(grid_lines(first), grid_lines(second))
        self.at('count', *(FadeOut(item) for item in self.outlines), FadeIn(grids),
                FadeIn(triangles), FadeIn(first_caption), FadeIn(second_caption),
                frames=22, until='first')

        first_pocket = pocket(first, 8, 5, 3)
        first_dimensions = pocket_dimensions(first, 8, 5, 3)
        self.at('first', FadeIn(first_pocket), FadeIn(first_dimensions),
                frames=22, until='fifteen')
        first_total = label('15', first(10.5, 1.5), MINT, .47, plate=True)
        self.at('fifteen', FadeIn(first_total), frames=15, until='second')

        second_pocket = pocket(second, 5, 8, 2)
        second_dimensions = pocket_dimensions(second, 5, 8, 2)
        self.at('second', FadeIn(second_pocket), FadeIn(second_dimensions),
                frames=22, until='sixteen')
        second_total = label('16', second(9, 1), MINT, .46, plate=True)
        self.at('sixteen', FadeIn(second_total), frames=15, until='fill')

        fills = VGroup(
            *(piece(grid, index, layout[index]) for grid, layout in
              ((first, LAYOUT_A), (second, LAYOUT_B)) for index in (2, 3)),
        )
        self.at('fill', FadeOut(first_total), FadeOut(second_total),
                FadeOut(first_pocket), FadeOut(second_pocket),
                FadeOut(first_dimensions), FadeOut(second_dimensions), FadeIn(fills),
                frames=29, until='empty')
        self.at('empty', Create(hole_outline(second)), frames=20, until='conclude')
