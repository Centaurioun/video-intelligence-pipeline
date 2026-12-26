"""CLI helpers for loading and preflight-validating RETRIEVAL authorizations."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Mapping

from .retrieval_authorization import (
    RetrievalAuthorization,
    RetrievalAuthorizationError,
    RetrievalScope,
    load_retrieval_authorization,
    preflight_retrieval_authorization,
)


def _select_retrieval_auth_path(args: Any) -> str | Path | None:
    retrieval_path = getattr(args, "retrieval_authorization", None)
    pilot_path = getattr(args, "pilot_authorization", None)
    if retrieval_path and pilot_path:
        raise ValueError("RETRIEVAL_AUTHORIZATION_INVALID:RETRIEVAL_AUTHORIZATION_AMBIGUOUS")
    return retrieval_path or pilot_path


def load_retrieval_product_authorization(args: Any) -> RetrievalAuthorization | None:
    """Load a retrieval authorization from ``--retrieval-authorization`` or versioned ``--pilot-authorization``."""
    path = _select_retrieval_auth_path(args)
    if not path:
        return None
    try:
        return load_retrieval_authorization(Path(path))
    except (OSError, ValueError, RetrievalAuthorizationError) as exc:
        raise ValueError(f"RETRIEVAL_AUTHORIZATION_INVALID:{exc}") from exc


def _non_empty_binding_str(mapping: Mapping[str, Any], key: str) -> str | None:
    value = mapping.get(key)
    return value if isinstance(value, str) and value.strip() else None


def _load_multi_source_preflight_binding(
    index_root: Path,
    validate_file: Callable[[Path, str], None],
) -> tuple[str | None, str | None]:
    binding_path = index_root / ".vip_fvs_multi_source_binding.json"
    if not (binding_path.exists() or binding_path.is_symlink()):
        return None, None
    validate_file(binding_path, "MANIFEST_BINDING")
    binding_raw = json.loads(binding_path.read_text(encoding="utf-8"))
    if not isinstance(binding_raw, Mapping):
        return None, None
    return (
        _non_empty_binding_str(binding_raw, "generation_id"),
        _non_empty_binding_str(binding_raw, "space_id"),
    )


def _resolve_query_manifest_preflight(
    args: Any,
    index_root: Path,
    validators: tuple[Callable[[Path, str], None], Callable[[Path, str], None]],
) -> tuple[str | None, str | None, str | None]:
    manifest_arg = getattr(args, "manifest", None)
    if not manifest_arg:
        return None, None, None
    from .source_adapter import load_multi_source_manifest

    validate_file, validate_dir = validators
    manifest_path = Path(manifest_arg)
    validate_file(manifest_path, "MANIFEST")
    validate_dir(index_root, "INDEX_ROOT")
    manifest = load_multi_source_manifest(manifest_path)
    binding_gen_id, binding_space_id = _load_multi_source_preflight_binding(index_root, validate_file)
    return manifest.manifest_digest, binding_gen_id, binding_space_id


def validate_query_product_authorization(
    args: Any,
    authorization: Any,
    model_contract: Any,
    validators: tuple[Callable[[Path, str], None], Callable[[Path, str], None]],
) -> None:
    """Validate retrieval authorization scope before opening a real local runtime."""
    try:
        index_root = Path(args.index_root)
        manifest_digest, binding_gen_id, binding_space_id = _resolve_query_manifest_preflight(
            args, index_root, validators
        )
        require_manifest = bool(manifest_digest) or getattr(args, "command", None) == "query-multi"
        envelope = getattr(args, "_query_envelope", None)
        query_text = getattr(envelope, "text", None) if envelope is not None else getattr(args, "query", None)
        scope = RetrievalScope(
            index_root=index_root,
            model_root=model_contract.model_root,
            model_identity=args.model_identity,
            model_revision=model_contract.model_revision,
            weights_sha256=model_contract.weights_sha256,
            generation_id=binding_gen_id,
            semantic_space_id=binding_space_id,
            manifest_digest=manifest_digest,
            require_manifest_digest=require_manifest,
            query=query_text,
        )
        preflight_retrieval_authorization(authorization, scope)
    except (OSError, ValueError, RetrievalAuthorizationError) as exc:
        raise ValueError(f"RETRIEVAL_AUTHORIZATION_INVALID:{exc}") from exc


def resolve_real_product_authorization(
    args: Any,
    *,
    index_operation: bool,
    callbacks: Mapping[str, Callable[..., Any]],
) -> Any:
    """Load, apply defaults, and preflight-validate index or query product authorization."""
    if index_operation:
        authorization = callbacks["load_index"](getattr(args, "pilot_authorization", None))
        if authorization is not None:
            callbacks["apply_defaults"](args, authorization)
        model_contract = callbacks["require_inputs"](args, index_operation=True)
        if authorization is not None:
            callbacks["validate_index"](args, authorization, model_contract)
        return authorization

    authorization = load_retrieval_product_authorization(args)
    if authorization is None:
        raise ValueError("RETRIEVAL_AUTHORIZATION_REQUIRED")
    callbacks["apply_defaults"](args, authorization)
    model_contract = callbacks["require_inputs"](args, index_operation=False)
    validate_query_product_authorization(
        args, authorization, model_contract,
        (callbacks["validate_file"], callbacks["validate_dir"]),
    )
    args._retrieval_authorization = authorization
    return authorization


def _resolve_space_generation_ids(space: Any) -> tuple[str | None, str | None]:
    from persistent_local_index.model_space import SemanticSpace, build_generation_spec

    if isinstance(space, SemanticSpace):
        gen_spec = build_generation_spec(space)
        return gen_spec.generation_id, gen_spec.space_id
    return getattr(space, "generation_id", None), getattr(space, "space_id", None)


def assert_retrieval_space_binding(authorization: Any, space: Any) -> None:
    """Verify ``generation_id`` and ``semantic_space_id`` against ``space``."""
    if not isinstance(authorization, RetrievalAuthorization):
        return
    gen_id, space_id = _resolve_space_generation_ids(space)
    checks = (
        (gen_id, authorization.generation_id, "RETRIEVAL_AUTHORIZATION_GENERATION_ID_MISMATCH"),
        (space_id, authorization.semantic_space_id, "RETRIEVAL_AUTHORIZATION_SEMANTIC_SPACE_ID_MISMATCH"),
    )
    for actual, expected, code in checks:
        if actual is not None and actual != expected:
            raise ValueError(f"RETRIEVAL_AUTHORIZATION_INVALID:{code}")
