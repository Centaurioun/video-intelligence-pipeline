from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location("stage_b_controller", ROOT / "scripts" / "stage-b-signed-controller.py")
assert SPEC and SPEC.loader
controller = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(controller)


def test_controller_rejects_relative_paths():
    with pytest.raises(ValueError, match="APP_MUST_BE_ABSOLUTE"):
        controller.absolute("signed.app", "app")


def test_app_digest_is_stable_and_changes_on_content(tmp_path: Path):
    app = tmp_path / "Runner.app" / "Contents" / "MacOS"
    app.mkdir(parents=True)
    binary = app / "StageBSandboxRunner"
    binary.write_bytes(b"signed-binary")
    bundle = app.parents[1]
    first = controller.sha256_path(bundle)
    assert first == controller.sha256_path(bundle)
    binary.write_bytes(b"changed-binary")
    assert controller.sha256_path(bundle) != first


def test_controller_source_has_no_build_or_sign_mutation_commands():
    source = (ROOT / "scripts" / "stage-b-signed-controller.py").read_text(encoding="utf-8")
    assert "swift build" not in source
    assert '"--sign"' not in source
    assert "codesign --force" not in source


def test_sentinel_ports_are_dynamic():
    script = ROOT / "scripts" / "stage-b-loopback-sentinel.py"
    source = script.read_text(encoding="utf-8")
    assert 'bind(("127.0.0.1", 0))' in source
