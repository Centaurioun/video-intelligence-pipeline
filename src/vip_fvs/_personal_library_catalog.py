"""Private helpers for library_catalog validation and response building."""
from __future__ import annotations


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
        manifest, _, inventory = load_inventory()
    except (FileNotFoundError, ValueError, OSError, TypeError, KeyError):
        return None, []
    included = set(manifest.included_occurrence_ids)
    entries = _matching_catalog_entries(inventory.entries, occurrence_id)
    return manifest.sha256, [_catalog_item(entry, included) for entry in entries]


def build_library_catalog_reply(key, args, load_inventory):
    limit, offset = args.get("limit", 50), args.get("offset", 0)
    generation, items = _catalog_entries(args.get("occurrence_id"), load_inventory)
    return dict(
        status="OK",
        library_id=key,
        generation=generation,
        items=items[offset:offset + limit],
        total=len(items),
        offset=offset,
    )
