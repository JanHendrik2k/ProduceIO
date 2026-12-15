import json
import os
from pathlib import Path

from manim import (
    Circle, DOWN, FadeIn, FadeOut, RoundedRectangle, Scene, SurroundingRectangle,
    Text, UP, VGroup, config, linear, register_font, smooth,
)

INK = '#10131C'
SURFACE = '#182033'
SURFACE_ALT = '#202940'
BORDER = '#5D6C89'
WHITE = '#F2F4FA'
MUTED = '#A9B6CC'
GOLD = '#F5BC69'
MINT = '#83F5C8'
SKY = '#79B9FF'
CORAL = '#F28B7D'

config.background_color = INK
config.frame_width = 9.0
config.frame_height = 9.4

FONT_DIR = Path(__file__).resolve().parents[3] / 'assets' / 'fonts' / 'inter-display'
SQUARES = {k * k for k in range(1, 11)}


def label(text, position, size, color=WHITE, weight='BOLD'):
    return Text(text, font='Inter Display', weight=weight, font_size=size, color=color).move_to(position)


def make_pill(title_txt, val_txt, pos, val_color=WHITE, width=3.1, height=0.92, val_size=34):
    box = RoundedRectangle(
        width=width, height=height, corner_radius=0.18,
        fill_color=SURFACE, fill_opacity=0.96,
        stroke_color=BORDER, stroke_width=2.2,
    ).move_to(pos).set_z_index(3)
    t_lbl = label(title_txt, [pos[0], pos[1] + 0.22, 0], 19, MUTED).set_z_index(3.5)
    v_lbl = label(val_txt, [pos[0], pos[1] - 0.16, 0], val_size, val_color).set_z_index(3.5)
    return VGroup(box, t_lbl, v_lbl)


def update_pill_value(pill, val_txt, val_color=WHITE, val_size=34):
    pos = pill[2].get_center()
    pill[2].become(label(val_txt, pos, val_size, val_color).set_z_index(3.5))


def make_banner(text, pos, color, width=6.9, height=0.78, font_size=27):
    box = RoundedRectangle(
        width=width, height=height, corner_radius=0.18,
        fill_color=SURFACE, fill_opacity=0.96,
        stroke_color=color, stroke_width=2.6,
    ).move_to(pos).set_z_index(3)
    txt = label(text, pos, font_size, color).set_z_index(3.5)
    return VGroup(box, txt)


def make_locker_cell(number, center, size=0.58):
    box = RoundedRectangle(
        width=size, height=size, corner_radius=0.10,
        fill_color=SURFACE, fill_opacity=1.0,
        stroke_color=BORDER, stroke_width=1.8,
    ).move_to(center).set_z_index(2)
    num = label(str(number), center, 17, MUTED).set_z_index(2.5)
    return VGroup(box, num)


def set_cell_open(cell, is_open, highlight=None):
    box, num = cell[0], cell[1]
    if is_open:
        box.set_fill(MINT, opacity=1.0)
        box.set_stroke(highlight or WHITE, width=2.6 if highlight else 1.8)
        num.set_color(INK)
    else:
        box.set_fill(SURFACE, opacity=1.0)
        box.set_stroke(highlight or BORDER, width=2.6 if highlight else 1.6)
        num.set_color(MUTED)


def make_locker_grid(center_y=-0.15, step=0.68, cell_size=0.58):
    cells = []
    start_x = -4.5 * step
    start_y = center_y + 4.5 * step
    for idx in range(100):
        row, col = divmod(idx, 10)
        pos = [start_x + col * step, start_y - row * step, 0]
        cells.append(make_locker_cell(idx + 1, pos, size=cell_size))
    return VGroup(*cells)


def layout_tile_positions(rows, cols, center, step_x, step_y):
    ox = center[0] - (cols - 1) * step_x / 2.0
    oy = center[1] + (rows - 1) * step_y / 2.0
    return [[ox + c * step_x, oy - r * step_y, 0] for r in range(rows) for c in range(cols)]


def make_tiles(count, rows, cols, center, step, tile_size, color=SKY):
    positions = layout_tile_positions(rows, cols, center, step, step)
    tiles = []
    for pos in positions[:count]:
        sq = RoundedRectangle(
            width=tile_size, height=tile_size, corner_radius=0.07,
            fill_color=color, fill_opacity=0.92,
            stroke_color=WHITE, stroke_width=1.8,
        ).move_to(pos).set_z_index(3)
        tiles.append(sq)
    return VGroup(*tiles)


def make_factor_chip(text, pos, color, width=1.65, height=0.68, font_size=26):
    box = RoundedRectangle(
        width=width, height=height, corner_radius=0.16,
        fill_color=SURFACE_ALT, fill_opacity=0.96,
        stroke_color=color, stroke_width=2.4,
    ).move_to(pos).set_z_index(3)
    txt = label(text, pos, font_size, color).set_z_index(3.5)
    return VGroup(box, txt)


class HundredLockers(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.end = timeline['maxFrames'] + 3
        self.frame = 0

        with register_font(FONT_DIR / 'InterDisplay-Bold.otf'):
            self.hallway_opening()
            self.single_locker_parity()
            self.locker_twelve_rectangles()
            self.locker_sixteen_square()
            self.hallway_summary()
        self.wait_to(self.end)

    def wait_to(self, frame):
        if frame > self.frame:
            self.wait((frame - self.frame) / self.fps)
            self.frame = frame

    def play_frames(self, frames, *animations, rate_func=smooth):
        frames = max(1, int(frames))
        self.play(*animations, run_time=frames / self.fps, rate_func=rate_func)
        self.frame += frames

    def animate_grid_sweep(self, grid, states, student, color, total_frames, open_pill):
        """Animate toggling multiples of `student` smoothly in waves across the grid."""
        targets = list(range(student, 101, student))
        # Order batches sequentially along the hallway
        batch_count = min(len(targets), 10)
        chunk_size = max(1, (len(targets) + batch_count - 1) // batch_count)
        batches = [targets[i:i + chunk_size] for i in range(0, len(targets), chunk_size)]
        per_batch = max(2, total_frames // len(batches))
        for batch in batches:
            anims = []
            for num in batch:
                states[num] = not states[num]
                cell = grid[num - 1]
                target_cell = cell.copy()
                set_cell_open(target_cell, states[num], highlight=color)
                anims.append(cell.animate.become(target_cell))
            open_count = sum(1 for k in range(1, 101) if states[k])
            update_pill_value(open_pill, str(open_count), MINT if open_count == 10 else WHITE)
            self.play_frames(per_batch, *anims, rate_func=linear)
        # Clear sweep ring color back to clean resting border
        rest_anims = []
        for num in targets:
            cell = grid[num - 1]
            rest = cell.copy()
            set_cell_open(rest, states[num], highlight=None)
            rest_anims.append(cell.animate.become(rest))
        if rest_anims:
            self.play_frames(6, *rest_anims)

    def hallway_opening(self):
        self.grid = make_locker_grid(center_y=-0.15, step=0.68, cell_size=0.58)
        self.states = {i: False for i in range(1, 101)}
        self.student_pill = make_pill('STUDENT', '0', [-1.85, 3.85, 0], MUTED, width=3.1)
        self.open_pill = make_pill('OPEN LOCKERS', '0', [1.85, 3.85, 0], WHITE, width=3.1)

        self.add(self.grid, self.student_pill, self.open_pill)
        self.play_frames(18, FadeIn(self.grid, scale=0.97), FadeIn(self.student_pill), FadeIn(self.open_pill))

        # Student 1 opens all 100
        self.wait_to(self.cues['s1'])
        update_pill_value(self.student_pill, '1', SKY)
        self.animate_grid_sweep(self.grid, self.states, 1, SKY, 72, self.open_pill)

        # Student 2 flips evens
        self.wait_to(self.cues['s2'])
        update_pill_value(self.student_pill, '2', GOLD)
        self.animate_grid_sweep(self.grid, self.states, 2, GOLD, 78, self.open_pill)

        # Student 3 flips thirds
        self.wait_to(self.cues['s3'])
        update_pill_value(self.student_pill, '3', CORAL)
        self.animate_grid_sweep(self.grid, self.states, 3, CORAL, 72, self.open_pill)

        # Tease remaining students toward 100
        if self.cues['predict'] - self.frame > 24:
            self.wait_to(self.cues['predict'] - 24)
        update_pill_value(self.student_pill, '1 → 100', GOLD, val_size=30)
        update_pill_value(self.open_pill, '?', MINT, val_size=38)
        self.play_frames(16, self.open_pill[2].animate.scale(1.12))
        self.play_frames(8, self.open_pill[2].animate.scale(1 / 1.12))

        # Hold cleanly through prediction pause and Soft Pop until reveal
        self.wait_to(self.cues['reveal'])
        update_pill_value(self.student_pill, '4 → 100', SKY, val_size=30)

        # Fast-forward students 4..100 in crisp waves settling on the 10 squares
        for student in range(4, 101):
            for num in range(student, 101, student):
                self.states[num] = not self.states[num]

        # Intermediate visual ripple before landing on exact squares
        ripple = []
        for idx, cell in enumerate(self.grid, start=1):
            target = cell.copy()
            set_cell_open(target, self.states[idx], highlight=MINT if idx in SQUARES else None)
            ripple.append(cell.animate.become(target))
        update_pill_value(self.student_pill, 'ALL 100', MINT, val_size=30)
        update_pill_value(self.open_pill, '10', MINT, val_size=36)
        self.play_frames(22, *ripple, rate_func=smooth)

        # Highlight the 10 perfect squares with gold rings and list banner
        self.wait_to(self.cues['squares'])
        rings = VGroup(*[
            SurroundingRectangle(self.grid[n - 1], color=GOLD, buff=0.04, corner_radius=0.11, stroke_width=3.2)
            .set_z_index(4)
            for n in sorted(SQUARES)
        ])
        sq_banner = make_banner('1, 4, 9, 16, 25, 36, 49, 64, 81, 100', [0, -4.05, 0], MINT, width=7.5, font_size=26)
        self.play_frames(24, FadeIn(rings, scale=0.92), FadeIn(sq_banner, shift=UP * 0.12))

        self.wait_to(self.cues['one-locker'] - 14)
        self.play_frames(
            14,
            FadeOut(self.grid), FadeOut(self.student_pill), FadeOut(self.open_pill),
            FadeOut(rings), FadeOut(sq_banner),
        )

    def single_locker_parity(self):
        card_box = RoundedRectangle(
            width=3.1, height=3.1, corner_radius=0.28,
            fill_color=SURFACE, fill_opacity=1.0,
            stroke_color=BORDER, stroke_width=3.6,
        ).move_to([0, 0.85, 0]).set_z_index(2)
        card_title = label('ONE LOCKER', [0, 1.85, 0], 22, MUTED).set_z_index(2.5)
        card_state = label('CLOSED', [0, 0.72, 0], 44, CORAL).set_z_index(2.5)
        card = VGroup(card_box, card_title, card_state)

        flips_pill = make_pill('FLIPS', '0', [0, -1.45, 0], WHITE, width=3.2, height=0.98, val_size=38)
        self.play_frames(18, FadeIn(card, scale=0.92), FadeIn(flips_pill))

        def flip_card(count, is_open):
            next_box = card_box.copy()
            next_title = card_title.copy()
            next_state = label('OPEN' if is_open else 'CLOSED', [0, 0.72, 0], 46, INK if is_open else CORAL).set_z_index(2.5)
            if is_open:
                next_box.set_fill(MINT, opacity=1.0).set_stroke(WHITE, width=3.6)
                next_title.set_color(INK)
            else:
                next_box.set_fill(SURFACE, opacity=1.0).set_stroke(CORAL, width=3.6)
                next_title.set_color(MUTED)
            self.play_frames(8, card.animate.stretch(0.12, 0))
            card[0].become(next_box).stretch(0.12, 0)
            card[1].become(next_title).stretch(0.12, 0)
            card[2].become(next_state).stretch(0.12, 0)
            update_pill_value(flips_pill, str(count), MINT if is_open else CORAL, val_size=38)
            self.play_frames(10, card.animate.stretch(1 / 0.12, 0))

        self.wait_to(self.cues['flip-one'])
        flip_card(1, True)

        self.wait_to(self.cues['flip-two'])
        flip_card(2, False)

        # Quick 3rd flip to reinforce odd -> open before odd-rule cue
        if self.cues['odd-rule'] - self.frame > 28:
            self.wait_to(self.frame + 10)
            flip_card(3, True)

        self.wait_to(self.cues['odd-rule'])
        odd_chip = make_factor_chip('ODD flips → OPEN', [-1.85, -2.95, 0], MINT, width=3.35, height=0.82, font_size=24)
        even_chip = make_factor_chip('EVEN flips → CLOSED', [1.85, -2.95, 0], CORAL, width=3.35, height=0.82, font_size=24)
        self.play_frames(18, FadeIn(odd_chip, shift=UP * 0.1), FadeIn(even_chip, shift=UP * 0.1))

        self.wait_to(self.cues['twelve'] - 14)
        self.play_frames(14, FadeOut(card), FadeOut(flips_pill), FadeOut(odd_chip), FadeOut(even_chip))

    def tile_rearrange_anims(self, tiles, rows, cols, center, step, tile_size, color):
        positions = layout_tile_positions(rows, cols, center, step, step)
        anims = []
        for tile, pos in zip(tiles, positions):
            target = RoundedRectangle(
                width=tile_size, height=tile_size, corner_radius=min(0.08, tile_size * 0.16),
                fill_color=color, fill_opacity=0.94,
                stroke_color=WHITE, stroke_width=2.0,
            ).move_to(pos).set_z_index(3)
            anims.append(tile.animate.become(target))
        return anims

    def locker_twelve_rectangles(self):
        hdr_locker = make_pill('LOCKER', '12', [-1.85, 3.65, 0], SKY, width=3.1, val_size=36)
        hdr_flips = make_pill('FLIPS', '0', [1.85, 3.65, 0], WHITE, width=3.1, val_size=36)
        tiles = make_tiles(12, 3, 4, [0, 1.05, 0], step=0.66, tile_size=0.56, color=SKY)
        dim_lbl = label('12 unit tiles', [0, -0.50, 0], 26, MUTED)

        self.play_frames(18, FadeIn(hdr_locker), FadeIn(hdr_flips), FadeIn(tiles, scale=0.92), FadeIn(dim_lbl))

        # 1 x 12
        self.wait_to(self.cues['rect-1'])
        chip1 = make_factor_chip('1 & 12', [-2.35, -1.75, 0], GOLD, width=2.05)
        update_pill_value(hdr_flips, '2', GOLD, val_size=36)
        self.play_frames(
            24,
            *self.tile_rearrange_anims(tiles, 1, 12, [0, 1.05, 0], step=0.60, tile_size=0.52, color=GOLD),
            dim_lbl.animate.become(label('1 × 12  rectangle', [0, -0.50, 0], 28, GOLD)),
            FadeIn(chip1, scale=0.9),
        )

        # 2 x 6
        self.wait_to(self.cues['rect-2'])
        chip2 = make_factor_chip('2 & 6', [0.0, -1.75, 0], SKY, width=2.05)
        update_pill_value(hdr_flips, '4', SKY, val_size=36)
        self.play_frames(
            24,
            *self.tile_rearrange_anims(tiles, 2, 6, [0, 1.05, 0], step=0.66, tile_size=0.56, color=SKY),
            dim_lbl.animate.become(label('2 × 6  rectangle', [0, -0.50, 0], 28, SKY)),
            FadeIn(chip2, scale=0.9),
        )

        # 3 x 4
        self.wait_to(self.cues['rect-3'])
        chip3 = make_factor_chip('3 & 4', [2.35, -1.75, 0], GOLD, width=2.05)
        update_pill_value(hdr_flips, '6 (EVEN)', CORAL, val_size=32)
        self.play_frames(
            26,
            *self.tile_rearrange_anims(tiles, 3, 4, [0, 1.05, 0], step=0.72, tile_size=0.62, color=GOLD),
            dim_lbl.animate.become(label('3 × 4  rectangle', [0, -0.50, 0], 28, GOLD)),
            FadeIn(chip3, scale=0.9),
        )

        self.wait_to(self.cues['twelve-closed'])
        verdict = make_banner('6 flips (EVEN)  →  Locker 12 CLOSED', [0, -3.15, 0], CORAL, width=6.9, font_size=27)
        self.play_frames(18, FadeIn(verdict, shift=UP * 0.12))

        self.wait_to(self.cues['sixteen'] - 14)
        self.play_frames(
            14,
            FadeOut(hdr_locker), FadeOut(hdr_flips), FadeOut(tiles), FadeOut(dim_lbl),
            FadeOut(chip1), FadeOut(chip2), FadeOut(chip3), FadeOut(verdict),
        )

    def locker_sixteen_square(self):
        hdr_locker = make_pill('LOCKER', '16', [-1.85, 3.65, 0], MINT, width=3.1, val_size=36)
        hdr_flips = make_pill('FLIPS', '0', [1.85, 3.65, 0], WHITE, width=3.1, val_size=36)
        tiles = make_tiles(16, 2, 8, [0, 1.05, 0], step=0.64, tile_size=0.54, color=SKY)
        dim_lbl = label('16 unit tiles', [0, -0.55, 0], 26, MUTED)

        self.play_frames(18, FadeIn(hdr_locker), FadeIn(hdr_flips), FadeIn(tiles, scale=0.92), FadeIn(dim_lbl))

        # 1 x 16
        self.wait_to(self.cues['sq-1'])
        chip1 = make_factor_chip('1 & 16', [-2.35, -1.80, 0], GOLD, width=2.05)
        update_pill_value(hdr_flips, '2', GOLD, val_size=36)
        self.play_frames(
            24,
            *self.tile_rearrange_anims(tiles, 1, 16, [0, 1.05, 0], step=0.46, tile_size=0.40, color=GOLD),
            dim_lbl.animate.become(label('1 × 16  rectangle', [0, -0.55, 0], 28, GOLD)),
            FadeIn(chip1, scale=0.9),
        )

        # 2 x 8
        self.wait_to(self.cues['sq-2'])
        chip2 = make_factor_chip('2 & 8', [0.0, -1.80, 0], SKY, width=2.05)
        update_pill_value(hdr_flips, '4', SKY, val_size=36)
        self.play_frames(
            22,
            *self.tile_rearrange_anims(tiles, 2, 8, [0, 1.05, 0], step=0.66, tile_size=0.56, color=SKY),
            dim_lbl.animate.become(label('2 × 8  rectangle', [0, -0.55, 0], 28, SKY)),
            FadeIn(chip2, scale=0.9),
        )

        # 4 x 4 SQUARE!
        self.wait_to(self.cues['sq-4'])
        sq_target_tiles = make_tiles(16, 4, 4, [0, 1.15, 0], step=0.72, tile_size=0.62, color=MINT)
        sq_ring = SurroundingRectangle(sq_target_tiles, color=GOLD, buff=0.12, corner_radius=0.14, stroke_width=3.6).set_z_index(4)
        self.play_frames(
            24,
            *self.tile_rearrange_anims(tiles, 4, 4, [0, 1.15, 0], step=0.72, tile_size=0.62, color=MINT),
            dim_lbl.animate.become(label('4 × 4  SQUARE!', [0, -0.68, 0], 32, MINT)),
            FadeIn(sq_ring),
        )

        # 4 pairs with itself -> lone chip {4} -> +1 flip = 5 (ODD)
        self.wait_to(self.cues['self-pair'])
        pair_chip = make_factor_chip('4 & 4', [2.35, -1.80, 0], GOLD, width=2.05)
        lone_chip = make_factor_chip('only 4  (+1)', [2.35, -1.80, 0], MINT, width=2.25)
        self.play_frames(14, FadeIn(pair_chip, scale=0.9))
        self.play_frames(22, pair_chip.animate.become(lone_chip))
        update_pill_value(hdr_flips, '5 (ODD)', MINT, val_size=34)

        self.wait_to(self.cues['sixteen-open'])
        verdict = make_banner('5 flips (ODD)  →  Locker 16 OPEN!', [0, -3.15, 0], MINT, width=6.9, font_size=28)
        self.play_frames(18, FadeIn(verdict, shift=UP * 0.12))

        self.wait_to(self.cues['generalize'] - 14)
        self.play_frames(
            14,
            FadeOut(hdr_locker), FadeOut(hdr_flips), FadeOut(tiles), FadeOut(sq_ring),
            FadeOut(dim_lbl), FadeOut(chip1), FadeOut(chip2), FadeOut(pair_chip), FadeOut(verdict),
        )

    def hallway_summary(self):
        final_grid = make_locker_grid(center_y=-0.15, step=0.68, cell_size=0.58)
        for idx, cell in enumerate(final_grid, start=1):
            set_cell_open(cell, idx in SQUARES, highlight=None)

        non_sq = make_pill('NON-SQUARES (90)', 'EVEN → CLOSED', [-1.85, 3.85, 0], CORAL, width=3.35, val_size=24)
        sq_pill = make_pill('SQUARES (10)', 'ODD → OPEN', [1.85, 3.85, 0], MINT, width=3.35, val_size=24)
        self.play_frames(22, FadeIn(final_grid, scale=0.96), FadeIn(non_sq), FadeIn(sq_pill))

        self.wait_to(self.cues['ten-open'])
        rings = VGroup(*[
            SurroundingRectangle(final_grid[n - 1], color=GOLD, buff=0.04, corner_radius=0.11, stroke_width=3.2)
            .set_z_index(4)
            for n in sorted(SQUARES)
        ])
        out_banner = make_banner('10 open lockers out of 100', [0, -4.05, 0], MINT, width=6.4, font_size=29)
        self.play_frames(22, FadeIn(rings, scale=0.92), FadeIn(out_banner, shift=UP * 0.12))
