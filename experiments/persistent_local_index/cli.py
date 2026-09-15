"""Minimal ``index`` / ``query`` command surface.  No daemon, server, or queue.

Authority: approved design section 13 and plan Task 7.

    python -m persistent_local_index.cli index \
      --input <video-or-directory> --index-root <path> \
      --model-root <path> --weights-sha256 <sha256> --device mps|cpu

    python -m persistent_local_index.cli query \
      --index-root <path> --model-root <path> --weights-sha256 <sha256> \
      --query <text> [--query <text> ...] --top-k 5 --device mps|cpu

A JSON summary is written to stdout.  ``--fake-embedder`` exists so the CLI
orchestration itself can be tested end-to-end without loading the frozen model;
it is never used for measurement or evidence claims.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from persistent_local_index.embedding import embed_images as _embed_images
from persistent_local_index.embedding import embed_texts as _embed_texts
from persistent_local_index.embedding import load_session, require_device
from persistent_local_index.indexer import index_inputs
from persistent_local_index.model_space import (
    EMBEDDING_DIM,
    GenerationSpec,
    SemanticSpace,
    TEXT_PREPROCESSING_CONTRACT,
    build_generation_spec,
    digest_processor_assets,
    generation_spec_from_manifest,
    load_manifest,
)
from persistent_local_index.search import query_generation

#: The v1 generation-wide sampling interval.  Deliberately not a CLI knob: a
#: per-source interval would break generation-internal consistency (design 17).
FIXED_SAMPLING_INTERVAL_SECONDS = 4.5


def _build_space(
    model_root: Path, weights_sha256: str, model_identity: str, model_revision: str
) -> SemanticSpace:
    """Derive the live semantic space from local assets.  No network access.

    ``model_identity``/``model_revision`` are explicit rather than inferred from
    the local directory name: a semantic-space identity must not change merely
    because the same frozen assets sit at a different local path.
    """
    model_root = Path(model_root)
    processor_digest = digest_processor_assets(model_root)
    preprocessing_asset = model_root / "preprocessor_config.json"
    if not preprocessing_asset.is_file():
        raise ValueError("PROCESSOR_ASSET_MISSING:preprocessor_config.json")
    import hashlib

    image_digest = hashlib.sha256(preprocessing_asset.read_bytes()).hexdigest()
    return SemanticSpace(
        model_identity=model_identity,
        frozen_revision=model_revision or weights_sha256,
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        image_preprocessing_digest=image_digest,
        text_preprocessing_contract=TEXT_PREPROCESSING_CONTRACT,
        embedding_dim=EMBEDDING_DIM,
        dtype="float32",
        normalization="l2",
    )


def _build_image_embedder(model_root: Path, weights_sha256: str, device: str):
    """Real image-embedding closure around the frozen local session."""
    session = load_session(Path(model_root), weights_sha256, device=device)

    def embedder(paths: Sequence[Path]):
        return _embed_images(session, paths)

    return embedder


def _build_text_embedder(model_root: Path, weights_sha256: str, device: str):
    """Real text-only embedding closure.  Never embeds images."""
    session = load_session(Path(model_root), weights_sha256, device=device)

    def embedder(texts: Sequence[str]):
        return _embed_texts(session, texts)

    return embedder


def _fake_image_embedder():
    import hashlib

    import numpy as np

    def embedder(paths):
        rows = []
        for path in paths:
            digest = hashlib.sha256(Path(path).read_bytes()).digest()
            rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
            vector = rng.standard_normal(768).astype(np.float32)
            rows.append(vector / np.linalg.norm(vector))
        return np.stack(rows).astype(np.float32)

    return embedder


def _fake_text_embedder():
    import hashlib

    import numpy as np

    def embedder(texts):
        rows = []
        for text in texts:
            digest = hashlib.sha256(text.encode("utf-8")).digest()
            rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
            vector = rng.standard_normal(768).astype(np.float32)
            rows.append(vector / np.linalg.norm(vector))
        return np.stack(rows).astype(np.float32)

    return embedder


def _existing_generations(index_root: Path) -> list[tuple[Path, GenerationSpec]]:
    generations_dir = Path(index_root) / "generations"
    found: list[tuple[Path, GenerationSpec]] = []
    if not generations_dir.is_dir():
        return found
    for candidate in sorted(generations_dir.iterdir()):
        manifest_path = candidate / "manifest.json"
        if manifest_path.is_file():
            found.append((candidate, generation_spec_from_manifest(load_manifest(manifest_path))))
    return found


def _cmd_index(args) -> int:
    index_root = Path(args.index_root)
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"INPUT_NOT_FOUND:{input_path}", file=sys.stderr)
        return 2

    device = require_device(args.device)
    space = _build_space(
        Path(args.model_root),
        args.weights_sha256,
        args.model_identity or Path(args.model_root).name,
        args.model_revision,
    )
    spec = build_generation_spec(
        space, sampling_interval_seconds=FIXED_SAMPLING_INTERVAL_SECONDS
    )
    embedder = (
        _fake_image_embedder()
        if args.fake_embedder
        else _build_image_embedder(Path(args.model_root), args.weights_sha256, device)
    )
    summary = index_inputs(input_path, index_root, spec, embedder)
    print(
        json.dumps(
            {
                "ok": summary.failed == 0,
                "generation_id": summary.generation_id,
                "indexed": summary.indexed,
                "skipped": summary.skipped,
                "reused": summary.reused,
                "failed": summary.failed,
                "device": device,
                "results": [
                    {
                        "path": r.path,
                        "source_sha256": r.source_sha256,
                        "disposition": r.disposition,
                        "row_start": r.row_start,
                        "row_end": r.row_end,
                        "error": r.error,
                    }
                    for r in summary.results
                ],
            },
            indent=2,
        )
    )
    return 0


def _cmd_query(args) -> int:
    index_root = Path(args.index_root)
    device = require_device(args.device)
    space = _build_space(
        Path(args.model_root),
        args.weights_sha256,
        args.model_identity or Path(args.model_root).name,
        args.model_revision,
    )

    # The index pins its own sampling policy, so resolve the live spec against
    # the generations actually present rather than assuming v1 defaults.
    candidates = _existing_generations(index_root)
    if not candidates:
        print(f"NO_GENERATION_FOUND:{index_root}", file=sys.stderr)
        return 2

    spec = None
    for _root, candidate_spec in candidates:
        try:
            candidate_spec.space and None  # noqa: B018 - readability only
            from persistent_local_index.model_space import assert_same_space

            assert_same_space(space, candidate_spec.space)
        except ValueError:
            continue
        spec = candidate_spec
        break
    if spec is None:
        # Report the mismatch of the first candidate so the field is named.
        from persistent_local_index.model_space import assert_same_space

        assert_same_space(space, candidates[0][1].space)
        print("NO_COMPATIBLE_GENERATION", file=sys.stderr)
        return 2

    texts = list(args.query)
    if not texts:
        print("NO_QUERY_SUPPLIED", file=sys.stderr)
        return 2

    embedder = (
        _fake_text_embedder()
        if args.fake_embedder
        else _build_text_embedder(Path(args.model_root), args.weights_sha256, device)
    )
    # Query is text-only: it never decodes video and never image-re-embeds.
    results = query_generation(index_root, spec, texts, embedder, top_k=args.top_k)
    print(
        json.dumps(
            {
                "ok": True,
                "generation_id": spec.generation_id,
                "device": device,
                "top_k": args.top_k,
                "queries": {
                    query: {
                        "hits": [
                            {
                                "rank": hit.rank,
                                "score": hit.score,
                                "row_id": hit.row_id,
                                "source_sha256": hit.source_sha256,
                                "source_path": hit.source_path,
                                "pts": hit.pts,
                                "timebase_num": hit.timebase_num,
                                "timebase_den": hit.timebase_den,
                                "timestamp_human": hit.timestamp_human,
                                "thumbnail_path": hit.thumbnail_path,
                                "thumbnail_status": hit.thumbnail_status,
                            }
                            for hit in hits
                        ]
                    }
                    for query, hits in results.items()
                },
            },
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="persistent_local_index")
    subcommands = parser.add_subparsers(dest="command", required=True)

    index_parser = subcommands.add_parser("index", help="index authorized local video")
    index_parser.add_argument("--input", required=True)
    index_parser.add_argument("--index-root", required=True)
    index_parser.add_argument("--model-root", required=True)
    index_parser.add_argument("--weights-sha256", required=True)
    index_parser.add_argument("--model-identity", default="")
    index_parser.add_argument("--model-revision", default="")
    index_parser.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    index_parser.add_argument(
        "--fake-embedder", action="store_true", help=argparse.SUPPRESS
    )
    index_parser.set_defaults(handler=_cmd_index)

    query_parser = subcommands.add_parser("query", help="search persisted vectors")
    query_parser.add_argument("--index-root", required=True)
    query_parser.add_argument("--model-root", required=True)
    query_parser.add_argument("--weights-sha256", required=True)
    query_parser.add_argument("--model-identity", default="")
    query_parser.add_argument("--model-revision", default="")
    query_parser.add_argument("--query", action="append", required=True)
    query_parser.add_argument("--top-k", type=int, default=5)
    query_parser.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    query_parser.add_argument(
        "--fake-embedder", action="store_true", help=argparse.SUPPRESS
    )
    query_parser.set_defaults(handler=_cmd_query)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.handler(args))
    except RuntimeError as exc:
        # MPS_REQUESTED_BUT_UNAVAILABLE and similar must be loud, not silent.
        print(str(exc), file=sys.stderr)
        return 3
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 4


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
