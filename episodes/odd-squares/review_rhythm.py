import json
from pathlib import Path

import numpy as np
from scipy.ndimage import label as connected_components


PALETTE = json.loads(Path(__file__).with_name('palette-rhythm.json').read_text(encoding='utf-8'))
COLORS = [tuple(bytes.fromhex(color.removeprefix('#'))) for color in PALETTE['tiles']]


def check(images):
    counts_by_stage = []
    for stage in range(1, 5):
        board = np.asarray(images[f'{stage} × {stage}'].crop((40, 251, 500, 592)), dtype=np.int16)
        counts = []
        for color in COLORS:
            mask = np.max(np.abs(board - color), axis=2) < 34
            components, _ = connected_components(mask)
            sizes = np.bincount(components.ravel())[1:]
            counts.append(int(np.count_nonzero(sizes >= 1300)))
        expected = [2 * layer + 1 if layer < stage else 0 for layer in range(len(COLORS))]
        if counts != expected:
            raise ValueError(f'Rhythm cut stage {stage} shows {counts} tiles by color, expected {expected}.')
        counts_by_stage.append(counts)
    return {'tileCountsByColor': counts_by_stage}
