import json
import os
from pathlib import Path

from manim import (
    Circle, Create, FadeIn, FadeOut, LaggedStart, Rotate, RoundedRectangle,
    Scene, Transform, VGroup, config, smooth,
)
import numpy as np

STAGE = '#0B111B'
CELL_EDGE = '#172434'
NEUTRAL = '#39495F'
GOLD = '#F4C46C'
BLUE = '#6BB8EF'
ICE = '#E8F4FB'
MINT = '#B1ECD8'
STEP = 0.86
BOARD_SIZE = STEP * 8
MINI_SCALE = 3.5 / BOARD_SIZE

TOP_LEFT = (0, 0)
TOP_RIGHT = (0, 7)
BOTTOM_RIGHT = (7, 7)
OPPOSITE_CUT = {TOP_LEFT, BOTTOM_RIGHT}
SAME_ROW_CUT = {TOP_LEFT, TOP_RIGHT}
UNMATCHED = ((0, 1), (7, 6))
RULE_PIVOT = (3, 3)
ACROSS = (RULE_PIVOT, (3, 4))
DOWN = (RULE_PIVOT, (4, 3))
ALL_CELLS = tuple((row, col) for row in range(8) for col in range(8))

config.background_color = STAGE
config.frame_width = 9
config.frame_height = 8.2


def point(cell):
    row, col = cell
    return np.array([(col - 3.5) * STEP, (3.5 - row) * STEP, 0])


def cell_color(cell):
    return GOLD if sum(cell) % 2 == 0 else BLUE


def cell_shape(cell, color=NEUTRAL):
    return RoundedRectangle(
        width=STEP - 0.042, height=STEP - 0.042, corner_radius=0.048,
        stroke_color=CELL_EDGE, stroke_width=1, fill_color=color, fill_opacity=1,
    ).move_to(point(cell))


def hole_shape(cell, color):
    return RoundedRectangle(
        width=STEP - 0.115, height=STEP - 0.115, corner_radius=0.07,
        stroke_color=color, stroke_width=3, stroke_opacity=0.86,
        fill_opacity=0,
    ).move_to(point(cell))


def board_frame():
    return RoundedRectangle(
        width=BOARD_SIZE + 0.21, height=BOARD_SIZE + 0.21, corner_radius=0.14,
        fill_color='#101A28', fill_opacity=1, stroke_color='#29384C', stroke_width=1.5,
    )


def domino_shape(first, second, outline=MINT, weight=3, shade=0.12):
    horizontal = first[0] == second[0]
    return RoundedRectangle(
        width=STEP * (2 if horizontal else 1) - 0.122,
        height=STEP * (1 if horizontal else 2) - 0.122,
        corner_radius=0.114, fill_color=STAGE, fill_opacity=shade,
        stroke_color=outline, stroke_width=weight,
    ).move_to((point(first) + point(second)) / 2)


def row_tiles(cuts):
    rows = []
    for row in range(8):
        remaining = [(row, col) for col in range(8) if (row, col) not in cuts]
        if cuts == OPPOSITE_CUT:
            remaining = [cell for cell in remaining if cell not in UNMATCHED]
        rows.append(VGroup(*(domino_shape(a, b) for a, b in zip(remaining[::2], remaining[1::2]))))
    return rows


def unmatched_mark(cell):
    return Circle(
        radius=0.275, stroke_color=ICE, stroke_width=3.5, fill_color='#1A4C76',
        fill_opacity=0.56,
    ).move_to(point(cell))


class ChessboardProof(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.end = timeline['maxFrames']
        self.cursor = 0
        self.base = board_frame()
        self.cells = {cell: cell_shape(cell) for cell in ALL_CELLS}
        self.add(self.base, *self.cells.values())
        self.pose_puzzle()
        self.show_rule()
        self.count_pairs()
        self.compare_cuts()
        self.wait_until(self.end)

    def wait_until(self, frame):
        if frame > self.cursor:
            self.wait((frame - self.cursor) / self.fps)
            self.cursor = frame

    def beat(self, cue, *animations, frames=20, delay=0):
        start = self.cues[cue] + delay
        self.wait_until(start)
        self.play(*animations, run_time=frames / self.fps, rate_func=smooth)
        self.cursor += frames

    def pose_puzzle(self):
        self.left_hole = hole_shape(TOP_LEFT, '#6B809D')
        self.right_hole = hole_shape(BOTTOM_RIGHT, '#6B809D')
        self.beat(
            'remove',
            FadeOut(self.cells[TOP_LEFT], shift=np.array([-0.45, 0.45, 0])),
            FadeOut(self.cells[BOTTOM_RIGHT], shift=np.array([0.45, -0.45, 0])),
            FadeIn(self.left_hole), FadeIn(self.right_hole),
            frames=29,
        )

        first_row = VGroup(*(
            domino_shape((0, col), (0, col + 1), ICE, 3.4, 0.20)
            for col in (1, 3, 5)
        ))
        self.beat(
            'try-tiles',
            LaggedStart(*(FadeIn(tile, shift=np.array([0, 0.31, 0])) for tile in first_row),
                        lag_ratio=0.46),
            frames=47,
        )
        turn_tile = domino_shape(TOP_RIGHT, (0, 8), ICE, 3.4, 0.20)
        self.beat('turn-try', FadeIn(turn_tile), frames=11)
        self.beat(
            'turn-try', Rotate(turn_tile, -np.pi / 2, about_point=point(TOP_RIGHT)),
            frames=24, delay=11,
        )
        colored = [
            self.cells[cell].animate.set_fill(cell_color(cell), opacity=1)
            for cell in ALL_CELLS if cell not in OPPOSITE_CUT
        ]
        self.beat(
            'reveal', FadeOut(first_row), FadeOut(turn_tile),
            LaggedStart(*colored, lag_ratio=0.026), frames=38,
        )
        self.beat(
            'corners',
            Transform(self.left_hole, hole_shape(TOP_LEFT, GOLD)),
            Transform(self.right_hole, hole_shape(BOTTOM_RIGHT, GOLD)),
            frames=17,
        )
        self.cells[TOP_LEFT].set_fill(GOLD, opacity=1)
        self.cells[BOTTOM_RIGHT].set_fill(GOLD, opacity=1)

    def show_rule(self):
        rule_tile = domino_shape(*ACROSS, outline=ICE, weight=4.5, shade=0.08)
        dimmed = [
            self.cells[cell].animate.set_fill(opacity=0.39)
            for cell in ALL_CELLS if cell not in OPPOSITE_CUT and cell not in ACROSS
        ]
        self.beat(
            'across', *dimmed, FadeIn(rule_tile, shift=np.array([0, 0.13, 0])),
            self.left_hole.animate.set_stroke(opacity=0.34),
            self.right_hole.animate.set_stroke(opacity=0.34), frames=23,
        )
        gold_ring = Circle(radius=0.21, color=ICE, stroke_width=3).move_to(point(ACROSS[0]))
        blue_ring = Circle(radius=0.21, color=ICE, stroke_width=3).move_to(point(ACROSS[1]))
        self.beat('gold-square', Create(gold_ring), frames=12)
        self.beat('blue-square', Create(blue_ring), frames=12)
        self.beat(
            'down', Rotate(rule_tile, -np.pi / 2, about_point=point(RULE_PIVOT)),
            FadeOut(gold_ring), FadeOut(blue_ring),
            self.cells[ACROSS[1]].animate.set_fill(opacity=0.39),
            self.cells[DOWN[1]].animate.set_fill(opacity=1),
            frames=25,
        )
        self.beat(
            'full-count', FadeOut(rule_tile), FadeOut(self.left_hole), FadeOut(self.right_hole),
            FadeIn(self.cells[TOP_LEFT]), FadeIn(self.cells[BOTTOM_RIGHT]),
            *(self.cells[cell].animate.set_fill(opacity=1)
              for cell in ALL_CELLS if cell not in OPPOSITE_CUT),
            frames=20,
        )

    def count_pairs(self):
        self.left_hole.set_stroke(opacity=0.86)
        self.right_hole.set_stroke(opacity=0.86)
        self.beat(
            'subtract', FadeOut(self.cells[TOP_LEFT]), FadeOut(self.cells[BOTTOM_RIGHT]),
            FadeIn(self.left_hole), FadeIn(self.right_hole), frames=22,
        )
        self.opposite_tiles = row_tiles(OPPOSITE_CUT)
        self.beat(
            'pair', LaggedStart(*(FadeIn(row) for row in self.opposite_tiles), lag_ratio=0.62),
            frames=54,
        )
        self.leftovers = VGroup(*(unmatched_mark(cell) for cell in UNMATCHED))
        self.beat(
            'leftover', LaggedStart(*(Create(mark) for mark in self.leftovers), lag_ratio=0.21),
            frames=18,
        )

    def compare_cuts(self):
        self.beat(
            'switch', *(FadeOut(row) for row in self.opposite_tiles), FadeOut(self.leftovers),
            FadeIn(self.cells[BOTTOM_RIGHT]), FadeOut(self.cells[TOP_RIGHT]),
            Transform(self.right_hole, hole_shape(TOP_RIGHT, BLUE)), frames=39,
        )
        working_tiles = row_tiles(SAME_ROW_CUT)
        self.beat(
            'tile', LaggedStart(*(FadeIn(row) for row in working_tiles), lag_ratio=0.55),
            frames=82,
        )

        current_board = VGroup(
            self.base, *(self.cells[cell] for cell in ALL_CELLS if cell not in SAME_ROW_CUT),
            self.left_hole, self.right_hole, *working_tiles,
        )
        opposite_board = VGroup(
            board_frame(),
            *(cell_shape(cell, cell_color(cell)) for cell in ALL_CELLS if cell not in OPPOSITE_CUT),
            hole_shape(TOP_LEFT, GOLD), hole_shape(BOTTOM_RIGHT, GOLD),
            *row_tiles(OPPOSITE_CUT), *(unmatched_mark(cell) for cell in UNMATCHED),
        )
        opposite_board.scale(MINI_SCALE).move_to([-2.27, 0, 0])
        self.beat(
            'close',
            current_board.animate.scale(MINI_SCALE).move_to([2.27, 0, 0]),
            FadeIn(opposite_board, shift=np.array([-0.31, 0, 0])), frames=23,
        )
