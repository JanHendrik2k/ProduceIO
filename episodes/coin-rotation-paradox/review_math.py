import math
from pathlib import Path

import numpy as np

from pipeline.project import read_json


GOLD = (255, 209, 122)
BLUE = (120, 202, 255)
MINT = (162, 232, 205)
INK = (10, 13, 18)
MOUTH = (23, 49, 55)

# The encoded review frames are half the size of the composition.
FIXED = np.array([270, 461.5])
RADIUS = 59


def direction(angle):
    return np.array([math.cos(angle), -math.sin(angle)])


def orbit_center(angle):
    return FIXED + 2 * RADIUS * direction(angle)


def color_mask(pixels, color, tolerance=45):
    return np.max(np.abs(pixels - color), axis=2) <= tolerance


def rim_coverage(mask, center):
    angles = np.linspace(0, math.tau, 360, endpoint=False)
    offsets = np.array([np.cos(angles), -np.sin(angles)])
    x, y = np.rint(center[:, None, None] + offsets[:, None, :] *
                   np.arange(RADIUS - 3, RADIUS + 4)[None, :, None]).astype(int)
    return float(np.mean(mask[y, x].any(axis=0)))


def check_opening(pixels):
    # A centered pair has its point of contact at the middle of the screen.
    mask = np.max(np.abs(pixels - INK), axis=2) >= 35
    rims = [rim_coverage(mask, FIXED + np.array([offset, 0])) for offset in (-RADIUS, RADIUS)]
    if min(rims) < .78:
        raise ValueError(f'The opening shot is missing a centered, tangent coin ({rims}).')
    return [round(value, 3) for value in rims]


def arrow_pixels(mask, center, angle, near, far):
    ys, xs = np.nonzero(mask)
    offsets = np.column_stack((xs, ys)) - center
    axis = direction(angle)
    forward = offsets @ axis
    sideways = offsets @ np.array([-axis[1], axis[0]])
    return int(np.count_nonzero((forward >= near) & (forward <= far) & (np.abs(sideways) < 8)))


def check_arrow(pixels, color, center, angle, near, far, label):
    mask = color_mask(pixels, color)
    on_axis = arrow_pixels(mask, center, angle, near, far)
    opposite = arrow_pixels(mask, center, angle + math.pi, near, far)
    if on_axis < 15 or on_axis < opposite + 10:
        raise ValueError(f'{label} is missing the expected arrow bearing ({on_axis}, {opposite} pixels).')
    return on_axis


def check_rims(pixels, angles, minimum, maximum):
    blue = rim_coverage(color_mask(pixels, BLUE), FIXED)
    gold_mask = color_mask(pixels, GOLD)
    gold = max(rim_coverage(gold_mask, orbit_center(angle)) for angle in angles)
    if not all(minimum <= value <= maximum for value in (blue, gold)) or abs(blue - gold) > .15:
        raise ValueError(f'The blue and gold rims have unequal or unexpected highlighted lengths ({blue:.2f}, {gold:.2f}).')
    return [round(blue, 3), round(gold, 3)]


def frame_for(timeline, sample):
    if 'cue' in sample:
        return timeline['cues'][sample['cue']] + sample.get('offsetFrames', 0)
    return round(sample['seconds'] * timeline['fps'])


def turn(frame, first, last, amount):
    progress = min(1, max(0, (frame - first) / (last - first)))
    return amount * (1 - math.cos(math.pi * progress)) / 2


def check_sigma(images, timeline, samples):
    # The two samples are taken before the narrator moves up for the rolling shot.
    mouth = (slice(277, 290), slice(254, 276))
    quiet = int(color_mask(images['Opening pair'][mouth], MOUTH, 22).sum())
    voice_frame = frame_for(timeline, samples['Sigma speaks']) - timeline['voiceFrom']
    speech_level = timeline['voiceEnvelope'][voice_frame]
    speaking = int(color_mask(images['Sigma speaks'][mouth], MOUTH, 22).sum())
    if speech_level < .6 or quiet < 2 or speaking < quiet + 4:
        raise ValueError(f'Sigma’s mouth does not open with the audible narration ({quiet}, {speaking} pixels at {speech_level:.2f}).')
    return {'quietMouthPixels': quiet, 'speakingMouthPixels': speaking, 'speechLevel': speech_level}


def check(images):
    episode = Path(__file__).resolve().parent
    spec = read_json(episode / 'spec.json')
    timeline = read_json(episode.parents[1] / 'work' / spec['id'] / 'timeline' / 'draft.json')
    cues = timeline['cues']
    samples = {sample['name']: sample for sample in spec['review']['samples']}
    pixels = {name: np.asarray(frame, dtype=np.int16) for name, frame in images.items()}
    opening = check_opening(pixels['Opening pair'])

    moving_frame = frame_for(timeline, samples['Quarter-lap motion'])
    moving_angle = turn(moving_frame, cues['move-first'], cues['half'], math.pi)
    gold_bearings = {
        name: check_arrow(pixels[name], GOLD, orbit_center(angle), math.pi + 2 * angle, 29, 44, name)
        for name, angle in (
            ('Quarter-lap motion', moving_angle),
            ('Half lap, first spin', math.pi),
            ('Full lap, second spin', math.tau),
        )
    }

    reference_frame = frame_for(timeline, samples['Blue reference in motion'])
    reference_angle = turn(reference_frame, cues['reference-roll'], cues['compare'] - 12, math.tau)
    blue_bearings = {
        name: check_arrow(pixels[name], BLUE, FIXED, angle, 16, 52, name)
        for name, angle in (('Inward blue arrow', 0), ('Blue reference in motion', reference_angle))
    }

    sweep_frame = frame_for(timeline, samples['Rims sweep together'])
    sweep_angle = turn(sweep_frame, cues['rims'], cues['rim-full'], math.tau)
    fraction = sweep_angle / math.tau
    # Segment encoding can round a motion boundary by one frame. The moving
    # center travels several pixels per frame during this part of the sweep.
    near_sweep = [turn(sweep_frame + offset, cues['rims'], cues['rim-full'], math.tau)
                  for offset in range(-2, 3)]
    swept_rims = check_rims(pixels['Rims sweep together'], near_sweep, max(.1, fraction - .15), fraction + .15)
    full_rims = check_rims(pixels['Equal rims at one lap'], (math.tau,), .86, 1)

    final = pixels['Final reading hold'][652:695]
    sum_terms = [
        int(color_mask(final[:, position - 48:position + 48], color).sum())
        for position, color in zip((140, 270, 400), (BLUE, GOLD, MINT))
    ]
    if min(sum_terms) < 35:
        raise ValueError(f'The final equation is missing a colored term ({sum_terms} pixels).')

    return {
        'openingRimCoverage': opening,
        'goldBearingPixels': gold_bearings,
        'blueReferencePixels': blue_bearings,
        'sweptRimCoverage': swept_rims,
        'fullRimCoverage': full_rims,
        'finalSumTermPixels': sum_terms,
        'sigmaMotion': check_sigma(pixels, timeline, samples),
    }
