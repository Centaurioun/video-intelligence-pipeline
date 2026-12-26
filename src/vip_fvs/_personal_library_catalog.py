"""Private helpers for library_catalog validation and response building."""
from __future__ import annotations

from fractions import Fraction

_SAMPLE_FIELDS = (
    "window_fingerprint", "expected_ordinal", "stream_index",
    "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
)


def _window_sample_sort_key(window):
    return (
        Fraction(window["start_pts"] * window["timebase_num"], window["timebase_den"]),
        Fraction(window["end_pts_exclusive"] * window["timebase_num"], window["timebase_den"]),
        window["expected_ordinal"],
    )


def _window_sample_payload(window):
    return {field: window[field] for field in _SAMPLE_FIELDS}


def _record_window_samples(window, target_keys, first_samples):
    matching_pairs = [
        pair
        for binding in window.get("occurrence_bindings", ())
        if (pair := (binding["occurrence_id"], binding["source_revision_id"])) in target_keys
    ]
    if not matching_pairs:
        return
    sort_key = _window_sample_sort_key(window)
    earlier_pairs = [
        pair for pair in matching_pairs
        if pair not in first_samples or sort_key < first_samples[pair][0]
    ]
    if not earlier_pairs:
        return
    sample_payload = _window_sample_payload(window)
    for pair in earlier_pairs:
        first_samples[pair] = (sort_key, sample_payload)


def _first_window_samples(identity, target_keys):
    first_samples = {}
    for window in getattr(identity, "expected_coverage", ()):
        _record_window_samples(window, target_keys, first_samples)
    return first_samples


def _attach_catalog_preview_samples(identity, page):
    if identity is None or not page:
        return
    target_keys = {
        (item["occurrence_id"], item["source_revision_id"])
        for item in page
        if item["index_state"] == "INDEXED"
    }
    if not target_keys:
        return
    first_samples = _first_window_samples(identity, target_keys)
    for item in page:
        found = first_samples.get((item["occurrence_id"], item["source_revision_id"]))
        if item["index_state"] == "INDEXED" and found is not None:
            item["preview_sample"] = found[1]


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


def _matching_catalog_entries(entries, occurrence_id):
    if occurrence_id is None:
        return entries
    return [entry for entry in entries if entry.occurrence_id == occurrence_id]


def _catalog_item(entry, included):
    return dict(
        occurrence_id=entry.occurrence_id,
        source_revision_id=entry.source_revision_id,
        relative_path=entry.relative_path,
        source_sha256=entry.sha256,
        index_state="INDEXED" if entry.occurrence_id in included else "EXCLUDED",
    )


def _catalog_entries(occurrence_id, load_inventory):
    try:
        manifest, identity, inventory = load_inventory()
    except (FileNotFoundError, ValueError, OSError, TypeError, KeyError):
        return None, None, []
    included = set(manifest.included_occurrence_ids)
    entries = _matching_catalog_entries(inventory.entries, occurrence_id)
    return manifest.sha256, identity, [_catalog_item(entry, included) for entry in entries]


def build_library_catalog_reply(key, args, load_inventory):
    limit, offset = args.get("limit", 50), args.get("offset", 0)
    generation, identity, items = _catalog_entries(args.get("occurrence_id"), load_inventory)
    page = items[offset:offset + limit]
    _attach_catalog_preview_samples(identity, page)
    return dict(
        status="OK",
        library_id=key,
        generation=generation,
        items=page,
        total=len(items),
        offset=offset,
    )
