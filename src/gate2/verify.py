"""Deterministic, fail-closed validation for F03 evidence envelopes."""
from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from pathlib import Path
from typing import Any, Mapping

from .preregistration import Preregistration

_EVIDENCE_CLASSES = {
    "MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE", "NOT_OBSERVED",
}
_CONTRACT_FIELDS = {"dependency_heads", "preregistration_path", "preregistration_digest", "freeze_digest", "workload_digest", "config_digest",
                    "fault_schedule_digest", "metric_definitions", "decision_digest", "candidate"}
_OBSERVATION_FIELDS = frozenset({
    "metric_id", "status", "value", "unit", "evidence_class", "carrier_path",
    "carrier_sha256", "dependency_id", "dependency_heads", "candidate",
    "preregistration_digest", "freeze_digest", "workload_digest", "config_digest",
    "fault_schedule_digest", "repetition", "reason_provenance",
})
_REASON_PROVENANCE_FIELDS = frozenset({
    "schema_version", "state", "reason_code", "evidence_identity",
})
_REASON_CODES = {
    "MEASURED": "OBSERVED",
    "UNAVAILABLE": "SOURCE_UNAVAILABLE",
    "INFERRED": "CONTEXT_INFERENCE",
}
_F01_CONSUMED_CONTRACTS = {
    "gate2_synthetic_candidate": "88bff2e1be00bf3717a48c00a3529cabce3d16b5",
    "gate2_reconciliation": "063ae16e9ae6122bd5a460e80a4b167aa0d60a4e",
    "canonical_contracts": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
    "resource_policy_v5": "4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9",
    "gate2_protocol_candidate": "04ea5cd54eada4ac0d0610f8f4628a7c871987b7",
    "gate2_measure_candidate": "07588fc7c721068b678f41023f7358b53c275c0b",
    "gate2_preregistration_schema_candidate": "3530190eabd6efccfae0cb090423c310c6e12c02",
    "gate2_measurement_schema_candidate": "0bf2b12cd75a0d72e815e82089f180a7d5e04070",
}
_F01_RESOURCE_POLICY = {
    "schema_version": 5,
    "resource_leases": {
        "HEAVY_CPU": {
            "policy": "ADAPTIVE_MEASURED_LEASE",
            "initial_max_concurrent": 2,
            "calibration_target_max_concurrent": 3,
            "fallback_max_concurrent": 1,
        },
    },
}
_ACCEPTED_DEPENDENCY_HEADS = {
    "F01": {"sha": "345f9526d54f4fbd582c15f4b0f613bc8ab3996e", "tree": "daea7e43cfae051a56927daaf51da5e2a221759d"},
    "F02": {"sha": "d8c42ba7c276e8df86991904efaf0dc09ed5fd01", "tree": "720459d545f387688bd1eae1c9a5656d39b75aee"},
}


def canonical_digest(value: Any) -> str:
    """SHA-256 of canonical UTF-8 JSON (sorted keys, compact separators)."""
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                         allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def verify_evidence(evidence: Mapping[str, Any], expected_contract: Mapping[str, Any], *, carrier_root: str | Path | None = None) -> dict[str, Any]:
    """Validate identity, carriers and decision binding; any defect rejects the envelope."""
    errors: list[str] = []
    if not isinstance(evidence, Mapping) or not isinstance(expected_contract, Mapping):
        errors.append("evidence and expected_contract must be objects")
        return _result(errors)
    if set(expected_contract) != _CONTRACT_FIELDS:
        errors.append("expected contract is incomplete or has unknown fields")
    for key in ("preregistration_digest", "freeze_digest", "workload_digest", "config_digest", "fault_schedule_digest"):
        value = expected_contract.get(key)
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            errors.append(f"invalid {key}")
    deps = expected_contract.get("dependency_heads")
    if not isinstance(deps, Mapping) or set(deps) != {"F01", "F02"} or any(
        not isinstance(v, Mapping) or len(v.get("sha", "")) != 40 or len(v.get("tree", "")) != 40
        for v in deps.values()
    ):
        errors.append("invalid dependency heads")
    elif deps != _ACCEPTED_DEPENDENCY_HEADS:
        errors.append("dependency heads do not match the accepted F01/F02 candidates")
    candidate = expected_contract.get("candidate")
    if not isinstance(candidate, Mapping) or any(
        not isinstance(candidate.get(k), str) or len(candidate[k]) != 40 or any(c not in "0123456789abcdef" for c in candidate[k])
        for k in ("sha", "tree")
    ):
        errors.append("invalid candidate identity")
    elif isinstance(deps, Mapping) and candidate != deps.get("F02"):
        errors.append("candidate must match the pinned F02 head")
    digest = expected_contract.get("decision_digest")
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        errors.append("invalid expected decision digest")
    metrics = expected_contract.get("metric_definitions")
    if not isinstance(metrics, Mapping) or not metrics:
        errors.append("invalid metric definitions")
    else:
        for name, definition in metrics.items():
            if not isinstance(definition, Mapping):
                errors.append(f"invalid definition for {name}")
                continue
            unit = definition.get("unit")
            if not isinstance(unit, str) or not unit:
                errors.append(f"invalid unit for {name}")
            reps = definition.get("repetitions")
            if isinstance(reps, bool) or not isinstance(reps, int) or reps < 1:
                errors.append(f"invalid repetitions for {name}")
            limits = [definition.get(k) for k in ("min", "max") if k in definition]
            if not limits or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in limits):
                errors.append(f"invalid numeric bounds for {name}")
    root = Path(carrier_root).resolve() if carrier_root is not None else None
    prereg_path_value = expected_contract.get("preregistration_path")
    if not isinstance(prereg_path_value, str) or not prereg_path_value:
        errors.append("invalid preregistration path")
    elif root is None:
        errors.append("carrier root required to verify preregistration")
    else:
        relative_prereg = Path(prereg_path_value)
        resolved_prereg = (root / relative_prereg).resolve()
        if relative_prereg.is_absolute() or not resolved_prereg.is_relative_to(root):
            errors.append("preregistration path escapes evidence root")
        else:
            try:
                prereg_bytes = resolved_prereg.read_bytes()
                if hashlib.sha256(prereg_bytes).hexdigest() != expected_contract.get("preregistration_digest"):
                    errors.append("preregistration digest does not match carrier")
                preregistration = json.loads(prereg_bytes)
                if not isinstance(preregistration, Mapping):
                    errors.append("preregistration must be an object")
                else:
                    freeze_digest = preregistration.get("freeze_digest")
                    payload = {key: value for key, value in preregistration.items() if key != "freeze_digest"}
                    frozen = Preregistration.from_payload(
                        payload,
                        consumed_contracts=_F01_CONSUMED_CONTRACTS,
                        resource_policy=_F01_RESOURCE_POLICY,
                    ).seal()
                    if not isinstance(freeze_digest, str) or freeze_digest != frozen.freeze_digest:
                        errors.append("preregistration freeze digest does not match canonical F01 payload")
                    if frozen.canonical_bytes() != prereg_bytes:
                        errors.append("preregistration bytes are not canonical F01 schema-v1 bytes")
                    if expected_contract.get("freeze_digest") != frozen.freeze_digest:
                        errors.append("expected freeze digest does not match F01 preregistration")
                    if expected_contract.get("workload_digest") != payload["workload_identity"]["digest"]:
                        errors.append("expected workload digest does not match F01 preregistration")
                    if expected_contract.get("config_digest") != payload["configuration_identity"]["digest"]:
                        errors.append("expected configuration digest does not match F01 preregistration")
                    if expected_contract.get("fault_schedule_digest") != canonical_digest(payload["fault_schedule"]):
                        errors.append("expected fault schedule digest does not match F01 preregistration")
                    if deps != _ACCEPTED_DEPENDENCY_HEADS:
                        errors.append("expected dependency heads do not match accepted F01/F02 candidates")
                    if payload.get("dependency_generations") != {
                        "F01": _ACCEPTED_DEPENDENCY_HEADS["F01"]["sha"],
                        "F02": _ACCEPTED_DEPENDENCY_HEADS["F02"]["sha"],
                    }:
                        errors.append("preregistration generations do not bind accepted F01/F02 heads")
                    derived: dict[str, dict[str, Any]] = {}
                    for item in payload["metrics"]:
                        metric_id = item["name"]
                        if metric_id not in payload["numeric_bounds"]:
                            errors.append(f"preregistration has no numeric bound for {metric_id}")
                            continue
                        if metric_id in derived:
                            errors.append(f"duplicate preregistration metric {metric_id}")
                        derived[metric_id] = {
                            "unit": item["unit"],
                            "min": 0,
                            "max": payload["numeric_bounds"][metric_id],
                            "repetitions": payload["fault_schedule"]["repetitions"],
                        }
                    if derived != metrics:
                        errors.append("metric definitions are not preregistration-derived")
            except (OSError, UnicodeDecodeError, json.JSONDecodeError, AttributeError, TypeError, ValueError):
                errors.append("preregistration unavailable or invalid JSON")
    for key in ("dependency_heads", "preregistration_path", "preregistration_digest", "freeze_digest", "workload_digest", "config_digest", "fault_schedule_digest", "metric_definitions"):
        if evidence.get(key) != expected_contract.get(key):
            errors.append(f"{key} identity mismatch")
    if evidence.get("candidate") != expected_contract.get("candidate"):
        errors.append("candidate identity mismatch")
    observations = evidence.get("observations")
    if not isinstance(observations, list):
        errors.append("observations must be an array")
        observations = []
    counts: Counter[str] = Counter()
    repetitions_seen: dict[str, set[int]] = {}
    for item in observations:
        if not isinstance(item, Mapping):
            errors.append("observation must be an object")
            continue
        unknown_fields = set(item) - _OBSERVATION_FIELDS
        if unknown_fields:
            errors.append(f"unknown observation fields: {sorted(unknown_fields)}")
            continue
        envelope_version = evidence.get("version")
        if envelope_version == "f03-evidence.v1" and "reason_provenance" in item:
            errors.append("v1 evidence cannot be upgraded with reason provenance")
        elif envelope_version == "f03-evidence.v2":
            provenance = item.get("reason_provenance")
            if not isinstance(provenance, Mapping):
                errors.append("v2 reason provenance is required")
            elif set(provenance) != _REASON_PROVENANCE_FIELDS:
                errors.append("reason provenance has missing or unknown fields")
            else:
                state = provenance.get("state")
                if provenance.get("schema_version") != "gate2.reason-provenance.v1":
                    errors.append("unsupported reason provenance schema version")
                if not isinstance(state, str) or state not in _REASON_CODES or provenance.get("reason_code") != _REASON_CODES.get(state):
                    errors.append("reason provenance state and reason code conflict")
                expected_identity = {
                    key: item.get(key)
                    for key in ("metric_id", "repetition", "status", "value", "unit", "dependency_id",
                                "evidence_class", "carrier_path", "carrier_sha256",
                                "dependency_heads", "candidate",
                                "preregistration_digest", "freeze_digest", "workload_digest",
                                "config_digest", "fault_schedule_digest")
                }
                if provenance.get("evidence_identity") != expected_identity:
                    errors.append("reason provenance evidence identity is stale or conflicting")
                if item.get("status") == "NOT_OBSERVED" and state != "UNAVAILABLE":
                    errors.append("NOT_OBSERVED reason provenance must be UNAVAILABLE; historical reason cannot be inferred")
                if item.get("status") == "MEASURED" and state != "MEASURED":
                    errors.append("MEASURED evidence requires MEASURED reason provenance")
        metric = item.get("metric_id")
        definition = metrics.get(metric) if isinstance(metrics, Mapping) else None
        if not isinstance(definition, Mapping):
            errors.append("unknown metric carrier")
            continue
        counts[metric] += 1
        if item.get("unit") != definition.get("unit"):
            errors.append(f"carrier unit mismatch for {metric}")
        if item.get("status") not in {"MEASURED", "NOT_OBSERVED"}:
            errors.append(f"invalid evidence status for {metric}")
        if item.get("evidence_class") is not None and item.get("evidence_class") not in _EVIDENCE_CLASSES:
            errors.append(f"invalid evidence class for {metric}")
        if item.get("status") == "MEASURED" and item.get("evidence_class") != "MEASURED":
            errors.append(f"non-measured evidence class for measured carrier {metric}")
        if item.get("status") == "NOT_OBSERVED" and item.get("evidence_class") is not None:
            errors.append(f"NOT_OBSERVED must not claim an evidence class for {metric}")
        for key in ("preregistration_digest", "freeze_digest", "workload_digest", "config_digest", "fault_schedule_digest"):
            if item.get(key) != expected_contract.get(key):
                errors.append(f"carrier {key} mismatch for {metric}")
        if item.get("dependency_heads") != expected_contract.get("dependency_heads"):
            errors.append(f"carrier dependency heads mismatch for {metric}")
        if item.get("candidate") != expected_contract.get("candidate"):
            errors.append(f"candidate identity mismatch for {metric}")
        dependency_id = item.get("dependency_id")
        dependency_heads = expected_contract.get("dependency_heads", {})
        if dependency_id not in {"F01", "F02", "F01+F02"}:
            errors.append(f"unknown dependency source for {metric}")
        elif ("F01" in dependency_id and "F01" not in dependency_heads) or (
                "F02" in dependency_id and "F02" not in dependency_heads):
            errors.append(f"dependency source is not pinned for {metric}")
        if item.get("candidate") != expected_contract.get("candidate"):
            errors.append(f"dependency source/candidate mismatch for {metric}")
        carrier_path = item.get("carrier_path")
        if isinstance(dependency_id, str) and "attempt4" in dependency_id.lower().replace("-", "").replace("_", ""):
            errors.append(f"historical Attempt-4 cannot provide a current carrier for {metric}")
        if isinstance(carrier_path, str) and "attempt4" in carrier_path.lower().replace("-", "").replace("_", ""):
            errors.append(f"historical Attempt-4 path cannot provide a current carrier for {metric}")
        if item.get("status") == "MEASURED":
            carrier_hash = item.get("carrier_sha256")
            if not isinstance(item.get("carrier_path"), str) or not isinstance(carrier_hash, str) or len(carrier_hash) != 64 or any(c not in "0123456789abcdef" for c in carrier_hash):
                errors.append(f"measured carrier provenance missing for {metric}")
            elif root is None:
                errors.append(f"carrier root required for measured carrier {metric}")
            else:
                rel = Path(item["carrier_path"])
                candidate_path = (root / rel).resolve()
                if rel.is_absolute() or not candidate_path.is_relative_to(root):
                    errors.append(f"carrier path escapes evidence root for {metric}")
                else:
                    try:
                        raw = candidate_path.read_bytes()
                        if hashlib.sha256(raw).hexdigest() != carrier_hash:
                            errors.append(f"carrier content hash mismatch for {metric}")
                        else:
                            carrier = json.loads(raw)
                            records = carrier if isinstance(carrier, list) else carrier.get("observations") if isinstance(carrier, Mapping) else None
                            if not isinstance(records, list):
                                errors.append(f"carrier has no observation records for {metric}")
                            else:
                                rep = item.get("repetition")
                                matches = [row for row in records if isinstance(row, Mapping) and row.get("repetition") == rep]
                                if len(matches) != 1:
                                    errors.append(f"carrier repetition missing or ambiguous for {metric}")
                                else:
                                    row = matches[0]
                                    if row.get("unit") != item.get("unit") or row.get("value") != item.get("value"):
                                        errors.append(f"carrier observation mismatch for {metric}")
                            if isinstance(carrier, Mapping) and carrier.get("metric_id", metric) != metric:
                                errors.append(f"carrier metric identity mismatch for {metric}")
                    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
                        errors.append(f"carrier unavailable or invalid JSON for {metric}")
        elif item.get("value") is not None or item.get("carrier_path") is not None or item.get("carrier_sha256") is not None:
            errors.append(f"NOT_OBSERVED carrier contains measured value/provenance for {metric}")
        value = item.get("value")
        if item.get("status") == "MEASURED" and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)):
            errors.append(f"missing numeric carrier for {metric}")
        if isinstance(item.get("repetition"), bool) or not isinstance(item.get("repetition"), int):
            errors.append(f"invalid repetition index for {metric}")
        elif not isinstance(definition.get("repetitions"), int) or item["repetition"] < 1 or item["repetition"] > definition["repetitions"]:
            errors.append(f"repetition index outside contract for {metric}")
        else:
            seen = repetitions_seen.setdefault(metric, set())
            if item["repetition"] in seen:
                errors.append(f"duplicate repetition index for {metric}")
            seen.add(item["repetition"])
    if isinstance(metrics, Mapping):
        for metric in metrics:
            reps = metrics[metric].get("repetitions", 0)
            if counts[metric] != reps:
                errors.append(f"carrier repetition count mismatch for {metric}")
    if evidence.get("decision_digest") != expected_contract.get("decision_digest"):
        errors.append("decision digest mismatch")
    if evidence.get("version") not in {"f03-evidence.v1", "f03-evidence.v2"}:
        errors.append("unsupported evidence envelope version")
    return _result(errors)


def _result(errors: list[str]) -> dict[str, Any]:
    return {
        "verified": not errors,
        "errors": errors,
        "production_eligible": False,
        "gate_promotion": False,
        "mechanism_adopted": False,
    }
