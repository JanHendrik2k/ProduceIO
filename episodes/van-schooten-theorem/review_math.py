import math
import wave

import numpy as np

from pipeline.project import load_episode, read_json


# The encoded review frames are 540 by 960.
DIAGRAM = (45, 282, 495, 713)
DIAGRAM_ORIGIN = np.array([270., 497.5])
SCENE_SCALE = np.array([50., -50.])
PROOF_SHIFT = np.array([0., .8])
COLORS = {
    'gold': (255, 210, 121),
    'blue': (133, 200, 255),
    'pink': (255, 164, 205),
    'lavender': (198, 180, 255),
    'mint': (137, 247, 208),
}
SIGMA_MINT = (117, 214, 187)
MOUTH_INK = (23, 49, 55)


def color_mask(image, box, color, tolerance=32):
    pixels = np.asarray(image.crop(box), dtype=np.int16)
    return np.max(np.abs(pixels - color), axis=2) <= tolerance


def pixel_count(image, box, color, tolerance=32):
    return int(color_mask(image, box, color, tolerance).sum())


def degrees(first, vertex, last):
    u, v = first - vertex, last - vertex
    cosine = np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v))
    return math.degrees(math.acos(np.clip(cosine, -1, 1)))


def check_construction(points):
    a, b, c, p, turned_p = points
    rotation = np.array([[.5, math.sqrt(3) / 2], [-math.sqrt(3) / 2, .5]])
    if not np.allclose(b + rotation @ (a - b), c) or not np.allclose(b + rotation @ (p - b), turned_p):
        raise ValueError('The 60° turn about B must carry A to C and P to P′.')
    lengths = np.linalg.norm([a - p, c - turned_p, b - p, p - turned_p, c - p], axis=1)
    ap, cp_prime, bp, pp_prime, pc = lengths
    angle_60 = degrees(turned_p, p, b)
    angle_120 = degrees(b, p, c)
    if not np.allclose([ap, bp, cp_prime, angle_60, angle_120], [cp_prime, pp_prime, pp_prime + pc, 60, 120]):
        raise ValueError('The equal lengths and straight angle do not hold in the drawn construction.')
    return {'inscribedDegrees': round(angle_120, 2), 'adjacentDegrees': round(angle_60, 2),
            'originalLengths': [round(float(length), 3) for length in (ap, bp, pc)]}


def path_coverage(image, points, color):
    mask = color_mask(image, (0, 0, *image.size), COLORS[color])
    positions = (points + PROOF_SHIFT) * SCENE_SCALE + DIAGRAM_ORIGIN
    return round(float(np.mean([mask[y - 4:y + 5, x - 4:x + 5].any()
                                for x, y in np.rint(positions).astype(int)])), 3)


def segment_coverage(image, first, last, color):
    t = np.linspace(.15, .85, 36)[:, None]
    return path_coverage(image, (1 - t) * first + t * last, color)


def arc_coverage(image, center, radius, start, sweep, color):
    angles = start + np.linspace(.1, .9, 36) * math.radians(sweep)
    points = center + radius * np.column_stack((np.cos(angles), np.sin(angles)))
    return path_coverage(image, points, color)


def bearing(first, last):
    x, y = last - first
    return math.atan2(y, x)


def check_math_frames(images, points):
    a, b, c, p, turned_p = points
    evidence = {}
    for name in ('Three strings at opening', 'Dot slides'):
        counts = {color: pixel_count(images[name], DIAGRAM, COLORS[color])
                  for color in ('gold', 'blue', 'pink')}
        if min(counts.values()) < 65:
            raise ValueError(f'Missing a colored length in {name}: {counts}.')
        evidence[name] = counts

    opening = color_mask(images['Three strings at opening'], DIAGRAM, COLORS['gold'])
    slide = color_mask(images['Dot slides'], DIAGRAM, COLORS['gold'])
    if (opening ^ slide).sum() < 100:
        raise ValueError('The dot and its attached length should visibly move along the arc.')
    paths = {
        'Rotated copy': ((a, p, 'gold'), (turned_p, c, 'gold')),
        'Two equal blue segments': ((b, p, 'blue'), (turned_p, p, 'blue')),
        'Final equation': ((a, p, 'gold'), (turned_p, p, 'blue'), (p, c, 'pink')),
    }
    coverage = {}
    for name, segments in paths.items():
        coverage[name] = [segment_coverage(images[name], *segment) for segment in segments]
        if min(coverage[name]) < .55:
            raise ValueError(f'An encoded segment is missing or has the wrong color in {name}: {coverage[name]}.')
    major_frame = images['Major arc and inscribed angle']
    major_arc = arc_coverage(major_frame, np.zeros(2), np.linalg.norm(a),
                             math.radians(-30), 240, 'lavender')
    large_angle = arc_coverage(major_frame, p, .77, bearing(p, c), 120, 'lavender')
    small_angle = arc_coverage(images['Straight angle'], p, .77, bearing(p, b), 60, 'mint')
    angles = {'majorArc240Degrees': major_arc, 'inscribed120Degrees': large_angle,
              'adjacent60Degrees': small_angle}
    if min(angles.values()) < .55:
        raise ValueError(f'The angle markers are missing or have the wrong color: {angles}.')

    equation = {color: pixel_count(images['Final equation'], (100, 711, 440, 755), COLORS[color])
                for color in ('gold', 'blue', 'pink')}
    if min(equation.values()) < 35:
        raise ValueError(f'The three lengths need color-matched labels in the final equation: {equation}.')
    return {'openingStringPixels': evidence, 'encodedSegmentCoverage': coverage,
            'encodedAngleCoverage': angles, 'finalEquationPixels': equation}


def check_follow_timing(timeline):
    fps, lead = timeline['fps'], timeline['voiceFrom']
    cues = timeline['cues']
    mid = cues['follow-think']
    outro = cues['follow-outro']
    first = math.ceil(mid - .23 * fps)
    last = math.ceil(mid + 1.66 * fps)
    words = [word for group in timeline['captions'] for line in group['lines'] for word in line]
    before = max(word['to'] for word in words if word['from'] < mid)
    after = next(word for word in words if word['from'] > mid)
    quiet = np.asarray(timeline['voiceEnvelope'][first - lead:last - lead])
    if not (10 * fps <= first and last <= 25 * fps and before <= first and last <= after['from']
            and after['text'] == 'It' and len(quiet) == last - first and np.mean(quiet < .06) >= .95):
        raise ValueError(f'The first Follow pop does not fit in the quiet prediction beat: '
                         f'{before, first, last, after["from"]} frames.')
    closing = [word for word in words if word['from'] >= outro]
    if [word['text'] for word in closing] != ['Follow', 'for', 'more!'] or closing[0]['from'] != outro:
        raise ValueError('The final Follow pop must start on the final spoken line.')
    if timeline['duration'] < math.ceil(outro + 1.66 * fps):
        raise ValueError('The final Follow pop needs time to finish.')
    return {
        'predictionPauseSeconds': round((after['from'] - before) / fps, 3),
        'predictionPopSeconds': round(mid / fps, 3),
        'outroPopSeconds': round(outro / fps, 3),
    }


def check_chimes(path, timeline, chimes):
    with wave.open(str(path), 'rb') as track:
        rate = track.getframerate()
        audio = np.frombuffer(track.readframes(track.getnframes()), dtype='<i2')
    peaks = {}
    for cue in ('follow-think', 'follow-outro'):
        start = round(timeline['cues'][cue] * rate / timeline['fps'])
        before = audio[start - rate // 40:start]
        attack = audio[start:start + rate // 80]
        tone = audio[start:start + rate // 5]
        peak = int(np.abs(np.fft.rfft(tone * np.hanning(len(tone)), n=rate)).argmax())
        if chimes[cue] != 987.77 or before.any() or max(abs(attack)) < 150 or abs(peak - 987.77) > 4:
            raise ValueError(f'The {cue} chime needs a 987.77 Hz tone starting on the pop frame.')
        peaks[cue] = peak
    return peaks


def check_sigma(images, timeline, review_samples):
    mid = images['Follow during prediction']
    outro = images['Centered Sigma with Follow']
    hold = images['Closing hold']
    middle_actor = pixel_count(mid, (190, 185, 255, 263), SIGMA_MINT)
    closing_actor = pixel_count(hold, (195, 402, 345, 568), SIGMA_MINT)
    middle_pop = pixel_count(mid, (284, 198, 382, 233), SIGMA_MINT)
    closing_pop = pixel_count(outro, (372, 464, 468, 500), SIGMA_MINT)
    if min(middle_pop, closing_pop) < 250 or middle_actor < 250 or closing_actor < middle_actor * 2:
        raise ValueError('Show both mint Follow pops alongside Sigma and enlarge Sigma for the outro.')
    speaking_sample = next(sample for sample in review_samples if sample['name'] == 'Centered Sigma with Follow')
    speaking_frame = timeline['cues']['follow-outro'] + speaking_sample['offsetFrames'] - timeline['voiceFrom']
    level = timeline['voiceEnvelope'][speaking_frame]
    mouth = (246, 425, 276, 449)
    speaking_mouth = pixel_count(outro, mouth, MOUTH_INK, 15)
    quiet_mouth = pixel_count(hold, mouth, MOUTH_INK, 15)
    if level < .35 or speaking_mouth < quiet_mouth + 14:
        raise ValueError(f'Sigma should visibly speak the final line (level {level}, '
                         f'speaking/quiet mouth pixels {speaking_mouth}/{quiet_mouth}).')
    return {'predictionPillPixels': middle_pop, 'outroPillPixels': closing_pop,
            'normalSigmaPixels': middle_actor, 'closingSigmaPixels': closing_actor,
            'outroSpeechLevel': level, 'speakingMouthPixels': speaking_mouth, 'quietMouthPixels': quiet_mouth}


def check(images):
    episode = load_episode('van-schooten-theorem')
    timeline = read_json(episode.work / 'timeline' / 'draft.json')
    scene = episode.module(episode.spec['manim']['source'], 'van_schooten_scene')
    points = [np.asarray(getattr(scene, name))[:2] for name in ('A', 'B', 'C', 'P', 'P_PRIME')]
    return {
        'construction': check_construction(points),
        **check_math_frames(images, points),
        'followTiming': check_follow_timing(timeline),
        'chimePeaksHz': check_chimes(episode.work / 'audio' / 'chimes.wav', timeline, episode.spec['chimes']),
        'sigmaMotion': check_sigma(images, timeline, episode.spec['review']['samples']),
    }
