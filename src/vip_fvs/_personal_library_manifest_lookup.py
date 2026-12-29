"""Bounded manifest-digest lookup helpers backed by history.sqlite3 and directory scans."""
from __future__ import annotations

import hashlib
from collections.abc import Callable
from pathlib import Path

from ._personal_library_history import lookup_history_tokens, unindexed_manifest_candidates
from ._personal_library_streaming import DEFAULT_MAX_HISTORY_RECORDS, ordered_manifest_candidates
from ._personal_publication_records import (
    _DIGEST_RE,
    classify_manifest_candidate,
    parse_canonical_record_json,
)


def _require(condition: bool, code: str) -> None:
    if not condition:
        raise ValueError(code)


def _inspect_manifest_candidate(
    directory: Path,
    token: str,
    spec: tuple[str, int, Callable[[Path, int], bytes]],
) -> str:
    manifest_sha256, record_limit, read_fn = spec
    raw = read_fn(directory / token, record_limit)
    _require(hashlib.sha256(raw).hexdigest() == token, "GENERATION_DIGEST_MISMATCH")
    record = parse_canonical_record_json(raw)
    return classify_manifest_candidate(record, token, manifest_sha256)


def _scan_manifest_candidates(
    directory: Path,
    candidates: list[str],
    spec: tuple[str, int, Callable[[Path, int], bytes]],
) -> tuple[bool, list[str]]:
    outcomes = [
        (token, _inspect_manifest_candidate(directory, token, spec))
        for token in candidates
    ]
    v1_matched = any(outcome == "V1_MATCH" for _token, outcome in outcomes)
    v2_matches = [token for token, outcome in outcomes if outcome == "V2_MATCH"]
    return v1_matched, v2_matches


def _resolve_indexed_matches(
    directory: Path,
    history: tuple[list[str], set[str]],
    spec: tuple[str, int, Callable[[Path, int], bytes]],
    history_limit: int,
) -> tuple[bool, list[str]]:
    indexed_matches, indexed_tokens = history
    within_limit = (
        history_limit >= DEFAULT_MAX_HISTORY_RECORDS
        or len(indexed_tokens) <= history_limit
    )
    _require(within_limit, "GENERATION_DIRECTORY_TOO_LARGE")
    unindexed = unindexed_manifest_candidates(directory, indexed_tokens, history_limit, _DIGEST_RE)
    v1_matched, unindexed_v2 = _scan_manifest_candidates(directory, unindexed, spec)
    return v1_matched, sorted(set(indexed_matches) | set(unindexed_v2))


def _resolve_manifest_matches(
    directory: Path,
    spec: tuple[str, int, Callable[[Path, int], bytes]],
    history_limit: int,
) -> tuple[bool, list[str]]:
    history = lookup_history_tokens(directory, spec[0])
    if history is None:
        candidates = ordered_manifest_candidates(directory, history_limit, _DIGEST_RE)
        return _scan_manifest_candidates(directory, candidates, spec)
    return _resolve_indexed_matches(directory, history, spec, history_limit)


def _select_unique_manifest_token(
    directory: Path,
    manifest_sha256: str,
    v1_matched: bool,
    v2_matches: list[str],
) -> str:
    _require(not v1_matched, "GENERATION_RECORD_INCOMPATIBLE_V1")
    _require(len(v2_matches) <= 1, "GENERATION_AMBIGUOUS")
    if not v2_matches:
        raise FileNotFoundError(str(directory / manifest_sha256))
    return v2_matches[0]


def resolve_manifest_token(
    directory: Path,
    manifest_sha256: str,
    limits: tuple[int, int],
    *,
    read_fn: Callable[[Path, int], bytes],
) -> str:
    """Resolve a unique v2 record token matching manifest_sha256 under bounded scans."""
    record_limit, history_limit = limits
    spec = (manifest_sha256, record_limit, read_fn)
    v1_matched, v2_matches = _resolve_manifest_matches(directory, spec, history_limit)
    return _select_unique_manifest_token(directory, manifest_sha256, v1_matched, v2_matches)
