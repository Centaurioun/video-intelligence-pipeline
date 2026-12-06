"""Derived, scope-bound FTS5 sidecar for stable POINT evidence only.

This module never opens or mutates the canonical vector store. Sidecar absence
and an authenticated empty sidecar are both valid dense-only states.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


class SidecarUnavailable(RuntimeError):
    """Sparse evidence cannot safely participate in this retrieval request."""


@dataclass(frozen=True)
class LexicalScope:
    generation_id: str
    revision_id: str
    representation: str
    semantic_space_id: str

    def __post_init__(self):
        if (not all(isinstance(x, str) and x and len(x) <= 256 for x in
                    (self.generation_id, self.revision_id, self.representation,
                     self.semantic_space_id)) or self.representation != "POINT"):
            raise ValueError("INVALID_LEXICAL_SCOPE")


@dataclass(frozen=True)
class LexicalSourceRecord:
    point_key: str
    source_revision_id: str
    occurrence_id: str
    sample_pts: int
    timebase_num: int
    timebase_den: int
    selected_stream_index: int
    text: str
    provenance_ref: str
    source_digest: str
    lifecycle: str = "ACTIVE"

    def __post_init__(self):
        if (not all(isinstance(x, str) and x for x in
                    (self.point_key, self.source_revision_id, self.occurrence_id,
                     self.text, self.provenance_ref)) or not self.text.strip()
                or type(self.sample_pts) is not int or self.sample_pts < 0
                or type(self.timebase_num) is not int or self.timebase_num <= 0
                or type(self.timebase_den) is not int or self.timebase_den <= 0
                or type(self.selected_stream_index) is not int or self.selected_stream_index < 0
                or not re.fullmatch(r"[0-9a-f]{64}", self.source_digest)
                or self.lifecycle not in {"ACTIVE", "INACTIVE", "DELETED", "STALE"}):
            raise ValueError("INVALID_LEXICAL_SOURCE_RECORD")


@dataclass(frozen=True)
class LexicalHit:
    point_key: str
    source_revision_id: str
    occurrence_id: str
    sample_pts: int
    timebase_num: int
    timebase_den: int
    selected_stream_index: int
    text: str
    provenance_ref: str
    source_digest: str
    rank: int
    channel: str = "LEXICAL_FTS5"
    exact_term: bool = True


def stable_point_key(*, generation_id: str, source_revision_id: str,
                     occurrence_id: str, sample_pts: int, timebase_num: int,
                     timebase_den: int, selected_stream_index: int,
                     representation: str = "POINT", semantic_space_id: str) -> str:
    if representation != "POINT":
        raise ValueError("LEXICAL_SIDECAR_POINT_ONLY")
    identity = (generation_id, source_revision_id, representation, semantic_space_id,
                occurrence_id, sample_pts, timebase_num, timebase_den,
                selected_stream_index)
    if not all(isinstance(v, str) and v for v in identity[:5]):
        raise ValueError("INVALID_POINT_IDENTITY")
    if (type(sample_pts) is not int or sample_pts < 0 or type(timebase_num) is not int
            or timebase_num <= 0 or type(timebase_den) is not int or timebase_den <= 0
            or type(selected_stream_index) is not int or selected_stream_index < 0):
        raise ValueError("INVALID_POINT_IDENTITY")
    encoded = json.dumps(identity, ensure_ascii=False, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def _scope_json(scope: LexicalScope) -> str:
    return json.dumps(scope.__dict__, sort_keys=True, separators=(",", ":"))


def _safe_fts_query(query: str) -> str:
    if not isinstance(query, str) or not query.strip() or len(query) > 512:
        raise ValueError("INVALID_LEXICAL_QUERY")
    tokens = re.findall(r"[^\W_]+", query, flags=re.UNICODE)
    if not tokens or len(tokens) > 32:
        raise ValueError("INVALID_LEXICAL_QUERY")
    # Only plain tokens are accepted; operators, quotes, wildcards and column
    # syntax are never passed through from user-controlled input.
    if re.search(r'["*:^{}()\[\]]|\b(?:AND|OR|NOT|NEAR)\b', query, re.I):
        raise ValueError("INVALID_LEXICAL_QUERY")
    return " OR ".join('"' + token.replace('"', '""') + '"' for token in tokens)


class LexicalSidecar:
    def __init__(self, path: str | Path, scope: LexicalScope):
        self.path = Path(path)
        self.scope = scope

    def rebuild(self, records: Iterable[LexicalSourceRecord]) -> None:
        values = tuple(records)
        if any(not isinstance(item, LexicalSourceRecord) for item in values):
            raise ValueError("INVALID_LEXICAL_SOURCE_RECORD")
        if any(item.source_revision_id != self.scope.revision_id for item in values):
            raise SidecarUnavailable("LEXICAL_SCOPE_MISMATCH")
        if any(item.point_key != stable_point_key(
                generation_id=self.scope.generation_id,
                source_revision_id=item.source_revision_id,
                representation=self.scope.representation,
                semantic_space_id=self.scope.semantic_space_id,
                occurrence_id=item.occurrence_id, sample_pts=item.sample_pts,
                timebase_num=item.timebase_num, timebase_den=item.timebase_den,
                selected_stream_index=item.selected_stream_index) for item in values):
            raise SidecarUnavailable("LEXICAL_POINT_KEY_MISMATCH")
        if len({item.point_key for item in values}) != len(values):
            raise ValueError("DUPLICATE_LEXICAL_POINT_KEY")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with sqlite3.connect(self.path) as db:
                db.execute("PRAGMA journal_mode=DELETE")
                db.execute("BEGIN IMMEDIATE")
                db.execute("DROP TABLE IF EXISTS lexical")
                db.execute("DROP TABLE IF EXISTS metadata")
                db.execute("CREATE VIRTUAL TABLE lexical USING fts5(point_key UNINDEXED, source_revision_id UNINDEXED, occurrence_id UNINDEXED, sample_pts UNINDEXED, timebase_num UNINDEXED, timebase_den UNINDEXED, selected_stream_index UNINDEXED, text, provenance_ref UNINDEXED, source_digest UNINDEXED, lifecycle UNINDEXED, tokenize='unicode61')")
                db.execute("CREATE TABLE metadata (scope TEXT NOT NULL, payload_digest TEXT NOT NULL)")
                for row in values:
                    db.execute("INSERT INTO lexical VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                               (row.point_key, row.source_revision_id, row.occurrence_id,
                                row.sample_pts, row.timebase_num, row.timebase_den,
                                row.selected_stream_index, row.text, row.provenance_ref,
                                row.source_digest, row.lifecycle))
                payload = self._payload_digest(values)
                db.execute("INSERT INTO metadata VALUES (?, ?)", (_scope_json(self.scope), payload))
                db.commit()
        except (sqlite3.Error, OSError) as exc:
            raise SidecarUnavailable("LEXICAL_SIDECAR_WRITE_FAILED") from exc

    @staticmethod
    def _payload_digest(records: Iterable[LexicalSourceRecord]) -> str:
        serial = [row.__dict__ for row in sorted(records, key=lambda item: item.point_key)]
        return hashlib.sha256(json.dumps(serial, sort_keys=True, ensure_ascii=False,
                                         separators=(",", ":")).encode()).hexdigest()

    def search(self, query: str, *, limit: int) -> tuple[LexicalHit, ...]:
        match = _safe_fts_query(query)
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("INVALID_LEXICAL_LIMIT")
        if not self.path.exists():
            return ()
        try:
            with sqlite3.connect(f"file:{self.path}?mode=ro", uri=True) as db:
                db.execute("PRAGMA query_only=ON")
                metadata = db.execute("SELECT scope, payload_digest FROM metadata").fetchall()
                rows = db.execute("SELECT point_key,source_revision_id,occurrence_id,sample_pts,timebase_num,timebase_den,selected_stream_index,text,provenance_ref,source_digest,lifecycle FROM lexical").fetchall()
                if len(metadata) != 1 or metadata[0][0] != _scope_json(self.scope):
                    raise SidecarUnavailable("LEXICAL_SCOPE_MISMATCH")
                records = tuple(LexicalSourceRecord(*row) for row in rows)
                if metadata[0][1] != self._payload_digest(records):
                    raise SidecarUnavailable("LEXICAL_PAYLOAD_DIGEST_MISMATCH")
                found = db.execute("SELECT point_key,source_revision_id,occurrence_id,sample_pts,timebase_num,timebase_den,selected_stream_index,text,provenance_ref,source_digest,lifecycle FROM lexical WHERE lexical MATCH ? AND lifecycle='ACTIVE' ORDER BY bm25(lexical), point_key LIMIT ?", (match, limit)).fetchall()
        except SidecarUnavailable:
            raise
        except (sqlite3.Error, OSError, ValueError, TypeError) as exc:
            raise SidecarUnavailable("LEXICAL_SIDECAR_CORRUPT_OR_UNREADABLE") from exc
        return tuple(LexicalHit(*row[:10], rank=index) for index, row in enumerate(found, 1))


__all__ = ["LexicalHit", "LexicalScope", "LexicalSidecar", "LexicalSourceRecord",
           "SidecarUnavailable", "stable_point_key"]
