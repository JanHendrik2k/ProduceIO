from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pipeline.project import load_episode, read_json


ROOT = Path(__file__).resolve().parents[2]
DIAGRAM = (45, 243, 495, 637)
MINT = (117, 214, 187)
YELLOW = (255, 209, 122)
BLUE = (117, 200, 243)


def area(points):
    x, y = np.asarray(points)[:, :2].T
    return abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2


def verify_geometry(scene):
    for step in np.linspace(0, 1, 41):
        polygon = scene.slide_centered(step)
        edges = np.roll(polygon, -1, axis=0) - polygon
        turns = np.cross(edges, np.roll(edges, -1, axis=0))[:, 2]
        if not (np.all(turns < 0) or np.all(turns > 0)):
            raise ValueError('The corner drag leaves the convex case shown in the proof.')
        midpoints = scene.side_midpoints(polygon)
        ac, bd = (polygon[2] - polygon[0]) / 2, (polygon[3] - polygon[1]) / 2
        if not np.allclose(np.roll(midpoints, -1, axis=0) - midpoints, [ac, bd, -ac, -bd]):
            raise ValueError('The midpoint figure does not have the claimed parallel sides.')
        corner_areas = [
            area([corner, midpoints[index], midpoints[index - 1]])
            for index, corner in enumerate(polygon)
        ]
        whole = area(polygon)
        if not np.allclose(
            [corner_areas[1] + corner_areas[3], corner_areas[0] + corner_areas[2], area(midpoints)],
            [whole / 4, whole / 4, whole / 2],
        ):
            raise ValueError('The corners and middle do not have the claimed areas.')
    return 41


def count_stroke(image, color):
    pixels = np.asarray(image.crop(DIAGRAM), dtype=np.int16)
    mask = np.max(np.abs(pixels - color), axis=2) <= 37
    return int(mask.sum())


def check_moved_outline(image, scene):
    vertices = scene.slide_centered(1)
    midpoints = scene.side_midpoints(vertices)
    points = [(225 + 50 * x, 197.5 - 50 * y) for x, y, _ in midpoints]
    pixels = np.asarray(image.crop(DIAGRAM), dtype=np.int16)
    mint = np.max(np.abs(pixels - MINT), axis=2) <= 37
    # The narrator and readout can share the clip's blank margins.
    top = int(197.5 - 50 * vertices[:, 1].max()) - 6
    bottom = int(197.5 - 50 * vertices[:, 1].min()) + 7
    mint[:top] = False
    mint[bottom:] = False
    expected = Image.new('L', (pixels.shape[1], pixels.shape[0]))
    draw = ImageDraw.Draw(expected)
    draw.line(points + points[:1], fill=255, width=11, joint='curve')
    stray = int((mint & (np.asarray(expected) == 0)).sum())
    if mint.sum() < 500 or stray > 120:
        raise ValueError(f'The moved shape has a missing midpoint outline or stale edges ({stray} stray pixels).')
    return stray


def area_fills(image):
    pixels = np.asarray(image.crop(DIAGRAM), dtype=np.int16)
    red, green, blue = pixels.transpose(2, 0, 1)
    masks = (
        (red > 32) & (red >= green) & (green - blue > 12),
        (red > 21) & (blue - green > 8) & (green - red > 12),
        (red > 23) & (green - red > 15) & (green - blue >= -5),
    )
    return [int(mask.sum()) for mask in masks]


def prediction_pause(timeline):
    reveal = timeline['cues']['half']
    last_word = max(
        (word for group in timeline['captions'] for line in group['lines']
         for word in line if word['from'] < reveal),
        key=lambda word: word['from'],
    )
    quiet_frames = reveal - last_word['to']
    offset = timeline['voiceFrom']
    during_pause = np.asarray(timeline['voiceEnvelope'][last_word['to'] - offset + 4:reveal - offset - 4])
    if quiet_frames / timeline['fps'] < 1.1 or during_pause.size == 0 or np.mean(during_pause < .05) < .86:
        raise ValueError('The prediction needs a quiet beat before the answer.')
    return round(quiet_frames / timeline['fps'], 3)


def verify_sigma(images):
    def color_pixels(name, box, color, tolerance):
        pixels = np.asarray(images[name].crop(box), dtype=np.int16)
        return int((np.max(np.abs(pixels - color), axis=2) <= tolerance).sum())

    eye_box = (250, 217, 281, 233)
    mouth_box = (256, 229, 278, 239)
    open_eyes = color_pixels('Prediction', eye_box, (246, 250, 245), 47)
    blink = color_pixels('Quiet blink', eye_box, (246, 250, 245), 47)
    resting_mouth = color_pixels('Prediction', mouth_box, (23, 49, 55), 24)
    speaking_mouth = color_pixels('Half revealed', mouth_box, (23, 49, 55), 24)
    if open_eyes < 25 or blink > open_eyes / 2 or speaking_mouth < resting_mouth + 3:
        raise ValueError('Sigma does not visibly blink during the prediction and speak during the reveal.')
    return {'openEyePixels': open_eyes, 'blinkEyePixels': blink,
            'quietMouthPixels': resting_mouth, 'speakingMouthPixels': speaking_mouth}


def check(images):
    scene = load_episode('varignon-theorem').module('manim/geometry.py', 'varignon_geometry')
    timeline = read_json(ROOT / 'work/varignon-theorem/timeline/draft.json')
    diagonal_pixels = {
        'yellow': count_stroke(images['First diagonal'], YELLOW),
        'blue': count_stroke(images['Other parallel edges'], BLUE),
        'midpoint': count_stroke(images['Half revealed'], MINT),
    }
    if min(diagonal_pixels.values()) < 210:
        raise ValueError(f'A diagonal or the midpoint outline is missing: {diagonal_pixels}.')

    area_pixels = {
        name: area_fills(images[name])
        for name in ('Yellow partition', 'Blue partition', 'All three regions', 'Moved shape', 'Final hold')
    }
    if area_pixels['Yellow partition'][0] < 1200 or area_pixels['Blue partition'][1] < 1200:
        raise ValueError(f'A diagonal split does not show its matching corner pair: {area_pixels}.')
    for name in ('All three regions', 'Moved shape', 'Final hold'):
        yellow, blue, mint = area_pixels[name]
        total = sum(area_pixels[name])
        if min(yellow, blue) < 1000 or min(yellow / total, blue / total) < .19 or not .44 < mint / total < .58:
            raise ValueError(f'The pictured corner and middle areas are inconsistent with the proof at {name}.')

    before = np.asarray(images['All three regions'].crop(DIAGRAM), dtype=np.int16)
    moved = np.asarray(images['Moved shape'].crop(DIAGRAM), dtype=np.int16)
    changed = int((np.max(np.abs(before - moved), axis=2) > 35).sum())
    if changed < 1600:
        raise ValueError('The corner drag did not materially change the diagram.')

    return {
        'convexPositionsChecked': verify_geometry(scene),
        'predictionPauseSeconds': prediction_pause(timeline),
        'diagonalAndMidpointStrokePixels': diagonal_pixels,
        'areaFillPixelsYellowBlueMint': area_pixels,
        'dragChangedPixels': changed,
        'strayFinalOutlinePixels': check_moved_outline(images['Final hold'], scene),
        'sigmaMotion': verify_sigma(images),
    }
