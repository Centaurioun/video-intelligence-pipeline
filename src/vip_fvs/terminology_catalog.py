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
_BY_ID = MappingProxyType({item["concept_id"]: item for item in _CONCEPTS})
_ALIAS_INDEX_MUTABLE: dict[str, list[dict[str, object]]] = {}
for _concept in _CONCEPTS:
    for _alias in dict.fromkeys([_concept["canonical_fr"], *_concept.get("aliases", [])]):
        _ALIAS_INDEX_MUTABLE.setdefault(normalize_lookup_text(_alias), []).append(_concept)
_ALIAS_INDEX = MappingProxyType({key: tuple(value) for key, value in _ALIAS_INDEX_MUTABLE.items()})


def _tokens_and_grams(query: str) -> tuple[list[str], list[tuple[str, str]]]:
    raw_tokens = query.split()
    normalized_tokens: list[str] = []
    surface_tokens: list[str] = []
    for raw in raw_tokens:
        surface = raw.strip(".,;:!?()[]{}\"'`’‘“”")
        key = normalize_lookup_text(surface)
        if surface and key:
            surface_tokens.append(surface)
            normalized_tokens.append(key)
    grams: list[tuple[str, str]] = []
    # Two-token terms are checked before unigrams so a named concept is not
    # reduced to a less-specific token match.
    for index in range(len(normalized_tokens) - 1):
        grams.append((f"{normalized_tokens[index]} {normalized_tokens[index + 1]}",
                      f"{surface_tokens[index]} {surface_tokens[index + 1]}"))
    for key, surface in zip(normalized_tokens, surface_tokens):
        grams.append((key, surface))
        for suffix in _TURKISH_SUFFIXES:
            if len(key) > len(suffix) + 3 and key.endswith(suffix):
                grams.append((key[:-len(suffix)], surface))
        if "'" in key or "’" in key:
            grams.append((key.split("'")[0].split("’")[0], surface))
    return normalized_tokens, grams


def _variant(value: str, role: str) -> tuple[str, str]:
    return " ".join(value.split()), role


def resolve_terms(query: str) -> TerminologyCatalogResult:
    if type(query) is not str:
        raise TypeError("query must be str")
    cleaned = " ".join(query.split())
    normalized_query = normalize_lookup_text(cleaned)
    normalized_tokens, grams = _tokens_and_grams(cleaned)
    whole_aliases = _ALIAS_INDEX.get(normalized_query, ())
    found: dict[str, TermMatch] = {}
    matched_aliases: dict[str, str] = {}

    for alias, surface in grams:
        for concept in _ALIAS_INDEX.get(alias, ()):
            concept_id = concept["concept_id"]
            if concept_id in found:
                continue
            ambiguous_aliases = {normalize_lookup_text(item)
                                 for item in concept.get("ambiguous_aliases", [])}
            is_ambiguous = alias in ambiguous_aliases
            found[concept_id] = TermMatch(
                concept_id=concept_id,
                canonical_term=concept["canonical_fr"],
                matched_surface=surface,
                provenance=f"pinned-ontology:{_SOURCE_COMMIT}",
                ambiguous=is_ambiguous,
                ambiguity_notes=concept.get("ambiguity_notes") if is_ambiguous else None,
                hard_negatives=tuple(concept.get("hard_negatives", ())),
            )
            matched_aliases[concept_id] = alias
            if len(found) >= _MAX_CONCEPTS:
                break
        if len(found) >= _MAX_CONCEPTS:
            break

    # A phrase explicitly naming the Turkish music control disambiguates the
    # otherwise ambiguous bare word "arabesk" away from the ballet pose.
    if "arabesk_music" in found and "arabesque" in found:
        found.pop("arabesque", None)
        matched_aliases.pop("arabesque", None)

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


__all__ = ["CATALOG_VERSION", "CATALOG_STATUS", "TermMatch",
           "TerminologyCatalogResult", "resolve_terms"]
