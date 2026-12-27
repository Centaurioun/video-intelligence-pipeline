"""Hardened preview authorization loader."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ._preview_posix_io import read_regular_file_nofollow

_DIGEST_HEX_PATTERN = re.compile(r"[0-9a-f]{64}")
_DIGEST_ERROR = (
    "preview authorization record_digest must be a 64-character lowercase hex string"
)
_OUTPUT_ROOT_ERROR = "preview authorization output_root must be a non-empty string"


def _extract_authorization_record(raw: Any) -> dict[str, Any]:
    """Unwrap an explicit {"authorization": {...}} envelope or return a copied record."""
    if not isinstance(raw, dict):
        raise ValueError("preview authorization must be an object")
    record = raw.get("authorization", raw)
    if not isinstance(record, dict):
        raise ValueError("preview authorization record is missing")
    return dict(record)


def _require_valid_digest(record: dict[str, Any]) -> str:
    """Require record_digest to be a 64-character lowercase hex string."""
    supplied = record.get("record_digest")
    if not isinstance(supplied, str):
        raise ValueError(_DIGEST_ERROR)
    if _DIGEST_HEX_PATTERN.fullmatch(supplied) is None:
        raise ValueError(_DIGEST_ERROR)
    return supplied


def _require_non_empty_output_root(record: dict[str, Any]) -> Path:
    """Require explicit non-empty string output_root."""
    raw_output_root = record.get("output_root")
    if not isinstance(raw_output_root, str):
        raise ValueError(_OUTPUT_ROOT_ERROR)
    if not raw_output_root.strip():
        raise ValueError(_OUTPUT_ROOT_ERROR)
    return Path(raw_output_root)


def _require_matching_output_root(record: dict[str, Any], *, output_root: Path) -> Path:
    """Require output_root to match the CLI --output-root."""
    record_output_root = _require_non_empty_output_root(record)
    if record_output_root != output_root:
        raise ValueError("preview authorization output root mismatch")
    return record_output_root


def _verify_loaded_authorization(
    loaded: Any,
    *,
    supplied_digest: str,
    output_root: Path,
) -> Any:
    """Verify loaded authorization preserves the supplied digest and output_root."""
    if loaded.record_digest != supplied_digest:
        raise ValueError("preview authorization digest mismatch")
    if loaded.output_root != output_root:
        raise ValueError("preview authorization output root mismatch")
    return loaded


def load_preview_authorization(path: Path, *, output_root: Path):
    """Load the exact, digest-bound preview authorization envelope."""
    from .local_preview import PreviewAuthorization

    raw_bytes = read_regular_file_nofollow(Path(path), label="preview authorization path")
    record = _extract_authorization_record(json.loads(raw_bytes.decode("utf-8")))
    supplied_digest = _require_valid_digest(record)
    record["output_root"] = _require_matching_output_root(record, output_root=output_root)
    loaded = PreviewAuthorization(**record)
    return _verify_loaded_authorization(
        loaded,
        supplied_digest=supplied_digest,
        output_root=output_root,
    )
