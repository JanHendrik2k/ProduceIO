import json
import math
import os
from dataclasses import dataclass, fields, replace
from functools import lru_cache
from pathlib import Path

import numpy as np
from manim import Arc, Circle, Dot, Line, Polygon, Scene, UpdateFromAlphaFunc, VGroup, config, linear


BACKGROUND = '#0A0D12'
BLUE = '#78CAFF'
GOLD = '#FFD17A'
RADIUS = 1.18
TAU = math.tau

config.background_color = BACKGROUND
config.frame_width = 9.2
config.frame_height = 8.2


def direction(angle):
    return np.array([math.cos(angle), math.sin(angle), 0.0])


def arrow(start, tip, color, opacity, *, width, head):
    axis = (tip - start) / np.linalg.norm(tip - start)
    normal = np.array([-axis[1], axis[0], 0.0])
    base = tip - head * axis
    stem = Line(start, base + axis * head * .17, stroke_color=color,
                stroke_opacity=opacity, stroke_width=width)
    point = Polygon(tip, base + normal * head * .55, base - normal * head * .55,
                    stroke_width=0, fill_color=color, fill_opacity=opacity)
    return VGroup(stem, point)


@lru_cache(maxsize=2)
def coin_face(rolling):
    body, edge, inset, tick = (
        ('#38281B', '#B8874D', '#5D442D', '#8C683F') if rolling else
        ('#162436', '#637F9E', '#2B4159', '#48627D')
    )
    face = Circle(radius=RADIUS, stroke_color=edge, stroke_width=4.2,
                  fill_color=body, fill_opacity=1)
    inner = Circle(radius=RADIUS - .175, stroke_color=inset, stroke_width=1.8)
    ridges = VGroup()
    for index in range(32):
        ray = direction(index * TAU / 32)
        ridges.add(Line((RADIUS - .115) * ray, (RADIUS - .065) * ray,
                        stroke_color=tick, stroke_width=1.4))
    return VGroup(face, inner, ridges)


@lru_cache(maxsize=1)
def orbit_guide():
    return VGroup(*(
        Arc(radius=2 * RADIUS, start_angle=index * TAU / 64, angle=TAU / 150,
            stroke_color='#627A96', stroke_width=2.5)
        for index in range(64)
    ))


def swept_rim(center, start_angle, angle, color, opacity):
    return Arc(radius=RADIUS, start_angle=start_angle, angle=max(1e-5, angle),
               arc_center=center, stroke_color=color, stroke_width=8,
               stroke_opacity=opacity)


@dataclass(frozen=True)
class View:
    angle: float = 0
    offset_x: float = -RADIUS
    orbit: float = 0
    gold: float = 1
    blue: float = 0
    contact: float = 0
    rim_angle: float = 0
    rim_opacity: float = 0


def frame_art(view):
    fixed = np.array([view.offset_x, 0.0, 0.0])
    ray = direction(view.angle)
    rolling = fixed + 2 * RADIUS * ray
    contact = fixed + RADIUS * ray
    gold_direction = direction(math.pi + 2 * view.angle)

    art = VGroup()
    if view.orbit:
        art.add(orbit_guide().copy().shift(fixed).set_stroke(opacity=view.orbit))
    art.add(coin_face(False).copy().shift(fixed))
    art.add(coin_face(True).copy().rotate(2 * view.angle, about_point=np.zeros(3)).shift(rolling))
    if view.rim_opacity and view.rim_angle:
        # The gold arc lies on the part of the moving rim that has already touched.
        art.add(swept_rim(fixed, 0, view.rim_angle, BLUE, view.rim_opacity))
        art.add(swept_rim(rolling, math.pi + view.angle, view.rim_angle, GOLD, view.rim_opacity))

    if view.blue:
        art.add(arrow(contact + .105 * ray, fixed + .27 * ray, BLUE, view.blue,
                      width=6, head=.23))
    art.add(arrow(rolling - .46 * gold_direction, rolling + .85 * gold_direction,
                  GOLD, view.gold, width=8, head=.32))
    art.add(Dot(fixed, radius=.045, color='#8EA9C4'))
    if view.contact:
        art.add(Dot(contact, radius=.055, color='#F6F8FC', fill_opacity=view.contact))
    return art


class RollingCoins(Scene):
    def construct(self):
        timeline = json.loads(Path(os.environ['PRODUCIO_TIMELINE']).read_text(encoding='utf-8'))
        self.fps = timeline['fps']
        c = timeline['cues']
        self.frame = 0
        self.view = View()
        self.art = frame_art(self.view)
        self.add(self.art)

        self.at(c['roll'], c['roll'] + 20, offset_x=0, orbit=.66)
        self.at(c['move-first'], c['half'], angle=math.pi)
        self.at(c['second'], min(c['second'] + 60, c['two'] - 10), angle=TAU)

        self.at(c['reference'], c['reference'] + 17, blue=1, gold=.27)
        self.rebase_angle()
        self.at(c['reference-roll'], c['compare'] - 12, angle=TAU)
        self.at(c['compare'], min(c['compare'] + 17, c['rims']), gold=1, contact=1)

        self.rebase_angle()
        self.view = replace(self.view, rim_opacity=1)
        self.at(c['rims'], c['rim-full'], angle=TAU, rim_angle=TAU)
        self.wait_to(c['add'] - 12)
        self.at(c['add'] - 12, c['add'], rim_opacity=0, contact=0)
        self.rebase_angle()
        self.at(c['add'], min(c['add'] + 156, c['result'] - 12), angle=TAU)
        self.at(c['result'], c['result'] + 18, offset_x=-RADIUS, orbit=0)
        self.wait_to(timeline['maxFrames'] + 3)

    def wait_to(self, frame):
        if frame > self.frame:
            self.wait((frame - self.frame) / self.fps)
            self.frame = frame

    def rebase_angle(self):
        # Completed revolutions have identical geometry at zero and at a full turn.
        self.view = replace(self.view, angle=0, rim_angle=0)

    def at(self, start, end, **updates):
        self.wait_to(start)
        if end <= self.frame:
            raise ValueError('Overlapping spoken cues in rolling coin animation.')
        previous = self.view
        target = replace(previous, **updates)

        def update(art, alpha):
            progress = (1 - math.cos(math.pi * alpha)) / 2
            view = View(**{
                field.name: getattr(previous, field.name) * (1 - progress)
                + getattr(target, field.name) * progress
                for field in fields(View)
            })
            art.become(frame_art(view))

        self.play(UpdateFromAlphaFunc(self.art, update, rate_func=linear),
                  run_time=(end - self.frame) / self.fps)
        self.view = target
        self.frame = end
