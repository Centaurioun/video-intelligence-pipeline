"""Private helpers for real runtime opening, lazy loading, and product runtime dispatch."""
from __future__ import annotations

import inspect
from pathlib import Path
from typing import Any


def _accepts_verified_artifacts(load_session_fn: Any) -> bool:
    try:
        sig = inspect.signature(load_session_fn)
    except (TypeError, ValueError):
        return False
    return any(
        param.kind is inspect.Parameter.VAR_KEYWORD or name == "verified_artifacts"
        for name, param in sig.parameters.items()
    )


def call_load_session(
    load_session_fn: Any,
    checked_root: Path,
    device: str,
    weights_and_artifacts: tuple[str, Any],
) -> Any:
    weights_sha256, verified_artifacts = weights_and_artifacts
    if verified_artifacts is not None and _accepts_verified_artifacts(load_session_fn):
        return load_session_fn(
            checked_root,
            weights_sha256,
            device=device,
            verified_artifacts=verified_artifacts,
        )
    return load_session_fn(checked_root, weights_sha256, device=device)


def validate_real_model_space_with_artifacts(args: Any) -> tuple[Any, Any, Any]:
    """Validate on-disk model weights, processor assets, and revision in one pass."""
    from persistent_local_index.local_model import (
        LocalModelSpec,
        validate_local_model_artifacts,
    )
    from persistent_local_index.model_space import (
        EMBEDDING_DIM,
        EMBEDDING_DTYPE,
        SIGLIP2_BASE_PROCESSOR_ASSETS,
        TEXT_PREPROCESSING_CONTRACT,
        SemanticSpace,
    )
    from persistent_local_index.siglip2_native import AUTHENTIC_TEXT_CONTRACT

    from ._prepare_real_helpers import digest_real_processor_assets, is_real_siglip2_args

    root = Path(args.model_root).resolve(strict=False)
    if not root.is_dir():
        raise ValueError("MODEL_ROOT_NOT_FOUND")

    is_siglip2 = is_real_siglip2_args(args, root)
    processor_assets = SIGLIP2_BASE_PROCESSOR_ASSETS if is_siglip2 else None
    processor_digest = digest_real_processor_assets(root, processor_assets)
    spec = LocalModelSpec(
        root,
        args.weights_sha256,
        processor_digest,
        args.model_revision,
        device=args.device,
        processor_assets=processor_assets,
    )
    artifacts = validate_local_model_artifacts(spec)
    text_contract = AUTHENTIC_TEXT_CONTRACT if is_siglip2 else TEXT_PREPROCESSING_CONTRACT
    space = SemanticSpace(
        args.model_identity,
        args.model_revision,
        args.weights_sha256,
        processor_digest,
        artifacts.image_preprocessing_digest,
        text_contract,
        EMBEDDING_DIM,
        EMBEDDING_DTYPE,
        "l2",
    )
    return spec, space, artifacts


def lazy_real_runtime(cli_module: Any, args: Any, verified_model: tuple[Any, Any, Any]) -> Any:
    """Defer real model weight loading until the first actual embedding call."""
    from .local_semantic import checked_runtime

    _spec, space, _artifacts = verified_model
    opened: list[Any] = []

    def _ensure_opened() -> Any:
        if not opened:
            opened.append(cli_module._real_runtime(args, verified_model=verified_model))
        return opened[0]

    return checked_runtime(
        image_embedder=lambda paths: _ensure_opened().image_embedder(paths),
        text_embedder=lambda texts: _ensure_opened().text_embedder(texts),
        semantic_space=space,
        runtime_identity=args.model_identity,
    )


def resolve_fake_product_runtime(
    cli_module: Any, args: Any, authorization_path: Any, output_root: Any
) -> tuple[Any, None]:
    real_inputs = (
        getattr(args, "model_root", None),
        getattr(args, "model_identity", None),
        getattr(args, "model_revision", None),
        getattr(args, "weights_sha256", None),
        authorization_path,
        output_root,
    )
    if any(real_inputs):
        raise ValueError("FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS")
    profile_path = getattr(args, "model_profile_json", None)
    runtime = (
        cli_module._fake_profile_runtime(profile_path)
        if profile_path
        else cli_module._fake_runtime()
    )
    if not runtime.fake:
        raise ValueError("EXPLICIT_FAKE_RUNTIME_REQUIRED")
    return runtime, None


def authorize_real_product_runtime(
    cli_module: Any, args: Any, authorization_path: Any, *, index_operation: bool
) -> Any:
    authorization = cli_module._load_product_authorization(authorization_path)
    if authorization is not None:
        cli_module._apply_authorized_model_defaults(args, authorization)
    model_contract = cli_module._require_product_model_inputs(
        args, index_operation=index_operation
    )
    if authorization is None:
        return None
    if index_operation:
        cli_module._validate_index_product_authorization(args, authorization, model_contract)
    else:
        cli_module._validate_query_product_authorization(args, authorization, model_contract)
    return authorization


def open_real_product_runtime(cli_module: Any, args: Any) -> Any:
    if cli_module._real_runtime is cli_module._DEFAULT_REAL_RUNTIME:
        verified_model = cli_module._validate_real_model_space_with_artifacts(args)
        return lazy_real_runtime(cli_module, args, verified_model)
    return cli_module._real_runtime(args)
