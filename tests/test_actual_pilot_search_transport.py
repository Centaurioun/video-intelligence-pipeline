"""VIP-RUL-373 Decision 1 (Option 2B) actual-pilot search transport tests.

Uses generated fixtures and in-memory doubles ONLY (zero real media, zero real
model loads) while exercising the real ``pilot_retrieval.py``,
``pilot_execution.py``, ``pilot_operational_status.py``, ``bridge.py``, and
``mcp_server.py`` contracts.
"""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading
import time
from types import MappingProxyType
from typing import Any

import numpy as np
import pytest

from persistent_local_index.video_persistence import (
    ActualPilotAdmissionTrustExpectation,
    AdmittedVideoRevisionSnapshot,
    AdmittedVideoWindowRecord,
    VideoWindowOccurrence,
    _ADMITTED_VIDEO_SNAPSHOT_SEAL,
)
from vip_fvs import actual_pilot_search_transport, bridge, mcp_server, pilot_authority, pilot_operational_status, pilot_retrieval, pilot_trust_config
from vip_fvs.actual_pilot_search_transport import (
    ActualPilotRetrievalConfig,
    ActualPilotRetrievalSession,
    ActualPilotStandaloneContext,
    ActualPilotSupervisedContext,
    CONFIG_SCHEMA_ID,
    DISCOVERY_LIMITATION_MARKER,
    GlobalMPSConcurrencyLock,
    add_actual_pilot_retrieval_startup_arguments,
    build_actual_pilot_video_search_handler,
    load_actual_pilot_retrieval_config,
    open_actual_pilot_retrieval_from_transport_args,
    validate_actual_pilot_retrieval_ambiguity,
)
from vip_fvs.local_semantic import (
    CheckedRealEG2Runtime,
    CheckedSyntheticEG2Runtime,
    RealEG2Profile,
    SyntheticEG2Profile,
)
from vip_fvs.pilot_authority import (
    IssuerStatus,
    PilotBuildAuthority,
    PilotRetrievalAuthority,
    PilotRunBudget,
    PilotTrustSnapshot,
    VerifiedPilotOperationalRelease,
    _VERIFIED_AUTHORITY_SEAL,
    _VERIFIED_OPERATIONAL_RELEASE_SEAL,
)
from vip_fvs.pilot_execution import consume_operational_reservation
from vip_fvs.pilot_operational_status import (
    VerifiedOperationalStatus,
    _VERIFIED_STATUS_SEAL,
)
from vip_fvs.pilot_retrieval import (
    AuthenticatedPilotVideoSnapshot,
    HistoricalBuildEvidence,
    StandaloneRetrievalSessionTelemetry,
)
from vip_fvs.pilot_runtime import (
    PilotRuntime,
    VerifiedPilotBuildPreconstruction,
    _PILOT_RUNTIME_SEAL,
)
from vip_fvs.source_authority.signature_check import TrustStore
from vip_fvs.trusted_discovery_context import (
    RealEG2StartupConfig,
    resolve_process_local_real_eg2_bundle,
)


def _hex(seed: str) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def _unit_vec(first_two: list[float], *, dim: int = 768) -> np.ndarray:
    arr = np.zeros(dim, dtype=np.float32)
    arr[: len(first_two)] = np.asarray(first_two, dtype=np.float32)
    norm = float(np.linalg.norm(arr.astype(np.float64)))
    return np.ascontiguousarray((arr / norm).astype(np.float32), dtype=np.float32)


def _canonical_json(obj: Any) -> bytes:
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False,
    ).encode("utf-8")


def _write_json(path: Path, obj: Any) -> tuple[Path, str]:
    raw = _canonical_json(obj)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path, hashlib.sha256(raw).hexdigest()


def _make_profiles() -> tuple[RealEG2Profile, RealEG2Profile]:
    common = dict(
        model_identity="google/embeddinggemma-300m",
        model_revision="a" * 40,
        weights_sha256=_hex("weights"),
        processor_identity="EmbeddingGemma2Processor",
        processor_digest=_hex("processor"),
        encoder_contract_id="vip07-real-eg2-video-direct-modality-contract-v2",
        preprocessing_id="vip07-real-eg2-direct-modality-preprocessing-v2",
        prompt_name="Retrieval-query",
        dimension=768,
        dtype="<f4",
        normalization_tolerance=1e-6,
        window_construction_id="ordered-window-v1",
        sampling_policy_id="uniform-8-v1",
        sampling_policy_version=1,
        stream_selection_policy_id="primary-video-v1",
        source_time_policy_id="native-pts-v1",
        runtime_identity="vip07-real-eg2-direct-modality-v2",
    )
    point = RealEG2Profile(
        profile_id="vip07-real-eg2-point-v2",
        representation_kind="POINT",
        **common,
    )
    video = RealEG2Profile(
        profile_id="vip07-real-eg2-video-v2",
        representation_kind="VIDEO_WINDOW",
        **common,
    )
    return point, video


def _make_verified_status(
    *,
    release_sha256: str,
    attempt_id: str,
    now_utc: datetime,
    status: str = "ACTIVE",
    issued_offset_seconds: int = -10,
    expires_offset_seconds: int = 300,
    sequence: int = 1,
    test_only: bool = False,
) -> VerifiedOperationalStatus:
    issued = (now_utc + timedelta(seconds=issued_offset_seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")
    expires = (now_utc + timedelta(seconds=expires_offset_seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")
    claims = {
        "schema_id": "vip_fvs.operational_status.v1",
        "issuer_ref": "pilot-issuer-1",
        "fingerprint": _hex("issuer-fp"),
        "config_sha256": _hex("trust-cfg"),
        "release_sha256": release_sha256,
        "status_ref": "status-ref-1",
        "attempt_id": attempt_id,
        "sequence": sequence,
        "status": status,
        "checked_at": issued,
        "issued_at": issued,
        "expires_at": expires,
    }
    return VerifiedOperationalStatus(
        issuer_ref="pilot-issuer-1",
        fingerprint=_hex("issuer-fp"),
        status_ref="status-ref-1",
        config_sha256=_hex("trust-cfg"),
        release_sha256=release_sha256,
        attempt_id=attempt_id,
        sequence=sequence,
        status=status,
        issued_at=issued,
        expires_at=expires,
        snapshot_sha256=_hex("status-snap"),
        authenticated_sha256=_hex(f"status-auth-{sequence}-{status}"),
        test_only=test_only,
        claims=claims,
        _seal=_VERIFIED_STATUS_SEAL,
    )


def _write_reservation_attempt_record(
    reservation_dir: Path,
    *,
    attempt_id: str,
    reservation_id: str,
    release_sha256: str,
    workload_sha256: str,
    execution_identity_sha256: str,
    runtime_representation_identity_sha256: str,
    build_authority_sha256: str,
) -> dict[str, object]:
    reservation_dir.mkdir(parents=True, exist_ok=True)
    command = ["python", "-m", "vip_fvs.pilot_execution"]
    command_sha256 = hashlib.sha256(_canonical_json(command)).hexdigest()
    config_sha256 = _hex("attempt-config")
    evidence_namespace = str(reservation_dir.resolve(strict=True))
    record = {
        "schema_id": "vip07.pilot-attempt.v1",
        "attempt_id": attempt_id,
        "status": "RUNNING",
        "evidence_root_sha256": hashlib.sha256(os.fsencode(evidence_namespace)).hexdigest(),
        "input_sha256": workload_sha256,
        "config_sha256": config_sha256,
        "command_sha256": command_sha256,
        "operational_reservation": {
            "reservation_id": reservation_id,
            "workload_sha256": workload_sha256,
            "release_sha256": release_sha256,
            "evidence_namespace": evidence_namespace,
            "configuration_sha256": config_sha256,
            "execution_identity_sha256": execution_identity_sha256,
            "build_authority_sha256": build_authority_sha256,
            "runtime_representation_identity_sha256": runtime_representation_identity_sha256,
            "execution_command": command,
        },
    }
    _write_json(reservation_dir / f"{attempt_id}.json", record)
    return {
        "release_sha256": release_sha256,
        "attempt_id": attempt_id,
        "workload_sha256": workload_sha256,
        "reservation_id": reservation_id,
        "evidence_namespace": evidence_namespace,
        "execution_identity_sha256": execution_identity_sha256,
        "runtime_representation_identity_sha256": runtime_representation_identity_sha256,
        "build_authority_sha256": build_authority_sha256,
    }


def _canonical_space_for_profile(video_profile: RealEG2Profile) -> tuple[dict[str, Any], str]:
    from vip_fvs.video_retrieval import derive_video_space_id

    space_dict = {
        "schema_id": "vip07.video-space.v1",
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": video_profile.model_identity,
        "processor_identity": video_profile.processor_identity,
        "encoder_contract_id": video_profile.encoder_contract_id,
        "d01_fingerprint": getattr(
            video_profile,
            "d01_fingerprint",
            "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
        ),
        "dimension": video_profile.dimension,
        "dtype": video_profile.dtype,
        "normalization_tolerance": video_profile.normalization_tolerance,
    }
    return space_dict, derive_video_space_id(space_dict)


def _build_fixture_bundle(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    authorized_query: str = "sunset over harbor",
    max_queries: int = 2,
    runtime_is_test_double: bool = False,
    status_state: str = "ACTIVE",
    status_test_only: bool = False,
    status_issued_offset_seconds: int = -10,
    status_expires_offset_seconds: int = 300,
    snapshot_generation_override: str | None = None,
    snapshot_revision_override: str | None = None,
    config_runtime_identity_override: str | None = None,
    reservation_id: str = "res-pilot-001",
    attempt_id: str = "attempt-pilot-001",
    mps_lock_path: Path | None = None,
    allow_revalidation: bool = True,
    resource_ceilings_override: dict[str, int] | None = None,
) -> dict[str, Any]:
    test_tmp = tmp_path / "isolated_tmp"
    test_tmp.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("TMPDIR", str(test_tmp))
    monkeypatch.setattr(tempfile, "tempdir", str(test_tmp))
    now_utc = datetime.now(timezone.utc).replace(microsecond=0)
    point_profile, video_profile = _make_profiles()

    generation_id = _hex("gen-actual-pilot-001")
    revision_id = "11111111-2222-4333-8444-555555555555"
    space_dict, video_space_id = _canonical_space_for_profile(video_profile)
    source_sha = _hex("source-video-1")
    source_rev_id = "src-rev-001"
    occ_id = "occ-001"
    win_fp_1 = _hex("window-1")
    win_fp_2 = _hex("window-2")
    admission_digest = _hex("pilot-admission-receipt")
    build_digest = _hex("build-authority")
    retrieval_digest = _hex("retrieval-authority")
    workload_sha = _hex("workload")
    exec_identity_sha = _hex("exec-identity")
    runtime_repr_sha = _hex("runtime-repr")
    query_sha = hashlib.sha256(authorized_query.encode("utf-8")).hexdigest()

    # Write pinned envelopes & transport config on disk.
    release_path, release_digest = _write_json(
        tmp_path / "operational-release.json", {"release_id": "rel-1", "attempt_id": attempt_id},
    )
    authority_path, authority_file_sha = _write_json(
        tmp_path / "retrieval-authority.json", {"authority_id": "auth-ret-1"},
    )

    reservation_dir = tmp_path / "reservations"
    reservation_snapshot = _write_reservation_attempt_record(
        reservation_dir,
        attempt_id=attempt_id,
        reservation_id=reservation_id,
        release_sha256=release_digest,
        workload_sha256=workload_sha,
        execution_identity_sha256=exec_identity_sha,
        runtime_representation_identity_sha256=runtime_repr_sha,
        build_authority_sha256=build_digest,
    )
    index_root = tmp_path / "index-root"
    index_root.mkdir(parents=True, exist_ok=True)
    trusted_lock_dir = (mps_lock_path.parent if mps_lock_path is not None else (tmp_path / "trusted-locks"))
    monkeypatch.setattr(actual_pilot_search_transport, "TRUSTED_GLOBAL_MPS_LOCK_DIR", trusted_lock_dir)
    lock_file = mps_lock_path or (trusted_lock_dir / "actual-pilot-mps.lock")

    config_doc = {
        "schema_id": CONFIG_SCHEMA_ID,
        "index_root": str(index_root),
        "generation_id": generation_id,
        "revision_id": revision_id,
        "video_space_id": video_space_id,
        "profile_fingerprint": video_profile.profile_fingerprint,
        "runtime_identity": config_runtime_identity_override or video_profile.runtime_identity,
        "admission_receipt_sha256": admission_digest,
        "retrieval_authority_path": str(authority_path),
        "expected_retrieval_authority_sha256": authority_file_sha,
        "operational_release_path": str(release_path),
        "expected_operational_release_sha256": release_digest,
        "reservation_dir": str(reservation_dir),
        "reservation_id": reservation_id,
        "attempt_id": attempt_id,
        "max_queries": max_queries,
        "mps_lock_path": str(lock_file),
    }
    config_path, config_sha = _write_json(tmp_path / "actual-pilot-config.json", config_doc)
    config = load_actual_pilot_retrieval_config(config_path, config_sha)

    # Build verified operational release, build authority, run budget, retrieval authority.
    trust_store = TrustStore(anchors={})
    issuer_status = IssuerStatus(
        issuer_ref="pilot-issuer-1",
        fingerprint=_hex("issuer-fp"),
        status_ref="status-ref-1",
        status="ACTIVE",
        checked_at=now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        sequence=1,
        authenticated_sha256=_hex("auth-status"),
        config_sha256=_hex("trust-cfg"),
        release_sha256=release_digest,
        attempt_id=attempt_id,
        expires_at=(now_utc + timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    trust_snapshot = PilotTrustSnapshot(trust_store, {"pilot-issuer-1": issuer_status}, _hex("trust-cfg"))
    release_payload = {
        "attempt_id": attempt_id,
        "reservation_id": reservation_id,
        "workload_sha256": workload_sha,
        "evidence_namespace": str(reservation_dir.resolve(strict=True)),
        "execution_identity_sha256": exec_identity_sha,
        "runtime_representation_identity_sha256": runtime_repr_sha,
        "build_authority_sha256": build_digest,
        "resource_ceilings": {
            "max_model_loads": 1,
            "max_encoded_inputs": 10,
            "max_wall_clock_seconds": 120,
            "max_rss_bytes": 8 * 1024 * 1024 * 1024,
            "max_mps_driver_bytes": 8 * 1024 * 1024 * 1024,
            "max_temp_bytes": 1024 * 1024 * 1024,
            **(resource_ceilings_override or {}),
        },
    }
    operational_release = VerifiedPilotOperationalRelease(
        release_id="rel-001",
        digest=release_digest,
        envelope_bytes=b"{}",
        payload=release_payload,
        trust_snapshot=trust_snapshot,
        status_revalidator=lambda: trust_snapshot,
        test_only=False,
        current_status=issuer_status,
        trust_config_sha256=_hex("trust-cfg"),
        _seal=_VERIFIED_OPERATIONAL_RELEASE_SEAL,
    )

    limits = {"max_queries": max_queries, "max_assets": 4, "max_windows": 8, "max_runtime_seconds": 120}
    run_budget = PilotRunBudget(
        "auth-build-1", build_digest, limits, query_sha, (source_sha,), _seal=PilotRunBudget._SEAL,
    )
    run_budget.bind_assets(((source_sha, source_rev_id),))

    build_authority = PilotBuildAuthority(
        authority_id="auth-build-1",
        digest=build_digest,
        payload={"limits": limits},
        run_budget=run_budget,
        _seal=_VERIFIED_AUTHORITY_SEAL,
        test_only=False,
        trust_config_sha256=_hex("trust-cfg"),
        operational_release=operational_release,
    )
    retrieval_payload = {
        "sealed_index": {
            "generation_id": generation_id,
            "revision_id": revision_id,
            "space_id": video_space_id,
            "immutable_manifest_sha256": _hex("manifest-seal"),
        },
        "artifact_inventory": {"manifest": _hex("manifest")},
        "pilot_admission_receipt_sha256": admission_digest,
        "queries": {"query_sha256": query_sha},
        "planned_index": {"window_fingerprints": [win_fp_1, win_fp_2]},
        "corpus": {"assets": [{"source_sha256": source_sha, "source_revision_id": source_rev_id}]},
        "limits": limits,
    }
    retrieval_authority = PilotRetrievalAuthority(
        authority_id="auth-ret-1",
        digest=retrieval_digest,
        build_authority_sha256=build_digest,
        payload=retrieval_payload,
        build_authority=build_authority,
        run_budget=run_budget,
        _seal=_VERIFIED_AUTHORITY_SEAL,
        test_only=False,
        trust_config_sha256=_hex("trust-cfg"),
        operational_release=operational_release,
    )

    # Stage C telemetry file matching pilot_retrieval.py:309-335.
    telemetry_path = tmp_path / "stage_c_telemetry.json"
    telemetry_state = {
        "model_loads": 1,
        "image_inputs": 0,
        "video_inputs": 2,
        "text_inputs": 0,
        "is_test_double": False,
        "terminal_stopped": False,
        "stop_reason": None,
        "operations": [{"operation": "video", "unit_count": 2}],
        "resource_snapshots": [
            {
                "elapsed_seconds": 1.25,
                "peak_rss_bytes": 512 * 1024 * 1024,
                "mps_allocated_bytes": 256 * 1024 * 1024,
                "mps_driver_bytes": 512 * 1024 * 1024,
                "temp_bytes": 1024 * 1024,
            }
        ],
        "peak_rss_bytes": 512 * 1024 * 1024,
        "peak_mps_driver_bytes": 512 * 1024 * 1024,
    }
    _write_json(telemetry_path, telemetry_state)

    # Build CheckedRealEG2Runtime (pure deterministic numpy vector, no model load).
    q_vec = _unit_vec([1.0, 0.2])

    def _encode_text(texts: tuple[str, ...]) -> np.ndarray:
        telemetry_state["text_inputs"] += len(texts)
        telemetry_state["operations"].append({"operation": "text", "unit_count": len(texts)})
        _write_json(telemetry_path, telemetry_state)
        return np.stack([q_vec for _ in texts], axis=0)

    point_rt = CheckedRealEG2Runtime(
        profile=point_profile,
        text_encoder=_encode_text,
        video_encoder=lambda _w: np.zeros((0, 768), dtype=np.float32),
        is_test_double=runtime_is_test_double,
    )
    video_rt = CheckedRealEG2Runtime(
        profile=video_profile,
        text_encoder=_encode_text,
        video_encoder=lambda _w: np.zeros((0, 768), dtype=np.float32),
        is_test_double=runtime_is_test_double,
    )
    preconstruction = VerifiedPilotBuildPreconstruction(
        build_digest, _hex("binding"), release_digest, workload_sha,
        _seal=VerifiedPilotBuildPreconstruction._SEAL,
    )
    pilot_runtime = PilotRuntime(
        point_runtime=point_rt,
        video_runtime=video_rt,
        authority_id="auth-build-1",
        authority_sha256=build_digest,
        qualification_receipt_sha256=_hex("qual-raw"),
        qualification_receipt_canonical_sha256=_hex("qual-canon"),
        precall_binding_sha256=_hex("binding"),
        point_profile_fingerprint=point_profile.profile_fingerprint,
        video_profile_fingerprint=video_profile.profile_fingerprint,
        preconstruction_result=preconstruction,
        run_budget=run_budget,
        operational_release=operational_release,
        phase_build_authority=build_authority,
        stage_c_telemetry_path=telemetry_path,
        _seal=_PILOT_RUNTIME_SEAL,
    )

    # Build authenticated snapshot with 2 ordered video windows & native PTS/timebase.
    vec_1 = _unit_vec([0.98, 0.2])  # rank 1
    vec_2 = _unit_vec([0.3, 0.95])  # rank 2
    occ_1 = VideoWindowOccurrence(
        occurrence_id=occ_id,
        source_revision_id=source_rev_id,
        authorization_ref="auth-ref-1",
        temporal_binding_sha256=_hex("tb-1"),
    )
    rec_1 = AdmittedVideoWindowRecord(
        vector_row_id=0,
        expected_ordinal=0,
        metadata={
            "window_fingerprint": win_fp_1,
            "source_sha256": source_sha,
            "stream_index": 0,
            "start_pts": 90000,
            "end_pts_exclusive": 180000,
            "timebase_num": 1,
            "timebase_den": 90000,
            "frames": [{"frame_index": 0, "pts": 90000}],
        },
        occurrence_bindings=(occ_1,),
        processor_receipt={"processor": "eg2-direct-v2"},
    )
    rec_2 = AdmittedVideoWindowRecord(
        vector_row_id=1,
        expected_ordinal=1,
        metadata={
            "window_fingerprint": win_fp_2,
            "source_sha256": source_sha,
            "stream_index": 0,
            "start_pts": 180000,
            "end_pts_exclusive": 270000,
            "timebase_num": 1,
            "timebase_den": 90000,
            "frames": [{"frame_index": 0, "pts": 180000}],
        },
        occurrence_bindings=(occ_1,),
        processor_receipt={"processor": "eg2-direct-v2"},
    )
    policy_dict = {
        "window_construction_id": video_profile.window_construction_id,
        "sampling_policy_id": video_profile.sampling_policy_id,
        "sampling_policy_version": video_profile.sampling_policy_version,
        "preprocessing_id": video_profile.preprocessing_id,
        "stream_selection_policy_id": video_profile.stream_selection_policy_id,
        "source_time_policy_id": video_profile.source_time_policy_id,
    }
    snap_gen = snapshot_generation_override or generation_id
    snap_rev = snapshot_revision_override or revision_id
    snapshot = AdmittedVideoRevisionSnapshot(
        generation_id=snap_gen,
        revision_id=snap_rev,
        video_space_id=video_space_id,
        runtime_identity=video_profile.profile_fingerprint,
        space=MappingProxyType(space_dict),
        policy=MappingProxyType(policy_dict),
        records=(rec_1, rec_2),
        vectors=(vec_1.tobytes(), vec_2.tobytes()),
        seal=MappingProxyType({
            "immutable_manifest_sha256": _hex("manifest-seal"),
            "seal_receipt_sha256": _hex("seal-receipt"),
            "output_evidence_sha256": _hex("output-evidence"),
        }),
        artifact_commitments=MappingProxyType({"manifest": _hex("manifest"), "admission": admission_digest}),
        authentication_sha256=_hex("snap-auth"),
        _seal=_ADMITTED_VIDEO_SNAPSHOT_SEAL,
    )
    authenticated = AuthenticatedPilotVideoSnapshot(
        snapshot, retrieval_digest, admission_digest, _seal=AuthenticatedPilotVideoSnapshot._SEAL,
    )
    admission_trust = ActualPilotAdmissionTrustExpectation(
        video_generation_id=generation_id,
        video_revision_id=revision_id,
        admission_receipt_sha256=admission_digest,
        operational_authorization=object(),
        operational_authority_verifier=lambda _auth: {},
    )

    revalidation_state = {"allow": allow_revalidation}

    def _revalidate(auth: PilotRetrievalAuthority, *, now=None) -> PilotRetrievalAuthority:
        if not revalidation_state["allow"]:
            raise pilot_authority.PilotAuthorityError("authority revoked after startup")
        return auth

    monkeypatch.setattr(
        pilot_authority, "revalidate_pinned_pilot_retrieval_authority", _revalidate,
    )

    status_holder = {
        "status": _make_verified_status(
            release_sha256=release_digest,
            attempt_id=attempt_id,
            now_utc=now_utc,
            status=status_state,
            issued_offset_seconds=status_issued_offset_seconds,
            expires_offset_seconds=status_expires_offset_seconds,
            test_only=status_test_only,
        )
    }

    def _status_checker() -> VerifiedOperationalStatus:
        return status_holder["status"]

    # Exercise the REAL pilot_retrieval.authenticate_actual_pilot_video_snapshot
    # by supplying our generated AdmittedVideoRevisionSnapshot at the sealed reader seam.
    monkeypatch.setattr(
        pilot_retrieval,
        "read_actual_pilot_video_revision",
        lambda _paths, _trust: snapshot,
    )

    session = ActualPilotRetrievalSession(
        config=config,
        retrieval_authority=retrieval_authority,
        admission_trust=admission_trust,
        runtime=pilot_runtime,
        operational_status_checker=_status_checker,
        reservation_snapshot=reservation_snapshot,
        now_provider=lambda: now_utc,
        # Uses REAL pilot_retrieval.authenticate_actual_pilot_video_snapshot,
        # REAL pilot_retrieval.retrieve_actual_pilot_video_windows, and
        # REAL pilot_execution.consume_operational_reservation!
        snapshot_authenticator=pilot_retrieval.authenticate_actual_pilot_video_snapshot,
        window_retriever=pilot_retrieval.retrieve_actual_pilot_video_windows,
        reservation_consumer=consume_operational_reservation,
    )

    historical_build_evidence = HistoricalBuildEvidence(
        generation_id=generation_id,
        revision_id=revision_id,
        video_space_id=video_space_id,
        admission_receipt_sha256=admission_digest,
        seal_receipt_sha256=_hex("seal-receipt"),
        immutable_manifest_sha256=_hex("manifest-seal"),
        output_evidence_sha256=_hex("output-evidence"),
        build_authority_sha256=build_digest,
        historical_video_inputs=2,
        artifact_commitments={"manifest": _hex("manifest"), "admission": admission_digest},
        decision="ACTUAL_PILOT_ONLY_ADMITTED",
    )

    return {
        "config": config,
        "config_path": config_path,
        "config_sha": config_sha,
        "release_path": release_path,
        "release_digest": release_digest,
        "authority_path": authority_path,
        "authority_file_sha": authority_file_sha,
        "session": session,
        "retrieval_authority": retrieval_authority,
        "admission_trust": admission_trust,
        "runtime": pilot_runtime,
        "video_runtime": video_rt,
        "video_profile": video_profile,
        "historical_build_evidence": historical_build_evidence,
        "snapshot": snapshot,
        "authenticated": authenticated,
        "snapshot_auth": pilot_retrieval.authenticate_actual_pilot_video_snapshot,
        "status_holder": status_holder,
        "status_checker": _status_checker,
        "revalidation_state": revalidation_state,
        "reservation_snapshot": reservation_snapshot,
        "now_utc": now_utc,
        "authorized_query": authorized_query,
        "source_sha": source_sha,
        "source_rev_id": source_rev_id,
        "win_fp_1": win_fp_1,
        "win_fp_2": win_fp_2,
        "lock_file": lock_file,
        "test_tmp": test_tmp,
    }


# ---------------------------------------------------------------------------
# 10 MANDATORY VIP-RUL-373 DECISION 1.4 NEGATIVE TESTS
# ---------------------------------------------------------------------------

def test_neg_01_valid_snapshot_missing_retrieval_grant_fails_closed(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path, monkeypatch)
    session = ActualPilotRetrievalSession(
        config=fx["config"],
        retrieval_authority=None,
        admission_trust=fx["admission_trust"],
        runtime=fx["runtime"],
        operational_status_checker=fx["status_checker"],
        reservation_snapshot=fx["reservation_snapshot"],
        now_provider=lambda: fx["now_utc"],
        snapshot_authenticator=fx["snapshot_auth"],
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_GRANT_REQUIRED"):
        session.search(fx["authorized_query"], top_k=5)


def test_neg_02_valid_grant_unauthorized_query_fails_closed(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_QUERY_NOT_AUTHORIZED"):
        fx["session"].search("arbitrary unauthorized query", top_k=5)


def test_neg_03_exhausted_query_budget_fails_closed(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path, monkeypatch, max_queries=1)
    first = fx["session"].search(fx["authorized_query"], top_k=5)
    assert first["status"] == "OK"
    assert len(first["hits"]) == 2
    # Second query exceeds max_queries=1 (caught by durable ledger before model encoding).
    with pytest.raises(ValueError, match="ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED"):
        fx["session"].search(fx["authorized_query"], top_k=5)


def test_neg_04_reservation_replay_after_process_restart_fails_closed(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path, monkeypatch, max_queries=3)
    first = fx["session"].search(fx["authorized_query"], top_k=5)
    assert first["status"] == "OK"
    fx["session"].close()

    # Simulate fresh process restart attempting to replay the same reservation_id.
    restarted_session = ActualPilotRetrievalSession(
        config=fx["config"],
        retrieval_authority=fx["retrieval_authority"],
        admission_trust=fx["admission_trust"],
        runtime=fx["runtime"],
        operational_status_checker=fx["status_checker"],
        reservation_snapshot=fx["reservation_snapshot"],
        now_provider=lambda: fx["now_utc"],
        snapshot_authenticator=fx["snapshot_auth"],
        window_retriever=pilot_retrieval.retrieve_actual_pilot_video_windows,
        reservation_consumer=consume_operational_reservation,
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RESERVATION_REPLAY_REFUSED"):
        restarted_session.search(fx["authorized_query"], top_k=5)


def test_neg_05_expired_or_revoked_operational_status_fails_closed(tmp_path, monkeypatch):
    # Expired status
    fx_exp = _build_fixture_bundle(
        tmp_path / "expired", monkeypatch,
        status_issued_offset_seconds=-120, status_expires_offset_seconds=-5,
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OPERATIONAL_STATUS_EXPIRED"):
        fx_exp["session"].search(fx_exp["authorized_query"], top_k=5)

    # Stale (> 5 min freshness window per pilot_operational_status.py:201)
    fx_stale = _build_fixture_bundle(
        tmp_path / "stale", monkeypatch,
        status_issued_offset_seconds=-360, status_expires_offset_seconds=300,
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OPERATIONAL_STATUS_EXPIRED"):
        fx_stale["session"].search(fx_stale["authorized_query"], top_k=5)

    # Revoked status
    fx_rev = _build_fixture_bundle(
        tmp_path / "revoked", monkeypatch, status_state="REVOKED",
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OPERATIONAL_STATUS_REVOKED"):
        fx_rev["session"].search(fx_rev["authorized_query"], top_k=5)

    # Test-only operational status (verify_test_operational_status fixture) must fail closed
    fx_test_only = _build_fixture_bundle(
        tmp_path / "test_only", monkeypatch, status_test_only=True,
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID"):
        fx_test_only["session"].search(fx_test_only["authorized_query"], top_k=5)


def test_neg_06_changed_generation_revision_or_runtime_identity_fails_closed(tmp_path, monkeypatch):
    # Real authenticate_actual_pilot_video_snapshot catches tampered generation/revision!
    fx_gen = _build_fixture_bundle(
        tmp_path / "gen", monkeypatch, snapshot_generation_override=_hex("gen-tampered-999"),
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_SEALED_OUTPUT_MISMATCH"):
        fx_gen["session"].search(fx_gen["authorized_query"], top_k=5)

    fx_rev = _build_fixture_bundle(
        tmp_path / "rev", monkeypatch, snapshot_revision_override="99999999-8888-4777-8666-555555555555",
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_SEALED_OUTPUT_MISMATCH"):
        fx_rev["session"].search(fx_rev["authorized_query"], top_k=5)

    fx_rt = _build_fixture_bundle(
        tmp_path / "rt", monkeypatch, config_runtime_identity_override="wrong-runtime-id",
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_IDENTITY_MISMATCH"):
        fx_rt["session"].search(fx_rt["authorized_query"], top_k=5)

    # Missing runtime_identity (None or "") must fail closed with ACTUAL_PILOT_IDENTITY_MISMATCH
    for missing_value in (None, ""):
        fx_missing = _build_fixture_bundle(tmp_path / f"missing_{missing_value!r}", monkeypatch)
        object.__setattr__(fx_missing["runtime"].video_runtime.profile, "runtime_identity", missing_value)
        with pytest.raises(ValueError, match="ACTUAL_PILOT_IDENTITY_MISMATCH"):
            fx_missing["session"].search(fx_missing["authorized_query"], top_k=5)


def test_neg_07_simultaneous_desktop_and_mcp_mps_lock_contention_fails_closed(tmp_path, monkeypatch):
    shared_lock = tmp_path / "shared-mps.lock"
    fx_desktop = _build_fixture_bundle(
        tmp_path / "desktop", monkeypatch, mps_lock_path=shared_lock,
    )
    fx_mcp = _build_fixture_bundle(
        tmp_path / "mcp", monkeypatch, mps_lock_path=shared_lock,
        reservation_id="res-pilot-002", attempt_id="attempt-pilot-002",
    )

    entered = threading.Event()
    release = threading.Event()
    desktop_result: dict[str, Any] = {}
    orig_retriever = pilot_retrieval.retrieve_actual_pilot_video_windows

    def _blocking_retriever(*args, **kwargs):
        entered.set()
        assert release.wait(timeout=5.0)
        return orig_retriever(*args, **kwargs)

    fx_desktop["session"]._window_retriever = _blocking_retriever

    def _run_desktop():
        desktop_result["payload"] = fx_desktop["session"].search(
            fx_desktop["authorized_query"], top_k=5,
        )

    t = threading.Thread(target=_run_desktop)
    t.start()
    assert entered.wait(timeout=5.0)

    # While Desktop holds the global MPS lock, MCP must fail closed immediately!
    try:
        mcp_handler = build_actual_pilot_video_search_handler(fx_mcp["session"])
        mcp_resp = mcp_handler(query=fx_mcp["authorized_query"], top_k=5)
        assert mcp_resp["status"] == "ERROR"
        assert mcp_resp["error_code"] == "ACTUAL_PILOT_GLOBAL_MPS_LOCK_CONTENTION"
        assert mcp_resp["hits"] == []
    finally:
        release.set()
        t.join(timeout=5.0)

    assert desktop_result["payload"]["status"] == "OK"


def test_neg_08_authority_failure_after_startup_before_subsequent_query(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path, monkeypatch, max_queries=2)
    first = fx["session"].search(fx["authorized_query"], top_k=5)
    assert first["status"] == "OK"

    # Authority/revalidation fails after startup before query 2.
    fx["revalidation_state"]["allow"] = False
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_AUTHORITY_NO_LONGER_VALID"):
        fx["session"].search(fx["authorized_query"], top_k=5)


def test_neg_09_fake_runtime_results_presented_as_real_eg2_fail_closed(tmp_path, monkeypatch):
    # Case A: CheckedRealEG2Runtime with is_test_double=True
    fx_double = _build_fixture_bundle(tmp_path / "double", monkeypatch, runtime_is_test_double=True)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_FAKE_RUNTIME_REFUSED"):
        fx_double["session"].search(fx_double["authorized_query"], top_k=5)

    # Case B: CheckedSyntheticEG2Runtime disguised as runtime
    fx_syn = _build_fixture_bundle(tmp_path / "syn", monkeypatch)
    syn_profile = SyntheticEG2Profile(
        profile_id="syn-video",
        model_identity="synthetic",
        processor_identity="synthetic",
        encoder_contract_id="synthetic",
        preprocessing_id="syn",
        dimension=4,
        normalization_tolerance=1e-6,
    )
    syn_rt = CheckedSyntheticEG2Runtime(
        profile=syn_profile,
        text_encoder=lambda texts: np.zeros((len(texts), 4), dtype=np.float32),
        video_encoder=lambda _w: np.zeros((0, 4), dtype=np.float32),
    )
    session_with_syn = ActualPilotRetrievalSession(
        config=fx_syn["config"],
        retrieval_authority=fx_syn["retrieval_authority"],
        admission_trust=fx_syn["admission_trust"],
        runtime=syn_rt,
        operational_status_checker=fx_syn["status_checker"],
        reservation_snapshot=fx_syn["reservation_snapshot"],
        now_provider=lambda: fx_syn["now_utc"],
        snapshot_authenticator=fx_syn["snapshot_auth"],
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_FAKE_RUNTIME_REFUSED"):
        session_with_syn.search(fx_syn["authorized_query"], top_k=5)


def test_neg_10_client_shutdown_terminates_workers_and_fails_closed_on_unkillable(tmp_path, monkeypatch):
    class _GracefulWorker:
        def __init__(self):
            self.alive = True
            self.terminated = False

        def poll(self):
            return None if self.alive else 0

        def terminate(self):
            self.terminated = True
            self.alive = False

        def wait(self, timeout=None):
            return 0

    class _StubbornKillableWorker:
        def __init__(self):
            self.alive = True
            self.killed = False

        def poll(self):
            return None if self.alive else -9

        def terminate(self):
            pass  # Ignores SIGTERM

        def kill(self):
            self.killed = True
            self.alive = False

        def wait(self, timeout=None):
            return -9 if not self.alive else None

    class _UnkillableWorker:
        def poll(self):
            return None

        def terminate(self):
            pass

        def kill(self):
            pass

        def wait(self, timeout=None):
            return None

    # Clean shutdown terminates graceful + stubborn workers -> 0 survivors.
    fx_clean = _build_fixture_bundle(tmp_path / "clean", monkeypatch)
    w1, w2 = _GracefulWorker(), _StubbornKillableWorker()
    fx_clean["session"].register_worker(w1)
    fx_clean["session"].register_worker(w2)
    fx_clean["session"].close()
    assert w1.terminated and not w1.alive
    assert w2.killed and not w2.alive
    assert fx_clean["session"].surviving_workers() == ()
    with pytest.raises(ValueError, match="ACTUAL_PILOT_SESSION_CLOSED"):
        fx_clean["session"].search(fx_clean["authorized_query"], top_k=5)

    # Unkillable survivor -> fail closed with RuntimeError.
    fx_unkillable = _build_fixture_bundle(tmp_path / "unkillable", monkeypatch)
    fx_unkillable["session"].register_worker(_UnkillableWorker())
    with pytest.raises(RuntimeError, match="ACTUAL_PILOT_SURVIVING_MODEL_WORKERS_DETECTED"):
        fx_unkillable["session"].close()


# ---------------------------------------------------------------------------
# POSITIVE DESKTOP (BRIDGE) AND MCP PARITY TEST
# ---------------------------------------------------------------------------

def test_positive_desktop_bridge_and_mcp_parity(tmp_path, monkeypatch):
    fx_desktop = _build_fixture_bundle(
        tmp_path / "desktop", monkeypatch, reservation_id="res-desktop-1", attempt_id="att-desktop-1",
    )
    fx_mcp = _build_fixture_bundle(
        tmp_path / "mcp", monkeypatch, reservation_id="res-mcp-1", attempt_id="att-mcp-1",
    )

    # Desktop bridge dispatch via JSON-RPC handle_line
    dummy_context = argparse.Namespace(
        manifest=None, index_root=tmp_path, runtime=None, semantic_space=None,
        engine=None, point_metadata_snapshot=None, expected_point_snapshot_sha256=None,
    )
    bridge_server = bridge.BridgeServer(
        dummy_context,
        actual_pilot_retrieval_session=fx_desktop["session"],
    )
    assert "search_actual_pilot_video" in bridge_server.operations
    req_line = json.dumps({
        "protocol_version": 1,
        "request_id": "req-pilot-1",
        "operation": "search_actual_pilot_video",
        "arguments": {"query": fx_desktop["authorized_query"], "top_k": 5},
    }).encode("utf-8")
    bridge_envelope = json.loads(bridge_server.handle_line(req_line).decode("utf-8"))
    assert bridge_envelope["status"] == "OK"
    desktop_payload = bridge_envelope["result"]

    # MCP server dispatch via _make_server tool call
    mcp_handler = build_actual_pilot_video_search_handler(fx_mcp["session"])
    server = mcp_server._make_server(
        {"search_actual_pilot_video": mcp_handler},
        session_transport="single_peer_stdio",
        actual_pilot_retrieval_session=fx_mcp["session"],
    )
    tools_result = asyncio.run(server._on_list_tools(None, None)) if hasattr(server, "_on_list_tools") else None
    if tools_result is not None:
        assert [t.name for t in tools_result.tools] == ["search_actual_pilot_video"]
    mcp_payload = mcp_handler(query=fx_mcp["authorized_query"], top_k=5)

    # Verify strict structural & ordered hit parity between Desktop and MCP.
    assert desktop_payload["status"] == mcp_payload["status"] == "OK"
    assert desktop_payload["runtime_mode"] == mcp_payload["runtime_mode"] == "REAL_EG2"
    assert desktop_payload["generation_id"] == mcp_payload["generation_id"]
    assert desktop_payload["revision_id"] == mcp_payload["revision_id"]
    assert desktop_payload["profile_fingerprint"] == mcp_payload["profile_fingerprint"]
    assert desktop_payload["authority_receipt"]["authority_id"] == mcp_payload["authority_receipt"]["authority_id"]
    assert desktop_payload["authority_receipt"]["authority_sha256"] == mcp_payload["authority_receipt"]["authority_sha256"]
    assert (
        desktop_payload["authority_receipt"]["admission_receipt_sha256"]
        == mcp_payload["authority_receipt"]["admission_receipt_sha256"]
    )
    assert desktop_payload["authority_receipt"]["query_sha256"] == mcp_payload["authority_receipt"]["query_sha256"]
    assert desktop_payload["authority_receipt"]["operational_release_sha256"] == fx_desktop["release_digest"]
    assert mcp_payload["authority_receipt"]["operational_release_sha256"] == fx_mcp["release_digest"]

    assert len(desktop_payload["hits"]) == len(mcp_payload["hits"]) == 2
    assert desktop_payload["hits"] == mcp_payload["hits"]

    first_hit = desktop_payload["hits"][0]
    assert first_hit["rank"] == 1
    assert first_hit["window_fingerprint"] == fx_desktop["win_fp_1"]
    assert first_hit["source_sha256"] == fx_desktop["source_sha"]
    assert first_hit["occurrence_bindings"][0]["source_revision_id"] == fx_desktop["source_rev_id"]
    assert type(first_hit["stream_index"]) is int and first_hit["stream_index"] == 0
    assert type(first_hit["start_pts"]) is int and first_hit["start_pts"] == 90000
    assert type(first_hit["end_pts_exclusive"]) is int and first_hit["end_pts_exclusive"] == 180000
    assert type(first_hit["timebase_num"]) is int and first_hit["timebase_num"] == 1
    assert type(first_hit["timebase_den"]) is int and first_hit["timebase_den"] == 90000
    assert first_hit["evidence_class"] == "MATCHED"

    # Closing BridgeServer cleanly closes the actual-pilot session.
    bridge_server.close()
    assert fx_desktop["session"].closed is True


# ---------------------------------------------------------------------------
# AMBIGUITY, PARTIAL-FLAG & CLOSED CONFIG PINNING TESTS (BRIDGE & MCP)
# ---------------------------------------------------------------------------

def test_config_pinning_rejects_symlink_sha_mismatch_and_unknown_keys(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path, monkeypatch)

    # SHA-256 mismatch
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_CONFIG_SHA256_MISMATCH"):
        load_actual_pilot_retrieval_config(fx["config_path"], "0" * 64)

    # Symlink config rejected
    sym = tmp_path / "symlink-config.json"
    sym.symlink_to(fx["config_path"])
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_CONFIG_FILE_UNAVAILABLE"):
        load_actual_pilot_retrieval_config(sym, fx["config_sha"])

    # Unknown keys rejected
    raw_doc = json.loads(fx["config_path"].read_text("utf-8"))
    raw_doc["extra_unauthorized_flag"] = True
    bad_path, bad_sha = _write_json(tmp_path / "bad-config.json", raw_doc)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_CONFIG_UNKNOWN_FIELDS"):
        load_actual_pilot_retrieval_config(bad_path, bad_sha)


def test_ambiguity_and_partial_flags_rejected_on_bridge_and_mcp(tmp_path):
    cfg = str(tmp_path / "cfg.json")
    sha = "a" * 64

    # Partial flags
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_STARTUP_ARGUMENTS_INCOMPLETE"):
        validate_actual_pilot_retrieval_ambiguity(
            argparse.Namespace(actual_pilot_retrieval_config=cfg, expected_actual_pilot_retrieval_config_sha256=None)
        )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_STARTUP_ARGUMENTS_INCOMPLETE"):
        validate_actual_pilot_retrieval_ambiguity(
            argparse.Namespace(actual_pilot_retrieval_config=None, expected_actual_pilot_retrieval_config_sha256=sha)
        )

    # Ambiguous with --fake-embedder
    with pytest.raises(ValueError, match="ACTUAL_PILOT_AND_FAKE_EMBEDDER_AMBIGUOUS"):
        validate_actual_pilot_retrieval_ambiguity(
            argparse.Namespace(
                actual_pilot_retrieval_config=cfg,
                expected_actual_pilot_retrieval_config_sha256=sha,
                fake_embedder=True,
            )
        )

    # Ambiguous with --real-eg2-*
    with pytest.raises(ValueError, match="ACTUAL_PILOT_AND_LEGACY_REAL_EG2_AMBIGUOUS"):
        validate_actual_pilot_retrieval_ambiguity(
            argparse.Namespace(
                actual_pilot_retrieval_config=cfg,
                expected_actual_pilot_retrieval_config_sha256=sha,
                real_eg2_model_root="/tmp/model",
            )
        )

    # Ambiguous with --local-v2-selected
    with pytest.raises(ValueError, match="ACTUAL_PILOT_AND_LOCAL_V2_AMBIGUOUS"):
        validate_actual_pilot_retrieval_ambiguity(
            argparse.Namespace(
                actual_pilot_retrieval_config=cfg,
                expected_actual_pilot_retrieval_config_sha256=sha,
                local_v2_selected=True,
            )
        )

    # Ambiguous with --personal-local-*
    with pytest.raises(ValueError, match="ACTUAL_PILOT_AND_PERSONAL_LOCAL_AMBIGUOUS"):
        validate_actual_pilot_retrieval_ambiguity(
            argparse.Namespace(
                actual_pilot_retrieval_config=cfg,
                expected_actual_pilot_retrieval_config_sha256=sha,
                personal_local_library_model_root="/tmp/pl-model",
            )
        )

    # Verify CLI main() on BOTH bridge.py and mcp_server.py reject partial/ambiguous flags with exit code 2.
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")
    index_root = tmp_path / "idx"
    index_root.mkdir()
    collections_db = index_root / "collections.sqlite"
    collections_db.write_bytes(b"")

    bridge_rc = bridge.main([
        "--manifest", str(manifest),
        "--index-root", str(index_root),
        "--collections-db", str(collections_db),
        "--fake-embedder",
        "--actual-pilot-retrieval-config", cfg,
        "--expected-actual-pilot-retrieval-config-sha256", sha,
    ])
    assert bridge_rc == 2

    mcp_rc = mcp_server.main([
        "--manifest", str(manifest),
        "--index-root", str(index_root),
        "--fake-embedder",
        "--actual-pilot-retrieval-config", cfg,
        "--expected-actual-pilot-retrieval-config-sha256", sha,
    ])
    assert mcp_rc == 2


# ---------------------------------------------------------------------------
# PRESERVATION TEST: REAL_EG2_V2_SYNTHETIC_QUALIFICATION_NOT_SERVABLE
# ---------------------------------------------------------------------------

def test_preservation_real_eg2_v2_synthetic_qualification_not_servable(tmp_path):
    cfg = RealEG2StartupConfig(
        model_root=tmp_path / "model",
        receipt_path=tmp_path / "receipt.json",
        expected_receipt_sha256="b" * 64,
        representation_version="direct-modality-v2",
        precall_binding_path=tmp_path / "binding.json",
        expected_precall_binding_sha256="c" * 64,
    )
    with pytest.raises(ValueError, match="REAL_EG2_V2_SYNTHETIC_QUALIFICATION_NOT_SERVABLE"):
        resolve_process_local_real_eg2_bundle(cfg)


# ---------------------------------------------------------------------------
# OPENER END-TO-END & SUPERVISED CONTEXT SEAM TESTS
# ---------------------------------------------------------------------------

def test_opener_validates_digests_status_standalone_and_supervised_context(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path / "opener", monkeypatch)
    base_args = argparse.Namespace(
        actual_pilot_retrieval_config=str(fx["config_path"]),
        expected_actual_pilot_retrieval_config_sha256=fx["config_sha"],
    )

    # 1. Config SHA-256 mismatch -> fail closed
    bad_cfg_args = argparse.Namespace(
        actual_pilot_retrieval_config=str(fx["config_path"]),
        expected_actual_pilot_retrieval_config_sha256="0" * 64,
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_CONFIG_SHA256_MISMATCH"):
        open_actual_pilot_retrieval_from_transport_args(bad_cfg_args)

    # 2. Tampered operational release file digest -> fail closed
    orig_release_bytes = fx["release_path"].read_bytes()
    fx["release_path"].write_bytes(b'{"tampered":true}')
    try:
        with pytest.raises(ValueError, match="ACTUAL_PILOT_OPERATIONAL_RELEASE_SHA256_MISMATCH"):
            open_actual_pilot_retrieval_from_transport_args(base_args)
    finally:
        fx["release_path"].write_bytes(orig_release_bytes)

    # 3. Tampered retrieval authority file digest -> fail closed
    orig_auth_bytes = fx["authority_path"].read_bytes()
    fx["authority_path"].write_bytes(b'{"tampered":true}')
    try:
        with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_AUTHORITY_SHA256_MISMATCH"):
            open_actual_pilot_retrieval_from_transport_args(base_args)
    finally:
        fx["authority_path"].write_bytes(orig_auth_bytes)

    # 4. Standalone launch (supervised_context=None) rejects test_only=True status
    monkeypatch.setattr(pilot_trust_config, "load_pinned_operational_trust_config", lambda: object())
    monkeypatch.setattr(pilot_trust_config, "require_pinned_operational_role", lambda _cfg, _role: None)
    test_only_status = _make_verified_status(
        release_sha256=fx["release_digest"],
        attempt_id=fx["config"].attempt_id,
        now_utc=fx["now_utc"],
        test_only=True,
    )
    monkeypatch.setattr(
        pilot_operational_status,
        "load_current_operational_status",
        lambda **_kwargs: test_only_status,
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID"):
        open_actual_pilot_retrieval_from_transport_args(base_args)

    # 5. Standalone launch with valid non-test-only status still fails closed without supervised context
    monkeypatch.setattr(
        pilot_operational_status,
        "load_current_operational_status",
        lambda **_kwargs: fx["status_holder"]["status"],
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_LIVE_SUPERVISED_SESSION_REQUIRED"):
        open_actual_pilot_retrieval_from_transport_args(base_args)

    # 6. Supervised launch with test_only=True status fails closed
    bad_ctx = ActualPilotSupervisedContext(
        retrieval_authority=fx["retrieval_authority"],
        admission_trust=fx["admission_trust"],
        runtime=fx["runtime"],
        operational_status_checker=lambda: test_only_status,
        reservation_snapshot=fx["reservation_snapshot"],
        now_provider=lambda: fx["now_utc"],
        snapshot_authenticator=pilot_retrieval.authenticate_actual_pilot_video_snapshot,
        window_retriever=pilot_retrieval.retrieve_actual_pilot_video_windows,
        reservation_consumer=consume_operational_reservation,
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID"):
        open_actual_pilot_retrieval_from_transport_args(base_args, supervised_context=bad_ctx)

    # 7. Supervised launch with valid bindings returns live session and executes real retrieval
    good_ctx = ActualPilotSupervisedContext(
        retrieval_authority=fx["retrieval_authority"],
        admission_trust=fx["admission_trust"],
        runtime=fx["runtime"],
        operational_status_checker=fx["status_checker"],
        reservation_snapshot=fx["reservation_snapshot"],
        now_provider=lambda: fx["now_utc"],
        snapshot_authenticator=pilot_retrieval.authenticate_actual_pilot_video_snapshot,
        window_retriever=pilot_retrieval.retrieve_actual_pilot_video_windows,
        reservation_consumer=consume_operational_reservation,
    )
    opened = open_actual_pilot_retrieval_from_transport_args(base_args, supervised_context=good_ctx)
    assert type(opened) is ActualPilotRetrievalSession
    payload = opened.search(fx["authorized_query"], top_k=5)
    assert payload["status"] == "OK"
    assert payload["runtime_mode"] == "REAL_EG2"
    assert payload["limitation_marker"] == DISCOVERY_LIMITATION_MARKER
    assert payload["authority_receipt"]["limitation_marker"] == DISCOVERY_LIMITATION_MARKER
    assert len(payload["hits"]) == 2
    assert payload["hits"][0]["window_fingerprint"] == fx["win_fp_1"]
    opened.close()
    assert opened.closed is True


# ---------------------------------------------------------------------------
# VIP-RUL-374 DECISION 3: 14 MANDATORY STANDALONE POST-BUILD ACCEPTANCE TESTS
# ---------------------------------------------------------------------------

_OFFLINE_ENV = {
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1",
    "PYTHONNOUSERSITE": "1",
}


def _make_standalone_session(
    fx: dict[str, Any],
    *,
    retrieval_authority: object = "DEFAULT",
    historical_build_evidence: object = "DEFAULT",
    text_runtime_override: object | None = None,
    env: dict[str, str] | None = None,
    telemetry_sampler=None,
) -> tuple[ActualPilotRetrievalSession, dict[str, int]]:
    loader_calls = {"count": 0}

    def _loader():
        loader_calls["count"] += 1
        return text_runtime_override if text_runtime_override is not None else fx["video_runtime"]

    auth = fx["retrieval_authority"] if retrieval_authority == "DEFAULT" else retrieval_authority
    hist = fx["historical_build_evidence"] if historical_build_evidence == "DEFAULT" else historical_build_evidence
    args = argparse.Namespace(
        actual_pilot_retrieval_config=str(fx["config_path"]),
        expected_actual_pilot_retrieval_config_sha256=fx["config_sha"],
    )
    ctx = ActualPilotStandaloneContext(
        retrieval_authority=auth,
        admission_trust=fx["admission_trust"],
        historical_build_evidence=hist,
        text_runtime_loader=_loader,
        telemetry_sampler=telemetry_sampler,
        operational_status_checker=fx["status_checker"],
        reservation_snapshot=fx["reservation_snapshot"],
        now_provider=lambda: fx["now_utc"],
        env_provider=lambda: dict(_OFFLINE_ENV if env is None else env),
        snapshot_authenticator=pilot_retrieval.authenticate_actual_pilot_video_snapshot,
        reservation_consumer=consume_operational_reservation,
    )
    session = open_actual_pilot_retrieval_from_transport_args(args, standalone_context=ctx)
    assert type(session) is ActualPilotRetrievalSession
    return session, loader_calls


def test_s34_01_fresh_process_opens_admitted_generation_pass(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path / "s01", monkeypatch)
    session, loader_calls = _make_standalone_session(fx)
    assert loader_calls["count"] == 0  # Lazy load only on authorized query!
    payload = session.search(fx["authorized_query"], top_k=5)
    assert loader_calls["count"] == 1
    assert payload["status"] == "OK"
    assert payload["runtime_mode"] == "REAL_EG2"
    assert payload["limitation_marker"] == DISCOVERY_LIMITATION_MARKER
    assert payload["authority_receipt"]["limitation_marker"] == DISCOVERY_LIMITATION_MARKER
    assert len(payload["hits"]) == 2
    assert payload["hits"][0]["window_fingerprint"] == fx["win_fp_1"]
    assert payload["hits"][0]["start_pts"] == 90000
    assert payload["hits"][0]["timebase_den"] == 90000
    session.close()


def test_s34_02_no_live_build_runtime_pass(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path / "s02", monkeypatch)
    observed_telemetry: list[StandaloneRetrievalSessionTelemetry] = []

    def _sampler(text_inputs: int) -> StandaloneRetrievalSessionTelemetry:
        t = StandaloneRetrievalSessionTelemetry(
            model_loads=1,
            video_inputs=0,  # NEVER fabricates historical video_inputs!
            image_inputs=0,
            text_query_inputs=text_inputs,
            is_test_double=False,
            terminal_stopped=False,
            elapsed_seconds=0.05,
            peak_rss_bytes=200 * 1024 * 1024,
            mps_driver_bytes=200 * 1024 * 1024,
            temp_bytes=1024 * 1024,
        )
        observed_telemetry.append(t)
        return t

    session, _ = _make_standalone_session(fx, telemetry_sampler=_sampler)
    assert session._runtime is None  # Zero live BUILD PilotRuntime!
    payload = session.search(fx["authorized_query"], top_k=5)
    assert payload["status"] == "OK"
    assert len(observed_telemetry) == 1
    assert observed_telemetry[0].video_inputs == 0
    assert observed_telemetry[0].model_loads == 1
    session.close()

    # Fabricating historical video_inputs > 0 in standalone telemetry is rejected!
    fx_fab = _build_fixture_bundle(
        tmp_path / "s02_fab", monkeypatch, reservation_id="res-s02-fab", attempt_id="att-s02-fab",
    )
    bad_session, _ = _make_standalone_session(
        fx_fab,
        telemetry_sampler=lambda n: StandaloneRetrievalSessionTelemetry(
            model_loads=1, video_inputs=2, image_inputs=0, text_query_inputs=n,
            is_test_double=False, terminal_stopped=False, elapsed_seconds=0.05,
            peak_rss_bytes=200 * 1024 * 1024, mps_driver_bytes=200 * 1024 * 1024,
            temp_bytes=1024 * 1024,
        ),
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_STANDALONE_RESOURCE_CEILING_EXCEEDED"):
        bad_session.search(fx_fab["authorized_query"], top_k=5)


def test_s34_03_missing_retrieval_grant_and_offline_containment_rejected_before_model_load(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path / "s03", monkeypatch)
    loader_calls = {"count": 0}

    def _loader():
        loader_calls["count"] += 1
        return fx["video_runtime"]

    args = argparse.Namespace(
        actual_pilot_retrieval_config=str(fx["config_path"]),
        expected_actual_pilot_retrieval_config_sha256=fx["config_sha"],
    )
    # Missing RETRIEVAL grant -> rejected at opener AND session BEFORE model load!
    ctx_no_grant = ActualPilotStandaloneContext(
        retrieval_authority=None,
        admission_trust=fx["admission_trust"],
        historical_build_evidence=fx["historical_build_evidence"],
        text_runtime_loader=_loader,
        operational_status_checker=fx["status_checker"],
        reservation_snapshot=fx["reservation_snapshot"],
        now_provider=lambda: fx["now_utc"],
        env_provider=lambda: dict(_OFFLINE_ENV),
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_GRANT_REQUIRED"):
        open_actual_pilot_retrieval_from_transport_args(args, standalone_context=ctx_no_grant)
    assert loader_calls["count"] == 0

    # Missing offline containment -> rejected BEFORE model load!
    ctx_online = ActualPilotStandaloneContext(
        retrieval_authority=fx["retrieval_authority"],
        admission_trust=fx["admission_trust"],
        historical_build_evidence=fx["historical_build_evidence"],
        text_runtime_loader=_loader,
        operational_status_checker=fx["status_checker"],
        reservation_snapshot=fx["reservation_snapshot"],
        now_provider=lambda: fx["now_utc"],
        env_provider=lambda: {"HF_HUB_OFFLINE": "0", "TRANSFORMERS_OFFLINE": "1", "PYTHONNOUSERSITE": "1"},
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OFFLINE_CONTAINMENT_REQUIRED"):
        open_actual_pilot_retrieval_from_transport_args(args, standalone_context=ctx_online)
    assert loader_calls["count"] == 0


def test_s34_04_altered_historical_build_evidence_rejected_before_model_load(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path / "s04", monkeypatch)
    tampered_hist = HistoricalBuildEvidence(
        generation_id=fx["historical_build_evidence"].generation_id,
        revision_id=fx["historical_build_evidence"].revision_id,
        video_space_id=fx["historical_build_evidence"].video_space_id,
        admission_receipt_sha256=fx["historical_build_evidence"].admission_receipt_sha256,
        seal_receipt_sha256=_hex("tampered-seal-receipt"),
        immutable_manifest_sha256=fx["historical_build_evidence"].immutable_manifest_sha256,
        output_evidence_sha256=fx["historical_build_evidence"].output_evidence_sha256,
        build_authority_sha256=fx["historical_build_evidence"].build_authority_sha256,
        historical_video_inputs=fx["historical_build_evidence"].historical_video_inputs,
        artifact_commitments=fx["historical_build_evidence"].artifact_commitments,
        decision="ACTUAL_PILOT_ONLY_ADMITTED",
    )
    session, loader_calls = _make_standalone_session(fx, historical_build_evidence=tampered_hist)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_HISTORICAL_BUILD_EVIDENCE_MISMATCH"):
        session.search(fx["authorized_query"], top_k=5)
    assert loader_calls["count"] == 0


def test_s34_05_different_current_runtime_identity_rejected(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(
        tmp_path / "s05", monkeypatch, config_runtime_identity_override="different-runtime-v99",
    )
    session, _ = _make_standalone_session(fx)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_IDENTITY_MISMATCH"):
        session.search(fx["authorized_query"], top_k=5)


def test_s34_06_unauthorized_query_rejected_before_model_load(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path / "s06", monkeypatch)
    session, loader_calls = _make_standalone_session(fx)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_QUERY_NOT_AUTHORIZED"):
        session.search("arbitrary unauthorized natural language query", top_k=5)
    assert loader_calls["count"] == 0


def test_s34_07_reservation_replay_after_restart_rejected_before_model_load(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path / "s07", monkeypatch, max_queries=3)
    session1, calls1 = _make_standalone_session(fx)
    assert session1.search(fx["authorized_query"], top_k=5)["status"] == "OK"
    assert calls1["count"] == 1
    session1.close()

    # Fresh restarted process attempting to replay the same reservation_id fails BEFORE model load.
    session2, calls2 = _make_standalone_session(fx)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RESERVATION_REPLAY_REFUSED"):
        session2.search(fx["authorized_query"], top_k=5)
    assert calls2["count"] == 0


def test_s34_08_exhausted_query_budget_rejected_before_model_load(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path / "s08", monkeypatch, max_queries=1)
    session, calls = _make_standalone_session(fx)
    assert session.search(fx["authorized_query"], top_k=5)["status"] == "OK"
    assert calls["count"] == 1
    with pytest.raises(ValueError, match="ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED"):
        session.search(fx["authorized_query"], top_k=5)
    assert calls["count"] == 1  # No second load


def test_s34_09_different_client_lock_paths_cannot_bypass_global_concurrency(tmp_path, monkeypatch):
    trusted_dir = tmp_path / "common-trusted-lock-ns"
    # Client A and Client B specify COMPLETELY DIFFERENT mps_lock_path values in their configs!
    fx_a = _build_fixture_bundle(
        tmp_path / "client_a", monkeypatch,
        mps_lock_path=tmp_path / "client_a_custom" / "a.lock",
        reservation_id="res-s09-a", attempt_id="att-s09-a",
    )
    fx_b = _build_fixture_bundle(
        tmp_path / "client_b", monkeypatch,
        mps_lock_path=tmp_path / "client_b_custom" / "b.lock",
        reservation_id="res-s09-b", attempt_id="att-s09-b",
    )
    # Pin common trusted namespace AFTER building both fixtures (confirming config paths differ!)
    assert fx_a["config"].mps_lock_path != fx_b["config"].mps_lock_path
    monkeypatch.setattr(actual_pilot_search_transport, "TRUSTED_GLOBAL_MPS_LOCK_DIR", trusted_dir)

    session_a, _ = _make_standalone_session(fx_a)
    session_b, calls_b = _make_standalone_session(fx_b)

    entered = threading.Event()
    release = threading.Event()
    result_a: dict[str, Any] = {}
    orig_standalone = pilot_retrieval.retrieve_actual_pilot_video_windows_standalone

    def _blocking_standalone(*args, **kwargs):
        entered.set()
        assert release.wait(timeout=5.0)
        return orig_standalone(*args, **kwargs)

    session_a._window_retriever = _blocking_standalone

    t = threading.Thread(target=lambda: result_a.setdefault("p", session_a.search(fx_a["authorized_query"], top_k=5)))
    t.start()
    assert entered.wait(timeout=5.0)
    try:
        # Even though Client B's config had a different mps_lock_path, it MUST contend on trusted_dir!
        with pytest.raises(ValueError, match="ACTUAL_PILOT_GLOBAL_MPS_LOCK_CONTENTION"):
            session_b.search(fx_b["authorized_query"], top_k=5)
        assert calls_b["count"] == 0
    finally:
        release.set()
        t.join(timeout=5.0)
    assert result_a["p"]["status"] == "OK"


def test_s34_10_expired_or_revoked_status_rejected_before_model_load(tmp_path, monkeypatch):
    fx_rev = _build_fixture_bundle(tmp_path / "s10_rev", monkeypatch, status_state="REVOKED")
    loader_calls = {"count": 0}
    args = argparse.Namespace(
        actual_pilot_retrieval_config=str(fx_rev["config_path"]),
        expected_actual_pilot_retrieval_config_sha256=fx_rev["config_sha"],
    )
    ctx_rev = ActualPilotStandaloneContext(
        retrieval_authority=fx_rev["retrieval_authority"],
        admission_trust=fx_rev["admission_trust"],
        historical_build_evidence=fx_rev["historical_build_evidence"],
        text_runtime_loader=lambda: loader_calls.__setitem__("count", loader_calls["count"] + 1),
        operational_status_checker=fx_rev["status_checker"],
        reservation_snapshot=fx_rev["reservation_snapshot"],
        now_provider=lambda: fx_rev["now_utc"],
        env_provider=lambda: dict(_OFFLINE_ENV),
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OPERATIONAL_STATUS_REVOKED"):
        open_actual_pilot_retrieval_from_transport_args(args, standalone_context=ctx_rev)
    assert loader_calls["count"] == 0

    fx_exp = _build_fixture_bundle(
        tmp_path / "s10_exp", monkeypatch,
        status_issued_offset_seconds=-120, status_expires_offset_seconds=-5,
    )
    args_exp = argparse.Namespace(
        actual_pilot_retrieval_config=str(fx_exp["config_path"]),
        expected_actual_pilot_retrieval_config_sha256=fx_exp["config_sha"],
    )
    ctx_exp = ActualPilotStandaloneContext(
        retrieval_authority=fx_exp["retrieval_authority"],
        admission_trust=fx_exp["admission_trust"],
        historical_build_evidence=fx_exp["historical_build_evidence"],
        text_runtime_loader=lambda: loader_calls.__setitem__("count", loader_calls["count"] + 1),
        operational_status_checker=fx_exp["status_checker"],
        reservation_snapshot=fx_exp["reservation_snapshot"],
        now_provider=lambda: fx_exp["now_utc"],
        env_provider=lambda: dict(_OFFLINE_ENV),
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OPERATIONAL_STATUS_EXPIRED"):
        open_actual_pilot_retrieval_from_transport_args(args_exp, standalone_context=ctx_exp)
    assert loader_calls["count"] == 0


def test_s34_11_partial_or_unsealed_generation_rejected_before_model_load(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path / "s11", monkeypatch)
    # Tamper snapshot to be unsealed (empty seal dict)
    unsealed = AdmittedVideoRevisionSnapshot(
        generation_id=fx["snapshot"].generation_id,
        revision_id=fx["snapshot"].revision_id,
        video_space_id=fx["snapshot"].video_space_id,
        runtime_identity=fx["snapshot"].runtime_identity,
        space=fx["snapshot"].space,
        policy=fx["snapshot"].policy,
        records=fx["snapshot"].records,
        vectors=fx["snapshot"].vectors,
        seal=MappingProxyType({}),  # Unsealed!
        artifact_commitments=fx["snapshot"].artifact_commitments,
        authentication_sha256=fx["snapshot"].authentication_sha256,
        _seal=_ADMITTED_VIDEO_SNAPSHOT_SEAL,
    )
    monkeypatch.setattr(pilot_retrieval, "read_actual_pilot_video_revision", lambda _p, _t: unsealed)
    session, loader_calls = _make_standalone_session(fx)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_SEALED_OUTPUT_MISMATCH"):
        session.search(fx["authorized_query"], top_k=5)
    assert loader_calls["count"] == 0


def test_s34_12_existing_same_session_retrieval_has_no_regression(tmp_path, monkeypatch):
    fx = _build_fixture_bundle(tmp_path / "s12", monkeypatch)
    authenticated = pilot_retrieval.authenticate_actual_pilot_video_snapshot(
        fx["config"].index_root, fx["retrieval_authority"], fx["admission_trust"],
    )
    result = pilot_retrieval.retrieve_actual_pilot_video_windows(
        authenticated, fx["runtime"], fx["authorized_query"], fx["retrieval_authority"], top_k=5,
    )
    assert len(result.hits) == 2
    assert result.hits[0].window_fingerprint == fx["win_fp_1"]
    assert result.generation_id == fx["config"].generation_id


def test_s34_13_desktop_closed_then_mcp_launched_independently_pass(tmp_path, monkeypatch):
    trusted_dir = tmp_path / "shared-trusted-lock"
    fx_desktop = _build_fixture_bundle(
        tmp_path / "desktop", monkeypatch,
        mps_lock_path=trusted_dir / "actual-pilot-mps.lock",
        reservation_id="res-s13-desktop", attempt_id="att-s13-desktop",
    )
    fx_mcp = _build_fixture_bundle(
        tmp_path / "mcp", monkeypatch,
        mps_lock_path=trusted_dir / "actual-pilot-mps.lock",
        reservation_id="res-s13-mcp", attempt_id="att-s13-mcp",
    )
    monkeypatch.setattr(actual_pilot_search_transport, "TRUSTED_GLOBAL_MPS_LOCK_DIR", trusted_dir)

    # 1. Desktop opens standalone session, runs query via BridgeServer, and closes cleanly.
    desktop_session, _ = _make_standalone_session(fx_desktop)
    dummy_context = argparse.Namespace(
        manifest=None, index_root=tmp_path, runtime=None, semantic_space=None,
        engine=None, point_metadata_snapshot=None, expected_point_snapshot_sha256=None,
    )
    bridge_server = bridge.BridgeServer(dummy_context, actual_pilot_retrieval_session=desktop_session)
    req_line = json.dumps({
        "protocol_version": 1,
        "request_id": "req-s13-1",
        "operation": "search_actual_pilot_video",
        "arguments": {"query": fx_desktop["authorized_query"], "top_k": 5},
    }).encode("utf-8")
    desktop_resp = json.loads(bridge_server.handle_line(req_line).decode("utf-8"))
    assert desktop_resp["status"] == "OK"
    bridge_server.close()
    assert desktop_session.closed is True

    # 2. Independent MCP launches after Desktop closed and queries the admitted generation cleanly!
    mcp_session, _ = _make_standalone_session(fx_mcp)
    mcp_handler = build_actual_pilot_video_search_handler(mcp_session)
    mcp_payload = mcp_handler(query=fx_mcp["authorized_query"], top_k=5)
    assert mcp_payload["status"] == "OK"
    assert mcp_payload["hits"] == desktop_resp["result"]["hits"]
    mcp_session.close()
    assert mcp_session.closed is True


def test_s34_14_client_termination_leaves_zero_surviving_workers(tmp_path, monkeypatch):
    class _TrackedWorker:
        def __init__(self):
            self.alive = True

        def poll(self):
            return None if self.alive else 0

        def terminate(self):
            self.alive = False

        def wait(self, timeout=None):
            return 0

    fx = _build_fixture_bundle(tmp_path / "s14", monkeypatch)
    session, _ = _make_standalone_session(fx)
    worker = _TrackedWorker()
    session.register_worker(worker)
    assert len(session.surviving_workers()) == 1
    session.close()
    assert session.surviving_workers() == ()
    assert worker.alive is False


def test_s34_default_real_telemetry_sampler_catches_ceiling_breaches(tmp_path, monkeypatch):
    # Case 1: Real process RSS exceeds max_rss_bytes=1 with default telemetry_sampler=None
    fx_rss = _build_fixture_bundle(
        tmp_path / "rss_breach",
        monkeypatch,
        reservation_id="res-rss-1",
        attempt_id="att-rss-1",
        resource_ceilings_override={"max_rss_bytes": 1},
    )
    session_rss, _ = _make_standalone_session(fx_rss, telemetry_sampler=None)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_STANDALONE_RESOURCE_CEILING_EXCEEDED"):
        session_rss.search(fx_rss["authorized_query"], top_k=5)

    # Case 2: Real TMPDIR bytes exceed max_temp_bytes with default telemetry_sampler=None
    fx_tmp = _build_fixture_bundle(
        tmp_path / "tmp_breach",
        monkeypatch,
        reservation_id="res-tmp-1",
        attempt_id="att-tmp-1",
        resource_ceilings_override={"max_temp_bytes": 1024},
    )
    (fx_tmp["test_tmp"] / "oversized.bin").write_bytes(b"x" * 2048)
    session_tmp, _ = _make_standalone_session(fx_tmp, telemetry_sampler=None)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_STANDALONE_RESOURCE_CEILING_EXCEEDED"):
        session_tmp.search(fx_tmp["authorized_query"], top_k=5)
