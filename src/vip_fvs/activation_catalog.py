"""Workspace-level verified generation selection with guarded SQLite CAS."""
from __future__ import annotations

from contextlib import ExitStack, contextmanager, closing
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from typing import Callable, Iterator, Mapping

from persistent_local_index.generation_provenance import verify_generation_attestation
from persistent_local_index.model_space import GenerationSpec, canonical_json, generation_spec_from_manifest, load_manifest
from persistent_local_index.storage import GenerationPaths, WriterLock, generation_paths
from .representation_admission import RepresentationEvidence, _complete
from .attestation_trust import AttestationTrustEvidence


@dataclass(frozen=True)
class CatalogCandidate:
    candidate_ref: str
    workspace_id: str
    slot_id: str
    source_manifest_digest: str
    sample_binding_json: str
    index_root: Path
    paths: GenerationPaths
    attestation_sha256: str
    receipt_sha256: str
    generation_id: str
    space_id: str
    spec: GenerationSpec
    committed_rows: int
    committed_vector_bytes: int
    source_sha256s: tuple[str, ...]


@dataclass(frozen=True)
class ActivationSelection:
    slot_id: str
    epoch: int
    active_candidate_ref: str | None
    previous_candidate_ref: str | None
    candidate: CatalogCandidate | None


class ActivationCatalog:
    """Small trusted-workspace catalog; it never stores or moves vector data."""

    def __init__(self, database: Path, *, workspace_root: Path,
                 workspace_id: str,
                 trusted_reviewer_identities: frozenset[str],
                 attestation_trust_verifier: Callable[[AttestationTrustEvidence], bool],
                 initialize: bool = True):
        self.workspace_root = Path(workspace_root).resolve(strict=True)
        database_path = Path(os.path.abspath(database))
        try:
            database_rel = database_path.relative_to(self.workspace_root)
        except ValueError as exc:
            raise ValueError("CATALOG_OUTSIDE_TRUSTED_WORKSPACE") from exc
        current = self.workspace_root
        for part in database_rel.parts[:-1]:
            current = current / part
            if current.is_symlink():
                raise ValueError("CATALOG_PARENT_SYMLINK_REFUSED")
        if database_path.is_symlink():
            raise ValueError("CATALOG_SYMLINK_REFUSED")
        self.database = database_path
        if (type(trusted_reviewer_identities) is not frozenset or not trusted_reviewer_identities
                or any(type(x) is not str or not x.strip() for x in trusted_reviewer_identities)):
            raise ValueError("TRUSTED_REVIEWER_ALLOWLIST_REQUIRED")
        self.trusted_reviewers = trusted_reviewer_identities
        if not isinstance(workspace_id, str) or not workspace_id.strip():
            raise ValueError("CATALOG_WORKSPACE_ID_REQUIRED")
        self.workspace_id = workspace_id
        if not callable(attestation_trust_verifier):
            raise ValueError("TRUSTED_ATTESTATION_VERIFIER_REQUIRED")
        self.attestation_trust_verifier = attestation_trust_verifier
        if initialize:
            self.database.parent.mkdir(parents=True, exist_ok=True)
            if not self.database.exists():
                fd = os.open(self.database, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
                os.close(fd)
        elif not self.database.is_file():
            raise ValueError("CATALOG_NOT_INITIALIZED")
        if self.database.stat().st_mode & 0o077:
            raise ValueError("CATALOG_PERMISSIONS_TOO_BROAD")
        if initialize:
            with self._connection() as db:
                db.executescript("""
                CREATE TABLE IF NOT EXISTS candidates (
                    candidate_ref TEXT PRIMARY KEY, workspace_id TEXT NOT NULL, slot_id TEXT NOT NULL,
                    source_manifest_digest TEXT NOT NULL, sample_binding_json TEXT NOT NULL,
                    index_root_rel TEXT NOT NULL,
                    generation_id TEXT NOT NULL, space_id TEXT NOT NULL,
                    attestation_sha256 TEXT NOT NULL, receipt_sha256 TEXT NOT NULL,
                    manifest_sha256 TEXT NOT NULL, committed_rows INTEGER NOT NULL,
                    committed_vector_bytes INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS slots (
                    slot_id TEXT PRIMARY KEY, epoch INTEGER NOT NULL,
                    active_candidate_ref TEXT, previous_candidate_ref TEXT
                );
            """)
        else:
            with self._connection() as db:
                tables = {row[0] for row in db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"candidates", "slots"}.issubset(tables):
                raise ValueError("CATALOG_NOT_INITIALIZED")

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        with closing(self._connect()) as db:
            yield db

    def _trusted_index_root(self, evidence: RepresentationEvidence) -> tuple[Path, str]:
        if not evidence.generation_paths:
            raise ValueError("CANDIDATE_PATH_MISSING")
        index_root = Path(os.path.abspath(evidence.generation_paths.root.parent.parent))
        return self._resolve_index_root(index_root)

    def _resolve_index_root(self, index_root: Path) -> tuple[Path, str]:
        index_root = Path(os.path.abspath(index_root))
        try:
            relative = index_root.relative_to(self.workspace_root)
        except ValueError as exc:
            raise ValueError("CANDIDATE_ROOT_OUTSIDE_TRUSTED_WORKSPACE") from exc
        current = self.workspace_root
        for part in relative.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError("CANDIDATE_ROOT_SYMLINK_REFUSED")
        resolved = index_root.resolve(strict=True)
        if self.database.is_relative_to(resolved):
            raise ValueError("CATALOG_MUST_BE_ABOVE_INDEX_ROOT")
        return resolved, relative.as_posix()

    def _verify(self, index_root: Path, generation_id: str, attestation_sha256: str,
                *, source_manifest_digest: str, sample_binding_json: str,
                expected_receipt_sha256: str | None = None) -> CatalogCandidate:
        paths = generation_paths(index_root / "generations" / generation_id)
        attestation_path = paths.root / "provenance" / "attestations" / f"{attestation_sha256}.json"
        for path in (paths.root.parent, paths.root, paths.manifest, paths.database, paths.vectors,
                     paths.lock, paths.root.parent / ".creation.lock", paths.root / "provenance",
                     paths.root / "provenance" / "attestations", attestation_path):
            if path.is_symlink():
                raise ValueError("CANDIDATE_ARTIFACT_SYMLINK_REFUSED")
        root_lock = paths.root.parent / ".creation.lock"
        with WriterLock.existing_shared(root_lock), WriterLock.existing_shared(paths.lock):
            verified = verify_generation_attestation(paths, attestation_sha256)
            receipt = verified.receipt
            receipt_path = paths.root / "provenance" / "receipts" / f"{verified.receipt_sha256}.json"
            if (paths.root / "provenance" / "receipts").is_symlink() or receipt_path.is_symlink():
                raise ValueError("CANDIDATE_ARTIFACT_SYMLINK_REFUSED")
            reviewer = verified.reviewer_identity
            try:
                trust_evidence = AttestationTrustEvidence(
                    attestation_sha256, reviewer, generation_id, str(receipt.get("space_id")))
                trusted = self.attestation_trust_verifier(trust_evidence) is True
            except Exception:
                trusted = False
            if reviewer not in self.trusted_reviewers or not trusted:
                raise ValueError("ATTESTATION_REVIEWER_UNTRUSTED")
            if expected_receipt_sha256 and verified.receipt_sha256 != expected_receipt_sha256:
                raise ValueError("CATALOG_RECEIPT_CHANGED")
            spec = generation_spec_from_manifest(load_manifest(paths.manifest))
            if (spec.generation_id != generation_id
                    or receipt.get("generation_id") != generation_id
                    or receipt.get("space_id") != spec.space_id):
                raise ValueError("CATALOG_GENERATION_IDENTITY_MISMATCH")
            binding = json.loads(sample_binding_json)
            if canonical_json(binding) != sample_binding_json:
                raise ValueError("CATALOG_SAMPLE_BINDING_INVALID")
            required = {"row_id", "source_sha256", "stream_index", "pts",
                        "timebase_num", "timebase_den", "revision_id", "occurrence_id"}
            if (set(binding) != required or binding["source_sha256"] not in receipt.get("source_sha256s", ())
                    or any(type(binding[key]) is not int for key in
                           ("row_id", "stream_index", "pts", "timebase_num", "timebase_den"))):
                raise ValueError("CATALOG_SAMPLE_BINDING_INVALID")
            conn = sqlite3.connect(f"file:{paths.database}?mode=ro&immutable=1", uri=True)
            conn.row_factory = sqlite3.Row
            try:
                sample = conn.execute(
                    "SELECT s.source_sha256,s.stream_index,s.pts,s.timebase_num,s.timebase_den,o.state "
                    "FROM samples s JOIN source_objects o USING(source_sha256) WHERE s.row_id=?",
                    (binding["row_id"],)).fetchone()
            finally:
                conn.close()
            if (sample is None or sample["state"] != "COMPLETE"
                    or tuple(sample[key] for key in ("source_sha256", "stream_index", "pts", "timebase_num", "timebase_den"))
                       != tuple(binding[key] for key in ("source_sha256", "stream_index", "pts", "timebase_num", "timebase_den"))):
                raise ValueError("CATALOG_SAMPLE_BINDING_MISMATCH")
            return CatalogCandidate(
                "", self.workspace_id, "", source_manifest_digest, sample_binding_json,
                index_root, paths, attestation_sha256, verified.receipt_sha256,
                generation_id, spec.space_id, spec, int(receipt["committed_rows"]),
                int(receipt["committed_vector_bytes"]), tuple(receipt["source_sha256s"]))

    def register_candidate(self, slot_id: str, evidence: RepresentationEvidence) -> str:
        if not isinstance(slot_id, str) or not slot_id.strip() or len(slot_id) > 128:
            raise ValueError("INVALID_ACTIVATION_SLOT")
        if not _complete(evidence):
            raise ValueError("CANDIDATE_EVIDENCE_INCOMPLETE")
        assert evidence.spec and evidence.generation_paths and evidence.expected_attestation_sha256
        assert evidence.manifest and evidence.source
        index_root, relative = self._trusted_index_root(evidence)
        binding = {"row_id": evidence.sample_row_id, "source_sha256": evidence.source.source_sha256,
                   "stream_index": evidence.source.selected_stream_index, "pts": evidence.sample_pts,
                   "timebase_num": evidence.timebase_num, "timebase_den": evidence.timebase_den,
                   "revision_id": evidence.source.revision_id,
                   "occurrence_id": evidence.source.occurrence_id}
        binding_json = canonical_json(binding)
        source_manifest_digest = evidence.manifest.manifest_digest
        candidate = self._verify(index_root, evidence.spec.generation_id,
                                 evidence.expected_attestation_sha256,
                                 source_manifest_digest=source_manifest_digest,
                                 sample_binding_json=binding_json)
        ref_body = {"workspace_id": self.workspace_id, "slot_id": slot_id,
                    "source_manifest_digest": source_manifest_digest,
                    "sample_binding_json": binding_json, "index_root": relative,
                    "generation_id": candidate.generation_id,
                    "receipt_sha256": candidate.receipt_sha256,
                    "attestation_sha256": candidate.attestation_sha256}
        candidate_ref = hashlib.sha256(canonical_json(ref_body).encode()).hexdigest()
        manifest_digest = hashlib.sha256(candidate.paths.manifest.read_bytes()).hexdigest()
        with self._connection() as db:
            db.execute("""INSERT OR IGNORE INTO candidates
                (candidate_ref,workspace_id,slot_id,source_manifest_digest,sample_binding_json,index_root_rel,
                 generation_id,space_id,attestation_sha256,receipt_sha256,manifest_sha256,
                 committed_rows,committed_vector_bytes) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
                candidate_ref, self.workspace_id, slot_id, source_manifest_digest, binding_json, relative,
                candidate.generation_id, candidate.space_id,
                candidate.attestation_sha256, candidate.receipt_sha256, manifest_digest,
                candidate.committed_rows, candidate.committed_vector_bytes))
        return candidate_ref

    def _candidate_from_row(self, row: sqlite3.Row) -> CatalogCandidate:
        relative = Path(row["index_root_rel"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("CATALOG_ROOT_IDENTITY_INVALID")
        index_root, normalized = self._resolve_index_root(self.workspace_root / relative)
        if normalized != row["index_root_rel"]:
            raise ValueError("CATALOG_ROOT_IDENTITY_INVALID")
        if row["workspace_id"] != self.workspace_id:
            raise ValueError("CATALOG_WORKSPACE_ID_MISMATCH")
        candidate = self._verify(index_root, row["generation_id"], row["attestation_sha256"],
                                 source_manifest_digest=row["source_manifest_digest"],
                                 sample_binding_json=row["sample_binding_json"],
                                 expected_receipt_sha256=row["receipt_sha256"])
        ref_body = {"workspace_id": row["workspace_id"], "slot_id": row["slot_id"],
                    "source_manifest_digest": row["source_manifest_digest"],
                    "sample_binding_json": row["sample_binding_json"],
                    "index_root": normalized, "generation_id": candidate.generation_id,
                    "receipt_sha256": candidate.receipt_sha256,
                    "attestation_sha256": candidate.attestation_sha256}
        if hashlib.sha256(canonical_json(ref_body).encode()).hexdigest() != row["candidate_ref"]:
            raise ValueError("CATALOG_CANDIDATE_IDENTITY_MISMATCH")
        if (candidate.space_id != row["space_id"]
                or candidate.committed_rows != row["committed_rows"]
                or candidate.committed_vector_bytes != row["committed_vector_bytes"]
                or hashlib.sha256(candidate.paths.manifest.read_bytes()).hexdigest() != row["manifest_sha256"]):
            raise ValueError("CATALOG_CANDIDATE_CHANGED")
        return CatalogCandidate(row["candidate_ref"], row["workspace_id"], row["slot_id"],
                                row["source_manifest_digest"], row["sample_binding_json"],
                                candidate.index_root, candidate.paths,
                                candidate.attestation_sha256, candidate.receipt_sha256,
                                candidate.generation_id, candidate.space_id, candidate.spec,
                                candidate.committed_rows, candidate.committed_vector_bytes,
                                candidate.source_sha256s)

    def activate_candidate(self, slot_id: str, candidate_ref: str, *,
                           expected_epoch: int) -> ActivationSelection:
        return self._switch(slot_id, candidate_ref, expected_epoch=expected_epoch)

    def rollback(self, slot_id: str, *, expected_epoch: int) -> ActivationSelection:
        with self._connection() as db:
            row = db.execute("SELECT previous_candidate_ref FROM slots WHERE slot_id=?",
                             (slot_id,)).fetchone()
        if row is None or row[0] is None:
            raise ValueError("ROLLBACK_CANDIDATE_UNAVAILABLE")
        return self._switch(slot_id, row[0], expected_epoch=expected_epoch)

    def _switch(self, slot_id: str, candidate_ref: str, *, expected_epoch: int) -> ActivationSelection:
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM candidates WHERE candidate_ref=?", (candidate_ref,)).fetchone()
            if row is None:
                db.rollback()
                raise ValueError("CATALOG_CANDIDATE_UNKNOWN")
            if row["slot_id"] != slot_id:
                db.rollback()
                raise ValueError("CATALOG_SLOT_MISMATCH")
            try:
                root = (self.workspace_root / row["index_root_rel"]).resolve(strict=True)
                paths = generation_paths(root / "generations" / row["generation_id"])
                with WriterLock.existing_shared(paths.root.parent / ".creation.lock"), \
                     WriterLock.existing_shared(paths.lock):
                    candidate = self._candidate_from_row(row)
                    state = db.execute("SELECT * FROM slots WHERE slot_id=?", (slot_id,)).fetchone()
                    actual_epoch = 0 if state is None else int(state["epoch"])
                    if type(expected_epoch) is not int or expected_epoch != actual_epoch:
                        raise ValueError("STALE_ACTIVATION_EPOCH")
                    old_active = None if state is None else state["active_candidate_ref"]
                    new_epoch = actual_epoch + 1
                    db.execute("""INSERT INTO slots VALUES (?,?,?,?)
                        ON CONFLICT(slot_id) DO UPDATE SET epoch=excluded.epoch,
                        previous_candidate_ref=excluded.previous_candidate_ref,
                        active_candidate_ref=excluded.active_candidate_ref""",
                        (slot_id, new_epoch, candidate_ref, old_active))
                    db.commit()
                    return ActivationSelection(slot_id, new_epoch, candidate_ref, old_active, candidate)
            except BaseException:
                db.rollback()
                raise

    @contextmanager
    def locked_active_candidate(self, slot_id: str) -> Iterator[ActivationSelection]:
        """Hold generation read locks while revalidating and using catalog selection."""
        with self._connection() as db:
            db.execute("BEGIN")
            state = db.execute("SELECT * FROM slots WHERE slot_id=?", (slot_id,)).fetchone()
            if state is None or state["active_candidate_ref"] is None:
                db.rollback()
                raise ValueError("ACTIVE_CANDIDATE_UNAVAILABLE")
            row = db.execute("SELECT * FROM candidates WHERE candidate_ref=?",
                             (state["active_candidate_ref"],)).fetchone()
            if row is None:
                db.rollback()
                raise ValueError("ACTIVE_CANDIDATE_UNAVAILABLE")
            candidate = self._candidate_from_row(row)
            try:
                with ExitStack() as locks:
                    locks.enter_context(WriterLock.existing_shared(candidate.paths.root.parent / ".creation.lock"))
                    locks.enter_context(WriterLock.existing_shared(candidate.paths.lock))
                    candidate = self._candidate_from_row(row)
                    yield ActivationSelection(slot_id, int(state["epoch"]),
                        state["active_candidate_ref"], state["previous_candidate_ref"], candidate)
            finally:
                db.rollback()
