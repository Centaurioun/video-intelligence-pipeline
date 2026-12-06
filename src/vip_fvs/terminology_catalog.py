"""Small deterministic terminology suggestions; exploratory, pending SME review."""
from __future__ import annotations

from dataclasses import dataclass

from .query_modality import normalize_lookup_text

CATALOG_VERSION = "builtin-exploratory-v1"
_MAX_TERMS = 4


@dataclass(frozen=True)
class TermMatch:
    canonical_term: str
    matched_surface: str
    provenance: str = "BUILTIN_EXPLORATORY"


@dataclass(frozen=True)
class TerminologyCatalogResult:
    original_query: str
    catalog_version: str
    canonical_terms: tuple[str, ...]
    matches: tuple[TermMatch, ...]
    ambiguous: bool
    review_state: str = "PENDING_BALLET_SME_REVIEW"


# Explicit variants only: suffix handling is deliberately finite and never stems
# arbitrary Turkish text. Vocabulary is useful for plumbing tests, not validated.
_RAW_ALIASES: dict[str, str] = {
    "arabesque": "arabesque", "arabesk": "arabesque", "arabes": "arabesque",
    "attitude": "attitude", "atitüd": "attitude", "attitü": "attitude",
    "plié": "plié", "plie": "plié", "pile": "plié", "pliye": "plié",
    "tendu": "tendu", "tendo": "tendu", "dégagé": "dégagé", "degage": "dégagé",
    "degaje": "dégagé", "développé": "développé", "developpe": "développé",
    "pirouette": "pirouette", "piruet": "pirouette", "relevé": "relevé",
    "releve": "relevé", "röleve": "relevé",
}
_ALIASES = {normalize_lookup_text(alias): term for alias, term in _RAW_ALIASES.items()}
_TOKEN_SUFFIXES = ("ler", "lar", "leri", "ları", "nin", "nın", "de", "da", "den", "dan")
_PHRASE_CONTEXT = {"yapıyor", "yapiyor", "yapan", "yapmak", "poz", "position",
                   "dancer", "dancing", "dansçı", "danscisi", "dansçıların",
                   "performs", "performing", "pose", "turning"}


def _lookup_token(token: str) -> str | None:
    key = normalize_lookup_text(token)
    canonical = _ALIASES.get(key)
    if canonical:
        return canonical
    for suffix in _TOKEN_SUFFIXES:
        if key.endswith(suffix) and len(key) - len(suffix) >= 4:
            return _ALIASES.get(key[:-len(suffix)])
    return None


def resolve_terms(query: str) -> TerminologyCatalogResult:
    if not isinstance(query, str):
        raise TypeError("query must be str")
    tokens = query.split()
    # A term inside arbitrary prose is not enough to justify query expansion.
    # Multiword expansion is limited to explicit descriptive contexts.
    context_keys = {normalize_lookup_text(item.strip(".,;:!?()[]{}\"'“”‘’")) for item in tokens}
    allow_phrase = len(tokens) == 1 or bool(context_keys & _PHRASE_CONTEXT)
    matches: list[TermMatch] = []
    seen: set[str] = set()
    for token in tokens if allow_phrase else ():
        # Punctuation is a boundary, not part of the controlled dictionary key.
        surface = token.strip(".,;:!?()[]{}\"'“”‘’")
        if not surface:
            continue
        canonical = _lookup_token(surface)
        if canonical and canonical not in seen:
            matches.append(TermMatch(canonical, surface))
            seen.add(canonical)
            if len(matches) == _MAX_TERMS:
                break
    ambiguous = normalize_lookup_text(query).strip(".,;:!?()[]{}\"'") == "arabesk"
    return TerminologyCatalogResult(query, CATALOG_VERSION,
                                    tuple(item.canonical_term for item in matches),
                                    tuple(matches), ambiguous)


__all__ = ["CATALOG_VERSION", "TermMatch", "TerminologyCatalogResult", "resolve_terms"]
