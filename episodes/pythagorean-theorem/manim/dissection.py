import json
import os
from math import atan2, cos, pi, sin
from pathlib import Path

import numpy as np
from manim import (
    Arc, Create, FadeIn, FadeOut, LaggedStart, Line, Polygon, Scene, Text,
    VGroup, VMobject, config, register_font, smooth,
)

INK = '#10131C'
WHITE = '#F2F4FA'
FRAME = '#78869D'
TILE_EDGE = '#9286AE'
TILE_LIT = '#D9C5FF'
TILE_FILLS = ('#43385A', '#38354E', '#4A3F65', '#3E3855')
A_COLOR = '#79B9FF'
B_COLOR = '#F5BC69'
C_COLOR = '#83F5C8'

config.background_color = INK
config.frame_width = 9
config.frame_height = 9.4

# The illustrated triangle has a 3:4 ratio. The construction uses only a and b.
A, B = 2.64, 3.52
SIDE = A + B
CENTER = np.array([0, .25, 0])
FONT_DIR = Path(__file__).resolve().parents[3] / 'assets' / 'fonts' / 'inter-display'


def point(x, y):
    return CENTER + np.array([x - SIDE / 2, y - SIDE / 2, 0])


def rect(x, y, width, height):
    return (
        point(x, y), point(x + width, y), point(x + width, y + height), point(x, y + height),
    )


BORDER = rect(0, 0, SIDE, SIDE)
OPENING = (point(A, 0), point(SIDE, A), point(B, SIDE), point(0, B))
LOWER_LEFT, LOWER_RIGHT, UPPER_RIGHT, UPPER_LEFT = BORDER
TILES = (
    (LOWER_LEFT, OPENING[0], OPENING[3]),
    (LOWER_RIGHT, OPENING[1], OPENING[0]),
    (UPPER_RIGHT, OPENING[2], OPENING[1]),
    (UPPER_LEFT, OPENING[3], OPENING[2]),
)
A_OPENING = rect(0, B, A, A)
B_OPENING = rect(A, A, B, B)
FIRST_SLIDE = np.array([-B, -A, 0])
SECOND_SLIDE = np.array([A, -B, 0])


def label(text, position, size, color=WHITE):
    return Text(text, font='Inter Display', weight='BOLD', font_size=size, color=color).move_to(position)


def outline():
    return Polygon(*BORDER, stroke_color=FRAME, stroke_width=4.2).set_z_index(3)


def tile(index):
    return Polygon(*TILES[index], fill_color=TILE_FILLS[index], fill_opacity=1,
                   stroke_color=TILE_EDGE, stroke_width=3.2).set_z_index(2)


def hole(points, color, opacity=.17):
    return Polygon(*points, fill_color=color, fill_opacity=opacity,
                   stroke_color=color, stroke_width=5).set_z_index(4)


def edge(start, end, color):
    return Line(start, end, color=color, stroke_width=6).set_z_index(5)


def corner_marker(vertex, adjacent1, adjacent2, color, size=.29):
    directions = [end - vertex for end in (adjacent1, adjacent2)]
    leg1, leg2 = (size * direction / np.linalg.norm(direction) for direction in directions)
    return VMobject(stroke_color=color, stroke_width=4).set_points_as_corners(
        [vertex + leg1, vertex + leg1 + leg2, vertex + leg2],
    ).set_z_index(5)


def angle_mark(vertex, start, sweep, text, color):
    arc = Arc(radius=.53, start_angle=start, angle=sweep, arc_center=vertex,
              color=color, stroke_width=5).set_z_index(5)
    halfway = start + sweep / 2
    position = vertex + .93 * np.array([cos(halfway), sin(halfway), 0])
    return VGroup(arc, label(text, position, 36, color)).set_z_index(6)


class PythagoreanDissection(Scene):
    def construct(self):
        timeline_path = Path(os.environ['PRODUCIO_TIMELINE'])
        timeline = json.loads(timeline_path.read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.end = timeline['maxFrames'] + 3
        self.frame = 0

        self.border = outline()
        self.tiles = [tile(index) for index in range(4)]
        self.middle = hole(OPENING, C_COLOR, .08).set_stroke(opacity=.55)
        self.add(self.border, *self.tiles)

        with register_font(FONT_DIR / 'InterDisplay-Bold.otf'):
            self.show_puzzle()
            self.show_first_square()
            self.slide_tiles()
            self.show_two_squares()
            self.compare_areas()
        self.wait_to(self.end)

    def wait_to(self, frame):
        if frame > self.frame:
            self.wait((frame - self.frame) / self.fps)
            self.frame = frame

    def play_frames(self, frames, *animations):
        self.play(*animations, run_time=frames / self.fps, rate_func=smooth)
        self.frame += frames

    def at(self, cue, *animations, frames=17, delay=0):
        start = self.cues[cue] + delay
        self.wait_to(start)
        end = min((frame for frame in self.cues.values() if frame > start), default=self.end)
        self.play_frames(max(1, min(frames, end - self.frame)), *animations)

    def show_puzzle(self):
        question = label('?', CENTER, 108, C_COLOR).set_z_index(6)
        self.at('one-hole', FadeIn(self.middle), FadeIn(question))
        moving = self.tiles[2:]
        first, second = moving
        self.at('preview', first.animate.set_stroke(color=TILE_LIT, width=5))
        self.at('preview', first.animate.set_stroke(color=TILE_EDGE, width=3.2),
                second.animate.set_stroke(color=TILE_LIT, width=5), delay=72)
        self.at('predict', second.animate.set_stroke(color=TILE_EDGE, width=3.2))
        self.at('same-area', FadeOut(question), self.border.animate.set_stroke(color=WHITE, width=5))
        self.at('same-area', self.border.animate.set_stroke(color=FRAME, width=4.2),
                *(piece.animate.set_stroke(color=TILE_LIT, width=4.4) for piece in self.tiles), delay=120)
        self.at('first-arrangement', FadeOut(self.middle),
                *(piece.animate.set_stroke(color=TILE_EDGE, width=3.2) for piece in self.tiles))

    def show_first_square(self):
        bottom, right, top, left = OPENING
        leg_edges = VGroup(edge(LOWER_LEFT, bottom, A_COLOR), edge(LOWER_LEFT, left, B_COLOR))
        leg_labels = VGroup(
            label('a', point(A / 2, -.31), 42, A_COLOR),
            label('b', point(-.32, B / 2), 42, B_COLOR),
        ).set_z_index(6)
        leg_marker = corner_marker(LOWER_LEFT, bottom, left, WHITE)
        self.at('legs', FadeIn(leg_labels), FadeIn(leg_marker), *(Create(side) for side in leg_edges))

        hypotenuse = edge(left, bottom, C_COLOR)
        c_label = label('c', (left + bottom) / 2 + np.array([.37, .22, 0]), 45, C_COLOR).set_z_index(6)
        self.at('hypotenuse', Create(hypotenuse), FadeIn(c_label))

        others = VGroup(edge(bottom, right, C_COLOR), edge(right, top, C_COLOR), edge(top, left, C_COLOR))
        self.at('four-sides', LaggedStart(*(Create(side) for side in others), lag_ratio=.32), frames=47)

        # The two marks on the bottom edge are the complementary acute angles.
        alpha = atan2(A, B)
        right_acute = angle_mark(bottom, 0, alpha, 'α', A_COLOR)
        left_acute = angle_mark(bottom, alpha + pi / 2, pi / 2 - alpha, 'β', B_COLOR)
        opposite_alpha = angle_mark(left, -pi / 2, alpha, 'α', A_COLOR)
        rule_position = point(SIDE / 2, -.82)
        complement = label('α + β = 90°', rule_position, 45).set_z_index(6)
        self.at('acute-angles', FadeOut(leg_edges), FadeOut(leg_labels), FadeOut(c_label),
                FadeIn(right_acute), FadeIn(left_acute))
        self.at('acute-angles', FadeIn(opposite_alpha), delay=63)
        self.at('acute-angles', FadeIn(complement), delay=118)

        bottom_mark = corner_marker(bottom, left, right, C_COLOR, .34)
        remaining = label('180° − 90° = 90°', rule_position, 45).set_z_index(6)
        self.at('right-angle', Create(bottom_mark), FadeOut(complement), FadeIn(remaining),
                FadeOut(opposite_alpha), FadeOut(leg_marker))

        corners = VGroup(*(
            corner_marker(OPENING[index], OPENING[index - 1], OPENING[(index + 1) % 4], C_COLOR, .27)
            for index in (1, 2, 3)
        ))
        self.c_area = label('c²', CENTER, 112, C_COLOR).set_z_index(6)
        self.middle.set_stroke(opacity=1).set_fill(opacity=.19)
        self.at('c-area', FadeOut(remaining), FadeOut(right_acute), FadeOut(left_acute),
                FadeIn(self.middle), FadeIn(self.c_area), FadeIn(corners))
        self.first_details = [self.middle, self.c_area, hypotenuse, *others, bottom_mark, corners]

    def slide_tiles(self):
        self.wait_to(self.cues['slide'])
        self.play_frames(11, *(FadeOut(detail) for detail in self.first_details))
        # Draw the moving tile above the others and give it a shadow, as if lifted.
        for index, displacement in ((2, FIRST_SLIDE), (3, SECOND_SLIDE)):
            piece = self.tiles[index]
            shadow = piece.copy().set_fill(INK, opacity=.65).set_stroke(width=0).shift([.06, -.08, 0])
            shadow.set_z_index(5)
            piece.set_z_index(6)
            self.play_frames(5, FadeIn(shadow), piece.animate.set_stroke(color=TILE_LIT, width=5))
            self.play_frames(31, piece.animate.shift(displacement), shadow.animate.shift(displacement))
            self.play_frames(7, FadeOut(shadow), piece.animate.set_stroke(color=TILE_EDGE, width=3.2))
            piece.set_z_index(2)

    def show_two_squares(self):
        self.small = hole(A_OPENING, A_COLOR)
        self.large = hole(B_OPENING, B_COLOR)
        a_label = label('a', point(A / 2, SIDE + .31), 42, A_COLOR)
        b_label = label('b', point(A + B / 2, SIDE + .31), 42, B_COLOR)
        self.dimensions = VGroup(a_label, b_label).set_z_index(6)
        self.at('two-holes', FadeIn(self.small), FadeIn(self.large), FadeIn(self.dimensions))
        self.square_labels = VGroup(
            label('a²', point(A / 2, SIDE - A / 2), 80, A_COLOR),
            label('b²', point(A + B / 2, A + B / 2), 96, B_COLOR),
        ).set_z_index(6)
        self.at('ab-areas', FadeIn(self.square_labels))

    def compare_areas(self):
        right_board = VGroup(self.border, *self.tiles, self.small, self.large, self.square_labels)
        self.remove(*right_board)
        self.add(right_board)

        reference_frame = outline()
        reference_tiles = [tile(index) for index in range(4)]
        reference_hole = hole(OPENING, C_COLOR)
        reference_label = self.c_area.copy()
        left_board = VGroup(reference_frame, *reference_tiles, reference_hole, reference_label)
        comparison_width = 3.46
        left_board.scale(comparison_width / SIDE).move_to([-2.08, .35, 0])
        tops = VGroup(
            label('One hole', np.array([-2.08, 2.52, 0]), 36),
            label('Two holes', np.array([2.08, 2.52, 0]), 36),
        ).set_z_index(6)

        self.at('same-frame', FadeOut(self.dimensions), FadeIn(left_board), FadeIn(tops),
                right_board.animate.scale(comparison_width / SIDE).move_to([2.08, .35, 0]), frames=23)
        self.at('same-frame', *(square.animate.set_stroke(color=WHITE, width=5)
                                for square in (reference_frame, self.border)), frames=8, delay=23)
        tile_pieces = [*reference_tiles, *self.tiles]
        self.at('same-triangles', *(square.animate.set_stroke(color=FRAME, width=4)
                                    for square in (reference_frame, self.border)),
                *(piece.animate.set_stroke(color=TILE_LIT, width=4.3) for piece in tile_pieces))
        self.at('compare', *(piece.animate.set_stroke(color=TILE_EDGE, width=3.2) for piece in tile_pieces),
                reference_hole.animate.set_fill(opacity=.27),
                self.small.animate.set_fill(opacity=.27), self.large.animate.set_fill(opacity=.27))
        self.at('outro-move', FadeOut(left_board), FadeOut(right_board), FadeOut(tops), frames=20)
