import json
import os
from pathlib import Path

import numpy as np
from manim import (
    DashedVMobject, FadeIn, FadeOut, Line, PI, Rectangle, Scene, Text,
    UpdateFromAlphaFunc, VGroup, config, linear, smooth,
)


INK = '#091219'
PAPER = '#f4f7ee'
MINT = '#78e0bb'
BLUE = '#79b8fd'
GOLD = '#ffd27e'

# Draw the actual positive solution to scale, with a slight zoom after the turn.
MINT_SIDE = 3
HALF_STRIP = 5
OPEN_UNIT = .60
SQUARE_UNIT = .70

config.background_color = INK
config.frame_width = 9.2
config.frame_height = 7.8


def point(x, y):
    return np.array([x, y, 0.0])


def label(value, center, color=PAPER, height=.40):
    text = Text(value, font='Arial', weight='BOLD', color=color)
    text.height = height
    return text.move_to(center)


def tile(width, height, center, color, fill):
    return Rectangle(
        width=width, height=height, stroke_color=color, stroke_width=3.6,
        fill_color=color, fill_opacity=fill,
    ).move_to(center)


def measure(start, end, value, color, offset):
    start, end = point(*start), point(*end)
    along = (end - start) / np.linalg.norm(end - start)
    cap = point(-along[1], along[0]) * .075
    return VGroup(
        Line(start, end, color=color, stroke_width=2.8, stroke_opacity=.78),
        Line(start - cap, start + cap, color=color, stroke_width=2.8),
        Line(end - cap, end + cap, color=color, stroke_width=2.8),
        label(value, (start + end) / 2 + point(*offset), color, .34),
    )


class CompleteTheSquare(Scene):
    def construct(self):
        timeline_path = Path(os.environ['PRODUCIO_TIMELINE'])
        timeline = json.loads(timeline_path.read_text(encoding='utf-8'))
        self.cues = timeline['cues']
        self.fps = timeline['fps']
        self.end = timeline['maxFrames'] + 3
        self.clock = 0

        mint_width = MINT_SIDE * OPEN_UNIT
        blue_width = HALF_STRIP * OPEN_UNIT
        left_edge = -(mint_width + 2 * blue_width) / 2
        mint_center = point(left_edge + mint_width / 2, 0)
        bar_center = point(left_edge + mint_width + blue_width, 0)
        mint = tile(mint_width, mint_width, mint_center, MINT, .24)
        strip = tile(2 * blue_width, mint_width, bar_center, BLUE, .20)
        mint_area = label('x²', mint_center, MINT, .48)
        strip_area = label('10x', bar_center, BLUE, .48)

        guide_y = mint_width / 2 + .23
        mint_right = left_edge + mint_width
        bar_right = mint_right + 2 * blue_width
        mint_length = measure((left_edge, guide_y), (mint_right, guide_y), 'x', MINT, (0, .39))
        strip_length = measure((mint_right, guide_y), (bar_right, guide_y), '10', BLUE, (0, .39))
        self.add(mint, strip)
        self.at('unknown', FadeIn(mint_length))
        self.at('square-area', FadeIn(mint_area))
        self.at('strip-width', FadeIn(strip_length))
        self.at('strip-area', FadeIn(strip_area))

        cut = mint_right + blue_width
        first_center = point(mint_right + blue_width / 2, 0)
        moving_center = point(cut + blue_width / 2, 0)
        first = tile(blue_width, mint_width, first_center, BLUE, .20)
        moving = tile(blue_width, mint_width, moving_center, BLUE, .20)
        first_area = label('5x', first_center, BLUE, .48)
        moving_area = label('5x', moving_center, BLUE, .48)
        first_length = measure((mint_right, guide_y), (cut, guide_y), '5', BLUE, (0, .39))
        moving_length = measure((cut, guide_y), (bar_right, guide_y), '5', BLUE, (0, .39))
        replacement = VGroup(first, moving, first_area, moving_area, first_length, moving_length)

        self.at('split', FadeOut(strip), FadeOut(strip_area), FadeOut(strip_length),
                FadeIn(replacement), frames=11)
        self.turn(mint, mint_area, first, first_area, moving, moving_area,
                  VGroup(mint_length, first_length, moving_length))
        self.complete()

    def turn(self, mint, mint_area, first, first_area, moving, moving_area, guides):
        # The far half clears the right edge before sliding left beneath the fixed pieces.
        # Scale all three pieces together after the rotation to preserve their dimensions.
        before = (mint.get_center().copy(), first.get_center().copy(), moving.get_center().copy())
        after = (
            point(-HALF_STRIP / 2 * SQUARE_UNIT, HALF_STRIP / 2 * SQUARE_UNIT),
            point(MINT_SIDE / 2 * SQUARE_UNIT, HALF_STRIP / 2 * SQUARE_UNIT),
            point(-HALF_STRIP / 2 * SQUARE_UNIT, -MINT_SIDE / 2 * SQUARE_UNIT),
        )
        detached = before[2] + point(.31, -.08)
        turned = before[2] + point(.31, -2.14)
        slide_end = after[2] + point(0, -.23)
        lift = point(0, .37)
        originals = [piece.copy() for piece in (mint, first, moving)]
        pieces = ((mint, mint_area), (first, first_area), (moving, moving_area))

        def turn_frame(index, group, alpha):
            detach = smooth(float(np.clip(alpha / .10, 0, 1)))
            pivot = smooth(float(np.clip((alpha - .10) / .39, 0, 1)))
            slide = smooth(float(np.clip((alpha - .49) / .41, 0, 1)))
            settle = smooth(float(np.clip((alpha - .90) / .10, 0, 1)))
            if index == 2:
                center = before[2] + detach * (detached - before[2]) + pivot * (turned - detached)
                center += slide * (slide_end - turned) + settle * (after[2] - slide_end)
                turn = PI / 2 * pivot
            else:
                center = (1 - slide) * (before[index] + pivot * lift) + slide * after[index]
                turn = 0

            shape = originals[index].copy().scale(1 + slide * (SQUARE_UNIT / OPEN_UNIT - 1))
            group[0].become(shape.rotate(turn).move_to(center))
            group[1].move_to(center)

        turns = [
            UpdateFromAlphaFunc(
                VGroup(shape, text),
                lambda group, alpha, index=index: turn_frame(index, group, alpha),
            )
            for index, (shape, text) in enumerate(pieces)
        ]
        self.at('turn', *turns, FadeOut(guides), frames=64, rate_func=linear)

    def complete(self):
        half = (MINT_SIDE + HALF_STRIP) * SQUARE_UNIT / 2
        join = -half + MINT_SIDE * SQUARE_UNIT
        corner_side = HALF_STRIP * SQUARE_UNIT
        corner_center = point(MINT_SIDE / 2 * SQUARE_UNIT, -MINT_SIDE / 2 * SQUARE_UNIT)
        guide = half + .23
        def top(value, color=PAPER):
            return measure((-half, guide), (half, guide), value, color, (0, .38))

        def left(value, color=PAPER):
            return measure((-guide, -half), (-guide, half), value, color, (-.57, 0))

        outer_width = top('x + 5')
        outer_height = left('x + 5')
        self.at('outer-edges', FadeIn(VGroup(outer_width, outer_height)))

        hole = DashedVMobject(
            tile(corner_side, corner_side, corner_center, GOLD, 0),
            num_dashes=28, dashed_ratio=.56,
        )
        self.at('hole', FadeIn(hole))
        gap_width = measure((join, -guide), (half, -guide), '5', GOLD, (0, -.38))
        gap_height = measure((guide, -half), (guide, -join), '5', GOLD, (.38, 0))
        self.at('corner-sides', FadeIn(VGroup(gap_width, gap_height)))

        corner = tile(corner_side, corner_side, corner_center, GOLD, .26)
        self.at('add-tile', FadeOut(hole), FadeIn(corner, shift=point(-.40, .30), scale=.90), frames=22)
        self.at('twenty-five', FadeIn(label('25', corner_center, GOLD, .52)))
        self.at('area-39', FadeOut(VGroup(gap_width, gap_height)))

        outer_width_number = top('8', MINT)
        outer_height_number = left('8', MINT)
        self.at('side-8', FadeOut(VGroup(outer_width, outer_height)),
                FadeIn(VGroup(outer_width_number, outer_height_number)))
        mint_length = measure((-half, guide), (join, guide), 'x', MINT, (0, .38))
        added_length = measure((join, guide), (half, guide), '5', BLUE, (0, .38))
        self.at('subtract-5', FadeOut(outer_width_number), FadeIn(VGroup(mint_length, added_length)))
        found_length = measure((-half, guide), (join, guide), '3', MINT, (0, .38))
        self.at('side-3', FadeOut(mint_length), FadeIn(found_length))
        self.at('recap', corner.animate.set_fill(GOLD, opacity=.37), frames=18)
        self.wait_to(self.end)

    def at(self, cue, *animations, frames=18, rate_func=smooth):
        start = self.cues[cue]
        self.wait_to(start)
        following = min((frame for frame in self.cues.values() if frame > start), default=self.end)
        duration = min(frames, following - start)
        self.play(*animations, run_time=duration / self.fps, rate_func=rate_func)
        self.clock += duration

    def wait_to(self, frame):
        if frame > self.clock:
            self.wait((frame - self.clock) / self.fps)
            self.clock = frame
