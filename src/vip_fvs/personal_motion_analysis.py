"""Measure residual motion on decoded samples."""
from PIL import Image, ImageChops


def alignment(previous, current):
    """Compare a fixed center crop under small global translations, in 64px space."""
    def luma(image):
        return image.convert("L").resize((64, 64), Image.Resampling.BOX)

    base = luma(previous).crop((4, 4, 60, 60))
    other = luma(current)

    def error(dx, dy):
        crop = other.crop((4 + dx, 4 + dy, 60 + dx, 60 + dy))
        histogram = ImageChops.difference(base, crop).histogram()
        return sum(i * count for i, count in enumerate(histogram)) / (56 * 56)

    initial = error(0, 0)
    residual, _, dx, dy = min((error(x, y), abs(x) + abs(y), x, y)
                              for x in range(-4, 5) for y in range(-4, 5))
    return {"shift_64px": [dx, dy], "residual_luma": round(residual, 3),
            "unaligned_luma": round(initial, 3)}


def peak_samples(samples):
    """Bracket the strongest residual change between adjacent observed bins."""
    best, pair, start = 0, None, 0
    for a, b in zip(samples, samples[1:]):
        if b[1] != a[1] + 1:
            continue
        residual = alignment(a[2], b[2])["residual_luma"]
        if residual > best:
            best = residual
            pair = [a[0], b[0]]
            start = max(0, min(a[1] - 1, samples[-1][1] - 3))
    if pair is None:
        return [], None
    return [row for row in samples if start <= row[1] < start + 4], pair
