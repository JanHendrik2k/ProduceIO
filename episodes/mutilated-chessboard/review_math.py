import numpy as np


# The review pipeline decodes 540 × 960 RGB frames.
MAIN_BOARD = (270, 467.5, 43)
LEFT_BOARD = (156.5, 467.5, 21.875)
RIGHT_BOARD = (383.5, 467.5, 21.875)
CELLS = tuple((row, col) for row in range(8) for col in range(8))
DIAGONAL_HOLES = frozenset(((0, 0), (7, 7)))
ROW_HOLES = frozenset(((0, 0), (0, 7)))
LEFTOVER = frozenset(((0, 1), (7, 6)))
WHITE = (232, 244, 251)
MINT = (177, 236, 216)
GOLD = (244, 196, 108)
BLUE = (107, 184, 239)
EYE = (246, 250, 245)
PUPIL = (23, 49, 55)


def cell_center(board, cell):
    x, y, spacing = board
    row, col = cell
    return x + (col - 3.5) * spacing, y + (row - 3.5) * spacing


def region(image, left, top, right, bottom):
    box = tuple(round(edge) for edge in (left, top, right, bottom))
    return np.asarray(image.crop(box), dtype=np.int16)


def near_color(pixels, color, tolerance):
    return np.max(np.abs(pixels - color), axis=2) <= tolerance


def colored_pixels(image, box, color, tolerance):
    return int(near_color(region(image, *box), color, tolerance).sum())


def color_class(red, green, blue):
    if max(red, green, blue) <= 52:
        return 'empty'
    if red - blue > 40 and red - green > 16:
        return 'gold'
    if blue - red > 55 and green - red > 35:
        return 'blue'
    return 'neutral'


def cell_color(image, board, cell):
    x, y = cell_center(board, cell)
    radius = .14 * board[2]
    pixels = region(image, x - radius, y - radius, x + radius, y + radius)
    return color_class(*np.median(pixels, axis=(0, 1)))


def check_board(image, name, board, holes=(), colored=True):
    counts = {}
    for cell in CELLS:
        actual = cell_color(image, board, cell)
        target = 'empty' if cell in holes else ('gold' if sum(cell) % 2 == 0 else 'blue')
        if target != 'empty' and not colored:
            target = 'neutral'
        if actual != target:
            raise ValueError(f'{name} shows {actual} at row {cell[0] + 1}, column {cell[1] + 1}; expected {target}.')
        counts[actual] = counts.get(actual, 0) + 1
    return counts


def tile_pairs(holes):
    pairs = []
    for row in range(8):
        columns = [col for col in range(8) if (row, col) not in holes]
        for left, right in zip(columns[::2], columns[1::2]):
            if right != left + 1:
                raise ValueError('The shown row tiling has a gap.')
            pairs.append(((row, left), (row, right)))
    return pairs


def check_tile_stroke(image, board, cells, color, tolerance, minimum):
    (x1, y1), (x2, y2) = (cell_center(board, cell) for cell in cells)
    x, y = (x1 + x2) / 2, (y1 + y2) / 2
    spacing = board[2]
    thickness = .34 * spacing
    reach = .48 * spacing
    if y1 == y2:
        boxes = ((x - thickness, y - reach, x + thickness, y - .22 * spacing),
                 (x - thickness, y + .22 * spacing, x + thickness, y + reach))
    else:
        boxes = ((x - reach, y - thickness, x - .22 * spacing, y + thickness),
                 (x + .22 * spacing, y - thickness, x + reach, y + thickness))
    edge_pixels = [colored_pixels(image, box, color, tolerance) for box in boxes]
    if min(edge_pixels) < minimum:
        raise ValueError(f'The domino spanning {cells} lost a long edge ({edge_pixels} highlighted pixels).')
    return int(sum(edge_pixels))


def verify_tiles(image, board, holes, excluded=()):
    pairs = tile_pairs(set(holes) | set(excluded))
    if 2 * len(pairs) + len(holes) + len(excluded) != len(CELLS):
        raise ValueError('The displayed domino pairing does not account for the board.')
    return sum(check_tile_stroke(image, board, pair, MINT, 47, 6) for pair in pairs)


def cell_mark_pixels(image, cell, color, radius, tolerance, minimum):
    x, y = cell_center(MAIN_BOARD, cell)
    count = colored_pixels(image, (x - radius, y - radius, x + radius, y + radius), color, tolerance)
    if count < minimum:
        raise ValueError(f'The mark on {cell} is missing ({count} highlighted pixels).')
    return count


def verify_sigma(images):
    eyes = (253, 200, 280, 213)
    mouth = (259, 211, 276, 220)
    blink = colored_pixels(images['Sigma blinks'], eyes, EYE, 39)
    reopen = colored_pixels(images['Eyes reopened'], eyes, EYE, 39)
    quiet = colored_pixels(images['Eyes reopened'], mouth, PUPIL, 21)
    talking = colored_pixels(images['Sigma speaks'], mouth, PUPIL, 21)
    if reopen < 24 or blink >= .65 * reopen:
        raise ValueError(f'Sigma did not visibly blink and reopen its eyes ({blink}, {reopen} eye pixels).')
    if talking < quiet + 3:
        raise ValueError(f'Sigma did not visibly open its mouth as Daniel speaks ({quiet}, {talking} mouth pixels).')
    return {
        'blinkEyePixels': blink,
        'reopenedEyePixels': reopen,
        'quietMouthPixels': quiet,
        'speakingMouthPixels': talking,
    }


def check(images):
    boards = {
        name: check_board(images[name], name, MAIN_BOARD, holes, colored)
        for name, holes, colored in (
            ('Opening board', (), False),
            ('Opposite corners removed', DIAGONAL_HOLES, False),
            ('Same-color holes', DIAGONAL_HOLES, True),
            ('Full color count', (), True),
            ('Unequal color counts', DIAGONAL_HOLES, True),
            ('Two uncovered blue squares', DIAGONAL_HOLES, True),
            ('Adjacent corners removed', ROW_HOLES, True),
            ('Complete tiling', ROW_HOLES, True),
        )
    }
    for side, board, holes in (('left', LEFT_BOARD, DIAGONAL_HOLES), ('right', RIGHT_BOARD, ROW_HOLES)):
        name = f'Final comparison ({side})'
        boards[name] = check_board(images['Final comparison'], name, board, holes)

    rule = {}
    for name, other in (('Horizontal domino', (3, 4)), ('Vertical domino', (4, 3))):
        covered = ((3, 3), other)
        colors = [cell_color(images[name], MAIN_BOARD, cell) for cell in covered]
        if colors != ['gold', 'blue']:
            raise ValueError(f'{name} covers {colors}; expected one square of each color.')
        rule[name] = check_tile_stroke(images[name], MAIN_BOARD, covered, WHITE, 47, 10)

    leftover_frame = images['Two uncovered blue squares']
    pairs = verify_tiles(leftover_frame, MAIN_BOARD, DIAGONAL_HOLES, LEFTOVER)
    complete = verify_tiles(images['Complete tiling'], MAIN_BOARD, ROW_HOLES)
    diagonal_marks = [
        cell_mark_pixels(images['Same-color holes'], cell, GOLD, 20, 75, 24)
        for cell in sorted(DIAGONAL_HOLES)
    ]
    adjacent_marks = [
        cell_mark_pixels(images['Adjacent corners removed'], cell, color, 20, 75, 24)
        for cell, color in (((0, 0), GOLD), ((0, 7), BLUE))
    ]
    leftover_marks = [cell_mark_pixels(leftover_frame, cell, WHITE, 16, 55, 24) for cell in sorted(LEFTOVER)]
    return {
        'decodedBoardCounts': boards,
        'ruleTileEdgePixels': rule,
        'pairingTileEdgePixels': {'30 dominoes': pairs, '31 dominoes': complete},
        'cornerOutlinePixels': {'opposite corners': diagonal_marks, 'same row': adjacent_marks},
        'unmatchedBlueMarkPixels': leftover_marks,
        'sigmaMotion': verify_sigma(images),
    }
