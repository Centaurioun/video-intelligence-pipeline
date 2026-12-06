"""Dedicated bounded P1.3 EmbeddingGemma 2 qualification harness.

All model-loading and inference paths are dependency-injected for model-free
testing; injected test doubles can never emit a qualified actual-EG2 receipt.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from .eg2_runtime import (
    EG2QualificationSession,
    EG2ResourceLimits,
    EG2ResourceSnapshot,
    OrderedVideoWindow,
)


@dataclass(frozen=True)
class EG2ArtifactInventoryItem:
    path: str
    expected_sha256: str | None
    observed_sha256: str
    matched_prior_commitment: bool
    upstream_authenticity_established: bool = False


def run_bounded_eg2_qualification(
    *,
    campaign_id: str,
    loader: Callable[[], object],
    queries: Sequence[str],
    windows: Sequence[OrderedVideoWindow],
    artifact_inventory: Sequence[dict[str, object]],
    processor_observations: Sequence[dict[str, object]],
    resource_sampler: Callable[[], EG2ResourceSnapshot],
    limits: EG2ResourceLimits | None = None,
) -> dict[str, object]:
    """Execute the bounded P1.3 qualification control flow and emit its receipt."""
    session = EG2QualificationSession(limits or EG2ResourceLimits(), campaign_id=campaign_id)
    session.record_model_load()
    runtime = loader()

    query_list = tuple(queries)
    if not query_list or any(not isinstance(q, str) or not q.strip() for q in query_list):
        session.record_pre_invoke_refusal("text", reason="EG2_QUERY_TEXT_INVALID")
        raise ValueError("EG2_QUERY_TEXT_INVALID")
    session.execute_operation(
        "text",
        len(query_list),
        lambda: runtime.embed_texts(query_list),
    )

    window_list = tuple(windows)
    session.execute_operation(
        "video",
        len(window_list),
        lambda: runtime.encode_video_windows(window_list),
        retained_frame_count=sum(len(w.frames) for w in window_list),
        evidence_scope="preflight",
    )

    session.check_resources(resource_sampler())
    return session.build_qualification_receipt(
        runtime=runtime,
        artifact_inventory=artifact_inventory,
        processor_observations=processor_observations,
    )
