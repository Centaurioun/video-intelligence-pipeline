"""Task-3 registration-origin capture tests over synthetic temporary bundles."""
from __future__ import annotations

import importlib
import importlib.util
import os
from pathlib import Path
import subprocess

import pytest

from gate0.feasibility.macos_stage_b_evidence_constants import EvidenceDagError
from tests.gate0.unit.evidence_dag_fixtures import write_capture_bundle
from tests.gate0.unit.test_evidence_boundary import capture_registered, n4a_lineage


def _projection_module():
    spec = importlib.util.find_spec(
        "gate0.feasibility.macos_stage_b_evidence_projection",
    )
    assert spec is not None, "Task-3 retained-descriptor projection module is absent"
    return importlib.import_module(
        "gate0.feasibility.macos_stage_b_evidence_projection",
    )


def _replace_with_symlink(path: Path):
    saved = path.with_name(path.name + ".task3-saved")
    path.rename(saved)
    saved_target = saved.resolve()
    path.symlink_to(saved_target, target_is_directory=saved.is_dir())

    def restore():
        path.unlink()
        saved.rename(path)

    return restore


def _invoke_with_registration_mutation(n4a_lineage, monkeypatch, edge):
    boundary = importlib.import_module(
        "gate0.feasibility.macos_stage_b_evidence_boundary",
    )
    original_register = boundary._register
    root = n4a_lineage["root"]
    application_path = n4a_lineage["build_context"].sealed_destination.application_path
    targets = {
        "root": root,
        "build": root / ".stage-b-build",
        "generation": root / ".stage-b-build" / n4a_lineage["build_context"].generation_identity,
        "application": application_path,
        "Contents": application_path / "Contents",
        "MacOS": application_path / "Contents/MacOS",
        "_CodeSignature": application_path / "Contents/_CodeSignature",
        "executable": application_path / "Contents/MacOS/StageBSandboxRunner",
        "info_plist": application_path / "Contents/Info.plist",
        "code_resources": application_path / "Contents/_CodeSignature/CodeResources",
    }
    restored = []

    def fake_process(s2, build_context, private_s2_file, env):
        write_capture_bundle(build_context.sealed_destination.application_path)
        return subprocess.CompletedProcess(("synthetic",), 0, b"", b"")

    def register(handle, context, generation, kind, *args, **kwargs):
        original_register(handle, context, generation, kind, *args, **kwargs)
        if kind == "transient-app":
            assert targets[edge].exists(), f"registration-mutation target is absent: {targets[edge]}"
            restored.append(_replace_with_symlink(targets[edge]))

    monkeypatch.setattr(boundary, "_register", register)
    monkeypatch.setattr(boundary, "_run_stage_b_build_process", fake_process)
    try:
        application = boundary.invoke_stage_b_build_app(
            n4a_lineage["s2"], n4a_lineage["build_context"],
        )
        binding = next((value for value in getattr(boundary, "_CAPTURE_BINDINGS", {}).values()
                        if getattr(value, "application", None) is application), None)
        return boundary, application, binding, restored
    except BaseException:
        for restore in reversed(restored):
            restore()
        raise


def test_capture_registration_graph_precedes_bytes(capture_registered):
    projection = _projection_module()
    case = capture_registered
    binding = case["binding"]
    assert binding is not None, "trusted registration-origin binding is absent"
    assert binding.state == "ELIGIBLE"
    assert len(binding.session.entries) == 10
    assert case["trace"]["reads"] == []
    assert len([e for e in case["trace"]["events"] if e[0] == "graph-open" and e[1] == "Contents"]) == 1
    assert len(case["trace"]["origin_fds"]) == 10
    assert not case["trace"]["closed_origin_fds"]
    assert all(os.fstat(fd).st_mode for fd in binding.session.descriptors)
    assert projection._validate_origin_graph(binding.session) is None


@pytest.mark.parametrize(
    "edge",
    ("root", "build", "generation", "application", "Contents", "MacOS",
     "_CodeSignature", "executable", "info_plist", "code_resources"),
)
def test_capture_fixed_graph_nofollow_refuses_registration(edge, n4a_lineage, monkeypatch):
    _projection_module()
    boundary, application, binding, restored = _invoke_with_registration_mutation(
        n4a_lineage, monkeypatch, edge,
    )
    try:
        assert binding is not None, "registration must retain terminal capture status"
        assert binding.state == "REFUSED", binding.refusal_reason
        with pytest.raises(EvidenceDagError):
            boundary._begin_capture(application)
    finally:
        for restore in reversed(restored):
            restore()


@pytest.mark.parametrize(
    "missing_semantics",
    ("O_NOFOLLOW", "O_DIRECTORY", "O_CLOEXEC", "open_dir_fd",
     "stat_follow_symlinks", "NotImplementedError"),
)
def test_capture_required_platform_semantics_fail_closed(missing_semantics, n4a_lineage, monkeypatch):
    _projection_module()
    boundary = importlib.import_module(
        "gate0.feasibility.macos_stage_b_evidence_boundary",
    )
    projection = importlib.import_module(
        "gate0.feasibility.macos_stage_b_evidence_projection",
    )
    if missing_semantics in {"O_NOFOLLOW", "O_DIRECTORY", "O_CLOEXEC"}:
        monkeypatch.delattr(projection.os, missing_semantics, raising=False)
    elif missing_semantics == "open_dir_fd":
        monkeypatch.setattr(
            projection.os, "supports_dir_fd",
            set(projection.os.supports_dir_fd) - {projection.os.open},
        )
    elif missing_semantics == "stat_follow_symlinks":
        monkeypatch.setattr(
            projection.os, "supports_follow_symlinks",
            set(projection.os.supports_follow_symlinks) - {projection.os.stat},
        )
    else:
        real_open = projection.os.open
        def unavailable_open(path, flags, *args, **kwargs):
            if "dir_fd" in kwargs:
                raise NotImplementedError("synthetic missing dir_fd behavior")
            return real_open(path, flags, *args, **kwargs)
        monkeypatch.setattr(projection.os, "open", unavailable_open)

    def fake_process(s2, build_context, private_s2_file, env):
        write_capture_bundle(build_context.sealed_destination.application_path)
        return subprocess.CompletedProcess(("synthetic",), 0, b"", b"")

    monkeypatch.setattr(boundary, "_run_stage_b_build_process", fake_process)
    application = boundary.invoke_stage_b_build_app(
        n4a_lineage["s2"], n4a_lineage["build_context"],
    )
    binding = next((value for value in getattr(boundary, "_CAPTURE_BINDINGS", {}).values()
                    if getattr(value, "application", None) is application), None)
    assert binding is not None, "unsupported graph semantics must remain a terminal refusal"
    assert binding.state == "REFUSED"
    with pytest.raises(EvidenceDagError):
        boundary._begin_capture(application)
