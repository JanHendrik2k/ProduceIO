import numpy as np

MINT = (117, 214, 187)
WHITE = (246, 250, 245)
GOLD = (255, 209, 122)
LAVENDER = (183, 171, 245)
DARK = (23, 49, 55)


def color_mask(image, area, color, tolerance):
    pixels = np.asarray(image.crop(area), dtype=np.int16)
    return np.max(np.abs(pixels - color), axis=2) < tolerance


def count(image, area, color, tolerance=32):
    return int(np.count_nonzero(color_mask(image, area, color, tolerance)))


def pupil_bias(image):
    offsets = []
    for region in ((246, 169, 264, 191), (264, 169, 283, 191)):
        eye = color_mask(image, region, WHITE, 42)
        pupil = color_mask(image, region, DARK, 17)
        y, x = np.nonzero(eye)
        if not len(x):
            raise ValueError('The open eye is missing.')
        _, black_x = np.nonzero(pupil[y.min():y.max() + 1, x.min():x.max() + 1])
        if not len(black_x):
            raise ValueError('The pupil is missing.')
        offsets.append(float(black_x.mean() + x.min() - x.mean()))
    return np.mean(offsets)


def check(images):
    eyes = (245, 169, 283, 191)
    mouth = (253, 187, 276, 201)
    blink = count(images['Blink'], eyes, WHITE, 47)
    reopened = count(images['Eyes reopened'], eyes, WHITE, 47)
    if reopened < 110 or blink > .37 * reopened:
        raise ValueError(f'Sigma did not visibly close and reopen its eyes ({blink}, {reopened}).')

    quiet = count(images['Quiet smile'], mouth, DARK, 25)
    talking = count(images['Talking'], mouth, DARK, 25)
    if talking < quiet + 6:
        raise ValueError(f'The mouth does not visibly open with speech ({quiet}, {talking}).')

    look = pupil_bias(images['Gaze toward terms']) - pupil_bias(images['Quiet smile'])
    if look < .75:
        raise ValueError('The pupils did not move toward the right-hand term.')

    checks = [
        ('answer', 'Answer appears', (245, 492, 336, 565), GOLD),
        ('lower limit', 'Lower limit', (62, 527, 135, 568), LAVENDER),
        ('first number', 'Lower limit', (192, 475, 223, 511), LAVENDER),
        ('upper limit', 'Upper limit', (83, 415, 115, 452), LAVENDER),
        ('last number', 'Upper limit', (353, 475, 382, 511), LAVENDER),
        ('summand', 'Every term', (125, 469, 165, 518), MINT),
        ('final result', 'Final hold', (407, 469, 476, 518), GOLD),
    ]
    evidence = {}
    for label, name, area, color in checks:
        pixels = count(images[name], area, color)
        if pixels < 35:
            raise ValueError(f'{label} did not appear in {name} ({pixels} highlighted pixels).')
        evidence[label] = pixels
    return {
        'sigmaMotion': {
            'blinkEyePixels': blink, 'reopenedEyePixels': reopened,
            'quietMouthPixels': quiet, 'talkingMouthPixels': talking,
            'pupilShiftPixels': round(look, 2),
        },
        'mathEvidencePixels': evidence,
    }
