"""Stage C bounded 3-interface actual-runtime product verification campaign.

Model-free supervisor that launches 5 sequential supervised child processes
(fixture_prep -> cli_point_hybrid -> cli_video -> mcp_both -> bridge_both),
enforces preventive pre-invocation budget reservation, reconciles actual
child-process encoder operations and RSS/MPS/disk telemetry, enforces
per-process and remaining aggregate watchdogs, latches permanent terminal stop
on first failure (zero retries), and verifies full cross-interface parity.
"""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import asdict, dataclass, field
import hashlib
import io
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time
from typing import Any, Mapping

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
    return sum(item.stat().st_size for item in root.rglob("*") if item.is_file())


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

    def remaining_aggregate_seconds(self) -> float:
        return self.budget.aggregate_deadline_seconds - (time.monotonic() - self.started_monotonic)

    def reserve_step(
        self,
        *,
        step_id: str,
        model_loads: int,
        image_inputs: int = 0,
        video_inputs: int = 0,
        text_inputs: int = 0,
    ) -> float:
        """Reserve budget BEFORE invoking a child process; returns effective per-step timeout."""
        if self.terminated:
            raise StageCTerminalStop(f"STAGE_C_CAMPAIGN_TERMINATED:{self.stop_reason}")
        if model_loads < 0 or image_inputs < 0 or video_inputs < 0 or text_inputs < 0:
            self._latch_stop(f"STAGE_C_NEGATIVE_RESERVATION:{step_id}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_NEGATIVE_RESERVATION")
        rem = self.remaining_aggregate_seconds()
        if rem <= 0.0:
            self._latch_stop("STAGE_C_AGGREGATE_DEADLINE_EXCEEDED")
            raise StageCBudgetExceeded("STAGE_C_AGGREGATE_DEADLINE_EXCEEDED")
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
        return min(self.budget.per_process_deadline_seconds, rem)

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
        reserved_text_inputs: int = 0,
        child_operations: list[dict[str, object]] | None = None,
    ) -> None:
        """Reconcile actual child telemetry & resource observations against campaign bounds."""
        if self.terminated:
            raise StageCTerminalStop(f"STAGE_C_CAMPAIGN_TERMINATED:{self.stop_reason}")
        if not isinstance(resource_snapshot, EG2ResourceSnapshot):
            self._latch_stop("STAGE_C_RESOURCE_SNAPSHOT_REQUIRED")
            raise StageCBudgetExceeded("STAGE_C_RESOURCE_SNAPSHOT_REQUIRED")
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
        if self.remaining_aggregate_seconds() <= 0.0:
            self._latch_stop("STAGE_C_AGGREGATE_DEADLINE_EXCEEDED")
            raise StageCBudgetExceeded("STAGE_C_AGGREGATE_DEADLINE_EXCEEDED")
        if resource_snapshot.peak_rss_bytes > self.budget.max_rss_bytes:
            self._latch_stop(f"STAGE_C_RSS_LIMIT_EXCEEDED:{resource_snapshot.peak_rss_bytes}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_RSS_LIMIT_EXCEEDED")
        if resource_snapshot.mps_driver_bytes > self.budget.max_mps_driver_bytes:
            self._latch_stop(f"STAGE_C_MPS_DRIVER_LIMIT_EXCEEDED:{resource_snapshot.mps_driver_bytes}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_MPS_DRIVER_LIMIT_EXCEEDED")
        if resource_snapshot.temp_bytes > self.budget.max_temp_disk_bytes:
            self._latch_stop(f"STAGE_C_TEMP_DISK_LIMIT_EXCEEDED:{resource_snapshot.temp_bytes}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_TEMP_DISK_LIMIT_EXCEEDED")
        if actual_model_loads != 1 or actual_image_inputs < 0 or actual_video_inputs < 0 or actual_text_inputs < 0:
            self._latch_stop(f"STAGE_C_INVALID_ACTUAL_COUNTS:{step_id}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_INVALID_ACTUAL_COUNTS")

        # Adjust text reservation to exact measured child encoder count.
        delta_text = actual_text_inputs - reserved_text_inputs
        if self.encoded_text_inputs + delta_text > self.budget.max_text_inputs:
            self._latch_stop(f"STAGE_C_TEXT_INPUT_LIMIT_EXCEEDED:{self.encoded_text_inputs + delta_text}")
            raise StageCBudgetExceeded(self.stop_reason or "STAGE_C_TEXT_INPUT_LIMIT_EXCEEDED")
        self.encoded_text_inputs += delta_text

        self.step_ledger.append(
            {
                "step_id": step_id,
                "interface": interface,
                "actual_model_loads": actual_model_loads,
                "actual_image_inputs": actual_image_inputs,
                "actual_video_inputs": actual_video_inputs,
                "actual_text_inputs": actual_text_inputs,
                "elapsed_seconds": elapsed_seconds,
                "operations": list(child_operations or ()),
            }
        )
        self.resource_snapshots.append(
            {
                "step_id": step_id,
                "peak_rss_bytes": resource_snapshot.peak_rss_bytes,
                "mps_allocated_bytes": resource_snapshot.mps_allocated_bytes,
                "mps_driver_bytes": resource_snapshot.mps_driver_bytes,
                "temp_bytes": resource_snapshot.temp_bytes,
                "elapsed_seconds": elapsed_seconds,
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
        "point_key", "rank", "score", "dense_score", "channel_ranks", "query_provenance",
        "exact_term_matches", "exact_term_provenance", "source_revision_id", "occurrence_id",
        "source_sample_pts", "source_timebase_num", "source_timebase_den",
        "selected_stream_index", "evidence_class", "binding_eligible",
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
        "window_fingerprint", "rank", "score", "start_pts", "end_pts_exclusive",
        "timebase_num", "timebase_den", "stream_index", "source_sha256",
        "occurrence_bindings", "evidence_class", "binding_eligible",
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
        "synthetic_source_sha256",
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


def _png_bytes(image: object) -> bytes:
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def _run_fixture_prep_child(
    *,
    model_root: Path,
    receipt_path: Path,
    expected_receipt_sha256: str,
    work_root: Path,
) -> dict[str, object]:
    """Child-process Stage 1: generate content-bound synthetic media, encode, persist & admit."""
    from PIL import Image
    from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory, opaque_id
    from gate0.policy import PolicyDecision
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
    from .lexical_sidecar import LexicalScope
    from .multi_source_index import _manifest_binding, _persist_manifest_binding
    from .point_metadata_snapshot import (
        REAL_EG2_QUALIFICATION_V1,
        PointMetadataSnapshotRecord,
        build_point_metadata_snapshot,
        materialize_point_lexical_sidecar,
    )
    from .representation_admission import RealEG2RepresentationEvidence
    import numpy as np
    from .semantic_index import PersistentLocalSemanticIndexEngine
    from .source_adapter import (
        MultiSourceManifest,
        SourceManifestEntry,
        _canonical_manifest_bytes,
        _manifest_body,
        save_multi_source_manifest,
    )

    raw_root = Path(work_root)
    if raw_root.is_symlink():
        raise ValueError(f"STAGE_C_WORK_ROOT_SYMLINK_REFUSED:{raw_root}")
    raw_root.parent.mkdir(parents=True, exist_ok=True)
    work_root = raw_root.parent.resolve(strict=True) / raw_root.name
    if work_root.is_symlink():
        raise ValueError(f"STAGE_C_WORK_ROOT_SYMLINK_REFUSED:{work_root}")
    work_root.mkdir(parents=False, exist_ok=True)
    bundle = load_real_eg2_session_bundle(
        model_root=model_root,
        receipt_path=receipt_path,
        expected_receipt_sha256=expected_receipt_sha256,
    )
    point_profile = bundle.point_runtime.profile
    video_profile = bundle.video_runtime.profile
    qual_receipt = json.loads(Path(receipt_path).read_text(encoding="utf-8"))

    # 1. Generate genuine PIL RGB images for POINT & serialize PNGs
    pil_images: list[Image.Image] = []
    img_paths: list[Path] = []
    img_digests: list[str] = []
    for idx, color in enumerate(((180, 40, 40), (40, 40, 180))):
        img = Image.new("RGB", (224, 224), color=color)
        raw_png = _png_bytes(img)
        p = work_root / f"point_frame_{idx}.png"
        p.write_bytes(raw_png)
        pil_images.append(img)
        img_paths.append(p)
        img_digests.append(hashlib.sha256(raw_png).hexdigest())
    point_vecs = np.concatenate(
        [bundle.point_runtime.embed_images((img,)) for img in pil_images],
        axis=0,
    )

    # 2. Generate genuine PIL RGB ordered frames for VIDEO_WINDOW
    window_frames: list[tuple[OrderedVideoFrame, ...]] = []
    frame_digests: list[list[str]] = []
    for w_idx in range(2):
        frames_list: list[OrderedVideoFrame] = []
        w_digests: list[str] = []
        for f_idx in range(4):
            f_img = Image.new("RGB", (224, 224), color=(30 + w_idx * 90 + f_idx * 15, 50, 120))
            f_sha = hashlib.sha256(_png_bytes(f_img)).hexdigest()
            frames_list.append(OrderedVideoFrame(f"w{w_idx}_f{f_idx}", (w_idx * 4 + f_idx) * 1000, f_sha, f_img))
            w_digests.append(f_sha)
        window_frames.append(tuple(frames_list))
        frame_digests.append(w_digests)

    # 3. Bind synthetic source manifest to the actual generated media digests
    synthetic_source_doc = {
        "schema_id": "vip07.stage-c-synthetic-source-manifest.v1",
        "coordinate_domain": "synthetic-pts-v1",
        "point_image_sha256s": img_digests,
        "video_frame_sha256s": frame_digests,
    }
    source_bytes = canonical_json(synthetic_source_doc).encode("utf-8")
    source_path = work_root / "stage_c_synthetic_source.json"
    source_path.write_bytes(source_bytes)
    src_sha = hashlib.sha256(source_bytes).hexdigest()

    windows = (
        OrderedVideoWindow(
            source_sha256=src_sha,
            stream_index=0,
            start_pts=0,
            end_pts_exclusive=4000,
            timebase_num=1,
            timebase_den=1000,
            construction_id=video_profile.window_construction_id,
            sampling_policy_id=video_profile.sampling_policy_id,
            sampling_policy_version=video_profile.sampling_policy_version,
            frames=window_frames[0],
        ),
        OrderedVideoWindow(
            source_sha256=src_sha,
            stream_index=0,
            start_pts=4000,
            end_pts_exclusive=8000,
            timebase_num=1,
            timebase_den=1000,
            construction_id=video_profile.window_construction_id,
            sampling_policy_id=video_profile.sampling_policy_id,
            sampling_policy_version=video_profile.sampling_policy_version,
            frames=window_frames[1],
        ),
    )
    video_batches = [bundle.video_runtime.encode_video_windows((w,)) for w in windows]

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
                "size_bytes": len(source_bytes),
                "codec": "synthetic",
                "width": 224,
                "height": 224,
                "stream_index": 0,
                "timebase_num": 1,
                "timebase_den": 1000,
                "duration_seconds": 8.0,
            },
            samples=[
                PersistedSample(0, 1, 1000, 0.0, "00:00:00.000", img_paths[0]),
                PersistedSample(4000, 1, 1000, 4.0, "00:00:04.000", img_paths[1]),
            ],
            normalized_vectors=point_vecs,
            expected_dim=768,
            stream_index=0,
        )
        with conn:
            conn.execute(
                "INSERT INTO source_locations (path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at) VALUES (?, ?, ?, ?, ?)",
                (str(source_path), src_sha, len(source_bytes), source_path.stat().st_mtime_ns, "2026-12-01T00:00:00Z"),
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
            source_sample_pts=4000,
            source_timebase_num=1,
            source_timebase_den=1000,
            selected_stream_index=0,
            occurrence_identity_state="VERIFIED",
            stream_attribution_state="VERIFIED",
            text="stage rehearsal pose",
            provenance_ref="transcript:4000",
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
        for idx, (w, r, vec) in enumerate(
            zip(
                windows,
                [b.receipts[0] for b in video_batches],
                [b.vectors[0] for b in video_batches],
                strict=True,
            )
        ):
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
    fixture_evidence = {
        "point_generation_id": pt_spec.generation_id,
        "point_snapshot_sha256": pt_snap.snapshot_digest,
        "video_generation_id": vd_id.video_generation_id,
        "video_revision_id": vd_id.video_revision_id,
        "video_admission_receipt_sha256": vd_adm_digest,
        "synthetic_source_sha256": src_sha,
        "manifest_path": str(manifest_path),
        "source_manifest_path": str(source_manifest_path),
        "point_index_root": str(point_index_root),
        "video_index_root": str(video_index_root),
        "hybrid_cfg_path": str(hybrid_cfg_path),
        "video_cfg_path": str(video_cfg_path),
    }
    (work_root / "fixture_evidence.json").write_text(
        json.dumps(fixture_evidence, indent=2, sort_keys=True), encoding="utf-8"
    )
    return fixture_evidence


def _read_child_telemetry(path: Path, work_root: Path) -> tuple[dict[str, object], EG2ResourceSnapshot]:
    if not path.is_file():
        raise RuntimeError(f"STAGE_C_CHILD_TELEMETRY_MISSING:{path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if bool(data.get("terminal_stopped")):
        raise RuntimeError(f"STAGE_C_CHILD_TERMINAL_STOPPED:{data.get('stop_reason') or 'UNKNOWN'}")
    snaps = data.get("resource_snapshots") or []
    if not snaps:
        raise RuntimeError("STAGE_C_CHILD_RESOURCE_SNAPSHOTS_MISSING")
    last = snaps[-1]
    peak_rss = int(data.get("peak_rss_bytes", 0))
    peak_mps = data.get("peak_mps_driver_bytes")
    if not data.get("is_test_double") and (peak_mps is None or int(peak_mps) <= 0):
        raise RuntimeError("STAGE_C_MPS_OBSERVATION_MISSING")
    snap = EG2ResourceSnapshot(
        elapsed_seconds=float(last["elapsed_seconds"]),
        peak_rss_bytes=peak_rss,
        mps_allocated_bytes=last.get("mps_allocated_bytes"),
        mps_driver_bytes=0 if peak_mps is None else int(peak_mps),
        temp_bytes=_dir_size_bytes(work_root),
    )
    return data, snap


def run_stage_c_campaign(
    *,
    model_root: Path,
    receipt_path: Path,
    expected_receipt_sha256: str,
    work_root: Path,
    query: str = "arabesque",
    budget: StageCCampaignBudget | None = None,
    child_python: str | None = None,
    mcp_site_packages: str | None = None,
    _subprocess_runner_script: Path | None = None,
) -> dict[str, object]:
    """Model-free supervisor executing all 5 sequential Stage C child processes."""
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
    from .eg2_qualification import run_with_process_watchdog

    raw_root = Path(work_root)
    if raw_root.is_symlink() or raw_root.exists():
        raise ValueError(f"STAGE_C_WORK_ROOT_ALREADY_EXISTS:{raw_root}")
    canonical_parent = raw_root.parent.resolve(strict=True)
    work_root = canonical_parent / raw_root.name
    if work_root.is_symlink() or work_root.exists():
        raise ValueError(f"STAGE_C_WORK_ROOT_ALREADY_EXISTS:{work_root}")
    work_root.mkdir(parents=False, exist_ok=False)

    ledger = StageCLedger(budget=budget or StageCCampaignBudget())
    repo_root = Path(__file__).resolve().parents[2]
    child_py = child_python or sys.executable

    def _base_env(telemetry_path: Path, *, max_img: int = 0, max_vid: int = 0, max_txt: int = 0, extra_pp: str | None = None) -> dict[str, str]:
        pp_parts = [str(repo_root / "src"), str(repo_root / "experiments")]
        if extra_pp:
            pp_parts.append(extra_pp)
        return {
            "PATH": os.environ.get("PATH", ""),
            "PYTHONPATH": ":".join(pp_parts),
            "PYTHONNOUSERSITE": "1",
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "VIP_FVS_STAGE_C_TELEMETRY_OUT": str(telemetry_path),
            "VIP_FVS_STAGE_C_LIMITS_JSON": json.dumps(
                {
                    "max_image_inputs": max_img,
                    "max_video_inputs": max_vid,
                    "max_text_inputs": max_txt,
                    "max_rss_bytes": ledger.budget.max_rss_bytes,
                    "max_mps_driver_bytes": ledger.budget.max_mps_driver_bytes,
                    "max_temp_disk_bytes": ledger.budget.max_temp_disk_bytes,
                    "temp_root": str(work_root),
                }
            ),
        }

    def _cmd(mode: str, extra: list[str]) -> list[str]:
        if _subprocess_runner_script is not None:
            return [child_py, str(_subprocess_runner_script), mode, *extra]
        mod_map = {
            "fixture_prep": "vip_fvs.stage_c_harness",
            "cli": "vip_fvs.cli",
            "mcp": "vip_fvs.mcp_server",
            "bridge": "vip_fvs.bridge",
        }
        return [child_py, "-m", mod_map[mode], *extra]

    any_test_double = bool(_subprocess_runner_script is not None)

    def _record_failure(
        failed_stage: str,
        exc: Exception,
        telemetry_path: Path | None,
        *,
        extra: dict[str, object] | None = None,
    ) -> None:
        ledger._latch_stop(str(exc))
        partial = None
        if telemetry_path is not None and telemetry_path.is_file():
            try:
                partial = json.loads(telemetry_path.read_text(encoding="utf-8"))
            except Exception:
                partial = None
        actual_loads = sum(int(s.get("actual_model_loads", 0)) for s in ledger.step_ledger)
        actual_images = sum(int(s.get("actual_image_inputs", 0)) for s in ledger.step_ledger)
        actual_videos = sum(int(s.get("actual_video_inputs", 0)) for s in ledger.step_ledger)
        actual_texts = sum(int(s.get("actual_text_inputs", 0)) for s in ledger.step_ledger)
        if isinstance(partial, dict) and failed_stage not in {str(s.get("step_id")) for s in ledger.step_ledger}:
            actual_loads += int(partial.get("model_loads", 0))
            actual_images += int(partial.get("image_inputs", 0))
            actual_videos += int(partial.get("video_inputs", 0))
            actual_texts += int(partial.get("text_inputs", 0))
        failure_doc: dict[str, object] = {
            "schema_id": "vip07.stage-c-failure-receipt.v1",
            "terminal_stopped": True,
            "failed_stage": failed_stage,
            "stop_reason": str(exc),
            "completed_stages": [str(s.get("step_id")) for s in ledger.step_ledger],
            "reserved_operations": {
                "model_loads": ledger.model_loads,
                "image_inputs": ledger.encoded_image_inputs,
                "video_inputs": ledger.encoded_video_inputs,
                "text_inputs": ledger.encoded_text_inputs,
                "step_ledger": list(ledger.step_ledger),
            },
            "actual_operations": {
                "model_loads": actual_loads,
                "image_inputs": actual_images,
                "video_inputs": actual_videos,
                "text_inputs": actual_texts,
            },
            "resource_snapshots": list(ledger.resource_snapshots),
            "failed_child_telemetry": partial,
        }
        if extra:
            failure_doc.update(extra)
        (work_root / "stage_c_failure_receipt.json").write_text(
            json.dumps(failure_doc, indent=2, sort_keys=True), encoding="utf-8"
        )

    # --- Load 1: Supervised fixture_prep child ---
    t_prep_tel = work_root / "telemetry_fixture_prep.json"
    prep_timeout = ledger.reserve_step(step_id="fixture_prep", model_loads=1, image_inputs=2, video_inputs=2)
    t0 = time.monotonic()
    try:
        prep_proc = run_with_process_watchdog(
            _cmd(
                "fixture_prep",
                [
                    "--child-stage", "fixture_prep",
                    "--model-root", str(model_root),
                    "--receipt-json", str(receipt_path),
                    "--expected-receipt-sha256", expected_receipt_sha256,
                    "--work-root", str(work_root),
                ],
            ),
            timeout_seconds=prep_timeout,
            work_root=work_root / "wd_fixture_prep",
            campaign_id="stage-c",
            env=_base_env(t_prep_tel, max_img=2, max_vid=2, max_txt=0),
        )
        if prep_proc.returncode != 0:
            raise RuntimeError(f"STAGE_C_FIXTURE_PREP_FAILED:{prep_proc.returncode}:{prep_proc.stderr}")
        elapsed_prep = max(time.monotonic() - t0, 1e-6)
        tel_prep, snap_prep = _read_child_telemetry(t_prep_tel, work_root)
        any_test_double = any_test_double or bool(tel_prep.get("is_test_double"))
        ledger.complete_step(
            step_id="fixture_prep",
            interface="fixture_prep",
            elapsed_seconds=elapsed_prep,
            resource_snapshot=snap_prep,
            actual_model_loads=int(tel_prep["model_loads"]),
            actual_image_inputs=int(tel_prep["image_inputs"]),
            actual_video_inputs=int(tel_prep["video_inputs"]),
            actual_text_inputs=int(tel_prep["text_inputs"]),
            child_operations=list(tel_prep.get("operations") or ()),
        )
        fixture_evidence = json.loads((work_root / "fixture_evidence.json").read_text(encoding="utf-8"))
    except Exception as exc:
        _record_failure("fixture_prep", exc, t_prep_tel)
        raise

    manifest_path = Path(fixture_evidence["manifest_path"])
    source_manifest_path = Path(fixture_evidence["source_manifest_path"])
    point_index_root = Path(fixture_evidence["point_index_root"])
    video_index_root = Path(fixture_evidence["video_index_root"])
    hybrid_cfg_path = Path(fixture_evidence["hybrid_cfg_path"])
    video_cfg_path = Path(fixture_evidence["video_cfg_path"])
    vd_gen_id = str(fixture_evidence["video_generation_id"])
    vd_rev_id = str(fixture_evidence["video_revision_id"])
    vd_adm_digest = str(fixture_evidence["video_admission_receipt_sha256"])

    # --- Load 2: Supervised CLI POINT hybrid ---
    t_cli_pt_tel = work_root / "telemetry_cli_pt.json"
    rem_txt_2 = ledger.budget.max_text_inputs - ledger.encoded_text_inputs
    cli_pt_timeout = ledger.reserve_step(step_id="cli_point_hybrid", model_loads=1, text_inputs=2)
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
            timeout_seconds=cli_pt_timeout,
            work_root=work_root / "wd_cli_pt",
            campaign_id="stage-c",
            env=_base_env(t_cli_pt_tel, max_txt=rem_txt_2),
        )
        if cli_pt.returncode != 0:
            raise RuntimeError(f"STAGE_C_CLI_HYBRID_FAILED:{cli_pt.returncode}:{cli_pt.stderr}")
        cli_hybrid = json.loads(cli_pt.stdout.strip().splitlines()[-1])
        elapsed_cli_pt = max(time.monotonic() - t1, 1e-6)
        tel_cli_pt, snap_cli_pt = _read_child_telemetry(t_cli_pt_tel, work_root)
        any_test_double = any_test_double or bool(tel_cli_pt.get("is_test_double"))
        ledger.complete_step(
            step_id="cli_point_hybrid",
            interface="cli",
            elapsed_seconds=elapsed_cli_pt,
            resource_snapshot=snap_cli_pt,
            actual_model_loads=int(tel_cli_pt["model_loads"]),
            actual_text_inputs=int(tel_cli_pt["text_inputs"]),
            reserved_text_inputs=2,
            child_operations=list(tel_cli_pt.get("operations") or ()),
        )
    except Exception as exc:
        _record_failure("cli_point_hybrid", exc, t_cli_pt_tel)
        raise

    # --- Load 3: Supervised CLI VIDEO_WINDOW ---
    t_cli_vd_tel = work_root / "telemetry_cli_vd.json"
    rem_txt_3 = ledger.budget.max_text_inputs - ledger.encoded_text_inputs
    cli_vd_timeout = ledger.reserve_step(step_id="cli_video", model_loads=1, text_inputs=1)
    t2 = time.monotonic()
    try:
        cli_vd = run_with_process_watchdog(
            _cmd(
                "cli",
                [
                    "query-video",
                    "--query", query,
                    "--index-root", str(video_index_root),
                    "--generation-id", vd_gen_id,
                    "--revision-id", vd_rev_id,
                    "--admission-receipt-sha256", vd_adm_digest,
                    "--runtime-profile", "vip07-real-eg2-video-v1",
                    "--real-eg2-model-root", str(model_root),
                    "--real-eg2-receipt-json", str(receipt_path),
                    "--expected-real-eg2-receipt-sha256", expected_receipt_sha256,
                ],
            ),
            timeout_seconds=cli_vd_timeout,
            work_root=work_root / "wd_cli_vd",
            campaign_id="stage-c",
            env=_base_env(t_cli_vd_tel, max_txt=rem_txt_3),
        )
        if cli_vd.returncode != 0:
            raise RuntimeError(f"STAGE_C_CLI_VIDEO_FAILED:{cli_vd.returncode}:{cli_vd.stderr}")
        cli_video = json.loads(cli_vd.stdout.strip().splitlines()[-1])
        elapsed_cli_vd = max(time.monotonic() - t2, 1e-6)
        tel_cli_vd, snap_cli_vd = _read_child_telemetry(t_cli_vd_tel, work_root)
        any_test_double = any_test_double or bool(tel_cli_vd.get("is_test_double"))
        ledger.complete_step(
            step_id="cli_video",
            interface="cli",
            elapsed_seconds=elapsed_cli_vd,
            resource_snapshot=snap_cli_vd,
            actual_model_loads=int(tel_cli_vd["model_loads"]),
            actual_text_inputs=int(tel_cli_vd["text_inputs"]),
            reserved_text_inputs=1,
            child_operations=list(tel_cli_vd.get("operations") or ()),
        )
    except Exception as exc:
        _record_failure("cli_video", exc, t_cli_vd_tel)
        raise

    # --- Load 4: Supervised Native MCP stdio (both representations in 1 server lifecycle) ---
    t_mcp_tel = work_root / "telemetry_mcp.json"
    mcp_pid_path = work_root / "mcp_server.pid"
    rem_txt_4 = ledger.budget.max_text_inputs - ledger.encoded_text_inputs
    mcp_timeout = ledger.reserve_step(step_id="mcp_both", model_loads=1, text_inputs=3)
    t3 = time.monotonic()
    mcp_pid: int | None = None
    mcp_terminated: bool | None = None
    mcp_deadline_killed = False

    def _ensure_mcp_terminated(*, immediate_kill: bool = False) -> tuple[int | None, bool | None]:
        nonlocal mcp_pid, mcp_terminated
        if not mcp_pid_path.is_file():
            return mcp_pid, mcp_terminated
        try:
            mcp_pid = int(mcp_pid_path.read_text(encoding="utf-8").strip())
        except Exception:
            return mcp_pid, mcp_terminated
        if not immediate_kill:
            deadline = time.monotonic() + 0.5
            while time.monotonic() < deadline:
                try:
                    os.kill(mcp_pid, 0)
                except ProcessLookupError:
                    mcp_terminated = True
                    return mcp_pid, mcp_terminated
                except PermissionError:
                    break
                time.sleep(0.02)
        try:
            os.kill(mcp_pid, signal.SIGKILL)
        except ProcessLookupError:
            mcp_terminated = True
            return mcp_pid, mcp_terminated
        except Exception:
            pass
        for _ in range(25):
            try:
                os.kill(mcp_pid, 0)
            except ProcessLookupError:
                mcp_terminated = True
                return mcp_pid, mcp_terminated
            time.sleep(0.02)
        mcp_terminated = False
        return mcp_pid, mcp_terminated

    def _watchdog_kill_mcp() -> None:
        nonlocal mcp_deadline_killed
        mcp_deadline_killed = True
        _ensure_mcp_terminated(immediate_kill=True)

    try:
        def _extract_mcp_payload(res: Any, op_name: str) -> dict[str, object]:
            if getattr(res, "isError", False) or not getattr(res, "content", None):
                raise RuntimeError(f"STAGE_C_MCP_{op_name.upper()}_CALL_ERROR")
            payload = json.loads(res.content[0].text)
            if isinstance(payload, dict) and (
                payload.get("error") or payload.get("isError") or payload.get("ok") is False
            ):
                raise RuntimeError(
                    f"STAGE_C_MCP_{op_name.upper()}_FAILED:{payload.get('error') or 'ERROR'}"
                )
            return payload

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
                command=child_py,
                args=[
                    "-c",
                    (
                        "import os, pathlib, sys; "
                        "pathlib.Path(sys.argv[1]).write_text(str(os.getpid()), encoding='utf-8'); "
                        "os.execv(sys.argv[2], sys.argv[2:])"
                    ),
                    str(mcp_pid_path),
                    *mcp_cmd,
                ],
                cwd=repo_root,
                env=_base_env(t_mcp_tel, max_txt=rem_txt_4, extra_pp=mcp_site_packages),
            )
            async with stdio_client(params) as (r_s, w_s):
                async with ClientSession(r_s, w_s) as client:
                    await client.initialize()
                    h_res = await client.call_tool("search_hybrid", {"query": query, "top_k": 5})
                    h_payload = _extract_mcp_payload(h_res, "hybrid")
                    v_res = await client.call_tool("search_video", {"query": query, "top_k": 5})
                    v_payload = _extract_mcp_payload(v_res, "video")
                    return h_payload, v_payload

        mcp_timer = threading.Timer(float(mcp_timeout), _watchdog_kill_mcp)
        mcp_timer.daemon = True
        mcp_timer.start()
        try:
            mcp_hybrid, mcp_video = asyncio.run(asyncio.wait_for(_run_mcp(), timeout=mcp_timeout))
        except TimeoutError as exc:
            _ensure_mcp_terminated(immediate_kill=True)
            raise TimeoutError("STAGE_C_MCP_WATCHDOG_TIMEOUT") from exc
        except BaseExceptionGroup as eg:
            _ensure_mcp_terminated(immediate_kill=True)
            if mcp_deadline_killed:
                raise TimeoutError("STAGE_C_MCP_WATCHDOG_TIMEOUT") from eg
            cur: BaseException = eg
            while isinstance(cur, BaseExceptionGroup) and cur.exceptions:
                cur = cur.exceptions[0]
            if isinstance(cur, TimeoutError):
                raise TimeoutError("STAGE_C_MCP_WATCHDOG_TIMEOUT") from cur
            raise cur from eg
        except Exception as exc:
            if mcp_deadline_killed:
                _ensure_mcp_terminated(immediate_kill=True)
                raise TimeoutError("STAGE_C_MCP_WATCHDOG_TIMEOUT") from exc
            raise
        finally:
            mcp_timer.cancel()
        pid_val, term_val = _ensure_mcp_terminated()
        if pid_val is None or term_val is not True:
            raise RuntimeError(
                f"STAGE_C_MCP_TERMINATION_UNCONFIRMED:pid={pid_val}:terminated={term_val}"
            )
        elapsed_mcp = max(time.monotonic() - t3, 1e-6)
        tel_mcp, snap_mcp = _read_child_telemetry(t_mcp_tel, work_root)
        any_test_double = any_test_double or bool(tel_mcp.get("is_test_double"))
        ledger.complete_step(
            step_id="mcp_both",
            interface="mcp",
            elapsed_seconds=elapsed_mcp,
            resource_snapshot=snap_mcp,
            actual_model_loads=int(tel_mcp["model_loads"]),
            actual_text_inputs=int(tel_mcp["text_inputs"]),
            reserved_text_inputs=3,
            child_operations=list(tel_mcp.get("operations") or ()),
        )
    except Exception as exc:
        pid_val, term_val = _ensure_mcp_terminated()
        extra_mcp: dict[str, object] = {}
        if pid_val is not None:
            extra_mcp["mcp_server_pid"] = pid_val
        if term_val is not None:
            extra_mcp["mcp_server_terminated"] = term_val
        _record_failure("mcp_both", exc, t_mcp_tel, extra=extra_mcp or None)
        raise

    # --- Load 5: Supervised Native Desktop Bridge stdio (both representations in 1 bridge lifecycle) ---
    t_bridge_tel = work_root / "telemetry_bridge.json"
    rem_txt_5 = ledger.budget.max_text_inputs - ledger.encoded_text_inputs
    bridge_timeout = ledger.reserve_step(step_id="bridge_both", model_loads=1, text_inputs=3)
    t4 = time.monotonic()
    try:
        collections_db = point_index_root / "collections.sqlite3"
        bridge_proc = subprocess.Popen(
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
            env=_base_env(t_bridge_tel, max_txt=rem_txt_5),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        bridge_timed_out = False

        def _kill_bridge() -> None:
            nonlocal bridge_timed_out
            bridge_timed_out = True
            try:
                bridge_proc.kill()
            except Exception:
                pass

        bridge_timer = threading.Timer(float(bridge_timeout), _kill_bridge)
        bridge_timer.daemon = True
        bridge_timer.start()
        try:
            assert bridge_proc.stdin is not None and bridge_proc.stdout is not None and bridge_proc.stderr is not None
            r1 = json.dumps({"protocol_version": 1, "request_id": "r1", "operation": "search_hybrid", "arguments": {"query": query, "top_k": 5}})
            bridge_proc.stdin.write(r1 + "\n")
            bridge_proc.stdin.flush()
            line1 = bridge_proc.stdout.readline()
            if bridge_timed_out:
                raise TimeoutError("STAGE_C_BRIDGE_WATCHDOG_TIMEOUT")
            if not line1.strip():
                bridge_proc.stdin.close()
                rc = bridge_proc.wait()
                err_txt = bridge_proc.stderr.read()
                raise RuntimeError(f"STAGE_C_BRIDGE_FAILED:{rc}:{err_txt}")
            h_doc = json.loads(line1)
            if not h_doc.get("ok", True) or "error" in h_doc or "result" not in h_doc:
                raise RuntimeError(f"STAGE_C_BRIDGE_HYBRID_ERROR:{h_doc.get('error')}")
            bridge_hybrid = h_doc["result"]

            r2 = json.dumps({"protocol_version": 1, "request_id": "r2", "operation": "search_video", "arguments": {"query": query, "top_k": 5}})
            bridge_proc.stdin.write(r2 + "\n")
            bridge_proc.stdin.flush()
            bridge_proc.stdin.close()
            line2 = bridge_proc.stdout.readline()
            if bridge_timed_out:
                raise TimeoutError("STAGE_C_BRIDGE_WATCHDOG_TIMEOUT")
            if not line2.strip():
                rc = bridge_proc.wait()
                err_txt = bridge_proc.stderr.read()
                raise RuntimeError(f"STAGE_C_BRIDGE_FAILED:{rc}:{err_txt}")
            v_doc = json.loads(line2)
            if not v_doc.get("ok", True) or "error" in v_doc or "result" not in v_doc:
                raise RuntimeError(f"STAGE_C_BRIDGE_VIDEO_ERROR:{v_doc.get('error')}")
            bridge_video = v_doc["result"]

            rc = bridge_proc.wait()
            err_txt = bridge_proc.stderr.read()
            if bridge_timed_out:
                raise TimeoutError("STAGE_C_BRIDGE_WATCHDOG_TIMEOUT")
            if rc != 0:
                raise RuntimeError(f"STAGE_C_BRIDGE_FAILED:{rc}:{err_txt}")
        except Exception:
            try:
                bridge_proc.kill()
                bridge_proc.wait()
            except Exception:
                pass
            raise
        finally:
            bridge_timer.cancel()
        elapsed_bridge = max(time.monotonic() - t4, 1e-6)
        tel_bridge, snap_bridge = _read_child_telemetry(t_bridge_tel, work_root)
        any_test_double = any_test_double or bool(tel_bridge.get("is_test_double"))
        ledger.complete_step(
            step_id="bridge_both",
            interface="bridge",
            elapsed_seconds=elapsed_bridge,
            resource_snapshot=snap_bridge,
            actual_model_loads=int(tel_bridge["model_loads"]),
            actual_text_inputs=int(tel_bridge["text_inputs"]),
            reserved_text_inputs=3,
            child_operations=list(tel_bridge.get("operations") or ()),
        )
    except Exception as exc:
        _record_failure("bridge_both", exc, t_bridge_tel)
        raise

    try:
        parity = verify_cross_interface_parity(
            cli_hybrid=cli_hybrid,
            mcp_hybrid=mcp_hybrid,
            bridge_hybrid=bridge_hybrid,
            cli_video=cli_video,
            mcp_video=mcp_video,
            bridge_video=bridge_video,
        )
        receipt = build_stage_c_receipt(
            ledger=ledger,
            fixture_evidence=fixture_evidence,
            parity=parity,
            is_test_double=any_test_double,
        )
    except Exception as exc:
        _record_failure("final_verification", exc, None)
        raise
    (work_root / "stage_c_receipt.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True), encoding="utf-8"
    )
    return receipt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child-stage", choices=("fixture_prep",), default=None)
    parser.add_argument("--model-root", required=True)
    parser.add_argument("--receipt-json", required=True)
    parser.add_argument("--expected-receipt-sha256", required=True)
    parser.add_argument("--work-root", required=True)
    parser.add_argument("--query", default="arabesque")
    parser.add_argument("--child-python", default=None)
    parser.add_argument("--mcp-site-packages", default=None)
    args = parser.parse_args(argv)
    if args.child_stage == "fixture_prep":
        ev = _run_fixture_prep_child(
            model_root=Path(args.model_root),
            receipt_path=Path(args.receipt_json),
            expected_receipt_sha256=args.expected_receipt_sha256,
            work_root=Path(args.work_root),
        )
        print(json.dumps(ev, sort_keys=True, separators=(",", ":")))
        return 0
    receipt = run_stage_c_campaign(
        model_root=Path(args.model_root),
        receipt_path=Path(args.receipt_json),
        expected_receipt_sha256=args.expected_receipt_sha256,
        work_root=Path(args.work_root),
        query=args.query,
        child_python=args.child_python,
        mcp_site_packages=args.mcp_site_packages,
    )
    print(json.dumps(receipt, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
