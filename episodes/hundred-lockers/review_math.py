import numpy as np

from pipeline.project import load_episode, read_json


SIGMA_MINT = (117, 214, 187)


def simulate_lockers(n=100):
    """Toggle lockers 1..n for students 1..n and return the list of open locker numbers."""
    open_state = [False] * (n + 1)
    for student in range(1, n + 1):
        for locker in range(student, n + 1, student):
            open_state[locker] = not open_state[locker]
    return [i for i in range(1, n + 1) if open_state[i]]


def verify_math():
    open_lockers = simulate_lockers(100)
    expected = [k * k for k in range(1, 11)]
    if open_lockers != expected:
        raise ValueError(f'Expected open lockers {expected}, got {open_lockers}.')
    div_12 = [d for d in range(1, 13) if 12 % d == 0]
    div_16 = [d for d in range(1, 17) if 16 % d == 0]
    if len(div_12) != 6 or len(div_16) != 5:
        raise ValueError('Divisor counts for 12 and 16 did not match 6 and 5.')
    return len(open_lockers)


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
    episode = load_episode('hundred-lockers')
    timeline = read_json(episode.work / 'timeline' / 'draft.json')
    return {
        'openLockerCount': verify_math(),
        'predictionPauseSeconds': verify_follow(timeline),
        'closingSigmaInkRatio': verify_pop_frames(images),
    }
