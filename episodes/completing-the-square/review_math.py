"""Check the movement, the added area, and the two Follow cue windows."""

import wave

import numpy as np

from pipeline.project import ROOT, load_episode, read_json


DIAGRAM = (40, 275, 500, 665)
WORK = ROOT / 'work/completing-the-square'


def tile_pixels(image):
    red, green, blue = np.asarray(image.crop(DIAGRAM), dtype=np.int16).transpose(2, 0, 1)
    strip = (blue - red > 25) & (blue - green > 12) & (blue > 60)
    corner = (red - green > 2) & (green - blue > 12) & (red > 55)
    return strip, corner


def check_tiles(images, zoom):
    opening, _ = tile_pixels(images['Opening rectangle'])
    moved, empty = tile_pixels(images['Open corner'])
    _, filled = tile_pixels(images['Complete square'])
    _, recall = tile_pixels(images['Recap'])
    opening_count = int(opening.sum())
    moved_count = int(moved.sum())
    changed = int((opening ^ moved).sum())
    if opening_count < 4000 or not .88 <= moved_count / (opening_count * zoom**2) <= 1.12 or changed < 3000:
        raise ValueError(f'The blue strip must rearrange while retaining its area: {opening_count}, {moved_count}, {changed}.')

    empty_count, filled_count, recall_count = (int(mask.sum()) for mask in (empty, filled, recall))
    if filled_count - empty_count < 3000 or recall_count < 0.8 * filled_count:
        raise ValueError(f'The gold tile must visibly complete the corner and return on recap: '
                         f'{empty_count}, {filled_count}, {recall_count}.')

    return {
        'blueTilePixels': {'opening': opening_count, 'rearranged': moved_count, 'changed': changed},
        'goldCornerPixels': {'empty': empty_count, 'filled': filled_count, 'recap': recall_count},
    }


def check_follow_timing(timeline):
    fps, lead = timeline['fps'], timeline['voiceFrom']
    cues = timeline['cues']
    mid = cues['follow-mid'] / fps
    words = [word for group in timeline['captions'] for line in group['lines'] for word in line]
    question_end = next(word['to'] for word in words if word['text'] == 'square?' and word['from'] > cues['predict'])
    cut_start = next(word['from'] for word in words if word['text'] == 'Cut')
    if not 10 <= mid - .23 or not mid + 1.66 <= 25:
        raise ValueError(f'The first Follow prompt falls outside the 10–25 second window at {mid:.2f}s.')
    if question_end / fps > mid - .23 or cut_start / fps < mid + 1.66:
        raise ValueError('The first Follow animation must fit entirely in the prediction pause.')
    voice = timeline['voiceEnvelope']
    quiet = np.asarray(voice[question_end - lead + 3:cut_start - lead - 3])
    if quiet.size == 0 or np.mean(quiet < .06) < .85:
        raise ValueError('The prediction beat needs a quiet narration track.')
    follow_word = next(word for word in words if word['text'] == 'Follow')
    if follow_word['from'] != cues['follow-outro']:
        raise ValueError('The final Follow prompt must start with the spoken closing line.')

    return {
        'predictionPauseSeconds': round((cut_start - question_end) / fps, 3),
        'followCueSeconds': {'prediction': round(mid, 3), 'outro': round(cues['follow-outro'] / fps, 3)},
    }


def check_chimes(timeline):
    with wave.open(str(WORK / 'audio/chimes.wav'), 'rb') as track:
        rate = track.getframerate()
        audio = np.frombuffer(track.readframes(track.getnframes()), dtype='<i2')
    peaks = {}
    for cue in ('follow-mid', 'follow-outro'):
        start = round(timeline['cues'][cue] * rate / timeline['fps'])
        before = audio[start - rate // 40:start]
        attack = audio[start:start + rate // 80]
        tone = audio[start:start + rate // 5]
        peak = int(np.abs(np.fft.rfft(tone * np.hanning(len(tone)), n=rate)).argmax())
        if before.any() or np.max(np.abs(attack)) < 150 or abs(peak - 987.77) > 4:
            raise ValueError(f'The soft bling must play at the {cue} frame.')
        peaks[cue] = peak
    return {'chimePeaksHz': peaks}


def mint_pixels(image, box):
    color = np.array([117, 214, 187])
    pixels = np.asarray(image.crop(box), dtype=np.int16)
    return int((np.max(np.abs(pixels - color), axis=2) < 28).sum())


def check_narrator(images, timeline):
    mid = images['Prediction prompt']
    outro = images['Closing prompt']
    mid_pill = mint_pixels(mid, (315, 225, 422, 251))
    outro_pill = mint_pixels(outro, (352, 461, 453, 487))
    normal = mint_pixels(mid, (236, 203, 312, 275))
    closing = mint_pixels(images['Final hold'], (198, 398, 342, 568))
    level = timeline['voiceEnvelope'][timeline['cues']['follow-outro'] + 9 - timeline['voiceFrom']]
    if min(mid_pill, outro_pill) < 550 or normal < 500 or closing < 2.5 * normal or level < .35:
        raise ValueError(f'Show both pills and hold the enlarged Sigma during the spoken outro: '
                         f'{mid_pill}, {outro_pill}, {normal}, {closing}, {level}.')
    return {'sigmaMotion': {'normalPixels': normal, 'outroPixels': closing, 'outroSpeechLevel': level},
            'followPillPixels': {'prediction': mid_pill, 'outro': outro_pill}}


def check(images):
    episode = load_episode('completing-the-square')
    scene = episode.module(episode.spec['manim']['source'], 'completing_the_square_scene')
    timeline = read_json(WORK / 'timeline/draft.json')
    return {**check_tiles(images, scene.SQUARE_UNIT / scene.OPEN_UNIT),
            **check_follow_timing(timeline), **check_chimes(timeline),
            **check_narrator(images, timeline)}
