"""Release, source-digest, Git identity, and B12 authority validation for EG2."""
from __future__ import annotations

from ._implementation_sources import qualification_digest

from collections.abc import Mapping
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

from ._eg2_qualification_types import (
    _EG2_GIT_TIMEOUT_SECONDS,
    _EXECUTION_RELEASE_KEYS,
    _VALID_EXECUTION_MODES,
    _is_hex_sha256,
)


def _r221_execution_log_paths(log_root: Path, binding_sha256: str, *, op06: bool = False) -> tuple[Path, Path]:
    """Return candidate-bound logs without colliding with prior evidence."""
    if not _is_hex_sha256(binding_sha256):
        raise ValueError("R221_EXECUTION_LOG_BINDING_DIGEST_INVALID")
    prefix = ("attempt-001-" if op06 else "attempt-007-") + binding_sha256
    return log_root / f"{prefix}.stdout.log", log_root / f"{prefix}.stderr.log"


def _verify_candidate_source_implementation_digests(
    repo: Path,
    expected: object,
) -> dict[str, str]:
    """Verify the closed source set, including the observer entrypoint, by bytes."""
    paths = {
        "local_semantic": repo / "src/vip_fvs/local_semantic.py",
        "model_loader": repo / "src/vip_fvs/eg2_model_loader.py",
        "qualification": repo / "src/vip_fvs/eg2_qualification.py",
        "observer": repo / "scripts/vip-eg2-direct-modality-qualification.py",
    }
    if not isinstance(expected, dict) or set(expected) != set(paths):
        raise ValueError("EG2_CANDIDATE_IMPLEMENTATION_DIGEST_MISMATCH")
    observed: dict[str, str] = {}
    for name, path in paths.items():
        if name == "qualification":
            try:
                observed[name] = qualification_digest(repo)
            except OSError as exc:
                raise ValueError("EG2_CANDIDATE_IMPLEMENTATION_UNAVAILABLE") from exc
            continue
        if path.is_symlink() or not path.is_file():
            raise ValueError("EG2_CANDIDATE_IMPLEMENTATION_UNAVAILABLE")
        observed[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    if observed != expected:
        raise ValueError("EG2_CANDIDATE_IMPLEMENTATION_DIGEST_MISMATCH")
    return observed


def _load_trusted_b12_qualification_binding(
    path: str | Path,
    expected_digest: str,
):
    """Read one externally pinned B12 binding without following links."""
    from .eg2_candidate_identity import B12SyntheticQualificationPrecallBinding

    if not _is_hex_sha256(expected_digest):
        raise ValueError("EG2_B12_QUALIFICATION_TRUSTED_DIGEST_INVALID")
    try:
        fd = os.open(Path(path), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_PATH_INVALID") from exc
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("EG2_B12_QUALIFICATION_BINDING_PATH_INVALID")
        binding = B12SyntheticQualificationPrecallBinding.from_json(stream.read())
    if binding.sha256 != expected_digest:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_DIGEST_MISMATCH")
    return binding


def _validate_candidate_bound_b12_harness(binding: object, observer_sha256: str) -> None:
    """Bind the one-shot B12 authorization to the candidate's exact observer bytes."""
    if (
        not isinstance(observer_sha256, str)
        or len(observer_sha256) != 64
        or getattr(binding, "harness_sha256", None) != observer_sha256
    ):
        raise ValueError("EG2_B12_QUALIFICATION_HARNESS_MISMATCH")


def _git_rev_parse(repo: Path, *argv: str, timeout: float) -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(repo), *argv], text=True, timeout=timeout,
        ).strip()
    except subprocess.TimeoutExpired as exc:
        raise ValueError("EG2_CANDIDATE_GIT_TIMEOUT") from exc


def _verify_candidate_git_identity(
    repo: Path,
    release: Mapping[str, object],
    record: Mapping[str, object],
    *,
    timeout: float = _EG2_GIT_TIMEOUT_SECONDS,
) -> str:
    observed_commit = _git_rev_parse(repo, "rev-parse", "HEAD", timeout=timeout)
    observed_tree = _git_rev_parse(repo, "rev-parse", "HEAD^{tree}", timeout=timeout)
    expected_commit = (release["candidate_commit"], record["source_commit"])
    expected_tree = (release["candidate_tree"], record["source_tree"])
    if (observed_commit, observed_commit) != expected_commit or (observed_tree, observed_tree) != expected_tree:
        raise ValueError("EG2_CANDIDATE_SOURCE_IDENTITY_MISMATCH")
    try:
        subprocess.check_call(
            ["git", "-C", str(repo), "verify-commit", observed_commit],
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise ValueError("EG2_CANDIDATE_GIT_TIMEOUT") from exc
    return observed_commit


def _b12_argument_tuple(args: object) -> tuple[object, object, object, object]:
    return (
        getattr(args, "b12_qualification_binding", None),
        getattr(args, "expected_b12_binding_sha256", None),
        getattr(args, "b12_authority_binding", None),
        getattr(args, "expected_b12_authority_sha256", None),
    )


def _validate_b12_mode_arguments(args: object) -> None:
    b12_args = _b12_argument_tuple(args)
    if args.execution_mode == "actual-qualification" and not all(b12_args):
        raise ValueError("R221_B12_QUALIFICATION_AUTHORITY_REQUIRED")
    if args.execution_mode == "preflight-only" and any(b12_args):
        raise ValueError("R221_B12_QUALIFICATION_AUTHORITY_FORBIDDEN_FOR_PREFLIGHT")


def _validate_restricted_offline_env() -> None:
    required = {
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    if any(os.environ.get(key) != expected for key, expected in required.items()):
        raise ValueError("R215_RESTRICTED_ENVIRONMENT_REQUIRED")


def _require_regular_single_link(path: Path, error_code: str) -> None:
    st = path.lstat()
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
        raise ValueError(error_code)


def _validate_execution_release_payload(args: object, release: object) -> dict[str, object]:
    if type(release) is not dict or set(release) != _EXECUTION_RELEASE_KEYS:
        raise ValueError("R221_EXECUTION_RELEASE_INVALID_OR_MODE_MISMATCH")
    if release.get("schema_id") != "vip07.r221-execution-release.v1":
        raise ValueError("R221_EXECUTION_RELEASE_INVALID_OR_MODE_MISMATCH")
    release_mode = release.get("execution_mode")
    if release_mode not in _VALID_EXECUTION_MODES or args.execution_mode != release_mode:
        raise ValueError("R221_EXECUTION_RELEASE_INVALID_OR_MODE_MISMATCH")
    if args.expected_binding_sha256 != release["binding_sha256"]:
        raise ValueError("R221_EXECUTION_RELEASE_BINDING_DIGEST_MISMATCH")
    return release


def _validate_execution_release_binding_match(
    args: object,
    binding: object,
    release: Mapping[str, object],
    record: Mapping[str, object],
) -> None:
    release_fields = (
        release.get("expected_binding_values"),
        release.get("candidate_commit"),
        release.get("candidate_tree"),
    )
    expected_fields = (record, record["source_commit"], record["source_tree"])
    if release_fields != expected_fields:
        raise ValueError("R221_EXECUTION_RELEASE_BINDING_MISMATCH")
    actual_args = (args.campaign_id, Path(args.work_root).resolve(), Path(args.model_root).resolve())
    expected_args = (binding.campaign_id, Path(record["output_root"]), Path(record["model_root"]))
    if actual_args != expected_args:
        raise ValueError("R221_EXECUTION_ARGUMENT_MISMATCH")
    if Path(args.work_root).exists():
        raise ValueError("EG2_WORK_ROOT_ALREADY_EXISTS")


def _load_and_validate_execution_release(args: object) -> tuple[object, dict[str, object], dict[str, object]]:
    from .eg2_candidate_identity import (
        load_trusted_precall_binding,
        validate_mode_bound_release,
    )

    binding_path = Path(args.precall_binding)
    release_path = Path(args.execution_release)
    _require_regular_single_link(binding_path, "EG2_PRECALL_BINDING_PATH_INVALID")
    _require_regular_single_link(release_path, "R221_EXECUTION_RELEASE_PATH_INVALID")
    if release_path.stat().st_mode & 0o222:
        raise ValueError("R221_EXECUTION_RELEASE_NOT_IMMUTABLE")

    release = _validate_execution_release_payload(args, json.loads(release_path.read_text(encoding="utf-8")))
    binding = load_trusted_precall_binding(binding_path, expected_digest=release["binding_sha256"])
    validate_mode_bound_release(
        binding, requested_mode=args.execution_mode, release_mode=release["execution_mode"],
    )
    record = binding.canonical_record()
    _validate_execution_release_binding_match(args, binding, release, record)
    return binding, release, record


def _validate_b12_attempt_and_authority(
    args: object,
    b12_binding: object,
    record: Mapping[str, object],
) -> None:
    if args.campaign_id == "vip-op06-b12":
        expected_marker = str(Path(record["output_root"]).with_suffix(".marker"))
        attempt_matches = (
            b12_binding.release_id == record["task_id"]
            and b12_binding.attempt_id == record["attempt_id"]
            and b12_binding.attempt_marker_path == expected_marker
        )
        if not attempt_matches:
            raise ValueError("EG2_B12_QUALIFICATION_ATTEMPT_MISMATCH")
    if b12_binding.authority_binding_sha256 != args.expected_b12_authority_sha256:
        raise ValueError("EG2_B12_QUALIFICATION_AUTHORITY_DIGEST_MISMATCH")


def _verify_observed_argv_matches_command(
    expected_command: list[str],
    record: Mapping[str, object],
) -> None:
    observed_command = list(sys.orig_argv)
    if observed_command and observed_command[0] != record["lexical_interpreter"]:
        raise ValueError("R221_EXECUTION_COMMAND_INTERPRETER_MISMATCH")
    if "--supervised-child" in observed_command:
        observed_command.remove("--supervised-child")
    if observed_command != expected_command:
        raise ValueError("R221_EXECUTION_COMMAND_MISMATCH")


def _verify_execution_release_command(
    release: Mapping[str, object],
    record: Mapping[str, object],
) -> None:
    expected_command = list(release["command"])
    if type(expected_command) is not list or any(not isinstance(part, str) for part in expected_command):
        raise ValueError("R221_EXECUTION_RELEASE_COMMAND_INVALID")
    bound_command = list(expected_command)
    try:
        digest_index = bound_command.index("--expected-binding-sha256")
    except ValueError as exc:
        raise ValueError("R215_EXECUTION_RELEASE_COMMAND_INVALID") from exc
    if bound_command[digest_index + 1] != release["binding_sha256"]:
        raise ValueError("R221_EXECUTION_RELEASE_COMMAND_BINDING_MISMATCH")
    bound_command[digest_index:digest_index + 2] = []
    if bound_command != record["command"]:
        raise ValueError("R221_EXECUTION_RELEASE_COMMAND_BINDING_MISMATCH")
    _verify_observed_argv_matches_command(expected_command, record)


def _write_preflight_result(
    binding: object,
    record: Mapping[str, object],
    observed_git: tuple[str, str, Mapping[str, str]],
) -> int:
    observed_commit, observed_tree, source_digests = observed_git
    preflight_path = Path(record["output_root"]).parent / f"{record['attempt_id']}-preflight-result-{observed_commit}.json"
    if preflight_path.exists() or preflight_path.is_symlink():
        raise ValueError("R221_PREFLIGHT_RESULT_ALREADY_EXISTS")
    preflight = {
        "schema_id": "vip07.r223-model-free-preflight-result.v1",
        "campaign_id": binding.campaign_id,
        "attempt_id": record["attempt_id"],
        "execution_mode": "preflight-only",
        "binding_sha256": binding.sha256,
        "candidate_commit": observed_commit,
        "candidate_tree": observed_tree,
        "validated_source_implementation_digests": source_digests,
        "model_loads": 0,
        "inference_calls": 0,
        "index_writes": 0,
        "qualification_runner_called": False,
        "internal_model_consumption": "NOT_OBSERVED",
        "status": "MODEL_FREE_PREFLIGHT_VALIDATED",
    }
    with preflight_path.open("x", encoding="utf-8") as output_file:
        output_file.write(json.dumps(preflight, indent=2, sort_keys=True) + "\n")
    print(str(preflight_path))
    return 0
