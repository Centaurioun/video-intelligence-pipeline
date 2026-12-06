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


_REAL_EG2_BUNDLE_LOCK = threading.Lock()
_REAL_EG2_BUNDLE_CACHE: dict[tuple[Path, Path, str], object] = {}


def clear_process_local_real_eg2_bundle_cache() -> None:
    """Clear the process-local real-EG2 session bundle cache."""
    with _REAL_EG2_BUNDLE_LOCK:
        _REAL_EG2_BUNDLE_CACHE.clear()


def validate_real_eg2_startup_flags(
    *,
    model_root: str | Path | None,
    receipt_path: str | Path | None,
    expected_receipt_sha256: str | None,
) -> RealEG2StartupConfig | None:
    """Validate explicit real-EG2 startup flags without consulting ambient env."""
    vals = (model_root, receipt_path, expected_receipt_sha256)
    if all(v is None or (isinstance(v, str) and not v.strip()) for v in vals):
        return None
    if any(v is None or (isinstance(v, str) and not v.strip()) for v in vals):
        raise ValueError("REAL_EG2_STARTUP_FLAGS_INCOMPLETE")
    digest = str(expected_receipt_sha256).strip()
    if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
        raise ValueError("REAL_EG2_EXPECTED_RECEIPT_SHA256_INVALID")
    return RealEG2StartupConfig(
        model_root=Path(model_root),
        receipt_path=Path(receipt_path),
        expected_receipt_sha256=digest,
    )


def resolve_process_local_real_eg2_bundle(
    config: RealEG2StartupConfig,
    *,
    _loader: Callable[[RealEG2StartupConfig], object] | None = None,
) -> object:
    """Return one process-local RealEG2SessionBundle; invalidate stale cache on config change or failure."""
    if not isinstance(config, RealEG2StartupConfig):
        raise TypeError("REAL_EG2_STARTUP_CONFIG_REQUIRED")
    key = (config.model_root.resolve(), config.receipt_path.resolve(), config.expected_receipt_sha256)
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
        point_metadata_snapshot=point_metadata_snapshot,
        expected_point_snapshot_sha256=expected_point_snapshot_sha256,
        derived_storage_root=Path(derived_storage_root) if derived_storage_root is not None else None,
        point_sidecar_path=Path(point_sidecar_path) if point_sidecar_path is not None else None,
    )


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
