"""Offline TDD unit tests for O16 (Lane B) audio contracts, fixtures, and runner.

Zero torch / transformers / MPS imports.
"""
from __future__ import annotations

from fractions import Fraction
from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parents[2]
for _p in (str(_ROOT / "experiments"), str(_ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
sys.modules.pop("eg2_research", None)

import numpy as np
import pytest

from eg2_research.o16_audio_fixtures import (
    MAX_ASSETS_CEILING,
    O16_SEED,
    TARGET_SAMPLE_RATE_HZ,
    build_o16_fixture_suite,
)
from eg2_research.o16_audio_runner import (
    LaneBCeilingError,
    LaneBResourceGuard,
    SampleRateError,
    assert_sample_rate_16khz,
    check_silence_gate,
    evaluate_duration_clamp_rule,
    run_o16_experiment,
)
from eg2_research.provenance import (
    AudioStreamCoordinate,
    validate_audio_pts_manifest,
)


def test_audio_stream_coordinate_rational_pts() -> None:
    coord = AudioStreamCoordinate(
        stream_selector="a:0",
        stream_index=1,
        timebase_num=1,
        timebase_den=48000,
        start_pts=0,
        end_pts_exclusive=192000,
        sample_rate_hz=16000,
        channel_count=1,
        sample_count=64000,
    )
    assert coord.pts_rational_start() == Fraction(0, 1)
    assert coord.pts_rational_end() == Fraction(4, 1)
    assert coord.time_domain == "SOURCE_PTS"

    with pytest.raises(ValueError, match="INVALID_AUDIO_STREAM_SELECTOR"):
        AudioStreamCoordinate(
            stream_selector="v:0",
            stream_index=0,
            timebase_num=1,
            timebase_den=48000,
            start_pts=0,
            end_pts_exclusive=48000,
            sample_rate_hz=16000,
            channel_count=1,
            sample_count=16000,
        )


def test_validate_audio_pts_manifest_and_video_alignment() -> None:
    video_manifest = {
        "schema_version": 1,
        "source_sha256": "a" * 64,
        "video_stream_selector": "v:0",
        "stream_index": 0,
        "first_pts": 0,
        "width": 64,
        "height": 64,
        "time_base": "1/30",
        "duration": "4",
        "coverage_seconds": "4",
        "complete": True,
        "coverage_end_pts": 120,
        "frame_records": [
            {"presentation_ordinal": 0, "ffprobe_ordinal": 0, "pts": 0},
            {"presentation_ordinal": 1, "ffprobe_ordinal": 1, "pts": 30},
        ],
    }
    audio_manifest = {
        "schema_version": 1,
        "source_sha256": "a" * 64,
        "audio_stream_selector": "a:0",
        "stream_index": 1,
        "first_pts": 0,
        "sample_rate_hz": 16000,
        "channel_count": 1,
        "time_base": "1/48000",
        "duration": "4",
        "coverage_seconds": "4",
        "coverage_end_pts": 192000,
        "audio_status": "AUDIO_PRESENT",
    }
    res = validate_audio_pts_manifest(audio_manifest, video_manifest=video_manifest)
    assert res["audio_start_seconds"] == Fraction(0, 1)
    assert res["audio_end_seconds"] == Fraction(4, 1)
    assert res["start_drift_seconds"] == Fraction(0, 1)
    assert res["end_drift_seconds"] == Fraction(0, 1)

    no_audio = {
        "schema_version": 1,
        "source_sha256": "a" * 64,
        "audio_stream_selector": "a:0",
        "audio_status": "NO_AUDIO_STREAM",
    }
    res_missing = validate_audio_pts_manifest(no_audio)
    assert res_missing["evidence_status"] == "NOT_OBSERVED"


def test_o16_fixture_suite_determinism_and_inventory() -> None:
    s1 = build_o16_fixture_suite(O16_SEED)
    s2 = build_o16_fixture_suite(O16_SEED)
    assert len(s1.audio_fixtures) == 26
    assert len(s1.video_controls) == 2
    assert s1.total_assets == 28
    assert s1.total_assets <= MAX_ASSETS_CEILING
    assert s1.manifest["synthetic_only"] is True
    assert s1.manifest["real_music_accuracy_claimed"] is False

    for aid, f1 in s1.audio_fixtures.items():
        assert f1.sha256_digest == s2.audio_fixtures[aid].sha256_digest
        assert f1.waveform.dtype == np.float32

    # 30.0s and 35.0s share exact 30.0s prefix
    w30 = s1.audio_fixtures["aud_dur_30_0s"].waveform
    w35 = s1.audio_fixtures["aud_dur_35_0s"].waveform
    assert np.array_equal(w30, w35[: 30 * TARGET_SAMPLE_RATE_HZ])


def test_silence_gate_and_8khz_rate_assertion() -> None:
    suite = build_o16_fixture_suite()
    g_zero = check_silence_gate(suite.audio_fixtures["aud_silence_zero"].waveform)
    assert g_zero["status"] == "AUDIO_SILENCE_GATED"
    assert g_zero["gated"] is True

    g_tonal = check_silence_gate(suite.audio_fixtures["aud_tonal_cmaj_sustained"].waveform)
    assert g_tonal["status"] == "AUDIO_SIGNAL_OK"
    assert g_tonal["gated"] is False

    trap = suite.audio_fixtures["aud_sr_8khz_trap"]
    with pytest.raises(SampleRateError, match="SAMPLE_RATE_MISMATCH"):
        assert_sample_rate_16khz(trap.sample_rate_hz, asset_id=trap.asset_id)


def test_duration_clamp_rule() -> None:
    clamped = evaluate_duration_clamp_rule(15.0, observed_token_count=280)
    assert clamped["clamp_triggered"] is True
    assert clamped["locked_chunk_max_seconds"] == 10.0

    unclamped = evaluate_duration_clamp_rule(15.0, observed_token_count=375)
    assert unclamped["clamp_triggered"] is False
    assert unclamped["locked_chunk_max_seconds"] is None


class _MockO16Client:
    def __init__(self) -> None:
        self.loaded: list[str] = []
        self.released: list[str] = []
        self.current: str | None = None

    def load_model(self, model_tag: str, *, config_kwargs: dict, dtype: str, device: str) -> None:
        assert self.current is None, "Concurrent model residency!"
        self.current = model_tag
        self.loaded.append(model_tag)

    def release_model(self) -> None:
        assert self.current is not None
        self.released.append(self.current)
        self.current = None

    def encode_audio(self, waveform: np.ndarray, *, sample_rate_hz: int) -> np.ndarray:
        if self.current == "440M":
            raise ValueError("audio_tower is None")
        return np.ones(768, dtype=np.float32) / np.sqrt(768.0)

    def encode_text(self, text: str, *, prompt_name: str | None) -> np.ndarray:
        return np.ones(768, dtype=np.float32) / np.sqrt(768.0)

    def encode_video(self, frames: tuple[np.ndarray, ...]) -> np.ndarray:
        return np.ones(768, dtype=np.float32) / np.sqrt(768.0)


def test_mocked_o16_runner_ceilings_and_lifecycle() -> None:
    client = _MockO16Client()
    receipt = run_o16_experiment(client)
    assert receipt["encoded_inputs"] == 46
    assert receipt["max_encoded_inputs"] == 48
    assert receipt["released_models"] == ["740M", "570M", "440M"]
    assert receipt["trap_8khz_rejected_by_loader"] is True
    assert receipt["audio_disabled_failed_closed"] is True
    assert receipt["synthetic_only"] is True
    assert receipt["real_music_accuracy_claimed"] is False

    with pytest.raises(LaneBCeilingError, match="FORBIDDEN_DTYPE"):
        run_o16_experiment(_MockO16Client(), dtype="float16")

    with pytest.raises(LaneBCeilingError, match="STOP_MPS_UNAVAILABLE_NO_CPU_FALLBACK"):
        run_o16_experiment(_MockO16Client(), device="cpu")

    guard = LaneBResourceGuard(max_encoded_inputs=2)
    guard.reserve_inputs(2)
    with pytest.raises(LaneBCeilingError, match="INPUT_CEILING_EXCEEDED"):
        guard.reserve_inputs(1)
