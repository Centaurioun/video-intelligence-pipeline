"""Baselines B0/B1/R0, multilingual ballet alias expansion, SQLite FTS5 sidecar, and RRF.

Reuses/adapts:
- Cookbook ``Zero_Cloud_Hybrid_RAG_SQLite_FTS5_Gemma.ipynb`` (SQLite FTS5 unicode61
  + pure RRF, explicitly stripping fake random-vector and canned-answer fallbacks).
- Spike ``src/vip_embed_spike/model.py`` (``normalize_embedding`` contract, pure numpy).
- Spike ballet concept/vocabulary notes & ``FINE_TUNING_RESEARCH.md`` §2 arm matrix.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
from pathlib import Path
import sqlite3
from typing import Any, Mapping, Sequence
import unicodedata

import numpy as np

R3_1_ARM_IDS: tuple[str, ...] = ("B0", "B1", "R0", "FT0", "FT1", "FT2")
# Substantive text-export reconciliation only; original-byte identity is not claimed.
R3_1_RECONCILIATION_STATUS: str = "SUBSTANTIVE_TEXT_EXPORT_RECONCILED"
R3_1_TEXT_EXPORT_SHA256: dict[str, str] = {
    "decision_package": "b395cc30850cba502427d9ab6904456218137579123b3192bc38e02e43411828",
    "ft0_checklist": "6f6c3a57a0bc036ead8af475cd56802b87c0532b1ea34264a93e079aec546a5f",
}


@dataclass(frozen=True)
class ArmSpec:
    """Comparison arm specification matching FINE_TUNING_RESEARCH.md §2."""

    arm_id: str
    training_mode: str
    base_model_id: str = "google/embeddinggemma-2"
    requires_isolated_space: bool = False
    admission_prerequisites: tuple[str, ...] = ()
    r3_1_compliance_status: str = R3_1_RECONCILIATION_STATUS
    description: str = ""


BASELINE_COMPARISON_DESIGN: dict[str, ArmSpec] = {
    "B0": ArmSpec(
        arm_id="B0",
        training_mode="none_frozen_baseline",
        base_model_id="google/embeddinggemma-2",
        requires_isolated_space=False,
        admission_prerequisites=(
            "exact_model_processor_fingerprints",
            "original_index_read_only",
        ),
        r3_1_compliance_status=R3_1_RECONCILIATION_STATUS,
        description="Locked frozen EmbeddingGemma 2 baseline with original index read-only.",
    ),
    "B1": ArmSpec(
        arm_id="B1",
        training_mode="none_terminology_and_rrf",
        base_model_id="google/embeddinggemma-2",
        requires_isolated_space=False,
        admission_prerequisites=(
            "same_candidates_and_split_as_B0",
            "bounded_query_variants_no_vector_averaging",
            "fts5_unicode61_sidecar_and_rrf",
        ),
        r3_1_compliance_status=R3_1_RECONCILIATION_STATUS,
        description="Non-training baseline with French/EN/TR alias expansion, FTS5 lexical sidecar, and pure RRF.",
    ),
    "R0": ArmSpec(
        arm_id="R0",
        training_mode="frozen_vector_pairwise_reranker",
        base_model_id="google/embeddinggemma-2",
        requires_isolated_space=False,
        admission_prerequisites=(
            "verified_reviewed_triplets",
            "frozen_base_vectors_no_archive_reembed",
        ),
        r3_1_compliance_status=R3_1_RECONCILIATION_STATUS,
        description="Learned tiny frozen-vector pairwise/linear reranker (not training-free) without modifying base embeddings.",
    ),
    "FT0": ArmSpec(
        arm_id="FT0",
        training_mode="contrastive_tutorial_reproduction_smoke",
        base_model_id="google/embeddinggemma-2",
        requires_isolated_space=True,
        admission_prerequisites=(
            "owner_r3_1_docs_reconciled",
            "model_download_and_compute_grant",
            "cleared_public_or_synthetic_assets",
            "bf16_or_fp32_no_fp16",
        ),
        r3_1_compliance_status=R3_1_RECONCILIATION_STATUS,
        description="Controlled tutorial reproduction smoke verifying trainer, column prompt, finite gradients, and roundtrip.",
    ),
    "FT1": ArmSpec(
        arm_id="FT1",
        training_mode="contrastive_text_image_adaptation",
        base_model_id="google/embeddinggemma-2",
        requires_isolated_space=True,
        admission_prerequisites=(
            "ft0_smoke_passed",
            "owner_r3_1_docs_reconciled",
            "reviewed_image_triplets_group_disjoint_split",
        ),
        r3_1_compliance_status=R3_1_RECONCILIATION_STATUS,
        description="Text-image contrastive adaptation on group-disjoint cleared static concepts.",
    ),
    "FT2": ArmSpec(
        arm_id="FT2",
        training_mode="contrastive_text_video_adaptation",
        base_model_id="google/embeddinggemma-2",
        requires_isolated_space=True,
        admission_prerequisites=(
            "ft1_outcome_reviewed",
            "owner_r3_1_docs_reconciled",
            "video_collator_gradient_roundtrip_verified",
            "pts_aware_temporal_provenance",
        ),
        r3_1_compliance_status=R3_1_RECONCILIATION_STATUS,
        description="Text-video contrastive smoke then bounded dynamic-movement pilot with PTS provenance.",
    ),
}


def normalize_lookup_text(text: str) -> str:
    """Normalize text for lookup ONLY (NFC -> Turkish i-fold -> casefold -> NFD strip Mn).

    Canonical accented French terms are preserved separately in ``BALLET_ALIAS_TABLE``;
    this function must only be used to normalize lookup keys and never to overwrite
    stored canonical metadata.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a str")
    nfc = unicodedata.normalize("NFC", text)
    # Handle Turkish dotless/dotted i before NFD diacritic stripping.
    turkish_folded = nfc.replace("\u0130", "i").replace("\u0131", "i").casefold()
    nfd = unicodedata.normalize("NFD", turkish_folded)
    stripped = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    return " ".join(stripped.split())


def _alias_entry(
    *,
    canonical_fr: str,
    concept_id: str,
    en_visual: str,
    tr_alias: str,
    ambiguous_with: tuple[str, ...] = (),
) -> dict[str, Any]:
    return {
        "canonical_fr": canonical_fr,
        "concept_id": concept_id,
        "en_visual": en_visual,
        "tr_alias": tr_alias,
        "ambiguous_with": ambiguous_with,
    }


_RAW_ALIAS_SPECS: tuple[tuple[tuple[str, ...], dict[str, Any]], ...] = (
    (
        ("arabesk", "arabesque"),
        _alias_entry(
            canonical_fr="arabesque",
            concept_id="arabesque",
            en_visual="ballet dancer standing on one supporting leg with working leg extended straight behind",
            tr_alias="arabesk",
            ambiguous_with=("arabesk music",),
        ),
    ),
    (
        ("atitüd", "atitud", "attitude", "attitude derriere", "attitude derrière"),
        _alias_entry(
            canonical_fr="attitude derrière",
            concept_id="attitude_derriere",
            en_visual="ballet dancer standing on one leg with raised bent working leg behind",
            tr_alias="atitüd",
        ),
    ),
    (
        ("pile", "pliye", "plie", "plié"),
        _alias_entry(
            canonical_fr="plié",
            concept_id="plie",
            en_visual="ballet dancer bending both knees with turned-out legs and grounded feet",
            tr_alias="pile",
        ),
    ),
    (
        ("tendo", "tendu"),
        _alias_entry(
            canonical_fr="tendu",
            concept_id="tendu",
            en_visual="ballet dancer extending working leg with pointed foot touching the floor",
            tr_alias="tendo",
        ),
    ),
    (
        ("degaje", "degage", "dégagé"),
        _alias_entry(
            canonical_fr="dégagé",
            concept_id="degage",
            en_visual="ballet dancer extending straight working leg slightly lifted off the floor",
            tr_alias="degaje",
        ),
    ),
    (
        ("develope", "developpe", "développé"),
        _alias_entry(
            canonical_fr="développé",
            concept_id="developpe",
            en_visual="ballet dancer unfolding working leg smoothly from knee level into full extension",
            tr_alias="develope",
        ),
    ),
    (
        ("piruet", "pirüet", "pirouette"),
        _alias_entry(
            canonical_fr="pirouette",
            concept_id="pirouette",
            en_visual="ballet dancer spinning in a controlled full turn on one supporting leg",
            tr_alias="piruet",
        ),
    ),
    (
        ("röleve", "roleve", "releve", "relevé"),
        _alias_entry(
            canonical_fr="relevé",
            concept_id="releve",
            en_visual="ballet dancer rising onto demi-pointe or pointe with vertical alignment",
            tr_alias="röleve",
        ),
    ),
    (
        ("retire", "retiré"),
        _alias_entry(
            canonical_fr="retiré",
            concept_id="retire",
            en_visual="ballet dancer holding pointed working foot near the supporting knee",
            tr_alias="retire",
        ),
    ),
    (
        ("saute", "sauté"),
        _alias_entry(
            canonical_fr="sauté",
            concept_id="saute",
            en_visual="ballet dancer jumping airborne from takeoff through midair apex and landing",
            tr_alias="saute",
        ),
    ),
    (
        ("passé", "passe"),
        _alias_entry(
            canonical_fr="passé",
            concept_id="passe",
            en_visual="ballet dancer passing working foot smoothly past the supporting knee",
            tr_alias="passe",
        ),
    ),
    (
        ("pointe", "demi-pointe", "demi pointe", "puant", "yarim puant", "yarım puant"),
        _alias_entry(
            canonical_fr="pointe / demi-pointe",
            concept_id="pointe",
            en_visual="ballet dancer supported on pointe or demi-pointe with vertical alignment",
            tr_alias="puant",
        ),
    ),
)

BALLET_ALIAS_TABLE: dict[str, dict[str, Any]] = {}
for _keys, _entry in _RAW_ALIAS_SPECS:
    for _key in _keys:
        BALLET_ALIAS_TABLE[normalize_lookup_text(_key)] = dict(_entry)


@dataclass(frozen=True)
class QueryExpansion:
    """Bounded distinct query variants for B1 without vector averaging."""

    original_query: str
    normalized_query: str
    variants: tuple[str, ...]
    variant_roles: dict[str, str]
    matched_concepts: tuple[str, ...]
    ambiguity_warnings: tuple[str, ...]
    vector_averaging_enabled: bool = False


def expand_query_variants(query: str, *, max_variants: int = 4) -> QueryExpansion:
    """Generate up to ``max_variants`` distinct query arms without vector averaging.

    Emits explicit ambiguity warnings (e.g. ``arabesk`` vs ``arabesk music`` / ``arabesque``)
    when polysemous or Turkish-collision terms are detected.
    """
    if not isinstance(query, str):
        raise TypeError("query must be a str")
    if isinstance(max_variants, bool) or not isinstance(max_variants, int) or max_variants < 1:
        raise ValueError("max_variants must be a positive integer")

    cleaned_original = " ".join(query.split())
    normalized = normalize_lookup_text(cleaned_original)
    if not cleaned_original:
        return QueryExpansion(
            original_query=query,
            normalized_query="",
            variants=(),
            variant_roles={},
            matched_concepts=(),
            ambiguity_warnings=(),
            vector_averaging_enabled=False,
        )

    matched_entries: list[dict[str, Any]] = []
    seen_concepts: set[str] = set()

    if normalized in BALLET_ALIAS_TABLE:
        entry = BALLET_ALIAS_TABLE[normalized]
        matched_entries.append(entry)
        seen_concepts.add(entry["concept_id"])

    raw_tokens = normalized.split()
    tokens = [tok.strip(".,;:!?()[]{}\"'`’‘“”") for tok in raw_tokens]
    tokens = [tok for tok in tokens if tok]

    # Check 2-grams then 1-grams (including simple Turkish suffix stripping like arabeskten -> arabesk).
    candidate_grams: list[str] = []
    for i in range(len(tokens) - 1):
        candidate_grams.append(f"{tokens[i]} {tokens[i + 1]}")
    for tok in tokens:
        candidate_grams.append(tok)
        for suffix in ("ten", "tan", "den", "dan", "ye", "ya", "yi", "yu", "le", "la", "i", "e", "a"):
            if len(tok) > len(suffix) + 3 and tok.endswith(suffix):
                candidate_grams.append(tok[: -len(suffix)])
        if "'" in tok or "’" in tok:
            candidate_grams.append(tok.split("'")[0].split("’")[0])

    for gram in candidate_grams:
        entry = BALLET_ALIAS_TABLE.get(gram)
        if entry is not None and entry["concept_id"] not in seen_concepts:
            matched_entries.append(entry)
            seen_concepts.add(entry["concept_id"])

    ambiguities: list[str] = []
    for entry in matched_entries:
        ambiguous_with = entry.get("ambiguous_with", ())
        if ambiguous_with and any(
            normalize_lookup_text(entry["tr_alias"]) in candidate_grams
            for _ in (0,)
        ):
            ambiguities.append(
                f"AMBIGUOUS_TERM:{entry['tr_alias']}->({entry['canonical_fr']} vs {', '.join(ambiguous_with)})"
            )
        elif ambiguous_with and entry["tr_alias"] in normalized.split():
            ambiguities.append(
                f"AMBIGUOUS_TERM:{entry['tr_alias']}->({entry['canonical_fr']} vs {', '.join(ambiguous_with)})"
            )

    variants: list[str] = []
    variant_roles: dict[str, str] = {}

    def _push(text_variant: str, role: str) -> None:
        if len(variants) >= max_variants:
            return
        cleaned = " ".join(text_variant.split())
        if not cleaned or cleaned in variant_roles:
            return
        variants.append(cleaned)
        variant_roles[cleaned] = role

    _push(cleaned_original, "original")
    if matched_entries:
        canonical_phrase = " ".join(entry["canonical_fr"] for entry in matched_entries)
        en_phrase = "; ".join(entry["en_visual"] for entry in matched_entries)
        tr_phrase = " ".join(entry["tr_alias"] for entry in matched_entries)
        _push(canonical_phrase, "canonical_fr")
        _push(en_phrase, "en_visual")
        _push(tr_phrase, "tr_alias")

    return QueryExpansion(
        original_query=query,
        normalized_query=normalized,
        variants=tuple(variants),
        variant_roles=variant_roles,
        matched_concepts=tuple(entry["concept_id"] for entry in matched_entries),
        ambiguity_warnings=tuple(dict.fromkeys(ambiguities)),
        vector_averaging_enabled=False,
    )


@dataclass(frozen=True)
class LexicalHit:
    """Single FTS5 BM25 lexical search hit bound to candidate_id and generation_id."""

    candidate_id: str
    generation_id: str
    rank: int
    bm25_score: float


def _sanitize_fts5_query(query: str) -> str:
    """Quote user tokens as safe FTS5 literals, stripping syntax/operator injection."""
    if not isinstance(query, str):
        raise TypeError("query must be a str")
    tokens: list[str] = []
    for raw in query.split():
        cleaned = raw.replace('"', "").replace("\x00", "").strip()
        if cleaned and any(ch.isalnum() for ch in cleaned):
            tokens.append(f'"{cleaned}"')
    return " OR ".join(tokens)


class LexicalSidecarIndex:
    """SQLite FTS5 (unicode61) lexical sidecar with active & generation_id isolation.

    Zero fake-vector or canned-answer fallbacks: empty or non-matching queries
    strictly return ``[]``.
    """

    def __init__(self, db_path: Path | str = ":memory:") -> None:
        self._db_path = str(db_path)
        self._conn = sqlite3.connect(self._db_path)
        self._conn.row_factory = sqlite3.Row
        self._closed = False
        self._init_schema()

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS lexical_docs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    candidate_id TEXT NOT NULL,
                    generation_id TEXT NOT NULL,
                    text TEXT NOT NULL,
                    active INTEGER NOT NULL CHECK(active IN (0, 1)),
                    UNIQUE(candidate_id, generation_id)
                )
                """
            )
            self._conn.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS lexical_docs_fts USING fts5(
                    text,
                    tokenize='unicode61'
                )
                """
            )

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError("LexicalSidecarIndex is closed")

    def add_document(
        self,
        candidate_id: str,
        generation_id: str,
        text: str,
        *,
        active: bool = True,
    ) -> None:
        self._ensure_open()
        if not isinstance(candidate_id, str) or not candidate_id.strip():
            raise ValueError("candidate_id must be a non-empty string")
        if not isinstance(generation_id, str) or not generation_id.strip():
            raise ValueError("generation_id must be a non-empty string")
        if not isinstance(text, str):
            raise TypeError("text must be a str")
        active_int = 1 if bool(active) else 0
        with self._conn:
            existing = self._conn.execute(
                "SELECT id FROM lexical_docs WHERE candidate_id = ? AND generation_id = ?",
                (candidate_id, generation_id),
            ).fetchone()
            if existing is not None:
                doc_id = int(existing["id"])
                self._conn.execute("DELETE FROM lexical_docs_fts WHERE rowid = ?", (doc_id,))
                self._conn.execute(
                    "UPDATE lexical_docs SET text = ?, active = ? WHERE id = ?",
                    (text, active_int, doc_id),
                )
            else:
                cursor = self._conn.execute(
                    "INSERT INTO lexical_docs (candidate_id, generation_id, text, active) VALUES (?, ?, ?, ?)",
                    (candidate_id, generation_id, text, active_int),
                )
                doc_id = int(cursor.lastrowid)
            self._conn.execute(
                "INSERT INTO lexical_docs_fts (rowid, text) VALUES (?, ?)",
                (doc_id, text),
            )

    def search(
        self,
        query: str,
        *,
        generation_id: str | None = None,
        top_k: int = 10,
    ) -> list[LexicalHit]:
        self._ensure_open()
        if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
            raise ValueError("top_k must be a positive integer")
        sanitized_query = _sanitize_fts5_query(query)
        if not sanitized_query:
            return []

        sql = (
            "SELECT d.candidate_id, d.generation_id, bm25(lexical_docs_fts) AS raw_bm25 "
            "FROM lexical_docs_fts "
            "JOIN lexical_docs d ON d.id = lexical_docs_fts.rowid "
            "WHERE lexical_docs_fts MATCH ? AND d.active = 1"
        )
        params: list[Any] = [sanitized_query]
        if generation_id is not None:
            sql += " AND d.generation_id = ?"
            params.append(generation_id)
        sql += " ORDER BY raw_bm25 ASC, d.candidate_id ASC, d.generation_id ASC LIMIT ?"
        params.append(top_k)

        rows = self._conn.execute(sql, tuple(params)).fetchall()
        hits: list[LexicalHit] = []
        for idx, row in enumerate(rows, start=1):
            raw_bm25 = float(row["raw_bm25"])
            # FTS5 bm25() is negative where more-negative means stronger match.
            bm25_score = -raw_bm25 if raw_bm25 <= 0.0 else 1.0 / (1.0 + raw_bm25)
            hits.append(
                LexicalHit(
                    candidate_id=str(row["candidate_id"]),
                    generation_id=str(row["generation_id"]),
                    rank=idx,
                    bm25_score=bm25_score,
                )
            )
        return hits

    def close(self) -> None:
        if not self._closed:
            self._conn.close()
            self._closed = True

    def __enter__(self) -> LexicalSidecarIndex:
        self._ensure_open()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


@dataclass(frozen=True)
class FusedCandidate:
    """Rank-level RRF output preserving exact per-arm rank provenance."""

    candidate_id: str
    rrf_score: float
    rank: int
    arm_ranks: dict[str, int]


def rrf_fuse(
    ranked_lists: Mapping[str, Sequence[str]],
    *,
    weights: Mapping[str, float] | None = None,
    k: int = 60,
    top_k: int = 10,
) -> list[FusedCandidate]:
    """Pure deterministic Reciprocal Rank Fusion: ``sum(w_i / (k + rank_i))``.

    - Deduplicates ``candidate_id`` within each arm (retaining best/earliest 1-based rank).
    - Preserves per-arm rank provenance in ``arm_ranks``.
    - Tie-breaks deterministically by ``(-rrf_score, candidate_id)``.
    - Never emits fake or canned fallback candidates when ``ranked_lists`` is empty.
    """
    if isinstance(k, bool) or not isinstance(k, int) or k < 0:
        raise ValueError("k must be a non-negative integer")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError("top_k must be a positive integer")
    if not ranked_lists:
        return []

    scores: dict[str, float] = {}
    arm_ranks_by_candidate: dict[str, dict[str, int]] = {}

    for arm_name in sorted(ranked_lists):
        candidates = ranked_lists[arm_name]
        weight = 1.0 if weights is None else float(weights.get(arm_name, 1.0))
        if not math.isfinite(weight) or weight < 0.0:
            raise ValueError(f"invalid weight for arm {arm_name!r}: {weight!r}")

        seen_in_arm: set[str] = set()
        effective_rank = 0
        for raw_cid in candidates:
            cid = str(raw_cid)
            if cid in seen_in_arm:
                continue
            seen_in_arm.add(cid)
            effective_rank += 1
            denom = k + effective_rank
            if denom <= 0:
                raise ValueError("k + rank must be positive")
            scores[cid] = scores.get(cid, 0.0) + (weight / denom)
            arm_ranks_by_candidate.setdefault(cid, {})[arm_name] = effective_rank

    ordered = sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:top_k]
    return [
        FusedCandidate(
            candidate_id=cid,
            rrf_score=float(score),
            rank=idx,
            arm_ranks=dict(sorted(arm_ranks_by_candidate[cid].items())),
        )
        for idx, (cid, score) in enumerate(ordered, start=1)
    ]


def normalize_embedding(embedding: np.ndarray) -> tuple[np.ndarray, float]:
    """Pure-numpy L2 normalization adapted from spike ``model.py``."""
    vector = np.asarray(embedding, dtype=np.float32).reshape(-1)
    if vector.size == 0:
        raise ValueError("Embedding is empty")
    if not np.isfinite(vector).all():
        raise ValueError("Embedding contains non-finite values")
    norm = float(np.linalg.norm(vector))
    if norm == 0.0:
        raise ValueError("Embedding has zero norm")
    return vector / norm, norm


@dataclass
class FrozenVectorReranker:
    """R0 frozen-vector pairwise/linear reranker head in pure NumPy.

    Never mutates or re-embeds archived base candidate vectors.
    """

    requires_reembed_archive: bool = False
    space_role: str = "reranker_frozen_base"
    weights: np.ndarray | None = field(default=None, repr=False)
    bias: float = 0.0

    def __post_init__(self) -> None:
        if self.requires_reembed_archive:
            raise ValueError("FrozenVectorReranker must not require archive re-embedding")
        if self.space_role != "reranker_frozen_base":
            raise ValueError("FrozenVectorReranker must use space_role='reranker_frozen_base'")

    def fit_pairwise_numpy(
        self,
        features: np.ndarray,
        labels: np.ndarray,
        *,
        lr: float = 0.1,
        steps: int = 50,
    ) -> dict[str, Any]:
        """Fit a deterministic binary logistic reranking head on frozen interaction features."""
        x = np.asarray(features, dtype=np.float64)
        y = np.asarray(labels, dtype=np.float64).reshape(-1)
        if x.ndim != 2 or x.shape[0] == 0 or x.shape[1] == 0:
            raise ValueError("features must be a non-empty 2D array")
        if y.shape[0] != x.shape[0]:
            raise ValueError("labels length must match features row count")
        if not np.isfinite(x).all() or not np.isfinite(y).all():
            raise ValueError("features and labels must be finite")
        if np.any((y < 0.0) | (y > 1.0)):
            raise ValueError("labels must lie in [0, 1]")
        if isinstance(lr, bool) or not math.isfinite(lr) or lr <= 0.0:
            raise ValueError("lr must be a finite positive number")
        if isinstance(steps, bool) or not isinstance(steps, int) or steps < 1:
            raise ValueError("steps must be a positive integer")

        n_samples, feat_dim = x.shape
        w = np.zeros(feat_dim, dtype=np.float64)
        b = 0.0

        def _loss_and_grad(cur_w: np.ndarray, cur_b: float) -> tuple[float, np.ndarray, float]:
            logits = np.clip(x @ cur_w + cur_b, -30.0, 30.0)
            probs = 1.0 / (1.0 + np.exp(-logits))
            eps = 1e-12
            loss = -float(np.mean(y * np.log(probs + eps) + (1.0 - y) * np.log(1.0 - probs + eps)))
            err = (probs - y) / n_samples
            grad_w = x.T @ err
            grad_b = float(np.sum(err))
            return loss, grad_w, grad_b

        initial_loss, _, _ = _loss_and_grad(w, b)
        initial_w = w.copy()
        last_grad_norm = 0.0
        final_loss = initial_loss

        for _ in range(steps):
            loss, grad_w, grad_b = _loss_and_grad(w, b)
            if not math.isfinite(loss) or not np.isfinite(grad_w).all() or not math.isfinite(grad_b):
                raise ValueError("NON_FINITE_RERANKER_TRAINING_STEP")
            last_grad_norm = float(np.sqrt(np.sum(grad_w ** 2) + grad_b ** 2))
            w = w - lr * grad_w
            b = b - lr * grad_b
            final_loss, _, _ = _loss_and_grad(w, b)

        if not math.isfinite(final_loss) or not np.isfinite(w).all() or not math.isfinite(b):
            raise ValueError("NON_FINITE_RERANKER_FINAL_STATE")

        self.weights = w
        self.bias = float(b)
        params_updated = bool(not np.array_equal(w, initial_w) or b != 0.0)
        return {
            "n_samples": int(n_samples),
            "feature_dim": int(feat_dim),
            "steps": int(steps),
            "lr": float(lr),
            "initial_loss": float(initial_loss),
            "final_loss": float(final_loss),
            "grad_norm": float(last_grad_norm),
            "params_updated": params_updated,
            "requires_reembed_archive": self.requires_reembed_archive,
            "space_role": self.space_role,
        }

    def score_candidates(self, features: np.ndarray) -> np.ndarray:
        """Score candidate interaction features without mutating base candidate vectors."""
        if self.weights is None:
            raise RuntimeError("FrozenVectorReranker must be fitted before scoring")
        x = np.asarray(features, dtype=np.float64)
        if x.ndim != 2 or x.shape[1] != self.weights.shape[0]:
            raise ValueError(
                f"expected 2D features with width {self.weights.shape[0]}, got shape {x.shape}"
            )
        if not np.isfinite(x).all():
            raise ValueError("features must be finite")
        scores = x @ self.weights + self.bias
        if not np.isfinite(scores).all():
            raise ValueError("non-finite reranker scores")
        return scores.astype(np.float64, copy=False)


__all__ = [
    "ArmSpec",
    "BALLET_ALIAS_TABLE",
    "BASELINE_COMPARISON_DESIGN",
    "FrozenVectorReranker",
    "FusedCandidate",
    "LexicalHit",
    "LexicalSidecarIndex",
    "QueryExpansion",
    "R3_1_ARM_IDS",
    "R3_1_RECONCILIATION_STATUS",
    "expand_query_variants",
    "normalize_embedding",
    "normalize_lookup_text",
    "rrf_fuse",
]
