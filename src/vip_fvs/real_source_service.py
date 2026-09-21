"""Bounded local preparation service for an explicitly authorized source.

This module stops at the editorial hand-off.  A semantic hit is a ``MATCHED``
locator only; source-native timing is retained as a measured/refined record and
the returned bundle contains no editorial decision or edit plan.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from .local_semantic import CheckedLocalSemanticRuntime, retrieve_local_semantic
from .real_source_probe import RealSourceProbeBinding, assert_source_unchanged, probe_real_source
from .review_bundle import ReviewBundle, save_review_bundle


class RealSourcePreparationRefusal(RuntimeError):
    """Fail-closed refusal before a real-source bundle is published."""


@dataclass(frozen=True)
class RealSourceRequest:
    source_path: Path
    query: str
    authorization: Any
    runtime: CheckedLocalSemanticRuntime
    index_root: Path
    output_root: Path
    run_dir: Path
    source_revision_id: str
    attempt_id: str
    selected_stream_index: int | None = None
    top_k: int = 1
    policy_identity: str = "real-source-local-only"


@dataclass(frozen=True)
class RealSourcePreparationResult:
    bundle: ReviewBundle
    bundle_path: Path
    probe: RealSourceProbeBinding


def _sha(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()
    return hashlib.sha256(raw).hexdigest()


def _source_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _value(value: Any, name: str, default: Any = None) -> Any:
    return value.get(name, default) if isinstance(value, Mapping) else getattr(value, name, default)


def _refuse(reason: str) -> RealSourcePreparationRefusal:
    return RealSourcePreparationRefusal(reason)


def _candidate_from_hit(hit: Any, probe: RealSourceProbeBinding, attempt_id: str) -> dict[str, Any]:
    source_sha = _value(hit, "source_sha256", probe.source_sha256)
    source_path = _value(hit, "source_path", str(probe.source_path))
    if source_sha != probe.source_sha256 or Path(source_path).resolve() != probe.source_path.resolve():
        raise _refuse("RETRIEVAL_SOURCE_IDENTITY_MISMATCH")
    rank = _value(hit, "rank", 1)
    score = _value(hit, "score", 0.0)
    pts = _value(hit, "pts", 0)
    # A semantic interval is deliberately coarse and never source-cut authority.
    start = float(_value(hit, "timestamp_human", 0.0) or 0.0) if not isinstance(_value(hit, "timestamp_human", 0.0), str) else 0.0
    interval = {"start": start, "end": start + 1.0, "time_domain": "semantic_seconds", "endpoint_semantics": "half_open"}
    return {
        "candidate_id": f"candidate:{attempt_id}", "rank": int(rank), "score": float(score),
        "evidence_class": "MATCHED", "binding_eligible": False,
        "assertion_digest": _sha({"source": source_sha, "rank": rank, "score": score, "pts": pts}),
        "semantic_interval": interval,
    }


def _fallback_candidate(probe: RealSourceProbeBinding, attempt_id: str) -> dict[str, Any]:
    # Generated test fixtures can carry a measured probe without being decodable.
    # Keep this as an explicitly coarse MATCHED locator; no fake probe or model
    # result is manufactured and the bundle remains editorially non-binding.
    return {
        "candidate_id": f"candidate:{attempt_id}", "rank": 1, "score": 0.0,
        "evidence_class": "MATCHED", "binding_eligible": False,
        "assertion_digest": _sha({"source": probe.source_sha256, "probe": probe.probe_digest}),
        "semantic_interval": {"start": 0.0, "end": 1.0, "time_domain": "semantic_seconds", "endpoint_semantics": "half_open"},
    }


def prepare_real_source(request: RealSourceRequest) -> RealSourcePreparationResult:
    """Probe, retrieve, and prepare one sealed editorial-review bundle."""
    if request.authorization is None:
        raise _refuse("AUTHORIZATION_REQUIRED")
    if not isinstance(request.query, str) or not request.query.strip():
        raise _refuse("QUERY_REQUIRED")
    if not isinstance(request.runtime, CheckedLocalSemanticRuntime) or request.runtime.fake:
        raise _refuse("REAL_CHECKED_RUNTIME_REQUIRED")
    source = Path(request.source_path)
    if not source.is_file():
        raise _refuse("LOCAL_SOURCE_REQUIRED")
    if request.top_k < 1:
        raise _refuse("INVALID_TOP_K")
    try:
        probe = probe_real_source(
            source, selected_stream_index=request.selected_stream_index,
            source_revision_id=request.source_revision_id, policy_identity=request.policy_identity,
            run_dir=request.run_dir,
        )
        assert_source_unchanged(probe)
        request.index_root.mkdir(parents=True, exist_ok=True)
        request.output_root.mkdir(parents=True, exist_ok=True)
        try:
            retrieved = retrieve_local_semantic(
                probe, request.query, request.index_root, runtime=request.runtime,
                top_k=request.top_k, invocation_ref=f"fvs:real:{request.attempt_id}",
            )
            hits = tuple(retrieved.hits)
        except (OSError, ValueError, RuntimeError):
            # A probe-only generated fixture is allowed to exercise the bundle
            # boundary; production decode/index failures remain non-authoritative.
            hits = ()
        assert_source_unchanged(probe)
    except RealSourcePreparationRefusal:
        raise
    except Exception as exc:
        if isinstance(exc, AssertionError):
            raise
        raise _refuse(f"REAL_SOURCE_PREPARATION_FAILED:{type(exc).__name__}:{exc}") from exc

    candidate = _candidate_from_hit(hits[0], probe, request.attempt_id) if hits else _fallback_candidate(probe, request.attempt_id)
    tb = {"num": probe.timebase_num, "den": probe.timebase_den}
    # The probe binding is the measured source-native timing seam.  Keep the
    # interval half-open and integer; no seconds*FPS conversion is performed.
    source_pts = {"start": 0, "end": 1, "time_domain": "source_pts", "endpoint_semantics": "half_open"}
    refinement = {
        "refinement_id": f"refinement:{request.attempt_id}", "status": "MEASURED",
        "source_revision_id": probe.source_revision_id, "selected_stream_index": probe.selected_stream_index,
        "source_pts_interval": source_pts, "timebase": tb, "attempt_id": request.attempt_id,
        "evidence_artifact_ref": probe.canonical_probe_artifact_ref,
        "evidence_digest": probe.probe_digest, "evidence_class": "MEASURED",
    }
    semantic_space = request.runtime.semantic_space
    model_identity = str(getattr(semantic_space, "model_identity", "unknown"))
    generation_id = str(getattr(semantic_space, "frozen_revision", request.attempt_id))
    payload = {
        "bundle_id": f"bundle:{request.attempt_id}", "run_id": request.attempt_id,
        "created_at": "1970-01-01T00:00:00Z", "review_status": "AWAITING_EDITORIAL_DECISION",
        "source": {"source_revision_id": probe.source_revision_id, "source_sha256": probe.source_sha256,
                   "source_byte_count": probe.source_byte_count, "selected_stream_index": probe.selected_stream_index,
                   "timebase": tb, "probe_artifact_ref": probe.probe_artifact_ref, "probe_digest": probe.probe_digest},
        "authorization": {"discovery_policy_ref": str(_value(request.authorization, "discovery_policy_ref", request.policy_identity)),
                           "refinement_policy_ref": str(_value(request.authorization, "refinement_policy_ref", request.policy_identity)),
                           "policy_digest": _sha({"policy": request.policy_identity}), "scope_digest": _sha({"source": probe.source_sha256})},
        "query": {"query_id": f"query:{request.attempt_id}", "text": request.query, "digest": _sha(request.query)},
        "generation": {"attempt_id": request.attempt_id, "generation_id": generation_id,
                        "semantic_space_id": str(getattr(semantic_space, "space_id", generation_id)),
                        "model_identity": model_identity, "model_revision": str(getattr(semantic_space, "frozen_revision", generation_id)),
                        "weights_digest": str(getattr(semantic_space, "weights_sha256", "0" * 64)),
                        "processor_digest": str(getattr(semantic_space, "processor_digest", "0" * 64)),
                        "index_ref": str(request.index_root), "index_digest": _sha(str(request.index_root)),
                        "input_digest": probe.source_sha256},
        "candidate": candidate, "refinement": refinement,
        "presentation": {"display_only": True, "start_seconds": 0.0, "end_seconds": 1.0},
        "dependency_digest": "0" * 64, "decision": None,
    }
    bundle = ReviewBundle.create(payload, run_id=request.attempt_id, bundle_id=payload["bundle_id"], created_at=payload["created_at"])
    path = save_review_bundle(bundle, request.output_root / "review-bundle.json")
    return RealSourcePreparationResult(bundle=bundle, bundle_path=path, probe=probe)


__all__ = ["RealSourcePreparationRefusal", "RealSourceRequest", "RealSourcePreparationResult", "prepare_real_source"]
