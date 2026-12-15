import math

import numpy as np

GOLD = (255, 208, 101)
AQUA = (97, 240, 223)
LILAC = (181, 161, 255)
SCALE = 1052 / 9.6


def screen(x, y):
    return round((540 + SCALE * x) / 2), round((402 + 986.25 / 2 - SCALE * y) / 2)


def picture(x, y):
    return screen(.67 * x, .10 + .67 * y)


def chart(x, y):
    return screen(-.53 + .89 * x, -.66 + .89 * y)


def count_color(image, position, color, radius=9):
    x, y = position
    pixels = np.asarray(image.crop((x - radius, y - radius, x + radius, y + radius)), dtype=np.int16)
    close = np.max(np.abs(pixels - color), axis=2) < 38
    return int(np.count_nonzero(close))


def check(images):
    angle = math.radians(37)
    rotated = (3 * math.cos(angle) - math.sin(angle), 3 * math.sin(angle) + math.cos(angle))
    stages = [
        ('Initial pixel', 'First frame', picture(3, 1), GOLD, 20),
        ('Pixel moving in first half-second', 'Immediate slide', picture(2.35, 1), GOLD, 18),
        ('Opening quarter turn', 'Quarter turn by 3s', picture(-1, 3), GOLD, 20),
        ('Target visible before proof', 'Target before proof', chart(-1, 3), GOLD, 16),
        ('First horizontal step', 'First step', chart(2, 1), GOLD, 26),
        ('Middle step reaches target height', 'Height reached', chart(2, 3), GOLD, 26),
        ('Last slide reaches target point', 'At the target', chart(-1, 3), GOLD, 26),
        ('Second quarter turn', 'Full image again', picture(-1, 3), GOLD, 20),
        ('37-degree turn', 'Second angle', picture(*rotated), GOLD, 20),
        ('First horizontal trace', 'At the target', chart(2.5, 1), LILAC, 16),
        ('Vertical trace', 'At the target', chart(2, 2), AQUA, 16),
        ('Final horizontal trace', 'At the target', chart(.5, 3), LILAC, 16),
    ]
    evidence = {}
    for name, sample, position, color, minimum in stages:
        count = count_color(images[sample], position, color)
        if count < minimum:
            raise ValueError(f'{name} did not appear where expected in {sample} ({count} pixels).')
        evidence[name] = count

    if count_color(images['Immediate slide'], picture(3, 1), GOLD) >= 18:
        raise ValueError('The opening pixel has not moved off its first-frame position.')
    return {'rotationEvidencePixels': evidence}
