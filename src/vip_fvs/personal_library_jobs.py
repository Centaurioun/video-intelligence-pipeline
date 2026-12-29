"""Transactional persistence for job facts, separate from live execution ownership."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import sqlite3
import stat
import uuid
from typing import Protocol

from .personal_library_registry import LibraryId

SCHEMA_VERSION = 1
_EXPECTED_TABLES = frozenset({"job_store_meta", "jobs", "job_checkpoints", "job_units"})
_STATES = frozenset({"PREPARING", "QUEUED", "RUNNING", "CANCELLING", "INTERRUPTED_UNCERTAIN",
                     "COMPLETE", "CANCELLED", "FAILED"})
_TRANSITIONS = {
    "PREPARING": frozenset({"FAILED", "CANCELLED", "INTERRUPTED_UNCERTAIN"}),
    "QUEUED": frozenset({"RUNNING", "CANCELLED"}),
    "RUNNING": frozenset({"CANCELLING", "COMPLETE", "FAILED", "INTERRUPTED_UNCERTAIN"}),
    "CANCELLING": frozenset({"FAILED", "INTERRUPTED_UNCERTAIN"}),
    "INTERRUPTED_UNCERTAIN": frozenset(),
    "COMPLETE": frozenset(),
    "CANCELLED": frozenset(),
    "FAILED": frozenset(),
}


class JobError(RuntimeError):
    """Job state or persistence cannot be trusted or safely changed."""


def _require_job(condition: bool, code: str) -> None:
    if not condition:
        raise JobError(code)


def _is_non_empty_str(value: object) -> bool:
    return isinstance(value, str) and bool(value)


def _is_optional_non_empty_str(value: object) -> bool:
    return value is None or _is_non_empty_str(value)


def _all_non_empty_str(*values: object) -> bool:
    return all(_is_non_empty_str(value) for value in values)


def _all_optional_non_empty_str(*values: object) -> bool:
    return all(_is_optional_non_empty_str(value) for value in values)


def _is_positive_int(value: object) -> bool:
    return type(value) is int and value > 0


def _is_valid_library_id(value: object) -> bool:
    try:
        LibraryId(value)
    except ValueError:
        return False
    return True


def _stat_or_create_private_file(database: str) -> os.stat_result:
    try:
        return os.lstat(database)
    except FileNotFoundError:
        try:
            descriptor = os.open(database, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            pass
        else:
            os.close(descriptor)
        return os.lstat(database)


def _ensure_private_database_path(database: str) -> None:
    if database == ":memory:":
        return
    st = _stat_or_create_private_file(database)
    _require_job(not stat.S_ISLNK(st.st_mode) and stat.S_ISREG(st.st_mode), "JOB_STORE_PATH_UNSAFE")
    _require_job(st.st_uid == os.getuid(), "JOB_STORE_OWNER_MISMATCH")
    _require_job(stat.S_IMODE(st.st_mode) & 0o077 == 0, "JOB_STORE_PERMISSIONS_TOO_OPEN")


def _counts_valid_for_state(state: str, total_units: int, units: int, checkpoints: int) -> bool:
    if state == "PREPARING":
        return units == 0 and checkpoints == 0
    if state == "COMPLETE":
        return units == total_units and checkpoints == total_units
    if state in {"QUEUED", "RUNNING", "CANCELLING"}:
        return units == total_units and checkpoints <= total_units
    return units in (0, total_units) and checkpoints <= units


@dataclass(frozen=True)
class JobRecord:
    job_id: str
    library_id: str
    state: str
    total_units: int
    execution_id: str | None
    error_code: str | None
    completed_unit_ids: tuple[str, ...]

    @property
    def completed_units(self) -> int:
        return len(self.completed_unit_ids)

    @property
    def progress(self) -> float:
        return self.completed_units / self.total_units


@dataclass(frozen=True)
class ExecutionObservation:
    authority_confirmed: bool
    job_id: str
    execution_id: str
    running: bool
    controller_lifetime: str | None = None


class ExecutionOwner(Protocol):
    def inspect(self, job_id: str, execution_id: str) -> ExecutionObservation: ...


class JobStore:
    """Small SQLite job store. A record never proves a process is alive."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        try:
            _ensure_private_database_path(self.database)
            self._db = sqlite3.connect(self.database, timeout=5, isolation_level=None)
            self._db.execute("PRAGMA foreign_keys=ON")
            self._db.execute("PRAGMA busy_timeout=5000")
            self._initialize()
        except (sqlite3.DatabaseError, OSError, JobError) as exc:
            if hasattr(self, "_db"):
                self._db.close()
            if isinstance(exc, JobError):
                raise
            raise JobError("JOB_STORE_CORRUPT") from exc

    def close(self) -> None:
        self._db.close()

    @contextmanager
    def _transaction(self):
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self._db.execute("COMMIT")
        except Exception:
            if self._db.in_transaction:
                self._db.execute("ROLLBACK")
            raise

    def _initialize(self) -> None:
        with self._transaction():
            objects = {r[0] for r in self._db.execute(
                "SELECT name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
            )}
            if not objects:
                self._create_schema(self._db)
            else:
                self._validate_schema()
            self._validate_integrity()
            self._validate_meta()
            self._validate_rows()

    @staticmethod
    def _create_schema(db: sqlite3.Connection) -> None:
        db.execute("CREATE TABLE job_store_meta (schema_version INTEGER NOT NULL)")
        db.execute("INSERT INTO job_store_meta VALUES (?)", (SCHEMA_VERSION,))
        db.execute("""CREATE TABLE jobs (
                job_id TEXT PRIMARY KEY,
                library_id TEXT NOT NULL,
                state TEXT NOT NULL,
                total_units INTEGER NOT NULL CHECK(total_units > 0),
                execution_id TEXT,
                error_code TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
        db.execute("""CREATE TABLE job_checkpoints (
                job_id TEXT NOT NULL,
                unit_id TEXT NOT NULL,
                artifact_ref TEXT NOT NULL,
                completed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(job_id, unit_id),
                FOREIGN KEY(job_id, unit_id) REFERENCES job_units(job_id, unit_id) ON DELETE CASCADE
            )""")
        db.execute("""CREATE TABLE job_units (
                job_id TEXT NOT NULL REFERENCES jobs(job_id) ON DELETE CASCADE,
                unit_id TEXT NOT NULL,
                PRIMARY KEY(job_id, unit_id)
            )""")

    @classmethod
    def _canonical_schema(cls) -> tuple:
        db = sqlite3.connect(":memory:")
        try:
            cls._create_schema(db)
            return cls._schema_fingerprint(db)
        finally:
            db.close()

    @staticmethod
    def _schema_fingerprint(db: sqlite3.Connection) -> tuple:
        objects = tuple(db.execute(
            "SELECT type,name,tbl_name,sql FROM sqlite_master "
            "WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name"
        ))
        tables = []
        indexes = []
        foreign_keys = []
        for obj_type, name, _table, _sql in objects:
            escaped = name.replace('"', '""')
            if obj_type == "table":
                tables.append((name, tuple(db.execute(f'PRAGMA table_xinfo("{escaped}")'))))
                foreign_keys.append((name, tuple(db.execute(f'PRAGMA foreign_key_list("{escaped}")'))))
            elif obj_type == "index":
                indexes.append((name, tuple(db.execute(f'PRAGMA index_xinfo("{escaped}")'))))
        return objects, tuple(tables), tuple(indexes), tuple(foreign_keys)

    def _validate_meta_table(self) -> None:
        meta = self._db.execute("PRAGMA table_info(job_store_meta)").fetchall()
        _require_job(len(meta) == 1, "JOB_STORE_SCHEMA_UNSUPPORTED")
        col = meta[0]
        _require_job(
            (col[1], col[2].upper(), col[3]) == ("schema_version", "INTEGER", 1),
            "JOB_STORE_SCHEMA_UNSUPPORTED",
        )

    def _validate_schema(self) -> None:
        tables = {r[0] for r in self._db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )}
        _require_job(_EXPECTED_TABLES.issubset(tables), "JOB_STORE_SCHEMA_UNSUPPORTED")
        self._validate_meta_table()
        self._validate_meta()
        _require_job(
            self._schema_fingerprint(self._db) == self._canonical_schema(),
            "JOB_STORE_SCHEMA_UNSUPPORTED",
        )

    def _validate_integrity(self) -> None:
        if self._db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise JobError("JOB_STORE_CORRUPT")
        if self._db.execute("PRAGMA foreign_key_check").fetchall():
            raise JobError("JOB_STORE_CORRUPT")

    def _validate_meta(self) -> None:
        version = self._db.execute("SELECT schema_version,typeof(schema_version) FROM job_store_meta").fetchall()
        if version != [(SCHEMA_VERSION, "integer")]:
            raise JobError("JOB_STORE_SCHEMA_UNSUPPORTED")

    def _validate_rows(self) -> None:
        jobs = self._validate_job_rows()
        unit_counts = self._validate_unit_rows()
        checkpoint_counts = self._validate_checkpoint_rows()
        for job_id, (state, total_units) in jobs.items():
            units = unit_counts.get(job_id, 0)
            checkpoints = checkpoint_counts.get(job_id, 0)
            if not _counts_valid_for_state(state, total_units, units, checkpoints):
                raise JobError("JOB_STORE_DATA_INVALID")

    @staticmethod
    def _validate_job_row(row: tuple) -> tuple[str, tuple[str, int]]:
        job_id, library_id, state, total_units, execution_id, error_code, created_at, updated_at = row
        _require_job(_all_non_empty_str(job_id, created_at, updated_at), "JOB_STORE_DATA_INVALID")
        _require_job(_is_valid_library_id(library_id), "JOB_STORE_DATA_INVALID")
        _require_job(state in _STATES, "JOB_STORE_DATA_INVALID")
        _require_job(_is_positive_int(total_units), "JOB_STORE_DATA_INVALID")
        _require_job(_all_optional_non_empty_str(execution_id, error_code), "JOB_STORE_DATA_INVALID")
        return job_id, (state, total_units)

    def _validate_job_rows(self) -> dict[str, tuple[str, int]]:
        rows = self._db.execute(
            "SELECT job_id,library_id,state,total_units,execution_id,error_code,created_at,updated_at FROM jobs"
        )
        return dict(self._validate_job_row(row) for row in rows)

    def _validate_unit_rows(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for job_id, unit_id in self._db.execute("SELECT job_id,unit_id FROM job_units"):
            if not _all_non_empty_str(job_id, unit_id):
                raise JobError("JOB_STORE_DATA_INVALID")
            counts[job_id] = counts.get(job_id, 0) + 1
        return counts

    def _validate_checkpoint_rows(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        rows = self._db.execute("SELECT job_id,unit_id,artifact_ref,completed_at FROM job_checkpoints")
        for job_id, unit_id, artifact_ref, completed_at in rows:
            if not _all_non_empty_str(job_id, unit_id, artifact_ref, completed_at):
                raise JobError("JOB_STORE_DATA_INVALID")
            counts[job_id] = counts.get(job_id, 0) + 1
        return counts

    @contextmanager
    def publication_guard(self, library_id: str):
        """Serialize the pointer swap against execution transitions."""
        with self._transaction():
            self.require_resolved(library_id)
            yield

    def require_resolved(self, library_id: str) -> None:
        if self._db.execute(
            "SELECT 1 FROM jobs WHERE library_id=? AND state IN "
            "('PREPARING','RUNNING','CANCELLING','INTERRUPTED_UNCERTAIN') LIMIT 1", (library_id,)
        ).fetchone():
            raise JobError("JOB_EXECUTION_UNRESOLVED")

    def begin_preparation(self, library_id: str) -> JobRecord:
        LibraryId(library_id)
        job_id = "job_" + uuid.uuid4().hex
        with self._transaction():
            self.require_resolved(library_id)
            latest = self.latest(library_id)
            if latest and latest.state == "QUEUED":
                raise JobError("JOB_PENDING")
            # The schema requires a positive count. No unit rows exist until preparation succeeds.
            self._db.execute("INSERT INTO jobs(job_id,library_id,state,total_units,execution_id) "
                             "VALUES(?,?,'PREPARING',1,?)", (job_id, library_id, uuid.uuid4().hex))
        return self.get(job_id)

    def complete_reuse(self, pending, references):
        """Checkpoint authenticated existing units without claiming fresh inference."""
        with self._transaction():
            if (not references or pending.state != "PREPARING" or not pending.execution_id
                    or self.get(pending.job_id) != pending):
                raise JobError("PREPARATION_NOT_ACTIVE")
            self._db.executemany("INSERT INTO job_units(job_id,unit_id) VALUES(?,?)",
                                 ((pending.job_id, unit) for unit in references))
            self._db.executemany("INSERT INTO job_checkpoints(job_id,unit_id,artifact_ref) VALUES(?,?,?)",
                                 ((pending.job_id, unit, ref) for unit, ref in references.items()))
            self._db.execute("UPDATE jobs SET total_units=?,state='COMPLETE',execution_id=NULL,"
                             "updated_at=CURRENT_TIMESTAMP WHERE job_id=?", (len(references), pending.job_id))

    def finish_preparation(self, job_id, execution_id, fingerprints):
        import re
        if (type(fingerprints) is not tuple or not fingerprints
                or any(type(f) is not str or not re.fullmatch("[0-9a-f]{64}", f) for f in fingerprints)
                or len(set(fingerprints)) != len(fingerprints)):
            raise JobError("INVALID_FINGERPRINTS")
        with self._transaction():
            current = self.get(job_id)
            if current.state != "PREPARING" or not execution_id or execution_id != current.execution_id:
                raise JobError("PREPARATION_NOT_ACTIVE")
            self._db.executemany("INSERT INTO job_units(job_id,unit_id) VALUES(?,?)",
                                 ((job_id, f) for f in fingerprints))
            self._db.execute("UPDATE jobs SET total_units=?,state='QUEUED',execution_id=NULL,"
                             "updated_at=CURRENT_TIMESTAMP WHERE job_id=?", (len(fingerprints), job_id))
        return self.get(job_id)

    def create_job(self, library_id: str, *, unit_ids: tuple[str, ...]) -> JobRecord:
        LibraryId(library_id)
        if (type(unit_ids) is not tuple or not unit_ids
                or any(type(unit_id) is not str or not unit_id for unit_id in unit_ids)
                or len(set(unit_ids)) != len(unit_ids)):
            raise ValueError("JOB_TOTAL_UNITS_INVALID")
        total_units = len(unit_ids)
        job_id = "job_" + uuid.uuid4().hex
        with self._transaction():
            self.require_resolved(library_id)
            self._db.execute("INSERT INTO jobs(job_id,library_id,state,total_units) VALUES(?,?,?,?)",
                             (job_id, library_id, "QUEUED", total_units))
            self._db.executemany("INSERT INTO job_units(job_id,unit_id) VALUES(?,?)",
                                 ((job_id, unit_id) for unit_id in unit_ids))
        return self.get(job_id)

    def _record(self, row: tuple) -> JobRecord:
        job_id, library_id, state, total_units, execution_id, error_code = row
        checkpoints = tuple(r[0] for r in self._db.execute(
            "SELECT unit_id FROM job_checkpoints WHERE job_id=? ORDER BY unit_id", (job_id,)))
        return JobRecord(job_id, library_id, state, total_units, execution_id,
                         error_code, checkpoints)

    def latest(self, library_id: str) -> JobRecord | None:
        LibraryId(library_id)
        row = self._db.execute(
            "SELECT job_id FROM jobs WHERE library_id=? ORDER BY rowid DESC LIMIT 1",
            (library_id,)).fetchone()
        return self.get(row[0]) if row else None

    def get(self, job_id: str) -> JobRecord:
        row = self._db.execute("SELECT job_id,library_id,state,total_units,execution_id,error_code FROM jobs WHERE job_id=?",
                               (job_id,)).fetchone()
        if row is None:
            raise KeyError("JOB_NOT_FOUND")
        if row[2] not in _STATES or type(row[3]) is not int or row[3] <= 0:
            raise JobError("JOB_RECORD_INVALID")
        return self._record(row)

    def checkpoint_refs(self, job_id: str) -> dict[str, str]:
        return dict(self._db.execute(
            "SELECT unit_id,artifact_ref FROM job_checkpoints WHERE job_id=?", (job_id,)
        ))

    def declared_unit_ids(self, job_id: str) -> tuple[str, ...]:
        """Return the immutable ordered unit set frozen when this job was created."""
        if self._db.execute("SELECT 1 FROM jobs WHERE job_id=?", (job_id,)).fetchone() is None:
            raise KeyError("JOB_NOT_FOUND")
        return tuple(row[0] for row in self._db.execute(
            "SELECT unit_id FROM job_units WHERE job_id=? ORDER BY unit_id", (job_id,)
        ))

    def transition(self, job_id: str, state: str, *, execution_id: str | None = None,
                   error_code: str | None = None) -> JobRecord:
        if state not in _STATES:
            raise ValueError("JOB_STATE_INVALID")
        with self._transaction():
            row = self._db.execute("SELECT state,execution_id FROM jobs WHERE job_id=?", (job_id,)).fetchone()
            if row is None:
                raise KeyError("JOB_NOT_FOUND")
            old, previous_execution = row
            if state == "RUNNING":
                self.require_resolved(self.get(job_id).library_id)
            if state not in _TRANSITIONS.get(old, ()):
                raise JobError("JOB_TRANSITION_INVALID")
            if state == "RUNNING" and (not isinstance(execution_id, str) or not execution_id):
                raise JobError("JOB_EXECUTION_ID_REQUIRED")
            if state == "COMPLETE":
                completed = self._db.execute(
                    "SELECT count(*) FROM job_checkpoints WHERE job_id=?", (job_id,)
                ).fetchone()[0]
                total = self._db.execute(
                    "SELECT total_units FROM jobs WHERE job_id=?", (job_id,)
                ).fetchone()[0]
                if completed != total:
                    raise JobError("JOB_COMPLETION_INCOMPLETE")
            if state == "INTERRUPTED_UNCERTAIN":
                execution_id = previous_execution
                error_code = "LIVE_OWNERSHIP_UNCONFIRMED"
            elif state in {"CANCELLING", "CANCELLED", "COMPLETE", "FAILED"}:
                execution_id = previous_execution
            self._db.execute("UPDATE jobs SET state=?,execution_id=?,error_code=?,updated_at=CURRENT_TIMESTAMP WHERE job_id=?",
                             (state, execution_id, error_code, job_id))
        return self.get(job_id)

    def checkpoint(self, job_id: str, unit_id: str, *, artifact_ref: str) -> JobRecord:
        if not isinstance(unit_id, str) or not unit_id or not isinstance(artifact_ref, str) or not artifact_ref:
            raise JobError("JOB_CHECKPOINT_INVALID")
        with self._transaction():
            row = self._db.execute("SELECT state,total_units FROM jobs WHERE job_id=?", (job_id,)).fetchone()
            if row is None:
                raise KeyError("JOB_NOT_FOUND")
            if row[0] != "RUNNING":
                raise JobError("JOB_CHECKPOINT_STATE_INVALID")
            existing = self._db.execute("SELECT artifact_ref FROM job_checkpoints WHERE job_id=? AND unit_id=?",
                                        (job_id, unit_id)).fetchone()
            if existing is not None:
                if existing[0] != artifact_ref:
                    raise JobError("JOB_CHECKPOINT_CONFLICT")
                return self.get(job_id)
            declared = self._db.execute("SELECT 1 FROM job_units WHERE job_id=? AND unit_id=?",
                                        (job_id, unit_id)).fetchone()
            if declared is None:
                raise JobError("JOB_CHECKPOINT_UNDECLARED_UNIT")
            count = self._db.execute("SELECT count(*) FROM job_checkpoints WHERE job_id=?", (job_id,)).fetchone()[0]
            if count >= row[1]:
                raise JobError("JOB_CHECKPOINT_LIMIT_EXCEEDED")
            self._db.execute("INSERT INTO job_checkpoints(job_id,unit_id,artifact_ref) VALUES(?,?,?)",
                             (job_id, unit_id, artifact_ref))
        return self.get(job_id)

    def complete_cancellation(self, job_id: str, owner: ExecutionOwner) -> JobRecord:
        """Mark cancellation complete only after the injected owner confirms stop."""
        row = self._db.execute("SELECT state,execution_id FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        if row is None:
            raise KeyError("JOB_NOT_FOUND")
        if row[0] != "CANCELLING" or row[1] is None or owner is None:
            raise JobError("JOB_CANCELLATION_UNCONFIRMED")
        try:
            observation = owner.inspect(job_id, row[1])
        except Exception as exc:
            raise JobError("JOB_CANCELLATION_UNCONFIRMED") from exc
        if (not isinstance(observation, ExecutionObservation)
                or not observation.authority_confirmed or observation.running
                or observation.job_id != job_id or observation.execution_id != row[1]):
            raise JobError("JOB_CANCELLATION_UNCONFIRMED")
        with self._transaction():
            current = self._db.execute("SELECT state,execution_id FROM jobs WHERE job_id=?", (job_id,)).fetchone()
            if current != row:
                raise JobError("JOB_CANCELLATION_STALE_OBSERVATION")
            self._db.execute("UPDATE jobs SET state='CANCELLED',updated_at=CURRENT_TIMESTAMP WHERE job_id=?",
                             (job_id,))
        return self.get(job_id)

    def reconcile_interrupted(
        self,
        job_id: str,
        owner: ExecutionOwner | None,
        *,
        library_id: str | None = None,
        execution_id: str | None = None,
        controller_lifetime: str | None = None,
        lock_free_confirmed: bool,
        preparation_lock_free: bool = True,
    ) -> JobRecord:
        """Reconcile an INTERRUPTED_UNCERTAIN job to FAILED with exact authenticated identity."""
        if (
            not isinstance(library_id, str)
            or not library_id
            or not isinstance(execution_id, str)
            or not execution_id
            or not isinstance(controller_lifetime, str)
            or not controller_lifetime
        ):
            raise JobError("RECONCILIATION_IDENTITY_REQUIRED")
        if lock_free_confirmed is not True or preparation_lock_free is not True:
            raise JobError("RECONCILIATION_LOCK_NOT_CONFIRMED")
        if owner is None:
            raise JobError("RECONCILIATION_OWNER_UNCONFIRMED")
        try:
            observation = owner.inspect(job_id, execution_id)
        except Exception as exc:
            raise JobError("RECONCILIATION_OWNER_UNCONFIRMED") from exc
        if (
            not isinstance(observation, ExecutionObservation)
            or observation.authority_confirmed is not True
            or observation.running is not False
            or observation.job_id != job_id
            or observation.execution_id != execution_id
            or observation.controller_lifetime != controller_lifetime
        ):
            raise JobError("RECONCILIATION_OWNER_UNCONFIRMED")
        with self._transaction():
            row = self._db.execute(
                "SELECT job_id,library_id,state,total_units,execution_id,error_code "
                "FROM jobs WHERE job_id=?",
                (job_id,),
            ).fetchone()
            if row is None:
                raise KeyError("JOB_NOT_FOUND")
            _, row_library_id, state, total_units, row_execution_id, _ = row
            if state != "INTERRUPTED_UNCERTAIN":
                raise JobError("RECONCILIATION_STATE_INVALID")
            if row_library_id != library_id or row_execution_id != execution_id:
                raise JobError("RECONCILIATION_IDENTITY_MISMATCH")
            if self._db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise JobError("JOB_STORE_CORRUPT")
            if self._db.execute("PRAGMA foreign_key_check").fetchall():
                raise JobError("JOB_STORE_CORRUPT")
            unit_count = self._db.execute(
                "SELECT count(*) FROM job_units WHERE job_id=?", (job_id,)
            ).fetchone()[0]
            checkpoint_count = self._db.execute(
                "SELECT count(*) FROM job_checkpoints WHERE job_id=?", (job_id,)
            ).fetchone()[0]
            if unit_count not in (0, total_units) or checkpoint_count > unit_count:
                raise JobError("JOB_STORE_CORRUPT")
            if unit_count == 0 and checkpoint_count != 0:
                raise JobError("JOB_STORE_CORRUPT")
            self._db.execute(
                "UPDATE jobs SET state='FAILED',error_code='RECONCILED_AFTER_INTERRUPTION',"
                "updated_at=CURRENT_TIMESTAMP WHERE job_id=?",
                (job_id,),
            )
        return self.get(job_id)


def reconcile_interrupted_job(store: JobStore, job_id: str,
                              owner: ExecutionOwner | None) -> JobRecord:
    """Trust live ownership only when an injected authority confirms exact IDs."""
    job = store.get(job_id)
    if job.state not in {"RUNNING", "CANCELLING"}:
        return job
    if owner is not None and job.execution_id is not None:
        try:
            observed = owner.inspect(job.job_id, job.execution_id)
            if (isinstance(observed, ExecutionObservation) and observed.authority_confirmed
                    and observed.running
                    and observed.job_id == job.job_id
                    and observed.execution_id == job.execution_id):
                return job
        except Exception:
            pass
    return store.transition(job_id, "INTERRUPTED_UNCERTAIN")
