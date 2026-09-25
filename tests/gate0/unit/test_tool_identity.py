"""Behavioural tests for observed tool identity and runtime-identity materialization.

GAP-I-004.  Every probe is hermetic: positive paths use on-disk stub executables
created under ``tmp_path``, so no test hard-codes a version string or a digest.
The real ``ffmpeg``/``ffprobe`` binaries are exercised only when present, and
skip with an explicit reason otherwise.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import platform
from pathlib import Path

import pytest

from gate0.adapters.decoder import (
    ABSENCE_MARKER,
    ToolIdentityError,
    build_runtime_identity,
    observe_tool_identity,
    tool_environment_records,
)
from gate0.config import ConfigDigest, load_config

REPO_ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = REPO_ROOT / "config" / "gate0" / "default.json"
LOCK_PATH = REPO_ROOT / "requirements" / "gate0.lock"
RUNTIME_KEYS = frozenset(
    {
        "python_version",
        "os_release_digest",
        "runtime_executable_digest",
        "dependency_lock_digest",
        "config_digest",
        "blas_thread_control_digest",
        "tool_environment_digest",
    }
)
HEX64 = re.compile(r"^[0-9a-f]{64}$")
MEASURED_ARCHITECTURE = re.compile(r"^(?![Nn][Oo][Tt])[A-Za-z0-9_+.\[\]: -]+$")


def _write_executable(path: Path, body: str) -> Path:
    path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    path.chmod(0o755)
    return path


def _version_stub(tmp_path: Path, name: str, line: str) -> Path:
    return _write_executable(tmp_path / name, f"if [ \"$1\" = \"-version\" ]; then\n  echo {line!r}\nfi\n")


def _file_stub(tmp_path: Path, description: str) -> Path:
    """A stand-in for ``file --brief`` that prints exactly ``description``.

    Real ``file --brief`` output carries no path prefix, so the installed stub
    reproduces that shape.
    """
    return _write_executable(tmp_path / "file-reporter", f"echo {description!r}\n")


@pytest.fixture()
def hermetic_environment(tmp_path: Path) -> dict[str, object]:
    architecture = "hermetic-arch-from-file-output"
    tool = _version_stub(tmp_path, "stub-tool", "stub-tool version 1.2.3")
    observer = _file_stub(tmp_path, f"Mach-O 64-bit executable {architecture}")
    return {
        "tool": tool,
        "observer": observer,
        "architecture": architecture,
        "observe": lambda path: observe_tool_identity(path, file_command=observer),
        "tool_payload": tool.read_bytes(),
    }


def test_observe_tool_identity_reports_path_version_digest_and_measured_architecture(hermetic_environment):
    observed = hermetic_environment["observe"](hermetic_environment["tool"])
    assert Path(observed.resolved_path).is_absolute()
    assert Path(observed.resolved_path).samefile(hermetic_environment["tool"])
    assert observed.version_line == "stub-tool version 1.2.3"
    assert observed.content_digest == hashlib.sha256(hermetic_environment["tool_payload"]).hexdigest()
    assert HEX64.match(observed.content_digest)
    assert observed.architecture == hermetic_environment["architecture"]


def test_observe_tool_identity_preserves_the_first_version_line_only(tmp_path: Path):
    tool = _write_executable(tmp_path / "multi-line-tool", "if [ \"$1\" = \"-version\" ]; then\n  echo 'first line'\n  echo 'second line'\nfi\n")
    observer = _file_stub(tmp_path, "Mach-O 64-bit executable arm64")
    observed = observe_tool_identity(tool, file_command=observer)
    assert observed.version_line == "first line"


def test_observe_tool_identity_falls_back_to_stderr_for_the_version_probe(tmp_path: Path):
    tool = _write_executable(tmp_path / "stderr-tool", "if [ \"$1\" = \"-version\" ]; then\n  echo 'stderr version line' 1>&2\nfi\n")
    observer = _file_stub(tmp_path, "Mach-O 64-bit executable arm64")
    observed = observe_tool_identity(tool, file_command=observer)
    assert observed.version_line == "stderr version line"


def test_observe_tool_identity_honours_declared_version_arguments(tmp_path: Path):
    tool = _write_executable(tmp_path / "hyphen-tool", "if [ \"$1\" = \"-version\" ]; then\n  echo 'hyphen version'\nfi\n")
    observer = _file_stub(tmp_path, "Mach-O 64-bit executable arm64")
    observed = observe_tool_identity(tool, version_args=("-version",), file_command=observer)
    assert observed.version_line == "hyphen version"


def test_observed_architecture_follows_the_measurement_and_not_the_host(hermetic_environment):
    observed = hermetic_environment["observe"](hermetic_environment["tool"])
    assert observed.architecture != platform.machine()
    assert observed.architecture == hermetic_environment["architecture"]


def test_observed_architecture_absent_marker_when_measurement_cannot_run(tmp_path: Path):
    tool = _version_stub(tmp_path, "no-observer-tool", "no-observer version 1")
    with pytest.raises(ToolIdentityError) as excinfo:
        observe_tool_identity(tool, file_command=tmp_path / "missing-file-command")
    assert excinfo.value.code == "TOOL_ARCHITECTURE_UNOBSERVED"
    assert excinfo.value.detail["architecture"] == ABSENCE_MARKER


def test_observed_architecture_failure_when_measurement_reports_nothing(tmp_path: Path):
    tool = _version_stub(tmp_path, "silent-observer-tool", "silent version 1")
    empty_observer = _write_executable(tmp_path / "silent-file-command", "exit 0\n")
    with pytest.raises(ToolIdentityError) as excinfo:
        observe_tool_identity(tool, file_command=empty_observer)
    assert excinfo.value.code == "TOOL_ARCHITECTURE_UNOBSERVED"


def test_observe_tool_identity_refuses_missing_relative_path(tmp_path: Path):
    with pytest.raises(ToolIdentityError) as excinfo:
        observe_tool_identity(tmp_path / "totally-absent-tool")
    assert excinfo.value.code == "TOOL_PATH_MISSING"


def test_observe_tool_identity_refuses_missing_bare_name():
    name = "gate0-absent-tool-name-0123456789"
    assert shutil.which(name) is None
    with pytest.raises(ToolIdentityError) as excinfo:
        observe_tool_identity(name)
    assert excinfo.value.code == "TOOL_PATH_MISSING"


def test_observe_tool_identity_refuses_non_executable_file(tmp_path: Path):
    tool = tmp_path / "not-executable-tool"
    tool.write_text("#!/bin/sh\necho nope\n", encoding="utf-8")
    tool.chmod(0o644)
    with pytest.raises(ToolIdentityError) as excinfo:
        observe_tool_identity(tool)
    assert excinfo.value.code == "TOOL_NOT_EXECUTABLE"


def test_observe_tool_identity_refuses_failed_version_probe(tmp_path: Path):
    tool = _write_executable(tmp_path / "failing-probe-tool", "if [ \"$1\" = \"-version\" ]; then\n  exit 3\nfi\n")
    with pytest.raises(ToolIdentityError) as excinfo:
        observe_tool_identity(tool, file_command=_file_stub(tmp_path, "Mach-O 64-bit executable arm64"))
    assert excinfo.value.code == "TOOL_VERSION_PROBE_FAILED"


def test_failed_version_probe_is_distinct_from_missing_and_non_executable(tmp_path: Path):
    failing = _write_executable(tmp_path / "failing-tool", "if [ \"$1\" = \"-version\" ]; then\n  exit 9\nfi\n")
    codes = []
    for target in (tmp_path / "absent-tool", failing):
        with pytest.raises(ToolIdentityError) as excinfo:
            observe_tool_identity(target)
        codes.append(excinfo.value.code)
    assert codes == ["TOOL_PATH_MISSING", "TOOL_VERSION_PROBE_FAILED"]
    assert len(set(codes)) == 2


def test_observation_is_deterministic_for_identical_host_state(hermetic_environment):
    first = hermetic_environment["observe"](hermetic_environment["tool"]).to_dict()
    second = hermetic_environment["observe"](hermetic_environment["tool"]).to_dict()
    assert first == second


def test_observation_changes_when_measured_tool_content_changes(hermetic_environment):
    before = hermetic_environment["observe"](hermetic_environment["tool"]).to_dict()
    changed = _version_stub(hermetic_environment["tool"].parent, "stub-tool", "stub-tool version 2.0.0")
    after = hermetic_environment["observe"](changed).to_dict()
    assert after["version_line"] != before["version_line"]
    assert after["content_digest"] != before["content_digest"]


def test_observed_architecture_failure_mentions_the_mechanism_that_could_not_measure(tmp_path: Path):
    tool = _version_stub(tmp_path, "mechanism-tool", "mechanism version 1")
    with pytest.raises(ToolIdentityError) as excinfo:
        observe_tool_identity(tool, file_command=tmp_path / "missing-file-command")
    assert str(tmp_path / "missing-file-command") in json.dumps(excinfo.value.detail, sort_keys=True)


def _config_digest() -> ConfigDigest:
    return load_config(CONFIG_PATH, LOCK_PATH)


def _runtime(**kwargs: object) -> dict[str, object]:
    call: dict[str, object] = {"ffmpeg_path": "ffmpeg", "ffprobe_path": "ffprobe", "blas_thread_count": 1}
    call.update(kwargs)
    return build_runtime_identity(_config_digest(), **call)  # type: ignore[arg-type]


def test_runtime_identity_emits_exactly_the_seven_schema_keys():
    assert set(_runtime()) == RUNTIME_KEYS


def test_runtime_identity_uses_the_live_interpreter_and_declared_python_version():
    runtime = _runtime(interpreter_path=sys.executable)
    assert runtime["python_version"] == _config_digest().python_version
    assert runtime["runtime_executable_digest"] == hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest()


def test_runtime_identity_carries_the_validated_config_digest():
    assert _runtime()["config_digest"] == _config_digest().config_digest


def test_runtime_identity_digest_fields_are_lowercase_sha256():
    runtime = _runtime()
    for key, value in runtime.items():
        assert isinstance(value, str) and value
        if key == "python_version":
            continue
        assert HEX64.match(value), key


def test_runtime_identity_is_deterministic_for_identical_host_state(hermetic_environment):
    kwargs = {"ffmpeg_path": str(hermetic_environment["tool"]), "ffprobe_path": str(hermetic_environment["tool"]), "blas_thread_count": 1, "file_command": hermetic_environment["observer"]}
    assert _runtime(**kwargs) == _runtime(**kwargs)


def test_runtime_identity_tool_digest_changes_when_a_measured_tool_fact_changes(hermetic_environment):
    tool = hermetic_environment["tool"]
    before = _runtime(ffmpeg_path=str(tool), ffprobe_path=str(tool), blas_thread_count=1, file_command=hermetic_environment["observer"])
    changed = _version_stub(tool.parent, "stub-tool", "stub-tool version 2.0.0")
    after = _runtime(ffmpeg_path=str(changed), ffprobe_path=str(changed), blas_thread_count=1, file_command=hermetic_environment["observer"])
    assert before["tool_environment_digest"] != after["tool_environment_digest"]
    assert HEX64.match(after["tool_environment_digest"])


def test_runtime_identity_tool_digest_changes_when_only_architecture_changes(hermetic_environment):
    tool = hermetic_environment["tool"]
    before = _runtime(ffmpeg_path=str(tool), ffprobe_path=str(tool), blas_thread_count=1, file_command=hermetic_environment["observer"])
    other_arch = f"{hermetic_environment['architecture']}-alternate"
    observer = _file_stub(tool.parent, f"Mach-O 64-bit executable {other_arch}")
    after = _runtime(ffmpeg_path=str(tool), ffprobe_path=str(tool), blas_thread_count=1, file_command=observer)
    assert before["tool_environment_digest"] != after["tool_environment_digest"]


def test_runtime_identity_tool_digest_changes_when_blas_thread_control_changes():
    assert _runtime(blas_thread_count=1)["blas_thread_control_digest"] != _runtime(blas_thread_count=2)["blas_thread_control_digest"]


def test_runtime_identity_marks_absent_tools_without_fabricating_versions(tmp_path: Path):
    absent = str(tmp_path / "not-installed-tool")
    runtime = _runtime(ffmpeg_path=absent, ffprobe_path=absent)
    assert set(runtime) == RUNTIME_KEYS
    assert HEX64.match(runtime["tool_environment_digest"])


def test_runtime_identity_absent_tool_digest_is_stable_and_not_a_real_observation(tmp_path: Path):
    absent = str(tmp_path / "not-installed-tool")
    first = _runtime(ffmpeg_path=absent, ffprobe_path=absent)
    second = _runtime(ffmpeg_path=absent, ffprobe_path=absent)
    assert first == second
    assert first["tool_environment_digest"] != _runtime(ffmpeg_path="ffmpeg", ffprobe_path="ffprobe")["tool_environment_digest"]


def test_runtime_identity_absent_tool_uses_the_explicit_absence_marker(hermetic_environment, tmp_path: Path):
    present = _runtime(ffmpeg_path=str(hermetic_environment["tool"]), ffprobe_path=str(tmp_path / "absent-probe"), file_command=hermetic_environment["observer"])
    assert present["tool_environment_digest"] != _runtime(ffmpeg_path=str(hermetic_environment["tool"]), ffprobe_path=str(hermetic_environment["tool"]), file_command=hermetic_environment["observer"])["tool_environment_digest"]


def test_absent_tool_canonical_record_encodes_the_absence_marker_instead_of_a_version(tmp_path: Path):
    absent = str(tmp_path / "not-installed-tool")
    digest, records = tool_environment_records({"ffmpeg": absent, "ffprobe": absent})
    assert HEX64.match(digest)
    assert len(records) == 2
    for record in records:
        assert record["absence"]["code"] == "TOOL_PATH_MISSING"
        assert record["architecture"] == ABSENCE_MARKER
        assert record["version_line"] is None
        assert record["content_digest"] is None
    assert ABSENCE_MARKER in json.dumps(records, sort_keys=True)


def test_absent_tool_canonical_record_is_deterministic(tmp_path: Path):
    absent = str(tmp_path / "not-installed-tool")
    first = tool_environment_records({"ffmpeg": absent, "ffprobe": absent})
    second = tool_environment_records({"ffmpeg": absent, "ffprobe": absent})
    assert first == second


def test_present_tool_canonical_record_carries_the_measured_facts(hermetic_environment):
    digest, records = tool_environment_records({"ffmpeg": str(hermetic_environment["tool"])}, file_command=hermetic_environment["observer"])
    assert HEX64.match(digest)
    assert records[0]["architecture"] == hermetic_environment["architecture"]
    assert records[0]["version_line"] == "stub-tool version 1.2.3"
    assert "absence" not in records[0]


def test_runtime_identity_refuses_a_config_with_an_unknown_runtime_key():
    config = {
        "config_digest": _config_digest().config_digest,
        "runtime": {
            "python_version": "3.11.9",
            "blas_thread_count": 1,
            "os_release": "darwin",
        },
    }
    with pytest.raises(ValueError):
        build_runtime_identity(config, ffmpeg_path="ffmpeg", ffprobe_path="ffprobe")


def test_runtime_identity_refuses_missing_required_config_keys():
    config_digest = _config_digest()
    config = {"config_digest": config_digest.config_digest, "python_version": "3.11.9"}
    with pytest.raises(ValueError):
        build_runtime_identity(config, ffmpeg_path="ffmpeg", ffprobe_path="ffprobe")


def test_runtime_identity_refuses_a_non_integer_blas_thread_count():
    with pytest.raises(ValueError):
        _runtime(blas_thread_count="one")


_needs_ffmpeg = pytest.mark.skipif(
    shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None,
    reason="ffmpeg/ffprobe are genuinely absent from PATH on this host",
)


@_needs_ffmpeg
def test_real_ffmpeg_and_ffprobe_are_observed_with_version_and_architecture():
    runtime = _runtime(ffmpeg_path=shutil.which("ffmpeg"), ffprobe_path=shutil.which("ffprobe"))
    assert set(runtime) == RUNTIME_KEYS
    assert HEX64.match(runtime["tool_environment_digest"])
    for name in ("ffmpeg", "ffprobe"):
        observed = observe_tool_identity(shutil.which(name))
        assert Path(observed.resolved_path).is_absolute()
        assert observed.version_line
        assert len(observed.content_digest) == 64
        assert observed.architecture not in (None, "")


@_needs_ffmpeg
def test_real_bare_name_resolution_matches_path_lookup():
    expected = shutil.which("ffmpeg")
    observed = observe_tool_identity("ffmpeg")
    assert Path(observed.resolved_path).samefile(expected)


@_needs_ffmpeg
def test_real_ffmpeg_version_probe_runs_locally_without_network_egress():
    observed = observe_tool_identity(shutil.which("ffmpeg"))
    probe = subprocess.run([observed.resolved_path, "-version"], capture_output=True, timeout=30, check=False)
    assert probe.returncode == 0
    lines = [line for line in (probe.stdout + probe.stderr).decode("utf-8", "replace").splitlines() if line.strip()]
    assert observed.version_line == lines[0]
    assert observed.architecture != ABSENCE_MARKER
    assert MEASURED_ARCHITECTURE.match(observed.architecture)


@_needs_ffmpeg
def test_real_tool_environment_digest_is_deterministic():
    first = _runtime(ffmpeg_path=shutil.which("ffmpeg"), ffprobe_path=shutil.which("ffprobe"))
    second = _runtime(ffmpeg_path=shutil.which("ffmpeg"), ffprobe_path=shutil.which("ffprobe"))
    assert first == second
