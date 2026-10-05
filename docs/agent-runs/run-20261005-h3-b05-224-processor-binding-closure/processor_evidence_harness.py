#!/usr/bin/env python3
"""One bounded offline CPU repeatability run for the frozen B05-224 artifact."""

from __future__ import annotations

import hashlib
import json
import os
import socket
from pathlib import Path

# Set offline controls before importing Hugging Face libraries.
os.environ.update(
    {
        "DO_NOT_TRACK": "1",
        "HF_DATASETS_OFFLINE": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
    }
)

NETWORK_ATTEMPTS: list[str] = []


def _blocked_network(name):
    def blocked(*args, **kwargs):
        NETWORK_ATTEMPTS.append(name)
        raise RuntimeError(f"offline network guard blocked {name}")

    return blocked


socket.create_connection = _blocked_network("socket.create_connection")
socket.getaddrinfo = _blocked_network("socket.getaddrinfo")
socket.socket.connect = _blocked_network("socket.socket.connect")
socket.socket.connect_ex = _blocked_network("socket.socket.connect_ex")

import numpy as np
import torch
from PIL import Image, ImageDraw
from transformers import SiglipModel, SiglipProcessor


MODEL_ROOT = Path(
    "/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/"
    "7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed"
)
OUTPUT = Path(__file__).with_name("offline-rerun.json")
EXPECTED_WEIGHTS_SHA256 = (
    "2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8"
)
TEXT = "A blue square beside an orange circle."

TEXT_CALL_ARGUMENTS = {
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

IMAGE_CALL_ARGUMENTS = {
    "return_tensors": "pt",
    "do_convert_rgb": True,
    "do_resize": True,
    "size": {"height": 224, "width": 224},
    "resample": 3,
    "default_to_square": True,
    "crop_size": None,
    "do_center_crop": False,
    "do_rescale": True,
    "rescale_factor": 1.0 / 255.0,
    "do_normalize": True,
    "image_mean": [0.5, 0.5, 0.5],
    "image_std": [0.5, 0.5, 0.5],
    "do_pad": False,
    "pad_size": None,
    "data_format": "channels_first",
    "input_data_format": "channels_last",
    "disable_grouping": True,
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _synthetic_image() -> Image.Image:
    image = Image.new("RGB", (320, 240), (236, 238, 240))
    drawing = ImageDraw.Draw(image)
    drawing.rectangle((36, 28, 171, 185), fill=(40, 120, 220))
    drawing.ellipse((184, 54, 278, 148), fill=(230, 142, 30))
    drawing.line((20, 210, 300, 210), fill=(30, 70, 45), width=7)
    return image


def _embedding_pair(processor, model, image):
    # These are the complete explicit argument dictionaries recorded before the run.
    text_inputs = processor(text=TEXT, **TEXT_CALL_ARGUMENTS)
    image_inputs = processor(images=image, **IMAGE_CALL_ARGUMENTS)
    with torch.inference_mode():
        text_output = model.get_text_features(input_ids=text_inputs["input_ids"])
        image_output = model.get_image_features(
            pixel_values=image_inputs["pixel_values"]
        )
    # Transformers 5.17 returns BaseModelOutputWithPooling from these methods.
    text_embedding = text_output.pooler_output
    image_embedding = image_output.pooler_output
    return text_inputs, image_inputs, text_embedding.cpu(), image_embedding.cpu()


def _max_abs_delta(first, other) -> float:
    return float(torch.max(torch.abs(first - other)).item())


def main() -> None:
    if not MODEL_ROOT.is_dir() or MODEL_ROOT.is_symlink():
        raise RuntimeError("expected exact local model root is absent or a symlink")
    weights_path = MODEL_ROOT / "model.safetensors"
    weights_sha256 = _sha256(weights_path)
    if weights_sha256 != EXPECTED_WEIGHTS_SHA256:
        raise RuntimeError("local model weights digest does not match frozen value")

    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    processor = SiglipProcessor.from_pretrained(
        str(MODEL_ROOT), local_files_only=True, trust_remote_code=False
    )
    model = SiglipModel.from_pretrained(
        str(MODEL_ROOT), local_files_only=True, trust_remote_code=False
    ).to("cpu")
    model.eval()
    image = _synthetic_image()
    image_pixels_sha256 = hashlib.sha256(image.tobytes()).hexdigest()

    first = _embedding_pair(processor, model, image)
    run_pairs = [first]
    for _ in range(2):
        run_pairs.append(_embedding_pair(processor, model, image))

    text_deltas = [_max_abs_delta(first[2], item[2]) for item in run_pairs[1:]]
    image_deltas = [_max_abs_delta(first[3], item[3]) for item in run_pairs[1:]]
    all_deltas = text_deltas + image_deltas
    observed_bos_id = processor.tokenizer.bos_token_id
    observed_eos_id = processor.tokenizer.eos_token_id
    configured_bos_id = model.config.text_config.bos_token_id
    configured_eos_id = model.config.text_config.eos_token_id
    token_values = set(int(value) for value in first[0]["input_ids"][0].tolist())
    warning_ids = {49406, 49407}

    result = {
        "schema": "h3-b05-224-processor-binding-offline-rerun.v1",
        "status": "PASS" if max(all_deltas) <= 1e-6 else "FAIL_REPEATABILITY",
        "execution": {
            "attempt_history": [
                {
                    "attempt": 1,
                    "status": "ABORTED_BEFORE_REPEATABILITY",
                    "failure": "Feature methods returned BaseModelOutputWithPooling; initial harness treated them as tensors.",
                    "processor_calls_completed": True,
                    "embeddings_or_repeats_completed": False,
                    "network_attempts": 0,
                    "downloads_performed": False
                },
                {
                    "attempt": 2,
                    "status": "ABORTED_DURING_RECEIPT_FINALIZATION",
                    "failure": "SiglipConfig exposes BOS/EOS through text_config rather than top-level fields.",
                    "processor_calls_completed": True,
                    "embeddings_and_repeats_completed": True,
                    "receipt_written": False,
                    "network_attempts": 0,
                    "downloads_performed": False
                },
                {
                    "attempt": 3,
                    "status": "BOUNDED_OFFLINE_REPEATABILITY_RUN",
                    "failure": None
                }
            ],
            "device": "cpu",
            "torch_num_threads": torch.get_num_threads(),
            "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
            "total_runs": len(run_pairs),
            "repeats": len(run_pairs) - 1,
            "network_attempt_guard": {
                "guarded_socket_apis": [
                    "socket.create_connection",
                    "socket.getaddrinfo",
                    "socket.socket.connect",
                    "socket.socket.connect_ex",
                ],
                "attempts": NETWORK_ATTEMPTS,
                "attempt_count": len(NETWORK_ATTEMPTS),
            },
            "downloads_performed": False,
            "model_root": str(MODEL_ROOT),
            "weights_sha256": weights_sha256,
        },
        "inputs": {
            "text": TEXT,
            "synthetic_image_recipe": {
                "mode": "RGB",
                "canvas_size": [320, 240],
                "background_rgb": [236, 238, 240],
                "operations": [
                    {"shape": "rectangle", "bounds_xyxy": [36, 28, 171, 185], "fill_rgb": [40, 120, 220]},
                    {"shape": "ellipse", "bounds_xyxy": [184, 54, 278, 148], "fill_rgb": [230, 142, 30]},
                    {"shape": "line", "points_xy": [20, 210, 300, 210], "fill_rgb": [30, 70, 45], "width": 7},
                ],
            },
            "image_pixel_bytes_sha256": image_pixels_sha256,
        },
        "observed_processor": {
            "processor_class": type(processor).__name__,
            "tokenizer_class": type(processor.tokenizer).__name__,
            "image_processor_class": type(processor.image_processor).__name__,
            "text_tensor_keys": sorted(first[0].keys()),
            "text_input_ids_shape": list(first[0]["input_ids"].shape),
            "text_attention_mask_present": "attention_mask" in first[0],
            "image_tensor_keys": sorted(first[1].keys()),
            "image_pixel_values_shape": list(first[1]["pixel_values"].shape),
            "image_pixel_values_dtype": str(first[1]["pixel_values"].dtype),
        },
        "bos_eos_observation": {
            "warning_preserved": "Transformers warned that config bos_token_id=49406 and eos_token_id=49407 exceed vocab_size=32000.",
            "warning_ids": sorted(warning_ids),
            "tokenizer_bos_token_id": observed_bos_id,
            "tokenizer_eos_token_id": observed_eos_id,
            "model_config_bos_token_id": configured_bos_id,
            "model_config_eos_token_id": configured_eos_id,
            "warning_ids_present_in_input_ids": sorted(token_values & warning_ids),
            "processor_call_fallback_dependency": False,
            "disposition": "Processor call passes add_special_tokens=True explicitly and receives token IDs from the locally loaded tokenizer; it does not ask the model configuration to infer/fallback BOS or EOS IDs. Warning remains unsuppressed and is reported above.",
        },
        "repeatability": {
            "threshold": 1e-6,
            "metric": "maximum absolute elementwise embedding difference versus run 0",
            "text_max_abs_differences": text_deltas,
            "image_max_abs_differences": image_deltas,
            "max_abs_difference": max(all_deltas),
            "pass": max(all_deltas) <= 1e-6,
            "benchmark_quality_evidence": False,
        },
        "explicit_call_arguments": {
            "processor_load": {
                "local_files_only": True,
                "trust_remote_code": False,
            },
            "text": TEXT_CALL_ARGUMENTS,
            "image": IMAGE_CALL_ARGUMENTS,
        },
    }
    OUTPUT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    if NETWORK_ATTEMPTS:
        raise RuntimeError(f"network guard observed attempts: {NETWORK_ATTEMPTS}")
    if max(all_deltas) > 1e-6:
        raise RuntimeError("repeatability exceeded 1e-6")
    if warning_ids & token_values:
        raise RuntimeError("input token IDs rely on warned model-config BOS/EOS values")
    print(json.dumps({"status": result["status"], "max_abs_difference": max(all_deltas), "network_attempts": len(NETWORK_ATTEMPTS)}))


if __name__ == "__main__":
    main()
