"""Compare authorized in-window preview cards."""
from fractions import Fraction


def _visual_card(inspect, hit):
    import base64
    import io
    from PIL import Image

    response = inspect(library_id=hit["library_id"], source_ref=hit["occurrence_id"],
                       window_fingerprint=hit["window_fingerprint"], max_frames=1)
    if response.get("status") != "OK":
        return None
    if not _matches_window(response["bundle"], hit):
        return None
    raw = base64.b64decode(response["images"][0]["data_base64"], validate=True)
    with Image.open(io.BytesIO(raw)) as img:
        rgb = img.convert("RGB")
        layout = rgb.resize((16, 16), Image.Resampling.BOX)
        # Emphasize saturated details without letting gray walls dominate the palette.
        hue = [0.0] * 12
        pixels = rgb.resize((64, 64)).convert("HSV").tobytes()
        for h, sat, value in zip(pixels[0::3], pixels[1::3], pixels[2::3]):
            hue[((h * 12 + 128) // 256) % 12] += (sat / 255) ** 2 * (value / 255)
        mass = sum(hue)
        return layout, [x / max(mass, 1) for x in hue], mass / 4096


def _distances(reference, card):
    from PIL import ImageChops, ImageStat

    delta = ImageStat.Stat(ImageChops.difference(reference[0], card[0])).mean
    distance = sum(delta) / (3 * 255)
    color = sum(abs(a - b) for a, b in zip(reference[1], card[1])) / 2
    weight = min(0.45, 12 * min(reference[2], card[2]))
    combined = (1 - weight) * distance + weight * color
    return distance, combined


_MAX_CARD_LIMIT = 24
_MAX_INSPECT_ATTEMPTS = 32


def _other_hits(hits, target):
    target_ref = target["review_ref"]
    return [hit for hit in hits if hit["review_ref"] != target_ref]


def _scored_hit(reference, card, hit):
    distance, combined = _distances(reference, card)
    return {
        **hit,
        "rgb_layout_distance": round(distance, 6),
        "visual_distance": round(combined, 6),
    }


def _inspect_candidates(inspect, reference, others, limit):
    max_attempts = min(len(others), limit * 2, _MAX_INSPECT_ATTEMPTS)
    ranked, cursor = [], 0
    while cursor < max_attempts and len(ranked) < limit:
        card = _visual_card(inspect, others[cursor])
        if card is not None:
            ranked.append(_scored_hit(reference, card, others[cursor]))
        cursor += 1
    return ranked, cursor


def _rank_by_card(inspect, hits, target, limit=8):
    reference = _visual_card(inspect, target)
    if reference is None:
        return None
    effective_limit = max(0, min(limit, _MAX_CARD_LIMIT))
    others = _other_hits(hits, target)
    ranked, cursor = _inspect_candidates(inspect, reference, others, effective_limit)
    ranked.sort(key=lambda item: item["visual_distance"])
    unavailable = cursor - len(ranked)
    return ranked + others[cursor:], len(ranked), unavailable


def _matches_window(bundle, hit):
    frame, = bundle["frames"]
    actual = (bundle["generation"], frame["source_ref"], frame["library_id"], frame["window_fingerprint"])
    expected = (hit["generation"], hit["occurrence_id"], hit["library_id"], hit["window_fingerprint"])
    if actual != expected:
        return False
    stamp = Fraction(frame["pts"] * frame["timebase_num"], frame["timebase_den"])
    unit = Fraction(hit["timebase_num"], hit["timebase_den"])
    return hit["start_pts"] * unit <= stamp < hit["end_pts_exclusive"] * unit
