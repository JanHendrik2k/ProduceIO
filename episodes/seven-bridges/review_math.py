from collections import Counter
import math
import wave

import numpy as np

from pipeline.project import load_episode, read_json


# The decoded review samples are half the size of the composition.
DIAGRAM = (45, 267, 495, 647)
GOLD = (255, 210, 126)
MINT = (120, 224, 187)
BLUE = (110, 183, 220)
ROAD = (144, 169, 176)
DECK = (222, 214, 183)
SIGMA_MINT = (117, 214, 187)
MOUTH = (23, 49, 55)
MAP_ORIGIN = np.array([270, 457.5])


def check_topology(edges, route):
    historical = Counter({('A', 'B'): 2, ('A', 'C'): 2, ('A', 'D'): 1,
                          ('B', 'D'): 1, ('C', 'D'): 1})
    if Counter(tuple(sorted(edge)) for edge in edges) != historical:
        raise ValueError('Use all seven historical bridges, including each parallel bridge.')
    degrees = Counter(node for edge in edges for node in edge)
    odd = sorted(node for node, degree in degrees.items() if degree % 2)
    if len(odd) != 4:
        raise ValueError('The endpoint argument needs four odd regions.')

    current = 'C'
    visits = [current]
    remaining = set(range(len(edges)))
    for bridge in route:
        if bridge not in remaining or current not in edges[bridge]:
            raise ValueError('The example route must use a new bridge from its current region.')
        remaining.remove(bridge)
        first, last = edges[bridge]
        current = last if current == first else first
        visits.append(current)
    if len(remaining) != 1 or any(current in edges[bridge] for bridge in remaining):
        raise ValueError('The example route should get stuck with exactly one bridge left.')
    return {'degreeByRegion': dict(sorted(degrees.items())), 'oddRegions': odd,
            'exampleRoute': visits, 'unusedBridge': list(edges[remaining.pop()])}


def color_mask(image, color, tolerance=36):
    pixels = np.asarray(image, dtype=np.int16)
    return np.max(np.abs(pixels - color), axis=2) <= tolerance


def pixel_count(image, box, color, tolerance=36):
    return int(color_mask(image.crop(box), color, tolerance).sum())


def diagram_points(points):
    return np.asarray(points)[:, :2] * (50, -50) + MAP_ORIGIN


def path_coverage(image, paths, colors):
    coverage = []
    for index, (path, color) in enumerate(zip(paths, colors)):
        mask = color_mask(image, color)
        others = np.concatenate([line for i, line in enumerate(paths) if i != index])
        distances = np.linalg.norm(path[:, None, :] - others[None, :, :], axis=2)
        # Isolate the part of each bridge that could only belong to that bridge.
        isolated = path[np.min(distances, axis=1) > 7]
        if len(isolated) < 3:
            raise ValueError(f'Bridge {index + 1} needs a visibly separate stretch.')
        found = []
        for x, y in np.rint(isolated).astype(int):
            found.append(mask[y - 3:y + 4, x - 3:x + 4].any())
        coverage.append(round(float(np.mean(found)), 3))
    if min(coverage) < .55:
        raise ValueError(f'An encoded bridge stroke is missing or has the wrong color: {coverage}.')
    return coverage


def check_diagrams(images, scene):
    steps = np.linspace(.18, .82, 33)
    graph_paths = [diagram_points([path.point_from_proportion(step) for step in steps])
                   for path in scene.graph_paths()]
    if len(graph_paths) != len(scene.EDGES):
        raise ValueError('Show a separate graph connection for every bridge.')
    graph = path_coverage(images['Seven connections'], graph_paths, [ROAD] * len(graph_paths))

    map_paths = [diagram_points([(1 - step) * np.asarray(first) + step * np.asarray(last)
                                for step in steps])
                 for first, last in scene.MAP_BRIDGES]
    if len(map_paths) != len(scene.EDGES):
        raise ValueError('Show all seven bridge decks on the opening map.')
    opening = path_coverage(images['Opening map'], map_paths, [DECK] * len(map_paths))
    stranded = path_coverage(images['Six crossed, one left'], map_paths,
                             [MINT if i in scene.ROUTE else GOLD for i in range(len(map_paths))])

    arrival_box = (100, 410, 270, 465)
    departure_box = (270, 410, 440, 465)
    arrivals = pixel_count(images['Arrival and departure'], arrival_box, BLUE)
    departures = pixel_count(images['Arrival and departure'], departure_box, MINT)
    if min(arrivals, departures) < 65:
        raise ValueError('Show both an arrival and a departure in the paired crossing example.')

    left, top, right, bottom = DIAGRAM
    endpoint_pixels = [pixel_count(images['Two endpoints'], box, GOLD) for box in
                       ((left, top, 270, bottom), (270, top, right, bottom))]
    if min(endpoint_pixels) < 75:
        raise ValueError('Show one unmatched crossing at each endpoint.')

    highlights = {}
    for name in ('Four odd counts', 'Verdict'):
        stale_arrows = [pixel_count(images[name], box, color, 20) for box, color in
                        ((arrival_box, BLUE), (departure_box, MINT))]
        if max(stale_arrows) > 30:
            raise ValueError(f'Clear the example crossing arrows from the graph in {name}: {stale_arrows}.')
        nodes = {}
        for node, center in scene.NODES.items():
            x, y = np.rint(diagram_points([center])[0]).astype(int)
            nodes[node] = pixel_count(images[name], (x - 31, y - 31, x + 32, y + 32), GOLD)
        if min(nodes.values()) < 55:
            raise ValueError(f'All four odd regions must stay highlighted in {name}: {nodes}.')
        highlights[name] = nodes
    return {
        'encodedOpeningBridgeCoverage': opening,
        'encodedGraphBridgeCoverage': graph,
        'encodedAttemptBridgeCoverage': stranded,
        'pairedCrossingPixels': {'arrival': arrivals, 'departure': departures},
        'unpairedEndpointPixels': endpoint_pixels,
        'oddRegionHighlightPixels': highlights,
    }


def check_follow_timing(timeline):
    fps, lead = timeline['fps'], timeline['voiceFrom']
    mid, outro = (timeline['cues'][name] for name in ('follow-mid', 'follow-outro'))
    start, end = math.ceil(mid - .23 * fps), math.ceil(mid + 1.66 * fps)
    words = [word for group in timeline['captions'] for line in group['lines'] for word in line]
    before = max(word['to'] for word in words if word['from'] < mid)
    after = next(word for word in words if word['from'] > mid)
    quiet = np.asarray(timeline['voiceEnvelope'][start - lead:end - lead])
    if not (10 * fps <= start and end <= 25 * fps and before <= start and end <= after['from']
            and after['text'] == "Here's" and len(quiet) == end - start and np.mean(quiet < .06) >= .95):
        raise ValueError('The first Soft Pop needs to fit entirely inside the prediction pause at 10–25 seconds.')
    closing = [(word['text'], word['from']) for word in words if word['from'] >= outro]
    if [text for text, _ in closing] != ['Follow', 'for', 'more!'] or closing[0][1] != outro:
        raise ValueError('The last Soft Pop must begin with the last spoken line.')
    if timeline['duration'] < math.ceil(outro + 1.66 * fps):
        raise ValueError('Hold the outro until the Soft Pop animation finishes.')
    return {'predictionPauseSeconds': round((after['from'] - before) / fps, 3),
            'predictionPopSeconds': round(mid / fps, 3), 'outroPopSeconds': round(outro / fps, 3)}


def check_chimes(path, timeline, chimes):
    with wave.open(str(path), 'rb') as track:
        rate = track.getframerate()
        audio = np.frombuffer(track.readframes(track.getnframes()), dtype='<i2')
    detected = {}
    for cue in ('follow-mid', 'follow-outro'):
        offset = round(timeline['cues'][cue] * rate / timeline['fps'])
        before = audio[offset - rate // 40:offset]
        attack = audio[offset:offset + rate // 80]
        tone = audio[offset:offset + rate // 5]
        peak = int(np.abs(np.fft.rfft(tone * np.hanning(len(tone)), n=rate)).argmax())
        if chimes[cue] != 987.77 or before.any() or max(abs(attack)) < 150 or abs(peak - 987.77) > 4:
            raise ValueError(f'The {cue} cue needs a 987.77 Hz bling beginning on the pop frame.')
        detected[cue] = peak
    return detected


def check_sigma(images, timeline, samples):
    mid = images['First Soft Pop']
    outro = images['Speaking outro']
    mid_pill = pixel_count(mid, (314, 201, 402, 229), SIGMA_MINT)
    outro_pill = pixel_count(outro, (348, 445, 430, 472), SIGMA_MINT)
    middle_actor = pixel_count(mid, (223, 183, 310, 265), SIGMA_MINT)
    closing_actor = pixel_count(images['Final hold'], (185, 395, 340, 550), SIGMA_MINT)
    quiet_mouth = pixel_count(mid, (252, 199, 278, 211), MOUTH, 16)
    speaking_mouth = pixel_count(outro, (244, 408, 280, 429), MOUTH, 16)
    sample = next(sample for sample in samples if sample['name'] == 'Speaking outro')
    speaking_frame = timeline['cues']['follow-outro'] + sample['offsetFrames'] - timeline['voiceFrom']
    level = timeline['voiceEnvelope'][speaking_frame]
    if min(mid_pill, outro_pill) < 650 or closing_actor < 2.5 * middle_actor or middle_actor < 400:
        raise ValueError('Show both Soft Pop pills and hold the larger centered narrator in the closing shot.')
    if level < .35 or speaking_mouth < 2 * quiet_mouth + 12:
        raise ValueError(f'Sigma must visibly speak over the closing line ({level}, {speaking_mouth}, {quiet_mouth}).')
    return {'predictionPillPixels': mid_pill, 'outroPillPixels': outro_pill,
            'normalSigmaPixels': middle_actor, 'closingSigmaPixels': closing_actor,
            'quietMouthPixels': quiet_mouth, 'speakingMouthPixels': speaking_mouth,
            'outroSpeechLevel': level}


def check(images):
    episode = load_episode('seven-bridges')
    scene = episode.module(episode.spec['manim']['source'], 'seven_bridges_scene')
    timeline = read_json(episode.work / 'timeline' / 'draft.json')
    return {
        **check_topology(scene.EDGES, scene.ROUTE),
        **check_diagrams(images, scene),
        'followTiming': check_follow_timing(timeline),
        'chimePeaksHz': check_chimes(episode.work / 'audio' / 'chimes.wav', timeline, episode.spec['chimes']),
        'sigmaMotion': check_sigma(images, timeline, episode.spec['review']['samples']),
    }
