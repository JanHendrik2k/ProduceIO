import numpy as np

from pipeline.project import load_episode, read_json


LIT = (115, 208, 252)
KEEP = (120, 228, 190)
DARK = (48, 67, 89)
SIGMA = (117, 214, 187)
RING_CENTER = (270, 492.5)
PIXELS_PER_UNIT = 50


def switches(lights):
    remaining = list(lights)
    next_keep = 0
    order = []
    while len(remaining) > 1:
        off = (next_keep + 1) % len(remaining)
        order.append(remaining.pop(off))
        next_keep = off % len(remaining)
    return order, remaining[0]


def verify_proof():
    order, winner = switches(range(1, 14))
    if order[:5] != [2, 4, 6, 8, 10] or winner != 11:
        raise ValueError('The thirteen-light example does not match the alternating count.')
    remaining = [11, 12, 13, 1, 3, 5, 7, 9]
    if switches(remaining) != (order[5:], 11):
        raise ValueError('The relaid circle must continue the same count at light 11.')
    for count in range(1, 257):
        largest_power = 1 << (count.bit_length() - 1)
        expected = 2 * (count - largest_power) + 1
        if switches(range(1, count + 1))[1] != expected:
            raise ValueError(f'The halving shortcut failed for {count} lights.')
    return order


def verify_follow(timeline):
    fps = timeline['fps']
    cues = timeline['cues']
    mid = cues['follow-mid']
    begin, end = mid - round(.23 * fps), mid + round(1.66 * fps)
    words = [word for group in timeline['captions'] for line in group['lines'] for word in line]
    last = max(word['to'] for word in words if word['from'] < mid)
    next_word = min(word['from'] for word in words if word['from'] >= mid)
    voice_start = timeline['voiceFrom']
    motion = np.asarray(timeline['voiceEnvelope'][begin - voice_start:end - voice_start])
    if not (10 * fps <= last <= begin < end <= next_word <= 25 * fps):
        raise ValueError('The first Soft Pop must fit inside the prediction pause between 10 and 25 seconds.')
    if not motion.size or np.mean(motion < .05) < .90:
        raise ValueError('The first follow prompt overlaps audible narration.')
    follow = cues['follow-outro']
    if follow != words[-3]['from'] or timeline['duration'] - follow < round(1.66 * fps):
        raise ValueError('The closing Soft Pop must sync to the final spoken line and finish on screen.')
    return round((next_word - last) / fps, 3)


def color_count(image, position, radius, colors):
    x, y = position
    box = (round(x - radius), round(y - radius), round(x + radius), round(y + radius))
    pixels = np.asarray(image.crop(box), dtype=np.int16)
    return sum(int((np.max(np.abs(pixels - color), axis=2) <= 30).sum()) for color in colors)


def verify_lamps(images, scene):
    def compare(name, order, lit, kept=()):
        for number, (x, y, _) in scene.lamp_positions(order).items():
            center = (RING_CENTER[0] + x * PIXELS_PER_UNIT, RING_CENTER[1] - y * PIXELS_PER_UNIT)
            colors = [KEEP] if number in kept else [LIT, KEEP] if number in lit else [DARK]
            expected = color_count(images[name], center, 29, colors)
            bright = color_count(images[name], center, 29, [KEEP, LIT])
            if expected < 45 or (number not in lit and number not in kept and bright > 35):
                raise ValueError(f'{name}: light {number} does not show its expected state.')

    full_ring = range(1, 14)
    compare('Opening ring', full_ring, full_ring)
    compare('First switch', full_ring, set(full_ring) - {2}, [1])
    compare('Wrap skips a dark light', full_ring, range(3, 14, 2))
    compare('First four survivors', range(1, 9), [1, 3, 5, 7])
    relaid = [11, 12, 13, 1, 3, 5, 7, 9]
    compare('Next keep is eleven', full_ring, relaid, [11])
    compare('Eight relaid lights', relaid, relaid, [11])
    for name in ('Eight-light winner', 'Eleven wins'):
        if color_count(images[name], RING_CENTER, 66, [KEEP]) < 140:
            raise ValueError(f'{name}: the survivor should be centered and highlighted.')
    return {'openingLamps': 13, 'firstLapLit': [1, 3, 5, 7], 'relaidCountingOrder': relaid}


def verify_pop_frames(images):
    mid = images['Prediction pop']
    outro = images['Outro follow pop']
    mid_pop = color_count(mid, (350, 249), 37, [SIGMA])
    outro_pop = color_count(outro, (396, 480), 37, [SIGMA])
    mid_presenter = color_count(mid, (270, 249), 36, [SIGMA])
    outro_presenter = color_count(outro, (270, 480), 78, [SIGMA])
    if min(mid_pop, outro_pop) < 700 or outro_presenter < 3 * mid_presenter:
        raise ValueError('The mid-video and closing Soft Pops or the enlarged closing Sigma are missing.')
    return round(outro_presenter / max(1, mid_presenter), 2)


def check(images):
    episode = load_episode('josephus-problem')
    timeline = read_json(episode.work / 'timeline' / 'draft.json')
    scene = episode.module('manim/lights.py', 'josephus_lights')
    return {
        'switchOffOrder': verify_proof(),
        'predictionPauseSeconds': verify_follow(timeline),
        'closingSigmaInkRatio': verify_pop_frames(images),
        **verify_lamps(images, scene),
    }
