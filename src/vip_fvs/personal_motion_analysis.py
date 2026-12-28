"""Measure residual motion on decoded samples."""
from statistics import median

from PIL import Image, ImageChops


def _motion_hint(shifted, contrast, residual, initial):
    if contrast > max(6, residual):
        return "LOCAL_WITH_SHIFT" if shifted else "LOCAL_CHANGE"
    if shifted and residual < initial * 0.5:
        return "GLOBAL_SHIFT"
    return "AMBIGUOUS" if residual > 1 else "STILL"


def _supported_shift(base, other, dx, dy):
    """Require improvement across the frame, not just one moving patch."""
    def tiles(x, y):
        crop = other.crop((4 + x, 4 + y, 60 + x, 60 + y))
        return ImageChops.difference(base, crop).resize((4, 4), Image.Resampling.BOX).tobytes()

    if not (dx or dy):
        return 0, 0
    support = sum(a > b for a, b in zip(tiles(0, 0), tiles(dx, dy)))
    return (dx, dy) if support >= 8 else (0, 0)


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
    best, _, dx, dy = min((error(x, y), abs(x) + abs(y), x, y)
                          for x in range(-4, 5) for y in range(-4, 5))
    dx, dy = _supported_shift(base, other, dx, dy)
    residual = best if dx or dy else initial
    aligned = other.crop((4 + dx, 4 + dy, 60 + dx, 60 + dy))
    delta = ImageChops.difference(base, aligned)
    tiles = sorted(delta.resize((4, 4), Image.Resampling.BOX).tobytes())
    contrast = sum(tiles[-3:]) / 3 - median(tiles)
    hint = _motion_hint(bool(dx or dy), contrast, residual, initial)
    return {"motion_hint": hint, "local_contrast": round(contrast, 3),
            "shift_64px": [dx, dy], "residual_luma": round(residual, 3),
            "unaligned_luma": round(initial, 3)}


def peak_samples(samples):
    """Bracket the strongest residual change between adjacent observed bins."""
    best, pair, start = 0, None, 0
    for a, b in zip(samples, samples[1:]):
        if b[1] != a[1] + 1:
            continue
        metrics = alignment(a[2], b[2])
        # Retain an ambiguous fallback if there is no localized change.
        score = metrics["residual_luma"] / 255
        if metrics["motion_hint"].startswith("LOCAL"):
            score += metrics["local_contrast"]
        if score > best:
            best = score
            pair = [a[0], b[0]]
            start = max(0, min(a[1] - 1, samples[-1][1] - 3))
    if pair is None:
        return [], None
    return [row for row in samples if start <= row[1] < start + 4], pair
