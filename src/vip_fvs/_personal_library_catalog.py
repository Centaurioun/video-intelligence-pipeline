"""Private helpers for library_catalog validation and response building."""
from __future__ import annotations

from fractions import Fraction

SAMPLE_FIELDS = (
    "window_fingerprint", "expected_ordinal", "stream_index", "start_pts",
    "end_pts_exclusive", "timebase_num", "timebase_den",
)


def sample_sort_key(item):
    return (
        Fraction(item["start_pts"] * item["timebase_num"], item["timebase_den"]),
        Fraction(item["end_pts_exclusive"] * item["timebase_num"], item["timebase_den"]),
        item["expected_ordinal"],
    )


def _is_non_empty_str(value):
    return type(value) is str and bool(value.strip())


def validate_page_bounds(args, default_limit, maximum):
    limit = args.get("limit", default_limit)
    offset = args.get("offset", 0)
    if type(limit) is not int or not 1 <= limit <= maximum:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    if type(offset) is not int or offset < 0:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")


def validate_catalog_arguments(args):
    validate_page_bounds(args, 50, 100)
    if "occurrence_id" in args and not _is_non_empty_str(args["occurrence_id"]):
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    if "include_first_sample" in args and type(args["include_first_sample"]) is not bool:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")


def _matching_catalog_entries(entries, occurrence_id):
    if occurrence_id is None:
        return entries
    return [entry for entry in entries if entry.occurrence_id == occurrence_id]


def _catalog_item(entry, included, *, include_first_sample=False, first_sample=None):
    item = dict(
        occurrence_id=entry.occurrence_id,
        source_revision_id=entry.source_revision_id,
        relative_path=entry.relative_path,
        source_sha256=entry.sha256,
        index_state="INDEXED" if entry.occurrence_id in included else "EXCLUDED",
    )
    if include_first_sample:
        item["first_sample"] = first_sample
    return item


def _build_sample_dict(window):
    return {field: window[field] for field in SAMPLE_FIELDS}


def _matching_binding_pairs(window, targets):
    matched = []
    for binding in window["occurrence_bindings"]:
        pair = (binding["occurrence_id"], binding["source_revision_id"])
        if pair in targets:
            matched.append(pair)
    return matched


def _update_best_window(best, pairs, window):
    order_key = sample_sort_key(window)
    projected = None
    for pair in pairs:
        current = best.get(pair)
        if current is not None and order_key >= current[0]:
            continue
        if projected is None:
            projected = _build_sample_dict(window)
        best[pair] = (order_key, projected)


def _best_window_by_occurrence(expected_coverage, targets):
    best = {}
    for window in expected_coverage:
        pairs = _matching_binding_pairs(window, targets)
        if pairs:
            _update_best_window(best, pairs, window)
    return best


def _first_samples_for_page(identity, page_entries, included):
    targets = {
        (entry.occurrence_id, entry.source_revision_id)
        for entry in page_entries
        if entry.occurrence_id in included
    }
    if not targets:
        return {}
    best = _best_window_by_occurrence(identity.expected_coverage, targets)
    return {pair: value[1] for pair, value in best.items()}


def build_library_catalog_reply(key, args, load_inventory):
    limit, offset = args.get("limit", 50), args.get("offset", 0)
    occurrence_id = args.get("occurrence_id")
    include_first_sample = args.get("include_first_sample", False)
    try:
        manifest, identity, inventory = load_inventory()
    except (FileNotFoundError, ValueError, OSError, TypeError, KeyError):
        return dict(
            status="OK",
            library_id=key,
            generation=None,
            items=[],
            total=0,
            offset=offset,
        )
    included = set(manifest.included_occurrence_ids)
    entries = _matching_catalog_entries(inventory.entries, occurrence_id)
    page_entries = entries[offset:offset + limit]
    first_samples = (
        _first_samples_for_page(identity, page_entries, included)
        if include_first_sample else {}
    )
    items = [
        _catalog_item(
            entry,
            included,
            include_first_sample=include_first_sample,
            first_sample=first_samples.get((entry.occurrence_id, entry.source_revision_id)),
        )
        for entry in page_entries
    ]
    return dict(
        status="OK",
        library_id=key,
        generation=manifest.sha256,
        items=items,
        total=len(entries),
        offset=offset,
    )
