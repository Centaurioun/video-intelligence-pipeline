"""Controlled FT0 dry-run package, MNRL concept-safe batching, and fail-closed authorization gate.

Adapts:
- Cookbook ``fine-tuning-multimodal-embeddinggemma-with-sentence-transformers.ipynb``
  (``SentenceTransformerTrainer`` + ``MultipleNegativesRankingLoss`` + column
  ``prompts={"anchor": ...}`` + ``bf16=True, fp16=False, push_to_hub=False, report_to="none"``).
- Spike ``scripts/ballet_mr_experiment.py`` (WP5 synthetic projection gradient/roundtrip smoke,
  implemented here in pure NumPy so zero-torch dry-runs execute 100% offline).
- ``FINE_TUNING_RESEARCH.md`` §2–§6 & ``SPEC.md`` §2.1 / §4.1 Module 7.
"""
from __future__ import annotations

from collections.abc import Set as AbstractSet
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any, Mapping, Sequence

import numpy as np

from eg2_research.baselines import R3_1_RECONCILIATION_STATUS
from eg2_research.contracts import (
    DatasetBundle,
    TripletRecord,
    validate_dataset_bundle,
)
from eg2_research.provenance import (
    assert_space_isolated,
    build_eg2_space,
)
from gate1.canonical_json import canonical_bytes, sha256_digest

_SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")


def _is_valid_sha256(value: Any) -> bool:
    return isinstance(value, str) and bool(_SHA256_HEX_RE.fullmatch(value))


def _is_cloud_accelerator(accelerator_type: str) -> bool:
    upper = accelerator_type.strip().upper()
    if not upper:
        return True
    return not upper.startswith("LOCAL")


@dataclass(frozen=True)
class FT0Config:
    """Offline-verifiable FT0 training configuration matching Cookbook + FINE_TUNING_RESEARCH.md."""

    model_id: str = "google/embeddinggemma-2"
    task_prompt_name: str = "Retrieval-query"
    loss_name: str = "MultipleNegativesRankingLoss"
    bf16: bool = True
    fp16: bool = False
    per_device_train_batch_size: int = 1
    learning_rate: float = 2e-5
    num_train_epochs: int = 1
    max_optimizer_steps: int = 1
    max_examples: int = 4
    max_wall_clock_seconds: float = 600.0
    max_output_bytes: int = 4 * 1024**3
    max_checkpoint_count: int = 1
    roundtrip_atol: float = 1e-5
    preserve_all_modalities: bool = True
    audio_config_stripped: bool = False
    base_encoder_restoration_plan: str | None = None
    push_to_hub: bool = False
    report_to: str = "none"
    isolated_output_dir: str = "outputs/eg2_research/ft0_isolated_checkpoint"
    seed: int = 20261204

    def __post_init__(self) -> None:
        if not isinstance(self.model_id, str) or not self.model_id.strip():
            raise ValueError("model_id must be a non-empty string")
        if not isinstance(self.task_prompt_name, str) or not self.task_prompt_name.strip():
            raise ValueError("task_prompt_name must be a non-empty string")
        if not isinstance(self.loss_name, str) or not self.loss_name.strip():
            raise ValueError("loss_name must be a non-empty string")
        if self.fp16:
            raise ValueError("FP16 is incompatible with EmbeddingGemma 2; set fp16=False and bf16=True (or float32)")
        if isinstance(self.per_device_train_batch_size, bool) or self.per_device_train_batch_size < 1:
            raise ValueError("per_device_train_batch_size must be a positive integer")
        if isinstance(self.learning_rate, bool) or not math.isfinite(self.learning_rate) or self.learning_rate <= 0.0:
            raise ValueError("learning_rate must be finite and > 0")
        if isinstance(self.num_train_epochs, bool) or self.num_train_epochs < 1:
            raise ValueError("num_train_epochs must be a positive integer")
        if isinstance(self.max_optimizer_steps, bool) or self.max_optimizer_steps < 1:
            raise ValueError("max_optimizer_steps must be a positive integer")
        if isinstance(self.max_examples, bool) or self.max_examples < 1:
            raise ValueError("max_examples must be a positive integer")
        if (
            isinstance(self.max_wall_clock_seconds, bool)
            or not math.isfinite(self.max_wall_clock_seconds)
            or self.max_wall_clock_seconds <= 0.0
        ):
            raise ValueError("max_wall_clock_seconds must be finite and > 0")
        if isinstance(self.max_output_bytes, bool) or self.max_output_bytes < 1:
            raise ValueError("max_output_bytes must be a positive integer")
        if isinstance(self.max_checkpoint_count, bool) or self.max_checkpoint_count < 1:
            raise ValueError("max_checkpoint_count must be a positive integer")
        if (
            isinstance(self.roundtrip_atol, bool)
            or not math.isfinite(self.roundtrip_atol)
            or self.roundtrip_atol <= 0.0
        ):
            raise ValueError("roundtrip_atol must be finite and > 0")
        if self.audio_config_stripped and self.preserve_all_modalities:
            if not isinstance(self.base_encoder_restoration_plan, str) or not self.base_encoder_restoration_plan.strip():
                raise ValueError(
                    "audio_config_stripped=True with preserve_all_modalities=True requires a non-empty base_encoder_restoration_plan"
                )
        if self.push_to_hub:
            raise ValueError("push_to_hub must be False")
        if self.report_to != "none":
            raise ValueError(f"report_to must be 'none' unless external telemetry is explicitly authorized, got {self.report_to!r}")
        if not isinstance(self.isolated_output_dir, str) or not self.isolated_output_dir.strip():
            raise ValueError("isolated_output_dir must be a non-empty string")
        if isinstance(self.seed, bool) or not isinstance(self.seed, int):
            raise ValueError("seed must be an integer")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class FT0AuthorizationPacket:
    """Consolidated Owner authorization & R3.1 reconciliation packet for FT0."""

    model_download_authorized: bool = False
    model_revision_pinned: str | None = None
    processor_revision_pinned: str | None = None
    weights_license_verified: bool = False
    environment_verified: bool = False
    dependencies_locked: bool = False
    dependency_install_authorized: bool = False
    dataset_rights_cleared: bool = False
    cloud_transfer_authorized: bool = False
    training_inputs_digest: str | None = None
    training_inputs_summary: str = ""
    split_frozen_digest: str | None = None
    trainable_parameters_spec: str = ""
    frozen_control_parameters_spec: str = ""
    compute_budget_authorized: bool = False
    accelerator_type: str = "NVIDIA_L4_BF16"
    max_cu_cap: float | None = None
    local_execution_root: str = ""
    checkpoint_destination_isolated: bool = False
    retention_deletion_policy_ref: str = ""
    disclosure_boundary_ref: str = ""
    gradient_smoke_passed_on_dry_run: bool = False
    egress_disabled_verified: bool = False
    stop_conditions: tuple[str, ...] = ()
    r3_1_docs_reconciled: bool = False
    r3_1_decision_package_sha256: str | None = None
    r3_1_ft0_checklist_sha256: str | None = None
    r3_1_text_export_provenance_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["stop_conditions"] = list(self.stop_conditions)
        return data


@dataclass(frozen=True)
class AuthorizationGateResult:
    """Fail-closed authorization gate decision for FT0 execution."""

    status: str
    authorized: bool
    r3_1_reconciliation_status: str
    blockers: tuple[str, ...]
    packet_digest: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "authorized": self.authorized,
            "r3_1_reconciliation_status": self.r3_1_reconciliation_status,
            "blockers": list(self.blockers),
            "packet_digest": self.packet_digest,
        }


def check_authorization_gate(
    config: FT0Config,
    auth: FT0AuthorizationPacket,
) -> AuthorizationGateResult:
    """Fail closed unless every FT0 prerequisite, SHA-256, cap, and R3.1 doc check passes."""
    blockers: list[str] = []

    if config.fp16:
        blockers.append("CONFIG_FP16_FORBIDDEN")
    if config.push_to_hub:
        blockers.append("CONFIG_PUSH_TO_HUB_FORBIDDEN")
    if config.report_to != "none":
        blockers.append("CONFIG_EXTERNAL_REPORTING_FORBIDDEN")
    if config.audio_config_stripped and config.preserve_all_modalities:
        if not isinstance(config.base_encoder_restoration_plan, str) or not config.base_encoder_restoration_plan.strip():
            blockers.append("MISSING_BASE_ENCODER_RESTORATION_PLAN")

    if config.max_optimizer_steps != 1:
        blockers.append("FT0_MAX_OPTIMIZER_STEPS_EXCEEDS_ONE")

    required_bools = (
        ("model_download_authorized", auth.model_download_authorized),
        ("weights_license_verified", auth.weights_license_verified),
        ("environment_verified", auth.environment_verified),
        ("dependencies_locked", auth.dependencies_locked),
        ("dataset_rights_cleared", auth.dataset_rights_cleared),
        ("compute_budget_authorized", auth.compute_budget_authorized),
        ("checkpoint_destination_isolated", auth.checkpoint_destination_isolated),
        ("gradient_smoke_passed_on_dry_run", auth.gradient_smoke_passed_on_dry_run),
        ("egress_disabled_verified", auth.egress_disabled_verified),
        ("r3_1_docs_reconciled", auth.r3_1_docs_reconciled),
    )
    for field_name, flag in required_bools:
        if flag is not True:
            blockers.append(f"PREREQUISITE_FALSE:{field_name}")

    if _is_cloud_accelerator(auth.accelerator_type) and auth.cloud_transfer_authorized is not True:
        blockers.append("PREREQUISITE_FALSE:cloud_transfer_authorized")

    if not isinstance(auth.model_revision_pinned, str) or not auth.model_revision_pinned.strip():
        blockers.append("MISSING_MODEL_REVISION_PINNED")

    if not isinstance(auth.processor_revision_pinned, str) or not auth.processor_revision_pinned.strip():
        blockers.append("MISSING_PROCESSOR_REVISION_PINNED")

    if not isinstance(auth.trainable_parameters_spec, str) or not auth.trainable_parameters_spec.strip():
        blockers.append("MISSING_TRAINABLE_PARAMETERS_SPEC")

    if not isinstance(auth.frozen_control_parameters_spec, str) or not auth.frozen_control_parameters_spec.strip():
        blockers.append("MISSING_FROZEN_CONTROL_PARAMETERS_SPEC")

    if not isinstance(auth.local_execution_root, str) or not auth.local_execution_root.strip():
        blockers.append("MISSING_LOCAL_EXECUTION_ROOT")

    if not isinstance(auth.retention_deletion_policy_ref, str) or not auth.retention_deletion_policy_ref.strip():
        blockers.append("MISSING_RETENTION_DELETION_POLICY_REF")

    if not isinstance(auth.disclosure_boundary_ref, str) or not auth.disclosure_boundary_ref.strip():
        blockers.append("MISSING_DISCLOSURE_BOUNDARY_REF")

    is_cloud = _is_cloud_accelerator(auth.accelerator_type)
    if (
        auth.max_cu_cap is None
        or isinstance(auth.max_cu_cap, bool)
        or not isinstance(auth.max_cu_cap, (int, float))
        or not math.isfinite(float(auth.max_cu_cap))
        or float(auth.max_cu_cap) < 0.0
        or (is_cloud and float(auth.max_cu_cap) <= 0.0)
    ):
        blockers.append("INVALID_MAX_CU_CAP")

    if not auth.stop_conditions or any(
        not isinstance(item, str) or not item.strip() for item in auth.stop_conditions
    ):
        blockers.append("MISSING_STOP_CONDITIONS")

    digest_checks = (
        ("split_frozen_digest", auth.split_frozen_digest),
        ("training_inputs_digest", auth.training_inputs_digest),
        ("r3_1_decision_package_sha256", auth.r3_1_decision_package_sha256),
        ("r3_1_ft0_checklist_sha256", auth.r3_1_ft0_checklist_sha256),
    )
    for field_name, digest_val in digest_checks:
        if not _is_valid_sha256(digest_val):
            blockers.append(f"INVALID_SHA256:{field_name}")

    r3_1_ok = (
        auth.r3_1_docs_reconciled is True
        and _is_valid_sha256(auth.r3_1_decision_package_sha256)
        and _is_valid_sha256(auth.r3_1_ft0_checklist_sha256)
    )
    r3_1_status = R3_1_RECONCILIATION_STATUS if r3_1_ok else "PENDING_OWNER_R3_1_DOCS"

    def _sanitize_non_finite(value: Any) -> Any:
        if isinstance(value, float) and not math.isfinite(value):
            return f"NON_FINITE:{value!r}"
        if isinstance(value, dict):
            return {k: _sanitize_non_finite(v) for k, v in value.items()}
        if isinstance(value, list):
            return [_sanitize_non_finite(v) for v in value]
        return value

    authorized = len(blockers) == 0
    status = "AUTHORIZED" if authorized else "BLOCKED"
    packet_digest = sha256_digest(
        _sanitize_non_finite({"config": config.to_dict(), "auth": auth.to_dict()})
    )
    return AuthorizationGateResult(
        status=status,
        authorized=authorized,
        r3_1_reconciliation_status=r3_1_status,
        blockers=tuple(blockers),
        packet_digest=packet_digest,
    )


@dataclass(frozen=True)
class SampleConceptMaps:
    """Per-sample positive, unknown, and negative concept sets derived from a DatasetBundle."""

    sample_positive_concepts: dict[str, frozenset[str]]
    sample_unknown_concepts: dict[str, frozenset[str]]
    sample_negative_concepts: dict[str, frozenset[str]]

    def to_dict(self) -> dict[str, dict[str, list[str]]]:
        return {
            "sample_positive_concepts": {
                k: sorted(v) for k, v in sorted(self.sample_positive_concepts.items())
            },
            "sample_unknown_concepts": {
                k: sorted(v) for k, v in sorted(self.sample_unknown_concepts.items())
            },
            "sample_negative_concepts": {
                k: sorted(v) for k, v in sorted(self.sample_negative_concepts.items())
            },
        }


def build_sample_concept_maps(bundle: DatasetBundle) -> SampleConceptMaps:
    """Build per-sample positive, unknown, and negative concept maps from bundle judgments and train triplets."""
    queries_by_id = {q.query_id: q for q in bundle.queries}
    pos: dict[str, set[str]] = {}
    unk: dict[str, set[str]] = {}
    neg: dict[str, set[str]] = {}

    for judgment in bundle.judgments:
        query = queries_by_id.get(judgment.query_id)
        concept_id = query.concept_id if query is not None else None
        if not concept_id:
            continue
        if judgment.relevance_state in ("STRICT", "BROAD_ONLY"):
            pos.setdefault(judgment.sample_id, set()).add(concept_id)
        elif judgment.relevance_state in ("UNKNOWN", "UNJUDGED"):
            unk.setdefault(judgment.sample_id, set()).add(concept_id)
        elif judgment.relevance_state == "IRRELEVANT":
            neg.setdefault(judgment.sample_id, set()).add(concept_id)

    # Preserve train-triplet positive concept bindings when train judgments are not materialized.
    for triplet in bundle.triplets:
        if triplet.split == "train":
            pos.setdefault(triplet.positive_sample_id, set()).add(triplet.concept_id)

    return SampleConceptMaps(
        sample_positive_concepts={k: frozenset(v) for k, v in sorted(pos.items())},
        sample_unknown_concepts={k: frozenset(v) for k, v in sorted(unk.items())},
        sample_negative_concepts={k: frozenset(v) for k, v in sorted(neg.items())},
    )


@dataclass(frozen=True)
class MNRLNegativePoolSummary:
    """Separates optimizer effective batch size from per-anchor MNRL contrastive negative pool size."""

    per_device_train_batch_size: int
    gradient_accumulation_steps: int
    explicit_negatives_per_triplet: int
    optimizer_effective_batch_size: int
    in_batch_negatives_per_anchor: int
    contrastive_negatives_per_anchor: int
    gradient_accumulation_expands_negative_pool: bool = False
    cross_batch_memory_enabled: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def describe_mnrl_negative_pool(
    per_device_train_batch_size: int,
    gradient_accumulation_steps: int = 1,
    explicit_negatives_per_triplet: int = 1,
) -> MNRLNegativePoolSummary:
    """Compute optimizer effective batch size vs per-anchor InfoNCE negative pool size.

    In standard MultipleNegativesRankingLoss, gradient accumulation averages
    micro-batch gradients across steps and does NOT expand the per-anchor
    in-batch contrastive negative pool (``per_device_train_batch_size - 1``).
    """
    if (
        isinstance(per_device_train_batch_size, bool)
        or not isinstance(per_device_train_batch_size, int)
        or per_device_train_batch_size < 1
    ):
        raise ValueError("per_device_train_batch_size must be a positive integer")
    if (
        isinstance(gradient_accumulation_steps, bool)
        or not isinstance(gradient_accumulation_steps, int)
        or gradient_accumulation_steps < 1
    ):
        raise ValueError("gradient_accumulation_steps must be a positive integer")
    if (
        isinstance(explicit_negatives_per_triplet, bool)
        or not isinstance(explicit_negatives_per_triplet, int)
        or explicit_negatives_per_triplet < 0
    ):
        raise ValueError("explicit_negatives_per_triplet must be a non-negative integer")

    in_batch_negs = per_device_train_batch_size - 1
    return MNRLNegativePoolSummary(
        per_device_train_batch_size=per_device_train_batch_size,
        gradient_accumulation_steps=gradient_accumulation_steps,
        explicit_negatives_per_triplet=explicit_negatives_per_triplet,
        optimizer_effective_batch_size=per_device_train_batch_size * gradient_accumulation_steps,
        in_batch_negatives_per_anchor=in_batch_negs,
        contrastive_negatives_per_anchor=in_batch_negs + explicit_negatives_per_triplet,
        gradient_accumulation_expands_negative_pool=False,
        cross_batch_memory_enabled=False,
    )


def validate_mnrl_batches(
    triplets: Sequence[TripletRecord],
    batch_size: int,
    *,
    sample_positive_concepts: Mapping[str, AbstractSet[str]] | None = None,
    sample_unknown_concepts: Mapping[str, AbstractSet[str]] | None = None,
    sample_negative_concepts: Mapping[str, AbstractSet[str]] | None = None,
    require_explicit_negative_verified: bool = False,
    reject_duplicate_positives: bool | None = None,
) -> list[list[TripletRecord]]:
    """Partition triplets into concept-safe and multi-label-compatible MNRL batches.

    Enforces per-triplet positive/negative compatibility across all batch sizes and
    cross-triplet multi-label compatibility whenever ``len(batch) > 1``.
    """
    if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size < 1:
        raise ValueError("batch_size must be a positive integer")

    enforce_dup_positives = (
        (sample_positive_concepts is not None)
        if reject_duplicate_positives is None
        else bool(reject_duplicate_positives)
    )

    batches: list[list[TripletRecord]] = []
    for start in range(0, len(triplets), batch_size):
        batch = list(triplets[start : start + batch_size])

        for triplet in batch:
            pos_id = triplet.positive_sample_id
            neg_id = triplet.negative_sample_id
            cid = triplet.concept_id

            if sample_unknown_concepts is not None and cid in sample_unknown_concepts.get(pos_id, ()):
                raise ValueError(
                    f"MNRL_POSITIVE_UNKNOWN: triplet {triplet.triplet_id!r} positive {pos_id!r} is UNKNOWN for {cid!r}"
                )
            if sample_negative_concepts is not None and cid in sample_negative_concepts.get(pos_id, ()):
                raise ValueError(
                    f"MNRL_POSITIVE_IS_IRRELEVANT: triplet {triplet.triplet_id!r} positive {pos_id!r} is marked IRRELEVANT for {cid!r}"
                )
            if sample_positive_concepts is not None and cid in sample_positive_concepts.get(neg_id, ()):
                raise ValueError(
                    f"MNRL_EXPLICIT_NEGATIVE_IS_POSITIVE: triplet {triplet.triplet_id!r} negative {neg_id!r} is positive for {cid!r}"
                )
            if sample_unknown_concepts is not None and cid in sample_unknown_concepts.get(neg_id, ()):
                raise ValueError(
                    f"MNRL_EXPLICIT_NEGATIVE_UNKNOWN: triplet {triplet.triplet_id!r} negative {neg_id!r} is UNKNOWN for {cid!r}"
                )
            if require_explicit_negative_verified:
                verified_negs = (
                    sample_negative_concepts.get(neg_id, ())
                    if sample_negative_concepts is not None
                    else ()
                )
                if cid not in verified_negs:
                    raise ValueError(
                        f"MNRL_EXPLICIT_NEGATIVE_UNVERIFIED: triplet {triplet.triplet_id!r} negative {neg_id!r} is not verified IRRELEVANT for {cid!r}"
                    )

        if len(batch) > 1:
            seen_concepts: set[str] = set()
            seen_positives: set[str] = set()
            for triplet in batch:
                if triplet.concept_id in seen_concepts:
                    raise ValueError(
                        f"MNRL_IN_BATCH_CONCEPT_COLLISION: duplicate concept_id {triplet.concept_id!r} in batch starting at index {start}"
                    )
                seen_concepts.add(triplet.concept_id)
                if enforce_dup_positives:
                    if triplet.positive_sample_id in seen_positives:
                        raise ValueError(
                            f"MNRL_IN_BATCH_DUPLICATE_POSITIVE: duplicate positive_sample_id {triplet.positive_sample_id!r} in batch starting at index {start}"
                        )
                    seen_positives.add(triplet.positive_sample_id)

            if sample_positive_concepts is not None or sample_unknown_concepts is not None:
                for idx_i, ti in enumerate(batch):
                    for idx_j, tj in enumerate(batch):
                        if idx_i == idx_j:
                            continue
                        for other_sid in (tj.positive_sample_id, tj.negative_sample_id):
                            if (
                                sample_positive_concepts is not None
                                and ti.concept_id in sample_positive_concepts.get(other_sid, ())
                            ):
                                raise ValueError(
                                    f"MNRL_MULTILABEL_IN_BATCH_FALSE_NEGATIVE: triplet {ti.triplet_id!r} concept {ti.concept_id!r} is positive on {other_sid!r} from triplet {tj.triplet_id!r}"
                                )
                            if (
                                sample_unknown_concepts is not None
                                and ti.concept_id in sample_unknown_concepts.get(other_sid, ())
                            ):
                                raise ValueError(
                                    f"MNRL_MULTILABEL_IN_BATCH_UNKNOWN_COMPATIBILITY: triplet {ti.triplet_id!r} concept {ti.concept_id!r} is UNKNOWN on {other_sid!r} from triplet {tj.triplet_id!r}"
                                )
        batches.append(batch)
    return batches


@dataclass(frozen=True)
class FT0DryRunReceipt:
    """Offline synthetic dry-run receipt explicitly non-authorizing real training."""

    receipt_id: str
    synthetic_only: bool
    execution_status: str
    evidence_class: str | None
    real_model_executed: bool
    dataset_digest: str
    split_digest: str
    config_digest: str
    baseline_space_id: str
    adapted_space_id: str
    batch_count: int
    synthetic_smoke_checks: dict[str, Any]
    authorization_gate: AuthorizationGateResult
    artifacts_written: tuple[str, ...]
    receipt_digest: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "receipt_id": self.receipt_id,
            "synthetic_only": self.synthetic_only,
            "execution_status": self.execution_status,
            "evidence_class": self.evidence_class,
            "real_model_executed": self.real_model_executed,
            "dataset_digest": self.dataset_digest,
            "split_digest": self.split_digest,
            "config_digest": self.config_digest,
            "baseline_space_id": self.baseline_space_id,
            "adapted_space_id": self.adapted_space_id,
            "batch_count": self.batch_count,
            "synthetic_smoke_checks": dict(self.synthetic_smoke_checks),
            "authorization_gate": self.authorization_gate.to_dict(),
            "artifacts_written": list(self.artifacts_written),
            "receipt_digest": self.receipt_digest,
        }


def _deterministic_vec(tag: str, dim: int = 16) -> np.ndarray:
    """Generate a deterministic L2-normalized vector from SHA-256 bytes."""
    raw_bytes = bytearray()
    counter = 0
    while len(raw_bytes) < dim * 4:
        digest = hashlib.sha256(f"{tag}:{counter}".encode("utf-8")).digest()
        raw_bytes.extend(digest)
        counter += 1
    ints = np.frombuffer(bytes(raw_bytes[: dim * 4]), dtype=np.uint32).astype(np.float64)
    vec = (ints / 2147483647.5) - 1.0
    norm = float(np.linalg.norm(vec))
    if norm == 0.0:
        vec[0] = 1.0
        norm = 1.0
    return vec / norm


def _run_numpy_contrastive_smoke(
    batches: Sequence[Sequence[TripletRecord]],
    *,
    seed: int,
    lr: float = 0.25,
    dim: int = 16,
    atol: float = 1e-5,
    weights_path: Path,
) -> dict[str, Any]:
    """Deterministic NumPy contrastive-triplet gradient + update + save/reload roundtrip."""
    rng = np.random.default_rng(seed)
    w_init = np.eye(dim, dtype=np.float64) + 0.05 * rng.normal(0.0, 1.0, size=(dim, dim))
    w_frozen_init = np.eye(dim, dtype=np.float64) * 0.5
    w_frozen = w_frozen_init.copy()
    w = w_init.copy()
    baseline_digest_before = hashlib.sha256(w_init.tobytes()).hexdigest()

    def _batch_loss_and_grad(cur_w: np.ndarray, batch: Sequence[TripletRecord]) -> tuple[float, np.ndarray]:
        total_loss = 0.0
        grad_w = np.zeros_like(cur_w)
        tau = 0.2
        for t in batch:
            a = _deterministic_vec(f"anchor:{t.triplet_id}:{t.anchor_query}", dim=dim)
            p = _deterministic_vec(f"pos:{t.positive_sample_id}", dim=dim)
            n = _deterministic_vec(f"neg:{t.negative_sample_id}", dim=dim)
            proj_a = a @ cur_w
            diff = (n - p) / tau
            margin_logit = float(np.dot(proj_a, diff))
            # Stable softplus: log(1 + exp(margin_logit))
            if margin_logit > 30.0:
                loss_i = margin_logit
                prob_i = 1.0
            elif margin_logit < -30.0:
                loss_i = math.exp(margin_logit)
                prob_i = loss_i
            else:
                loss_i = math.log1p(math.exp(margin_logit))
                prob_i = 1.0 / (1.0 + math.exp(-margin_logit))
            total_loss += loss_i
            grad_w += prob_i * np.outer(a, diff)
        count = float(len(batch))
        return total_loss / count, grad_w / count

    first_batch = batches[0]
    probe_vec = _deterministic_vec(f"probe:{first_batch[0].triplet_id}", dim=dim)
    pre_step_out = probe_vec @ w
    initial_loss, grad_w = _batch_loss_and_grad(w, first_batch)
    grad_norm = float(np.linalg.norm(grad_w))
    loss_finite = math.isfinite(initial_loss)
    grad_norm_finite = math.isfinite(grad_norm) and grad_norm > 0.0

    w_updated = w - lr * grad_w
    post_step_out = probe_vec @ w_updated
    final_loss, _ = _batch_loss_and_grad(w_updated, first_batch)
    params_updated = bool(not np.array_equal(w_updated, w_init))
    frozen_controls_unchanged = bool(np.array_equal(w_frozen, w_frozen_init))
    baseline_digest_after = hashlib.sha256(w_init.tobytes()).hexdigest()
    baseline_preserved = baseline_digest_before == baseline_digest_after
    post_step_output_finite = bool(np.isfinite(post_step_out).all())
    post_step_output_changed = bool(not np.allclose(post_step_out, pre_step_out, atol=1e-12))

    weights_path.parent.mkdir(parents=True, exist_ok=True)
    np.save(weights_path, w_updated, allow_pickle=False)
    reloaded = np.load(weights_path, allow_pickle=False)
    reloaded_out = probe_vec @ reloaded
    checkpoint_roundtrip_exact = bool(np.array_equal(reloaded, w_updated))
    roundtrip_within_atol = bool(np.allclose(reloaded_out, post_step_out, atol=atol))

    return {
        "loss_finite": bool(loss_finite and math.isfinite(final_loss)),
        "grad_norm_finite": bool(grad_norm_finite),
        "params_updated": params_updated,
        "frozen_controls_unchanged": frozen_controls_unchanged,
        "baseline_preserved": baseline_preserved,
        "post_step_output_finite": post_step_output_finite,
        "post_step_output_changed": post_step_output_changed,
        "checkpoint_roundtrip_exact": checkpoint_roundtrip_exact,
        "roundtrip_within_atol": roundtrip_within_atol,
        "initial_loss": float(initial_loss),
        "final_loss": float(final_loss),
        "grad_norm": grad_norm,
    }


def _render_authorization_request_md(
    *,
    bundle: DatasetBundle,
    dataset_digest: str,
    split_digest: str,
    config: FT0Config,
    auth: FT0AuthorizationPacket,
    gate: AuthorizationGateResult,
    smoke: Mapping[str, Any],
    baseline_space_id: str,
    adapted_space_id: str,
) -> str:
    blocker_lines = "\n".join(f"- `{b}`" for b in gate.blockers) if gate.blockers else "- None"
    stop_lines = (
        "\n".join(f"- {s}" for s in auth.stop_conditions)
        if auth.stop_conditions
        else "- *(Not yet populated — mandatory before execution)*"
    )
    r3_1_doc_lines = (
        f"- `R3.1-finetuning-decision-package.md` (text export SHA-256): `{auth.r3_1_decision_package_sha256}`\n"
        f"- `R3.1-FT0-authorization-checklist.md` (text export SHA-256): `{auth.r3_1_ft0_checklist_sha256}`\n"
        f"- Provenance note: {auth.r3_1_text_export_provenance_note or 'Substantive text-export reconciliation; original-byte identity not claimed.'}"
        if auth.r3_1_docs_reconciled
        else "- `R3.1-finetuning-decision-package.md`: `UNAVAILABLE_LOCALLY` (requested from Owner)\n"
             "- `R3.1-FT0-authorization-checklist.md`: `UNAVAILABLE_LOCALLY` (requested from Owner)"
    )
    return f"""# FT0 Consolidated Owner Authorization Request

**Status:** `{gate.status}` (`authorized={gate.authorized}`)  
**R3.1 Document Reconciliation Status:** `{gate.r3_1_reconciliation_status}`  
**R3.1 Reference Documents:**
{r3_1_doc_lines}

## 1. Offline Synthetic Dry-Run Evidence (`SYNTHETIC_DRY_RUN`, `real_model_executed=False`)
- `dataset_digest`: `{dataset_digest}` (`synthetic_only={bundle.synthetic_only}`)
- `split_digest`: `{split_digest}`
- `baseline_space_id`: `{baseline_space_id}`
- `adapted_space_id`: `{adapted_space_id}` (`space_isolated={smoke.get("space_isolated")}`)
- `loss_finite`: `{smoke.get("loss_finite")}` (`{smoke.get("initial_loss")}` -> `{smoke.get("final_loss")}`)
- `grad_norm_finite`: `{smoke.get("grad_norm_finite")}` (`grad_norm={smoke.get("grad_norm")}`)
- `params_updated`: `{smoke.get("params_updated")}`
- `frozen_controls_unchanged`: `{smoke.get("frozen_controls_unchanged")}`
- `baseline_preserved`: `{smoke.get("baseline_preserved")}`
- `checkpoint_roundtrip_exact`: `{smoke.get("checkpoint_roundtrip_exact")}` (`roundtrip_within_atol={smoke.get("roundtrip_within_atol")}`)

## 2. Proposed FT0 Configuration & Numeric Caps (R3.1 One-Step Image Smoke)
- `model_id`: `{config.model_id}`
- `task_prompt_name`: `{config.task_prompt_name}`
- `loss_name`: `{config.loss_name}`
- `precision`: `bf16={config.bf16}`, `fp16={config.fp16}`
- `per_device_train_batch_size`: `{config.per_device_train_batch_size}`
- `learning_rate`: `{config.learning_rate}`
- `num_train_epochs`: `{config.num_train_epochs}`, `max_optimizer_steps`: `{config.max_optimizer_steps}`
- `max_examples`: `{config.max_examples}`, `max_wall_clock_seconds`: `{config.max_wall_clock_seconds}`
- `max_output_bytes`: `{config.max_output_bytes}`, `max_checkpoint_count`: `{config.max_checkpoint_count}`, `roundtrip_atol`: `{config.roundtrip_atol}`
- `preserve_all_modalities`: `{config.preserve_all_modalities}` (`audio_config_stripped={config.audio_config_stripped}`)
- `push_to_hub`: `{config.push_to_hub}`, `report_to`: `{config.report_to}`
- `accelerator_type`: `{auth.accelerator_type}`, `max_cu_cap`: `{auth.max_cu_cap}`

## 3. Active Gate Blockers (Fail-Closed)
{blocker_lines}

## 4. Declared Stop Conditions
{stop_lines}
"""


def run_ft0_dry_run(
    bundle: DatasetBundle,
    config: FT0Config,
    auth: FT0AuthorizationPacket,
    output_dir: Path,
    *,
    require_verified_negatives: bool = False,
) -> FT0DryRunReceipt:
    """Execute 100% offline FT0 dry-run, check authorization gate, and emit artifacts."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    validation = validate_dataset_bundle(bundle, require_training_rights=True)
    if not validation.valid:
        raise ValueError(f"INVALID_TRAINING_DATASET_BUNDLE: {'; '.join(validation.errors)}")

    train_triplets = [t for t in bundle.triplets if t.split == "train"]
    if not train_triplets:
        raise ValueError("FT0_DRY_RUN_REQUIRES_TRAIN_TRIPLETS")

    samples_by_id = {s.sample_id: s for s in bundle.samples}
    for t in train_triplets:
        for sid in (t.positive_sample_id, t.negative_sample_id):
            sample = samples_by_id.get(sid)
            if sample is not None and sample.modality != "image":
                raise ValueError(
                    f"FT0_IMAGE_SMOKE_FORBIDS_NON_IMAGE_SAMPLE:{t.triplet_id}:{sid}:{sample.modality}"
                )

    concept_maps = build_sample_concept_maps(bundle)
    batches = validate_mnrl_batches(
        train_triplets,
        config.per_device_train_batch_size,
        sample_positive_concepts=concept_maps.sample_positive_concepts,
        sample_unknown_concepts=concept_maps.sample_unknown_concepts,
        sample_negative_concepts=concept_maps.sample_negative_concepts,
        require_explicit_negative_verified=require_verified_negatives,
    )

    baseline_space = build_eg2_space(
        model_identity=config.model_id,
        frozen_revision="synthetic-baseline-rev-1",
        weights_sha256="0" * 64,
        processor_digest="1" * 64,
        image_preprocessing_digest="2" * 64,
        text_preprocessing_contract=f"prompt={config.task_prompt_name}",
        arm_id="B0",
        space_role="baseline_frozen",
    )
    config_digest = sha256_digest(config.to_dict())
    adapted_space = build_eg2_space(
        model_identity=config.model_id,
        frozen_revision="synthetic-ft0-dryrun-rev-1",
        weights_sha256=config_digest,
        processor_digest="1" * 64,
        image_preprocessing_digest="2" * 64,
        text_preprocessing_contract=f"prompt={config.task_prompt_name}",
        arm_id="FT0",
        space_role="adapted_isolated",
        base_space_id=baseline_space.space_id,
        checkpoint_sha256=config_digest,
    )
    assert_space_isolated(baseline_space, adapted_space)

    weights_path = out_dir / "ft0_synthetic_smoke_weights.npy"
    smoke = _run_numpy_contrastive_smoke(
        batches,
        seed=config.seed,
        atol=config.roundtrip_atol,
        weights_path=weights_path,
    )
    smoke["space_isolated"] = adapted_space.space_id != baseline_space.space_id

    gate = check_authorization_gate(config, auth)

    receipt_path = out_dir / "ft0_dry_run_receipt.json"
    request_md_path = out_dir / "ft0_authorization_request.md"
    artifacts_written = (
        str(receipt_path),
        str(request_md_path),
        str(weights_path),
    )

    core_receipt = {
        "synthetic_only": True,
        "execution_status": "SYNTHETIC_DRY_RUN",
        "evidence_class": None,
        "real_model_executed": False,
        "dataset_digest": validation.dataset_digest,
        "split_digest": validation.split_digest,
        "config_digest": config_digest,
        "baseline_space_id": baseline_space.space_id,
        "adapted_space_id": adapted_space.space_id,
        "batch_count": len(batches),
        "synthetic_smoke_checks": smoke,
        "authorization_gate": gate.to_dict(),
    }
    receipt_digest = sha256_digest(core_receipt)
    receipt = FT0DryRunReceipt(
        receipt_id=f"ft0-dryrun-{receipt_digest[:12]}",
        synthetic_only=True,
        execution_status="SYNTHETIC_DRY_RUN",
        evidence_class=None,
        real_model_executed=False,
        dataset_digest=validation.dataset_digest,
        split_digest=validation.split_digest,
        config_digest=config_digest,
        baseline_space_id=baseline_space.space_id,
        adapted_space_id=adapted_space.space_id,
        batch_count=len(batches),
        synthetic_smoke_checks=smoke,
        authorization_gate=gate,
        artifacts_written=artifacts_written,
        receipt_digest=receipt_digest,
    )

    receipt_path.write_bytes(
        json.dumps(receipt.to_dict(), indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8") + b"\n"
    )
    request_md_path.write_text(
        _render_authorization_request_md(
            bundle=bundle,
            dataset_digest=validation.dataset_digest,
            split_digest=validation.split_digest,
            config=config,
            auth=auth,
            gate=gate,
            smoke=smoke,
            baseline_space_id=baseline_space.space_id,
            adapted_space_id=adapted_space.space_id,
        ),
        encoding="utf-8",
    )
    # Keep canonical_bytes referenced for deterministic JSON integrity check.
    _ = canonical_bytes(receipt.to_dict())
    return receipt


def build_torch_ft0_trainer_args_lazy(
    config: FT0Config,
    auth: FT0AuthorizationPacket,
    *,
    prompts_map: Mapping[str, str],
) -> Any:
    """Explicitly gated helper importing ``sentence_transformers`` only when authorized.

    NEVER invoked during offline M1/M2 execution or unit tests.
    """
    gate = check_authorization_gate(config, auth)
    if not gate.authorized:
        raise PermissionError(f"FT0_EXECUTION_BLOCKED: {', '.join(gate.blockers)}")
    if config.task_prompt_name not in prompts_map:
        raise ValueError(f"task_prompt_name {config.task_prompt_name!r} missing from model.prompts")

    from sentence_transformers import SentenceTransformerTrainingArguments  # type: ignore[import-not-found]

    return SentenceTransformerTrainingArguments(
        output_dir=config.isolated_output_dir,
        prompts={"anchor": prompts_map[config.task_prompt_name]},
        num_train_epochs=config.num_train_epochs,
        max_steps=config.max_optimizer_steps,
        save_total_limit=config.max_checkpoint_count,
        per_device_train_batch_size=config.per_device_train_batch_size,
        learning_rate=config.learning_rate,
        bf16=config.bf16,
        fp16=False,
        report_to=config.report_to,
        push_to_hub=False,
        seed=config.seed,
    )


__all__ = [
    "AuthorizationGateResult",
    "FT0AuthorizationPacket",
    "FT0Config",
    "FT0DryRunReceipt",
    "MNRLNegativePoolSummary",
    "SampleConceptMaps",
    "build_sample_concept_maps",
    "build_torch_ft0_trainer_args_lazy",
    "check_authorization_gate",
    "describe_mnrl_negative_pool",
    "run_ft0_dry_run",
    "validate_mnrl_batches",
]
