"""Test-only entrypoint for trusted synthetic VIDEO_REFERENCE over MCP stdio."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from vip_fvs.cli import _trusted_cli_video_reference_encoder
from vip_fvs.mcp_server import _build_server, _serve
from vip_fvs.video_reference_context import (
    SyntheticVideoReferenceBootstrapAuthority,
    load_synthetic_video_reference_context,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--index-root", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--registry-commitment", required=True)
    parser.add_argument("--visual-rag-config", default=None)
    args = parser.parse_args()
    manifest = Path(args.manifest).resolve()
    index_root = Path(args.index_root).resolve()
    config = Path(args.config).resolve()
    context = load_synthetic_video_reference_context(
        config,
        authority=SyntheticVideoReferenceBootstrapAuthority(args.registry_commitment),
        synthetic_video_encoder=_trusted_cli_video_reference_encoder,
    )
    if context is None:
        raise SystemExit("synthetic video reference context disabled")
    from argparse import Namespace
    server_args = Namespace(
        manifest=str(manifest), index_root=str(index_root), model_profile_json=None,
        source_manifest_json=(), fake_embedder=True, real_eg2_model_root=None,
        real_eg2_receipt_json=None, expected_real_eg2_receipt_sha256=None,
        video_config_json=None, expected_attestation_sha256=None,
        attribute_verified_occurrences=False, hybrid_config_json=None,
        visual_rag_config_json=args.visual_rag_config, image_reference_config_json=None,
    )
    asyncio.run(_serve(_build_server(server_args, video_reference_context=context)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
