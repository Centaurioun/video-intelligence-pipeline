"""Domain profile and multi-label ontology loader for the Dataset Workbench."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3
from types import MappingProxyType
from typing import Any, Mapping

from eg2_research.contracts import ConceptSpec
from gate1.canonical_json import sha256_digest

_VALID_SCOPES: frozenset[str] = frozenset(
    {"FT1_STATIC_IMAGE", "FT1_CONTROL", "FT2_DYNAMIC_VIDEO"}
)
_SAFE_PROFILE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$", re.ASCII)
_VALID_RULE_PREDICATE_KEYS: frozenset[str] = frozenset(
    {"equals", "not_equals", "in", "contains"}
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


def _is_non_str_sequence(value: Any) -> bool:
    return isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray))


def _validate_rule_condition(cond: Any, *, rule_id: str) -> None:
    if not isinstance(cond, Mapping):
        raise ValueError(f"INVALID_RULE_DEFINITION:{rule_id}: condition must be an object")
    field_name = cond.get("field")
    if not isinstance(field_name, str) or not field_name.strip():
        raise ValueError(f"INVALID_RULE_DEFINITION:{rule_id}: condition field must be non-empty str")
    if not any(k in cond for k in _VALID_RULE_PREDICATE_KEYS):
        raise ValueError(
            f"INVALID_RULE_DEFINITION:{rule_id}: condition requires one of {sorted(_VALID_RULE_PREDICATE_KEYS)}"
        )
    if "in" in cond and not _is_non_str_sequence(cond["in"]):
        raise ValueError(f"INVALID_RULE_DEFINITION:{rule_id}: 'in' predicate must be a sequence")


def validate_profile_payload(payload: Mapping[str, Any]) -> DomainProfile:
    """Validate a generic performing-arts JSON profile payload and build DomainProfile."""
    if not isinstance(payload, Mapping):
        raise ValueError("DOMAIN_PROFILE_MUST_BE_JSON_OBJECT")

    raw_pid = payload.get("profile_id")
    if not isinstance(raw_pid, str) or not _SAFE_PROFILE_ID_RE.fullmatch(raw_pid):
        raise ValueError(f"INVALID_PROFILE_ID:{raw_pid!r}")
    profile_id = raw_pid

    if "profile_version" in payload:
        raw_ver = payload["profile_version"]
        if isinstance(raw_ver, bool) or raw_ver is None:
            raise ValueError(f"INVALID_PROFILE_VERSION:{raw_ver!r}")
        if isinstance(raw_ver, str):
            profile_version = raw_ver.strip()
            if not profile_version:
                raise ValueError("INVALID_PROFILE_VERSION: empty string")
        elif isinstance(raw_ver, (int, float)):
            profile_version = str(raw_ver)
        else:
            raise ValueError(f"INVALID_PROFILE_VERSION:{raw_ver!r}")
    elif "schema_version" in payload:
        raw_ver = payload["schema_version"]
        if isinstance(raw_ver, bool) or raw_ver is None or not str(raw_ver).strip():
            raise ValueError(f"INVALID_PROFILE_VERSION:{raw_ver!r}")
        profile_version = str(raw_ver).strip()
    else:
        profile_version = "1"

    raw_concepts = payload.get("concepts")
    if not _is_non_str_sequence(raw_concepts):
        raise ValueError("INVALID_PROFILE_CONCEPTS: concepts must be a non-empty list")
    concept_list = list(raw_concepts)
    if not concept_list:
        raise ValueError("DOMAIN_PROFILE_EMPTY_CONCEPTS")

    normalized_concepts: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for idx, item in enumerate(concept_list):
        if not isinstance(item, Mapping):
            raise ValueError(f"INVALID_CONCEPT_ITEM:{idx}: concept must be an object")
        for req_key in (
            "concept_id",
            "canonical_fr",
            "family",
            "en_description",
            "required_visible_evidence",
        ):
            val = item.get(req_key)
            if not isinstance(val, str) or not val.strip():
                raise ValueError(f"INVALID_CONCEPT_FIELD:{idx}:{req_key}")
        cid = str(item["concept_id"])
        if cid in seen_ids:
            raise ValueError(f"DUPLICATE_CONCEPT_ID:{cid}")
        seen_ids.add(cid)

        for list_key in ("tr_aliases", "hard_negatives"):
            if list_key in item:
                seq = item[list_key]
                if not _is_non_str_sequence(seq):
                    raise ValueError(f"INVALID_CONCEPT_FIELD:{cid}:{list_key} must be a list")
                for elem in seq:
                    if not isinstance(elem, str) or not elem.strip():
                        raise ValueError(f"INVALID_CONCEPT_FIELD:{cid}:{list_key} entries must be non-empty str")

        if "still_frame_sufficient" in item and not isinstance(item["still_frame_sufficient"], bool):
            raise ValueError(f"INVALID_CONCEPT_FIELD:{cid}:still_frame_sufficient must be bool")

        normalized_concepts.append(dict(item))

    raw_cues = payload.get("anatomical_cue_schema", {})
    if not isinstance(raw_cues, Mapping):
        raise ValueError("INVALID_ANATOMICAL_CUE_SCHEMA: must be an object")
    clean_cues: dict[str, list[str]] = {}
    for cue_key, cue_values in raw_cues.items():
        if not isinstance(cue_key, str) or not cue_key.strip():
            raise ValueError(f"INVALID_ANATOMICAL_CUE_SCHEMA: invalid cue key {cue_key!r}")
        if not _is_non_str_sequence(cue_values) or len(cue_values) == 0:
            raise ValueError(
                f"INVALID_ANATOMICAL_CUE_SCHEMA: cue {cue_key!r} must have a non-empty list of values"
            )
        clean_vals: list[str] = []
        for cv in cue_values:
            if not isinstance(cv, str) or not cv.strip():
                raise ValueError(
                    f"INVALID_ANATOMICAL_CUE_SCHEMA: cue {cue_key!r} contains invalid option {cv!r}"
                )
            clean_vals.append(cv)
        clean_cues[cue_key] = clean_vals

    raw_rules = payload.get("rule_definitions", [])
    if not _is_non_str_sequence(raw_rules):
        raise ValueError("INVALID_RULE_DEFINITIONS: rule_definitions must be a list")
    clean_rules: list[dict[str, Any]] = []
    seen_rule_ids: set[str] = set()
    for idx, rule in enumerate(raw_rules):
        if not isinstance(rule, Mapping):
            raise ValueError(f"INVALID_RULE_DEFINITION:{idx}: rule must be an object")
        rule_id = rule.get("rule_id")
        if not isinstance(rule_id, str) or not rule_id.strip():
            raise ValueError(f"INVALID_RULE_DEFINITION:{idx}: rule_id must be non-empty str")
        if rule_id in seen_rule_ids:
            raise ValueError(f"DUPLICATE_RULE_ID:{rule_id}")
        seen_rule_ids.add(rule_id)

        rule_cid = rule.get("concept_id")
        if not isinstance(rule_cid, str) or not rule_cid.strip():
            raise ValueError(f"INVALID_RULE_DEFINITION:{rule_id}: concept_id must be non-empty str")
        if rule_cid not in seen_ids:
            raise ValueError(f"UNKNOWN_RULE_CONCEPT_ID:{rule_cid}")

        outcome = rule.get("outcome")
        if not isinstance(outcome, str) or not outcome.strip():
            raise ValueError(f"INVALID_RULE_DEFINITION:{rule_id}: outcome must be non-empty str")

        has_cond = False
        if "when" in rule:
            _validate_rule_condition(rule["when"], rule_id=rule_id)
            has_cond = True
        for multi_key in ("when_any", "when_all"):
            if multi_key in rule:
                seq = rule[multi_key]
                if not _is_non_str_sequence(seq) or len(seq) == 0:
                    raise ValueError(
                        f"INVALID_RULE_DEFINITION:{rule_id}: {multi_key} must be a non-empty list"
                    )
                for sub in seq:
                    _validate_rule_condition(sub, rule_id=rule_id)
                has_cond = True
        if not has_cond:
            raise ValueError(
                f"INVALID_RULE_DEFINITION:{rule_id}: requires 'when', 'when_any', or 'when_all'"
            )
        clean_rules.append(dict(rule))

    return _build_profile_from_payload(
        profile_id=profile_id,
        profile_version=profile_version,
        raw_concepts=normalized_concepts,
        anatomical_cue_schema=clean_cues,
        rule_definitions=clean_rules,
    )


def _serialize_profile_json(profile: DomainProfile) -> str:
    payload = {
        "profile_id": profile.profile_id,
        "profile_version": profile.profile_version,
        "profile_sha256": profile.profile_sha256,
        "concepts": [
            {
                "concept_id": c.concept_id,
                "canonical_fr": c.canonical_fr,
                "family": c.family,
                "en_description": c.en_description,
                "tr_aliases": list(c.tr_aliases),
                "required_visible_evidence": c.required_visible_evidence,
                "hard_negatives": list(c.hard_negatives),
                "experiment_scope": profile.concept_scopes.get(c.concept_id, "FT1_STATIC_IMAGE"),
                "still_frame_sufficient": bool(
                    profile.still_frame_sufficient_by_concept.get(c.concept_id, False)
                ),
            }
            for c in profile.concepts
        ],
        "anatomical_cue_schema": {
            str(k): list(v) if isinstance(v, (list, tuple)) else v
            for k, v in profile.anatomical_cue_schema.items()
        },
        "rule_definitions": [dict(r) for r in profile.rule_definitions],
    }
    return json.dumps(payload, sort_keys=True, ensure_ascii=False)


def load_domain_profile(path_or_id: str | Path) -> DomainProfile:
    """Load the built-in 'ballet_v2' profile or a custom JSON domain profile."""
    if isinstance(path_or_id, str) and path_or_id == "ballet_v2":
        ontology_path = _default_ballet_ontology_path()
        rules_path = _default_ballet_rules_path()
        ontology = json.loads(ontology_path.read_text(encoding="utf-8"))
        rules_doc = json.loads(rules_path.read_text(encoding="utf-8"))
        return validate_profile_payload(
            {
                "profile_id": "ballet_v2",
                "profile_version": str(ontology.get("schema_version", 2)),
                "concepts": ontology["concepts"],
                "anatomical_cue_schema": rules_doc.get("anatomical_cue_schema", {}),
                "rule_definitions": rules_doc.get("rule_definitions", []),
            }
        )

    profile_path = Path(path_or_id)
    if not profile_path.exists() or not profile_path.is_file():
        raise FileNotFoundError(f"DOMAIN_PROFILE_NOT_FOUND:{path_or_id}")
    data = json.loads(profile_path.read_text(encoding="utf-8"))
    return validate_profile_payload(data)


def register_domain_profile(
    db: sqlite3.Connection,
    path_or_payload: str | Path | Mapping[str, Any] | DomainProfile,
) -> DomainProfile:
    """Validate/load a performing-arts domain profile and persist it into domain_profiles."""
    if isinstance(path_or_payload, DomainProfile):
        profile = path_or_payload
    elif isinstance(path_or_payload, Mapping):
        profile = validate_profile_payload(path_or_payload)
    elif isinstance(path_or_payload, (str, Path)):
        profile = load_domain_profile(path_or_payload)
    else:
        raise TypeError("path_or_payload must be DomainProfile, Mapping, str, or Path")

    profile_json = _serialize_profile_json(profile)
    now_iso = datetime.now(timezone.utc).isoformat()
    savepoint_name = "wb_register_profile"
    outer_tx = db.in_transaction
    db.execute(f"SAVEPOINT {savepoint_name}")
    try:
        db.execute(
            """
            INSERT INTO domain_profiles (
                profile_id, profile_version, profile_sha256, profile_json, created_at
            ) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(profile_id) DO UPDATE SET
                profile_version = excluded.profile_version,
                profile_sha256 = excluded.profile_sha256,
                profile_json = excluded.profile_json,
                created_at = excluded.created_at
            """,
            (
                profile.profile_id,
                profile.profile_version,
                profile.profile_sha256,
                profile_json,
                now_iso,
            ),
        )
        db.execute(f"RELEASE SAVEPOINT {savepoint_name}")
        if not outer_tx:
            db.commit()
    except Exception:
        db.execute(f"ROLLBACK TO SAVEPOINT {savepoint_name}")
        db.execute(f"RELEASE SAVEPOINT {savepoint_name}")
        raise
    return profile


__all__ = [
    "DomainProfile",
    "load_domain_profile",
    "register_domain_profile",
    "validate_profile_payload",
]
