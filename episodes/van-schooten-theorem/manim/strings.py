import json
import os
from math import cos, radians, sin
from pathlib import Path

import numpy as np
from manim import (
    Arc,
    Circle,
    Create,
    Dot,
    FadeIn,
    FadeOut,
    Line,
    Polygon,
    Rotate,
    RoundedRectangle,
    Scene,
    Text,
    UpdateFromAlphaFunc,
    VGroup,
    config,
    smooth,
)


INK = '#101322'
EDGE = '#53617D'
WHITE = '#F5F6FC'
MINT = '#89F7D0'
GOLD = '#FFD279'
BLUE = '#85C8FF'
PINK = '#FFA4CD'
LAVENDER = '#C6B4FF'

config.background_color = INK
config.frame_width = 9
config.frame_height = 8.6

RADIUS = 2.72
OPENING_ANGLE = -100
PROOF_ANGLE = -78
TURN = radians(-60)
PROOF_SHIFT = np.array([0., .80, 0.])


def point(x, y):
    return np.array([x, y, 0.])


def on_circle(degrees, radius=RADIUS):
    angle = radians(degrees)
    return point(radius * cos(angle), radius * sin(angle))


def turn_about_b(position):
    x, y, _ = position - B
    return B + point(x * cos(TURN) - y * sin(TURN), x * sin(TURN) + y * cos(TURN))


A, B, C = (on_circle(angle) for angle in (90, 210, -30))
P = on_circle(PROOF_ANGLE)
P_PRIME = turn_about_b(P)


def string(start, end, color, width=7, z=3, opacity=1):
    return Line(start, end, stroke_color=color, stroke_width=width,
                stroke_opacity=opacity).set_z_index(z)


def node(position, color=WHITE, radius=.07):
    return Dot(position, radius=radius, color=color, stroke_color=INK,
               stroke_width=2.5).set_z_index(7)


def label(text, position, color=WHITE, size=34, *, backing=False):
    word = Text(text, font='Helvetica Neue', weight='BOLD', color=color, font_size=size)
    word.move_to(position)
    if not backing:
        return word.set_z_index(8)
    plate = RoundedRectangle(
        width=word.width + .22, height=word.height + .16, corner_radius=.10,
        fill_color=INK, fill_opacity=.96, stroke_width=0,
    ).move_to(word)
    return VGroup(plate, word).set_z_index(8)


def swept_arc(center, radius, start_degrees, sweep_degrees, color, width=5):
    return Arc(
        radius=radius, start_angle=radians(start_degrees), angle=radians(sweep_degrees),
        arc_center=center, stroke_color=color, stroke_width=width,
    ).set_z_index(5)


def proof_angle(center, first_ray, degrees, radius, color):
    dx, dy, _ = first_ray - center
    start = np.degrees(np.arctan2(dy, dx))
    arc = swept_arc(center, radius, start, degrees, color, 4.5)
    text = label(f'{degrees}°', center + on_circle(start + degrees / 2, radius + .36),
                 color, backing=True)
    return arc, text


def equality_tick(start, end, color):
    middle = (start + end) / 2
    dx, dy, _ = end - start
    normal = .105 * point(-dy, dx) / np.hypot(dx, dy)
    return string(middle - normal, middle + normal, color, width=4, z=6)


class VanSchooten(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.end = timeline['maxFrames'] + 3
        self.frame = 0

        self.opening()
        self.rotate_copy()
        self.match_blue()
        self.read_angles()
        self.show_sum()
        self.wait_until(self.end)

    def wait_until(self, frame):
        if frame > self.frame:
            self.wait((frame - self.frame) / self.fps, frozen_frame=True)
            self.frame = frame

    def at(self, cue, *animations, frames=22, until=None):
        self.wait_until(self.cues[cue])
        if until:
            frames = min(frames, self.cues[until] - self.frame)
        self.play(*animations, run_time=frames / self.fps, rate_func=smooth)
        self.frame += frames

    def spokes_at(self, degrees):
        moving = on_circle(degrees)
        return VGroup(
            string(A, moving, GOLD, width=8),
            string(B, moving, BLUE),
            string(C, moving, PINK),
            node(moving, MINT, .098),
        )

    def opening(self):
        self.circle = Circle(radius=RADIUS, stroke_color=EDGE, stroke_width=4)
        self.minor = swept_arc(point(0, 0), RADIUS, 210, 120, MINT, 4)
        self.minor.set_stroke(opacity=.36)
        self.triangle = Polygon(A, B, C, stroke_color=EDGE, stroke_width=4.5,
                                fill_color=EDGE, fill_opacity=.10)
        self.vertices = VGroup(*(node(vertex) for vertex in (A, B, C)))
        self.spokes = self.spokes_at(OPENING_ANGLE)
        self.labels = VGroup(
            label('A', A + point(0, .36)),
            label('B', B + point(-.30, -.10)),
            label('C', C + point(.31, -.08)),
            label('P', P + point(.28, -.29), MINT),
        )
        self.diagram = VGroup(self.circle, self.triangle, self.minor, self.vertices, self.spokes)
        self.add(self.diagram)

        def move_dot(group, alpha):
            stages = (OPENING_ANGLE, -138, -54, PROOF_ANGLE)
            leg = min(int(alpha * 3), 2)
            progress = smooth(alpha * 3 - leg)
            group.become(self.spokes_at(stages[leg] + (stages[leg + 1] - stages[leg]) * progress))

        self.at('slide', UpdateFromAlphaFunc(self.spokes, move_dot),
                self.minor.animate.set_stroke(opacity=.82), frames=134, until='question')
        self.at('question', self.spokes[0].animate.set_stroke(width=10),
                self.minor.animate.set_stroke(opacity=.46), frames=19, until='follow-think')
        self.at('reveal', self.spokes[0].animate.set_stroke(width=8),
                frames=18, until='names')
        self.at('names', FadeIn(self.labels, shift=point(0, .10)), frames=20, until='copy')
        self.remove(self.diagram, self.labels)
        self.diagram.add(self.labels)
        self.add(self.diagram)

    def rotate_copy(self):
        a, b, p = (vertex + PROOF_SHIFT for vertex in (A, B, P))
        q = P_PRIME + PROOF_SHIFT
        self.copy_fill = Polygon(a, b, p, stroke_width=0, fill_color=MINT, fill_opacity=.15)
        self.copy_edges = VGroup(
            string(b, a, MINT, width=5, z=4, opacity=.85),
            string(b, p, MINT, width=5, z=4, opacity=.76),
            string(p, a, GOLD, width=8, z=5),
        )
        self.copy_dots = VGroup(node(a, MINT), node(p, GOLD, .08))
        self.copy_group = VGroup(self.copy_fill, self.copy_edges, self.copy_dots)
        self.at('copy', self.diagram.animate.shift(PROOF_SHIFT), FadeIn(self.copy_group),
                frames=16, until='rotate')
        self.at('rotate', Rotate(self.copy_group, radians(-60), about_point=b),
                frames=46, until='land')

        self.q_label = label('P′', q + point(-.20, -.30), GOLD)
        self.at('land', FadeIn(self.q_label, shift=point(0, .10)),
                self.copy_dots[0].animate.set_color(WHITE),
                self.copy_edges[0].animate.set_stroke(opacity=.44), frames=22, until='transfer')
        self.at('transfer',
                self.copy_edges[2].animate.set_stroke(width=10),
                self.spokes[0].animate.set_stroke(width=10), frames=18, until='equilateral')

    def match_blue(self):
        b, p, q = (vertex + PROOF_SHIFT for vertex in (B, P, P_PRIME))
        self.blue_fill = Polygon(b, p, q, stroke_width=0, fill_color=BLUE, fill_opacity=.14)
        self.blue_piece = string(q, p, BLUE, width=8, z=6)
        self.blue_ticks = VGroup(equality_tick(b, p, WHITE), equality_tick(q, p, WHITE))
        self.at('equilateral', FadeOut(self.copy_fill), FadeIn(self.blue_fill),
                Create(self.blue_piece), self.copy_edges[2].animate.set_stroke(width=5, opacity=.35),
                self.copy_edges[1].animate.set_stroke(BLUE, opacity=.76),
                self.spokes[0].animate.set_stroke(width=7, opacity=.61),
                frames=24, until='blue')
        self.at('blue', FadeIn(self.blue_ticks), self.spokes[1].animate.set_stroke(width=8, opacity=1),
                frames=16, until='circle-angle')

    def read_angles(self):
        center = PROOF_SHIFT
        p, b, c = (vertex + center for vertex in (P, B, C))
        self.major = swept_arc(center, RADIUS, -30, 240, LAVENDER, 7)
        self.major_label = label('240°', center + on_circle(51, RADIUS + .52),
                                 LAVENDER, backing=True)
        self.at('circle-angle', Create(self.major), FadeIn(self.major_label),
                FadeOut(self.blue_ticks), self.minor.animate.set_stroke(opacity=.20),
                self.spokes[0].animate.set_stroke(opacity=.28), frames=34, until='half-angle')

        self.angle_large, self.large_label = proof_angle(p, c, 120, .77, LAVENDER)
        self.at('half-angle', Create(self.angle_large), FadeIn(self.large_label),
                frames=25, until='straight')

        self.angle_small, self.small_label = proof_angle(p, b, 60, .77, MINT)
        self.at('straight', Create(self.angle_small), FadeIn(self.small_label),
                FadeOut(self.major_label), self.major.animate.set_stroke(opacity=.24),
                self.copy_edges[2].animate.set_stroke(opacity=0),
                self.spokes[2].animate.set_stroke(width=8.5), frames=22, until='sum')

    def show_sum(self):
        self.at('sum', FadeOut(self.angle_large), FadeOut(self.large_label),
                FadeOut(self.angle_small), FadeOut(self.small_label), FadeOut(self.major),
                FadeOut(self.blue_fill), self.triangle.animate.set_stroke(opacity=.50)
                .set_fill(opacity=.04), self.circle.animate.set_stroke(opacity=.50),
                self.spokes[0].animate.set_stroke(width=9, opacity=1),
                self.spokes[1].animate.set_stroke(width=7, opacity=.74),
                self.blue_piece.animate.set_stroke(width=9),
                self.copy_edges[0].animate.set_stroke(opacity=.18),
                self.copy_edges[1].animate.set_stroke(opacity=.32),
                frames=24, until='follow-outro')
