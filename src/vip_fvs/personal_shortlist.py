"""Bounded, read-only candidate pools across independently authorized searches."""
import hashlib
import json
from fractions import Fraction
from itertools import zip_longest


def shortlist(search, library_ids, english_query, alternatives=1, seconds=30, reviewed_refs=None):
    pages, unavailable = [], []
    for key in library_ids:
        result = search(library_id=key, query=english_query, mode="VIDEO",
                        top_k=100 if reviewed_refs else min(100, max(10, alternatives * 8)))
        if result.get("status") != "OK":
            unavailable.append(dict(library_id=key, error_code=result.get("error_code", "DISCOVERY_FAILED")))
            continue
        pages.append([(key, result["generation"], h) for h in result["hits"]])

    if not pages:
        return dict(status="ERROR", error_code="DISCOVERY_FAILED", unavailable=unavailable)
    # Scores from different models need not be calibrated. Alternate by local rank.
    seen, hits, groups, indices = set(), [], [], []
    duration = Fraction()
    for row in zip_longest(*pages):
        for item in row:
            if item is None or len(hits) >= 100:
                continue
            key, generation, hit = item
            digest = hit["source_sha256"]
            if not digest or digest in seen:
                continue
            seen.add(digest)
            fields = ("rank", "occurrence_id", "window_fingerprint", "stream_index",
                      "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den")
            identity = [key, generation, hit["occurrence_id"], hit["window_fingerprint"], english_query]
            ref = hashlib.sha256(json.dumps(identity).encode()).hexdigest()[:32]
            hits.append(dict(library_id=key, generation=generation, review_ref=ref,
                             **{k: hit[k] for k in fields if k in hit}))
    if reviewed_refs is not None:
        by_ref = {h["review_ref"]: h for h in hits}
        if any(ref not in by_ref for ref in reviewed_refs):
            return dict(status="ERROR", error_code="STALE_REVIEW")
        hits = [by_ref[ref] for ref in reviewed_refs]
    for index, hit in enumerate(hits):
        indices.append(index)
        duration += Fraction((hit["end_pts_exclusive"] - hit["start_pts"]) * hit["timebase_num"],
                             hit["timebase_den"])
        if duration >= seconds:
            groups.append(dict(indices=indices, available_seconds=float(duration)))
            indices, duration = [], Fraction()
            if len(groups) == alternatives:
                break
    return dict(status="OK", hits=hits, unavailable=unavailable, selections=groups,
                shortfall=alternatives - len(groups), requested_seconds=seconds,
                evidence="UNVERIFIED_CANDIDATES")
