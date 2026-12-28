"""Bounded, read-only candidate pools across independently authorized searches."""
from fractions import Fraction
from itertools import zip_longest


def shortlist(search, library_ids, english_query, alternatives=1, seconds=30):
    pages, unavailable = [], []
    for key in library_ids:
        result = search(library_id=key, query=english_query, mode="VIDEO",
                        top_k=min(100, max(10, alternatives * 8)))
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
            indices.append(len(hits))
            hits.append(dict(library_id=key, generation=generation,
                             **{k: hit[k] for k in fields if k in hit}))
            duration += Fraction((hit["end_pts_exclusive"] - hit["start_pts"]) * hit["timebase_num"],
                                 hit["timebase_den"])
            if duration >= seconds and len(groups) < alternatives:
                groups.append(dict(indices=indices, available_seconds=float(duration)))
                indices, duration = [], Fraction()
    return dict(status="OK", hits=hits, unavailable=unavailable, selections=groups,
                shortfall=alternatives - len(groups), requested_seconds=seconds,
                evidence="UNVERIFIED_CANDIDATES")
