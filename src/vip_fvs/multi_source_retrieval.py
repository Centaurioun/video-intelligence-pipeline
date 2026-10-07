"""Read-only retrieval over an existing generation bound to a closed manifest."""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
from typing import Any, Sequence

from . import local_semantic
from .coordinator import _checked_product_inputs, _generation_spec
from .semantic_index import SemanticIndexEngine, SemanticSpace
from .source_adapter import MultiSourceManifest, SourceManifestEntry


@dataclass(frozen=True)
class MultiSourceRetrievalCandidate:
    """One ranked hit resolved to a unique manifest occurrence.

    Source PTS/timebase and human timestamp remain locator provenance only.
    This value intentionally has no interval, edit-boundary, or semantic
    measurement fields.
    """

    query: str
    rank: int
    score: float
    revision_id: str
    content_id: str
    source_locator: str
    source_sha256: str
    manifest_digest: str
    generation_id: str
    space_id: str
    source_sample_pts: int
    timebase_num: int
    timebase_den: int
    timestamp_human: str
    timestamp_state: str
    thumbnail_path: str | None
    thumbnail_state: str
    evidence_class: str = "MATCHED"
    binding_eligible: bool = False


@dataclass(frozen=True)
class MultiSourceRetrievalResult:
    """Stable identity and ordered manifest-bound candidates for a query."""

    query: str
    manifest_digest: str
    generation_id: str
    space_id: str
    candidates: tuple[MultiSourceRetrievalCandidate, ...]


def _field(hit: Any, name: str) -> Any:
    if isinstance(hit, dict):
        return hit.get(name)
    return getattr(hit, name, None)


def _manifest_match(manifest: MultiSourceManifest, locator: Any, digest: Any) -> SourceManifestEntry:
    if not isinstance(locator, (str, Path)) or not isinstance(digest, str):
        raise ValueError("MANIFEST_HIT_UNBOUND")
    matches = [entry for entry in manifest.entries
               if str(entry.source_path) == str(locator) and entry.source_sha256 == digest]
    if len(matches) != 1:
        raise ValueError("MANIFEST_HIT_UNBOUND")
    return matches[0]


def retrieve_multi_source(
    manifest: MultiSourceManifest,
    *,
    index_root: str | Path,
    query: str | Sequence[str],
    runtime: local_semantic.CheckedLocalSemanticRuntime,
    semantic_space: SemanticSpace,
    engine: SemanticIndexEngine,
    top_k: int = 5,
) -> MultiSourceRetrievalResult:
    """Query an existing semantic generation and bind every hit to ``manifest``.

    No source locator is opened here. The query is read-only against the index;
    manifest membership preserves occurrence identity while source SHA binds
    the indexed hit to the exact recorded byte digest.
    """
    if not isinstance(manifest, MultiSourceManifest):
        raise TypeError("manifest must be MultiSourceManifest")
    checked = _checked_product_inputs(runtime, semantic_space)
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError("INVALID_TOP_K")
    requested_texts = [query] if isinstance(query, str) else list(query)
    if not requested_texts or any(not isinstance(text, str) or not text.strip() for text in requested_texts):
        raise ValueError("NO_QUERIES")
    # The engine returns a mapping keyed by query text, so repeated identical
    # queries would collapse there. Deduplicate in first-seen order so the
    # public result has stable, non-duplicated candidates.
    texts = list(dict.fromkeys(requested_texts))
    spec = _generation_spec(engine, semantic_space)
    raw_results = engine.query(Path(index_root), spec, texts, checked.text_embedder, top_k=top_k)
    if not isinstance(raw_results, dict) or set(raw_results) != set(texts):
        raise ValueError("QUERY_RESULT_SHAPE_INVALID")
    candidates: list[MultiSourceRetrievalCandidate] = []
    for text in texts:
        hits = raw_results[text]
        if not isinstance(hits, (tuple, list)):
            raise ValueError("QUERY_RESULT_SHAPE_INVALID")
        # Preserve the query engine's deterministic score/SHA/rational-PTS/
        # row-id order and its exact top-k boundary; C05 does not re-rank hits.
        for hit in hits:
            if _field(hit, "query") != text:
                raise ValueError("QUERY_HIT_TEXT_MISMATCH")
            entry = _manifest_match(manifest, _field(hit, "source_path"), _field(hit, "source_sha256"))
            rank, score = _field(hit, "rank"), _field(hit, "score")
            pts = _field(hit, "pts")
            tb_num, tb_den = _field(hit, "timebase_num"), _field(hit, "timebase_den")
            if (isinstance(rank, bool) or not isinstance(rank, int) or rank < 1
                    or isinstance(score, bool) or not isinstance(score, (int, float))
                    or not math.isfinite(float(score))
                    or isinstance(pts, bool) or not isinstance(pts, int)
                    or isinstance(tb_num, bool) or not isinstance(tb_num, int)
                    or isinstance(tb_den, bool) or not isinstance(tb_den, int) or tb_den == 0):
                raise ValueError("QUERY_HIT_PROVENANCE_INVALID")
            timestamp = _field(hit, "timestamp_human")
            thumbnail = _field(hit, "thumbnail_path")
            thumbnail_status = _field(hit, "thumbnail_status")
            if not isinstance(timestamp, str) or (thumbnail is not None and not isinstance(thumbnail, str)):
                raise ValueError("QUERY_HIT_PROVENANCE_INVALID")
            if not isinstance(thumbnail_status, str) or not thumbnail_status:
                raise ValueError("QUERY_HIT_PROVENANCE_INVALID")
            candidates.append(MultiSourceRetrievalCandidate(
                query=text, rank=rank, score=float(score), revision_id=entry.revision_id,
                content_id=entry.content_id, source_locator=str(entry.source_path),
                source_sha256=entry.source_sha256, manifest_digest=manifest.manifest_digest,
                generation_id=spec.generation_id, space_id=spec.space_id,
                source_sample_pts=pts, timebase_num=tb_num, timebase_den=tb_den,
                timestamp_human=timestamp,
                timestamp_state="PRESENT" if timestamp else "NOT_OBSERVED",
                thumbnail_path=thumbnail, thumbnail_state=thumbnail_status,
            ))
    return MultiSourceRetrievalResult(
        query=texts[0] if len(texts) == 1 else "\n".join(texts),
        manifest_digest=manifest.manifest_digest, generation_id=spec.generation_id,
        space_id=spec.space_id, candidates=tuple(candidates),
    )


__all__ = ["MultiSourceRetrievalCandidate", "MultiSourceRetrievalResult", "retrieve_multi_source"]
