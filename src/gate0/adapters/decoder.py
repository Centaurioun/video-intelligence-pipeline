"""Decoder seam for synthetic Gate-0 temporal tests.

The adapter deliberately preserves the supplied presentation sequence. It does
not infer frames from a nominal frame rate or reorder by PTS.

It is also the native home of the Gate-0 tool/runtime identity observer
(GAP-I-004): :func:`observe_tool_identity` measures a tool from the artifact on
disk and :func:`build_runtime_identity` materializes the seven-key
``$defs.runtime`` object that ``schemas/gate0/run_manifest.json`` declares.

Nothing here guesses.  Architecture is always measured from the artifact bytes
with an external local ``file(1)`` probe, never derived from the host platform;
when it cannot be measured the observation refuses with an explicit
``NOT_OBSERVED`` absence marker.  A tool that was otherwise measured (resolved
path, version line, content digest) keeps every one of those measured facts in
the digest input -- only its architecture field becomes ``NOT_OBSERVED`` -- and
the full-absence encoding is reserved for a tool nothing could be measured from.
No network, provider, or download activity is possible on these paths: execution
is limited to an already-present local binary plus local file hashing.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator, Mapping, Sequence

from gate0.inventory import RevisionRef

ABSENCE_MARKER = "NOT_OBSERVED"

TOOL_PATH_MISSING = "TOOL_PATH_MISSING"
TOOL_NOT_EXECUTABLE = "TOOL_NOT_EXECUTABLE"
TOOL_VERSION_PROBE_FAILED = "TOOL_VERSION_PROBE_FAILED"
TOOL_ARCHITECTURE_UNOBSERVED = "TOOL_ARCHITECTURE_UNOBSERVED"
TOOL_UNREADABLE = "TOOL_UNREADABLE"

NAMED_REFUSAL_CODES = (
    TOOL_PATH_MISSING,
    TOOL_NOT_EXECUTABLE,
    TOOL_VERSION_PROBE_FAILED,
    TOOL_ARCHITECTURE_UNOBSERVED,
    TOOL_UNREADABLE,
)

DEFAULT_FILE_COMMAND = Path("/usr/bin/file")
DEFAULT_VERSION_ARGS = ("-version",)
DEFAULT_PROBE_TIMEOUT_SECONDS = 30.0

RUNTIME_KEYS = (
    "python_version",
    "os_release_digest",
    "runtime_executable_digest",
    "dependency_lock_digest",
    "config_digest",
    "blas_thread_control_digest",
    "tool_environment_digest",
)

# The closed set of ``config.runtime`` members a runtime identity may consume.
_RUNTIME_ALLOWED_KEYS = frozenset(
    {
        "python_path",
        "python_version",
        "dependency_lock_path",
        "ffmpeg_path",
        "ffprobe_path",
        "blas_thread_count",
        "blas_backend",
        "cache_policy",
        "interpreter_path",
    }
)
_RUNTIME_REQUIRED_KEYS = ("python_version", "blas_thread_count")

# ``file --brief`` describes an artifact as a container keyword plus a bit-width
# and file-type phrase plus the machine phrase.  The architecture is read out of
# that measured description and is never taken from the host platform.
#
# The machine phrase is parsed as a WHOLE (never just its first token) and
# canonicalized onto a machine-architecture name, so that:
#   * distinct machine architectures keep distinct values: i386 != x86_64,
#     aarch64 != armv7, ppc64 != ppc64le, riscv64 != i386;
#   * one machine described by different ``file(1)`` spellings agrees:
#     ELF ``x86-64`` == Mach-O ``x86_64``; ELF ``ARM aarch64`` == Mach-O
#     ``arm64``;
#   * a universal (fat) Mach-O binary reports its measured architecture set in a
#     canonical order-independent form: ``universal[aarch64,x86_64]``;
#   * an unrecognised description yields ``None``, which the caller turns into
#     the explicit ``NOT_OBSERVED`` refusal -- never a guessed or merely
#     first-token value, and never the host platform's architecture.
#
# ``armhf`` (hard-float ABI) and ``armv7``/``armel`` (soft-float ABI) are the
# same 32-bit ARM machine architecture, so both canonicalize to ``armv7``; the
# ABI is not a machine-architecture distinction.
_ARCHITECTURE_PATTERN = re.compile(
    r"^(?P<container>Mach-O|ELF|PE32\+|PE32|MS-DOS)"
    r"(?P<header>[^,]*?)"
    r"\b(?P<kind>executable|object|library|dylib|bundle|relocatable)\b"
    r"(?:\s*,\s*|\s+)"
    r"(?P<machine>[^,(]*)",
    re.IGNORECASE,
)
_FAT_SLICE = re.compile(r"\[([^\[\]:]+):[^\[\]]*\]")
_BIT_WIDTH = re.compile(r"\b(32|64)[- ]bit\b")
_X86_64_PHRASE = re.compile(r"^(?:amd64|x64|x86[-_]64|amd x86[-_]64|intel x86[-_]64)$", re.IGNORECASE)
_IA32_PHRASES = (
    (re.compile(r"^(?:i386|intel 80386|x86)$", re.IGNORECASE), "i386"),
    (re.compile(r"^(?:i486|intel 80486)$", re.IGNORECASE), "i486"),
    (re.compile(r"^(?:i586|intel pentium.*|pentium.*)$", re.IGNORECASE), "i586"),
    (re.compile(r"^(?:i686|intel 686|intel core.*)$", re.IGNORECASE), "i686"),
)
_RISCV_PHRASE = re.compile(r"risc[- ]?v", re.IGNORECASE)
_PPC_PHRASE = re.compile(r"powerpc|ppc", re.IGNORECASE)
_ARM_PHRASE = re.compile(r"\barm\b|aarch64|arm64|armv[5-9]", re.IGNORECASE)
_ARCHITECTURE_QUALIFIERS = frozenset(
    {
        "lsb",
        "msb",
        "pie",
        "not",
        "stripped",
        "version",
        "sysv",
        "gnu",
        "freebsd",
        "little-endian",
        "big-endian",
        # Vendor prefixes that are not by themselves an architecture answer.
        "intel",
        "amd",
        "ucb",
        "arm",
        "powerpc",
        "ppc",
        "x86",
        "risc-v",
        "riscv",
    }
)
_TOOL_NAME = re.compile(r"^[a-z][a-z0-9_]{0,63}$", re.ASCII)
_HEX64 = re.compile(r"^[0-9a-f]{64}$", re.ASCII)

# The closed set of process-environment variables that carry BLAS thread
# control.  They are read from the live environment; an unset variable is
# recorded with the explicit ABSENCE_MARKER instead of a silent default.
BLAS_THREAD_ENVIRONMENT_VARIABLES = (
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "BLIS_NUM_THREADS",
    "GOTO_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
)


class ToolIdentityError(RuntimeError):
    """Named, machine-readable refusal for an unobservable tool fact."""

    def __init__(self, code: str, detail: Mapping[str, Any] | None = None) -> None:
        if code not in NAMED_REFUSAL_CODES:
            raise ValueError(f"unknown tool-identity refusal code: {code!r}")
        self.code = code
        self.detail: dict[str, Any] = dict(detail or {})
        super().__init__(f"{code}: {json.dumps(self.detail, sort_keys=True)}")


@dataclass(frozen=True)
class ToolIdentity:
    """A measured tool observation: path, version line, digest, architecture."""

    tool_name: str
    requested_path: str
    resolved_path: str
    version_line: str
    content_digest: str
    architecture: str
    architecture_mechanism: str
    architecture_output: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool_name": self.tool_name,
            "requested_path": self.requested_path,
            "resolved_path": self.resolved_path,
            "version_line": self.version_line,
            "content_digest": self.content_digest,
            "architecture": self.architecture,
            "architecture_mechanism": self.architecture_mechanism,
            "architecture_output": self.architecture_output,
        }


def _validate_target(path: Any) -> Path:
    if isinstance(path, Path):
        return path
    if isinstance(path, str) and path:
        return Path(path)
    raise ValueError("tool path must be a non-empty string or Path")


def _resolve_executable(name: str, path: Path) -> Path:
    located = shutil.which(name)
    if located:
        return Path(os.path.realpath(located))
    if path.is_file() and not os.access(path, os.X_OK):
        raise ToolIdentityError(TOOL_NOT_EXECUTABLE, {"requested_path": name, "resolved_path": str(path)})
    raise ToolIdentityError(TOOL_PATH_MISSING, {"requested_path": name, "resolved_path": None})


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _first_nonempty_line(text: str) -> str | None:
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return None


def _probe_version(resolved: Path, version_args: Sequence[str], timeout: float) -> str:
    try:
        probe = subprocess.run(
            [str(resolved), *version_args],
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ToolIdentityError(
            TOOL_VERSION_PROBE_FAILED,
            {"path": str(resolved), "detail": f"{type(exc).__name__}: {exc}"},
        ) from exc
    output = probe.stdout + probe.stderr
    version_line = _first_nonempty_line(output.decode("utf-8", "replace"))
    if probe.returncode != 0 or version_line is None:
        raise ToolIdentityError(
            TOOL_VERSION_PROBE_FAILED,
            {"path": str(resolved), "returncode": probe.returncode},
        )
    return version_line


def _canonical_architecture(phrase: str, *, bit_width: int | None, endianness: str | None) -> str | None:
    """Canonicalize one measured machine phrase, or ``None`` when it is no answer.

    ``bit_width`` is the bit width already measured in the same ``file(1)``
    description (or ``None`` when the description does not report one), and
    ``endianness`` is ``"lsb"``/``"msb"`` when the description reports it.  A
    phrase that carries no architecture of its own (a bare qualifier or vendor
    prefix) returns ``None`` so the caller can refuse by name rather than guess.
    An unrecognised but substantive phrase is returned verbatim: that is the
    measurement, and it stays distinct from every other phrase.
    """
    candidate = re.sub(r"\s+", " ", phrase).strip()
    if not candidate:
        return None
    if _X86_64_PHRASE.match(candidate):
        return "x86_64"
    for pattern, canonical in _IA32_PHRASES:
        if pattern.match(candidate):
            return canonical
    if _RISCV_PHRASE.search(candidate):
        if bit_width == 32:
            return "riscv32"
        if bit_width == 64 or "64" in candidate:
            return "riscv64"
        if "32" in candidate:
            return "riscv32"
        return None
    if _PPC_PHRASE.search(candidate):
        is_64_bit = bit_width == 64 or bool(re.search(r"powerpc64|ppc64|\b64\b", candidate, re.IGNORECASE))
        if not is_64_bit:
            return "ppc"
        return "ppc64le" if endianness == "lsb" else "ppc64"
    if _ARM_PHRASE.search(candidate):
        if re.search(r"aarch64|arm64(?!e)", candidate, re.IGNORECASE):
            return "aarch64"
        if bit_width == 64:
            return "aarch64"
        if bit_width == 32:
            return "armv7"
        if re.search(r"armv7|armhf|armel", candidate, re.IGNORECASE):
            return "armv7"
        return None
    if candidate.lower() in _ARCHITECTURE_QUALIFIERS:
        return None
    return candidate


def _extract_architecture(description: str) -> str | None:
    """Return the measured architecture, or ``None`` when unmeasurable.

    Evidence comes only from the ``file(1)`` description of the artifact bytes:
    the architecture set for a universal (fat) Mach-O binary, otherwise the
    machine phrase that follows the container and file-type phrase.  A
    description with no machine-architecture evidence yields ``None``, which the
    caller turns into the explicit ``NOT_OBSERVED`` refusal instead of
    substituting the host platform's architecture.
    """
    line = _first_nonempty_line(description)
    if line is None:
        return None
    # Parenthesised groups are qualifiers ("(SYSV)", "(console)") that sit
    # around the machine phrase, never inside it.
    normalized = re.sub(r"\([^)]*\)", " ", line)
    fat_slices = _FAT_SLICE.findall(normalized)
    if fat_slices and "universal" in normalized.lower():
        slices = sorted(
            {
                _canonical_architecture(slice_name, bit_width=None, endianness=None) or slice_name.strip()
                for slice_name in fat_slices
            }
        )
        return f"universal[{','.join(slices)}]"
    matched = _ARCHITECTURE_PATTERN.match(normalized.strip())
    if matched is None:
        return None
    header = matched.group("header")
    width_match = _BIT_WIDTH.search(header)
    bit_width = int(width_match.group(1)) if width_match else None
    endianness = None
    if re.search(r"\bLSB\b", header):
        endianness = "lsb"
    elif re.search(r"\bMSB\b", header):
        endianness = "msb"
    return _canonical_architecture(matched.group("machine"), bit_width=bit_width, endianness=endianness)


def _measure_architecture(resolved: Path, file_command: Path, timeout: float) -> tuple[str, str]:
    try:
        probe = subprocess.run(
            [str(file_command), "--brief", str(resolved)],
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ToolIdentityError(
            TOOL_ARCHITECTURE_UNOBSERVED,
            {
                "architecture": ABSENCE_MARKER,
                "reason": TOOL_ARCHITECTURE_UNOBSERVED,
                "path": str(resolved),
                "mechanism": str(file_command),
                "detail": f"{type(exc).__name__}: {exc}",
            },
        ) from exc
    description = probe.stdout.decode("utf-8", "replace")
    architecture = _extract_architecture(description) if probe.returncode == 0 else None
    if architecture is None:
        raise ToolIdentityError(
            TOOL_ARCHITECTURE_UNOBSERVED,
            {
                "architecture": ABSENCE_MARKER,
                "reason": TOOL_ARCHITECTURE_UNOBSERVED,
                "path": str(resolved),
                "mechanism": str(file_command),
                "returncode": probe.returncode,
                "output": description.strip(),
            },
        )
    return architecture, description.strip()


def observe_tool_identity(
    path: str | os.PathLike[str],
    *,
    version_args: Sequence[str] = DEFAULT_VERSION_ARGS,
    file_command: str | os.PathLike[str] = DEFAULT_FILE_COMMAND,
    timeout: float = DEFAULT_PROBE_TIMEOUT_SECONDS,
) -> ToolIdentity:
    """Measure one tool executable and refuse, by name, when a fact is absent.

    ``path`` may be an absolute path or a bare name resolved on ``PATH``.  The
    returned record carries the resolved absolute path, the first non-empty
    version line, the sha256 of the artifact contents, and the architecture
    measured from those contents.  A missing tool, a present-but-not-executable
    path, a failed version probe, and an unmeasurable architecture each raise a
    distinct :class:`ToolIdentityError` code, and an unmeasurable architecture
    records the explicit ``NOT_OBSERVED`` absence marker instead of substituting
    the host's architecture.  An architecture refusal still carries the facts
    that WERE measured (resolved path, version line, content digest) so a caller
    that canonicalizes the refusal keeps them in the digest input.
    """
    target = _validate_target(path)
    raw = str(target)
    resolved = _resolve_executable(raw, target)
    if not resolved.is_file():
        raise ToolIdentityError(TOOL_PATH_MISSING, {"requested_path": raw, "resolved_path": str(resolved)})
    if not os.access(resolved, os.X_OK):
        raise ToolIdentityError(TOOL_NOT_EXECUTABLE, {"requested_path": raw, "resolved_path": str(resolved)})
    try:
        content_digest = _hash_file(resolved)
    except OSError as exc:
        raise ToolIdentityError(
            TOOL_UNREADABLE,
            {"requested_path": raw, "resolved_path": str(resolved), "detail": f"{type(exc).__name__}: {exc}"},
        ) from exc
    version_line = _probe_version(resolved, tuple(version_args), timeout)
    mechanism = str(file_command)
    try:
        architecture, architecture_output = _measure_architecture(resolved, Path(file_command), timeout)
    except ToolIdentityError as exc:
        if exc.code != TOOL_ARCHITECTURE_UNOBSERVED:
            raise
        # The tool itself WAS measured (resolved path, version line, content
        # digest); only the architecture field is unobserved.  Carry the
        # measured facts on the refusal so the canonical record -- and therefore
        # the digest -- keeps every fact that was actually obtained.
        raise ToolIdentityError(
            TOOL_ARCHITECTURE_UNOBSERVED,
            {
                **exc.detail,
                "architecture": ABSENCE_MARKER,
                "reason": TOOL_ARCHITECTURE_UNOBSERVED,
                "requested_path": raw,
                "resolved_path": str(resolved),
                "version_line": version_line,
                "content_digest": content_digest,
            },
        ) from exc
    return ToolIdentity(
        tool_name=resolved.name,
        requested_path=raw,
        resolved_path=str(resolved),
        version_line=version_line,
        content_digest=content_digest,
        architecture=architecture,
        architecture_mechanism=mechanism,
        architecture_output=architecture_output,
    )


def _absent_tool_record(tool_name: str, requested_path: str, code: str, detail: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "tool_name": tool_name,
        "requested_path": requested_path,
        "resolved_path": detail.get("resolved_path"),
        "version_line": None,
        "content_digest": None,
        "architecture": ABSENCE_MARKER,
        "absence": {"code": code, "detail": dict(detail)},
    }


def _architecture_unobserved_tool_record(
    tool_name: str, requested_path: str, detail: Mapping[str, Any]
) -> dict[str, Any]:
    """Record a tool that WAS measured except for its architecture.

    Only the architecture field is ``NOT_OBSERVED`` (with its named reason); the
    resolved path, version line and content digest measured from the artifact
    stay in the record and therefore in the digest input.
    """
    architecture_detail = {
        key: value
        for key, value in detail.items()
        if key not in ("version_line", "content_digest", "resolved_path", "requested_path")
    }
    return {
        "tool_name": tool_name,
        "requested_path": requested_path,
        "resolved_path": detail["resolved_path"],
        "version_line": detail["version_line"],
        "content_digest": detail["content_digest"],
        "architecture": ABSENCE_MARKER,
        "architecture_absence": {
            "code": TOOL_ARCHITECTURE_UNOBSERVED,
            "reason": detail.get("reason", TOOL_ARCHITECTURE_UNOBSERVED),
            "detail": architecture_detail,
        },
    }


def _was_measured_except_architecture(code: str, detail: Mapping[str, Any]) -> bool:
    return (
        code == TOOL_ARCHITECTURE_UNOBSERVED
        and isinstance(detail.get("resolved_path"), str)
        and isinstance(detail.get("version_line"), str)
        and isinstance(detail.get("content_digest"), str)
    )


def tool_environment_records(
    tools: Mapping[str, str],
    *,
    version_args: Sequence[str] = DEFAULT_VERSION_ARGS,
    file_command: str | os.PathLike[str] = DEFAULT_FILE_COMMAND,
    timeout: float = DEFAULT_PROBE_TIMEOUT_SECONDS,
) -> tuple[str, tuple[dict[str, Any], ...]]:
    """Canonically serialize observed tool identity and digest it.

    Returns ``(sha256, records)`` where records are ordered by tool name and a
    tool that cannot be observed is recorded with the explicit ``NOT_OBSERVED``
    absence marker plus its named refusal code -- never a fabricated version or
    digest.  A tool whose architecture alone is unmeasurable keeps its measured
    resolved path, version line and content digest and marks only the
    architecture field as ``NOT_OBSERVED``, so any measured tool fact that
    changes changes the digest.  Identical host state yields identical records
    and digest.
    """
    validated = _validate_tools(tools)
    records: list[dict[str, Any]] = []
    for tool_name in sorted(validated):
        path = validated[tool_name]
        try:
            observation = observe_tool_identity(
                path,
                version_args=version_args,
                file_command=file_command,
                timeout=timeout,
            )
        except ToolIdentityError as exc:
            if _was_measured_except_architecture(exc.code, exc.detail):
                records.append(_architecture_unobserved_tool_record(tool_name, path, exc.detail))
            else:
                records.append(_absent_tool_record(tool_name, path, exc.code, exc.detail))
        else:
            records.append({"tool_name": tool_name, **observation.to_dict()})
    canonical = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest(), tuple(records)


def _python_version(config: Mapping[str, Any]) -> str:
    declared = config.get("python_version")
    if isinstance(declared, str) and declared:
        return declared
    return sys.version.split()[0]


def _os_release_material(platform_system: str) -> bytes:
    if platform_system == "Linux":
        release_path = Path("/etc/os-release")
        try:
            if release_path.is_file():
                return release_path.read_bytes()
        except OSError:
            pass
    if platform_system == "Darwin":
        fragments: list[bytes] = []
        for argv in (("/usr/bin/sw_vers",), ("/usr/bin/uname", "-r")):
            try:
                probe = subprocess.run(list(argv), capture_output=True, timeout=DEFAULT_PROBE_TIMEOUT_SECONDS, check=False)
            except (OSError, subprocess.SubprocessError):
                continue
            if probe.returncode == 0 and probe.stdout.strip():
                fragments.append(probe.stdout.strip())
        if fragments:
            return b"\n".join(fragments)
    return f"platform={platform_system}|release=NOT_OBSERVED".encode("utf-8")


def _os_release_digest(config: Mapping[str, Any], platform_system: str) -> str:
    declared = config.get("os_release_digest")
    if isinstance(declared, str) and _HEX64.match(declared):
        return declared
    return hashlib.sha256(_os_release_material(platform_system)).hexdigest()


def _resolve_config_path(config: Mapping[str, Any], candidate: str) -> Path:
    path = Path(candidate)
    if path.is_absolute():
        return path
    root = config.get("__config_root__")
    return Path(root) / path if isinstance(root, str) and root else path


def _read_file_digest(path: Path) -> str | None:
    try:
        with path.open("rb") as handle:
            digest = hashlib.sha256()
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError:
        return None
    return digest.hexdigest()


def _dependency_lock_digest(config: Mapping[str, Any]) -> str:
    declared = config.get("dependency_lock_digest")
    if isinstance(declared, str) and _HEX64.match(declared):
        return declared
    candidate = config.get("dependency_lock_path")
    if isinstance(candidate, str) and candidate:
        observed = _read_file_digest(_resolve_config_path(config, candidate))
        if observed is not None:
            return observed
    return hashlib.sha256(b"dependency_lock=NOT_OBSERVED").hexdigest()


def _runtime_executable_digest(
    candidate: str | os.PathLike[str] | None,
    *,
    file_command: str | os.PathLike[str],
    timeout: float,
) -> str:
    if candidate is None:
        candidate = sys.executable
    try:
        return observe_tool_identity(
            candidate,
            version_args=("-version",),
            file_command=file_command,
            timeout=timeout,
        ).content_digest
    except ToolIdentityError:
        observed = _read_file_digest(_validate_target(candidate))
        if observed is not None:
            return observed
    return hashlib.sha256(f"runtime_executable=NOT_OBSERVED|path={candidate}".encode("utf-8")).hexdigest()


def _observed_thread_control_value(name: str) -> str:
    """Return a measured thread-control value, or the explicit absence marker."""
    value = os.environ.get(name)
    if value is None:
        return ABSENCE_MARKER
    return value.strip() or ABSENCE_MARKER


def _blas_thread_control_digest(config: Mapping[str, Any], thread_count: int) -> str:
    """Digest the measured BLAS thread-control environment actually in effect.

    The declared integer alone is not an observation: hosts whose
    ``OPENBLAS_NUM_THREADS`` / ``OMP_NUM_THREADS`` / ``MKL_NUM_THREADS`` are set
    to 1, 17 or 64 are materially different BLAS environments.  Every
    thread-control variable in effect is therefore read from the process
    environment (no dependency, no configuration change) and folded into the
    digest.  A variable that is not set, and a backend that was never declared,
    are recorded with the explicit ``NOT_OBSERVED`` absence marker rather than a
    silent default.  Identical host state yields an identical digest.
    """
    if isinstance(thread_count, bool) or not isinstance(thread_count, int):
        raise ValueError("runtime.blas_thread_count must be an integer")
    declared_backend = config.get("blas_backend")
    if not isinstance(declared_backend, str) or not declared_backend.strip():
        runtime = config.get("runtime")
        candidate = runtime.get("blas_backend") if isinstance(runtime, Mapping) else None
        declared_backend = candidate if isinstance(candidate, str) and candidate.strip() else None
    control = {
        "declared_backend": (
            declared_backend.strip().lower()
            if isinstance(declared_backend, str) and declared_backend.strip()
            else ABSENCE_MARKER
        ),
        "declared_thread_count": thread_count,
        "thread_environment": {
            name: _observed_thread_control_value(name) for name in BLAS_THREAD_ENVIRONMENT_VARIABLES
        },
    }
    canonical = json.dumps(control, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _validate_tools(tools: Any) -> dict[str, str]:
    if not isinstance(tools, Mapping) or not tools:
        raise ValueError("build_runtime_identity requires a non-empty tool mapping")
    validated: dict[str, str] = {}
    for tool_name, path in tools.items():
        if not isinstance(tool_name, str) or _TOOL_NAME.match(tool_name) is None:
            raise ValueError(f"invalid tool name: {tool_name!r}")
        if tool_name in validated:
            raise ValueError(f"duplicate tool name: {tool_name}")
        if not isinstance(path, str) or not path:
            raise ValueError(f"tool path for {tool_name} must be a non-empty string")
        validated[tool_name] = path
    return validated


def _load_config(config: Any) -> tuple[Mapping[str, Any], str]:
    """Return ``(gate-0 config mapping, validated config digest)``, fail-closed."""
    digest = config.get("config_digest") if isinstance(config, Mapping) else None
    if not isinstance(config, Mapping):
        carrier = getattr(config, "config", None)
        if not isinstance(carrier, Mapping):
            raise ValueError("validated Gate-0 config must be a mapping or ConfigDigest")
        digest = getattr(config, "config_digest", None)
        config = carrier
    runtime = config.get("runtime")
    if isinstance(runtime, Mapping):
        unknown = sorted(key for key in runtime if key not in _RUNTIME_ALLOWED_KEYS)
        if unknown:
            raise ValueError(f"unknown runtime identity key: {unknown[0]}")
        missing = [key for key in _RUNTIME_REQUIRED_KEYS if key not in runtime]
        if missing:
            raise ValueError(f"validated Gate-0 config is missing runtime.{missing[0]}")
    if not isinstance(digest, str) or _HEX64.match(digest) is None:
        raise ValueError("validated Gate-0 config digest must be lowercase SHA-256 hex")
    return config, digest


def _runtime_value(config: Mapping[str, Any], key: str, observed: Any, default: Any = None) -> Any:
    """Prefer a live observation, then the runtime section, then the top level."""
    if observed is not None:
        return observed
    runtime = config.get("runtime")
    if isinstance(runtime, Mapping) and key in runtime:
        return runtime[key]
    return config.get(key, default)


def build_runtime_identity(
    config: Any,
    *,
    ffmpeg_path: str | os.PathLike[str] | None = None,
    ffprobe_path: str | os.PathLike[str] | None = None,
    blas_thread_count: int | None = None,
    interpreter_path: str | os.PathLike[str] | None = None,
    file_command: str | os.PathLike[str] = DEFAULT_FILE_COMMAND,
    version_args: Sequence[str] = DEFAULT_VERSION_ARGS,
    timeout: float = DEFAULT_PROBE_TIMEOUT_SECONDS,
    platform_system: str | None = None,
) -> dict[str, str]:
    """Materialize the seven-key ``$defs.runtime`` mapping.

    ``config`` is the validated Gate-0 config: a
    :class:`gate0.config.ConfigDigest` (whose ``.config`` member carries the
    runtime section) or the config mapping itself.  Tool facts are observed
    locally; a tool that cannot be observed is encoded as an explicit
    ``NOT_OBSERVED`` absence record inside ``tool_environment_digest`` rather
    than being replaced by a fabricated version or digest.  Two calls under
    identical host state return byte-identical mappings.
    """
    config, config_digest = _load_config(config)
    declared_ffmpeg = _runtime_value(config, "ffmpeg_path", ffmpeg_path)
    declared_ffprobe = _runtime_value(config, "ffprobe_path", ffprobe_path)
    if declared_ffmpeg is None or declared_ffprobe is None:
        raise ValueError("validated Gate-0 config and call must both name ffmpeg_path and ffprobe_path")
    tools = _validate_tools({"ffmpeg": str(declared_ffmpeg), "ffprobe": str(declared_ffprobe)})
    threads = _runtime_value(config, "blas_thread_count", blas_thread_count)
    if isinstance(threads, bool) or not isinstance(threads, int):
        raise ValueError("blas_thread_count must be an integer")
    interpreter = _runtime_value(config, "interpreter_path", interpreter_path)
    if interpreter is None:
        interpreter = _runtime_value(config, "python_path", None)
    if interpreter is None:
        interpreter = sys.executable
    tool_digest, _ = tool_environment_records(
        tools,
        version_args=version_args,
        file_command=file_command,
        timeout=timeout,
    )
    mapping = {
        "python_version": _python_version(config),
        "os_release_digest": _os_release_digest(config, platform_system or _host_platform_system()),
        "runtime_executable_digest": _runtime_executable_digest(
            interpreter,
            file_command=file_command,
            timeout=timeout,
        ),
        "dependency_lock_digest": _dependency_lock_digest(config),
        "config_digest": config_digest,
        "blas_thread_control_digest": _blas_thread_control_digest(config, threads),
        "tool_environment_digest": tool_digest,
    }
    if tuple(mapping) != RUNTIME_KEYS or len(mapping) != len(RUNTIME_KEYS):
        raise RuntimeError("runtime identity must emit exactly the seven $defs.runtime keys")
    return mapping


def _host_platform_system() -> str:
    value = sys.platform
    if value.startswith("darwin"):
        return "Darwin"
    if value.startswith("linux"):
        return "Linux"
    return os.name.upper()


@dataclass(frozen=True)
class DecodedFrame:
    raw_pts_ticks: int | None
    time_base_num: int
    time_base_den: int
    decoder_ordinal: int | None
    presentation_order: int | None
    selected_frame_id: str | None
    pixels: bytes | None = None
    status: str = "DECODED"
    dts_ticks: int | None = None
    frame_index: int | None = None
    source_frame_identity: str | None = None

    def __post_init__(self) -> None:
        if self.source_frame_identity is None and self.selected_frame_id is not None:
            object.__setattr__(self, "source_frame_identity", self.selected_frame_id)


class DecoderAdapter:
    def iter_frames(self, source: RevisionRef, stream_index: int) -> Iterator[DecodedFrame]:
        raise NotImplementedError


class SyntheticDecoder(DecoderAdapter):
    def __init__(self, frames: Sequence[DecodedFrame]):
        self.frames = tuple(frames)

    def iter_frames(self, source: RevisionRef, stream_index: int) -> Iterator[DecodedFrame]:
        if stream_index != source.selected_stream_index:
            raise ValueError("SELECTED_STREAM_MISMATCH")
        yield from self.frames
