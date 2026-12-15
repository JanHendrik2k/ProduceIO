import json
import os
from pathlib import Path

import numpy as np
from manim import (
    DOWN, UP, AnimationGroup, Create, FadeIn, FadeOut, LaggedStart, ManimColor, RoundedRectangle,
    Scene, SurroundingRectangle, VGroup, config, smooth,
)


PANEL = '#1b1730'
COLORS = ('#c5a9ff', '#ffd277', '#8ce6cf', '#ffa58d')
STEP = 1.31
WIDTH = 1.14

config.background_color = PANEL
config.frame_height = 7
config.frame_width = 9.44


def tile(column, row, color, opacity):
    return RoundedRectangle(
        width=WIDTH, height=WIDTH, corner_radius=0.095,
        fill_color=color, fill_opacity=opacity, stroke_color=color, stroke_width=1.6,
    ).move_to(np.array([(column - 1.5) * STEP, (row - 1.5) * STEP + .12, 0]))


class OddSquareProof(Scene):
    panel = PANEL
    colors = COLORS
    grid = '#383150'
    outline = '#ffe8de'
    corner_outline = '#ffffff'

    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.clock = 0
        self.motion = timeline['cueFrames']
        cues = timeline['cues']

        self.camera.background_color = ManimColor(self.panel)
        self.add(*[tile(column, row, self.grid, .35) for column in range(4) for row in range(4)])
        tiles = {(column, row): tile(column, row, self.colors[max(column, row)], .94)
                 for column in range(4) for row in range(4)}
        for layer, name in enumerate(('one', 'three', 'five', 'seven')):
            cells = [(column, row) for row in range(layer + 1) for column in range(layer + 1)
                     if max(column, row) == layer]
            self.at(cues[name], LaggedStart(
                *[FadeIn(tiles[cell], shift=UP * .13, scale=.72) for cell in cells], lag_ratio=.13,
            ))

        inner_tiles = VGroup(*[tiles[column, row] for column in range(3) for row in range(3)])
        row = VGroup(*[tiles[column, 3] for column in range(4)])
        column = VGroup(*[tiles[3, row_index] for row_index in range(4)])
        row_outline = SurroundingRectangle(row, corner_radius=.16, buff=.135,
                                           color=self.outline, stroke_width=4)
        column_outline = SurroundingRectangle(column, corner_radius=.16, buff=.135,
                                              color=self.outline, stroke_width=4)
        shared = SurroundingRectangle(tiles[3, 3], corner_radius=.11, buff=.018,
                                      color=self.corner_outline, stroke_width=7)
        self.at(cues['row'], AnimationGroup(inner_tiles.animate.set_opacity(.23), Create(row_outline)))
        self.at(cues['column'], Create(column_outline))
        self.at(cues['corner'], FadeIn(shared, shift=DOWN * .04, scale=1.15))
        self.at(cues['restore'], AnimationGroup(
            FadeOut(row_outline), FadeOut(column_outline), FadeOut(shared),
            inner_tiles.animate.set_opacity(.94),
        ))
        self.wait((timeline['maxFrames'] - self.clock) / self.fps)

    def at(self, frame, animation):
        if frame < self.clock:
            raise ValueError('Timed Manim animations overlap.')
        if frame > self.clock:
            self.wait((frame - self.clock) / self.fps)
        self.play(animation, run_time=self.motion / self.fps, rate_func=smooth)
        self.clock = frame + self.motion


class OddSquareRhythmProof(OddSquareProof):
    palette = json.loads((Path(__file__).resolve().parents[1] / 'palette-rhythm.json').read_text(encoding='utf-8'))
    panel = palette['paper']
    colors = palette['tiles']
    grid = '#d6cbb2'
    outline = palette['ink']
    corner_outline = palette['ink']
