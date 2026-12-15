import json
import os
from pathlib import Path

import numpy as np
from manim import (
    ApplyMatrix,
    Arrow,
    Circle,
    Create,
    DashedVMobject,
    Dot,
    FadeIn,
    FadeOut,
    GrowArrow,
    Line,
    ORIGIN,
    Rotate,
    Scene,
    Transform,
    TransformFromCopy,
    VGroup,
    VMobject,
    config,
    smooth,
)

INK = '#0A0D12'
MINT = '#75D6BB'
GOLD = '#FFD17A'
LAVENDER = '#B7ABF5'
GRID = '#354B5A'
AXIS = '#637888'

SHEAR = np.array([[1., 1.], [0., 1.]])
IDENTITY = np.eye(2)
PHI = (1 + np.sqrt(5)) / 2
V = np.array([[1., -PHI], [PHI, 1.]]) / np.hypot(1, PHI)
SIGMA = np.diag([PHI, 1 / PHI])
U = SHEAR @ V @ np.diag([1 / PHI, PHI])
INPUT_ANGLE = np.arctan2(V[1, 0], V[0, 0])
OUTPUT_ANGLE = np.arctan2(U[1, 0], U[0, 0])

RADIUS = 1.88
PAIR_RADIUS = 1.21
LEFT_CENTER = np.array([-2.25, 0., 0.])
RIGHT_CENTER = np.array([1.75, 0., 0.])

config.background_color = INK
config.frame_width = 9
config.frame_height = 7.6


def point(vector):
    return np.array([vector[0], vector[1], 0.])


def plate(matrix, radius, center=ORIGIN, *, compact=False, grid_opacity=1):
    """Draw a circle and the image of its coordinate grid under the same map."""
    def place(x, y):
        return center + point(radius * (matrix @ [x, y]))

    circle = Circle(radius=radius).apply_matrix(matrix, about_point=ORIGIN).shift(center)
    fill = circle.copy().set_fill(MINT, opacity=.095).set_stroke(width=0)
    extent = 1.07 if compact else 1.14
    offsets = np.asarray((-3, -2, -1, 1, 2, 3) if compact else (-4, -3, -2, -1, 1, 2, 3, 4)) / 4
    mesh = VGroup(*(
        line
        for offset in offsets
        for line in (
            Line(place(-extent, offset), place(extent, offset), color=GRID, stroke_width=1.5),
            Line(place(offset, -extent), place(offset, extent), color=GRID, stroke_width=1.5),
        )
    )).set_opacity(grid_opacity * (.64 if compact else .82))
    axes = VGroup(
        Line(place(-extent, 0), place(extent, 0), color=AXIS, stroke_width=2.4),
        Line(place(0, -extent), place(0, extent), color=AXIS, stroke_width=2.4),
    ).set_opacity(grid_opacity * (.64 if compact else .82))
    glow = circle.copy().set_fill(opacity=0).set_stroke(MINT, width=12, opacity=.17)
    outline = circle.set_fill(opacity=0).set_stroke(MINT, width=4.8)
    origin = Dot(center, radius=.038, color=AXIS)
    return VGroup(fill, mesh, axes, glow, outline, origin)


def ray(direction, radius, color, center=ORIGIN):
    return Arrow(
        center, center + point(radius * direction), buff=0, color=color,
        stroke_width=5.5, tip_length=.15, max_tip_length_to_length_ratio=.24,
    )


def bounding_circle(radius, center=ORIGIN):
    circle = Circle(radius=radius * PHI).shift(center).set_stroke(GOLD, width=2.2, opacity=.63)
    return DashedVMobject(circle, num_dashes=68, dashed_ratio=.55)


def tangent(touch, direction, length):
    along = point(length * direction)
    return Line(touch - along, touch + along, color=LAVENDER, stroke_width=4.0)


def right_angle(corner, first, second, size=.16):
    side1 = point(size * first)
    side2 = point(size * second)
    return VMobject(color=LAVENDER, stroke_width=2.9).set_points_as_corners([
        corner + side1, corner + side1 + side2, corner + side2,
    ])


class SingularValues(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.end = timeline['maxFrames']
        self.cursor = 0
        self.show_longest_radius()
        input_art, output_art = self.show_perpendicular_radii()
        transformed = self.show_factors(input_art, output_art)
        self.beat('outro-setup', 'follow-outro', FadeOut(transformed), frames=20)
        self.wait_until(self.end)

    def wait_until(self, frame):
        if frame > self.cursor:
            self.wait((frame - self.cursor) / self.fps)
            self.cursor = frame

    def animate_until(self, deadline, *animations, frames):
        duration = min(frames, deadline - self.cursor)
        if duration > 0:
            self.play(*animations, run_time=duration / self.fps, rate_func=smooth)
            self.cursor += duration

    def beat(self, cue, following, *animations, frames):
        self.wait_until(self.cues[cue])
        self.animate_until(self.cues[following], *animations, frames=frames)

    def show_longest_radius(self):
        self.large = plate(IDENTITY, RADIUS)
        self.add(self.large)
        before = RADIUS * np.array([[-.50, .75], [-.50, .25], [.25, -.50]])
        after = before @ SHEAR.T
        samples = VGroup(*(Dot(point(sample), radius=.054, color=LAVENDER) for sample in before))
        shifts = VGroup(*(ray(q - p, 1, LAVENDER, point(p)) for p, q in zip(before, after)))
        self.beat('push', 'ellipse', FadeIn(samples), *(GrowArrow(arrow) for arrow in shifts), frames=23)
        self.beat('ellipse', 'question', ApplyMatrix(SHEAR, self.large, about_point=ORIGIN),
                  ApplyMatrix(SHEAR, samples, about_point=ORIGIN), FadeOut(shifts), frames=44)
        self.animate_until(self.cues['question'], FadeOut(samples), frames=12)

        # Sweep the tip along the ellipse before it settles on the longest radius.
        sweep = VMobject(color=GOLD, stroke_width=3.1, stroke_opacity=.48)
        sweep.set_points_smoothly([
            point(RADIUS * (SHEAR @ [np.cos(a), np.sin(a)]))
            for a in np.linspace(INPUT_ANGLE - 1.13, INPUT_ANGLE, 24)
        ])
        self.full_ray = ray(SHEAR @ V[:, 0], RADIUS, GOLD)
        self.full_ring = bounding_circle(RADIUS)
        self.wait_until(self.cues['longest'])
        next_beat = self.cues['input-tangent']
        self.animate_until(next_beat - 14, Create(sweep), frames=14)
        self.animate_until(next_beat, GrowArrow(self.full_ray), FadeIn(self.full_ring), FadeOut(sweep), frames=20)

    def show_perpendicular_radii(self):
        input_plate = plate(IDENTITY, PAIR_RADIUS, LEFT_CENTER, compact=True)
        output_plate = plate(SHEAR, PAIR_RADIUS, RIGHT_CENTER, compact=True)
        output_long = ray(SHEAR @ V[:, 0], PAIR_RADIUS, GOLD, RIGHT_CENTER)
        output_bound = bounding_circle(PAIR_RADIUS, RIGHT_CENTER)
        input_long = ray(V[:, 0], PAIR_RADIUS, GOLD, LEFT_CENTER)
        input_tip = LEFT_CENTER + point(PAIR_RADIUS * V[:, 0])
        output_tip = RIGHT_CENTER + point(PAIR_RADIUS * (SHEAR @ V[:, 0]))
        input_tangent = tangent(input_tip, V[:, 1], .70)
        output_tangent = tangent(output_tip, U[:, 1], .80)
        input_contact_angle = right_angle(input_tip, -V[:, 0], V[:, 1])
        output_contact_angle = right_angle(output_tip, -U[:, 0], U[:, 1])

        self.beat('input-tangent', 'circle-tangent',
                  Transform(self.large, output_plate), Transform(self.full_ray, output_long),
                  Transform(self.full_ring, output_bound), FadeIn(input_plate), GrowArrow(input_long), frames=20)
        self.beat('circle-tangent', 'mapped-tangent',
                  Create(input_tangent), Create(input_contact_angle), frames=21)
        self.beat('mapped-tangent', 'farthest-tangent',
                  TransformFromCopy(input_tangent, output_tangent), frames=29)
        self.beat('farthest-tangent', 'two-axes',
                  Create(output_contact_angle), self.full_ring.animate.set_stroke(opacity=.84), frames=19)

        input_short = ray(V[:, 1], PAIR_RADIUS, LAVENDER, LEFT_CENTER)
        output_short = ray(SHEAR @ V[:, 1], PAIR_RADIUS, LAVENDER, RIGHT_CENTER)
        input_angle = right_angle(LEFT_CENTER, V[:, 0], V[:, 1])
        output_angle = right_angle(RIGHT_CENTER, U[:, 0], U[:, 1])
        self.beat('two-axes', 'line-up',
                  GrowArrow(input_short), GrowArrow(output_short),
                  Create(input_angle), Create(output_angle),
                  input_tangent.animate.set_opacity(.41), output_tangent.animate.set_opacity(.41),
                  FadeOut(input_contact_angle), FadeOut(output_contact_angle), frames=31)
        input_art = VGroup(input_plate, input_long, input_short, input_angle, input_tangent)
        output_art = VGroup(self.large, self.full_ray, output_short, output_angle, output_tangent, self.full_ring)
        return input_art, output_art

    def show_factors(self, input_art, output_art):
        input_plate, long_arrow, short_arrow, angle, guide = input_art
        # Reset to the input and apply Vᵀ, Σ, and U in the order the viewer sees them.
        self.wait_until(self.cues['line-up'])
        reset = min(self.cursor + 21, self.cues['stretch'] - 15)
        reference = plate(IDENTITY, RADIUS)[1:3]
        reference.set_z_index(-1)
        self.animate_until(reset,
                           Transform(input_plate, plate(IDENTITY, RADIUS, grid_opacity=0)),
                           Transform(long_arrow, ray(V[:, 0], RADIUS, GOLD)),
                           Transform(short_arrow, ray(V[:, 1], RADIUS, LAVENDER)),
                           FadeIn(reference), FadeOut(angle), FadeOut(guide), FadeOut(output_art), frames=21)
        moving = VGroup(input_plate, long_arrow, short_arrow)
        self.animate_until(self.cues['stretch'], Rotate(moving, -INPUT_ANGLE, about_point=ORIGIN), frames=30)

        self.beat('stretch', 'turn-back',
                  Transform(input_plate, plate(SIGMA @ V.T, RADIUS, grid_opacity=0)),
                  Transform(long_arrow, ray(SIGMA[:, 0], RADIUS, GOLD)),
                  Transform(short_arrow, ray(SIGMA[:, 1], RADIUS, LAVENDER)), frames=36)
        self.beat('turn-back', 'name', Rotate(moving, OUTPUT_ANGLE, about_point=ORIGIN), frames=46)
        rank_one = U @ np.diag([PHI, 0]) @ V.T
        collapsed = plate(rank_one, RADIUS, grid_opacity=0)
        collapsed[0].set_opacity(0)
        self.beat('zero', 'outro-setup', Transform(input_plate, collapsed), FadeOut(reference),
                  Transform(short_arrow, Dot(ORIGIN, radius=.062, color=LAVENDER)), frames=24)
        return moving
