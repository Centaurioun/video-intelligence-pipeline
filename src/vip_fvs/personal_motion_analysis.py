"""Measure residual motion on decoded samples."""
import itertools
from statistics import median

from PIL import Image, ImageChops


def _is_int_coord(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _box_coords(active_box):
    if not isinstance(active_box, (tuple, list)) or len(active_box) != 4:
        raise ValueError("INVALID_ACTIVE_BOX")
    left, top, right, bottom = active_box
    coords = (left, top, right, bottom)
    if not all(map(_is_int_coord, coords)):
        raise ValueError("INVALID_ACTIVE_BOX")
    return coords


def crop_active_box(image, active_box=None):
    """Validate active_box against image bounds and crop, or return image when None."""
    if active_box is None:
        return image
    left, top, right, bottom = _box_coords(active_box)
    if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
        raise ValueError("INVALID_ACTIVE_BOX")
    return image.crop((left, top, right, bottom))


def _motion_hint(shifted, contrast, residual, initial):
    if contrast > max(6, residual):
        return "LOCAL_WITH_SHIFT" if shifted else "LOCAL_CHANGE"
    if shifted and residual < initial * 0.5:
        return "GLOBAL_SHIFT"
    return "AMBIGUOUS" if residual > 1 else "STILL"


def alignment(previous, current, *, active_box=None):
    """Compare a fixed center crop under small global translations, in 64px space."""
    prev_active = crop_active_box(previous, active_box)
    curr_active = crop_active_box(current, active_box)

    def luma(image):
        return image.convert("L").resize((64, 64), Image.Resampling.BOX)

    base = luma(prev_active).crop((4, 4, 60, 60))
    other = luma(curr_active)

    def error(dx, dy):
        crop = other.crop((4 + dx, 4 + dy, 60 + dx, 60 + dy))
        histogram = ImageChops.difference(base, crop).histogram()
        return sum(i * count for i, count in enumerate(histogram)) / (56 * 56)

    initial = error(0, 0)
    residual, _, dx, dy = min((error(x, y), abs(x) + abs(y), x, y)
                              for x in range(-4, 5) for y in range(-4, 5))
    aligned = other.crop((4 + dx, 4 + dy, 60 + dx, 60 + dy))
    delta = ImageChops.difference(base, aligned)
    tiles = sorted(delta.resize((4, 4), Image.Resampling.BOX).tobytes())
    contrast = sum(tiles[-3:]) / 3 - median(tiles)
    hint = _motion_hint(bool(dx or dy), contrast, residual, initial)
    return {"motion_hint": hint, "local_contrast": round(contrast, 3),
            "shift_64px": [dx, dy], "residual_luma": round(residual, 3),
            "unaligned_luma": round(initial, 3)}


def _sample_active_box(sample, shared_box):
    if len(sample) == 4 and sample[3] is not None:
        return sample[3]
    if shared_box is not None:
        return shared_box
    return sample[2].info.get("active_box")


def _pair_active_box(first, second, shared_box):
    box_a = _sample_active_box(first, shared_box)
    box_b = _sample_active_box(second, shared_box)
    if box_a != box_b:
        raise ValueError("MISMATCHED_ACTIVE_BOX")
    return box_a


def _pair_score(first, second, active_box):
    if second[1] != first[1] + 1:
        return 0
    box = _pair_active_box(first, second, active_box)
    metrics = alignment(first[2], second[2], active_box=box)
    # Retain an ambiguous fallback if there is no localized change.
    score = metrics["residual_luma"] / 255
    if metrics["motion_hint"].startswith("LOCAL"):
        score += metrics["local_contrast"]
    return score


def _best_peak(samples, active_box):
    best, pair, start = 0, None, 0
    for first, second in itertools.pairwise(samples):
        score = _pair_score(first, second, active_box)
        if score > best:
            best = score
            pair = [first[0], second[0]]
            start = max(0, min(first[1] - 1, samples[-1][1] - 3))
    return pair, start


def peak_samples(samples, *, active_box=None):
    """Bracket the strongest residual change between adjacent observed bins."""
    pair, start = _best_peak(samples, active_box)
    if pair is None:
        return [], None
    return [row for row in samples if start <= row[1] < start + 4], pair
