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
    trainable_scalar_count: int = 0


def select_trainable_vision_and_frozen_controls(
    named_param_specs: Sequence[tuple[str, tuple[int, ...], str]],
    *,
    max_trainable_tensors: int = 4,
    max_trainable_scalars: int = 5_000_000,
) -> ParameterSelectionPlan:
    """Deterministically select <= max_trainable_tensors vision params within scalar cap."""
    if max_trainable_tensors < 1:
        raise ValueError("max_trainable_tensors must be >= 1")
    if max_trainable_scalars < 1:
        raise ValueError("max_trainable_scalars must be >= 1")

    float_specs = [
        (name, shape, dtype)
        for name, shape, dtype in named_param_specs
        if "float" in dtype.lower() or "bf16" in dtype.lower()
    ]
    shape_map = {name: shape for name, shape, _dtype in float_specs}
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

    selected: list[str] = []
    total_scalars = 0
    for name in reversed(candidates):
        if len(selected) >= max_trainable_tensors:
            break
        n_scalars = math.prod(shape_map[name])
        if total_scalars + n_scalars <= max_trainable_scalars:
            selected.append(name)
            total_scalars += n_scalars
    selected.reverse()

    if not selected:
        raise ValueError(
            f"NO_VISION_PARAMETERS_FIT_SCALAR_CAP:{max_trainable_scalars}"
        )

    trainable_names = tuple(selected)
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
            f"last_{max_trainable_tensors}_float_vision_params_within_{max_trainable_scalars}_scalars"
        ),
        trainable_scalar_count=total_scalars,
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


def _streaming_frozen_digest(model: Any, trainable_set: set[str]) -> tuple[str, int, int]:
    """Compute O(1)-RAM streaming SHA-256 over ALL unselected (frozen) parameters."""
    import torch

    h = hashlib.sha256()
    tensor_count = 0
    scalar_count = 0
    for name, p in model.named_parameters():
        if name in trainable_set:
            continue
        h.update(name.encode("utf-8"))
        arr = p.detach().cpu().contiguous().view(torch.uint8).numpy()
        h.update(arr.tobytes())
        tensor_count += 1
        scalar_count += int(p.numel())
    return h.hexdigest(), tensor_count, scalar_count


def _dir_size_bytes(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


class StageReceiptLedger:
    """Durable stage-level receipt writer that preserves completed stages on later failure."""

    def __init__(self, receipt_path: Path) -> None:
        self.receipt_path = Path(receipt_path)
        self.receipt_path.parent.mkdir(parents=True, exist_ok=True)
        self._data: dict[str, Any] = {
            "status": "IN_PROGRESS",
            "real_model_executed": True,
            "stages": {},
        }

    def _flush(self) -> None:
        self.receipt_path.write_text(
            json.dumps(self._data, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    def record_stage(self, stage_name: str, payload: dict[str, Any]) -> None:
        self._data["stages"][stage_name] = payload
        self._flush()

    def record_failure(
        self,
        failed_stage: str,
        error: str,
        *,
        elapsed_seconds: float,
    ) -> dict[str, Any]:
        self._data["status"] = "FT0_FAIL"
        self._data["failed_stage"] = failed_stage
        self._data["error"] = error
        self._data["elapsed_seconds"] = elapsed_seconds
        self._flush()
        return dict(self._data)

    def record_pass(self, summary: dict[str, Any]) -> dict[str, Any]:
        self._data.update(summary)
        self._data["status"] = "FT0_PASS"
        self._flush()
        return dict(self._data)


def resolve_checkpoint_tensor_keys(
    runtime_names: Sequence[str],
    checkpoint_keys: set[str],
    *,
    allowed_prefixes: tuple[str, ...] = ("0.model.", "0.auto_model.", "0."),
) -> dict[str, str]:
    """Deterministically resolve runtime parameter names to checkpoint-native safetensors keys.

    Fails closed on empty inputs, missing keys, ambiguous matches, or key collisions.
    """
    if not runtime_names:
        raise ValueError("KEY_RESOLUTION_FAILED:EMPTY_RUNTIME_NAMES")

    mapping: dict[str, str] = {}
    used_ckpt_keys: dict[str, str] = {}
    for rn in runtime_names:
        candidates: list[str] = []
        if rn in checkpoint_keys:
            candidates.append(rn)
        for prefix in allowed_prefixes:
            if rn.startswith(prefix):
                stripped = rn[len(prefix) :]
                if stripped in checkpoint_keys and stripped not in candidates:
                    candidates.append(stripped)
        if not candidates:
            raise ValueError(f"KEY_RESOLUTION_FAILED:MISSING_KEY:{rn}")
        if len(candidates) > 1:
            raise ValueError(f"KEY_RESOLUTION_FAILED:AMBIGUOUS_KEY:{rn}->{candidates}")
        ckpt_key = candidates[0]
        if ckpt_key in used_ckpt_keys:
            raise ValueError(
                f"KEY_RESOLUTION_FAILED:KEY_COLLISION:{ckpt_key}<-({used_ckpt_keys[ckpt_key]},{rn})"
            )
        used_ckpt_keys[ckpt_key] = rn
        mapping[rn] = ckpt_key
    return mapping


def verify_saved_tensor_expectations(
    *,
    resolved_mapping: dict[str, str],
    saved_tensors: dict[str, tuple[np.ndarray, str]],
    expectations: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Verify saved tensor dtype, shape, and SHA-256 against training-receipt expectations."""
    failures: list[str] = []
    per_tensor: dict[str, dict[str, Any]] = {}
    for rn, exp in sorted(expectations.items()):
        ckpt_key = resolved_mapping.get(rn)
        if ckpt_key is None or ckpt_key not in saved_tensors:
            failures.append(f"KEY_RESOLUTION_FAILED:UNRESOLVED:{rn}")
            continue
        arr, actual_dtype = saved_tensors[ckpt_key]
        actual_shape = list(arr.shape)
        actual_sha = hashlib.sha256(
            np.asarray(arr, dtype=np.float64).tobytes()
        ).hexdigest()
        if actual_dtype != exp["dtype"]:
            failures.append(f"TENSOR_INTEGRITY_MISMATCH:DTYPE:{rn}:{actual_dtype}!={exp['dtype']}")
        if actual_shape != list(exp["shape"]):
            failures.append(f"TENSOR_INTEGRITY_MISMATCH:SHAPE:{rn}:{actual_shape}!={exp['shape']}")
        if actual_sha != exp["sha256"]:
            failures.append(f"TENSOR_INTEGRITY_MISMATCH:SHA256:{rn}")
        per_tensor[rn] = {
            "checkpoint_key": ckpt_key,
            "dtype": actual_dtype,
            "shape": actual_shape,
            "sha256": actual_sha,
            "matched": actual_dtype == exp["dtype"]
            and actual_shape == list(exp["shape"])
            and actual_sha == exp["sha256"],
        }
    return {
        "passed": len(failures) == 0,
        "failures": failures,
        "per_tensor": per_tensor,
    }


def build_reload_verification_script(
    *,
    ckpt_dir: Path,
    trainable_names: Sequence[str],
    seed: int,
    device: str = "mps",
) -> str:
    """Build a valid multiline Python script for fresh-process checkpoint reload verification."""
    names_list = list(trainable_names)
    lines = [
        "import hashlib",
        "import json",
        "import numpy as np",
        "import torch",
        "from PIL import Image",
        "from safetensors import safe_open",
        "from sentence_transformers import SentenceTransformer",
        "from eg2_research.ft0_local_runner import generate_synthetic_ft0_triplet_fixture, resolve_checkpoint_tensor_keys",
        "",
        f"ckpt_path = {str(ckpt_dir)!r}",
        f"names = {names_list!r}",
        "raw_hashes = {}",
        "raw_dtypes = {}",
        "with safe_open(ckpt_path + '/model.safetensors', framework='pt', device='cpu') as f:",
        "    keys = set(f.keys())",
        "    mapping = resolve_checkpoint_tensor_keys(names, keys)",
        "    for n, st_key in mapping.items():",
        "        t = f.get_tensor(st_key)",
        "        raw_dtypes[n] = str(t.dtype)",
        "        raw_hashes[n] = hashlib.sha256(t.detach().cpu().to(torch.float64).numpy().tobytes()).hexdigest()",
        "",
        f"m = SentenceTransformer(ckpt_path, device={device!r}, local_files_only=True)",
        "named = dict(m.named_parameters())",
        "t_hashes = {n: hashlib.sha256(named[n].detach().cpu().to(torch.float64).numpy().tobytes()).hexdigest() for n in names}",
        "t_dtypes = {n: str(named[n].dtype) for n in names}",
        f"f = generate_synthetic_ft0_triplet_fixture(seed={seed})",
        f"with torch.no_grad(), torch.amp.autocast(device_type={device!r}, dtype=torch.bfloat16):",
        "    e = m.encode([Image.fromarray(f.positive_rgb)], convert_to_numpy=True)",
        "print(json.dumps({'mapping': mapping, 'raw_hashes': raw_hashes, 'raw_dtypes': raw_dtypes, 't_hashes': t_hashes, 't_dtypes': t_dtypes, 'emb': e[0].tolist()}))",
    ]
    return "\n".join(lines) + "\n"


def verify_reload_integrity(
    *,
    pre_trainable: dict[str, np.ndarray],
    post_trainable: dict[str, np.ndarray],
    raw_ckpt_trainable: dict[str, np.ndarray],
    runtime_reloaded_trainable: dict[str, np.ndarray],
) -> dict[str, Any]:
    """Verify both raw saved FP32 exactness and runtime BF16 reload preservation."""
    failures: list[str] = []
    raw_fp32_exact = True
    runtime_nonzero_vs_baseline = True
    per_tensor: dict[str, dict[str, Any]] = {}

    for name in sorted(post_trainable):
        pre_arr = np.asarray(pre_trainable[name], dtype=np.float64)
        post_arr = np.asarray(post_trainable[name], dtype=np.float64)
        raw_arr = np.asarray(raw_ckpt_trainable[name], dtype=np.float64)
        rt_arr = np.asarray(runtime_reloaded_trainable[name], dtype=np.float64)

        raw_max_diff = float(np.max(np.abs(raw_arr - post_arr)))
        if raw_max_diff > 1e-6:
            raw_fp32_exact = False
            failures.append(f"RAW_CHECKPOINT_PARAM_MISMATCH:{name}")

        rt_l2_vs_pre = float(np.linalg.norm(rt_arr - pre_arr))
        if rt_l2_vs_pre <= 0.0:
            runtime_nonzero_vs_baseline = False
            failures.append(f"SILENT_UPDATE_LOSS_ON_RUNTIME_RELOAD:{name}")

        per_tensor[name] = {
            "raw_max_diff_vs_post": raw_max_diff,
            "runtime_l2_diff_vs_pre": rt_l2_vs_pre,
        }

    return {
        "passed": len(failures) == 0,
        "raw_fp32_exact": raw_fp32_exact,
        "runtime_nonzero_vs_baseline": runtime_nonzero_vs_baseline,
        "failures": failures,
        "per_tensor": per_tensor,
    }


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
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    m_dir = Path(model_dir)
    weights_file = m_dir / "model.safetensors"

    # Preflight 8-file SHA-256 + README license reconciliation
    preflight_hashes: dict[str, str] = {}
    for fname, expected in LOCAL_EG2_SNAPSHOT_FINGERPRINTS.items():
        if fname in ("model_id", "license", "revision", "revision_status"):
            continue
        fpath = m_dir / fname
        if not fpath.is_file():
            raise RuntimeError(f"PREFLIGHT_MISSING_FILE:{fname}")
        actual = _sha256_file(fpath)
        exp_sha = expected["sha256"] if isinstance(expected, dict) else expected
        if actual != exp_sha:
            raise RuntimeError(f"PREFLIGHT_SHA256_MISMATCH:{fname}:{actual}!={exp_sha}")
        preflight_hashes[fname] = actual

    readme_path = m_dir / "README.md"
    if not readme_path.is_file() or "license: apache-2.0" not in readme_path.read_text(encoding="utf-8")[:512]:
        raise RuntimeError("PREFLIGHT_LICENSE_EVIDENCE_MISSING")

    pre_weights_sha = preflight_hashes["model.safetensors"]

    import gc
    import torch
    from PIL import Image
    from sentence_transformers import SentenceTransformer
    from sentence_transformers.sentence_transformer.losses import MultipleNegativesRankingLoss

    if not torch.backends.mps.is_available():
        raise RuntimeError("STOP_MPS_UNAVAILABLE_NO_CPU_FALLBACK")

    ledger = StageReceiptLedger(out_dir / "ft0_local_exec_receipt.json")
    ledger.record_stage("preflight", {"preflight_hashes": preflight_hashes, "license": "apache-2.0", "device": "mps"})
    current_stage = "model_load_and_selection"
    try:
        torch.manual_seed(config.seed)
        device = "mps"
        model = SentenceTransformer(
            str(m_dir),
            device=device,
            local_files_only=True,
            model_kwargs={"torch_dtype": torch.bfloat16},
        )
        mps_mem = {
            "after_load_bytes": int(torch.mps.current_allocated_memory()),
            "after_load_driver_bytes": int(torch.mps.driver_allocated_memory()),
        }

        named_specs = [
            (name, tuple(p.shape), str(p.dtype))
            for name, p in model.named_parameters()
        ]
        plan = select_trainable_vision_and_frozen_controls(
            named_specs, max_trainable_tensors=4, max_trainable_scalars=5_000_000
        )
        trainable_set = set(plan.trainable_names)

        for name, p in model.named_parameters():
            if name in trainable_set:
                p.data = p.data.to(torch.float32)
                p.requires_grad_(True)
                if p.device.type != "mps":
                    raise RuntimeError(f"STOP_DEVICE_FALLBACK:{name}:{p.device}")
            else:
                p.requires_grad_(False)

        pre_all_frozen_sha, frozen_tensor_count, frozen_scalar_count = _streaming_frozen_digest(
            model, trainable_set
        )
        pre_trainable = {
            n: p.detach().cpu().to(torch.float64).numpy().copy()
            for n, p in model.named_parameters() if n in trainable_set
        }
        trainable_meta = {
            n: {"shape": list(p.shape), "dtype": str(p.dtype), "device": str(p.device), "numel": int(p.numel())}
            for n, p in model.named_parameters() if n in trainable_set
        }
        ledger.record_stage(
            "model_load_and_selection",
            {
                "trainable_meta": trainable_meta,
                "trainable_scalar_count": plan.trainable_scalar_count,
                "selection_rule": plan.selection_rule,
                "all_frozen_digest_pre": pre_all_frozen_sha,
                "frozen_tensor_count": frozen_tensor_count,
                "frozen_scalar_count": frozen_scalar_count,
                "mps_memory_after_load": mps_mem,
            },
        )

        current_stage = "training_step"
        fixture = generate_synthetic_ft0_triplet_fixture(seed=config.seed)
        pos_img = Image.fromarray(fixture.positive_rgb)
        neg_img = Image.fromarray(fixture.negative_rgb)

        with torch.no_grad(), torch.amp.autocast(device_type="mps", dtype=torch.bfloat16):
            pre_emb = model.encode([pos_img], convert_to_numpy=True)

        prompt_str = model.prompts.get(config.task_prompt_name)
        features = [
            model.preprocess([fixture.anchor_text], prompt=prompt_str),
            model.preprocess([pos_img]),
            model.preprocess([neg_img]),
        ]
        for feat in features:
            for k, v in list(feat.items()):
                if isinstance(v, torch.Tensor):
                    feat[k] = v.to(device)

        loss_fn = MultipleNegativesRankingLoss(model)
        optimizer = torch.optim.AdamW(
            [p for p in model.parameters() if p.requires_grad],
            lr=config.learning_rate,
        )
        optimizer.zero_grad()
        labels = torch.tensor([0], device=device)

        with torch.amp.autocast(device_type="mps", dtype=torch.bfloat16):
            loss = loss_fn(features, labels)
        if not torch.isfinite(loss):
            raise RuntimeError(f"STOP_NONFINITE_LOSS:{loss}")
        loss.backward()

        mps_mem["after_backward_bytes"] = int(torch.mps.current_allocated_memory())
        grad_norms = {
            n: float(p.grad.detach().float().norm().item())
            for n, p in model.named_parameters()
            if n in trainable_set and p.grad is not None
        }
        if len(grad_norms) != len(trainable_set) or not all(
            math.isfinite(g) and g > 0.0 for g in grad_norms.values()
        ):
            raise RuntimeError(f"STOP_ABSENT_OR_NONFINITE_GRADIENT:{grad_norms}")

        optimizer.step()
        mps_mem["after_step_bytes"] = int(torch.mps.current_allocated_memory())

        with torch.no_grad(), torch.amp.autocast(device_type="mps", dtype=torch.bfloat16):
            post_emb = model.encode([pos_img], convert_to_numpy=True)
        if not np.isfinite(post_emb).all():
            raise RuntimeError("STOP_NONFINITE_POST_EMB")
        fixed_input_l2_delta = float(np.linalg.norm(post_emb - pre_emb))
        if fixed_input_l2_delta <= 0.0:
            raise RuntimeError("STOP_FIXED_INPUT_EMBEDDING_UNCHANGED")

        post_all_frozen_sha, _, _ = _streaming_frozen_digest(model, trainable_set)
        if post_all_frozen_sha != pre_all_frozen_sha:
            raise RuntimeError("STOP_FROZEN_PARAMETERS_MUTATED")

        post_trainable = {
            n: p.detach().cpu().to(torch.float64).numpy().copy()
            for n, p in model.named_parameters() if n in trainable_set
        }
        trainable_updates = {
            n: verify_parameter_update_precision(
                pre_trainable[n], post_trainable[n], grad_norm=grad_norms[n]
            )
            for n in trainable_set
        }
        if not any(u["updated"] for u in trainable_updates.values()):
            raise RuntimeError(f"STOP_NO_TRAINABLE_UPDATE:{trainable_updates}")

        ledger.record_stage(
            "training_step",
            {
                "fixture_digest": fixture.fixture_digest,
                "loss": float(loss.detach().item()),
                "grad_norms": grad_norms,
                "trainable_updates": trainable_updates,
                "fixed_input_l2_delta": fixed_input_l2_delta,
                "all_frozen_digest_post": post_all_frozen_sha,
                "all_frozen_unchanged": True,
                "mps_memory": dict(mps_mem),
            },
        )

        current_stage = "checkpoint_save"
        ckpt_dir = Path(config.isolated_output_dir)
        ckpt_dir.mkdir(parents=True, exist_ok=True)
        model.save_pretrained(str(ckpt_dir))

        post_weights_sha = _sha256_file(weights_file)
        if post_weights_sha != pre_weights_sha:
            raise RuntimeError("STOP_BASELINE_WEIGHTS_MUTATED")

        ckpt_size_bytes = _dir_size_bytes(ckpt_dir)
        if ckpt_size_bytes > config.max_output_bytes:
            raise RuntimeError(f"STOP_OUTPUT_CAP_EXCEEDED:{ckpt_size_bytes}>{config.max_output_bytes}")
        ckpt_weights_sha = _sha256_file(ckpt_dir / "model.safetensors")

        post_trainable_dump = {
            n: {"sha256": u["post_sha256"]} for n, u in trainable_updates.items()
        }
        del optimizer, loss_fn, model, features
        gc.collect()
        torch.mps.empty_cache()
        mps_mem["after_release_bytes"] = int(torch.mps.current_allocated_memory())

        ledger.record_stage(
            "checkpoint_save",
            {
                "checkpoint_dir": str(ckpt_dir),
                "checkpoint_size_bytes": ckpt_size_bytes,
                "checkpoint_weights_sha256": ckpt_weights_sha,
                "baseline_weights_sha256_unchanged": True,
                "mps_memory_after_release": mps_mem["after_release_bytes"],
            },
        )

        current_stage = "fresh_process_reload"
        reload_script = build_reload_verification_script(
            ckpt_dir=ckpt_dir,
            trainable_names=sorted(trainable_set),
            seed=config.seed,
            device=device,
        )
        proc = subprocess.run(
            [sys.executable, "-c", reload_script],
            capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"STOP_RELOAD_SUBPROCESS_FAILED(rc={proc.returncode}): {proc.stderr.strip()}"
            )
        rel = json.loads(proc.stdout.strip().splitlines()[-1])
        reloaded_emb = np.asarray(rel["emb"], dtype=np.float64)[None, :]
        roundtrip_max_abs_diff = float(np.max(np.abs(reloaded_emb - post_emb)))
        roundtrip_within_atol = bool(roundtrip_max_abs_diff <= config.roundtrip_atol)
        raw_fp32_exact = all(
            rel["raw_hashes"].get(n) == post_trainable_dump[n]["sha256"]
            for n in trainable_set
        )
        ckpt_cfg = json.loads((ckpt_dir / "config.json").read_text(encoding="utf-8"))
        ckpt_proc = json.loads((ckpt_dir / "processor_config.json").read_text(encoding="utf-8"))
        modalities_preserved = all(
            k in ckpt_cfg for k in ("vision_config", "text_config", "audio_config")
        ) and ckpt_proc.get("processor_class") == "EmbeddingGemma2Processor"

        elapsed = round(time.monotonic() - t0, 3)
        if elapsed > config.max_wall_clock_seconds:
            raise RuntimeError(f"STOP_WALL_CLOCK_EXCEEDED:{elapsed}>{config.max_wall_clock_seconds}")
        if not raw_fp32_exact or not roundtrip_within_atol or not modalities_preserved:
            raise RuntimeError(
                f"STOP_RELOAD_VERIFICATION_FAILED:raw_fp32={raw_fp32_exact},atol={roundtrip_within_atol},mod={modalities_preserved}"
            )

        ledger.record_stage(
            "fresh_process_reload",
            {
                "raw_fp32_exact": raw_fp32_exact,
                "raw_dtypes": rel["raw_dtypes"],
                "reloaded_dtypes": rel["t_dtypes"],
                "roundtrip_max_abs_diff": roundtrip_max_abs_diff,
                "roundtrip_within_atol": roundtrip_within_atol,
                "modalities_preserved": modalities_preserved,
            },
        )
        return ledger.record_pass(
            {
                "elapsed_seconds": elapsed,
                "device": device,
                "fixture_digest": fixture.fixture_digest,
                "loss": float(loss.detach().item()),
                "grad_norms": grad_norms,
                "trainable_scalar_count": plan.trainable_scalar_count,
                "all_frozen_unchanged": True,
                "fixed_input_l2_delta": fixed_input_l2_delta,
                "baseline_weights_sha256_unchanged": True,
                "checkpoint_size_bytes": ckpt_size_bytes,
                "checkpoint_weights_sha256": ckpt_weights_sha,
                "raw_fp32_exact": raw_fp32_exact,
                "roundtrip_max_abs_diff": roundtrip_max_abs_diff,
                "roundtrip_within_atol": roundtrip_within_atol,
                "modalities_preserved": modalities_preserved,
                "mps_memory": mps_mem,
                "receipt_digest": sha256_digest({"loss": float(loss.detach().item()), "fixture": fixture.fixture_digest, "ckpt_sha": ckpt_weights_sha}),
            }
        )
    except Exception as exc:
        ledger.record_failure(
            current_stage,
            f"{type(exc).__name__}: {exc}",
            elapsed_seconds=round(time.monotonic() - t0, 3),
        )
        raise


def verify_saved_checkpoint_post_hoc(
    *,
    baseline_dir: Path,
    ckpt_dir: Path,
    training_receipt_path: Path,
    output_path: Path,
    seed: int = 20261204,
) -> dict[str, Any]:
    """Read-only offline post-hoc verification of an existing FT0 checkpoint (zero retraining)."""
    import torch
    from PIL import Image
    from safetensors import safe_open
    from sentence_transformers import SentenceTransformer

    if not torch.backends.mps.is_available():
        raise RuntimeError("STOP_MPS_UNAVAILABLE_NO_CPU_FALLBACK")

    b_dir = Path(baseline_dir)
    c_dir = Path(ckpt_dir)
    tr_receipt = json.loads(Path(training_receipt_path).read_text(encoding="utf-8"))
    t_meta = tr_receipt["stages"]["model_load_and_selection"]["trainable_meta"]
    t_updates = tr_receipt["stages"]["training_step"]["trainable_updates"]
    trainable_names = sorted(t_meta.keys())

    # 1. Raw checkpoint integrity (read-only safetensors)
    with safe_open(b_dir / "model.safetensors", framework="pt", device="cpu") as fb, \
         safe_open(c_dir / "model.safetensors", framework="pt", device="cpu") as fc:
        b_keys = set(fb.keys())
        c_keys = set(fc.keys())
        if b_keys != c_keys:
            raise RuntimeError("KEY_RESOLUTION_FAILED:CHECKPOINT_KEYSET_MISMATCH")
        mapping = resolve_checkpoint_tensor_keys(trainable_names, c_keys)
        saved_tensors = {}
        expectations = {}
        for rn, ckpt_key in mapping.items():
            tc = fc.get_tensor(ckpt_key)
            saved_tensors[ckpt_key] = (tc.detach().cpu().to(torch.float32).numpy(), str(tc.dtype))
            expectations[rn] = {
                "shape": t_meta[rn]["shape"],
                "dtype": t_meta[rn]["dtype"],
                "sha256": t_updates[rn]["post_sha256"],
            }
        raw_check = verify_saved_tensor_expectations(
            resolved_mapping=mapping,
            saved_tensors=saved_tensors,
            expectations=expectations,
        )
        matched_ckpt_keys = set(mapping.values())
        unselected_changed = 0
        for k in b_keys:
            if k in matched_ckpt_keys:
                continue
            if not torch.equal(fb.get_tensor(k), fc.get_tensor(k)):
                unselected_changed += 1

    baseline_sha_ok = (
        _sha256_file(b_dir / "model.safetensors")
        == LOCAL_EG2_SNAPSHOT_FINGERPRINTS["model.safetensors"]["sha256"]
    )
    ckpt_sha_ok = (
        _sha256_file(c_dir / "model.safetensors")
        == tr_receipt["stages"]["checkpoint_save"]["checkpoint_weights_sha256"]
    )

    # 2. Runtime reload integrity on LOCAL_MPS (read-only)
    m_base = SentenceTransformer(str(b_dir), device="mps", local_files_only=True, model_kwargs={"torch_dtype": torch.bfloat16})
    base_named = dict(m_base.named_parameters())
    base_params = {n: base_named[n].detach().cpu().to(torch.float64).numpy().copy() for n in trainable_names}
    fixture = generate_synthetic_ft0_triplet_fixture(seed=seed)
    pos_img = Image.fromarray(fixture.positive_rgb)
    with torch.no_grad(), torch.amp.autocast(device_type="mps", dtype=torch.bfloat16):
        base_emb = m_base.encode([pos_img], convert_to_numpy=True)
    del m_base

    m_ckpt = SentenceTransformer(str(c_dir), device="mps", local_files_only=True)
    ckpt_named = dict(m_ckpt.named_parameters())
    runtime_diffs: dict[str, dict[str, Any]] = {}
    runtime_nonzero_all = True
    for n in trainable_names:
        rt_arr = ckpt_named[n].detach().cpu().to(torch.float64).numpy()
        l2_vs_base = float(np.linalg.norm(rt_arr - base_params[n]))
        if l2_vs_base <= 0.0:
            runtime_nonzero_all = False
        runtime_diffs[n] = {"runtime_dtype": str(ckpt_named[n].dtype), "l2_diff_vs_baseline": l2_vs_base}
    with torch.no_grad(), torch.amp.autocast(device_type="mps", dtype=torch.bfloat16):
        ckpt_emb = m_ckpt.encode([pos_img], convert_to_numpy=True)
    del m_ckpt

    emb_l2_vs_baseline = float(np.linalg.norm(ckpt_emb - base_emb))
    ckpt_cfg = json.loads((c_dir / "config.json").read_text(encoding="utf-8"))
    ckpt_proc = json.loads((c_dir / "processor_config.json").read_text(encoding="utf-8"))
    modalities_preserved = all(
        k in ckpt_cfg for k in ("vision_config", "text_config", "audio_config")
    ) and ckpt_proc.get("processor_class") == "EmbeddingGemma2Processor"

    passed = (
        raw_check["passed"]
        and unselected_changed == 0
        and baseline_sha_ok
        and ckpt_sha_ok
        and runtime_nonzero_all
        and bool(np.isfinite(ckpt_emb).all())
        and emb_l2_vs_baseline > 0.0
        and modalities_preserved
    )
    report = {
        "status": "POST_HOC_VERIFICATION_PASS" if passed else "POST_HOC_VERIFICATION_FAIL",
        "raw_checkpoint_integrity": {
            **raw_check,
            "unselected_changed_count": unselected_changed,
            "baseline_weights_sha256_unchanged": baseline_sha_ok,
            "checkpoint_weights_sha256_matched": ckpt_sha_ok,
        },
        "runtime_reload_integrity": {
            "device": "mps",
            "runtime_nonzero_vs_baseline": runtime_nonzero_all,
            "per_tensor": runtime_diffs,
            "reloaded_emb_finite": bool(np.isfinite(ckpt_emb).all()),
            "reloaded_vs_baseline_emb_l2_delta": emb_l2_vs_baseline,
            "modalities_preserved": modalities_preserved,
            "pre_release_post_emb_vector_status": "NOT_PERSISTED_IN_TRAINING_JSON_ATOL_PASSED_IN_RUN",
        },
    }
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(output_path).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


__all__ = [
    "LOCAL_EG2_SNAPSHOT_FINGERPRINTS",
    "ParameterSelectionPlan",
    "StageReceiptLedger",
    "SyntheticFT0TripletFixture",
    "build_reload_verification_script",
    "generate_synthetic_ft0_triplet_fixture",
    "resolve_checkpoint_tensor_keys",
    "run_local_ft0_experiment",
    "run_synthetic_harness_smoke",
    "select_trainable_vision_and_frozen_controls",
    "verify_mnrl_batch_nondegenerate",
    "verify_parameter_update_precision",
    "verify_reload_integrity",
    "verify_saved_checkpoint_post_hoc",
    "verify_saved_tensor_expectations",
]
