"""Supervised, process-owned sessions for explicitly selected local V2 serving.

The public entry point accepts only operator selection and one independently pinned
startup configuration. Proof parsing, model ownership and per-session accounting
belong to the spawned child; no authority objects are sent over IPC.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import multiprocessing
from multiprocessing.connection import Connection
import math
import os
from pathlib import Path
import subprocess
import threading
import time
from types import SimpleNamespace
import json
from typing import Mapping

from gate0.canonical_json import canonical_bytes
from ._video_handle_store import VideoRevisionHandleStore


_MAX_SESSION_SECONDS = 60.0
_TERMINATION_GRACE_SECONDS = 2.0
_MAX_QUERIES = 3
_MAX_ENCODED_INPUTS = 16
_MAX_RSS_BYTES = 6 * 1024**3
_MAX_MPS_DRIVER_BYTES = 8 * 1024**3
_MAX_TEMP_BYTES = 64 * 1024**2
_MAX_QUERY_CHARS = 16_384
_MAX_TOP_K = 100


class LocalV2SessionError(ValueError):
    """A supervised local V2 session failed closed."""


def _read_config(raw: bytes, expected_sha256: str) -> bytes:
    if (type(raw) is not bytes or type(expected_sha256) is not str or len(expected_sha256) != 64
            or any(ch not in "0123456789abcdef" for ch in expected_sha256)):
        raise LocalV2SessionError("LOCAL_V2_STARTUP_CONFIG_IDENTITY_INVALID")
    if len(raw) > 1024 * 1024 or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise LocalV2SessionError("LOCAL_V2_STARTUP_CONFIG_DIGEST_MISMATCH")
    return raw


@dataclass(frozen=True)
class _ChildStartup:
    config_bytes: bytes
    expected_config_sha256: str
    local_v2_selected: bool
    test_fixture: bool = False


def _serve_child(connection: Connection, startup: _ChildStartup) -> None:
    """Child entry point. It receives canonical paths and pins, never proof objects."""
    started = time.monotonic()
    context = None
    try:
        if startup.local_v2_selected is not True:
            raise LocalV2SessionError("LOCAL_V2_OPERATOR_SELECTION_REQUIRED")
        if startup.test_fixture is True:
            context = _open_private_model_free_fixture_context()
        else:
            raw = _read_config(startup.config_bytes, startup.expected_config_sha256)
            from .local_v2_authority import load_local_v2_startup_config

            config = load_local_v2_startup_config(raw, expected_config_sha256=startup.expected_config_sha256)
            context = _open_production_context(
                config, started=started,
                before_construct=lambda max_seconds, elapsed, authority_remaining: connection.send({
                    "kind": "constructing", "max_wall_clock_seconds": max_seconds,
                    "elapsed_seconds": elapsed,
                    "authority_remaining_seconds": authority_remaining,
                }),
            )
        limits = context.limits
        connection.send({"kind": "ready", "max_wall_clock_seconds": limits["max_wall_clock_seconds"]})
        query_count = 0
        encoded_inputs = 0
        while True:
            if time.monotonic() - started >= min(_MAX_SESSION_SECONDS, limits["max_wall_clock_seconds"]):
                raise LocalV2SessionError("LOCAL_V2_SESSION_EXPIRED")
            # Use a bounded wait instead of a blocking recv so an idle session
            # releases its child-owned model when the signed wall-clock budget
            # expires. A deadline check before recv alone cannot interrupt an
            # otherwise silent parent connection.
            remaining = min(
                _MAX_SESSION_SECONDS - (time.monotonic() - started),
                limits["max_wall_clock_seconds"] - (time.monotonic() - started),
            )
            if remaining <= 0 or not connection.poll(remaining):
                raise LocalV2SessionError("LOCAL_V2_SESSION_EXPIRED")
            message = connection.recv()
            if not isinstance(message, dict) or message.get("kind") not in {"search", "close"}:
                raise LocalV2SessionError("LOCAL_V2_IPC_MESSAGE_INVALID")
            if message["kind"] == "close":
                connection.send({"kind": "closed"})
                return
            query = message.get("query")
            top_k = message.get("top_k")
            if (type(query) is not str or not query.strip() or len(query) > _MAX_QUERY_CHARS
                    or type(top_k) is not int or not 1 <= top_k <= _MAX_TOP_K):
                raise LocalV2SessionError("LOCAL_V2_QUERY_INVALID")
            if type(context) is _ProductionContext:
                _require_exact_query_commitment(context, query)
            if query_count >= limits["max_queries"] or encoded_inputs + 1 > limits["max_encoded_inputs"]:
                raise LocalV2SessionError("LOCAL_V2_SESSION_BUDGET_EXCEEDED")
            # Reserve before encoder entry; failures never refund an attempted input.
            query_count += 1
            encoded_inputs += 1
            result = _search_context(context, query=query, top_k=top_k)
            _enforce_sampled_resources(context, started)
            if type(context) is _ProductionContext:
                _require_production_authority_unexpired(context, datetime.now(timezone.utc))
            if time.monotonic() - started >= min(_MAX_SESSION_SECONDS, limits["max_wall_clock_seconds"]):
                raise LocalV2SessionError("LOCAL_V2_RESULT_AFTER_EXPIRY")
            connection.send({"kind": "result", "result": dict(result)})
    except EOFError:
        return
    except BaseException as exc:
        try:
            code = str(exc).partition(":")[0]
            if not code or len(code) > 120 or not code.replace("_", "").replace("-", "").isalnum():
                code = "LOCAL_V2_SESSION_FAILED"
            connection.send({"kind": "error", "code": code})
        except (BrokenPipeError, OSError):
            pass
    finally:
        try:
            handle_store = getattr(context, "handle_store", None)
            if handle_store is not None:
                handle_store.close()
        finally:
            try:
                connection.close()
            finally:
                context = None


def _open_production_context(config: object, *, started: float | None = None,
                             before_construct: object = None) -> object:
    """Independently verify startup authority and construct one child-owned runtime."""
    from persistent_local_index.video_persistence import video_revision_paths
    from . import local_v2_authority as authority
    from . import ordinary_v2_admission as ordinary
    from .eg2_candidate_identity import load_local_v2_serving_binding
    from .eg2_model_loader import load_controlled_local_eg2_v2_runtime
    from .pilot_runtime import verify_qualified_technical_identity

    if type(config) is not authority.LocalV2StartupConfig:
        raise LocalV2SessionError("LOCAL_V2_STARTUP_CONFIG_UNVERIFIED")
    now = datetime.now(timezone.utc)
    commitment_raw = _read_pinned_file(config.admission_expectation_path, config.admission_expectation_sha256)
    try:
        commitment_doc = json.loads(commitment_raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LocalV2SessionError("LOCAL_V2_ADMISSION_EXPECTATION_INVALID") from exc
    commitment = ordinary.OrdinaryV2AdmissionCommitmentV1.from_mapping(commitment_doc)
    if canonical_bytes(commitment_doc) != commitment_raw:
        raise LocalV2SessionError("LOCAL_V2_ADMISSION_EXPECTATION_NONCANONICAL")
    if (config.source_rights_trust_config_sha256 != commitment.source_rights_trust_config_sha256
            or config.source_rights_trust_status_sha256 != commitment.source_rights_trust_status_sha256
            or config.output_trust_config_sha256 != commitment.output_trust_config_sha256
            or config.output_trust_status_sha256 != commitment.output_trust_status_sha256):
        raise LocalV2SessionError("LOCAL_V2_ADMISSION_TRUST_PIN_MISMATCH")
    owner_manifest = _read_pinned_file(config.owner_manifest_path, config.owner_manifest_sha256)
    if hashlib.sha256(owner_manifest).hexdigest() != commitment.owner_manifest_sha256:
        raise LocalV2SessionError("LOCAL_V2_OWNER_MANIFEST_MISMATCH")
    policy = _read_pinned_file(config.admission_policy_path, config.admission_policy_sha256)
    if not policy:
        raise LocalV2SessionError("LOCAL_V2_ADMISSION_POLICY_EMPTY")
    binding = load_local_v2_serving_binding(
        config.serving_binding_path, expected_digest=config.serving_binding_sha256,
    )
    _verify_application_identity(binding.canonical_record())
    technical = verify_qualified_technical_identity(
        preflight_path=config.qualification_preflight_path,
        expected_preflight_sha256=config.qualification_preflight_sha256,
        receipt_path=config.qualification_receipt_path,
        binding_path=config.historical_binding_path,
    )
    grant_raw = _read_pinned_file(config.grant_path, config.grant_sha256)
    grant_envelope = _parse_grant(grant_raw)
    scope = grant_envelope.payload.scope
    from .source_authority.contracts import LocalV2ServingExactQueryScope
    if type(scope) is not LocalV2ServingExactQueryScope:
        raise LocalV2SessionError("LOCAL_V2_GRANT_SCOPE_INVALID")
    serving_trust = _load_trust_snapshot(
        config.trust_config_path, config.trust_config_sha256, config.trust_status_path,
        config.trust_status_sha256, issuer_ref=grant_envelope.payload.issuer_ref,
        fingerprint=grant_envelope.payload.issuer_fingerprint, purpose="LOCAL_V2_SERVING", now=now,
    )
    grant = authority.verify_local_v2_serving_grant(
        grant_raw, expected_grant_sha256=config.grant_sha256,
        expected_trust_config_sha256=config.trust_config_sha256,
        expected_status_sha256=config.trust_status_sha256,
        expected_commitments=scope.to_dict(), trust=serving_trust, now_utc=now,
    )
    authority.require_production_local_v2_grant(grant)
    paths = video_revision_paths(config.index_root_path, commitment.generation_id, commitment.revision_id)
    handle_store = VideoRevisionHandleStore(max_entries=4)
    try:
        admission = _read_ordinary_snapshot(config, commitment, now, handle_store=handle_store)
        if type(admission) is not tuple or len(admission) != 8:
            raise LocalV2SessionError("LOCAL_V2_ADMISSION_SNAPSHOT_CONTRACT_INVALID")
        snapshot, capability, rights, output, rights_trust, output_trust = admission[:6]
        # Admission and all six static commitments are checked before the one-shot reservation.
        if (scope.index_root_id != str(config.index_root_path)
                or scope.generation_id != commitment.generation_id
                or scope.revision_id != commitment.revision_id
                or scope.admission_receipt_sha256 != commitment.admission_receipt_sha256
                or scope.source_id != commitment.source_id
                or scope.source_revision != commitment.source_revision
                or scope.source_rights_grant_sha256 != commitment.source_rights_grant_sha256
                or dict(scope.implementation_digests) != binding.canonical_record()["application_implementation_digests"]
                or scope.model_revision != commitment.model_revision
                or scope.model_inventory_sha256 != commitment.model_inventory_sha256
                or scope.weights_sha256 != commitment.weights_sha256
                or scope.processor_digest != commitment.processor_digest
                or scope.runtime_lock_sha256 != commitment.runtime_lock_sha256
                or scope.package_set_sha256 != commitment.package_set_sha256
                or scope.effective_modality_config_sha256 != commitment.effective_modality_config_sha256
                or scope.max_model_loads != 1 or scope.max_queries > _MAX_QUERIES
                or scope.max_encoded_inputs > _MAX_ENCODED_INPUTS
                or scope.max_wall_clock_seconds > _MAX_SESSION_SECONDS
                or scope.max_rss_bytes > _MAX_RSS_BYTES
                or scope.max_mps_driver_bytes > _MAX_MPS_DRIVER_BYTES
                or scope.max_temp_bytes > _MAX_TEMP_BYTES):
            raise LocalV2SessionError("LOCAL_V2_GRANT_ADMISSION_MISMATCH")
        reservation = authority.reserve_local_v2_construction(grant)
        scope = grant.payload.scope
        limits = {
            "max_queries": scope.max_queries,
            "max_encoded_inputs": scope.max_encoded_inputs,
            "max_wall_clock_seconds": scope.max_wall_clock_seconds,
            "max_rss_bytes": scope.max_rss_bytes,
            "max_mps_driver_bytes": scope.max_mps_driver_bytes,
            "max_temp_bytes": scope.max_temp_bytes,
        }
        if (scope.max_model_loads != 1 or any(type(value) is not int or value <= 0 for value in limits.values())
                or limits["max_queries"] > _MAX_QUERIES or limits["max_encoded_inputs"] > _MAX_ENCODED_INPUTS):
            raise LocalV2SessionError("LOCAL_V2_SIGNED_RESOURCE_CEILINGS_INVALID")
        _enforce_sampled_resources(_ResourceContext(config.reservation_root, limits), time.monotonic())
        authority_expires_at = _minimum_authority_expiry(
            grant, serving_trust, rights, output, rights_trust, output_trust,
        )
        construction_started = time.monotonic() if started is None else started
        _require_construction_deadline(construction_started, limits["max_wall_clock_seconds"], authority_expires_at)
        if before_construct is not None:
            now_before_construct = datetime.now(timezone.utc)
            before_construct(
                limits["max_wall_clock_seconds"], time.monotonic() - construction_started,
                (authority_expires_at - now_before_construct).total_seconds(),
            )
        _require_construction_deadline(construction_started, limits["max_wall_clock_seconds"], authority_expires_at)
        point_runtime, video_runtime = load_controlled_local_eg2_v2_runtime(
            startup_config=config, technical_identity=technical, grant=grant,
            precall_binding=binding, reservation=reservation,
        )
        _require_construction_deadline(construction_started, limits["max_wall_clock_seconds"], authority_expires_at)
        result = _ProductionContext(
            config, commitment, point_runtime, video_runtime, paths, limits, reservation, authority_expires_at,
            scope.exact_query_commitment, handle_store,
        )
        _enforce_sampled_resources(result, time.monotonic())
        return result
    except BaseException:
        handle_store.close()
        raise


def _search_production_context(context: object, *, query: str, top_k: int) -> Mapping[str, object]:
    if type(context) is not _ProductionContext:
        raise LocalV2SessionError("LOCAL_V2_PRODUCTION_CONTEXT_INVALID")
    from .video_serving import search_admitted_ordinary_v2_video
    _revalidate_serving_grant(context, datetime.now(timezone.utc))
    fresh = _read_ordinary_snapshot(
        context.config, context.commitment, datetime.now(timezone.utc),
        handle_store=context.handle_store,
    )
    # The serving boundary performs its own fresh proof and capability verification.
    return search_admitted_ordinary_v2_video(
        paths=context.paths, commitment=context.commitment,
        source_rights=fresh[2], output_evidence=fresh[3],
        source_rights_trust=fresh[4], output_trust=fresh[5],
        source_rights_expected_scope=fresh[6], output_expected_scope=fresh[7],
        runtime=context.video_runtime, query=query, top_k=top_k,
        now_utc=datetime.now(timezone.utc),
        handle_store=context.handle_store,
    )


def _ordinary_admission_snapshot(config: object, commitment: object, now: datetime) -> tuple[object, object]:
    """Validate the complete ordinary-admission tuple and return its authenticated pair."""
    admission = _read_ordinary_snapshot(config, commitment, now)
    if type(admission) is not tuple or len(admission) != 8:
        raise LocalV2SessionError("LOCAL_V2_ADMISSION_SNAPSHOT_CONTRACT_INVALID")
    return admission[0], admission[1]


@dataclass(frozen=True)
class _PrivateModelFreeFixtureContext:
    limits: Mapping[str, int]
    constructor_calls: int
    temp_root: Path
    encoder: object


def _open_private_model_free_fixture_context() -> _PrivateModelFreeFixtureContext:
    """Nonqualifying spawned fixture exercising one constructor and shared session flow."""
    constructor_invocations: list[object] = []

    class ConstructorDouble:
        def __init__(self) -> None:
            constructor_invocations.append(self)
            self.calls = 0

        def encode(self, query: str) -> tuple[str, ...]:
            self.calls += 1
            return (query,)

    constructor = ConstructorDouble()
    return _PrivateModelFreeFixtureContext({
        "max_queries": 3, "max_encoded_inputs": 16, "max_wall_clock_seconds": 60,
        "max_rss_bytes": 6 * 1024**3, "max_mps_driver_bytes": 8 * 1024**3,
        "max_temp_bytes": 64 * 1024**2,
    }, constructor_calls=len(constructor_invocations), temp_root=Path("/tmp"), encoder=constructor)


def _search_context(context: object, *, query: str, top_k: int) -> Mapping[str, object]:
    if type(context) is _PrivateModelFreeFixtureContext:
        encoded = context.encoder.encode(query)
        return {
            "status": "NO_MATCH", "query": query, "hits": [], "top_k": top_k,
            "qualification": "TEST_ONLY_NONQUALIFYING",
            "physical_constructor_calls": context.constructor_calls,
            "encoded_fixture_inputs": len(encoded),
        }
    return _search_production_context(context, query=query, top_k=top_k)


@dataclass(frozen=True)
class _ProductionContext:
    config: object
    commitment: object
    point_runtime: object
    video_runtime: object
    paths: object
    limits: Mapping[str, int]
    reservation: object
    authority_expires_at: datetime
    exact_query_commitment: object
    handle_store: VideoRevisionHandleStore | None = None


def _require_exact_query_commitment(context: _ProductionContext, query: str) -> None:
    commitment = context.exact_query_commitment
    try:
        raw = query.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise LocalV2SessionError("LOCAL_V2_EXACT_QUERY_ENCODING_INVALID") from exc
    digest = hashlib.sha256(b"VIP07:LOCAL-V2-EXACT-QUERY:v1\x00" + raw).hexdigest()
    if (getattr(commitment, "schema_id", None) != "vip07.local-v2-exact-query.v1"
            or getattr(commitment, "algorithm", None) != "SHA-256"
            or not __import__("hmac").compare_digest(digest, getattr(commitment, "digest", ""))):
        raise LocalV2SessionError("LOCAL_V2_EXACT_QUERY_COMMITMENT_MISMATCH")


def _grant_expiry(proof: object) -> datetime:
    try:
        value = proof.payload.expires_at
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (AttributeError, TypeError, ValueError) as exc:
        raise LocalV2SessionError("LOCAL_V2_AUTHORITY_EXPIRY_INVALID") from exc


def _minimum_authority_expiry(*proofs: object) -> datetime:
    expiries: list[datetime] = []
    for proof in proofs:
        if hasattr(proof, "valid_until"):
            expiries.append(proof.valid_until)
        if hasattr(proof, "trust_valid_until"):
            expiries.append(proof.trust_valid_until)
        if hasattr(proof, "payload"):
            expiries.append(_grant_expiry(proof))
    if not expiries or any(
        not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None
        for value in expiries
    ):
        raise LocalV2SessionError("LOCAL_V2_AUTHORITY_EXPIRY_INVALID")
    return min(value.astimezone(timezone.utc) for value in expiries)


def _require_production_authority_unexpired(context: _ProductionContext, now: datetime) -> None:
    if now.tzinfo is None or now.utcoffset() is None or now.astimezone(timezone.utc) >= context.authority_expires_at:
        raise LocalV2SessionError("LOCAL_V2_AUTHORITY_EXPIRED_DURING_OPERATION")


def _require_construction_deadline(started: float, max_seconds: int, authority_expires_at: datetime) -> None:
    if (time.monotonic() - started >= min(_MAX_SESSION_SECONDS, max_seconds)
            or datetime.now(timezone.utc) >= authority_expires_at):
        raise LocalV2SessionError("LOCAL_V2_CONSTRUCTION_DEADLINE_EXCEEDED")


def _verify_application_identity(binding_record: Mapping[str, object]) -> None:
    """Match current repository commit/tree and the four closed implementation digests."""
    root = Path(__file__).resolve().parents[2]
    expected = binding_record.get("application_implementation_digests")
    paths = {
        "local_semantic": root / "src/vip_fvs/local_semantic.py",
        "model_loader": root / "src/vip_fvs/eg2_model_loader.py",
        "qualification": root / "src/vip_fvs/eg2_qualification.py",
        "observer": root / "scripts/vip-eg2-direct-modality-qualification.py",
    }
    observed: dict[str, str] = {}
    for name, path in paths.items():
        if path.is_symlink() or not path.is_file():
            raise LocalV2SessionError("LOCAL_V2_APPLICATION_IMPLEMENTATION_UNAVAILABLE")
        observed[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    if expected != observed:
        raise LocalV2SessionError("LOCAL_V2_APPLICATION_IMPLEMENTATION_MISMATCH")
    try:
        commit = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True, timeout=3,
        ).stdout.strip()
        tree = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD^{tree}"],
            check=True, capture_output=True, text=True, timeout=3,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise LocalV2SessionError("LOCAL_V2_APPLICATION_GIT_IDENTITY_UNAVAILABLE") from exc
    if (binding_record.get("application_commit") != commit
            or binding_record.get("application_tree") != tree):
        raise LocalV2SessionError("LOCAL_V2_APPLICATION_GIT_IDENTITY_MISMATCH")


def _revalidate_serving_grant(context: _ProductionContext, now: datetime) -> None:
    """Refresh the purpose grant/status before every query; fail closed on revocation or expiry."""
    from . import local_v2_authority as authority

    raw = _read_pinned_file(context.config.grant_path, context.config.grant_sha256)
    envelope = _parse_grant(raw)
    scope = envelope.payload.scope
    trust = _load_trust_snapshot(
        context.config.trust_config_path, context.config.trust_config_sha256,
        context.config.trust_status_path, context.config.trust_status_sha256,
        issuer_ref=envelope.payload.issuer_ref, fingerprint=envelope.payload.issuer_fingerprint,
        purpose="LOCAL_V2_SERVING", now=now,
    )
    current = authority.verify_local_v2_serving_grant(
        raw, expected_grant_sha256=context.config.grant_sha256,
        expected_trust_config_sha256=context.config.trust_config_sha256,
        expected_status_sha256=context.config.trust_status_sha256,
        expected_commitments=scope.to_dict(), trust=trust, now_utc=now,
    )
    authority.require_production_local_v2_grant(current)
    if (current.grant_sha256 != context.reservation.grant_sha256
            or current.payload.scope.session_namespace != context.reservation.session_namespace):
        raise LocalV2SessionError("LOCAL_V2_RESERVATION_AUTHORITY_CHANGED")


@dataclass(frozen=True)
class _ResourceContext:
    temp_root: Path
    limits: Mapping[str, int]


def _enforce_sampled_resources(context: object, started: float) -> None:
    """Treat RSS/MPS/temp as measured thresholds and fail closed after observation."""
    if type(context) is _PrivateModelFreeFixtureContext:
        # Approved private deterministic sampler seam; never exposed to production startup.
        snapshot = SimpleNamespace(peak_rss_bytes=0, mps_driver_bytes=0, temp_bytes=0)
    else:
        from .eg2_model_loader import sample_local_mps_resources
        if type(context) is _ResourceContext:
            temp_root = context.temp_root
        elif type(context) is _ProductionContext:
            temp_root = context.config.reservation_root
        else:
            raise LocalV2SessionError("LOCAL_V2_RESOURCE_CONTEXT_INVALID")
        snapshot = sample_local_mps_resources(started, temp_root)
    limits = context.limits
    if (snapshot.peak_rss_bytes > limits["max_rss_bytes"]
            or (snapshot.mps_driver_bytes is not None
                and snapshot.mps_driver_bytes > limits["max_mps_driver_bytes"])
            or snapshot.temp_bytes > limits["max_temp_bytes"]):
        raise LocalV2SessionError("LOCAL_V2_SAMPLED_RESOURCE_LIMIT_EXCEEDED")


def _read_pinned_file(path: object, expected_sha256: str) -> bytes:
    import stat

    if not isinstance(path, Path) or not path.is_absolute():
        raise LocalV2SessionError("LOCAL_V2_PINNED_PATH_INVALID")
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise LocalV2SessionError("LOCAL_V2_PINNED_FILE_UNAVAILABLE") from exc
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise LocalV2SessionError("LOCAL_V2_PINNED_FILE_INVALID")
        raw = stream.read(64 * 1024 * 1024 + 1)
    if len(raw) > 64 * 1024 * 1024 or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise LocalV2SessionError("LOCAL_V2_PINNED_FILE_DIGEST_MISMATCH")
    return raw


def _parse_grant(raw: bytes) -> object:
    from .source_authority.contracts import parse_envelope

    return parse_envelope(raw)


def _load_trust_snapshot(config_path: object, config_sha256: str, status_path: object,
                         status_sha256: str, *, issuer_ref: str, fingerprint: str,
                         purpose: str, now: datetime) -> object:
    from .local_v2_authority import load_local_v2_trust_snapshot

    return load_local_v2_trust_snapshot(
        _read_pinned_file(config_path, config_sha256), _read_pinned_file(status_path, status_sha256),
        expected_config_sha256=config_sha256, expected_status_sha256=status_sha256,
        expected_issuer_ref=issuer_ref, expected_fingerprint=fingerprint,
        expected_purpose=purpose, now_utc=now,
    )


def _expected_scope(envelope: object) -> object:
    from .source_authority.contracts import ExpectedGrantScope

    payload = envelope.payload
    return ExpectedGrantScope(
        payload.purpose, payload.operations, payload.artifact_types, payload.retention_scope, payload.scope,
    )


def _read_ordinary_snapshot(
    config: object, commitment: object, now: datetime, *,
    handle_store: VideoRevisionHandleStore | None = None,
) -> tuple[object, ...]:
    from persistent_local_index.video_persistence import (
        open_admitted_ordinary_v2_video_revision_handle,
        read_admitted_ordinary_v2_video_revision,
        video_revision_paths,
    )
    from . import ordinary_v2_admission as ordinary

    rights_raw = _read_pinned_file(config.source_rights_path, config.source_rights_sha256)
    output_raw = _read_pinned_file(config.output_attestation_path, config.output_attestation_sha256)
    rights_envelope = _parse_grant(rights_raw)
    output_envelope = _parse_grant(output_raw)
    rights_trust = _load_trust_snapshot(
        config.source_rights_trust_config_path, commitment.source_rights_trust_config_sha256,
        config.source_rights_trust_status_path, commitment.source_rights_trust_status_sha256,
        issuer_ref=commitment.source_rights_issuer_ref,
        fingerprint=commitment.source_rights_issuer_fingerprint,
        purpose="ORDINARY_V2_SOURCE_RIGHTS", now=now,
    )
    output_trust = _load_trust_snapshot(
        config.output_trust_config_path, commitment.output_trust_config_sha256,
        config.output_trust_status_path, commitment.output_trust_status_sha256,
        issuer_ref=commitment.output_issuer_ref, fingerprint=commitment.output_issuer_fingerprint,
        purpose="ORDINARY_V2_OUTPUT_ATTESTATION", now=now,
    )
    rights = ordinary.verify_ordinary_v2_source_rights(
        rights_raw, expected_sha256=commitment.source_rights_grant_sha256,
        expected_trust_config_sha256=commitment.source_rights_trust_config_sha256,
        expected_status_sha256=commitment.source_rights_trust_status_sha256,
        expected_scope=_expected_scope(rights_envelope), trust=rights_trust, now_utc=now,
    )
    output = ordinary.verify_ordinary_v2_output_attestation(
        output_raw, expected_sha256=commitment.output_attestation_sha256,
        expected_trust_config_sha256=commitment.output_trust_config_sha256,
        expected_status_sha256=commitment.output_trust_status_sha256,
        expected_scope=_expected_scope(output_envelope), trust=output_trust, now_utc=now,
    )
    paths = video_revision_paths(config.index_root_path, commitment.generation_id, commitment.revision_id)
    if handle_store is not None:
        snapshot, capability = open_admitted_ordinary_v2_video_revision_handle(
            paths, commitment=commitment, source_rights=rights, output_evidence=output,
            source_rights_trust=rights_trust, output_trust=output_trust,
            source_rights_expected_scope=_expected_scope(rights_envelope),
            output_expected_scope=_expected_scope(output_envelope), now_utc=now,
            handle_store=handle_store,
        )
    else:
        snapshot, capability = read_admitted_ordinary_v2_video_revision(
            paths, commitment=commitment, source_rights=rights, output_evidence=output,
            source_rights_trust=rights_trust, output_trust=output_trust,
            source_rights_expected_scope=_expected_scope(rights_envelope),
            output_expected_scope=_expected_scope(output_envelope), now_utc=now,
        )
    return (
        snapshot, capability, rights, output, rights_trust, output_trust,
        _expected_scope(rights_envelope), _expected_scope(output_envelope),
    )


class LocalV2ServingSupervisor:
    """Parent-owned IPC, deadline, shutdown, termination and child reaping."""

    def __init__(self, startup: _ChildStartup) -> None:
        self._lock = threading.Lock()
        self._closed = False
        self._shutdown_requested = threading.Event()
        self._started = time.monotonic()
        self._signed_session_seconds = _MAX_SESSION_SECONDS
        self._deadline_monotonic = self._started + _MAX_SESSION_SECONDS
        context = multiprocessing.get_context("spawn")
        parent, child = context.Pipe(duplex=True)
        self._connection = parent
        self._process = context.Process(target=_serve_child, args=(child, startup), daemon=False)
        try:
            self._process.start()
        except BaseException:
            self._closed = True
            for endpoint in (child, self._connection):
                try:
                    endpoint.close()
                except OSError:
                    pass
            raise
        child.close()
        response = self._receive()
        while response.get("kind") == "constructing":
            max_seconds = response.get("max_wall_clock_seconds")
            elapsed = response.get("elapsed_seconds")
            authority_remaining = response.get("authority_remaining_seconds")
            if (type(max_seconds) is not int or not 1 <= max_seconds <= _MAX_SESSION_SECONDS
                    or type(elapsed) not in (int, float) or not math.isfinite(elapsed)
                    or not 0 <= elapsed < max_seconds
                    or type(authority_remaining) not in (int, float) or not math.isfinite(authority_remaining)
                    or authority_remaining <= 0):
                self._close_locked()
                raise LocalV2SessionError("LOCAL_V2_CONSTRUCTION_DEADLINE_INVALID")
            self._signed_session_seconds = min(self._signed_session_seconds, max_seconds)
            self._deadline_monotonic = min(
                self._deadline_monotonic,
                self._started + max_seconds - elapsed,
                time.monotonic() + authority_remaining,
            )
            response = self._receive()
        if response.get("kind") != "ready":
            self.close()
            raise LocalV2SessionError(response.get("code", "LOCAL_V2_CHILD_START_FAILED"))
        signed_seconds = response.get("max_wall_clock_seconds")
        if type(signed_seconds) is not int or not 1 <= signed_seconds <= _MAX_SESSION_SECONDS:
            self.close()
            raise LocalV2SessionError("LOCAL_V2_SIGNED_SESSION_DEADLINE_INVALID")
        self._signed_session_seconds = signed_seconds
        self._deadline_monotonic = min(self._deadline_monotonic, self._started + signed_seconds)

    @classmethod
    def _for_model_free_fixture_test(cls) -> "LocalV2ServingSupervisor":
        """Private test-only route; never reachable from transport arguments or public opener."""
        return cls(_ChildStartup(b"", "0" * 64, True, test_fixture=True))

    def _receive(self) -> dict[str, object]:
        deadline = getattr(
            self, "_deadline_monotonic",
            self._started + min(_MAX_SESSION_SECONDS, self._signed_session_seconds),
        )
        remaining = deadline - time.monotonic()
        try:
            available = remaining > 0 and self._connection.poll(remaining)
        except (EOFError, OSError) as exc:
            self._closed = True
            self._terminate()
            raise LocalV2SessionError("LOCAL_V2_CHILD_TERMINATED") from exc
        if not available:
            self._closed = True
            self._terminate()
            raise LocalV2SessionError("LOCAL_V2_SESSION_DEADLINE_EXCEEDED")
        try:
            response = self._connection.recv()
        except (EOFError, OSError) as exc:
            self._closed = True
            self._terminate()
            raise LocalV2SessionError("LOCAL_V2_CHILD_TERMINATED") from exc
        if time.monotonic() >= deadline:
            self._closed = True
            self._terminate()
            raise LocalV2SessionError("LOCAL_V2_SESSION_DEADLINE_EXCEEDED")
        if not isinstance(response, dict):
            self._closed = True
            self._terminate()
            raise LocalV2SessionError("LOCAL_V2_CHILD_RESPONSE_INVALID")
        return response

    def search(self, query: str, *, top_k: int = 10) -> Mapping[str, object]:
        if type(query) is not str or not query.strip() or len(query) > _MAX_QUERY_CHARS:
            raise LocalV2SessionError("LOCAL_V2_QUERY_INVALID")
        if type(top_k) is not int or not 1 <= top_k <= _MAX_TOP_K:
            raise LocalV2SessionError("INVALID_TOP_K")
        if not self._lock.acquire(blocking=False):
            raise LocalV2SessionError("LOCAL_V2_SESSION_BUSY")
        try:
            if self._closed:
                raise LocalV2SessionError("LOCAL_V2_SESSION_CLOSED")
            if self._shutdown_requested.is_set():
                raise LocalV2SessionError("LOCAL_V2_SESSION_CLOSED")
            if time.monotonic() >= getattr(
                self, "_deadline_monotonic",
                self._started + min(_MAX_SESSION_SECONDS, self._signed_session_seconds),
            ):
                self._close_locked()
                raise LocalV2SessionError("LOCAL_V2_SESSION_EXPIRED")
            try:
                self._connection.send({"kind": "search", "query": query, "top_k": top_k})
            except (BrokenPipeError, EOFError, OSError) as exc:
                self._close_locked()
                raise LocalV2SessionError("LOCAL_V2_CHILD_TERMINATED") from exc
            response = self._receive()
            if self._shutdown_requested.is_set() or self._closed:
                raise LocalV2SessionError("LOCAL_V2_SESSION_CLOSED")
            if response.get("kind") == "error":
                self._close_locked()
                raise LocalV2SessionError(str(response.get("code", "LOCAL_V2_QUERY_FAILED")))
            if response.get("kind") != "result" or not isinstance(response.get("result"), dict):
                self._close_locked()
                raise LocalV2SessionError("LOCAL_V2_CHILD_RESPONSE_INVALID")
            return response["result"]
        finally:
            self._lock.release()

    def _terminate(self) -> None:
        process = self._process
        try:
            if process.is_alive():
                process.join(_TERMINATION_GRACE_SECONDS)
            if process.is_alive():
                process.terminate()
                process.join(_TERMINATION_GRACE_SECONDS)
            if process.is_alive() and hasattr(process, "kill"):
                process.kill()
                process.join(_TERMINATION_GRACE_SECONDS)
            if process.is_alive():
                raise LocalV2SessionError("LOCAL_V2_CHILD_REAP_FAILED")
        finally:
            try:
                self._connection.close()
            except OSError:
                pass

    def close(self) -> None:
        self._shutdown_requested.set()
        if not self._lock.acquire(blocking=False):
            self._closed = True
            self._terminate()
            return
        try:
            self._close_locked()
        finally:
            self._lock.release()

    def _close_locked(self) -> None:
        """Close and reap while the caller owns the supervisor lock."""
        if self._closed:
            return
        self._closed = True
        self._shutdown_requested.set()
        try:
            if self._process.is_alive() and self._connection.writable:
                self._connection.send({"kind": "close"})
                if self._connection.poll(_TERMINATION_GRACE_SECONDS):
                    self._connection.recv()
        except (BrokenPipeError, EOFError, OSError):
            pass
        self._terminate()


class LocalV2ServingSession:
    """Thin public handle to one supervised and bounded local V2 session."""

    def __init__(self, supervisor: LocalV2ServingSupervisor) -> None:
        self._supervisor = supervisor

    def search(self, query: str, *, top_k: int = 10) -> Mapping[str, object]:
        return self._supervisor.search(query, top_k=top_k)

    def close(self) -> None:
        self._supervisor.close()


def open_local_v2_serving_session(*, selection: object, startup_config: object) -> LocalV2ServingSession:
    """Open a session only after explicit local selection and independently pinned config."""
    from .local_v2_authority import LocalV2StartupConfig, _TRUST_SEAL

    if selection is not True:
        raise LocalV2SessionError("LOCAL_V2_OPERATOR_SELECTION_REQUIRED")
    if type(startup_config) is not LocalV2StartupConfig or startup_config._seal is not _TRUST_SEAL:
        raise LocalV2SessionError("LOCAL_V2_STARTUP_CONFIG_UNVERIFIED")
    supervisor = LocalV2ServingSupervisor(_ChildStartup(
        startup_config.canonical_bytes, startup_config.config_sha256, True,
    ))
    return LocalV2ServingSession(supervisor)


def add_local_v2_startup_arguments(parser: object) -> None:
    """Add the one shared, closed startup contract to CLI-like transports."""
    parser.add_argument("--local-v2-selected", action="store_true", default=False)
    parser.add_argument("--local-v2-config", default=None)
    parser.add_argument("--expected-local-v2-config-sha256", default=None)


def open_local_v2_from_transport_args(args: object) -> LocalV2ServingSession | None:
    """Resolve the shared three-flag contract; partial or implicit selection refuses."""
    from .local_v2_authority import load_local_v2_startup_config

    selected = getattr(args, "local_v2_selected", False)
    config_path = getattr(args, "local_v2_config", None)
    digest = getattr(args, "expected_local_v2_config_sha256", None)
    if not selected and config_path is None and digest is None:
        return None
    if (selected is not True or type(config_path) is not str or not config_path
            or type(digest) is not str):
        raise LocalV2SessionError("LOCAL_V2_STARTUP_FLAGS_INCOMPLETE")
    path = Path(config_path)
    if not path.is_absolute() or str(path) != str(path.resolve(strict=False)):
        raise LocalV2SessionError("LOCAL_V2_CONFIG_PATH_MUST_BE_ABSOLUTE")
    raw = _read_local_config_path(path, digest)
    startup = load_local_v2_startup_config(raw, expected_config_sha256=digest)
    return open_local_v2_serving_session(selection=True, startup_config=startup)


def _read_local_config_path(path: Path, digest: str) -> bytes:
    import stat

    if type(digest) is not str or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
        raise LocalV2SessionError("LOCAL_V2_STARTUP_CONFIG_DIGEST_INVALID")
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise LocalV2SessionError("LOCAL_V2_STARTUP_CONFIG_UNAVAILABLE") from exc
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise LocalV2SessionError("LOCAL_V2_STARTUP_CONFIG_INVALID")
        raw = stream.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024 or hashlib.sha256(raw).hexdigest() != digest:
        raise LocalV2SessionError("LOCAL_V2_STARTUP_CONFIG_DIGEST_MISMATCH")
    return raw


__all__ = [
    "LocalV2ServingSession", "open_local_v2_serving_session",
    "add_local_v2_startup_arguments", "open_local_v2_from_transport_args",
]
