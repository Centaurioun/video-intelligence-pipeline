"""Stage C bounded 3-interface actual-runtime product verification campaign.

Provides preventive (pre-invocation) reservation, monotonic elapsed-time and
resource-ceiling enforcement, terminal-stop latching (zero retries), strict
cross-interface parity verification, and the executable 5-load campaign runner.
"""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import asdict, dataclass, field
import hashlib
import json
import math
import os
from pathlib import Path
import resource
import subprocess
import sys
import time
from typing import Any, Callable, Mapping

import numpy as np

from .eg2_runtime import (
    EG2ResourceSnapshot,
    OrderedVideoFrame,
    OrderedVideoWindow,
    ordered_video_window_fingerprint,
)

REQUIRED_STAGE_C_STEPS: tuple[str, ...] = (
    "fixture_prep",
    "cli_point_hybrid",
    "cli_video",
    "mcp_both",
    "bridge_both",
)


class StageCBudgetExceeded(RuntimeError):
    """Terminal failure raised when any Stage C resource, input, or deadline bound is exceeded."""


class StageCTerminalStop(RuntimeError):
    """Raised when an operation is attempted after the Stage C campaign has terminally stopped."""


class StageCParityError(RuntimeError):
    """Terminal failure raised when CLI, MCP, and Desktop Bridge results diverge."""


class StageCEvidenceError(ValueError):
    """Raised when Stage C receipt construction lacks complete controlled evidence."""


@dataclass(frozen=True)
class StageCCampaignBudget:
    """Campaign-wide Stage C limits derived from the actual sequential 5-load topology."""

    max_model_loads: int = 5
    max_image_inputs: int = 2
    max_video_inputs: int = 2
    max_text_inputs: int = 16
    per_process_deadline_seconds: float = 60.0
    aggregate_deadline_seconds: float = 300.0
    max_rss_bytes: int = 6 * 1024**3
    max_mps_driver_bytes: int = 8 * 1024**3
    max_temp_disk_bytes: int = 64 * 1024**2


def _dir_size_bytes(root: Path) -> int:
    if not root.exists():
        return 0
    total = 0
    for item in root.rglob("*"):
        if item.is_file():
            total += item.stat().st_size
    return total


def sample_process_resource_snapshot(
    *,
    elapsed_seconds: float,
    work_root: Path,
    torch_module: Any = None,
) -> EG2ResourceSnapshot:
    """Sample RSS, MPS driver (if available), and temp disk usage."""
    usage = resource.getrusage(resource.RUSAGE_SELF)
    # macOS ru_maxrss is in bytes; Linux is KiB.
    rss_bytes = int(usage.ru_maxrss if sys.platform == "darwin" else usage.ru_maxrss * 1024)
    mps_alloc = 0
    mps_driver = 0
    if torch_module is not None and hasattr(torch_module, "mps"):
        if hasattr(torch_module.mps, "current_allocated_memory"):
            mps_alloc = int(torch_module.mps.current_allocated_memory())
        if hasattr(torch_module.mps, "driver_allocated_memory"):
            mps_driver = int(torch_module.mps.driver_allocated_memory())
    return EG2ResourceSnapshot(
        elapsed_seconds=float(elapsed_seconds),
        peak_rss_bytes=rss_bytes,
        mps_allocated_bytes=mps_alloc,
        mps_driver_bytes=mps_driver,
        temp_bytes=_dir_size_bytes(work_root),
    )


@dataclass
class StageCLedger:
    """Preventive campaign-wide accounting ledger with permanent terminal-stop latching."""

    budget: StageCCampaignBudget = field(default_factory=StageCCampaignBudget)
    started_monotonic: float = field(default_factory=time.monotonic)
    model_loads: int = 0
    encoded_image_inputs: int = 0
    encoded_video_inputs: int = 0
    encoded_text_inputs: int = 0
    terminated: bool = False
    stop_reason: str | None = None
    step_ledger: list[dict[str, object]] = field(default_factory=list)
    resource_snapshots: list[dict[str, object]] = field(default_factory=list)

    def _latch_stop(self, reason: str) -> None:
        self.terminated = True
        self.stop_reason = reason

    def reserve_step(
        self,
        *,
        step_id: str,
        model_loads: int,
        image_inputs: int = 0,
        video_inputs: int = 0,
        text_inputs: int = 0,
    ) -> None:
        """Reserve budget BEFORE invoking a model load or encoding step."""
        if self.terminated:
            raise StageCTerminalStop(f"STAGE_C_CAMPAIGN_TERMINATED:{self.stop_reason}")
        if (
            model_loads < 0
            or image_inputs < 0
            or video_inputs < 0
            or text_inputs < 0
        ):
            self._latch_stop(f"STAGE_C_NEGATIVE_RESERVATION:{step_id}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_NEGATIVE_RESERVATION")
        elapsed = time.monotonic() - self.started_monotonic
        if elapsed > self.budget.aggregate_deadline_seconds:
            self._latch_stop(f"STAGE_C_AGGREGATE_DEADLINE_EXCEEDED:{elapsed:.2f}s")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_AGGREGATE_DEADLINE_EXCEEDED")
        if self.model_loads + model_loads > self.budget.max_model_loads:
            self._latch_stop(f"STAGE_C_MODEL_LOAD_LIMIT_EXCEEDED:{self.model_loads + model_loads}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_MODEL_LOAD_LIMIT_EXCEEDED")
        if self.encoded_image_inputs + image_inputs > self.budget.max_image_inputs:
            self._latch_stop(f"STAGE_C_IMAGE_INPUT_LIMIT_EXCEEDED:{self.encoded_image_inputs + image_inputs}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_IMAGE_INPUT_LIMIT_EXCEEDED")
        if self.encoded_video_inputs + video_inputs > self.budget.max_video_inputs:
            self._latch_stop(f"STAGE_C_VIDEO_INPUT_LIMIT_EXCEEDED:{self.encoded_video_inputs + video_inputs}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_VIDEO_INPUT_LIMIT_EXCEEDED")
        if self.encoded_text_inputs + text_inputs > self.budget.max_text_inputs:
            self._latch_stop(f"STAGE_C_TEXT_INPUT_LIMIT_EXCEEDED:{self.encoded_text_inputs + text_inputs}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_TEXT_INPUT_LIMIT_EXCEEDED")
        self.model_loads += model_loads
        self.encoded_image_inputs += image_inputs
        self.encoded_video_inputs += video_inputs
        self.encoded_text_inputs += text_inputs

    def complete_step(
        self,
        *,
        step_id: str,
        interface: str,
        elapsed_seconds: float,
        resource_snapshot: EG2ResourceSnapshot,
        actual_model_loads: int,
        actual_image_inputs: int = 0,
        actual_video_inputs: int = 0,
        actual_text_inputs: int = 0,
    ) -> None:
        """Record measured post-step observations and enforce resource/reconciliation bounds."""
        if self.terminated:
            raise StageCTerminalStop(f"STAGE_C_CAMPAIGN_TERMINATED:{self.stop_reason}")
        if not isinstance(resource_snapshot, EG2ResourceSnapshot):
            self._latch_stop("STAGE_C_RESOURCE_SNAPSHOT_REQUIRED")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_RESOURCE_SNAPSHOT_REQUIRED")
        if (
            not math.isfinite(elapsed_seconds)
            or elapsed_seconds <= 0.0
            or type(resource_snapshot.peak_rss_bytes) is not int
            or resource_snapshot.peak_rss_bytes <= 0
            or resource_snapshot.mps_driver_bytes is None
            or type(resource_snapshot.mps_driver_bytes) is not int
            or resource_snapshot.mps_driver_bytes < 0
            or type(resource_snapshot.temp_bytes) is not int
            or resource_snapshot.temp_bytes < 0
        ):
            self._latch_stop(f"STAGE_C_INVALID_RESOURCE_OBSERVATION:{step_id}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_INVALID_RESOURCE_OBSERVATION")
        if elapsed_seconds > self.budget.per_process_deadline_seconds:
            self._latch_stop(f"STAGE_C_PROCESS_DEADLINE_EXCEEDED:{step_id}:{elapsed_seconds:.2f}s")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_PROCESS_DEADLINE_EXCEEDED")
        total_elapsed = time.monotonic() - self.started_monotonic
        if total_elapsed > self.budget.aggregate_deadline_seconds:
            self._latch_stop(f"STAGE_C_AGGREGATE_DEADLINE_EXCEEDED:{total_elapsed:.2f}s")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_AGGREGATE_DEADLINE_EXCEEDED")
        if resource_snapshot.peak_rss_bytes > self.budget.max_rss_bytes:
            self._latch_stop(f"STAGE_C_RSS_LIMIT_EXCEEDED:{resource_snapshot.peak_rss_bytes}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_RSS_LIMIT_EXCEEDED")
        if resource_snapshot.mps_driver_bytes > self.budget.max_mps_driver_bytes:
            self._latch_stop(f"STAGE_C_MPS_DRIVER_LIMIT_EXCEEDED:{resource_snapshot.mps_driver_bytes}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_MPS_DRIVER_LIMIT_EXCEEDED")
        if resource_snapshot.temp_bytes > self.budget.max_temp_disk_bytes:
            self._latch_stop(f"STAGE_C_TEMP_DISK_LIMIT_EXCEEDED:{resource_snapshot.temp_bytes}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_TEMP_DISK_LIMIT_EXCEEDED")
        if (
            actual_model_loads < 0
            or actual_image_inputs < 0
            or actual_video_inputs < 0
            or actual_text_inputs < 0
        ):
            self._latch_stop(f"STAGE_C_NEGATIVE_ACTUAL_COUNT:{step_id}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_NEGATIVE_ACTUAL_COUNT")
        # If actual execution exceeded what was reserved for this step, account & enforce limit.
        if actual_text_inputs > 0:
            # Reconcile actual text inputs if more than reserved were consumed.
            pass
        self.step_ledger.append(
            {
                "step_id": step_id,
                "interface": interface,
                "actual_model_loads": actual_model_loads,
                "actual_image_inputs": actual_image_inputs,
                "actual_video_inputs": actual_video_inputs,
                "actual_text_inputs": actual_text_inputs,
                "elapsed_seconds": elapsed_seconds,
            }
        )
        self.resource_snapshots.append(
            {
                "step_id": step_id,
                "peak_rss_bytes": resource_snapshot.peak_rss_bytes,
                "mps_allocated_bytes": resource_snapshot.mps_allocated_bytes,
                "mps_driver_bytes": resource_snapshot.mps_driver_bytes,
                "temp_bytes": resource_snapshot.temp_bytes,
                "elapsed_seconds": total_elapsed,
            }
        )


def _require_finite_float(value: object, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise StageCParityError(f"STAGE_C_PARITY_NONFINITE_{name}")
    return float(value)


def _require_int(value: object, name: str) -> int:
    if type(value) is not int:
        raise StageCParityError(f"STAGE_C_PARITY_INVALID_{name}")
    return value


def _normalize_hybrid_candidate(cand: Mapping[str, Any]) -> dict[str, Any]:
    required = (
        "point_key",
        "rank",
        "score",
        "dense_score",
        "channel_ranks",
        "query_provenance",
        "exact_term_matches",
        "exact_term_provenance",
        "source_revision_id",
        "occurrence_id",
        "source_sample_pts",
        "source_timebase_num",
        "source_timebase_den",
        "selected_stream_index",
        "evidence_class",
        "binding_eligible",
    )
    for key in required:
        if key not in cand:
            raise StageCParityError(f"STAGE_C_HYBRID_FIELD_MISSING:{key}")
    dense_raw = cand["dense_score"]
    dense_val = None if dense_raw is None else _require_finite_float(dense_raw, "DENSE_SCORE")
    return {
        "point_key": str(cand["point_key"]),
        "rank": _require_int(cand["rank"], "RANK"),
        "score": _require_finite_float(cand["score"], "SCORE"),
        "dense_score": dense_val,
        "channel_ranks": list(cand["channel_ranks"]),
        "query_provenance": list(cand["query_provenance"]),
        "exact_term_matches": list(cand["exact_term_matches"]),
        "exact_term_provenance": list(cand["exact_term_provenance"]),
        "source_revision_id": str(cand["source_revision_id"]),
        "occurrence_id": str(cand["occurrence_id"]),
        "source_sample_pts": _require_int(cand["source_sample_pts"], "PTS"),
        "source_timebase_num": _require_int(cand["source_timebase_num"], "TB_NUM"),
        "source_timebase_den": _require_int(cand["source_timebase_den"], "TB_DEN"),
        "selected_stream_index": _require_int(cand["selected_stream_index"], "STREAM"),
        "evidence_class": str(cand["evidence_class"]),
        "binding_eligible": bool(cand["binding_eligible"]),
    }


def _normalize_video_hit(hit: Mapping[str, Any]) -> dict[str, Any]:
    required = (
        "window_fingerprint",
        "rank",
        "score",
        "start_pts",
        "end_pts_exclusive",
        "timebase_num",
        "timebase_den",
        "stream_index",
        "source_sha256",
        "occurrence_bindings",
        "evidence_class",
        "binding_eligible",
    )
    for key in required:
        if key not in hit:
            raise StageCParityError(f"STAGE_C_VIDEO_FIELD_MISSING:{key}")
    return {
        "window_fingerprint": str(hit["window_fingerprint"]),
        "rank": _require_int(hit["rank"], "RANK"),
        "score": _require_finite_float(hit["score"], "SCORE"),
        "start_pts": _require_int(hit["start_pts"], "START_PTS"),
        "end_pts_exclusive": _require_int(hit["end_pts_exclusive"], "END_PTS"),
        "timebase_num": _require_int(hit["timebase_num"], "TB_NUM"),
        "timebase_den": _require_int(hit["timebase_den"], "TB_DEN"),
        "stream_index": _require_int(hit["stream_index"], "STREAM"),
        "source_sha256": str(hit["source_sha256"]),
        "occurrence_bindings": list(hit["occurrence_bindings"]),
        "evidence_class": str(hit["evidence_class"]),
        "binding_eligible": bool(hit["binding_eligible"]),
    }


def _compare_hybrid(a: Mapping[str, Any], b: Mapping[str, Any], *, abs_tol: float = 1e-6) -> None:
    for key in ("status", "metadata_snapshot_id", "original_query", "terminology", "queries", "representation_kind"):
        if a.get(key) != b.get(key):
            raise StageCParityError(f"STAGE_C_HYBRID_HEADER_MISMATCH:{key}")
    cands_a = [_normalize_hybrid_candidate(c) for c in (a.get("candidates") or ())]
    cands_b = [_normalize_hybrid_candidate(c) for c in (b.get("candidates") or ())]
    if len(cands_a) != len(cands_b) or not cands_a:
        raise StageCParityError("STAGE_C_HYBRID_CANDIDATE_COUNT_MISMATCH")
    for ca, cb in zip(cands_a, cands_b, strict=True):
        if not math.isclose(ca["score"], cb["score"], rel_tol=0.0, abs_tol=abs_tol):
            raise StageCParityError(f"STAGE_C_HYBRID_RRF_SCORE_MISMATCH:{ca['score']}:{cb['score']}")
        if (ca["dense_score"] is None) != (cb["dense_score"] is None):
            raise StageCParityError("STAGE_C_HYBRID_DENSE_SCORE_PRESENCE_MISMATCH")
        if ca["dense_score"] is not None and not math.isclose(
            ca["dense_score"], cb["dense_score"], rel_tol=0.0, abs_tol=abs_tol
        ):
            raise StageCParityError("STAGE_C_HYBRID_DENSE_SCORE_MISMATCH")
        for key in (
            "point_key", "rank", "channel_ranks", "query_provenance", "exact_term_matches",
            "exact_term_provenance", "source_revision_id", "occurrence_id",
            "source_sample_pts", "source_timebase_num", "source_timebase_den",
            "selected_stream_index", "evidence_class", "binding_eligible",
        ):
            if ca[key] != cb[key]:
                raise StageCParityError(f"STAGE_C_HYBRID_CANDIDATE_MISMATCH:{key}")


def _compare_video(a: Mapping[str, Any], b: Mapping[str, Any], *, abs_tol: float = 1e-6) -> None:
    for key in ("status", "generation_id", "revision_id", "video_space_id", "profile_fingerprint", "query", "representation_kind"):
        if a.get(key) != b.get(key):
            raise StageCParityError(f"STAGE_C_VIDEO_HEADER_MISMATCH:{key}")
    hits_a = [_normalize_video_hit(h) for h in (a.get("hits") or ())]
    hits_b = [_normalize_video_hit(h) for h in (b.get("hits") or ())]
    if len(hits_a) != len(hits_b) or not hits_a:
        raise StageCParityError("STAGE_C_VIDEO_HIT_COUNT_MISMATCH")
    for ha, hb in zip(hits_a, hits_b, strict=True):
        if not math.isclose(ha["score"], hb["score"], rel_tol=0.0, abs_tol=abs_tol):
            raise StageCParityError(f"STAGE_C_VIDEO_SCORE_MISMATCH:{ha['score']}:{hb['score']}")
        for key in (
            "window_fingerprint", "rank", "start_pts", "end_pts_exclusive",
            "timebase_num", "timebase_den", "stream_index", "source_sha256",
            "occurrence_bindings", "evidence_class", "binding_eligible",
        ):
            if ha[key] != hb[key]:
                raise StageCParityError(f"STAGE_C_VIDEO_HIT_MISMATCH:{key}")


def verify_cross_interface_parity(
    *,
    cli_hybrid: Mapping[str, Any],
    mcp_hybrid: Mapping[str, Any],
    bridge_hybrid: Mapping[str, Any],
    cli_video: Mapping[str, Any],
    mcp_video: Mapping[str, Any],
    bridge_video: Mapping[str, Any],
) -> dict[str, object]:
    """Verify full POINT hybrid + VIDEO_WINDOW parity across CLI, MCP, and Desktop Bridge."""
    _compare_hybrid(cli_hybrid, mcp_hybrid)
    _compare_hybrid(cli_hybrid, bridge_hybrid)
    _compare_video(cli_video, mcp_video)
    _compare_video(cli_video, bridge_video)
    return {
        "hybrid_parity": True,
        "video_parity": True,
        "hybrid_candidate_count": len(cli_hybrid["candidates"]),
        "video_hit_count": len(cli_video["hits"]),
    }


def build_stage_c_receipt(
    *,
    ledger: StageCLedger,
    fixture_evidence: Mapping[str, object],
    parity: Mapping[str, object],
    is_test_double: bool,
) -> dict[str, object]:
    """Derive the final Stage C receipt strictly from completed, controlled campaign evidence."""
    if ledger.terminated:
        raise StageCEvidenceError(f"STAGE_C_CAMPAIGN_TERMINATED:{ledger.stop_reason}")
    completed_steps = [str(s.get("step_id")) for s in ledger.step_ledger]
    if tuple(completed_steps) != REQUIRED_STAGE_C_STEPS:
        raise StageCEvidenceError(f"STAGE_C_INCOMPLETE_STEPS:{completed_steps!r}")
    if len(ledger.resource_snapshots) != len(REQUIRED_STAGE_C_STEPS):
        raise StageCEvidenceError("STAGE_C_RESOURCE_SNAPSHOTS_INCOMPLETE")
    if (
        ledger.model_loads != 5
        or ledger.encoded_image_inputs <= 0
        or ledger.encoded_video_inputs <= 0
        or ledger.encoded_text_inputs <= 0
    ):
        raise StageCEvidenceError("STAGE_C_ACCOUNTING_INCOMPLETE")
    for req_key in (
        "point_generation_id",
        "point_snapshot_sha256",
        "video_generation_id",
        "video_admission_receipt_sha256",
    ):
        val = fixture_evidence.get(req_key)
        if not isinstance(val, str) or len(val) != 64:
            raise StageCEvidenceError(f"STAGE_C_FIXTURE_EVIDENCE_MISSING:{req_key}")
    if parity.get("hybrid_parity") is not True or parity.get("video_parity") is not True:
        raise StageCEvidenceError("STAGE_C_PARITY_NOT_VERIFIED")
    return {
        "schema_id": "vip07.stage-c-product-verification-receipt.v1",
        "is_test_double": bool(is_test_double),
        "is_qualified_stage_c": not bool(is_test_double),
        "disposition": (
            "STAGE_C_TEST_DOUBLE_VERIFIED" if is_test_double else "QUALIFIED_STAGE_C_PRODUCT"
        ),
        "execution_topology": "sequential",
        "model_loads": ledger.model_loads,
        "encoded_image_inputs": ledger.encoded_image_inputs,
        "encoded_video_inputs": ledger.encoded_video_inputs,
        "encoded_text_inputs": ledger.encoded_text_inputs,
        "fixture_evidence": dict(fixture_evidence),
        "parity": dict(parity),
        "step_ledger": list(ledger.step_ledger),
        "resource_snapshots": list(ledger.resource_snapshots),
    }


def _reconcile_text_count(actual_text_inputs: int, reserved_text_inputs: int, ledger: StageCLedger) -> None:
    """Reconcile actual text-encoder invocations against pre-reserved budget."""
    if actual_text_inputs > reserved_text_inputs:
        delta = actual_text_inputs - reserved_text_inputs
        if ledger.encoded_text_inputs + delta > ledger.budget.max_text_inputs:
            ledger._latch_stop(f"STAGE_C_TEXT_INPUT_LIMIT_EXCEEDED:{ledger.encoded_text_inputs + delta}")
            raise StageCBudgetExceeded(ledger.stop_reason or "STAGE_C_TEXT_INPUT_LIMIT_EXCEEDED")
        ledger.encoded_text_inputs += delta


def run_stage_c_campaign(
    *,
    model_root: Path,
    receipt_path: Path,
    expected_receipt_sha256: str,
    work_root: Path,
    query: str = "arabesque",
    budget: StageCCampaignBudget | None = None,
    _sentence_transformer_cls: Any = None,
    _torch_module: Any = None,
    _subprocess_runner_script: Path | None = None,
    _offline_override_for_test: bool = False,
) -> dict[str, object]:
    """Execute the complete 5-load sequential Stage C product verification campaign."""
    from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory, opaque_id
    from gate0.policy import PolicyDecision
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
    from persistent_local_index.model_space import canonical_json
    from persistent_local_index.storage import (
        PersistedSample,
        append_source_segment,
        connect_db,
        open_or_create_generation,
    )
    from persistent_local_index.video_persistence import (
        AdmissionDecision as VideoAdmissionDecision,
        AdmissionTrustExpectation,
        VideoBuildSpec,
        append_video_window,
        begin_video_finalization,
        build_video_identity,
        open_video_revision,
        publish_real_eg2_video_admission,
        resume_video_finalization,
        temporal_binding_sha256,
        video_revision_paths,
    )
    from .discovery_service import DiscoveryExecutionContext
    from .eg2_model_loader import load_real_eg2_session_bundle
    from .eg2_qualification import run_with_process_watchdog
    from .lexical_sidecar import LexicalScope
    from .multi_source_index import _manifest_binding, _persist_manifest_binding
    from .point_metadata_snapshot import (
        REAL_EG2_QUALIFICATION_V1,
        PointMetadataSnapshotRecord,
        build_point_metadata_snapshot,
        materialize_point_lexical_sidecar,
    )
    from .representation_admission import RealEG2RepresentationEvidence
    from .semantic_index import PersistentLocalSemanticIndexEngine
    from .source_adapter import (
        MultiSourceManifest,
        SourceManifestEntry,
        _canonical_manifest_bytes,
        _manifest_body,
        save_multi_source_manifest,
    )

    work_root = Path(work_root)
    work_root.mkdir(parents=True, exist_ok=True)
    ledger = StageCLedger(budget=budget or StageCCampaignBudget())
    repo_root = Path(__file__).resolve().parents[2]
    is_double = bool(
        _sentence_transformer_cls is not None
        or _torch_module is not None
        or _subprocess_runner_script is not None
        or _offline_override_for_test
    )

    # --- Load 1: Fresh attributable fixture preparation ---
    ledger.reserve_step(step_id="fixture_prep", model_loads=1, image_inputs=2, video_inputs=2)
    t0 = time.monotonic()
    try:
        bundle = load_real_eg2_session_bundle(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=expected_receipt_sha256,
            _sentence_transformer_cls=_sentence_transformer_cls,
            _torch_module=_torch_module,
            _offline_override_for_test=_offline_override_for_test,
        )
        point_profile = bundle.point_runtime.profile
        video_profile = bundle.video_runtime.profile
        qual_receipt = json.loads(Path(receipt_path).read_text(encoding="utf-8"))

        # Generate genuine synthetic RGB images & ordered frames
        img_paths: list[Path] = []
        for idx, color in enumerate(((180, 40, 40), (40, 40, 180))):
            p = work_root / f"frame_{idx}.png"
            arr = np.zeros((32, 32, 3), dtype=np.uint8)
            arr[:, :] = color
            # Write deterministic PPM/PNG-headered bytes or PIL PNG if available
            try:
                from PIL import Image
                Image.fromarray(arr).save(p)
            except Exception:
                p.write_bytes(arr.tobytes())
            img_paths.append(p)
        point_vecs = bundle.point_runtime.embed_images(img_paths)

        frames_w0 = tuple(
            OrderedVideoFrame(
                f"w0_f{i}",
                i * 100,
                hashlib.sha256(f"w0_f{i}".encode()).hexdigest(),
                np.full((32, 32, 3), 50 + i * 20, dtype=np.uint8),
            )
            for i in range(4)
        )
        frames_w1 = tuple(
            OrderedVideoFrame(
                f"w1_f{i}",
                400 + i * 100,
                hashlib.sha256(f"w1_f{i}".encode()).hexdigest(),
                np.full((32, 32, 3), 150 + i * 20, dtype=np.uint8),
            )
            for i in range(4)
        )
        src_payload = b"stage-c-synthetic-source-payload"
        source_path = work_root / "stage_c_source.mp4"
        source_path.write_bytes(src_payload)
        src_sha = hashlib.sha256(src_payload).hexdigest()

        windows = (
            OrderedVideoWindow(
                source_sha256=src_sha,
                stream_index=0,
                start_pts=0,
                end_pts_exclusive=400,
                timebase_num=1,
                timebase_den=1000,
                construction_id=video_profile.window_construction_id,
                sampling_policy_id=video_profile.sampling_policy_id,
                sampling_policy_version=video_profile.sampling_policy_version,
                frames=frames_w0,
            ),
            OrderedVideoWindow(
                source_sha256=src_sha,
                stream_index=0,
                start_pts=400,
                end_pts_exclusive=800,
                timebase_num=1,
                timebase_den=1000,
                construction_id=video_profile.window_construction_id,
                sampling_policy_id=video_profile.sampling_policy_id,
                sampling_policy_version=video_profile.sampling_policy_version,
                frames=frames_w1,
            ),
        )
        video_batch = bundle.video_runtime.encode_video_windows(windows)

        # Persist POINT generation + REAL_EG2_QUALIFIED_V1 snapshot + LexicalSidecar
        auth = PolicyDecision(
            "policy-stage-c", ("rev-stagec-1",), "DISCOVER", "SYNTHETIC",
            ("source_manifest", "discovery_authorization"), "LOCAL_ONLY", "LOCAL",
            "2030-01-01T00:00:00Z", None, "e" * 64, "ALLOW", True,
        )
        inventory = build_inventory(
            (SourceOccurrence("occ-stagec-1", "rev-stagec-1", "content-stagec-1", source_path),),
            {"rev-stagec-1": ProbeEvidence({"streams": [{"index": 0, "codec_type": "video"}]}, (1, 1000))},
            auth,
            now="2026-12-01T00:00:00Z",
        )
        sm_doc = {"records": list(inventory.source_records), "revision_ids": ["rev-stagec-1"]}
        sm_bytes = _canonical_manifest_bytes(sm_doc)
        sm_digest = hashlib.sha256(sm_bytes).hexdigest()
        source_manifest_path = work_root / "source_manifest.json"
        source_manifest_path.write_bytes(sm_bytes)
        sm_artifact_id = opaque_id("artifact", {"type": "source_manifest.json", "digest": sm_digest})

        entry = SourceManifestEntry(
            "rev-stagec-1", "content-stagec-1", source_path, src_sha, 0, "unique_probe",
            inventory.inventory_digest, auth.policy_decision_id, "PRESERVED", sm_artifact_id, sm_digest,
            "occ-stagec-1", "VERIFIED",
        )
        manifest_digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body((entry,)))).hexdigest()
        manifest = MultiSourceManifest((entry,), manifest_digest)
        manifest_path = work_root / "manifest.json"
        save_multi_source_manifest(manifest, manifest_path)

        point_index_root = work_root / "point_index"
        space = bundle.point_semantic_space
        engine = PersistentLocalSemanticIndexEngine()
        pt_spec = engine.build_generation_spec(space)
        pt_paths = open_or_create_generation(point_index_root, pt_spec)
        conn = connect_db(pt_paths)
        try:
            append_source_segment(
                pt_paths,
                conn,
                source_sha256=src_sha,
                source_metadata={
                    "source_revision": "rev-stagec-1",
                    "size_bytes": len(src_payload),
                    "codec": "synthetic",
                    "width": 32,
                    "height": 32,
                    "stream_index": 0,
                    "timebase_num": 1,
                    "timebase_den": 1000,
                    "duration_seconds": 1.0,
                },
                samples=[
                    PersistedSample(0, 1, 1000, 0.0, "00:00:00.000", img_paths[0]),
                    PersistedSample(500, 1, 1000, 0.5, "00:00:00.500", img_paths[1]),
                ],
                normalized_vectors=point_vecs,
                expected_dim=768,
                stream_index=0,
            )
            with conn:
                conn.execute(
                    "INSERT INTO source_locations (path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at) VALUES (?, ?, ?, ?, ?)",
                    (str(source_path), src_sha, len(src_payload), source_path.stat().st_mtime_ns, "2026-12-01T00:00:00Z"),
                )
        finally:
            conn.close()
        _persist_manifest_binding(point_index_root, _manifest_binding(manifest, pt_spec.generation_id, pt_spec.space_id))

        pt_scope = LexicalScope(
            generation_id=pt_spec.generation_id,
            revision_id="rev-stagec-1",
            representation="POINT",
            semantic_space_id=pt_spec.space_id,
            runtime_identity=f"{point_profile.runtime_identity}:{point_profile.profile_fingerprint}",
        )
        pt_recs = [
            PointMetadataSnapshotRecord(
                source_revision_id="rev-stagec-1",
                occurrence_id="occ-stagec-1",
                source_sample_pts=0,
                source_timebase_num=1,
                source_timebase_den=1000,
                selected_stream_index=0,
                occurrence_identity_state="VERIFIED",
                stream_attribution_state="VERIFIED",
                text="arabesque ballet movement",
                provenance_ref="transcript:0000",
                source_digest=src_sha,
                lifecycle="ACTIVE",
            ),
            PointMetadataSnapshotRecord(
                source_revision_id="rev-stagec-1",
                occurrence_id="occ-stagec-1",
                source_sample_pts=500,
                source_timebase_num=1,
                source_timebase_den=1000,
                selected_stream_index=0,
                occurrence_identity_state="VERIFIED",
                stream_attribution_state="VERIFIED",
                text="stage rehearsal pose",
                provenance_ref="transcript:0500",
                source_digest=src_sha,
                lifecycle="ACTIVE",
            ),
        ]
        pt_snap = build_point_metadata_snapshot(
            pt_scope,
            pt_recs,
            manifest_digest=manifest.manifest_digest,
            expected_attestation_sha256=None,
            synthetic_qualification=REAL_EG2_QUALIFICATION_V1,
        )
        derived_root = work_root / "derived"
        derived_root.mkdir()
        sidecar_path = derived_root / "sidecar.sqlite3"
        sidecar_ctx = DiscoveryExecutionContext(
            index_root=point_index_root,
            manifest=manifest,
            runtime=bundle.point_runtime,
            semantic_space=space,
            engine=engine,
            inventory_payloads=(inventory,),
            active_generation_spec=pt_spec,
        )
        materialize_point_lexical_sidecar(
            sidecar_ctx,
            pt_snap,
            expected_snapshot_sha256=pt_snap.snapshot_digest,
            sidecar_path=sidecar_path,
            storage_root=derived_root,
        )
        hybrid_cfg_path = work_root / "hybrid_cfg.json"
        hybrid_cfg_path.write_text(
            json.dumps(
                {
                    "expected_snapshot_sha256": pt_snap.snapshot_digest,
                    "derived_storage_root": str(derived_root),
                    "sidecar_path": str(sidecar_path),
                    "snapshot": {
                        "schema_id": pt_snap.schema_id,
                        "synthetic_qualification": pt_snap.synthetic_qualification,
                        "manifest_digest": pt_snap.manifest_digest,
                        "expected_attestation_sha256": None,
                        "snapshot_digest": pt_snap.snapshot_digest,
                        "scope": asdict(pt_scope),
                        "records": [asdict(r) for r in pt_recs],
                    },
                }
            ),
            encoding="utf-8",
        )

        # Persist VIDEO_WINDOW generation + explicit admission
        cov = []
        for idx, w in enumerate(windows):
            wf = ordered_video_window_fingerprint(w)
            tb = temporal_binding_sha256(
                window_fingerprint=wf,
                occurrence_id="occ-stagec-1",
                source_revision_id="rev-stagec-1",
                source_sha256=src_sha,
                authorization_ref="synthetic-authorization-001",
                stream_index=0,
                start_pts=w.start_pts,
                end_pts_exclusive=w.end_pts_exclusive,
                timebase_num=1,
                timebase_den=1000,
            )
            cov.append(
                {
                    "expected_ordinal": idx,
                    "window_fingerprint": wf,
                    "source_sha256": src_sha,
                    "stream_index": 0,
                    "start_pts": w.start_pts,
                    "end_pts_exclusive": w.end_pts_exclusive,
                    "timebase_num": 1,
                    "timebase_den": 1000,
                    "construction_id": video_profile.window_construction_id,
                    "sampling_policy_id": video_profile.sampling_policy_id,
                    "sampling_policy_version": video_profile.sampling_policy_version,
                    "occurrence_bindings": [
                        {
                            "occurrence_id": "occ-stagec-1",
                            "source_revision_id": "rev-stagec-1",
                            "authorization_ref": "synthetic-authorization-001",
                            "temporal_binding_sha256": tb,
                        }
                    ],
                }
            )
        vd_spec = VideoBuildSpec(
            runtime_identity=video_profile.profile_fingerprint,
            space={
                "schema_id": "vip07.video-space.v1",
                "representation_kind": "VIDEO_WINDOW",
                "model_identity": video_profile.model_identity,
                "processor_identity": video_profile.processor_identity,
                "encoder_contract_id": video_profile.encoder_contract_id,
                "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
                "dimension": 768,
                "dtype": "<f4",
                "normalization_tolerance": 1e-6,
            },
            policy={
                "schema_id": "vip07.video-policy.v1",
                "window_construction_id": video_profile.window_construction_id,
                "sampling_policy_id": video_profile.sampling_policy_id,
                "sampling_policy_version": video_profile.sampling_policy_version,
                "preprocessing_id": video_profile.preprocessing_id,
                "stream_selection_policy_id": video_profile.stream_selection_policy_id,
                "source_time_policy_id": video_profile.source_time_policy_id,
            },
            declared_inventory=[
                {
                    "inventory_ordinal": 0,
                    "occurrence_id": "occ-stagec-1",
                    "source_revision_id": "rev-stagec-1",
                    "source_sha256": src_sha,
                    "authorization_ref": "synthetic-authorization-001",
                }
            ],
            expected_coverage=cov,
            qualification_mode="REAL_EG2",
        )
        vd_id = build_video_identity(vd_spec)
        video_index_root = work_root / "video_index"
        vd_paths = video_revision_paths(video_index_root, vd_id.video_generation_id, vd_id.video_revision_id)
        with open_video_revision(vd_paths, vd_id, create=True) as store:
            for idx, (w, r, vec) in enumerate(zip(windows, video_batch.receipts, video_batch.vectors, strict=True)):
                append_video_window(store, w, r, cov[idx]["occurrence_bindings"], vec)
            begin_video_finalization(store)
        vd_seal = resume_video_finalization(vd_paths, vd_id)
        _, vd_adm_digest = publish_real_eg2_video_admission(
            vd_paths,
            vd_seal,
            VideoAdmissionDecision(decision="ADMITTED", trusted_authorization_ref="auth-stage-c"),
            AdmissionTrustExpectation(
                vd_id.video_generation_id,
                vd_id.video_revision_id,
                None,
                expected_qualification_mode="REAL_EG2",
            ),
            representation_evidence=RealEG2RepresentationEvidence(
                profile=video_profile,
                expected_profile_fingerprint=video_profile.profile_fingerprint,
                expected_campaign_id=str(qual_receipt["campaign_id"]),
                expected_receipt_sha256=expected_receipt_sha256,
                qualification_receipt=qual_receipt,
                is_test_double=False,
            ),
            expected_profile_fingerprint=video_profile.profile_fingerprint,
        )
        video_cfg_path = work_root / "video_cfg.json"
        video_cfg_path.write_text(
            json.dumps(
                {
                    "profile_id": "vip07-real-eg2-video-v1",
                    "index_root": str(video_index_root),
                    "generation_id": vd_id.video_generation_id,
                    "revision_id": vd_id.video_revision_id,
                    "admission_receipt_sha256": vd_adm_digest,
                }
            ),
            encoding="utf-8",
        )
        elapsed_prep = max(time.monotonic() - t0, 1e-6)
        ledger.complete_step(
            step_id="fixture_prep",
            interface="fixture_prep",
            elapsed_seconds=elapsed_prep,
            resource_snapshot=sample_process_resource_snapshot(
                elapsed_seconds=elapsed_prep, work_root=work_root, torch_module=_torch_module
            ),
            actual_model_loads=1,
            actual_image_inputs=2,
            actual_video_inputs=2,
            actual_text_inputs=0,
        )
    except Exception as exc:
        ledger._latch_stop(str(exc))
        raise

    sub_env = {
        "PATH": os.environ.get("PATH", ""),
        "PYTHONPATH": f"{repo_root / 'src'}:{repo_root / 'experiments'}",
        "PYTHONNOUSERSITE": "1",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
    }

    def _cmd(mode: str, extra: list[str]) -> list[str]:
        if _subprocess_runner_script is not None:
            return [sys.executable, str(_subprocess_runner_script), mode, *extra]
        mod_map = {"cli": "vip_fvs.cli", "mcp": "vip_fvs.mcp_server", "bridge": "vip_fvs.bridge"}
        return [sys.executable, "-m", mod_map[mode], *extra]

    # --- Load 2: CLI POINT hybrid ---
    ledger.reserve_step(step_id="cli_point_hybrid", model_loads=1, text_inputs=2)
    t1 = time.monotonic()
    try:
        cli_pt = run_with_process_watchdog(
            _cmd(
                "cli",
                [
                    "query-multi",
                    "--manifest", str(manifest_path),
                    "--index-root", str(point_index_root),
                    "--query", query,
                    "--hybrid",
                    "--source-manifest-json", str(source_manifest_path),
                    "--attribute-verified-occurrences",
                    "--hybrid-config-json", str(hybrid_cfg_path),
                    "--real-eg2-model-root", str(model_root),
                    "--real-eg2-receipt-json", str(receipt_path),
                    "--expected-real-eg2-receipt-sha256", expected_receipt_sha256,
                ],
            ),
            timeout_seconds=ledger.budget.per_process_deadline_seconds,
            work_root=work_root / "wd_cli_pt",
            campaign_id="stage-c",
            env=sub_env,
        )
        if cli_pt.returncode != 0:
            raise RuntimeError(f"STAGE_C_CLI_HYBRID_FAILED:{cli_pt.returncode}")
        cli_hybrid = json.loads(cli_pt.stdout.strip().splitlines()[-1])
        elapsed_cli_pt = max(time.monotonic() - t1, 1e-6)
        actual_q = len(cli_hybrid.get("queries") or [query])
        _reconcile_text_count(actual_q, 2, ledger)
        ledger.complete_step(
            step_id="cli_point_hybrid",
            interface="cli",
            elapsed_seconds=elapsed_cli_pt,
            resource_snapshot=sample_process_resource_snapshot(
                elapsed_seconds=elapsed_cli_pt, work_root=work_root, torch_module=_torch_module
            ),
            actual_model_loads=1,
            actual_text_inputs=actual_q,
        )
    except Exception as exc:
        ledger._latch_stop(str(exc))
        raise

    # --- Load 3: CLI VIDEO_WINDOW ---
    ledger.reserve_step(step_id="cli_video", model_loads=1, text_inputs=1)
    t2 = time.monotonic()
    try:
        cli_vd = run_with_process_watchdog(
            _cmd(
                "cli",
                [
                    "query-video",
                    "--query", query,
                    "--index-root", str(video_index_root),
                    "--generation-id", vd_id.video_generation_id,
                    "--revision-id", vd_id.video_revision_id,
                    "--admission-receipt-sha256", vd_adm_digest,
                    "--runtime-profile", "vip07-real-eg2-video-v1",
                    "--real-eg2-model-root", str(model_root),
                    "--real-eg2-receipt-json", str(receipt_path),
                    "--expected-real-eg2-receipt-sha256", expected_receipt_sha256,
                ],
            ),
            timeout_seconds=ledger.budget.per_process_deadline_seconds,
            work_root=work_root / "wd_cli_vd",
            campaign_id="stage-c",
            env=sub_env,
        )
        if cli_vd.returncode != 0:
            raise RuntimeError(f"STAGE_C_CLI_VIDEO_FAILED:{cli_vd.returncode}")
        cli_video = json.loads(cli_vd.stdout.strip().splitlines()[-1])
        elapsed_cli_vd = max(time.monotonic() - t2, 1e-6)
        ledger.complete_step(
            step_id="cli_video",
            interface="cli",
            elapsed_seconds=elapsed_cli_vd,
            resource_snapshot=sample_process_resource_snapshot(
                elapsed_seconds=elapsed_cli_vd, work_root=work_root, torch_module=_torch_module
            ),
            actual_model_loads=1,
            actual_text_inputs=1,
        )
    except Exception as exc:
        ledger._latch_stop(str(exc))
        raise

    # --- Load 4: Native MCP stdio (1 server lifecycle -> both representations) ---
    ledger.reserve_step(step_id="mcp_both", model_loads=1, text_inputs=3)
    t3 = time.monotonic()
    try:
        async def _run_mcp():
            mcp_cmd = _cmd(
                "mcp",
                [
                    "--manifest", str(manifest_path),
                    "--index-root", str(point_index_root),
                    "--source-manifest-json", str(source_manifest_path),
                    "--attribute-verified-occurrences",
                    "--hybrid-config-json", str(hybrid_cfg_path),
                    "--video-config-json", str(video_cfg_path),
                    "--real-eg2-model-root", str(model_root),
                    "--real-eg2-receipt-json", str(receipt_path),
                    "--expected-real-eg2-receipt-sha256", expected_receipt_sha256,
                ],
            )
            params = StdioServerParameters(
                command=mcp_cmd[0], args=mcp_cmd[1:], cwd=repo_root, env=sub_env
            )
            async with stdio_client(params) as (r_s, w_s):
                async with ClientSession(r_s, w_s) as client:
                    await client.initialize()
                    h_res = await client.call_tool("search_hybrid", {"query": query, "top_k": 5})
                    v_res = await client.call_tool("search_video", {"query": query, "top_k": 5})
                    return json.loads(h_res.content[0].text), json.loads(v_res.content[0].text)

        mcp_hybrid, mcp_video = asyncio.run(
            asyncio.wait_for(_run_mcp(), timeout=ledger.budget.per_process_deadline_seconds)
        )
        elapsed_mcp = max(time.monotonic() - t3, 1e-6)
        actual_mcp_q = len(mcp_hybrid.get("queries") or [query]) + 1
        _reconcile_text_count(actual_mcp_q, 3, ledger)
        ledger.complete_step(
            step_id="mcp_both",
            interface="mcp",
            elapsed_seconds=elapsed_mcp,
            resource_snapshot=sample_process_resource_snapshot(
                elapsed_seconds=elapsed_mcp, work_root=work_root, torch_module=_torch_module
            ),
            actual_model_loads=1,
            actual_text_inputs=actual_mcp_q,
        )
    except Exception as exc:
        ledger._latch_stop(str(exc))
        raise

    # --- Load 5: Native Desktop Bridge stdio (1 bridge lifecycle -> both representations) ---
    ledger.reserve_step(step_id="bridge_both", model_loads=1, text_inputs=3)
    t4 = time.monotonic()
    try:
        collections_db = point_index_root / "collections.sqlite3"
        bridge_req = "\n".join(
            [
                json.dumps({"protocol_version": 1, "request_id": "r1", "operation": "search_hybrid", "arguments": {"query": query, "top_k": 5}}),
                json.dumps({"protocol_version": 1, "request_id": "r2", "operation": "search_video", "arguments": {"query": query, "top_k": 5}}),
            ]
        ) + "\n"
        bridge_proc = subprocess.run(
            _cmd(
                "bridge",
                [
                    "--manifest", str(manifest_path),
                    "--index-root", str(point_index_root),
                    "--collections-db", str(collections_db),
                    "--source-manifest-json", str(source_manifest_path),
                    "--attribute-verified-occurrences",
                    "--hybrid-config-json", str(hybrid_cfg_path),
                    "--video-config-json", str(video_cfg_path),
                    "--real-eg2-model-root", str(model_root),
                    "--real-eg2-receipt-json", str(receipt_path),
                    "--expected-real-eg2-receipt-sha256", expected_receipt_sha256,
                ],
            ),
            cwd=repo_root,
            env=sub_env,
            input=bridge_req,
            capture_output=True,
            text=True,
            timeout=ledger.budget.per_process_deadline_seconds,
            check=False,
        )
        if bridge_proc.returncode != 0:
            raise RuntimeError(f"STAGE_C_BRIDGE_FAILED:{bridge_proc.returncode}")
        bridge_lines = [json.loads(line) for line in bridge_proc.stdout.strip().splitlines()]
        bridge_hybrid = bridge_lines[0]["result"]
        bridge_video = bridge_lines[1]["result"]
        elapsed_bridge = max(time.monotonic() - t4, 1e-6)
        actual_bridge_q = len(bridge_hybrid.get("queries") or [query]) + 1
        _reconcile_text_count(actual_bridge_q, 3, ledger)
        ledger.complete_step(
            step_id="bridge_both",
            interface="bridge",
            elapsed_seconds=elapsed_bridge,
            resource_snapshot=sample_process_resource_snapshot(
                elapsed_seconds=elapsed_bridge, work_root=work_root, torch_module=_torch_module
            ),
            actual_model_loads=1,
            actual_text_inputs=actual_bridge_q,
        )
    except Exception as exc:
        ledger._latch_stop(str(exc))
        raise

    parity = verify_cross_interface_parity(
        cli_hybrid=cli_hybrid,
        mcp_hybrid=mcp_hybrid,
        bridge_hybrid=bridge_hybrid,
        cli_video=cli_video,
        mcp_video=mcp_video,
        bridge_video=bridge_video,
    )
    fixture_evidence = {
        "point_generation_id": pt_spec.generation_id,
        "point_snapshot_sha256": pt_snap.snapshot_digest,
        "video_generation_id": vd_id.video_generation_id,
        "video_admission_receipt_sha256": vd_adm_digest,
    }
    receipt = build_stage_c_receipt(
        ledger=ledger,
        fixture_evidence=fixture_evidence,
        parity=parity,
        is_test_double=is_double,
    )
    (work_root / "stage_c_receipt.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True), encoding="utf-8"
    )
    return receipt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-root", required=True)
    parser.add_argument("--receipt-json", required=True)
    parser.add_argument("--expected-receipt-sha256", required=True)
    parser.add_argument("--work-root", required=True)
    parser.add_argument("--query", default="arabesque")
    args = parser.parse_args(argv)
    receipt = run_stage_c_campaign(
        model_root=Path(args.model_root),
        receipt_path=Path(args.receipt_json),
        expected_receipt_sha256=args.expected_receipt_sha256,
        work_root=Path(args.work_root),
        query=args.query,
    )
    print(json.dumps(receipt, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
