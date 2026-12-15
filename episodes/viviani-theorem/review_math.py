import importlib.util
from pathlib import Path

import numpy as np

from pipeline.project import read_json


GOLD = (255, 209, 122)
LAVENDER = (183, 171, 245)
BLUE = (117, 200, 243)
COLORS = (GOLD, LAVENDER, BLUE)
WHITE = (246, 248, 252)
EYE = (246, 250, 245)
PUPIL = (23, 49, 55)
OUTLINE = (131, 147, 167)
# All image regions are at half resolution.
DIAGRAM = (69, 272, 357, 529)
CENTERED_DIAGRAM = (123, 272, 417, 529)


def color_mask(image, area, color, tolerance=29):
    pixels = np.asarray(image.crop(area), dtype=np.int16)
    return np.max(np.abs(pixels - color), axis=2) <= tolerance


def verify_geometry():
    source = Path(__file__).with_name('manim') / 'geometry.py'
    spec = importlib.util.spec_from_file_location('viviani_geometry', source)
    geometry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(geometry)

    apex, left, right = geometry.VERTICES
    sides = ((left, right), (right, apex), (apex, left))
    lengths = [np.linalg.norm(end - start) for start, end in sides]
    if not np.allclose(lengths, lengths[0], atol=1e-10):
        raise ValueError('The diagram is not equilateral.')
    altitude = apex[1] - left[1]
    whole_area = np.linalg.norm(np.cross(apex - left, right - left)) / 2
    tested = 0

    for apex_weight in range(7):
        for left_weight in range(7 - apex_weight):
            weights = np.array([apex_weight, left_weight, 6 - apex_weight - left_weight]) / 6
            point = weights @ geometry.VERTICES
            segments = geometry.distance_segments(point)
            heights = []
            piece_areas = []

            for weight, (foot, tip), (start, end) in zip(weights, segments, sides):
                side = end - start
                distance = tip - foot
                height = np.linalg.norm(distance)
                progress = np.dot(foot - start, side) / np.dot(side, side)
                if (not np.allclose(tip, point, atol=1e-10)
                        or not -1e-10 <= progress <= 1 + 1e-10
                        or not np.allclose(foot, start + progress * side, atol=1e-10)
                        or not np.isclose(np.dot(distance, side), 0, atol=1e-10)
                        or not np.isclose(height, altitude * weight, atol=1e-10)):
                    raise ValueError('A colored distance does not match its perpendicular to the side.')
                heights.append(height)
                piece_areas.append(np.linalg.norm(np.cross(point - start, side)) / 2)

            stacked = np.asarray(geometry.stack_intervals(point))
            if (not np.allclose(stacked[:, 1] - stacked[:, 0], heights, atol=1e-10)
                    or not np.allclose(stacked[1:, 0], stacked[:-1, 1], atol=1e-10)
                    or not np.allclose(stacked[[0, -1], [0, 1]], [left[1], apex[1]], atol=1e-10)
                    or not np.isclose(sum(heights), altitude, atol=1e-10)
                    or not np.isclose(sum(piece_areas), whole_area, atol=1e-10)):
                raise ValueError('The proof or measuring stack fails the equal-base area identity.')
            tested += 1
    return tested


def verify_pause():
    timeline_path = Path(__file__).resolve().parents[2] / 'work/viviani-theorem/timeline/draft.json'
    timeline = read_json(timeline_path)
    fps = timeline['fps']
    reveal = timeline['cues']['reveal']
    pause_start = max(
        word['to']
        for group in timeline['captions']
        for line in group['lines']
        for word in line
        if word['from'] < reveal
    )
    silent_seconds = (reveal - pause_start) / fps
    envelope = np.asarray(timeline['voiceEnvelope'])
    voice_from = timeline['voiceFrom']
    # Allow the acoustic edges of the question and answer to fade into the hold.
    pause = envelope[pause_start - voice_from + 4:reveal - voice_from - 4]
    if not 1.7 <= silent_seconds <= 2 or not len(pause) or np.mean(pause <= .04) < .9:
        raise ValueError(f'The prediction should hold quietly for 1.7–2.0s ({silent_seconds:.2f}s aligned).')
    return round(silent_seconds, 3)


def triangle_center(image, expected, name):
    left = round(expected) - 148
    area = (left, 519, left + 297, 527)
    columns = np.flatnonzero(color_mask(image, area, OUTLINE, 47).any(axis=0)) + left
    if len(columns) < 252:
        raise ValueError(f'{name} is missing the triangle base.')
    first, last = np.percentile(columns, (1, 99))
    center = (first + last) / 2
    if abs(center - expected) > 4 or not 269 <= last - first <= 284:
        raise ValueError(f'{name} has an unexpected base position ({center:.1f}px).')
    return round(float(center), 2)


def stack_edges(image):
    area = (391, 274, 399, 528)
    bounds = []
    for color in COLORS:
        rows = np.flatnonzero(color_mask(image, area, color).sum(axis=1) >= 5)
        if len(rows) < 9:
            raise ValueError('A colored distance is missing from the stack.')
        bounds.append((int(rows[0] + area[1]), int(rows[-1] + area[1])))
    bottom, top = bounds[0][1], bounds[-1][0]
    if abs(bottom - 522) > 4 or abs(top - 281) > 4:
        raise ValueError(f'The stack missed the base or the altitude guide ({bottom}, {top}).')
    if any(not 0 < lower[0] - upper[1] <= 7 for lower, upper in zip(bounds, bounds[1:])):
        raise ValueError('The measuring stack has an overlap or gap between distances.')
    return bounds


def partition_fills(image):
    pixels = np.asarray(image.crop(DIAGRAM), dtype=np.int16)
    red, green, blue = pixels.transpose(2, 0, 1)
    # The translucent fills have different channel relationships even after encoding.
    masks = (
        (red >= 28) & (red < 130) & (red - blue >= 13) & (green - blue >= 7),
        (red >= 25) & (red < 105) & (np.abs(red - green) <= 9) & (blue - red >= 12),
        (red >= 20) & (red < 105) & (green - red >= 10) & (blue - green >= 5),
    )
    counts = tuple(int(mask.sum()) for mask in masks)
    if min(counts) < 450:
        raise ValueError(f'The filled triangle partition is incomplete ({counts} pixels).')
    return counts


def pupil_x(image):
    area = (387, 120, 400, 133)
    white_y, white_x = np.nonzero(color_mask(image, area, EYE, 51))
    if not len(white_x):
        raise ValueError('The left eye is missing from the gaze sample.')
    eye = (area[0] + int(white_x.min()), area[1] + int(white_y.min()),
           area[0] + int(white_x.max()) + 1, area[1] + int(white_y.max()) + 1)
    _, iris_x = np.nonzero(color_mask(image, eye, PUPIL, 27))
    if not len(iris_x):
        raise ValueError('The left pupil is missing from the gaze sample.')
    return float(iris_x.mean() + white_x.min() - white_x.mean())


def verify_sigma(images):
    eyes = (386, 120, 415, 133)
    mouth = (389, 132, 407, 142)
    blink = int(color_mask(images['Sigma blink'], eyes, EYE, 42).sum())
    reopened = int(color_mask(images['Eyes reopen'], eyes, EYE, 42).sum())
    quiet = int(color_mask(images['Eyes reopen'], mouth, PUPIL, 25).sum())
    speaking = int(color_mask(images['Sigma speaks'], mouth, PUPIL, 25).sum())
    if reopened < 24 or blink >= .6 * reopened:
        raise ValueError(f'Sigma did not blink and reopen its eyes ({blink}, {reopened}).')
    if speaking < quiet + 3:
        raise ValueError(f'Sigma did not visibly open its mouth on a spoken beat ({quiet}, {speaking}).')
    gaze_shift = pupil_x(images['Eyes reopen']) - pupil_x(images['Opening diagram'])
    if gaze_shift < .4:
        raise ValueError('Sigma did not visibly turn its gaze from the dot to the viewer.')
    return {'blinkEyePixels': blink, 'reopenedEyePixels': reopened,
            'quietMouthPixels': quiet, 'speakingMouthPixels': speaking,
            'pupilShiftPixels': round(gaze_shift, 2)}


def check(images):
    points = verify_geometry()
    pause = verify_pause()
    centers = {
        name: triangle_center(images[name], expected, name)
        for name, expected in (
            ('Opening diagram', 270),
            ('Prediction hold', 270),
            ('Stacking pan', 241.25),
            ('Fixed height', 212.5),
        )
    }
    stacks = {
        name: stack_edges(images[name])
        for name in ('Fixed height', 'Second dot position', 'Closing identity')
    }
    fixed, moved, _closing = stacks.values()
    if max(abs(initial[0] - later[0]) for initial, later in zip(fixed, moved)) < 15:
        raise ValueError('The stack did not change its color proportions when the dot moved.')

    diagram_evidence = {}
    for name, area in (
        ('Opening diagram', CENTERED_DIAGRAM),
        ('Prediction hold', CENTERED_DIAGRAM),
        ('Area partition', DIAGRAM),
        ('Equal bases', DIAGRAM),
    ):
        # The short vertical distance straddles two columns in the centered crop.
        counts = [int(color_mask(images[name], area, color, 38).sum()) for color in COLORS]
        if min(counts) < 48:
            raise ValueError(f'{name} is missing a colored perpendicular ({counts} pixels).')
        diagram_evidence[name] = counts

    altitude_pixels = int(color_mask(images['Whole area'], (210, 296, 215, 506), WHITE, 52).sum())
    if altitude_pixels < 48:
        raise ValueError('The whole triangle is missing its altitude.')
    equation = (43, 551, 473, 640)
    formula_pixels = {}
    for name in ('Whole area', 'Shared factor', 'Cancellation', 'Closing identity'):
        counts = [int(color_mask(images[name], equation, color).sum()) for color in COLORS]
        if min(counts) < 40:
            raise ValueError(f'{name} lost a distance term in the equation ({counts} pixels).')
        formula_pixels[name] = counts
    return {'geometricPointsChecked': points, 'predictionPauseSeconds': pause,
            'triangleCenterXAtHalfResolution': centers,
            'stackRowsAtHalfResolution': stacks, 'perpendicularPixels': diagram_evidence,
            'partitionFillPixels': partition_fills(images['Area partition']),
            'wholeAltitudePixels': altitude_pixels, 'formulaPixels': formula_pixels,
            'sigmaMotion': verify_sigma(images)}
