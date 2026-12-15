import json
import math
import os
from pathlib import Path

import numpy as np
from manim import (
    Circle, FadeIn, FadeOut, Line, Polygon, Scene, Text, Transform,
    UpdateFromAlphaFunc, VGroup, config, smooth,
)


BACKGROUND = '#0A111B'
SKY = '#73D0FC'
MINT = '#78E4BE'
WARM = '#FFBC77'
DIM = '#304359'
RING_RADIUS = 3.04
CURSOR_RADIUS = 3.74
FULL_RING = tuple(range(1, 14))
EXAMPLE_RING = tuple(range(1, 9))
REBASED_RING = (11, 12, 13, 1, 3, 5, 7, 9)

PALETTE = {
    'on': ('#142F42', SKY, '#E7F5FF'),
    'keep': ('#173A35', MINT, '#E9FFF5'),
    'off': ('#101B29', DIM, '#72879C'),
}
CURSOR_COLORS = {'keep': MINT, 'off': WARM, 'skip': '#9BAFC0'}

config.background_color = BACKGROUND
config.frame_width = 9
config.frame_height = 9


def radial(angle, radius):
    return np.array([radius * math.sin(angle), radius * math.cos(angle), 0.0])


def lamp_positions(numbers, radius=RING_RADIUS):
    return {number: radial(math.tau * index / len(numbers), radius)
            for index, number in enumerate(numbers)}


def label(text, font_size, color):
    return Text(str(text), font='Helvetica Neue', weight='BOLD',
                font_size=font_size, color=color)


def lamp_radius(count):
    if count > 8:
        return .48
    if count > 4:
        return .55
    return .61


def lamp(number, radius, state):
    interior, edge, ink = PALETTE[state]
    glow = Circle(radius=radius * 1.13).set_fill(edge, .07).set_stroke(width=0)
    bezel = Circle(radius=radius).set_fill(interior, 1).set_stroke(edge, width=4.3)
    number_label = label(number, 82 * radius, ink).move_to([0, radius * .065, 0])
    led = Circle(radius=radius * .077).set_fill(edge, 1).set_stroke(width=0)
    led.move_to([0, -radius * .64, 0])
    return VGroup(glow, bezel, number_label, led).set_z_index(2)


def dial():
    bed = Circle(radius=3.48).set_fill('#0C1825', 1).set_stroke('#23364A', width=2.3)
    track = Circle(radius=RING_RADIUS).set_stroke('#39516A', width=3, opacity=.58)
    outer = Circle(radius=3.60).set_stroke('#1B2B3D', width=1.5)
    ticks = VGroup(*(Line(radial(angle, 3.43), radial(angle, 3.47))
                     .set_stroke('#40617C', width=2.1)
                     for angle in np.linspace(0, math.tau, 32, endpoint=False)))
    return VGroup(bed, track, outer, ticks).set_z_index(0)


def cursor(angle, state):
    outward = radial(angle, 1)
    tangent = radial(angle + math.pi / 2, 1)
    center = outward * CURSOR_RADIUS
    return Polygon(center - outward * .09,
                   center + outward * .11 + tangent * .098,
                   center + outward * .11 - tangent * .098).set_fill(CURSOR_COLORS[state], 1) \
        .set_stroke(width=0).set_z_index(5)


class LastLight(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        self.cues = timeline['cues']
        self.captions = timeline['captions']
        self.frame = 0
        self.bed = dial()
        self.readout = None
        self.marker = None
        self.lamps = {}
        self.states = {}
        self.angles = {}
        self.size = 0
        self.add(self.bed)
        self.reset_ring(FULL_RING)
        self.demonstrate_rule()
        self.example()
        self.original_game()
        self.wait_until(self.cues['follow-outro'])
        self.play_frames(14, FadeOut(self.winner_group, scale=.88))
        self.wait_until(timeline['maxFrames'] + 3)

    def wait_until(self, frame):
        if frame > self.frame:
            self.wait((frame - self.frame) / self.fps)
            self.frame = frame

    def play_frames(self, frames, *animations):
        if frames < 2:
            raise ValueError('A light animation needs at least two frames.')
        self.play(*animations, run_time=frames / self.fps, rate_func=smooth)
        self.frame += frames

    def reset_ring(self, numbers, *, frames=0):
        old = self.lamps.values()
        self.angles = {number: math.tau * index / len(numbers)
                       for index, number in enumerate(numbers)}
        self.states = {number: 'on' for number in numbers}
        self.size = lamp_radius(len(numbers))
        self.lamps = {number: lamp(number, self.size, 'on').move_to(point)
                      for number, point in lamp_positions(numbers).items()}
        if not frames:
            self.add(*self.lamps.values())
            return
        self.play_frames(frames, *(FadeOut(light) for light in old),
                         *(FadeIn(light, scale=.86) for light in self.lamps.values()))

    def change_readout(self, text, color):
        new_readout = label(text, 36, color).set_z_index(4)
        animations = [FadeIn(new_readout, shift=np.array([0, -.10, 0]))]
        if self.readout is not None:
            animations.append(FadeOut(self.readout, shift=np.array([0, .10, 0])))
        self.readout = new_readout
        return animations

    def clear_readout(self):
        if self.readout is not None:
            self.remove(self.readout)
            self.readout = None

    def clear_marker(self):
        if self.marker is not None:
            self.remove(self.marker)
            self.marker = None

    def aim(self, number, state):
        angle = self.angles[number]
        if self.marker is None:
            self.marker_angle = angle
            self.marker = cursor(angle, state)
            return FadeIn(self.marker, scale=.7)

        previous_angle = self.marker_angle
        self.marker_angle = angle
        clockwise = (angle - previous_angle) % math.tau
        return UpdateFromAlphaFunc(self.marker, lambda obj, alpha: obj.become(
            cursor(previous_angle + clockwise * alpha, state)))

    def activate(self, number, action, frames, *, highlight=False, readout=None):
        animations = [self.aim(number, action)]
        if readout is not None:
            animations.extend(self.change_readout(readout, CURSOR_COLORS[action]))
        if action == 'off' or highlight:
            state = 'off' if action == 'off' else 'keep'
            light = self.lamps[number]
            target = lamp(number, self.size, state).move_to(light)
            self.states[number] = state
            animations.append(Transform(light, target))
        if action == 'off':
            point = self.lamps[number].get_center()
            flash = Circle(radius=self.size).move_to(point).set_z_index(3)

            def pulse(ring, alpha):
                ring.become(Circle(radius=self.size * (1 + .27 * alpha)).move_to(point)
                            .set_stroke(WARM, width=4, opacity=math.sin(math.pi * alpha)))

            animations.append(UpdateFromAlphaFunc(flash, pulse))
        self.play_frames(frames, *animations)
        if action == 'off':
            self.remove(flash)

    def eliminate(self, numbers, frames):
        for index, number in enumerate(numbers):
            allotted = (round((index + 1) * frames / len(numbers))
                         - round(index * frames / len(numbers)))
            self.activate(number, 'off', allotted)

    def reflow(self, numbers, frames):
        self.clear_marker()
        self.clear_readout()
        fading = [FadeOut(light, scale=.72) for number, light in self.lamps.items()
                  if number not in numbers]
        size = lamp_radius(len(numbers))
        origin = self.angles[numbers[0]]
        # Unwrap the old positions from the next kept light so every clockwise
        # gap closes without any of the surviving lamps crossing one another.
        old_angles = {number: origin + (self.angles[number] - origin) % math.tau
                      for number in numbers}
        end_turn = math.tau if origin else 0
        targets = {number: end_turn + math.tau * index / len(numbers)
                   for index, number in enumerate(numbers)}

        def along_ring(number):
            start = old_angles[number]
            delta = targets[number] - start
            model = lamp(number, self.size, self.states[number])

            def position(light, alpha):
                light.become(model.copy().scale(1 + alpha * (size / self.size - 1))
                             .move_to(radial(start + delta * alpha, RING_RADIUS)))

            return UpdateFromAlphaFunc(self.lamps[number], position)

        self.play_frames(frames, *fading, *(along_ring(number) for number in numbers))
        self.lamps = {number: self.lamps[number] for number in numbers}
        self.angles = {number: angle % math.tau for number, angle in targets.items()}
        self.size = size

    def win(self, number, frames):
        self.clear_marker()
        self.clear_readout()
        winner = self.lamps[number]
        target = lamp(number, 1.10, 'keep')
        outer = Circle(radius=1.46).set_stroke(MINT, width=2, opacity=.22)
        inner = Circle(radius=1.31).set_stroke(MINT, width=2.5, opacity=.42)
        halos = VGroup(outer, inner).set_z_index(1)
        self.play_frames(frames, FadeOut(self.bed), FadeIn(halos, scale=.78),
                         Transform(winner, target),
                         *(FadeOut(light, scale=.7) for item, light in self.lamps.items()
                           if item != number))
        self.lamps = {}
        self.remove(winner, halos)
        self.winner_group = VGroup(halos, winner)
        self.add(self.winner_group)

    def demonstrate_rule(self):
        self.wait_until(self.cues['keep-one'])
        self.activate(1, 'keep', 13, highlight=True, readout='KEEP LIGHT 1')
        self.wait_until(self.cues['off-two'])
        self.activate(2, 'off', 13, readout='SWITCH OFF 2')
        self.wait_until(self.cues['clockwise'])
        self.clear_readout()
        lap_frames = self.cues['wrap'] - self.frame
        for number in range(3, 13):
            self.activate(number, 'keep' if number % 2 else 'off', lap_frames // 10)
        self.wait_until(self.cues['wrap'])
        self.activate(13, 'keep', 15)
        self.activate(1, 'off', 16)
        self.activate(2, 'skip', 15, readout='SKIP LIGHT 2')
        self.wait_until(self.cues['predict'])
        self.clear_marker()
        self.clear_readout()
        self.reset_ring(FULL_RING, frames=16)

    def example(self):
        self.wait_until(self.cues['eight'] - 23)
        self.reset_ring(EXAMPLE_RING, frames=19)
        self.wait_until(self.cues['even'])
        self.activate(1, 'keep', 11, highlight=True)
        self.eliminate((2, 4, 6, 8), self.cues['four'] - self.frame - 8)
        self.wait_until(self.cues['return-one'])
        self.activate(1, 'keep', 14, readout='KEEP 1 AGAIN')
        self.wait_until(self.frame + 32)
        self.reflow((1, 3, 5, 7), frames=18)
        self.wait_until(self.cues['halve-two'])
        self.eliminate((3, 7), 24)
        self.reflow((1, 5), frames=19)
        self.wait_until(self.cues['halve-one'])
        self.eliminate((5,), 14)
        self.win(1, frames=24)

    def original_game(self):
        self.wait_until(self.cues['thirteen'])
        self.add(self.bed)
        self.play_frames(16, FadeIn(self.bed), FadeOut(self.winner_group, scale=.88))
        self.reset_ring(FULL_RING, frames=16)
        self.wait_until(self.cues['trim'])
        self.activate(1, 'keep', 13)
        numbers = (2, 4, 6, 8, 10)
        names = {'two': 2, 'four': 4, 'six': 6, 'eight': 8, 'ten': 10}
        word_frames = {names[word['text'].strip(',.')]: word['from']
                       for caption in self.captions
                       if self.cues['five-switches'] <= caption['from'] < self.cues['next-eleven']
                       for line in caption['lines'] for word in line
                       if word['text'].strip(',.') in names}
        for index, number in enumerate(numbers):
            self.wait_until(word_frames.get(number, self.cues['five-switches'] + 18 * index) - 2)
            self.activate(number, 'off', 11)
        self.wait_until(self.cues['next-eleven'])
        self.activate(11, 'keep', 14, highlight=True, readout='KEEP 11 NEXT')
        self.wait_until(self.cues['close-gaps'])
        self.reflow(REBASED_RING, frames=33)
        self.activate(11, 'keep', 14)
        self.wait_until(self.cues['prove-winner'])
        self.eliminate((12, 1, 5, 9), 24)
        self.reflow((11, 13, 3, 7), frames=13)
        self.activate(11, 'keep', 8)
        self.eliminate((13, 7), 16)
        self.reflow((11, 3), frames=12)
        self.activate(11, 'keep', 6)
        self.eliminate((3,), 8)
        self.win(11, frames=16)
