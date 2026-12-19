"""VIP-RUL-382 Decision 4 & VIP-RUL-383 Decision 7 — Open-Query LOCAL_POLICY Acceptance Suite.

Black-box TDD acceptance tests covering all 16+ requirements for reusable
`LOCAL_POLICY` open-query retrieval sessions using generated fixtures and
in-memory doubles ONLY (zero real media, zero real model loads, zero C12
human-study queries).
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any

import numpy as np
import pytest

from persistent_local_index.video_persistence import (
    ActualPilotAdmissionTrustExpectation,
    VideoBuildSpec,
    append_video_window,
    begin_video_finalization,
    build_video_identity,
    canonical_json_bytes,
    observed_pilot_artifact_identities,
    open_video_revision,
    publish_actual_pilot_video_admission,
    resume_video_finalization,
    temporal_binding_sha256,
    video_revision_paths,
)
from vip_fvs import actual_pilot_search_transport, bridge, pilot_authority, pilot_retrieval
from vip_fvs.actual_pilot_search_transport import (
    ActualPilotRetrievalSession,
    ActualPilotStandaloneContext,
    CONFIG_SCHEMA_ID,
    DISCOVERY_LIMITATION_MARKER,
    GlobalMPSConcurrencyLock,
    build_actual_pilot_video_search_handler,
    load_actual_pilot_retrieval_config,
    open_actual_pilot_retrieval_from_transport_args,
    resolve_trusted_global_mps_lock_path,
)
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ProcessorReceipt,
    ordered_video_window_fingerprint,
)
from vip_fvs.local_policy_authority import (
    LOCAL_POLICY_SCHEMA_ID,
    create_local_policy_output_attestation,
    load_pinned_local_policy_authority,
    verify_local_policy_audit_ledger,
)
from vip_fvs.local_semantic import CheckedRealEG2Runtime, RealEG2Profile
from vip_fvs.pilot_authority import (
    PilotBuildAuthority,
    PilotRetrievalAuthority,
    PilotRunBudget,
    PilotTrustSnapshot,
    VerifiedPilotOperationalRelease,
    _VERIFIED_AUTHORITY_SEAL,
    _VERIFIED_OPERATIONAL_RELEASE_SEAL,
)
from vip_fvs.pilot_execution import consume_operational_reservation
from vip_fvs.pilot_retrieval import (
    HistoricalBuildEvidence,
    StandaloneRetrievalSessionTelemetry,
)
from vip_fvs.source_authority.signature_check import TrustStore


OPEN_QUERY_MARKER = "LOCAL_POLICY_OPEN_QUERY_SESSION"

_OFFLINE_ENV = {
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1",
    "PYTHONNOUSERSITE": "1",
}


def _hex(seed: str) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def _canonical_json(obj: Any) -> bytes:
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False,
    ).encode("utf-8")


def _write_json(path: Path, obj: Any) -> tuple[Path, str]:
    raw = _canonical_json(obj)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path, hashlib.sha256(raw).hexdigest()


def _unit_vec(weights: list[float], *, dim: int = 768) -> np.ndarray:
    arr = np.zeros(dim, dtype=np.float32)
    arr[: len(weights)] = np.asarray(weights, dtype=np.float32)
    norm = float(np.linalg.norm(arr.astype(np.float64)))
    return np.ascontiguousarray((arr / norm).astype(np.float32), dtype=np.float32)


def _deterministic_text_vec(text: str, *, dim: int = 768) -> np.ndarray:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    w0 = 0.25 + (digest[0] / 255.0)
    w1 = 0.25 + (digest[1] / 255.0)
    w2 = 0.05 + (digest[2] / 255.0) * 0.2
    return _unit_vec([w0, w1, w2], dim=dim)


def _make_real_video_profile() -> RealEG2Profile:
    return RealEG2Profile(
        profile_id="vip07-real-eg2-video-v2",
        representation_kind="VIDEO_WINDOW",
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


def _make_policy_doc(
    tmp_path: Path,
    *,
    now_utc: datetime,
    max_queries: int = 10,
    max_attempts: int = 5,
    max_encoded_inputs: int = 32,
    max_wall_clock_seconds: int = 1800,
    expires_in_seconds: int = 24 * 3600,
    policy_id: str = "local-policy-open-query-001",
) -> dict[str, Any]:
    ws_dir = (tmp_path / "workspace").resolve()
    ws_dir.mkdir(parents=True, exist_ok=True)
    src_root = (tmp_path / "sources").resolve()
    src_root.mkdir(parents=True, exist_ok=True)
    stop_file = (tmp_path / "policy" / "EMERGENCY_STOP").resolve()
    ledger_file = (ws_dir / "audit" / "audit-ledger.jsonl").resolve()

    return {
        "schema_id": LOCAL_POLICY_SCHEMA_ID,
        "policy_id": policy_id,
        "authority_mode": "LOCAL_POLICY",
        "owner_directive_ref": "OWNER-DIR-2026-12-19",
        "principal_architect_ruling_ref": "VIP-RUL-383",
        "valid_from": (now_utc - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at": (now_utc + timedelta(seconds=expires_in_seconds)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "allowed_corpus": {
            "corpus_id": "owner-local-corpus-open-query-v1",
            "source_root": str(src_root),
            "declared_inventory_sha256": _hex("declared-inventory-oq"),
            "allowed_source_sha256s": [_hex("source-video-1"), _hex("source-video-2")],
        },
        "allowed_operations": ["BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"],
        "allowed_workspaces": [str(ws_dir)],
        "pinned_identities": {
            "model_revision": "a" * 40,
            "weights_sha256": _hex("weights"),
            "processor_digest": _hex("processor"),
            "model_inventory_sha256": _hex("model-inventory"),
            "runtime_lock_sha256": _hex("runtime-lock"),
            "representation_version": "direct-modality-v2",
            "source_implementation_digests": {
                "local_semantic": _hex("impl-local-semantic"),
                "model_loader": _hex("impl-model-loader"),
                "qualification": _hex("impl-qualification"),
                "observer": _hex("impl-observer"),
            },
        },
        "resource_ceilings": {
            "max_model_loads": 1,
            "max_encoded_inputs": max_encoded_inputs,
            "max_wall_clock_seconds": max_wall_clock_seconds,
            "max_rss_bytes": 8 * 1024 * 1024 * 1024,
            "max_mps_driver_bytes": 8 * 1024 * 1024 * 1024,
            "max_temp_bytes": 1024 * 1024 * 1024,
            "max_cumulative_derived_bytes": 2 * 1024 * 1024 * 1024,
        },
        "attempt_budget": {
            "max_attempts": max_attempts,
            "max_queries": max_queries,
        },
        "containment": {
            "require_offline_env": True,
            "require_source_immutability": True,
            "emergency_stop_paths": [str(stop_file)],
        },
        "audit_ledger_path": str(ledger_file),
    }


def _persist_two_window_sealed_revision(
    index_root: Path,
    video_profile: RealEG2Profile,
    *,
    source_sha: str,
    source_rev_id: str,
    occ_id: str,
    policy_id: str,
) -> dict[str, Any]:
    windows_spec = [
        (0, 90000, _unit_vec([1.0, 0.0, 0.0], dim=video_profile.dimension), "w0"),
        (90000, 180000, _unit_vec([0.0, 1.0, 0.0], dim=video_profile.dimension), "w1"),
    ]
    built_windows = []
    expected_coverage = []
    for ordinal, (start_pts, end_pts, vec, tag) in enumerate(windows_spec):
        frame_sha = _hex(f"oq-frame-{tag}")
        frame = OrderedVideoFrame(
            frame_id=f"frame-{tag}",
            pts=start_pts,
            decoded_input_sha256=frame_sha,
            payload=f"frame-{tag}".encode("ascii"),
        )
        window = OrderedVideoWindow(
            source_sha256=source_sha,
            stream_index=0,
            start_pts=start_pts,
            end_pts_exclusive=end_pts,
            timebase_num=1,
            timebase_den=90000,
            construction_id=video_profile.window_construction_id,
            sampling_policy_id=video_profile.sampling_policy_id,
            sampling_policy_version=video_profile.sampling_policy_version,
            frames=(frame,),
        )
        win_fp = ordered_video_window_fingerprint(window)
        receipt = ProcessorReceipt(
            window_fingerprint=win_fp,
            frame_ids=(f"frame-{tag}",),
            decoded_input_sha256s=(frame_sha,),
            retained_frame_count=1,
            output_frame_ids=(f"frame-{tag}",),
            evidence_scope="forward_bound",
            processor_tensor_sha256=_hex(f"proc-tensor-{tag}"),
            model_consumed_tensor_sha256=_hex(f"model-tensor-{tag}"),
        )
        tb_sha = temporal_binding_sha256(
            window_fingerprint=win_fp,
            occurrence_id=occ_id,
            source_revision_id=source_rev_id,
            source_sha256=source_sha,
            authorization_ref=f"LOCAL_POLICY:{policy_id}",
            stream_index=0,
            start_pts=start_pts,
            end_pts_exclusive=end_pts,
            timebase_num=1,
            timebase_den=90000,
        )
        occ_binding = {
            "occurrence_id": occ_id,
            "source_revision_id": source_rev_id,
            "authorization_ref": f"LOCAL_POLICY:{policy_id}",
            "temporal_binding_sha256": tb_sha,
        }
        built_windows.append((window, receipt, tb_sha, vec, win_fp))
        expected_coverage.append(
            {
                "expected_ordinal": ordinal,
                "window_fingerprint": win_fp,
                "source_sha256": source_sha,
                "stream_index": 0,
                "start_pts": start_pts,
                "end_pts_exclusive": end_pts,
                "timebase_num": 1,
                "timebase_den": 90000,
                "construction_id": video_profile.window_construction_id,
                "sampling_policy_id": video_profile.sampling_policy_id,
                "sampling_policy_version": video_profile.sampling_policy_version,
                "occurrence_bindings": (occ_binding,),
            }
        )

    space = {
        "schema_id": "vip07.video-space.v1",
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": video_profile.model_identity,
        "processor_identity": video_profile.processor_identity,
        "encoder_contract_id": video_profile.encoder_contract_id,
        "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
        "dimension": video_profile.dimension,
        "dtype": "<f4",
        "normalization_tolerance": video_profile.normalization_tolerance,
    }
    policy = {
        "schema_id": "vip07.video-policy.v1",
        "window_construction_id": video_profile.window_construction_id,
        "sampling_policy_id": video_profile.sampling_policy_id,
        "sampling_policy_version": video_profile.sampling_policy_version,
        "preprocessing_id": video_profile.preprocessing_id,
        "stream_selection_policy_id": video_profile.stream_selection_policy_id,
        "source_time_policy_id": video_profile.source_time_policy_id,
    }
    spec = VideoBuildSpec(
        runtime_identity=video_profile.profile_fingerprint,
        qualification_mode="REAL_EG2",
        space=space,
        policy=policy,
        declared_inventory=(
            {
                "inventory_ordinal": 0,
                "source_sha256": source_sha,
                "source_revision_id": source_rev_id,
                "occurrence_id": occ_id,
                "authorization_ref": f"LOCAL_POLICY:{policy_id}",
            },
        ),
        expected_coverage=tuple(expected_coverage),
    )
    identity = build_video_identity(spec)
    paths = video_revision_paths(index_root, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        for window, receipt, tb_sha, vec, _win_fp in built_windows:
            append_video_window(
                store,
                window,
                receipt,
                (
                    {
                        "occurrence_id": occ_id,
                        "source_revision_id": source_rev_id,
                        "authorization_ref": f"LOCAL_POLICY:{policy_id}",
                        "temporal_binding_sha256": tb_sha,
                    },
                ),
                vec,
            )
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    inventory = {
        name: hashlib.sha256(path.read_bytes()).hexdigest()
        for name, path in (
            ("manifest", paths.manifest),
            ("database", paths.database),
            ("vectors", paths.vectors),
            ("seal", paths.seal_receipt),
        )
    }
    observed = observed_pilot_artifact_identities(
        runtime_identity=str(identity.generation["runtime_identity"]),
        space=identity.space,
        policy=identity.policy,
        declared_inventory=identity.declared_inventory,
        expected_coverage=identity.expected_coverage,
        seal=seal,
        artifact_inventory=inventory,
    )
    seal_receipt_sha256 = hashlib.sha256(
        b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00" + canonical_json_bytes(dict(seal))
    ).hexdigest()
    return {
        "identity": identity,
        "paths": paths,
        "seal": seal,
        "inventory": inventory,
        "observed": observed,
        "seal_receipt_sha256": seal_receipt_sha256,
        "win_fps": [item[4] for item in built_windows],
    }


def _make_open_query_bundle(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    query_scope_mode: str = "OPEN_QUERY",
    authority_queries: dict[str, Any] | None = None,
    config_max_query_chars: int | None = 512,
    config_session_ttl_seconds: int | None = 1800,
    config_max_queries: int = 10,
    authority_max_queries: int = 10,
    policy_max_queries: int = 10,
    policy_max_attempts: int = 5,
    policy_max_wall_clock_seconds: int = 1800,
    policy_expires_in_seconds: int = 24 * 3600,
    authority_id: str = "local-policy-open-ret-001",
    policy_id: str = "local-policy-open-query-001",
    attempt_id: str = "att-oq-001",
    reservation_id: str = "res-oq-001",
    extra_config_fields: dict[str, Any] | None = None,
    text_encoder_hook=None,
    trusted_lock_dir: Path | None = None,
) -> dict[str, Any]:
    now_utc = datetime.now(timezone.utc).replace(microsecond=0)
    test_tmp = tmp_path / "isolated_tmp"
    test_tmp.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("TMPDIR", str(test_tmp))
    monkeypatch.setattr(tempfile, "tempdir", str(test_tmp))
    for k, v in _OFFLINE_ENV.items():
        monkeypatch.setenv(k, v)
    lock_dir = trusted_lock_dir or (tmp_path / "trusted-locks")
    monkeypatch.setattr(actual_pilot_search_transport, "TRUSTED_GLOBAL_MPS_LOCK_DIR", lock_dir)

    policy_doc = _make_policy_doc(
        tmp_path,
        now_utc=now_utc,
        max_queries=policy_max_queries,
        max_attempts=policy_max_attempts,
        max_wall_clock_seconds=policy_max_wall_clock_seconds,
        expires_in_seconds=policy_expires_in_seconds,
        policy_id=policy_id,
    )
    policy_path, policy_sha = _write_json(tmp_path / "policy" / "local-policy.json", policy_doc)
    policy = load_pinned_local_policy_authority(policy_path, policy_sha, now_utc=now_utc)

    video_profile = _make_real_video_profile()
    source_sha = _hex("source-video-1")
    index_root = (tmp_path / "workspace" / "index").resolve()
    built = _persist_two_window_sealed_revision(
        index_root,
        video_profile,
        source_sha=source_sha,
        source_rev_id="src-rev-1",
        occ_id="occ-1",
        policy_id=policy_id,
    )
    identity = built["identity"]
    out_sha = built["observed"]["execution_output_evidence_sha256"]
    seal_sha = built["seal_receipt_sha256"]

    local_att = create_local_policy_output_attestation(
        policy,
        generation_id=identity.video_generation_id,
        revision_id=identity.video_revision_id,
        output_evidence_sha256=out_sha,
        seal_sha256=seal_sha,
        inspection_verdict="PASS",
        inspector_id="oq-test-inspector",
    )
    att_path, att_sha = _write_json(tmp_path / "workspace" / "local-att.json", local_att.to_dict())

    exec_sha = _hex("exec-oq")
    build_sha = _hex("build-oq")
    win_auth_sha = _hex("win-auth-oq")
    repr_sha = _hex("repr-oq")
    verified_att = pilot_authority.issue_local_policy_verified_output_attestation(
        local_att,
        policy,
        execution_identity_sha256=exec_sha,
        build_authority_sha256=build_sha,
        source_window_authorization_sha256=win_auth_sha,
        runtime_representation_identity_sha256=repr_sha,
        expected_generation_id=identity.video_generation_id,
        expected_revision_id=identity.video_revision_id,
        expected_output_evidence_sha256=out_sha,
        expected_seal_sha256=seal_sha,
    )
    _receipt, admission_sha = publish_actual_pilot_video_admission(
        built["paths"],
        built["seal"],
        operational_authorization=verified_att,
        operational_authority_verifier=pilot_authority.verify_actual_pilot_operational_authority,
        output_evidence_sha256=out_sha,
    )

    if authority_queries is None:
        if query_scope_mode == "OPEN_QUERY":
            authority_queries = {"mode": "OPEN_QUERY_LOCAL_POLICY", "max_query_chars": 512}
        else:
            authority_queries = {"query_sha256": _hex("fixed-default-query")}

    ret_doc = {
        "authority_id": authority_id,
        "sealed_index": {
            "generation_id": identity.video_generation_id,
            "revision_id": identity.video_revision_id,
            "space_id": identity.video_space_id,
            "immutable_manifest_sha256": built["seal"]["immutable_manifest_sha256"],
        },
        "artifact_inventory": built["inventory"],
        "pilot_admission_receipt_sha256": admission_sha,
        "queries": authority_queries,
        "planned_index": {"window_fingerprints": built["win_fps"]},
        "corpus": {"assets": [{"source_sha256": source_sha, "source_revision_id": "src-rev-1"}]},
        "limits": {
            "max_queries": authority_max_queries,
            "max_assets": 4,
            "max_windows": 8,
            "max_runtime_seconds": policy_max_wall_clock_seconds,
        },
    }
    ret_path, ret_sha = _write_json(tmp_path / "workspace" / "ret-auth.json", ret_doc)

    res_dir = (tmp_path / "workspace" / "reservations").resolve()
    res_dir.mkdir(parents=True, exist_ok=True)
    cmd = ["python", "-m", "vip_fvs.bridge"]
    ev_ns = str(res_dir.resolve(strict=True))
    _write_json(
        res_dir / f"{attempt_id}.json",
        {
            "schema_id": "vip07.pilot-attempt.v1",
            "attempt_id": attempt_id,
            "status": "RUNNING",
            "evidence_root_sha256": hashlib.sha256(os.fsencode(ev_ns)).hexdigest(),
            "input_sha256": ret_sha,
            "config_sha256": _hex("cfg-oq"),
            "command_sha256": hashlib.sha256(_canonical_json(cmd)).hexdigest(),
            "operational_reservation": {
                "reservation_id": reservation_id,
                "workload_sha256": ret_sha,
                "release_sha256": policy_sha,
                "evidence_namespace": ev_ns,
                "configuration_sha256": _hex("cfg-oq"),
                "execution_identity_sha256": exec_sha,
                "build_authority_sha256": build_sha,
                "runtime_representation_identity_sha256": repr_sha,
                "execution_command": cmd,
            },
        },
    )

    model_root = (tmp_path / "model").resolve()
    model_root.mkdir(parents=True, exist_ok=True)
    cfg_doc: dict[str, Any] = {
        "schema_id": CONFIG_SCHEMA_ID,
        "authority_mode": "LOCAL_POLICY",
        "local_policy_path": str(policy_path),
        "expected_local_policy_sha256": policy_sha,
        "local_policy_attestation_path": str(att_path),
        "expected_local_policy_attestation_sha256": att_sha,
        "model_root": str(model_root),
        "index_root": str(index_root),
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "video_space_id": identity.video_space_id,
        "profile_fingerprint": video_profile.profile_fingerprint,
        "runtime_identity": video_profile.runtime_identity,
        "admission_receipt_sha256": admission_sha,
        "retrieval_authority_path": str(ret_path),
        "expected_retrieval_authority_sha256": ret_sha,
        "reservation_dir": str(res_dir),
        "reservation_id": reservation_id,
        "attempt_id": attempt_id,
        "max_queries": config_max_queries,
    }
    if query_scope_mode is not None:
        cfg_doc["query_scope_mode"] = query_scope_mode
    if config_max_query_chars is not None:
        cfg_doc["max_query_chars"] = config_max_query_chars
    if config_session_ttl_seconds is not None:
        cfg_doc["session_ttl_seconds"] = config_session_ttl_seconds
    if extra_config_fields:
        cfg_doc.update(extra_config_fields)

    cfg_path, cfg_sha = _write_json(tmp_path / "workspace" / "transport-cfg.json", cfg_doc)

    observed_texts: list[str] = []
    loader_calls = {"count": 0}

    def _encode_texts(texts):
        for t in texts:
            observed_texts.append(t)
        if text_encoder_hook is not None:
            text_encoder_hook(texts)
        return np.stack([_deterministic_text_vec(t, dim=video_profile.dimension) for t in texts], axis=0)

    text_rt = CheckedRealEG2Runtime(
        profile=video_profile,
        text_encoder=_encode_texts,
        video_encoder=lambda _w: np.zeros((0, video_profile.dimension), dtype=np.float32),
        is_test_double=False,
    )

    def _loader():
        loader_calls["count"] += 1
        return text_rt

    # Also build objects needed for the explicit standalone_context open path.
    admission_raw = built["paths"].admission_receipt.read_bytes()
    admission_doc = json.loads(admission_raw.decode("utf-8"))
    op_auth = admission_doc["operational_authorization"]
    hist_evidence = HistoricalBuildEvidence(
        generation_id=identity.video_generation_id,
        revision_id=identity.video_revision_id,
        video_space_id=identity.video_space_id,
        admission_receipt_sha256=admission_sha,
        seal_receipt_sha256=admission_doc["seal_receipt_sha256"],
        immutable_manifest_sha256=admission_doc["immutable_manifest_sha256"],
        output_evidence_sha256=op_auth["output_evidence_sha256"],
        build_authority_sha256=op_auth["build_authority_sha256"],
        historical_video_inputs=len(built["win_fps"]),
        artifact_commitments={
            **dict(admission_doc["artifact_inventory"]),
            "admission": hashlib.sha256(admission_raw).hexdigest(),
        },
        decision=admission_doc["decision"],
    )
    admission_trust = ActualPilotAdmissionTrustExpectation(
        video_generation_id=identity.video_generation_id,
        video_revision_id=identity.video_revision_id,
        admission_receipt_sha256=admission_sha,
        operational_authorization=verified_att,
        operational_authority_verifier=pilot_authority.verify_actual_pilot_operational_authority,
    )

    return {
        "now_utc": now_utc,
        "policy": policy,
        "policy_doc": policy_doc,
        "policy_path": policy_path,
        "policy_sha": policy_sha,
        "stop_file": Path(policy_doc["containment"]["emergency_stop_paths"][0]),
        "audit_ledger_path": Path(policy_doc["audit_ledger_path"]),
        "video_profile": video_profile,
        "source_sha": source_sha,
        "index_root": index_root,
        "built": built,
        "identity": identity,
        "admission_sha": admission_sha,
        "admission_trust": admission_trust,
        "historical_build_evidence": hist_evidence,
        "ret_doc": ret_doc,
        "ret_path": ret_path,
        "ret_sha": ret_sha,
        "res_dir": res_dir,
        "cfg_doc": cfg_doc,
        "cfg_path": cfg_path,
        "cfg_sha": cfg_sha,
        "text_rt": text_rt,
        "loader": _loader,
        "loader_calls": loader_calls,
        "observed_texts": observed_texts,
        "lock_dir": lock_dir,
        "op_auth": op_auth,
    }


def _open_cli_session(
    fx: dict[str, Any],
    *,
    cfg_path: Path | None = None,
    cfg_sha: str | None = None,
    loader=None,
) -> ActualPilotRetrievalSession:
    args = argparse.Namespace(
        actual_pilot_retrieval_config=str(cfg_path or fx["cfg_path"]),
        expected_actual_pilot_retrieval_config_sha256=cfg_sha or fx["cfg_sha"],
    )
    session = open_actual_pilot_retrieval_from_transport_args(
        args,
        _local_policy_runtime_loader_override=loader or fx["loader"],
    )
    assert type(session) is ActualPilotRetrievalSession
    return session


def _build_manual_retrieval_authority(
    fx: dict[str, Any],
    *,
    allow_open_queries: bool,
    queries_payload: dict[str, Any],
    query_sha_for_budget: str | None = None,
) -> PilotRetrievalAuthority:
    policy = fx["policy"]
    op_auth = fx["op_auth"]
    limits = dict(fx["ret_doc"]["limits"])
    trust_snap = PilotTrustSnapshot(TrustStore(anchors={}), {}, policy.policy_sha256)
    op_release = VerifiedPilotOperationalRelease(
        release_id=f"local-policy:{policy.policy_id}",
        digest=policy.policy_sha256,
        envelope_bytes=b"{}",
        payload={
            "attempt_id": fx["cfg_doc"]["attempt_id"],
            "reservation_id": fx["cfg_doc"]["reservation_id"],
            "workload_sha256": fx["ret_sha"],
            "evidence_namespace": str(fx["res_dir"]),
            "execution_identity_sha256": op_auth["execution_identity_sha256"],
            "runtime_representation_identity_sha256": op_auth["runtime_representation_identity_sha256"],
            "build_authority_sha256": op_auth["build_authority_sha256"],
            "resource_ceilings": dict(policy.payload["resource_ceilings"]),
        },
        trust_snapshot=trust_snap,
        status_revalidator=lambda: trust_snap,
        test_only=False,
        current_status=None,
        trust_config_sha256=policy.policy_sha256,
        _seal=_VERIFIED_OPERATIONAL_RELEASE_SEAL,
    )
    run_budget = PilotRunBudget(
        fx["ret_doc"]["authority_id"],
        op_auth["build_authority_sha256"],
        limits,
        None if allow_open_queries else (query_sha_for_budget or _hex("fixed-default-query")),
        (fx["source_sha"],),
        allow_open_queries=allow_open_queries,
        _seal=PilotRunBudget._SEAL,
    )
    run_budget.bind_assets(((fx["source_sha"], "src-rev-1"),))
    build_auth = PilotBuildAuthority(
        authority_id="local-policy-build-manual",
        digest=op_auth["build_authority_sha256"],
        payload={"limits": limits},
        run_budget=run_budget,
        _seal=_VERIFIED_AUTHORITY_SEAL,
        test_only=False,
        trust_config_sha256=policy.policy_sha256,
        operational_release=op_release,
    )
    ret_payload = {
        **fx["ret_doc"],
        "queries": queries_payload,
        "authority_mode": "LOCAL_POLICY",
        "local_policy_path": str(fx["policy_path"]),
    }
    return PilotRetrievalAuthority(
        authority_id=fx["ret_doc"]["authority_id"],
        digest=fx["ret_sha"],
        build_authority_sha256=op_auth["build_authority_sha256"],
        payload=ret_payload,
        build_authority=build_auth,
        run_budget=run_budget,
        _seal=_VERIFIED_AUTHORITY_SEAL,
        test_only=False,
        trust_config_sha256=policy.policy_sha256,
        operational_release=op_release,
    )


def _open_standalone_context_session(
    fx: dict[str, Any],
    *,
    allow_open_queries: bool = True,
    queries_payload: dict[str, Any] | None = None,
    now_provider=None,
    monotonic_provider=None,
    loader=None,
    cfg_path: Path | None = None,
    cfg_sha: str | None = None,
) -> ActualPilotRetrievalSession:
    ret_auth = _build_manual_retrieval_authority(
        fx,
        allow_open_queries=allow_open_queries,
        queries_payload=queries_payload if queries_payload is not None else fx["ret_doc"]["queries"],
    )
    ctx_kwargs: dict[str, Any] = {
        "retrieval_authority": ret_auth,
        "admission_trust": fx["admission_trust"],
        "historical_build_evidence": fx["historical_build_evidence"],
        "text_runtime_loader": loader or fx["loader"],
        "now_provider": now_provider or (lambda: fx["now_utc"]),
        "env_provider": lambda: dict(_OFFLINE_ENV),
        "snapshot_authenticator": pilot_retrieval.authenticate_actual_pilot_video_snapshot,
        "reservation_consumer": consume_operational_reservation,
    }
    if monotonic_provider is not None:
        ctx_kwargs["monotonic_provider"] = monotonic_provider
    ctx = ActualPilotStandaloneContext(**ctx_kwargs)
    args = argparse.Namespace(
        actual_pilot_retrieval_config=str(cfg_path or fx["cfg_path"]),
        expected_actual_pilot_retrieval_config_sha256=cfg_sha or fx["cfg_sha"],
    )
    session = open_actual_pilot_retrieval_from_transport_args(args, standalone_context=ctx)
    assert type(session) is ActualPilotRetrievalSession
    return session


# ---------------------------------------------------------------------------
# 1. DUAL OPT-IN & FAIL-CLOSED VALIDATION (VIP-RUL-383 DECISION 1)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "open_field",
    [
        {"query_scope_mode": "OPEN_QUERY"},
        {"max_query_chars": 256},
        {"session_ttl_seconds": 600},
    ],
)
def test_01_hardware_se_rejects_open_query_fields_fail_closed(tmp_path, open_field):
    base_hw = {
        "schema_id": CONFIG_SCHEMA_ID,
        "authority_mode": "HARDWARE_SE",
        "index_root": str(tmp_path / "idx"),
        "generation_id": _hex("gen-hw"),
        "revision_id": "11111111-2222-4333-8444-555555555555",
        "video_space_id": "space-hw",
        "profile_fingerprint": _hex("prof-hw"),
        "runtime_identity": "vip07-real-eg2-direct-modality-v2",
        "admission_receipt_sha256": _hex("adm-hw"),
        "retrieval_authority_path": str(tmp_path / "ret.json"),
        "expected_retrieval_authority_sha256": _hex("ret-hw"),
        "operational_release_path": str(tmp_path / "rel.json"),
        "expected_operational_release_sha256": _hex("rel-hw"),
        "reservation_dir": str(tmp_path / "res"),
        "reservation_id": "res-hw-1",
        "attempt_id": "att-hw-1",
        "max_queries": 2,
        **open_field,
    }
    cfg_path, cfg_sha = _write_json(tmp_path / "hw-open-cfg.json", base_hw)
    with pytest.raises(ValueError, match="OPEN_QUERY_REQUIRES_LOCAL_POLICY"):
        load_actual_pilot_retrieval_config(cfg_path, cfg_sha)


@pytest.mark.parametrize(
    "bad_fields",
    [
        {"query_scope_mode": "FIXED_QUERY", "max_query_chars": 256},
        {"query_scope_mode": "FIXED_QUERY", "session_ttl_seconds": 600},
        {"max_query_chars": 256},  # omitted query_scope_mode defaults to FIXED_QUERY
        {"session_ttl_seconds": 600},
        {"query_scope_mode": "OPEN_QUERY", "allowed_query_sha256s": [_hex("q1")]},
        {"query_scope_mode": "OPEN_QUERY", "max_query_chars": 0},
        {"query_scope_mode": "OPEN_QUERY", "max_query_chars": 1025},
        {"query_scope_mode": "OPEN_QUERY", "max_query_chars": True},
        {"query_scope_mode": "OPEN_QUERY", "session_ttl_seconds": 0},
        {"query_scope_mode": "OPEN_QUERY", "session_ttl_seconds": 3601},
        {"query_scope_mode": "OPEN_QUERY", "session_ttl_seconds": False},
        {"query_scope_mode": "UNBOUNDED_MODE"},
    ],
)
def test_02_fixed_query_and_allowed_query_sha256s_conflicts_fail_closed(tmp_path, bad_fields):
    base_lp = {
        "schema_id": CONFIG_SCHEMA_ID,
        "authority_mode": "LOCAL_POLICY",
        "local_policy_path": str(tmp_path / "policy.json"),
        "expected_local_policy_sha256": _hex("pol"),
        "local_policy_attestation_path": str(tmp_path / "att.json"),
        "expected_local_policy_attestation_sha256": _hex("att"),
        "model_root": str(tmp_path / "model"),
        "index_root": str(tmp_path / "idx"),
        "generation_id": _hex("gen-lp"),
        "revision_id": "11111111-2222-4333-8444-555555555555",
        "video_space_id": "space-lp",
        "profile_fingerprint": _hex("prof-lp"),
        "runtime_identity": "vip07-real-eg2-direct-modality-v2",
        "admission_receipt_sha256": _hex("adm-lp"),
        "retrieval_authority_path": str(tmp_path / "ret.json"),
        "expected_retrieval_authority_sha256": _hex("ret-lp"),
        "reservation_dir": str(tmp_path / "res"),
        "reservation_id": "res-lp-1",
        "attempt_id": "att-lp-1",
        "max_queries": 4,
        **bad_fields,
    }
    cfg_path, cfg_sha = _write_json(tmp_path / "bad-lp-cfg.json", base_lp)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID"):
        load_actual_pilot_retrieval_config(cfg_path, cfg_sha)


def test_03_config_authority_mismatch_fails_closed_on_both_open_paths(tmp_path, monkeypatch):
    # Case A: OPEN_QUERY config + fixed query_sha256 authority JSON -> fails on CLI AND standalone_context
    fx_a = _make_open_query_bundle(
        tmp_path / "case_a",
        monkeypatch,
        query_scope_mode="OPEN_QUERY",
        authority_queries={"query_sha256": _hex("fixed-only")},
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID"):
        _open_cli_session(fx_a)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID"):
        _open_standalone_context_session(fx_a, allow_open_queries=True)
    assert fx_a["loader_calls"]["count"] == 0

    # Case B: FIXED_QUERY config + OPEN_QUERY_LOCAL_POLICY authority JSON -> fails on CLI AND standalone_context
    fx_b = _make_open_query_bundle(
        tmp_path / "case_b",
        monkeypatch,
        query_scope_mode="FIXED_QUERY",
        config_max_query_chars=None,
        config_session_ttl_seconds=None,
        authority_queries={"mode": "OPEN_QUERY_LOCAL_POLICY", "max_query_chars": 512},
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID"):
        _open_cli_session(fx_b)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID"):
        _open_standalone_context_session(fx_b, allow_open_queries=False)
    assert fx_b["loader_calls"]["count"] == 0

    # Case C: OPEN_QUERY config + OPEN_QUERY_LOCAL_POLICY authority but PilotRunBudget(allow_open_queries=False)
    fx_c = _make_open_query_bundle(tmp_path / "case_c", monkeypatch, query_scope_mode="OPEN_QUERY")
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID"):
        _open_standalone_context_session(fx_c, allow_open_queries=False)
    assert fx_c["loader_calls"]["count"] == 0

    # Case D: OPEN_QUERY_LOCAL_POLICY authority with extra unexpected key (closed key set)
    fx_d = _make_open_query_bundle(
        tmp_path / "case_d",
        monkeypatch,
        query_scope_mode="OPEN_QUERY",
        authority_queries={
            "mode": "OPEN_QUERY_LOCAL_POLICY",
            "max_query_chars": 512,
            "query_sha256": _hex("forbidden-extra-key"),
        },
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID"):
        _open_cli_session(fx_d)


# ---------------------------------------------------------------------------
# 2. MULTI-QUERY REUSE & SINGLE MODEL LOAD (VIP-RUL-383 DECISIONS 2 & 3)
# ---------------------------------------------------------------------------


def test_04_multi_query_reuse_single_model_load_and_markers(tmp_path, monkeypatch):
    fx = _make_open_query_bundle(tmp_path / "mq", monkeypatch, config_max_queries=6)
    session = _open_cli_session(fx)
    assert fx["loader_calls"]["count"] == 0  # Lazy load only on first authorized query

    queries = [
        "ballet dancer performing a pirouette on stage",
        "two dancers rehearsing a graceful lift in a studio",
        "close-up of pointe shoes moving across a wooden floor",
        "cargo ship container port in heavy rain",
    ]
    seen_digests: set[str] = set()
    try:
        for q in queries:
            payload = session.search(q, top_k=5)
            expected_sha = hashlib.sha256(q.encode("utf-8")).hexdigest()
            seen_digests.add(expected_sha)
            assert payload["status"] == "OK"
            assert payload["runtime_mode"] == "REAL_EG2"
            assert payload["limitation_marker"] == OPEN_QUERY_MARKER
            assert payload["limitation_marker"] != DISCOVERY_LIMITATION_MARKER
            assert payload["authority_receipt"]["limitation_marker"] == OPEN_QUERY_MARKER
            assert payload["authority_receipt"]["authority_mode"] == "LOCAL_POLICY"
            assert payload["authority_receipt"]["query_scope_mode"] == "OPEN_QUERY"
            assert payload["authority_receipt"]["query_sha256"] == expected_sha
            assert len(payload["hits"]) == 2
            for hit in payload["hits"]:
                assert type(hit["start_pts"]) is int
                assert type(hit["end_pts_exclusive"]) is int
                assert hit["end_pts_exclusive"] > hit["start_pts"]
                assert type(hit["timebase_num"]) is int and hit["timebase_num"] > 0
                assert type(hit["timebase_den"]) is int and hit["timebase_den"] > 0
        assert len(seen_digests) == 4
        assert fx["loader_calls"]["count"] == 1  # max_model_loads == 1 across all 4 queries
    finally:
        session.close()

    # Hash-chained audit ledger is intact and records query_sha256 without raw query text.
    verified_entries = verify_local_policy_audit_ledger(fx["policy"].audit_ledger_path)
    assert len(verified_entries) >= 5  # OPENED + 4 QUERY (+ CLOSED)
    raw_ledger = fx["audit_ledger_path"].read_text(encoding="utf-8")
    for q in queries:
        assert q not in raw_ledger
        assert hashlib.sha256(q.encode("utf-8")).hexdigest() in raw_ledger


def test_05_multilingual_utf8_queries_pass_unaltered_with_exact_sha256(tmp_path, monkeypatch):
    fx = _make_open_query_bundle(tmp_path / "i18n", monkeypatch, config_max_queries=5)
    session = _open_cli_session(fx)
    multilingual_queries = [
        "sahnede zarif bir dönüş yapan bale dansçısı",
        "舞台で優雅に回転するバレエダンサー",
        "danseuse classique répétant un grand jeté à l'opéra",
    ]
    try:
        for q in multilingual_queries:
            payload = session.search(q, top_k=2)
            assert payload["status"] == "OK"
            assert payload["authority_receipt"]["query_sha256"] == hashlib.sha256(
                q.encode("utf-8")
            ).hexdigest()
        # Exact unaltered UTF-8 strings reached embed_texts
        assert fx["observed_texts"] == multilingual_queries
        assert fx["loader_calls"]["count"] == 1
    finally:
        session.close()

    raw_ledger = fx["audit_ledger_path"].read_text(encoding="utf-8")
    for q in multilingual_queries:
        assert q not in raw_ledger
        assert hashlib.sha256(q.encode("utf-8")).hexdigest() in raw_ledger


# ---------------------------------------------------------------------------
# 3. CROSS-RESTART DURABLE BUDGET & CAMPAIGN MODEL-LOAD ACCOUNTING (DECISION 2)
# ---------------------------------------------------------------------------


def test_06_cross_restart_durable_query_budget_and_alias_resistance(tmp_path, monkeypatch):
    fx = _make_open_query_bundle(
        tmp_path / "restart_budget",
        monkeypatch,
        config_max_queries=3,
        authority_max_queries=3,
        policy_max_queries=3,
        policy_max_attempts=5,
    )

    # Session 1 (Desktop): runs 2 queries and closes cleanly.
    s1 = _open_cli_session(fx)
    assert s1.search("first open query before restart", top_k=2)["status"] == "OK"
    assert s1.search("second open query before restart", top_k=2)["status"] == "OK"
    assert fx["loader_calls"]["count"] == 1
    s1.close()

    # Session 2 (simulated Desktop->MCP switch with DIFFERENT reservation_dir under allowed_workspaces
    # + renamed/aliased config + new attempt_id/reservation_id):
    # MUST reuse the canonical policy-rooted (policy_id, retrieval_authority_id, generation_id) ledger,
    # MUST NOT fail with ACTUAL_PILOT_RESERVATION_REPLAY_REFUSED, and MUST NOT reset budget!
    alt_res_dir = (tmp_path / "restart_budget" / "workspace" / "reservations_alias_mcp").resolve()
    alt_res_dir.mkdir(parents=True, exist_ok=True)
    aliased_cfg = dict(fx["cfg_doc"])
    aliased_cfg["reservation_dir"] = str(alt_res_dir)
    aliased_cfg["attempt_id"] = "att-oq-alias-999"
    aliased_cfg["reservation_id"] = "res-oq-alias-999"
    alias_path, alias_sha = _write_json(
        tmp_path / "restart_budget" / "workspace" / "aliased-mcp-cfg.json", aliased_cfg
    )

    s2 = _open_cli_session(fx, cfg_path=alias_path, cfg_sha=alias_sha)
    try:
        assert s2.search("third cumulative query after restart", top_k=2)["status"] == "OK"
        # 4th cumulative query exceeds effective_max_queries=3 -> fail closed!
        with pytest.raises(ValueError, match="ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED"):
            s2.search("fourth query exceeds durable budget", top_k=2)
    finally:
        s2.close()

    # Verify canonical ledger rooted at local_policy.audit_ledger_path.parent recorded
    # queries_consumed == 3 and model_loads_consumed == 2.
    ledger_dir = fx["policy"].audit_ledger_path.parent
    ledger_files = [p for p in ledger_dir.iterdir() if p.is_file() and p.suffix == ".json"]
    assert len(ledger_files) >= 1
    ledger_before_s3 = json.loads(ledger_files[0].read_text(encoding="utf-8"))
    assert ledger_before_s3["queries_consumed"] == 3
    loads_before_s3 = ledger_before_s3["model_loads_consumed"]
    assert loads_before_s3 == 2

    # Session 3 (restarted after query budget exhaustion): hitting ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED
    # MUST NOT burn a campaign model-load unit or invoke the text runtime loader!
    loader_calls_before_s3 = fx["loader_calls"]["count"]
    s3 = _open_cli_session(fx, cfg_path=alias_path, cfg_sha=alias_sha)
    try:
        with pytest.raises(ValueError, match="ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED"):
            s3.search("fifth query on restarted exhausted session", top_k=2)
    finally:
        s3.close()
    assert fx["loader_calls"]["count"] == loader_calls_before_s3
    ledger_after_s3 = json.loads(ledger_files[0].read_text(encoding="utf-8"))
    assert ledger_after_s3["model_loads_consumed"] == loads_before_s3
    assert ledger_after_s3["queries_consumed"] == 3


def test_07_campaign_model_load_budget_exhaustion_fails_closed(tmp_path, monkeypatch):
    # Policy allows only 2 attempts (campaign model-load ceiling = 2) while query budget is 10.
    fx = _make_open_query_bundle(
        tmp_path / "campaign_loads",
        monkeypatch,
        config_max_queries=10,
        authority_max_queries=10,
        policy_max_queries=10,
        policy_max_attempts=2,
    )

    for idx in (1, 2):
        sess = _open_cli_session(fx)
        assert sess.search(f"campaign query number {idx}", top_k=2)["status"] == "OK"
        sess.close()
    assert fx["loader_calls"]["count"] == 2

    # 3rd session restart exceeds campaign model-load budget -> must fail closed BEFORE 3rd model load!
    loads_before_third = fx["loader_calls"]["count"]
    with pytest.raises(ValueError):
        s3 = _open_cli_session(fx)
        try:
            s3.search("third session should fail campaign model load budget", top_k=2)
        finally:
            s3.close()
    assert fx["loader_calls"]["count"] == loads_before_third


def test_08_corrupted_or_missing_established_ledger_fails_closed(tmp_path, monkeypatch):
    fx = _make_open_query_bundle(
        tmp_path / "corrupt_ledger",
        monkeypatch,
        config_max_queries=5,
        authority_max_queries=5,
        policy_max_queries=5,
    )

    # Establish the durable open-query ledger via Session 1.
    s1 = _open_cli_session(fx)
    assert s1.search("establish durable ledger query", top_k=2)["status"] == "OK"
    s1.close()

    # Locate the canonical policy-rooted open-query ledger JSON file under audit_ledger_path.parent.
    ledger_dir = fx["policy"].audit_ledger_path.parent
    ledger_files = [
        p for p in ledger_dir.iterdir()
        if p.is_file() and p.suffix == ".json"
    ]
    assert len(ledger_files) >= 1, "Expected canonical durable open-query ledger under audit_ledger_path.parent"
    ledger_file = ledger_files[0]
    original_bytes = ledger_file.read_bytes()

    # Case 1: Corrupted JSON in established ledger -> fail closed at open/search BEFORE model load.
    ledger_file.write_bytes(b"{corrupted-open-query-ledger")
    loads_before = fx["loader_calls"]["count"]
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED"):
        s2 = _open_cli_session(fx)
        try:
            s2.search("query against corrupted ledger", top_k=2)
        finally:
            s2.close()
    assert fx["loader_calls"]["count"] == loads_before

    # Case 2: Deleted established ledger while lock/audit history exists -> fail closed BEFORE model load.
    ledger_file.unlink()
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED"):
        s3 = _open_cli_session(fx)
        try:
            s3.search("query against missing established ledger", top_k=2)
        finally:
            s3.close()
    assert fx["loader_calls"]["count"] == loads_before

    # Restore valid ledger bytes so teardown sanity is clean.
    ledger_file.write_bytes(original_bytes)


# ---------------------------------------------------------------------------
# 4. PRE-LOCK INPUT VALIDATION & ZERO RAW-QUERY LOGGING (DECISION 3)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("bad_query", "bad_top_k", "expected_code"),
    [
        ("", 5, "ACTUAL_PILOT_QUERY_INVALID"),
        ("   \t\n  ", 5, "ACTUAL_PILOT_QUERY_INVALID"),
        (12345, 5, "ACTUAL_PILOT_QUERY_INVALID"),
        (None, 5, "ACTUAL_PILOT_QUERY_INVALID"),
        ("bad\ud800surrogate", 5, "ACTUAL_PILOT_QUERY_INVALID"),
        ("null\x00byte", 5, "ACTUAL_PILOT_QUERY_INVALID"),
        ("bell\x07control", 5, "ACTUAL_PILOT_QUERY_INVALID"),
        ("delete\x7fchar", 5, "ACTUAL_PILOT_QUERY_INVALID"),
        ("x" * 65, 5, "ACTUAL_PILOT_QUERY_TOO_LONG"),
        ("valid query text", 0, "ACTUAL_PILOT_TOP_K_INVALID"),
        ("valid query text", -1, "ACTUAL_PILOT_TOP_K_INVALID"),
        ("valid query text", True, "ACTUAL_PILOT_TOP_K_INVALID"),
        ("valid query text", 101, "ACTUAL_PILOT_TOP_K_INVALID"),
    ],
)
def test_09_pre_lock_input_validation_rejects_before_lock_load_or_budget(
    tmp_path, monkeypatch, bad_query, bad_top_k, expected_code
):
    fx = _make_open_query_bundle(
        tmp_path / "prelock_val",
        monkeypatch,
        config_max_query_chars=64,
        authority_queries={"mode": "OPEN_QUERY_LOCAL_POLICY", "max_query_chars": 64},
        config_max_queries=1,
        authority_max_queries=1,
        policy_max_queries=1,
    )
    session = _open_cli_session(fx)
    try:
        # Hold the global MPS lock from a competing holder to prove validation runs PRE-LOCK!
        contender_lock = GlobalMPSConcurrencyLock(resolve_trusted_global_mps_lock_path())
        with contender_lock.acquire():
            with pytest.raises(ValueError, match=expected_code):
                session.search(bad_query, top_k=bad_top_k)

        # Zero model loads and zero query budget consumed: a valid query still succeeds!
        assert fx["loader_calls"]["count"] == 0
        ok = session.search("clean valid query after invalid attempts", top_k=2)
        assert ok["status"] == "OK"
        assert fx["loader_calls"]["count"] == 1
    finally:
        session.close()


def test_10_zero_raw_query_text_in_errors_and_audit_ledger(tmp_path, monkeypatch):
    fx = _make_open_query_bundle(
        tmp_path / "no_raw_leak",
        monkeypatch,
        config_max_query_chars=32,
        authority_queries={"mode": "OPEN_QUERY_LOCAL_POLICY", "max_query_chars": 32},
    )
    session = _open_cli_session(fx)
    secret_long = "SECRET_PHRASE_TOO_LONG_" + ("z" * 40)
    secret_ctrl = "SECRET_CTRL_\x07_PHRASE"
    secret_ok = "SECRET_OK_QUERY_TOKEN"
    try:
        for bad, code in (
            (secret_long, "ACTUAL_PILOT_QUERY_TOO_LONG"),
            (secret_ctrl, "ACTUAL_PILOT_QUERY_INVALID"),
        ):
            with pytest.raises(ValueError) as exc_info:
                session.search(bad, top_k=2)
            assert code in str(exc_info.value)
            assert "SECRET_" not in str(exc_info.value)

        ok = session.search(secret_ok, top_k=2)
        assert ok["status"] == "OK"
    finally:
        session.close()

    ledger_text = fx["audit_ledger_path"].read_text(encoding="utf-8")
    assert "SECRET_" not in ledger_text
    assert secret_ok not in ledger_text
    assert hashlib.sha256(secret_ok.encode("utf-8")).hexdigest() in ledger_text


# ---------------------------------------------------------------------------
# 5. SESSION TTL & LOCAL_POLICY.EXPIRES_AT ENFORCEMENT (DECISION 3)
# ---------------------------------------------------------------------------


def test_11_session_ttl_monotonic_expiry_fails_closed(tmp_path, monkeypatch):
    clock = {"mono": 100.0}
    fx = _make_open_query_bundle(
        tmp_path / "ttl_mono",
        monkeypatch,
        config_session_ttl_seconds=60,
    )
    session = _open_standalone_context_session(
        fx,
        monotonic_provider=lambda: clock["mono"],
    )
    try:
        # Advance monotonic clock past session_ttl_seconds=60 BEFORE any query -> no model load!
        clock["mono"] = 160.5
        with pytest.raises(ValueError, match="ACTUAL_PILOT_SESSION_EXPIRED"):
            session.search("query after monotonic ttl expiry", top_k=2)
        assert fx["loader_calls"]["count"] == 0
    finally:
        session.close()


def test_12_local_policy_wall_clock_expiry_propagated_to_retrieval(tmp_path, monkeypatch):
    fx = _make_open_query_bundle(
        tmp_path / "policy_exp",
        monkeypatch,
        policy_expires_in_seconds=120,
    )
    wall = {"now": fx["now_utc"]}
    observed_now_utc: list[datetime | None] = []
    orig_standalone = pilot_retrieval.retrieve_actual_pilot_video_windows_standalone

    def _spy_standalone(*args, **kwargs):
        observed_now_utc.append(kwargs.get("now_utc"))
        return orig_standalone(*args, **kwargs)

    session = _open_standalone_context_session(fx, now_provider=lambda: wall["now"])
    session._window_retriever = _spy_standalone
    try:
        # Query 1 while policy is valid succeeds and propagates now_utc into pilot_retrieval.
        assert session.search("query while local policy valid", top_k=2)["status"] == "OK"
        assert observed_now_utc == [wall["now"]]

        # Advance wall clock past local_policy.expires_at -> fails closed with LOCAL_POLICY_EXPIRED.
        wall["now"] = fx["now_utc"] + timedelta(seconds=180)
        with pytest.raises(ValueError, match="LOCAL_POLICY_EXPIRED"):
            session.search("query after local policy wall clock expiry", top_k=2)
    finally:
        session.close()


# ---------------------------------------------------------------------------
# 6. RESIDENT-MODEL GLOBAL MPS LEASE & ACTIVE EXECUTION CONTAINMENT (DECISION 4)
# ---------------------------------------------------------------------------


def test_13_resident_model_holds_global_mps_lock_between_queries_and_releases_on_close(
    tmp_path, monkeypatch
):
    shared_lock_dir = tmp_path / "shared-mps-lock"
    fx_a = _make_open_query_bundle(
        tmp_path / "lease_a", monkeypatch, trusted_lock_dir=shared_lock_dir
    )
    fx_b = _make_open_query_bundle(
        tmp_path / "lease_b", monkeypatch, trusted_lock_dir=shared_lock_dir
    )
    # Ensure both sessions share the exact same trusted lock directory.
    monkeypatch.setattr(actual_pilot_search_transport, "TRUSTED_GLOBAL_MPS_LOCK_DIR", shared_lock_dir)

    session_a = _open_cli_session(fx_a)
    session_b = _open_cli_session(fx_b)
    try:
        # Query 1 loads resident model on Session A and holds the Global MPS lock between queries.
        assert session_a.search("resident lease query one", top_k=2)["status"] == "OK"
        assert fx_a["loader_calls"]["count"] == 1

        # While Session A's model is resident (between queries!), Session B MUST be blocked!
        with pytest.raises(ValueError, match="ACTUAL_PILOT_GLOBAL_MPS_LOCK_CONTENTION"):
            session_b.search("competing session while resident", top_k=2)
        assert fx_b["loader_calls"]["count"] == 0

        # Session A can still execute Query 2 without re-loading or contending with itself.
        assert session_a.search("resident lease query two", top_k=2)["status"] == "OK"
        assert fx_a["loader_calls"]["count"] == 1

        # Closing Session A releases the resident MPS lock and leaves 0 survivors.
        session_a.close()
        assert session_a.surviving_workers() == ()

        # Now Session B acquires the lock and succeeds cleanly!
        assert session_b.search("session b succeeds after a closes", top_k=2)["status"] == "OK"
        assert fx_b["loader_calls"]["count"] == 1
    finally:
        session_a.close()
        session_b.close()


def test_14_emergency_stop_between_queries_and_post_encode_releases_lock(tmp_path, monkeypatch):
    # Part A: EMERGENCY_STOP created between query 1 and query 2
    fx_a = _make_open_query_bundle(tmp_path / "estop_between", monkeypatch)
    s_a = _open_cli_session(fx_a)
    try:
        assert s_a.search("query before emergency stop", top_k=2)["status"] == "OK"
        fx_a["stop_file"].parent.mkdir(parents=True, exist_ok=True)
        fx_a["stop_file"].write_text("STOP", encoding="utf-8")
        with pytest.raises(ValueError, match="LOCAL_POLICY_EMERGENCY_STOP_ACTIVE"):
            s_a.search("query after emergency stop", top_k=2)
        # Lock must be released after emergency stop so a probe can acquire it!
        probe_lock = GlobalMPSConcurrencyLock(resolve_trusted_global_mps_lock_path())
        with probe_lock.acquire():
            pass
    finally:
        s_a.close()

    # Part B: EMERGENCY_STOP triggered DURING embed_texts (post-encode check)
    stop_holder: dict[str, Path] = {}

    def _trigger_stop_during_encode(_texts):
        stop_path = stop_holder["path"]
        stop_path.parent.mkdir(parents=True, exist_ok=True)
        stop_path.write_text("STOP_DURING_ENCODE", encoding="utf-8")

    fx_b = _make_open_query_bundle(
        tmp_path / "estop_during",
        monkeypatch,
        text_encoder_hook=_trigger_stop_during_encode,
    )
    stop_holder["path"] = fx_b["stop_file"]
    s_b = _open_cli_session(fx_b)
    try:
        with pytest.raises(ValueError, match="LOCAL_POLICY_EMERGENCY_STOP_ACTIVE"):
            s_b.search("query interrupted by emergency stop during encode", top_k=2)
        assert s_b.surviving_workers() == ()
        probe_lock = GlobalMPSConcurrencyLock(resolve_trusted_global_mps_lock_path())
        with probe_lock.acquire():
            pass
    finally:
        s_b.close()


def test_15_bounded_supervisory_termination_of_blocked_worker_on_emergency_stop(
    tmp_path, monkeypatch
):
    """Verify bounded supervisory termination of a blocked subprocess worker on EMERGENCY_STOP."""
    encode_entered = threading.Event()
    worker_proc: dict[str, subprocess.Popen[bytes]] = {}

    def _blocking_encode_hook(_texts):
        encode_entered.set()
        proc = worker_proc["proc"]
        # Wait on the tracked subprocess worker; supervisory termination on EMERGENCY_STOP
        # must kill it within bounded time so this hook unblocks cleanly.
        proc.wait(timeout=10.0)

    fx = _make_open_query_bundle(
        tmp_path / "estop_worker",
        monkeypatch,
        text_encoder_hook=_blocking_encode_hook,
    )
    session = _open_cli_session(fx)
    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    worker_proc["proc"] = proc
    session.register_worker(proc)

    outcome: dict[str, Any] = {}

    def _run_search():
        try:
            outcome["result"] = session.search("blocked worker emergency stop query", top_k=2)
        except BaseException as exc:  # noqa: BLE001
            outcome["error"] = exc

    t = threading.Thread(target=_run_search)
    t.start()
    try:
        assert encode_entered.wait(timeout=5.0), "embed_texts never entered"
        t0 = time.monotonic()
        fx["stop_file"].parent.mkdir(parents=True, exist_ok=True)
        fx["stop_file"].write_text("STOP_BLOCKED_WORKER", encoding="utf-8")
        t.join(timeout=8.0)
        elapsed = time.monotonic() - t0
        assert not t.is_alive(), "Search thread hung after EMERGENCY_STOP"
        assert elapsed < 8.0
        assert isinstance(outcome.get("error"), ValueError)
        assert "LOCAL_POLICY_EMERGENCY_STOP_ACTIVE" in str(outcome["error"])
        assert proc.poll() is not None, "Blocked subprocess worker survived EMERGENCY_STOP"
        assert session.surviving_workers() == ()
        # Global MPS lock must be released after supervisory termination!
        probe_lock = GlobalMPSConcurrencyLock(resolve_trusted_global_mps_lock_path())
        with probe_lock.acquire():
            pass
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=2.0)
        session.close()


def test_16_idempotent_cancel_and_worker_first_close_even_when_policy_expired(
    tmp_path, monkeypatch
):
    # Part A: Idempotent cancel(), single audit entry, MPS lock release, and refusal on search().
    fx_a = _make_open_query_bundle(tmp_path / "cancel_idemp", monkeypatch)
    s_a = _open_cli_session(fx_a)
    try:
        assert s_a.search("query before cancel", top_k=2)["status"] == "OK"
        s_a.cancel("USER_CANCELLED")
        s_a.cancel("USER_CANCELLED_AGAIN")  # idempotent!

        with pytest.raises(ValueError, match="ACTUAL_PILOT_SESSION_CANCELLED"):
            s_a.search("query after cancel", top_k=2)

        # Resident MPS lock must have been released on cancel().
        probe_lock = GlobalMPSConcurrencyLock(resolve_trusted_global_mps_lock_path())
        with probe_lock.acquire():
            pass
    finally:
        s_a.close()

    ledger_entries = [
        json.loads(line)
        for line in fx_a["audit_ledger_path"].read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    cancel_events = [e for e in ledger_entries if e.get("event_type") == "RETRIEVAL_SESSION_CANCELLED"]
    close_events = [e for e in ledger_entries if e.get("event_type") == "RETRIEVAL_SESSION_CLOSED"]
    assert len(cancel_events) == 1
    assert len(close_events) == 1

    # Part B: Worker-first close() teardown is NOT bypassed even if policy expired / file removed.
    class _StubbornWorker:
        def poll(self):
            return None  # Always reports alive

        def terminate(self):
            pass

        def kill(self):
            pass

        def wait(self, timeout=None):
            raise subprocess.TimeoutExpired(cmd="stubborn", timeout=timeout or 0.1)

    fx_b = _make_open_query_bundle(tmp_path / "close_expired", monkeypatch, policy_expires_in_seconds=60)
    wall = {"now": fx_b["now_utc"]}
    s_b = _open_standalone_context_session(fx_b, now_provider=lambda: wall["now"])
    s_b._worker_grace = 0.05
    s_b.register_worker(_StubbornWorker())
    # Expire wall clock AND delete policy file on disk before close().
    wall["now"] = fx_b["now_utc"] + timedelta(hours=2)
    fx_b["policy_path"].unlink()
    with pytest.raises(RuntimeError, match="ACTUAL_PILOT_SURVIVING_MODEL_WORKERS_DETECTED"):
        s_b.close()


# ---------------------------------------------------------------------------
# 7. DESKTOP (BRIDGE) <-> MCP PARITY & FIXED-QUERY PRESERVATION (DECISIONS 7 & 9)
# ---------------------------------------------------------------------------


def test_17_desktop_bridge_and_mcp_parity_for_open_query_sessions(tmp_path, monkeypatch):
    shared_lock_dir = tmp_path / "parity-lock"
    fx_desktop = _make_open_query_bundle(
        tmp_path / "parity_desktop",
        monkeypatch,
        trusted_lock_dir=shared_lock_dir,
        config_max_queries=10,
        authority_max_queries=10,
        policy_max_queries=10,
    )
    fx_mcp = _make_open_query_bundle(
        tmp_path / "parity_mcp",
        monkeypatch,
        trusted_lock_dir=shared_lock_dir,
        config_max_queries=10,
        authority_max_queries=10,
        policy_max_queries=10,
    )
    monkeypatch.setattr(actual_pilot_search_transport, "TRUSTED_GLOBAL_MPS_LOCK_DIR", shared_lock_dir)

    queries = [
        "ballet dancer performing a pirouette on stage",
        "close-up of pointe shoes moving across a wooden floor",
        "sahnede zarif bir dönüş yapan bale dansçısı",
    ]

    # Surface 1: Native Desktop BridgeServer
    desktop_session = _open_cli_session(fx_desktop)
    dummy_ctx = argparse.Namespace(
        manifest=None,
        index_root=tmp_path,
        runtime=None,
        semantic_space=None,
        engine=None,
        point_metadata_snapshot=None,
        expected_point_snapshot_sha256=None,
    )
    bridge_server = bridge.BridgeServer(dummy_ctx, actual_pilot_retrieval_session=desktop_session)
    desktop_results: list[dict[str, Any]] = []
    try:
        for i, q in enumerate(queries):
            req_line = json.dumps(
                {
                    "protocol_version": 1,
                    "request_id": f"req-oq-{i}",
                    "operation": "search_actual_pilot_video",
                    "arguments": {"query": q, "top_k": 5},
                }
            ).encode("utf-8")
            resp = json.loads(bridge_server.handle_line(req_line).decode("utf-8"))
            assert resp["status"] == "OK"
            desktop_results.append(resp["result"])
    finally:
        bridge_server.close()
    assert desktop_session.closed is True
    assert fx_desktop["loader_calls"]["count"] == 1

    # Surface 2: Independent MCP search handler (after Desktop closed)
    mcp_session = _open_cli_session(fx_mcp)
    mcp_handler = build_actual_pilot_video_search_handler(mcp_session)
    mcp_results: list[dict[str, Any]] = []
    try:
        for q in queries:
            mcp_payload = mcp_handler(query=q, top_k=5)
            assert mcp_payload["status"] == "OK"
            mcp_results.append(mcp_payload)
    finally:
        mcp_session.close()
    assert mcp_session.closed is True
    assert fx_mcp["loader_calls"]["count"] == 1

    # Assert 100% parity across all 3 queries.
    for d_res, m_res in zip(desktop_results, mcp_results, strict=True):
        assert d_res["limitation_marker"] == OPEN_QUERY_MARKER
        assert m_res["limitation_marker"] == OPEN_QUERY_MARKER
        assert d_res["authority_receipt"]["query_scope_mode"] == "OPEN_QUERY"
        assert m_res["authority_receipt"]["query_scope_mode"] == "OPEN_QUERY"
        assert d_res["authority_receipt"]["query_sha256"] == m_res["authority_receipt"]["query_sha256"]
        assert d_res["hits"] == m_res["hits"]
        for hit in d_res["hits"]:
            assert type(hit["start_pts"]) is int
            assert type(hit["end_pts_exclusive"]) is int
            assert type(hit["timebase_num"]) is int and hit["timebase_num"] > 0
            assert type(hit["timebase_den"]) is int and hit["timebase_den"] > 0


def test_18_fixed_query_and_pilot_run_budget_default_preservation(tmp_path, monkeypatch):
    authorized_query = "fixed authorized mountain sunrise"
    authorized_sha = hashlib.sha256(authorized_query.encode("utf-8")).hexdigest()

    # 1. PilotRunBudget default (allow_open_queries=False) strictly enforces query_sha256 equality.
    budget = PilotRunBudget(
        "auth-fixed",
        _hex("build-fixed"),
        {"max_queries": 2, "max_assets": 2, "max_windows": 4, "max_runtime_seconds": 60},
        authorized_sha,
        (_hex("src-1"),),
        _seal=PilotRunBudget._SEAL,
    )
    budget.bind_assets(((_hex("src-1"), "rev-1"),))
    with pytest.raises(ValueError, match="PILOT_RUN_BUDGET_QUERY_SCOPE_EXCEEDED"):
        budget.reserve_query(_hex("different-query"))

    # 2. FIXED_QUERY LOCAL_POLICY session retains exact query_sha256 matching,
    #    DISCOVERY_V1_OPEN_QUERY_AUTHORITY_PENDING marker, and single-use reservation replay refusal.
    fx = _make_open_query_bundle(
        tmp_path / "fixed_preserve",
        monkeypatch,
        query_scope_mode=None,  # omitted -> defaults to FIXED_QUERY
        config_max_query_chars=None,
        config_session_ttl_seconds=None,
        authority_queries={"query_sha256": authorized_sha},
        config_max_queries=3,
        authority_max_queries=3,
        policy_max_queries=3,
    )
    s1 = _open_cli_session(fx)
    try:
        with pytest.raises(ValueError, match="ACTUAL_PILOT_QUERY_NOT_AUTHORIZED"):
            s1.search("unmatched open query on fixed session", top_k=2)
        assert fx["loader_calls"]["count"] == 0

        ok = s1.search(authorized_query, top_k=2)
        assert ok["status"] == "OK"
        assert ok["limitation_marker"] == DISCOVERY_LIMITATION_MARKER
        assert ok["authority_receipt"]["limitation_marker"] == DISCOVERY_LIMITATION_MARKER
        assert fx["loader_calls"]["count"] == 1
    finally:
        s1.close()

    # Reopening the same FIXED_QUERY config MUST still refuse reservation replay!
    s2 = _open_cli_session(fx)
    try:
        with pytest.raises(ValueError, match="ACTUAL_PILOT_RESERVATION_REPLAY_REFUSED"):
            s2.search(authorized_query, top_k=2)
    finally:
        s2.close()


# ---------------------------------------------------------------------------
# 8. GATE 2 REGRESSION TESTS — RESIDENT MPS LOCK & RUNTIME CLEANUP ON FAILURE
# ---------------------------------------------------------------------------


def test_19_policy_expiry_on_q2_releases_resident_mps_lock(tmp_path, monkeypatch):
    fx = _make_open_query_bundle(
        tmp_path / "g2_q2_expiry",
        monkeypatch,
        policy_expires_in_seconds=120,
    )
    wall = {"now": fx["now_utc"]}
    session = _open_standalone_context_session(fx, now_provider=lambda: wall["now"])
    try:
        # Q1 loads resident model and holds GlobalMPSConcurrencyLock.
        assert session.search("q1 while policy active", top_k=2)["status"] == "OK"
        assert session._loaded_text_runtime is not None

        # Advance wall clock past local_policy.expires_at -> Q2 fails closed AND releases MPS lock!
        wall["now"] = fx["now_utc"] + timedelta(seconds=180)
        with pytest.raises(ValueError, match="LOCAL_POLICY_EXPIRED"):
            session.search("q2 after policy expiry", top_k=2)

        assert session._loaded_text_runtime is None
        probe_lock = GlobalMPSConcurrencyLock(resolve_trusted_global_mps_lock_path())
        with probe_lock.acquire():
            pass
    finally:
        session.close()


def test_20_unverified_fake_runtime_from_loader_refused_and_releases_mps_lock(
    tmp_path, monkeypatch
):
    fx = _make_open_query_bundle(tmp_path / "g2_fake_rt", monkeypatch)
    fake_rt = CheckedRealEG2Runtime(
        profile=fx["video_profile"],
        text_encoder=lambda texts: np.stack(
            [_deterministic_text_vec(t, dim=fx["video_profile"].dimension) for t in texts],
            axis=0,
        ),
        video_encoder=lambda _w: np.zeros((0, fx["video_profile"].dimension), dtype=np.float32),
        is_test_double=True,  # Fake/test-double runtime must be refused!
    )
    session = _open_cli_session(fx, loader=lambda: fake_rt)
    try:
        with pytest.raises(ValueError, match="ACTUAL_PILOT_FAKE_RUNTIME_REFUSED"):
            session.search("query with fake runtime", top_k=2)
        assert session._loaded_text_runtime is None
        probe_lock = GlobalMPSConcurrencyLock(resolve_trusted_global_mps_lock_path())
        with probe_lock.acquire():
            pass
    finally:
        session.close()


@pytest.mark.parametrize("crash_on_call", [1, 2])
def test_21_embed_texts_crash_on_q1_or_q2_releases_mps_lock_and_clears_runtime(
    tmp_path, monkeypatch, crash_on_call
):
    call_counter = {"n": 0}

    def _crashing_hook(_texts):
        call_counter["n"] += 1
        if call_counter["n"] == crash_on_call:
            raise RuntimeError(f"SIMULATED_ENCODE_CRASH_CALL_{crash_on_call}")

    fx = _make_open_query_bundle(
        tmp_path / f"g2_crash_{crash_on_call}",
        monkeypatch,
        text_encoder_hook=_crashing_hook,
    )
    session = _open_cli_session(fx)
    try:
        if crash_on_call == 2:
            assert session.search("healthy q1 before q2 crash", top_k=2)["status"] == "OK"
            assert session._loaded_text_runtime is not None

        with pytest.raises(RuntimeError, match=f"SIMULATED_ENCODE_CRASH_CALL_{crash_on_call}"):
            session.search("crashing query", top_k=2)

        # Resident runtime cleared and GlobalMPSConcurrencyLock released immediately!
        assert session._loaded_text_runtime is None
        probe_lock = GlobalMPSConcurrencyLock(resolve_trusted_global_mps_lock_path())
        with probe_lock.acquire():
            pass
    finally:
        session.close()
