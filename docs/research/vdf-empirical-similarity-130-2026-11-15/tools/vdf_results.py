"""Path-pseudonymizing normalizers for native VDF result exports."""

import csv
import hashlib
import io
import itertools
import json
import math

_ITEM_FIELDS = (
    "GroupId", "ThumbnailWidth", "ThumbnailTimestamps", "SizeLong", "IsBestSize",
    "Size", "Similarity", "IsBestDuration", "DateModified", "DateCreated",
    "Duration", "IsBestFrameSize", "FrameSize", "FrameSizeInt", "Format",
    "HdrFormat", "IsBestHdrFormat", "Fps", "IsBestFps", "BitRateKbs",
    "IsBestBitRateKbs", "AudioFormat", "AudioChannel", "AudioSampleRate",
    "IsBestAudioSampleRate", "AudioBitRateKbs", "IsBestAudioBitRateKbs",
    "IsImage", "Flags", "PartialClipOffset", "AudioLanguages", "SubtitleLanguages",
)


class SanitizedRows(list):
    def __init__(self, rows=(), fieldnames=()):
        super().__init__(rows)
        self.fieldnames = list(fieldnames)


def _source_id(path, path_to_id):
    if not isinstance(path, str) or not path:
        raise ValueError("VDF result item has no usable Path")
    try:
        return path_to_id[path]
    except KeyError as exc:
        raise ValueError("VDF result contains a path outside the inventoried source set") from exc


def sanitize_json_groups(groups, path_to_id):
    if not isinstance(groups, list):
        raise ValueError("VDF JSON root must be a list of duplicate groups")
    sanitized = []
    for group in groups:
        if not isinstance(group, dict) or not isinstance(group.get("Items"), list) or len(group["Items"]) < 2:
            raise ValueError("VDF JSON group must contain at least two Items")
        out_group = dict(group)
        out_group.setdefault("GroupId", "NOT_REPORTED")
        out_group.setdefault("Similarity", "NOT_REPORTED")
        if out_group["Similarity"] is None:
            out_group["SimilarityStatus"] = "NOT_REPORTED"
        items = []
        for item in group["Items"]:
            if not isinstance(item, dict):
                raise ValueError("VDF JSON group item must be an object")
            out_item = dict(item)
            out_item["SourceId"] = _source_id(out_item.pop("Path", None), path_to_id)
            if "Folder" in out_item:
                out_item["Folder"] = "LOCAL_SOURCE_FOLDER"
                out_item["FolderStatus"] = "PATH_PSEUDONYMIZED"
            for field in _ITEM_FIELDS:
                out_item.setdefault(field, "NOT_REPORTED")
            items.append(out_item)
        out_group["Items"] = items
        sanitized.append(out_group)
    return sanitized


def sanitize_csv(contents, path_to_id):
    try:
        reader = csv.DictReader(io.StringIO(contents, newline=""), strict=True)
        if not reader.fieldnames or "Path" not in reader.fieldnames:
            raise ValueError("VDF CSV must include a Path header")
        rows = SanitizedRows()
        for row in reader:
            if None in row:
                raise ValueError("VDF CSV row contains more fields than its header")
            out = dict(row)
            out["SourceId"] = _source_id(out.pop("Path", None), path_to_id)
            if "Folder" in out:
                out["Folder"] = "LOCAL_SOURCE_FOLDER"
                out["FolderStatus"] = "PATH_PSEUDONYMIZED"
            for field in _ITEM_FIELDS:
                if field not in out or out[field] in ("", None):
                    out[field] = "NOT_REPORTED"
            rows.append(out)
        rows.fieldnames = ["SourceId" if name == "Path" else name for name in reader.fieldnames]
        if "Folder" in rows.fieldnames and "FolderStatus" not in rows.fieldnames:
            rows.fieldnames.append("FolderStatus")
        rows.fieldnames.extend(field for field in _ITEM_FIELDS if field not in rows.fieldnames)
        return rows
    except csv.Error as exc:
        raise ValueError("malformed VDF CSV") from exc


def to_csv(rows):
    source_fields = list(getattr(rows, "fieldnames", ()))
    if not rows and not source_fields:
        return ""
    preferred = ["GroupId", "Similarity", "SourceId", "Size", "Duration", "FrameSize", "Format", "Fps", "BitRateKbs", "AudioFormat", "DateCreated", "IsImage", "Flags", "PartialClipOffset", "AudioLanguages", "SubtitleLanguages"]
    fields = [name for name in preferred if any(name in row for row in rows)]
    fields.extend(name for name in source_fields if name not in fields)
    fields.extend(name for row in rows for name in row if name not in fields)
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="raise", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: json.dumps(value, ensure_ascii=False, separators=(",", ":")) if isinstance(value, (dict, list)) else value for key, value in row.items()})
    return stream.getvalue()


def build_pair_coverage(inventory, reported_groups, *, standard_tolerance_percent=20.0):
    """Enumerate possible pairs without inventing VDF scores or group edges."""
    if not isinstance(inventory, list) or not isinstance(reported_groups, list):
        raise ValueError("inventory and reported_groups must be lists")
    if isinstance(standard_tolerance_percent, bool) or not isinstance(standard_tolerance_percent, (int, float)) or not math.isfinite(standard_tolerance_percent) or standard_tolerance_percent < 0:
        raise ValueError("duration tolerance must be a finite non-negative number")
    sources = {}
    for row in inventory:
        if not isinstance(row, dict):
            raise ValueError("source inventory rows must be objects")
        source_id = row.get("source_id")
        duration = row.get("duration_seconds")
        if not isinstance(source_id, str) or not source_id:
            raise ValueError("source inventory row is missing source_id")
        if isinstance(duration, bool) or not isinstance(duration, (int, float)) or not math.isfinite(duration) or duration < 0:
            raise ValueError("source inventory row is missing a valid duration_seconds")
        if source_id in sources:
            raise ValueError("source inventory contains duplicate source_id")
        sources[source_id] = float(duration)
    memberships = []
    for group in reported_groups:
        if not isinstance(group, dict) or not isinstance(group.get("Items"), list):
            raise ValueError("reported group must contain Items")
        member_ids = sorted({item.get("SourceId") for item in group["Items"] if isinstance(item, dict) and isinstance(item.get("SourceId"), str)})
        if len(member_ids) < 2 or any(source_id not in sources for source_id in member_ids):
            raise ValueError("reported group has too few or unknown SourceId members")
        signature = hashlib.sha256("\0".join(member_ids).encode()).hexdigest()
        memberships.append((signature, set(member_ids)))
    coverage = []
    for source_a, source_b in itertools.combinations(sorted(sources), 2):
        duration_a, duration_b = sources[source_a], sources[source_b]
        difference = abs(duration_a - duration_b)
        standard_limit = max(duration_a, duration_b) * float(standard_tolerance_percent) / 100.0
        relaxed_limit = max(duration_a, duration_b)
        shared_groups = sorted({signature for signature, members in memberships if source_a in members and source_b in members})
        coverage.append({
            "pair_id": f"PAIR_{source_a}_{source_b}",
            "source_a_id": source_a,
            "source_b_id": source_b,
            "duration_a_seconds": duration_a,
            "duration_b_seconds": duration_b,
            "duration_difference_seconds": difference,
            "standard_duration_eligible": difference <= standard_limit,
            "relaxed_duration_eligible": difference <= relaxed_limit,
            "shared_reported_group_signatures": shared_groups,
            "same_reported_group": bool(shared_groups),
            "pairwise_comparison_executed_status": "NOT_EXPOSED_BY_CLI",
            "pairwise_match_status": "NOT_REPORTED",
            "pairwise_score": "NOT_REPORTED",
        })
    return coverage
