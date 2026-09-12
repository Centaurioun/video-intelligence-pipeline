"""Sole Gate-0 gate-decision publisher."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence
from gate0.identity import digest_bytes
from gate0.evaluation import EvaluationResult

@dataclass(frozen=True)
class ReportResult:
    gate_decision: str
    benchmark_status: str
    stop_reason: str
    run_id: str
    authority: str
    reviewers: tuple[str, ...]

def decide_gate(result: EvaluationResult, *, validity: str, policy_status: str, repeat_status: str, thresholds: Mapping[str, int] | None = None) -> str:
    if validity == "INVALID_PROTOCOL": return "INVALID_PROTOCOL"
    if validity == "NOT_RUN" or policy_status in {"BLOCKED", "BLOCKED_PREREQUISITE"}: return "NOT_RUN"
    if repeat_status not in {"EQUAL", "VALID", "NOT_RUN"}: return "INVALID_PROTOCOL"
    t = thresholds or {"semantic_num": 20, "paired_num": 5, "family_num": 3}
    semantic = result.metrics["hit_at_10.semantic"].numerator >= t["semantic_num"]
    paired = result.metrics["paired_lift.semantic_minus_metadata"].numerator >= t["paired_num"]
    families = all(metric.numerator >= t["family_num"] for key, metric in result.metrics.items() if key.startswith("family_hit_at_10.semantic."))
    return "PASS" if semantic and paired and families else "FAIL"

def report(result: EvaluationResult, *, run_id: str, authority: str, reviewers: Sequence[str], validity: str, policy_status: str, repeat_status: str, gate_owner_id: str | None = None) -> ReportResult:
    if gate_owner_id is not None and gate_owner_id != authority: raise ValueError("gate owner mismatch")
    decision = decide_gate(result, validity=validity, policy_status=policy_status, repeat_status=repeat_status)
    benchmark = "VALID" if decision in {"PASS", "FAIL"} else ("INVALID_PROTOCOL" if decision == "INVALID_PROTOCOL" else "NOT_RUN")
    return ReportResult(decision, benchmark, "NONE" if decision in {"PASS", "FAIL"} else decision, run_id, authority, tuple(reviewers))

def render_gate_decision(result: EvaluationResult, *, run_id: str, authority: str,
                         reviewers: Sequence[str], validity: str, policy_status: str,
                         repeat_status: str, threshold_digest: str,
                         gate_owner_id: str | None = None,
                         decided_at: str | None = None) -> tuple[ReportResult, bytes, str]:
    """Return the closed markdown payload, its digest, and report projection."""
    projection = report(result, run_id=run_id, authority=authority, reviewers=reviewers,
                        validity=validity, policy_status=policy_status,
                        repeat_status=repeat_status, gate_owner_id=gate_owner_id)
    when = decided_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    lines = [f"run_id: {run_id}", f"benchmark_status: {projection.benchmark_status}",
             f"gate_decision: {projection.gate_decision}", f"stop_reason: {projection.stop_reason}",
             f"metrics_digest: {result.judgments_digest}", f"threshold_digest: {threshold_digest}",
             f"authority: {authority}", f"reviewers: {','.join(reviewers)}", f"decided_at: {when}"]
    payload = ("\n".join(lines) + "\n").encode("utf-8")
    return projection, payload, digest_bytes(payload)
