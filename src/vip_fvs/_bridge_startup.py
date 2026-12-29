"""CLI argument definitions, no-follow path validation, and synthetic startup server builder."""
from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from ._bridge_protocol import _unique_object

_REAL_EG2_FLAG_NAMES = (
    "real_eg2_model_root",
    "real_eg2_receipt_json",
    "expected_real_eg2_receipt_sha256",
)


@dataclass(frozen=True)
class _ValidatedBuildPaths:
    manifest_path: Path
    index_root: Path
    collection_path: Path
    profile_path: Path | None
    source_paths: tuple[Path, ...]


@dataclass(frozen=True)
class _ServerStartupPlan:
    args: argparse.Namespace
    context: Any
    collection_path: Path
    recovery_startup: dict[str, Any] | None
    video_config: dict[str, Any] | None
    hybrid_runtime: Any
    media_presentation_service: Any
    actual_pilot_selected: bool
    injected_actual_pilot_session: object | None


def _validate_product_collection_store(path: str | Path, index_root: Path) -> Path:
    from .cli import _validate_cli_input_file_nofollow

    value = os.fspath(path)
    store = Path(value)
    if not store.is_absolute() or ".." in store.parts:
        raise ValueError("COLLECTION_STORE_PATH_INVALID")
    if "\x00" in value:
        raise ValueError("COLLECTION_STORE_PATH_INVALID")
    root = index_root.resolve(strict=True)
    parent = store.parent.resolve(strict=True)
    if parent != root and root not in parent.parents:
        raise ValueError("COLLECTION_STORE_OUTSIDE_INDEX_ROOT")
    _validate_cli_input_file_nofollow(store, "COLLECTION_STORE")
    return store


def _load_media_presentation_startup(
    config_path: str | Path | None,
    expected_sha256: str | None,
    authority: object | None,
) -> object | None:
    """Load the optional paired config only against independently issued authority."""
    if config_path is None and expected_sha256 is None:
        return None
    if config_path is None or expected_sha256 is None:
        raise ValueError("MEDIA_CONFIG_FLAGS_INCOMPLETE")
    if authority is None:
        raise ValueError("MEDIA_AUTHORITY_UNVERIFIED")
    from .cli import _validate_cli_input_file_nofollow
    from .media_presentation import load_media_presentation
    from .source_adapter import _read_regular_file_bytes

    _validate_cli_input_file_nofollow(Path(config_path), "MEDIA_PRESENTATION_CONFIG")
    raw = _read_regular_file_bytes(Path(config_path), code_prefix="MEDIA_PRESENTATION_CONFIG")
    return load_media_presentation(raw, expected_sha256=expected_sha256, authority=authority)


def _validate_build_paths(
    args: argparse.Namespace,
) -> tuple[Path, Path, Path, Path | None, tuple[Path, ...]]:
    from .cli import _validate_cli_dir_nofollow, _validate_cli_input_file_nofollow

    if not getattr(args, "collections_db", None):
        raise ValueError("COLLECTION_STORE_REQUIRED")
    manifest_path = Path(args.manifest)
    index_root = Path(args.index_root)
    collection_path = _validate_product_collection_store(args.collections_db, index_root)
    profile_path = Path(args.model_profile_json) if args.model_profile_json else None
    _validate_cli_input_file_nofollow(manifest_path, "MANIFEST")
    _validate_cli_dir_nofollow(index_root, "INDEX_ROOT")
    if profile_path is not None:
        _validate_cli_input_file_nofollow(profile_path, "MODEL_PROFILE")
    source_paths = tuple(Path(path) for path in args.source_manifest_json)
    for path in source_paths:
        _validate_cli_input_file_nofollow(path, "SOURCE_MANIFEST")
    if args.allowed_inventory_root:
        _validate_cli_dir_nofollow(Path(args.allowed_inventory_root), "INVENTORY_ROOT")
    return manifest_path, index_root, collection_path, profile_path, source_paths


def _is_valid_playback_policy_document(doc: object) -> bool:
    if type(doc) is not dict or set(doc) != {"expected_egress_manifest_digest", "decisions"}:
        return False
    return type(doc["expected_egress_manifest_digest"]) is str and type(doc["decisions"]) is list


def _decision_matches_revision(row: object, revision_id: str) -> bool:
    if type(row) is not dict or type(row.get("revision_scope")) is not list:
        return False
    return revision_id in row["revision_scope"]


def _resolve_playback_authorization_from_file(policy_path: Path, revision_id: str) -> Any:
    from .source_adapter import _read_regular_file_bytes
    from .source_playback_policy import SourcePlaybackAuthorization

    raw = json.loads(
        _read_regular_file_bytes(policy_path, code_prefix="SOURCE_PLAYBACK_POLICY").decode("utf-8"),
        object_pairs_hook=_unique_object,
    )
    if type(raw) is not dict or type(raw.get("decisions")) is not list:
        return None
    matches = [row for row in raw["decisions"] if _decision_matches_revision(row, revision_id)]
    if len(matches) != 1:
        return None
    row = dict(matches[0])
    row["revision_scope"] = tuple(row.get("revision_scope", ()))
    row["allowed_artifact_types"] = tuple(row.get("allowed_artifact_types", ()))
    try:
        return SourcePlaybackAuthorization(**row)
    except (TypeError, ValueError):
        return None


def _load_playback_policy_resolver(policy_arg: str | None) -> tuple[Any, str | None]:
    if not policy_arg:
        return None, None
    policy_path = Path(policy_arg)
    if not (policy_path.exists() or policy_path.is_symlink()):
        return None, None
    from .cli import _validate_cli_input_file_nofollow
    from .source_adapter import _read_regular_file_bytes

    _validate_cli_input_file_nofollow(policy_path, "SOURCE_PLAYBACK_POLICY")
    policy_document = json.loads(
        _read_regular_file_bytes(policy_path, code_prefix="SOURCE_PLAYBACK_POLICY").decode("utf-8"),
        object_pairs_hook=_unique_object,
    )
    if not _is_valid_playback_policy_document(policy_document):
        raise ValueError("SOURCE_PLAYBACK_POLICY_INVALID")
    policy_egress_digest = policy_document["expected_egress_manifest_digest"]
    return (
        lambda revision_id: _resolve_playback_authorization_from_file(policy_path, revision_id),
        policy_egress_digest,
    )


def _is_legacy_fake_mode_selected(
    args: argparse.Namespace,
    local_v2_selected: bool,
    actual_pilot_selected: bool,
    real_eg2_cfg: Any,
) -> bool:
    if not hasattr(args, "fake_embedder"):
        return real_eg2_cfg is None
    if bool(args.fake_embedder) or local_v2_selected:
        return True
    return actual_pilot_selected


def _validate_runtime_mode_exclusivity(
    legacy_fake_embedder: bool, real_eg2_cfg: Any, profile_path: Path | None,
) -> None:
    if legacy_fake_embedder and real_eg2_cfg is not None:
        raise ValueError("FAKE_AND_REAL_EG2_MODE_AMBIGUOUS")
    if not legacy_fake_embedder and real_eg2_cfg is None:
        raise ValueError("RUNTIME_MODE_REQUIRED")
    if real_eg2_cfg is not None and profile_path is not None:
        raise ValueError("FAKE_AND_REAL_EG2_MODE_AMBIGUOUS")


def _build_synthetic_startup_runtime(profile_path: Path | None) -> Any:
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
    return runtime


def _resolve_startup_runtimes(
    args: argparse.Namespace,
    profile_path: Path | None,
    actual_pilot_selected: bool,
) -> tuple[Any, Any, Any]:
    from .trusted_discovery_context import (
        resolve_process_local_real_eg2_bundle,
        validate_real_eg2_startup_flags,
    )

    local_v2_selected = bool(getattr(args, "local_v2_selected", False))
    if local_v2_selected and any(getattr(args, name, None) is not None for name in _REAL_EG2_FLAG_NAMES):
        raise ValueError("LOCAL_V2_AND_LEGACY_REAL_EG2_ARE_AMBIGUOUS")
    real_eg2_cfg = validate_real_eg2_startup_flags(
        model_root=getattr(args, "real_eg2_model_root", None),
        receipt_path=getattr(args, "real_eg2_receipt_json", None),
        expected_receipt_sha256=getattr(args, "expected_real_eg2_receipt_sha256", None),
    )
    legacy_fake_embedder = _is_legacy_fake_mode_selected(
        args, local_v2_selected, actual_pilot_selected, real_eg2_cfg,
    )
    _validate_runtime_mode_exclusivity(legacy_fake_embedder, real_eg2_cfg, profile_path)
    if real_eg2_cfg is not None:
        bundle = resolve_process_local_real_eg2_bundle(real_eg2_cfg)
        return bundle.point_local_runtime(), bundle.point_runtime, bundle.video_runtime
    return _build_synthetic_startup_runtime(profile_path), None, None


def _load_optional_hybrid_and_video_configs(
    args: argparse.Namespace, real_video_runtime: Any,
) -> tuple[str | None, dict[str, Any] | None]:
    from .cli import _validate_cli_input_file_nofollow
    from .trusted_discovery_context import load_trusted_video_config

    hybrid_cfg_path = getattr(args, "hybrid_config_json", None)
    if hybrid_cfg_path:
        _validate_cli_input_file_nofollow(Path(hybrid_cfg_path), "HYBRID_CONFIG")
    video_cfg_path = getattr(args, "video_config_json", None)
    if not video_cfg_path:
        return hybrid_cfg_path, None
    _validate_cli_input_file_nofollow(Path(video_cfg_path), "VIDEO_CONFIG")
    return hybrid_cfg_path, load_trusted_video_config(video_cfg_path, real_eg2_runtime=real_video_runtime)


def _build_startup_discovery_context(
    args: argparse.Namespace,
    paths: _ValidatedBuildPaths,
    runtime: Any,
    hybrid_cfg_path: str | None,
) -> Any:
    from .semantic_index import PersistentLocalSemanticIndexEngine
    from .source_adapter import load_multi_source_manifest
    from .trusted_discovery_context import build_trusted_discovery_context

    policy_resolver, policy_egress_digest = _load_playback_policy_resolver(args.source_playback_policy)
    return build_trusted_discovery_context(
        index_root=paths.index_root,
        manifest=load_multi_source_manifest(paths.manifest_path),
        runtime=runtime,
        semantic_space=runtime.semantic_space,
        engine=PersistentLocalSemanticIndexEngine(),
        expected_attestation_sha256=args.expected_attestation_sha256,
        allow_verified_multi_occurrence_attribution=args.attribute_verified_occurrences,
        source_manifest_paths=paths.source_paths,
        allowed_inventory_root=(Path(args.allowed_inventory_root) if args.allowed_inventory_root else None),
        source_playback_policy_resolver=policy_resolver,
        source_playback_egress_manifest_digest=policy_egress_digest,
        preview_cache_root=(Path(args.preview_cache_root) if args.preview_cache_root else None),
        hybrid_config_path=hybrid_cfg_path,
        active_generation_spec=None,
    )


def _close_sessions_quietly(sessions: tuple[object | None, ...]) -> None:
    for session in sessions:
        if session is None:
            continue
        try:
            session.close()
        except Exception:
            pass


def _instantiate_server_with_transport_sessions(
    server_factory: Callable[..., Any],
    plan: _ServerStartupPlan,
) -> Any:
    from .actual_pilot_search_transport import open_actual_pilot_retrieval_from_transport_args
    from .local_v2_session import open_local_v2_from_transport_args
    from .personal_local_search_transport import (
        open_personal_local_library_search_from_transport_args,
        open_personal_local_search_from_transport_args,
    )

    local_v2_session = open_local_v2_from_transport_args(plan.args)
    personal_local_session = None
    personal_local_library_search_session = None
    opened_actual_pilot_session = plan.injected_actual_pilot_session
    try:
        personal_local_session = open_personal_local_search_from_transport_args(plan.args)
        personal_local_library_search_session, personal_local_library_search_executor = (
            open_personal_local_library_search_from_transport_args(plan.args)
        )
        if opened_actual_pilot_session is None and plan.actual_pilot_selected:
            opened_actual_pilot_session = open_actual_pilot_retrieval_from_transport_args(plan.args)
        return server_factory(
            plan.context,
            plan.collection_path,
            plan.recovery_startup,
            video_config=plan.video_config,
            hybrid_runtime=plan.hybrid_runtime,
            visual_rag_config=getattr(plan.args, "visual_rag_config_json", None),
            image_reference_config=getattr(plan.args, "image_reference_config_json", None),
            local_v2_session=local_v2_session,
            personal_local_session=personal_local_session,
            personal_local_library_search_session=personal_local_library_search_session,
            personal_local_library_search_executor=personal_local_library_search_executor,
            actual_pilot_retrieval_session=opened_actual_pilot_session,
            media_presentation_service=plan.media_presentation_service,
        )
    except Exception:
        owned_pilot = opened_actual_pilot_session if plan.injected_actual_pilot_session is None else None
        _close_sessions_quietly((
            personal_local_session,
            local_v2_session,
            personal_local_library_search_session,
            owned_pilot,
        ))
        raise


def build_bridge_server(
    server_factory: Callable[..., Any],
    args: argparse.Namespace,
    *,
    media_presentation_authority: object | None = None,
    actual_pilot_retrieval_session: object | None = None,
) -> Any:
    """Construct an explicitly synthetic bridge without loading any model."""
    from .actual_pilot_search_transport import validate_actual_pilot_retrieval_ambiguity
    from .desktop_workspace import load_synthetic_recovery_startup

    paths = _ValidatedBuildPaths(*_validate_build_paths(args))
    actual_pilot_selected = validate_actual_pilot_retrieval_ambiguity(args)
    runtime, hybrid_runtime, real_video_runtime = _resolve_startup_runtimes(
        args, paths.profile_path, actual_pilot_selected,
    )
    hybrid_cfg_path, video_config = _load_optional_hybrid_and_video_configs(args, real_video_runtime)
    context = _build_startup_discovery_context(args, paths, runtime, hybrid_cfg_path)
    recovery_startup = load_synthetic_recovery_startup(context, args.synthetic_recovery_config)
    if args.synthetic_recovery_config is not None and recovery_startup is None:
        raise ValueError("SYNTHETIC_RECOVERY_CONFIG_REJECTED")
    media_presentation_service = _load_media_presentation_startup(
        getattr(args, "media_presentation_config", None),
        getattr(args, "expected_media_presentation_config_sha256", None),
        media_presentation_authority,
    )
    plan = _ServerStartupPlan(
        args=args,
        context=context,
        collection_path=paths.collection_path,
        recovery_startup=recovery_startup,
        video_config=video_config,
        hybrid_runtime=hybrid_runtime,
        media_presentation_service=media_presentation_service,
        actual_pilot_selected=actual_pilot_selected,
        injected_actual_pilot_session=actual_pilot_retrieval_session,
    )
    return _instantiate_server_with_transport_sessions(server_factory, plan)


def _add_runtime_cli_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--index-root", required=True)
    parser.add_argument(
        "--fake-embedder",
        action="store_true",
        default=False,
        help="require the deterministic synthetic runtime; models are never loaded",
    )
    parser.add_argument("--real-eg2-model-root", default=None)
    parser.add_argument("--real-eg2-receipt-json", default=None)
    parser.add_argument("--expected-real-eg2-receipt-sha256", default=None)


def build_bridge_cli_parser(description: str | None) -> argparse.ArgumentParser:
    from .actual_pilot_search_transport import add_actual_pilot_retrieval_startup_arguments
    from .local_v2_session import add_local_v2_startup_arguments
    from .personal_local_search_transport import (
        add_personal_local_library_search_startup_arguments,
        add_personal_local_search_startup_arguments,
    )

    parser = argparse.ArgumentParser(description=description)
    _add_runtime_cli_arguments(parser)
    parser.add_argument("--source-manifest-json", action="append", default=[])
    parser.add_argument(
        "--source-playback-policy",
        help="current local source-use decision artifact; re-read for each playback request",
    )
    parser.add_argument("--preview-cache-root", help="local cache of revision-bound visual artifacts")
    parser.add_argument("--allowed-inventory-root")
    parser.add_argument("--expected-attestation-sha256")
    parser.add_argument("--attribute-verified-occurrences", action="store_true")
    parser.add_argument(
        "--collections-db",
        required=True,
        help="explicit synthetic collection database path under the index root",
    )
    parser.add_argument(
        "--synthetic-recovery-config",
        help="explicit synthetic-only startup recovery configuration",
    )
    parser.add_argument(
        "--media-presentation-config",
        default=None,
        help="paired local media presentation configuration",
    )
    parser.add_argument(
        "--expected-media-presentation-config-sha256",
        default=None,
        help="independently pinned media presentation configuration digest",
    )
    parser.add_argument("--model-profile-json", help="trusted local synthetic profile used to bind the index")
    parser.add_argument("--hybrid-config-json", help="explicit trusted hybrid point metadata snapshot config")
    parser.add_argument("--video-config-json", help="explicit trusted synthetic ordered-video config")
    parser.add_argument("--visual-rag-config-json", help="explicit trusted visual RAG evidence config")
    parser.add_argument(
        "--image-reference-config-json",
        help="explicit trusted synthetic image-reference registry config",
    )
    add_local_v2_startup_arguments(parser)
    add_personal_local_search_startup_arguments(parser)
    add_personal_local_library_search_startup_arguments(parser)
    add_actual_pilot_retrieval_startup_arguments(parser)
    return parser
