"""Product CLI adapter for synthetic multi-source indexing."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .corpus_admission import CorpusAdmissionError


def index_multi_product(args: Any, runtime: Any, engine: Any) -> Mapping[str, Any]:
    if not args.fake_embedder:
        raise ValueError("MULTI_SOURCE_REAL_AUTHORIZATION_NOT_SUPPORTED")
    if not getattr(args, "_synthetic_attestations", None):
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    from .multi_source_index import index_multi_source_manifest
    from .source_adapter import load_multi_source_manifest

    manifest = load_multi_source_manifest(Path(args.manifest))
    result = index_multi_source_manifest(
        manifest,
        index_root=Path(args.index_root),
        engine=engine,
        semantic_space=runtime.semantic_space,
        image_embedder=runtime.image_embedder,
        authorize_source=lambda _entry: True,
        synthetic_attestations=args._synthetic_attestations,
        synthetic_authorizations=args._synthetic_authorizations,
    )
    return _index_result_summary(result)


def _index_result_summary(result: Any) -> Mapping[str, Any]:
    dispositions = tuple(item.disposition for item in result.results)
    return {
        "operation": "index-multi",
        "manifest_digest": result.manifest_digest,
        "generation_id": result.generation_id,
        "space_id": result.space_id,
        "indexed": dispositions.count("INDEXED"),
        "skipped": dispositions.count("SKIPPED_UNCHANGED"),
        "reused": dispositions.count("REUSED_DUPLICATE"),
        "failed": dispositions.count("FAILED"),
        "results": [
            {**asdict(item), "source_path": str(item.source_path)}
            for item in result.results
        ],
    }
