import json
import os
from math import cos, pi, sin
from pathlib import Path

import numpy as np
from manim import (
    Annulus, Arc, Circle, Create, DashedVMobject, DoubleArrow, FadeIn, FadeOut,
    LaggedStart, Line, Polygon, ReplacementTransform, RIGHT, Scene,
    Square, Text, Transform, VGroup, config, register_font, smooth,
)

INK = '#10131C'
WHITE = '#F2F4FA'
MUTED = '#A9B6CC'
FRAME = '#78869D'
EARTH_OCEAN = '#192E4F'
EARTH_LAND = '#2A557A'
EARTH_RIM = '#79B9FF'
ROPE_GOLD = '#F5BC69'
GAP_MINT = '#83F5C8'
BALL_ORANGE = '#E87E45'
BALL_SEAM = '#4A210E'
SUN_GOLD = '#FFD875'
SUN_CORE = '#F2A93B'

config.background_color = INK
config.frame_width = 9
config.frame_height = 9.4

CENTER = np.array([0.0, 0.15, 0.0])
R_EARTH = 1.82
R_LIFT = 2.34
GAP = R_LIFT - R_EARTH
FONT_DIR = Path(__file__).resolve().parents[3] / 'assets' / 'fonts' / 'inter-display'


def label(text, position, size, color=WHITE, weight='BOLD'):
    return Text(text, font='Inter Display', weight=weight, font_size=size, color=color).move_to(position)


def make_earth(center=CENTER, radius=R_EARTH):
    ocean = Circle(radius=radius, fill_color=EARTH_OCEAN, fill_opacity=1,
                   stroke_color=EARTH_RIM, stroke_width=4.5).move_to(center).set_z_index(1)
    # Geometric continent patches clipped visually inside Earth's disk
    patch1 = Polygon(
        center + radius * np.array([-0.48, 0.45, 0]),
        center + radius * np.array([-0.10, 0.62, 0]),
        center + radius * np.array([0.12, 0.34, 0]),
        center + radius * np.array([-0.08, 0.06, 0]),
        center + radius * np.array([-0.44, 0.16, 0]),
        fill_color=EARTH_LAND, fill_opacity=0.85, stroke_width=0,
    ).set_z_index(1.2)
    patch2 = Polygon(
        center + radius * np.array([0.22, 0.12, 0]),
        center + radius * np.array([0.62, 0.25, 0]),
        center + radius * np.array([0.68, -0.18, 0]),
        center + radius * np.array([0.36, -0.45, 0]),
        center + radius * np.array([0.14, -0.16, 0]),
        fill_color=EARTH_LAND, fill_opacity=0.85, stroke_width=0,
    ).set_z_index(1.2)
    patch3 = Polygon(
        center + radius * np.array([-0.55, -0.25, 0]),
        center + radius * np.array([-0.22, -0.18, 0]),
        center + radius * np.array([-0.16, -0.60, 0]),
        center + radius * np.array([-0.48, -0.52, 0]),
        fill_color=EARTH_LAND, fill_opacity=0.85, stroke_width=0,
    ).set_z_index(1.2)
    equator = DashedVMobject(
        Line(center + np.array([-radius, 0, 0]), center + np.array([radius, 0, 0]),
             color=EARTH_RIM, stroke_width=2.2),
        num_dashes=16,
    ).set_opacity(0.45).set_z_index(1.4)
    rim = Circle(radius=radius, stroke_color=EARTH_RIM, stroke_width=4.5, fill_opacity=0).move_to(center).set_z_index(2)
    return VGroup(ocean, patch1, patch2, patch3, equator, rim)


def make_basketball(center=CENTER, radius=0.72):
    body = Circle(radius=radius, fill_color=BALL_ORANGE, fill_opacity=1,
                  stroke_color='#FFB07A', stroke_width=3.5).move_to(center).set_z_index(1)
    h_line = Line(center + np.array([-radius, 0, 0]), center + np.array([radius, 0, 0]),
                  color=BALL_SEAM, stroke_width=3.2).set_z_index(1.5)
    v_line = Line(center + np.array([0, -radius, 0]), center + np.array([0, radius, 0]),
                  color=BALL_SEAM, stroke_width=3.2).set_z_index(1.5)
    left_seam = Arc(radius=radius * 0.85, start_angle=-pi * 0.36, angle=pi * 0.72,
                    arc_center=center + np.array([-radius * 0.92, 0, 0]),
                    color=BALL_SEAM, stroke_width=3.2).set_z_index(1.5)
    right_seam = Arc(radius=radius * 0.85, start_angle=pi - pi * 0.36, angle=pi * 0.72,
                     arc_center=center + np.array([radius * 0.92, 0, 0]),
                     color=BALL_SEAM, stroke_width=3.2).set_z_index(1.5)
    return VGroup(body, h_line, v_line, left_seam, right_seam)


def make_sun(center=CENTER, radius=1.10):
    glow = Circle(radius=radius * 1.15, fill_color=SUN_GOLD, fill_opacity=0.14,
                  stroke_width=0).move_to(center).set_z_index(0.5)
    body = Circle(radius=radius, fill_color=SUN_CORE, fill_opacity=1,
                  stroke_color=SUN_GOLD, stroke_width=4.5).move_to(center).set_z_index(1)
    return VGroup(glow, body)


def gap_bracket(center, r_inner, r_outer, angle=0.0, text=None, text_offset=0.58, color=GAP_MINT):
    direction = np.array([cos(angle), sin(angle), 0])
    p1 = center + r_inner * direction
    p2 = center + r_outer * direction
    arrow = DoubleArrow(p1, p2, buff=0, color=color, stroke_width=4.5,
                        tip_length=0.15, max_tip_length_to_length_ratio=0.32).set_z_index(6)
    if text is None:
        return arrow
    mid = (p1 + p2) / 2
    perp = np.array([-direction[1], direction[0], 0])
    txt_pos = mid + direction * text_offset if abs(direction[1]) < 0.5 else mid + perp * text_offset
    return VGroup(arrow, label(text, txt_pos, 40, color).set_z_index(6))


class RopeAroundEarth(Scene):
    def construct(self):
        timeline_path = Path(os.environ['PRODUCIO_TIMELINE'])
        timeline = json.loads(timeline_path.read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.end = timeline['maxFrames'] + 3
        self.frame = 0

        with register_font(FONT_DIR / 'InterDisplay-Bold.otf'):
            self.earth_puzzle()
            self.square_intuition()
            self.circle_proof()
            self.three_scale_comparison()
        self.wait_to(self.end)

    def wait_to(self, frame):
        if frame > self.frame:
            self.wait((frame - self.frame) / self.fps)
            self.frame = frame

    def play_frames(self, frames, *animations):
        self.play(*animations, run_time=frames / self.fps, rate_func=smooth)
        self.frame += frames

    def at(self, cue, *animations, frames=16, delay=0):
        start = self.cues[cue] + delay
        self.wait_to(start)
        end = min((frame for frame in self.cues.values() if frame > start), default=self.end)
        self.play_frames(max(1, min(frames, end - self.frame)), *animations)

    def earth_puzzle(self):
        self.earth = make_earth(CENTER, R_EARTH)
        self.rope = Circle(radius=R_EARTH + 0.03, color=ROPE_GOLD, stroke_width=7).move_to(CENTER).set_z_index(4)
        self.circumference_lbl = label('40,000 km', CENTER + np.array([0, -R_EARTH - 0.58, 0]), 40, ROPE_GOLD).set_z_index(6)
        self.add(self.earth, self.rope, self.circumference_lbl)

        # Splice in +1 m at the top
        splice_angle = 0.24
        splice_arc = Arc(radius=R_EARTH + 0.03, start_angle=pi / 2 - splice_angle / 2,
                         angle=splice_angle, arc_center=CENTER, color=GAP_MINT, stroke_width=10).set_z_index(5)
        splice_lbl = label('+ 1 m', CENTER + np.array([0, R_EARTH + 0.50, 0]), 42, GAP_MINT).set_z_index(6)
        self.at('splice', FadeOut(self.circumference_lbl), Create(splice_arc), FadeIn(splice_lbl), frames=16)

        # Lift rope evenly all the way around
        lifted_rope = Circle(radius=R_LIFT, color=ROPE_GOLD, stroke_width=7).move_to(CENTER).set_z_index(4)
        lifted_splice = Arc(radius=R_LIFT, start_angle=pi / 2 - splice_angle / 2,
                            angle=splice_angle, arc_center=CENTER, color=GAP_MINT, stroke_width=9).set_z_index(5)
        gap_ring = Annulus(inner_radius=R_EARTH, outer_radius=R_LIFT,
                           fill_color=GAP_MINT, fill_opacity=0.14, stroke_width=0).move_to(CENTER).set_z_index(2.5)
        self.at('lift',
                Transform(self.rope, lifted_rope),
                Transform(splice_arc, lifted_splice),
                splice_lbl.animate.move_to(CENTER + np.array([0, R_LIFT + 0.48, 0])),
                FadeIn(gap_ring), frames=22)

        # Prediction question mark on right side
        q_arrow = gap_bracket(CENTER, R_EARTH, R_LIFT, angle=0.0)
        q_mark = label('?', CENTER + np.array([R_LIFT + 0.52, 0, 0]), 76, GAP_MINT).set_z_index(6)
        self.at('predict', FadeOut(splice_lbl), FadeIn(q_arrow), FadeIn(q_mark), frames=16)

        # Reveal: ~16 cm!
        cm_label = label('≈ 16 cm', CENTER + np.array([R_LIFT + 1.05, 0, 0]), 44, GAP_MINT).set_z_index(6)
        self.at('reveal',
                ReplacementTransform(q_mark, cm_label),
                gap_ring.animate.set_fill(opacity=0.22), frames=15)

        # Shrink Earth to a basketball, keeping exact same gap thickness GAP!
        r_ball = 0.72
        ball = make_basketball(CENTER, r_ball)
        ball_rope = Circle(radius=r_ball + GAP, color=ROPE_GOLD, stroke_width=7).move_to(CENTER).set_z_index(4)
        ball_gap = Annulus(inner_radius=r_ball, outer_radius=r_ball + GAP,
                           fill_color=GAP_MINT, fill_opacity=0.22, stroke_width=0).move_to(CENTER).set_z_index(2.5)
        ball_arrow = gap_bracket(CENTER, r_ball, r_ball + GAP, angle=0.0)
        ball_splice = Arc(radius=r_ball + GAP, start_angle=pi / 2 - 0.36, angle=0.72,
                          arc_center=CENTER, color=GAP_MINT, stroke_width=9).set_z_index(5)
        ball_lbl = label('Basketball', CENTER + np.array([0, -(r_ball + GAP) - 0.55, 0]), 38, BALL_ORANGE).set_z_index(6)
        self.at('basketball',
                FadeOut(self.earth, scale=0.38),
                FadeIn(ball, scale=1.35),
                Transform(self.rope, ball_rope),
                Transform(gap_ring, ball_gap),
                Transform(q_arrow, ball_arrow),
                Transform(splice_arc, ball_splice),
                cm_label.animate.move_to(CENTER + np.array([r_ball + GAP + 1.05, 0, 0])),
                FadeIn(ball_lbl), frames=24)
        self.earth_group = VGroup(ball, self.rope, gap_ring, q_arrow, splice_arc, cm_label, ball_lbl)

    def square_intuition(self):
        sq_center = CENTER
        side = 2.70
        half = side / 2
        h = 0.62

        inner_sq = Square(side_length=side, fill_color='#1E2A44', fill_opacity=0.9,
                          stroke_color=EARTH_RIM, stroke_width=4.2).move_to(sq_center).set_z_index(2)
        tight_edges = VGroup(
            Line(sq_center + [-half, half, 0], sq_center + [half, half, 0]),
            Line(sq_center + [half, half, 0], sq_center + [half, -half, 0]),
            Line(sq_center + [half, -half, 0], sq_center + [-half, -half, 0]),
            Line(sq_center + [-half, -half, 0], sq_center + [-half, half, 0]),
        )
        for seg in tight_edges:
            seg.set_color(ROPE_GOLD).set_stroke(width=7).set_z_index(4)

        self.at('square', FadeOut(self.earth_group), FadeIn(inner_sq), FadeIn(tight_edges), frames=16)

        # Push every side outward by h
        shifts = [np.array([0, h, 0]), np.array([h, 0, 0]), np.array([0, -h, 0]), np.array([-h, 0, 0])]
        h_arrows = VGroup(
            DoubleArrow(sq_center + [0, half, 0], sq_center + [0, half + h, 0], buff=0,
                        color=GAP_MINT, stroke_width=4, tip_length=0.14),
            DoubleArrow(sq_center + [half, 0, 0], sq_center + [half + h, 0, 0], buff=0,
                        color=GAP_MINT, stroke_width=4, tip_length=0.14),
        ).set_z_index(5)
        h_lbl = label('h', sq_center + [half + h / 2, 0.28, 0], 36, GAP_MINT).set_z_index(6)

        self.at('push-out',
                *(seg.animate.shift(delta) for seg, delta in zip(tight_edges, shifts)),
                FadeIn(h_arrows), FadeIn(h_lbl), frames=20)

        # Rounding the corners at distance h (quarter-circle arcs)
        corner_centers = [
            sq_center + [half, half, 0],     # top-right: 0 to pi/2
            sq_center + [-half, half, 0],    # top-left: pi/2 to pi
            sq_center + [-half, -half, 0],   # bottom-left: pi to 3pi/2
            sq_center + [half, -half, 0],    # bottom-right: 3pi/2 to 2pi
        ]
        corner_angles = [0.0, pi / 2, pi, 3 * pi / 2]
        corner_arcs = VGroup(*(
            Arc(radius=h, start_angle=ang, angle=pi / 2, arc_center=c,
                color=GAP_MINT, stroke_width=8).set_z_index(5)
            for c, ang in zip(corner_centers, corner_angles)
        ))
        self.at('round-corners', LaggedStart(*(Create(arc) for arc in corner_arcs), lag_ratio=0.15), frames=20)

        # Highlight straight edges: same length
        same_lbl = label('Same straight length', sq_center + [0, -half - h - 0.48, 0], 36, ROPE_GOLD).set_z_index(6)
        self.at('straight-edges',
                *(seg.animate.set_stroke(color=WHITE, width=9) for seg in tight_edges),
                FadeIn(same_lbl), frames=16)

        # Highlight four corners: all extra rope goes here
        extra_lbl = label('Extra 1 m = 4 corners', sq_center + [0, -half - h - 0.48, 0], 36, GAP_MINT).set_z_index(6)
        self.at('four-corners',
                *(seg.animate.set_stroke(color=ROPE_GOLD, width=5, opacity=0.35) for seg in tight_edges),
                inner_sq.animate.set_opacity(0.35),
                FadeOut(same_lbl), FadeIn(extra_lbl),
                *(arc.animate.set_stroke(width=10) for arc in corner_arcs), frames=16)

        # Slide the 4 quarter circles together into the center to make one small circle of radius h!
        target_arcs = VGroup(*(
            Arc(radius=h, start_angle=ang, angle=pi / 2, arc_center=sq_center,
                color=GAP_MINT, stroke_width=9).set_z_index(5)
            for ang in corner_angles
        ))
        self.at('assemble-circle',
                FadeOut(inner_sq), FadeOut(tight_edges), FadeOut(h_arrows), FadeOut(h_lbl), FadeOut(extra_lbl),
                *(Transform(arc, tgt) for arc, tgt in zip(corner_arcs, target_arcs)), frames=22)

        # Scale up assembled small circle cleanly so radius h and 2*pi*h are crystal clear
        scale_factor = 1.65
        radius_line = Line(sq_center, sq_center + [h * scale_factor, 0, 0],
                           color=GAP_MINT, stroke_width=5).set_z_index(6)
        radius_lbl = label('h', sq_center + [h * scale_factor * 0.5, 0.26, 0], 42, GAP_MINT).set_z_index(6)
        circ_lbl = label('2πh = 1 m', sq_center + [0, -h * scale_factor - 0.52, 0], 44, GAP_MINT).set_z_index(6)
        self.at('assemble-circle',
                corner_arcs.animate.scale(scale_factor, about_point=sq_center),
                Create(radius_line), FadeIn(radius_lbl), FadeIn(circ_lbl), delay=24, frames=18)
        self.assembled_group = VGroup(corner_arcs, radius_line, radius_lbl, circ_lbl)

    def circle_proof(self):
        c_pos = np.array([0.0, 0.95, 0.0])
        r_in = 1.48
        h_gap = 0.48
        r_out = r_in + h_gap

        circle_earth = make_earth(c_pos, r_in)
        r_line = Line(c_pos, c_pos + [-r_in * 0.866, -r_in * 0.5, 0],
                      color=EARTH_RIM, stroke_width=5).set_z_index(5)
        r_lbl = label('r', c_pos + [-r_in * 0.46, -r_in * 0.26 + 0.24, 0], 40, EARTH_RIM).set_z_index(6)

        inner_loop = Circle(radius=r_in + 0.02, color=ROPE_GOLD, stroke_width=6).move_to(c_pos).set_z_index(4)
        outer_loop = Circle(radius=r_out, color=GAP_MINT, stroke_width=7).move_to(c_pos).set_z_index(4.5)
        gap_ann = Annulus(inner_radius=r_in, outer_radius=r_out,
                          fill_color=GAP_MINT, fill_opacity=0.16, stroke_width=0).move_to(c_pos).set_z_index(2.5)
        h_line = DoubleArrow(c_pos + [r_in, 0, 0], c_pos + [r_out, 0, 0], buff=0,
                             color=GAP_MINT, stroke_width=4.5, tip_length=0.14).set_z_index(6)
        h_lbl = label('h', c_pos + [r_out + 0.34, 0.0, 0], 42, GAP_MINT).set_z_index(6)

        self.at('back-circle',
                FadeOut(self.assembled_group),
                FadeIn(circle_earth), FadeIn(r_line), FadeIn(r_lbl),
                FadeIn(inner_loop), FadeIn(outer_loop), FadeIn(gap_ann),
                FadeIn(h_line), FadeIn(h_lbl), frames=16)

        # Equation stack neatly centered below the circle
        eq_row1 = VGroup(
            label('2πr', np.zeros(3), 48, ROPE_GOLD),
            label('+', np.zeros(3), 48, WHITE),
            label('2πh', np.zeros(3), 48, GAP_MINT),
            label('=', np.zeros(3), 48, WHITE),
            label('2πr', np.zeros(3), 48, ROPE_GOLD),
            label('+ 1 m', np.zeros(3), 48, WHITE),
        ).arrange(RIGHT, buff=0.22).move_to([0.0, -1.68, 0]).set_z_index(6)

        self.at('two-pi-r',
                inner_loop.animate.set_stroke(width=8),
                FadeIn(eq_row1[0]), FadeIn(eq_row1[4]), frames=15)

        cancel_left = Line(eq_row1[0].get_left() + [-0.06, -0.18, 0],
                           eq_row1[0].get_right() + [0.06, 0.18, 0],
                           color=MUTED, stroke_width=4.5).set_z_index(7)
        cancel_right = Line(eq_row1[4].get_left() + [-0.06, -0.18, 0],
                            eq_row1[4].get_right() + [0.06, 0.18, 0],
                            color=MUTED, stroke_width=4.5).set_z_index(7)

        self.at('two-pi-h',
                FadeIn(eq_row1[1]), FadeIn(eq_row1[2]), FadeIn(eq_row1[3]), FadeIn(eq_row1[5]),
                outer_loop.animate.set_stroke(width=9), frames=16)

        eq_row2 = label('2πh = 1 m', np.array([0.0, -2.55, 0]), 54, GAP_MINT).set_z_index(6)
        eq_row3 = label('h = 1 / 2π ≈ 16 cm', np.array([0.0, -3.40, 0]), 58, GAP_MINT).set_z_index(6)

        self.at('solve-h',
                Create(cancel_left), Create(cancel_right),
                eq_row1[0].animate.set_opacity(0.42), eq_row1[4].animate.set_opacity(0.42),
                FadeIn(eq_row2), frames=18)
        self.at('solve-h', FadeIn(eq_row3), delay=34, frames=16)

        self.circle_group = VGroup(
            circle_earth, r_line, r_lbl, inner_loop, outer_loop, gap_ann,
            h_line, h_lbl, eq_row1, cancel_left, cancel_right, eq_row2, eq_row3,
        )

    def three_scale_comparison(self):
        # All three have the EXACT SAME gap G = 0.36 around them!
        g = 0.36
        y0 = 0.40
        items = [
            ('Basketball', np.array([-3.06, y0, 0]), 0.28, BALL_ORANGE, make_basketball),
            ('Earth', np.array([-0.76, y0, 0]), 0.64, EARTH_RIM, make_earth),
            ('Sun', np.array([2.24, y0, 0]), 1.10, SUN_GOLD, make_sun),
        ]
        objs = VGroup()
        for name, pos, r, col, builder in items:
            body = builder(pos, r)
            ring = Circle(radius=r + g, color=GAP_MINT, stroke_width=4.5).move_to(pos).set_z_index(4)
            ann = Annulus(inner_radius=r, outer_radius=r + g,
                          fill_color=GAP_MINT, fill_opacity=0.28, stroke_width=0).move_to(pos).set_z_index(2.5)
            tick = DoubleArrow(pos + [0, r, 0], pos + [0, r + g, 0], buff=0,
                               color=GAP_MINT, stroke_width=3.5, tip_length=0.10).set_z_index(6)
            name_lbl = label(name, np.array([pos[0], y0 - 2.02, 0]), 34, col).set_z_index(6)
            cm_lbl = label('16 cm', np.array([pos[0], y0 - 2.54, 0]), 36, GAP_MINT).set_z_index(6)
            objs.add(body, ring, ann, tick, name_lbl, cm_lbl)

        self.at('compare-three', FadeOut(self.circle_group), FadeIn(objs), frames=20)
        self.at('outro-move', FadeOut(objs), frames=18)
