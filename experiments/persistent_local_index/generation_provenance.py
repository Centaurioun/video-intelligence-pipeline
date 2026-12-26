"""Versioned, content-addressed operational provenance for generation v2."""
from __future__ import annotations

import errno
import hashlib
import json
import os
import re
import sqlite3
import stat
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Mapping

from persistent_local_index.model_space import (
    GenerationSpec, canonical_json, generation_spec_from_manifest,
    validate_manifest_compatibility,
)
from persistent_local_index.storage import (
    GenerationPaths, WriterLock, read_committed_counts, read_generation_state,
    require_committed_geometry,
)
from persistent_local_index.siglip2_native import authentic_session_matches_space


_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_APPROVED_FINDING_RE = re.compile(r"^approved(?:$|[\s\-:])", re.IGNORECASE)


def _is_approved_finding(finding: str) -> bool:
    """Return True only when a review finding begins with a canonical approved prefix."""
    return _APPROVED_FINDING_RE.match(finding.strip()) is not None


def _assert_no_symlink_dir(path: Path, code: str) -> None:
    text = os.fspath(path)
    if "\x00" in text:
        raise ValueError(f"INDEX_PATH_NUL_REFUSED:{code}")
    try:
        info = path.lstat()
    except FileNotFoundError as exc:
        raise ValueError(f"INDEX_DIR_MISSING:{code}:{path}") from exc
    except OSError as exc:
        raise ValueError(f"INDEX_DIR_UNREADABLE:{code}:{path}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}")
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"INDEX_NOT_DIRECTORY:{code}:{path}")


def _assert_optional_no_symlink_dir(path: Path, code: str) -> None:
    text = os.fspath(path)
    if "\x00" in text:
        raise ValueError(f"INDEX_PATH_NUL_REFUSED:{code}")
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    except OSError as exc:
        raise ValueError(f"INDEX_DIR_UNREADABLE:{code}:{path}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}")
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"INDEX_NOT_DIRECTORY:{code}:{path}")


def _assert_regular_single_link(path: Path, code: str) -> os.stat_result:
    text = os.fspath(path)
    if "\x00" in text:
        raise ValueError(f"INDEX_PATH_NUL_REFUSED:{code}")
    try:
        info = path.lstat()
    except FileNotFoundError as exc:
        raise ValueError(f"INDEX_FILE_MISSING:{code}:{path}") from exc
    except OSError as exc:
        raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"INDEX_NOT_REGULAR:{code}:{path}")
    if info.st_nlink != 1:
        raise ValueError(f"INDEX_HARDLINK_REFUSED:{code}:{path}")
    return info


def _assert_optional_regular_single_link(path: Path, code: str) -> None:
    text = os.fspath(path)
    if "\x00" in text:
        raise ValueError(f"INDEX_PATH_NUL_REFUSED:{code}")
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    except OSError as exc:
        raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"INDEX_NOT_REGULAR:{code}:{path}")
    if info.st_nlink != 1:
        raise ValueError(f"INDEX_HARDLINK_REFUSED:{code}:{path}")


def _open_readonly_binary_nofollow(path: Path, code: str):
    expected_lstat = _assert_regular_single_link(path, code)
    _assert_no_symlink_dir(path.parent, f"{code}_PARENT")
    try:
        resolved_parent = path.parent.resolve(strict=True)
    except OSError as exc:
        raise ValueError(f"INDEX_PARENT_UNREADABLE:{code}:{path}") from exc
    parent_fd = os.open(
        os.fspath(resolved_parent),
        os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
    )
    try:
        try:
            fd = os.open(
                path.name,
                os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC,
                dir_fd=parent_fd,
            )
        except OSError as exc:
            if exc.errno in {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}:
                raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}") from exc
            raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc
    finally:
        os.close(parent_fd)
    try:
        finfo = os.fstat(fd)
        if not stat.S_ISREG(finfo.st_mode):
            raise ValueError(f"INDEX_NOT_REGULAR:{code}:{path}")
        if finfo.st_nlink != 1:
            raise ValueError(f"INDEX_HARDLINK_REFUSED:{code}:{path}")
        if (finfo.st_dev, finfo.st_ino) != (expected_lstat.st_dev, expected_lstat.st_ino):
            raise ValueError(f"INDEX_FILE_IDENTITY_CHANGED:{code}:{path}")
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def _load_manifest_nofollow(path: Path) -> dict[str, object]:
    """Load and structurally validate a generation manifest without following links."""
    path = Path(path)
    try:
        path.lstat()
    except FileNotFoundError as exc:
        raise ValueError(f"MANIFEST_MISSING:{path}") from exc
    with _open_readonly_binary_nofollow(path, "MANIFEST") as fh:
        raw = fh.read()
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise ValueError(f"MANIFEST_UNREADABLE:{path.name}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"MANIFEST_NOT_OBJECT:{path.name}")
    if not isinstance(payload.get("space"), dict):
        raise ValueError("MANIFEST_SPACE_NOT_OBJECT")
    return payload


def _connect_db_ro_guarded(
    generation: GenerationPaths, *, immutable: bool = False
) -> sqlite3.Connection:
    _assert_no_symlink_dir(generation.root, "GENERATION_ROOT")
    _assert_optional_regular_single_link(Path(f"{generation.database}-wal"), "DATABASE_WAL")
    _assert_optional_regular_single_link(Path(f"{generation.database}-shm"), "DATABASE_SHM")
    with _open_readonly_binary_nofollow(generation.database, "DATABASE") as probe:
        probe_stat = os.fstat(probe.fileno())
        resolved_db = generation.database.resolve(strict=True)
        resolved_stat = resolved_db.stat()
        if (resolved_stat.st_dev, resolved_stat.st_ino) != (probe_stat.st_dev, probe_stat.st_ino):
            raise ValueError(f"INDEX_FILE_IDENTITY_CHANGED:DATABASE:{generation.database}")
        uri = f"{resolved_db.as_uri()}?mode=ro" + ("&immutable=1" if immutable else "")
        conn = sqlite3.connect(uri, uri=True, isolation_level=None)
        try:
            after_lstat = _assert_regular_single_link(generation.database, "DATABASE")
            if (after_lstat.st_dev, after_lstat.st_ino) != (probe_stat.st_dev, probe_stat.st_ino):
                raise ValueError(f"INDEX_FILE_IDENTITY_CHANGED:DATABASE:{generation.database}")
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA query_only=ON")
            return conn
        except BaseException:
            conn.close()
            raise


def _validate_provenance_dir_links(generation_root: Path) -> None:
    provenance_dir = generation_root / "provenance"
    _assert_optional_no_symlink_dir(provenance_dir, "PROVENANCE_DIR")
    _assert_optional_no_symlink_dir(provenance_dir / "receipts", "PROVENANCE_RECEIPTS_DIR")
    _assert_optional_no_symlink_dir(provenance_dir / "attestations", "PROVENANCE_ATTESTATIONS_DIR")


def _validate_generation_tree_links(
    index_root: Path, live_spec: GenerationSpec, *, allow_missing_root: bool = False
) -> GenerationPaths:
    index_root = Path(index_root)
    if allow_missing_root:
        _assert_optional_no_symlink_dir(index_root, "INDEX_ROOT")
    else:
        _assert_no_symlink_dir(index_root, "INDEX_ROOT")
    generations_dir = index_root / "generations"
    _assert_optional_no_symlink_dir(generations_dir, "GENERATIONS_DIR")
    _assert_optional_regular_single_link(generations_dir / ".creation.lock", "CREATION_LOCK")
    generation_root = generations_dir / live_spec.generation_id
    generation = GenerationPaths(
        root=generation_root,
        manifest=generation_root / "manifest.json",
        database=generation_root / "index.sqlite",
        vectors=generation_root / "vectors.f32",
        thumbs=generation_root / "thumbs",
        staging=generation_root / "staging",
        lock=generation_root / "writer.lock",
    )
    try:
        gen_info = generation.root.lstat()
    except FileNotFoundError:
        return generation
    except OSError as exc:
        raise ValueError(f"INDEX_DIR_UNREADABLE:GENERATION_ROOT:{generation.root}") from exc
    if stat.S_ISLNK(gen_info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:GENERATION_ROOT:{generation.root}")
    if not stat.S_ISDIR(gen_info.st_mode):
        raise ValueError(f"INDEX_NOT_DIRECTORY:GENERATION_ROOT:{generation.root}")
    _assert_optional_regular_single_link(generation.manifest, "MANIFEST")
    _assert_optional_regular_single_link(generation.database, "DATABASE")
    _assert_optional_regular_single_link(Path(f"{generation.database}-wal"), "DATABASE_WAL")
    _assert_optional_regular_single_link(Path(f"{generation.database}-shm"), "DATABASE_SHM")
    _assert_optional_regular_single_link(generation.vectors, "VECTORS")
    _assert_optional_regular_single_link(generation.lock, "WRITER_LOCK")
    _assert_optional_no_symlink_dir(generation.thumbs, "THUMBS_DIR")
    _validate_provenance_dir_links(generation.root)
    return generation


@dataclass(frozen=True)
class GenerationArtifactReceipt:
    schema_version: int
    provenance_contract_version: int
    artifact_revision: int
    base_receipt_sha256: str | None
    base_attestation_sha256: str | None
    generation_id: str
    space_id: str
    sampling_policy_id: str
    sampling_policy_version: int
    sampling_interval_seconds: float
    selected_stream_policy: str
    model_identity: str
    model_revision: str
    weights_sha256: str
    processor_digest: str
    image_preprocessing_digest: str
    runtime_identity: str
    device: str
    execution_authorization_ref: str
    producer_source_sha: str
    producer_source_tree_sha256: str
    source_sha256s: tuple[str, ...]
    committed_rows: int
    committed_vector_bytes: int
    artifacts: Mapping[str, Mapping[str, object]]


@dataclass(frozen=True)
class VerifiedGenerationAttestation:
    attestation_sha256: str
    generation_id: str
    receipt_sha256: str
    receipt: Mapping[str, object]


@dataclass(frozen=True)
class VerifiedGenerationReceipt:
    receipt_sha256: str
    generation_id: str
    receipt: Mapping[str, object]


@dataclass(frozen=True)
class GenerationReviewAttestation:
    attestation_contract_version: int
    generation_id: str
    artifact_revision: int
    receipt_sha256: str
    artifacts: Mapping[str, Mapping[str, object]]
    reviewer_identity: str
    finding: str


def _canonical_digest(payload: Mapping[str, object]) -> tuple[bytes, str]:
    raw = canonical_json(payload).encode("utf-8")
    return raw, hashlib.sha256(raw).hexdigest()


def _artifact(path: Path) -> dict[str, object]:
    try:
        path.lstat()
    except FileNotFoundError as exc:
        raise ValueError(f"PROVENANCE_ARTIFACT_MISSING:{path.name}") from exc
    digest = hashlib.sha256()
    size = 0
    with _open_readonly_binary_nofollow(path, f"PROVENANCE_ARTIFACT:{path.name}") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            size += len(block)
            digest.update(block)
    return {"sha256": digest.hexdigest(), "size_bytes": size}


def artifact_set(paths: GenerationPaths, spec: GenerationSpec) -> tuple[dict[str, object], int, int]:
    _assert_no_symlink_dir(paths.root, "GENERATION_ROOT")
    validate_manifest_compatibility(_load_manifest_nofollow(paths.manifest), spec)
    for suffix, code in (("-wal", "DATABASE_WAL"), ("-shm", "DATABASE_SHM")):
        sidecar = Path(str(paths.database) + suffix)
        _assert_optional_regular_single_link(sidecar, code)
        try:
            sidecar.lstat()
        except FileNotFoundError:
            pass
        else:
            raise ValueError("PROVENANCE_SQLITE_WAL_AMBIGUOUS")
    conn = _connect_db_ro_guarded(paths, immutable=True)
    try:
        rows, vector_bytes = read_committed_counts(conn)
        state = read_generation_state(conn)
        require_committed_geometry(rows, vector_bytes, spec.space.embedding_dim * 4)
        expected_state = {
            "generation_id": spec.generation_id,
            "schema_version": spec.schema_version,
            "space_id": spec.space_id,
            "sampling_policy_id": spec.sampling_policy_id,
            "sampling_policy_version": spec.sampling_policy_version,
            "sampling_interval_seconds": spec.sampling_interval_seconds,
            "provenance_contract_version": spec.provenance_contract_version,
        }
        if any(state.get(key) != value for key, value in expected_state.items()):
            raise ValueError("PROVENANCE_DATABASE_IDENTITY_MISMATCH")
    finally:
        conn.close()
    try:
        paths.vectors.lstat()
    except FileNotFoundError:
        vector_size = 0
    else:
        vector_size = _assert_regular_single_link(paths.vectors, "VECTORS").st_size
    if vector_size != vector_bytes:
        raise ValueError(f"PROVENANCE_VECTOR_PREFIX_MISMATCH:{vector_size}!={vector_bytes}")
    return ({"manifest": _artifact(paths.manifest), "database": _artifact(paths.database),
             "vectors": _artifact(paths.vectors)}, rows, vector_bytes)


def _complete_source_hashes(paths: GenerationPaths) -> tuple[str, ...]:
    conn = _connect_db_ro_guarded(paths, immutable=True)
    try:
        return tuple(row[0] for row in conn.execute(
            "SELECT DISTINCT source_sha256 FROM source_objects WHERE state='COMPLETE' ORDER BY source_sha256"
        ))
    finally:
        conn.close()


def finalize_generation_receipt(
    paths: GenerationPaths, spec: GenerationSpec, session: object, *, revision: int,
    base_receipt_sha256: str | None = None, base_attestation_sha256: str | None = None,
    execution_authorization_ref: str,
) -> GenerationArtifactReceipt:
    if spec.schema_version != 2 or spec.provenance_contract_version != 1:
        raise ValueError("PROVENANCE_REQUIRES_SCHEMA_V2_CONTRACT_V1")
    if not authentic_session_matches_space(session, spec.space):
        raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
    if revision < 1:
        raise ValueError("PROVENANCE_REVISION_INVALID")
    if not execution_authorization_ref.strip():
        raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")
    artifacts, rows, vector_bytes = artifact_set(paths, spec)
    profile = session.profile
    source_sha256s = _complete_source_hashes(paths)
    try:
        producer_source_sha = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parents[2],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError("PRODUCER_SOURCE_REVISION_UNAVAILABLE") from exc
    source_files = (
        "cli.py", "generation_provenance.py", "indexer.py", "model_space.py",
        "search.py", "siglip2_native.py", "storage.py",
    )
    source_hasher = hashlib.sha256()
    for name in source_files:
        source_hasher.update(name.encode("utf-8") + b"\0")
        source_hasher.update((Path(__file__).parent / name).read_bytes())
    producer_source_tree_sha256 = source_hasher.hexdigest()
    receipt = GenerationArtifactReceipt(
        spec.schema_version, 1, revision, base_receipt_sha256, base_attestation_sha256,
        spec.generation_id, spec.space_id, spec.sampling_policy_id,
        spec.sampling_policy_version, spec.sampling_interval_seconds,
        spec.selected_stream_policy, profile.model_id, profile.frozen_revision,
        profile.weights_sha256, profile.processor_digest, profile.image_preprocessing_digest,
        session.runtime_identity, session.device, execution_authorization_ref,
        producer_source_sha, producer_source_tree_sha256, source_sha256s,
        rows, vector_bytes, artifacts,
    )
    payload = asdict(receipt)
    raw, digest = _canonical_digest(payload)
    destination = paths.root / "provenance" / "receipts" / f"{digest}.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
    except FileExistsError as exc:
        raise ValueError("PROVENANCE_RECEIPT_ALREADY_EXISTS") from exc
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return receipt


def _verify_generation_receipt(
    paths: GenerationPaths, receipt_sha256: str,
) -> VerifiedGenerationReceipt:
    if len(receipt_sha256) != 64 or any(c not in "0123456789abcdef" for c in receipt_sha256):
        raise ValueError("RECEIPT_DIGEST_INVALID")
    _assert_no_symlink_dir(paths.root, "GENERATION_ROOT")
    _validate_provenance_dir_links(paths.root)
    receipt_path = paths.root / "provenance" / "receipts" / f"{receipt_sha256}.json"
    try:
        receipt_path.lstat()
    except FileNotFoundError as exc:
        raise ValueError("RECEIPT_NOT_FOUND_OR_INVALID") from exc
    with _open_readonly_binary_nofollow(receipt_path, "RECEIPT") as stream:
        raw = stream.read()
    try:
        receipt = json.loads(raw)
    except (UnicodeDecodeError, ValueError) as exc:
        raise ValueError("RECEIPT_NOT_FOUND_OR_INVALID") from exc
    canonical_receipt = canonical_json(receipt).encode("utf-8")
    if raw != canonical_receipt or hashlib.sha256(canonical_receipt).hexdigest() != receipt_sha256:
        raise ValueError("RECEIPT_DIGEST_MISMATCH")
    if not isinstance(receipt, dict) or receipt.get("generation_id") != paths.root.name:
        raise ValueError("RECEIPT_GENERATION_MISMATCH")
    spec = generation_spec_from_manifest(_load_manifest_nofollow(paths.manifest))
    current_artifacts, rows, vector_bytes = artifact_set(paths, spec)
    current_source_shas = _complete_source_hashes(paths)
    producer_sha = receipt.get("producer_source_sha")
    source_shas = receipt.get("source_sha256s")
    expected_receipt_fields = {
        "schema_version": spec.schema_version,
        "provenance_contract_version": 1,
        "space_id": spec.space_id,
        "generation_id": spec.generation_id,
        "sampling_policy_id": spec.sampling_policy_id,
        "sampling_policy_version": spec.sampling_policy_version,
        "sampling_interval_seconds": spec.sampling_interval_seconds,
        "selected_stream_policy": spec.selected_stream_policy,
        "model_identity": spec.space.model_identity,
        "model_revision": spec.space.frozen_revision,
        "weights_sha256": spec.space.weights_sha256,
        "processor_digest": spec.space.processor_digest,
        "image_preprocessing_digest": spec.space.image_preprocessing_digest,
        "committed_rows": rows,
        "committed_vector_bytes": vector_bytes,
    }
    if (any(receipt.get(key) != value for key, value in expected_receipt_fields.items())
            or not isinstance(receipt.get("artifact_revision"), int)
            or receipt["artifact_revision"] < 1
            or not receipt.get("runtime_identity")
            or not receipt.get("execution_authorization_ref")
            or not isinstance(producer_sha, str) or len(producer_sha) not in (40, 64)
            or any(c not in "0123456789abcdef" for c in producer_sha)
            or not isinstance(receipt.get("producer_source_tree_sha256"), str)
            or len(receipt["producer_source_tree_sha256"]) != 64
            or not isinstance(source_shas, list)
            or any(not isinstance(value, str) or len(value) != 64
                   or any(c not in "0123456789abcdef" for c in value) for value in source_shas)
            or tuple(source_shas) != current_source_shas
            or receipt.get("artifacts") != current_artifacts):
        raise ValueError("PROVENANCE_ARTIFACT_DIGEST_MISMATCH")
    return VerifiedGenerationReceipt(receipt_sha256, paths.root.name, receipt)


def write_generation_review_attestation(
    paths: GenerationPaths, receipt_sha256: str, *, reviewer_identity: str, finding: str,
) -> str:
    """Persist a separate review record after verifying the provisional receipt bytes.

    Reviewer identity and finding are supplied evidence; this API does not
    authenticate the reviewer. The Owner-approved digest remains the trust input.
    """
    identity = reviewer_identity.strip()
    review_finding = finding.strip()
    if not identity or not review_finding:
        raise ValueError("ATTESTATION_REVIEW_EVIDENCE_INVALID")
    root_lock_path = paths.root.parent / ".creation.lock"
    _assert_no_symlink_dir(paths.root.parent, "GENERATIONS_DIR")
    _assert_no_symlink_dir(paths.root, "GENERATION_ROOT")
    _assert_optional_regular_single_link(root_lock_path, "CREATION_LOCK")
    _assert_optional_regular_single_link(paths.lock, "WRITER_LOCK")
    _validate_provenance_dir_links(paths.root)
    with WriterLock.existing_shared(root_lock_path):
        with WriterLock.existing_shared(paths.lock):
            verified = _verify_generation_receipt(paths, receipt_sha256)
            attestation = GenerationReviewAttestation(
                1, verified.generation_id,
                int(verified.receipt["artifact_revision"]), receipt_sha256,
                verified.receipt["artifacts"], identity, review_finding,
            )
            raw, digest = _canonical_digest(asdict(attestation))
            destination = paths.root / "provenance" / "attestations" / f"{digest}.json"
            destination.parent.mkdir(parents=True, exist_ok=True)
            try:
                fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
            except FileExistsError as exc:
                raise ValueError("PROVENANCE_ATTESTATION_ALREADY_EXISTS") from exc
            with os.fdopen(fd, "wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
    return digest


def verify_generation_attestation(
    paths: GenerationPaths, expected_attestation_sha256: str,
) -> VerifiedGenerationAttestation:
    if len(expected_attestation_sha256) != 64 or any(c not in "0123456789abcdef" for c in expected_attestation_sha256):
        raise ValueError("ATTESTATION_DIGEST_INVALID")
    _assert_no_symlink_dir(paths.root, "GENERATION_ROOT")
    _validate_provenance_dir_links(paths.root)
    att_path = paths.root / "provenance" / "attestations" / f"{expected_attestation_sha256}.json"
    try:
        att_path.lstat()
    except FileNotFoundError as exc:
        raise ValueError("ATTESTATION_NOT_FOUND_OR_INVALID") from exc
    with _open_readonly_binary_nofollow(att_path, "ATTESTATION") as stream:
        att_raw = stream.read()
    try:
        att = json.loads(att_raw)
    except (UnicodeDecodeError, ValueError) as exc:
        raise ValueError("ATTESTATION_NOT_FOUND_OR_INVALID") from exc
    canonical_att = canonical_json(att).encode("utf-8")
    if att_raw != canonical_att or hashlib.sha256(canonical_att).hexdigest() != expected_attestation_sha256:
        raise ValueError("ATTESTATION_DIGEST_MISMATCH")
    required_fields = {
        "attestation_contract_version", "generation_id", "artifact_revision",
        "receipt_sha256", "artifacts", "reviewer_identity", "finding",
    }
    if not isinstance(att, dict) or not required_fields <= set(att):
        raise ValueError("ATTESTATION_SHAPE_INVALID")
    if (att["attestation_contract_version"] != 1
            or not isinstance(att["reviewer_identity"], str)
            or not att["reviewer_identity"].strip()
            or not isinstance(att["finding"], str)
            or not att["finding"].strip()):
        raise ValueError("ATTESTATION_REVIEW_EVIDENCE_INVALID")
    if not _is_approved_finding(att["finding"]):
        raise ValueError("ATTESTATION_FINDING_NOT_APPROVED")
    if att["generation_id"] != paths.root.name:
        raise ValueError("ATTESTATION_GENERATION_MISMATCH")
    receipt_sha = str(att["receipt_sha256"])
    verified_receipt = _verify_generation_receipt(paths, receipt_sha)
    receipt = verified_receipt.receipt
    if (att.get("artifact_revision") != receipt.get("artifact_revision")
            or receipt.get("artifacts") != att.get("artifacts")):
        raise ValueError("PROVENANCE_ARTIFACT_DIGEST_MISMATCH")
    return VerifiedGenerationAttestation(expected_attestation_sha256, paths.root.name, receipt_sha, receipt)
