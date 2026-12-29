"""Deterministic, fail-closed validation for F03 evidence envelopes."""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from .preregistration import Preregistration

# Evidence classes are the five approved assertion-level classes. NOT_OBSERVED
# is an availability/status condition and never a class.
_EVIDENCE_CLASSES = {
    "MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
}
# Only the current provenance-bearing envelope is admitted. The historical
# f03-evidence.v1 envelope has no reason provenance, so admitting it would
# silently downgrade current provenance to a declaration-only claim.
_EVIDENCE_VERSIONS = frozenset({"f03-evidence.v2"})
_ATTEMPT_4 = re.compile(r"attempt0*4(?!\d)")
_NOT_OBSERVED_PROVENANCE_STATES = frozenset({"UNAVAILABLE", "INFERRED"})
_CONTRACT_FIELDS = {"dependency_heads", "preregistration_path", "preregistration_digest", "freeze_digest", "workload_digest", "config_digest",
                    "fault_schedule_digest", "metric_definitions", "decision_digest", "candidate"}
_EVIDENCE_FIELDS = _CONTRACT_FIELDS | {"version", "observations"}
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
_F01_CONSUMED_CONTRACT_IDS = frozenset({
    "gate2_synthetic_candidate", "gate2_reconciliation", "canonical_contracts",
    "resource_policy_v5", "gate2_protocol_candidate", "gate2_measure_candidate",
    "gate2_preregistration_schema_candidate", "gate2_measurement_schema_candidate",
})
# Every consumed contract fingerprint is resolved from committed git objects,
# never from worktree bytes. Fingerprint declarations alone never authorize the
# freeze.
_F01_CONSUMED_CONTRACT_PATHS = {
    "gate2_reconciliation": "docs/audits/2026-09-13-portfolio-state-reconciliation-after-gate2-m3.md",
    "canonical_contracts": "docs/architecture/CANONICAL_CONTRACTS.md",
    "resource_policy_v5": "docs/portfolio/portfolio-v1/resource-policy-v5.yaml",
    "gate2_measure_candidate": "src/gate2/measure.py",
    "gate2_preregistration_schema_candidate": "schemas/gate2/preregistration.json",
    "gate2_measurement_schema_candidate": "schemas/gate2/measurement.json",
}
_F01_CONSUMED_OBJECT_CONTRACTS = {
    "gate2_synthetic_candidate": {
        "kind": "commit",
        "commit": "88bff2e1be00bf3717a48c00a3529cabce3d16b5",
    },
    "gate2_protocol_candidate": {
        "kind": "blob",
        "commit": "88bff2e1be00bf3717a48c00a3529cabce3d16b5",
        "path": "src/gate2/protocol.py",
    },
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
_GIT_TIMEOUT_SECONDS = 10


class ProvenanceError(ValueError):
    """A consumed contract or accepted generation could not be proven."""


def _git(git_root: str | Path, *args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["git", "-C", str(git_root), *args],
            capture_output=True, text=True, timeout=_GIT_TIMEOUT_SECONDS, check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ProvenanceError(f"git object resolution unavailable: {exc}") from exc


def discover_git_root(start: str | Path) -> Path | None:
    """Resolve the repository that owns an evidence root; None when absent."""
    try:
        resolved = Path(start).resolve()
    except OSError:
        return None
    probe = resolved if resolved.is_dir() else resolved.parent
    try:
        completed = subprocess.run(
            ["git", "-C", str(probe), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=_GIT_TIMEOUT_SECONDS, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if completed.returncode != 0:
        return None
    root = completed.stdout.strip()
    return Path(root) if root else None


def git_blob_sha(data: bytes) -> str:
    """Git object identity of blob content (sha1 over the canonical header)."""
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def _blob_at(git_root: Path, commit: str, relative: Path) -> str:
    probe = _git(git_root, "rev-parse", "--verify", f"{commit}:{relative.as_posix()}")
    if probe.returncode != 0:
        raise ProvenanceError(
            f"consumed contract source is absent from the accepted generation: {relative.as_posix()}"
        )
    blob = probe.stdout.strip()
    kind = _git(git_root, "cat-file", "-t", blob)
    if kind.returncode != 0 or kind.stdout.strip() != "blob":
        raise ProvenanceError(f"consumed contract is not a blob: {relative.as_posix()}")
    return blob


def _blob_text(git_root: Path, blob: str) -> str:
    """Read a blob's committed content without touching the worktree."""
    completed = _git(git_root, "cat-file", "blob", blob)
    if completed.returncode != 0:
        raise ProvenanceError(f"consumed contract blob cannot be read: {blob}")
    return completed.stdout


def resolve_accepted_heads(git_root: str | Path) -> dict[str, dict[str, str]]:
    """Require the accepted F01/F02 commits and their declared trees to exist."""
    root = Path(git_root)
    resolved: dict[str, dict[str, str]] = {}
    for generation, head in _ACCEPTED_DEPENDENCY_HEADS.items():
        kind = _git(root, "cat-file", "-t", head["sha"])
        if kind.returncode != 0 or kind.stdout.strip() != "commit":
            raise ProvenanceError(f"accepted {generation} commit cannot be resolved")
        tree = _git(root, "rev-parse", "--verify", f"{head['sha']}^{{tree}}")
        if tree.returncode != 0 or tree.stdout.strip() != head["tree"]:
            raise ProvenanceError(f"accepted {generation} tree does not match its declared identity")
        resolved[generation] = {"sha": head["sha"], "tree": head["tree"]}
    return resolved


def resolve_contract_fingerprints(git_root: str | Path) -> dict[str, str]:
    """Derive the current F01 consumed-contract fingerprints from real objects."""
    root = Path(git_root)
    fingerprints: dict[str, str] = {}
    accepted_f01 = _ACCEPTED_DEPENDENCY_HEADS["F01"]["sha"]
    for contract_id, relative_text in _F01_CONSUMED_CONTRACT_PATHS.items():
        # Every consumed contract is bound to the accepted F01 generation, never
        # to whatever bytes happen to be in the current worktree.
        fingerprints[contract_id] = _blob_at(root, accepted_f01, Path(relative_text))
    for contract_id, spec in _F01_CONSUMED_OBJECT_CONTRACTS.items():
        kind = _git(root, "cat-file", "-t", spec["commit"])
        if kind.returncode != 0 or kind.stdout.strip() != "commit":
            raise ProvenanceError(f"certified contract generation cannot be resolved: {contract_id}")
        if spec["kind"] == "commit":
            fingerprints[contract_id] = spec["commit"]
        else:
            fingerprints[contract_id] = _blob_at(root, spec["commit"], Path(spec["path"]))
    if set(fingerprints) != set(_F01_CONSUMED_CONTRACT_IDS):
        raise ProvenanceError("consumed-contract fingerprint set is incomplete")
    return fingerprints


def _extract_schema_version(stripped: str, current: int | None) -> int | None:
    if not stripped.startswith("schema_version:"):
        return current
    raw_version = stripped.split(":", 1)[1].strip()
    return int(raw_version) if raw_version.isdigit() else current


def _split_policy_entry(stripped: str) -> tuple[str, int | str]:
    if ":" not in stripped:
        raise ProvenanceError("HEAVY_CPU lease declaration is malformed")
    key, value = (part.strip() for part in stripped.split(":", 1))
    return key, int(value) if value.isdigit() else value


def _consume_policy_line(
    raw_line: str,
    state: dict[str, Any],
    lease: dict[str, Any],
) -> None:
    stripped = raw_line.strip()
    if not stripped or stripped.startswith("#"):
        return
    indent = len(raw_line) - len(raw_line.lstrip(" "))
    if indent == 0:
        state["section"] = stripped.rstrip(":")
        state["subsection"] = ""
        state["schema_version"] = _extract_schema_version(stripped, state["schema_version"])
        return
    if state["section"] != "resource_leases":
        return
    if 2 <= indent < 4 and stripped.endswith(":"):
        state["subsection"] = stripped[:-1]
        return
    if indent >= 4 and state["subsection"] == "HEAVY_CPU":
        key, value = _split_policy_entry(stripped)
        lease[key] = value


def _resource_policy_lease(policy_text: str) -> dict[str, Any]:
    """Extract the HEAVY_CPU lease declaration from resource-policy-v5 YAML.

    A deliberately narrow indentation parse keeps the verifier dependency-free
    while still binding the lease semantics to the real consumed policy file.
    """
    state: dict[str, Any] = {"schema_version": None, "section": "", "subsection": ""}
    lease: dict[str, Any] = {}
    for raw_line in policy_text.splitlines():
        _consume_policy_line(raw_line, state, lease)
    if state["schema_version"] is None:
        raise ProvenanceError("resource policy schema version is unavailable")
    if not lease:
        raise ProvenanceError("HEAVY_CPU lease declaration is absent from resource policy v5")
    return {"schema_version": state["schema_version"], "HEAVY_CPU": lease}


def resolve_gate2_provenance(git_root_text: str) -> dict[str, Any]:
    """Resolve accepted generations, consumed fingerprints and policy semantics.

    Deliberately uncached: a long-lived process must never verify against stale
    provenance after the repository moves.
    """
    root = Path(git_root_text)
    heads = resolve_accepted_heads(root)
    consumed = resolve_contract_fingerprints(root)
    policy_blob = consumed["resource_policy_v5"]
    policy_text = _blob_text(root, policy_blob)
    lease = _resource_policy_lease(policy_text)
    expected_lease = _F01_RESOURCE_POLICY["resource_leases"]["HEAVY_CPU"]
    if lease["schema_version"] != _F01_RESOURCE_POLICY["schema_version"] or lease["HEAVY_CPU"] != expected_lease:
        raise ProvenanceError("resource policy v5 lease semantics do not match the frozen projection")
    return {"heads": heads, "consumed": consumed, "resource_policy": _F01_RESOURCE_POLICY}


def _normalize_attempt_token(value: str) -> str:
    """Strip every separator so Attempt-4 cannot hide behind punctuation."""
    return re.sub(r"[^a-z0-9]", "", value.lower())


def canonical_digest(value: Any) -> str:
    """SHA-256 of canonical UTF-8 JSON (sorted keys, compact separators)."""
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                         allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _is_hex_digest(value: object, length: int = 64) -> bool:
    return isinstance(value, str) and re.fullmatch(rf"[0-9a-f]{{{length}}}", value) is not None


def _is_strict_int(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, int)


def _is_finite_number(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def _is_valid_bound(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float))


@dataclass
class _VerificationContext:
    expected_contract: Mapping[str, Any]
    root: Path | None
    accepted_heads: Mapping[str, dict[str, str]]
    consumed_contracts: Mapping[str, str] | None
    resource_policy: Mapping[str, Any]
    metrics: Any = None
    declarations: Mapping[str, Any] | None = None
    envelope_version: Any = None
    errors: list[str] = field(default_factory=list)
    counts: Counter[str] = field(default_factory=Counter)
    measured_counts: Counter[str] = field(default_factory=Counter)
    repetitions_seen: dict[str, set[int]] = field(default_factory=dict)


def _check_single_metric_definition(name: Any, definition: Any, errors: list[str]) -> None:
    if not isinstance(definition, Mapping):
        errors.append(f"invalid definition for {name}")
        return
    unit = definition.get("unit")
    if not isinstance(unit, str) or not unit:
        errors.append(f"invalid unit for {name}")
    reps = definition.get("repetitions")
    if not _is_strict_int(reps) or reps < 1:
        errors.append(f"invalid repetitions for {name}")
    limits = [definition.get(k) for k in ("min", "max") if k in definition]
    if not limits or not all(_is_valid_bound(limit) for limit in limits):
        errors.append(f"invalid numeric bounds for {name}")


def _check_metric_definitions(metrics: Mapping[str, Any], errors: list[str]) -> None:
    for name, definition in metrics.items():
        _check_single_metric_definition(name, definition, errors)


_EVIDENCE_IDENTITY_KEYS = (
    "metric_id", "repetition", "status", "value", "unit", "dependency_id",
    "evidence_class", "carrier_path", "carrier_sha256",
    "dependency_heads", "candidate",
    "preregistration_digest", "freeze_digest", "workload_digest",
    "config_digest", "fault_schedule_digest",
)


def _check_reason_state_alignment(status: Any, state: Any, errors: list[str]) -> None:
    if status == "NOT_OBSERVED" and state not in _NOT_OBSERVED_PROVENANCE_STATES:
        errors.append(
            "NOT_OBSERVED reason provenance must be UNAVAILABLE or CONTEXT_INFERENCE-derived"
        )
    if status == "MEASURED" and state != "MEASURED":
        errors.append("MEASURED evidence requires MEASURED reason provenance")


def _check_reason_provenance(item: Mapping[str, Any], errors: list[str]) -> None:
    reason_provenance = item.get("reason_provenance")
    if not isinstance(reason_provenance, Mapping):
        errors.append("v2 reason provenance is required")
        return
    if set(reason_provenance) != _REASON_PROVENANCE_FIELDS:
        errors.append("reason provenance has missing or unknown fields")
        return
    if reason_provenance.get("schema_version") != "gate2.reason-provenance.v1":
        errors.append("unsupported reason provenance schema version")
    state = reason_provenance.get("state")
    expected_code = _REASON_CODES.get(state) if isinstance(state, str) else None
    if expected_code is None or reason_provenance.get("reason_code") != expected_code:
        errors.append("reason provenance state and reason code conflict")
    expected_identity = {key: item.get(key) for key in _EVIDENCE_IDENTITY_KEYS}
    if reason_provenance.get("evidence_identity") != expected_identity:
        errors.append("reason provenance evidence identity is stale or conflicting")
    _check_reason_state_alignment(item.get("status"), state, errors)


def _check_declared_measured_class(
    metric: str,
    reported_class: Any,
    declarations: Mapping[str, Any] | None,
    errors: list[str],
) -> None:
    if reported_class != "MEASURED":
        errors.append(f"non-measured evidence class for measured carrier {metric}")
    if not isinstance(declarations, Mapping):
        return
    declared_class = declarations.get(metric)
    if declared_class is None:
        errors.append(f"measured carrier has no preregistered evidence declaration for {metric}")
    elif declared_class != reported_class:
        errors.append(
            f"measured evidence class does not match the preregistered declaration for {metric}"
        )


def _check_observation_class(
    item: Mapping[str, Any],
    metric: str,
    declarations: Mapping[str, Any] | None,
    errors: list[str],
) -> None:
    reported_class = item.get("evidence_class")
    if reported_class is not None and (not isinstance(reported_class, str) or reported_class not in _EVIDENCE_CLASSES):
        errors.append(f"invalid evidence class for {metric}")
    status = item.get("status")
    if status == "NOT_OBSERVED" and reported_class is not None:
        errors.append(f"NOT_OBSERVED must not claim an evidence class for {metric}")
    if status == "MEASURED":
        _check_declared_measured_class(metric, reported_class, declarations, errors)


def _check_dependency_source_binding(
    item: Mapping[str, Any],
    metric: str,
    expected_contract: Mapping[str, Any],
    errors: list[str],
) -> None:
    dependency_id = item.get("dependency_id")
    dependency_heads = expected_contract.get("dependency_heads")
    if dependency_id not in {"F01", "F02", "F01+F02"}:
        errors.append(f"unknown dependency source for {metric}")
    elif not isinstance(dependency_heads, Mapping) or any(
        gen not in dependency_heads for gen in dependency_id.split("+")
    ):
        errors.append(f"dependency source is not pinned for {metric}")
    carrier_path = item.get("carrier_path")
    if isinstance(dependency_id, str) and _ATTEMPT_4.search(_normalize_attempt_token(dependency_id)):
        errors.append(f"historical Attempt-4 cannot provide a current carrier for {metric}")
    if isinstance(carrier_path, str) and _ATTEMPT_4.search(_normalize_attempt_token(carrier_path)):
        errors.append(f"historical Attempt-4 path cannot provide a current carrier for {metric}")


def _check_observation_binding(
    item: Mapping[str, Any],
    metric: str,
    expected_contract: Mapping[str, Any],
    errors: list[str],
) -> None:
    for key in ("preregistration_digest", "freeze_digest", "workload_digest", "config_digest", "fault_schedule_digest"):
        if item.get(key) != expected_contract.get(key):
            errors.append(f"carrier {key} mismatch for {metric}")
    if item.get("dependency_heads") != expected_contract.get("dependency_heads"):
        errors.append(f"carrier dependency heads mismatch for {metric}")
    if item.get("candidate") != expected_contract.get("candidate"):
        errors.append(f"candidate identity mismatch for {metric}")
    _check_dependency_source_binding(item, metric, expected_contract, errors)


def _check_carrier_repetition(records, item, metric, errors) -> None:
    rep = item.get("repetition")
    matches = [row for row in records if isinstance(row, Mapping) and row.get("repetition") == rep]
    if len(matches) != 1:
        errors.append(f"carrier repetition missing or ambiguous for {metric}")
        return
    row = matches[0]
    if row.get("metric_id") != metric:
        errors.append(
            f"carrier observation metric identity mismatch for {metric}"
        )
    if row.get("unit") != item.get("unit") or row.get("value") != item.get("value"):
        errors.append(f"carrier observation mismatch for {metric}")


def _check_carrier_records(carrier, item, metric, errors) -> None:
    records = carrier if isinstance(carrier, list) else carrier.get("observations") if isinstance(carrier, Mapping) else None
    if not isinstance(records, list):
        errors.append(f"carrier has no observation records for {metric}")
    else:
        _check_carrier_repetition(records, item, metric, errors)
    if isinstance(carrier, Mapping) and carrier.get("metric_id", metric) != metric:
        errors.append(f"carrier metric identity mismatch for {metric}")


def _check_measured_carrier(item, metric, root, errors) -> None:
    carrier_hash = item.get("carrier_sha256")
    if not isinstance(item.get("carrier_path"), str) or not _is_hex_digest(carrier_hash, 64):
        errors.append(f"measured carrier provenance missing for {metric}")
        return
    if root is None:
        errors.append(f"carrier root required for measured carrier {metric}")
        return
    rel = Path(item["carrier_path"])
    candidate_path = (root / rel).resolve()
    if rel.is_absolute() or not candidate_path.is_relative_to(root):
        errors.append(f"carrier path escapes evidence root for {metric}")
        return
    try:
        raw = candidate_path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != carrier_hash:
            errors.append(f"carrier content hash mismatch for {metric}")
            return
        _check_carrier_records(json.loads(raw), item, metric, errors)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        errors.append(f"carrier unavailable or invalid JSON for {metric}")


def _resolve_provenance(
    carrier_root: str | Path | None,
    git_root: str | Path | None,
    errors: list[str],
) -> tuple[dict[str, dict[str, str]], dict[str, str] | None, dict[str, Any]]:
    provenance_source = git_root if git_root is not None else carrier_root
    if provenance_source is None:
        errors.append("git-object provenance unavailable: a repository root is required")
        return _ACCEPTED_DEPENDENCY_HEADS, None, _F01_RESOURCE_POLICY
    discovered = discover_git_root(provenance_source)
    if discovered is None:
        errors.append("git-object provenance unavailable: evidence root is not inside a Git repository")
        return _ACCEPTED_DEPENDENCY_HEADS, None, _F01_RESOURCE_POLICY
    try:
        provenance = resolve_gate2_provenance(str(discovered))
    except ProvenanceError as exc:
        errors.append(f"git-object provenance unavailable: {exc}")
        return _ACCEPTED_DEPENDENCY_HEADS, None, _F01_RESOURCE_POLICY
    return provenance["heads"], provenance["consumed"], provenance["resource_policy"]


def _valid_dep_heads_shape(deps: object) -> bool:
    if not isinstance(deps, Mapping) or set(deps) != {"F01", "F02"}:
        return False
    return all(
        isinstance(v, Mapping)
        and isinstance(v.get("sha"), str) and len(v["sha"]) == 40
        and isinstance(v.get("tree"), str) and len(v["tree"]) == 40
        for v in deps.values()
    )


def _valid_candidate_shape(candidate: object) -> bool:
    return (
        isinstance(candidate, Mapping)
        and _is_hex_digest(candidate.get("sha"), 40)
        and _is_hex_digest(candidate.get("tree"), 40)
    )


def _check_contract_heads_and_candidate(ctx: _VerificationContext) -> None:
    contract = ctx.expected_contract
    errors = ctx.errors
    deps = contract.get("dependency_heads")
    if not _valid_dep_heads_shape(deps):
        errors.append("invalid dependency heads")
    elif deps != ctx.accepted_heads:
        errors.append("dependency heads do not match the accepted F01/F02 candidates")
    candidate = contract.get("candidate")
    if not _valid_candidate_shape(candidate):
        errors.append("invalid candidate identity")
    elif isinstance(deps, Mapping) and candidate != deps.get("F02"):
        errors.append("candidate must match the pinned F02 head")


def _check_expected_contract(ctx: _VerificationContext) -> None:
    contract = ctx.expected_contract
    errors = ctx.errors
    if set(contract) != _CONTRACT_FIELDS:
        errors.append("expected contract is incomplete or has unknown fields")
    for key in ("preregistration_digest", "freeze_digest", "workload_digest", "config_digest", "fault_schedule_digest"):
        if not _is_hex_digest(contract.get(key), 64):
            errors.append(f"invalid {key}")
    _check_contract_heads_and_candidate(ctx)
    if not _is_hex_digest(contract.get("decision_digest"), 64):
        errors.append("invalid expected decision digest")
    metrics = contract.get("metric_definitions")
    if not isinstance(metrics, Mapping) or not metrics:
        errors.append("invalid metric definitions")
    else:
        _check_metric_definitions(metrics, errors)
    ctx.metrics = metrics


def _check_frozen_preregistration(
    ctx: _VerificationContext,
    payload: Mapping[str, Any],
    prereg_bytes: bytes,
    freeze_digest: Any,
) -> None:
    if ctx.consumed_contracts is None:
        ctx.errors.append("preregistration admission requires resolved git provenance")
        return
    frozen = Preregistration.from_payload(
        payload,
        consumed_contracts=ctx.consumed_contracts,
        resource_policy=ctx.resource_policy,
    ).seal()
    if not isinstance(freeze_digest, str) or freeze_digest != frozen.freeze_digest:
        ctx.errors.append("preregistration freeze digest does not match canonical F01 payload")
    if frozen.canonical_bytes() != prereg_bytes:
        ctx.errors.append("preregistration bytes are not canonical F01 schema-v1 bytes")
    if ctx.expected_contract.get("freeze_digest") != frozen.freeze_digest:
        ctx.errors.append("expected freeze digest does not match F01 preregistration")


def _derive_preregistered_metrics(
    payload: Mapping[str, Any],
    metrics: Any,
    errors: list[str],
) -> None:
    derived: dict[str, dict[str, Any]] = {}
    bounds = payload["numeric_bounds"]
    repetitions = payload["fault_schedule"]["repetitions"]
    for item in payload["metrics"]:
        metric_id = item["name"]
        if metric_id not in bounds:
            errors.append(f"preregistration has no numeric bound for {metric_id}")
            continue
        if metric_id in derived:
            errors.append(f"duplicate preregistration metric {metric_id}")
        derived[metric_id] = {
            "unit": item["unit"],
            "min": 0,
            "max": bounds[metric_id],
            "repetitions": repetitions,
        }
    if derived != metrics:
        errors.append("metric definitions are not preregistration-derived")


def _check_preregistration_payload(
    ctx: _VerificationContext,
    payload: Mapping[str, Any],
    prereg_bytes: bytes,
    freeze_digest: Any,
) -> None:
    _check_frozen_preregistration(ctx, payload, prereg_bytes, freeze_digest)
    contract = ctx.expected_contract
    errors = ctx.errors
    if contract.get("workload_digest") != payload["workload_identity"]["digest"]:
        errors.append("expected workload digest does not match F01 preregistration")
    if contract.get("config_digest") != payload["configuration_identity"]["digest"]:
        errors.append("expected configuration digest does not match F01 preregistration")
    if contract.get("fault_schedule_digest") != canonical_digest(payload["fault_schedule"]):
        errors.append("expected fault schedule digest does not match F01 preregistration")
    expected_generations = {
        "F01": ctx.accepted_heads["F01"]["sha"],
        "F02": ctx.accepted_heads["F02"]["sha"],
    }
    if payload.get("dependency_generations") != expected_generations:
        errors.append("preregistration generations do not bind accepted F01/F02 heads")
    _derive_preregistered_metrics(payload, ctx.metrics, errors)


def _resolve_preregistration_path(ctx: _VerificationContext) -> Path | None:
    prereg_path_value = ctx.expected_contract.get("preregistration_path")
    if not isinstance(prereg_path_value, str) or not prereg_path_value:
        ctx.errors.append("invalid preregistration path")
        return None
    if ctx.root is None:
        ctx.errors.append("carrier root required to verify preregistration")
        return None
    relative_prereg = Path(prereg_path_value)
    resolved_prereg = (ctx.root / relative_prereg).resolve()
    if relative_prereg.is_absolute() or not resolved_prereg.is_relative_to(ctx.root):
        ctx.errors.append("preregistration path escapes evidence root")
        return None
    return resolved_prereg


def _verify_preregistration(ctx: _VerificationContext) -> Mapping[str, Any] | None:
    resolved_prereg = _resolve_preregistration_path(ctx)
    if resolved_prereg is None:
        return None
    payload: Mapping[str, Any] | None = None
    try:
        prereg_bytes = resolved_prereg.read_bytes()
        if hashlib.sha256(prereg_bytes).hexdigest() != ctx.expected_contract.get("preregistration_digest"):
            ctx.errors.append("preregistration digest does not match carrier")
        preregistration = json.loads(prereg_bytes)
        if not isinstance(preregistration, Mapping):
            ctx.errors.append("preregistration must be an object")
            return None
        freeze_digest = preregistration.get("freeze_digest")
        payload = {key: value for key, value in preregistration.items() if key != "freeze_digest"}
        _check_preregistration_payload(ctx, payload, prereg_bytes, freeze_digest)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, AttributeError, KeyError, TypeError, ValueError):
        ctx.errors.append("preregistration unavailable or invalid JSON")
    return payload


def _check_evidence_declarations(
    payload: Mapping[str, Any] | None,
    errors: list[str],
) -> Mapping[str, Any] | None:
    if not isinstance(payload, Mapping):
        if not errors:
            errors.append("preregistration payload is required for evidence declarations")
        return None
    declared = payload.get("evidence_declarations")
    if not isinstance(declared, Mapping) or not declared:
        errors.append("preregistration evidence declarations are required")
        return None
    preregistered_metrics = {
        item["name"] for item in payload.get("metrics", ()) if isinstance(item, Mapping) and "name" in item
    }
    if set(declared) != preregistered_metrics:
        missing = sorted(preregistered_metrics - set(declared))
        extra = sorted(set(declared) - preregistered_metrics)
        errors.append(
            "evidence declarations must cover exactly the preregistered metrics"
            + (f"; missing {missing}" if missing else "")
            + (f"; undeclared metrics {extra}" if extra else "")
        )
    return declared


def _check_envelope_identity(
    ctx: _VerificationContext,
    evidence: Mapping[str, Any],
    payload: Mapping[str, Any] | None,
) -> None:
    if set(evidence) != _EVIDENCE_FIELDS:
        ctx.errors.append("evidence envelope is incomplete or has unknown fields")
    ctx.envelope_version = evidence.get("version")
    if ctx.envelope_version not in _EVIDENCE_VERSIONS:
        ctx.errors.append(
            "unsupported evidence envelope version; only f03-evidence.v2 with reason provenance is admitted"
        )
    ctx.declarations = _check_evidence_declarations(payload, ctx.errors)
    for key in (
        "dependency_heads", "preregistration_path", "preregistration_digest",
        "freeze_digest", "workload_digest", "config_digest",
        "fault_schedule_digest", "metric_definitions",
    ):
        if evidence.get(key) != ctx.expected_contract.get(key):
            ctx.errors.append(f"{key} identity mismatch")
    if evidence.get("candidate") != ctx.expected_contract.get("candidate"):
        ctx.errors.append("candidate identity mismatch")


def _check_observation_repetition(
    ctx: _VerificationContext,
    item: Mapping[str, Any],
    metric: str,
    definition: Mapping[str, Any],
) -> None:
    repetition = item.get("repetition")
    expected_reps = definition.get("repetitions")
    if not _is_strict_int(repetition):
        ctx.errors.append(f"invalid repetition index for {metric}")
        return
    if not _is_strict_int(expected_reps) or not (1 <= repetition <= expected_reps):
        ctx.errors.append(f"repetition index outside contract for {metric}")
        return
    seen = ctx.repetitions_seen.setdefault(metric, set())
    if repetition in seen:
        ctx.errors.append(f"duplicate repetition index for {metric}")
    seen.add(repetition)


def _check_observation_payload(
    ctx: _VerificationContext,
    item: Mapping[str, Any],
    metric: str,
    status: Any,
) -> None:
    if status == "MEASURED":
        _check_measured_carrier(item, metric, ctx.root, ctx.errors)
        if not _is_finite_number(item.get("value")):
            ctx.errors.append(f"missing numeric carrier for {metric}")
        return
    if any(item.get(key) is not None for key in ("value", "carrier_path", "carrier_sha256")):
        ctx.errors.append(f"NOT_OBSERVED carrier contains measured value/provenance for {metric}")


def _check_observation_item(ctx: _VerificationContext, item: Any) -> None:
    if not isinstance(item, Mapping):
        ctx.errors.append("observation must be an object")
        return
    unknown_fields = set(item) - _OBSERVATION_FIELDS
    if unknown_fields:
        ctx.errors.append(f"unknown observation fields: {sorted(unknown_fields)}")
        return
    if ctx.envelope_version in _EVIDENCE_VERSIONS:
        _check_reason_provenance(item, ctx.errors)
    metric = item.get("metric_id")
    if not isinstance(metric, str):
        ctx.errors.append("invalid observation metric identity")
        return
    definition = ctx.metrics.get(metric) if isinstance(ctx.metrics, Mapping) else None
    if not isinstance(definition, Mapping):
        ctx.errors.append("unknown metric carrier")
        return
    ctx.counts[metric] += 1
    status = item.get("status")
    if status == "MEASURED":
        ctx.measured_counts[metric] += 1
    if item.get("unit") != definition.get("unit"):
        ctx.errors.append(f"carrier unit mismatch for {metric}")
    if status not in {"MEASURED", "NOT_OBSERVED"}:
        ctx.errors.append(f"invalid evidence status for {metric}")
    _check_observation_class(item, metric, ctx.declarations, ctx.errors)
    _check_observation_binding(item, metric, ctx.expected_contract, ctx.errors)
    _check_observation_payload(ctx, item, metric, status)
    _check_observation_repetition(ctx, item, metric, definition)


def _check_observations_and_repetitions(
    ctx: _VerificationContext,
    evidence: Mapping[str, Any],
) -> None:
    observations = evidence.get("observations")
    if not isinstance(observations, list):
        ctx.errors.append("observations must be an array")
        observations = []
    for item in observations:
        _check_observation_item(ctx, item)
    if not isinstance(ctx.metrics, Mapping):
        return
    for metric, definition in ctx.metrics.items():
        reps = definition.get("repetitions", 0) if isinstance(definition, Mapping) else 0
        if ctx.counts[metric] != reps:
            ctx.errors.append(f"carrier repetition count mismatch for {metric}")


def verify_evidence(evidence: Mapping[str, Any], expected_contract: Mapping[str, Any], *, carrier_root: str | Path | None = None,
                    git_root: str | Path | None = None) -> dict[str, Any]:
    """Validate identity, carriers and decision binding; any defect rejects the envelope."""
    if not isinstance(evidence, Mapping) or not isinstance(expected_contract, Mapping):
        return _result(["evidence and expected_contract must be objects"])
    errors: list[str] = []
    accepted_heads, consumed_contracts, resource_policy = _resolve_provenance(carrier_root, git_root, errors)
    ctx = _VerificationContext(
        expected_contract=expected_contract,
        root=Path(carrier_root).resolve() if carrier_root is not None else None,
        accepted_heads=accepted_heads,
        consumed_contracts=consumed_contracts,
        resource_policy=resource_policy,
        errors=errors,
    )
    _check_expected_contract(ctx)
    payload = _verify_preregistration(ctx)
    _check_envelope_identity(ctx, evidence, payload)
    _check_observations_and_repetitions(ctx, evidence)
    if evidence.get("decision_digest") != expected_contract.get("decision_digest"):
        ctx.errors.append("decision digest mismatch")
    declared_without_observation = sorted(
        metric for metric, declared_class in (ctx.declarations or {}).items()
        if declared_class == "MEASURED" and not ctx.measured_counts.get(metric, 0)
    )
    return _result(ctx.errors, declared_without_observation=declared_without_observation)


def _result(errors: list[str], *, declared_without_observation: list[str] | None = None) -> dict[str, Any]:
    return {
        "verified": not errors,
        "errors": errors,
        "production_eligible": False,
        "gate_promotion": False,
        "mechanism_adopted": False,
        # A declared-MEASURED metric with no measured row is disclosed rather
        # than silently counted as covered evidence.
        "declared_measured_without_observation": list(declared_without_observation or ()),
    }
