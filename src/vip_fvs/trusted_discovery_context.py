"""Build product discovery contexts from owner-managed process trust."""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import threading
from typing import Callable

from .discovery_service import DiscoveryExecutionContext


@dataclass(frozen=True)
class RealEG2StartupConfig:
    """Explicit process-startup identity for real local EmbeddingGemma 2 serving."""

    model_root: Path
    receipt_path: Path
    expected_receipt_sha256: str
    representation_version: str = "p13-v1"
    precall_binding_path: Path | None = None
    expected_precall_binding_sha256: str | None = None


_REAL_EG2_BUNDLE_LOCK = threading.Lock()
_REAL_EG2_BUNDLE_CACHE: dict[tuple[Path, Path, str, str, str | None], object] = {}


def clear_process_local_real_eg2_bundle_cache() -> None:
    """Clear the process-local real-EG2 session bundle cache."""
    with _REAL_EG2_BUNDLE_LOCK:
        _REAL_EG2_BUNDLE_CACHE.clear()


def validate_real_eg2_startup_flags(
    *,
    model_root: str | Path | None,
    receipt_path: str | Path | None,
    expected_receipt_sha256: str | None,
    representation_version: str = "p13-v1",
    precall_binding_path: str | Path | None = None,
    expected_precall_binding_sha256: str | None = None,
) -> RealEG2StartupConfig | None:
    """Validate explicit real-EG2 startup flags without consulting ambient env."""
    vals = (model_root, receipt_path, expected_receipt_sha256)
    if representation_version not in {"p13-v1", "direct-modality-v2"}:
        raise ValueError("REAL_EG2_REPRESENTATION_VERSION_INVALID")
    if all(v is None or (isinstance(v, str) and not v.strip()) for v in vals):
        if (representation_version != "p13-v1" or precall_binding_path is not None
                or expected_precall_binding_sha256 is not None):
            raise ValueError("REAL_EG2_STARTUP_FLAGS_INCOMPLETE")
        return None
    if any(v is None or (isinstance(v, str) and not v.strip()) for v in vals):
        raise ValueError("REAL_EG2_STARTUP_FLAGS_INCOMPLETE")
    digest = str(expected_receipt_sha256).strip()
    if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
        raise ValueError("REAL_EG2_EXPECTED_RECEIPT_SHA256_INVALID")
    if representation_version == "direct-modality-v2":
        binding_digest = expected_precall_binding_sha256
        if (precall_binding_path is None or not isinstance(binding_digest, str)
                or len(binding_digest) != 64
                or any(ch not in "0123456789abcdef" for ch in binding_digest)):
            raise ValueError("REAL_EG2_V2_BINDING_FLAGS_INCOMPLETE")
    elif precall_binding_path is not None or expected_precall_binding_sha256 is not None:
        raise ValueError("REAL_EG2_V2_BINDING_FLAGS_AMBIGUOUS")
    return RealEG2StartupConfig(
        model_root=Path(model_root),
        receipt_path=Path(receipt_path),
        expected_receipt_sha256=digest,
        representation_version=representation_version,
        precall_binding_path=Path(precall_binding_path) if precall_binding_path is not None else None,
        expected_precall_binding_sha256=expected_precall_binding_sha256,
    )


def resolve_process_local_real_eg2_bundle(
    config: RealEG2StartupConfig,
    *,
    _loader: Callable[[RealEG2StartupConfig], object] | None = None,
) -> object:
    """Return one process-local RealEG2SessionBundle; invalidate stale cache on config change or failure."""
    if not isinstance(config, RealEG2StartupConfig):
        raise TypeError("REAL_EG2_STARTUP_CONFIG_REQUIRED")
    key = (config.model_root.resolve(), config.receipt_path.resolve(), config.expected_receipt_sha256,
           config.representation_version, config.expected_precall_binding_sha256)
    with _REAL_EG2_BUNDLE_LOCK:
        cached = _REAL_EG2_BUNDLE_CACHE.get(key)
        if cached is not None:
            return cached
        # Configuration changed or not yet loaded: clear any stale cached runtime first.
        _REAL_EG2_BUNDLE_CACHE.clear()
        try:
            if _loader is not None:
                bundle = _loader(config)
            else:
                if config.representation_version == "direct-modality-v2":
                    raise ValueError("REAL_EG2_V2_SYNTHETIC_QUALIFICATION_NOT_SERVABLE")
                from .eg2_model_loader import load_real_eg2_session_bundle
                bundle = load_real_eg2_session_bundle(
                    model_root=config.model_root,
                    receipt_path=config.receipt_path,
                    expected_receipt_sha256=config.expected_receipt_sha256,
                )
        except Exception:
            _REAL_EG2_BUNDLE_CACHE.clear()
            raise
        _REAL_EG2_BUNDLE_CACHE[key] = bundle
        return bundle


def build_trusted_discovery_context(
    *, index_root: Path, manifest: object, runtime: object,
    semantic_space: object, engine: object,
    expected_attestation_sha256: str | None = None,
    allow_verified_multi_occurrence_attribution: bool = False,
    source_manifest_paths: tuple[str | Path, ...] = (),
    allowed_inventory_root: str | Path | None = None,
    source_playback_policy_resolver: object | None = None,
    source_playback_egress_manifest_digest: str | None = None,
    preview_cache_root: Path | None = None,
    activation_runtime_resolver: Callable[[object], object] | None = None,
    point_metadata_snapshot: object | None = None,
    expected_point_snapshot_sha256: str | None = None,
    derived_storage_root: Path | None = None,
    point_sidecar_path: Path | None = None,
    hybrid_config_path: str | Path | None = None,
    active_generation_spec: object | None = None,
    expected_point_revision_id: str | None = None,
) -> DiscoveryExecutionContext:
    """Bind a catalog only from startup-local trust settings, never request data."""
    trust_path = os.environ.get("VIP_FVS_TRUST_CONFIG")
    slot_id = os.environ.get("VIP_FVS_ACTIVATION_SLOT")
    catalog = None
    if trust_path:
        from .attestation_trust import load_trusted_local_config
        try:
            trusted = load_trusted_local_config(trust_path)
        except (OSError, ValueError) as exc:
            raise ValueError("TRUST_CONFIG_UNAVAILABLE_OR_INVALID") from exc
        if slot_id:
            from .activation_catalog import ActivationCatalog
            reviewers = frozenset(item.reviewer_identity
                                  for item in trusted.approved_attestations.values())
            catalog = ActivationCatalog(
                trusted.workspace_root / ".vip-fvs-activation-catalog.sqlite3",
                workspace_root=trusted.workspace_root,
                workspace_id=trusted.workspace_id,
                trusted_reviewer_identities=reviewers,
                attestation_trust_verifier=trusted.trusts,
                initialize=False,
            )
    elif slot_id:
        raise ValueError("TRUST_CONFIG_REQUIRED_FOR_CATALOG")

    hybrid_cfg_path = hybrid_config_path or os.environ.get("VIP_FVS_HYBRID_CONFIG")
    if hybrid_cfg_path and point_metadata_snapshot is None:
        import json
        import stat
        from .lexical_sidecar import LexicalScope
        from .point_metadata_snapshot import (
            POINT_METADATA_SNAPSHOT_SCHEMA,
            PointMetadataSnapshot,
            PointMetadataSnapshotRecord,
        )
        cfg_file = Path(hybrid_cfg_path)
        info = cfg_file.lstat()
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("HYBRID_CONFIG_LINK_OR_TYPE_REFUSED")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(cfg_file, flags)
        try:
            with os.fdopen(fd, "r", encoding="utf-8") as handle:
                raw_cfg = json.load(handle)
        except Exception:
            raise
        snap_data = raw_cfg["snapshot"]
        if snap_data.get("schema_id") != POINT_METADATA_SNAPSHOT_SCHEMA:
            raise ValueError("POINT_METADATA_SNAPSHOT_SCHEMA_UNSUPPORTED")
        scope_data = snap_data["scope"]
        scope = LexicalScope(
            generation_id=scope_data["generation_id"],
            revision_id=scope_data["revision_id"],
            representation=scope_data["representation"],
            semantic_space_id=scope_data["semantic_space_id"],
            runtime_identity=scope_data["runtime_identity"],
        )
        records = tuple(PointMetadataSnapshotRecord(**rec) for rec in snap_data["records"])
        point_metadata_snapshot = PointMetadataSnapshot(
            schema_id=snap_data["schema_id"],
            scope=scope,
            manifest_digest=snap_data["manifest_digest"],
            expected_attestation_sha256=snap_data.get("expected_attestation_sha256"),
            records=records,
            snapshot_digest=snap_data["snapshot_digest"],
            synthetic_qualification=snap_data.get("synthetic_qualification", "SYNTHETIC_QUALIFIED_V1"),
        )
        expected_point_snapshot_sha256 = raw_cfg["expected_snapshot_sha256"]
        derived_storage_root = raw_cfg.get("derived_storage_root")
        point_sidecar_path = raw_cfg.get("sidecar_path")
        configured_revision = raw_cfg.get("expected_revision_id")
        if configured_revision is not None:
            if type(configured_revision) is not str or not configured_revision:
                raise ValueError("POINT_METADATA_TRUSTED_REVISION_INVALID")
            if (expected_point_revision_id is not None
                    and expected_point_revision_id != configured_revision):
                raise ValueError("POINT_METADATA_TRUSTED_REVISION_CONFLICT")
            expected_point_revision_id = configured_revision

    if expected_point_revision_id is not None:
        manifest_revisions = {
            getattr(entry, "revision_id", None)
            for entry in getattr(manifest, "entries", ())
        }
        if expected_point_revision_id not in manifest_revisions:
            raise ValueError("POINT_METADATA_TRUSTED_REVISION_NOT_IN_MANIFEST")

    return DiscoveryExecutionContext(
        index_root=Path(index_root), manifest=manifest, runtime=runtime,
        semantic_space=semantic_space, engine=engine,
        expected_attestation_sha256=None if catalog else expected_attestation_sha256,
        allow_verified_multi_occurrence_attribution=allow_verified_multi_occurrence_attribution,
        source_manifest_paths=source_manifest_paths,
        allowed_inventory_root=allowed_inventory_root,
        source_playback_policy_resolver=source_playback_policy_resolver,
        source_playback_egress_manifest_digest=source_playback_egress_manifest_digest,
        preview_cache_root=preview_cache_root,
        activation_catalog=catalog, activation_slot_id=slot_id if catalog else None,
        activation_runtime_resolver=activation_runtime_resolver,
        active_generation_spec=active_generation_spec,
        expected_point_revision_id=expected_point_revision_id,
        point_metadata_snapshot=point_metadata_snapshot,
        expected_point_snapshot_sha256=expected_point_snapshot_sha256,
        derived_storage_root=Path(derived_storage_root) if derived_storage_root is not None else None,
        point_sidecar_path=Path(point_sidecar_path) if point_sidecar_path is not None else None,
    )


def load_image_reference_serving_context(
    path: str | Path,
    discovery_context: DiscoveryExecutionContext,
) -> object | None:
    """Load a bounded operator-owned reference registry for synthetic POINT serving.

    Omitting the config, or setting its explicit enabled field to false, leaves the
    reference capability unavailable. The request surface never supplies any
    registry or generation commitment.
    """
    import hashlib
    import json
    import os
    import re
    import stat
    from types import SimpleNamespace

    config_path = Path(path)
    try:
        info = config_path.lstat()
    except OSError as exc:
        raise ValueError("IMAGE_REFERENCE_CONFIG_UNAVAILABLE") from exc
    if (stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1 or info.st_size > 1_048_576):
        raise ValueError("IMAGE_REFERENCE_CONFIG_LINK_OR_SIZE_REFUSED")
    try:
        fd = os.open(config_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as handle:
            raw = handle.read(1_048_577)
        if len(raw) > 1_048_576:
            raise ValueError("IMAGE_REFERENCE_CONFIG_TOO_LARGE")

        def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
            obj: dict[str, object] = {}
            for key, value in pairs:
                if key in obj:
                    raise ValueError("IMAGE_REFERENCE_CONFIG_DUPLICATE_KEY")
                obj[key] = value
            return obj

        config = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("IMAGE_REFERENCE_CONFIG_INVALID") from exc
    base_config_fields = {
        "schema_id", "enabled", "operational_domain", "expected_registry_snapshot_sha256",
        "allowed_roots", "entries",
    }
    if type(config) is not dict or set(config) not in (
        base_config_fields, base_config_fields | {"serving_context"},
    ):
        raise ValueError("IMAGE_REFERENCE_CONFIG_SHAPE_INVALID")
    config_version = config["schema_id"]
    if config_version not in (
        "vip07.image-reference-serving-config.v1",
        "vip07.image-reference-serving-config.v2",
    ):
        raise ValueError("IMAGE_REFERENCE_CONFIG_SCHEMA_UNSUPPORTED")
    has_serving_context = "serving_context" in config
    if ((config_version == "vip07.image-reference-serving-config.v1" and has_serving_context)
            or (config_version == "vip07.image-reference-serving-config.v2" and not has_serving_context)):
        raise ValueError("IMAGE_REFERENCE_CONFIG_SHAPE_INVALID")
    if type(config["enabled"]) is not bool:
        raise ValueError("IMAGE_REFERENCE_CONFIG_ENABLED_INVALID")
    if not config["enabled"]:
        return None
    if config["operational_domain"] != "SYNTHETIC_ONLY":
        raise ValueError("IMAGE_REFERENCE_SYNTHETIC_ONLY")
    roots = config["allowed_roots"]
    entries_data = config["entries"]
    if (type(roots) is not dict or not roots or type(entries_data) is not list
            or not entries_data):
        raise ValueError("IMAGE_REFERENCE_CONFIG_REGISTRY_INVALID")

    from .query_modality import QueryModality
    from .reference_admission import (
        RegisteredReferenceEntry,
        ServerReferenceRegistry,
        TrustedServerStartupContext,
        compute_registry_snapshot_sha256,
    )
    registry_entries: dict[str, RegisteredReferenceEntry] = {}
    allowed_entry_fields = {
        "reference_id", "relative_path", "expected_sha256", "source_revision_id",
        "provenance_ref", "authorization_scope", "root_id",
    }
    for item in entries_data:
        if type(item) is not dict or set(item) != allowed_entry_fields:
            raise ValueError("IMAGE_REFERENCE_CONFIG_ENTRY_INVALID")
        if any(type(value) is not str for value in item.values()):
            raise ValueError("IMAGE_REFERENCE_CONFIG_ENTRY_INVALID")
        entry = RegisteredReferenceEntry(
            reference_id=item["reference_id"],
            modality=QueryModality.IMAGE_REFERENCE,
            relative_path=item["relative_path"],
            expected_sha256=item["expected_sha256"],
            source_revision_id=item["source_revision_id"],
            provenance_ref=item["provenance_ref"],
            authorization_scope=item["authorization_scope"],
            lifecycle_state="ACTIVE",
            synthetic_only=True,
            root_id=item["root_id"],
        )
        if entry.reference_id in registry_entries:
            raise ValueError("IMAGE_REFERENCE_CONFIG_DUPLICATE_REFERENCE")
        registry_entries[entry.reference_id] = entry
    registry = ServerReferenceRegistry(
        allowed_roots={key: Path(value) for key, value in roots.items()
                       if type(key) is str and type(value) is str},
        entries=registry_entries,
    )
    if len(registry.allowed_roots) != len(roots):
        raise ValueError("IMAGE_REFERENCE_CONFIG_ROOT_INVALID")
    expected_registry_sha256 = config["expected_registry_snapshot_sha256"]
    if (type(expected_registry_sha256) is not str
            or compute_registry_snapshot_sha256(registry) != expected_registry_sha256):
        raise ValueError("REFERENCE_REGISTRY_DIGEST_MISMATCH")

    serving_context = discovery_context
    if has_serving_context:
        from .cli import _validate_cli_dir_nofollow, _validate_cli_input_file_nofollow
        from .semantic_index import PersistentLocalSemanticIndexEngine
        from .source_adapter import load_multi_source_manifest

        binding = config["serving_context"]
        binding_fields = {
            "manifest_path", "index_root", "hybrid_config_path", "expected_attestation_sha256",
        }
        if (type(binding) is not dict or set(binding) != binding_fields
                or any(type(binding.get(key)) is not str or not binding[key]
                       for key in ("manifest_path", "index_root", "hybrid_config_path"))
                or type(binding.get("expected_attestation_sha256")) is not str
                or re.fullmatch(r"[0-9a-f]{64}", binding["expected_attestation_sha256"]) is None):
            raise ValueError("IMAGE_REFERENCE_SERVING_CONTEXT_INVALID")
        manifest_path = Path(binding["manifest_path"])
        image_index_root = Path(binding["index_root"])
        metadata_config_path = Path(binding["hybrid_config_path"])
        _validate_cli_input_file_nofollow(manifest_path, "IMAGE_REFERENCE_MANIFEST")
        _validate_cli_dir_nofollow(image_index_root, "IMAGE_REFERENCE_INDEX_ROOT")
        _validate_cli_input_file_nofollow(metadata_config_path, "IMAGE_REFERENCE_METADATA_CONFIG")
        image_runtime = resolve_synthetic_image_reference_runtime()
        image_spec = synthetic_image_reference_generation_spec(image_runtime)
        image_space = synthetic_image_reference_semantic_space(image_runtime)
        serving_context = build_trusted_discovery_context(
            index_root=image_index_root,
            manifest=load_multi_source_manifest(manifest_path),
            runtime=image_runtime,
            semantic_space=image_space,
            engine=PersistentLocalSemanticIndexEngine(),
            expected_attestation_sha256=binding["expected_attestation_sha256"],
            hybrid_config_path=metadata_config_path,
            active_generation_spec=image_spec,
        )
    else:
        from dataclasses import is_dataclass, replace

        image_runtime = resolve_synthetic_image_reference_runtime()
        image_spec = synthetic_image_reference_generation_spec(image_runtime)
        image_space = synthetic_image_reference_semantic_space(image_runtime)
        if is_dataclass(discovery_context):
            serving_context = replace(
                discovery_context,
                runtime=image_runtime,
                semantic_space=image_space,
                active_generation_spec=image_spec,
            )
        else:
            serving_context = SimpleNamespace(
                **{
                    **vars(discovery_context),
                    "runtime": image_runtime,
                    "semantic_space": image_space,
                    "active_generation_spec": image_spec,
                },
            )

    snapshot = serving_context.point_metadata_snapshot
    expected_snapshot_sha256 = serving_context.expected_point_snapshot_sha256
    expected_attestation_sha256 = serving_context.expected_attestation_sha256
    if (snapshot is None or type(expected_snapshot_sha256) is not str
            or type(expected_attestation_sha256) is not str or not expected_attestation_sha256):
        raise ValueError("IMAGE_REFERENCE_TRUSTED_POINT_CONTEXT_REQUIRED")
    spec = (serving_context.active_generation_spec
            or serving_context.engine.build_generation_spec(serving_context.semantic_space))
    runtime = serving_context.runtime
    profile = getattr(runtime, "profile", None)
    runtime_identity = getattr(profile, "runtime_identity", None)
    profile_fingerprint = getattr(profile, "profile_fingerprint", None)
    if type(runtime_identity) is not str or type(profile_fingerprint) is not str:
        raise ValueError("IMAGE_REFERENCE_SYNTHETIC_RUNTIME_REQUIRED")
    manifest = serving_context.manifest
    manifest_digest = getattr(manifest, "manifest_digest", None)
    manifest_entries = getattr(manifest, "entries", ())
    trusted_revisions = {
        getattr(entry, "revision_id", None) for entry in manifest_entries
    }
    expected_revision = getattr(serving_context, "expected_point_revision_id", None)
    if expected_revision is None and len(trusted_revisions) == 1:
        expected_revision = next(iter(trusted_revisions))
    if (type(manifest_digest) is not str or len(manifest_digest) != 64
            or expected_revision not in trusted_revisions):
        raise ValueError("IMAGE_REFERENCE_METADATA_REVISION_NOT_IN_TRUSTED_MANIFEST")
    from .lexical_sidecar import LexicalScope
    from .point_metadata_snapshot import _runtime_identity
    expected_scope = LexicalScope(
        generation_id=spec.generation_id,
        revision_id=expected_revision,
        representation="POINT",
        semantic_space_id=spec.space_id,
        runtime_identity=_runtime_identity(runtime),
    )
    startup_context = TrustedServerStartupContext(
        operational_domain="SYNTHETIC_ONLY",
        expected_registry_snapshot_sha256=expected_registry_sha256,
        expected_runtime_implementation_id=runtime_identity,
        expected_profile_fingerprint=profile_fingerprint,
        expected_space_id=spec.space_id,
        expected_generation_id=spec.generation_id,
        allow_image_reference=True,
        allow_video_reference=False,
        generation_spec=spec,
    )
    return SimpleNamespace(
        enabled=True,
        operational_domain="SYNTHETIC_ONLY",
        index_root=serving_context.index_root,
        generation_spec=spec,
        registry=registry,
        startup_context=startup_context,
        runtime=runtime,
        engine=serving_context.engine,
        expected_attestation_sha256=expected_attestation_sha256,
        metadata_snapshot=snapshot,
        expected_metadata_snapshot_sha256=expected_snapshot_sha256,
        expected_metadata_scope=expected_scope,
        expected_manifest_digest=manifest_digest,
    )


def resolve_synthetic_image_reference_runtime() -> object:
    """Resolve the fixed, explicitly synthetic P1-compatible POINT test double."""
    import numpy as np
    from .local_semantic import RealEG2Profile, resolve_real_eg2_runtime

    profile = RealEG2Profile(
        profile_id="vip07-real-eg2-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-contract-v1",
        preprocessing_id="vip07-real-eg2-preproc-v1",
        prompt_name="Retrieval-query",
        representation_kind="POINT",
        dimension=768,
    )

    def encode_rows(values: object) -> np.ndarray:
        rows = len(values)  # type: ignore[arg-type]
        vectors = np.zeros((rows, profile.dimension), dtype=np.float32)
        if rows:
            vectors[:, 0] = 1.0
        return vectors

    def unavailable_video_encoder(_windows: object) -> object:
        raise ValueError("SYNTHETIC_IMAGE_REFERENCE_VIDEO_DISABLED")

    return resolve_real_eg2_runtime(
        profile=profile,
        text_encoder=encode_rows,
        video_encoder=unavailable_video_encoder,
        image_encoder=encode_rows,
        is_test_double=True,
    )


def synthetic_image_reference_generation_spec(runtime: object) -> object:
    """Build and validate the image route's schema-v2 generation binding explicitly."""
    from persistent_local_index.model_space import build_generation_spec
    from .local_semantic import CheckedRealEG2Runtime, semantic_space_for_real_eg2_profile

    if (type(runtime) is not CheckedRealEG2Runtime or runtime.is_test_double is not True
            or runtime.profile.profile_id != "vip07-real-eg2-v1"
            or runtime.image_encoder is None):
        raise ValueError("IMAGE_REFERENCE_SYNTHETIC_RUNTIME_BINDING_INVALID")
    spec = build_generation_spec(
        semantic_space_for_real_eg2_profile(runtime.profile),
        schema_version=2,
        provenance_contract_version=1,
    )
    if spec.schema_version != 2:
        raise ValueError("IMAGE_REFERENCE_SCHEMA_V2_REQUIRED")
    return spec


def synthetic_image_reference_semantic_space(runtime: object) -> object:
    """Return the semantic-space identity for the fixed image test-double profile."""
    from .local_semantic import CheckedRealEG2Runtime, semantic_space_for_real_eg2_profile

    if type(runtime) is not CheckedRealEG2Runtime or runtime.is_test_double is not True:
        raise ValueError("IMAGE_REFERENCE_SYNTHETIC_RUNTIME_BINDING_INVALID")
    return semantic_space_for_real_eg2_profile(runtime.profile)


def load_trusted_video_config(
    path: str | Path,
    *,
    real_eg2_runtime: object | None = None,
) -> dict[str, object]:
    """Load startup-bound video serving config using no-follow checks."""
    import json
    import stat
    from types import SimpleNamespace
    from .cli import _product_runtime

    cfg_file = Path(path)
    info = cfg_file.lstat()
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("VIDEO_CONFIG_LINK_OR_TYPE_REFUSED")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(cfg_file, flags)
    with os.fdopen(fd, "r", encoding="utf-8") as handle:
        raw = json.load(handle)
    profile_id = str(raw["profile_id"])
    if profile_id == "vip07-real-eg2-video-v1":
        if real_eg2_runtime is None:
            raise ValueError("REAL_EG2_RUNTIME_REQUIRED_FOR_VIDEO_CONFIG")
        runtime = real_eg2_runtime
    else:
        runtime, _ = _product_runtime(
            SimpleNamespace(
                command="query-video",
                runtime_profile=profile_id,
                fake_embedder=False,
                model_profile_json=None,
                model_root=None,
                model_identity=None,
                model_revision=None,
                weights_sha256=None,
                pilot_authorization=None,
                output_root=None,
            ),
            index_operation=False,
        )
    return {
        "index_root": Path(raw["index_root"]),
        "generation_id": str(raw["generation_id"]),
        "revision_id": str(raw["revision_id"]),
        "admission_receipt_sha256": str(raw["admission_receipt_sha256"]),
        "runtime": runtime,
    }
