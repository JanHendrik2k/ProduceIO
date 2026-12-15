import json
import math
import os
from pathlib import Path

import numpy as np
from manim import (
    ApplyPointwiseFunction, Arc, Arrow, Circle, Create, DashedLine, Dot, FadeIn,
    FadeOut, Indicate, Line, Rectangle, Scene, Square, Text, Transform,
    UpdateFromAlphaFunc, VGroup, config, smooth,
)

INK = '#080A12'
GRID = '#24314A'
AXIS = '#53637F'
WHITE = '#F1F4FF'
MUTED = '#9CAAC3'
GOLD = '#FFD065'
AQUA = '#61F0DF'
LILAC = '#B5A1FF'
GHOST = '#536177'
PICTURE_UNIT = .67
GRAPH_UNIT = .89
PICTURE_CENTER = np.array([0., .10, 0.])
GRAPH_CENTER = np.array([-.53, -.66, 0.])
START = (3, 1)
PATH = (START, (2, 1), (2, 3), (-1, 3))
LETTER = (
    'ccccpl.',
    'cb...lp',
    'cb...pG',
    'cccclp.',
    'cb.b...',
    'cb..l..',
    'cb...p.',
)
PALETTE = {
    'c': '#73EDDF', 'b': '#33B3D0', 'l': '#70B6FF',
    'p': '#AC97FF', 'G': '#C0AEFF',
}

config.background_color = INK
config.frame_width = 9.6
config.frame_height = 9


def place(x, y, *, unit, center):
    return center + unit * np.array([x, y, 0.])


def picture(x, y):
    return place(x, y, unit=PICTURE_UNIT, center=PICTURE_CENTER)


def chart(x, y):
    return place(x, y, unit=GRAPH_UNIT, center=GRAPH_CENTER)


def label(value, pos, color=WHITE, size=36):
    return Text(value, font='Arial', weight='BOLD', font_size=size, color=color).move_to(pos)


def point(pos, size=.12):
    return VGroup(
        Dot(pos, radius=size * 1.75, color=GOLD, fill_opacity=.18),
        Dot(pos, radius=size, color=GOLD),
        Dot(pos, radius=size * .39, color='#FFF1BC'),
    ).set_z_index(8)


def guide(start, end, color, width=2.8):
    return DashedLine(start, end, dash_length=.11, color=color, stroke_width=width)


def picture_grid():
    grid = VGroup()
    for n in range(-6, 7):
        color = GRID if n else AXIS
        width = 1.2 if n else 2.2
        grid.add(
            Line(picture(n, -6), picture(n, 6), color=color, stroke_width=width),
            Line(picture(-6, n), picture(6, n), color=color, stroke_width=width),
        )
    return grid.set_z_index(-4)


def chart_grid():
    grid = VGroup()
    for n in range(-3, 5):
        color = GRID if n else AXIS
        width = 1.4 if n else 2.3
        grid.add(
            Line(chart(n, -2.9), chart(n, 4.3), color=color, stroke_width=width),
            Line(chart(-3.6, n), chart(4.9, n), color=color, stroke_width=width),
        )
    grid.add(Dot(chart(0, 0), radius=.052, color=WHITE),
             label('x', chart(5.03, 0), MUTED, 28),
             label('y', chart(0, 4.54), MUTED, 28))
    for n in (-1, 1, 2, 3):
        grid.add(label(str(n).replace('-', '−'), chart(n, -.26), MUTED, 21),
                 label(str(n).replace('-', '−'), chart(-.25, n), MUTED, 21))
    return grid.set_z_index(-4)


def image_shear(x, y, axis, amount):
    return (x + amount * y, y) if axis == 'horizontal' else (x, y + amount * x)


class Letter:
    def __init__(self, *, outline=False, vector=False):
        self.vector = vector
        self.cells = VGroup()
        self.coords = []
        for row, line in enumerate(LETTER):
            for column, value in enumerate(line):
                if value == '.':
                    continue
                x, y = column - 3, 3 - row
                color = GHOST if outline else PALETTE[value]
                tile = Square(
                    side_length=PICTURE_UNIT * (.93 if outline else .88),
                    stroke_color=color,
                    stroke_width=2 if outline else 1,
                    fill_color=color,
                    fill_opacity=0 if outline else 1,
                ).move_to(picture(x, y))
                if value == 'G' and not outline:
                    tile = VGroup(tile, point(picture(x, y), .106))
                self.cells.add(tile)
                self.coords.append((x, y))
        self.cells.set_z_index(0 if outline else 2)

    def slide(self, axis, amount):
        if self.vector:
            def transform(v):
                x, y, _ = (v - PICTURE_CENTER) / PICTURE_UNIT
                return picture(*image_shear(x, y, axis, amount))

            return ApplyPointwiseFunction(transform, self.cells)

        dest = [image_shear(x, y, axis, amount) for x, y in self.coords]
        motions = [(cell, cell.get_center().copy(), picture(*end))
                   for cell, end in zip(self.cells, dest)]
        self.coords = dest

        def move(_, alpha):
            for cell, start, end in motions:
                cell.move_to(start + alpha * (end - start))

        return UpdateFromAlphaFunc(self.cells, move)


def angle(degrees):
    start_angle = math.atan2(START[1], START[0])
    stop = math.radians(degrees)
    radius = 2.78
    arc = Arc(radius=radius, start_angle=start_angle, angle=stop,
              arc_center=PICTURE_CENTER, color=GOLD, stroke_width=5)
    midpoint = start_angle + stop / 2
    title = label(f'{degrees}°', PICTURE_CENTER + np.array([
        math.cos(midpoint) * (radius + .43), math.sin(midpoint) * (radius + .43), 0.,
    ]), GOLD, 44)
    return VGroup(arc, title).set_z_index(5)


def row_guide(height, color, reverse=False):
    coords = (-3.8, -5.4) if reverse else (3.8, 5.4)
    arrow = Arrow(picture(coords[0], height), picture(coords[1], height),
                  buff=0, color=color, stroke_width=6, max_tip_length_to_length_ratio=.22)
    line = Line(picture(-5.65, height), picture(5.65, height), color=color, stroke_width=2)
    line.set_stroke(opacity=.31)
    return VGroup(line, arrow).set_z_index(5)


def vertical_bracket(x, low, high, color):
    rail = VGroup(
        Line(chart(x, low), chart(x, high), color=color, stroke_width=4),
        Line(chart(x - .12, low), chart(x + .12, low), color=color, stroke_width=4),
        Line(chart(x - .12, high), chart(x + .12, high), color=color, stroke_width=4),
    )
    return rail.set_z_index(5)


class RotationRecut(Scene):
    def wait_until(self, frame):
        if frame < self.clock:
            raise ValueError(f'Cut overlaps a spoken cue by {self.clock - frame} frames.')
        if frame > self.clock:
            self.wait((frame - self.clock) / self.fps)
            self.clock = frame

    def play_frames(self, frames, *animations):
        self.play(*animations, run_time=frames / self.fps, rate_func=smooth)
        self.clock += frames

    def at(self, cue, *animations, frames=15):
        self.wait_until(self.cues[cue])
        self.play_frames(frames, *animations)

    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text())
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.clock = 0
        self.opening()
        self.rows()
        self.target()
        self.proof()
        self.finale()
        self.wait_until(timeline['maxFrames'] + 3)

    def opening(self):
        artwork = Letter()
        ghost = Letter(outline=True)
        grid = picture_grid()
        self.add(grid, ghost.cells, artwork.cells)
        self.play_frames(22, artwork.slide('horizontal', -1))
        self.wait_until(25)
        self.play_frames(22, artwork.slide('vertical', 1))
        self.wait_until(51)
        self.play_frames(23, artwork.slide('horizontal', -1))
        mark = angle(90)
        self.play_frames(12, Create(mark[0]), FadeIn(mark[1]))
        self.opening_art = VGroup(grid, ghost.cells, artwork.cells, mark)

    def rows(self):
        artwork = Letter()
        grid = picture_grid()
        top = row_guide(2, LILAC, reverse=True)
        bottom = row_guide(-2, LILAC)
        center = Line(picture(-5.65, 0), picture(5.65, 0), color=GOLD, stroke_width=3)
        center.set_stroke(opacity=.68).set_z_index(5)
        middle = Dot(PICTURE_CENTER, color=GOLD, radius=.055).set_z_index(6)
        self.at('whole', FadeOut(self.opening_art), FadeIn(grid, artwork.cells), frames=14)
        self.at('higher', artwork.slide('horizontal', -1), FadeIn(top, bottom, center, middle), frames=24)
        self.at('below', Indicate(bottom[1], scale_factor=1.14, color=WHITE), frames=16)
        self.rows_art = VGroup(grid, artwork.cells, top, bottom, center, middle)

    def target(self):
        grid = chart_grid()
        start = chart(*START)
        end = chart(*PATH[-1])
        self.dot = point(start, .143)
        self.at('pixel', FadeOut(self.rows_art), FadeIn(grid, self.dot), frames=17)
        initial = VGroup(
            guide(chart(3, 0), start, LILAC),
            guide(chart(0, 1), start, AQUA),
            label('(3, 1)', chart(3.38, .55), GOLD, 38),
        )
        self.at('origin', FadeIn(initial), frames=13)

        vec = start - GRAPH_CENTER
        phi = math.atan2(vec[1], vec[0])
        arc = Arc(radius=1.26, start_angle=phi, angle=math.pi / 2, arc_center=GRAPH_CENTER,
                  stroke_width=4, color=GOLD)
        angle_label = label('90°', chart(.75, 1.68), GOLD, 31)
        radii = VGroup(guide(GRAPH_CENTER, start, GHOST), guide(GRAPH_CENTER, end, GHOST))
        ring = Circle(radius=.20, color=GOLD, stroke_width=4.5).move_to(end).set_z_index(6)
        self.at('target', Create(arc), FadeIn(radii, ring, angle_label), frames=21)
        destination = label('(−1, 3)', chart(-1.05, 3.46), GOLD, 38)
        self.at('one-left', FadeIn(destination), frames=13)

        target_row = guide(chart(-3.5, 3), chart(4.43, 3), AQUA, 3.4).set_z_index(-1)
        target_row.set_stroke(opacity=.68)
        self.at('sideways', FadeOut(arc, radii, angle_label), FadeIn(target_row), frames=15)
        target_label = label('Target height', chart(-2.08, 2.67), AQUA, 32)
        self.at('target-height', FadeIn(target_label), frames=12)

        variables = label('(x, y)', chart(3.38, .55), GOLD, 39)
        self.at('variables', Transform(initial[2], variables), frames=13)

        self.jump_rail = vertical_bracket(4.04, 1, 3, AQUA)
        self.at('jump', Create(self.jump_rail), frames=20)
        self.jump_label = label('x − y', chart(4.56, 2), AQUA, 36)
        self.at('jump-value', FadeIn(self.jump_label), frames=14)
        self.start_hint = initial
        self.target_row = target_row
        self.grid_art = VGroup(grid, target_label, ring, destination)

    def proof(self):
        traces = VGroup()
        visited = VGroup()
        current_width = Arrow(chart(0, .03), chart(3, .03), color=LILAC, buff=0,
                              stroke_width=4, max_tip_length_to_length_ratio=.09)
        width_label = label('Current width', chart(1.5, -.49), LILAC, 28)
        self.at('column', FadeIn(current_width, width_label), frames=16)

        first_stop = chart(*PATH[1])
        first_trace = Line(chart(*START), first_stop, color=LILAC, stroke_width=7).set_z_index(3)
        first_mark = Dot(chart(*START), color=LILAC, radius=.062).set_z_index(5)
        first_signed = label('−y', chart(2.6, 1.37), LILAC, 38)
        short_width = Arrow(chart(0, .03), chart(2, .03), color=LILAC, buff=0,
                            stroke_width=4, max_tip_length_to_length_ratio=.13)
        short_label = label('x − y', chart(1, -.49), LILAC, 35)
        self.at('first-move', Create(first_trace), FadeIn(first_mark, first_signed),
                FadeOut(self.start_hint), self.dot.animate.move_to(first_stop),
                Transform(current_width, short_width), Transform(width_label, short_label), frames=19)
        traces.add(first_trace, first_signed)
        visited.add(first_mark)

        upper = chart(*PATH[2])
        second_trace = Line(first_stop, upper, color=AQUA, stroke_width=7).set_z_index(3)
        second_mark = Dot(first_stop, color=AQUA, radius=.062).set_z_index(5)
        vertical_amount = label('+(x − y)', chart(2.78, 2.03), AQUA, 34)
        self.at('vertical', FadeOut(current_width, width_label, self.jump_rail, self.jump_label),
                Create(second_trace), FadeIn(second_mark, vertical_amount),
                self.dot.animate.move_to(upper), frames=20)
        traces.add(second_trace, vertical_amount)
        visited.add(second_mark)

        height_old = vertical_bracket(4.03, 0, 1, LILAC)
        height_new = vertical_bracket(4.03, 1, 3, AQUA)
        old_name = label('y', chart(4.43, .5), LILAC, 34)
        new_name = label('x − y', chart(4.55, 1.96), AQUA, 34)
        self.play_frames(12, FadeIn(height_old, old_name, height_new, new_name))
        self.at('cancel-y', Indicate(self.target_row, color=AQUA, scale_factor=1), frames=16)
        full_height = vertical_bracket(4.03, 0, 3, AQUA)
        height_name = label('x', chart(4.49, 1.5), AQUA, 42)
        self.at('height-x', FadeOut(height_old, old_name, height_new, new_name),
                FadeIn(full_height, height_name), frames=14)

        last_stop = chart(*PATH[-1])
        last_trace = Line(upper, last_stop, color=LILAC, stroke_width=7).set_z_index(3)
        last_mark = Dot(upper, color=LILAC, radius=.065).set_z_index(5)
        last_signed = label('−x', chart(.55, 3.41), LILAC, 40)
        self.at('last-move', Create(last_trace), FadeIn(last_mark, last_signed),
                self.dot.animate.move_to(last_stop), frames=20)
        traces.add(last_trace, last_signed)
        visited.add(last_mark)
        self.at('land', Indicate(self.dot, scale_factor=1.22, color=GOLD), frames=20)
        self.proof_art = VGroup(self.grid_art, self.dot, self.target_row, traces, visited, full_height, height_name)

    def finale(self):
        art = Letter()
        grid = picture_grid()
        ghost = Letter(outline=True)
        self.at('every', FadeOut(self.proof_art), FadeIn(grid, ghost.cells, art.cells), frames=12)
        self.play_frames(13, art.slide('horizontal', -1))
        self.play_frames(13, art.slide('vertical', 1))
        self.play_frames(13, art.slide('horizontal', -1))
        vector = Letter(vector=True)
        self.at('change', FadeOut(art.cells), FadeIn(vector.cells), frames=16)
        theta = math.radians(37)
        h = -math.tan(theta / 2)
        v = math.sin(theta)
        start = self.cues['same']
        finish = self.cues['thirty-seven'] + 4
        self.wait_until(start)
        duration = finish - start
        self.play_frames(duration // 3, vector.slide('horizontal', h))
        self.play_frames(duration // 3, vector.slide('vertical', v))
        self.play_frames(duration - 2 * (duration // 3), vector.slide('horizontal', h))
        mark = angle(37)
        self.play_frames(13, Create(mark[0]), FadeIn(mark[1]))
