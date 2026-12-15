import json
import math
import os
from pathlib import Path

import numpy as np
from manim import (
    Arc, Arrow, Circle, Create, DashedLine, Dot, FadeIn, FadeOut, Line, Scene, Square,
    Text, UpdateFromAlphaFunc, VGroup, config, smooth,
)

INK = '#070910'
GRID = '#223148'
AXIS = '#536782'
PALE = '#E4EEFB'
AMBER = '#FFC568'
VIOLET = '#A391FF'
CYAN = '#56E4D9'
TILE_SIZE = .56
POINT_SIZE = .88
PICTURE_CENTER = np.array([0., .08, 0.])
PROOF_CENTER = np.array([-.37, -.4, 0.])
PIXEL = (3, 1)
PATH = (PIXEL, (2, 1), (2, 3), (-1, 3))
RASTER = (
    '...p...',
    '...lp..',
    '.bblcpG',
    'blccwcc',
    '.bbblp.',
    '...lp..',
    '...p...',
)
COLORS = {
    '.': '#131B2A', 'b': '#2C62B5', 'l': '#477FE1', 'p': '#AA93FF',
    'c': '#64DCE5', 'w': '#D7FFFA', 'G': '#B9A1FF',
}

config.background_color = INK
config.frame_width = 9.6
config.frame_height = 9


def location(x, y, *, size=TILE_SIZE, center=PICTURE_CENTER):
    return center + size * np.array([x, y, 0.])


def proof_location(x, y):
    return location(x, y, size=POINT_SIZE, center=PROOF_CENTER)


def text(label, point, color=PALE, size=30):
    return Text(label, font='Arial', font_size=size, color=color).move_to(point)


def axes(project, limit, *, numbered=False):
    grid = VGroup()
    for n in range(-limit, limit + 1):
        width = 1.25 if n else 2
        color = GRID if n else AXIS
        grid.add(
            Line(project(n, -limit), project(n, limit), color=color, stroke_width=width),
            Line(project(-limit, n), project(limit, n), color=color, stroke_width=width),
        )
    grid.add(Dot(project(0, 0), radius=.048, color=PALE))
    if numbered:
        for n in (-2, -1, 1, 2, 3):
            grid.add(text(str(n), project(n, -.27), AXIS, 21))
            grid.add(text(str(n), project(-.24, n), AXIS, 21))
        grid.add(text('x', project(4.28, 0), PALE, 32),
                 text('y', project(0, 4.22), PALE, 32))
    return grid


def gold_dot(point, radius=.102):
    halo = Dot(point, radius=radius * 1.77, color=AMBER, fill_opacity=.19)
    spot = Dot(point, radius=radius, color=AMBER)
    core = Dot(point, radius=radius * .46, color='#FFF1CB')
    return VGroup(halo, spot, core).set_z_index(5)


def bracket_frame():
    corners = VGroup()
    for x in (-1, 1):
        for y in (-1, 1):
            point = location(x * 3.78, y * 3.78)
            corners.add(
                Line(point, location(x * 3.13, y * 3.78), color=AXIS, stroke_width=2),
                Line(point, location(x * 3.78, y * 3.13), color=AXIS, stroke_width=2),
            )
    return corners


class Raster:
    def __init__(self, ghost=False):
        self.coordinates = []
        self.layer = VGroup()
        for row, pixels in enumerate(RASTER):
            for col, color in enumerate(pixels):
                point = (col - 3, 3 - row)
                if ghost and color == '.':
                    continue
                cell = Square(
                    side_length=TILE_SIZE * .912,
                    stroke_color=AXIS if ghost else '#121D2E',
                    stroke_width=1.7 if ghost else 1,
                    fill_color=COLORS[color],
                    fill_opacity=0 if ghost else 1,
                ).move_to(location(*point))
                if point == PIXEL and not ghost:
                    cell = VGroup(cell, gold_dot(location(*point)))
                self.coordinates.append(point)
                self.layer.add(cell)
        self.layer.set_z_index(0 if ghost else 1)

    def slide(self, axis, rows=None):
        destinations = []
        for x, y in self.coordinates:
            if axis == 'x' and (rows is None or rows(y)):
                destinations.append((x - y, y))
            elif axis == 'y':
                destinations.append((x, y + x))
            else:
                destinations.append((x, y))

        positions = [(cell, cell.get_center(), location(*point))
                     for cell, point in zip(self.layer, destinations)]
        self.coordinates = destinations

        def move(_, alpha):
            for cell, start, end in positions:
                cell.move_to(start + alpha * (end - start))

        return UpdateFromAlphaFunc(self.layer, move)


def shift_arrows(direction):
    arrows = VGroup()
    for units in (1, 2, 3):
        y = units * direction
        x = (-4.32 if y > 0 else 4.32) + .08 * direction
        start = location(x, y)
        end = location(x - .64 * y, y)
        arrows.add(Arrow(start, end, color=VIOLET, buff=0, stroke_width=4,
                         max_tip_length_to_length_ratio=.45))
    return arrows.set_z_index(3)


def projection(x, y):
    point = proof_location(x, y)
    lines = VGroup(DashedLine(proof_location(x, 0), point, dash_length=.1,
                              color=VIOLET, stroke_width=2.2),
                   DashedLine(proof_location(0, y), point, dash_length=.1,
                              color=CYAN, stroke_width=2.2))
    x_tick = Dot(proof_location(x, 0), radius=.044, color=VIOLET)
    y_tick = Dot(proof_location(0, y), radius=.044, color=CYAN)
    return VGroup(lines, x_tick, y_tick)


def angle_marks(project, radius, *, with_radii=True):
    phi = math.atan2(PIXEL[1], PIXEL[0])
    center = project(0, 0)
    lines = VGroup()
    if with_radii:
        lines.add(
            DashedLine(center, project(*PATH[0]), color=AMBER, stroke_width=2, dash_length=.10),
            DashedLine(center, project(*PATH[-1]), color=AMBER, stroke_width=2, dash_length=.10),
        )
    arc = Arc(start_angle=phi, angle=math.pi / 2, arc_center=center,
              radius=radius, color=AMBER, stroke_width=4.5)
    label_point = center + (radius + .32) * np.array([math.cos(phi + math.pi / 4),
                                                      math.sin(phi + math.pi / 4), 0.])
    return lines, arc, text('90°', label_point, AMBER, 32)


class ThreeSlideRotation(Scene):
    def advance(self, target):
        if target < self.clock:
            raise ValueError(f'Animation exceeds its allotted cue by {self.clock - target} frames.')
        if target > self.clock:
            self.wait((target - self.clock) / self.fps)
            self.clock = target

    def play_frames(self, frames, *animations):
        self.play(*animations, run_time=frames / self.fps, rate_func=smooth)
        self.clock += frames

    def at(self, cue, *animations, frames=15):
        self.advance(self.cues[cue])
        self.play_frames(frames, *animations)

    def show_angle(self, project, radius, cue, *, with_radii=True):
        lines, arc, label = angle_marks(project, radius, with_radii=with_radii)
        self.at(cue, Create(arc), FadeIn(lines, label), frames=18)
        return VGroup(lines, arc, label)

    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text())
        self.cues = timeline['cues']
        self.fps = timeline['fps']
        self.clock = 0
        self.opening()
        self.mechanism()
        self.pixel_proof()
        self.finale()
        self.advance(timeline['maxFrames'] + 3)

    def opening(self):
        self.grid = axes(location, 7)
        self.frame = bracket_frame()
        picture = Raster()
        ghost = Raster(ghost=True)
        self.add(self.grid, self.frame, picture.layer)
        ripple = Circle(radius=.20, color=AMBER, stroke_width=3).move_to(location(*PIXEL))
        self.add(ripple.set_opacity(0).set_z_index(6))
        self.at('gold', ripple.animate.set_opacity(.9), frames=5)
        self.play_frames(17, ripple.animate.scale(2.55).set_opacity(0))
        self.remove(ripple)
        self.at('demo-h', picture.slide('x'), FadeIn(ghost.layer), frames=15)
        self.at('demo-v', picture.slide('y'), frames=15)
        self.at('demo-h2', picture.slide('x'), frames=16)
        angle = self.show_angle(location, 2.24, 'quarter', with_radii=False)
        self.open_layers = VGroup(ghost.layer, picture.layer, angle)

    def mechanism(self):
        rows = Raster()
        left_arrows = shift_arrows(1)
        right_arrows = shift_arrows(-1)
        pivot = gold_dot(PICTURE_CENTER, .075)
        self.at('mechanism', FadeOut(self.open_layers), FadeIn(rows.layer), frames=13)
        self.at('high', rows.slide('x', lambda y: y > 0), FadeIn(left_arrows), frames=24)
        self.at('low', rows.slide('x', lambda y: y < 0), FadeIn(right_arrows), frames=24)
        self.at('center', FadeIn(pivot), frames=12)
        self.row_layers = VGroup(rows.layer, self.grid, self.frame, left_arrows, right_arrows, pivot)

    def pixel_proof(self):
        grid = axes(proof_location, 4, numbered=True)
        visited = VGroup()
        traces = VGroup()
        px = gold_dot(proof_location(*PATH[0]), .142)
        self.at('pixel', FadeOut(self.row_layers), FadeIn(grid, px), frames=21)
        guides = projection(*PATH[0])
        self.at('start', FadeIn(guides), frames=15)

        for index, cue in enumerate(('subtract', 'add', 'last-move')):
            start = proof_location(*PATH[index])
            end = proof_location(*PATH[index + 1])
            next_guides = projection(*PATH[index + 1])
            color = CYAN if index == 1 else VIOLET
            trace = Line(start, end, color=color, stroke_width=6).set_z_index(2)
            station = Dot(start, radius=.077, color=color).set_z_index(3)
            self.at(cue, FadeOut(guides), FadeIn(station), Create(trace),
                    px.animate.move_to(end), frames=22)
            self.play_frames(10, FadeIn(next_guides))
            traces.add(trace)
            visited.add(station)
            guides = next_guides
        self.angle = self.show_angle(proof_location, 1.36, 'angle')
        self.proof_layers = VGroup(grid, guides, traces, visited, px, self.angle)

    def finale(self):
        finale = Raster()
        self.at('every', FadeOut(self.proof_layers), FadeIn(self.grid, self.frame, finale.layer),
                frames=16)
        self.play_frames(13, finale.slide('x'))
        self.play_frames(13, finale.slide('y'))
        self.play_frames(13, finale.slide('x'))
        self.show_angle(location, 2.24, 'turned', with_radii=False)
