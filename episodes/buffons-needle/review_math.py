import numpy as np

from pipeline.project import ROOT, read_json


BOARD = (50, 265, 490, 591)
READOUT = (55, 616, 485, 697)
MINT = (117, 214, 187)
LAVENDER = (183, 171, 245)
CORAL = (255, 169, 140)


def pixels(image, box):
    return np.asarray(image.crop(box), dtype=np.int16)


def color_mask(image, box, color, tolerance=39):
    return np.max(np.abs(pixels(image, box) - color), axis=2) <= tolerance


def band_rows(image):
    red, green, blue = pixels(image, (65, 420, 480, 558)).transpose(2, 0, 1)
    band = (green - red > 12) & (blue - red > 12) & (green >= blue - 3)
    return int((band.sum(axis=1) > 64).sum())


def check(images):
    full = band_rows(images['Full hit band'])
    half = band_rows(images['Half hit band'])
    if full < 35 or not .44 <= half / full <= .56:
        raise ValueError(f'The encoded crossing zone did not halve ({full} and {half} rows).')

    ring_crossings = color_mask(images['Circle hits'], BOARD, CORAL, tolerance=34)
    left_y, _ = np.nonzero(ring_crossings[:, :220])
    right_y, _ = np.nonzero(ring_crossings[:, 220:])
    if min(left_y.size, right_y.size) < 18 or abs(left_y.mean() - right_y.mean()) > 3:
        raise ValueError('The circle must show two highlighted crossings on the same line.')

    rim = int(color_mask(images['Circle rim'], BOARD, LAVENDER).sum())
    result = int(color_mask(images['64% chance'], READOUT, MINT).sum())
    estimator = int(color_mask(images['Estimator'], READOUT, MINT).sum())
    if rim < 240 or result < 125 or estimator < 60:
        raise ValueError(f'The ring, probability or estimator is missing ({rim}, {result}, {estimator}).')

    timeline = read_json(ROOT / 'work/buffons-needle/timeline/draft.json')
    reveal = timeline['cues']['angle']
    last_word = max(word['to'] for group in timeline['captions']
                    for line in group['lines'] for word in line if word['from'] < reveal)
    pause = (reveal - last_word) / timeline['fps']
    if not 1.1 <= pause <= 2:
        raise ValueError(f'The opening question should have a short prediction pause ({pause:.2f}s).')

    return {
        'crossingBandHeightPixels': {'fullLength': full, 'halfLength': half},
        'circleCrossingMarkerPixels': {'left': int(left_y.size), 'right': int(right_y.size)},
        'circumferenceStrokePixels': rim,
        'probabilityAccentPixels': result,
        'estimatorAccentPixels': estimator,
        'predictionPauseSeconds': round(pause, 3),
    }
