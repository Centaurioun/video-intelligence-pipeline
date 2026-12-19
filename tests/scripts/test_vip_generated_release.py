"""No generated commits. Build a real tree from an isolated temporary index."""
import hashlib
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import uuid

import pytest

from vip_runtime import build_release as builder
from vip_runtime import runtime_release as runtime

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture
def binding(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(REPO), *args])
    base = git("rev-parse", "HEAD").decode().strip()
    tree = git("rev-parse", "HEAD^{tree}").decode().strip()
    (tmp_path / "STATE.json").write_text(json.dumps(dict(base=base, tree=tree, index=tree)))
    for name in ("overlay.diff", "baseline.diff"):
        (tmp_path / name).write_bytes(b"")
    hashes = "".join(hashlib.sha256((tmp_path / name).read_bytes()).hexdigest() + "  " + name + "\n"
                     for name in ("STATE.json", "baseline.diff", "overlay.diff")).encode()
    (tmp_path / "SHA256SUMS").write_bytes(hashes)
    return dict(repository=REPO, base_commit=base, expected_tree=tree, checkpoint=tmp_path,
                inventory_sha256=hashlib.sha256(hashes).hexdigest())


def test_generated_destination_and_source_binding(binding, tmp_path):
    with pytest.raises(runtime.RuntimeResolutionError):
        builder.build_generated_release(**binding, destination=tmp_path / "runtime/releases/.stage")
    with runtime.generated_workspace() as root:
        stage = root / "runtime/releases/.stage"
        for key, length in (("inventory_sha256", 64), ("expected_tree", 40), ("base_commit", 40)):
            with pytest.raises(builder.ReleaseBuildError):
                builder.build_generated_release(**dict(binding, **{key: "0" * length}), destination=stage)
        (binding["checkpoint"] / "overlay.diff").write_bytes(b"changed")
        with pytest.raises(builder.ReleaseBuildError):
            builder.build_generated_release(**binding, destination=stage)
        assert not stage.exists()


def test_generated_allowlist_and_normal_refusal(binding):
    with runtime.generated_workspace() as root:
        stage = root / "runtime/releases/.stage"
        receipt = builder.build_generated_release(**binding, destination=stage)
        assert receipt["base_commit"] == binding["base_commit"] and "source_commit" not in receipt
        assert receipt["source_tree"] == binding["expected_tree"]
        assert receipt["inventory_sha256"] == binding["inventory_sha256"]
        assert all(not name.startswith("application/tests/") for name in receipt["files"])
        path = "src/vip_fvs/bridge.py"
        raw = subprocess.check_output(["git", "-C", str(REPO), "show", binding["expected_tree"] + ":" + path])
        assert (stage / "application" / path).read_bytes() == raw
        with pytest.raises(runtime.RuntimeResolutionError, match="schema"):
            runtime._validate_release(stage)
        runtime._validate_release(stage, generated=True)
        (root / "config/python-executable").write_text(sys.executable + "\n")
        result = subprocess.run(["/bin/sh", str(stage / "launchers/vip-runtime.sh"), "info"],
                                cwd=root, env=dict(os.environ, VIP_WORKSPACE=str(root)), capture_output=True)
        assert result.returncode != 0 and b"schema" in result.stderr


def test_existing_commit_contract(binding, tmp_path):
    receipt = builder.build_release(REPO, binding["base_commit"], binding["expected_tree"], tmp_path / "normal")
    assert receipt["source_commit"] == binding["base_commit"] and "base_commit" not in receipt
    assert runtime._validate_release(tmp_path / "normal")[0] == receipt


def test_generated_activation_rejects_operational_root(tmp_path):
    with pytest.raises(runtime.RuntimeResolutionError, match="isolated"):
        runtime.activate_release(tmp_path, tmp_path / ".stage", python_executable=Path(sys.executable),
                                 generated=True)
    with pytest.raises(runtime.RuntimeResolutionError, match="isolated"):
        runtime.rollback_release(tmp_path, "previous", generated=True)


def test_generated_pointer_failure_preserves_prior(tmp_path, monkeypatch):
    with runtime.generated_workspace() as root:
        first, second = (root / "runtime/releases" / name for name in ("first", "second"))
        first.mkdir()
        second.mkdir()
        runtime._replace_current(root, first)
        def interrupt(*args):
            raise OSError("pointer injection")
        monkeypatch.setattr(runtime.os, "replace", interrupt)
        with pytest.raises(runtime.RuntimeResolutionError, match="pointer injection"):
            runtime._replace_current(root, second)
        assert (root / "runtime/current").resolve() == first and second.is_dir()
        assert not list((root / "runtime").glob(".current-*"))


@pytest.mark.skipif("VIP_GT_INPUTS" not in os.environ, reason="explicit generated checkpoints required")
def test_isolated_delivery_and_rollback(monkeypatch):
    """Probe two real checkpoint trees. Never use an operational workspace."""
    inputs = json.loads(os.environ["VIP_GT_INPUTS"])
    python = Path(os.environ["VIP_GT_PYTHON"])
    assert len(inputs) == 2
    with runtime.generated_workspace() as root:
        marker = root / "external-model-reference"
        marker.mkdir()
        config = dict(python_executable=str(python),
                      models=[dict(name="generated", path=str(marker), revision="fixture-v1")])
        (root / "config/runtime.json").write_text(json.dumps(config))
        (root / "config/python-executable").write_text(str(python) + "\n")
        env = dict(os.environ, VIP_WORKSPACE=str(root), PYTHONPATH="/nonexistent/antigravity")
        for key in ("VIP_GT_INPUTS", "VIP_GT_PYTHON"):
            env.pop(key)
        store = root / "runtime/releases"
        current = root / "runtime/current"
        def assemble(number):
            checkpoint, digest, base, tree = inputs[number]
            stage = store / f".stage-{number}"
            manifest = builder.build_generated_release(REPO, base, tree, Path(checkpoint), digest, stage)
            assert manifest["source_tree"] == tree and manifest["base_commit"] == base
            assert "source_commit" not in manifest
            print(tree, len(manifest["files"]), hashlib.sha256((stage / "release-manifest.json").read_bytes()).hexdigest())
            return stage, manifest["release_id"]

        def launch(release, *args, success=True):
            proc = subprocess.run(["/bin/sh", str(release / "launchers/vip-runtime.sh"), *args],
                                  env=env, cwd=root, timeout=35, text=True, capture_output=True)
            assert (proc.returncode == 0) == success, (proc.stdout[-250:], proc.stderr[-500:])
            assert str(REPO) not in proc.stdout
            return proc.stdout

        stage, old_id = assemble(0)
        old = runtime.activate_release(root, stage, python_executable=python, generated=True)
        assert current.resolve() == old
        with pytest.raises(runtime.RuntimeResolutionError):
            runtime.resolve_current(root)
        launch(old, "info", success=False)
        stage, new_id = assemble(1)
        with monkeypatch.context() as block:
            original = os.replace
            def interrupt(src, dst):
                if Path(dst) == current:
                    raise OSError("interrupted swap")
                return original(src, dst)
            block.setattr(runtime.os, "replace", interrupt)
            with pytest.raises(runtime.RuntimeResolutionError, match="interrupted swap"):
                runtime.activate_release(root, stage, python_executable=python, generated=True)
        assert current.resolve() == old and (store / new_id).is_dir()
        new = runtime.rollback_release(root, new_id, generated=True)
        assert current.resolve() == new
        info = json.loads(launch(new, "--generated-qualification", "info"))
        assert info["release_id"] == new_id and info["models"] == config["models"]
        for surface in ("desktop", "mcp"):
            assert "usage:" in launch(new, "--generated-qualification", surface, "--help").lower()
            launch(new, surface, "--help", success=False)
            launch(new, "--generated-qualification", surface, success=False)
        assert runtime.rollback_release(root, old_id, generated=True) == old
        assert current.resolve() == old and new.exists()
        assert json.loads(launch(old, "--generated-qualification", "info"))["release_id"] == old_id


def test_desktop_bundle_identity_and_qualification_exclusion():
    desktop_dir = REPO / "apps/macos/VIPDesktop"
    info_plist_path = desktop_dir / "Resources/Info.plist"
    raw_plist = info_plist_path.read_text(encoding="utf-8")
    assert "VIPDiscoveryQualification" not in raw_plist
    info = plistlib.loads(info_plist_path.read_bytes())
    assert info["CFBundleName"] == "VIP Discovery"
    assert info["CFBundleDisplayName"] == "VIP Discovery"
    assert "VIPDiscoveryWorkspace" not in info

    app_source = (desktop_dir / "Sources/VIPDesktopApp.swift").read_text(encoding="utf-8")
    assert "#if !DEBUG" in app_source

    build_script = (desktop_dir / "build_app.sh").read_text(encoding="utf-8")
    for flag in ("--workspace", "--out", "--codesign-identity"):
        assert flag in build_script
    assert 'codesign --force --sign "$SIGN_ID" --deep "$APP_BUNDLE"' in build_script
    assert 'codesign --verify --deep --strict "$APP_BUNDLE"' in build_script
