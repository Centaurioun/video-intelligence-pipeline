"""Stage C bounded 3-interface actual-runtime product verification harness.

Enforces sequential execution, campaign-wide model-load & encoded-input accounting,
per-process and aggregate watchdogs, resource ceilings, terminal-stop on first
failure (zero retries), and cross-interface parity verification.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import time
from typing import Any, Mapping


class StageCBudgetExceeded(RuntimeError):
    """Terminal failure raised when any Stage C resource, input, or deadline bound is exceeded."""


class StageCParityError(RuntimeError):
    """Terminal failure raised when CLI, MCP, and Desktop Bridge results diverge."""


@dataclass(frozen=True)
class StageCCampaignBudget:
    """Campaign-wide Stage C limits derived from the actual sequential 3-interface topology."""

    max_model_loads: int = 5
    max_image_inputs: int = 2
    max_video_inputs: int = 2
    max_text_inputs: int = 16
    per_process_deadline_seconds: float = 60.0
    aggregate_deadline_seconds: float = 300.0
    max_rss_bytes: int = 6 * 1024**3
    max_mps_driver_bytes: int = 8 * 1024**3
    max_temp_disk_bytes: int = 64 * 1024**2


@dataclass
class StageCLedger:
    """Mutable campaign-wide accounting ledger with fail-closed budget enforcement."""

    budget: StageCCampaignBudget = field(default_factory=StageCCampaignBudget)
    started_monotonic: float = field(default_factory=time.monotonic)
    model_loads: int = 0
    encoded_image_inputs: int = 0
    encoded_video_inputs: int = 0
    encoded_text_inputs: int = 0
    step_ledger: list[dict[str, object]] = field(default_factory=list)
    resource_snapshots: list[dict[str, object]] = field(default_factory=list)

    def check_budget(
        self,
        *,
        rss_bytes: int = 0,
        mps_driver_bytes: int = 0,
        temp_disk_bytes: int = 0,
    ) -> None:
        elapsed = time.monotonic() - self.started_monotonic
        if elapsed > self.budget.aggregate_deadline_seconds:
            raise StageCBudgetExceeded(f"STAGE_C_AGGREGATE_DEADLINE_EXCEEDED:{elapsed:.2f}s")
        if self.model_loads > self.budget.max_model_loads:
            raise StageCBudgetExceeded(f"STAGE_C_MODEL_LOAD_LIMIT_EXCEEDED:{self.model_loads}")
        if self.encoded_image_inputs > self.budget.max_image_inputs:
            raise StageCBudgetExceeded(f"STAGE_C_IMAGE_INPUT_LIMIT_EXCEEDED:{self.encoded_image_inputs}")
        if self.encoded_video_inputs > self.budget.max_video_inputs:
            raise StageCBudgetExceeded(f"STAGE_C_VIDEO_INPUT_LIMIT_EXCEEDED:{self.encoded_video_inputs}")
        if self.encoded_text_inputs > self.budget.max_text_inputs:
            raise StageCBudgetExceeded(f"STAGE_C_TEXT_INPUT_LIMIT_EXCEEDED:{self.encoded_text_inputs}")
        if rss_bytes > self.budget.max_rss_bytes:
            raise StageCBudgetExceeded(f"STAGE_C_RSS_LIMIT_EXCEEDED:{rss_bytes}")
        if mps_driver_bytes > self.budget.max_mps_driver_bytes:
            raise StageCBudgetExceeded(f"STAGE_C_MPS_DRIVER_LIMIT_EXCEEDED:{mps_driver_bytes}")
        if temp_disk_bytes > self.budget.max_temp_disk_bytes:
            raise StageCBudgetExceeded(f"STAGE_C_TEMP_DISK_LIMIT_EXCEEDED:{temp_disk_bytes}")

    def record_step(
        self,
        *,
        step_id: str,
        interface: str,
        model_loads: int,
        image_inputs: int = 0,
        video_inputs: int = 0,
        text_inputs: int = 0,
        elapsed_seconds: float,
        rss_bytes: int = 0,
        mps_driver_bytes: int = 0,
        temp_disk_bytes: int = 0,
    ) -> None:
        if elapsed_seconds > self.budget.per_process_deadline_seconds:
            raise StageCBudgetExceeded(
                f"STAGE_C_PROCESS_DEADLINE_EXCEEDED:{step_id}:{elapsed_seconds:.2f}s"
            )
        self.model_loads += model_loads
        self.encoded_image_inputs += image_inputs
        self.encoded_video_inputs += video_inputs
        self.encoded_text_inputs += text_inputs
        self.step_ledger.append(
            {
                "step_id": step_id,
                "interface": interface,
                "model_loads": model_loads,
                "image_inputs": image_inputs,
                "video_inputs": video_inputs,
                "text_inputs": text_inputs,
                "elapsed_seconds": elapsed_seconds,
            }
        )
        self.resource_snapshots.append(
            {
                "step_id": step_id,
                "rss_bytes": rss_bytes,
                "mps_driver_bytes": mps_driver_bytes,
                "temp_disk_bytes": temp_disk_bytes,
                "elapsed_seconds": time.monotonic() - self.started_monotonic,
            }
        )
        self.check_budget(
            rss_bytes=rss_bytes,
            mps_driver_bytes=mps_driver_bytes,
            temp_disk_bytes=temp_disk_bytes,
        )


def _hybrid_projection(payload: Mapping[str, Any]) -> tuple[Any, ...]:
    candidates = payload.get("candidates") or ()
    return (
        payload.get("status"),
        payload.get("metadata_snapshot_id"),
        tuple(
            (
                c.get("occurrence_id"),
                c.get("source_revision_id"),
                c.get("evidence_class"),
                c.get("source_sample_pts"),
                round(float(c.get("dense_score", 0.0)), 6),
                round(float(c.get("rrf_score", 0.0)), 6),
            )
            for c in candidates
        ),
    )


def _video_projection(payload: Mapping[str, Any]) -> tuple[Any, ...]:
    hits = payload.get("hits") or ()
    return (
        payload.get("status"),
        payload.get("generation_id"),
        payload.get("revision_id"),
        payload.get("profile_fingerprint"),
        tuple(
            (
                h.get("window_fingerprint"),
                h.get("start_pts"),
                h.get("end_pts_exclusive"),
                h.get("timebase_num"),
                h.get("timebase_den"),
                h.get("evidence_class"),
                h.get("binding_eligible"),
                round(float(h.get("score", 0.0)), 6),
            )
            for h in hits
        ),
    )


def verify_cross_interface_parity(
    *,
    cli_hybrid: Mapping[str, Any],
    mcp_hybrid: Mapping[str, Any],
    bridge_hybrid: Mapping[str, Any],
    cli_video: Mapping[str, Any],
    mcp_video: Mapping[str, Any],
    bridge_video: Mapping[str, Any],
) -> dict[str, object]:
    """Verify comparable identities, ordering, scores, and evidence fields agree across all 3 interfaces."""
    h_cli = _hybrid_projection(cli_hybrid)
    h_mcp = _hybrid_projection(mcp_hybrid)
    h_bridge = _hybrid_projection(bridge_hybrid)
    if h_cli != h_mcp or h_cli != h_bridge:
        raise StageCParityError(f"STAGE_C_HYBRID_PARITY_MISMATCH:{h_cli!r}:{h_mcp!r}:{h_bridge!r}")
    if not cli_hybrid.get("candidates"):
        raise StageCParityError("STAGE_C_HYBRID_EMPTY_RESULTS")

    v_cli = _video_projection(cli_video)
    v_mcp = _video_projection(mcp_video)
    v_bridge = _video_projection(bridge_video)
    if v_cli != v_mcp or v_cli != v_bridge:
        raise StageCParityError(f"STAGE_C_VIDEO_PARITY_MISMATCH:{v_cli!r}:{v_mcp!r}:{v_bridge!r}")
    if not cli_video.get("hits"):
        raise StageCParityError("STAGE_C_VIDEO_EMPTY_RESULTS")

    return {
        "hybrid_parity": True,
        "video_parity": True,
        "hybrid_candidate_count": len(cli_hybrid["candidates"]),
        "video_hit_count": len(cli_video["hits"]),
    }


def build_stage_c_receipt(
    *,
    ledger: StageCLedger,
    parity: Mapping[str, object],
    is_test_double: bool,
) -> dict[str, object]:
    """Emit the bounded Stage C campaign receipt; test doubles remain explicitly nonqualifying."""
    ledger.check_budget()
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
        "parity": dict(parity),
        "step_ledger": list(ledger.step_ledger),
        "resource_snapshots": list(ledger.resource_snapshots),
    }
