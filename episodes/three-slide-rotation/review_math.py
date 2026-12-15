import numpy as np

AMBER = (255, 197, 104)
VIOLET = (163, 145, 255)
CYAN = (86, 228, 217)


def visible_color(image, color, point, radius=9):
    x, y = point
    patch = np.asarray(image.crop((x - radius, y - radius, x + radius, y + radius)), dtype=np.int16)
    return int(np.count_nonzero(np.max(np.abs(patch - color), axis=2) < 42))


def picture(x, y):
    return round((540 + 56 * x) / 2), round((865 - 56 * y) / 2)


def proof(x, y):
    return round((503 + 88 * x) / 2), round((913 - 88 * y) / 2)


def check(images):
    stages = (
        ('First picture slide', picture(2, 1)),
        ('Second picture slide', picture(2, 3)),
        ('First quarter turn', picture(-1, 3)),
        ('Start point', proof(3, 1)),
        ('First point slide', proof(2, 1)),
        ('Second point slide', proof(2, 3)),
        ('Final point', proof(-1, 3)),
        ('Whole picture turned', picture(-1, 3)),
    )
    evidence = {}
    for sample, location in stages:
        count = visible_color(images[sample], AMBER, location)
        if count < 18:
            raise ValueError(f'The gold pixel did not reach its expected coordinates in {sample} ({count} pixels).')
        evidence[sample] = count

    final_proof = images['Quarter turn proof']
    legs = (
        ('First horizontal trace', VIOLET, proof(2.5, 1)),
        ('Vertical trace', CYAN, proof(2, 2)),
        ('Final horizontal trace', VIOLET, proof(.5, 3)),
    )
    for name, color, location in legs:
        count = visible_color(final_proof, color, location)
        if count < 12:
            raise ValueError(f'{name} was missing from the quarter-turn proof ({count} pixels).')
        evidence[name] = count
    return {'rotationEvidencePixels': evidence}
