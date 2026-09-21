"""Public REAL preview CLI boundary tests (synthetic/injected only)."""
from __future__ import annotations

import json
import inspect
from pathlib import Path

from vip_fvs import cli


def test_preview_real_dispatches_to_sealed_preview_chain(monkeypatch, tmp_path: Path, capsys):
    seen = {}

    def fake_preview(args):
        seen.update(vars(args))
        return {"scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW", "status": "PASS",
                "receipt_path": str(tmp_path / "preview-receipt.json")}

    monkeypatch.setattr(cli, "_preview_real", fake_preview)
    assert cli.main([
        "preview-real", "--plan", "plan.json", "--authorization", "auth.json",
        "--source", "source.mp4", "--output-root", str(tmp_path),
        "--ffprobe-executable", "ffprobe", "--ffmpeg-executable", "ffmpeg",
        "--run-id", "run-1", "--attempt-id", "attempt-1",
    ]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["scope"] == "LOCAL_REAL_NON_PRODUCTION_PREVIEW"
    assert seen["plan"] == "plan.json" and seen["authorization"] == "auth.json"


def test_preview_real_is_not_synthetic_run(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(cli, "_preview_real", lambda args: {"status": "PASS"})
    monkeypatch.setattr("vip_fvs.coordinator.run_vertical_slice",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("synthetic path")))
    assert cli.main([
        "preview-real", "--plan", "p", "--authorization", "a", "--source", "s",
        "--output-root", str(tmp_path), "--ffprobe-executable", "probe",
        "--ffmpeg-executable", "ffmpeg", "--run-id", "r", "--attempt-id", "a1",
    ]) == 0


def test_preview_real_implementation_uses_distinct_receipt_and_no_synthetic_claims():
    source = inspect.getsource(cli._preview_real)
    assert "save_real_preview_receipt" in source
    assert "synthetic" not in source.lower()
    assert "gate3" not in source.lower()
