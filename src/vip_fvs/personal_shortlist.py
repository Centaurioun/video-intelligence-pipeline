"""Bounded, read-only candidate pools across independently authorized searches."""
import hashlib
import json
from fractions import Fraction
from itertools import zip_longest

from .personal_visual_comparison import _distances, _rank_by_card, _visual_card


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
        hits, compared = _diversify(inspect, hits, alternatives)
        visual = dict(comparison="RGB_LAYOUT_HUE_V1", compared=compared,
                      visual_unavailable=min(_card_limit(alternatives), len(hits)) - compared)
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


def _card_limit(alternatives):
    return 8 * min(3, alternatives)


def _diversify(inspect, hits, alternatives=1):
    result = hits.copy()
    compared = 0
    for start in range(0, min(len(hits), _card_limit(alternatives)), 8):
        batch, count = _rank_batch(inspect, hits[start:start + 8])
        result[start:start + 8] = batch
        compared += count
    return result, compared


def _rank_batch(inspect, hits):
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
