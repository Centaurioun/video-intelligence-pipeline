"""Bounded, metadata-only P1 verifier for explicitly synthetic evidence.

This module does not authorize real admission. A synthetic trust-policy double
is mandatory, and every successful result is marked ``SYNTHETIC_ONLY``.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from gate0.identity import opaque_id
from gate0.split import relation_components

REF_VERSION = "vip_fvs.corpus_separation_ref.v1"
EVIDENCE_VERSION = "vip_fvs.corpus_separation_evidence.v1"
AUTH_VERSION = "vip_fvs.pilot_authorization.v2"
_ATTESTATION_SCHEMA_VERSION = "vip_fvs.corpus_separation_attestation.v1"
_REF_FIELDS = {"schema_version", "artifact_id", "artifact_schema_version", "canonical_content_sha256", "authorized_root_id", "issuer_policy_ref"}
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_ATTESTATION_INPUT_KEYS = (
    "schema_version", "corpus_id", "corpus_role", "excluded_corpus_ids", "excluded_label_versions",
    "gate0_eval_manifest_digest", "gate0_dev_manifest_digest", "gate0_inventory_digest",
    "gate0_split_allocation_digest", "gate0_eval_relation_digest", "gate0_dev_relation_digest",
    "gate0_label_version_digest", "source_authority_refs", "candidate_source_sha256",
    "candidate_revision_id", "candidate_authorization_digest", "candidate_relation_manifest_digest",
)
_ATTESTATION_FIELDS = frozenset(_ATTESTATION_INPUT_KEYS) | frozenset({
    "candidate_relation_coverage", "digest_intersection", "relation_component_intersection",
    "byte_disjoint_status", "declared_relations_status", "authenticity_status",
    "transform_equivalence_status", "judgment_separation_status", "checked_at",
    "deterministic_input_digest", "attestation_digest",
})
_COVERAGE_PROJECTION_KEYS = (
    "declared_universe_digest", "declared_node_count", "claimed_coverage_status", "method_ref",
)
_COVERAGE_FIELDS = frozenset(_COVERAGE_PROJECTION_KEYS) | frozenset({"verified_coverage_status"})
_ALLOWED_EVIDENCE_FIELDS = frozenset({
    "schema_version", "artifact_id", "evidence_state", "issuer_policy_ref", "run_id", "corpus_id",
    "inventory", "relation_inventory", "split", "evaluation_membership", "development_membership",
    "label_version_refs", "policy_rights_refs", "candidate", "candidate_relation", "trust",
})
_ALLOWED_TRUST_FIELDS = frozenset({
    "issuer_ref", "acceptance_ref", "revocation_ref", "accepted", "revoked",
    "accepted_producer_ids", "evidence_state",
})
_LINKED_EVIDENCE_KEYS = (
    "inventory", "relation_inventory", "split", "evaluation_membership", "development_membership",
)
_CANDIDATE_ALLOWED_FIELDS = frozenset({"revision_id", "source_sha256", "locator", "corpus_role"})
_CANDIDATE_REQUIRED_FIELDS = frozenset({"revision_id", "source_sha256"})
_INVENTORY_FIELDS = frozenset({"records", "digest", "run_id", "producer_id"})
_INVENTORY_ROW_FIELDS = frozenset({"revision_id", "source_sha256", "status"})
_INVENTORY_STATUSES = frozenset({"INCLUDED", "EXCLUDED", "NOT_OBSERVED"})
_RELATION_INVENTORY_FIELDS = frozenset({"nodes", "edges", "digest", "run_id", "producer_id"})
_SPLIT_FIELDS = frozenset({"allocations", "relation_inventory_digest", "run_id", "producer_id"})
_MEMBERSHIP_FIELDS = frozenset({"revision_ids", "count", "run_id", "producer_id"})
_LABEL_REF_FIELDS = frozenset({"artifact_id", "digest", "run_id", "producer_id"})
_RIGHTS_REF_FIELDS = frozenset({"artifact_id", "status", "run_id", "producer_id"})
_CANDIDATE_RELATION_FIELDS = frozenset({
    "nodes", "edges", "claimed_complete", "method_ref", "authorization_scope_digest",
    "run_id", "producer_id", "inventory_digest", "split_digest", "gate0_relation_digest",
})


@dataclass(frozen=True)
class _VerifiedInventory:
    inventory_obj: Mapping[str, Any]
    records: list[Mapping[str, Any]]
    included_ids: list[str]


@dataclass(frozen=True)
class _VerifiedGate0Graph:
    relation_inventory: Mapping[str, Any]
    split: Mapping[str, Any]
    role_ids: dict[str, set[str]]


@dataclass(frozen=True)
class _VerifiedSyntheticInputs:
    evidence: Mapping[str, Any]
    ref: dict[str, Any]
    authorization: Mapping[str, Any]
    checked_at: str
    candidate: Mapping[str, Any]
    inventory: _VerifiedInventory
    gate0: _VerifiedGate0Graph
    labels: list[Mapping[str, Any]]
    rights: list[Mapping[str, Any]]
    candidate_relation: Mapping[str, Any]


class CorpusSeparationError(ValueError):
    """Fail-closed P1 refusal, with a stable code in the message."""


def _refuse(code: str) -> CorpusSeparationError:
    return CorpusSeparationError(f"CORPUS_SEPARATION_{code}")


def canonical_bytes(value: Any) -> bytes:
    """Repository canonical JSON: UTF-8, sorted keys, compact and finite."""
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise _refuse("DECLARATION_INVALID") from exc


def _pairs_no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _refuse("DECLARATION_INVALID")
        result[key] = value
    return result


def parse_json(data: bytes | str) -> Any:
    try:
        text = data.decode("utf-8", errors="strict") if isinstance(data, bytes) else data
        value = json.loads(text, object_pairs_hook=_pairs_no_duplicates, parse_constant=lambda _x: (_ for _ in ()).throw(_refuse("DECLARATION_INVALID")))
    except CorpusSeparationError:
        raise
    except (UnicodeError, json.JSONDecodeError, TypeError) as exc:
        raise _refuse("DECLARATION_INVALID") from exc
    if canonical_bytes(value) != (data if isinstance(data, bytes) else data.encode("utf-8")):
        raise _refuse("DECLARATION_INVALID")
    return value


def _id(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 512


def _sha(value: Any) -> bool:
    return isinstance(value, str) and _SHA256.fullmatch(value) is not None


def parse_reference(value: Any) -> dict[str, Any]:
    if not isinstance(value, Mapping) or set(value) != _REF_FIELDS:
        raise _refuse("DECLARATION_INVALID")
    result = dict(value)
    if result["schema_version"] != REF_VERSION or result["artifact_schema_version"] != EVIDENCE_VERSION:
        raise _refuse("DECLARATION_INVALID")
    if not all(_id(result[k]) for k in ("artifact_id", "authorized_root_id", "issuer_policy_ref")) or not _sha(result["canonical_content_sha256"]):
        raise _refuse("DECLARATION_INVALID")
    return result


def _parse_relative_artifact_path(relative_path: Any) -> Path:
    _require(isinstance(relative_path, str) and bool(relative_path), "OUTPUT_PATH_INVALID")
    rel = Path(relative_path)
    _require(not rel.is_absolute(), "OUTPUT_PATH_INVALID")
    _require(not any(part in {"..", ""} for part in rel.parts), "OUTPUT_PATH_INVALID")
    return rel


def _walk_no_symlinks(base: Path, rel: Path) -> Path:
    current = base
    for part in rel.parts:
        current = current / part
        try:
            info = current.lstat()
        except OSError as exc:
            raise _refuse("EVIDENCE_INCOMPLETE") from exc
        _require(not stat.S_ISLNK(info.st_mode), "OUTPUT_PATH_INVALID")
    _require(stat.S_ISREG(current.lstat().st_mode), "OUTPUT_PATH_INVALID")
    return current


def _ensure_within_base_and_outside_protected(
    base: Path, current: Path, protected_roots: tuple[Path, ...],
) -> None:
    try:
        base_identity = str(base.resolve())
        candidate_identity = str(current.resolve())
        _require(os.path.commonpath((base_identity, candidate_identity)) == base_identity, "OUTPUT_PATH_INVALID")
        for protected in protected_roots:
            protected_identity = str(Path(protected).resolve())
            _require(
                os.path.commonpath((candidate_identity, protected_identity)) != protected_identity,
                "OUTPUT_PATH_INVALID",
            )
    except (OSError, ValueError) as exc:
        raise _refuse("OUTPUT_PATH_INVALID") from exc


def resolve_artifact(root: Path, relative_path: str, *, protected_roots: tuple[Path, ...] = ()) -> Path:
    """Resolve a regular metadata file below one preconfigured root; reject all symlink components."""
    base = Path(root)
    rel = _parse_relative_artifact_path(relative_path)
    _require(not base.is_symlink() and base.is_dir(), "OUTPUT_PATH_INVALID")
    current = _walk_no_symlinks(base, rel)
    _ensure_within_base_and_outside_protected(base, current, protected_roots)
    return current


def _open_absolute_directory_no_symlinks(path: Path) -> tuple[int, Path]:
    """Bind a configured directory to a descriptor while rejecting symlink components."""
    import errno
    import sys
    from ._sandbox_fs import open_directory_sandbox_fallback_darwin

    absolute = Path(os.path.abspath(path))
    directory_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    current_fd = -1
    try:
        try:
            current_fd = os.open(os.sep, directory_flags)
            for part in absolute.parts[1:]:
                next_fd = os.open(part, directory_flags, dir_fd=current_fd)
                os.close(current_fd)
                current_fd = next_fd
        except OSError as exc:
            if current_fd >= 0:
                os.close(current_fd)
                current_fd = -1
            if sys.platform == "darwin" and exc.errno in (errno.EPERM, errno.EACCES):
                current_fd, _ = open_directory_sandbox_fallback_darwin(
                    absolute.parts, flags=directory_flags
                )
            else:
                raise
        info = os.stat(absolute, follow_symlinks=False)
        opened = os.fstat(current_fd)
        if not stat.S_ISDIR(info.st_mode) or (info.st_dev, info.st_ino) != (opened.st_dev, opened.st_ino):
            raise _refuse("OUTPUT_PATH_INVALID")
        result, current_fd = current_fd, -1
        return result, absolute
    finally:
        if current_fd >= 0:
            os.close(current_fd)


def _open_relative_metadata(root_fd: int, relative_path: str, protected_ids: set[tuple[int, int]]) -> int:
    """Open a regular file relative to the already checked root descriptor."""
    rel = Path(relative_path)
    if not relative_path or rel.is_absolute() or any(part in {"", ".", ".."} for part in rel.parts):
        raise _refuse("OUTPUT_PATH_INVALID")
    current_fd = os.dup(root_fd)
    directory_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        if (os.fstat(current_fd).st_dev, os.fstat(current_fd).st_ino) in protected_ids:
            raise _refuse("OUTPUT_PATH_INVALID")
        for part in rel.parts[:-1]:
            next_fd = os.open(part, directory_flags, dir_fd=current_fd)
            os.close(current_fd)
            current_fd = next_fd
            info = os.fstat(current_fd)
            if (info.st_dev, info.st_ino) in protected_ids:
                raise _refuse("OUTPUT_PATH_INVALID")
        file_fd = os.open(rel.parts[-1], os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0), dir_fd=current_fd)
        if not stat.S_ISREG(os.fstat(file_fd).st_mode):
            os.close(file_fd)
            raise _refuse("OUTPUT_PATH_INVALID")
        return file_fd
    finally:
        os.close(current_fd)


def load_referenced_metadata(reference: Mapping[str, Any], roots: Mapping[str, Path], relative_path: str, *, protected_roots: tuple[Path, ...]) -> tuple[Path, Any]:
    """Load canonical JSON metadata only from the configured root named by Option R."""
    ref = parse_reference(reference)
    if not protected_roots:
        raise _refuse("EVIDENCE_INCOMPLETE")
    root = roots.get(ref["authorized_root_id"])
    if root is None:
        raise _refuse("EVIDENCE_INCOMPLETE")
    root_fd = -1
    protected_fds: list[int] = []
    try:
        root_fd, root_real = _open_absolute_directory_no_symlinks(Path(root))
        protected_real: list[Path] = []
        protected_ids: set[tuple[int, int]] = set()
        for protected_root in protected_roots:
            protected_fd, protected_path = _open_absolute_directory_no_symlinks(Path(protected_root))
            protected_fds.append(protected_fd)
            protected_real.append(protected_path)
            info = os.fstat(protected_fd)
            protected_ids.add((info.st_dev, info.st_ino))
            if os.path.commonpath((str(root_real), str(protected_path))) == str(protected_path):
                raise _refuse("OUTPUT_PATH_INVALID")
        # Keep this metadata-only path check after opening the configured roots.
        # File bytes are then read relative to the same verified directory fd.
        path = resolve_artifact(root, relative_path, protected_roots=protected_roots)
        fd = _open_relative_metadata(root_fd, relative_path, protected_ids)
        with os.fdopen(fd, "rb") as stream:
            raw = stream.read(4 * 1024 * 1024 + 1)
    except OSError as exc:
        raise _refuse("EVIDENCE_INCOMPLETE") from exc
    finally:
        if root_fd >= 0:
            os.close(root_fd)
        for protected_fd in protected_fds:
            os.close(protected_fd)
    if len(raw) > 4 * 1024 * 1024:
        raise _refuse("EVIDENCE_INCOMPLETE")
    value = parse_json(raw)
    if hashlib.sha256(raw).hexdigest() != ref["canonical_content_sha256"]:
        raise _refuse("EVIDENCE_INCOMPLETE")
    if not isinstance(value, dict) or value.get("schema_version") != ref["artifact_schema_version"]:
        raise _refuse("EVIDENCE_INCOMPLETE")
    return path, value


def authorization_scope_digest(authorization: Mapping[str, Any]) -> str:
    """Cycle-free scope digest omitting record_digest and the evidence reference."""
    excluded = {"record_digest", "corpus_separation_ref"}
    projection = {key: value for key, value in authorization.items() if key not in excluded}
    return hashlib.sha256(canonical_bytes(projection)).hexdigest()


def _digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _require(condition: bool, code: str) -> None:
    if not condition:
        raise _refuse(code)


def _attestation_digest(value: Mapping[str, Any]) -> str:
    body = dict(value)
    body.pop("attestation_digest", None)
    return _digest(body)


def _validate_coverage_projection(coverage: Any) -> dict[str, Any]:
    _require(isinstance(coverage, Mapping), "ATTESTATION_DIGEST_MISMATCH")
    _require(set(coverage) == _COVERAGE_FIELDS, "ATTESTATION_DIGEST_MISMATCH")
    _require(_sha(coverage.get("declared_universe_digest")), "ATTESTATION_DIGEST_MISMATCH")
    node_count = coverage.get("declared_node_count")
    _require(isinstance(node_count, int) and not isinstance(node_count, bool), "ATTESTATION_DIGEST_MISMATCH")
    _require(node_count >= 0, "ATTESTATION_DIGEST_MISMATCH")
    _require(coverage.get("claimed_coverage_status") == "COMPLETE", "ATTESTATION_DIGEST_MISMATCH")
    _require(_id(coverage.get("method_ref")), "ATTESTATION_DIGEST_MISMATCH")
    _require(coverage.get("verified_coverage_status") == "VERIFIED_SYNTHETIC", "ATTESTATION_DIGEST_MISMATCH")
    return {key: coverage[key] for key in _COVERAGE_PROJECTION_KEYS}


def validate_attestation(attestation: Mapping[str, Any]) -> None:
    _require(isinstance(attestation, Mapping), "ATTESTATION_DIGEST_MISMATCH")
    _require(set(attestation) == _ATTESTATION_FIELDS, "ATTESTATION_DIGEST_MISMATCH")
    _require(attestation.get("schema_version") == _ATTESTATION_SCHEMA_VERSION, "ATTESTATION_DIGEST_MISMATCH")
    try:
        expected_digest = _attestation_digest(attestation)
    except CorpusSeparationError as exc:
        raise _refuse("ATTESTATION_DIGEST_MISMATCH") from exc
    _require(attestation.get("attestation_digest") == expected_digest, "ATTESTATION_DIGEST_MISMATCH")
    _require(set(_ATTESTATION_INPUT_KEYS).issubset(attestation), "ATTESTATION_DIGEST_MISMATCH")
    projection = {key: attestation[key] for key in _ATTESTATION_INPUT_KEYS}
    projection["candidate_relation_coverage"] = _validate_coverage_projection(
        attestation.get("candidate_relation_coverage"),
    )
    _require(attestation.get("deterministic_input_digest") == _digest(projection), "ATTESTATION_DIGEST_MISMATCH")


def _verify_authorization_reference(
    reference: Mapping[str, Any], authorization: Mapping[str, Any],
) -> dict[str, Any]:
    ref = parse_reference(reference)
    _require(isinstance(authorization, Mapping), "EVIDENCE_INCOMPLETE")
    _require(authorization.get("schema_version") == AUTH_VERSION, "EVIDENCE_INCOMPLETE")
    try:
        authorization_ref = parse_reference(authorization.get("corpus_separation_ref"))
    except CorpusSeparationError as exc:
        raise _refuse("EVIDENCE_INCOMPLETE") from exc
    _require(authorization_ref == ref, "EVIDENCE_INCOMPLETE")
    return ref


def _verify_trust_block(trust: Any) -> Mapping[str, Any]:
    _require(isinstance(trust, Mapping), "EVIDENCE_INCOMPLETE")
    _require(set(trust).issubset(_ALLOWED_TRUST_FIELDS), "EVIDENCE_INCOMPLETE")
    _require(trust.get("evidence_state", "SYNTHETIC_ONLY") == "SYNTHETIC_ONLY", "EVIDENCE_INCOMPLETE")
    _require(_id(trust.get("issuer_ref")), "EVIDENCE_INCOMPLETE")
    _require(_id(trust.get("acceptance_ref")), "EVIDENCE_INCOMPLETE")
    _require(_id(trust.get("revocation_ref")), "EVIDENCE_INCOMPLETE")
    _require(trust.get("accepted") is True, "EVIDENCE_INCOMPLETE")
    _require(trust.get("revoked") is False, "EVIDENCE_INCOMPLETE")
    return trust


def _verify_evidence_envelope(
    evidence: Mapping[str, Any], ref: Mapping[str, Any],
) -> Mapping[str, Any]:
    _require(isinstance(evidence, Mapping), "EVIDENCE_INCOMPLETE")
    _require(evidence.get("schema_version") == EVIDENCE_VERSION, "EVIDENCE_INCOMPLETE")
    _require(set(evidence).issubset(_ALLOWED_EVIDENCE_FIELDS), "DECLARATION_INVALID")
    _require(evidence.get("evidence_state") == "SYNTHETIC_ONLY", "EVIDENCE_INCOMPLETE")
    _require(evidence.get("artifact_id") == ref["artifact_id"], "EVIDENCE_INCOMPLETE")
    _require(ref["canonical_content_sha256"] == _digest(evidence), "EVIDENCE_INCOMPLETE")
    trust = _verify_trust_block(evidence.get("trust"))
    _require(ref["issuer_policy_ref"] == evidence.get("issuer_policy_ref"), "EVIDENCE_INCOMPLETE")
    return trust


def _verify_trust_policy_decision(
    evidence: Mapping[str, Any],
    ref: Mapping[str, Any],
    trust: Mapping[str, Any],
    trust_policy: Callable[[Mapping[str, Any], Mapping[str, Any]], Mapping[str, Any] | None] | None,
) -> None:
    # This injectable is a synthetic test double seam, never a real trust anchor.
    try:
        decision = trust_policy(evidence, ref) if callable(trust_policy) else None
    except Exception as exc:
        raise _refuse("EVIDENCE_INCOMPLETE") from exc
    expected_decision = {
        "issuer_ref": trust.get("issuer_ref"), "issuer_policy_ref": ref["issuer_policy_ref"],
        "artifact_id": ref["artifact_id"], "canonical_content_sha256": ref["canonical_content_sha256"],
        "run_id": evidence.get("run_id"), "accepted_producer_ids": trust.get("accepted_producer_ids"),
        "acceptance_ref": trust.get("acceptance_ref"), "revocation_ref": trust.get("revocation_ref"),
        "accepted": True, "revoked": False, "evidence_state": "SYNTHETIC_ONLY",
    }
    _require(isinstance(decision, Mapping), "EVIDENCE_INCOMPLETE")
    _require(dict(decision) == expected_decision, "EVIDENCE_INCOMPLETE")
    _require(_id(evidence.get("run_id")), "EVIDENCE_INCOMPLETE")
    _require(_id(evidence.get("corpus_id")), "EVIDENCE_INCOMPLETE")


def _verify_checked_at(checked_at: str) -> None:
    try:
        observed_time = datetime.fromisoformat(checked_at.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as exc:
        raise _refuse("DECLARATION_INVALID") from exc
    _require(observed_time.tzinfo is not None, "DECLARATION_INVALID")
    _require(observed_time.utcoffset() is not None, "DECLARATION_INVALID")


def _is_linked_child(child: Any, run_id: str, accepted_producers: list[str]) -> bool:
    if not isinstance(child, Mapping):
        return False
    return child.get("run_id") == run_id and child.get("producer_id") in accepted_producers


def _verify_child_linkage(evidence: Mapping[str, Any], accepted_producers: list[str]) -> None:
    run_id = evidence["run_id"]
    for key in _LINKED_EVIDENCE_KEYS:
        _require(_is_linked_child(evidence.get(key), run_id, accepted_producers), "EVIDENCE_INCOMPLETE")
    _require(
        _is_linked_child(evidence.get("candidate_relation"), run_id, accepted_producers),
        "RELATION_COVERAGE_UNVERIFIED",
    )
    for key in ("label_version_refs", "policy_rights_refs"):
        rows = evidence.get(key)
        if key == "label_version_refs" and not rows:
            continue
        _require(isinstance(rows, list) and bool(rows), "EVIDENCE_INCOMPLETE")
        _require(all(_is_linked_child(row, run_id, accepted_producers) for row in rows), "EVIDENCE_INCOMPLETE")


def _verify_required_sections_and_linkage(
    evidence: Mapping[str, Any], trust: Mapping[str, Any],
) -> None:
    _require(evidence.get("evaluation_membership") is not None, "ATTESTATION_REQUIRED")
    _require(evidence.get("development_membership") is not None, "ATTESTATION_REQUIRED")
    _require("candidate" in evidence, "CANDIDATE_IDENTITY_REQUIRED")
    _require(set(evidence) == _ALLOWED_EVIDENCE_FIELDS, "EVIDENCE_INCOMPLETE")
    accepted_producers = trust.get("accepted_producer_ids", ())
    _require(isinstance(accepted_producers, list) and bool(accepted_producers), "EVIDENCE_INCOMPLETE")
    _require(all(_id(producer) for producer in accepted_producers), "EVIDENCE_INCOMPLETE")
    _verify_child_linkage(evidence, accepted_producers)


def _verify_candidate(
    evidence: Mapping[str, Any], authorization: Mapping[str, Any],
) -> Mapping[str, Any]:
    candidate = evidence.get("candidate")
    _require(isinstance(candidate, Mapping), "CANDIDATE_IDENTITY_REQUIRED")
    _require(set(candidate).issubset(_CANDIDATE_ALLOWED_FIELDS), "DECLARATION_INVALID")
    _require(_CANDIDATE_REQUIRED_FIELDS.issubset(candidate), "DECLARATION_INVALID")
    _require(
        all(isinstance(candidate[key], str) for key in ("locator", "corpus_role") if key in candidate),
        "DECLARATION_INVALID",
    )
    _require(
        all(isinstance(candidate[key], str) for key in ("revision_id", "source_sha256")),
        "DECLARATION_INVALID",
    )
    _require(_id(candidate.get("revision_id")), "CANDIDATE_IDENTITY_REQUIRED")
    if "corpus_role" in candidate:
        _require(candidate["corpus_role"] == "GATE3_PILOT_CANDIDATE", "DECLARATION_INVALID")
    _require(_sha(candidate.get("source_sha256")), "DECLARATION_INVALID")
    _require(authorization.get("source_revision_id") == candidate["revision_id"], "CANDIDATE_IDENTITY_REQUIRED")
    _require(authorization.get("source_sha256") == candidate["source_sha256"], "CANDIDATE_IDENTITY_REQUIRED")
    return candidate


def _validate_inventory_row(row: Any) -> None:
    _require(isinstance(row, Mapping), "EVIDENCE_INCOMPLETE")
    _require(set(row) == _INVENTORY_ROW_FIELDS, "EVIDENCE_INCOMPLETE")
    _require(_id(row.get("revision_id")), "EVIDENCE_INCOMPLETE")
    _require(_sha(row.get("source_sha256")), "EVIDENCE_INCOMPLETE")
    _require(row.get("status") in _INVENTORY_STATUSES, "EVIDENCE_INCOMPLETE")


def _verify_inventory(evidence: Mapping[str, Any]) -> _VerifiedInventory:
    inventory_obj = evidence.get("inventory")
    _require(isinstance(inventory_obj, Mapping), "EVIDENCE_INCOMPLETE")
    records = inventory_obj.get("records")
    _require(isinstance(records, list) and bool(records), "EVIDENCE_INCOMPLETE")
    _require(set(inventory_obj) == _INVENTORY_FIELDS, "DECLARATION_INVALID")
    _require(inventory_obj.get("digest") == _digest(records), "EVIDENCE_INCOMPLETE")
    included_ids: list[str] = []
    byte_digests: dict[str, str] = {}
    for row in records:
        _validate_inventory_row(row)
        _require(row["revision_id"] not in byte_digests, "EVIDENCE_INCOMPLETE")
        byte_digests[row["revision_id"]] = row["source_sha256"]
        if row["status"] == "INCLUDED":
            included_ids.append(row["revision_id"])
    _require(bool(included_ids) and len(included_ids) == len(set(included_ids)), "EVIDENCE_INCOMPLETE")
    return _VerifiedInventory(inventory_obj=inventory_obj, records=records, included_ids=included_ids)


def _is_valid_edge(edge: Any) -> bool:
    if not isinstance(edge, list) or len(edge) != 2:
        return False
    return _id(edge[0]) and _id(edge[1])


def _verify_graph_nodes_and_edges(nodes: Any, edges: Any, refusal_code: str) -> None:
    _require(isinstance(nodes, list) and isinstance(edges, list), refusal_code)
    _require(all(_id(node) for node in nodes), refusal_code)
    _require(len(nodes) == len(set(nodes)), refusal_code)
    _require(all(_is_valid_edge(edge) for edge in edges), refusal_code)


def _verify_relation_inventory(
    evidence: Mapping[str, Any], included_ids: list[str],
) -> tuple[Mapping[str, Any], tuple[tuple[str, ...], ...]]:
    rel = evidence.get("relation_inventory")
    _require(isinstance(rel, Mapping), "EVIDENCE_INCOMPLETE")
    _require(isinstance(rel.get("nodes"), list) and isinstance(rel.get("edges"), list), "EVIDENCE_INCOMPLETE")
    _require(set(rel) == _RELATION_INVENTORY_FIELDS, "DECLARATION_INVALID")
    _verify_graph_nodes_and_edges(rel["nodes"], rel["edges"], "EVIDENCE_INCOMPLETE")
    _require(set(rel["nodes"]) == set(included_ids), "EVIDENCE_INCOMPLETE")
    _require(rel.get("digest") == _digest({"nodes": rel["nodes"], "edges": rel["edges"]}), "EVIDENCE_INCOMPLETE")
    try:
        components = relation_components(included_ids, [tuple(edge) for edge in rel["edges"]])
    except (ValueError, TypeError) as exc:
        raise _refuse("EVIDENCE_INCOMPLETE") from exc
    return rel, components


def _build_component_map(components: tuple[tuple[str, ...], ...]) -> tuple[dict[str, str], set[str]]:
    comp_id_for: dict[str, str] = {}
    expected_ids: set[str] = set()
    for component in components:
        component_id = opaque_id("component", tuple(sorted(component)))
        expected_ids.add(component_id)
        for revision in component:
            comp_id_for[revision] = component_id
    return comp_id_for, expected_ids


def _verify_split_allocations(
    evidence: Mapping[str, Any],
    rel: Mapping[str, Any],
    components: tuple[tuple[str, ...], ...],
) -> _VerifiedGate0Graph:
    comp_id_for, expected_component_ids = _build_component_map(components)
    split = evidence.get("split")
    _require(isinstance(split, Mapping), "EVIDENCE_INCOMPLETE")
    _require(split.get("relation_inventory_digest") == rel["digest"], "EVIDENCE_INCOMPLETE")
    _require(isinstance(split.get("allocations"), Mapping), "EVIDENCE_INCOMPLETE")
    _require(set(split) == _SPLIT_FIELDS, "DECLARATION_INVALID")
    allocations = split["allocations"]
    _require(set(allocations) == expected_component_ids, "EVIDENCE_INCOMPLETE")
    role_ids: dict[str, set[str]] = {"EVALUATION": set(), "DEVELOPMENT": set()}
    for revision, component_id in comp_id_for.items():
        role = allocations.get(component_id)
        _require(isinstance(role, str) and role in role_ids, "EVIDENCE_INCOMPLETE")
        role_ids[role].add(revision)
    _require(bool(role_ids["EVALUATION"]) and bool(role_ids["DEVELOPMENT"]), "EVIDENCE_INCOMPLETE")
    _require(role_ids["EVALUATION"].isdisjoint(role_ids["DEVELOPMENT"]), "EVIDENCE_INCOMPLETE")
    return _VerifiedGate0Graph(relation_inventory=rel, split=split, role_ids=role_ids)


def _verify_memberships(evidence: Mapping[str, Any], role_ids: Mapping[str, set[str]]) -> None:
    for role, key in (("EVALUATION", "evaluation_membership"), ("DEVELOPMENT", "development_membership")):
        _require(evidence.get(key) is not None, "ATTESTATION_REQUIRED")
        membership = evidence[key]
        _require(isinstance(membership, Mapping), "EVIDENCE_INCOMPLETE")
        _require(isinstance(membership.get("revision_ids"), list), "EVIDENCE_INCOMPLETE")
        _require(set(membership) == _MEMBERSHIP_FIELDS, "DECLARATION_INVALID")
        values = membership["revision_ids"]
        _require(all(_id(value) for value in values), "EVIDENCE_INCOMPLETE")
        _require(len(values) == len(set(values)), "EVIDENCE_INCOMPLETE")
        _require(set(values) == role_ids[role], "EVIDENCE_INCOMPLETE")
        _require(type(membership.get("count")) is int, "EVIDENCE_INCOMPLETE")
        _require(membership["count"] == len(values), "EVIDENCE_INCOMPLETE")


def _has_exact_keys(value: Any, expected: frozenset[str]) -> bool:
    return isinstance(value, Mapping) and set(value) == expected


def _is_valid_label_ref(row: Any) -> bool:
    if not isinstance(row, Mapping):
        return False
    return _id(row.get("artifact_id")) and _sha(row.get("digest"))


def _is_allowed_rights_ref(row: Any) -> bool:
    return isinstance(row, Mapping) and row.get("status") == "ALLOW"


def _verify_labels_and_rights(
    evidence: Mapping[str, Any],
) -> tuple[list[Mapping[str, Any]], list[Mapping[str, Any]]]:
    labels = evidence.get("label_version_refs")
    rights = evidence.get("policy_rights_refs")
    if isinstance(labels, list):
        _require(all(_has_exact_keys(row, _LABEL_REF_FIELDS) for row in labels), "LABEL_VERSION_UNBOUND")
    if isinstance(rights, list):
        _require(all(_has_exact_keys(row, _RIGHTS_REF_FIELDS) for row in rights), "EVIDENCE_INCOMPLETE")
    _require(isinstance(labels, list) and bool(labels), "LABEL_VERSION_UNBOUND")
    _require(all(_is_valid_label_ref(row) for row in labels), "LABEL_VERSION_UNBOUND")
    _require(isinstance(rights, list) and bool(rights), "EVIDENCE_INCOMPLETE")
    _require(all(_is_allowed_rights_ref(row) for row in rights), "EVIDENCE_INCOMPLETE")
    return labels, rights


def _verify_candidate_relation_envelope(
    candidate_relation: Any,
    authorization: Mapping[str, Any],
    inventory: _VerifiedInventory,
    gate0: _VerifiedGate0Graph,
) -> None:
    _require(isinstance(candidate_relation, Mapping), "RELATION_COVERAGE_UNVERIFIED")
    _require(candidate_relation.get("claimed_complete") is True, "RELATION_COVERAGE_UNVERIFIED")
    _require(_id(candidate_relation.get("method_ref")), "RELATION_COVERAGE_UNVERIFIED")
    _require(set(candidate_relation) == _CANDIDATE_RELATION_FIELDS, "RELATION_COVERAGE_UNVERIFIED")
    _require(
        candidate_relation.get("authorization_scope_digest") == authorization_scope_digest(authorization),
        "RELATION_COVERAGE_UNVERIFIED",
    )
    _require(
        candidate_relation.get("inventory_digest") == inventory.inventory_obj["digest"],
        "RELATION_COVERAGE_UNVERIFIED",
    )
    _require(candidate_relation.get("split_digest") == _digest(gate0.split), "RELATION_COVERAGE_UNVERIFIED")
    _require(
        candidate_relation.get("gate0_relation_digest") == gate0.relation_inventory["digest"],
        "RELATION_COVERAGE_UNVERIFIED",
    )
    _verify_graph_nodes_and_edges(
        candidate_relation.get("nodes"), candidate_relation.get("edges"), "RELATION_COVERAGE_UNVERIFIED",
    )


def _verify_candidate_relation_coverage(
    candidate_relation: Mapping[str, Any], included_ids: list[str], candidate_revision_id: str,
) -> None:
    cr_node_set = set(candidate_relation["nodes"])
    _require(cr_node_set.issuperset(set(included_ids) | {candidate_revision_id}), "RELATION_COVERAGE_UNVERIFIED")
    _require(all(set(edge).issubset(cr_node_set) for edge in candidate_relation["edges"]), "RELATION_COVERAGE_UNVERIFIED")


def _verify_no_digest_collision(records: list[Mapping[str, Any]], candidate_sha256: str) -> None:
    for row in records:
        if row["status"] == "INCLUDED" and row["source_sha256"] == candidate_sha256:
            raise _refuse("DIGEST_COLLISION")


def _verify_graph_disjointness(
    candidate_relation: Mapping[str, Any],
    candidate_revision_id: str,
    included_ids: list[str],
    role_ids: Mapping[str, set[str]],
) -> None:
    try:
        graph_components = relation_components(
            candidate_relation["nodes"], [tuple(edge) for edge in candidate_relation["edges"]],
        )
    except (ValueError, TypeError) as exc:
        raise _refuse("RELATION_COVERAGE_UNVERIFIED") from exc
    candidate_group = next(group for group in graph_components if candidate_revision_id in group)
    for group in graph_components:
        members = set(group)
        crosses_splits = bool(members & role_ids["EVALUATION"]) and bool(members & role_ids["DEVELOPMENT"])
        _require(not crosses_splits, "GROUP_COLLISION")
    _require(not (set(candidate_group) & set(included_ids)), "GROUP_COLLISION")


def _assemble_attestation(inputs: _VerifiedSyntheticInputs) -> dict[str, Any]:
    eval_digest = _digest(inputs.evidence["evaluation_membership"])
    dev_digest = _digest(inputs.evidence["development_membership"])
    cr_nodes = inputs.candidate_relation["nodes"]
    coverage = {
        "declared_universe_digest": _digest(sorted(cr_nodes)), "declared_node_count": len(cr_nodes),
        "claimed_coverage_status": "COMPLETE", "method_ref": inputs.candidate_relation["method_ref"],
        "verified_coverage_status": "VERIFIED_SYNTHETIC",
    }
    values: dict[str, Any] = {
        "schema_version": _ATTESTATION_SCHEMA_VERSION, "corpus_id": inputs.evidence["corpus_id"],
        "corpus_role": "GATE3_PILOT_CANDIDATE", "excluded_corpus_ids": ["GATE0_EVALUATION", "GATE0_DEVELOPMENT"],
        "excluded_label_versions": inputs.labels, "gate0_eval_manifest_digest": eval_digest,
        "gate0_dev_manifest_digest": dev_digest, "gate0_inventory_digest": inputs.inventory.inventory_obj["digest"],
        "gate0_split_allocation_digest": _digest(inputs.gate0.split),
        "gate0_eval_relation_digest": inputs.gate0.relation_inventory["digest"],
        "gate0_dev_relation_digest": inputs.gate0.relation_inventory["digest"],
        "gate0_label_version_digest": _digest(inputs.labels),
        "source_authority_refs": {"issuer_policy_ref": inputs.ref["issuer_policy_ref"], "rights": inputs.rights, "run_id": inputs.evidence["run_id"]},
        "candidate_source_sha256": inputs.candidate["source_sha256"], "candidate_revision_id": inputs.candidate["revision_id"],
        "candidate_authorization_digest": authorization_scope_digest(inputs.authorization),
        "candidate_relation_manifest_digest": _digest(inputs.candidate_relation),
        "candidate_relation_coverage": coverage, "digest_intersection": [], "relation_component_intersection": [],
        "byte_disjoint_status": "VERIFIED_DISJOINT_SYNTHETIC", "declared_relations_status": "VERIFIED_DISJOINT_SYNTHETIC",
        "authenticity_status": "SYNTHETIC_TRUST_DOUBLE_ONLY", "transform_equivalence_status": "NOT_OBSERVED",
        "judgment_separation_status": "NOT_OBSERVED", "checked_at": inputs.checked_at,
    }
    projection = {key: values[key] for key in _ATTESTATION_INPUT_KEYS}
    projection["candidate_relation_coverage"] = {key: coverage[key] for key in _COVERAGE_PROJECTION_KEYS}
    values["deterministic_input_digest"] = _digest(projection)
    values["attestation_digest"] = _attestation_digest(values)
    validate_attestation(values)
    return values


def verify_synthetic(
    evidence: Mapping[str, Any], reference: Mapping[str, Any], *, authorization: Mapping[str, Any],
    checked_at: str, trust_policy: Callable[[Mapping[str, Any], Mapping[str, Any]], Mapping[str, Any] | None] | None = None,
) -> dict[str, Any]:
    """Verify one complete synthetic fixture. Never emits real-admission authority."""
    ref = _verify_authorization_reference(reference, authorization)
    trust = _verify_evidence_envelope(evidence, ref)
    _verify_trust_policy_decision(evidence, ref, trust, trust_policy)
    _verify_checked_at(checked_at)
    _verify_required_sections_and_linkage(evidence, trust)
    candidate = _verify_candidate(evidence, authorization)
    inventory = _verify_inventory(evidence)
    rel, components = _verify_relation_inventory(evidence, inventory.included_ids)
    gate0 = _verify_split_allocations(evidence, rel, components)
    _verify_memberships(evidence, gate0.role_ids)
    labels, rights = _verify_labels_and_rights(evidence)
    candidate_relation = evidence["candidate_relation"]
    _verify_candidate_relation_envelope(candidate_relation, authorization, inventory, gate0)
    _verify_candidate_relation_coverage(candidate_relation, inventory.included_ids, candidate["revision_id"])
    _verify_no_digest_collision(inventory.records, candidate["source_sha256"])
    _verify_graph_disjointness(candidate_relation, candidate["revision_id"], inventory.included_ids, gate0.role_ids)
    return _assemble_attestation(_VerifiedSyntheticInputs(
        evidence=evidence,
        ref=ref,
        authorization=authorization,
        checked_at=checked_at,
        candidate=candidate,
        inventory=inventory,
        gate0=gate0,
        labels=labels,
        rights=rights,
        candidate_relation=candidate_relation,
    ))
