"""Offline adapter for synthetic review fixtures; it does not establish human gold.

Pool, query, and review bytes are bound to exact SHA-256 values. Ranking rows
must repeat the pinned sample, query, and generation identities. Binary relevance
is grade >= 2; pooled nDCG retains ordinal 0-3 grades.
"""

import csv
import hashlib
import io
import math
import re
from dataclasses import dataclass


BINARY_RELEVANCE_THRESHOLD = 2
_DIGEST = re.compile(r"[0-9a-f]{64}")
_REVIEW_HEADER = ("frame_id", "intent_id", "reviewer_id", "grade")
_POOL_HEADER = ("frame_id", "source_id", "source_revision_sha256", "occurrence_id", "frame_sha256")
_INTENT_HEADER = ("intent_id", "query_sha256")
_RANKING_FIELDS = {
    "frame_id", "intent_id", "query_sha256", "generation_sha256", "source_id",
    "source_revision_sha256", "occurrence_id", "frame_sha256", "rank",
}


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
    expected_generation_sha256: str
    synthetic_fixture_id: str
    pool: tuple
    queries: tuple
    grid: tuple
    synthetic_only: bool = True
    human_gold_accepted: bool = False
    owner_gold_accepted: bool = False


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _digest(value, label):
    if not isinstance(value, str) or not _DIGEST.fullmatch(value):
        raise ValueError(f"invalid {label} digest")


def _read_pinned_csv(data, expected_digest, header, label):
    if not isinstance(data, bytes):
        raise ValueError(f"frozen {label} must be bytes")
    _digest(expected_digest, f"frozen {label}")
    actual_digest = _sha256(data)
    if actual_digest != expected_digest:
        raise ValueError(f"frozen {label} digest mismatch")
    try:
        rows = list(csv.reader(io.StringIO(data.decode("utf-8", errors="strict"), newline=""), strict=True))
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ValueError(f"invalid frozen {label} CSV") from exc
    if not rows or tuple(rows[0]) != header:
        raise ValueError(f"invalid frozen {label} CSV columns or order")
    if any(len(row) != len(header) or any(not cell.strip() for cell in row) for row in rows[1:]):
        raise ValueError(f"invalid frozen {label} CSV row")
    return rows[1:], actual_digest


def validate_review_csv(review_csv, *, frozen_pool_csv, frozen_pool_sha256,
                        frozen_intents_csv, frozen_intents_sha256,
                        expected_reviewer_id, expected_generation_sha256,
                        synthetic_fixture_id):
    """Validate explicitly synthetic review bytes against pinned fixture inputs.

    The caller must pin the exact pool and intent CSV bytes, supply the trusted
    expected generation digest, and name a synthetic fixture. These checks bind
    records; they do not authenticate fixture provenance or reviewer identity.
    """
    if not isinstance(review_csv, bytes):
        raise ValueError("review CSV must be bytes")
    reviewer = expected_reviewer_id.strip() if isinstance(expected_reviewer_id, str) else ""
    if not reviewer:
        raise ValueError("expected reviewer identity is required")
    _digest(expected_generation_sha256, "expected generation")
    if not isinstance(synthetic_fixture_id, str) or not synthetic_fixture_id.startswith("synthetic-fixture-"):
        raise ValueError("synthetic fixture ID is required")

    pool_rows, pool_digest = _read_pinned_csv(
        frozen_pool_csv, frozen_pool_sha256, _POOL_HEADER, "pool")
    intent_rows, intents_digest = _read_pinned_csv(
        frozen_intents_csv, frozen_intents_sha256, _INTENT_HEADER, "intent set")
    pool = []
    for frame, source, source_revision, occurrence, frame_digest in pool_rows:
        _digest(source_revision, "source revision")
        _digest(frame_digest, "frame content")
        pool.append((frame, source, source_revision, occurrence, frame_digest))
    frames = [row[0] for row in pool]
    occurrences = [row[3] for row in pool]
    if not frames or len(frames) != len(set(frames)) or len(occurrences) != len(set(occurrences)):
        raise ValueError("frozen pool frame and occurrence IDs must be non-empty and unique")
    source_revisions = {}
    for _, source, revision, _, _ in pool:
        if source in source_revisions and source_revisions[source] != revision:
            raise ValueError("source ID maps to multiple frozen revisions")
        source_revisions[source] = revision

    queries = []
    for intent, query_digest in intent_rows:
        _digest(query_digest, "query")
        queries.append((intent, query_digest))
    intent_ids = [row[0] for row in queries]
    if not intent_ids or len(intent_ids) != len(set(intent_ids)):
        raise ValueError("frozen intent IDs must be non-empty and unique")
    grid = tuple((frame, intent) for frame in frames for intent in intent_ids)
    try:
        rows = list(csv.reader(io.StringIO(review_csv.decode("utf-8", errors="strict"), newline=""), strict=True))
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ValueError("invalid review CSV") from exc
    if not rows or tuple(rows[0]) != _REVIEW_HEADER:
        raise ValueError("unexpected review CSV columns or order")
    expected = set(grid)
    seen = set()
    judgments = []
    for row in rows[1:]:
        if len(row) != len(_REVIEW_HEADER):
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
        frozen_intents_sha256=intents_digest,
        expected_generation_sha256=expected_generation_sha256,
        synthetic_fixture_id=synthetic_fixture_id, pool=tuple(pool),
        queries=tuple(queries), grid=grid,
    )


def score_synthetic(review, rankings):
    """Score complete synthetic inputs with grade >= 2 Success@K and ordinal nDCG."""
    if not isinstance(review, ReviewInput) or not review.synthetic_only:
        raise ValueError("synthetic review input required")
    if review.status != "COMPLETE":
        raise ValueError("complete review grid required for scoring")
    grades = {(frame, intent): grade for frame, intent, grade in review.rows}
    pool_by_frame = {row[0]: row for row in review.pool}
    query_digests = dict(review.queries)
    by_intent = {}
    for row in rankings:
        if not isinstance(row, dict) or set(row) != _RANKING_FIELDS:
            raise ValueError("ranking rows must contain only pinned identity fields and rank")
        frame, intent, rank = row["frame_id"], row["intent_id"], row["rank"]
        if (frame, intent) not in grades:
            raise ValueError("ranking row outside validated grid")
        if row["query_sha256"] != query_digests[intent]:
            raise ValueError("ranking query digest mismatch")
        if row["generation_sha256"] != review.expected_generation_sha256:
            raise ValueError("ranking generation digest mismatch")
        frozen_sample = pool_by_frame[frame]
        identity = (row["source_id"], row["source_revision_sha256"],
                    row["occurrence_id"], row["frame_sha256"])
        if identity != frozen_sample[1:]:
            raise ValueError("ranking sample identity mismatch")
        if not isinstance(rank, int) or isinstance(rank, bool) or rank < 1:
            raise ValueError("rank must be a positive integer")
        ranked = by_intent.setdefault(intent, [])
        if any(existing[0] == frame or existing[1] == rank for existing in ranked):
            raise ValueError("duplicate ranking frame or rank")
        ranked.append((frame, rank))

    result = {}
    for intent in sorted(query_digests):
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
