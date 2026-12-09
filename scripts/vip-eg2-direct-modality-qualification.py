#!/usr/bin/env python3
"""R213 evidence-capture correction for the isolated R212 EG2 experiment.

This runner is intentionally separate from the product loader/profile. It never
changes checkpoint files or installed packages and it produces experimental
evidence, not a production qualification receipt.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import copy
import hashlib
import inspect
import json
import os
from pathlib import Path
import re
import resource
import subprocess
import sys
import time


REPRESENTATION_ID = "vip07-eg2-direct-modality-experimental-v1"
TASK_ID = "VIP07-R213-DIRECT-MODALITY-EVIDENCE-CLOSURE"
CAMPAIGN_ID = "vip07-r213-eg2-direct-modality-004"
MODEL_REVISION = "f9972ac22e696a105c482202646979e33e4b5a1e"
MODEL_WEIGHTS_SHA256 = "197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79"
PROCESSOR_DIGEST = "168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c"
MODEL_INVENTORY_SHA256 = "2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50"
RUNTIME_LOCK_SHA256 = "f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b"
RETRIEVAL_QUERY_PROMPT = "task: search result | query: "
VIDEO_PROCESSING_KWARGS = {
    "do_sample_frames": False,
    "max_frames": 4,
    "max_soft_tokens": 140,
    "add_timestamps": False,
}
CEILINGS = {
    "model_loads": 1,
    "encoded_input_units": 16,
    "wall_clock_seconds": 60,
    "peak_rss_bytes": 6 * 1024**3,
    "mps_driver_memory_bytes": 8 * 1024**3,
    "temporary_storage_bytes": 64 * 1024**2,
}


def _canonical_sha256(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def array_sha256(value: object) -> str:
    if hasattr(value, "detach"):
        import torch

        tensor = value.detach().to("cpu").contiguous()
        value = tensor.view(torch.uint8).numpy() if tensor.dtype == torch.bfloat16 else tensor.numpy()
    import numpy as np

    arr = np.ascontiguousarray(value)
    return hashlib.sha256(arr.tobytes()).hexdigest()


def apply_direct_modality_configuration(module: object, checkpoint_modality_config: dict[str, object]) -> dict[str, object]:
    """Install a private configuration copy on the loaded module, omitting message routing."""
    current = getattr(module, "modality_config", None)
    if not isinstance(current, dict) or current != checkpoint_modality_config or "message" not in current:
        raise ValueError("R212_CHECKPOINT_MODALITY_CONFIG_MISMATCH")
    before_sha = _canonical_sha256(checkpoint_modality_config)
    effective = {key: copy.deepcopy(value) for key, value in checkpoint_modality_config.items() if key != "message"}
    module.modality_config = effective
    if checkpoint_modality_config.get("message") is None or _canonical_sha256(checkpoint_modality_config) != before_sha:
        raise ValueError("R212_CHECKPOINT_MODALITY_CONFIG_MUTATED")
    return {
        "removed_modality": "message",
        "checkpoint_modalities": sorted(checkpoint_modality_config),
        "effective_modalities": sorted(effective),
        "checkpoint_modality_config_sha256": before_sha,
        "effective_modality_config_sha256": _canonical_sha256(effective),
        "scope": "loaded_transformer_instance_only",
    }


def validate_supported_route(route: str) -> None:
    if route not in {"text", "image", "video"}:
        raise ValueError("R212_UNSUPPORTED_MODALITY")


def resolve_retrieval_prompt(prompts: object) -> str:
    if not isinstance(prompts, dict) or prompts.get("Retrieval-query") != RETRIEVAL_QUERY_PROMPT:
        raise ValueError("R212_RETRIEVAL_QUERY_PROMPT_MISMATCH")
    return str(prompts["Retrieval-query"])


def summarize_embedding(value: object) -> dict[str, object]:
    import numpy as np

    vecs = np.asarray(value, dtype=np.float32)
    if vecs.shape != (1, 768) or not np.isfinite(vecs).all():
        raise ValueError("R212_EMBEDDING_INVALID")
    norms = np.linalg.norm(vecs.astype(np.float64), axis=1)
    if not np.all(np.isfinite(norms)) or not np.allclose(norms, 1.0, rtol=0.0, atol=1e-5):
        raise ValueError("R212_EMBEDDING_INVALID")
    return {
        "shape": list(vecs.shape),
        "dtype": str(vecs.dtype),
        "finite": True,
        "normalized_l2": True,
        "l2_norms": [float(norm) for norm in norms],
        "vector_sha256": array_sha256(vecs),
    }


def summarize_video_retention(output: dict[str, object], *, expected_video_frame_counts: list[int]) -> dict[str, object]:
    import numpy as np

    pixels = output.get("pixel_values_videos")
    positions = output.get("video_position_ids")
    frame_counts = output.get("num_frames_per_video")
    if hasattr(frame_counts, "detach"):
        frame_counts = frame_counts.detach().to("cpu").numpy()
    if hasattr(pixels, "detach"):
        pixels = pixels.detach().to("cpu").numpy()
    if hasattr(positions, "detach"):
        positions = positions.detach().to("cpu").numpy()
    counts = np.asarray(frame_counts)
    pix = np.asarray(pixels)
    pos = np.asarray(positions)
    if (
        counts.ndim != 1
        or not np.issubdtype(counts.dtype, np.integer)
        or counts.tolist() != expected_video_frame_counts
        or pix.ndim < 2
        or pos.ndim < 2
        or pix.shape[0] != sum(expected_video_frame_counts)
        or pos.shape[0] != sum(expected_video_frame_counts)
    ):
        raise ValueError("R212_VIDEO_GROUPING_INVALID")
    frame_hashes = [array_sha256(pix[index]) for index in range(pix.shape[0])]
    if len(set(frame_hashes)) != len(frame_hashes):
        raise ValueError("R212_VIDEO_FRAME_ORDER_NOT_DISTINCT")
    return {
        "num_frames_per_video_values": [int(value) for value in counts.tolist()],
        "pixel_values_videos_shape": list(pix.shape),
        "video_position_ids_shape": list(pos.shape),
        "total_retained_frame_rows": int(pix.shape[0]),
        "frame_row_sha256": frame_hashes,
        "frame_row_means": [float(np.asarray(pix[index], dtype=np.float64).mean()) for index in range(pix.shape[0])],
        "position_row_sha256": [array_sha256(pos[index]) for index in range(pos.shape[0])],
        "evidence_scope": "processor_preprocessing",
    }


def build_experimental_representation_identity(contract: dict[str, object]) -> dict[str, str]:
    return {
        "representation_id": REPRESENTATION_ID,
        "identity_sha256": _canonical_sha256(contract),
    }


def representation_contract(model_root: Path) -> dict[str, object]:
    sentence_config, config = _load_configs(model_root)
    effective = {key: value for key, value in config["modality_config"].items() if key != "message"}
    return {
        "representation_id": REPRESENTATION_ID,
        "model_revision": MODEL_REVISION,
        "weights_sha256": MODEL_WEIGHTS_SHA256,
        "processor_digest": PROCESSOR_DIGEST,
        "model_inventory_sha256": MODEL_INVENTORY_SHA256,
        "runtime_lock_sha256": RUNTIME_LOCK_SHA256,
        "retrieval_query_prompt": config["retrieval_query_prompt"],
        "effective_modality_config": effective,
        "message_adapter": "loaded-transformer-instance-copy-with-message-key-omitted",
        "video_processing_kwargs": VIDEO_PROCESSING_KWARGS,
        "pooling_config_sha256": hashlib.sha256((model_root / "1_Pooling/config.json").read_bytes()).hexdigest(),
        "normalize_module_config_sha256": hashlib.sha256((model_root / "2_Normalize/config.json").read_bytes()).hexdigest(),
        "encoder_output_normalization": "float32-l2; encoder normalize_embeddings=false",
        "transformer_task": sentence_config["transformer_task"],
    }


def _resource_snapshot(start: float, temp_root: Path, torch: object) -> dict[str, object]:
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    rss_bytes = int(rss) if sys.platform == "darwin" else int(rss) * 1024
    if not torch.backends.mps.is_available():
        raise RuntimeError("R212_MPS_UNAVAILABLE")
    return {
        "elapsed_seconds": max(0.0, time.monotonic() - start),
        "peak_rss_bytes": rss_bytes,
        "mps_allocated_bytes": int(torch.mps.current_allocated_memory()),
        "mps_driver_memory_bytes": int(torch.mps.driver_allocated_memory()),
        "temporary_storage_bytes": sum(path.stat().st_size for path in temp_root.rglob("*") if path.is_file()),
    }


def _check_ceilings(snapshot: dict[str, object]) -> None:
    if snapshot["elapsed_seconds"] > CEILINGS["wall_clock_seconds"]:
        raise RuntimeError("R212_WALL_CLOCK_LIMIT_EXCEEDED")
    if snapshot["peak_rss_bytes"] > CEILINGS["peak_rss_bytes"]:
        raise RuntimeError("R212_RSS_LIMIT_EXCEEDED")
    if snapshot["mps_driver_memory_bytes"] > CEILINGS["mps_driver_memory_bytes"]:
        raise RuntimeError("R212_MPS_MEMORY_LIMIT_EXCEEDED")
    if snapshot["temporary_storage_bytes"] > CEILINGS["temporary_storage_bytes"]:
        raise RuntimeError("R212_TEMP_STORAGE_LIMIT_EXCEEDED")


def _interpreter_sha256() -> str:
    return hashlib.sha256(Path(sys.executable).resolve().read_bytes()).hexdigest()


def _verify_locked_package_set(package_versions: object) -> dict[str, str]:
    import importlib.metadata

    if not isinstance(package_versions, dict) or len(package_versions) != 49:
        raise ValueError("R213_LOCKED_PACKAGE_SET_MISMATCH")
    normalize_name = lambda name: re.sub(r"[-_.]+", "-", name).lower()
    expected = {normalize_name(name): version for name, version in package_versions.items()}
    actual = {
        normalize_name(dist.metadata["Name"]): dist.version
        for dist in importlib.metadata.distributions()
        if dist.metadata.get("Name")
    }
    if actual != expected:
        raise ValueError("R213_LOCKED_PACKAGE_SET_MISMATCH")
    return actual


def _load_identity(args: argparse.Namespace) -> tuple[dict[str, object], str]:
    path = Path(args.identity_record)
    raw = path.read_bytes()
    observed = hashlib.sha256(raw).hexdigest()
    if observed != args.identity_sha256:
        raise ValueError("R212_EXECUTION_IDENTITY_DIGEST_MISMATCH")
    identity = json.loads(raw)
    root = Path(args.model_root).resolve()
    repo = Path(__file__).resolve().parents[1]
    observed_head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    observed_tree = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD^{tree}"], text=True).strip()
    rep_identity = build_experimental_representation_identity(representation_contract(root))
    if (
        identity.get("schema_id") != "vip07.r213-execution-identity.v1"
        or identity.get("task") != TASK_ID
        or identity.get("representation_id") != REPRESENTATION_ID
        or identity.get("candidate_commit") != args.candidate_commit
        or identity.get("candidate_tree") != args.candidate_tree
        or observed_head != args.candidate_commit
        or observed_tree != args.candidate_tree
        or identity.get("runner_sha256") != hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        or identity.get("representation_identity_sha256") != rep_identity["identity_sha256"]
        or identity.get("runtime_lock_sha256") != RUNTIME_LOCK_SHA256
        or identity.get("interpreter_path") != str(Path(sys.executable).resolve())
        or identity.get("interpreter_lexical_path") != str(Path(sys.executable).absolute())
        or identity.get("environment_prefix") != str(Path(sys.prefix).resolve())
        or sys.prefix == sys.base_prefix
        or identity.get("python_version") != sys.version.split()[0]
        or sys.version.split()[0] != "3.13.18"
        or identity.get("interpreter_sha256") != _interpreter_sha256()
        or identity.get("model_root") != str(root)
        or identity.get("model_inventory_sha256") != MODEL_INVENTORY_SHA256
        or identity.get("work_root") != str(Path(args.work_root).resolve())
        or identity.get("campaign_id") != CAMPAIGN_ID
        or args.campaign_id != CAMPAIGN_ID
        or identity.get("resource_ceilings") != CEILINGS
    ):
        raise ValueError("R212_EXECUTION_IDENTITY_BINDING_MISMATCH")
    _verify_locked_package_set(identity.get("package_versions"))
    preflight = identity.get("preflight_result")
    if not args.preflight_only:
        if not isinstance(preflight, dict) or identity.get("preflight_result_sha256") != _canonical_sha256(preflight):
            raise ValueError("R212_MODEL_FREE_PREFLIGHT_IDENTITY_MISSING")
        output_path = Path(str(identity.get("preflight_output_path", ""))).resolve()
        if not output_path.is_file() or hashlib.sha256(output_path.read_bytes()).hexdigest() != identity.get("preflight_output_sha256"):
            raise ValueError("R212_MODEL_FREE_PREFLIGHT_OUTPUT_DIGEST_MISMATCH")
        if json.loads(output_path.read_text(encoding="utf-8")) != preflight:
            raise ValueError("R212_MODEL_FREE_PREFLIGHT_OUTPUT_BINDING_MISMATCH")
        if preflight.get("model_loads") != 0 or preflight.get("inference_operations") != 0:
            raise ValueError("R212_MODEL_FREE_PREFLIGHT_NOT_MODEL_FREE")
        if preflight.get("video_single", {}).get("num_frames_per_video_values") != [4]:
            raise ValueError("R212_VIDEO_GROUPING_PREFLIGHT_MISSING")
        if preflight.get("video_grouped", {}).get("num_frames_per_video_values") != [2, 2]:
            raise ValueError("R212_VIDEO_GROUPING_PREFLIGHT_MISSING")
        contract = preflight.get("representation_contract")
        rep = preflight.get("representation_identity")
        if not isinstance(contract, dict) or not isinstance(rep, dict):
            raise ValueError("R212_REPRESENTATION_IDENTITY_PREFLIGHT_MISSING")
        if rep.get("representation_id") != REPRESENTATION_ID or rep.get("identity_sha256") != identity.get("representation_identity_sha256"):
            raise ValueError("R212_REPRESENTATION_IDENTITY_PREFLIGHT_MISMATCH")
        if preflight.get("retrieval_query_prompt") != RETRIEVAL_QUERY_PROMPT:
            raise ValueError("R212_RETRIEVAL_QUERY_PREFLIGHT_MISMATCH")
        if preflight.get("text", {}).get("input_ids_shape") != [1, 11] or preflight.get("image", {}).get("pixel_values") != [1, 2520, 768]:
            raise ValueError("R212_DIRECT_MODALITY_PREFLIGHT_MISSING")
        if preflight.get("video_single", {}).get("frame_row_sha256") != list(reversed(preflight.get("video_reversed", {}).get("frame_row_sha256", []))):
            raise ValueError("R212_VIDEO_ORDER_PREFLIGHT_MISSING")
        runtime_preflight = preflight.get("runtime_identity")
        if (
            not isinstance(runtime_preflight, dict)
            or runtime_preflight.get("interpreter_lexical_path") != identity.get("interpreter_lexical_path")
            or runtime_preflight.get("environment_prefix") != identity.get("environment_prefix")
            or runtime_preflight.get("runtime_lock_sha256") != RUNTIME_LOCK_SHA256
            or runtime_preflight.get("model_inventory_sha256") != MODEL_INVENTORY_SHA256
            or runtime_preflight.get("mps_available") is not True
            or runtime_preflight.get("mps_bfloat16_tensor", {}).get("dtype") != "torch.bfloat16"
            or runtime_preflight.get("package_versions") != identity.get("package_versions")
        ):
            raise ValueError("R213_RUNTIME_PREFLIGHT_IDENTITY_MISSING")
    return identity, observed


def _load_configs(model_root: Path) -> tuple[dict[str, object], dict[str, object]]:
    sentence_config = json.loads((model_root / "sentence_bert_config.json").read_text(encoding="utf-8"))
    st_config = json.loads((model_root / "config_sentence_transformers.json").read_text(encoding="utf-8"))
    prompt = resolve_retrieval_prompt(st_config.get("prompts"))
    modality_config = sentence_config.get("modality_config")
    if not isinstance(modality_config, dict) or "message" not in modality_config:
        raise ValueError("R212_CHECKPOINT_MODALITY_CONFIG_INVALID")
    return sentence_config, {"retrieval_query_prompt": prompt, "modality_config": modality_config}


def _weight_free_transformer(processor: object, sentence_config: dict[str, object], modality_config: dict[str, object], root: Path):
    import torch
    from types import SimpleNamespace
    from sentence_transformers.base.modality import InputFormatter
    from sentence_transformers.base.modules.transformer import Transformer

    model = Transformer.__new__(Transformer)
    torch.nn.Module.__init__(model)
    model.model = SimpleNamespace(config=SimpleNamespace(model_type="embedding_gemma2", name_or_path=str(root), max_position_embeddings=None))
    model.processor = processor
    model.modality_config = copy.deepcopy(modality_config)
    model.transformer_task = sentence_config["transformer_task"]
    model.processing_kwargs = {}
    model.query_length = None
    model.document_length = None
    model.query_expansion = None
    model._prompt_length_mapping = {}
    model._method_signature_cache = {}
    model._chat_template_suffix_cache = {}
    model.input_formatter = InputFormatter(
        model_type="embedding_gemma2", message_format="structured", processor=processor,
        supported_modalities=list(modality_config),
    )
    model.can_flatten_inputs = False
    return model


def run_model_free_preflight(model_root: Path, *, expected_prompt: str = RETRIEVAL_QUERY_PROMPT) -> dict[str, object]:
    """Exercise installed ST routing and processor grouping without loading weights."""
    import numpy as np
    from PIL import Image
    from sentence_transformers import __version__ as st_version
    from transformers import AutoProcessor, __version__ as tf_version

    if os.environ.get("HF_HUB_OFFLINE") != "1" or os.environ.get("TRANSFORMERS_OFFLINE") != "1":
        raise RuntimeError("R212_OFFLINE_ENV_REQUIRED")
    sentence_config, config = _load_configs(model_root)
    if config["retrieval_query_prompt"] != expected_prompt:
        raise ValueError("R212_RETRIEVAL_QUERY_PROMPT_MISMATCH")
    processor = AutoProcessor.from_pretrained(str(model_root), local_files_only=True)
    direct_config = {key: copy.deepcopy(value) for key, value in config["modality_config"].items() if key != "message"}
    transformer = _weight_free_transformer(processor, sentence_config, direct_config, model_root)
    frames = [Image.new("RGB", (224, 224), (i * 50, 20, 200 - i * 30)) for i in range(4)]
    text_out = transformer.preprocess(["pirouette"], prompt=config["retrieval_query_prompt"], task="query")
    image_out = transformer.preprocess([{"image": Image.new("RGB", (224, 224), (128, 64, 32))}])
    video_out = transformer.preprocess(
        [{"video": frames}], processing_kwargs={"video": dict(VIDEO_PROCESSING_KWARGS)}
    )
    video_obs = summarize_video_retention(video_out, expected_video_frame_counts=[4])

    # Confirm grouping values on variable-length batches and a deterministic reversal.
    grouped = processor(
        videos=[frames[:2], frames[2:]], text=["<|video|>", "<|video|>"],
        do_sample_frames=False, max_frames=4, max_soft_tokens=140,
        add_timestamps=False, return_tensors="pt",
    )
    grouped_obs = summarize_video_retention(grouped, expected_video_frame_counts=[2, 2])
    reverse = processor(
        videos=[list(reversed(frames))], text=["<|video|>"],
        do_sample_frames=False, max_frames=4, max_soft_tokens=140,
        add_timestamps=False, return_tensors="pt",
    )
    reverse_obs = summarize_video_retention(reverse, expected_video_frame_counts=[4])
    if video_obs["frame_row_sha256"] != list(reversed(reverse_obs["frame_row_sha256"])):
        raise ValueError("R212_VIDEO_ORDER_REVERSAL_NOT_OBSERVED")
    return {
        "model_loads": 0,
        "inference_operations": 0,
        "sentence_transformers": st_version,
        "transformers": tf_version,
        "processor_class": type(processor).__name__,
        "retrieval_query_prompt": config["retrieval_query_prompt"],
        "text": {"input_ids_shape": list(text_out["input_ids"].shape), "attention_mask_shape": list(text_out["attention_mask"].shape), "prompt_length": text_out.get("prompt_length")},
        "image": {key: list(value.shape) for key, value in image_out.items() if hasattr(value, "shape")},
        "video_single": video_obs,
        "video_grouped": grouped_obs,
        "video_reversed": reverse_obs,
    }


def _verify_runtime_identity(args: argparse.Namespace, identity: dict[str, object]) -> dict[str, object]:
    import torch
    import torchvision
    import transformers
    import sentence_transformers
    from vip_fvs.eg2_model_loader import verify_eg2_artifact_inventory
    profile_path = Path(__file__).resolve().parents[1] / "config/runtime/eg2-mps-py313-darwin-arm64-v2.json"
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    runtime_profile = profile.get("runtime", {})
    if (
        runtime_profile.get("lock_sha256") != RUNTIME_LOCK_SHA256
        or runtime_profile.get("python_version") != "3.13.18"
        or runtime_profile.get("backend") != "mps"
    ):
        raise ValueError("R212_RUNTIME_LOCK_MISMATCH")
    if not torch.backends.mps.is_available():
        raise RuntimeError("R212_MPS_UNAVAILABLE")
    if sys.prefix == sys.base_prefix:
        raise ValueError("R213_VIRTUAL_ENVIRONMENT_PREFIX_MISSING")
    if (
        identity.get("interpreter_lexical_path") != str(Path(sys.executable).absolute())
        or identity.get("environment_prefix") != str(Path(sys.prefix).resolve())
    ):
        raise ValueError("R213_VIRTUAL_ENVIRONMENT_BINDING_MISMATCH")
    inventory = verify_eg2_artifact_inventory(args.model_root)
    if hashlib.sha256(json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()).hexdigest() != MODEL_INVENTORY_SHA256:
        raise ValueError("R212_MODEL_INVENTORY_MISMATCH")
    observed_packages = _verify_locked_package_set(identity.get("package_versions"))
    bf16_probe = torch.ones((1,), dtype=torch.bfloat16, device="mps")
    return {
        "interpreter_path": str(Path(sys.executable).resolve()),
        "interpreter_lexical_path": str(Path(sys.executable).absolute()),
        "environment_prefix": str(Path(sys.prefix).resolve()),
        "base_prefix": str(Path(sys.base_prefix).resolve()),
        "interpreter_sha256": _interpreter_sha256(),
        "runtime_lock_sha256": RUNTIME_LOCK_SHA256,
        "versions": {
            "sentence_transformers": sentence_transformers.__version__,
            "transformers": transformers.__version__,
            "torch": torch.__version__,
            "torchvision": torchvision.__version__,
        },
        "mps_available": bool(torch.backends.mps.is_available()),
        "mps_bfloat16_tensor": {"device": str(bf16_probe.device), "dtype": str(bf16_probe.dtype)},
        "configured_device": "mps",
        "configured_dtype": "bfloat16",
        "model_revision": MODEL_REVISION,
        "model_inventory_sha256": MODEL_INVENTORY_SHA256,
        "artifact_inventory": inventory,
        "package_versions": observed_packages,
    }


def _hook_tensor_summary(kwargs: dict[str, object]) -> dict[str, object]:
    summary: dict[str, object] = {}
    for key in ("pixel_values_videos", "video_position_ids", "num_frames_per_video"):
        value = kwargs.get(key)
        if value is None:
            continue
        if hasattr(value, "detach"):
            cpu_value = value.detach().to("cpu").contiguous()
            shape = list(cpu_value.shape)
            values = cpu_value.tolist() if key == "num_frames_per_video" else None
            row_hashes = [array_sha256(cpu_value[index]) for index in range(cpu_value.shape[0])] if key != "num_frames_per_video" else None
            row_means = [float(cpu_value[index].to(dtype=__import__("torch").float64).mean().item()) for index in range(cpu_value.shape[0])] if key == "pixel_values_videos" else None
            dtype, device = str(value.dtype), str(value.device)
        else:
            import numpy as np
            cpu_value = np.ascontiguousarray(value)
            shape = list(cpu_value.shape)
            values = cpu_value.tolist() if key == "num_frames_per_video" else None
            row_hashes = [array_sha256(cpu_value[index]) for index in range(cpu_value.shape[0])] if key != "num_frames_per_video" else None
            row_means = [float(np.asarray(cpu_value[index], dtype=np.float64).mean()) for index in range(cpu_value.shape[0])] if key == "pixel_values_videos" else None
            dtype, device = str(cpu_value.dtype), "cpu"
        summary[key] = {"shape": shape, "dtype": dtype, "device_at_forward": device, "values": values, "row_sha256": row_hashes, "row_means": row_means}
    return summary


@contextmanager
def observe_model_entry_arguments(
    model: object, observer: object, *, observation_errors: list[dict[str, str]] | None = None,
):
    """Temporarily observe direct .forward() calls while preserving the original method call."""
    original_forward = model.forward
    had_instance_forward = "forward" in getattr(model, "__dict__", {})
    original_instance_forward = getattr(model, "__dict__", {}).get("forward")
    errors = observation_errors if observation_errors is not None else []

    def observed_forward(*args: object, **kwargs: object):
        try:
            signature = inspect.signature(original_forward)
            bound = signature.bind_partial(*args, **kwargs)
            arguments: dict[str, object] = {}
            for name, value in bound.arguments.items():
                if signature.parameters[name].kind is inspect.Parameter.VAR_KEYWORD:
                    arguments.update(value)
                else:
                    arguments[name] = value
            # Capture an independent CPU-side snapshot before model code can mutate
            # an input tensor. The original arguments still pass through unchanged.
            arguments = _snapshot_entry_arguments(arguments)
            observer({
                "scope": "model_entry_arguments",
                "argument_names": sorted(arguments),
                "bound_arguments": arguments,
            })
        except Exception as exc:  # Observation must not alter model call behavior.
            errors.append({"type": type(exc).__name__, "message": str(exc) or type(exc).__name__})
        return original_forward(*args, **kwargs)

    model.forward = observed_forward
    try:
        yield errors
    finally:
        if had_instance_forward:
            model.forward = original_instance_forward
        else:
            delattr(model, "forward")


def _as_cpu_tensor(value: object):
    import numpy as np
    import torch

    if isinstance(value, torch.Tensor):
        return value.detach().to("cpu").contiguous()
    return torch.from_numpy(np.ascontiguousarray(value))


def _snapshot_entry_arguments(arguments: dict[str, object]) -> dict[str, object]:
    import torch

    def snapshot(value: object) -> object:
        if isinstance(value, torch.Tensor):
            return value.detach().to("cpu").contiguous().clone()
        if isinstance(value, dict):
            return {key: snapshot(item) for key, item in value.items()}
        if isinstance(value, tuple):
            return tuple(snapshot(item) for item in value)
        if isinstance(value, list):
            return [snapshot(item) for item in value]
        return value

    return {name: snapshot(value) for name, value in arguments.items()}


def validate_video_entry_correspondence(
    expected: dict[str, object],
    observed: dict[str, object],
    *,
    expected_video_frame_counts: list[int],
) -> dict[str, object]:
    """Check model-entry video tensors against same-runtime expected preprocessing."""
    import torch

    required = ("pixel_values_videos", "video_position_ids", "num_frames_per_video")
    try:
        expected_tensors = {key: _as_cpu_tensor(expected[key]) for key in required}
        observed_tensors = {key: _as_cpu_tensor(observed[key]) for key in required}
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("R213_VIDEO_ENTRY_CORRESPONDENCE_INVALID") from exc
    exp_pixels = expected_tensors["pixel_values_videos"]
    obs_pixels = observed_tensors["pixel_values_videos"]
    exp_positions = expected_tensors["video_position_ids"]
    obs_positions = observed_tensors["video_position_ids"]
    exp_counts = expected_tensors["num_frames_per_video"]
    obs_counts = observed_tensors["num_frames_per_video"]
    total_frames = sum(expected_video_frame_counts)
    if (
        exp_counts.tolist() != expected_video_frame_counts
        or obs_counts.tolist() != expected_video_frame_counts
        or exp_pixels.ndim < 2 or obs_pixels.ndim < 2
        or exp_positions.ndim < 2 or obs_positions.ndim < 2
        or exp_pixels.shape[0] != total_frames or obs_pixels.shape[0] != total_frames
        or exp_positions.shape[0] != total_frames or obs_positions.shape[0] != total_frames
        or tuple(exp_pixels.shape) != tuple(obs_pixels.shape)
        or tuple(exp_positions.shape) != tuple(obs_positions.shape)
    ):
        raise ValueError("R213_VIDEO_ENTRY_CORRESPONDENCE_INVALID")
    # Compare in the observed entry dtype to allow only the explicit transfer/cast
    # that occurred between preprocessing and model entry (including bfloat16).
    if (
        not torch.equal(obs_pixels, exp_pixels.to(dtype=obs_pixels.dtype))
        or not torch.equal(obs_positions, exp_positions.to(dtype=obs_positions.dtype))
    ):
        raise ValueError("R213_VIDEO_ENTRY_CORRESPONDENCE_INVALID")
    return {
        "scope": "model_entry_arguments",
        "num_frames_per_video_values": [int(v) for v in obs_counts.tolist()],
        "pixel_values_videos": {
            "shape": list(obs_pixels.shape), "dtype": str(observed_tensors["pixel_values_videos"].dtype),
            "row_sha256": [array_sha256(obs_pixels[i]) for i in range(total_frames)],
        },
        "video_position_ids": {
            "shape": list(obs_positions.shape), "dtype": str(observed_tensors["video_position_ids"].dtype),
            "row_sha256": [array_sha256(obs_positions[i]) for i in range(total_frames)],
        },
        "expected_preprocessing_pixel_row_sha256": [array_sha256(exp_pixels[i]) for i in range(total_frames)],
        "dtype_conversion": str(exp_pixels.dtype) != str(obs_pixels.dtype),
    }


def require_single_video_model_entry_observation(observations: list[dict[str, object]]) -> dict[str, object]:
    if len(observations) != 1 or observations[0].get("scope") != "model_entry_arguments":
        raise ValueError("R213_VIDEO_MODEL_ENTRY_OBSERVATION_MISSING")
    return observations[0]


def serialize_model_entry_observation(record: dict[str, object]) -> dict[str, object]:
    return {
        "scope": record["scope"],
        "argument_names": record["argument_names"],
        **_hook_tensor_summary(record["bound_arguments"]),
    }


def _normalize_vectors(value: object):
    import numpy as np

    vectors = np.asarray(value, dtype=np.float32)
    if vectors.shape != (1, 768) or not np.isfinite(vectors).all():
        raise ValueError("R212_EMBEDDING_INVALID")
    norms = np.linalg.norm(vectors.astype(np.float64), axis=1, keepdims=True)
    norms = np.where(norms == 0.0, 1.0, norms)
    return (vectors / norms).astype(np.float32)


def encode_route(model: object, route: str, inputs: list[object]):
    """Call only the bound text/image/video entrypoint and preserve the checkpoint pooling path."""
    validate_supported_route(route)
    if not isinstance(inputs, list) or not inputs:
        raise ValueError("R212_INPUT_BATCH_INVALID")
    if route == "text":
        if any(not isinstance(item, str) or not item.strip() for item in inputs):
            raise ValueError("R212_TEXT_INPUT_INVALID")
        raw = model.encode_query(
            inputs, prompt_name="Retrieval-query", convert_to_numpy=True,
            normalize_embeddings=False, show_progress_bar=False,
        )
    elif route == "image":
        if any(not isinstance(item, dict) or set(item) != {"image"} for item in inputs):
            raise ValueError("R212_IMAGE_INPUT_INVALID")
        raw = model.encode(
            inputs, prompt_name=None, convert_to_numpy=True,
            normalize_embeddings=False, show_progress_bar=False,
        )
    else:
        if any(not isinstance(item, dict) or set(item) != {"video"} for item in inputs):
            raise ValueError("R212_VIDEO_INPUT_INVALID")
        raw = model.encode(
            inputs, prompt_name=None, convert_to_numpy=True,
            normalize_embeddings=False, show_progress_bar=False,
            processing_kwargs={"video": dict(VIDEO_PROCESSING_KWARGS)},
        )
    return _normalize_vectors(raw)


def execute_counted_route(session: object, route: str, model: object, inputs: list[object], *, retained_frame_count: int | None = None):
    validate_supported_route(route)
    return session.execute_operation(
        route, len(inputs), lambda: encode_route(model, route, inputs),
        retained_frame_count=retained_frame_count, evidence_scope=None,
    )


def execute_and_record_embedding(
    session: object, route: str, model: object, inputs: list[object], summaries: dict[str, object],
    *, retained_frame_count: int | None = None,
):
    vector = execute_counted_route(session, route, model, inputs, retained_frame_count=retained_frame_count)
    summaries[route] = {"evidence_scope": "encoder_return", **summarize_embedding(vector)}
    return vector


def _child_execute(args: argparse.Namespace) -> int:
    import numpy as np
    import torch
    from PIL import Image
    from sentence_transformers import SentenceTransformer
    from vip_fvs.eg2_model_loader import sample_local_mps_resources, verify_eg2_artifact_inventory
    from vip_fvs.eg2_runtime import EG2QualificationSession, EG2ResourceLimits

    identity, identity_sha = _load_identity(args)
    model_root = Path(args.model_root).resolve()
    work_root = Path(args.work_root).resolve()
    work_root.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    session = EG2QualificationSession(
        EG2ResourceLimits(max_model_loads=1, max_encoded_inputs=16, max_wall_clock_seconds=60,
                          max_rss_bytes=6 * 1024**3, max_mps_driver_bytes=8 * 1024**3,
                          max_temp_bytes=64 * 1024**2),
        campaign_id=args.campaign_id,
    )
    snapshots: list[dict[str, object]] = []
    video_model_entry_raw: list[dict[str, object]] = []
    observer_errors: list[dict[str, str]] = []
    details: dict[str, object] = {
        "schema_id": "vip07.r213-evidence-closure-receipt.v1",
        "campaign_id": args.campaign_id,
        "task": TASK_ID,
        "representation_id": REPRESENTATION_ID,
        "representation_identity_sha256": identity["representation_identity_sha256"],
        "execution_identity_sha256": identity_sha,
        "candidate_commit": args.candidate_commit,
        "candidate_tree": args.candidate_tree,
        "model_revision": MODEL_REVISION,
        "model_inventory_sha256": MODEL_INVENTORY_SHA256,
        "runtime_lock_sha256": RUNTIME_LOCK_SHA256,
        "resource_ceilings": CEILINGS,
        "model_loads": 0,
        "encoded_input_units": 0,
        "embedding_summaries": {},
        "video_model_entry_observations": [],
        "observer_errors": [],
        "status": "RUNNING",
    }
    try:
        _check_ceilings(snap := _resource_snapshot(start, work_root, torch)); snapshots.append(snap)
        inventory = verify_eg2_artifact_inventory(model_root)
        inventory_sha = hashlib.sha256(json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        if inventory_sha != MODEL_INVENTORY_SHA256:
            raise ValueError("R212_MODEL_INVENTORY_MISMATCH")
        sentence_config, config = _load_configs(model_root)
        if config["retrieval_query_prompt"] != RETRIEVAL_QUERY_PROMPT:
            raise ValueError("R212_RETRIEVAL_QUERY_PROMPT_MISMATCH")
        # Preserve exact pinned file commitments and record that they are unchanged after execution.
        config_hashes_before = {
            name: hashlib.sha256((model_root / name).read_bytes()).hexdigest()
            for name in ("config_sentence_transformers.json", "sentence_bert_config.json", "processor_config.json", "tokenizer_config.json")
        }
        runtime = _verify_runtime_identity(args, identity)
        details["runtime"] = runtime
        details["artifact_inventory"] = inventory
        details["checkpoint_config_sha256_before"] = config_hashes_before
        model = session.execute_model_load(lambda: SentenceTransformer(
            str(model_root), device="mps", local_files_only=True,
            model_kwargs={"torch_dtype": torch.bfloat16},
        ))
        details["model_loads"] = session.model_loads
        details["model_loaded"] = session.model_loaded
        module = model[0]
        adapter_observation = apply_direct_modality_configuration(module, config["modality_config"])
        details["adapter"] = adapter_observation
        details["representation_contract"] = representation_contract(model_root)
        first_weight = next(module.auto_model.parameters())
        if first_weight.device.type != "mps" or first_weight.dtype != torch.bfloat16:
            raise ValueError("R212_LOADED_MODEL_DEVICE_DTYPE_MISMATCH")
        details["loaded_model"] = {
            "sentence_embedding_dimension": int(model.get_sentence_embedding_dimension()),
            "module_chain": [{"name": name, "class": type(layer).__name__} for name, layer in model._modules.items()],
            "first_transformer_parameter_device": str(first_weight.device),
            "first_transformer_parameter_dtype": str(first_weight.dtype),
        }
        details["checkpoint_config_sha256_before"] = config_hashes_before
        video_observation = identity["preflight_result"]["video_single"]
        details["video_processor_preflight"] = video_observation
        query = "pirouette"
        image = Image.new("RGB", (224, 224), (128, 64, 32))
        frames = [Image.new("RGB", (224, 224), (i * 50, 20, 200 - i * 30)) for i in range(4)]
        for route in ("text", "image", "video"):
            validate_supported_route(route)

        def sample_and_check() -> None:
            from vip_fvs.eg2_model_loader import sample_local_mps_resources

            snap = sample_local_mps_resources(start, work_root)
            session.check_resources(snap)
            snapshot_record = {
                "elapsed_seconds": snap.elapsed_seconds,
                "peak_rss_bytes": snap.peak_rss_bytes,
                "mps_allocated_bytes": snap.mps_allocated_bytes,
                "mps_driver_memory_bytes": snap.mps_driver_bytes,
                "temporary_storage_bytes": snap.temp_bytes,
            }
            _check_ceilings(snapshot_record)
            snapshots.append(snapshot_record)

        sample_and_check()
        text_vec = execute_and_record_embedding(
            session, "text", model, [query], details["embedding_summaries"],
        )
        sample_and_check()
        image_vec = execute_and_record_embedding(
            session, "image", model, [{"image": image}], details["embedding_summaries"],
        )
        sample_and_check()

        auto_model = module.auto_model
        expected_video_features = session.execute_operation(
            "video",
            1,
            lambda: model.preprocess(
                [{"video": frames}],
                prompt=None,
                processing_kwargs={"video": dict(VIDEO_PROCESSING_KWARGS)},
            ),
            retained_frame_count=4,
            evidence_scope="preflight",
        )
        details["video_in_attempt_preprocessing"] = summarize_video_retention(
            expected_video_features, expected_video_frame_counts=[4],
        )
        video_vec = None
        with observe_model_entry_arguments(
            auto_model, video_model_entry_raw.append, observation_errors=observer_errors,
        ) as observer_errors:
            video_vec = execute_and_record_embedding(
                session, "video", model, [{"video": frames}], details["embedding_summaries"],
                retained_frame_count=4,
            )
        details["observer_errors"] = observer_errors
        sample_and_check()
        if observer_errors:
            raise ValueError("R213_MODEL_ENTRY_OBSERVER_FAILED")
        entry = require_single_video_model_entry_observation(video_model_entry_raw)
        observed_arguments = entry["bound_arguments"]
        details["video_model_entry_observations"] = [
            serialize_model_entry_observation(record) for record in video_model_entry_raw
        ]
        consumed = validate_video_entry_correspondence(
            expected_video_features, observed_arguments, expected_video_frame_counts=[4],
        )
        details["video_model_entry_correspondence"] = consumed

        details.update({
            "status": "EXPERIMENTAL_EMBEDDINGS_GENERATED_NOT_QUALIFIED",
            "model_loads": session.model_loads,
            "model_loaded": session.model_loaded,
            "text_embedding": details["embedding_summaries"]["text"],
            "image_embedding": details["embedding_summaries"]["image"],
            "ordered_video_embedding": details["embedding_summaries"]["video"],
            "prompt": {"name": "Retrieval-query", "effective_text": config["retrieval_query_prompt"], "task": "query", "encoder_normalize_embeddings": False},
            "video_processor_preflight": video_observation,
            "video_model_entry_observation": consumed,
            "internal_model_consumption": "NOT_OBSERVED",
            "synthetic_cosine_similarity": {
                "text_to_image": float(np.dot(text_vec[0], image_vec[0])),
                "text_to_video": float(np.dot(text_vec[0], video_vec[0])),
                "evidence_class": "MEASURED",
                "interpretation": "synthetic diagnostic only; not retrieval quality",
            },
        })
        details["encoded_input_units"] = session.encoded_inputs
        details["input_ledger"] = [entry.__dict__ for entry in session.ledger]
        details["resource_snapshots"] = snapshots
        details["checkpoint_config_sha256_after"] = {
            name: hashlib.sha256((model_root / name).read_bytes()).hexdigest()
            for name in config_hashes_before
        }
        if details["checkpoint_config_sha256_before"] != details["checkpoint_config_sha256_after"]:
            raise ValueError("R212_CHECKPOINT_CONFIG_CHANGED")
        (work_root / "experimental_receipt.json").write_text(json.dumps(details, sort_keys=True, indent=2), encoding="utf-8")
        return 0
    except Exception as exc:
        details["status"] = "BLOCKED_R213_ACTUAL_MODEL_EXECUTION"
        details["failure"] = {"type": type(exc).__name__, "message": str(exc) or type(exc).__name__}
        details["observer_errors"] = observer_errors
        if video_model_entry_raw and not details["video_model_entry_observations"]:
            try:
                details["video_model_entry_observations"] = [
                    serialize_model_entry_observation(record) for record in video_model_entry_raw
                ]
            except Exception as observation_exc:
                details["observer_errors"].append({
                    "type": type(observation_exc).__name__,
                    "message": str(observation_exc) or type(observation_exc).__name__,
                })
        details["resource_snapshots"] = snapshots
        details["model_loads"] = session.model_loads
        details["model_loaded"] = session.model_loaded
        details["encoded_input_units"] = session.encoded_inputs
        details["input_ledger"] = [entry.__dict__ for entry in session.ledger]
        (work_root / "experimental_failure_receipt.json").write_text(json.dumps(details, sort_keys=True, indent=2), encoding="utf-8")
        raise


def _parent_execute(args: argparse.Namespace) -> int:
    work_root = Path(args.work_root)
    if work_root.exists():
        raise ValueError("R212_ATTEMPT_DIRECTORY_ALREADY_EXISTS")
    identity, identity_sha = _load_identity(args)
    command = [
        # Keep a V2 environment's bin/python symlink intact. Resolving it can
        # escape the venv and launch the base interpreter without locked packages.
        _child_python_executable(), str(Path(__file__).resolve()), "--child",
        "--model-root", args.model_root, "--work-root", args.work_root,
        "--campaign-id", args.campaign_id, "--candidate-commit", args.candidate_commit,
        "--candidate-tree", args.candidate_tree, "--identity-record", args.identity_record,
        "--identity-sha256", identity_sha,
    ]
    environment = dict(os.environ)
    if environment.get("HF_HUB_OFFLINE") != "1" or environment.get("TRANSFORMERS_OFFLINE") != "1":
        raise RuntimeError("R212_OFFLINE_ENV_REQUIRED")
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=environment)
    try:
        stdout, stderr = process.communicate(timeout=60)
    except subprocess.TimeoutExpired as exc:
        process.kill()
        stdout, stderr = process.communicate()
        work_root.mkdir(parents=True, exist_ok=True)
        receipt = {
            "schema_id": "vip07.eg2-direct-modality-experimental-receipt.v1",
            "campaign_id": args.campaign_id,
            "status": "BLOCKED_R213_ACTUAL_MODEL_EXECUTION",
            "stop_reason": "R213_WATCHDOG_TIMEOUT",
            "timeout_seconds": 60,
            "model_loads": "NOT_OBSERVED",
            "model_load_attempts": 1,
            "model_loaded": "NOT_OBSERVED",
            "execution_identity_sha256": identity_sha,
        }
        (work_root / "experimental_failure_receipt.json").write_text(json.dumps(receipt, sort_keys=True, indent=2), encoding="utf-8")
        print(stdout, end="")
        print(stderr, end="", file=sys.stderr)
        return 124
    print(stdout, end="")
    print(stderr, end="", file=sys.stderr)
    return int(process.returncode)


def _child_python_executable() -> str:
    """Return the active interpreter path without resolving a venv symlink."""
    return str(Path(sys.executable).absolute())


def _main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-root", required=True)
    parser.add_argument("--work-root", required=True)
    parser.add_argument("--campaign-id", required=True)
    parser.add_argument("--candidate-commit", required=True)
    parser.add_argument("--candidate-tree", required=True)
    parser.add_argument("--identity-record", required=True)
    parser.add_argument("--identity-sha256", required=True)
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.preflight_only:
        if Path(args.work_root).exists():
            raise ValueError("R212_PREFLIGHT_WORK_ROOT_MUST_BE_ABSENT")
        identity, identity_sha = _load_identity(args)
        runtime_identity = _verify_runtime_identity(args, identity)
        result = run_model_free_preflight(Path(args.model_root).resolve())
        result["runtime_identity"] = runtime_identity
        video_observation = result["video_single"]
        result["representation_contract"] = representation_contract(Path(args.model_root).resolve())
        rep = build_experimental_representation_identity(result["representation_contract"])
        result["representation_identity"] = rep
        if identity.get("representation_identity_sha256") != rep["identity_sha256"]:
            raise ValueError("R212_REPRESENTATION_IDENTITY_MISMATCH")
        result["execution_identity_sha256"] = identity_sha
        result["candidate_commit"] = args.candidate_commit
        result["candidate_tree"] = args.candidate_tree
        print(json.dumps(result, sort_keys=True, indent=2))
        return 0
    if args.child:
        return _child_execute(args)
    return _parent_execute(args)


if __name__ == "__main__":
    raise SystemExit(_main())
