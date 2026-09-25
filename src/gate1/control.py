"""Mode-first synthetic-only control entry point.

The guard accepts exactly ``SYNTHETIC`` and rejects every other value before any path
resolution, directory creation, input read, provider/model resolution, or network
activity. It takes no SHA, Git object, or eligibility input, and no dormant real-mode
route is implemented anywhere in Gate 1.

``run_synthetic`` composes the mode guard, the local synthetic producer, the downstream
evaluator, the artifact writer, and the independent verifier. The mode check happens
before the destination path is resolved in any way.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import Any, Literal

from .accounting import (
    AttemptRecord,
    UnitDisposition,
    account_units,
    freeze_population,
    frozen_population_document,
)
from .artifacts import write_run
from .comparison import ComparisonSpec, PinnedControls, TreatmentAxis, material_projection
from .canonical import sha256_hex
from .errors import ErrorCode, Gate1Error
from .descriptors import MATERIAL_DESCRIPTOR_FIELDS, validate_descriptor, validate_envelope
from .evaluation import FrozenLabels, MetricRules, evaluate
from .ranking import rank
from .synthetic import SyntheticSpec, produce_synthetic_arms
from .splits import SourceRelation
from .types import AttemptId, Disposition, ExecutionStatus, UnitId
from .verify import VerifiedRun, verify_run

Mode = Literal["SYNTHETIC"]

_SYNTHETIC_MODE = "SYNTHETIC"

# A real prerequisite is parked, never inferred from a SHA-shaped or shape-valid value.
REAL_PREREQUISITE_STATUS = "NOT_OBSERVED"

_ALLOWED_SPEC_KEYS = frozenset({
    "mode", "comparison_id", "protocol_id", "arm_ids", "query_ids", "candidate_ids", "scores",
    "labels", "label_version", "metric_name", "threshold", "comparison", "execution_status",
})

_SYNTHETIC_NONCLAIM = (
    "synthetic fixture only; no real capability, provider, runtime, corpus, or benchmark claim"
)


def require_synthetic_mode(raw_mode: object) -> None:
    """Accept exactly ``SYNTHETIC``; reject REAL, malformed, and future values first.

    This is a pure string check: it performs no I/O and consults no repository state,
    so an out-of-scope request cannot create, read, or resolve anything.
    """
    if not isinstance(raw_mode, str) or raw_mode != _SYNTHETIC_MODE:
        raise Gate1Error(
            ErrorCode.MODE_OUT_OF_SCOPE,
            f"only {_SYNTHETIC_MODE} is accepted in the current Root-E scope",
        )


def _invalid(detail: str) -> None:
    raise Gate1Error(ErrorCode.INVALID_SYNTHETIC_REQUEST, detail)


def _arm_inputs(spec: Mapping[str, Any]):
    """Compose the accepted synthetic producer instead of hand-rolling its projection.

    This routes the request through the producer's closed-spec validation, so duplicate
    arm identifiers or scores that do not cover exactly the declared arms are rejected
    rather than silently accepted (Task-12 review finding T12-1).
    """
    try:
        synthetic_spec = SyntheticSpec(
            comparison_id=str(spec["comparison_id"]),
            protocol_id=str(spec["protocol_id"]),
            arm_ids=tuple(str(arm) for arm in spec["arm_ids"]),
            query_ids=tuple(str(query) for query in spec["query_ids"]),
            candidate_ids=tuple(str(candidate) for candidate in spec["candidate_ids"]),
            scores={
                str(arm): {str(query): {str(cand): float(score) for cand, score in row.items()}
                           for query, row in rows.items()}
                for arm, rows in spec["scores"].items()
            },
        )
    except (KeyError, TypeError, AttributeError):
        _invalid("scores and universes must be closed mappings")
    return produce_synthetic_arms(synthetic_spec)


def _comparison_document(spec, arms, descriptor_rows) -> dict[str, Any]:
    """Derive the closed comparison document from the arms' own material projections.

    The synthetic arms differ only in config_digest, so that is the single treatment
    axis and every other material field is pinned. This composes the real comparison
    contract rather than inventing one; it deliberately does not use `operation`, whose
    treatment-eligibility is returned as NEEDS_ARCHITECTURE_REVIEW.
    """
    validated = [validate_descriptor(dict(row)) for row in descriptor_rows]
    axis = "config_digest"
    pins = {field: material_projection(validated[0])[field]
            for field in MATERIAL_DESCRIPTOR_FIELDS if field != axis}
    comparison = ComparisonSpec(
        str(spec["comparison_id"]),
        tuple(arm.arm_id for arm in arms),
        TreatmentAxis(axis, tuple(str(row["config_digest"]) for row in descriptor_rows)),
        PinnedControls(pins),
    )
    return comparison.to_canonical_projection()


def _evaluation_envelope(spec, arm_id: str, ranked_rows) -> dict[str, Any]:
    """Compose the accepted downstream evaluation envelope (never a placeholder)."""
    digest = sha256_hex(ranked_rows)
    envelope = {
        "comparison_id": str(spec["comparison_id"]),
        "protocol_id": str(spec["protocol_id"]),
        "arm_id": arm_id,
        "run_id": "synthetic-run-1",
        "attempt_id": "synthetic-attempt-1",
        "stage_status": "SUCCEEDED",
        "ranking_artifact_ref": {"artifact_id": "ranked_outputs"},
        "ranking_artifact_digest": digest,
        "evaluation_input_refs": [{"artifact_id": "frozen_evaluation_inputs"}],
    }
    validate_envelope(dict(envelope), "evaluation")
    return envelope


def _disposition_rows(unit_ids: tuple[str, ...]) -> tuple[UnitDisposition, ...]:
    rows = []
    for unit in unit_ids:
        attempt = AttemptRecord(AttemptId(f"attempt-{unit}"), ExecutionStatus.SUCCEEDED)
        rows.append(UnitDisposition(UnitId(unit), Disposition.SUCCEEDED, (attempt,), attempt.attempt_id))
    return tuple(rows)


def _build_payloads(spec: Mapping[str, Any]) -> dict[str, Any]:
    arms = _arm_inputs(spec)
    sealed = {arm.arm_id: rank(arm) for arm in arms}
    query_ids = tuple(str(query) for query in spec["query_ids"])
    candidate_ids = tuple(str(candidate) for candidate in spec["candidate_ids"])
    labels = spec["labels"]
    unit_ids = tuple(sorted(str(unit) for unit in labels))
    population = freeze_population([UnitId(unit) for unit in unit_ids], [])
    accounting = account_units(population, _disposition_rows(unit_ids))
    rules = MetricRules(
        str(spec["metric_name"]), float(spec["threshold"]), str(spec["comparison"]),
        "synthetic decision rule recorded by the fixture",
    )
    frozen_labels = FrozenLabels(
        unit_ids, {str(unit): float(value) for unit, value in labels.items()}, str(spec["label_version"]))
    report = evaluate(
        sealed[arms[0].arm_id], frozen_labels, rules, accounting, str(spec["execution_status"]))

    members = [
        {"occurrence_id": "source-a", "revision_id": "revision-a", "byte_identity": None,
         "leakage_groups": [], "split": "DEVELOPMENT", "custody": "UNKNOWN", "canonicality": "UNKNOWN"},
        {"occurrence_id": "source-b", "revision_id": "revision-b", "byte_identity": None,
         "leakage_groups": [], "split": "EVALUATION", "custody": "UNKNOWN", "canonicality": "UNKNOWN"},
    ]
    descriptors = [
        {
            "capability_id": f"cap-{arm.arm_id}",
            "capability_revision": "synthetic-rev-1",
            "operation": "synthetic_rank",
            "input_modalities": [{"modality": "text", "mode": "query"}],
            "output_modalities": [{"modality": "vector"}],
            "config_digest": sha256_hex({"arm_id": arm.arm_id, "fixture": "synthetic"}),
            "provenance_refs": [{"artifact_id": "synthetic-provenance"}],
            "fixture_kind": "SYNTHETIC",
        }
        for arm in arms
    ]
    ranked_rows = [
        {"arm_id": arm.arm_id, "query_id": query, "ranking": list(sealed[arm.arm_id].ranking[query])}
        for arm in arms for query in sorted(query_ids)
    ]
    return {
        "comparison.json": _comparison_document(spec, arms, descriptors),
        "capability_descriptors.jsonl": descriptors,
        "source_split.json": {
            "schema_version": "source_split.v1", "members": members, "relations": [],
            "relations_digest": SourceRelation.relations_digest(()),
        },
        "frozen_population.json": frozen_population_document(population),
        "ranking_inputs.jsonl": [
            {"arm_id": arm.arm_id, "query_id": query, "scores": dict(arm.scores[query])}
            for arm in arms for query in sorted(query_ids)
        ],
        "candidate_outputs.jsonl": [{"candidate_id": candidate} for candidate in candidate_ids],
        "arm_outputs.jsonl": [{"arm_id": arm.arm_id} for arm in arms],
        "ranked_outputs.jsonl": ranked_rows,
        "unit_dispositions.jsonl": [
            {"unit_id": unit, "disposition": "SUCCEEDED",
             "attempts": [{"attempt_id": f"attempt-{unit}", "execution_status": "SUCCEEDED"}],
             "terminal_attempt_id": f"attempt-{unit}"}
            for unit in unit_ids
        ],
        "frozen_evaluation_inputs.json": {
            "schema_version": "evaluation_inputs.v1", "label_version": str(spec["label_version"]),
            "labels": {str(unit): float(value) for unit, value in labels.items()},
            "metric_name": str(spec["metric_name"]), "threshold": float(spec["threshold"]),
            "comparison": str(spec["comparison"]),
        },
        "evaluation_envelope.json": _evaluation_envelope(spec, arms[0].arm_id, ranked_rows),
        "evaluation_report.json": report.to_canonical_projection(),
        "result.json": {
            "schema_version": "result.v1", "mode": _SYNTHETIC_MODE,
            "execution_status": report.execution_status, "validity": report.validity,
            "outcome": report.outcome, "synthetic_nonclaim": _SYNTHETIC_NONCLAIM,
        },
    }


def run_synthetic(spec: Mapping[str, Any], destination: Path) -> VerifiedRun:
    """Run the closed local/synthetic round trip and independently verify its root."""
    if not isinstance(spec, Mapping):
        _invalid("expected a mapping")
    # The mode guard runs before any path access or repository consultation.
    require_synthetic_mode(spec.get("mode"))
    unknown = set(spec) - _ALLOWED_SPEC_KEYS
    if unknown:
        _invalid(f"unknown fields {sorted(unknown)}; the synthetic request is closed")
    payloads = _build_payloads(spec)
    write_run(payloads, Path(destination))
    return verify_run(Path(destination))
