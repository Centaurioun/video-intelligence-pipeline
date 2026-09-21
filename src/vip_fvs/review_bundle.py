"""Immutable, local-only ReviewBundle records for the real-source FVS.

The bundle is deliberately a small record-envelope boundary.  It contains no
editorial decision and no execution side effect; once published it is sealed
and can only be read back or replaced by a new bundle identity.
"""
from __future__ import annotations

from dataclasses import dataclass
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping


RECORD_TYPE = "vip_fvs.review_bundle"
SCHEMA_VERSION = "vip_fvs.review_bundle.v1"
_RECORD_FIELDS = {"record_id", "record_type", "record_schema_version", "record_digest", "payload"}
_DIGEST = lambda value: hashlib.sha256(value).hexdigest()


def _canonical(value: Any) -> bytes:
    """Return deterministic JSON bytes and reject non-finite values."""
    def check(item: Any, path: str = "$") -> Any:
        if isinstance(item, float) and not math.isfinite(item):
            raise ValueError(f"non-finite number at {path}")
        if isinstance(item, Mapping):
            if any(not isinstance(k, str) for k in item):
                raise ValueError(f"object keys must be strings at {path}")
            return {k: check(v, f"{path}.{k}") for k, v in item.items()}
        if isinstance(item, (list, tuple)):
            return [check(v, f"{path}[{i}]") for i, v in enumerate(item)]
        return item
    return json.dumps(check(value), ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _sha(value: Any) -> str:
    return _DIGEST(_canonical(value))


def _require_keys(value: Mapping[str, Any], required: set[str], name: str) -> None:
    if set(value) != required:
        missing = sorted(required - set(value)); extra = sorted(set(value) - required)
        raise ValueError(f"{name} keys mismatch (missing={missing}, extra={extra})")


def _validate_payload(payload: Mapping[str, Any]) -> None:
    keys = {"bundle_id", "run_id", "created_at", "review_status", "source", "authorization",
            "query", "generation", "candidate", "refinement", "presentation", "dependency_digest", "decision"}
    _require_keys(payload, keys, "payload")
    if payload["review_status"] != "AWAITING_EDITORIAL_DECISION" or payload["decision"] is not None:
        raise ValueError("ReviewBundle must await an editorial decision and have null decision")
    if not all(isinstance(payload.get(k), str) and payload[k] for k in ("bundle_id", "run_id", "created_at")):
        raise ValueError("bundle identity and creation timestamp must be non-empty strings")
    if not isinstance(payload["dependency_digest"], str) or len(payload["dependency_digest"]) != 64:
        raise ValueError("dependency_digest must be a SHA-256 hex digest")
    for key in ("source", "authorization", "query", "generation", "candidate", "refinement", "presentation"):
        if not isinstance(payload[key], Mapping):
            raise ValueError(f"{key} must be an object")
    # Keep the schema closed even when jsonschema is not installed in the tiny
    # runtime used for this package.  Nested values are checked by the checked-in
    # schema's exact key sets and the invariants below.
    expected = {
        "source": {"source_revision_id", "source_sha256", "source_byte_count", "selected_stream_index", "timebase", "probe_artifact_ref", "probe_digest"},
        "authorization": {"discovery_policy_ref", "refinement_policy_ref", "policy_digest", "scope_digest"},
        "query": {"query_id", "text", "digest"},
        "generation": {"attempt_id", "generation_id", "semantic_space_id", "model_identity", "model_revision", "weights_digest", "processor_digest", "index_ref", "index_digest", "input_digest"},
        "candidate": {"candidate_id", "rank", "score", "evidence_class", "binding_eligible", "assertion_digest", "semantic_interval"},
        "refinement": {"refinement_id", "status", "source_revision_id", "selected_stream_index", "source_pts_interval", "timebase", "attempt_id", "evidence_artifact_ref", "evidence_digest", "evidence_class"},
        "presentation": {"display_only", "start_seconds", "end_seconds"},
    }
    for name, required in expected.items():
        _require_keys(payload[name], required, name)
    if payload["candidate"]["evidence_class"] != "MATCHED" or payload["candidate"]["binding_eligible"] is not False:
        raise ValueError("candidate must remain non-binding MATCHED evidence")
    if payload["refinement"]["status"] != "MEASURED" or payload["refinement"]["evidence_class"] != "MEASURED":
        raise ValueError("refinement must be MEASURED")
    if payload["presentation"]["display_only"] is not True:
        raise ValueError("presentation is display-only")
    _validate_finite(payload)


def _validate_finite(value: Any) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("non-finite numeric value")
    if isinstance(value, Mapping):
        for item in value.values(): _validate_finite(item)
    elif isinstance(value, (list, tuple)):
        for item in value: _validate_finite(item)


def _dependency_projection(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Project only identities that can change the reviewed source/refinement."""
    source = payload["source"]
    auth = payload["authorization"]
    query = payload["query"]
    generation = payload["generation"]
    candidate = payload["candidate"]
    refinement = payload["refinement"]
    return {
        "source": {k: source[k] for k in ("source_revision_id", "source_sha256", "source_byte_count", "selected_stream_index", "timebase", "probe_digest")},
        "authorization": {k: auth[k] for k in ("policy_digest", "scope_digest")},
        "query": {"query_id": query["query_id"], "digest": query["digest"]},
        "generation": {k: generation[k] for k in ("attempt_id", "generation_id", "semantic_space_id", "model_identity", "model_revision", "weights_digest", "processor_digest", "index_digest", "input_digest")},
        "candidate": {k: candidate[k] for k in ("candidate_id", "rank", "score", "evidence_class", "binding_eligible", "assertion_digest", "semantic_interval")},
        "refinement": {k: refinement[k] for k in ("refinement_id", "status", "source_revision_id", "selected_stream_index", "source_pts_interval", "timebase", "attempt_id", "evidence_digest", "evidence_class")},
    }


def dependency_digest(payload: Mapping[str, Any]) -> str:
    """Return the digest of the load-bearing dependency projection."""
    if not isinstance(payload, Mapping):
        raise TypeError("payload must be an object")
    _validate_payload(payload)
    return _sha(_dependency_projection(payload))


def record_digest(record: Mapping[str, Any]) -> str:
    """Return the canonical envelope digest with only ``record_digest`` omitted."""
    if not isinstance(record, Mapping) or set(record) != _RECORD_FIELDS:
        raise ValueError("record envelope has exactly five fields")
    return _sha({key: record[key] for key in ("record_id", "record_type", "record_schema_version", "payload")})


@dataclass(frozen=True)
class ReviewBundle:
    _payload: dict[str, Any]
    record_digest: str

    @classmethod
    def create(cls, payload: Mapping[str, Any], *, run_id: str, bundle_id: str, created_at: str) -> "ReviewBundle":
        if not isinstance(payload, Mapping):
            raise TypeError("payload must be an object")
        value = copy.deepcopy(dict(payload))
        value.update({"run_id": run_id, "bundle_id": bundle_id, "created_at": created_at})
        _validate_payload(value)
        dependency = dependency_digest(value)
        if value["dependency_digest"] not in {dependency, "0" * 64}:
            raise ValueError("dependency_digest does not match payload dependencies")
        value["dependency_digest"] = dependency
        record = {"record_id": bundle_id, "record_type": RECORD_TYPE,
                  "record_schema_version": SCHEMA_VERSION, "payload": value}
        digest = record_digest({**record, "record_digest": ""})
        return cls(value, digest)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> "ReviewBundle":
        if not isinstance(record, Mapping) or set(record) != _RECORD_FIELDS:
            raise ValueError("record envelope has exactly five fields")
        if record["record_type"] != RECORD_TYPE or record["record_schema_version"] != SCHEMA_VERSION:
            raise ValueError("unexpected ReviewBundle record type or schema version")
        if not isinstance(record["payload"], Mapping):
            raise ValueError("payload must be an object")
        _validate_payload(record["payload"])
        expected = record_digest(record)
        if record["record_digest"] != expected:
            raise ValueError("record digest mismatch")
        if record["record_id"] != record["payload"]["bundle_id"]:
            raise ValueError("record_id must equal payload bundle_id")
        dependency = dependency_digest(record["payload"])
        if record["payload"]["dependency_digest"] != dependency:
            raise ValueError("dependency digest mismatch")
        return cls(copy.deepcopy(dict(record["payload"])), expected)

    @property
    def dependency_digest(self) -> str:
        return self._payload["dependency_digest"]

    @property
    def payload(self) -> dict[str, Any]:
        return copy.deepcopy(self._payload)

    def to_record(self) -> dict[str, Any]:
        return {"record_id": self._payload["bundle_id"], "record_type": RECORD_TYPE,
                "record_schema_version": SCHEMA_VERSION, "record_digest": self.record_digest,
                "payload": self.payload}


def save_review_bundle(bundle: ReviewBundle, path: str | os.PathLike[str]) -> Path:
    if not isinstance(bundle, ReviewBundle):
        raise TypeError("bundle must be a ReviewBundle")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    data = _canonical(bundle.to_record()) + b"\n"
    if target.exists():
        existing = load_review_bundle(target)
        if existing.record_digest == bundle.record_digest:
            return target
        raise ValueError("sealed ReviewBundle already exists with a different digest")
    fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data); handle.flush(); os.fsync(handle.fileno())
        os.replace(temp_name, target)
        directory_fd = os.open(target.parent, os.O_RDONLY)
        try: os.fsync(directory_fd)
        finally: os.close(directory_fd)
    except BaseException:
        try: os.unlink(temp_name)
        except FileNotFoundError: pass
        raise
    return target


def load_review_bundle(path: str | os.PathLike[str]) -> ReviewBundle:
    target = Path(path)
    raw = target.read_bytes()
    try: record = json.loads(raw[:-1].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        # A common tamper mode is a normal JSON rewrite without the canonical
        # trailing LF.  Parse it when possible so the digest mismatch remains
        # the useful failure reported to callers.
        try: record = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("invalid ReviewBundle JSON") from exc
    bundle = ReviewBundle.from_record(record)
    if not raw.endswith(b"\n") or raw[:-1].find(b"\n") >= 0:
        raise ValueError("ReviewBundle is not canonical sealed JSON")
    if _canonical(record) + b"\n" != raw:
        raise ValueError("ReviewBundle is not canonical sealed JSON")
    return bundle


def find_sealed_bundle(directory: str | os.PathLike[str], dependency_digest: str) -> ReviewBundle | None:
    root = Path(directory)
    if not isinstance(dependency_digest, str) or len(dependency_digest) != 64:
        return None
    for path in sorted(root.glob("*.json")):
        try:
            bundle = load_review_bundle(path)
        except (OSError, ValueError, json.JSONDecodeError):
            continue
        if bundle.dependency_digest == dependency_digest:
            return bundle
    return None
