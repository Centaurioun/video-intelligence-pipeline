"""Immutable, local-only ReviewBundle records for the real-source FVS.

The bundle is deliberately a small record-envelope boundary.  It contains no
editorial decision and no execution side effect; once published it is sealed
and can only be read back or replaced by a new bundle identity.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import re
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

RECORD_TYPE = "vip_fvs.review_bundle"
V1_SCHEMA_VERSION = "vip_fvs.review_bundle.v1"
V2_SCHEMA_VERSION = "vip_fvs.review_bundle.v2"
V3_SCHEMA_VERSION = "vip_fvs.review_bundle.v3"
V4_SCHEMA_VERSION = "vip_fvs.review_bundle.v4"
SCHEMA_VERSION = V4_SCHEMA_VERSION
_V2_PLUS_VERSIONS = {V2_SCHEMA_VERSION, V3_SCHEMA_VERSION, V4_SCHEMA_VERSION}
_ALL_SCHEMA_VERSIONS = {V1_SCHEMA_VERSION, V2_SCHEMA_VERSION, V3_SCHEMA_VERSION, V4_SCHEMA_VERSION}
_RECORD_FIELDS = {"record_id", "record_type", "record_schema_version", "record_digest", "payload"}
_BASE_PAYLOAD_KEYS = {
    "bundle_id", "run_id", "created_at", "review_status", "source", "authorization",
    "query", "generation", "candidate", "refinement", "presentation", "dependency_digest", "decision",
}
_PAYLOAD_SECTIONS = ("source", "authorization", "query", "generation", "candidate", "refinement", "presentation")
_BASE_SECTION_KEYS: dict[str, frozenset[str]] = {
    "source": frozenset({
        "source_revision_id", "source_sha256", "source_byte_count", "selected_stream_index",
        "timebase", "probe_artifact_ref", "probe_digest",
    }),
    "authorization": frozenset({"discovery_policy_ref", "refinement_policy_ref", "policy_digest", "scope_digest"}),
    "query": frozenset({"query_id", "text", "digest"}),
    "generation": frozenset({
        "attempt_id", "generation_id", "semantic_space_id", "model_identity", "model_revision",
        "weights_digest", "processor_digest", "index_ref", "index_digest", "input_digest",
    }),
    "candidate": frozenset({
        "candidate_id", "rank", "score", "evidence_class", "binding_eligible",
        "assertion_digest", "semantic_interval",
    }),
    "refinement": frozenset({
        "refinement_id", "status", "source_revision_id", "selected_stream_index",
        "source_pts_interval", "timebase", "attempt_id", "evidence_artifact_ref",
        "evidence_digest", "evidence_class",
    }),
    "presentation": frozenset({"display_only", "start_seconds", "end_seconds"}),
}
_V4_PROVENANCE_KEYS = {
    "schema_id", "location_kind", "location", "candidate_assertion_ref", "candidate_digest",
    "source_revision_id", "source_sha256", "stream_index", "query_digest", "generation_id",
    "model_id", "index_generation_id", "evidence_class", "binding_eligible",
}
_REQUEST_IDENTITY_FIELDS = {
    "request_id", "candidate_assertion_ref", "producer_attempt_id",
    "idempotency_key", "request_digest", "request",
}
_REQUEST_IDENTITY_ID_FIELDS = (
    "request_id", "candidate_assertion_ref", "producer_attempt_id", "idempotency_key", "request_digest",
)
_REQUEST_FIELDS = {
    "request_id", "candidate_assertion_ref", "source_revision_id", "source_locator",
    "expected_source_sha256", "selected_stream_index", "requested_start_pts",
    "requested_end_pts", "producer_attempt_id", "idempotency_key", "expected_timebase",
}
_REQUEST_ID_FIELDS = (
    "request_id", "candidate_assertion_ref", "source_revision_id",
    "source_locator", "producer_attempt_id", "idempotency_key",
)
_DIGEST = lambda value: hashlib.sha256(value).hexdigest()
_HEX_DIGEST = re.compile(r"^[0-9a-f]{64}$")


def _id(value: Any, name: str) -> None:
    if not isinstance(value, str) or not 1 <= len(value) <= 256:
        raise ValueError(f"{name} must be a non-empty string of at most 256 characters")


def _non_empty_str(value: Any, name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")


def _digest(value: Any, name: str) -> None:
    if not isinstance(value, str) or _HEX_DIGEST.fullmatch(value) is None:
        raise ValueError(f"{name} must be a SHA-256 hex digest")


def _integer(value: Any, name: str, *, minimum: int = 0) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


def _number(value: Any, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")


def _object(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{name} must be an object")
    return value


def _timebase(value: Any, name: str) -> None:
    value = _object(value, name)
    _require_keys(value, {"num", "den"}, name)
    _integer(value["num"], f"{name}.num", minimum=1)
    _integer(value["den"], f"{name}.den", minimum=1)


def _interval(value: Any, name: str, *, pts: bool) -> None:
    value = _object(value, name)
    _require_keys(value, {"start", "end", "time_domain", "endpoint_semantics"}, name)
    if pts:
        _integer(value["start"], f"{name}.start")
        _integer(value["end"], f"{name}.end", minimum=1)
        if value["time_domain"] != "source_pts":
            raise ValueError(f"{name}.time_domain must be source_pts")
    else:
        _number(value["start"], f"{name}.start")
        _number(value["end"], f"{name}.end")
        if value["time_domain"] != "semantic_seconds":
            raise ValueError(f"{name}.time_domain must be semantic_seconds")
    if value["endpoint_semantics"] != "half_open":
        raise ValueError(f"{name}.endpoint_semantics must be half_open")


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


def _expected_source_keys(version: str, source: Mapping[str, Any]) -> set[str]:
    base = set(_BASE_SECTION_KEYS["source"])
    if version == V3_SCHEMA_VERSION:
        return base | {"source_locator", "snapshot"}
    if version != V4_SCHEMA_VERSION:
        return base
    has_snapshot = "snapshot" in source
    has_locator = "source_locator" in source
    if has_snapshot:
        return base | {"source_locator", "snapshot"}
    if has_locator:
        raise ValueError("v4 source snapshot identity must be complete")
    return base


def _expected_section_keys(version: str, source: Mapping[str, Any]) -> dict[str, set[str]]:
    # Keep the schema closed even when jsonschema is not installed in the tiny
    # runtime used for this package.  Nested values are checked by the checked-in
    # schema's exact key sets and the invariants below.
    if version not in _ALL_SCHEMA_VERSIONS:
        raise ValueError("unsupported ReviewBundle schema version")
    expected = {name: set(keys) for name, keys in _BASE_SECTION_KEYS.items()}
    if version in _V2_PLUS_VERSIONS:
        expected["refinement"] = expected["refinement"] | {"request_identity"}
    expected["source"] = _expected_source_keys(version, source)
    return expected


def _validate_source(source: Mapping[str, Any], *, version: str) -> None:
    _id(source["source_revision_id"], "source.source_revision_id")
    _digest(source["source_sha256"], "source.source_sha256")
    if version == V3_SCHEMA_VERSION or (version == V4_SCHEMA_VERSION and "snapshot" in source):
        _id(source["source_locator"], "source.source_locator")
        from .source_snapshot import verify_snapshot_evidence
        verify_snapshot_evidence(source["snapshot"])
        snapshot = source["snapshot"]
        actual = (snapshot.get("source_locator"), snapshot.get("snapshot_sha256"), snapshot.get("source_byte_count"))
        expected = (source["source_locator"], source["source_sha256"], source["source_byte_count"])
        if actual != expected:
            raise ValueError("source snapshot identity does not match source")
    _integer(source["source_byte_count"], "source.source_byte_count")
    _integer(source["selected_stream_index"], "source.selected_stream_index")
    _timebase(source["timebase"], "source.timebase")
    _id(source["probe_artifact_ref"], "source.probe_artifact_ref")
    _digest(source["probe_digest"], "source.probe_digest")


def _validate_discovery_sections(payload: Mapping[str, Any]) -> None:
    auth = payload["authorization"]
    _id(auth["discovery_policy_ref"], "authorization.discovery_policy_ref")
    _id(auth["refinement_policy_ref"], "authorization.refinement_policy_ref")
    _digest(auth["policy_digest"], "authorization.policy_digest")
    _digest(auth["scope_digest"], "authorization.scope_digest")

    query = payload["query"]
    _id(query["query_id"], "query.query_id")
    _non_empty_str(query["text"], "query.text")
    _digest(query["digest"], "query.digest")

    generation = payload["generation"]
    for key in ("attempt_id", "generation_id", "semantic_space_id", "model_identity", "model_revision", "index_ref"):
        _id(generation[key], f"generation.{key}")
    for key in ("weights_digest", "processor_digest", "index_digest", "input_digest"):
        _digest(generation[key], f"generation.{key}")


def _validate_point_location(raw_location: Any) -> Mapping[str, Any]:
    location = _object(raw_location, "candidate_provenance.location")
    _require_keys(location, {"domain", "pts", "timebase"}, "candidate_provenance.location")
    if location["domain"] != "source_pts":
        raise ValueError("candidate point domain must be source_pts")
    _integer(location["pts"], "candidate_provenance.location.pts")
    point_timebase = _object(location["timebase"], "candidate_provenance.location.timebase")
    _require_keys(point_timebase, {"numerator", "denominator"}, "candidate_provenance.location.timebase")
    _integer(point_timebase["numerator"], "candidate point timebase numerator", minimum=1)
    _integer(point_timebase["denominator"], "candidate point timebase denominator", minimum=1)
    return point_timebase


def _extract_v4_point_provenance(payload: Mapping[str, Any]) -> Mapping[str, Any]:
    if payload["candidate"]["semantic_interval"] is not None:
        raise ValueError("v4 POINT candidate semantic_interval must be null")
    provenance = _object(payload["candidate_provenance"], "candidate_provenance")
    _require_keys(provenance, _V4_PROVENANCE_KEYS, "candidate_provenance")
    if (provenance["schema_id"], provenance["location_kind"]) != ("vip_fvs.candidate_provenance.point.v1", "POINT"):
        raise ValueError("candidate_provenance must identify the closed POINT schema")
    return provenance


def _validate_v4_point_provenance_fields(provenance: Mapping[str, Any]) -> None:
    for name in ("schema_id", "candidate_assertion_ref", "source_revision_id", "generation_id", "model_id", "index_generation_id"):
        _id(provenance[name], f"candidate_provenance.{name}")
    for name in ("candidate_digest", "source_sha256", "query_digest"):
        _digest(provenance[name], f"candidate_provenance.{name}")
    _integer(provenance["stream_index"], "candidate_provenance.stream_index")


def _match_v4_point_provenance(
    provenance: Mapping[str, Any],
    point_timebase: Mapping[str, Any],
    payload: Mapping[str, Any],
) -> None:
    if provenance["evidence_class"] != "MATCHED":
        raise ValueError("candidate provenance must remain non-binding MATCHED evidence")
    if provenance["binding_eligible"] is not False:
        raise ValueError("candidate provenance must remain non-binding MATCHED evidence")
    candidate = payload["candidate"]
    source = payload["source"]
    generation = payload["generation"]
    actual = (
        provenance["candidate_assertion_ref"],
        provenance["candidate_digest"],
        provenance["source_revision_id"],
        provenance["source_sha256"],
        provenance["stream_index"],
        provenance["query_digest"],
        provenance["generation_id"],
        provenance["model_id"],
        provenance["index_generation_id"],
        point_timebase,
    )
    expected = (
        candidate["candidate_id"],
        candidate["assertion_digest"],
        source["source_revision_id"],
        source["source_sha256"],
        source["selected_stream_index"],
        payload["query"]["digest"],
        generation["generation_id"],
        generation["model_identity"],
        generation["index_ref"],
        {"numerator": source["timebase"]["num"], "denominator": source["timebase"]["den"]},
    )
    if actual != expected:
        raise ValueError("candidate POINT provenance identity does not match bundle")


def _validate_v4_point_provenance(payload: Mapping[str, Any]) -> None:
    provenance = _extract_v4_point_provenance(payload)
    point_timebase = _validate_point_location(provenance["location"])
    _validate_v4_point_provenance_fields(provenance)
    _match_v4_point_provenance(provenance, point_timebase, payload)


def _validate_presentation_and_invariants(payload: Mapping[str, Any], refinement: Mapping[str, Any]) -> None:
    presentation = payload["presentation"]
    _number(presentation["start_seconds"], "presentation.start_seconds")
    _number(presentation["end_seconds"], "presentation.end_seconds")
    if payload["candidate"]["evidence_class"] != "MATCHED" or payload["candidate"]["binding_eligible"] is not False:
        raise ValueError("candidate must remain non-binding MATCHED evidence")
    if (refinement["status"], refinement["evidence_class"]) != ("MEASURED", "MEASURED"):
        raise ValueError("refinement must be MEASURED")
    if presentation["display_only"] is not True:
        raise ValueError("presentation is display-only")
    source = payload["source"]
    generation = payload["generation"]
    actual = (
        refinement["source_revision_id"],
        refinement["selected_stream_index"],
        refinement["timebase"],
        refinement["attempt_id"],
    )
    expected = (
        source["source_revision_id"],
        source["selected_stream_index"],
        source["timebase"],
        generation["attempt_id"],
    )
    if actual != expected:
        raise ValueError("refinement source identity must match source and generation")


def _validate_refinement_and_presentation(payload: Mapping[str, Any], *, version: str) -> None:
    refinement = payload["refinement"]
    _id(refinement["refinement_id"], "refinement.refinement_id")
    _id(refinement["source_revision_id"], "refinement.source_revision_id")
    _integer(refinement["selected_stream_index"], "refinement.selected_stream_index")
    _interval(refinement["source_pts_interval"], "refinement.source_pts_interval", pts=True)
    _timebase(refinement["timebase"], "refinement.timebase")
    _id(refinement["attempt_id"], "refinement.attempt_id")
    _id(refinement["evidence_artifact_ref"], "refinement.evidence_artifact_ref")
    _digest(refinement["evidence_digest"], "refinement.evidence_digest")
    if version in _V2_PLUS_VERSIONS:
        _validate_request_identity(refinement["request_identity"], payload)
    _validate_presentation_and_invariants(payload, refinement)


def _validate_payload_envelope(payload: Mapping[str, Any], *, version: str) -> None:
    keys = set(_BASE_PAYLOAD_KEYS)
    if version == V4_SCHEMA_VERSION:
        keys.add("candidate_provenance")
    _require_keys(payload, keys, "payload")
    if payload["review_status"] != "AWAITING_EDITORIAL_DECISION" or payload["decision"] is not None:
        raise ValueError("ReviewBundle must await an editorial decision and have null decision")
    _id(payload["bundle_id"], "bundle_id")
    _id(payload["run_id"], "run_id")
    _non_empty_str(payload["created_at"], "created_at")
    _digest(payload["dependency_digest"], "dependency_digest")


def _validate_payload_sections(payload: Mapping[str, Any], *, version: str) -> None:
    for key in _PAYLOAD_SECTIONS:
        _object(payload[key], key)
    expected = _expected_section_keys(version, payload["source"])
    for name, required in expected.items():
        _require_keys(payload[name], required, name)


def _validate_candidate(payload: Mapping[str, Any], *, version: str) -> None:
    candidate = payload["candidate"]
    _id(candidate["candidate_id"], "candidate.candidate_id")
    _integer(candidate["rank"], "candidate.rank", minimum=1)
    _number(candidate["score"], "candidate.score")
    _digest(candidate["assertion_digest"], "candidate.assertion_digest")
    if version == V4_SCHEMA_VERSION:
        _validate_v4_point_provenance(payload)
    else:
        _interval(candidate["semantic_interval"], "candidate.semantic_interval", pts=False)


def _validate_payload(payload: Mapping[str, Any], *, version: str = V1_SCHEMA_VERSION) -> None:
    _validate_payload_envelope(payload, version=version)
    _validate_payload_sections(payload, version=version)
    _validate_source(payload["source"], version=version)
    _validate_discovery_sections(payload)
    _validate_candidate(payload, version=version)
    _validate_refinement_and_presentation(payload, version=version)
    _validate_finite(payload)


def _validate_expected_timebase(expected_timebase: Any) -> None:
    if expected_timebase is None:
        return
    if not isinstance(expected_timebase, (list, tuple)) or len(expected_timebase) != 2:
        raise ValueError("expected_timebase must be null or a two-integer pair")
    for index, part in enumerate(expected_timebase):
        _integer(part, f"expected_timebase[{index}]", minimum=1)


def _validate_request_identity_schema(identity: Any) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    identity_obj = _object(identity, "refinement.request_identity")
    _require_keys(identity_obj, _REQUEST_IDENTITY_FIELDS, "refinement.request_identity")
    for field in _REQUEST_IDENTITY_ID_FIELDS:
        _id(identity_obj[field], f"refinement.request_identity.{field}")
    _digest(identity_obj["request_digest"], "refinement.request_identity.request_digest")
    request = _object(identity_obj["request"], "refinement.request_identity.request")
    _require_keys(request, _REQUEST_FIELDS, "refinement.request_identity.request")
    for field in _REQUEST_ID_FIELDS:
        _id(request[field], f"refinement.request_identity.request.{field}")
    _digest(request["expected_source_sha256"], "refinement.request_identity.request.expected_source_sha256")
    _integer(request["selected_stream_index"], "refinement.request_identity.request.selected_stream_index")
    _integer(request["requested_start_pts"], "refinement.request_identity.request.requested_start_pts")
    _integer(request["requested_end_pts"], "refinement.request_identity.request.requested_end_pts", minimum=1)
    if request["requested_end_pts"] <= request["requested_start_pts"]:
        raise ValueError("request interval must be non-degenerate")
    _validate_expected_timebase(request["expected_timebase"])
    return identity_obj, request


def _verify_request_identity_digest(identity: Mapping[str, Any], request: Mapping[str, Any]) -> None:
    if any(identity[key] != request[key] for key in ("request_id", "candidate_assertion_ref", "producer_attempt_id", "idempotency_key")):
        raise ValueError("request identity fields do not match nested request")
    if hashlib.sha256(_canonical(dict(request))).hexdigest() != identity["request_digest"]:
        raise ValueError("request identity digest mismatch")


def _match_request_timebases(
    request: Mapping[str, Any],
    source: Mapping[str, Any],
    refinement: Mapping[str, Any],
) -> None:
    source_tb = source["timebase"]
    if source_tb.get("num") != 1 or source_tb != refinement["timebase"]:
        raise ValueError("v2 source and refinement timebases must be equal canonical 1/timescale pairs")
    expected_timebase = request["expected_timebase"]
    if expected_timebase is not None and list(expected_timebase) != [1, source_tb["den"]]:
        raise ValueError("request timebase must use the byte-measured canonical rational")


def _match_request_identity_to_bundle(request: Mapping[str, Any], payload: Mapping[str, Any]) -> None:
    source, refinement = payload["source"], payload["refinement"]
    actual = (
        request["source_revision_id"],
        request["expected_source_sha256"],
        request["selected_stream_index"],
        request["requested_start_pts"],
        request["requested_end_pts"],
        request["producer_attempt_id"],
    )
    expected = (
        source["source_revision_id"],
        source["source_sha256"],
        source["selected_stream_index"],
        refinement["source_pts_interval"]["start"],
        refinement["source_pts_interval"]["end"],
        refinement["attempt_id"],
    )
    if actual != expected:
        raise ValueError("request identity does not match bundle source/refinement")
    if "snapshot" in source and request["source_locator"] != source["snapshot"]["snapshot_path"]:
        raise ValueError("request identity must name verified snapshot path")
    _match_request_timebases(request, source, refinement)


def _validate_request_identity(identity: Any, payload: Mapping[str, Any]) -> None:
    identity_obj, request = _validate_request_identity_schema(identity)
    _verify_request_identity_digest(identity_obj, request)
    _match_request_identity_to_bundle(request, payload)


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
    projection = {
        "source": {k: source[k] for k in ("source_revision_id", "source_sha256", "source_byte_count", "selected_stream_index", "timebase", "probe_digest")},
        "authorization": {k: auth[k] for k in ("policy_digest", "scope_digest")},
        "query": {"query_id": query["query_id"], "digest": query["digest"]},
        "generation": {k: generation[k] for k in ("attempt_id", "generation_id", "semantic_space_id", "model_identity", "model_revision", "weights_digest", "processor_digest", "index_digest", "input_digest")},
        "candidate": {k: candidate[k] for k in ("candidate_id", "rank", "score", "evidence_class", "binding_eligible", "assertion_digest", "semantic_interval")},
        "refinement": {k: refinement[k] for k in ("refinement_id", "status", "source_revision_id", "selected_stream_index", "source_pts_interval", "timebase", "attempt_id", "evidence_digest", "evidence_class")},
    }
    if "snapshot" in source:
        projection["source"]["source_locator"] = source["source_locator"]
        projection["source"]["snapshot"] = copy.deepcopy(source["snapshot"])
    if "request_identity" in refinement:
        projection["refinement"]["request_identity"] = copy.deepcopy(refinement["request_identity"])
    if "candidate_provenance" in payload:
        projection["candidate_provenance"] = copy.deepcopy(payload["candidate_provenance"])
    return projection


def dependency_digest(payload: Mapping[str, Any]) -> str:
    """Return the digest of the load-bearing dependency projection."""
    if not isinstance(payload, Mapping):
        raise TypeError("payload must be an object")
    inferred_version = V4_SCHEMA_VERSION if "candidate_provenance" in payload else V3_SCHEMA_VERSION if "snapshot" in payload.get("source", {}) else V2_SCHEMA_VERSION if "request_identity" in payload.get("refinement", {}) else V1_SCHEMA_VERSION
    _validate_payload(payload, version=inferred_version)
    return _sha(_dependency_projection(payload))


def record_digest(record: Mapping[str, Any]) -> str:
    """Return the canonical envelope digest with only ``record_digest`` omitted."""
    if not isinstance(record, Mapping) or set(record) != _RECORD_FIELDS:
        raise ValueError("record envelope has exactly five fields")
    return _sha({key: record[key] for key in ("record_id", "record_type", "record_schema_version", "payload")})


def _validate_record_envelope(record: Mapping[str, Any]) -> None:
    if not isinstance(record, Mapping) or set(record) != _RECORD_FIELDS:
        raise ValueError("record envelope has exactly five fields")
    _id(record["record_id"], "record_id")
    if record["record_type"] != RECORD_TYPE or record["record_schema_version"] not in _ALL_SCHEMA_VERSIONS:
        raise ValueError("unexpected ReviewBundle record type or schema version")
    _digest(record["record_digest"], "record_digest")
    payload = _object(record["payload"], "payload")
    _validate_payload(payload, version=record["record_schema_version"])


def _load_canonical_refinement_artifact(refinement: Mapping[str, Any]) -> Mapping[str, Any]:
    path = Path(refinement["evidence_artifact_ref"])
    try:
        raw = path.read_bytes()
        artifact = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("persisted refinement artifact is unavailable or invalid") from exc
    artifact_obj = _object(artifact, "persisted refinement artifact")
    canonical_artifact = _canonical(artifact_obj)
    if raw not in {canonical_artifact, canonical_artifact + b"\n"}:
        raise ValueError("persisted refinement artifact is not canonical JSON")
    if artifact_obj.get("evidence_digest") != refinement["evidence_digest"]:
        raise ValueError("persisted refinement evidence digest does not match bundle")
    return artifact_obj


def _revalidate_e01_refinement_artifact(artifact: Mapping[str, Any], expected_digest: str) -> None:
    from gate3 import authority
    from gate3.refinement import is_binding_eligible
    try:
        if authority.assert_evidence_digest(authority.RECORD_KIND_REFINEMENT, artifact) != expected_digest:
            raise ValueError("persisted refinement evidence digest is invalid")
        if not is_binding_eligible(artifact):
            raise ValueError("persisted refinement is not currently byte-authoritative")
    except Exception as exc:
        raise ValueError("persisted refinement failed current E01 revalidation") from exc


def _find_byte_binding_entry(artifact: Mapping[str, Any]) -> Mapping[str, Any] | None:
    for entry in artifact.get("validation_results", ()):
        if isinstance(entry, Mapping) and entry.get("check") == "C2_named_byte_binding":
            return entry
    return None


def _match_refinement_artifact_identity(artifact: Mapping[str, Any], payload: Mapping[str, Any]) -> dict[str, Any]:
    refinement = payload["refinement"]
    binding = _find_byte_binding_entry(artifact)
    if "snapshot" in payload["source"]:
        byte_authority = binding.get("byte_authority") if isinstance(binding, Mapping) else None
        if (not isinstance(byte_authority, Mapping)
                or byte_authority.get("snapshot_evidence") != payload["source"]["snapshot"]):
            raise ValueError("persisted refinement snapshot identity does not match bundle")
    identity = binding.get("request_identity") if isinstance(binding, Mapping) else None
    _validate_request_identity(identity, payload)
    interval = refinement["source_pts_interval"]
    actual = (
        artifact.get("refinement_id"),
        artifact.get("attempt_id"),
        artifact.get("source_revision_id"),
        artifact.get("source_content_digest"),
        artifact.get("stream_index"),
        artifact.get("time_domain"),
        artifact.get("start_ticks"),
        artifact.get("end_ticks"),
        artifact.get("time_base"),
    )
    expected = (
        refinement["refinement_id"],
        refinement["attempt_id"],
        refinement["source_revision_id"],
        payload["source"]["source_sha256"],
        refinement["selected_stream_index"],
        "source_pts",
        interval["start"],
        interval["end"],
        refinement["timebase"],
    )
    if actual != expected:
        raise ValueError("persisted refinement identity does not match bundle")
    return copy.deepcopy(dict(identity))


def _resolve_artifact_identity(payload: Mapping[str, Any]) -> dict[str, Any]:
    refinement = payload["refinement"]
    artifact = _load_canonical_refinement_artifact(refinement)
    _revalidate_e01_refinement_artifact(artifact, refinement["evidence_digest"])
    return _match_refinement_artifact_identity(artifact, payload)


@dataclass(frozen=True)
class ReviewBundle:
    _payload: dict[str, Any]
    record_digest: str
    _version: str = V1_SCHEMA_VERSION
    _current_e01_validated: bool = False

    @classmethod
    def create(cls, payload: Mapping[str, Any], *, run_id: str, bundle_id: str, created_at: str) -> ReviewBundle:
        if not isinstance(payload, Mapping):
            raise TypeError("payload must be an object")
        value = copy.deepcopy(dict(payload))
        value.update({"run_id": run_id, "bundle_id": bundle_id, "created_at": created_at})
        artifact_path = Path(value["refinement"]["evidence_artifact_ref"])
        if not artifact_path.exists():
            raise ValueError("new ReviewBundle requires a persisted E01 refinement artifact")
        resolved_identity = _resolve_artifact_identity(value)
        if "request_identity" in value["refinement"] and value["refinement"]["request_identity"] != resolved_identity:
            raise ValueError("caller-supplied request identity does not match persisted artifact")
        value["refinement"]["request_identity"] = resolved_identity
        version = V4_SCHEMA_VERSION if "candidate_provenance" in value else V3_SCHEMA_VERSION if "snapshot" in value.get("source", {}) else V2_SCHEMA_VERSION
        _validate_payload(value, version=version)
        dependency = dependency_digest(value)
        if value["dependency_digest"] not in {dependency, "0" * 64}:
            raise ValueError("dependency_digest does not match payload dependencies")
        value["dependency_digest"] = dependency
        record = {"record_id": bundle_id, "record_type": RECORD_TYPE,
                  "record_schema_version": version, "payload": value}
        digest = record_digest({**record, "record_digest": ""})
        return cls(value, digest, version, version in _V2_PLUS_VERSIONS)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> ReviewBundle:
        _validate_record_envelope(record)
        expected = record_digest(record)
        if record["record_digest"] != expected:
            raise ValueError("record digest mismatch")
        if record["record_id"] != record["payload"]["bundle_id"]:
            raise ValueError("record_id must equal payload bundle_id")
        dependency = dependency_digest(record["payload"])
        if record["payload"]["dependency_digest"] != dependency:
            raise ValueError("dependency digest mismatch")
        payload = copy.deepcopy(dict(record["payload"]))
        version = record["record_schema_version"]
        validated = False
        try:
            _resolve_artifact_identity(payload)
            validated = True
        except (OSError, ValueError, TypeError, KeyError):
            validated = False
        return cls(payload, expected, version, validated)

    @property
    def dependency_digest(self) -> str:
        return self._payload["dependency_digest"]

    @property
    def current_e01_validated(self) -> bool:
        return self._current_e01_validated

    @property
    def payload(self) -> dict[str, Any]:
        return copy.deepcopy(self._payload)

    def to_record(self) -> dict[str, Any]:
        return {"record_id": self._payload["bundle_id"], "record_type": RECORD_TYPE,
                "record_schema_version": self._version, "record_digest": self.record_digest,
                "payload": self.payload}


def _validate_publishable_bundle(bundle: Any) -> None:
    if not isinstance(bundle, ReviewBundle):
        raise TypeError("bundle must be a ReviewBundle")
    if bundle._version not in _V2_PLUS_VERSIONS:
        raise ValueError("historical v1 ReviewBundle is immutable and cannot be republished")
    identity = _resolve_artifact_identity(bundle.payload)
    if identity != bundle.payload["refinement"].get("request_identity"):
        raise ValueError("persisted refinement request identity changed before publication")


def _unlink_if_exists(path: str) -> None:
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass


def _fsync_directory(directory: Path) -> None:
    directory_fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)


def _write_staged_temp_file(target: Path, data: bytes) -> str:
    fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        _unlink_if_exists(temp_name)
        raise
    return temp_name


def _publish_staged_bundle(temp_name: str, target: Path, expected_digest: str) -> bool:
    """Atomically link ``temp_name`` to ``target``; return True if newly linked."""
    try:
        # A hard link is an atomic, OS-level exclusive publication of the
        # already-fsynced temporary inode.  Unlike check-then-replace, a
        # concurrent publisher cannot clobber the first sealed bundle.
        os.link(temp_name, target)
        return True
    except FileExistsError:
        existing = load_review_bundle(target)
        if existing.record_digest == expected_digest:
            return False
        raise ValueError("sealed ReviewBundle already exists with a different digest")
    finally:
        _unlink_if_exists(temp_name)


def save_review_bundle(bundle: ReviewBundle, path: str | os.PathLike[str]) -> Path:
    _validate_publishable_bundle(bundle)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    data = _canonical(bundle.to_record()) + b"\n"
    temp_name = _write_staged_temp_file(target, data)
    if _publish_staged_bundle(temp_name, target, bundle.record_digest):
        _fsync_directory(target.parent)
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
