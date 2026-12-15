import calendar
from itertools import combinations
import json
import math
import os
from pathlib import Path
from random import Random

import numpy as np
from manim import (
    Circle,
    Create,
    DashedLine,
    FadeIn,
    FadeOut,
    GrowFromEdge,
    LaggedStart,
    LEFT,
    Line,
    RoundedRectangle,
    Scene,
    VGroup,
    VMobject,
    config,
    smooth,
)


INK = "#080C11"
BLUE = "#75C8F3"
SKY = "#B4E5FF"
GOLD = "#FFD17A"
MINT = "#75D6BB"
PERSON_COUNT = 23
DAY_COUNT = 365
TAKEN_DATES = tuple(Random(23).sample(range(DAY_COUNT), PERSON_COUNT - 1))
BAR_WIDTH = 7.04
BAR_HEIGHT = 0.72
NO_MATCH = math.prod((DAY_COUNT - used) / DAY_COUNT for used in range(PERSON_COUNT))
OUTLINE = "#334955"

config.background_color = INK
config.frame_width = 9
config.frame_height = 6.9


def person_centers():
    angles = math.pi / 2 + np.arange(PERSON_COUNT) * math.tau / PERSON_COUNT
    return 2.23 * np.column_stack((np.cos(angles), np.sin(angles), np.zeros(PERSON_COUNT)))


def avatar(center):
    badge = Circle(radius=0.245, stroke_color=BLUE, stroke_width=1.25, stroke_opacity=0.65)
    badge.set_fill("#10202B", 1)
    head = Circle(radius=0.074, stroke_width=0, fill_color=BLUE, fill_opacity=1)
    head.move_to([0, 0.083, 0])
    shoulders = RoundedRectangle(
        width=0.250, height=0.116, corner_radius=0.052, stroke_width=0, fill_color=BLUE, fill_opacity=1
    ).move_to([0, -0.069, 0])
    return VGroup(badge, head, shoulders).move_to(center).set_z_index(2)


def month_centers():
    for month in range(12):
        row, column = divmod(month, 4)
        yield np.array([(column - 1.5) * 1.86, (1 - row) * 1.70, 0])


def calendar_centers():
    # A non-leap year with real weekday alignment gives the 365 cells a familiar calendar shape.
    weeks = calendar.Calendar(firstweekday=6)
    for month, center in enumerate(month_centers(), start=1):
        for week, dates in enumerate(weeks.monthdayscalendar(2026, month)):
            for weekday, date in enumerate(dates):
                if date:
                    yield center + np.array([(weekday - 3) * 0.204, 0.395 - week * 0.198, 0])


def calendar_board():
    cards = VGroup()
    for center in month_centers():
        panel = RoundedRectangle(
            width=1.68, height=1.49, corner_radius=0.105, stroke_width=1.25, stroke_color=OUTLINE
        ).set_fill("#0D171E", 1).move_to(center)
        header = Line(
            center + [-0.614, 0.584, 0], center + [0.614, 0.584, 0], color=OUTLINE, stroke_width=1.5
        )
        cards.add(VGroup(panel, header))

    dates = VGroup(*(
        RoundedRectangle(
            width=0.153, height=0.153, corner_radius=0.035, stroke_width=0,
            fill_color=MINT, fill_opacity=0.64,
        ).move_to(center)
        for center in calendar_centers()
    ))
    return VGroup(cards, dates), dates


def bar_segment(left, right, color, round_left=False, round_right=False):
    radius = 0.17
    left_radius = radius if round_left else 0
    right_radius = radius if round_right else 0
    bottom = -BAR_HEIGHT / 2
    top = BAR_HEIGHT / 2
    # Each fill has square inner corners, so the widths meet at the exact probability split.
    segment = VMobject(stroke_width=0, fill_color=color, fill_opacity=1)
    segment.start_new_path(np.array([left + left_radius, bottom, 0]))
    segment.add_line_to(np.array([right - right_radius, bottom, 0]))
    if round_right:
        segment.add_quadratic_bezier_curve_to(np.array([right, bottom, 0]), np.array([right, bottom + radius, 0]))
    segment.add_line_to(np.array([right, top - right_radius, 0]))
    if round_right:
        segment.add_quadratic_bezier_curve_to(np.array([right, top, 0]), np.array([right - radius, top, 0]))
    segment.add_line_to(np.array([left + left_radius, top, 0]))
    if round_left:
        segment.add_quadratic_bezier_curve_to(np.array([left, top, 0]), np.array([left, top - radius, 0]))
    segment.add_line_to(np.array([left, bottom + left_radius, 0]))
    if round_left:
        segment.add_quadratic_bezier_curve_to(np.array([left, bottom, 0]), np.array([left + radius, bottom, 0]))
    segment.close_path()
    return segment


class BirthdayProof(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ["PRODUCIO_TIMELINE"]).read_text(encoding="utf-8"))
        self.fps = timeline["fps"]
        self.cues = timeline["cues"]
        self.end = timeline["maxFrames"]
        self.cursor = 0

        room = self.show_room()
        dates = self.show_calendar(room)
        self.show_result(dates)
        self.wait_until(self.end)

    def wait_until(self, frame):
        if frame > self.cursor:
            self.wait((frame - self.cursor) / self.fps)
            self.cursor = frame

    def beat(self, cue, *animations, frames=16):
        frame = self.cues[cue]
        self.wait_until(frame)
        next_frame = min((value for value in self.cues.values() if value > frame), default=self.end)
        duration = min(frames, next_frame - self.cursor)
        self.play(*animations, run_time=duration / self.fps, rate_func=smooth)
        self.cursor += duration

    def show_room(self):
        centers = person_centers()
        ring = Circle(radius=2.23, color=OUTLINE, stroke_width=1.6)
        self.add(ring)
        people = VGroup(*(avatar(center) for center in centers))
        intro_frames = 21
        self.play(LaggedStart(*(FadeIn(person) for person in people), lag_ratio=0.09), run_time=intro_frames / self.fps)
        self.cursor = intro_frames

        first, second = 4, 16
        pair = (people[first], people[second])
        example = DashedLine(
            centers[first], centers[second], dash_length=0.105, dashed_ratio=0.6,
            color=SKY, stroke_width=2.5, stroke_opacity=0.77,
        )
        self.beat(
            "any-two",
            Create(example),
            *(person[0].animate.set_stroke(SKY, width=2.3, opacity=1).set_fill("#162F40") for person in pair),
            *(person[1:].animate.set_fill(SKY) for person in pair),
            frames=21,
        )
        self.beat(
            "think-day",
            FadeOut(example),
            *(person[0].animate.set_stroke(BLUE, width=1.25, opacity=0.65).set_fill("#10202B") for person in pair),
            *(person[1:].animate.set_fill(BLUE) for person in pair),
        )

        selected = people[0]
        fan = VGroup(*(
            Line(centers[0], center, color=GOLD, stroke_width=2.2, stroke_opacity=0.58)
            for center in centers[1:]
        ))
        self.beat(
            "one-person",
            selected[0].animate.set_stroke(GOLD, width=2.3, opacity=1).set_fill("#322718"),
            selected[1:].animate.set_fill(GOLD),
            LaggedStart(*(FadeIn(link) for link in fan), lag_ratio=0.08),
            frames=23,
        )

        other_links = VGroup(*(
            Line(centers[first], centers[second], color=BLUE, stroke_width=1.05, stroke_opacity=0.22)
            for first, second in combinations(range(1, PERSON_COUNT), 2)
        ))
        self.beat(
            "pairs",
            fan.animate.set_stroke(BLUE, width=1.05, opacity=0.22),
            selected[0].animate.set_stroke(BLUE, width=1.25, opacity=0.65).set_fill("#10202B"),
            selected[1:].animate.set_fill(BLUE),
            LaggedStart(*(FadeIn(link) for link in other_links), lag_ratio=0.012),
            frames=31,
        )
        return VGroup(ring, fan, other_links, people)

    def show_calendar(self, room):
        year, dates = calendar_board()
        self.beat("calendar", FadeOut(room, scale=0.92), FadeIn(year, scale=0.94), frames=20)
        self.beat("second", dates[TAKEN_DATES[0]].animate.set_fill(GOLD, opacity=1), frames=11)
        self.beat("third", dates[TAKEN_DATES[1]].animate.set_fill(GOLD, opacity=1), frames=11)
        self.beat(
            "last",
            LaggedStart(*(
                dates[day].animate.set_fill(GOLD, opacity=1)
                for day in TAKEN_DATES[2:]
            ), lag_ratio=0.05),
            frames=22,
        )
        self.beat("multiply", year.animate.scale(0.88), frames=18)
        return year

    def show_result(self, year):
        left = -BAR_WIDTH / 2
        right = BAR_WIDTH / 2
        split = left + BAR_WIDTH * NO_MATCH
        track = bar_segment(left, right, "#16232C", round_left=True, round_right=True)
        outline = track.copy().set_fill(opacity=0).set_stroke(OUTLINE, width=1.75).set_z_index(2)
        distinct = bar_segment(left, split, GOLD, round_left=True)
        match = bar_segment(split, right, MINT, round_right=True)
        self.beat(
            "no-match",
            FadeOut(year, scale=0.94),
            FadeIn(track),
            FadeIn(outline),
            GrowFromEdge(distinct, LEFT),
            frames=21,
        )
        self.beat("complement", GrowFromEdge(match, LEFT), frames=22)
