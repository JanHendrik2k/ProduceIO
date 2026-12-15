import math
import wave
from fractions import Fraction
from itertools import product

import numpy as np

from pipeline.project import load_episode, read_json


SIGMA_MINT = (117, 214, 187)
MOUTH_INK = (23, 49, 55)
BOARD = (45, 265, 495, 675)
BOARD_INK = np.array([10., 16., 24.])
COLORS = {
    'coral': (255, 139, 120),
    'blue': (121, 170, 255),
    'gold': (244, 200, 111),
    'purple': (186, 151, 243),
    'mint': (118, 224, 191),
}
OPENING_ORIGIN = (-3.77, -1.40)
FIRST_COMPARISON_ORIGIN = (-3.055, .36)
SECOND_COMPARISON_ORIGIN = (-3.055, -3.09)
BEND_ORIGIN = (-3.51, -1.48)
YELLOW_CELLS = {(x, 0) for x in range(5)} | {(x, 1) for x in range(3)}
PURPLE_CELLS = {(x, 0) for x in range(3, 5)} | {(x, 1) for x in range(5)}


def polygon_area(vertices):
    following = vertices[1:] + vertices[:1]
    doubled_area = sum(x * next_y - y * next_x
                       for (x, y), (next_x, next_y) in zip(vertices, following))
    return Fraction(abs(doubled_area), 2)


def translate(cells, dx, dy):
    return {(x + dx, y + dy) for x, y in cells}


def check_construction():
    coral = ((0, 0), (8, 0), (8, 3))
    blue = ((0, 0), (5, 0), (5, 2))
    yellow = YELLOW_CELLS
    purple = PURPLE_CELLS
    first_outline = ((0, 0), (13, 0), (13, 5), (8, 3))
    second_outline = ((0, 0), (13, 0), (13, 5), (5, 2))
    first_pocket = set(product(range(8, 13), range(3)))
    second_pocket = set(product(range(5, 13), range(2)))
    first_yellow, first_purple = translate(yellow, 8, 0), translate(purple, 8, 1)
    second_yellow, second_purple = translate(yellow, 5, 0), translate(purple, 8, 0)
    if first_yellow & first_purple or first_yellow | first_purple != first_pocket:
        raise ValueError('The stepped pieces must cover the first pocket without overlap.')
    if second_yellow & second_purple or second_yellow | second_purple != second_pocket - {(10, 0)}:
        raise ValueError('The second pocket must leave just the cell at (10, 0) empty.')

    triangle_area = polygon_area(coral) + polygon_area(blue)
    material_area = triangle_area + len(yellow) + len(purple)
    outer_areas = [polygon_area(first_outline), polygon_area(second_outline)]
    if outer_areas != [material_area, material_area + 1] or outer_areas != [32, 33]:
        raise ValueError('The two outlines must enclose 32 and 33 units with 32 units of material.')
    slopes = Fraction(3, 8), Fraction(2, 5)
    deviations = [y - Fraction(5, 13) * x for x, y in (first_outline[-1], second_outline[-1])]
    if not slopes[0] < slopes[1] or deviations != [Fraction(-1, 13), Fraction(1, 13)]:
        raise ValueError('The bends must fall on opposite sides of the straight reference.')
    return {
        'triangleSlopes': [str(slope) for slope in slopes],
        'cornerDeviations': [str(deviation) for deviation in deviations],
        'triangleAreas': [int(polygon_area(piece)) for piece in (coral, blue)],
        'pocketAreas': [len(first_pocket), len(second_pocket)],
        'outerAreas': [int(area) for area in outer_areas],
        'materialArea': int(material_area),
        'emptyCellBottomLeft': [10, 0],
    }


def color_pixels(image, box, color, tolerance=30):
    pixels = np.asarray(image.crop(box), dtype=np.int16)
    return np.max(np.abs(pixels - color), axis=2) <= tolerance


def cell_screen_position(origin, cell, position):
    x, y = (coordinate + cell * index for coordinate, index in zip(origin, position))
    return round(270 + 50 * x), round(470 - 50 * y)


def point_color(image, origin, cell, position):
    x, y = cell_screen_position(origin, cell, position)
    patch = np.asarray(image.crop((x - 2, y - 2, x + 3, y + 3)))
    return np.median(patch.reshape(-1, 3), axis=0)


def fill_matches(pixel, color, min_opacity=.17, max_opacity=1):
    # The non-opaque Manim fills use the same foreground colors as the strokes.
    direction = np.array(COLORS[color]) - BOARD_INK
    opacity = np.clip(np.dot(pixel - BOARD_INK, direction) / np.dot(direction, direction),
                      min_opacity, max_opacity)
    return np.max(np.abs(pixel - (BOARD_INK + direction * opacity))) <= 12


def check_arrangement(image, origin, cell, *, swapped, check_triangles=True):
    yellow_offset, purple_offset = ((5, 0), (8, 0)) if swapped else ((8, 0), (8, 1))
    gold_centers = [(x + .5, y + .5) for x, y in translate(YELLOW_CELLS, *yellow_offset)]
    purple_centers = [(x + .5, y + .5) for x, y in translate(PURPLE_CELLS, *purple_offset)]
    expected = {'gold': gold_centers, 'purple': purple_centers}
    if check_triangles:
        coral = (16 / 3, 1)
        blue = (10 / 3, 2 / 3)
        expected['coral'] = [(coral[0] + 5, coral[1] + 2) if swapped else coral]
        expected['blue'] = [blue if swapped else (blue[0] + 8, blue[1] + 3)]
    matches = {}
    for color, centers in expected.items():
        seen = sum(fill_matches(point_color(image, origin, cell, center), color) for center in centers)
        if seen < len(centers):
            raise ValueError(f'The encoded arrangement shows {seen}/{len(centers)} expected {color} fills.')
        matches[color] = int(seen)
    if swapped:
        hole_color = point_color(image, origin, cell, (10.5, .5))
        if not fill_matches(hole_color, 'mint', min_opacity=0, max_opacity=.27):
            raise ValueError(f'The one-cell gap must remain empty, got color {hole_color.tolist()}.')
        matches['empty'] = 1
    return matches


def check_bend(image, join, colors):
    coverage = {}
    for start, end, color in zip(((0, 0), join), (join, (13, 5)), colors):
        mask = color_pixels(image, (0, 0, *image.size), COLORS[color], tolerance=39)
        locations = ((1 - t) * np.asarray(start) + t * np.asarray(end) for t in np.linspace(.18, .82, 24))
        positions = [cell_screen_position(BEND_ORIGIN, .54, point) for point in locations]
        matched = np.mean([mask[y - 3:y + 4, x - 3:x + 4].any() for x, y in positions])
        if matched < .80:
            raise ValueError(f'The magnified diagonal is missing its {color} segment at the expected angle.')
        coverage[color] = round(float(matched), 3)
    return coverage


def check_pocket(image, origin, left, width, height, label_cells):
    # The center label covers the listed cells, so sample the visible cells around it.
    cells = set(product(range(left, left + width), range(height))) - label_cells
    matched = sum(fill_matches(point_color(image, origin, .47, (x + .5, y + .5)), 'mint',
                               min_opacity=.15, max_opacity=.29) for x, y in cells)
    if matched < len(cells):
        raise ValueError(f'Only {matched}/{len(cells)} visible cells are filled in the {width} × {height} pocket.')
    return int(matched)


def check_math_frames(images):
    opening = images['Opening']
    sliding = images['Piece shuffle']
    left = np.asarray(opening.crop(BOARD), dtype=np.int16)
    moved = np.asarray(sliding.crop(BOARD), dtype=np.int16)
    changed = int((np.max(np.abs(left - moved), axis=2) > 24).sum())
    if changed < 750:
        raise ValueError('The four pieces should visibly move between the two arrangements.')
    arrangements = {
        'opening': check_arrangement(opening, OPENING_ORIGIN, .58, swapped=False),
        'hole': check_arrangement(images['One-cell hole'], OPENING_ORIGIN, .58, swapped=True),
        'finalHole': check_arrangement(images['Empty cell'],
                                       SECOND_COMPARISON_ORIGIN, .47, swapped=True, check_triangles=False),
    }

    proof_colors = {
        'Coral slope': ('coral',),
        'Blue slope': ('blue',),
        '15-cell pocket': ('mint',),
        '16-cell pocket': ('mint',),
    }
    evidence = {}
    for name, colors in proof_colors.items():
        counts = {color: int(color_pixels(images[name], BOARD, COLORS[color], tolerance=36).sum())
                  for color in colors}
        if min(counts.values()) < 45:
            raise ValueError(f'Expected proof marks are missing in {name}: {counts}.')
        evidence[name] = counts
    bends = {
        'below': check_bend(images['First bend'], (8, 28 / 13), ('coral', 'blue')),
        'above': check_bend(images['Opposite bends'], (5, 37 / 13), ('blue', 'coral')),
    }
    pockets = {
        'first': check_pocket(images['15-cell pocket'], FIRST_COMPARISON_ORIGIN,
                              8, 5, 3, {(10, 1)}),
        'second': check_pocket(images['16-cell pocket'], SECOND_COMPARISON_ORIGIN,
                               5, 8, 2, set(product((8, 9), range(2)))),
    }
    return {
        'encodedArrangements': arrangements, 'translationPixels': changed, 'proofColorPixels': evidence,
        'encodedBendCoverage': bends, 'visiblePocketCells': pockets,
    }


def check_follow_timing(timeline):
    fps = timeline['fps']
    lead = timeline['voiceFrom']
    prediction = timeline['cues']['follow-think']
    outro = timeline['cues']['follow-outro']
    first = math.ceil(prediction - .23 * fps)
    last = math.ceil(prediction + 1.66 * fps)
    words = [word for caption in timeline['captions'] for line in caption['lines'] for word in line]
    before = max(word['to'] for word in words if word['from'] < prediction)
    after = next(word for word in words if word['from'] > prediction)
    quiet = np.asarray(timeline['voiceEnvelope'][first - lead:last - lead])
    if not (10 * fps <= first and last <= 25 * fps and before <= first and last <= after['from']
            and len(quiet) == last - first and np.mean(quiet < .06) >= .95):
        raise ValueError(f'The first Follow animation must fit inside the quiet prediction beat '
                         f'between 10 and 25 seconds. Pause and pop boundaries: '
                         f'{before, first, last, after["from"]}.')

    closing_words = [word for word in words if word['from'] >= outro]
    if [word['text'] for word in closing_words] != ['Follow', 'for', 'more!'] or closing_words[0]['from'] != outro:
        raise ValueError('The second Follow animation must align to the start of the final line.')
    if timeline['duration'] < math.ceil(outro + 1.66 * fps):
        raise ValueError('The final Follow animation needs time to finish.')
    return {
        'predictionPauseSeconds': round((after['from'] - before) / fps, 3),
        'predictionPopSeconds': round(prediction / fps, 3),
        'outroPopSeconds': round(outro / fps, 3),
    }


def check_chimes(path, timeline, chimes):
    with wave.open(str(path), 'rb') as track:
        rate = track.getframerate()
        audio = np.frombuffer(track.readframes(track.getnframes()), dtype='<i2').astype(float)
    peaks = {}
    for cue in ('follow-think', 'follow-outro'):
        start = round(timeline['cues'][cue] * rate / timeline['fps'])
        before = audio[start - rate // 40:start]
        attack = audio[start:start + rate // 80]
        tone = audio[start:start + rate // 5]
        peak = int(np.abs(np.fft.rfft(tone * np.hanning(len(tone)), n=rate)).argmax())
        if chimes[cue] != 987.77 or before.any() or max(abs(attack)) < 150 or abs(peak - 987.77) > 4:
            raise ValueError(f'The {cue} chime must begin on the cue frame at 987.77 Hz.')
        peaks[cue] = peak
    return peaks


def check_sigma(images, timeline, samples):
    prediction = images['Guess + Follow']
    outro = images['Sigma + Follow']
    hold = images['Closing hold']
    normal = color_pixels(prediction, (170, 185, 259, 263), SIGMA_MINT).sum()
    large = color_pixels(hold, (197, 403, 343, 565), SIGMA_MINT)
    large_count = large.sum()
    middle_pill = color_pixels(prediction, (276, 191, 399, 247), SIGMA_MINT).sum()
    outro_pill = color_pixels(outro, (362, 448, 487, 520), SIGMA_MINT).sum()
    if normal < 250 or large_count < normal * 2.5 or min(middle_pill, outro_pill) < 250:
        raise ValueError('Both Follow pills should appear beside Sigma, with Sigma enlarged in the outro.')
    _, large_x = np.nonzero(large)
    large_center = 197 + (large_x.min() + large_x.max()) / 2
    if abs(large_center - 270) > 14:
        raise ValueError(f'Sigma must land at the center of the closing shot, got x={large_center}.')

    sample = next(sample for sample in samples if sample['name'] == 'Sigma + Follow')
    speaking_frame = timeline['cues']['follow-outro'] + sample['offsetFrames'] - timeline['voiceFrom']
    level = timeline['voiceEnvelope'][speaking_frame]
    mouth = (247, 425, 279, 452)
    speaking = color_pixels(outro, mouth, MOUTH_INK, 15).sum()
    quiet = color_pixels(hold, mouth, MOUTH_INK, 15).sum()
    if level < .35 or speaking < quiet + 10:
        raise ValueError(f'Sigma should visibly speak the final line. '
                         f'Speech level {level}, speaking and quiet mouth pixels {speaking}/{quiet}.')
    return {
        'predictionPillPixels': int(middle_pill),
        'outroPillPixels': int(outro_pill),
        'normalSigmaPixels': int(normal),
        'closingSigmaPixels': int(large_count),
        'outroSpeechLevel': level,
        'speakingMouthPixels': int(speaking),
        'quietMouthPixels': int(quiet),
    }


def check(images):
    episode = load_episode('missing-square')
    timeline = read_json(episode.work / 'timeline' / 'draft.json')
    return {
        'construction': check_construction(),
        **check_math_frames(images),
        'followTiming': check_follow_timing(timeline),
        'chimePeaksHz': check_chimes(episode.work / 'audio' / 'chimes.wav', timeline, episode.spec['chimes']),
        'sigmaMotion': check_sigma(images, timeline, episode.spec['review']['samples']),
    }
