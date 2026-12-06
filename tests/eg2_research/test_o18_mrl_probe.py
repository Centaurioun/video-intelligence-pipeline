"""Offline mocked-client unit tests for O18 Part B EG2 MRL probe (zero torch/MPS)."""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any, Mapping

import numpy as np
import pytest

_EXPERIMENTS_DIR = Path(__file__).resolve().parents[2] / "experiments"
if str(_EXPERIMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(_EXPERIMENTS_DIR))

from eg2_research.mrl_benchmark import (
    CeilingExceededError,
    PART_B_MAX_INPUTS,
    run_part_b_eg2_mrl_probe,
    truncate_and_renormalize,
)


class _MockEG2Client:
    def __init__(self, *, corrupt_parity: bool = False) -> None:
        self._rng = np.random.default_rng(20261206)
        self._cache: dict[str, np.ndarray] = {}
        self._corrupt_parity = corrupt_parity

    def encode_768(self, item: Mapping[str, Any]) -> np.ndarray:
        key = str(item["id"])
        if key not in self._cache:
            raw = self._rng.standard_normal(768).astype(np.float32)
            self._cache[key] = truncate_and_renormalize(raw, 768)
        return self._cache[key]

    def encode_truncate_bf16(self, item: Mapping[str, Any], dim: int) -> np.ndarray:
        v768 = self.encode_768(item)
        if self._corrupt_parity:
            # Flip sign to force parity breach
            return -truncate_and_renormalize(v768, dim)
        return truncate_and_renormalize(v768, dim)


def test_part_b_probe_mocked_success(tmp_path: Path) -> None:
    client = _MockEG2Client()
    primary = [{"id": f"p_{i}"} for i in range(15)]
    parity = [{"id": "p_0"}, {"id": "p_1"}, {"id": "p_2"}]
    repeat = [{"id": "p_0"}]

    report = run_part_b_eg2_mrl_probe(
        client=client,
        output_dir=tmp_path,
        primary_items=primary,
        parity_items=parity,
        repeat_items=repeat,
        k_shortlists=(5, 10),
        top_k=5,
    )
    assert report["total_inputs"] == 15 + 9 + 1
    assert report["ballet_efficacy_claimed"] is False
    assert report["power_status"] == "UNDERPOWERED_EXPLORATORY"
    assert Path(report["vectors_768_path"]).is_file()
    assert len(report["parity_probes"]) == 9
    assert "M1_256" in report["oracle_eval"]
    assert "M2_256_5" in report["oracle_eval"]


def test_part_b_enforces_input_ceiling_fail_closed(tmp_path: Path) -> None:
    client = _MockEG2Client()
    primary = [{"id": f"p_{i}"} for i in range(PART_B_MAX_INPUTS + 1)]
    with pytest.raises(CeilingExceededError, match="PART_B_INPUT_CEILING_EXCEEDED"):
        run_part_b_eg2_mrl_probe(
            client=client,
            output_dir=tmp_path,
            primary_items=primary,
            parity_items=[],
        )


def test_part_b_enforces_bf16_parity_fail_closed(tmp_path: Path) -> None:
    client = _MockEG2Client(corrupt_parity=True)
    primary = [{"id": "p_0"}, {"id": "p_1"}]
    parity = [{"id": "p_0"}]
    with pytest.raises(ValueError, match="BF16_PARITY_BREACH"):
        run_part_b_eg2_mrl_probe(
            client=client,
            output_dir=tmp_path,
            primary_items=primary,
            parity_items=parity,
        )
