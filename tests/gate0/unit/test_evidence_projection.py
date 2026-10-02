"""Task-3 registration-origin capture tests over synthetic temporary bundles."""
from __future__ import annotations

import importlib
import importlib.util
import os
from pathlib import Path
import subprocess
import copy
from dataclasses import replace
import inspect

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
     "stat_follow_symlinks", "NotImplementedError", "close_error_after_real_close"),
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
    elif missing_semantics == "NotImplementedError":
        real_open = projection.os.open
        def unavailable_open(path, flags, *args, **kwargs):
            if "dir_fd" in kwargs:
                raise NotImplementedError("synthetic missing dir_fd behavior")
            return real_open(path, flags, *args, **kwargs)
        monkeypatch.setattr(projection.os, "open", unavailable_open)
    else:
        real_open = projection.os.open
        real_close = projection.os.close
        directory_opens = 0
        acquired_fds = []
        close_raised = False
        failed_sessions = []
        real_release = projection._release_origin_graph

        def fail_during_graph(path, flags, *args, **kwargs):
            nonlocal directory_opens
            if "dir_fd" in kwargs:
                directory_opens += 1
                if directory_opens == 2:
                    raise NotImplementedError("synthetic graph acquisition interruption")
            fd = real_open(path, flags, *args, **kwargs)
            if path == n4a_lineage["root"] or "dir_fd" in kwargs:
                acquired_fds.append(fd)
            return fd

        def close_then_report_error(fd):
            nonlocal close_raised
            real_close(fd)
            if not close_raised:
                close_raised = True
                raise OSError("synthetic close report after real close")

        def observe_release(session):
            failed_sessions.append(session)
            return real_release(session)

        monkeypatch.setattr(projection.os, "open", fail_during_graph)
        monkeypatch.setattr(
            projection.os, "supports_dir_fd",
            set(projection.os.supports_dir_fd) | {fail_during_graph},
        )
        monkeypatch.setattr(projection.os, "close", close_then_report_error)
        monkeypatch.setattr(projection, "_release_origin_graph", observe_release)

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
    if missing_semantics == "close_error_after_real_close":
        assert failed_sessions, "partial graph session was not retained for cleanup disposition"
        assert failed_sessions[0].entries, "cleanup failure discarded uncertain descriptor ownership"
        for fd in acquired_fds:
            with pytest.raises(OSError):
                os.fstat(fd)
    with pytest.raises(EvidenceDagError):
        boundary._begin_capture(application)


def test_capture_exact_registered_application_and_bytes(capture_registered):
    case = capture_registered
    projection = _projection_module()
    capture = getattr(projection, "capture_signed_image_projection_source", None)
    assert capture is not None, "Task-3 capture API is absent"
    assert tuple(inspect.signature(capture).parameters) == ("application",)
    source = capture(case["application"])
    assert source.source_application is case["application"]
    assert source.repository_context is case["context"]
    assert source.generation_identity == case["context"].generation_identity
    for name, expected in case["expected"].items():
        assert getattr(source, name) == expected
    assert all(type(getattr(source, name)) is bytes for name in case["expected"]
               if name.endswith("_bytes"))
    assert tuple(slot for slot, _ in source.special_slot_state) == (-1, -2, -3, -4, -5, -6, -7)
    assert source.special_slot_state[3][1] == bytes(32)
    assert source.special_slot_state[5][1] == bytes(32)
    assert type(source.code_directory_identity.code_slot_sha256) is tuple
    assert type(source.code_directory_identity.special_slot_sha256) is tuple
    assert source._capture_registration is case["binding"].registration_token
    assert case["binding"].session.released
    assert set(case["trace"]["closed_origin_fds"]) == set(case["trace"]["origin_fds"])


@pytest.mark.parametrize("impostor_kind", (
    "copy", "equal_reconstruction", "forged_token", "stale_generation",
    "cross_context", "other_invocation", "mismatched_subject",
))
def test_capture_impostor_refuses_without_consuming_origin(capture_registered, impostor_kind):
    case = capture_registered
    projection = _projection_module()
    capture = getattr(projection, "capture_signed_image_projection_source", None)
    assert capture is not None, "Task-3 capture API is absent"
    original = case["application"]
    if impostor_kind == "copy":
        impostor = copy.copy(original)
    elif impostor_kind == "equal_reconstruction":
        impostor = replace(original)
    elif impostor_kind == "forged_token":
        impostor = replace(original, _registration_token=object())
    elif impostor_kind == "stale_generation":
        impostor = replace(original, _generation_identity="0" * 64)
    elif impostor_kind == "cross_context":
        impostor = replace(original, _repository_context_token=object())
    elif impostor_kind == "other_invocation":
        impostor = replace(original, _lifecycle_token=object())
    else:
        impostor = replace(original, _subject_path=Path(original._subject_path) / "elsewhere")
    with pytest.raises(EvidenceDagError):
        capture(impostor)
    assert not case["binding"].session.released
    assert not case["trace"]["reads"]
    source = capture(original)
    assert source.source_application is original


def test_capture_executable_acquired_once_no_fallback(capture_registered, monkeypatch):
    case = capture_registered
    projection = _projection_module()
    capture = getattr(projection, "capture_signed_image_projection_source", None)
    assert capture is not None, "Task-3 capture API is absent"
    executable_fd = case["binding"].session.role_fds["executable"]
    real_open = projection.os.open
    def forbid_executable_reopen(path, flags, *args, **kwargs):
        if path in {"StageBSandboxRunner", "Info.plist", "CodeResources"}:
            raise AssertionError("capture attempted physical-input path fallback")
        return real_open(path, flags, *args, **kwargs)
    monkeypatch.setattr(projection.os, "open", forbid_executable_reopen)
    source = capture(case["application"])
    for name in (
        "executable_code_region_bytes", "superblob_index_bytes", "code_directory_bytes",
        "entitlements_blob_bytes", "der_entitlements_blob_bytes",
        "requirements_blob_sha256", "cms_signature_blob_sha256",
    ):
        assert getattr(source, name) == case["expected"][name]
    assert case["trace"]["reads"].count(executable_fd) >= 1
    assert case["trace"]["origin_fds"].count(executable_fd) == 1


def test_capture_short_reads_complete_once(capture_registered, monkeypatch):
    case = capture_registered
    projection = _projection_module()
    capture = getattr(projection, "capture_signed_image_projection_source", None)
    assert capture is not None, "Task-3 capture API is absent"
    executable_fd = case["binding"].session.role_fds["executable"]
    original_read = projection.os.read
    monkeypatch.setattr(projection.os, "read", lambda fd, size: original_read(fd, min(size, 7)))
    source = capture(case["application"])
    assert source.info_plist_bytes == case["expected"]["info_plist_bytes"]
    assert source.code_directory_bytes == case["expected"]["code_directory_bytes"]
    assert case["trace"]["reads"].count(executable_fd) > 1
    assert case["trace"]["origin_fds"].count(executable_fd) == 1
    assert set(case["trace"]["closed_origin_fds"]) == set(case["trace"]["origin_fds"])


@pytest.mark.parametrize(("failure", "role"), [
    (failure, role)
    for failure in ("unreadable", "empty", "wrong_type", "short_eof",
                    "truncation", "inconsistency", "missing")
    for role in ("executable", "info_plist", "code_resources")
] + [("read_exception", "executable"), ("extraction_exception", "executable"),
     ("malformed_header", "executable")])
def test_capture_io_and_extraction_fail_closed(capture_registered, monkeypatch, failure, role):
    case = capture_registered
    projection = _projection_module()
    capture = getattr(projection, "capture_signed_image_projection_source", None)
    assert capture is not None, "Task-3 capture API is absent"
    paths = {
        "executable": case["application"]._subject_path / "Contents/MacOS/StageBSandboxRunner",
        "info_plist": case["application"]._subject_path / "Contents/Info.plist",
        "code_resources": case["application"]._subject_path / "Contents/_CodeSignature/CodeResources",
    }
    if failure == "extraction_exception":
        if role != "executable":
            return
        monkeypatch.setattr(projection, "_extract_source_fields",
                            lambda *args: (_ for _ in ()).throw(ValueError("synthetic malformed image")))
    elif failure == "read_exception":
        if role != "executable":
            return
        original_read = projection.os.read
        failed = False
        def fail_once(fd, size):
            nonlocal failed
            if not failed:
                failed = True
                raise OSError(5, "synthetic read failure")
            return original_read(fd, size)
        monkeypatch.setattr(projection.os, "read", fail_once)
    elif failure == "unreadable":
        target_fd = case["binding"].session.role_fds[role]
        original_read = projection.os.read
        def deny_target(fd, size):
            if fd == target_fd:
                raise PermissionError(13, "synthetic EACCES")
            return original_read(fd, size)
        monkeypatch.setattr(projection.os, "read", deny_target)
    elif failure in {"empty", "truncation"}:
        paths[role].write_bytes(b"")
    elif failure == "wrong_type":
        saved = paths[role].with_name(paths[role].name + ".saved")
        paths[role].rename(saved)
        paths[role].mkdir()
    elif failure == "missing":
        paths[role].unlink()
    elif failure == "malformed_header":
        if role != "executable":
            return
        paths[role].write_bytes(b"\xcf\xfa\xed\xfe")
    elif failure == "short_eof":
        target_fd = case["binding"].session.role_fds[role]
        original_read = projection.os.read
        sent = False
        def eof_target(fd, size):
            nonlocal sent
            if fd == target_fd and not sent:
                sent = True
                return b""
            return original_read(fd, size)
        monkeypatch.setattr(projection.os, "read", eof_target)
    elif failure == "inconsistency":
        target_fd = case["binding"].session.role_fds[role]
        original_fstat = projection.os.fstat
        calls = 0
        def inconsistent_fstat(fd):
            nonlocal calls
            value = original_fstat(fd)
            if fd == target_fd:
                calls += 1
                if calls == 2:
                    changed_stat = list(value)
                    changed_stat[6] += 1
                    return os.stat_result(changed_stat)
            return value
            return value
        monkeypatch.setattr(projection.os, "fstat", inconsistent_fstat)
    with pytest.raises(EvidenceDagError):
        capture(case["application"])
    assert case["binding"].state == "REFUSED"
    assert case["binding"].session.released
    assert set(case["trace"]["closed_origin_fds"]) == set(case["trace"]["origin_fds"])
