"""Check the party problem's graph cases and frame-synced follow prompts."""

import math
import wave
from itertools import combinations

import numpy as np

from pipeline.project import load_episode, read_json


MINT = (125, 233, 192)
GOLD = (255, 200, 115)
SIGMA = (117, 214, 187)
MOUTH = (23, 49, 55)
DIAGRAM_ORIGIN = (270, 467.5)


def triangle_count(edges, guests):
    return sum(
        set(combinations(trio, 2)) <= edges for trio in combinations(guests, 3)
    )


def check_graphs(scene):
    mint_spokes = set(scene.MINT_SPOKES)
    acquaintance_triangle = set(scene.CASE_MINT)
    stranger_triangle = set(scene.CASE_GOLD)
    endpoints = sorted(guest for host, guest in mint_spokes if host == 0)
    if len(endpoints) != 3 or len(mint_spokes) != 3:
        raise ValueError('The proof must keep three same-color connections from the selected guest.')
    if (len(acquaintance_triangle) != 3
            or len(acquaintance_triangle & mint_spokes) != 2
            or triangle_count(acquaintance_triangle, sorted([0, *endpoints])) != 1):
        raise ValueError('Case one must join two spoke endpoints to form a triangle with the host.')
    if stranger_triangle != set(combinations(endpoints, 2)):
        raise ValueError('Case two must join all three endpoints in the opposite color.')

    guests = range(5)
    pentagon, star = set(scene.PENTAGON), set(scene.STAR)
    if (len(pentagon) != 5 or len(star) != 5 or pentagon & star
            or pentagon | star != set(combinations(guests, 2))
            or triangle_count(pentagon, guests) or triangle_count(star, guests)):
        raise ValueError('The five-guest arrangement needs all ten pairs and no single-color triangle.')
    return {'proofEndpoints': endpoints, 'fiveGuestEdgesByColor': [len(pentagon), len(star)]}


def check_follow(episode, timeline):
    fps, lead = timeline['fps'], timeline['voiceFrom']
    mid, outro = (timeline['cues'][name] for name in ('follow-mid', 'follow-outro'))
    first = math.ceil(mid - .23 * fps)
    last = math.ceil(mid + 1.66 * fps)
    words = [word for caption in timeline['captions'] for line in caption['lines'] for word in line]
    before = max(word['to'] for word in words if word['from'] < mid)
    after = next(word for word in words if word['from'] > mid)
    quiet = np.asarray(timeline['voiceEnvelope'][first - lead:last - lead])
    if not (10 * fps <= first <= last <= 25 * fps and before <= first and last <= after['from']
            and after['text'] == "Let's" and np.mean(quiet < .06) >= .95):
        raise ValueError('The first Soft Pop must fit completely in the prediction pause at 10–25 seconds.')
    final_words = [word for word in words if word['from'] >= outro]
    if ([word['text'] for word in final_words] != ['Follow', 'for', 'more!']
            or final_words[0]['from'] != outro or timeline['duration'] < math.ceil(outro + 1.66 * fps)):
        raise ValueError('The last Soft Pop must begin on the last spoken line and finish inside the closing shot.')
    if max(timeline['voiceEnvelope'][outro - lead:final_words[-1]['to'] - lead]) < .5:
        raise ValueError('Sigma needs audible speech motion during the last line.')

    with wave.open(str(episode.work / 'audio' / 'chimes.wav'), 'rb') as track:
        sample_rate = track.getframerate()
        pcm = np.frombuffer(track.readframes(track.getnframes()), dtype='<i2')
    peaks = []
    for frame in (mid, outro):
        start = round(frame * sample_rate / fps)
        tone = pcm[start:start + sample_rate // 5]
        peak = int(np.abs(np.fft.rfft(tone * np.hanning(len(tone)), n=sample_rate)).argmax())
        if pcm[start - sample_rate // 40:start].any() or abs(peak - 987.77) > 4:
            raise ValueError('Each Soft Pop needs a 987.77 Hz chime starting on its cue frame.')
        peaks.append(peak)
    return {'predictionPauseSeconds': round((after['from'] - before) / fps, 3),
            'popTimesSeconds': [round(frame / fps, 3) for frame in (mid, outro)],
            'chimePeaksHz': peaks}


def color_mask(image, color, tolerance=32):
    return np.max(np.abs(np.asarray(image, dtype=np.int16) - color), axis=2) <= tolerance


def edge_coverage(mask, points, edges):
    coverage = []
    for a, b in edges:
        segment = np.linspace(points[a][:2], points[b][:2], 61)[10:-10]
        pixels = np.rint(segment * (50, -50) + DIAGRAM_ORIGIN).astype(int)
        hit = [mask[y - 2:y + 3, x - 2:x + 3].any() for x, y in pixels]
        coverage.append(round(float(np.mean(hit)), 3))
    return coverage


def check_rendered_graphs(images, scene):
    five_guests = 'Pentagon and star'
    left = scene.ring_points(5, 1.56, (-2.05, .12))
    right = scene.ring_points(5, 1.56, (2.05, .12))
    checks = {
        'mintSpokes': ('Three mint spokes', scene.FOCUS_POSITIONS, scene.MINT_SPOKES, MINT),
        'acquaintanceTriangle': ('Acquaintance trio', scene.FOCUS_POSITIONS, scene.CASE_MINT, MINT),
        'strangerTriangle': ('Stranger trio', scene.FOCUS_POSITIONS, scene.CASE_GOLD, GOLD),
        'swappedTriangle': ('Colors swapped', scene.FOCUS_POSITIONS, scene.CASE_GOLD, MINT),
        'pentagon': (five_guests, left, scene.PENTAGON, MINT),
        'star': (five_guests, right, scene.STAR, GOLD),
    }
    results = {}
    for name, (sample, points, edges, color) in checks.items():
        coverage = edge_coverage(color_mask(images[sample], color), points, edges)
        if min(coverage) < (.43 if color == GOLD else .75):
            raise ValueError(f'Encoded {name} has a missing or off-color edge: {coverage}.')
        results[name] = coverage
    return results


def check_rendered_sigma(images):
    prediction = images['Mid Follow']
    speaking = images['Speaking outro']
    closing = images['End frame']
    pills = [
        int(color_mask(prediction.crop((335, 227, 397, 254)), SIGMA).sum()),
        int(color_mask(speaking.crop((374, 444, 436, 469)), SIGMA).sum()),
    ]
    normal_body = int(color_mask(prediction.crop((214, 177, 312, 295)), SIGMA, 24).sum())
    closing_body = int(color_mask(closing.crop((152, 319, 389, 601)), SIGMA, 24).sum())
    speech_mouth = int(color_mask(speaking.crop((246, 400, 284, 445)), MOUTH, 12).sum())
    final_mouth = int(color_mask(closing.crop((246, 400, 284, 445)), MOUTH, 12).sum())
    if min(pills) < 500 or normal_body < 400 or closing_body < 2.5 * normal_body:
        raise ValueError('Both Soft Pops and the enlarged centered Sigma must be visible.')
    if speech_mouth < final_mouth + 12:
        raise ValueError('The encoded mouth does not visibly open with the closing line.')
    return {'popPixels': pills, 'sigmaBodyPixels': [normal_body, closing_body],
            'sigmaMouthPixels': [speech_mouth, final_mouth]}


def check(images):
    episode = load_episode('six-person-party')
    timeline = read_json(episode.work / 'timeline' / 'draft.json')
    scene = episode.module(episode.spec['manim']['source'], 'party_scene')
    return {
        **check_graphs(scene),
        'encodedGraphCoverage': check_rendered_graphs(images, scene),
        'encodedSigma': check_rendered_sigma(images),
        'followTiming': check_follow(episode, timeline),
    }
