from dataclasses import dataclass

import numpy as np
from scipy.ndimage import find_objects, label


DIAGRAM = (45, 260, 495, 645)


@dataclass(frozen=True)
class Bounds:
    left: int
    top: int
    right: int
    bottom: int

    @property
    def width(self):
        return self.right - self.left

    @property
    def height(self):
        return self.bottom - self.top


def largest_piece(mask, name):
    components, count = label(mask)
    if count == 0:
        raise ValueError(f'The diagram is missing its {name}.')
    sizes = np.bincount(components.ravel())[1:]
    row, column = find_objects(components)[int(sizes.argmax())]
    return Bounds(column.start, row.start, column.stop, row.stop)


def piece_masks(image):
    red, green, blue = np.asarray(image.crop(DIAGRAM), dtype=np.int16).transpose(2, 0, 1)
    # Include the shaded fills after video compression so measurement labels stay separate.
    return {
        'mint': (green - red > 10) & (blue - red > 10) & (red < 86),
        'amber': (red - green > 10) & (green - blue > 20) & (red > 60),
        'coral': (red - green > 15) & (green - blue < 25) & (red > 35),
        'outline': (green > 105) & (green - red > 35) & (blue - red > 20),
    }


def check_outline(outline, square):
    left, top, right, bottom = square.left, square.top, square.right, square.bottom
    horizontal = (
        outline[top - 5:top + 5, left:right],
        outline[bottom - 5:bottom + 5, left:right],
    )
    vertical = (
        outline[top:bottom, left - 5:left + 5],
        outline[top:bottom, right - 5:right + 5],
    )
    return all(edge.any(axis=0).mean() > .7 for edge in horizontal) and all(
        edge.any(axis=1).mean() > .7 for edge in vertical
    )


def check_rectangle(masks):
    base = largest_piece(masks['mint'], 'mint rectangle')
    strip = largest_piece(masks['amber'], 'amber strip')
    corner = largest_piece(masks['coral'], 'coral corner')
    tolerance = 6  # Half-resolution pixels, including the outlines.
    if (strip.height < 3 * strip.width or abs(strip.left - base.right) > tolerance or
            abs(base.top - strip.top) > tolerance or abs(base.bottom - strip.bottom) > tolerance):
        raise ValueError('The turned amber strip must sit flush against the right of the mint rectangle.')
    if (corner.top <= max(base.bottom, strip.bottom) or
            abs(corner.width - strip.width) > tolerance or abs(corner.height - strip.width) > tolerance):
        raise ValueError('The discarded coral corner must be a separate square of the strip thickness.')
    return base, strip, corner


def check(images):
    opening = piece_masks(images['Starting square'])
    square = largest_piece(opening['mint'], 'starting square')
    if min(square.width, square.height) < 180 or abs(square.width - square.height) > 6:
        raise ValueError('The mint starting shape must have equal sides.')
    if not check_outline(opening['outline'], square):
        raise ValueError('The starting square must have a visible mint outline on all four sides.')

    cut = piece_masks(images['Bottom strip'])
    top = largest_piece(cut['mint'], 'main piece above the cut')
    bottom = largest_piece(cut['amber'], 'horizontal bottom strip')
    if (bottom.top <= top.bottom or abs(bottom.width - square.width) > 6 or
            abs(top.height + bottom.height - square.height) > 6 or
            abs(bottom.height / square.height - 3 / 50) > .02):
        raise ValueError('The bottom cut must separate a full-width strip three units tall.')

    removed = piece_masks(images['Removed corner'])
    detached = largest_piece(removed['coral'], 'removed coral corner')
    horizontal = largest_piece(removed['amber'], 'horizontal strip left after removing the corner')
    if (detached.top <= horizontal.bottom or abs(detached.width - bottom.height) > 6 or
            abs(detached.height - bottom.height) > 6 or abs(horizontal.width - top.height) > 6):
        raise ValueError('The three-by-three corner must separate fully from the horizontal strip.')

    base, strip, _ = check_rectangle(piece_masks(images['Rectangle width']))
    ratio = (strip.right - base.left) / base.height
    if (abs(strip.height - horizontal.width) > 6 or abs(strip.width - horizontal.height) > 6 or
            abs(ratio - 53 / 47) > .035):
        raise ValueError('The rotated strip must keep both dimensions and yield the 53 by 47 rectangle.')

    _, general_strip, general_corner = check_rectangle(piece_masks(images['General identity']))
    return {
        'startingSquarePixels': [square.width, square.height],
        'horizontalStripPixels': [horizontal.width, horizontal.height],
        'verticalStripPixels': [strip.width, strip.height],
        'rectangleWidthToHeight': round(ratio, 3),
        'generalStripWidthPixels': general_strip.width,
        'generalCornerPixels': [general_corner.width, general_corner.height],
    }
