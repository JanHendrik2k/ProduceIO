import numpy as np

from pipeline.project import load_episode, read_json


SIGMA_MINT = (117, 214, 187)
GOLD = (245, 188, 105)
MINT = (131, 245, 200)


def simulate_bouncing(positions, velocities, times):
    """Exact 1D elastic collision simulation of identical ants on [0, 100].
    Since colliding identical ants merely swap velocities, the sorted multiset
    of positions at any time t equals the sorted positions of non-interacting
    ghosts moving at initial velocities, restricted to [0, 100].
    """
    pos0 = np.asarray(positions, dtype=float)
    vel0 = np.asarray(velocities, dtype=float)
    results = []
    for t in times:
        x_ghost = pos0 + vel0 * t
        on_stick = np.sort(x_ghost[(x_ghost >= 0.0) & (x_ghost <= 100.0)])
        results.append(on_stick)
    return results


def verify_math():
    rng = np.random.default_rng(42)
    for _ in range(25):
        positions = np.sort(rng.uniform(0.0, 100.0, size=100))
        velocities = rng.choice([-1.0, 1.0], size=100)
        exit_times = np.where(velocities > 0, 100.0 - positions, positions)
        worst = float(np.max(exit_times))
        if worst > 100.0 + 1e-9:
            raise ValueError(f'Ant exit time {worst} exceeds 100 s.')
        remaining_at_100 = simulate_bouncing(positions, velocities, [100.001])[0]
        if len(remaining_at_100) != 0:
            raise ValueError('Ants remained on the stick after 100 s.')
    # Exact worst case: ant at 0 facing right
    worst_rem_before = simulate_bouncing([0.0], [1.0], [99.9])[0]
    worst_rem_after = simulate_bouncing([0.0], [1.0], [100.001])[0]
    if len(worst_rem_before) != 1 or len(worst_rem_after) != 0:
        raise ValueError('Worst-case 100 cm boundary check failed.')
    return 100.0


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
    episode = load_episode('ants-on-a-stick')
    timeline = read_json(episode.work / 'timeline' / 'draft.json')
    return {
        'maxExitSeconds': verify_math(),
        'predictionPauseSeconds': verify_follow(timeline),
        'closingSigmaInkRatio': verify_pop_frames(images),
    }
