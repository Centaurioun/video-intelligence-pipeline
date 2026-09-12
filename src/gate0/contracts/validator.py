"""Cross-artifact validation which cannot be expressed by JSON Schema.

The validator deliberately consumes the candidate artifact set.  In
particular, policy ids are resolved from the serialized policy and
authorization records; a caller supplied list of ids is not evidence of a
foreign-key relationship.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math
import re
from collections.abc import Mapping, Sequence
from typing import Any


ARTIFACT_FILENAMES = (
    "source_manifest.json", "discovery_authorizations.jsonl",
    "policy_decisions.jsonl", "split_manifest.json", "queries.jsonl",
    "gold_events.jsonl", "window_judgments.jsonl",
    "window_sample_manifest.jsonl", "run_manifest.json",
    "ranked_candidates.jsonl", "runtime_and_failure_ledger.json",
    "metrics.json", "gate_decision.md",
)

DISCOVERY_TYPES = ("source_manifest", "discovery_authorization")
DISCOVERY_OPERATIONS = {"DISCOVER", "HASH", "PROBE"}
PURPOSE_BY_OPERATION = {
    "DISCOVER": "DISCOVER", "HASH": "DISCOVER", "PROBE": "DISCOVER",
    "PROCESS": "PROCESS", "CACHE_READ": "CACHE_READ",
    "PROJECTION_READ": "PROJECTION_READ",
}
_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,127}$")
_DIGEST = re.compile(r"^[0-9a-f]{64}$")


class ContractError(ValueError):
    """Raised when a candidate artifact set is not contract-valid."""


def _fail(message: str) -> None:
    raise ContractError(message)


def _record_payload(value: Any) -> Mapping[str, Any]:
    """Return a payload while retaining support for record/envelope fixtures."""
    if not isinstance(value, Mapping):
        _fail("artifact must be an object")
    payload = value.get("payload", value)
    if not isinstance(payload, Mapping):
        _fail("artifact payload must be an object")
    return payload


def _rows(value: Any) -> list[Mapping[str, Any]]:
    if isinstance(value, Mapping) and "records" in value:
        value = value["records"]
    if isinstance(value, Mapping):
        return [_record_payload(value)]
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return [_record_payload(item) for item in value]
    _fail("JSONL artifact must contain records")


def _artifact_payloads(candidate: Any) -> Mapping[str, Any]:
    if isinstance(candidate, Mapping) and "artifacts" in candidate:
        candidate = candidate["artifacts"]
    if not isinstance(candidate, Mapping):
        _fail("candidate artifact set must be a mapping")
    names = tuple(candidate)
    if len(names) != len(ARTIFACT_FILENAMES) or set(names) != set(ARTIFACT_FILENAMES):
        _fail("artifact set must contain exactly 13 named files")
    return candidate


def _get(payload: Mapping[str, Any], *keys: str, default: Any = None) -> Any:
    for key in keys:
        if key in payload:
            return payload[key]
    return default


def _id(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        _fail(f"invalid {label}")
    return value


def _digest(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _DIGEST.fullmatch(value):
        _fail(f"invalid {label}")
    return value


def _canonical_digest(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def _parse_time(value: Any, label: str) -> datetime:
    if not isinstance(value, str):
        _fail(f"invalid {label}")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ContractError(f"invalid {label}") from exc
    if result.tzinfo is None:
        _fail(f"invalid {label}")
    return result.astimezone(timezone.utc)


def _envelopes(candidate: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    """Collect envelopes from top-level wrappers or run_manifest payload."""
    result: dict[str, Mapping[str, Any]] = {}
    run = _record_payload(candidate["run_manifest.json"])
    envs = _get(run, "artifact_envelopes", "envelopes", default=[])
    if isinstance(envs, Mapping):
        envs = list(envs.values())
    if isinstance(envs, Sequence) and not isinstance(envs, (str, bytes, bytearray)):
        for item in envs:
            if isinstance(item, Mapping):
                typ = item.get("artifact_type")
                if isinstance(typ, str):
                    result[_artifact_filename(typ)] = item
    for name in ("source_manifest.json", "discovery_authorizations.jsonl"):
        wrapper = candidate[name]
        if isinstance(wrapper, Mapping):
            env = wrapper.get("envelope")
            if isinstance(env, Mapping):
                result[name] = env
    return result


def _artifact_filename(value: str) -> str:
    if value in ARTIFACT_FILENAMES:
        return value
    return {
        "source_manifest": "source_manifest.json",
        "discovery_authorization": "discovery_authorizations.jsonl",
        "policy_decision": "policy_decisions.jsonl",
    }.get(value, value)


def _validate_envelope_refs(candidate: Mapping[str, Any], envs: Mapping[str, Mapping[str, Any]]) -> None:
    """Resolve typed refs against envelope IDs and digests when envelopes exist."""
    by_id: dict[str, tuple[str, str]] = {}
    for filename, env in envs.items():
        if _artifact_filename(str(env.get("artifact_type", filename))) != filename:
            _fail("artifact envelope owner/type mismatch")
        artifact_id = _id(env.get("artifact_id"), f"{filename} artifact_id")
        digest = _digest(env.get("payload_digest"), f"{filename} payload_digest")
        by_id[artifact_id] = (filename, digest)
    for env in envs.values():
        refs = env.get("input_artifact_refs", ())
        if not isinstance(refs, Sequence) or isinstance(refs, (str, bytes, bytearray)):
            _fail("input_artifact_refs must be an array")
        for ref in refs:
            if not isinstance(ref, Mapping) or set(ref) != {"artifact_id", "payload_digest", "artifact_type"}:
                _fail("typed artifact reference required")
            aid = _id(ref.get("artifact_id"), "artifact reference artifact_id")
            digest = _digest(ref.get("payload_digest"), "artifact reference payload_digest")
            typ = _artifact_filename(ref.get("artifact_type"))
            target = by_id.get(aid)
            if target is None or target[0] != typ or target[1] != digest:
                _fail("unresolved or wrong-digest artifact reference")


def _validate_discovery(candidate: Mapping[str, Any]) -> None:
    source = _record_payload(candidate["source_manifest.json"])
    policies = _rows(candidate["policy_decisions.jsonl"])
    auths = _rows(candidate["discovery_authorizations.jsonl"])
    if not auths:
        _fail("discovery authorization rows are required")

    # A discovery authorization owns only the scalar FK.  This catches both
    # per-row decisions and the old duplicated/embedded decision defect.
    auth_ids: list[str] = []
    for row in auths:
        if "discovery_policy_decision" in row or "policy_decision" in row or isinstance(row.get("decision"), Mapping):
            _fail("embedded policy decision in discovery authorization")
        auth_ids.append(_id(row.get("policy_decision_id"), "policy_decision_id"))
    if len(set(auth_ids)) != 1:
        _fail("all discovery authorization rows must reference one policy decision")
    decision_id = auth_ids[0]
    matches = [p for p in policies if p.get("policy_decision_id") == decision_id]
    if len(matches) != 1:
        _fail("discovery policy foreign key must resolve exactly once")
    decision = matches[0]
    if _get(decision, "purpose") != "DISCOVER" or _get(decision, "decision") != "ALLOW":
        _fail("discovery policy must be DISCOVER/ALLOW")
    allowed = _get(decision, "allowed_artifact_types")
    if tuple(allowed or ()) != DISCOVERY_TYPES:
        _fail("discovery policy allowed artifact types mismatch")

    revisions = _get(source, "revision_ids")
    if revisions is None and isinstance(source.get("source_records"), Sequence):
        revisions = [_get(_record_payload(row), "revision_id") for row in source["source_records"]]
    if revisions is None:
        revisions = [r.get("revision_id") for r in _rows(source.get("records", source))] if "records" in source else [source.get("revision_id")]
    if not isinstance(revisions, Sequence) or isinstance(revisions, (str, bytes, bytearray)) or not revisions:
        _fail("source manifest revision inventory is empty")
    revision_tuple = tuple(_id(v, "revision_id") for v in revisions)
    scope = _get(decision, "revision_scope")
    if tuple(scope or ()) != revision_tuple:
        _fail("discovery policy revision scope mismatch")
    expires = _get(decision, "expires_at")
    if expires is not None and _parse_time(expires, "policy expiry") <= datetime.now(timezone.utc):
        _fail("discovery policy is expired")
    if _get(decision, "revoked", "revocation_ref") not in (None, False, ""):
        _fail("discovery policy is revoked")

    envs = _envelopes(candidate)
    _validate_envelope_refs(candidate, envs)
    ids = []
    for name in ("source_manifest.json", "discovery_authorizations.jsonl"):
        env = envs.get(name)
        if env is not None:
            ids.append(_id(env.get("policy_decision_id"), f"{name} policy_decision_id"))
    if ids and (len(ids) != 2 or any(item != decision_id for item in ids)):
        _fail("discovery envelopes must reference the same policy decision")


def validate_artifact_set(candidate: Any, refs: Mapping[str, Any] | None = None) -> bool:
    """Validate the closed artifact set and its discovery FK/cardinality graph.

    ``refs`` is accepted only as a compatibility-shaped second argument when
    it is itself the complete candidate mapping.  An id-list context (the old
    vacuous API) is rejected explicitly.
    """
    # Preserve the artifact-closure gate as the first diagnostic.  This is
    # important for callers still passing the legacy `(filenames, refs)`
    # shape: a missing/14th/unknown artifact must not be masked by the later
    # typed-graph API error.
    if not isinstance(candidate, Mapping):
        names = tuple(candidate) if isinstance(candidate, Sequence) and not isinstance(candidate, (str, bytes, bytearray)) else ()
        if len(names) != len(ARTIFACT_FILENAMES) or set(names) != set(ARTIFACT_FILENAMES):
            _fail("artifact set must contain exactly 13 named files")
    if refs is not None:
        if not isinstance(refs, Mapping) or "artifacts" not in refs:
            _fail("foreign-key validation requires typed candidate artifacts")
        candidate = refs
    artifacts = _artifact_payloads(candidate)
    _validate_discovery(artifacts)
    return True


def validate_operation_purpose(operation: str, purpose: str) -> bool:
    """Enforce the closed discovery/process purpose mapping."""
    if operation not in PURPOSE_BY_OPERATION or purpose != PURPOSE_BY_OPERATION[operation]:
        _fail("operation/purpose mismatch")
    return True
