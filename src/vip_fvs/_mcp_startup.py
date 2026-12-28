"""Private startup, CLI parser, and runtime-mode loaders for MCP server."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import os
from pathlib import Path
from typing import Any


_REAL_EG2_ARG_NAMES = (
    "real_eg2_model_root",
    "real_eg2_receipt_json",
    "expected_real_eg2_receipt_sha256",
)
_PERSONAL_LOCAL_SEARCH_FIELDS = (
    "personal_local_search_session_authorization",
    "expected_personal_local_search_session_authorization_sha256",
    "personal_local_search_startup",
    "personal_local_search_completion",
)
_PERSONAL_LOCAL_LIBRARY_FIELDS = (
    "personal_local_library_search_authorization_record",
    "expected_personal_local_library_search_authorization_sha256",
    "personal_local_library_model_root",
    "personal_local_library_model_revision",
    "personal_local_library_weights_sha256",
    "personal_local_library_processor_digest",
    "personal_local_model_owner_socket",
    "personal_local_model_owner_release_json",
)
_BASE_OPTIONAL_STRING_FLAGS = (
    "--real-eg2-model-root",
    "--real-eg2-receipt-json",
    "--expected-real-eg2-receipt-sha256",
    "--expected-attestation-sha256",
    "--hybrid-config-json",
    "--image-reference-config-json",
    "--video-config-json",
    "--visual-rag-config-json",
)


@dataclass(frozen=True)
class BuildServerPaths:
    manifest_path: Path
    index_root: Path
    profile_path: Path | None
    source_manifests: tuple[Path, ...]
    video_cfg_path: str | None


@dataclass(frozen=True)
class ResolvedRuntimeBundle:
    runtime: Any
    hybrid_runtime: Any
    real_video_runtime: Any
    real_eg2_cfg: object | None
    legacy_fake_embedder: bool


@dataclass(frozen=True)
class TransportHooks:
    open_local_v2: Any
    open_personal_local_search: Any
    open_actual_pilot_retrieval: Any


@dataclass
class StartupSessions:
    local_v2: Any = None
    personal_local_search: Any = None
    personal_local_library_search: Any = None
    personal_local_library_executor: Any = None
    actual_pilot_retrieval: Any = None

    def close_all(self) -> None:
        closables = (
            self.local_v2,
            self.personal_local_search,
            self.personal_local_library_search,
            self.actual_pilot_retrieval,
        )
        for session in closables:
            if session is not None:
                session.close()


def _require(condition: bool, error_code: str) -> None:
    if not condition:
        raise ValueError(error_code)


def _is_missing_optional_module(exc: ModuleNotFoundError, module_stem: str) -> bool:
    return exc.name in {f"vip_fvs.{module_stem}", module_stem}


def _add_optional_string_flags(parser: Any, field_names: tuple[str, ...]) -> None:
    for field in field_names:
        parser.add_argument(f"--{field.replace('_', '-')}", default=None)


def _all_fields_none(parsed: object, field_names: tuple[str, ...]) -> bool:
    return all(getattr(parsed, name, None) is None for name in field_names)


def _validate_optional_config_files(args: argparse.Namespace, validate_file: Any) -> str | None:
    video_cfg_path = getattr(args, "video_config_json", None) or os.environ.get("VIP_FVS_VIDEO_CONFIG")
    optional_files = (
        (video_cfg_path, "VIDEO_CONFIG"),
        (getattr(args, "hybrid_config_json", None), "HYBRID_CONFIG"),
        (getattr(args, "visual_rag_config_json", None), "VISUAL_RAG_CONFIG"),
        (getattr(args, "image_reference_config_json", None), "IMAGE_REFERENCE_CONFIG"),
    )
    for raw_path, label in optional_files:
        if raw_path:
            validate_file(Path(raw_path), label)
    return video_cfg_path


def _validate_source_manifests(source_manifests: tuple[Path, ...], validate_file: Any) -> None:
    for sm_path in source_manifests:
        validate_file(sm_path, "SOURCE_MANIFEST")


def _optional_path(raw: object) -> Path | None:
    return Path(raw) if raw else None


def validate_build_server_paths(
    args: argparse.Namespace,
    validate_file: Any,
    validate_dir: Any,
) -> BuildServerPaths:
    manifest_path = Path(args.manifest)
    index_root = Path(args.index_root)
    profile_path = _optional_path(args.model_profile_json)
    raw_sources = getattr(args, "source_manifest_json", ()) or ()
    source_manifests = tuple(map(Path, raw_sources))
    validate_file(manifest_path, "MANIFEST")
    validate_dir(index_root, "INDEX_ROOT")
    if profile_path is not None:
        validate_file(profile_path, "MODEL_PROFILE")
    _validate_source_manifests(source_manifests, validate_file)
    video_cfg_path = _validate_optional_config_files(args, validate_file)
    return BuildServerPaths(
        manifest_path=manifest_path,
        index_root=index_root,
        profile_path=profile_path,
        source_manifests=source_manifests,
        video_cfg_path=video_cfg_path,
    )


def _has_real_eg2_args(args: argparse.Namespace) -> bool:
    return any(getattr(args, name, None) is not None for name in _REAL_EG2_ARG_NAMES)


def _is_legacy_fake_embedder(
    args: argparse.Namespace,
    real_eg2_cfg: object | None,
    extra_selected: bool,
) -> bool:
    if not hasattr(args, "fake_embedder"):
        return real_eg2_cfg is None
    return bool(args.fake_embedder) or extra_selected


def _validate_mode_combination(
    legacy_fake_embedder: bool,
    real_eg2_cfg: object | None,
    profile_path: Path | None,
) -> None:
    has_real_eg2 = real_eg2_cfg is not None
    _require(not (legacy_fake_embedder and has_real_eg2), "FAKE_AND_REAL_EG2_MODE_AMBIGUOUS")
    _require(legacy_fake_embedder or has_real_eg2, "RUNTIME_MODE_REQUIRED")
    _require(not (has_real_eg2 and profile_path is not None), "FAKE_AND_REAL_EG2_MODE_AMBIGUOUS")


def resolve_runtime_mode(
    args: argparse.Namespace,
    profile_path: Path | None,
    actual_pilot_selected: bool,
) -> tuple[object | None, bool]:
    from .trusted_discovery_context import validate_real_eg2_startup_flags

    local_v2_selected = bool(getattr(args, "local_v2_selected", False))
    _require(
        not (local_v2_selected and _has_real_eg2_args(args)),
        "LOCAL_V2_AND_LEGACY_REAL_EG2_ARE_AMBIGUOUS",
    )
    real_eg2_cfg = validate_real_eg2_startup_flags(
        model_root=getattr(args, "real_eg2_model_root", None),
        receipt_path=getattr(args, "real_eg2_receipt_json", None),
        expected_receipt_sha256=getattr(args, "expected_real_eg2_receipt_sha256", None),
    )
    extra_selected = local_v2_selected or actual_pilot_selected
    legacy_fake_embedder = _is_legacy_fake_embedder(args, real_eg2_cfg, extra_selected)
    _validate_mode_combination(legacy_fake_embedder, real_eg2_cfg, profile_path)
    return real_eg2_cfg, legacy_fake_embedder


def build_runtime_bundle(
    real_eg2_cfg: object | None,
    legacy_fake_embedder: bool,
    profile_path: Path | None,
) -> ResolvedRuntimeBundle:
    if real_eg2_cfg is not None:
        from .trusted_discovery_context import resolve_process_local_real_eg2_bundle

        bundle = resolve_process_local_real_eg2_bundle(real_eg2_cfg)
        return ResolvedRuntimeBundle(
            runtime=bundle.point_local_runtime(),
            hybrid_runtime=bundle.point_runtime,
            real_video_runtime=bundle.video_runtime,
            real_eg2_cfg=real_eg2_cfg,
            legacy_fake_embedder=legacy_fake_embedder,
        )
    from .cli import _product_runtime

    runtime, _ = _product_runtime(
        argparse.Namespace(
            fake_embedder=True,
            model_profile_json=profile_path,
            model_root=None,
            model_identity=None,
            model_revision=None,
            weights_sha256=None,
            pilot_authorization=None,
            output_root=None,
            image_reference_mode=False,
        ),
        index_operation=False,
    )
    return ResolvedRuntimeBundle(
        runtime=runtime,
        hybrid_runtime=None,
        real_video_runtime=None,
        real_eg2_cfg=None,
        legacy_fake_embedder=legacy_fake_embedder,
    )


def _should_load_fake_video_context(bundle: ResolvedRuntimeBundle) -> bool:
    if bundle.real_eg2_cfg is not None or not bundle.legacy_fake_embedder:
        return False
    return bool(getattr(bundle.runtime, "fake", False))


def resolve_video_reference_context(
    args: argparse.Namespace,
    explicit_context: object | None,
    bundle: ResolvedRuntimeBundle,
) -> object | None:
    resolved = (
        explicit_context
        if explicit_context is not None
        else getattr(args, "video_reference_context", None)
    )
    if resolved is not None:
        return resolved
    if _should_load_fake_video_context(bundle):
        from .cli import _load_cli_video_reference_context

        return _load_cli_video_reference_context()
    return None


def build_core_handler_kwargs(
    args: argparse.Namespace,
    paths: BuildServerPaths,
    bundle: ResolvedRuntimeBundle,
) -> dict[str, Any]:
    from .semantic_index import PersistentLocalSemanticIndexEngine
    from .source_adapter import load_multi_source_manifest
    from .trusted_discovery_context import load_trusted_video_config

    video_config = (
        load_trusted_video_config(paths.video_cfg_path, real_eg2_runtime=bundle.real_video_runtime)
        if paths.video_cfg_path
        else None
    )
    return {
        "video_config": video_config,
        "hybrid_runtime": bundle.hybrid_runtime,
        "index_root": paths.index_root,
        "manifest": load_multi_source_manifest(paths.manifest_path),
        "runtime": bundle.runtime,
        "semantic_space": bundle.runtime.semantic_space,
        "engine": PersistentLocalSemanticIndexEngine(),
        "expected_attestation_sha256": getattr(args, "expected_attestation_sha256", None),
        "allow_verified_multi_occurrence_attribution": bool(
            getattr(args, "attribute_verified_occurrences", False)
        ),
        "source_manifest_paths": paths.source_manifests,
        "hybrid_config_path": getattr(args, "hybrid_config_json", None),
        "visual_rag_config": getattr(args, "visual_rag_config_json", None),
        "image_reference_config": getattr(args, "image_reference_config_json", None),
        "active_generation_spec": None,
    }


def _fallback_add_local_v2_args(parser: Any) -> None:
    parser.add_argument("--local-v2-selected", action="store_true", default=False)
    parser.add_argument("--local-v2-config", default=None)
    parser.add_argument("--expected-local-v2-config-sha256", default=None)


def _fallback_open_local_v2(parsed: object) -> None:
    no_flags = _all_fields_none(parsed, ("local_v2_config", "expected_local_v2_config_sha256"))
    if not getattr(parsed, "local_v2_selected", False) and no_flags:
        return None
    raise ModuleNotFoundError(
        "No module named 'vip_fvs.local_v2_session'",
        name="vip_fvs.local_v2_session",
    )


def _load_local_v2_transport() -> tuple[Any, Any]:
    try:
        from .local_v2_session import (
            add_local_v2_startup_arguments,
            open_local_v2_from_transport_args,
        )
    except ModuleNotFoundError as exc:
        if not _is_missing_optional_module(exc, "local_v2_session"):
            raise
        return _fallback_add_local_v2_args, _fallback_open_local_v2
    return add_local_v2_startup_arguments, open_local_v2_from_transport_args


def _fallback_add_personal_local_search_args(parser: Any) -> None:
    _add_optional_string_flags(parser, _PERSONAL_LOCAL_SEARCH_FIELDS)


def _fallback_add_personal_local_library_args(parser: Any) -> None:
    _add_optional_string_flags(parser, _PERSONAL_LOCAL_LIBRARY_FIELDS)


def _fallback_open_personal_local_search(parsed: object) -> None:
    if _all_fields_none(parsed, _PERSONAL_LOCAL_SEARCH_FIELDS):
        return None
    raise ModuleNotFoundError(
        "No module named 'vip_fvs.personal_local_search_transport'",
        name="vip_fvs.personal_local_search_transport",
    )


def _load_personal_local_transport() -> tuple[Any, Any, Any]:
    try:
        from .personal_local_search_transport import (
            add_personal_local_library_search_startup_arguments,
            add_personal_local_search_startup_arguments,
            open_personal_local_search_from_transport_args,
        )
    except ModuleNotFoundError as exc:
        if not _is_missing_optional_module(exc, "personal_local_search_transport"):
            raise
        return (
            _fallback_add_personal_local_search_args,
            _fallback_add_personal_local_library_args,
            _fallback_open_personal_local_search,
        )
    return (
        add_personal_local_search_startup_arguments,
        add_personal_local_library_search_startup_arguments,
        open_personal_local_search_from_transport_args,
    )


def _fallback_open_personal_local_library(
    args: object,
    exc: ModuleNotFoundError,
) -> tuple[None, None]:
    if _all_fields_none(args, _PERSONAL_LOCAL_LIBRARY_FIELDS):
        return None, None
    raise exc


def open_personal_local_library_search_from_transport_args(args: object):
    """Open personal-local library search session when transport module is present."""
    try:
        from .personal_local_search_transport import (
            open_personal_local_library_search_from_transport_args as opener,
        )
    except ModuleNotFoundError as exc:
        if not _is_missing_optional_module(exc, "personal_local_search_transport"):
            raise
        return _fallback_open_personal_local_library(args, exc)
    return opener(args)


def _add_base_mcp_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--index-root", required=True)
    parser.add_argument(
        "--fake-embedder",
        action="store_true",
        default=False,
        help="require deterministic synthetic runtime; models are never loaded",
    )
    parser.add_argument(
        "--model-profile-json",
        help="trusted local synthetic profile used to bind the index",
    )
    parser.add_argument("--source-manifest-json", action="append", default=[])
    parser.add_argument("--attribute-verified-occurrences", action="store_true", default=False)
    for flag in _BASE_OPTIONAL_STRING_FLAGS:
        parser.add_argument(flag, default=None)


def build_mcp_arg_parser(description: str | None) -> tuple[argparse.ArgumentParser, TransportHooks]:
    parser = argparse.ArgumentParser(description=description)
    _add_base_mcp_arguments(parser)
    add_local_v2, open_local_v2 = _load_local_v2_transport()
    add_personal_search, add_personal_library, open_personal_search = (
        _load_personal_local_transport()
    )
    from .actual_pilot_search_transport import (
        add_actual_pilot_retrieval_startup_arguments,
        open_actual_pilot_retrieval_from_transport_args,
    )

    add_local_v2(parser)
    add_personal_search(parser)
    add_personal_library(parser)
    add_actual_pilot_retrieval_startup_arguments(parser)
    hooks = TransportHooks(
        open_local_v2=open_local_v2,
        open_personal_local_search=open_personal_search,
        open_actual_pilot_retrieval=open_actual_pilot_retrieval_from_transport_args,
    )
    return parser, hooks
