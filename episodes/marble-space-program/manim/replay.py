import json
import os
from pathlib import Path

import numpy as np
from manim import (
    Circle,
    Create,
    Dot,
    FadeIn,
    FadeOut,
    LEFT,
    Line,
    ManimColor,
    MarkupText,
    Polygon,
    RoundedRectangle,
    Scene,
    Text,
    UP,
    VGroup,
    config,
    interpolate_color,
)

WIDTH = 792
HEIGHT = 580
INK = "#080D1C"
PANEL = "#0D1729"
RULE = "#344760"
FROST = "#CBDDED"
MINT = "#94F4D4"
BLUE = "#64C8FF"
GOLD = "#FFB84A"
UNIT = 90

config.background_color = INK
config.frame_width = WIDTH / 100
config.frame_height = HEIGHT / 100


def point(x, y):
    return np.array([(x - WIDTH / 2) / 100, (HEIGHT / 2 - y) / 100, 0])


def label(text, x, y, height, color=FROST):
    word = Text(text, font="Arial", weight="BOLD", color=color)
    word.height = height / 100
    return word.move_to(point(x, y))


def rule(start, end, color=RULE, width=2, opacity=1):
    return Line(point(*start), point(*end), color=color, stroke_width=width, stroke_opacity=opacity)


def panel():
    shell = RoundedRectangle(
        corner_radius=.30, width=7.60, height=5.52,
        stroke_color=RULE, stroke_width=2.4, fill_color=PANEL, fill_opacity=1,
    )
    grid = VGroup(
        *(rule((x, 104), (x, 473), opacity=.22) for x in range(80, 730, 53)),
        *(rule((52, y), (740, y), opacity=.22) for y in range(116, 474, 53)),
    )
    return VGroup(shell, grid, rule((48, 96), (744, 96)), rule((48, 473), (744, 473)))


def frame_title(text, color):
    return label(text, 0, 61, 25, color).align_to(point(51, 61), LEFT)


def terms(*parts, y=518, height=33):
    markup = " ".join(f'<span foreground="{color}">{text}</span>' for text, color in parts)
    equation = MarkupText(markup, font="Arial", weight="BOLD")
    equation.height = height / 100
    return equation.move_to(point(396, y))


def ball(x, y, radius, fill, light, rim):
    dark = ManimColor(fill)
    bright = ManimColor(light)
    # Offset the inner discs to suggest a reflected light above and to the left.
    body = VGroup(Circle(radius=radius / 100,
                         stroke_color=rim, stroke_width=2, fill_color=dark,
                         fill_opacity=1).move_to(point(x, y)))
    for layer in range(1, 15):
        fraction = layer / 15
        tint = interpolate_color(dark, bright, fraction ** .82)
        body.add(Dot(
            point(x - radius * .34 * fraction, y - radius * .45 * fraction),
            radius=radius * (1 - .90 * fraction) / 100, color=tint,
        ))
    return body


def vertical_arrow(x, tail, tip, color):
    direction = 1 if tail > tip else -1
    head_depth = 20
    head_y = tip + direction * head_depth
    return VGroup(
        rule((x, tail), (x, head_y), color, width=7),
        Polygon(point(x, tip), point(x - 13, head_y), point(x + 13, head_y),
                color=color, stroke_width=0, fill_opacity=1),
    )


class MarbleReplay(Scene):
    def wait_until(self, frame):
        if frame > self.cursor:
            self.wait((frame - self.cursor) / self.fps)
            self.cursor = frame

    def beat(self, frames, *animations):
        self.play(*animations, run_time=frames / self.fps)
        self.cursor += frames

    def construct(self):
        timeline = json.loads(Path(os.environ["PRODUCIO_TIMELINE"]).read_text(encoding="utf-8"))
        self.fps = timeline["fps"]
        self.cursor = 0
        cues = timeline["cues"]
        self.wait_until(cues["replay"])
        self.diagram(cues)
        self.wait_until(timeline["maxFrames"])

    def diagram(self, cues):
        heavy = ball(388, 364, 67, "#154576", "#BEEFFF", BLUE)
        marble = ball(388, 272, 23, "#B34816", "#FFF1AE", GOLD)
        contact_line = rule((269, 297), (507, 297), FROST, opacity=.25)
        floor = rule((270, 432), (506, 432))
        rig = VGroup(contact_line, floor, heavy, marble)
        title = frame_title("GROUND FRAME", MINT)
        readout = label("M ≫ m", 687, 61, 25, FROST)
        footer = label("JUST BEFORE CONTACT", 396, 518, 26)
        self.add(panel(), title, readout, rig, footer)

        up = VGroup(vertical_arrow(206, 397, 397 - UNIT, BLUE), label("+v", 153, 352, 37, BLUE))
        down = VGroup(vertical_arrow(568, 208, 208 + UNIT, GOLD), label("−v", 625, 253, 37, GOLD))
        self.add(up, down)
        self.wait_until(cues["relative"])

        relative_title = frame_title("BIG BALL'S FRAME", BLUE)
        stationary = label("0", 250, 360, 31, INK)
        incoming = VGroup(vertical_arrow(534, 216, 216 + 2 * UNIT, GOLD), label("−2v", 534, 170, 39, GOLD))
        approach = terms(("−v", GOLD), ("−", FROST), ("(+v)", BLUE), ("=", FROST), ("−2v", GOLD))
        self.beat(7,
                  rig.animate.shift(np.array([-1.38, 0, 0])),
                  FadeOut(up), FadeOut(down), FadeOut(title), FadeOut(footer),
                  FadeIn(relative_title), FadeIn(stationary), FadeIn(incoming), FadeIn(approach))

        # Let the relative speed register before showing the elastic reversal.
        reversal = max(self.cursor, min(cues["relative"] + 38, cues["return"] - 14))
        self.wait_until(reversal)
        outgoing = VGroup(vertical_arrow(634, 396, 396 - 2 * UNIT, GOLD), label("+2v", 634, 170, 39, GOLD))
        bounce = terms(("−2v", GOLD), ("→", FROST), ("+2v", GOLD))
        halo = Circle(radius=.18, stroke_color=GOLD, stroke_width=4).move_to(point(250, 297))
        self.beat(7, incoming.animate.shift(np.array([-1.08, 0, 0])).set_opacity(.55),
                  marble.animate.shift(.32 * UP),
                  FadeIn(outgoing), FadeOut(approach), FadeIn(bounce), Create(halo))
        self.beat(5, FadeOut(halo, scale=1.7))
        self.wait_until(cues["return"])

        ground_title = frame_title("GROUND FRAME", MINT)
        blue_segment = VGroup(vertical_arrow(518, 435, 435 - UNIT, BLUE),
                              label("+v", 593, 390, 36, BLUE))
        gold_segment = VGroup(vertical_arrow(518, 345, 345 - 2 * UNIT, GOLD),
                              label("+2v", 600, 255, 39, GOLD))
        launch = terms(("+2v", GOLD), ("+", FROST), ("v", BLUE), ("=", FROST), ("+3v", MINT))
        self.beat(8,
                  FadeOut(relative_title), FadeOut(stationary), FadeOut(incoming),
                  FadeOut(outgoing), FadeOut(bounce), FadeIn(ground_title),
                  FadeIn(blue_segment), FadeIn(gold_segment), FadeIn(launch))
