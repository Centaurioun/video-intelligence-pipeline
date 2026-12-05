"""Domain profile and multi-label ontology loader for the Dataset Workbench."""
from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping

from eg2_research.contracts import ConceptSpec
from gate1.canonical_json import sha256_digest

_VALID_SCOPES: frozenset[str] = frozenset(
    {"FT1_STATIC_IMAGE", "FT1_CONTROL", "FT2_DYNAMIC_VIDEO"}
)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _default_ballet_ontology_path() -> Path:
    return (
        _repo_root()
        / "docs"
        / "research"
        / "eg2-multimodal-research-2026-12-04"
        / "ballet_concept_ontology_v2.json"
    )


def _default_ballet_rules_path() -> Path:
    return Path(__file__).resolve().parent / "profiles" / "ballet_v2_rules.json"


@dataclass(frozen=True)
class DomainProfile:
    """Configurable performing-arts domain ontology, cue schema, and rule predicates."""

    profile_id: str
    profile_version: str
    profile_sha256: str
    concepts: tuple[ConceptSpec, ...]
    concept_scopes: Mapping[str, str]
    anatomical_cue_schema: Mapping[str, Any]
    rule_definitions: tuple[Mapping[str, Any], ...]
    still_frame_sufficient_by_concept: Mapping[str, bool] = field(
        default_factory=lambda: MappingProxyType({})
    )

    def __post_init__(self) -> None:
        if not self.profile_id:
            raise ValueError("profile_id must be non-empty")
        if not self.profile_version:
            raise ValueError("profile_version must be non-empty")
        if len(self.profile_sha256) != 64:
            raise ValueError("profile_sha256 must be a 64-char hex digest")
        if not self.still_frame_sufficient_by_concept:
            inferred = {
                c.concept_id: (self.concept_scopes.get(c.concept_id) != "FT2_DYNAMIC_VIDEO")
                for c in self.concepts
            }
            object.__setattr__(
                self, "still_frame_sufficient_by_concept", MappingProxyType(inferred)
            )

    def still_frame_concepts(self, scope: str | None = None) -> tuple[str, ...]:
        """Return concept IDs eligible for single-still-frame judgment."""
        if scope is not None and scope not in _VALID_SCOPES:
            raise ValueError(f"INVALID_EXPERIMENT_SCOPE:{scope!r}")
        out: list[str] = []
        for concept in self.concepts:
            cid = concept.concept_id
            c_scope = self.concept_scopes.get(cid, "")
            if not self.still_frame_sufficient_by_concept.get(cid, False):
                continue
            if c_scope == "FT2_DYNAMIC_VIDEO":
                continue
            if scope is not None and c_scope != scope:
                continue
            out.append(cid)
        return tuple(out)

    def concept_by_id(self, concept_id: str) -> ConceptSpec:
        for concept in self.concepts:
            if concept.concept_id == concept_id:
                return concept
        raise KeyError(f"UNKNOWN_CONCEPT_ID:{concept_id}")


def _build_profile_from_payload(
    *,
    profile_id: str,
    profile_version: str,
    raw_concepts: list[Mapping[str, Any]],
    anatomical_cue_schema: Mapping[str, Any],
    rule_definitions: list[Mapping[str, Any]],
) -> DomainProfile:
    if not raw_concepts:
        raise ValueError("DOMAIN_PROFILE_EMPTY_CONCEPTS")

    concepts: list[ConceptSpec] = []
    scopes: dict[str, str] = {}
    still_flags: dict[str, bool] = {}
    seen_ids: set[str] = set()

    for item in raw_concepts:
        cid = str(item["concept_id"])
        if cid in seen_ids:
            raise ValueError(f"DUPLICATE_CONCEPT_ID:{cid}")
        seen_ids.add(cid)

        scope = str(item.get("experiment_scope", "FT1_STATIC_IMAGE"))
        if scope not in _VALID_SCOPES:
            raise ValueError(f"INVALID_EXPERIMENT_SCOPE:{cid}:{scope!r}")

        still_flag = bool(item.get("still_frame_sufficient", scope != "FT2_DYNAMIC_VIDEO"))
        if scope == "FT2_DYNAMIC_VIDEO" and still_flag:
            raise ValueError(f"FT2_CONCEPT_CANNOT_BE_STILL_SUFFICIENT:{cid}")

        spec = ConceptSpec(
            concept_id=cid,
            canonical_fr=str(item["canonical_fr"]),
            family=item["family"],
            en_description=str(item["en_description"]),
            tr_aliases=tuple(str(x) for x in item.get("tr_aliases", ())),
            required_visible_evidence=str(item["required_visible_evidence"]),
            hard_negatives=tuple(str(x) for x in item.get("hard_negatives", ())),
        )
        concepts.append(spec)
        scopes[cid] = scope
        still_flags[cid] = still_flag

    canonical_payload = {
        "profile_id": profile_id,
        "profile_version": profile_version,
        "concepts": [
            {
                "concept_id": c.concept_id,
                "canonical_fr": c.canonical_fr,
                "family": c.family,
                "en_description": c.en_description,
                "tr_aliases": list(c.tr_aliases),
                "required_visible_evidence": c.required_visible_evidence,
                "hard_negatives": list(c.hard_negatives),
                "experiment_scope": scopes[c.concept_id],
                "still_frame_sufficient": still_flags[c.concept_id],
            }
            for c in concepts
        ],
        "anatomical_cue_schema": dict(anatomical_cue_schema),
        "rule_definitions": [dict(r) for r in rule_definitions],
    }
    profile_sha256 = sha256_digest(canonical_payload)

    return DomainProfile(
        profile_id=profile_id,
        profile_version=profile_version,
        profile_sha256=profile_sha256,
        concepts=tuple(concepts),
        concept_scopes=MappingProxyType(scopes),
        anatomical_cue_schema=MappingProxyType(dict(anatomical_cue_schema)),
        rule_definitions=tuple(MappingProxyType(dict(r)) for r in rule_definitions),
        still_frame_sufficient_by_concept=MappingProxyType(still_flags),
    )


def load_domain_profile(path_or_id: str | Path) -> DomainProfile:
    """Load the built-in 'ballet_v2' profile or a custom JSON domain profile."""
    if isinstance(path_or_id, str) and path_or_id == "ballet_v2":
        ontology_path = _default_ballet_ontology_path()
        rules_path = _default_ballet_rules_path()
        ontology = json.loads(ontology_path.read_text(encoding="utf-8"))
        rules_doc = json.loads(rules_path.read_text(encoding="utf-8"))
        return _build_profile_from_payload(
            profile_id="ballet_v2",
            profile_version=str(ontology.get("schema_version", 2)),
            raw_concepts=ontology["concepts"],
            anatomical_cue_schema=rules_doc.get("anatomical_cue_schema", {}),
            rule_definitions=rules_doc.get("rule_definitions", []),
        )

    profile_path = Path(path_or_id)
    if not profile_path.exists() or not profile_path.is_file():
        raise FileNotFoundError(f"DOMAIN_PROFILE_NOT_FOUND:{path_or_id}")
    data = json.loads(profile_path.read_text(encoding="utf-8"))
    if not isinstance(data, Mapping):
        raise ValueError("DOMAIN_PROFILE_MUST_BE_JSON_OBJECT")
    profile_id = str(data["profile_id"])
    profile_version = str(data.get("profile_version", "1"))
    return _build_profile_from_payload(
        profile_id=profile_id,
        profile_version=profile_version,
        raw_concepts=list(data["concepts"]),
        anatomical_cue_schema=dict(data.get("anatomical_cue_schema", {})),
        rule_definitions=list(data.get("rule_definitions", [])),
    )


__all__ = ["DomainProfile", "load_domain_profile"]
