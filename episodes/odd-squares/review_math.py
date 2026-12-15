import numpy as np
from scipy.ndimage import label as connected_components


COLORS = ((197, 169, 255), (255, 210, 119), (140, 230, 207), (255, 165, 141))


def check(images):
    tile_counts = []
    for stage in range(1, 5):
        board = np.asarray(images[f'{stage} × {stage}'].crop((107, 271, 433, 550)), dtype=np.int16)
        counts = []
        for color in COLORS:
            mask = np.max(np.abs(board - color), axis=2) < 28
            components, _ = connected_components(mask)
            sizes = np.bincount(components.ravel())[1:]
            counts.append(int(np.count_nonzero(sizes >= 1800)))
        expected = [2 * layer + 1 if layer < stage else 0 for layer in range(len(COLORS))]
        if counts != expected:
            raise ValueError(f'Stage {stage} shows {counts} tiles by color, expected {expected}.')
        tile_counts.append(counts)
    return {'tileCountsByColor': tile_counts}
