"""FTS5 unicode61 multilingual gallery indexing and faceted search."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3
from types import MappingProxyType
from typing import Any, Mapping

from eg2_research.baselines import (
    BALLET_ALIAS_TABLE,
    _sanitize_fts5_query,
    expand_query_variants,
    normalize_lookup_text,
)
from eg2_research.contracts import SPLIT_NAMES, ConceptSpec

from dataset_workbench.profiles import DomainProfile

VALID_CONSENSUS_STATUSES: frozenset[str] = frozenset(
    {
        "AI_CONSENSUS_PROVISIONAL",
        "ESCALATED_PENDING_REVIEW",
        "HUMAN_AUDITED_SILVER",
        "UNKNOWN",
        "UNJUDGED",
    }
)

VALID_RIGHTS_FILTER_KEYS: frozenset[str] = frozenset(
    {
        "catalogue_eligible",
        "eval_eligible",
        "third_party_ai_processing_eligible",
        "training_eligible",
        "minors_excluded",
        "pii_redacted",
        "derived_artifact_cleared",
    }
)

_POSITIVE_AI_VOTES: frozenset[str] = frozenset({"present_strict", "present_broad_only"})
_POSITIVE_HUMAN_STATES: frozenset[str] = frozenset({"STRICT", "BROAD_ONLY"})
_BALLET_ALIAS_CONCEPT_IDS: frozenset[str] = frozenset(
    str(entry["concept_id"]) for entry in BALLET_ALIAS_TABLE.values()
)
_TURKISH_SUFFIXES: tuple[str, ...] = (
    "ten",
    "tan",
    "den",
    "dan",
    "ye",
    "ya",
    "yi",
    "yu",
    "le",
    "la",
    "i",
    "e",
    "a",
)


@dataclass(frozen=True)
class GalleryItem:
    """Single custody asset entry returned by gallery search."""

    asset_id: str
    original_filename: str
    thumb_relpath: str | None
    width: int
    height: int
    source_domain: str
    dup_cluster_id: str | None
    split_name: str | None
    consensus_status: str
    rights: Mapping[str, Any]
    tagged_concepts: tuple[str, ...]
    bm25_score: float | None = None


@dataclass(frozen=True)
class GalleryPage:
    """Paginated FTS5 + faceted gallery result."""

    items: tuple[GalleryItem, ...]
    total_count: int
    limit: int
    offset: int
    query: str
    normalized_query: str
    ambiguous_term_warnings: tuple[str, ...] = ()


def _modal_vote(votes: list[str]) -> str:
    valid_votes = [v for v in votes if v and v != "not_observed"]
    counts = Counter(valid_votes)
    if not counts:
        return "not_observed"
    ranked = counts.most_common()
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return "uncertain"
    return ranked[0][0]


def _extract_metadata_strings(value: Any) -> list[str]:
    out: list[str] = []
    if isinstance(value, str):
        cleaned = value.strip()
        if cleaned:
            out.append(cleaned)
    elif isinstance(value, Mapping):
        for k, v in value.items():
            if isinstance(k, str) and k.strip():
                out.append(k.strip())
            out.extend(_extract_metadata_strings(v))
    elif isinstance(value, (list, tuple)):
        for elem in value:
            out.extend(_extract_metadata_strings(elem))
    return out


def _build_profile_alias_lookup(
    profile: DomainProfile,
) -> tuple[dict[str, list[ConceptSpec]], dict[str, ConceptSpec]]:
    by_norm_key: dict[str, list[ConceptSpec]] = defaultdict(list)
    by_cid: dict[str, ConceptSpec] = {}
    for concept in profile.concepts:
        by_cid[concept.concept_id] = concept
        keys = [
            concept.concept_id,
            concept.concept_id.replace("_", " "),
            concept.canonical_fr,
            *concept.tr_aliases,
        ]
        for raw_key in keys:
            nk = normalize_lookup_text(raw_key)
            if nk and concept not in by_norm_key[nk]:
                by_norm_key[nk].append(concept)
    return by_norm_key, by_cid


def _ballet_aliases_for_concept_id(concept_id: str) -> list[str]:
    aliases: list[str] = []
    target_ids = {concept_id}
    if concept_id == "pointe_demi_pointe":
        target_ids.add("pointe")
    for norm_key, entry in BALLET_ALIAS_TABLE.items():
        if entry["concept_id"] in target_ids:
            aliases.append(norm_key)
            aliases.append(str(entry["canonical_fr"]))
            aliases.append(str(entry["tr_alias"]))
    return aliases


def _collect_asset_signals(
    db: sqlite3.Connection,
) -> tuple[
    dict[str, str],
    dict[str, tuple[str, ...]],
    dict[str, list[str]],
    dict[str, str | None],
]:
    """Compute per-asset consensus_status, tagged_concepts, extra search text, and latest split."""
    human_by_asset: dict[str, dict[str, str]] = defaultdict(dict)
    human_notes_by_asset: dict[str, list[str]] = defaultdict(list)
    for asset_id, concept_id, rel_state, notes in db.execute(
        """
        SELECT asset_id, concept_id, relevance_state, notes
        FROM human_adjudications
        ORDER BY created_at ASC, rowid ASC
        """
    ).fetchall():
        aid = str(asset_id)
        cid = str(concept_id)
        human_by_asset[aid][cid] = str(rel_state)
        if notes:
            human_notes_by_asset[aid].append(str(notes))

    ai_votes_by_asset: dict[str, dict[str, dict[str, list[str]]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(list))
    )
    ai_text_by_asset: dict[str, list[str]] = defaultdict(list)
    for asset_id, provider_family, concepts_json, evidence, camera_angle in db.execute(
        """
        SELECT o.asset_id, s.provider_family, o.concepts_json,
               o.brief_visual_evidence, o.camera_angle
        FROM ai_tile_observations o
        JOIN ai_review_sessions s ON o.session_id = s.session_id
        WHERE o.status = 'COMMITTED'
        ORDER BY s.created_at ASC, o.rowid ASC
        """
    ).fetchall():
        aid = str(asset_id)
        fam = str(provider_family)
        try:
            parsed = json.loads(str(concepts_json))
        except Exception:
            parsed = {}
        if isinstance(parsed, Mapping):
            for cid, vote in parsed.items():
                ai_votes_by_asset[aid][str(cid)][fam].append(str(vote))
        if evidence:
            ai_text_by_asset[aid].append(str(evidence))
        if camera_angle:
            ai_text_by_asset[aid].append(str(camera_angle))

    rule_conflicts_by_asset: dict[str, set[str]] = defaultdict(set)
    for asset_id, concept_id, rule_outcome in db.execute(
        """
        SELECT asset_id, concept_id, rule_outcome
        FROM rule_evaluations
        ORDER BY created_at ASC, rowid ASC
        """
    ).fetchall():
        if str(rule_outcome) in {"RULE_CONFLICT", "INDETERMINATE", "FAIL"}:
            rule_conflicts_by_asset[str(asset_id)].add(str(concept_id))

    splits_by_asset: dict[str, str | None] = {}
    latest_split = db.execute(
        """
        SELECT split_version
        FROM dataset_splits
        ORDER BY created_at DESC, rowid DESC
        LIMIT 1
        """
    ).fetchone()
    if latest_split is not None:
        for asset_id, split_name in db.execute(
            """
            SELECT asset_id, split_name
            FROM dataset_splits
            WHERE split_version = ?
            ORDER BY created_at ASC, rowid ASC
            """,
            (str(latest_split[0]),),
        ).fetchall():
            splits_by_asset[str(asset_id)] = str(split_name)

    asset_ids = [
        str(r[0]) for r in db.execute("SELECT asset_id FROM assets ORDER BY asset_id ASC").fetchall()
    ]
    status_by_asset: dict[str, str] = {}
    tagged_by_asset: dict[str, tuple[str, ...]] = {}
    extra_text_by_asset: dict[str, list[str]] = {}

    for aid in asset_ids:
        human_map = human_by_asset.get(aid, {})
        ai_map = ai_votes_by_asset.get(aid, {})
        rule_conflicts = rule_conflicts_by_asset.get(aid, set())

        all_cids = sorted(set(human_map) | set(ai_map) | rule_conflicts)
        if not all_cids:
            status_by_asset[aid] = "UNJUDGED"
            tagged_by_asset[aid] = ()
            extra_text_by_asset[aid] = []
            continue

        concept_states: list[str] = []
        positive_cids: list[str] = []
        for cid in all_cids:
            if cid in human_map:
                rel = human_map[cid]
                if rel in _POSITIVE_HUMAN_STATES:
                    positive_cids.append(cid)
                    concept_states.append("HUMAN_AUDITED_SILVER")
                elif rel == "IRRELEVANT":
                    concept_states.append("HUMAN_AUDITED_SILVER")
                elif rel == "UNKNOWN":
                    concept_states.append("UNKNOWN")
                else:
                    concept_states.append("UNJUDGED")
                continue

            fam_votes = ai_map.get(cid, {})
            if not fam_votes:
                if cid in rule_conflicts:
                    concept_states.append("ESCALATED_PENDING_REVIEW")
                else:
                    concept_states.append("UNJUDGED")
                continue

            fam_valid_votes: dict[str, list[str]] = {}
            for fam, votes in fam_votes.items():
                valid_votes = [v for v in votes if v and v != "not_observed"]
                if valid_votes:
                    fam_valid_votes[fam] = valid_votes

            if not fam_valid_votes:
                if cid in rule_conflicts:
                    concept_states.append("ESCALATED_PENDING_REVIEW")
                else:
                    concept_states.append("UNKNOWN")
                continue

            family_modals: dict[str, str] = {}
            within_unstable = False
            for fam, valid_votes in fam_valid_votes.items():
                counts = Counter(valid_votes)
                ranked = counts.most_common()
                is_tie = len(ranked) > 1 and ranked[0][1] == ranked[1][1]
                modal_share = ranked[0][1] / len(valid_votes)
                if is_tie or modal_share < 0.80:
                    within_unstable = True
                family_modals[fam] = "uncertain" if is_tie else ranked[0][0]

            if any(v in _POSITIVE_AI_VOTES for v in family_modals.values()):
                positive_cids.append(cid)

            if len(family_modals) >= 2:
                distinct_modals = set(family_modals.values())
                if len(distinct_modals) > 1 or within_unstable or cid in rule_conflicts:
                    concept_states.append("ESCALATED_PENDING_REVIEW")
                else:
                    unanimous_vote = next(iter(distinct_modals))
                    if unanimous_vote in {"uncertain", "not_visible_occluded", "not_observed"}:
                        concept_states.append("UNKNOWN")
                    else:
                        concept_states.append("AI_CONSENSUS_PROVISIONAL")
            else:
                single_vote = next(iter(family_modals.values()))
                if cid in rule_conflicts or within_unstable:
                    concept_states.append("ESCALATED_PENDING_REVIEW")
                elif single_vote in {"uncertain", "not_visible_occluded", "not_observed"}:
                    concept_states.append("UNKNOWN")
                else:
                    concept_states.append("ESCALATED_PENDING_REVIEW")

        if "ESCALATED_PENDING_REVIEW" in concept_states:
            asset_status = "ESCALATED_PENDING_REVIEW"
        elif "HUMAN_AUDITED_SILVER" in concept_states:
            asset_status = "HUMAN_AUDITED_SILVER"
        elif "AI_CONSENSUS_PROVISIONAL" in concept_states:
            asset_status = "AI_CONSENSUS_PROVISIONAL"
        elif "UNKNOWN" in concept_states:
            asset_status = "UNKNOWN"
        else:
            asset_status = "UNJUDGED"

        status_by_asset[aid] = asset_status
        tagged_by_asset[aid] = tuple(sorted(set(positive_cids)))
        extra_text_by_asset[aid] = [
            *human_notes_by_asset.get(aid, ()),
            *ai_text_by_asset.get(aid, ()),
        ]

    return status_by_asset, tagged_by_asset, extra_text_by_asset, splits_by_asset


def rebuild_fts_index(db: sqlite3.Connection, profile: DomainProfile) -> int:
    """Rebuild assets_fts using unicode61 + multilingual profile aliases + Turkish i-folding."""
    by_norm_key, by_cid = _build_profile_alias_lookup(profile)
    is_ballet = profile.profile_id == "ballet_v2" or bool(set(by_cid) & _BALLET_ALIAS_CONCEPT_IDS)
    _, tagged_by_asset, extra_text_by_asset, _ = _collect_asset_signals(db)

    rows = db.execute(
        """
        SELECT asset_id, original_filename, source_domain, source_id,
               group_id, performer_group_id, session_id, dup_cluster_id, metadata_json
        FROM assets
        ORDER BY asset_id ASC
        """
    ).fetchall()

    docs: list[tuple[str, str]] = []
    for row in rows:
        (
            asset_id,
            original_filename,
            source_domain,
            source_id,
            group_id,
            performer_group_id,
            session_id,
            dup_cluster_id,
            metadata_json,
        ) = row
        aid = str(asset_id)
        fname = str(original_filename)
        stem = Path(fname).stem

        parts: list[str] = [
            aid,
            stem,
            fname,
            str(source_domain),
            str(source_id),
            str(group_id),
            str(performer_group_id),
            str(session_id),
        ]
        if dup_cluster_id:
            parts.append(str(dup_cluster_id))

        try:
            meta = json.loads(str(metadata_json))
        except Exception:
            meta = {}
        parts.extend(_extract_metadata_strings(meta))
        parts.extend(extra_text_by_asset.get(aid, ()))

        # Collect concepts positively tagged on this asset OR named in its filename stem.
        asset_concepts: list[ConceptSpec] = []
        seen_cids: set[str] = set()
        for cid in tagged_by_asset.get(aid, ()):
            spec = by_cid.get(cid)
            if spec is not None and cid not in seen_cids:
                asset_concepts.append(spec)
                seen_cids.add(cid)

        norm_stem = normalize_lookup_text(stem.replace("_", " ").replace("-", " "))
        stem_tokens = [tok for tok in norm_stem.split() if tok]
        stem_candidates = list(stem_tokens)
        for i in range(len(stem_tokens) - 1):
            stem_candidates.append(f"{stem_tokens[i]} {stem_tokens[i + 1]}")
        for cand in stem_candidates:
            for spec in by_norm_key.get(cand, ()):
                if spec.concept_id not in seen_cids:
                    asset_concepts.append(spec)
                    seen_cids.add(spec.concept_id)

        for spec in asset_concepts:
            parts.append(spec.concept_id)
            parts.append(spec.canonical_fr)
            parts.extend(spec.tr_aliases)
            if is_ballet:
                parts.extend(_ballet_aliases_for_concept_id(spec.concept_id))

        raw_doc = " ".join(p for p in parts if p)
        folded_doc = normalize_lookup_text(raw_doc)
        searchable_text = f"{raw_doc} {folded_doc}".strip() if folded_doc != raw_doc else raw_doc
        docs.append((aid, searchable_text))

    savepoint_name = "wb_fts_rebuild"
    outer_tx = db.in_transaction
    db.execute(f"SAVEPOINT {savepoint_name}")
    try:
        db.execute("DELETE FROM assets_fts")
        db.executemany(
            "INSERT INTO assets_fts (asset_id, searchable_text) VALUES (?, ?)",
            docs,
        )
        db.execute(f"RELEASE SAVEPOINT {savepoint_name}")
        if not outer_tx:
            db.commit()
    except Exception:
        db.execute(f"ROLLBACK TO SAVEPOINT {savepoint_name}")
        db.execute(f"RELEASE SAVEPOINT {savepoint_name}")
        raise

    return len(docs)


def _quote_fts5_alias_phrases(term: str) -> list[str]:
    """Quote an alias term (possibly multi-word or slash-separated) as safe FTS5 phrases."""
    phrases: list[str] = []
    for segment in term.split("/"):
        cleaned = " ".join(segment.replace('"', "").replace("\x00", "").split()).strip()
        if cleaned and any(ch.isalnum() for ch in cleaned):
            phrases.append(f'"{cleaned}"')
    return phrases


def _build_fts5_match_expression(
    query: str,
    profile: DomainProfile,
) -> tuple[str, str, tuple[str, ...]]:
    cleaned = " ".join(query.split())
    normalized_query = normalize_lookup_text(cleaned)
    if not cleaned:
        return "", "", ()

    raw_sanitized = _sanitize_fts5_query(cleaned)
    norm_sanitized = _sanitize_fts5_query(normalized_query)
    if not raw_sanitized and not norm_sanitized:
        return "", normalized_query, ()

    by_norm_key, by_cid = _build_profile_alias_lookup(profile)
    is_ballet = profile.profile_id == "ballet_v2" or bool(set(by_cid) & _BALLET_ALIAS_CONCEPT_IDS)

    ambiguity_warnings: list[str] = []
    expanded_terms: list[str] = []

    if is_ballet:
        exp = expand_query_variants(cleaned, max_variants=4)
        ambiguity_warnings.extend(exp.ambiguity_warnings)
        for cid in exp.matched_concepts:
            mapped_cid = "pointe_demi_pointe" if cid == "pointe" and cid not in by_cid else cid
            spec = by_cid.get(mapped_cid)
            if spec is not None:
                expanded_terms.extend([spec.concept_id, spec.canonical_fr, *spec.tr_aliases])
            expanded_terms.extend(_ballet_aliases_for_concept_id(mapped_cid))

    # Generic domain-profile alias matching (works for any custom performing-arts JSON profile)
    raw_tokens = normalized_query.split()
    tokens = [tok.strip(".,;:!?()[]{}\"'`’‘“”") for tok in raw_tokens]
    tokens = [tok for tok in tokens if tok]
    candidate_grams: list[str] = []
    if normalized_query:
        candidate_grams.append(normalized_query)
    for i in range(len(tokens) - 1):
        candidate_grams.append(f"{tokens[i]} {tokens[i + 1]}")
    for tok in tokens:
        candidate_grams.append(tok)
        for suffix in _TURKISH_SUFFIXES:
            if len(tok) > len(suffix) + 3 and tok.endswith(suffix):
                candidate_grams.append(tok[: -len(suffix)])

    for gram in candidate_grams:
        for spec in by_norm_key.get(gram, ()):
            expanded_terms.extend([spec.concept_id, spec.canonical_fr, *spec.tr_aliases])

    # Assemble deduplicated quoted FTS5 OR clauses without touching non-alnum-only inputs
    quoted_tokens: list[str] = []
    seen_clauses: set[str] = set()
    for part_source in (raw_sanitized, norm_sanitized):
        if not part_source:
            continue
        for clause in part_source.split(" OR "):
            c = clause.strip()
            if c and c not in seen_clauses:
                seen_clauses.add(c)
                quoted_tokens.append(c)

    for term in expanded_terms:
        for variant in (term, normalize_lookup_text(term)):
            for phrase in _quote_fts5_alias_phrases(variant):
                if phrase not in seen_clauses:
                    seen_clauses.add(phrase)
                    quoted_tokens.append(phrase)

    return " OR ".join(quoted_tokens), normalized_query, tuple(dict.fromkeys(ambiguity_warnings))


def search_gallery(
    db: sqlite3.Connection,
    profile: DomainProfile,
    *,
    query: str = "",
    consensus_status: str | None = None,
    rights_filter: Mapping[str, bool] | None = None,
    dup_cluster_id: str | None = None,
    split: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> GalleryPage:
    """Search the local gallery using FTS5 unicode61 + multilingual aliases and facet filters."""
    if not isinstance(query, str):
        raise TypeError("query must be a str")
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError("limit must be a positive integer")
    if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
        raise ValueError("offset must be a non-negative integer")
    if consensus_status is not None and consensus_status not in VALID_CONSENSUS_STATUSES:
        raise ValueError(f"INVALID_CONSENSUS_STATUS:{consensus_status!r}")
    if split is not None and split not in SPLIT_NAMES:
        raise ValueError(f"INVALID_SPLIT_NAME:{split!r}")

    clean_rights_filter: dict[str, bool] = {}
    if rights_filter is not None:
        if not isinstance(rights_filter, Mapping):
            raise TypeError("rights_filter must be a Mapping or None")
        for key, val in rights_filter.items():
            if key not in VALID_RIGHTS_FILTER_KEYS:
                raise ValueError(f"INVALID_RIGHTS_FILTER_KEY:{key!r}")
            if not isinstance(val, bool):
                raise ValueError(f"RIGHTS_FILTER_VALUE_MUST_BE_BOOL:{key}")
            clean_rights_filter[key] = val

    fts_expr, normalized_query, warnings = _build_fts5_match_expression(query, profile)
    if query.strip() and not fts_expr:
        return GalleryPage(
            items=(),
            total_count=0,
            limit=limit,
            offset=offset,
            query=query,
            normalized_query=normalized_query,
            ambiguous_term_warnings=warnings,
        )

    status_by_asset, tagged_by_asset, _, splits_by_asset = _collect_asset_signals(db)

    where_clauses: list[str] = []
    params: list[Any] = []
    if dup_cluster_id is not None:
        where_clauses.append("a.dup_cluster_id = ?")
        params.append(dup_cluster_id)
    for rkey, rval in clean_rights_filter.items():
        where_clauses.append(f"COALESCE(r.{rkey}, 0) = ?")
        params.append(int(rval))

    if fts_expr:
        sql = (
            "SELECT a.asset_id, a.original_filename, a.thumb_relpath, a.width, a.height, "
            "a.source_domain, a.dup_cluster_id, "
            "r.catalogue_eligible, r.eval_eligible, r.third_party_ai_processing_eligible, "
            "r.training_eligible, r.minors_excluded, r.pii_redacted, r.derived_artifact_cleared, "
            "r.license_or_grant_ref, r.retention_deletion_ref, "
            "bm25(assets_fts) AS raw_bm25 "
            "FROM assets_fts "
            "JOIN assets a ON a.asset_id = assets_fts.asset_id "
            "LEFT JOIN asset_rights r ON a.asset_id = r.asset_id "
            "WHERE assets_fts MATCH ?"
        )
        all_params: list[Any] = [fts_expr, *params]
        if where_clauses:
            sql += " AND " + " AND ".join(where_clauses)
        sql += " ORDER BY raw_bm25 ASC, a.asset_id ASC"
    else:
        sql = (
            "SELECT a.asset_id, a.original_filename, a.thumb_relpath, a.width, a.height, "
            "a.source_domain, a.dup_cluster_id, "
            "r.catalogue_eligible, r.eval_eligible, r.third_party_ai_processing_eligible, "
            "r.training_eligible, r.minors_excluded, r.pii_redacted, r.derived_artifact_cleared, "
            "r.license_or_grant_ref, r.retention_deletion_ref, "
            "NULL AS raw_bm25 "
            "FROM assets a "
            "LEFT JOIN asset_rights r ON a.asset_id = r.asset_id"
        )
        all_params = list(params)
        if where_clauses:
            sql += " WHERE " + " AND ".join(where_clauses)
        sql += " ORDER BY a.asset_id ASC"

    rows = db.execute(sql, tuple(all_params)).fetchall()

    matched_items: list[GalleryItem] = []
    seen_assets: set[str] = set()
    for row in rows:
        aid = str(row[0])
        if aid in seen_assets:
            continue
        seen_assets.add(aid)

        asset_status = status_by_asset.get(aid, "UNJUDGED")
        if consensus_status is not None and asset_status != consensus_status:
            continue
        asset_split = splits_by_asset.get(aid)
        if split is not None and asset_split != split:
            continue

        raw_bm25 = row[16]
        if raw_bm25 is None:
            bm25_score = None
        else:
            val = float(raw_bm25)
            bm25_score = -val if val <= 0.0 else 1.0 / (1.0 + val)

        rights = MappingProxyType(
            {
                "catalogue_eligible": bool(row[7]),
                "eval_eligible": bool(row[8]),
                "third_party_ai_processing_eligible": bool(row[9]),
                "training_eligible": bool(row[10]),
                "minors_excluded": bool(row[11]),
                "pii_redacted": bool(row[12]),
                "derived_artifact_cleared": bool(row[13]),
                "license_or_grant_ref": str(row[14] or ""),
                "retention_deletion_ref": str(row[15]) if row[15] else None,
            }
        )
        matched_items.append(
            GalleryItem(
                asset_id=aid,
                original_filename=str(row[1]),
                thumb_relpath=str(row[2]) if row[2] else None,
                width=int(row[3]),
                height=int(row[4]),
                source_domain=str(row[5]),
                dup_cluster_id=str(row[6]) if row[6] else None,
                split_name=asset_split,
                consensus_status=asset_status,
                rights=rights,
                tagged_concepts=tagged_by_asset.get(aid, ()),
                bm25_score=bm25_score,
            )
        )

    total_count = len(matched_items)
    paged_items = tuple(matched_items[offset : offset + limit])
    return GalleryPage(
        items=paged_items,
        total_count=total_count,
        limit=limit,
        offset=offset,
        query=query,
        normalized_query=normalized_query,
        ambiguous_term_warnings=warnings,
    )


__all__ = [
    "GalleryItem",
    "GalleryPage",
    "VALID_CONSENSUS_STATUSES",
    "VALID_RIGHTS_FILTER_KEYS",
    "rebuild_fts_index",
    "search_gallery",
]
