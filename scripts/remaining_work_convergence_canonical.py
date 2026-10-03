import hashlib
import json
from collections.abc import Mapping


def canonical_json_bytes(value: Mapping[str, object]) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def compute_matrix_digest(document: Mapping[str, object]) -> str:
    payload = dict(document)
    payload.pop("matrix_digest", None)
    return hashlib.sha256(canonical_json_bytes(payload)).hexdigest()
