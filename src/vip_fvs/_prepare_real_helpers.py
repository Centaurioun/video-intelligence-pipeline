"""Private flat helpers for real model-space construction and prepare-real preflight."""
from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .corpus_admission import (
    AdmissionBinding,
    CorpusAdmissionError,
    SyntheticPreflightContext,
    require_synthetic_preflight,
)
from .real_source_probe import DEFAULT_PROBE_TIMEOUT_SECONDS
from .real_source_service import RealSourceRequest


def is_real_siglip2_args(args: Any, root: Path) -> bool:
    from persistent_local_index.siglip2_native import PINNED_SIGLIP2_BASE_WEIGHTS_SHA256

    if getattr(args, "model_identity", None) == "google/siglip2-base-patch16-224":
        return True
    if getattr(args, "weights_sha256", None) == PINNED_SIGLIP2_BASE_WEIGHTS_SHA256:
        return True
    return (root / "tokenizer.model").is_file()


def digest_real_processor_assets(
    root: Path, processor_assets: tuple[str, ...] | None
) -> str:
    from persistent_local_index.model_space import digest_processor_assets

    try:
        if processor_assets is not None:
            return digest_processor_assets(root, asset_names=processor_assets)
        return digest_processor_assets(root)
    except ValueError as exc:
        raise ValueError(
            str(exc).replace("PROCESSOR_ASSET_MISSING", "MODEL_PROCESSOR_ASSET_MISSING", 1)
        ) from exc


def _reject_synthetic_prepare_admission(
    output_root: Path,
    synthetic_preflight: SyntheticPreflightContext | None,
    admission_bindings: Sequence[AdmissionBinding] | None,
) -> None:
    if (synthetic_preflight is None) != (admission_bindings is None):
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    if synthetic_preflight is None:
        return
    assert admission_bindings is not None
    require_synthetic_preflight(
        synthetic_preflight,
        bindings=admission_bindings,
        operation="prepare-real",
        output_root=output_root,
    )
    raise CorpusAdmissionError("CORPUS_SEPARATION_REAL_ADMISSION_FORBIDDEN")


def _require_unbounded_pilot_snapshot(args: Any) -> None:
    if not getattr(args, "allow_unbounded_local_pilot", False):
        return
    if not getattr(args, "preverified_snapshot_id", None):
        raise SystemExit("UNBOUNDED_LOCAL_PILOT_REQUIRES_PREVERIFIED_SNAPSHOT_ID")


def guard_prepare_real_preflight(
    args: Any,
    synthetic_preflight: SyntheticPreflightContext | None,
    admission_bindings: Sequence[AdmissionBinding] | None,
) -> None:
    _reject_synthetic_prepare_admission(
        Path(args.output_root), synthetic_preflight, admission_bindings
    )
    _require_unbounded_pilot_snapshot(args)


def load_and_check_prepare_authorization(args: Any) -> Any:
    from .pilot_authorization import (
        PilotAuthorizationError,
        load_pilot_authorization,
        require_prepare_authorization,
    )

    try:
        owner_authorization = load_pilot_authorization(Path(args.pilot_authorization))
    except (OSError, ValueError, PilotAuthorizationError) as exc:
        raise SystemExit(f"PREPARE_AUTHORIZATION_INVALID:{exc}") from exc
    try:
        require_prepare_authorization(
            owner_authorization,
            source_path=Path(args.source),
            source_revision_id=args.source_revision_id,
            query=args.query,
            model_root=Path(args.model_root),
            model_identity=args.model_identity,
            model_revision=args.model_revision,
            weights_sha256=args.weights_sha256,
            index_root=Path(args.index_root),
            output_root=Path(args.output_root),
            selected_stream_index=getattr(args, "selected_stream_index", None),
            verify_source_digest=False,
        )
    except PilotAuthorizationError as exc:
        raise SystemExit(str(exc)) from exc
    return owner_authorization


def _verify_preverified_snapshot_binding(
    snapshot: Any, source_locator: str, owner_authorization: Any
) -> None:
    bindings = (
        (snapshot.source_locator, source_locator),
        (snapshot.sha256, owner_authorization.source_sha256),
        (snapshot.authorization_id, str(owner_authorization.authorization_id)),
        (snapshot.source_revision_id, owner_authorization.source_revision_id),
    )
    if any(actual != expected for actual, expected in bindings):
        raise ValueError("PREVERIFIED_SNAPSHOT_AUTHORIZATION_BINDING_MISMATCH")


def capture_or_load_prepare_snapshot(args: Any, owner_authorization: Any) -> Any:
    from .source_snapshot import SourceSnapshotStore

    source_path = Path(args.source).expanduser().absolute()
    try:
        snapshot_store = SourceSnapshotStore(
            Path(args.source_snapshot_root),
            max_source_bytes=args.max_source_bytes,
            max_store_bytes=args.max_store_bytes,
        )
        snapshot_id = getattr(args, "preverified_snapshot_id", None)
        if snapshot_id:
            snapshot = snapshot_store.load_verified_snapshot(snapshot_id)
            _verify_preverified_snapshot_binding(snapshot, str(source_path), owner_authorization)
            return snapshot
        return snapshot_store.capture(
            source_path,
            expected_sha256=owner_authorization.source_sha256,
            authorization_id=str(owner_authorization.authorization_id),
            source_revision_id=owner_authorization.source_revision_id,
        )
    except (OSError, TypeError, ValueError) as exc:
        raise SystemExit(f"PREPARE_SOURCE_SNAPSHOT_REFUSED:{exc}") from exc


def require_prepare_semantic_space_authorization(
    args: Any, owner_authorization: Any, semantic_space: Any
) -> None:
    from persistent_local_index.model_space import semantic_space_id

    from .pilot_authorization import (
        PilotAuthorizationError,
        require_prepare_authorization,
    )

    try:
        require_prepare_authorization(
            owner_authorization,
            source_path=Path(args.source),
            source_revision_id=args.source_revision_id,
            query=args.query,
            model_root=Path(args.model_root),
            model_identity=str(semantic_space.model_identity),
            model_revision=str(semantic_space.frozen_revision),
            weights_sha256=str(semantic_space.weights_sha256),
            index_root=Path(args.index_root),
            output_root=Path(args.output_root),
            selected_stream_index=getattr(args, "selected_stream_index", None),
            semantic_space_id=semantic_space_id(semantic_space),
            verify_source_digest=False,
        )
    except PilotAuthorizationError as exc:
        raise SystemExit(f"PREPARE_RUNTIME_SEMANTIC_SPACE_INVALID:{exc}") from exc


def preverify_prepare_model(
    cli_module: Any, args: Any, owner_authorization: Any
) -> tuple[Any, ...] | None:
    if cli_module._validate_real_model_space is not cli_module._DEFAULT_VALIDATE_REAL_MODEL_SPACE:
        verified_spec, semantic_space = cli_module._validate_real_model_space(args)
        require_prepare_semantic_space_authorization(args, owner_authorization, semantic_space)
        return (verified_spec, semantic_space)
    is_default = cli_module._real_runtime is cli_module._DEFAULT_REAL_RUNTIME
    if is_default or Path(args.model_root).resolve(strict=False).is_dir():
        verified_spec, semantic_space, verified_artifacts = (
            cli_module._validate_real_model_space_with_artifacts(args)
        )
        require_prepare_semantic_space_authorization(args, owner_authorization, semantic_space)
        return (verified_spec, semantic_space, verified_artifacts)
    return None


def open_authorized_prepare_runtime(
    cli_module: Any, args: Any, owner_authorization: Any
) -> Any:
    verified_model = preverify_prepare_model(cli_module, args, owner_authorization)
    if verified_model is not None and cli_module._real_runtime is cli_module._DEFAULT_REAL_RUNTIME:
        runtime = cli_module._real_runtime(args, verified_model=verified_model)
    else:
        runtime = cli_module._real_runtime(args)
    if verified_model is None:
        require_prepare_semantic_space_authorization(
            args, owner_authorization, runtime.semantic_space
        )
    elif runtime.semantic_space != verified_model[1]:
        raise SystemExit("PREPARE_RUNTIME_SEMANTIC_SPACE_INVALID:SEMANTIC_SPACE_RUNTIME_MISMATCH")
    return runtime


def build_prepare_real_request(
    args: Any, owner_authorization: Any, runtime: Any, preverified_snapshot: Any
) -> RealSourceRequest:
    selected_stream = getattr(args, "selected_stream_index", None)
    if selected_stream is None:
        selected_stream = owner_authorization.selected_stream_index
    probe_timeout = (
        None
        if getattr(args, "allow_unbounded_local_pilot", False)
        else DEFAULT_PROBE_TIMEOUT_SECONDS
    )
    return RealSourceRequest(
        source_path=Path(args.source).expanduser().absolute(),
        query=args.query,
        authorization=owner_authorization,
        runtime=runtime,
        index_root=Path(args.index_root),
        output_root=Path(args.output_root),
        run_dir=Path(args.run_dir),
        source_revision_id=owner_authorization.source_revision_id,
        model_root=Path(args.model_root),
        source_snapshot_root=Path(args.source_snapshot_root),
        max_source_bytes=args.max_source_bytes,
        max_store_bytes=args.max_store_bytes,
        preverified_snapshot=preverified_snapshot,
        probe_timeout_seconds=probe_timeout,
        selected_stream_index=selected_stream,
        attempt_id=args.attempt_id,
        probe_executable=Path(args.probe_executable),
    )
