import json
import os
from pathlib import Path

import numpy as np
from manim import (
    Circle, Create, DashedLine, DoubleArrow, DOWN, Ellipse, FadeIn, FadeOut,
    Line, RoundedRectangle, Scene, Text, UP, ValueTracker, VGroup,
    config, linear, register_font, smooth,
)

INK = '#10131C'
SURFACE = '#182033'
BORDER = '#5D6C89'
STICK_FILL = '#202940'
STICK_RIM = '#8596B5'
WHITE = '#F2F4FA'
MUTED = '#A9B6CC'
ANT_SILVER = '#E6ECF8'
GOLD = '#F5BC69'
MINT = '#83F5C8'
SKY = '#79B9FF'
CORAL = '#F28B7D'

config.background_color = INK
config.frame_width = 9.0
config.frame_height = 9.4

FONT_DIR = Path(__file__).resolve().parents[3] / 'assets' / 'fonts' / 'inter-display'

STICK_LEFT = -3.4
STICK_RIGHT = 3.4
STICK_LEN = STICK_RIGHT - STICK_LEFT  # 6.8 units = 100 cm
STICK_Y = -0.45


def cm_to_x(cm):
    return STICK_LEFT + (cm / 100.0) * STICK_LEN


def label(text, position, size, color=WHITE, weight='BOLD'):
    return Text(text, font='Inter Display', weight=weight, font_size=size, color=color).move_to(position)


def make_stick(y=STICK_Y, show_scale=True):
    beam = RoundedRectangle(
        width=STICK_LEN, height=0.22, corner_radius=0.08,
        fill_color=STICK_FILL, fill_opacity=1,
        stroke_color=STICK_RIM, stroke_width=3.2,
    ).move_to([0, y, 0]).set_z_index(2)

    ticks = VGroup()
    for cm in range(0, 101, 10):
        x = cm_to_x(cm)
        tick_h = 0.14 if cm in (0, 50, 100) else 0.08
        ticks.add(Line(
            [x, y - 0.11, 0], [x, y - 0.11 - tick_h, 0],
            color=STICK_RIM if cm in (0, 50, 100) else BORDER,
            stroke_width=2.6 if cm in (0, 50, 100) else 1.8,
        ).set_z_index(2.2))

    left_end = label('0 cm', [STICK_LEFT, y - 0.45, 0], 22, MUTED)
    right_end = label('100 cm', [STICK_RIGHT, y - 0.45, 0], 22, MUTED)
    group = VGroup(beam, ticks, left_end, right_end)

    if show_scale:
        arrow = DoubleArrow(
            [STICK_LEFT, y - 0.88, 0], [STICK_RIGHT, y - 0.88, 0],
            buff=0, color=BORDER, stroke_width=2.5,
            tip_length=0.14, max_tip_length_to_length_ratio=0.25,
        ).set_z_index(1.5)
        scale_lbl = label('1 meter  (100 cm)', [0, y - 1.24, 0], 26, MUTED)
        group.add(arrow, scale_lbl)
    return group


def make_hero_ant(direction=1, color=ANT_SILVER, scale=1.0):
    """Crisp minimalist ant silhouette facing +x (direction=1) or -x (direction=-1)."""
    s = scale
    abdomen = Ellipse(width=0.22 * s, height=0.14 * s, fill_color=color, fill_opacity=1, stroke_width=0).shift([-0.14 * s, 0, 0])
    thorax = Ellipse(width=0.14 * s, height=0.10 * s, fill_color=color, fill_opacity=1, stroke_width=0).shift([0.02 * s, 0, 0])
    head = Circle(radius=0.068 * s, fill_color=color, fill_opacity=1, stroke_width=0).shift([0.14 * s, 0.01 * s, 0])
    ant1 = Line([0.18 * s, 0.04 * s, 0], [0.27 * s, 0.11 * s, 0], color=color, stroke_width=2.4 * s)
    ant2 = Line([0.18 * s, 0.00 * s, 0], [0.27 * s, -0.04 * s, 0], color=color, stroke_width=2.4 * s)
    leg1 = Line([-0.06 * s, -0.02 * s, 0], [-0.11 * s, -0.10 * s, 0], color=color, stroke_width=2.2 * s)
    leg2 = Line([0.02 * s, -0.02 * s, 0], [0.02 * s, -0.10 * s, 0], color=color, stroke_width=2.2 * s)
    leg3 = Line([0.09 * s, -0.02 * s, 0], [0.13 * s, -0.10 * s, 0], color=color, stroke_width=2.2 * s)
    ant = VGroup(abdomen, thorax, head, ant1, ant2, leg1, leg2, leg3).set_z_index(4)
    if direction < 0:
        ant.flip(UP)
    return ant


def make_badge(letter, color, radius=0.23):
    disk = Circle(radius=radius, fill_color=color, fill_opacity=1, stroke_color=WHITE, stroke_width=2.0).set_z_index(6)
    txt = Text(letter, font='Inter Display', weight='BOLD', font_size=26, color=INK).move_to(disk.get_center()).set_z_index(6.5)
    return VGroup(disk, txt)


def make_pill(title_txt, val_txt, pos, val_color=WHITE, width=2.4):
    box = RoundedRectangle(
        width=width, height=0.92, corner_radius=0.18,
        fill_color=SURFACE, fill_opacity=0.95,
        stroke_color=BORDER, stroke_width=2.2,
    ).move_to(pos).set_z_index(3)
    t_lbl = label(title_txt, [pos[0], pos[1] + 0.22, 0], 20, MUTED).set_z_index(3.5)
    v_lbl = label(val_txt, [pos[0], pos[1] - 0.16, 0], 34, val_color).set_z_index(3.5)
    return VGroup(box, t_lbl, v_lbl)


def build_crowd():
    """Deterministic 100-ant initial state with one worst-case ant at 0 cm going right."""
    rng = np.random.default_rng(17)
    pos = np.sort(np.concatenate(([0.0], rng.uniform(2.0, 98.5, size=99))))
    vel = rng.choice([-1.0, 1.0], size=100)
    vel[0] = 1.0
    vel[20:40:2] = 1.0
    vel[21:41:2] = -1.0
    return pos, vel


class AntsOnAStick(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.end = timeline['maxFrames'] + 3
        self.frame = 0

        with register_font(FONT_DIR / 'InterDisplay-Bold.otf'):
            self.opening_crowd()
            self.two_ant_mechanism()
            self.hundred_ant_proof()
        self.wait_to(self.end)

    def wait_to(self, frame):
        if frame > self.frame:
            self.wait((frame - self.frame) / self.fps)
            self.frame = frame

    def play_frames(self, frames, *animations, rate_func=smooth):
        self.play(*animations, run_time=frames / self.fps, rate_func=rate_func)
        self.frame += frames

    def at(self, cue, *animations, frames=16, delay=0, rate_func=smooth):
        start = self.cues[cue] + delay
        self.wait_to(start)
        end = min((frame for frame in self.cues.values() if frame > start), default=self.end)
        self.play_frames(max(1, min(frames, end - self.frame)), *animations, rate_func=rate_func)

    def opening_crowd(self):
        self.stick = make_stick(STICK_Y, show_scale=True)
        self.pos0, self.vel0 = build_crowd()
        self.t_crowd = ValueTracker(0.0)

        self.crowd_dots = VGroup(*[
            Ellipse(width=0.072, height=0.050, fill_color=ANT_SILVER, fill_opacity=1, stroke_width=0)
            .set_z_index(4)
            for _ in range(100)
        ])

        def update_dots(group):
            t = self.t_crowd.get_value()
            xg = self.pos0 + self.vel0 * t
            active = np.sort(xg[(xg >= 0.0) & (xg <= 100.0)])
            for idx, dot in enumerate(group):
                if idx < len(active):
                    dot.move_to([cm_to_x(active[idx]), STICK_Y + 0.145, 0])
                    dot.set_opacity(1.0)
                else:
                    dot.set_opacity(0.0)

        self.crowd_dots.add_updater(update_dots)
        update_dots(self.crowd_dots)

        self.timer_pill = make_pill('TIME', '0.0 s', [-1.85, 2.00, 0], SKY, width=2.5)
        self.count_pill = make_pill('ANTS LEFT', '100', [1.85, 2.00, 0], WHITE, width=2.5)
        self.speed_lbl = label('speed = 1 cm/s', [0, 0.72, 0], 26, MUTED)

        self._last_timer_str = '0.0 s'
        self._last_count_str = '100'
        self._timer_mode = 'time'

        def update_pills(_mob):
            t = self.t_crowd.get_value()
            xg = self.pos0 + self.vel0 * t
            rem = int(np.sum((xg >= 0.0) & (xg <= 100.0)))
            c_str = str(rem)
            if c_str != self._last_count_str:
                self._last_count_str = c_str
                new_lbl = label(c_str, self.count_pill[2].get_center(), 34, MINT if rem == 0 else WHITE).set_z_index(3.5)
                self.count_pill[2].become(new_lbl)

            if self._timer_mode == 'time':
                t_str = f'{min(100.0, t):.1f} s'
                if t_str != self._last_timer_str:
                    self._last_timer_str = t_str
                    new_t = label(t_str, self.timer_pill[2].get_center(), 34, MINT if t >= 100.0 else SKY).set_z_index(3.5)
                    self.timer_pill[2].become(new_t)

        self.timer_pill.add_updater(update_pills)

        self.add(self.stick, self.crowd_dots, self.timer_pill, self.count_pill, self.speed_lbl)

        f_collide = self.cues['collide']
        self.play_frames(f_collide - self.frame, self.t_crowd.animate.set_value(4.5), rate_func=linear)

        spark1 = Circle(radius=0.22, color=GOLD, stroke_width=4.0).move_to([cm_to_x(26.0), STICK_Y + 0.145, 0]).set_z_index(5)
        spark2 = Circle(radius=0.22, color=GOLD, stroke_width=4.0).move_to([cm_to_x(62.0), STICK_Y + 0.145, 0]).set_z_index(5)
        bounce_note = label('collide → bounce back', [0, 1.15, 0], 26, GOLD)
        self.play_frames(
            28,
            self.t_crowd.animate.set_value(7.5),
            FadeIn(bounce_note),
            FadeIn(spark1, scale=0.4),
            FadeIn(spark2, scale=0.4),
            rate_func=linear,
        )
        self.play_frames(
            self.cues['predict'] - self.frame,
            self.t_crowd.animate.set_value(12.0),
            FadeOut(spark1, scale=1.5),
            FadeOut(spark2, scale=1.5),
            rate_func=linear,
        )

        self._timer_mode = 'question'
        q_lbl = label('?', self.timer_pill[2].get_center(), 40, MINT).set_z_index(3.5)
        self.play_frames(18, self.timer_pill[2].animate.become(q_lbl), FadeOut(bounce_note))
        self.play_frames(self.cues['reveal'] - self.frame, self.t_crowd.animate.set_value(20.0), rate_func=linear)

        self._timer_mode = 'answer'
        ans_lbl = label('≤ 100 s', self.timer_pill[2].get_center(), 34, MINT).set_z_index(3.5)
        self.play_frames(14, self.timer_pill[2].animate.become(ans_lbl))
        self._timer_mode = 'time'
        self.play_frames(90, self.t_crowd.animate.set_value(100.2), rate_func=smooth)
        empty_note = label('0 ants left at 100.0 s!', [0, 0.85, 0], 32, MINT)
        self.play_frames(18, FadeIn(empty_note, shift=UP * 0.1))

        self.wait_to(self.cues['two-ants'] - 12)
        self.crowd_dots.clear_updaters()
        self.timer_pill.clear_updaters()
        self.play_frames(
            12,
            FadeOut(self.crowd_dots),
            FadeOut(self.timer_pill),
            FadeOut(self.count_pill),
            FadeOut(self.speed_lbl),
            FadeOut(empty_note),
        )

    def two_ant_mechanism(self):
        stick_two = make_stick(STICK_Y, show_scale=False)
        self.play_frames(14, FadeOut(self.stick), FadeIn(stick_two))
        self.stick = stick_two

        x_left_start, x_right_start = 22.0, 78.0
        ant_l = make_hero_ant(1, ANT_SILVER, scale=1.35).move_to([cm_to_x(x_left_start), STICK_Y + 0.245, 0])
        ant_r = make_hero_ant(-1, ANT_SILVER, scale=1.35).move_to([cm_to_x(x_right_start), STICK_Y + 0.245, 0])

        arr_l = label('1 cm/s →', [cm_to_x(22.0), STICK_Y + 0.72, 0], 24, MUTED)
        arr_r = label('← 1 cm/s', [cm_to_x(78.0), STICK_Y + 0.72, 0], 24, MUTED)
        self.play_frames(20, FadeIn(ant_l), FadeIn(ant_r), FadeIn(arr_l), FadeIn(arr_r))

        meet_frame = self.cues['two-collide'] + 10
        walk_frames = max(16, meet_frame - self.frame)
        self.play_frames(
            walk_frames,
            ant_l.animate.move_to([cm_to_x(48.3), STICK_Y + 0.245, 0]),
            ant_r.animate.move_to([cm_to_x(51.7), STICK_Y + 0.245, 0]),
            FadeOut(arr_l),
            FadeOut(arr_r),
            rate_func=linear,
        )

        bump = Circle(radius=0.35, color=CORAL, stroke_width=4.5).move_to([cm_to_x(50.0), STICK_Y + 0.245, 0]).set_z_index(5)
        bounce_txt = label('Both bounce back!', [0, 1.45, 0], 30, CORAL)
        self.play_frames(10, FadeIn(bump, scale=0.4), FadeIn(bounce_txt))
        ant_l.flip(UP)
        ant_r.flip(UP)
        v_left = Line([cm_to_x(48.3), STICK_Y + 0.62, 0], [cm_to_x(24.0), STICK_Y + 0.62, 0], color=CORAL, stroke_width=3.5)
        v_right = Line([cm_to_x(51.7), STICK_Y + 0.62, 0], [cm_to_x(76.0), STICK_Y + 0.62, 0], color=CORAL, stroke_width=3.5)
        self.play_frames(
            36,
            FadeOut(bump, scale=1.6),
            ant_l.animate.move_to([cm_to_x(24.0), STICK_Y + 0.245, 0]),
            ant_r.animate.move_to([cm_to_x(76.0), STICK_Y + 0.245, 0]),
            Create(v_left),
            Create(v_right),
            rate_func=linear,
        )

        self.at('replay', FadeOut(bounce_txt), FadeOut(v_left), FadeOut(v_right), frames=12)
        ant_l.flip(UP)
        ant_r.flip(UP)
        self.play_frames(
            18,
            ant_l.animate.move_to([cm_to_x(x_left_start), STICK_Y + 0.245, 0]),
            ant_r.animate.move_to([cm_to_x(x_right_start), STICK_Y + 0.245, 0]),
        )

        badge_gold = make_badge('→', GOLD).move_to([cm_to_x(x_left_start), STICK_Y + 0.98, 0])
        badge_mint = make_badge('←', MINT).move_to([cm_to_x(x_right_start), STICK_Y + 0.98, 0])
        tether_g = DashedLine(
            [cm_to_x(x_left_start), STICK_Y + 0.44, 0],
            [cm_to_x(x_left_start), STICK_Y + 0.74, 0],
            color=GOLD, stroke_width=2.5,
        )
        tether_m = DashedLine(
            [cm_to_x(x_right_start), STICK_Y + 0.44, 0],
            [cm_to_x(x_right_start), STICK_Y + 0.74, 0],
            color=MINT, stroke_width=2.5,
        )
        self.at(
            'badges',
            FadeIn(badge_gold, shift=DOWN * 0.15), FadeIn(tether_g),
            FadeIn(badge_mint, shift=DOWN * 0.15), FadeIn(tether_m),
            frames=18,
        )

        swap_start = self.cues['swap']
        approach_frames = max(18, swap_start - self.frame)
        self.play_frames(
            approach_frames,
            ant_l.animate.move_to([cm_to_x(48.3), STICK_Y + 0.245, 0]),
            ant_r.animate.move_to([cm_to_x(51.7), STICK_Y + 0.245, 0]),
            badge_gold.animate.move_to([cm_to_x(48.3), STICK_Y + 0.98, 0]),
            badge_mint.animate.move_to([cm_to_x(51.7), STICK_Y + 0.98, 0]),
            tether_g.animate.move_to([cm_to_x(48.3), STICK_Y + 0.59, 0]),
            tether_m.animate.move_to([cm_to_x(51.7), STICK_Y + 0.59, 0]),
            rate_func=linear,
        )

        swap_ring = Circle(radius=0.34, color=WHITE, stroke_width=4.0).move_to([cm_to_x(50.0), STICK_Y + 0.245, 0]).set_z_index(5)
        swap_lbl = label('Ants bounce · Badges swap!', [0, 2.15, 0], 30, WHITE)
        self.play_frames(10, FadeIn(swap_ring, scale=0.4), FadeIn(swap_lbl))
        ant_l.flip(UP)
        ant_r.flip(UP)

        gold_trail = Line([cm_to_x(22.0), STICK_Y + 1.38, 0], [cm_to_x(92.0), STICK_Y + 1.38, 0], color=GOLD, stroke_width=4.5).set_z_index(3)
        mint_trail = Line([cm_to_x(78.0), STICK_Y + 2.16, 0], [cm_to_x(8.0), STICK_Y + 2.16, 0], color=MINT, stroke_width=4.5).set_z_index(3)

        self.play_frames(
            36,
            FadeOut(swap_ring, scale=1.6),
            ant_l.animate.move_to([cm_to_x(24.0), STICK_Y + 0.245, 0]),
            ant_r.animate.move_to([cm_to_x(76.0), STICK_Y + 0.245, 0]),
            badge_gold.animate.move_to([cm_to_x(76.0), STICK_Y + 0.98, 0]),
            badge_mint.animate.move_to([cm_to_x(24.0), STICK_Y + 0.98, 0]),
            tether_g.animate.move_to([cm_to_x(76.0), STICK_Y + 0.59, 0]),
            tether_m.animate.move_to([cm_to_x(24.0), STICK_Y + 0.59, 0]),
            rate_func=linear,
        )

        gold_note = label('Gold glides straight right →', [0.75, STICK_Y + 1.66, 0], 24, GOLD)
        self.at(
            'gold-straight',
            FadeOut(swap_lbl),
            Create(gold_trail),
            FadeIn(gold_note),
            ant_r.animate.move_to([cm_to_x(92.0), STICK_Y + 0.245, 0]),
            badge_gold.animate.move_to([cm_to_x(92.0), STICK_Y + 0.98, 0]),
            tether_g.animate.move_to([cm_to_x(92.0), STICK_Y + 0.59, 0]),
            frames=24,
        )

        mint_note = label('← Mint glides straight left', [-0.75, STICK_Y + 2.46, 0], 24, MINT)
        self.at(
            'mint-straight',
            Create(mint_trail),
            FadeIn(mint_note),
            ant_l.animate.move_to([cm_to_x(8.0), STICK_Y + 0.245, 0]),
            badge_mint.animate.move_to([cm_to_x(8.0), STICK_Y + 0.98, 0]),
            tether_m.animate.move_to([cm_to_x(8.0), STICK_Y + 0.59, 0]),
            frames=24,
        )

        speed_tag = label('Each badge moves at a steady 1 cm/s', [0, -1.65, 0], 28, MUTED)
        self.play_frames(18, FadeIn(speed_tag))

        self.wait_to(self.cues['bring-back'] - 14)
        self.play_frames(
            14,
            FadeOut(ant_l), FadeOut(ant_r),
            FadeOut(badge_gold), FadeOut(badge_mint),
            FadeOut(tether_g), FadeOut(tether_m),
            FadeOut(gold_trail), FadeOut(mint_trail),
            FadeOut(gold_note), FadeOut(mint_note),
            FadeOut(speed_tag),
        )

    def hundred_ant_proof(self):
        stick_final = make_stick(STICK_Y, show_scale=True)
        self.play_frames(12, FadeOut(self.stick), FadeIn(stick_final))
        self.stick = stick_final

        t_final = ValueTracker(0.0)

        ants = VGroup(*[
            Ellipse(width=0.070, height=0.048, fill_color=ANT_SILVER, fill_opacity=1, stroke_width=0).set_z_index(4)
            for _ in range(100)
        ])
        badges = VGroup(*[
            Circle(
                radius=0.044 if i == 0 else 0.030,
                fill_color=GOLD if self.vel0[i] > 0 else MINT,
                fill_opacity=1.0 if i == 0 else 0.85,
                stroke_color=WHITE if i == 0 else INK,
                stroke_width=1.8 if i == 0 else 0,
            ).set_z_index(6 if i == 0 else 5)
            for i in range(100)
        ])

        def update_ants(group):
            t = t_final.get_value()
            xg = self.pos0 + self.vel0 * t
            active = np.sort(xg[(xg >= 0.0) & (xg <= 100.0)])
            for idx, dot in enumerate(group):
                if idx < len(active):
                    dot.move_to([cm_to_x(active[idx]), STICK_Y + 0.145, 0])
                    dot.set_opacity(1.0)
                else:
                    dot.set_opacity(0.0)

        def update_badges(group):
            t = t_final.get_value()
            xg = self.pos0 + self.vel0 * t
            for idx, b in enumerate(group):
                x = xg[idx]
                if 0.0 <= x <= 100.0:
                    lane_y = STICK_Y + (0.58 if self.vel0[idx] > 0 else 0.88)
                    b.move_to([cm_to_x(x), lane_y, 0])
                    b.set_opacity(1.0 if idx == 0 else 0.85)
                else:
                    b.set_opacity(0.0)

        ants.add_updater(update_ants)
        badges.add_updater(update_badges)
        update_ants(ants)
        update_badges(badges)

        legend_g = label('→ rightward badges', [1.8, STICK_Y + 1.30, 0], 22, GOLD)
        legend_m = label('← leftward badges', [-1.8, STICK_Y + 1.30, 0], 22, MINT)
        timer_pill = make_pill('TIME', '0.0 s', [-1.85, 2.00, 0], SKY, width=2.5)
        count_pill = make_pill('ANTS LEFT', '100', [1.85, 2.00, 0], WHITE, width=2.5)
        self._f_last_t = '0.0 s'
        self._f_last_c = '100'

        def update_final_pills(_mob):
            t = t_final.get_value()
            t_str = f'{min(100.0, t):.1f} s'
            if t_str != self._f_last_t:
                self._f_last_t = t_str
                timer_pill[2].become(label(t_str, timer_pill[2].get_center(), 34, MINT if t >= 100.0 else SKY).set_z_index(3.5))
            xg = self.pos0 + self.vel0 * t
            rem = int(np.sum((xg >= 0.0) & (xg <= 100.0)))
            c_str = str(rem)
            if c_str != self._f_last_c:
                self._f_last_c = c_str
                count_pill[2].become(label(c_str, count_pill[2].get_center(), 34, MINT if rem == 0 else WHITE).set_z_index(3.5))

        timer_pill.add_updater(update_final_pills)

        self.add(ants, badges, legend_g, legend_m, timer_pill, count_pill)
        self.play_frames(18, FadeIn(ants), FadeIn(badges), FadeIn(legend_g), FadeIn(legend_m), FadeIn(timer_pill), FadeIn(count_pill))

        # March smoothly up to swap-all
        self.play_frames(
            max(10, self.cues['swap-all'] - self.frame),
            t_final.animate.set_value(24.0),
            rate_func=linear,
        )

        # Cue swap-all note cleanly above the badge legends
        swap_note = label('collisions only swap badges', [0, 1.24, 0], 24, WHITE)
        self.play_frames(
            20,
            FadeIn(swap_note),
            t_final.animate.set_value(32.0),
            rate_func=linear,
        )
        self.play_frames(
            max(10, self.cues['longest'] - self.frame),
            FadeOut(swap_note),
            t_final.animate.set_value(54.0),
            rate_func=linear,
        )

        # Highlight worst-case 100 cm path & equation
        worst_path = Line([cm_to_x(0.0), STICK_Y + 0.58, 0], [cm_to_x(100.0), STICK_Y + 0.58, 0], color=GOLD, stroke_width=4.0).set_z_index(4.5)
        eq_box = RoundedRectangle(
            width=6.8, height=1.10, corner_radius=0.22,
            fill_color=SURFACE, fill_opacity=0.96, stroke_color=GOLD, stroke_width=2.6,
        ).move_to([0, -2.55, 0]).set_z_index(3)
        eq_txt = label('100 cm  ÷  1 cm/s  =  100 s', [0, -2.55, 0], 38, GOLD).set_z_index(3.5)

        self.play_frames(
            24,
            Create(worst_path),
            FadeIn(eq_box),
            FadeIn(eq_txt),
            t_final.animate.set_value(72.0),
            rate_func=linear,
        )

        finish_frames = max(18, self.cues['all-gone'] + 6 - self.frame)
        self.play_frames(finish_frames, t_final.animate.set_value(100.2), rate_func=linear)
        ants.clear_updaters()
        badges.clear_updaters()
        timer_pill.clear_updaters()
        done_txt = label('All 100 ants gone!', [0, 0.90, 0], 34, MINT)
        self.play_frames(14, FadeOut(legend_g), FadeOut(legend_m), FadeOut(worst_path), FadeIn(done_txt, shift=UP * 0.1))
