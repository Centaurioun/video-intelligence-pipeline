"""Candidate ingress and source-native Gate-3 refinement for the FVS.

This module is deliberately a boundary adapter: retrieval locators are useful for
finding a source, but are never treated as edit authority.  Authority is obtained
only by re-hashing the named path and by asking Gate-3 to re-measure that source's
integer PTS table.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
from typing import Any, Mapping


@dataclass(frozen=True)
class RefinementResult:
    candidate: Mapping[str, Any]
    measured_refinement: Mapping[str, Any]
    binding_eligible: bool
    source_digest_before: str
    source_digest_after: str


class RefinementRefusal(ValueError):
    """Fail-closed refusal before a source can reach Gate-3 refinement."""


def _get(value: Any, name: str, default: Any = None) -> Any:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _candidate_record(hit: Any, *, source_revision_id: str, source_digest: str,
                      stream_index: int, attempt_id: str,
                      stage_idempotency_key: str | None) -> Mapping[str, Any]:
    """Project a SearchHit into the closed A.1 ingress shape.

    ``pts`` is retained as provenance, not as a claim that a semantic hit is an
    exact cut.  Rank and score stay under invocation provenance as required by
    the Gate-3 ingress contract.
    """
    pts = _get(hit, "pts")
    if not isinstance(pts, int) or isinstance(pts, bool):
        raise RefinementRefusal("retrieval hit does not carry integer source PTS")
    timebase_num = _get(hit, "timebase_num", _get(hit, "time_base_num", 1))
    timebase_den = _get(hit, "timebase_den", _get(hit, "time_base_den", 1))
    return {
        "assertion_id": f"candidate:{attempt_id}",
        "source_revision_id": source_revision_id,
        "interval_id": f"interval:{attempt_id}",
        "stream_index": stream_index,
        "time_domain": "semantic_seconds",
        "origin_description": "persistent semantic retrieval locator",
        "start": 0,
        "end": 1,
        "endpoint_semantics": "half_open",
        "evidence_assertion_refs": [],
        "producer_attempt_id": attempt_id,
        "evidence_class": "MATCHED",
        "producer_kind": "model",
        "invocation_ref": str(_get(hit, "invocation_ref", attempt_id)),
        "precision": "semantic-window",
        "uncertainty": "unknown",
        "assertion_status": "ACTIVE",
        "refinement_eligibility": "NOT_ELIGIBLE",
        "binding_eligible": False,
        "time_base_or_rate": {"num": timebase_num, "den": timebase_den},
        "config_digest": str(_get(hit, "config_digest", "fvs-retrieval")),
        "source_content_digest": source_digest,
        "source_path": str(_get(hit, "source_path", "")),
        "input_coverage": [],
        "method": {
            "method_kind": "model_scored",
            "tool": "persistent_local_index",
            "derivation": "semantic retrieval locator",
            "config_digest": str(_get(hit, "config_digest", "fvs-retrieval")),
        },
        "rank": _get(hit, "rank"),
        "score": _get(hit, "score"),
        "invocation_provenance": {
            "method_kind": "model_scored",
            "tool": "persistent_local_index",
            "derivation": "semantic retrieval locator",
            "config_digest": str(_get(hit, "config_digest", "fvs-retrieval")),
            **({"rank": _get(hit, "rank")} if _get(hit, "rank") is not None else {}),
            **({"score": _get(hit, "score")} if _get(hit, "score") is not None else {}),
        },
    }


def refine_retrieval_candidate(
    hit: Any,
    *,
    source_path: str | Path | None = None,
    source_revision_id: str,
    requested_pts: tuple[int, int],
    stream_index: int = 0,
    attempt_id: str = "fvs-refinement-attempt",
    stage_idempotency_key: str | None = None,
    tool_identity: Mapping[str, Any] | None = None,
    selected_stream_index: int | None = None,
    declared_rate: Any = None,
) -> RefinementResult:
    """Admit a retrieval hit and derive a measured, source-native refinement.

    The path is rehashed immediately before refinement.  A changed/replaced path
    is refused even when its new bytes happen to have valid timing metadata.
    ``requested_pts`` must already be integer source ticks; this function never
    converts seconds or nominal FPS to PTS.
    """
    from gate3.container import parse_iso_bmff_timing
    from gate3.ingress import validate_candidate
    from gate3.pts import PtsTable
    from gate3.rational import TimeBase
    from gate3.refinement import refine, is_binding_eligible

    path_value = source_path if source_path is not None else _get(hit, "source_path")
    if not path_value:
        raise RefinementRefusal("retrieval hit has no named source path")
    path = Path(path_value)
    if not path.is_file():
        raise RefinementRefusal(f"named source path is unavailable: {path}")
    source_digest_before = _sha256(path)
    expected = _get(hit, "source_sha256", _get(hit, "source_content_digest"))
    if expected and expected != source_digest_before:
        raise RefinementRefusal("source digest does not match indexed retrieval hit")

    candidate = _candidate_record(
        hit, source_revision_id=source_revision_id, source_digest=source_digest_before,
        stream_index=stream_index, attempt_id=attempt_id,
        stage_idempotency_key=stage_idempotency_key,
    )
    validation = validate_candidate(candidate, stage_idempotency_key=stage_idempotency_key)
    if validation.get("disposition") == "REJECTED":
        raise RefinementRefusal("Gate-3 ingress rejected candidate: " + ",".join(validation.get("reason_codes", ())))
    admitted = validation.get("record")
    if not isinstance(admitted, Mapping) or admitted.get("binding_eligible") is not False:
        raise RefinementRefusal("semantic candidate must remain non-binding")

    measured = parse_iso_bmff_timing(path, selected_stream_index=selected_stream_index)
    table = PtsTable(
        TimeBase(1, int(measured["media_timescale"])),
        tuple(int(tick) for tick in measured["pts_ticks"]),
    )
    if not all(isinstance(tick, int) and not isinstance(tick, bool) for tick in requested_pts):
        raise RefinementRefusal("requested source PTS endpoints must be integers")
    refinement = refine(
        table, requested_pts, attempt_id=attempt_id,
        tool_identity=dict(tool_identity or {"name": "gate3.refinement", "version": "pinned"}),
        time_domain="source_pts", precision="source-pts", retain_enumeration=True,
        source_revision_id=source_revision_id, source_content_digest=source_digest_before,
        stream_index=stream_index, declared_rate=declared_rate,
        container_path=str(path), selected_stream_index=selected_stream_index,
    )
    source_digest_after = _sha256(path)
    if source_digest_after != source_digest_before:
        raise RefinementRefusal("source changed during refinement")
    binding = bool(is_binding_eligible(refinement))
    return RefinementResult(admitted, refinement, binding, source_digest_before, source_digest_after)


# Short boundary name used by the coordinator and kept as a deliberately thin
# alias so callers do not grow a second refinement implementation.
refine_candidate = refine_retrieval_candidate
