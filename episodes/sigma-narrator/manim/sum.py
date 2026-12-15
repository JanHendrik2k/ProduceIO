import json
import os
from pathlib import Path

import numpy as np
from manim import Create, FadeIn, FadeOut, LEFT, Scene, Text, UP, Underline, VGroup, config, smooth

INK = "#0A0D12"
WHITE = "#F6F8FC"
MUTED = "#B9C5D4"
MINT = "#75D6BB"
GOLD = "#FFD17A"
LAVENDER = "#B7ABF5"

config.background_color = INK
config.frame_width = 9
config.frame_height = 6.4


def token(text, x, y, size, color=WHITE):
    return Text(text, font="Arial", weight="BOLD", font_size=size, color=color).move_to(
        np.array([x, y, 0])
    )


def underline(mobject, color):
    return Underline(mobject, buff=0.105, color=color, stroke_width=4)


class SigmaSum(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ["PRODUCIO_TIMELINE"]).read_text(encoding="utf-8"))
        self.fps = timeline["fps"]
        self.cues = timeline["cues"]
        self.end = timeline["maxFrames"]
        self.cursor = 0

        numbers, operators = self.show_question()
        result_sign, result = self.show_answer()
        summand, lower_limit, upper_limit = self.show_notation(numbers, operators, result_sign, result)
        self.show_limits(numbers, summand, lower_limit, upper_limit)
        self.wait_until(self.end)

    def wait_until(self, frame):
        if frame > self.cursor:
            self.wait((frame - self.cursor) / self.fps)
            self.cursor = frame

    def beat(self, cue, *animations, next_cue=None, frames=12):
        self.wait_until(self.cues[cue])
        end = self.cues[next_cue] if next_cue else self.end
        duration = min(frames, end - self.cursor)
        self.play(*animations, run_time=duration / self.fps, rate_func=smooth)
        self.cursor += duration

    def show_question(self):
        opening_names = ("one", "two", "three", "four")
        numbers = VGroup(*(
            token(str(index + 1), x, 0.49, 111)
            for index, x in enumerate((-2.82, -0.94, 0.94, 2.82))
        ))
        operators = VGroup(*(token("+", x, 0.49, 64, MUTED) for x in (-1.88, 0, 1.88)))
        self.beat("one", FadeIn(numbers[0], shift=0.10 * UP), next_cue="two")
        for cue, next_cue, operator, number in zip(
            opening_names[1:], (*opening_names[2:], "question"), operators, numbers[1:]
        ):
            self.beat(
                cue,
                FadeIn(operator),
                FadeIn(number, shift=0.10 * UP),
                next_cue=next_cue,
            )
        return numbers, operators

    def show_answer(self):
        sign = token("=", -0.74, -0.81, 72, MUTED)
        answer = token("10", 0.48, -0.81, 120, GOLD)
        self.beat(
            "answer", FadeIn(sign), FadeIn(answer, shift=0.12 * UP),
            next_cue="notation", frames=14,
        )
        return sign, answer

    def show_notation(self, numbers, operators, result_sign, result):
        center_y = -0.10
        sign = token("∑", -3.42, center_y, 112, MINT)
        upper = token("4", -3.42, 1.08, 46)
        lower = token("k = 1", -3.42, -1.20, 41)
        # The sum layout leaves a gap after the right edge of the symbol for its summand.
        summand = token("k", -2.50, center_y, 62)
        first_equals = token("=", -1.83, center_y, 48, MUTED)
        notation = VGroup(sign, upper, lower, summand, first_equals)
        moving = [
            *(digit.animate.set_height(0.55).move_to([x, center_y, 0])
              for digit, x in zip(numbers, (-1.23, -0.17, 0.89, 1.95))),
            *(operator.animate.set_height(0.31).move_to([x, center_y, 0])
              for operator, x in zip(operators, (-0.70, 0.36, 1.42))),
            result_sign.animate.set_height(0.21).move_to([2.58, center_y, 0]),
            result.animate.set_height(0.62).move_to([3.45, center_y, 0]),
        ]
        self.beat("notation", FadeIn(notation, shift=0.15 * LEFT), *moving, next_cue="lower", frames=17)
        return summand, lower, upper

    def show_limits(self, numbers, summand, lower, upper):
        lower_marks = VGroup(underline(lower, LAVENDER), underline(numbers[0], LAVENDER))
        self.beat(
            "lower",
            lower.animate.set_color(LAVENDER),
            numbers[0].animate.set_color(LAVENDER),
            Create(lower_marks),
            next_cue="upper",
        )

        upper_marks = VGroup(underline(upper, LAVENDER), underline(numbers[-1], LAVENDER))
        self.beat(
            "upper",
            FadeOut(lower_marks),
            lower.animate.set_color(WHITE),
            numbers[0].animate.set_color(WHITE),
            upper.animate.set_color(LAVENDER),
            numbers[-1].animate.set_color(LAVENDER),
            Create(upper_marks),
            next_cue="term",
        )

        term_marks = VGroup(underline(summand, MINT), underline(numbers, MINT))
        self.beat(
            "term",
            FadeOut(upper_marks),
            upper.animate.set_color(WHITE),
            summand.animate.set_color(MINT),
            numbers.animate.set_color(MINT),
            Create(term_marks),
        )
