"""Owned, snapshot-bound FTS5 POINT sidecar; canonical vector storage is untouched."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import tempfile
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from .query_modality import normalize_lookup_text

SCHEMA_VERSION = 1
_APPLICATION_ID = 0x56504654  # "VPFT"
_OWNER_ID = "vip07.derived.lexical.point.sidecar"
_MAX_QUERY_CHARS = 512
_MAX_QUERY_TOKENS = 32
_MAX_FTS_TOTAL_TOKENS = 64
_WORD_TOKEN_RE = re.compile(r"[^\W_]+", flags=re.UNICODE)


class SidecarUnavailable(RuntimeError):
    """A derived lexical index cannot be trusted for the requested snapshot."""


class SidecarState(str, Enum):
    ABSENT = "ABSENT"
    EMPTY = "EMPTY"
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"


@dataclass(frozen=True)
class LexicalScope:
    generation_id: str
    revision_id: str
    representation: str
    semantic_space_id: str
    runtime_identity: str

    def __post_init__(self) -> None:
        values = (self.generation_id, self.revision_id, self.semantic_space_id,
                  self.runtime_identity)
        if (not all(type(value) is str and value and len(value) <= 256 for value in values)
                or self.representation != "POINT"):
            raise ValueError("INVALID_LEXICAL_SCOPE")


@dataclass(frozen=True)
class PointIdentity:
    generation_id: str
    source_revision_id: str
    representation: str
    semantic_space_id: str
    runtime_identity: str
    occurrence_id: str
    source_sample_pts: int
    source_timebase_num: int
    source_timebase_den: int
    selected_stream_index: int
    occurrence_identity_state: str
    stream_attribution_state: str

    def __post_init__(self) -> None:
        text_fields = (self.generation_id, self.source_revision_id, self.semantic_space_id,
                       self.runtime_identity, self.occurrence_id)
        if (not all(type(value) is str and value and len(value) <= 256 for value in text_fields)
                or self.representation != "POINT"
                or type(self.source_sample_pts) is not int
                or type(self.source_timebase_num) is not int or self.source_timebase_num <= 0
                or type(self.source_timebase_den) is not int or self.source_timebase_den <= 0
                or type(self.selected_stream_index) is not int or self.selected_stream_index < 0
                or self.occurrence_identity_state != "VERIFIED"
                or self.stream_attribution_state != "VERIFIED"):
            raise ValueError("INVALID_VERIFIED_POINT_IDENTITY")

    @property
    def scope(self) -> LexicalScope:
        return LexicalScope(self.generation_id, self.source_revision_id,
                            self.representation, self.semantic_space_id,
                            self.runtime_identity)

    @property
    def source_identity(self) -> tuple[object, ...]:
        return (self.source_revision_id, self.occurrence_id, self.source_sample_pts,
                self.source_timebase_num, self.source_timebase_den,
                self.selected_stream_index)


def _identity_payload(identity: PointIdentity) -> tuple[object, ...]:
    return (identity.generation_id, identity.source_revision_id, identity.representation,
            identity.semantic_space_id, identity.runtime_identity, identity.occurrence_id,
            identity.source_sample_pts, identity.source_timebase_num,
            identity.source_timebase_den, identity.selected_stream_index,
            identity.occurrence_identity_state, identity.stream_attribution_state)


def stable_point_key(identity: PointIdentity) -> str:
    if not isinstance(identity, PointIdentity):
        raise TypeError("POINT_IDENTITY_REQUIRED")
    payload = json.dumps(_identity_payload(identity), ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True)
class LexicalSourceRecord:
    point_key: str
    identity: PointIdentity
    text: str
    provenance_ref: str
    source_digest: str
    lifecycle: str = "ACTIVE"

    def __post_init__(self) -> None:
        if (not isinstance(self.identity, PointIdentity)
                or self.point_key != stable_point_key(self.identity)
                or type(self.text) is not str or not self.text.strip()
                or type(self.provenance_ref) is not str or not self.provenance_ref
                or not re.fullmatch(r"[0-9a-f]{64}", self.source_digest)
                or self.lifecycle not in {"ACTIVE", "INACTIVE", "DELETED", "STALE"}):
            raise ValueError("INVALID_LEXICAL_SOURCE_RECORD")


@dataclass(frozen=True)
class LexicalHit:
    point_key: str
    identity: PointIdentity
    metadata_snapshot_id: str
    text: str
    provenance_ref: str
    source_digest: str
    rank: int
    query: str
    exact_term_matches: tuple[str, ...] = ()
    exact_term_provenance: str | None = None

    def __post_init__(self) -> None:
        if (not isinstance(self.identity, PointIdentity)
                or self.point_key != stable_point_key(self.identity)
                or self.metadata_snapshot_id == ""
                or type(self.rank) is not int or self.rank < 1):
            raise ValueError("INVALID_LEXICAL_HIT")

    @property
    def scope(self) -> LexicalScope:
        return self.identity.scope


@dataclass(frozen=True)
class LexicalSearchResult:
    state: SidecarState
    scope: LexicalScope
    metadata_snapshot_id: str
    query: str
    hits: tuple[LexicalHit, ...]
    error_code: str | None = None

    def __post_init__(self) -> None:
        if self.state is SidecarState.AVAILABLE and not self.hits:
            raise ValueError("AVAILABLE_SIDECAR_REQUIRES_HITS")
        if self.state is not SidecarState.AVAILABLE and self.hits:
            raise ValueError("NONAVAILABLE_SIDECAR_CANNOT_CONTAIN_HITS")
        if any(hit.scope != self.scope or hit.metadata_snapshot_id != self.metadata_snapshot_id
               for hit in self.hits):
            raise ValueError("LEXICAL_RESULT_SCOPE_MISMATCH")


@dataclass(frozen=True)
class _SidecarMetadata:
    owner_id: str
    schema_version: int
    scope_json: str
    metadata_snapshot_id: str
    payload_digest: str


def _scope_json(scope: LexicalScope) -> str:
    return json.dumps(scope.__dict__, sort_keys=True, separators=(",", ":"))


def _valid_digest(value: str) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _word_tokens(text: str) -> list[str]:
    return _WORD_TOKEN_RE.findall(text)


def _quote_fts_phrase(tokens: Sequence[str]) -> str:
    escaped = " ".join(tokens).replace('"', '""')
    return f'"{escaped}"'


def _tokenize_exact_term(term: str) -> list[str]:
    if type(term) is not str:
        raise ValueError("INVALID_LEXICAL_QUERY")
    return _word_tokens(term)


def _tokenize_exact_terms(exact_terms: Sequence[str]) -> list[list[str]]:
    if isinstance(exact_terms, (str, bytes)) or not isinstance(exact_terms, Sequence):
        raise TypeError("INVALID_EXACT_TERMS")
    return [tokens for term in exact_terms if (tokens := _tokenize_exact_term(term))]


def _exact_term_clauses(exact_terms: Sequence[str], token_budget: int) -> list[str]:
    tokenized = _tokenize_exact_terms(exact_terms)
    if sum(len(tokens) for tokens in tokenized) > token_budget:
        raise ValueError("INVALID_LEXICAL_QUERY")
    return [_quote_fts_phrase(tokens) for tokens in tokenized]


def _safe_fts_query(query: str, exact_terms: Sequence[str] = ()) -> str:
    if type(query) is not str or not query.strip() or len(query) > _MAX_QUERY_CHARS:
        raise ValueError("INVALID_LEXICAL_QUERY")
    tokens = _word_tokens(query)
    if not tokens or len(tokens) > _MAX_QUERY_TOKENS:
        raise ValueError("INVALID_LEXICAL_QUERY")
    clauses = [_quote_fts_phrase((token,)) for token in tokens]
    clauses.extend(_exact_term_clauses(exact_terms, _MAX_FTS_TOTAL_TOKENS - len(tokens)))
    # User syntax is never parsed as FTS syntax: every token or phrase is quoted
    # and the OR operators are generated by this function, not taken from input.
    return " OR ".join(dict.fromkeys(clauses))


def _contains_token_sequence(haystack: Sequence[str], needles: Sequence[str]) -> bool:
    if not needles or len(needles) > len(haystack):
        return False
    return any(
        haystack[index:index + len(needles)] == needles
        for index in range(len(haystack) - len(needles) + 1)
    )


def _exact_term_matches(text: str, terms: Sequence[str]) -> tuple[str, ...]:
    haystack = _word_tokens(normalize_lookup_text(text))
    matches = [
        term
        for term in terms
        if _contains_token_sequence(haystack, _word_tokens(normalize_lookup_text(term)))
    ]
    return tuple(dict.fromkeys(matches))


class LexicalSidecar:
    """A single-scope, single-snapshot FTS5 file inside its declared storage root."""

    def __init__(self, path: str | Path, scope: LexicalScope,
                 metadata_snapshot_id: str, *, storage_root: str | Path | None = None):
        if not isinstance(scope, LexicalScope):
            raise TypeError("LEXICAL_SCOPE_REQUIRED")
        if not _valid_digest(metadata_snapshot_id):
            raise ValueError("INVALID_METADATA_SNAPSHOT_ID")
        self.scope = scope
        self.metadata_snapshot_id = metadata_snapshot_id
        raw = Path(path)
        if ".." in raw.parts:
            raise ValueError("LEXICAL_PATH_TRAVERSAL_REFUSED")
        raw = raw if raw.is_absolute() else Path.cwd() / raw
        root = Path(storage_root) if storage_root is not None else raw.parent
        root = root if root.is_absolute() else Path.cwd() / root
        self.storage_root = root.resolve(strict=False)
        unresolved = Path(os.path.abspath(raw))
        try:
            unresolved_parts = unresolved.relative_to(self.storage_root).parts
        except ValueError as exc:
            raise ValueError("LEXICAL_PATH_OUTSIDE_STORAGE_ROOT") from exc
        current = self.storage_root
        for component in unresolved_parts:
            current = current / component
            if current.is_symlink():
                raise ValueError("LEXICAL_PATH_ALIAS_REFUSED")
        self.path = raw.resolve(strict=False)
        if self.path == self.storage_root or not self.path.is_relative_to(self.storage_root):
            raise ValueError("LEXICAL_PATH_OUTSIDE_STORAGE_ROOT")

    def _readonly_uri(self) -> str:
        return self.path.as_uri() + "?mode=ro"

    def _check_file_aliases(self) -> None:
        if not self.path.exists():
            return
        info = self.path.lstat()
        if not self.path.is_file() or self.path.is_symlink() or info.st_nlink != 1:
            raise SidecarUnavailable("LEXICAL_PATH_ALIAS_REFUSED")

    def _read_metadata(self, db: sqlite3.Connection) -> _SidecarMetadata:
        app_id = db.execute("PRAGMA application_id").fetchone()[0]
        version = db.execute("PRAGMA user_version").fetchone()[0]
        rows = db.execute("SELECT owner_id,schema_version,scope,metadata_snapshot_id,payload_digest FROM metadata").fetchall()
        if app_id != _APPLICATION_ID or len(rows) != 1:
            raise SidecarUnavailable("LEXICAL_SIDECAR_OWNERSHIP_UNKNOWN")
        metadata = _SidecarMetadata(*rows[0])
        if (metadata.owner_id != _OWNER_ID or version != SCHEMA_VERSION
                or metadata.schema_version != SCHEMA_VERSION):
            raise SidecarUnavailable("LEXICAL_SIDECAR_SCHEMA_UNSUPPORTED")
        if metadata.scope_json != _scope_json(self.scope):
            raise SidecarUnavailable("LEXICAL_SCOPE_MISMATCH")
        return metadata

    def _rows_to_records(self, rows: Sequence[tuple[object, ...]]) -> tuple[LexicalSourceRecord, ...]:
        records: list[LexicalSourceRecord] = []
        for row in rows:
            (point_key, revision, occurrence, pts, tb_num, tb_den, stream,
             occurrence_state, stream_state, text, provenance, source_digest,
             lifecycle) = row
            identity = PointIdentity(
                self.scope.generation_id, revision, self.scope.representation,
                self.scope.semantic_space_id, self.scope.runtime_identity,
                occurrence, pts, tb_num, tb_den, stream,
                occurrence_state, stream_state,
            )
            records.append(LexicalSourceRecord(point_key, identity, text, provenance,
                                               source_digest, lifecycle))
        return tuple(records)

    @staticmethod
    def _payload_digest(scope: LexicalScope, snapshot_id: str,
                        records: Iterable[LexicalSourceRecord]) -> str:
        payload = {
            "scope": json.loads(_scope_json(scope)),
            "metadata_snapshot_id": snapshot_id,
            "records": [
                {
                    "point_key": record.point_key,
                    "identity": _identity_payload(record.identity),
                    "text": record.text,
                    "provenance_ref": record.provenance_ref,
                    "source_digest": record.source_digest,
                    "lifecycle": record.lifecycle,
                }
                for record in sorted(records, key=lambda item: item.point_key)
            ],
        }
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def _validate_existing_for_rebuild(self) -> _SidecarMetadata:
        self._check_file_aliases()
        try:
            with sqlite3.connect(self._readonly_uri(), uri=True) as db:
                db.execute("BEGIN")
                metadata = self._read_metadata(db)
                rows = db.execute("SELECT point_key,source_revision_id,occurrence_id,sample_pts,timebase_num,timebase_den,selected_stream_index,occurrence_identity_state,stream_attribution_state,text,provenance_ref,source_digest,lifecycle FROM lexical").fetchall()
                records = self._rows_to_records(rows)
                if metadata.payload_digest != self._payload_digest(self.scope,
                                                                    metadata.metadata_snapshot_id,
                                                                    records):
                    raise SidecarUnavailable("LEXICAL_PAYLOAD_DIGEST_MISMATCH")
                db.rollback()
                return metadata
        except SidecarUnavailable:
            raise
        except (sqlite3.Error, OSError, ValueError, TypeError) as exc:
            raise SidecarUnavailable("LEXICAL_SIDECAR_OWNERSHIP_UNKNOWN") from exc

    def _write_record(self, db: sqlite3.Connection, record: LexicalSourceRecord) -> None:
        identity = record.identity
        db.execute(
            "INSERT INTO lexical VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (record.point_key, identity.source_revision_id, identity.occurrence_id,
             identity.source_sample_pts, identity.source_timebase_num,
             identity.source_timebase_den, identity.selected_stream_index,
             identity.occurrence_identity_state, identity.stream_attribution_state,
             record.text, record.provenance_ref, record.source_digest, record.lifecycle),
        )

    def _build_database(self, path: Path, records: tuple[LexicalSourceRecord, ...],
                        snapshot_id: str, *, recognized: bool) -> None:
        db = sqlite3.connect(path)
        try:
            db.execute("BEGIN IMMEDIATE")
            if recognized:
                db.execute("DROP TABLE lexical")
                db.execute("DROP TABLE metadata")
            db.execute(f"PRAGMA application_id={_APPLICATION_ID}")
            db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            db.execute(
                "CREATE VIRTUAL TABLE lexical USING fts5("
                "point_key UNINDEXED,source_revision_id UNINDEXED,occurrence_id UNINDEXED,"
                "sample_pts UNINDEXED,timebase_num UNINDEXED,timebase_den UNINDEXED,"
                "selected_stream_index UNINDEXED,occurrence_identity_state UNINDEXED,"
                "stream_attribution_state UNINDEXED,text,provenance_ref UNINDEXED,"
                "source_digest UNINDEXED,lifecycle UNINDEXED,tokenize='unicode61')"
            )
            db.execute(
                "CREATE TABLE metadata (owner_id TEXT NOT NULL,schema_version INTEGER NOT NULL,"
                "scope TEXT NOT NULL,metadata_snapshot_id TEXT NOT NULL,payload_digest TEXT NOT NULL)"
            )
            for record in records:
                self._write_record(db, record)
            digest = self._payload_digest(self.scope, snapshot_id, records)
            db.execute("INSERT INTO metadata VALUES (?, ?, ?, ?, ?)",
                       (_OWNER_ID, SCHEMA_VERSION, _scope_json(self.scope), snapshot_id, digest))
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def rebuild(self, records: Iterable[LexicalSourceRecord], *,
                metadata_snapshot_id: str | None = None) -> None:
        values = tuple(records)
        snapshot = self.metadata_snapshot_id if metadata_snapshot_id is None else metadata_snapshot_id
        if not _valid_digest(snapshot):
            raise ValueError("INVALID_METADATA_SNAPSHOT_ID")
        if any(not isinstance(row, LexicalSourceRecord) for row in values):
            raise ValueError("INVALID_LEXICAL_SOURCE_RECORD")
        if any(record.identity.scope != self.scope for record in values):
            raise SidecarUnavailable("LEXICAL_SCOPE_MISMATCH")
        if len({row.point_key for row in values}) != len(values):
            raise ValueError("DUPLICATE_LEXICAL_POINT_KEY")
        self.storage_root.mkdir(parents=True, exist_ok=True)
        existed = self.path.exists()
        if existed:
            previous = self._validate_existing_for_rebuild()
            proposed_digest = self._payload_digest(self.scope, snapshot, values)
            if (previous.metadata_snapshot_id == snapshot
                    and previous.payload_digest != proposed_digest):
                raise SidecarUnavailable("LEXICAL_SNAPSHOT_ID_REUSED_FOR_CHANGED_PAYLOAD")
            target = self.path
        else:
            fd, temp_name = tempfile.mkstemp(prefix=f".{self.path.name}.", suffix=".tmp",
                                             dir=self.storage_root)
            os.close(fd)
            target = Path(temp_name)
        try:
            self._build_database(target, values, snapshot, recognized=existed)
            if not existed:
                os.replace(target, self.path)
        except (sqlite3.Error, OSError, SidecarUnavailable) as exc:
            if not existed:
                target.unlink(missing_ok=True)
                Path(str(target) + "-journal").unlink(missing_ok=True)
            if isinstance(exc, SidecarUnavailable):
                raise
            raise SidecarUnavailable("LEXICAL_SIDECAR_REBUILD_FAILED") from exc
        except Exception as exc:
            if not existed:
                target.unlink(missing_ok=True)
                Path(str(target) + "-journal").unlink(missing_ok=True)
            raise SidecarUnavailable("LEXICAL_SIDECAR_REBUILD_FAILED") from exc

    def search(self, query: str, *, limit: int,
               exact_terms: Sequence[str] = (),
               exact_term_provenance: str | None = None,
               expected_metadata_snapshot_id: str | None = None,
               expected_records: Iterable[LexicalSourceRecord] | None = None) -> LexicalSearchResult:
        snapshot = expected_metadata_snapshot_id or self.metadata_snapshot_id
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("INVALID_LEXICAL_LIMIT")
        if (isinstance(exact_terms, (str, bytes)) or not isinstance(exact_terms, Sequence)
                or len(exact_terms) > 4
                or any(type(term) is not str or not term.strip() for term in exact_terms)):
            raise ValueError("INVALID_EXACT_TERMS")
        if exact_terms and (type(exact_term_provenance) is not str or not exact_term_provenance):
            raise ValueError("EXACT_TERM_PROVENANCE_REQUIRED")
        if not _valid_digest(snapshot):
            return LexicalSearchResult(SidecarState.UNAVAILABLE, self.scope, str(snapshot),
                                       query, (), "INVALID_METADATA_SNAPSHOT_ID")
        expected_tuple = (
            tuple(sorted(expected_records, key=lambda item: item.point_key))
            if expected_records is not None
            else None
        )
        if not self.path.exists():
            return LexicalSearchResult(SidecarState.ABSENT, self.scope, snapshot, query, ())
        try:
            self._check_file_aliases()
            match = _safe_fts_query(query, exact_terms=exact_terms)
            with sqlite3.connect(self._readonly_uri(), uri=True) as db:
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")
                metadata = self._read_metadata(db)
                if metadata.metadata_snapshot_id != snapshot:
                    raise SidecarUnavailable("LEXICAL_METADATA_SNAPSHOT_MISMATCH")
                rows = db.execute("SELECT point_key,source_revision_id,occurrence_id,sample_pts,timebase_num,timebase_den,selected_stream_index,occurrence_identity_state,stream_attribution_state,text,provenance_ref,source_digest,lifecycle FROM lexical").fetchall()
                records = self._rows_to_records(rows)
                if metadata.payload_digest != self._payload_digest(self.scope, snapshot, records):
                    raise SidecarUnavailable("LEXICAL_PAYLOAD_DIGEST_MISMATCH")
                if expected_tuple is not None:
                    actual_tuple = tuple(sorted(records, key=lambda item: item.point_key))
                    if actual_tuple != expected_tuple:
                        raise SidecarUnavailable("LEXICAL_PAYLOAD_EQUIVALENCE_MISMATCH")
                found = db.execute(
                    "SELECT point_key,source_revision_id,occurrence_id,sample_pts,timebase_num,"
                    "timebase_den,selected_stream_index,occurrence_identity_state,"
                    "stream_attribution_state,text,provenance_ref,source_digest,lifecycle "
                    "FROM lexical WHERE lexical MATCH ? AND lifecycle='ACTIVE' "
                    "ORDER BY bm25(lexical),point_key LIMIT ?", (match, limit),
                ).fetchall()
                db.commit()
            hits: list[LexicalHit] = []
            for rank, row in enumerate(found, 1):
                record, = self._rows_to_records((row,))
                matched = _exact_term_matches(record.text, exact_terms)
                hits.append(LexicalHit(record.point_key, record.identity, snapshot, record.text,
                                       record.provenance_ref, record.source_digest, rank, query,
                                       matched, exact_term_provenance if matched else None))
            state = SidecarState.AVAILABLE if hits else SidecarState.EMPTY
            return LexicalSearchResult(state, self.scope, snapshot, query, tuple(hits))
        except (SidecarUnavailable, sqlite3.Error, OSError, ValueError, TypeError) as exc:
            code = str(exc) if isinstance(exc, SidecarUnavailable) else "LEXICAL_SIDECAR_CORRUPT_OR_UNREADABLE"
            return LexicalSearchResult(SidecarState.UNAVAILABLE, self.scope, snapshot,
                                       query, (), code)

    def verify_matches_records(
        self,
        expected_records: Iterable[LexicalSourceRecord],
        *,
        expected_metadata_snapshot_id: str | None = None,
    ) -> None:
        """Verify the on-disk sidecar payload matches the trusted expected records."""
        snapshot = expected_metadata_snapshot_id or self.metadata_snapshot_id
        if not _valid_digest(snapshot):
            raise SidecarUnavailable("INVALID_METADATA_SNAPSHOT_ID")
        expected = tuple(sorted(expected_records, key=lambda item: item.point_key))
        if not self.path.exists():
            raise SidecarUnavailable("LEXICAL_SIDECAR_ABSENT")
        try:
            self._check_file_aliases()
            with sqlite3.connect(self._readonly_uri(), uri=True) as db:
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")
                metadata = self._read_metadata(db)
                if metadata.metadata_snapshot_id != snapshot:
                    raise SidecarUnavailable("LEXICAL_METADATA_SNAPSHOT_MISMATCH")
                rows = db.execute(
                    "SELECT point_key,source_revision_id,occurrence_id,sample_pts,"
                    "timebase_num,timebase_den,selected_stream_index,"
                    "occurrence_identity_state,stream_attribution_state,"
                    "text,provenance_ref,source_digest,lifecycle FROM lexical"
                ).fetchall()
                actual = tuple(sorted(self._rows_to_records(rows), key=lambda item: item.point_key))
                if metadata.payload_digest != self._payload_digest(self.scope, snapshot, actual):
                    raise SidecarUnavailable("LEXICAL_PAYLOAD_DIGEST_MISMATCH")
                db.commit()
            if actual != expected:
                raise SidecarUnavailable("LEXICAL_PAYLOAD_EQUIVALENCE_MISMATCH")
        except SidecarUnavailable:
            raise
        except (sqlite3.Error, OSError, ValueError, TypeError) as exc:
            raise SidecarUnavailable("LEXICAL_SIDECAR_CORRUPT_OR_UNREADABLE") from exc


__all__ = [
    "SCHEMA_VERSION",
    "LexicalHit",
    "LexicalScope",
    "LexicalSearchResult",
    "LexicalSidecar",
    "LexicalSourceRecord",
    "PointIdentity",
    "SidecarState",
    "SidecarUnavailable",
    "stable_point_key",
]
