"""Deterministic synthetic audio & video fixture suite for O16 (Lane B).

Pure NumPy/SciPy/soundfile synthesis (seed=20261206), zero torch/transformers.
Generates 26 synthetic audio clips + 2 synthetic 8-frame RGB video controls
(28 / 32 max_assets) with raw contiguous float32/uint8 SHA-256 digests.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

O16_SEED = 20261206
TARGET_SAMPLE_RATE_HZ = 16000
MAX_ASSETS_CEILING = 32


@dataclass(frozen=True)
class AudioFixture:
    asset_id: str
    category: str
    duration_seconds: float
    sample_rate_hz: int
    sample_count: int
    waveform: np.ndarray
    sha256_digest: str
    rms_linear: float
    rms_dbfs: float
    peak_abs: float
    synthesis_params: dict[str, Any]


@dataclass(frozen=True)
class VideoControlFixture:
    asset_id: str
    category: str
    frame_count: int
    height: int
    width: int
    frames: tuple[np.ndarray, ...]
    sha256_digest: str
    synthesis_params: dict[str, Any]


@dataclass(frozen=True)
class O16FixtureSuite:
    seed: int
    sample_rate_hz: int
    audio_fixtures: dict[str, AudioFixture]
    video_controls: dict[str, VideoControlFixture]
    total_assets: int
    manifest: dict[str, Any]


def _hash_float32(arr: np.ndarray) -> str:
    c = np.ascontiguousarray(arr, dtype=np.float32)
    return sha256(c.tobytes(order="C")).hexdigest()


def _hash_frames(frames: tuple[np.ndarray, ...]) -> str:
    d = sha256()
    d.update(len(frames).to_bytes(8, "big"))
    for f in frames:
        c = np.ascontiguousarray(f, dtype=np.uint8)
        d.update(repr(c.shape).encode("ascii"))
        d.update(c.tobytes(order="C"))
    return d.hexdigest()


def _compute_metrics(arr: np.ndarray) -> tuple[float, float, float]:
    rms = float(np.sqrt(np.mean(np.square(arr, dtype=np.float64))))
    peak = float(np.max(np.abs(arr))) if arr.size > 0 else 0.0
    rms_dbfs = float(20.0 * math.log10(rms)) if rms > 0.0 else float("-inf")
    return rms, rms_dbfs, peak


def _make_audio_fixture(
    asset_id: str,
    category: str,
    waveform: np.ndarray,
    sample_rate_hz: int,
    synthesis_params: dict[str, Any],
) -> AudioFixture:
    arr = np.ascontiguousarray(np.clip(waveform, -1.0, 1.0), dtype=np.float32)
    rms, rms_dbfs, peak = _compute_metrics(arr)
    return AudioFixture(
        asset_id=asset_id,
        category=category,
        duration_seconds=float(arr.shape[0]) / float(sample_rate_hz),
        sample_rate_hz=sample_rate_hz,
        sample_count=int(arr.shape[0]),
        waveform=arr,
        sha256_digest=_hash_float32(arr),
        rms_linear=rms,
        rms_dbfs=rms_dbfs,
        peak_abs=peak,
        synthesis_params=synthesis_params,
    )


def _click_train(
    duration_s: float,
    sr: int,
    bpm: float,
    carrier_hz: float = 1000.0,
    phase_offset_s: float = 0.0,
    accents: tuple[float, ...] = (1.0,),
    scale: float = 0.35,
) -> np.ndarray:
    n = int(round(duration_s * sr))
    out = np.zeros(n, dtype=np.float32)
    burst_len = int(round(0.015 * sr))
    win = np.hanning(burst_len).astype(np.float32)
    t_burst = np.arange(burst_len, dtype=np.float32) / float(sr)
    tone = np.sin(2.0 * np.pi * carrier_hz * t_burst).astype(np.float32) * win
    period_s = 60.0 / bpm
    idx = 0
    t_cur = phase_offset_s
    while t_cur < duration_s:
        start = int(round(t_cur * sr))
        end = min(start + burst_len, n)
        if end > start:
            amp = accents[idx % len(accents)] * scale
            out[start:end] += amp * tone[: end - start]
        idx += 1
        t_cur = phase_offset_s + idx * period_s
    return out


def _harmonic_tone(t: np.ndarray, freqs_hz: tuple[float, ...], harmonics: int = 5) -> np.ndarray:
    out = np.zeros_like(t, dtype=np.float64)
    for f0 in freqs_hz:
        for h in range(1, harmonics + 1):
            out += (1.0 / h) * np.sin(2.0 * np.pi * (f0 * h) * t)
    peak = np.max(np.abs(out))
    if peak > 0:
        out = out / peak * 0.4
    return out.astype(np.float32)


def _fade_edges(arr: np.ndarray, sr: int, fade_s: float = 0.05) -> np.ndarray:
    n_fade = min(int(round(fade_s * sr)), arr.shape[0] // 2)
    if n_fade <= 0:
        return arr
    out = arr.copy()
    ramp = np.linspace(0.0, 1.0, n_fade, dtype=np.float32)
    out[:n_fade] *= ramp
    out[-n_fade:] *= ramp[::-1]
    return out


def _biquad_bandpass(x: np.ndarray, fs: float, low_hz: float, high_hz: float) -> np.ndarray:
    """Pure-NumPy 2nd-order Butterworth bandpass filter (zero scipy dependency)."""
    f0 = math.sqrt(low_hz * high_hz)
    bw = high_hz - low_hz
    w0 = 2.0 * math.pi * f0 / fs
    q = f0 / max(bw, 1e-6)
    alpha = math.sin(w0) / (2.0 * q)
    cos_w0 = math.cos(w0)
    b0 = alpha
    b1 = 0.0
    b2 = -alpha
    a0 = 1.0 + alpha
    a1 = -2.0 * cos_w0
    a2 = 1.0 - alpha
    b0, b1, b2 = b0 / a0, b1 / a0, b2 / a0
    a1, a2 = a1 / a0, a2 / a0
    y = np.zeros_like(x, dtype=np.float64)
    x1 = x2 = y1 = y2 = 0.0
    for i in range(x.shape[0]):
        xi = float(x[i])
        yi = b0 * xi + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        y[i] = yi
        x2, x1 = x1, xi
        y2, y1 = y1, yi
    return y


def _formant_buzz(
    duration_s: float,
    sr: int,
    f0_hz: float,
    syllabic_hz: float | None,
    phase_rad: float = 0.0,
) -> np.ndarray:
    n = int(round(duration_s * sr))
    t = np.arange(n, dtype=np.float64) / float(sr)
    buzz = np.zeros(n, dtype=np.float64)
    for h in range(1, 13):
        buzz += (1.0 / h) * np.sin(2.0 * np.pi * (f0_hz * h) * t + phase_rad)
    filtered = np.zeros(n, dtype=np.float64)
    for center_hz in (500.0, 1500.0, 2500.0):
        filtered += _biquad_bandpass(buzz, float(sr), center_hz - 120.0, center_hz + 120.0)
    if syllabic_hz is not None:
        env = 0.5 * (1.0 - np.cos(2.0 * np.pi * syllabic_hz * t + phase_rad))
        filtered *= env
    peak = np.max(np.abs(filtered))
    if peak > 0:
        filtered = filtered / peak * 0.4
    return filtered.astype(np.float32)


def _poisson_bursts(duration_s: float, sr: int, rate_hz: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(round(duration_s * sr))
    out = np.zeros(n, dtype=np.float64)
    t_cur = 0.0
    while t_cur < duration_s:
        t_cur += float(rng.exponential(1.0 / rate_hz))
        if t_cur >= duration_s:
            break
        dur_ms = float(rng.uniform(2.0, 8.0))
        b_len = max(8, int(round(dur_ms * 1e-3 * sr)))
        start = int(round(t_cur * sr))
        end = min(start + b_len, n)
        if end > start:
            noise = rng.normal(0.0, 1.0, size=end - start)
            win = np.hanning(end - start)
            out[start:end] += noise * win
    shaped = _biquad_bandpass(out, float(sr), 500.0, 6000.0)
    peak = np.max(np.abs(shaped))
    if peak > 0:
        shaped = shaped / peak * 0.4
    return shaped.astype(np.float32)


def build_o16_fixture_suite(seed: int = O16_SEED) -> O16FixtureSuite:
    """Build the 26-audio + 2-video-control deterministic O16 fixture suite."""
    sr = TARGET_SAMPLE_RATE_HZ
    rng = np.random.default_rng(seed)
    audio: dict[str, AudioFixture] = {}

    # 1. Silence & Noise Floor (3)
    audio["aud_silence_zero"] = _make_audio_fixture(
        "aud_silence_zero", "silence_noise", np.zeros(4 * sr, dtype=np.float32), sr, {"type": "zeros"}
    )
    n_low = rng.normal(0.0, 1e-3, size=4 * sr).astype(np.float32)
    audio["aud_noise_low"] = _make_audio_fixture(
        "aud_noise_low", "silence_noise", n_low, sr, {"type": "gaussian", "rms_target": 1e-3}
    )
    n_white = rng.normal(0.0, 0.1, size=4 * sr).astype(np.float32)
    audio["aud_noise_white"] = _make_audio_fixture(
        "aud_noise_white", "silence_noise", n_white, sr, {"type": "gaussian", "rms_target": 0.1}
    )

    # 2. Rhythm & Tempo (6)
    audio["aud_rhythm_60bpm"] = _make_audio_fixture(
        "aud_rhythm_60bpm", "rhythm_tempo", _click_train(4.0, sr, 60.0), sr, {"bpm": 60.0}
    )
    audio["aud_rhythm_120bpm"] = _make_audio_fixture(
        "aud_rhythm_120bpm", "rhythm_tempo", _click_train(4.0, sr, 120.0), sr, {"bpm": 120.0}
    )
    audio["aud_rhythm_120bpm_var"] = _make_audio_fixture(
        "aud_rhythm_120bpm_var",
        "rhythm_tempo",
        _click_train(4.0, sr, 120.0, carrier_hz=1100.0, phase_offset_s=0.125, scale=0.245),
        sr,
        {"bpm": 120.0, "carrier_hz": 1100.0, "phase_offset_s": 0.125},
    )
    audio["aud_rhythm_180bpm"] = _make_audio_fixture(
        "aud_rhythm_180bpm", "rhythm_tempo", _click_train(4.0, sr, 180.0), sr, {"bpm": 180.0}
    )
    audio["aud_meter_3_4"] = _make_audio_fixture(
        "aud_meter_3_4", "rhythm_tempo", _click_train(4.0, sr, 120.0, accents=(1.0, 0.35, 0.35)), sr, {"meter": "3/4"}
    )
    audio["aud_meter_4_4"] = _make_audio_fixture(
        "aud_meter_4_4", "rhythm_tempo", _click_train(4.0, sr, 120.0, accents=(1.0, 0.35, 0.65, 0.35)), sr, {"meter": "4/4"}
    )

    # 3. Music-Like Tonal (4)
    t4 = np.arange(4 * sr, dtype=np.float64) / float(sr)
    audio["aud_tonal_cmaj_sustained"] = _make_audio_fixture(
        "aud_tonal_cmaj_sustained",
        "music_tonal",
        _fade_edges(_harmonic_tone(t4, (261.63, 329.63, 392.00)), sr),
        sr,
        {"chord": "C_major_sustained"},
    )
    arp = np.zeros(4 * sr, dtype=np.float32)
    arp_notes = (261.63, 329.63, 392.00, 523.25)
    note_len = int(0.25 * sr)
    t_note = np.arange(note_len, dtype=np.float64) / float(sr)
    exp_env = np.exp(-t_note / 0.05).astype(np.float32)
    for i in range(16):
        s = i * note_len
        arp[s : s + note_len] = _harmonic_tone(t_note, (arp_notes[i % 4],)) * exp_env
    audio["aud_tonal_cmaj_arpeggio"] = _make_audio_fixture(
        "aud_tonal_cmaj_arpeggio", "music_tonal", arp, sr, {"chord": "C_major_arpeggio"}
    )
    audio["aud_tonal_amin_sustained"] = _make_audio_fixture(
        "aud_tonal_amin_sustained",
        "music_tonal",
        _fade_edges(_harmonic_tone(t4, (220.00, 261.63, 329.63)), sr),
        sr,
        {"chord": "A_minor_sustained"},
    )
    audio["aud_tonal_dissonant"] = _make_audio_fixture(
        "aud_tonal_dissonant",
        "music_tonal",
        _fade_edges(_harmonic_tone(t4, (261.63, 277.18, 293.66, 369.99)), sr),
        sr,
        {"chord": "dissonant_cluster"},
    )

    # 4. Speech-Like & Applause-Like Controls (5)
    audio["aud_speech_env_140hz"] = _make_audio_fixture(
        "aud_speech_env_140hz", "speech_applause_control", _formant_buzz(4.0, sr, 140.0, 3.5, 0.0), sr, {"f0": 140.0, "am_hz": 3.5}
    )
    audio["aud_speech_env_var"] = _make_audio_fixture(
        "aud_speech_env_var", "speech_applause_control", _formant_buzz(4.0, sr, 155.0, 3.8, 0.7), sr, {"f0": 155.0, "am_hz": 3.8}
    )
    audio["aud_drone_steady"] = _make_audio_fixture(
        "aud_drone_steady", "speech_applause_control", _formant_buzz(4.0, sr, 140.0, None, 0.0), sr, {"f0": 140.0, "am_hz": None}
    )
    audio["aud_applause_bursts"] = _make_audio_fixture(
        "aud_applause_bursts", "speech_applause_control", _poisson_bursts(4.0, sr, 30.0, seed), sr, {"rate_hz": 30.0, "seed": seed}
    )
    audio["aud_applause_bursts_var"] = _make_audio_fixture(
        "aud_applause_bursts_var", "speech_applause_control", _poisson_bursts(4.0, sr, 35.0, seed + 1), sr, {"rate_hz": 35.0, "seed": seed + 1}
    )

    # 5. Duration Sweep (7) — prefix-identical from a single 35.0s master
    t35 = np.arange(int(round(35.0 * sr)), dtype=np.float64) / float(sr)
    master_35 = np.clip(
        _click_train(35.0, sr, 120.0, scale=0.25) + 0.5 * _harmonic_tone(t35, (261.63,)),
        -1.0,
        1.0,
    ).astype(np.float32)
    for dur_s, aid in (
        (1.0, "aud_dur_01_0s"),
        (5.0, "aud_dur_05_0s"),
        (11.0, "aud_dur_11_0s"),
        (11.2, "aud_dur_11_2s"),
        (15.0, "aud_dur_15_0s"),
        (30.0, "aud_dur_30_0s"),
        (35.0, "aud_dur_35_0s"),
    ):
        n_samples = int(round(dur_s * sr))
        audio[aid] = _make_audio_fixture(
            aid, "duration_probe", master_35[:n_samples].copy(), sr, {"duration_s": dur_s, "prefix_master": True}
        )

    # 6. Sampling Trap Control (1) — 8000 Hz 1000 Hz tone (32_000 samples)
    t8k = np.arange(32_000, dtype=np.float64) / 8000.0
    trap_8k = (0.3 * np.sin(2.0 * np.pi * 1000.0 * t8k)).astype(np.float32)
    audio["aud_sr_8khz_trap"] = _make_audio_fixture(
        "aud_sr_8khz_trap", "sampling_trap", trap_8k, 8000, {"intended_sr": 8000, "tone_hz": 1000.0}
    )

    # 7. Synthetic 8-frame RGB Video Controls (2)
    flash_frames = tuple(
        np.full((64, 64, 3), 240 if i % 2 == 0 else 20, dtype=np.uint8) for i in range(8)
    )
    static_frame = np.zeros((64, 64, 3), dtype=np.uint8)
    static_frame[:, :32, :] = 180
    static_frames = tuple(static_frame.copy() for _ in range(8))

    videos = {
        "vid_sync_120bpm_flash": VideoControlFixture(
            asset_id="vid_sync_120bpm_flash",
            category="video_control",
            frame_count=8,
            height=64,
            width=64,
            frames=flash_frames,
            sha256_digest=_hash_frames(flash_frames),
            synthesis_params={"pattern": "alternating_flash"},
        ),
        "vid_static_bar": VideoControlFixture(
            asset_id="vid_static_bar",
            category="video_control",
            frame_count=8,
            height=64,
            width=64,
            frames=static_frames,
            sha256_digest=_hash_frames(static_frames),
            synthesis_params={"pattern": "static_split_bar"},
        ),
    }

    total_assets = len(audio) + len(videos)
    assert total_assets <= MAX_ASSETS_CEILING

    manifest = {
        "schema_version": 1,
        "seed": seed,
        "target_sample_rate_hz": sr,
        "total_assets": total_assets,
        "audio_count": len(audio),
        "video_control_count": len(videos),
        "synthetic_only": True,
        "real_music_accuracy_claimed": False,
        "audio_assets": {
            k: {
                "category": v.category,
                "duration_seconds": v.duration_seconds,
                "sample_rate_hz": v.sample_rate_hz,
                "sample_count": v.sample_count,
                "sha256_digest": v.sha256_digest,
                "rms_linear": v.rms_linear,
                "rms_dbfs": v.rms_dbfs,
                "peak_abs": v.peak_abs,
            }
            for k, v in audio.items()
        },
        "video_controls": {
            k: {
                "category": v.category,
                "frame_count": v.frame_count,
                "height": v.height,
                "width": v.width,
                "sha256_digest": v.sha256_digest,
            }
            for k, v in videos.items()
        },
    }

    return O16FixtureSuite(
        seed=seed,
        sample_rate_hz=sr,
        audio_fixtures=audio,
        video_controls=videos,
        total_assets=total_assets,
        manifest=manifest,
    )


def write_o16_manifest(suite: O16FixtureSuite, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(suite.manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out_path


__all__ = [
    "O16_SEED",
    "TARGET_SAMPLE_RATE_HZ",
    "MAX_ASSETS_CEILING",
    "AudioFixture",
    "VideoControlFixture",
    "O16FixtureSuite",
    "build_o16_fixture_suite",
    "write_o16_manifest",
]
