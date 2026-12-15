import math
import wave
from pathlib import Path

import numpy as np

from pipeline.project import ROOT, read_json


# The shared review samples are scaled to half the composition dimensions.
DIAGRAM = (45, 310, 495, 585)
MINT = (117, 214, 187)
GOLD = (255, 209, 122)
LAVENDER = (183, 171, 245)
MOUTH = (23, 49, 55)
SOURCE = Path(__file__).resolve().parent


def check_decomposition():
    shear = np.array([[1, 1], [0, 1]])
    phi = (1 + np.sqrt(5)) / 2
    scales = np.array([phi, 1 / phi])
    long = np.array([1, phi]) / np.hypot(1, phi)
    inputs = np.column_stack((long, [-long[1], long[0]]))
    outputs = (shear @ inputs) / scales
    if not all(np.allclose(actual, expected) for actual, expected in (
        (inputs.T @ inputs, np.eye(2)),
        (outputs.T @ outputs, np.eye(2)),
        (outputs @ np.diag(scales) @ inputs.T, shear),
        (np.linalg.svd(shear, compute_uv=False), scales),
    )):
        raise ValueError('The displayed stretches and orthogonal bases must reconstruct the shear.')
    return scales


def color_mask(image, region, color, tolerance=33):
    pixels = np.asarray(image.crop(region), dtype=np.int16)
    return np.max(np.abs(pixels - color), axis=2) < tolerance


def mint_outline(image):
    y, x = np.nonzero(color_mask(image, DIAGRAM, MINT))
    if x.size < 240:
        raise ValueError('The unit circle or its transformed outline is missing.')
    points = np.column_stack((x, -y))
    _, axes = np.linalg.eigh(np.cov(points, rowvar=False))
    horizontal, vertical = axes[:, 1]
    minor, major = np.ptp(points @ axes, axis=0)
    return float(major / max(1, minor)), math.degrees(math.atan2(abs(vertical), abs(horizontal)))


def upright_grid(image):
    # Test an adjacent line on each side of the center, clear of the colored axes.
    green = np.asarray(image, dtype=np.int16)[:, :, 1]
    contrast = []
    for view, perpendicular, parallel in ((green, 440, 270), (green.T, 270, 440)):
        for offset in (-24, 24):
            center = perpendicular + offset
            strip = view[center - 5:center + 6, parallel - 60:parallel + 61]
            ridge = strip[3:8].max(axis=0)
            surroundings = (strip[:2].mean(axis=0) + strip[-2:].mean(axis=0)) / 2
            contrast.append(round(float(np.median(ridge - surroundings)), 1))
    if min(contrast) < 9:
        raise ValueError('Keep the reference grid upright as the arrows line up and stretch.')
    return contrast


def check_diagrams(images, scales):
    shape = {name: mint_outline(images[name]) for name in (
        'Unit circle', 'Tilted ellipse', 'Coordinate axes', 'Independent scales', 'Shear reconstructed', 'Zero scale',
    )}
    expected_ratio = scales[0] / scales[1]
    shear_tilt = math.degrees(math.atan2(1, scales[0]))
    if shape['Unit circle'][0] > 1.10 or shape['Coordinate axes'][0] > 1.10:
        raise ValueError('Show the circle both before the shear and after lining up the input arrows.')
    for name in ('Tilted ellipse', 'Independent scales', 'Shear reconstructed'):
        ratio, tilt = shape[name]
        expected_tilt = 0 if name == 'Independent scales' else shear_tilt
        if abs(ratio - expected_ratio) > .23 or abs(tilt - expected_tilt) > 5:
            raise ValueError(f'{name} has unexpected scale ratio or tilt ({ratio:.2f}, {tilt:.1f}°).')
    ratio, tilt = shape['Zero scale']
    if ratio < 15 or abs(tilt - shear_tilt) > 5:
        raise ValueError('A zero singular value should collapse the ellipse onto its long axis.')

    radius = int(color_mask(images['Farthest radius'], DIAGRAM, GOLD).sum())
    input_tangent = int(color_mask(images['Input tangent'], (45, 310, 265, 585), LAVENDER).sum())
    output_tangent = int(color_mask(images['Output tangent'], (265, 310, 495, 585), LAVENDER).sum())
    if min(radius, input_tangent, output_tangent) < 32:
        raise ValueError('Show the longest radius and the tangent on each side of the proof.')
    formula = int(color_mask(images['SVD formula'], (210, 612, 350, 690), MINT).sum())
    if formula < 70:
        raise ValueError('The final factorization is missing its highlighted scale matrix.')

    return {
        'encodedOutlines': {name: {'axisRatio': round(ratio, 3),
                                   **({'tiltDegrees': round(tilt, 2)} if ratio > 1.10 else {})}
                            for name, (ratio, tilt) in shape.items()},
        'referenceGridContrast': {name: upright_grid(images[name]) for name in ('Coordinate axes', 'Independent scales')},
        'radiusAndTangentPixels': {'radius': radius, 'inputTangent': input_tangent, 'outputTangent': output_tangent},
        'scaleMatrixAccentPixels': formula,
    }


def check_prediction_pause(timeline):
    fps = timeline['fps']
    accent = timeline['cues']['follow-pause']
    # SigmaFollow animates from -0.23 s to +1.66 s around its cue.
    start = math.ceil(accent - .23 * fps)
    end = math.ceil(accent + 1.66 * fps)
    words = [word for group in timeline['captions'] for line in group['lines'] for word in line]
    before = max(word['to'] for word in words if word['from'] < accent)
    after = min((word for word in words if word['from'] > accent), key=lambda word: word['from'])
    lead = timeline['voiceFrom']
    quiet = np.asarray(timeline['voiceEnvelope'][start - lead:end - lead])
    if not (10 * fps <= start and end <= 25 * fps and before <= start and end <= after['from']
            and after['text'] == 'Start' and quiet.size == end - start and np.mean(quiet < .06) >= .95):
        raise ValueError('The complete prediction pop must fit inside the quiet beat between 10 and 25 seconds.')
    return {'seconds': round((after['from'] - before) / fps, 3), 'popSeconds': round(accent / fps, 3)}


def check_chimes(path, timeline, chimes):
    with wave.open(str(path), 'rb') as track:
        rate = track.getframerate()
        audio = np.frombuffer(track.readframes(track.getnframes()), dtype='<i2')
    detected = {}
    for cue, frequency in chimes.items():
        offset = round(timeline['cues'][cue] * rate / timeline['fps'])
        before = audio[offset - rate // 40:offset]
        attack = audio[offset:offset + rate // 80]
        tone = audio[offset:offset + rate // 5]
        spectrum = np.abs(np.fft.rfft(tone * np.hanning(tone.size), n=rate))
        peak = int(spectrum.argmax())
        if before.any() or np.max(np.abs(attack)) < 150 or abs(peak - frequency) > 4:
            raise ValueError(f'The {cue} bling should begin at its pop frame and peak near {frequency} Hz.')
        detected[cue] = peak
    return detected


def check_sigma(images, timeline, samples):
    fps, lead = timeline['fps'], timeline['voiceFrom']
    cues, envelope = timeline['cues'], timeline['voiceEnvelope']

    def level(name):
        sample = samples[name]
        frame = cues[sample['cue']] + sample.get('offsetFrames', 0)
        return envelope[frame - lead]

    quiet_level, speaking_level = map(level, ('Prediction pop', 'Tilted ellipse'))
    mouth_region = (255, 202, 277, 220)
    quiet = int(color_mask(images['Prediction pop'], mouth_region, MOUTH, 27).sum())
    speaking = int(color_mask(images['Tilted ellipse'], mouth_region, MOUTH, 27).sum())
    prediction = int(color_mask(images['Prediction pop'], (317, 214, 416, 250), MINT).sum())
    outro = int(color_mask(images['Follow outro'], (350, 413, 450, 452), MINT).sum())
    closing_sigma = int(color_mask(images['Closing hold'], (190, 360, 350, 540), MINT).sum())
    if quiet_level > .06 or speaking_level < .55 or speaking < quiet + 4:
        raise ValueError(f'Sigma should open its mouth on speech and rest during the pause ({speaking}, {quiet}).')
    if min(prediction, outro) < 950 or closing_sigma < 1800 or level('Follow outro') < .35:
        raise ValueError('Both Follow pops and the enlarged, speaking Sigma should be visible.')
    return {'speakingMouthPixels': speaking, 'quietMouthPixels': quiet, 'speakingLevel': speaking_level,
            'predictionPillPixels': prediction, 'outroPillPixels': outro, 'closingSigmaPixels': closing_sigma,
            'outroPopSeconds': round(cues['follow-outro'] / fps, 3)}


def check(images):
    spec = read_json(SOURCE / 'spec.json')
    work = ROOT / 'work' / spec['id']
    timeline = read_json(work / 'timeline' / 'draft.json')
    scales = check_decomposition()
    samples = {sample['name']: sample for sample in spec['review']['samples']}
    return {
        'singularValues': np.round(scales, 8).tolist(),
        **check_diagrams(images, scales),
        'predictionPause': check_prediction_pause(timeline),
        'chimePeaksHz': check_chimes(work / 'audio' / 'chimes.wav', timeline, spec['chimes']),
        'sigmaMotion': check_sigma(images, timeline, samples),
    }
