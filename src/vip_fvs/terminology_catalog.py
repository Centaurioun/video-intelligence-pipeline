"""Bounded multilingual terminology suggestions from a pinned exploratory ontology."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

from .query_modality import normalize_lookup_text

_DATA = json.loads(Path(__file__).with_name("data").joinpath(
    "ballet_terminology_v1.json").read_text(encoding="utf-8"))
CATALOG_VERSION = _DATA["catalog_version"]
CATALOG_STATUS = _DATA["expert_validation_status"]
_SOURCE_COMMIT = _DATA["source"]["research_commit"]
_MAX_CONCEPTS = 4
_MAX_VARIANTS = 4
OUTER_PUNCTUATION = ".,;:!?()[]{}\"'`’‘“”"
_TURKISH_SUFFIXES = (
    "ler", "lar", "leri", "ları", "nin", "nın", "den", "dan", "ten", "tan",
    "ye", "ya", "yi", "yu", "le", "la", "de", "da", "i", "e", "a",
)


@dataclass(frozen=True)
class TermMatch:
    concept_id: str
    canonical_term: str
    matched_surface: str
    provenance: str
    ambiguous: bool = False
    ambiguity_notes: str | None = None
    hard_negatives: tuple[str, ...] = ()


@dataclass(frozen=True)
class TerminologyCatalogResult:
    original_query: str
    catalog_version: str
    canonical_terms: tuple[str, ...]
    matches: tuple[TermMatch, ...]
    ambiguous: bool
    query_variants: tuple[str, ...]
    variant_provenance: tuple[tuple[str, str], ...]
    review_state: str = CATALOG_STATUS
    ambiguity_warnings: tuple[str, ...] = ()


_CONCEPTS = tuple(_DATA["concepts"])
_LEGACY_ATTITUDE = {
    "concept_id": "legacy_attitude",
    "canonical_fr": "attitude",
    "en_description": "",
    "tr_aliases": [],
    "aliases": ["attitude", "atitüd", "atitud"],
    "ambiguous_aliases": [],
    "ambiguity_notes": None,
    "hard_negatives": [],
}
_LEGACY_ATTITUDE_ALIASES = {
    normalize_lookup_text(alias) for alias in _LEGACY_ATTITUDE["aliases"]
}
_BY_ID = MappingProxyType({item["concept_id"]: item for item in (*_CONCEPTS, _LEGACY_ATTITUDE)})
_ALIAS_INDEX_MUTABLE: dict[str, list[dict[str, object]]] = {}
for _concept in _CONCEPTS:
    for _alias in dict.fromkeys([_concept["canonical_fr"], *_concept.get("aliases", [])]):
        _normalized_alias = normalize_lookup_text(_alias)
        if (_concept["concept_id"] == "attitude_derriere"
                and _normalized_alias in _LEGACY_ATTITUDE_ALIASES):
            continue
        _ALIAS_INDEX_MUTABLE.setdefault(_normalized_alias, []).append(_concept)
for _alias in _LEGACY_ATTITUDE_ALIASES:
    _ALIAS_INDEX_MUTABLE.setdefault(_alias, []).append(_LEGACY_ATTITUDE)
_ALIAS_INDEX = MappingProxyType({key: tuple(value) for key, value in _ALIAS_INDEX_MUTABLE.items()})
_MAX_ALIAS_TOKENS = max(len(alias.split()) for alias in _ALIAS_INDEX)


def strip_outer_punctuation(text: str) -> str:
    return text.strip(OUTER_PUNCTUATION)


def _tokens(query: str) -> tuple[list[str], list[str]]:
    raw_tokens = query.split()
    normalized_tokens: list[str] = []
    surface_tokens: list[str] = []
    for raw in raw_tokens:
        surface = strip_outer_punctuation(raw)
        key = normalize_lookup_text(surface)
        if surface and key:
            surface_tokens.append(surface)
            normalized_tokens.append(key)
    return normalized_tokens, surface_tokens


def _match_at(normalized_tokens: list[str], surface_tokens: list[str], start: int
              ) -> tuple[int, str, str, tuple[dict[str, object], ...]] | None:
    for size in range(min(_MAX_ALIAS_TOKENS, len(normalized_tokens) - start), 0, -1):
        phrase_tokens = normalized_tokens[start:start + size]
        surface = " ".join(surface_tokens[start:start + size])
        options = [" ".join(phrase_tokens)]
        last = phrase_tokens[-1]
        for suffix in _TURKISH_SUFFIXES:
            if len(last) > len(suffix) + 3 and last.endswith(suffix):
                options.append(" ".join((*phrase_tokens[:-1], last[:-len(suffix)])))
        unique_options = dict.fromkeys(options)
        for alias in unique_options:
            concepts = _ALIAS_INDEX.get(alias, ())
            if concepts:
                return size, alias, surface, concepts
    return None


def resolve_terms(query: str) -> TerminologyCatalogResult:
    if type(query) is not str:
        raise TypeError("query must be str")
    cleaned = " ".join(query.split())
    normalized_tokens, surface_tokens = _tokens(cleaned)
    found: dict[str, TermMatch] = {}
    position = 0
    while position < len(normalized_tokens):
        match = _match_at(normalized_tokens, surface_tokens, position)
        if match is None:
            position += 1
            continue
        consumed, alias, surface, concepts = match
        for concept in concepts:
            concept_id = concept["concept_id"]
            ambiguous_aliases = {normalize_lookup_text(item)
                                 for item in concept.get("ambiguous_aliases", [])}
            is_ambiguous = alias in ambiguous_aliases
            prior = found.get(concept_id)
            if prior is not None:
                if is_ambiguous and not prior.ambiguous:
                    found[concept_id] = TermMatch(
                        concept_id=prior.concept_id,
                        canonical_term=prior.canonical_term,
                        matched_surface=surface,
                        provenance=prior.provenance,
                        ambiguous=True,
                        ambiguity_notes=concept.get("ambiguity_notes"),
                        hard_negatives=prior.hard_negatives,
                    )
                continue
            if len(found) >= _MAX_CONCEPTS:
                continue
            found[concept_id] = TermMatch(
                concept_id=concept_id,
                canonical_term=concept["canonical_fr"],
                matched_surface=surface,
                provenance=("legacy-product-contract:VIP07-P0" if concept_id == "legacy_attitude"
                            else f"pinned-ontology:{_SOURCE_COMMIT}"),
                ambiguous=is_ambiguous,
                ambiguity_notes=concept.get("ambiguity_notes") if is_ambiguous else None,
                hard_negatives=tuple(concept.get("hard_negatives", ())),
            )
        position += consumed

    matches = tuple(found.values())
    is_ambiguous = any(item.ambiguous for item in matches)
    canonical_terms = tuple(item.canonical_term for item in matches)
    variants: list[tuple[str, str]] = []

    def push(value: str, role: str) -> None:
        cleaned_value = " ".join(value.split())
        if (cleaned_value and all(existing != cleaned_value for existing, _ in variants)
                and len(variants) < _MAX_VARIANTS):
            variants.append((cleaned_value, role))

    push(query, "original")
    if matches and not is_ambiguous:
        concepts = [_BY_ID[item.concept_id] for item in matches]
        push(" ".join(item["canonical_fr"] for item in concepts), "canonical_fr")
        push("; ".join(item["en_description"] for item in concepts), "en_visual")
        tr_terms = [item.get("tr_aliases", []) for item in concepts]
        push(" ".join(aliases[0] for aliases in tr_terms if aliases), "tr_alias")

    warnings = tuple(
        f"AMBIGUOUS_TERM:{item.matched_surface}->{item.canonical_term}"
        for item in matches if item.ambiguous
    )
    return TerminologyCatalogResult(
        original_query=query,
        catalog_version=CATALOG_VERSION,
        canonical_terms=canonical_terms,
        matches=matches,
        ambiguous=is_ambiguous,
        query_variants=tuple(text for text, _ in variants),
        variant_provenance=tuple(variants),
        ambiguity_warnings=warnings,
    )


__all__ = [
    "CATALOG_STATUS",
    "CATALOG_VERSION",
    "OUTER_PUNCTUATION",
    "TermMatch",
    "TerminologyCatalogResult",
    "resolve_terms",
    "strip_outer_punctuation",
]
