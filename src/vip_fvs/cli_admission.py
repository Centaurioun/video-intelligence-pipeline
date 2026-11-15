"""CLI handling for manifest-bound synthetic admission artifacts."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Callable

from .corpus_admission import (
    AdmissionBinding,
    CorpusAdmissionError,
    SyntheticPreflightContext,
    check_synthetic_preflight,
)


def _load_cli_admission_files(
    args: Any,
) -> tuple[tuple[Mapping[str, Any], ...], tuple[AdmissionBinding, ...]] | None:
    attestation_paths = getattr(args, "synthetic_attestation", None)
    binding_paths = getattr(args, "synthetic_binding", None)
    paths = _validated_cli_admission_paths(attestation_paths, binding_paths)
    if paths is None:
        return None
    return _parse_cli_admission_files(*paths)


def _validated_cli_admission_paths(
    attestation_paths: Sequence[str] | None, binding_paths: Sequence[str] | None,
) -> tuple[Sequence[str], Sequence[str]] | None:
    if not attestation_paths and not binding_paths:
        return None
    if len(attestation_paths or ()) != len(binding_paths or ()):
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    return attestation_paths or (), binding_paths or ()


def _parse_cli_admission_files(
    attestation_paths: Sequence[str], binding_paths: Sequence[str],
) -> tuple[tuple[Mapping[str, Any], ...], tuple[AdmissionBinding, ...]]:
    try:
        attestations = _load_cli_attestations(attestation_paths)
        bindings = _load_cli_bindings(binding_paths)
    except (OSError, TypeError, ValueError) as exc:
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID") from exc
    return attestations, bindings


def _load_cli_attestations(paths: Sequence[str]) -> tuple[Mapping[str, Any], ...]:
    return tuple(json.loads(Path(path).read_text(encoding="utf-8")) for path in paths)


def _load_cli_bindings(paths: Sequence[str]) -> tuple[AdmissionBinding, ...]:
    return tuple(AdmissionBinding(**json.loads(Path(path).read_text(encoding="utf-8")))
                 for path in paths)


def _bind_cli_multi_source_manifest(args: Any, bindings: tuple[AdmissionBinding, ...]) -> str:
    from .source_adapter import load_multi_source_manifest

    manifest = load_multi_source_manifest(Path(args.manifest))
    if len(bindings) != len(manifest.entries):
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    for entry, binding in zip(manifest.entries, bindings):
        if (binding.revision_id != entry.revision_id
                or binding.source_sha256 != entry.source_sha256
                or binding.locator != str(entry.source_path)):
            raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    return manifest.manifest_digest


def _cli_synthetic_output_root(args: Any) -> Path:
    if args.command == "run":
        return (Path(args.run_dir) if args.run_dir is not None else
                Path(args.index_root) / "runs" / str(args.scenario))
    if args.command == "index-local":
        return Path(args.output_root) if args.output_root else Path(args.index_root)
    if args.command == "index-multi":
        return Path(args.index_root)
    return Path(args.output_root)


def _load_cli_preview_plan_authorization(
    args: Any, load_preview_authorization: Callable[..., Any],
) -> tuple[str, Any, Path]:
    from .real_plan import load_real_plan

    artifacts = load_real_plan(Path(args.plan).resolve())
    output_root = Path(args.output_root).resolve()
    authorization = load_preview_authorization(
        Path(args.authorization).resolve(), output_root=output_root
    )
    if artifacts.plan.plan_scope != "REAL":
        raise CorpusAdmissionError("CORPUS_SEPARATION_REAL_ADMISSION_FORBIDDEN")
    return artifacts.plan.digest, authorization, output_root


def _validate_cli_preview_binding(
    args: Any, bindings: tuple[AdmissionBinding, ...], authorization: Any, output_root: Path,
) -> None:
    if len(bindings) != 1:
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    binding = bindings[0]
    if not isinstance(binding.authorization, Mapping):
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    source_identity = (
        binding.revision_id, binding.source_sha256, binding.locator, authorization.output_root,
    )
    expected_identity = (
        authorization.source_revision_id, authorization.source_sha256,
        str(Path(args.source).resolve()), output_root,
    )
    authorized_identity = (
        binding.authorization.get("source_revision_id", binding.revision_id),
        binding.authorization.get("source_sha256", binding.source_sha256),
        binding.authorization.get("output_root", str(authorization.output_root)),
    )
    expected_authorized_identity = (
        binding.revision_id, binding.source_sha256, str(authorization.output_root),
    )
    if source_identity != expected_identity or authorized_identity != expected_authorized_identity:
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")


def _validate_cli_preview_authorization_digest(authorization: Any) -> str:
    try:
        authorization_digest = authorization.compute_digest()
    except (AttributeError, TypeError, ValueError) as exc:
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID") from exc
    if authorization.record_digest != authorization_digest:
        raise CorpusAdmissionError("CORPUS_SEPARATION_ATTESTATION_DIGEST_MISMATCH")
    return authorization_digest


def _validate_cli_preview_preflight(
    args: Any, bindings: tuple[AdmissionBinding, ...],
    load_preview_authorization: Callable[..., Any],
) -> tuple[str, str]:
    plan_digest, authorization, output_root = _load_cli_preview_plan_authorization(
        args, load_preview_authorization
    )
    _validate_cli_preview_binding(args, bindings, authorization, output_root)
    return plan_digest, _validate_cli_preview_authorization_digest(authorization)


def load_cli_synthetic_preflight(
    args: Any, *, load_preview_authorization: Callable[..., Any],
) -> tuple[SyntheticPreflightContext | None, tuple[AdmissionBinding, ...] | None]:
    loaded = _load_cli_admission_files(args)
    if loaded is None:
        return None, None
    attestations, bindings = loaded
    if args.command == "index-multi":
        args._synthetic_attestations = attestations
        args._synthetic_authorizations = tuple(binding.authorization for binding in bindings)
    plan_digest = None
    preview_authorization_digest = None
    operation = args.command
    manifest_digest = None
    if args.command == "index-multi":
        manifest_digest = _bind_cli_multi_source_manifest(args, bindings)
        operation = "multi-source-index"
    elif args.command == "preview-real":
        plan_digest, preview_authorization_digest = _validate_cli_preview_preflight(
            args, bindings, load_preview_authorization
        )
        operation = "local_preview.render_preview"
    context = check_synthetic_preflight(
        attestations, bindings=bindings, operation=operation,
        output_root=_cli_synthetic_output_root(args), plan_digest=plan_digest,
        manifest_digest=manifest_digest,
        preview_authorization_digest=preview_authorization_digest,
    )
    return context, bindings
