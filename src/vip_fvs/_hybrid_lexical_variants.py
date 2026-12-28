"""Bounded per-variant FTS5 lexical search and RRF fusion helpers."""
from __future__ import annotations

from dataclasses import dataclass

from .hybrid_retrieval import RRF_K, HybridUnavailable
from .lexical_sidecar import (
    LexicalHit,
    LexicalSearchResult,
    LexicalSidecar,
    LexicalSourceRecord,
    SidecarState,
)

_MAX_LEXICAL_VARIANTS = 5


@dataclass(frozen=True)
class _LexicalVariantSearchOptions:
    limit: int
    exact_terms: tuple[str, ...]
    exact_term_provenance: str | None
    expected_records: tuple[LexicalSourceRecord, ...]


def _lexical_query_variants(
    original_query: str,
    exact_terms: tuple[str, ...],
) -> tuple[str, ...]:
    deduped = dict.fromkeys(
        term.strip() for term in (original_query, *exact_terms) if term.strip()
    )
    return tuple(deduped)[:_MAX_LEXICAL_VARIANTS]


def _run_single_lexical_variant(
    sidecar: LexicalSidecar,
    variant: str,
    options: _LexicalVariantSearchOptions,
) -> tuple[LexicalHit, ...]:
    result = sidecar.search(
        variant,
        limit=options.limit,
        exact_terms=options.exact_terms,
        exact_term_provenance=options.exact_term_provenance,
        expected_metadata_snapshot_id=sidecar.metadata_snapshot_id,
        expected_records=options.expected_records,
    )
    if result.state is SidecarState.UNAVAILABLE:
        raise HybridUnavailable(result.error_code or "LEXICAL_SIDECAR_UNAVAILABLE")
    return result.hits if result.state is SidecarState.AVAILABLE else ()


def _collect_lexical_variant_hits(
    sidecar: LexicalSidecar,
    variants: tuple[str, ...],
    options: _LexicalVariantSearchOptions,
) -> list[LexicalHit]:
    hits: list[LexicalHit] = []
    for variant in variants:
        hits.extend(_run_single_lexical_variant(sidecar, variant, options))
    return hits


def _rrf_score(hits: list[LexicalHit]) -> float:
    return sum(1.0 / (RRF_K + hit.rank) for hit in hits)


def _merged_exact_term_matches(hits: list[LexicalHit]) -> tuple[str, ...]:
    merged: list[str] = []
    for hit in hits:
        merged.extend(hit.exact_term_matches)
    return tuple(dict.fromkeys(merged))


def _first_exact_term_provenance(hits: list[LexicalHit]) -> str | None:
    for hit in hits:
        if hit.exact_term_provenance:
            return hit.exact_term_provenance
    return None


def _merge_fused_lexical_hit(hits: list[LexicalHit], rank: int) -> LexicalHit:
    best_hit = min(hits, key=lambda item: item.rank)
    matches = _merged_exact_term_matches(hits)
    provenance = _first_exact_term_provenance(hits) if matches else None
    return LexicalHit(
        point_key=best_hit.point_key,
        identity=best_hit.identity,
        metadata_snapshot_id=best_hit.metadata_snapshot_id,
        text=best_hit.text,
        provenance_ref=best_hit.provenance_ref,
        source_digest=best_hit.source_digest,
        rank=rank,
        query=best_hit.query,
        exact_term_matches=matches,
        exact_term_provenance=provenance,
    )


def _fuse_lexical_variant_hits(
    variant_hits: list[LexicalHit],
    limit: int,
) -> tuple[LexicalHit, ...]:
    grouped: dict[str, list[LexicalHit]] = {}
    for hit in variant_hits:
        grouped.setdefault(hit.point_key, []).append(hit)
    ordered = sorted(
        grouped.items(),
        key=lambda pair: (-_rrf_score(pair[1]), pair[0]),
    )[:limit]
    return tuple(
        _merge_fused_lexical_hit(items, rank)
        for rank, (_, items) in enumerate(ordered, 1)
    )


def _search_lexical_variants(
    sidecar: LexicalSidecar,
    original_query: str,
    options: _LexicalVariantSearchOptions,
) -> LexicalSearchResult:
    variants = _lexical_query_variants(original_query, options.exact_terms)
    variant_hits = _collect_lexical_variant_hits(sidecar, variants, options)
    fused_hits = _fuse_lexical_variant_hits(variant_hits, options.limit)
    state = SidecarState.AVAILABLE if fused_hits else SidecarState.EMPTY
    return LexicalSearchResult(
        state,
        sidecar.scope,
        sidecar.metadata_snapshot_id,
        original_query,
        fused_hits,
    )


__all__ = [
    "_LexicalVariantSearchOptions",
    "_fuse_lexical_variant_hits",
    "_lexical_query_variants",
    "_search_lexical_variants",
]
