"""Command boundary tests for deterministic, verifier-bound F03 dispositions."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from gate2 import cli


SAFETY = {
    "evidence_scope": "synthetic_generated",
    "production_eligible": False,
    "gate_promotion": False,
    "mechanism_adopted": False,
}


def _fixtures(tmp_path: Path, *, extra_evidence: dict | None = None) -> tuple[Path, Path]:
    dependencies = {
        "F01": {"sha": "1" * 40, "tree": "2" * 40},
        "F02": {"sha": "3" * 40, "tree": "4" * 40},
    }
    candidate = {"sha": "5" * 40, "tree": "6" * 40}
    definitions = {
        "restart_recovery_wall_time": {
            "unit": "milliseconds", "min": 0, "max": 30_000,
            "repetitions": 2, "deficit_class": "C5-recovery-time",
        },
    }
    contract = {
        "dependency_heads": dependencies,
        "candidate": candidate,
        "preregistration_digest": "a" * 64,
        "freeze_digest": "b" * 64,
        "workload_digest": "c" * 64,
        "config_digest": "d" * 64,
        "fault_schedule_digest": "e" * 64,
        "metric_definitions": definitions,
        "decision_digest": "f" * 64,
    }
    evidence = {
        "version": "f03-evidence.v1",
        **{key: value for key, value in contract.items() if key != "decision_digest"},
        "decision_digest": contract["decision_digest"],
        "observations": [
            {
                "metric_id": "restart_recovery_wall_time", "status": "MEASURED",
                "value": value, "unit": "milliseconds", "evidence_class": "MEASURED",
                "carrier_path": "measurement/recovery.raw.json", "carrier_sha256": "7" * 64,
                "dependency_id": "F02", "repetition": repetition,
                "dependency_heads": dependencies, "candidate": candidate,
                "preregistration_digest": "a" * 64, "freeze_digest": "b" * 64,
                "workload_digest": "c" * 64, "config_digest": "d" * 64,
                "fault_schedule_digest": "e" * 64,
            }
            for repetition, value in ((1, 10), (2, 11))
        ],
    }
    if extra_evidence:
        evidence.update(extra_evidence)
    evidence_path, contract_path = tmp_path / "evidence.json", tmp_path / "contract.json"
    evidence_path.write_text(json.dumps(evidence), encoding="utf-8")
    contract_path.write_text(json.dumps(contract), encoding="utf-8")
    return evidence_path, contract_path


def test_cli_has_no_mechanism_preselection_option(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        cli.main(["decide", "--input", "evidence.json", "--contract", "contract.json",
                  "--mechanism", "cache"])
    assert exc.value.code == 2
    assert "unrecognized arguments" in capsys.readouterr().err


def test_decide_is_deterministic_and_emits_fixed_safety_flags(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    evidence_path, contract_path = _fixtures(tmp_path)

    def decision(**_kwargs):
        return SimpleNamespace(to_dict=lambda: {
            "disposition": "BR-1", "disposition_digest": "f" * 64,
            "mechanisms": [{"mechanism": "cache", "adoption": False}],
        })

    monkeypatch.setattr(cli, "decide", decision)
    monkeypatch.setattr(cli, "verify_evidence", lambda *_args: {"verified": True, "errors": []})
    argv = ["decide", "--input", str(evidence_path), "--contract", str(contract_path)]
    assert cli.main(argv) == 0
    first = json.loads(capsys.readouterr().out)
    assert cli.main(argv) == 0
    second = json.loads(capsys.readouterr().out)
    assert first == second
    assert {key: first[key] for key in SAFETY} == SAFETY
    assert all(row["adoption"] is False for row in first["mechanisms"])


def test_decision_request_cannot_supply_mechanism_field(
    capsys: pytest.CaptureFixture[str], tmp_path: Path,
) -> None:
    evidence_path, contract_path = _fixtures(tmp_path, extra_evidence={"mechanism": "cache"})
    assert cli.main(["decide", "--input", str(evidence_path), "--contract", str(contract_path)]) == 2
    assert "unknown evidence fields" in capsys.readouterr().err


def test_verify_cli_calls_bound_verifier_and_keeps_safety_flags(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    evidence_path, contract_path = _fixtures(tmp_path)
    seen: list[tuple[dict, dict]] = []

    def verify(evidence: dict, contract: dict) -> dict:
        seen.append((evidence, contract))
        return {"verified": True, "errors": [], "production_eligible": False,
                "gate_promotion": False, "mechanism_adopted": False}

    monkeypatch.setattr(cli, "verify_evidence", verify)
    assert cli.main(["verify", "--input", str(evidence_path), "--contract", str(contract_path)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["verified"] is True
    assert {key: output[key] for key in SAFETY} == SAFETY
    assert len(seen) == 1
