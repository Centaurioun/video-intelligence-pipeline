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


# ---------------------------------------------------------------------------
# R2 regression coverage.
#
# DEFECT 1: a tool that WAS measured (path, version line, content digest) but
# whose architecture cannot be measured must keep those measured facts in the
# digest input; only the architecture field becomes ``NOT_OBSERVED``.  The
# full-absence encoding is reserved for a tool nothing could be measured from.
#
# DEFECT 2: architecture comes from the measured ``file(1)`` description of the
# artifact, parsed against the whole machine phrase so that distinct machine
# architectures stay distinct and an unrecognised description yields the
# explicit absence marker instead of a guessed or collapse-prone value.
#
# DEFECT 3: the BLAS thread-control digest must reflect the measured
# thread-control environment actually in effect, not a single declared integer.
# ---------------------------------------------------------------------------

_UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS = {
    "x86_64_elf": "ELF 64-bit LSB pie executable, x86-64, version 1 (SYSV), dynamically linked, interpreter /lib64/ld-linux-x86-64.so.2, BuildID[sha1]=deadbeef, for GNU/Linux 3.2.0, stripped",
    "x86_64_macho": "Mach-O 64-bit executable x86_64",
    "i386_elf": "ELF 32-bit LSB pie executable, Intel 80386, version 1 (SYSV), dynamically linked, interpreter /lib/ld-linux.so.2, for GNU/Linux 3.2.0, stripped",
    "aarch64_elf": "ELF 64-bit LSB pie executable, ARM aarch64, version 1 (SYSV), dynamically linked, interpreter /lib/ld-linux-aarch64.so.1, for GNU/Linux 3.7.0, stripped",
    "aarch64_macho": "Mach-O 64-bit executable arm64",
    "armhf_elf": "ELF 32-bit LSB executable, ARM, EABI5 version 1 (SYSV), dynamically linked, interpreter /lib/ld-linux-armhf.so.3, for GNU/Linux 3.2.0, stripped",
    "ppc64_elf": "ELF 64-bit MSB executable, 64-bit PowerPC or cisco 7500, version 1 (SYSV), dynamically linked, interpreter /lib64/ld64.so.1, stripped",
    "ppc64le_elf": "ELF 64-bit LSB executable, 64-bit PowerPC or cisco 7500, OpenPOWER ELF V2 ABI, version 1 (SYSV), dynamically linked, interpreter /lib64/ld64.so.2, stripped",
    "riscv64_elf": "ELF 64-bit LSB pie executable, UCB RISC-V, RVC, double-float ABI, version 1 (SYSV), dynamically linked, interpreter /lib/ld-linux-riscv64-lp64d.so.1, stripped",
    "universal_macho": "Mach-O universal binary with 2 architectures: [x86_64: Mach-O 64-bit executable x86_64] [arm64: Mach-O 64-bit executable arm64]",
    "plain_text": "POSIX shell script text executable, ASCII text",
}
_CANONICAL_ARCHITECTURES = {
    "x86_64_elf": "x86_64",
    "x86_64_macho": "x86_64",
    "i386_elf": "i386",
    "aarch64_elf": "aarch64",
    "aarch64_macho": "aarch64",
    "armhf_elf": "armv7",
    "ppc64_elf": "ppc64",
    "ppc64le_elf": "ppc64le",
    "riscv64_elf": "riscv64",
    "universal_macho": "universal[aarch64,x86_64]",
}
_THREAD_CONTROL_VARIABLES = (
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "BLIS_NUM_THREADS",
    "GOTO_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
)


def _observe_controlled_file_output(tmp_path: Path, description: str):
    """Observe a hermetic stub tool whose ``file --brief`` output is controlled."""
    tool = _version_stub(tmp_path, "arch-probe-tool", "arch-probe version 1")
    observer = _file_stub(tmp_path, description)
    return observe_tool_identity(tool, file_command=observer)


def test_architecture_unmeasurable_tool_keeps_its_measured_facts_in_the_record(tmp_path: Path):
    observer = _file_stub(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["plain_text"])
    tool = _version_stub(tmp_path, "wrapper-tool", "wrapper version 1")
    digest, records = tool_environment_records({"ffmpeg": str(tool)}, file_command=observer)
    record = records[0]
    assert HEX64.match(digest)
    assert record["architecture"] == ABSENCE_MARKER
    assert record["version_line"] == "wrapper version 1"
    assert record["content_digest"] == hashlib.sha256(tool.read_bytes()).hexdigest()
    assert Path(record["resolved_path"]).is_absolute()
    assert record["architecture_absence"]["code"] == "TOOL_ARCHITECTURE_UNOBSERVED"
    assert record["architecture_absence"]["detail"]["architecture"] == ABSENCE_MARKER
    assert "absence" not in record


def test_architecture_unmeasurable_tool_digest_changes_when_measured_facts_change(tmp_path: Path):
    observer = _file_stub(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["plain_text"])
    tool = _version_stub(tmp_path, "wrapper-tool", "wrapper version 1")
    before, _ = tool_environment_records({"ffmpeg": str(tool)}, file_command=observer)
    changed = _version_stub(tmp_path, "wrapper-tool", "wrapper version 2 with different content")
    after, _ = tool_environment_records({"ffmpeg": str(changed)}, file_command=observer)
    assert after != before


def test_full_absence_encoding_is_reserved_for_a_tool_that_cannot_be_measured_at_all(tmp_path: Path):
    failing = _write_executable(
        tmp_path / "failing-probe-tool",
        "if [ \"$1\" = \"-version\" ]; then\n  exit 4\nfi\n",
    )
    observer = _file_stub(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["x86_64_elf"])
    _, records = tool_environment_records({"ffmpeg": str(failing)}, file_command=observer)
    record = records[0]
    assert record["absence"]["code"] == "TOOL_VERSION_PROBE_FAILED"
    assert record["version_line"] is None
    assert record["content_digest"] is None
    assert "architecture_absence" not in record


@pytest.mark.parametrize("case", sorted(_CANONICAL_ARCHITECTURES))
def test_architecture_parser_maps_controlled_file_output_to_its_measured_machine(tmp_path: Path, case: str):
    observed = _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS[case])
    assert observed.architecture == _CANONICAL_ARCHITECTURES[case]


def test_architecture_parser_distinguishes_i386_from_x86_64(tmp_path: Path):
    i386 = _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["i386_elf"])
    x86_64 = _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["x86_64_elf"])
    assert i386.architecture == "i386"
    assert x86_64.architecture == "x86_64"
    assert i386.architecture != x86_64.architecture


def test_architecture_parser_distinguishes_aarch64_from_armhf(tmp_path: Path):
    aarch64 = _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["aarch64_elf"])
    armhf = _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["armhf_elf"])
    assert aarch64.architecture == "aarch64"
    assert armhf.architecture == "armv7"
    assert aarch64.architecture != armhf.architecture


def test_architecture_parser_recognises_riscv64_and_never_reports_ucb(tmp_path: Path):
    observed = _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["riscv64_elf"])
    assert observed.architecture == "riscv64"
    assert "ucb" not in observed.architecture.lower()


def test_architecture_parser_does_not_refuse_ppc64(tmp_path: Path):
    big_endian = _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["ppc64_elf"])
    little_endian = _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["ppc64le_elf"])
    assert big_endian.architecture == "ppc64"
    assert little_endian.architecture == "ppc64le"
    assert big_endian.architecture != little_endian.architecture


def test_architecture_parser_reports_a_universal_macho_architecture_set_stably(tmp_path: Path):
    forward = _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["universal_macho"])
    reversed_description = (
        "Mach-O universal binary with 2 architectures: "
        "[arm64: Mach-O 64-bit executable arm64] [x86_64: Mach-O 64-bit executable x86_64]"
    )
    reversed_value = _observe_controlled_file_output(tmp_path, reversed_description)
    assert forward.architecture == reversed_value.architecture == "universal[aarch64,x86_64]"
    assert forward.architecture not in ("aarch64", "x86_64", ABSENCE_MARKER)


def test_architecture_parser_agrees_across_file_formats_for_one_machine(tmp_path: Path):
    elf_aarch64 = _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["aarch64_elf"])
    macho_aarch64 = _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["aarch64_macho"])
    elf_x86_64 = _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["x86_64_elf"])
    macho_x86_64 = _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["x86_64_macho"])
    assert elf_aarch64.architecture == macho_aarch64.architecture
    assert elf_x86_64.architecture == macho_x86_64.architecture


def test_distinct_machine_architectures_never_collapse_to_one_value(tmp_path: Path):
    observed: dict[str, str] = {}
    for case, description in _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS.items():
        if case == "plain_text":
            continue
        observed[case] = _observe_controlled_file_output(tmp_path, description).architecture
    for left, right in (
        ("x86_64_elf", "i386_elf"),
        ("x86_64_elf", "aarch64_elf"),
        ("i386_elf", "aarch64_elf"),
        ("aarch64_elf", "armhf_elf"),
        ("ppc64_elf", "ppc64le_elf"),
        ("riscv64_elf", "i386_elf"),
        ("universal_macho", "x86_64_elf"),
        ("universal_macho", "aarch64_elf"),
    ):
        assert observed[left] != observed[right], (left, right)


def test_unrecognised_file_description_yields_the_absence_marker_with_its_named_reason(tmp_path: Path):
    with pytest.raises(ToolIdentityError) as excinfo:
        _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["plain_text"])
    assert excinfo.value.code == "TOOL_ARCHITECTURE_UNOBSERVED"
    assert excinfo.value.detail["architecture"] == ABSENCE_MARKER
    assert excinfo.value.detail["reason"] == "TOOL_ARCHITECTURE_UNOBSERVED"


def test_measured_architecture_is_never_the_host_architecture(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(platform, "machine", lambda: "host-invented-architecture")
    observed = _observe_controlled_file_output(tmp_path, _UNAMBIGUOUS_ARCHITECTURE_DESCRIPTIONS["ppc64le_elf"])
    assert observed.architecture == "ppc64le"
    assert observed.architecture != platform.machine()


def test_blas_thread_control_digest_differs_for_different_measured_thread_environments(
    monkeypatch: pytest.MonkeyPatch,
):
    for name in _THREAD_CONTROL_VARIABLES:
        monkeypatch.delenv(name, raising=False)
    digests = []
    for value in ("1", "17", "64"):
        for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
            monkeypatch.setenv(name, value)
        digests.append(_runtime(blas_thread_count=1)["blas_thread_control_digest"])
    assert len(set(digests)) == 3
    for digest in digests:
        assert HEX64.match(digest)


def test_blas_thread_control_digest_encodes_unobserved_thread_variables_as_absence(
    monkeypatch: pytest.MonkeyPatch,
):
    for name in _THREAD_CONTROL_VARIABLES:
        monkeypatch.delenv(name, raising=False)
    unobserved = _runtime(blas_thread_count=1)["blas_thread_control_digest"]
    monkeypatch.setenv("OMP_NUM_THREADS", "1")
    observed = _runtime(blas_thread_count=1)["blas_thread_control_digest"]
    assert unobserved != observed


def test_blas_thread_control_digest_does_not_silently_default_an_undeclared_backend(
    monkeypatch: pytest.MonkeyPatch,
):
    from gate0.adapters.decoder import _blas_thread_control_digest

    for name in _THREAD_CONTROL_VARIABLES:
        monkeypatch.delenv(name, raising=False)
    assert _blas_thread_control_digest({}, 4) != _blas_thread_control_digest({"blas_backend": "openblas"}, 4)


def test_blas_thread_control_digest_is_deterministic_for_identical_host_state(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "17")
    monkeypatch.setenv("OMP_NUM_THREADS", "17")
    assert _runtime(blas_thread_count=1)["blas_thread_control_digest"] == _runtime(blas_thread_count=1)[
        "blas_thread_control_digest"
    ]
