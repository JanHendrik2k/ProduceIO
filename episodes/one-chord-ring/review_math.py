import numpy as np

from pipeline.project import ROOT, read_json


DIAGRAM = (32, 260, 508, 683)
EYES = (254, 191, 278, 205)
MOUTH = (259, 202, 273, 212)


def pixels(image, box):
    return np.asarray(image.crop(box), dtype=np.int16)


def gold_fill(image):
    red, green, blue = pixels(image, DIAGRAM).transpose(2, 0, 1)
    return (red > 36) & (red - green > 5) & (green - blue > 10)


def check_shaded_area(images):
    opening = gold_fill(images['Opening question'])
    reshaped = gold_fill(images['Reshaped ring'])
    disk = gold_fill(images['Equal-area disk'])
    counts = [int(mask.sum()) for mask in (opening, reshaped, disk)]
    moved = int((opening ^ reshaped).sum())
    if min(counts) < 8000 or max(counts) / min(counts) > 1.15 or moved < 6000:
        raise ValueError(f'The reshaped ring and disk should visibly preserve the gold area: {counts}, {moved} changed pixels.')
    return {'openingRingReshapedRingDiskGoldPixels': counts, 'ringChangedPixels': moved}


def check_triangle(images):
    red, green, blue = pixels(images['Outer radius'], DIAGRAM).transpose(2, 0, 1)
    inner = int(((green - red > 35) & (green - blue > 4) & (green > 110)).sum())
    outer = int(((blue - red > 45) & (blue - green > 36) & (blue > 110)).sum())
    if min(inner, outer) < 110:
        raise ValueError('The right triangle should show both colored radii.')
    return {'innerRadiusColorPixels': inner, 'outerRadiusColorPixels': outer}


def near_color(image, box, color, tolerance):
    difference = np.max(np.abs(pixels(image, box) - color), axis=2)
    return int((difference <= tolerance).sum())


def check_narrator(images):
    timeline = read_json(ROOT / 'work/one-chord-ring/timeline/draft.json')
    fps, prediction, lead = timeline['fps'], timeline['cues']['reshape'], timeline['voiceFrom']
    last_word_end = max(word['to'] for group in timeline['captions'] for line in group['lines']
                        for word in line if word['from'] < prediction)
    quiet = np.asarray(timeline['voiceEnvelope'][last_word_end - lead + 4:prediction - lead - 4])
    if (prediction - last_word_end) / fps < 1.15 or quiet.size == 0 or np.mean(quiet < .06) < .85:
        raise ValueError('Leave a quiet beat for the viewer to guess.')

    eye_white = (246, 250, 245)
    eyes = near_color(images['Prediction pause'], EYES, eye_white, 42)
    blink = near_color(images['Prediction blink'], EYES, eye_white, 42)
    mouth_color = (23, 49, 55)
    rest = near_color(images['Opening question'], MOUTH, mouth_color, 27)
    speaking = near_color(images['Sigma speaking'], MOUTH, mouth_color, 27)
    if eyes < 20 or blink > eyes / 2 or speaking < rest + 3:
        raise ValueError(f'Sigma must visibly blink and speak: eye pixels {eyes}, {blink}; mouth pixels {rest}, {speaking}.')
    return {'predictionPauseSeconds': round((prediction - last_word_end) / fps, 3),
            'sigmaMotion': {'openEyes': eyes, 'blinkingEyes': blink, 'quietMouth': rest, 'speakingMouth': speaking}}


def check(images):
    return {**check_shaded_area(images), **check_triangle(images), **check_narrator(images)}
