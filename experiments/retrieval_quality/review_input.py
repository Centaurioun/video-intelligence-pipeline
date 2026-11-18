"""Offline adapter for synthetic review CSVs; it does not establish human gold.

Frozen pool/intent bytes are checked against caller-pinned SHA-256 values. Review
bytes are digested exactly as received. Binary relevance is grade >= 2; nDCG
retains ordinal 0-3 grades as specified by the retrieval-quality protocol.
"""

import csv
import hashlib
import io
import math
import re
from dataclasses import dataclass


BINARY_RELEVANCE_THRESHOLD = 2


@dataclass(frozen=True)
class ReviewInput:
    status: str
    rows: tuple
    missing_keys: tuple
    row_count: int
    expected_row_count: int
    reviewer_id: str
    input_sha256: str
    frozen_pool_sha256: str
    frozen_intents_sha256: str
    grid: tuple
    synthetic_only: bool = True
    human_gold_accepted: bool = False
    owner_gold_accepted: bool = False


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _read_single_column(data, column, expected_digest, label):
    if not isinstance(data, bytes):
        raise ValueError(f"frozen {label} must be bytes")
    if not isinstance(expected_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_digest):
        raise ValueError(f"invalid frozen {label} digest")
    actual_digest = _sha256(data)
    if actual_digest != expected_digest:
        raise ValueError(f"frozen {label} digest mismatch")
    try:
        rows = list(csv.reader(io.StringIO(data.decode("utf-8", errors="strict"), newline=""), strict=True))
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ValueError(f"invalid frozen {label} CSV") from exc
    if not rows or rows[0] != [column]:
        raise ValueError(f"frozen {label} CSV must have exactly the {column} column")
    values = [row[0] for row in rows[1:] if len(row) == 1]
    if len(values) != len(rows) - 1 or not values or any(not value.strip() for value in values):
        raise ValueError(f"frozen {label} CSV must contain non-empty {column} values")
    if len(values) != len(set(values)):
        raise ValueError(f"duplicate {column} in frozen {label}")
    return tuple(values), actual_digest


def validate_review_csv(review_csv, *, frozen_pool_csv, frozen_pool_sha256,
                        frozen_intents_csv, frozen_intents_sha256, expected_reviewer_id):
    """Validate review bytes against separately pinned synthetic pool and intent CSVs."""
    if not isinstance(review_csv, bytes):
        raise ValueError("review CSV must be bytes")
    reviewer = expected_reviewer_id.strip() if isinstance(expected_reviewer_id, str) else ""
    if not reviewer:
        raise ValueError("expected reviewer identity is required")
    frames, pool_digest = _read_single_column(
        frozen_pool_csv, "frame_id", frozen_pool_sha256, "pool")
    intents, intents_digest = _read_single_column(
        frozen_intents_csv, "intent_id", frozen_intents_sha256, "intent set")
    grid = tuple((frame, intent) for frame in frames for intent in intents)
    try:
        rows = list(csv.reader(io.StringIO(review_csv.decode("utf-8", errors="strict"), newline=""), strict=True))
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ValueError("invalid review CSV") from exc
    header = ("frame_id", "intent_id", "reviewer_id", "grade")
    if not rows or tuple(rows[0]) != header:
        raise ValueError("unexpected review CSV columns or order")
    expected = set(grid)
    seen = set()
    judgments = []
    for row in rows[1:]:
        if len(row) != len(header):
            raise ValueError("malformed review CSV row")
        frame, intent, row_reviewer, grade_text = row
        key = (frame, intent)
        if key not in expected:
            raise ValueError("review row outside frozen grid")
        if key in seen:
            raise ValueError("duplicate review grid row")
        seen.add(key)
        if row_reviewer != reviewer:
            raise ValueError("reviewer identity mismatch")
        if not re.fullmatch(r"[0-3]", grade_text):
            raise ValueError("grade must be an integer from 0 through 3")
        judgments.append((frame, intent, int(grade_text)))
    missing = tuple(key for key in grid if key not in seen)
    return ReviewInput(
        status="INCOMPLETE" if missing else "COMPLETE",
        rows=tuple(judgments), missing_keys=missing, row_count=len(judgments),
        expected_row_count=len(grid), reviewer_id=reviewer,
        input_sha256=_sha256(review_csv), frozen_pool_sha256=pool_digest,
        frozen_intents_sha256=intents_digest, grid=grid,
    )


def score_synthetic(review, rankings):
    """Score only complete synthetic reviews using B07-style Success@K and nDCG."""
    if not isinstance(review, ReviewInput) or not review.synthetic_only:
        raise ValueError("synthetic review input required")
    if review.status != "COMPLETE":
        raise ValueError("complete review grid required for scoring")
    grades = {(frame, intent): grade for frame, intent, grade in review.rows}
    intents = {intent for _, intent in review.grid}
    by_intent = {}
    for row in rankings:
        if not isinstance(row, dict) or set(row) != {"frame_id", "intent_id", "rank"}:
            raise ValueError("ranking rows must contain only frame_id, intent_id, rank")
        frame, intent, rank = row["frame_id"], row["intent_id"], row["rank"]
        if (frame, intent) not in grades:
            raise ValueError("ranking row outside validated grid")
        if not isinstance(rank, int) or isinstance(rank, bool) or rank < 1:
            raise ValueError("rank must be a positive integer")
        ranked = by_intent.setdefault(intent, [])
        if any(existing[0] == frame or existing[1] == rank for existing in ranked):
            raise ValueError("duplicate ranking frame or rank")
        ranked.append((frame, rank))

    result = {}
    for intent in sorted(intents):
        ranked = sorted(by_intent.get(intent, ()), key=lambda item: item[1])
        scores = {
            f"Success@{k}": int(any(
                rank <= k and grades[(frame, intent)] >= BINARY_RELEVANCE_THRESHOLD
                for frame, rank in ranked))
            for k in (1, 5, 10)
        }
        dcg = sum((2 ** grades[(frame, intent)] - 1) / math.log2(rank + 1)
                  for frame, rank in ranked if rank <= 10)
        ideal = sorted((grades[(frame, intent)] for frame, query in review.grid if query == intent), reverse=True)[:10]
        idcg = sum((2 ** grade - 1) / math.log2(rank + 1)
                    for rank, grade in enumerate(ideal, 1))
        scores["pooled_nDCG@10"] = dcg / idcg if idcg else None
        result[intent] = scores
    return result
