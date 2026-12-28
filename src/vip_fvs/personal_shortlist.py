"""Bounded, read-only candidate pools across independently authorized searches."""
import hashlib
import json
from fractions import Fraction
from itertools import zip_longest


def shortlist(search, library_ids, english_query, alternatives=1, seconds=30, reviewed_refs=None,
              similar_to=None, inspect=None, diverse=False):
    explicit_order = reviewed_refs is not None or similar_to
    if diverse and explicit_order:
        return dict(status="ERROR", error_code="MCP_ARGUMENTS_INVALID")
    needs_cards = similar_to or diverse
    if needs_cards and inspect is None:
        return dict(status="ERROR", error_code="VISUAL_DISCLOSURE_UNAUTHORIZED")
    top_k = 100 if reviewed_refs or similar_to else min(100, max(10, alternatives * 8))
    pages, unavailable = _fetch_pages(search, library_ids, english_query, top_k)
    if not pages:
        return dict(status="ERROR", error_code="DISCOVERY_FAILED", unavailable=unavailable)
    hits = _distinct_hits(pages, english_query)
    by_ref = {h["review_ref"]: h for h in hits}
    if reviewed_refs is not None:
        if any(ref not in by_ref for ref in reviewed_refs):
            return dict(status="ERROR", error_code="STALE_REVIEW")
        hits = [by_ref[ref] for ref in reviewed_refs]
    visual = {}
    if similar_to:
        if similar_to not in by_ref:
            return dict(status="ERROR", error_code="STALE_REVIEW")
        comparison = _rank_by_card(inspect, hits, by_ref[similar_to])
        if comparison is None:
            return dict(status="ERROR", error_code="FRAME_EVIDENCE_UNAVAILABLE")
        hits, unavailable_count = comparison
        visual = dict(visual_unavailable=unavailable_count, reference=similar_to,
                      comparison_limit=8, comparison="RGB_LAYOUT_HUE_V1")
    if diverse:
        hits, compared = _diversify(inspect, hits)
        visual = dict(comparison="RGB_LAYOUT_HUE_V1", compared=compared,
                      visual_unavailable=min(8, len(hits)) - compared)
    groups = _group_hits(hits, seconds, alternatives)
    return dict(status="OK", hits=hits, unavailable=unavailable, selections=groups,
                shortfall=alternatives - len(groups), requested_seconds=seconds,
                evidence="UNVERIFIED_CANDIDATES", **visual)


def _fetch_pages(search, library_ids, english_query, top_k):
    pages, unavailable = [], []
    for key in library_ids:
        result = search(library_id=key, query=english_query, mode="VIDEO",
                        top_k=top_k)
        if result.get("status") != "OK":
            unavailable.append(dict(library_id=key, error_code=result.get("error_code", "DISCOVERY_FAILED")))
            continue
        pages.append([(key, result["generation"], h) for h in result["hits"]])
    return pages, unavailable


def _distinct_hits(pages, english_query):
    # Scores from different models need not be calibrated. Alternate by local rank.
    seen, hits = set(), []
    for row in zip_longest(*pages):
        for item in row:
            if item is None or len(hits) >= 100:
                continue
            key, generation, hit = item
            digest = hit["source_sha256"]
            if not digest or digest in seen:
                continue
            seen.add(digest)
            fields = ("score", "evidence_class", "rank", "occurrence_id", "window_fingerprint", "stream_index",
                      "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den")
            identity = [key, generation, hit["occurrence_id"], hit["window_fingerprint"], english_query]
            ref = hashlib.sha256(json.dumps(identity).encode()).hexdigest()[:32]
            hits.append(dict(library_id=key, generation=generation, review_ref=ref,
                             **{k: hit[k] for k in fields if k in hit}))
    return hits


def _group_hits(hits, seconds, alternatives):
    groups, indices, duration = [], [], Fraction()
    for index, hit in enumerate(hits):
        indices.append(index)
        duration += Fraction((hit["end_pts_exclusive"] - hit["start_pts"]) * hit["timebase_num"],
                             hit["timebase_den"])
        if duration >= seconds:
            groups.append(dict(indices=indices, available_seconds=float(duration)))
            indices, duration = [], Fraction()
            if len(groups) == alternatives:
                break
    return groups


def _visual_card(inspect, hit):
    import base64
    import io
    from PIL import Image

    response = inspect(library_id=hit["library_id"], source_ref=hit["occurrence_id"],
                       window_fingerprint=hit["window_fingerprint"], max_frames=1)
    if response.get("status") != "OK":
        return None
    bundle = response["bundle"]
    frame, = bundle["frames"]
    if (bundle["generation"] != hit["generation"] or frame["source_ref"] != hit["occurrence_id"]
            or frame["library_id"] != hit["library_id"]
            or frame["window_fingerprint"] != hit["window_fingerprint"]):
        return None
    stamp = Fraction(frame["pts"] * frame["timebase_num"], frame["timebase_den"])
    unit = Fraction(hit["timebase_num"], hit["timebase_den"])
    if not hit["start_pts"] * unit <= stamp < hit["end_pts_exclusive"] * unit:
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


def _diversify(inspect, hits):
    # Preserve every source and the leading semantic match. Unavailable cards
    # retain their positions. Limit the effect of outliers and rank displacement.
    cards = {i: card for i, h in enumerate(hits[:8])
             if (card := _visual_card(inspect, h)) is not None}
    order = list(cards)
    if len(order) < 3:
        return hits, len(order)
    selected = [order[0]]
    remaining = order[1:]
    while remaining:
        def priority(i):
            nearest = min(_distances(cards[i], cards[j])[1] for j in selected)
            return min(nearest, 0.30) - 0.025 * i
        chosen = max(remaining, key=priority)
        selected.append(chosen)
        remaining.remove(chosen)
    result = hits.copy()
    for slot, original in zip(order, selected, strict=True):
        result[slot] = hits[original]
    return result, len(order)


def _rank_by_card(inspect, hits, target):
    reference = _visual_card(inspect, target)
    if reference is None:
        return None
    ranked = []
    pool = [h for h in hits if h["review_ref"] != target["review_ref"]][:8]
    for hit in pool:
        card = _visual_card(inspect, hit)
        if card is None:
            continue
        distance, combined = _distances(reference, card)
        ranked.append(dict(hit, rgb_layout_distance=round(distance, 6),
                           visual_distance=round(combined, 6)))
    ranked.sort(key=lambda item: item["visual_distance"])
    return ranked, len(pool) - len(ranked)
