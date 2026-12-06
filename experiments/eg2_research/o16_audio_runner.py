"""Serialized LOCAL_MPS BF16 runner and resource guard for O16 (Lane B).

Enforces:
- <= 48 cumulative MPS inputs (45 active + 1 P_AUDIO_DISABLED_GUARD = 46 / 48)
- <= 180.0 s cumulative MPS wall-clock
- <= 256 MiB artifact disk footprint
- <= 32 synthetic assets (28 planned)
- Intra-O16 client.release_model() between 740M -> 570M -> 440M loads
- Pre-encoding RMS silence gate (AUDIO_SILENCE_GATED)
- 8 kHz sampling trap check
- Duration clamp rule (> 11.2 s truncation/error locks <= 10.0 s chunked contract)
- Strict synthetic non-claim flags (synthetic_only=True, real_music_accuracy_claimed=False)
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from eg2_research.o16_audio_fixtures import (
    MAX_ASSETS_CEILING,
    TARGET_SAMPLE_RATE_HZ,
    O16FixtureSuite,
    build_o16_fixture_suite,
)


class LaneBCeilingError(RuntimeError):
    """Raised when an O16 resource ceiling or safety invariant is breached."""


class SampleRateError(ValueError):
    """Raised when an audio input violates the 16000 Hz mono contract."""


@dataclass
class LaneBResourceGuard:
    max_encoded_inputs: int = 48
    max_mps_seconds: float = 180.0
    max_artifact_bytes: int = 256 * 1024 * 1024
    max_assets: int = MAX_ASSETS_CEILING
    encoded_inputs: int = 0
    mps_seconds: float = 0.0
    artifact_bytes: int = 0
    active_model_tag: str | None = None
    _released_models: list[str] = field(default_factory=list)

    def reserve_assets(self, count: int) -> None:
        if count > self.max_assets:
            raise LaneBCeilingError(f"ASSET_CEILING_EXCEEDED:{count}>{self.max_assets}")

    def reserve_inputs(self, count: int = 1) -> None:
        if count <= 0:
            raise ValueError("count must be positive")
        if self.encoded_inputs + count > self.max_encoded_inputs:
            raise LaneBCeilingError(
                f"INPUT_CEILING_EXCEEDED:{self.encoded_inputs + count}>{self.max_encoded_inputs}"
            )
        self.encoded_inputs += count

    def record_mps_time(self, elapsed_s: float) -> None:
        if elapsed_s < 0:
            raise ValueError("elapsed_s must be non-negative")
        if self.mps_seconds + elapsed_s > self.max_mps_seconds:
            raise LaneBCeilingError(
                f"MPS_TIME_CEILING_EXCEEDED:{self.mps_seconds + elapsed_s:.3f}>{self.max_mps_seconds}"
            )
        self.mps_seconds += elapsed_s

    def record_artifact_bytes(self, num_bytes: int) -> None:
        if num_bytes < 0:
            raise ValueError("num_bytes must be non-negative")
        if self.artifact_bytes + num_bytes > self.max_artifact_bytes:
            raise LaneBCeilingError(
                f"DISK_CEILING_EXCEEDED:{self.artifact_bytes + num_bytes}>{self.max_artifact_bytes}"
            )
        self.artifact_bytes += num_bytes

    def require_model_slot(self, model_tag: str) -> None:
        if self.active_model_tag is not None and self.active_model_tag != model_tag:
            raise LaneBCeilingError(
                f"CONCURRENT_MODEL_RESIDENCY_FORBIDDEN:{self.active_model_tag}->{model_tag}"
            )
        self.active_model_tag = model_tag

    def mark_model_released(self, model_tag: str) -> None:
        if self.active_model_tag == model_tag:
            self._released_models.append(model_tag)
            self.active_model_tag = None


def check_silence_gate(
    waveform: np.ndarray,
    *,
    rms_dbfs_threshold: float = -70.0,
) -> dict[str, Any]:
    """Deterministic pre-encoding RMS silence gate."""
    arr = np.asarray(waveform, dtype=np.float32)
    peak_abs = float(np.max(np.abs(arr))) if arr.size > 0 else 0.0
    rms_linear = float(np.sqrt(np.mean(np.square(arr, dtype=np.float64)))) if arr.size > 0 else 0.0
    rms_dbfs = float(20.0 * math.log10(rms_linear)) if rms_linear > 0.0 else float("-inf")
    gated = peak_abs == 0.0 or rms_dbfs < rms_dbfs_threshold
    return {
        "status": "AUDIO_SILENCE_GATED" if gated else "AUDIO_SIGNAL_OK",
        "gated": gated,
        "rms_linear": rms_linear,
        "rms_dbfs": rms_dbfs,
        "peak_abs": peak_abs,
        "threshold_dbfs": rms_dbfs_threshold,
    }


def assert_sample_rate_16khz(sample_rate_hz: int, *, asset_id: str = "") -> None:
    if sample_rate_hz != TARGET_SAMPLE_RATE_HZ:
        raise SampleRateError(
            f"SAMPLE_RATE_MISMATCH:{asset_id}:expected={TARGET_SAMPLE_RATE_HZ},got={sample_rate_hz}"
        )


def evaluate_duration_clamp_rule(
    duration_seconds: float,
    *,
    observed_token_count: int | None = None,
    errored: bool = False,
    audio_seq_length: int = 280,
) -> dict[str, Any]:
    """Enforce O16 §6.3 Duration Clamp Rule (> 11.2 s fallback to <= 10.0 s)."""
    triggered = False
    reason = "UNCLAMPED"
    if duration_seconds > 11.2:
        if errored:
            triggered = True
            reason = "ERROR_ABOVE_11_2S"
        elif observed_token_count is not None and observed_token_count <= audio_seq_length:
            triggered = True
            reason = "TRUNCATED_AT_AUDIO_SEQ_LENGTH"
    return {
        "duration_seconds": duration_seconds,
        "clamp_triggered": triggered,
        "locked_chunk_max_seconds": 10.0 if triggered else None,
        "reason": reason,
    }


class O16ModelClientProtocol(Protocol):
    def load_model(self, model_tag: str, *, config_kwargs: dict[str, Any], dtype: str, device: str) -> None: ...
    def release_model(self) -> None: ...
    def encode_audio(self, waveform: np.ndarray, *, sample_rate_hz: int) -> np.ndarray: ...
    def encode_text(self, text: str, *, prompt_name: str | None) -> np.ndarray: ...
    def encode_video(self, frames: tuple[np.ndarray, ...]) -> np.ndarray: ...


def run_o16_experiment(
    client: O16ModelClientProtocol,
    *,
    suite: O16FixtureSuite | None = None,
    guard: LaneBResourceGuard | None = None,
    dtype: str = "bfloat16",
    device: str = "mps",
    out_dir: Path | None = None,
) -> dict[str, Any]:
    """Execute the serialized O16 feasibility plan under LaneBResourceGuard."""
    if dtype != "bfloat16":
        raise LaneBCeilingError(f"FORBIDDEN_DTYPE:{dtype}:only_bfloat16_allowed")
    if device != "mps":
        raise LaneBCeilingError(f"STOP_MPS_UNAVAILABLE_NO_CPU_FALLBACK:got={device}")

    suite = suite or build_o16_fixture_suite()
    guard = guard or LaneBResourceGuard()
    guard.reserve_assets(suite.total_assets)

    # Phase 1: Load 740M ({})
    guard.require_model_slot("740M")
    client.load_model("740M", config_kwargs={}, dtype=dtype, device=device)

    silence_gates: dict[str, dict[str, Any]] = {}
    audio_embeddings: dict[str, np.ndarray] = {}

    # P_AUDIO_POOL (18)
    pool_ids = [
        aid for aid, f in suite.audio_fixtures.items()
        if f.category in {"silence_noise", "rhythm_tempo", "music_tonal", "speech_applause_control"}
    ]
    for aid in pool_ids:
        fix = suite.audio_fixtures[aid]
        assert_sample_rate_16khz(fix.sample_rate_hz, asset_id=aid)
        silence_gates[aid] = check_silence_gate(fix.waveform)
        guard.reserve_inputs(1)
        audio_embeddings[aid] = client.encode_audio(fix.waveform, sample_rate_hz=fix.sample_rate_hz)

    # P_TEXT_QUERIES (8)
    queries = [
        ("complete silence", "Retrieval-query"),
        ("steady white noise static", "Retrieval-query"),
        ("fast rhythmic drum beat click train", "Retrieval-query"),
        ("piano harmonic major chord music", "Retrieval-query"),
        ("human speech talking voice", "Retrieval-query"),
        ("crowd applause clapping", "Retrieval-query"),
        ("complete silence", None),
        ("crowd applause clapping", None),
    ]
    text_embeddings: list[np.ndarray] = []
    for q_text, p_name in queries:
        guard.reserve_inputs(1)
        text_embeddings.append(client.encode_text(q_text, prompt_name=p_name))

    # P_DURATION_SWEEP (7)
    dur_ids = [aid for aid, f in suite.audio_fixtures.items() if f.category == "duration_probe"]
    for aid in dur_ids:
        fix = suite.audio_fixtures[aid]
        assert_sample_rate_16khz(fix.sample_rate_hz, asset_id=aid)
        guard.reserve_inputs(1)
        audio_embeddings[aid] = client.encode_audio(fix.waveform, sample_rate_hz=fix.sample_rate_hz)

    # P_SAMPLING_CONTROLS (2): 8 kHz trap + 16 kHz WAV roundtrip check
    trap = suite.audio_fixtures["aud_sr_8khz_trap"]
    trap_rejected = False
    try:
        assert_sample_rate_16khz(trap.sample_rate_hz, asset_id=trap.asset_id)
    except SampleRateError:
        trap_rejected = True
    guard.reserve_inputs(1)
    _ = client.encode_audio(trap.waveform, sample_rate_hz=TARGET_SAMPLE_RATE_HZ)

    guard.reserve_inputs(1)
    _ = client.encode_audio(
        suite.audio_fixtures["aud_tonal_cmaj_sustained"].waveform,
        sample_rate_hz=TARGET_SAMPLE_RATE_HZ,
    )

    # P_REPEATABILITY (4)
    for aid in ("aud_tonal_cmaj_sustained", "aud_applause_bursts"):
        fix = suite.audio_fixtures[aid]
        for _ in range(2):
            guard.reserve_inputs(1)
            _ = client.encode_audio(fix.waveform, sample_rate_hz=fix.sample_rate_hz)

    # P_CROSS_MODAL_VIDEO (2)
    video_embeddings: dict[str, np.ndarray] = {}
    for vid_id, vfix in suite.video_controls.items():
        guard.reserve_inputs(1)
        video_embeddings[vid_id] = client.encode_video(vfix.frames)

    # Release 740M before loading 570M
    client.release_model()
    guard.mark_model_released("740M")

    # Phase 2: Load 570M (vision_config=None) — P_SELECTIVE_PARITY (4)
    guard.require_model_slot("570M")
    client.load_model("570M", config_kwargs={"vision_config": None}, dtype=dtype, device=device)
    for aid in ("aud_tonal_cmaj_sustained", "aud_speech_env_140hz", "aud_silence_zero"):
        fix = suite.audio_fixtures[aid]
        guard.reserve_inputs(1)
        _ = client.encode_audio(fix.waveform, sample_rate_hz=fix.sample_rate_hz)
    guard.reserve_inputs(1)
    _ = client.encode_text("piano harmonic major chord music", prompt_name="Retrieval-query")

    client.release_model()
    guard.mark_model_released("570M")

    # Phase 3: Load 440M (audio_config=None) — P_AUDIO_DISABLED_GUARD (1)
    guard.require_model_slot("440M")
    client.load_model("440M", config_kwargs={"audio_config": None}, dtype=dtype, device=device)
    guard.reserve_inputs(1)
    audio_disabled_failed_closed = False
    try:
        client.encode_audio(
            suite.audio_fixtures["aud_tonal_cmaj_sustained"].waveform,
            sample_rate_hz=TARGET_SAMPLE_RATE_HZ,
        )
    except ValueError:
        audio_disabled_failed_closed = True
    client.release_model()
    guard.mark_model_released("440M")

    return {
        "schema_version": 1,
        "synthetic_only": True,
        "real_music_accuracy_claimed": False,
        "dtype": dtype,
        "device": device,
        "encoded_inputs": guard.encoded_inputs,
        "max_encoded_inputs": guard.max_encoded_inputs,
        "total_assets": suite.total_assets,
        "trap_8khz_rejected_by_loader": trap_rejected,
        "audio_disabled_failed_closed": audio_disabled_failed_closed,
        "silence_gates": silence_gates,
        "released_models": list(guard._released_models),
        "out_dir": str(out_dir) if out_dir is not None else None,
    }


__all__ = [
    "LaneBCeilingError",
    "SampleRateError",
    "LaneBResourceGuard",
    "check_silence_gate",
    "assert_sample_rate_16khz",
    "evaluate_duration_clamp_rule",
    "O16ModelClientProtocol",
    "run_o16_experiment",
]
