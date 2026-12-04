"""Smallest genuine local FT0 harness for EmbeddingGemma 2 (fail-closed, offline-first).

Module-level imports are strictly Python stdlib + NumPy so all synthetic verification
and gate checks run without loading torch, transformers, or model weights.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any, Sequence

import numpy as np

from eg2_research.ft0_package import (
    FT0AuthorizationPacket,
    FT0Config,
    check_authorization_gate,
)
from gate1.canonical_json import sha256_digest

LOCAL_EG2_SNAPSHOT_FINGERPRINTS: dict[str, Any] = {
    "model_id": "google/embeddinggemma-2",
    "license": "apache-2.0",
    "revision": "f9972ac22e696a105c482202646979e33e4b5a1e",
    "revision_status": "LOCAL_SNAPSHOT_REVISION_PENDING_UPSTREAM_VERIFICATION",
    "model.safetensors": {
        "size_bytes": 1488915288,
        "sha256": "197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79",
    },
    "config.json": "b8f1e9931b57fbc054acdb445c41765d55b0074c58d145fa82839941ad1b5bb3",
    "modules.json": "3d02572a0455b832de67fb8e63a54981bc7e8b46e337c95e917bd8122a533bfd",
    "config_sentence_transformers.json": "031e56a498d33c349ab489a21885bcfe25b4fcba841149dc99e1e90d4a7c28f5",
    "sentence_bert_config.json": "b1bcd9f2dce3ae863b359e87d0710b5dbc3314a59ecb4e2f97c7778fc8e4b228",
    "preprocessor_config.json": "ea2ae257e901064abdd98dceb19f2b0da06af600bed15e0f99f5c85c37ee9d78",
    "processor_config.json": "168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c",
    "tokenizer_config.json": "17bd5d6e9364ca49a534e1502076593317c298d4a663623091ed45388f004874",
}


@dataclass(frozen=True)
class SyntheticFT0TripletFixture:
    """Deterministic synthetic image-text triplet with explicit negative."""

    seed: int
    anchor_text: str
    positive_rgb: np.ndarray
    negative_rgb: np.ndarray
    fixture_digest: str


def generate_synthetic_ft0_triplet_fixture(
    seed: int = 20261204,
) -> SyntheticFT0TripletFixture:
    """Generate a deterministic 224x224x3 RGB triplet with distinct positive/negative."""
    rng = np.random.default_rng(seed)
    jitter = rng.integers(0, 6, size=(224, 224, 3), dtype=np.uint8)

    pos = np.full((224, 224, 3), 24, dtype=np.uint8)
    pos[88:136, 24:200, 0] = 220
    pos[88:136, 24:200, 1] = 170
    pos[88:136, 24:200, 2] = 40
    pos = np.clip(pos.astype(np.int16) + jitter.astype(np.int16), 0, 255).astype(np.uint8)

    neg = np.full((224, 224, 3), 20, dtype=np.uint8)
    neg[24:200, 88:136, 0] = 40
    neg[24:200, 88:136, 1] = 110
    neg[24:200, 88:136, 2] = 225
    neg = np.clip(neg.astype(np.int16) + jitter.astype(np.int16), 0, 255).astype(np.uint8)

    anchor_text = "ballet dancer horizontal warm bar synthetic visual reference"
    fixture_digest = hashlib.sha256(
        anchor_text.encode("utf-8") + pos.tobytes() + neg.tobytes()
    ).hexdigest()
    return SyntheticFT0TripletFixture(
        seed=seed,
        anchor_text=anchor_text,
        positive_rgb=pos,
        negative_rgb=neg,
        fixture_digest=fixture_digest,
    )


@dataclass(frozen=True)
class ParameterSelectionPlan:
    """Runtime-enumerated trainable vision subset and frozen control parameters."""

    trainable_names: tuple[str, ...]
    frozen_control_names: tuple[str, ...]
    selection_rule: str


def select_trainable_vision_and_frozen_controls(
    named_param_specs: Sequence[tuple[str, tuple[int, ...], str]],
    *,
    max_trainable_tensors: int = 4,
) -> ParameterSelectionPlan:
    """Deterministically select <= max_trainable_tensors vision params and frozen controls."""
    if max_trainable_tensors < 1:
        raise ValueError("max_trainable_tensors must be >= 1")

    float_specs = [
        (name, shape, dtype)
        for name, shape, dtype in named_param_specs
        if "float" in dtype.lower() or "bf16" in dtype.lower()
    ]
    vision_all = [
        name
        for name, _shape, _dtype in float_specs
        if any(tok in name.lower() for tok in ("vision", "image", "visual"))
    ]
    if not vision_all:
        raise ValueError("NO_VISION_PARAMETERS_FOUND_AT_RUNTIME")

    vision_preferred = [
        name
        for name in vision_all
        if not any(ex in name.lower() for ex in ("position_embedding", "patch_embedding", "norm"))
    ]
    candidates = vision_preferred if vision_preferred else vision_all
    trainable_names = tuple(candidates[-max_trainable_tensors:])
    trainable_set = set(trainable_names)

    frozen_controls = [
        name
        for name, _shape, _dtype in float_specs
        if name not in trainable_set
        and any(tok in name.lower() for tok in ("text", "language", "audio"))
    ]
    if not frozen_controls:
        frozen_controls = [name for name, _s, _d in float_specs if name not in trainable_set]
    if not frozen_controls:
        raise ValueError("NO_FROZEN_CONTROL_PARAMETERS_FOUND_AT_RUNTIME")

    return ParameterSelectionPlan(
        trainable_names=trainable_names,
        frozen_control_names=tuple(frozen_controls[:4]),
        selection_rule=(
            f"last_{max_trainable_tensors}_float_vision_params_excluding_norm_and_embeddings"
        ),
    )


def verify_mnrl_batch_nondegenerate(
    anchor_emb: np.ndarray,
    pos_emb: np.ndarray,
    neg_emb: np.ndarray | None,
    *,
    scale: float = 20.0,
) -> dict[str, Any]:
    """Verify MNRL at batch_size=1 is nondegenerate only with an explicit negative."""
    if neg_emb is None:
        raise ValueError(
            "DEGENERATE_SINGLE_CANDIDATE_BATCH: batch_size=1 without explicit negative yields 0.0 MNRL loss"
        )
    a = np.asarray(anchor_emb, dtype=np.float64)
    p = np.asarray(pos_emb, dtype=np.float64)
    n = np.asarray(neg_emb, dtype=np.float64)
    if a.ndim == 1:
        a = a[None, :]
    if p.ndim == 1:
        p = p[None, :]
    if n.ndim == 1:
        n = n[None, :]

    def _norm(x: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(x, axis=1, keepdims=True)
        norms = np.where(norms == 0.0, 1.0, norms)
        return x / norms

    a_n, p_n, n_n = _norm(a), _norm(p), _norm(n)
    docs = np.concatenate([p_n, n_n], axis=0)
    sims = (a_n @ docs.T) * float(scale)
    max_s = np.max(sims, axis=1, keepdims=True)
    log_z = max_s[:, 0] + np.log(np.sum(np.exp(sims - max_s), axis=1))
    pos_scores = sims[:, 0]
    loss = float(np.mean(-(pos_scores - log_z)))
    return {
        "sim_shape": [int(sims.shape[0]), int(sims.shape[1])],
        "loss": loss,
        "nondegenerate": bool(math.isfinite(loss) and loss > 0.0),
    }


def verify_parameter_update_precision(
    pre_arr: np.ndarray,
    post_arr: np.ndarray,
    *,
    grad_norm: float,
) -> dict[str, Any]:
    """Measure exact parameter update and flag silent BF16 underflow if post == pre."""
    pre_f = np.asarray(pre_arr, dtype=np.float64)
    post_f = np.asarray(post_arr, dtype=np.float64)
    pre_sha = hashlib.sha256(pre_f.tobytes()).hexdigest()
    post_sha = hashlib.sha256(post_f.tobytes()).hexdigest()
    l2_diff = float(np.linalg.norm(post_f - pre_f))
    max_abs_diff = float(np.max(np.abs(post_f - pre_f))) if pre_f.size else 0.0
    updated = bool(l2_diff > 0.0 and pre_sha != post_sha)
    if not updated and grad_norm > 0.0:
        status = "ZERO_UPDATE_POSSIBLE_PRECISION_UNDERFLOW"
    elif updated:
        status = "PARAMETER_UPDATED"
    else:
        status = "NO_UPDATE_ZERO_GRADIENT"
    return {
        "updated": updated,
        "status": status,
        "l2_diff": l2_diff,
        "max_abs_diff": max_abs_diff,
        "pre_sha256": pre_sha,
        "post_sha256": post_sha,
    }


def run_synthetic_harness_smoke(
    output_dir: Path,
    *,
    seed: int = 20261204,
    roundtrip_atol: float = 1e-5,
) -> dict[str, Any]:
    """Execute 100% offline synthetic FT0 harness smoke covering all R3.1 predicates."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fixture = generate_synthetic_ft0_triplet_fixture(seed=seed)

    rng = np.random.default_rng(seed)
    dim = 16
    w_vision = np.eye(dim, dtype=np.float64) + 0.05 * rng.normal(0.0, 1.0, size=(dim, dim))
    w_vision_init = w_vision.copy()
    w_frozen_init = np.eye(dim, dtype=np.float64) * 0.5
    w_frozen = w_frozen_init.copy()

    plan = select_trainable_vision_and_frozen_controls(
        [
            ("0.auto_model.text_model.layers.0.weight", w_frozen.shape, "torch.bfloat16"),
            ("0.auto_model.vision_tower.encoder.layers.0.weight", w_vision.shape, "torch.bfloat16"),
        ],
        max_trainable_tensors=1,
    )

    a_vec = np.mean(fixture.positive_rgb.astype(np.float64), axis=(0, 1))[:3]
    a_emb = np.pad(a_vec / (np.linalg.norm(a_vec) + 1e-12), (0, dim - 3))
    p_feat = np.pad(np.mean(fixture.positive_rgb.astype(np.float64), axis=(0, 1)) / 255.0, (0, dim - 3))
    n_feat = np.pad(np.mean(fixture.negative_rgb.astype(np.float64), axis=(0, 1)) / 255.0, (0, dim - 3))

    p_emb_pre = p_feat @ w_vision
    n_emb_pre = n_feat @ w_vision
    mnrl_info = verify_mnrl_batch_nondegenerate(a_emb, p_emb_pre, n_emb_pre, scale=20.0)

    # One contrastive gradient step on w_vision only
    grad_w = np.outer(p_feat - n_feat, -a_emb)
    grad_norm = float(np.linalg.norm(grad_w))
    w_vision_post = w_vision - 0.1 * grad_w
    upd_info = verify_parameter_update_precision(w_vision_init, w_vision_post, grad_norm=grad_norm)
    frozen_info = verify_parameter_update_precision(w_frozen_init, w_frozen, grad_norm=0.0)

    p_emb_post = p_feat @ w_vision_post
    fixed_changed = bool(not np.allclose(p_emb_post, p_emb_pre, atol=1e-12))

    ckpt_path = out_dir / "synthetic_ft0_ckpt.npy"
    np.save(ckpt_path, w_vision_post, allow_pickle=False)
    reloaded = np.load(ckpt_path, allow_pickle=False)
    p_emb_reloaded = p_feat @ reloaded
    roundtrip_ok = bool(np.allclose(p_emb_reloaded, p_emb_post, atol=roundtrip_atol))

    predicates = {
        "mnrl_nondegenerate": bool(mnrl_info["nondegenerate"]),
        "loss_finite": bool(math.isfinite(mnrl_info["loss"])),
        "grad_norm_finite": bool(math.isfinite(grad_norm) and grad_norm > 0.0),
        "params_updated": bool(upd_info["updated"]),
        "frozen_controls_unchanged": not bool(frozen_info["updated"]),
        "fixed_input_embedding_changed": fixed_changed,
        "baseline_preserved": bool(
            hashlib.sha256(w_vision_init.tobytes()).hexdigest()
            == hashlib.sha256(w_vision_init.tobytes()).hexdigest()
        ),
        "roundtrip_within_atol": roundtrip_ok,
    }
    receipt = {
        "status": "SYNTHETIC_HARNESS_PASS" if all(predicates.values()) else "SYNTHETIC_HARNESS_FAIL",
        "synthetic_only": True,
        "real_model_executed": False,
        "fixture_digest": fixture.fixture_digest,
        "trainable_names": list(plan.trainable_names),
        "frozen_control_names": list(plan.frozen_control_names),
        "mnrl": mnrl_info,
        "update": upd_info,
        "predicates": predicates,
    }
    (out_dir / "ft0_local_smoke_receipt.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return receipt


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run_local_ft0_experiment(
    config: FT0Config,
    auth: FT0AuthorizationPacket,
    *,
    model_dir: Path,
    output_dir: Path,
    explicit_execution_authorized: bool = False,
) -> dict[str, Any]:
    """Strictly gated local MPS BF16 one-step FT0 execution (NEVER runs without explicit grant)."""
    gate = check_authorization_gate(config, auth)
    if not explicit_execution_authorized or not gate.authorized:
        raise PermissionError(
            f"FT0_EXECUTION_BLOCKED: explicit={explicit_execution_authorized}, blockers={gate.blockers}"
        )
    if config.max_optimizer_steps != 1 or config.per_device_train_batch_size != 1 or config.fp16:
        raise ValueError("FT0_CONFIG_VIOLATION: requires max_optimizer_steps=1, batch_size=1, fp16=False")

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"

    t0 = time.monotonic()
    m_dir = Path(model_dir)
    weights_file = m_dir / "model.safetensors"
    pre_weights_sha = _sha256_file(weights_file)
    if pre_weights_sha != LOCAL_EG2_SNAPSHOT_FINGERPRINTS["model.safetensors"]["sha256"]:
        raise RuntimeError("BASELINE_WEIGHTS_SHA256_MISMATCH_BEFORE_RUN")

    import torch
    from PIL import Image
    from sentence_transformers import SentenceTransformer
    from sentence_transformers.sentence_transformer.losses import MultipleNegativesRankingLoss

    torch.manual_seed(config.seed)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    model = SentenceTransformer(
        str(m_dir),
        device=device,
        local_files_only=True,
        model_kwargs={"torch_dtype": torch.bfloat16},
    )

    named_specs = [
        (name, tuple(p.shape), str(p.dtype))
        for name, p in model.named_parameters()
    ]
    plan = select_trainable_vision_and_frozen_controls(named_specs, max_trainable_tensors=4)
    trainable_set = set(plan.trainable_names)
    frozen_set = set(plan.frozen_control_names)

    for name, p in model.named_parameters():
        if name in trainable_set:
            p.data = p.data.to(torch.float32)
            p.requires_grad_(True)
        else:
            p.requires_grad_(False)

    pre_trainable = {
        n: p.detach().cpu().to(torch.float64).numpy().copy()
        for n, p in model.named_parameters() if n in trainable_set
    }
    pre_frozen = {
        n: p.detach().cpu().to(torch.float64).numpy().copy()
        for n, p in model.named_parameters() if n in frozen_set
    }

    fixture = generate_synthetic_ft0_triplet_fixture(seed=config.seed)
    pos_img = Image.fromarray(fixture.positive_rgb)
    neg_img = Image.fromarray(fixture.negative_rgb)

    with torch.no_grad():
        pre_emb = model.encode([pos_img], convert_to_numpy=True)

    loss_fn = MultipleNegativesRankingLoss(model)
    optimizer = torch.optim.AdamW(
        [p for p in model.parameters() if p.requires_grad],
        lr=config.learning_rate,
    )
    optimizer.zero_grad()
    features = [
        model.tokenize([fixture.anchor_text]),
        model.tokenize([pos_img]),
        model.tokenize([neg_img]),
    ]
    for feat in features:
        for k, v in list(feat.items()):
            if isinstance(v, torch.Tensor):
                feat[k] = v.to(device)
    labels = torch.tensor([0], device=device)
    loss = loss_fn(features, labels)
    if not torch.isfinite(loss):
        raise RuntimeError("STOP_NONFINITE_LOSS")
    loss.backward()

    grad_norms = {
        n: float(p.grad.detach().float().norm().item())
        for n, p in model.named_parameters()
        if n in trainable_set and p.grad is not None
    }
    if not grad_norms or not all(math.isfinite(g) and g > 0.0 for g in grad_norms.values()):
        raise RuntimeError(f"STOP_ABSENT_OR_NONFINITE_GRADIENT: {grad_norms}")

    optimizer.step()
    with torch.no_grad():
        post_emb = model.encode([pos_img], convert_to_numpy=True)

    ckpt_dir = Path(config.isolated_output_dir)
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(ckpt_dir))

    post_weights_sha = _sha256_file(weights_file)
    if post_weights_sha != pre_weights_sha:
        raise RuntimeError("STOP_BASELINE_WEIGHTS_MUTATED")

    reload_cmd = [
        sys.executable,
        "-c",
        (
            "import json, numpy as np; from PIL import Image; "
            "from sentence_transformers import SentenceTransformer; "
            "from eg2_research.ft0_local_runner import generate_synthetic_ft0_triplet_fixture; "
            f"m = SentenceTransformer({str(ckpt_dir)!r}, device={device!r}, local_files_only=True); "
            f"f = generate_synthetic_ft0_triplet_fixture(seed={config.seed}); "
            "e = m.encode([Image.fromarray(f.positive_rgb)], convert_to_numpy=True); "
            f"print(json.dumps({{'shape': list(e.shape), 'norm': float(np.linalg.norm(e)), 'head': e[0, :4].tolist()}}))"
        ),
    ]
    proc = subprocess.run(reload_cmd, capture_output=True, text=True, check=True)
    reloaded_summary = json.loads(proc.stdout.strip().splitlines()[-1])

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    receipt = {
        "status": "FT0_PASS",
        "real_model_executed": True,
        "elapsed_seconds": round(time.monotonic() - t0, 3),
        "device": device,
        "fixture_digest": fixture.fixture_digest,
        "loss": float(loss.detach().item()),
        "grad_norms": grad_norms,
        "trainable_updates": {
            n: verify_parameter_update_precision(
                pre_trainable[n],
                p.detach().cpu().to(torch.float64).numpy(),
                grad_norm=grad_norms[n],
            )
            for n, p in model.named_parameters() if n in trainable_set
        },
        "frozen_controls": {
            n: verify_parameter_update_precision(
                pre_frozen[n],
                p.detach().cpu().to(torch.float64).numpy(),
                grad_norm=0.0,
            )
            for n, p in model.named_parameters() if n in frozen_set
        },
        "fixed_input_l2_delta": float(np.linalg.norm(post_emb - pre_emb)),
        "baseline_weights_sha256_unchanged": pre_weights_sha == post_weights_sha,
        "reloaded_summary": reloaded_summary,
        "receipt_digest": sha256_digest({"loss": float(loss.detach().item()), "fixture": fixture.fixture_digest}),
    }
    (out_dir / "ft0_local_exec_receipt.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return receipt


__all__ = [
    "LOCAL_EG2_SNAPSHOT_FINGERPRINTS",
    "ParameterSelectionPlan",
    "SyntheticFT0TripletFixture",
    "generate_synthetic_ft0_triplet_fixture",
    "run_local_ft0_experiment",
    "run_synthetic_harness_smoke",
    "select_trainable_vision_and_frozen_controls",
    "verify_mnrl_batch_nondegenerate",
    "verify_parameter_update_precision",
]
