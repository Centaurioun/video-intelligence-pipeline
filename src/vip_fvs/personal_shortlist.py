"""Bounded, read-only candidate pools across independently authorized searches."""
import hashlib
import json
from fractions import Fraction
from itertools import zip_longest

from .personal_visual_comparison import _rank_by_card
from .personal_visual_variety import _card_limit, _diversify


def _apply_similar_to(inspect, hits, by_ref, similar_to, limit):
    if similar_to not in by_ref:
        return None, {"status": "ERROR", "error_code": "STALE_REVIEW"}
    comparison = _rank_by_card(
        inspect, hits, by_ref[similar_to], limit=limit
    )
    if comparison is None:
        return None, {"status": "ERROR", "error_code": "FRAME_EVIDENCE_UNAVAILABLE"}
    ranked_hits, compared, unavailable_count = comparison
    visual = {
        "compared": compared,
        "comparison_limit": limit,
        "visual_unavailable": unavailable_count,
        "reference": similar_to,
        "comparison": "RGB_LAYOUT_HUE_V1",
    }
    return (ranked_hits, visual), None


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
        return _unavailable_shortlist(unavailable)
    hits = _distinct_hits(pages, english_query)
    by_ref = {h["review_ref"]: h for h in hits}
    if reviewed_refs is not None:
        if any(ref not in by_ref for ref in reviewed_refs):
            return dict(status="ERROR", error_code="STALE_REVIEW")
        hits = [by_ref[ref] for ref in reviewed_refs]
    visual = {}
    if similar_to:
        similar_result, error = _apply_similar_to(inspect, hits, by_ref, similar_to, _card_limit(alternatives))
        if error is not None:
            return error
        hits, visual = similar_result
    if diverse:
        hits, compared = _diversify(inspect, hits, alternatives)
        visual = dict(comparison="RGB_LAYOUT_HUE_V1", compared=compared,
                      visual_unavailable=min(_card_limit(alternatives), len(hits)) - compared)
    groups = _group_hits(hits, seconds, alternatives)
    if diverse and len(groups) > 1:
        groups = _balanced_groups(hits, seconds, groups)
    return dict(status="OK", hits=hits, unavailable=unavailable, selections=groups,
                shortfall=alternatives - len(groups), requested_seconds=seconds,
                evidence="UNVERIFIED_CANDIDATES", **visual)


def _unavailable_shortlist(unavailable):
    codes = {item["error_code"] for item in unavailable}
    code = "LIBRARY_INDEX_VERIFICATION_FAILED" if codes == {"LIBRARY_INDEX_VERIFICATION_FAILED"} else "DISCOVERY_FAILED"
    return dict(status="ERROR", error_code=code, unavailable=unavailable)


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
        duration += _duration(hit)
        if duration >= seconds:
            groups.append(dict(indices=indices, available_seconds=float(duration)))
            indices, duration = [], Fraction()
            if len(groups) == alternatives:
                break
    return groups


def _duration(hit):
    return Fraction((hit["end_pts_exclusive"] - hit["start_pts"]) * hit["timebase_num"],
                    hit["timebase_den"])


def _balanced_groups(hits, seconds, baseline):
    """Distribute strong seeds across alternatives without losing complete groups."""
    totals = [Fraction() for _ in baseline]
    groups = [[] for _ in baseline]
    for index, hit in enumerate(hits):
        slot = min(range(len(groups)), key=totals.__getitem__)
        groups[slot].append(index)
        totals[slot] += _duration(hit)
        if min(totals) >= seconds:
            return [dict(indices=group, available_seconds=float(total))
                    for group, total in zip(groups, totals, strict=True)]
    return baseline
