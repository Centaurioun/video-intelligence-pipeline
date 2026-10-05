#!/usr/bin/env python3
"""Single-process, offline Gen3 SigLIP processor-binding certification."""

from __future__ import annotations

import hashlib
import importlib.metadata
import importlib.util
import json
import os
import platform
import re
import socket
import sys
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


RUN_DIR = Path(__file__).resolve().parent
REPO_ROOT = RUN_DIR.parents[2]
MODEL_ROOT = Path(
    "/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/"
    "7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed"
)
REVISION = "7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed"
MODEL_ID = "google/siglip-base-patch16-224"
EXPECTED_WEIGHT_SHA256 = "2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8"
EXPECTED_PROCESSOR_DIGEST = "4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980"
EXPECTED_IMAGE_PREPROCESSING_DIGEST = "d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a"
EXPECTED_ASSET_DIGESTS = {
    "config.json": "cd85b3d28829722820bcb89a2cfbb4160e55fd359249a3044da724166a8d9688",
    "preprocessor_config.json": "d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a",
    "tokenizer.json": "c6e405cb7c670d56636a9402c81023a55bc6c3c53d89cf02b92f5c5005bfe920",
    "tokenizer_config.json": "d6423dae508cc3a129d22ea443841c111832a1a73125b8f25ea8736951698bcb",
    "special_tokens_map.json": "2b6a1ff67a27e0df9ac0c7d93250fc0d87431c7b366b3d5669217104f9088a26",
    "spiece.model": "1e5036bed065526c3c212dfbe288752391797c4bb1a284aa18c9a0b23fcaf8ec",
}
TEXT = "A blue square beside an orange circle."
TEXT_KWARGS = {
    "padding": "max_length",
    "truncation": True,
    "max_length": 64,
    "return_tensors": "pt",
    "add_special_tokens": True,
    "stride": 0,
    "is_split_into_words": False,
    "pad_to_multiple_of": None,
    "padding_side": "right",
    "return_token_type_ids": False,
    "return_attention_mask": False,
    "return_overflowing_tokens": False,
    "return_special_tokens_mask": False,
    "return_offsets_mapping": False,
    "return_length": False,
    "verbose": True,
}
IMAGE_KWARGS = {
    "return_tensors": "pt",
    "do_convert_rgb": True,
    "do_resize": True,
    "size": {"height": 224, "width": 224},
    "resample": 3,
    "default_to_square": True,
    "crop_size": None,
    "do_center_crop": False,
    "do_rescale": True,
    "rescale_factor": 0.00392156862745098,
    "do_normalize": True,
    "image_mean": [0.5, 0.5, 0.5],
    "image_std": [0.5, 0.5, 0.5],
    "do_pad": False,
    "pad_size": None,
    "data_format": "channels_first",
    "input_data_format": "channels_last",
    "disable_grouping": True,
}
PROCESSOR_LOAD_KWARGS = {"local_files_only": True, "trust_remote_code": False}
OFFLINE_ENV = {
    "DO_NOT_TRACK": "1",
    "HF_DATASETS_OFFLINE": "1",
    "HF_HUB_DISABLE_TELEMETRY": "1",
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1",
}
EXPECTED_PACKAGE_VERSIONS = {
    "torch": "2.14.0",
    "transformers": "5.17.0",
    "numpy": "2.5.3",
    "Pillow": "12.3.0",
    "sentencepiece": "0.2.2",
    "tokenizers": "0.23.2",
}
for _name, _value in OFFLINE_ENV.items():
    os.environ[_name] = _value

PROCESS_START_UTC = datetime.now(timezone.utc).isoformat()
PROCESS_START_MONOTONIC = time.monotonic()
NETWORK_ATTEMPTS: list[dict[str, str]] = []
WARNING_STREAM: list[dict[str, Any]] = []
STDERR_STREAM: list[str] = []
HF_WARNING_RECORDS: list[dict[str, str]] = []
MODEL_LOAD_EVENTS: list[dict[str, Any]] = []
REPEAT_EVALUATIONS: list[dict[str, Any]] = []
DOWNLOADS_PERFORMED = False
PROTECTED_MEDIA_USED = False
PROCESSOR_BINDING: dict[str, Any] = {
    "configured_image_processor_class": None,
    "runtime_image_processor_class": None,
}


def _blocked_network(api_name: str):
    def blocked(*args: Any, **kwargs: Any) -> Any:
        NETWORK_ATTEMPTS.append({"api": api_name, "attempted_at_utc": _utc_now()})
        raise RuntimeError(f"offline network guard blocked {api_name}")

    return blocked


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


# Install guards before importing Transformers, Torch, or any model code.
socket.create_connection = _blocked_network("socket.create_connection")
socket.getaddrinfo = _blocked_network("socket.getaddrinfo")
socket.socket.connect = _blocked_network("socket.socket.connect")
socket.socket.connect_ex = _blocked_network("socket.socket.connect_ex")

import urllib.request  # noqa: E402  (network guard is deliberately installed first)

urllib.request.urlopen = _blocked_network("urllib.request.urlopen")


class _StderrCapture:
    """Capture warning output while forwarding stderr unchanged."""

    def __init__(self, original: Any) -> None:
        self.original = original
        self.encoding = getattr(original, "encoding", "utf-8")

    def write(self, value: str) -> int:
        STDERR_STREAM.append(value)
        return self.original.write(value)

    def flush(self) -> None:
        self.original.flush()

    def __getattr__(self, name: str) -> Any:
        return getattr(self.original, name)


sys.stderr = _StderrCapture(sys.stderr)
_original_showwarning = warnings.showwarning


def _tee_python_warning(message: Any, category: Any, filename: str, lineno: int, file: Any = None, line: Any = None) -> None:
    WARNING_STREAM.append(
        {
            "kind": "python-warning",
            "category": category.__name__,
            "message": str(message),
            "filename": filename,
            "lineno": lineno,
        }
    )
    _original_showwarning(message, category, filename, lineno, file=file, line=line)


warnings.simplefilter("always")
warnings.showwarning = _tee_python_warning


def _capture_transformers_warning_records() -> None:
    """Capture HF warning records while retaining ordinary logger output."""
    import logging

    class TeeWarningHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            if record.levelno >= logging.WARNING:
                HF_WARNING_RECORDS.append({"logger": record.name, "message": record.getMessage()})

    logging.getLogger("transformers").addHandler(TeeWarningHandler())


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _digest_processor_assets() -> str:
    digest = hashlib.sha256()
    for name in sorted(EXPECTED_ASSET_DIGESTS):
        digest.update(name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(_sha256(MODEL_ROOT / name).encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def _synthetic_image(Image: Any, ImageDraw: Any) -> Any:
    image = Image.new("RGB", (320, 240), (236, 238, 240))
    drawing = ImageDraw.Draw(image)
    drawing.rectangle((36, 28, 171, 185), fill=(40, 120, 220))
    drawing.ellipse((184, 54, 278, 148), fill=(230, 142, 30))
    drawing.line((20, 210, 300, 210), fill=(30, 70, 45), width=7)
    return image


def _as_embedding(output: Any) -> Any:
    pooled = getattr(output, "pooler_output", None)
    if pooled is None:
        raise RuntimeError(f"MISSING_POOLER_OUTPUT:{type(output).__name__}")
    return pooled.detach().to("cpu").float()


def _evaluate_once(processor: Any, model: Any, image: Any, torch: Any, normalize: Any) -> dict[str, Any]:
    text_inputs = processor(text=TEXT, **TEXT_KWARGS)
    image_inputs = processor(images=image, **IMAGE_KWARGS)
    with torch.inference_mode():
        text_output = model.get_text_features(input_ids=text_inputs["input_ids"])
        image_output = model.get_image_features(pixel_values=image_inputs["pixel_values"])
    raw_text = _as_embedding(text_output).numpy()
    raw_image = _as_embedding(image_output).numpy()
    final_text = normalize(raw_text)
    final_image = normalize(raw_image)
    return {
        "text_inputs": text_inputs,
        "image_inputs": image_inputs,
        "raw_text": raw_text,
        "raw_image": raw_image,
        "final_text": final_text,
        "final_image": final_image,
    }


def _tensor_metadata(item: Any) -> dict[str, Any]:
    return {key: {"shape": list(value.shape), "dtype": str(value.dtype)} for key, value in item.items()}


def _normalization_norms(values: Any, np: Any) -> list[float]:
    return np.linalg.norm(values.astype(np.float64), axis=1).tolist()


def _write_json(name: str, data: dict[str, Any]) -> None:
    target = RUN_DIR / name
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False, default=str) + "\n", encoding="utf-8")
    temporary.replace(target)


def _failure_artifacts(error: BaseException, started: str, elapsed: float) -> None:
    common = {
        "schema": "h3-b05-224-gen3-execution-record.v1",
        "status": "B05_224_PROCESSOR_BINDING_GEN3_FAILED",
        "task": "H3-B05-224-PROCESSOR-BINDING-CLEAN-CERTIFICATION-GEN3",
        "process": {"pid": os.getpid(), "start_timestamp_utc": started, "end_timestamp_utc": _utc_now(), "elapsed_seconds": elapsed, "command": [sys.executable, *sys.argv]},
        "error": {"type": type(error).__name__, "message": str(error)},
        "model_load_events": MODEL_LOAD_EVENTS,
        "processor_binding": PROCESSOR_BINDING,
        "repeat_evaluations": REPEAT_EVALUATIONS,
        "warning_stream": WARNING_STREAM,
        "raw_stderr_stream": "".join(STDERR_STREAM),
        "network_attempts": NETWORK_ATTEMPTS,
        "downloads": DOWNLOADS_PERFORMED,
        "protected_media": PROTECTED_MEDIA_USED,
    }
    _write_json("execution-record.json", common)
    _write_json(
        "warning-disposition.json",
        {
            "schema": "h3-b05-224-gen3-warning-disposition.v1",
            "warning_stream": WARNING_STREAM,
            "transformers_warning_records": HF_WARNING_RECORDS,
            "warned_ids": sorted({int(match.group(1)) for item in HF_WARNING_RECORDS if (match := re.search(r"got\s+(49406|49407)\b", item["message"]))}),
            "contract_effect_disposition": "UNRESOLVED_BECAUSE_MODEL_PROCESS_FAILED",
        },
    )
    _write_json(
        "receipt.json",
        {
            "TASK": "H3-B05-224-PROCESSOR-BINDING-CLEAN-CERTIFICATION-GEN3",
            "STATUS": "B05_224_PROCESSOR_BINDING_GEN3_FAILED",
            "MODEL": MODEL_ID,
            "REVISION": REVISION,
            "PROBLEMS": [f"{type(error).__name__}:{error}"],
        },
    )


def main() -> int:
    started = PROCESS_START_UTC
    begin = time.monotonic()
    try:
        if not MODEL_ROOT.is_dir() or MODEL_ROOT.is_symlink():
            raise RuntimeError("EXPECTED_MODEL_ROOT_ABSENT_OR_SYMLINK")
        observed_asset_bytes = {
            name: (MODEL_ROOT / name).read_bytes() for name in EXPECTED_ASSET_DIGESTS
        }
        observed_asset_digests = {
            name: hashlib.sha256(content).hexdigest()
            for name, content in observed_asset_bytes.items()
        }
        if observed_asset_digests != EXPECTED_ASSET_DIGESTS:
            raise RuntimeError(f"PROCESSOR_ASSET_DIGEST_MISMATCH:{observed_asset_digests}")
        observed_processor_digest = _digest_processor_assets()
        if observed_processor_digest != EXPECTED_PROCESSOR_DIGEST:
            raise RuntimeError(f"PROCESSOR_DIGEST_MISMATCH:{observed_processor_digest}")
        observed_image_digest = hashlib.sha256(
            observed_asset_bytes["preprocessor_config.json"]
        ).hexdigest()
        if observed_image_digest != EXPECTED_IMAGE_PREPROCESSING_DIGEST:
            raise RuntimeError(f"IMAGE_PREPROCESSING_DIGEST_MISMATCH:{observed_image_digest}")
        observed_weight_digest = _sha256(MODEL_ROOT / "model.safetensors")
        if observed_weight_digest != EXPECTED_WEIGHT_SHA256:
            raise RuntimeError(f"WEIGHT_DIGEST_MISMATCH:{observed_weight_digest}")

        for name, expected in OFFLINE_ENV.items():
            if os.environ.get(name) != expected:
                raise RuntimeError(f"OFFLINE_ENV_MISMATCH:{name}")

        frozen_config = json.loads((RUN_DIR / "frozen-config.json").read_text(encoding="utf-8"))
        torchvision_spec = importlib.util.find_spec("torchvision")
        if (torchvision_spec is None) != (frozen_config["runtime"]["torchvision_status"] == "ABSENT"):
            raise RuntimeError(f"TORCHVISION_PRESENCE_MISMATCH:{None if torchvision_spec is None else torchvision_spec.origin}")

        # Imports happen only after offline variables and socket guards are active.
        import numpy as np  # noqa: E402
        import torch  # noqa: E402
        from PIL import Image, ImageDraw  # noqa: E402
        from transformers import SiglipImageProcessor, SiglipModel, SiglipProcessor, SiglipTokenizer  # noqa: E402

        _capture_transformers_warning_records()

        observed_package_versions = {name: importlib.metadata.version(name) for name in EXPECTED_PACKAGE_VERSIONS}
        if observed_package_versions != EXPECTED_PACKAGE_VERSIONS:
            raise RuntimeError(f"RUNTIME_PACKAGE_VERSION_MISMATCH:{observed_package_versions}")
        if tuple(sys.version_info[:3]) != (3, 14, 7):
            raise RuntimeError(f"PYTHON_VERSION_MISMATCH:{sys.version_info[:3]}")
        observed_environment = {
            "python_version": list(sys.version_info[:3]),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "torchvision_status": "ABSENT" if torchvision_spec is None else "PRESENT",
            "package_versions": observed_package_versions,
        }
        if observed_environment != frozen_config["runtime"]["environment_identity"]:
            raise RuntimeError(f"RUNTIME_ENVIRONMENT_IDENTITY_MISMATCH:{observed_environment}")

        sys.path.insert(0, str(REPO_ROOT / "experiments"))
        from persistent_local_index.embedding import l2_normalize  # noqa: E402

        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
        expected_configured_image_class = frozen_config["model"]["configured_image_processor_class"]
        configured_image_class = json.loads(
            observed_asset_bytes["preprocessor_config.json"]
        )["image_processor_type"]
        PROCESSOR_BINDING["configured_image_processor_class"] = configured_image_class
        if configured_image_class != expected_configured_image_class:
            raise RuntimeError(f"CONFIGURED_IMAGE_PROCESSOR_CLASS_MISMATCH:{configured_image_class}")
        processor = SiglipProcessor.from_pretrained(str(MODEL_ROOT), **PROCESSOR_LOAD_KWARGS)
        if not isinstance(processor.tokenizer, SiglipTokenizer):
            raise RuntimeError(f"TOKENIZER_CLASS_MISMATCH:{type(processor.tokenizer).__name__}")
        runtime_image_class = type(processor.image_processor).__name__
        PROCESSOR_BINDING["runtime_image_processor_class"] = runtime_image_class
        expected_runtime_image_class = frozen_config["model"]["expected_runtime_image_processor_class"]
        if runtime_image_class != expected_runtime_image_class:
            raise RuntimeError(f"RUNTIME_IMAGE_PROCESSOR_CLASS_MISMATCH:{runtime_image_class}")

        load_event = {"event": "SiglipModel.from_pretrained", "count": 1, "started_at_utc": _utc_now(), "root": str(MODEL_ROOT), "local_files_only": True, "trust_remote_code": False, "status": "STARTED"}
        MODEL_LOAD_EVENTS.append(load_event)
        model = SiglipModel.from_pretrained(str(MODEL_ROOT), **PROCESSOR_LOAD_KWARGS).to("cpu")
        load_event["completed_at_utc"] = _utc_now()
        load_event["status"] = "COMPLETED"
        model.eval()
        runtime_model_config = {
            "architectures": model.config.architectures,
            "model_type": model.config.model_type,
            "text": {
                "model_type": model.config.text_config.model_type,
                "vocab_size": model.config.text_config.vocab_size,
                "hidden_size": model.config.text_config.hidden_size,
                "projection_size": model.config.text_config.projection_size,
                "max_position_embeddings": model.config.text_config.max_position_embeddings,
                "bos_token_id": model.config.text_config.bos_token_id,
                "eos_token_id": model.config.text_config.eos_token_id,
            },
            "vision": {
                "model_type": model.config.vision_config.model_type,
                "hidden_size": model.config.vision_config.hidden_size,
                "image_size": model.config.vision_config.image_size,
                "patch_size": model.config.vision_config.patch_size,
            },
        }
        expected_config = {
            "architectures": ["SiglipModel"],
            "model_type": "siglip",
            "text": {"model_type": "siglip_text_model", "vocab_size": 32000, "hidden_size": 768, "projection_size": 768, "max_position_embeddings": 64},
            "vision": {"model_type": "siglip_vision_model", "hidden_size": 768, "image_size": 224, "patch_size": 16},
        }
        for section, expected in expected_config.items():
            if section == "text":
                observed = {key: runtime_model_config[section][key] for key in expected}
            elif section == "vision":
                observed = {key: runtime_model_config[section][key] for key in expected}
            else:
                observed = runtime_model_config[section]
            if observed != expected:
                raise RuntimeError(f"MODEL_CONFIG_DERIVED_VALUE_MISMATCH:{section}:{observed}")
        image = _synthetic_image(Image, ImageDraw)
        image_pixel_bytes_sha256 = hashlib.sha256(image.tobytes()).hexdigest()

        pairs = []
        for evaluation_index in range(2):
            pair = _evaluate_once(processor, model, image, torch, l2_normalize)
            pairs.append(pair)
            REPEAT_EVALUATIONS.append(
                {"evaluation_index": evaluation_index, "timestamp_utc": _utc_now(), "same_text": True, "same_image_pixel_sha256": image_pixel_bytes_sha256}
            )

        first = pairs[0]
        token_ids = [int(value) for value in first["text_inputs"]["input_ids"][0].tolist()]
        expected_warned_ids = [49406, 49407]
        raw_warning_stderr = "".join(STDERR_STREAM)
        fallback_warning_visible = (
            "SiglipImageProcessor" in raw_warning_stderr
            and "falling back to `SiglipImageProcessorPil`" in raw_warning_stderr
        )
        warning_messages = [item["message"] for item in HF_WARNING_RECORDS]
        matching_records = [
            message
            for message in warning_messages
            if "Model config:" in message
            and "must be `None` or an integer within the vocabulary" in message
            and re.search(r"\b(bos|eos)_token_id\b", message)
        ]
        warned_ids = sorted(
            {
                int(match.group(1))
                for message in matching_records
                if (match := re.search(r"got\s+(49406|49407)\b", message))
            }
        )
        configured_bos = model.config.text_config.bos_token_id
        configured_eos = model.config.text_config.eos_token_id
        tokenizer_bos = processor.tokenizer.bos_token_id
        tokenizer_eos = processor.tokenizer.eos_token_id
        if warned_ids != expected_warned_ids:
            raise RuntimeError(f"EXPECTED_BOS_EOS_WARNING_NOT_OBSERVED:{warned_ids}")
        if (configured_bos, configured_eos) != (49406, 49407):
            raise RuntimeError(f"MODEL_CONFIG_BOS_EOS_MISMATCH:{configured_bos}:{configured_eos}")
        if (tokenizer_bos, tokenizer_eos) != (None, 1):
            raise RuntimeError(f"TOKENIZER_BOS_EOS_MISMATCH:{tokenizer_bos}:{tokenizer_eos}")
        text_repeat = float(np.max(np.abs(pairs[0]["raw_text"] - pairs[1]["raw_text"])))
        image_repeat = float(np.max(np.abs(pairs[0]["raw_image"] - pairs[1]["raw_image"])))
        text_final_repeat = float(np.max(np.abs(pairs[0]["final_text"] - pairs[1]["final_text"])))
        image_final_repeat = float(np.max(np.abs(pairs[0]["final_image"] - pairs[1]["final_image"])))
        max_repeat = max(text_repeat, image_repeat, text_final_repeat, image_final_repeat)
        normalized_norms = {
            "text": [_normalization_norms(pair["final_text"], np) for pair in pairs],
            "image": [_normalization_norms(pair["final_image"], np) for pair in pairs],
        }
        shapes = {
            "input_ids": list(first["text_inputs"]["input_ids"].shape),
            "pixel_values": list(first["image_inputs"]["pixel_values"].shape),
            "raw_text": list(first["raw_text"].shape),
            "raw_image": list(first["raw_image"].shape),
            "final_text": list(first["final_text"].shape),
            "final_image": list(first["final_image"].shape),
        }
        dtypes = {
            "input_ids": str(first["text_inputs"]["input_ids"].dtype),
            "pixel_values": str(first["image_inputs"]["pixel_values"].dtype),
            "raw_text": str(first["raw_text"].dtype),
            "raw_image": str(first["raw_image"].dtype),
            "final_text": str(first["final_text"].dtype),
            "final_image": str(first["final_image"].dtype),
        }
        finite_nonzero = {
            "raw_text": bool(np.isfinite(first["raw_text"]).all() and np.any(first["raw_text"] != 0)),
            "raw_image": bool(np.isfinite(first["raw_image"]).all() and np.any(first["raw_image"] != 0)),
            "final_text": bool(np.isfinite(first["final_text"]).all() and np.any(first["final_text"] != 0)),
            "final_image": bool(np.isfinite(first["final_image"]).all() and np.any(first["final_image"] != 0)),
        }
        norm_errors = [abs(value - 1.0) for kind in normalized_norms.values() for repeat in kind for value in repeat]
        contract_checks = {
            "text_shape": shapes["raw_text"] == [1, 768] and shapes["final_text"] == [1, 768],
            "image_shape": shapes["raw_image"] == [1, 768] and shapes["final_image"] == [1, 768],
            "float32": all(dtypes[key] == "float32" for key in ("raw_text", "raw_image", "final_text", "final_image")),
            "finite_nonzero": all(finite_nonzero.values()),
            "normalization_l2_error": max(norm_errors, default=float("inf")) <= 1e-5,
            "repeatability": max_repeat <= 1e-6,
            "network_attempts_zero": not NETWORK_ATTEMPTS,
            "warned_ids_absent_from_input_ids": not (set(warned_ids) & set(token_ids)),
            "warning_stream_contains_exact_warned_ids": warned_ids == expected_warned_ids,
            "processor_fallback_warning_visible": fallback_warning_visible,
        }
        if not all(contract_checks.values()):
            raise RuntimeError(f"OUTPUT_CONTRACT_CHECK_FAILED:{contract_checks}")

        process_end_utc = _utc_now()
        execution = {
            "schema": "h3-b05-224-gen3-execution-record.v1",
            "status": "PASS",
            "task": "H3-B05-224-PROCESSOR-BINDING-CLEAN-CERTIFICATION-GEN3",
            "process": {"pid": os.getpid(), "start_timestamp_utc": started, "end_timestamp_utc": process_end_utc, "command": [sys.executable, *sys.argv], "harness_sha256": _sha256(Path(__file__))},
            "runtime": {"device": "cpu", **observed_environment, "python": sys.version, "torch_num_threads": torch.get_num_threads(), "deterministic_algorithms": torch.are_deterministic_algorithms_enabled()},
            "model": {"identity": MODEL_ID, "revision": REVISION, "root": str(MODEL_ROOT), "weights_sha256": observed_weight_digest, "processor_digest": observed_processor_digest, "image_preprocessing_digest": observed_image_digest, "model_class": type(model).__name__},
            "inputs": {"text": TEXT, "input_ids": token_ids, "synthetic_image_recipe": "frozen-config.json#/image/input", "image_pixel_bytes_sha256": image_pixel_bytes_sha256},
            "processor": {"processor_class": type(processor).__name__, "tokenizer_class": type(processor.tokenizer).__name__, "configured_image_processor_class": configured_image_class, "runtime_image_processor_class": runtime_image_class, "configured_class_source": "hash-verified local preprocessor_config.json#/image_processor_type", "declared_image_processor_config": processor.image_processor.to_dict(), "tokenizer_config": processor.tokenizer.init_kwargs, "text_tensors": _tensor_metadata(first["text_inputs"]), "image_tensors": _tensor_metadata(first["image_inputs"]), "text_kwargs": TEXT_KWARGS, "image_kwargs": IMAGE_KWARGS, "load_kwargs": PROCESSOR_LOAD_KWARGS},
            "model_config_derived_values": runtime_model_config,
            "warnings": WARNING_STREAM,
            "processor_fallback_warning_visible": fallback_warning_visible,
            "transformers_warning_records": HF_WARNING_RECORDS,
            "raw_warning_stderr_stream": raw_warning_stderr,
            "network_attempts": NETWORK_ATTEMPTS,
            "downloads": DOWNLOADS_PERFORMED,
            "protected_media": PROTECTED_MEDIA_USED,
            "model_load_events": MODEL_LOAD_EVENTS,
            "repeat_evaluations": REPEAT_EVALUATIONS,
            "checks": contract_checks,
            "elapsed_seconds": time.monotonic() - begin,
        }
        embedding_contract = {
            "schema": "h3-b05-224-gen3-embedding-contract.v1",
            "status": "PASS",
            "shapes": shapes,
            "dtypes": dtypes,
            "finite_nonzero": finite_nonzero,
            "normalization": {"implementation": "persistent_local_index.embedding.l2_normalize", "algorithm": "row-wise L2; float64 norm accumulation; contiguous float32 output", "norms": normalized_norms, "max_absolute_l2_error": max(norm_errors)},
            "repeatability": {"repeat_evaluations_total": 2, "raw_text_max_abs_difference": text_repeat, "raw_image_max_abs_difference": image_repeat, "final_text_max_abs_difference": text_final_repeat, "final_image_max_abs_difference": image_final_repeat, "maximum_absolute_difference": max_repeat, "tolerance": 1e-6, "passed": max_repeat <= 1e-6},
            "raw_embeddings": {"text": [pair["raw_text"].tolist() for pair in pairs], "image": [pair["raw_image"].tolist() for pair in pairs]},
            "final_embeddings": {"text": [pair["final_text"].tolist() for pair in pairs], "image": [pair["final_image"].tolist() for pair in pairs]},
        }
        warning_disposition = {
            "schema": "h3-b05-224-gen3-warning-disposition.v1",
            "warning_stream": WARNING_STREAM,
            "transformers_warning_records": HF_WARNING_RECORDS,
            "raw_stderr_stream": raw_warning_stderr,
            "warned_ids": warned_ids,
            "processor_fallback_warning_visible": fallback_warning_visible,
            "exact_input_token_ids": token_ids,
            "tokenizer_configured_bos_token_id": tokenizer_bos,
            "tokenizer_configured_eos_token_id": tokenizer_eos,
            "model_config_bos_token_id": configured_bos,
            "model_config_eos_token_id": configured_eos,
            "warning_ids_present_in_input_ids": sorted(set(warned_ids) & set(token_ids)),
            "warning_unsuppressed": True,
            "processor_fallback_or_contract_effect": False,
            "contract_effect_disposition": "WARNING_DID_NOT_CHANGE_FROZEN_PROCESSOR_OR_OUTPUT_CONTRACT; warned model-config IDs were absent from the exact tokenizer input IDs; warning preserved unsuppressed.",
        }
        _write_json("execution-record.json", execution)
        _write_json("embedding-contract.json", embedding_contract)
        _write_json("warning-disposition.json", warning_disposition)
        print(json.dumps({"status": "PASS", "pid": os.getpid(), "repeatability_max_abs": max_repeat, "network_attempts": len(NETWORK_ATTEMPTS)}))
        return 0
    except BaseException as error:
        _failure_artifacts(error, started, time.monotonic() - begin)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
