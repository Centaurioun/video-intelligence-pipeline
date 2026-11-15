"""Synthetic source and semantic-profile fixtures shared by multi-source tests."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry


def entry(path: Path, revision: str, payload: bytes) -> SourceManifestEntry:
    return SourceManifestEntry(
        revision_id=revision,
        content_id=f"content-{revision}",
        source_path=path,
        source_sha256=hashlib.sha256(payload).hexdigest(),
        selected_stream_index=0,
        selection_source="generated-fixture",
        inventory_digest="1" * 64,
        policy_decision_ref="discovery-policy-fixture",
        custody_state="PRESERVED",
    )


def manifest(entries: tuple[SourceManifestEntry, ...]) -> MultiSourceManifest:
    # Unit orchestration tests use this placeholder digest; CLI tests use canonical_manifest.
    return MultiSourceManifest(entries=entries, manifest_digest="2" * 64)


def canonical_manifest(entries: tuple[SourceManifestEntry, ...]) -> MultiSourceManifest:
    from vip_fvs.source_adapter import _canonical_manifest_bytes, _manifest_body

    digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body(entries))).hexdigest()
    return MultiSourceManifest(entries=entries, manifest_digest=digest)


def synthetic_siglip2_base_profile() -> dict[str, object]:
    assets = (("tokenizer.json", "a" * 64),)
    processor_payload = json.dumps(
        {"identity_mapping": "vip-processor-assets-v1",
         "assets": [{"name": name, "sha256": digest} for name, digest in sorted(assets)]},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    )
    return {
        "profile_id": "vip-v2-siglip2-base-224",
        "model_id": "google/siglip2-base-patch16-224",
        "family": "siglip2",
        "frozen_revision": "1" * 40,
        "weights_sha256": "c" * 64,
        "processor_asset_digests": [list(item) for item in assets],
        "processor_digest": hashlib.sha256(processor_payload.encode("utf-8")).hexdigest(),
        "image_preprocessing_digest": "b" * 64,
        "text_preprocessing_contract": "vip-v2-siglip2-base-224:text-synthetic:v1",
        "image_size": 224, "patch_size": 16, "embedding_dim": 768,
        "output_dtype": "float32", "normalization": "l2",
        "loader_kind": "siglip2-auto", "device_backend": "pytorch-cpu",
        "precision_policy_id": "siglip2-fp16-compute-fp32-output",
        "precision_policy_version": 1,
    }
