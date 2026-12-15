import importlib.util
import math
from pathlib import Path

import numpy as np

GOLD = (255, 209, 122)
BLUE = (130, 159, 245)
MINT = (117, 214, 187)
EYE = (246, 250, 245)
PUPIL = (23, 49, 55)


def color_mask(pixels, color, tolerance):
    return np.max(np.abs(pixels - color), axis=2) < tolerance


def count(image, area, color, tolerance=30):
    pixels = np.asarray(image.crop(area), dtype=np.int16)
    return int(np.count_nonzero(color_mask(pixels, color, tolerance)))


def pupil_position(image):
    eye = np.asarray(image.crop((442, 114, 454, 126)), dtype=np.int16)
    y, x = np.nonzero(color_mask(eye, EYE, 58))
    if not len(x):
        raise ValueError("Sigma's open eye is missing.")
    interior = eye[y.min():y.max() + 1, x.min():x.max() + 1]
    _, pupil_x = np.nonzero(color_mask(interior, PUPIL, 37))
    if not len(pupil_x):
        raise ValueError("Sigma's pupil is missing.")
    return float(pupil_x.mean() + x.min() - x.mean())


def verify_geometry():
    source = Path(__file__).with_name('manim') / 'collisions.py'
    spec = importlib.util.spec_from_file_location('collision_scene', source)
    scene = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scene)
    counts = {}
    for mass, expected in [(1, 3), (100, 31), (10_000, 314), (1_000_000, 3141), (100_000_000, 31415)]:
        positions, surfaces, (v, u) = scene.events(mass)
        theta = math.atan(1 / math.sqrt(mass))
        if len(surfaces) != expected or math.ceil(math.pi / theta) - 1 != expected:
            raise ValueError(f'Collision count at mass ratio {mass}:1 should be {expected}.')
        for index, (x, y) in enumerate(positions[1:]):
            if index % 2 == 0:
                valid = surfaces[index] == 'block' and 0 < x == y
            else:
                valid = surfaces[index] == 'wall' and x > y == 0
            if not valid:
                raise ValueError(f'Hit {index + 1} in the {mass}:1 simulation missed its contact boundary.')
        if not (v >= u >= 0 and math.isclose(mass * v**2 + u**2, mass, rel_tol=1e-10)):
            raise ValueError(f'The {mass}:1 simulation did not finish in an energy-preserving escape state.')
        counts[str(mass)] = expected

    positions, surfaces, _ = scene.events(scene.DISPLAY_MASS, 1.82)
    theta = scene.THETA
    unfolded = [scene.point(math.sqrt(scene.DISPLAY_MASS) * x, y) for x, y in positions]
    for hit in range(1, len(surfaces) + 1):
        scene.reflect_path_tail(unfolded, hit, theta)
    for hit, (x, y, _) in enumerate(unfolded[1:], 1):
        if not math.isclose(y, unfolded[0][1]) or not math.isclose(math.atan2(y, x), hit * theta):
            raise ValueError(f'Unfolded hit {hit} missed the horizontal path or its corresponding ray.')
    return counts


def block_left_edge(image):
    left = 60
    rail = np.asarray(image.crop((left, 466, 248, 495)), dtype=np.int16)
    edges = np.flatnonzero(color_mask(rail, MINT, 40).sum(axis=0) >= 8)
    if not len(edges):
        raise ValueError('The mint block is missing at the wall bounce.')
    return left + int(edges[0])


def check(images):
    counts = verify_geometry()
    wall_bounces = {}
    for ratio in ('100:1', '1M:1'):
        before, contact, after = (block_left_edge(images[f'{ratio} {phase}'])
                                  for phase in ('approach', 'contact', 'rebound'))
        distances = (before - contact, after - contact)
        if abs(contact - 74) > 2 or not all(8 <= distance <= 20 for distance in distances):
            raise ValueError(f'The {ratio} wall bounce skipped its approach, contact, or rebound.')
        if abs(distances[0] - distances[1]) > 3:
            raise ValueError(f'The {ratio} block changed speed at the wall.')
        wall_bounces[ratio] = [before, contact, after]

    eyes = (427, 111, 457, 130)
    blink = count(images['Sigma blinks'], eyes, EYE, 40)
    reopened = count(images['Eyes reopened'], eyes, EYE, 40)
    if reopened < 45 or blink >= .45 * reopened:
        raise ValueError(f'Sigma did not visibly blink and reopen its eyes ({blink}, {reopened}).')

    mouth = (435, 128, 449, 134)
    quiet = count(images['Opening rail'], mouth, PUPIL, 25)
    speaking = count(images['Sigma speaks'], mouth, PUPIL, 25)
    if speaking < quiet + 4:
        raise ValueError(f'Sigma did not visibly open its mouth with the recording ({quiet}, {speaking}).')
    gaze_shift = pupil_position(images['Million to one']) - pupil_position(images['Opening rail'])
    if gaze_shift < .5:
        raise ValueError('Sigma did not shift its gaze from the physics to the viewer.')

    evidence = {}
    for frame, area, color, minimum in [
        ('Equal masses', (125, 294, 415, 401), GOLD, 350),
        ('Faster count', (125, 294, 415, 401), GOLD, 500),
        ('Million to one', (90, 294, 450, 401), GOLD, 1100),
        ('Contact wedge', (80, 411, 452, 581), BLUE, 160),
        ('Velocity reflection', (105, 318, 430, 418), MINT, 45),
        ('Straight path', (67, 492, 471, 545), GOLD, 185),
        ('Half turn', (72, 345, 467, 504), GOLD, 440),
        ('Strict count', (80, 545, 460, 632), GOLD, 110),
        ('All five counts', (387, 416, 495, 483), GOLD, 160),
    ]:
        pixels = count(images[frame], area, color)
        if pixels < minimum:
            raise ValueError(f'{frame} lost its highlighted visual ({pixels} pixels).')
        evidence[frame] = pixels

    return {'simulatedCounts': counts, 'unfoldedRays': True, 'mathEvidencePixels': evidence,
            'wallBounceLeftEdgesAtHalfResolution': wall_bounces,
            'sigmaMotion': {'blinkEyePixels': blink, 'reopenedEyePixels': reopened,
                            'quietMouthPixels': quiet, 'speakingMouthPixels': speaking,
                            'pupilShiftPixels': round(gaze_shift, 2)}}
