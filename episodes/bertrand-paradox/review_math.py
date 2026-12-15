import numpy as np


def count_color(image, color, region, tolerance=38):
    pixels = np.asarray(image.crop(region), dtype=np.int16)
    distance = np.max(np.abs(pixels - color), axis=2)
    return int(np.count_nonzero(distance < tolerance))


TEAL = (105, 224, 195)
GOLD = (246, 186, 99)
WHITE = (232, 231, 222)
MUTED = (105, 119, 134)


def check(images):
    tests = [
        ('long moving chord', 'Slide', TEAL, (112, 450, 428, 493), 78),
        ('perpendicular bisector', 'Bisected angle', TEAL, (260, 442, 280, 523), 28),
        ('120-degree sector', 'Three equal arcs', GOLD, (187, 540, 356, 630), 45),
        ('half-radius boundary', 'Winning disk', TEAL, (179, 348, 362, 532), 125),
        ('winning rim arc', 'Rim', TEAL, (211, 595, 330, 611), 58),
        ('right-angle marker', 'Right angle', WHITE, (382, 425, 403, 445), 9),
        ('winning radial segment', 'One half', TEAL, (279, 430, 345, 454), 38),
        ('points inside target', 'Midpoint scatter', TEAL, (208, 384, 328, 502), 45),
        ('points outside target', 'Midpoint scatter', MUTED, (343, 392, 404, 486), 12),
    ]
    results = {}
    for name, sample, color, region, minimum in tests:
        pixels = count_color(images[sample], color, region)
        if pixels < minimum:
            raise ValueError(f'{name} was not visible in {sample} ({pixels} highlighted pixels).')
        results[name] = pixels
    return {'geometryEvidencePixels': results}
