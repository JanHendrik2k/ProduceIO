import math
import wave
from fractions import Fraction

import numpy as np

from pipeline.project import load_episode, read_json


MINT = (117, 214, 187)
GOLD = (255, 209, 122)
BLUE = (117, 200, 243)
FREE_DATE = (80, 145, 130)
CALENDAR_ORIGIN = (270, 447)


def review_follow(episode, timeline):
    fps = timeline['fps']
    lead = timeline['voiceFrom']
    mid, outro = (timeline['cues'][cue] for cue in ('follow-mid', 'follow-outro'))
    start, end = math.ceil(mid - .23 * fps), math.ceil(mid + 1.66 * fps)
    words = [word for group in timeline['captions'] for line in group['lines'] for word in line]
    before = max(word['to'] for word in words if word['from'] < mid)
    after = next(word for word in words if word['from'] > mid)
    quiet = np.array(timeline['voiceEnvelope'][start - lead:end - lead])
    if not (10 * fps <= start < end <= 25 * fps and before <= start and end <= after['from']
            and after['text'] == "It's" and len(quiet) == end - start and np.mean(quiet < .06) >= .95):
        raise ValueError('The first Soft Pop must fit inside the quiet prediction beat at 10–25 seconds.')

    closing = [word for word in words if word['from'] >= outro]
    if [word['text'] for word in closing] != ['Follow', 'for', 'more!'] or closing[0]['from'] != outro:
        raise ValueError('The closing Soft Pop must begin with the last spoken line.')
    if timeline['duration'] < math.ceil(outro + 1.66 * fps):
        raise ValueError('Hold the outro until the Soft Pop finishes.')

    with wave.open(str(episode.work / 'audio/chimes.wav'), 'rb') as track:
        rate = track.getframerate()
        audio = np.frombuffer(track.readframes(track.getnframes()), dtype='<i2')
    for frame in (mid, outro):
        offset = round(frame * rate / fps)
        tone = audio[offset:offset + rate // 5]
        peak = int(np.abs(np.fft.rfft(tone * np.hanning(len(tone)), n=rate)).argmax())
        if audio[offset - rate // 40:offset].any() or abs(peak - 987.77) > 4:
            raise ValueError('Each bling must start on its Soft Pop cue at 987.77 Hz.')

    return {'predictionPauseSeconds': (after['from'] - before) / fps,
            'predictionPopSeconds': mid / fps, 'outroPopSeconds': outro / fps}


def proof_values(scene):
    no_match = math.prod(Fraction(365 - used, 365) for used in range(23))
    if (len(scene.person_centers()) != 23 or len(list(scene.calendar_centers())) != 365
            or len(set(scene.TAKEN_DATES)) != 22 or not math.isclose(scene.NO_MATCH, float(no_match))):
        raise ValueError('The proof needs 23 people, 365 dates, 22 taken dates, and the exact bar split.')
    if not (1 - no_match * Fraction(365, 343) < Fraction(1, 2) < 1 - no_match):
        raise ValueError('The first majority chance of a shared birthday should occur at 23 people.')
    return {'possiblePairs': math.comb(23, 2), 'noMatchPercent': round(float(no_match) * 100, 6),
            'atLeastOneMatchPercent': round(float(1 - no_match) * 100, 6)}


def color_mask(pixels, color):
    return np.max(np.abs(np.asarray(pixels, dtype=np.int16) - color), axis=-1) < 42


def check_encoded_proof(images, scene):
    # The checker receives half-size frames. Manim uses 100 composition pixels per unit.
    heads = scene.person_centers()[:, :2] + (0, .083)
    x, y = np.rint(heads * (50, -50) + (270, 463.5)).astype(int).T
    people = int(color_mask(np.asarray(images['23 people'])[y, x], BLUE).sum())
    if people != 23:
        raise ValueError('The opening room must show 23 people.')

    positions = np.array(list(scene.calendar_centers()))[:, :2]
    x, y = np.rint(positions * (50, -50) + CALENDAR_ORIGIN).astype(int).T
    stages = (('365 open dates', 0), ('One used date', 1),
              ('Two used dates', 2), ('22 used dates', 22))
    for name, taken in stages:
        dates = np.asarray(images[name])[y, x]
        marked = set(np.flatnonzero(color_mask(dates, GOLD)))
        available = int(color_mask(dates, FREE_DATE).sum())
        if marked != set(scene.TAKEN_DATES[:taken]) or available != 365 - taken:
            raise ValueError(f'The encoded calendar needs {taken} taken and {365 - taken} free dates at {name!r}.')

    pixels = np.asarray(images['50.7% match'])
    strip = pixels[CALENDAR_ORIGIN[1], 93:447]
    gold_width = int(color_mask(strip, GOLD).sum())
    mint_width = int(color_mask(strip, MINT).sum())
    expected = scene.BAR_WIDTH * 50 * scene.NO_MATCH
    if abs(gold_width - expected) > 6 or abs(mint_width - (scene.BAR_WIDTH * 50 - expected)) > 6:
        raise ValueError('The encoded bar must split at 49.3 percent gold and 50.7 percent mint.')

    return {'encodedPeople': people, 'encodedTakenDates': [taken for _, taken in stages],
            'encodedProbabilityBarPixels': {'noMatch': gold_width, 'match': mint_width}}


def check_encoded_sigma(images, timeline, samples):
    mid = images['Prediction']
    speaking = images['Follow shot']
    closing = images['Closing hold']
    mid_pill = int(color_mask(mid.crop((327, 223, 420, 255)), MINT).sum())
    outro_pill = int(color_mask(speaking.crop((374, 416, 467, 448)), MINT).sum())
    actor = int(color_mask(mid.crop((235, 210, 305, 283)), MINT).sum())
    larger_actor = int(color_mask(closing.crop((200, 380, 340, 535)), MINT).sum())
    if min(mid_pill, outro_pill) < 700 or actor < 450 or larger_actor < 2.5 * actor:
        raise ValueError('Keep both Soft Pops visible and enlarge the centered Sigma in the closing shot.')

    sample = next(item for item in samples if item['name'] == 'Follow shot')
    speech = timeline['cues']['follow-outro'] + sample['offsetFrames'] - timeline['voiceFrom']
    if timeline['voiceEnvelope'][speech] < .30:
        raise ValueError('Sample the closing narrator during an audible syllable.')
    return {'predictionPillPixels': mid_pill, 'outroPillPixels': outro_pill,
            'narratorPixels': actor, 'closingNarratorPixels': larger_actor}


def check(images):
    episode = load_episode('birthday-paradox')
    scene = episode.module(episode.spec['manim']['source'], 'birthday_proof_scene')
    timeline = read_json(episode.work / 'timeline/draft.json')
    return {**proof_values(scene), **check_encoded_proof(images, scene),
            'followTiming': review_follow(episode, timeline),
            'sigmaMotion': check_encoded_sigma(images, timeline, episode.spec['review']['samples'])}
