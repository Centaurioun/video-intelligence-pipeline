"""Build product discovery contexts from owner-managed process trust."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Callable

from .discovery_service import DiscoveryExecutionContext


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
    )
