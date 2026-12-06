"""Controlled offline local EmbeddingGemma 2 loader for Stage B qualification.

Never imported or invoked for weight loading during Stage A preparation.
"""
from __future__ import annotations

import hashlib
import os
import resource
from pathlib import Path
from typing import Sequence

import numpy as np

from .eg2_runtime import (
    EG2ResourceSnapshot,
    OrderedVideoWindow,
    ProcessorReceipt,
    VideoEmbeddingBatch,
    ordered_video_window_fingerprint,
)
from .local_semantic import (
    CheckedRealEG2Runtime,
    RealEG2Profile,
    _bind_controlled_real_eg2_runtime,
)


EG2_REQUIRED_ARTIFACTS: tuple[tuple[str, str | None], ...] = (
    ("config.json", None),
    ("config_sentence_transformers.json", None),
    (
        "model.safetensors",
        "197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79",
    ),
    ("modules.json", None),
    ("preprocessor_config.json", None),
    (
        "processor_config.json",
        "168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c",
    ),
    ("sentence_bert_config.json", None),
    ("tokenizer.json", None),
    ("tokenizer.model", None),
    ("tokenizer_config.json", None),
    ("1_Pooling/config.json", None),
    ("2_Normalize/config.json", None),
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def verify_eg2_artifact_inventory(model_root: str | Path) -> list[dict[str, object]]:
    """Read-only SHA-256 inventory over all explicitly enumerated EG2 local artifacts."""
    root = Path(model_root)
    if not root.is_dir():
        raise FileNotFoundError(f"EG2_MODEL_ROOT_NOT_FOUND:{root}")
    inventory: list[dict[str, object]] = []
    for rel_path, expected_sha in EG2_REQUIRED_ARTIFACTS:
        target = root / rel_path
        if not target.is_file():
            raise FileNotFoundError(f"EG2_ARTIFACT_MISSING:{rel_path}")
        observed_sha = _sha256_file(target)
        matched = expected_sha is not None and observed_sha == expected_sha
        if expected_sha is not None and not matched:
            raise ValueError(f"EG2_ARTIFACT_DIGEST_MISMATCH:{rel_path}")
        inventory.append(
            {
                "path": rel_path,
                "expected_sha256": expected_sha,
                "observed_sha256": observed_sha,
                "matched_prior_commitment": matched,
                "upstream_authenticity_established": False,
            }
        )
    return inventory


def sample_local_mps_resources(start_monotonic: float, temp_root: Path) -> EG2ResourceSnapshot:
    """Sample process RSS (bytes), MPS allocated/driver bytes, and temp disk bytes."""
    import time
    import torch

    ru = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    peak_rss_bytes = int(ru) if os.uname().sysname == "Darwin" else int(ru) * 1024
    mps_alloc = int(torch.mps.current_allocated_memory()) if torch.backends.mps.is_available() else None
    mps_driver = int(torch.mps.driver_allocated_memory()) if torch.backends.mps.is_available() else None
    temp_bytes = sum(p.stat().st_size for p in temp_root.rglob("*") if p.is_file()) if temp_root.exists() else 0
    return EG2ResourceSnapshot(
        elapsed_seconds=max(0.0, float(time.monotonic() - start_monotonic)),
        peak_rss_bytes=peak_rss_bytes,
        mps_allocated_bytes=mps_alloc,
        mps_driver_bytes=mps_driver,
        temp_bytes=int(temp_bytes),
    )


def _validate_retention_count(num_frames_seq: object, expected_frames: int) -> int:
    """Validate integer-typed processor retention count across torch/numpy/sequence outputs."""
    from collections.abc import Sequence as Seq

    if num_frames_seq is None or isinstance(num_frames_seq, (str, bytes, bool)):
        raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
    if isinstance(num_frames_seq, np.ndarray):
        if (
            num_frames_seq.ndim != 1
            or num_frames_seq.shape != (1,)
            or not np.issubdtype(num_frames_seq.dtype, np.integer)
        ):
            raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
        val = int(num_frames_seq[0])
    elif hasattr(num_frames_seq, "detach") and hasattr(num_frames_seq, "ndim") and hasattr(num_frames_seq, "dtype"):
        if (
            num_frames_seq.ndim != 1
            or tuple(num_frames_seq.shape) != (1,)
            or num_frames_seq.is_floating_point()
            or num_frames_seq.is_complex()
            or str(num_frames_seq.dtype) == "torch.bool"
        ):
            raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
        val = int(num_frames_seq.reshape(-1)[0].item())
    elif isinstance(num_frames_seq, Seq):
        if len(num_frames_seq) != 1:
            raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
        elem = num_frames_seq[0]
        if isinstance(elem, bool) or not isinstance(elem, (int, np.integer)):
            raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
        val = int(elem)
    else:
        raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
    if val != expected_frames:
        raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
    return val


def load_controlled_local_eg2_runtime(
    *,
    model_root: str | Path,
    model_revision: str,
    weights_sha256: str,
    processor_digest: str,
    processor_observations_out: list[dict[str, object]],
    artifact_inventory_sha256: str | None = None,
    _sentence_transformer_cls: object | None = None,
    _torch_module: object | None = None,
    _offline_override_for_test: bool = False,
) -> tuple[CheckedRealEG2Runtime, CheckedRealEG2Runtime]:
    """Load ONE physical SentenceTransformer on MPS (bf16) and bind POINT + VIDEO_WINDOW runtimes."""
    if not _offline_override_for_test and (
        os.environ.get("HF_HUB_OFFLINE") != "1" or os.environ.get("TRANSFORMERS_OFFLINE") != "1"
    ):
        raise RuntimeError("EG2_OFFLINE_ENV_REQUIRED")
    if _torch_module is None:
        import torch
    else:
        torch = _torch_module
    if _sentence_transformer_cls is None:
        from sentence_transformers import SentenceTransformer
    else:
        SentenceTransformer = _sentence_transformer_cls

    if not torch.backends.mps.is_available():
        raise RuntimeError("EG2_MPS_UNAVAILABLE")

    model = SentenceTransformer(
        str(Path(model_root)),
        device="mps",
        local_files_only=True,
        model_kwargs={"torch_dtype": torch.bfloat16},
    )
    processor = model[0].processor

    def _l2_f32(arr: np.ndarray) -> np.ndarray:
        f32 = np.asarray(arr, dtype=np.float32)
        norms = np.linalg.norm(f32.astype(np.float64), axis=1, keepdims=True)
        norms = np.where(norms == 0.0, 1.0, norms)
        return (f32 / norms).astype(np.float32)

    def embed_texts(queries: Sequence[str]) -> np.ndarray:
        vecs = model.encode_query(
            list(queries),
            prompt_name="Retrieval-query",
            convert_to_numpy=True,
            normalize_embeddings=False,
            show_progress_bar=False,
        )
        return _l2_f32(vecs)

    def embed_images(images: Sequence[object]) -> np.ndarray:
        inputs = [{"image": img} for img in images]
        proc_out = processor(images=list(images), text=["<|image|>"] * len(images), return_tensors="pt")
        processor_observations_out.append(
            {
                "modality": "image",
                "configured_max_soft_tokens": 280,
                "observed_input_tokens": int(proc_out["input_ids"].shape[1]),
                "evidence_scope": "preflight",
            }
        )
        vecs = model.encode(
            inputs,
            prompt_name=None,
            convert_to_numpy=True,
            normalize_embeddings=False,
            show_progress_bar=False,
        )
        return _l2_f32(vecs)

    def encode_video_windows(windows: Sequence[OrderedVideoWindow]) -> VideoEmbeddingBatch:
        from collections.abc import Mapping, Sequence as Seq

        vectors_out: list[np.ndarray] = []
        receipts: list[ProcessorReceipt] = []
        for w in windows:
            frames = [f.payload for f in w.frames]
            options = {
                "do_sample_frames": False,
                "max_frames": len(frames),
                "max_soft_tokens": 140,
                "add_timestamps": False,
            }
            proc_out = processor(
                videos=[frames],
                text=["<|video|>"],
                do_sample_frames=False,
                add_timestamps=False,
                max_frames=len(frames),
                max_soft_tokens=140,
                return_tensors="pt",
            )
            if not isinstance(proc_out, Mapping):
                raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
            measured_retained = _validate_retention_count(
                proc_out.get("num_frames_per_video"),
                len(frames),
            )
            processor_observations_out.append(
                {
                    "modality": "video",
                    "configured_soft_tokens": 140,
                    "configured_max_frames": len(frames),
                    "input_frames": len(frames),
                    "measured_num_frames_per_video": measured_retained,
                    "observed_input_tokens": int(proc_out["input_ids"].shape[1]),
                    "evidence_scope": "preflight",
                }
            )
            receipts.append(
                ProcessorReceipt(
                    window_fingerprint=ordered_video_window_fingerprint(w),
                    frame_ids=tuple(f.frame_id for f in w.frames),
                    decoded_input_sha256s=tuple(f.decoded_input_sha256 for f in w.frames),
                    retained_frame_count=measured_retained,
                    output_frame_ids=None,
                    evidence_scope="preflight",
                    processor_tensor_sha256=None,
                    model_consumed_tensor_sha256=None,
                )
            )
            raw_vec = model.encode(
                [{"video": frames}],
                processing_kwargs={"video": options},
                prompt_name=None,
                convert_to_numpy=True,
                normalize_embeddings=False,
                show_progress_bar=False,
            )
            vectors_out.append(_l2_f32(raw_vec)[0])
        return VideoEmbeddingBatch(vectors=np.stack(vectors_out, axis=0), receipts=tuple(receipts))

    point_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-point-v1",
        model_identity="google/embeddinggemma-2",
        model_revision=model_revision,
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-point-contract-v1",
        preprocessing_id="vip07-real-eg2-image-224-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256=artifact_inventory_sha256,
        representation_kind="POINT",
    )
    video_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-video-v1",
        model_identity="google/embeddinggemma-2",
        model_revision=model_revision,
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-video-contract-v1",
        preprocessing_id="vip07-real-eg2-video-140t-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256=artifact_inventory_sha256,
        representation_kind="VIDEO_WINDOW",
    )
    is_test = bool(_sentence_transformer_cls is not None or _torch_module is not None or _offline_override_for_test)
    point_rt = _bind_controlled_real_eg2_runtime(
        profile=point_profile,
        text_encoder=embed_texts,
        video_encoder=encode_video_windows,
        image_encoder=embed_images,
        is_test_double=is_test,
    )
    video_rt = _bind_controlled_real_eg2_runtime(
        profile=video_profile,
        text_encoder=embed_texts,
        video_encoder=encode_video_windows,
        image_encoder=None,
        is_test_double=is_test,
    )
    return point_rt, video_rt
