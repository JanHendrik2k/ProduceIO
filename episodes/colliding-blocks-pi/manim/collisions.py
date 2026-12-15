import json
import math
import os
from pathlib import Path

import numpy as np
from manim import (
    Arc, Arrow, Create, Dot, FadeIn, FadeOut, GrowArrow, Line, Polygon,
    Rectangle, Scene, Text, Transform, UpdateFromAlphaFunc, VGroup, config,
    linear, smooth,
)

INK = '#0C111C'
PAPER = '#F0F5FD'
MUTED = '#B8CBDF'
GRID = '#314158'
BLUE = '#829FF5'
MINT = '#75D6BB'
GOLD = '#FFD17A'
THETA = math.atan(1 / 3)
DISPLAY_MASS = 9

config.background_color = INK
config.frame_width = 9
config.frame_height = 9 * 842 / 936


def point(x, y):
    return np.array((x, y, 0.0))


def label(value, size, x=0, y=0, color=PAPER, *, bold=False):
    return Text(value, font='Arial', font_size=size, color=color,
                weight='BOLD' if bold else 'NORMAL').move_to(point(x, y))


def direction(angle):
    return point(math.cos(angle), math.sin(angle))


def stroke(a, b, color=GRID, width=3):
    return Line(a, b, color=color, stroke_width=width)


def vector(a, b, color):
    return Arrow(a, b, buff=0, color=color, stroke_width=5, tip_length=.17,
                 max_tip_length_to_length_ratio=.24)


def events(mass, x=4.95, y=1.22):
    """Return physical positions at each contact for a stationary unit mass."""
    v, u = -1.0, 0.0
    positions = [(x, y)]
    surfaces = []
    while True:
        wall = -y / u if u < -1e-12 else math.inf
        block = (x - y) / (u - v) if u - v > 1e-12 else math.inf
        dt = min(wall, block)
        if not math.isfinite(dt):
            return np.array(positions), surfaces, (v, u)
        x, y = x + v * dt, y + u * dt
        if wall < block:
            y = 0.0
            u = -u
            surfaces.append('wall')
        else:
            x = y
            v, u = ((mass - 1) * v + 2 * u) / (mass + 1), (2 * mass * v + (1 - mass) * u) / (mass + 1)
            surfaces.append('block')
        positions.append((x, y))


def reflect_path_tail(positions, hit, theta):
    mirror = direction(hit * theta)
    for index in range(hit + 1, len(positions)):
        p = positions[index]
        positions[index] = 2 * np.dot(mirror, p) * mirror - p


def rail_contact_frames(positions, start, first_hit, wall_hit, last_hit):
    if len(positions) == 4:
        return np.array([start, first_hit, wall_hit, last_hit])

    # The wall reverses the small block's velocity without changing its speed.
    rebound_frames = (wall_hit - first_hit) * positions[3, 1] / positions[1, 1]
    next_hit = wall_hit + rebound_frames
    # In the compressed burst, give long flights more screen time than short ones.
    distance = np.max(np.abs(np.diff(positions[3:], axis=0)), axis=1)
    progress = np.cumsum(distance) / distance.sum()
    return np.r_[start, first_hit, wall_hit, next_hit, next_hit + (last_hit - next_hit) * progress]


class CollidingBlocks(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text())
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.cursor = 0
        self.show_rail()
        self.show_positions()
        self.show_reflection()
        self.show_unfolding()
        self.show_angle()
        self.wait_until(timeline['duration'])

    def wait_until(self, frame):
        if frame > self.cursor:
            self.wait((frame - self.cursor) / self.fps)
            self.cursor = frame

    def play_frames(self, frames, *animations, rate=smooth):
        self.play(*animations, run_time=frames / self.fps, rate_func=rate)
        self.cursor += frames

    def at(self, cue):
        return self.cues[cue]

    def show_rail(self):
        for mass, start, end, first_hit, wall_hit, last_hit in (
            (1, 0, self.at('hundred'), self.at('count') + 16,
             (self.at('count') + 16 + self.at('equal')) // 2, self.at('equal')),
            (100, self.at('hundred'), self.at('million'), self.at('hundred') + 20,
             self.at('hundred') + 42, self.at('thirty-one')),
            (1_000_000, self.at('million'), self.at('track'), self.at('million') + 20,
             self.at('million') + 42, self.at('pi-question') - 9),
        ):
            positions, surfaces, velocities = events(mass)
            count = len(surfaces)
            frames = rail_contact_frames(positions, start, first_hit, wall_hit, last_hit)
            positions = np.vstack((positions, positions[-1] + np.array(velocities) * .78))
            frames = np.r_[frames, min(end, last_hit + 27)]
            steps = np.arange(len(frames))

            wall, floor = -3.76, -1.20
            scale, small_width = 1.17, .64
            heavy_width, heavy_height = (.64, .64) if mass == 1 else ((1.03, 1.04) if mass == 100 else (1.27, 1.43))
            base = VGroup(stroke(point(wall, floor), point(4.10, floor), MUTED, 3),
                          stroke(point(wall, floor), point(wall, floor + 1.78), MUTED, 4))
            for i in range(7):
                y = floor + .24 + .23 * i
                base.add(stroke(point(wall - .16, y - .11), point(wall, y), GRID, 3))
            base.add(label('WALL', 27, wall + .26, floor + 2.03, MUTED, bold=True))
            base.add(label('COLLISIONS', 33, 0, 3.02, MUTED, bold=True))
            base.add(label(f'{mass:,} : 1', 54, 0, -2.30, PAPER, bold=True))
            base.add(label('MASS RATIO', 25, 0, -2.94, MUTED, bold=True))
            if mass == 1:
                base.add(label('Frictionless track   ·   Elastic impacts', 27, 0, -3.52, MUTED))
            speed_note = VGroup()
            if mass != 1:
                speed_note.add(label('Time compressed', 27, 0, -3.52, MUTED))

            small = Rectangle(width=small_width, height=.64, color=MINT, fill_color='#244941',
                              fill_opacity=1, stroke_width=4)
            heavy = Rectangle(width=heavy_width, height=heavy_height, color=BLUE, fill_color='#28385F',
                              fill_opacity=1, stroke_width=4)
            small_text = label('m', 30, color=MINT, bold=True)
            heavy_text = label('M', 30 if mass == 1 else 40, color=BLUE, bold=True)
            figure = VGroup(small, heavy, small_text, heavy_text)
            counter = VGroup()
            flash = Dot(radius=.11, color=GOLD, fill_opacity=0).set_z_index(3)
            wall_flash = stroke(point(wall - .05, floor + .09), point(wall - .05, floor + 1.05), GOLD, 5)
            trails = VGroup()
            if mass != 1:
                trails.add(*(small.copy().set_opacity(0) for _ in range(2)))
            last = -1

            def sample(frame):
                tick = float(np.interp(frame, frames, steps))
                segment = min(count, int(tick))
                p = min(1, tick - segment)
                return tick, positions[segment] * (1 - p) + positions[segment + 1] * p

            def small_center(y):
                return point(wall + scale * y + small_width / 2, floor + .32)

            def update(_group, alpha):
                nonlocal last
                frame = start + (end - start) * alpha
                tick, (x, y) = sample(frame)
                shown = min(count, int(tick + 1e-9))
                small.move_to(small_center(y))
                heavy.move_to(point(wall + scale * x + small_width + heavy_width / 2, floor + heavy_height / 2))
                small_text.move_to(small)
                heavy_text.move_to(heavy)
                if mass != 1:
                    speed_note.set_opacity(np.clip((frame - frames[3]) / 6, 0, 1))
                    in_burst = frames[3] < frame < frames[count]
                    for trail, delay in zip(trails, (1.35, .68)):
                        _, (_, previous_y) = sample(frame - delay)
                        opacity = .25 * min(1, abs(y - previous_y) / .12) if in_burst else 0
                        trail.move_to(small_center(previous_y)).set_opacity(opacity)
                if shown != last:
                    number = label(f'{shown:,}', 157, color=GOLD, bold=True)
                    number.move_to(point(0, .99), aligned_edge=point(0, -1))
                    if shown >= 1000:
                        number.shift(point(0, -.18))
                    counter.become(VGroup(number))
                    last = shown
                flash.set_opacity(0)
                wall_flash.set_opacity(0)
                if shown:
                    opacity = max(0, 1 - (frame - frames[shown]) / 4)
                    if surfaces[shown - 1] == 'wall':
                        wall_flash.set_opacity(.76 * opacity)
                    else:
                        spot = wall + scale * positions[shown][0] + small_width
                        flash.move_to(point(spot, floor + .40)).set_opacity(opacity)

            rail_objects = VGroup(trails, figure, speed_note, counter, wall_flash, flash)
            update(rail_objects, 0)
            self.add(base, rail_objects)
            self.play_frames(end - start, UpdateFromAlphaFunc(rail_objects, update), rate=linear)
            self.remove(base, rail_objects)

    def geometry(self):
        positions, _, velocity = events(DISPLAY_MASS, 1.82)
        positions = np.vstack((positions, positions[-1] + np.array(velocity) * .38))
        return positions

    def graph(self, horizontal_scale, position):
        origin = point(-3.34, -2.46)
        x_max, y_max = 6.67, 3.36
        slope = 1 / horizontal_scale
        tip_length = min(x_max - .45, (y_max - .12) / slope)
        edge = origin + point(tip_length, tip_length * slope)
        axis_x = origin + point(x_max, 0)
        axis_y = origin + point(0, y_max)
        x_name, y_name = ('x', 'y') if horizontal_scale == 1 else ('X', 'Y')
        start = origin + point(horizontal_scale * position[0], position[1])
        shade = Polygon(origin, edge, point(edge[0], origin[1]), stroke_width=0,
                        fill_color=BLUE, fill_opacity=.13)
        guide_x = stroke(point(start[0], origin[1]), start, BLUE, 3).set_opacity(.48)
        guide_y = stroke(point(origin[0], start[1]), start, MINT, 3).set_opacity(.48)
        axes = VGroup(stroke(origin, axis_x, BLUE, 4), stroke(origin, axis_y, MINT, 4))
        axes.add(stroke(axis_x, axis_x + point(-.16, .12), BLUE, 3),
                 stroke(axis_x, axis_x + point(-.16, -.12), BLUE, 3),
                 stroke(axis_y, axis_y + point(-.12, -.16), MINT, 3),
                 stroke(axis_y, axis_y + point(.12, -.16), MINT, 3))
        names = VGroup(label(x_name, 38, axis_x[0] + .29, axis_x[1], BLUE, bold=True),
                       label(y_name, 38, axis_y[0], axis_y[1] + .29, MINT, bold=True))
        return VGroup(shade, guide_x, guide_y, axes, stroke(origin, edge, BLUE, 4), names,
                      Dot(start, radius=.103, color=GOLD))

    def show_positions(self):
        origin = point(-3.34, -2.46)
        self.graph_origin = origin
        initial = self.geometry()[0].copy()
        initial[0] += .98
        graph = self.graph(1, initial)
        wall, floor = -3.34, 2.02
        mini_rail = VGroup(stroke(point(wall, floor), point(3.25, floor), MUTED, 3),
                           stroke(point(wall, floor), point(wall, floor + .95), MUTED, 4))
        mini_rail.add(label('M : m = 9 : 1', 34, 1.93, 3.05, MUTED, bold=True))
        small = Rectangle(width=.57, height=.55, color=MINT, fill_color='#244941', fill_opacity=1, stroke_width=3)
        heavy = Rectangle(width=.87, height=.80, color=BLUE, fill_color='#28385F', fill_opacity=1, stroke_width=3)
        small.move_to(point(wall + initial[1] + .285, floor + .275))
        heavy.move_to(point(wall + initial[0] + .57 + .435, floor + .40))
        heavy_name = label('M', 31, *heavy.get_center()[:2], BLUE, bold=True)
        mini_rail.add(small, heavy, label('m', 28, *small.get_center()[:2], MINT, bold=True), heavy_name)
        dotted = VGroup(stroke(point(wall, 1.65), point(wall + initial[1], 1.65), MINT, 3),
                        stroke(point(wall + .57, 1.29), point(wall + .57 + initial[0], 1.29), BLUE, 3),
                        label('y', 28, wall + initial[1] + .20, 1.65, MINT, bold=True),
                        label('x', 28, wall + .57 + initial[0] + .20, 1.29, BLUE, bold=True))
        zero = label('0', 28, origin[0] - .24, origin[1] - .26, MUTED)
        self.add(mini_rail)
        self.play_frames(26, FadeIn(graph, shift=point(0, .14)), FadeIn(dotted))
        self.play_frames(41, heavy.animate.shift(point(-.98, 0)), heavy_name.animate.shift(point(-.98, 0)),
                         dotted[1].animate.put_start_and_end_on(point(wall + .57, 1.29), point(wall + 2.39, 1.29)),
                         dotted[3].animate.shift(point(-.98, 0)),
                         Transform(graph, self.graph(1, self.geometry()[0])), rate=linear)
        self.wait_until(self.at('zero'))
        self.play_frames(14, FadeIn(zero))
        self.wait_until(self.at('stretch'))

        x_formula = label('X = √M · x', 47, -1.68, -3.32, BLUE, bold=True)
        y_formula = label('Y = √m · y', 47, 1.65, -3.32, MINT, bold=True)
        self.play_frames(30, Transform(graph, self.graph(3, self.geometry()[0])),
                         FadeIn(x_formula), FadeIn(y_formula))
        self.wait_until(self.at('wedge'))
        self.position_objects = VGroup(graph, mini_rail, dotted, zero, x_formula, y_formula)

    def show_reflection(self):
        origin = self.graph_origin
        positions = [origin + point(3 * x, y) for x, y in self.geometry()]
        floor = stroke(origin, origin + point(6.66, 0), MINT, 4)
        side = stroke(origin, origin + point(6.22, 6.22 / 3), BLUE, 4)
        fill = Polygon(origin, side.get_end(), floor.get_end(), fill_color=BLUE, fill_opacity=.12, stroke_width=0)
        names = VGroup(label('Block contact', 34, 1.88, -.29, BLUE, bold=True),
                       label('Wall contact', 34, 1.98, -2.90, MINT, bold=True))
        names[0].shift(point(0, .22))
        axes = VGroup(label('Y', 31, -3.34, .26, MINT, bold=True),
                      label('X', 31, 3.58, -2.46, BLUE, bold=True),
                      stroke(origin, point(-3.34, -.05), GRID, 3))
        dot = Dot(positions[0], radius=.103, color=GOLD).set_z_index(4)
        angle = Arc(radius=1.1, angle=THETA, arc_center=origin, color=GOLD, stroke_width=4)
        wedge = VGroup(fill, floor, side, axes, angle, label('θ', 34, -1.96, -2.26, GOLD, bold=True), names)
        self.play_frames(18, FadeOut(self.position_objects), FadeIn(wedge), FadeIn(dot))
        self.wait_until(self.at('mirror') - 33)
        trace = VGroup(*(stroke(a, b, GOLD, 5) for a, b in zip(positions, positions[1:])))
        self.play_frames(33, Create(trace[0]), dot.animate.move_to(positions[1]), rate=linear)
        for i, length in enumerate((8, 7, 5, 4, 4, 4, 5, 7, 8), start=1):
            self.play_frames(length, Create(trace[i]), dot.animate.move_to(positions[i + 1]), rate=linear)

        center = point(.77, 1.41)
        unit_tangent = direction(THETA)
        unit_normal = direction(THETA + math.pi / 2)
        along = center - 1.54 * unit_tangent
        incoming = along + .512 * unit_normal
        outgoing = along - .512 * unit_normal
        box = Rectangle(width=7.46, height=2.70, color=GRID, fill_color='#101928', fill_opacity=1,
                        stroke_width=2).move_to(point(0, 1.94))
        title = label('Same speed', 35, 0, 2.95, PAPER, bold=True)
        mirror = stroke(center - 2.45 * unit_tangent, center + 2.26 * unit_tangent, BLUE, 3)
        arrows = VGroup(vector(center, incoming, GOLD), vector(center, outgoing, GOLD))
        reflection = VGroup(box, title, mirror, arrows)
        self.wait_until(self.at('energy'))
        self.play_frames(17, FadeIn(reflection))
        self.wait_until(self.at('parallel'))
        tangent = VGroup(vector(center, along, MINT), label('Along the mirror', 30, 2.04, 1.06, MINT, bold=True))
        self.play_frames(19, FadeIn(tangent))
        self.wait_until(self.at('normal'))
        normal = VGroup(vector(along, incoming, GOLD), vector(along, outgoing, GOLD),
                        label('Across', 30, -2.37, 1.40, GOLD, bold=True))
        self.play_frames(17, FadeIn(normal))
        self.wait_until(self.at('unfold'))
        self.remove(wedge, dot, reflection, tangent, normal, *trace)

    def show_unfolding(self):
        origin = point(0, -2.29)
        radius = 3.71
        positions = [point(3 * x, y) * .66 for x, y in self.geometry()]
        theta = THETA
        side_zero = stroke(origin, origin + radius * direction(0), MINT, 4)
        side_first = stroke(origin, origin + radius * direction(theta), BLUE, 4)
        fan_parts = VGroup(side_zero, side_first)
        trace = VGroup(*(stroke(origin + a, origin + b, GOLD, 5) for a, b in zip(positions, positions[1:])))
        caption = label('Reflect across each side', 35, 0, 2.60, MUTED, bold=True)
        folded_scene = VGroup(fan_parts, trace)
        folded_scene.scale(1.34, about_point=origin).shift(point(-2.25, 1.11))
        self.add(fan_parts, trace, caption)
        self.wait_until(self.at('unfold') + 13)
        self.play_frames(20, folded_scene.animate.shift(point(2.25, -1.11)).scale(1 / 1.34, about_point=origin))
        for hit in range(1, len(positions) - 1):
            reflect_path_tail(positions, hit, theta)
            transformed = VGroup(*(stroke(origin + a, origin + b, GOLD, 5)
                                   for a, b in zip(positions, positions[1:])))
            animations = [Transform(trace, transformed)]
            if (hit + 1) * theta < math.pi:
                next_ray = stroke(origin, origin + radius * direction((hit + 1) * theta),
                                  MINT if hit % 2 else BLUE, 3.6).set_opacity(.70)
                fan_parts.add(next_ray)
                animations.append(FadeIn(next_ray))
            self.play_frames(8, *animations, rate=linear)

        self.wait_until(self.at('straight'))
        y = positions[0][1]
        line_a, line_b = origin + point(4.02, y), origin + point(-4.01, y)
        extended = stroke(line_a, line_b, GOLD, 4.2)
        dot = Dot(line_a, radius=.112, color=PAPER).set_z_index(3)
        straight = label('The same path, unfolded', 35, 0, 2.60, PAPER, bold=True)
        self.play_frames(18, FadeOut(caption), FadeIn(straight), FadeOut(trace), FadeIn(extended), FadeIn(dot))
        self.wait_until(self.at('rays'))

        crossings = VGroup(*(Dot(origin + p, radius=.071, color=GOLD).set_opacity(0) for p in positions[1:-1]))
        marks = VGroup(*(stroke(origin + (radius - .09) * direction(hit * theta),
                                origin + (radius + .10) * direction(hit * theta), GOLD, 4).set_opacity(0)
                          for hit in range(1, len(positions) - 1)))
        self.add(crossings, marks)

        def count_crossings(drawing, alpha):
            p = (1 - alpha) * line_a + alpha * line_b
            dot.move_to(p)
            for crossing, mark in zip(crossings, marks):
                strength = min(1, max(0, (crossing.get_center()[0] - p[0]) * 20))
                crossing.set_opacity(strength)
                mark.set_opacity(strength)

        self.play_frames(self.at('half-turn') - self.at('rays') - 15,
                         UpdateFromAlphaFunc(dot, count_crossings), rate=linear)
        crossings.set_opacity(1)
        marks.set_opacity(1)
        self.wait_until(self.at('half-turn'))
        terminal = VGroup(stroke(origin, origin + point(-radius, 0), MUTED, 3).set_opacity(.65),
                          label('π', 34, -radius, origin[1] - .34, MUTED, bold=True),
                          label('0', 30, radius, origin[1] - .34, MUTED))
        arc = Arc(radius=radius, angle=math.pi, arc_center=origin, color=GOLD, stroke_width=5)
        half_turn = label('π radians', 71, 0, 2.67, GOLD, bold=True)
        self.play_frames(28, FadeOut(straight), FadeIn(half_turn), Create(arc), FadeIn(terminal))
        self.wait_until(self.at('angle'))
        self.remove(folded_scene, *fan_parts, extended, dot, crossings, marks, terminal, arc, half_turn)

    def angle_diagram(self, theta, ratio, value, *, enlarged=False):
        origin = point(-3.33, -.66)
        run = 6.27
        corner = origin + point(run, 0)
        end = corner + point(0, run * math.tan(theta))
        baseline = stroke(origin, corner, MINT, 4)
        side = stroke(origin, end, BLUE, 4)
        rise = stroke(corner, end, MUTED, 3).set_opacity(.55)
        fill = Polygon(origin, corner, end, stroke_width=0, fill_color=BLUE, fill_opacity=.14)
        arc_radius = 2.03 if enlarged else 1.35
        arc = Arc(radius=arc_radius, angle=theta, arc_center=origin, color=GOLD, stroke_width=5)
        theta_label = label('θ', 40, origin[0] + arc_radius + .25, origin[1] + .44, GOLD, bold=True)
        mass_ratio = label(ratio, 35, 0, 2.83, MUTED, bold=True)
        formula = label(value, 52, 0, -2.26, GOLD, bold=True)
        diagram = VGroup(fill, baseline, side, rise, arc, theta_label, mass_ratio, formula)
        if enlarged:
            diagram.add(label('Angle enlarged', 32, 0, 1.70, MUTED))
        else:
            diagram.add(label('√M', 43, .01, -1.16, BLUE, bold=True),
                        label('√m', 43, 3.45, .32, MINT, bold=True))
        return diagram

    def show_angle(self):
        original = self.angle_diagram(THETA, 'M : m = 9 : 1', 'θ = arctan √(m/M)')
        self.play_frames(24, FadeIn(original))
        self.wait_until(self.at('milli'))
        narrow = self.angle_diagram(.094, 'M : m = 1,000,000 : 1', 'θ ≈ 0.001 rad', enlarged=True)
        self.play_frames(22, FadeOut(original), FadeIn(narrow))
        self.wait_until(self.at('strict'))
        inequality = label('3,141θ < π < 3,142θ', 62, 0, -3.31, PAPER, bold=True)
        self.play_frames(16, FadeIn(inequality, shift=point(0, .14)))
        self.wait_until(self.at('result'))
