"""Task 3 Step 5 — Python/Swift Mode-A vocabulary and closure parity.

The Swift runner and the Python worker must agree on the execution-mode
vocabulary and on the *disjointness* of the common and Stage-A-only run-config
key sets.  A drift here would let a network-only run silently require a Stage-A
resource, or let a Stage-A key leak into the common closure.

The Swift source is read from the repository root resolved relative to this
file, so the oracle does not depend on the process working directory.
"""
from __future__ import annotations

from pathlib import Path

from gate0.feasibility.macos_stage_b_v3_schema import (
    COMMON_REQUIRED_CONFIG_KEYS,
    EXECUTION_MODES,
    STAGE_A_ONLY_CONFIG_KEYS,
)

SWIFT = (Path(__file__).resolve().parents[3]
         / "macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift").read_text(encoding="utf-8")


def test_swift_vocabulary_matches_python():
    for raw in EXECUTION_MODES:
        assert f'"{raw}"' in SWIFT


def test_swift_validation_is_a_mode_switch():
    assert "switch executionMode" in SWIFT


def test_stage_a_only_keys_are_disjoint_from_common_keys():
    assert not (COMMON_REQUIRED_CONFIG_KEYS & STAGE_A_ONLY_CONFIG_KEYS)
