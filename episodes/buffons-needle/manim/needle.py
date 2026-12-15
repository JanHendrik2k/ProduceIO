import json
import math
import os
from pathlib import Path

import numpy as np
from manim import (
    Circle,
    Create,
    DashedLine,
    Dot,
    FadeIn,
    FadeOut,
    LaggedStart,
    Line,
    Polygon,
    Rectangle,
    Scene,
    Text,
    UpdateFromAlphaFunc,
    VGroup,
    config,
    smooth,
)

INK = '#0A0D12'
WHITE = '#F6F8FC'
RULE = '#64778F'
MINT = '#75D6BB'
GOLD = '#FFD17A'
LAVENDER = '#B7ABF5'
CORAL = '#FFA98C'
BLUE = '#84C8F4'

WIDTH, HEIGHT = 880, 760
SPACING = 268
RADIUS = SPACING / 2
RULES = (102, 370, 638)
TARGET = RULES[1]
LEFT, RIGHT = 66, 814
FULL_ANGLE = math.radians(36)
STEAP_ANGLE = math.radians(61)
RING_CENTER = np.array([440., 401.])
PICK_CENTER = np.array([440., 351.])

config.background_color = INK
config.frame_width = WIDTH / 100
config.frame_height = HEIGHT / 100


def xy(x, y):
    return np.array([(x - WIDTH / 2) / 100, (HEIGHT / 2 - y) / 100, 0.])


def line(start, end, color, width, opacity=1):
    return Line(xy(*start), xy(*end), color=color, stroke_width=width, stroke_opacity=opacity)


def dashed(start, end, color, width=2.5, opacity=.7):
    return DashedLine(xy(*start), xy(*end), color=color, stroke_width=width,
                      dash_length=.10, dashed_ratio=.58, stroke_opacity=opacity)


def tag(text, x, y, color=WHITE, height=.29):
    return Text(text, font='Arial', weight='BOLD', color=color).set_height(height).move_to(xy(x, y))


def stroke_round(start, end, color, width=7, opacity=1):
    radius = width / 190
    return VGroup(
        line(start, end, color, width, opacity),
        *(Dot(xy(*point), radius=radius, color=color, fill_opacity=opacity, stroke_width=0)
          for point in (start, end)),
    )


def reach_direction(angle):
    return np.array([math.cos(angle), -math.sin(angle)])


def pick_ends(center, angle, length=SPACING):
    half = reach_direction(angle) * length / 2
    return center - half, center + half


def crossing_points(first, second):
    for y in RULES:
        if min(first[1], second[1]) < y < max(first[1], second[1]):
            alpha = (y - first[1]) / (second[1] - first[1])
            yield np.array([first[0] + alpha * (second[0] - first[0]), y])


def hit(point, emph=0.):
    return VGroup(
        Dot(xy(*point), radius=.158 + emph * .20, color=CORAL,
            fill_opacity=.17 + emph * .12, stroke_width=0),
        Dot(xy(*point), radius=.072 + emph * .019, color=CORAL,
            stroke_color=INK, stroke_width=1.2),
    ).set_z_index(7)


def pick(center, angle, *, length=SPACING, opacity=1., show_hit=False, emph=0.):
    start, end = pick_ends(center, angle, length)
    toothpick = stroke_round(start, end, GOLD, 7.2, opacity).set_z_index(4)
    marks = VGroup(*(hit(point, emph) for point in crossing_points(start, end))) if show_hit else VGroup()
    return VGroup(toothpick, marks)


def bracket(x, bottom, top, color, width=2.7):
    return VGroup(
        line((x, bottom), (x, top), color, width),
        *(line((x - 8, y), (x + 8, y), color, width) for y in (bottom, top)),
    )


def paper():
    return VGroup(*(
        line((LEFT, y), (RIGHT, y), RULE, 3.1 if y == TARGET else 2.3,
             .88 if y == TARGET else .59)
        for y in RULES
    )).set_z_index(1)


def reach_art(length, angle, landing=.64, *, band_opacity=.19, show_tip=True):
    height = length * math.sin(angle)
    bottom = np.array([441. - length * math.cos(angle) / 2, TARGET + landing * height])
    top = bottom + reach_direction(angle) * length
    band = Rectangle(width=(RIGHT - LEFT) / 100, height=height / 100, stroke_width=0,
                     fill_color=MINT, fill_opacity=band_opacity).move_to(xy(440, TARGET + height / 2))
    band.set_z_index(0)
    boundary = dashed((LEFT, TARGET + height), (RIGHT, TARGET + height), MINT,
                      opacity=band_opacity * 3.3).set_z_index(2)
    rail_x = 746
    ruler = bracket(rail_x, TARGET, TARGET + height, MINT, 3.2)
    ruler.set_stroke(opacity=band_opacity * 4.5).set_z_index(2)
    measure_x = top[0] + 40
    reach = VGroup(
        dashed((top[0] + 8, top[1]), (measure_x, top[1]), MINT),
        dashed((bottom[0] + 10, bottom[1]), (measure_x, bottom[1]), MINT, opacity=.58),
        bracket(measure_x, top[1], bottom[1], MINT),
    ).set_z_index(2)
    tip = Dot(xy(*bottom), radius=.079, color=GOLD, stroke_color=WHITE, stroke_width=2).set_z_index(6)
    tip.set_opacity(float(show_tip))
    return VGroup(band, boundary, ruler, reach,
                  pick((bottom + top) / 2, angle, length=length, show_hit=True), tip)


def regular_vertices(count, center=RING_CENTER):
    angles = .16 + np.arange(count) * math.tau / count
    return center + RADIUS * np.column_stack((np.cos(angles), np.sin(angles)))


def loop_segments(count, with_hits=False):
    vertices = regular_vertices(count)
    colors = (GOLD, BLUE, LAVENDER, GOLD, BLUE, LAVENDER)
    segments = VGroup()
    marks = VGroup()
    for index, (first, second) in enumerate(zip(vertices, np.roll(vertices, -1, axis=0))):
        segments.add(stroke_round(first, second, colors[index % len(colors)], 5.7))
        if with_hits:
            marks.add(*(hit(point) for point in crossing_points(first, second)))
    return segments.set_z_index(4), marks.set_z_index(7)


def polygon(count, color=LAVENDER, *, width=6.):
    return Polygon(*(xy(*point) for point in regular_vertices(count)),
                   color=color, stroke_width=width).set_z_index(4)


def ring_outline(center, color=LAVENDER, width=6.5):
    return Circle(radius=RADIUS / 100, color=color, stroke_width=width).move_to(xy(*center)).set_z_index(4)


def ring_marks(center, emph=0.):
    points = []
    for y in RULES:
        distance = y - center[1]
        if abs(distance) < RADIUS:
            offset = math.sqrt(RADIUS**2 - distance**2)
            points.extend((np.array([center[0] - offset, y]), np.array([center[0] + offset, y])))
    return VGroup(*(hit(point, emph) for point in points))


def ring_and_hits(center, emph=0.):
    return VGroup(ring_outline(center), ring_marks(center, emph))


def diameter(center):
    x, y = center
    return VGroup(
        dashed((x - RADIUS, y), (x + RADIUS, y), GOLD, 2.9, .89),
        *(line((edge, y - 8), (edge, y + 8), GOLD, 2.9)
          for edge in (x - RADIUS, x + RADIUS)),
        tag('1 pick', x, y + 34, GOLD, .26),
    ).set_z_index(5)


class BuffonNeedle(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.end = timeline['maxFrames'] + 2
        self.cursor = 0
        self.rules = paper()
        self.add(self.rules)

        self.opening()
        self.reach_and_band()
        self.polygon_to_circle()
        self.circle_crossings()
        self.result_and_experiment()
        self.wait_to(self.end)

    def wait_to(self, frame):
        if frame > self.cursor:
            self.wait((frame - self.cursor) / self.fps)
            self.cursor = frame

    def at(self, cue, *animations, frames=24):
        start = self.cues[cue]
        self.wait_to(start)
        stop = min((frame for frame in self.cues.values() if frame > start), default=self.end)
        self.play_for(min(frames, stop - self.cursor), *animations)

    def play_for(self, frames, *animations):
        if frames > 0:
            self.play(*animations, run_time=frames / self.fps, rate_func=smooth)
            self.cursor += frames

    def opening(self):
        airborne = np.array([440., 227.])
        air_angle = math.radians(11)
        self.sample = pick(airborne, air_angle)
        self.add(self.sample)
        spacing = VGroup(
            bracket(688, TARGET, RULES[2], WHITE),
            tag('1 pick', 745, (TARGET + RULES[2]) / 2, WHITE, .27),
        ).set_z_index(6)
        self.at('spacing', FadeIn(spacing), frames=22)

        def drop(shape, alpha):
            center = (1 - alpha) * airborne + alpha * PICK_CENTER
            angle = (1 - alpha) * air_angle + alpha * FULL_ANGLE
            shape.become(pick(center, angle, show_hit=True, emph=.4 * math.sin(math.pi * alpha)))

        self.at('drop', UpdateFromAlphaFunc(self.sample, drop), FadeOut(spacing), frames=31)

        def point_out_hit(shape, alpha):
            shape.become(pick(PICK_CENTER, FULL_ANGLE, show_hit=True,
                              emph=.85 * math.sin(math.pi * alpha)))

        self.at('question', UpdateFromAlphaFunc(self.sample, point_out_hit), frames=30)

    def reach_and_band(self):
        self.reach = reach_art(SPACING, FULL_ANGLE, band_opacity=0., show_tip=False)
        self.reach[3].set_opacity(0.)
        self.at('angle', FadeOut(self.sample), FadeIn(self.reach), frames=24)
        bottom_x = 441 - SPACING * math.cos(FULL_ANGLE) / 2
        bottom_y = TARGET + .64 * SPACING * math.sin(FULL_ANGLE)
        tip_label = VGroup(
            line((bottom_x - 23, bottom_y + 23), (bottom_x - 6, bottom_y + 6), WHITE, 2.),
            tag('Lower tip', bottom_x - 60, bottom_y + 43, WHITE, .26),
        ).set_z_index(6)
        self.at('tip', self.reach[5].animate.set_opacity(1.), FadeIn(tip_label), frames=21)

        full_reach = SPACING * math.sin(FULL_ANGLE)
        self.at('band', FadeOut(tip_label),
                UpdateFromAlphaFunc(self.reach, lambda shape, a:
                    shape.become(reach_art(SPACING, FULL_ANGLE, band_opacity=.19 * a))),
                frames=24)

        former_limit = dashed((LEFT, TARGET + full_reach), (RIGHT, TARGET + full_reach),
                              MINT, width=1.7, opacity=.27).set_z_index(2)
        self.change_reach('half', SPACING, SPACING / 2, FULL_ANGLE, FULL_ANGLE, FadeIn(former_limit))

        def compare_landings(shape, alpha):
            landing = .64 + .52 * math.sin(math.pi * alpha)
            shape.become(reach_art(SPACING / 2, FULL_ANGLE, landing))

        self.at('half-chance', UpdateFromAlphaFunc(self.reach, compare_landings), frames=52)
        self.change_reach('any-angle', SPACING / 2, SPACING / 2, FULL_ANGLE, STEAP_ANGLE,
                          FadeOut(former_limit), frames=48)
        self.change_reach('scale', SPACING / 2, SPACING, STEAP_ANGLE, STEAP_ANGLE, frames=32)

    def change_reach(self, cue, first_length, final_length, first_angle, final_angle, *animations, frames=33):
        def change(shape, alpha):
            length = first_length + (final_length - first_length) * alpha
            angle = first_angle + (final_angle - first_angle) * alpha
            shape.become(reach_art(length, angle))

        self.at(cue, UpdateFromAlphaFunc(self.reach, change), *animations, frames=frames)

    def polygon_to_circle(self):
        segments, marks = loop_segments(6, with_hits=True)
        self.at('loop', FadeOut(self.reach),
                LaggedStart(*(FadeIn(side, scale=.7) for side in segments), lag_ratio=.24),
                frames=42)
        self.at('add', FadeIn(marks, scale=.66), frames=20)

        start = self.cues['circle']
        self.wait_to(start)
        step = min(20, (self.cues['slide'] - start) // 5)
        sides = polygon(12)
        self.play_for(step, FadeOut(VGroup(*segments, marks)), FadeIn(sides))
        refined = polygon(24)
        self.play_for(step, FadeOut(sides), FadeIn(refined))
        outline = ring_outline(RING_CENTER)
        self.play_for(step, FadeOut(refined), FadeIn(outline))
        self.measure = diameter(RING_CENTER)
        self.play_for(step, FadeIn(self.measure))
        self.remove(outline)
        self.ring = ring_and_hits(RING_CENTER)
        self.ring[1].set_opacity(0.)
        self.add(self.ring)

    def circle_crossings(self):
        slide_center = np.array([440., 283.])
        def slide(shape, alpha):
            center = (1 - alpha) * RING_CENTER + alpha * slide_center
            center[0] += 84 * math.sin(math.pi * alpha)
            ring = ring_and_hits(center)
            ring[1].set_opacity(min(1., alpha * 4.))
            shape.become(ring)

        self.at('slide', UpdateFromAlphaFunc(self.ring, slide), FadeOut(self.measure), frames=63)

        def follow_two(shape, alpha):
            center = (1 - alpha) * slide_center + alpha * RING_CENTER
            center[0] -= 72 * math.sin(math.pi * alpha)
            shape.become(ring_and_hits(center, math.sin(math.pi * alpha)))

        self.at('two', UpdateFromAlphaFunc(self.ring, follow_two), frames=51)
        perimeter = ring_outline(RING_CENTER, '#D6CBFF', 7.2).set_z_index(5)
        self.measure = diameter(RING_CENTER)
        self.at('rim', Create(perimeter), FadeIn(self.measure), frames=41)

        def count_hits(shape, alpha):
            shape.become(ring_and_hits(RING_CENTER, math.sin(math.pi * alpha)))

        self.at('average', FadeOut(self.measure), FadeOut(perimeter),
                UpdateFromAlphaFunc(self.ring, count_hits), frames=27)

    def result_and_experiment(self):
        sample = pick(PICK_CENTER, FULL_ANGLE, show_hit=True)
        self.at('divide', FadeOut(self.ring), FadeIn(sample), frames=24)

        def emphasize(shape, alpha):
            shape.become(pick(PICK_CENTER, FULL_ANGLE, show_hit=True, emph=math.sin(math.pi * alpha)))

        self.at('percent', UpdateFromAlphaFunc(sample, emphasize), frames=37)

        placements = ((193, 204, 26), (457, 305, 61), (688, 213, -42),
                      (211, 464, -55), (497, 547, 76), (684, 600, 35))
        thrown = []
        all_marks = VGroup()
        for x, y, angle in placements:
            center = np.array([x, y])
            radians = math.radians(angle)
            first, second = pick_ends(center, radians)
            points = tuple(crossing_points(first, second))
            figure = pick(center, radians, opacity=1. if points else .64)
            marks = VGroup(*(hit(point) for point in points))
            all_marks.add(marks)
            thrown.append(FadeIn(figure, shift=np.array([0, .38, 0])))
        self.at('try', FadeOut(sample), LaggedStart(*thrown, lag_ratio=.27), frames=53)
        self.at('estimate', LaggedStart(*(FadeIn(marks, scale=.55) for marks in all_marks if len(marks)),
                                        lag_ratio=.25), frames=33)
