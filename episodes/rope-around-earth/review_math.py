import math
import numpy as np

from pipeline.project import load_episode, read_json


SIGMA_MINT = (117, 214, 187)
GAP_MINT = (131, 245, 200)
EARTH_BLUE = (121, 185, 255)
ROPE_GOLD = (245, 188, 105)


def verify_math():
    gap = 1.0 / (2.0 * math.pi)
    if not (0.159 < gap < 0.160):
        raise ValueError('The 1-meter circumference gap does not equal 1/(2π) ≈ 0.159 m.')
    for radius in (0.12, 6_371_000.0, 696_340_000.0):
        delta = (2.0 * math.pi * radius + 1.0) / (2.0 * math.pi) - radius
        if abs(delta - gap) > 1e-6:
            raise ValueError(f'Gap invariance failed for radius {radius}.')
    return round(gap * 100, 2)


def verify_follow(timeline):
    fps = timeline['fps']
    cues = timeline['cues']
    mid = cues['follow-pause']
    begin, end = mid - round(0.23 * fps), mid + round(1.66 * fps)
    words = [word for group in timeline['captions'] for line in group['lines'] for word in line]
    last = max(word['to'] for word in words if word['from'] < mid)
    next_word = min(word['from'] for word in words if word['from'] >= mid)
    voice_start = timeline['voiceFrom']
    motion = np.asarray(timeline['voiceEnvelope'][begin - voice_start:end - voice_start])
    if not (10 * fps <= last <= begin < end <= next_word <= 25 * fps):
        raise ValueError('The first Soft Pop must fit inside the prediction pause between 10 and 25 seconds.')
    if not motion.size or np.mean(motion < 0.05) < 0.90:
        raise ValueError('The first follow prompt overlaps audible narration.')
    follow = cues['follow-outro']
    if follow != words[-3]['from'] or timeline['duration'] - follow < round(1.66 * fps):
        raise ValueError('The closing Soft Pop must sync to the final spoken line and finish on screen.')
    return round((next_word - last) / fps, 3)


def color_count(image, position, radius, color):
    x, y = position
    box = (round(x - radius), round(y - radius), round(x + radius), round(y + radius))
    pixels = np.asarray(image.crop(box), dtype=np.int16)
    return int((np.max(np.abs(pixels - color), axis=2) <= 35).sum())


def verify_pop_frames(images):
    # Sampled frames are 540x960 (half of 1080x1920).
    mid = images['First Soft Pop']
    outro = images['Outro Soft Pop']
    mid_pop = color_count(mid, (356, 210), 40, SIGMA_MINT)
    outro_pop = color_count(outro, (400, 480), 40, SIGMA_MINT)
    mid_presenter = color_count(mid, (270, 210), 38, SIGMA_MINT)
    outro_presenter = color_count(outro, (270, 480), 82, SIGMA_MINT)
    if min(mid_pop, outro_pop) < 500 or outro_presenter < 3 * mid_presenter:
        raise ValueError('The mid-video and closing Soft Pops or the enlarged closing Sigma are missing.')
    return round(outro_presenter / max(1, mid_presenter), 2)


def check(images):
    episode = load_episode('rope-around-earth')
    timeline = read_json(episode.work / 'timeline' / 'draft.json')
    return {
        'gapCentimeters': verify_math(),
        'predictionPauseSeconds': verify_follow(timeline),
        'closingSigmaInkRatio': verify_pop_frames(images),
    }
