"""VIP-RUL-380 Decision 4 & 5 — Minimum-Viable LOCAL_POLICY Authority TDD Suite.

Covers all 18 mandatory acceptance tests using generated fixtures and in-memory
doubles ONLY (zero real media, zero real model loads, zero root operational-status).
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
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
from vip_fvs import actual_pilot_search_transport, pilot_authority, pilot_retrieval
from vip_fvs.actual_pilot_search_transport import (
    ActualPilotRetrievalSession,
    ActualPilotStandaloneContext,
    CONFIG_SCHEMA_ID,
    DISCOVERY_LIMITATION_MARKER,
    load_actual_pilot_retrieval_config,
    open_actual_pilot_retrieval_from_transport_args,
)
from vip_fvs.local_policy_authority import (
    EmergencyStopMonitor,
    LOCAL_POLICY_SCHEMA_ID,
    append_local_policy_audit_entry,
    assert_no_emergency_stop,
    create_local_policy_output_attestation,
    load_pinned_local_policy_authority,
    require_local_policy_corpus,
    require_local_policy_offline_env,
    require_local_policy_operation,
    require_local_policy_resource_and_budget,
    require_local_policy_workspace,
    resolve_authority_mode,
    verify_local_policy_audit_ledger,
    verify_local_policy_output_attestation,
)
from vip_fvs.local_semantic import CheckedRealEG2Runtime, RealEG2Profile
from vip_fvs.pilot_authority import (
    IssuerStatus,
    PilotAuthorityUnavailable,
    PilotBuildAuthority,
    PilotRetrievalAuthority,
    PilotRunBudget,
    PilotTrustSnapshot,
    VerifiedPilotOperationalRelease,
    _VERIFIED_AUTHORITY_SEAL,
    _VERIFIED_OPERATIONAL_RELEASE_SEAL,
    resolve_pilot_authority_mode,
)
from vip_fvs.pilot_execution import consume_operational_reservation
from vip_fvs.pilot_retrieval import HistoricalBuildEvidence
from vip_fvs.source_authority.signature_check import TrustStore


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


def _make_policy_doc(
    tmp_path: Path,
    *,
    now_utc: datetime | None = None,
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    now = (now_utc or datetime.now(timezone.utc)).replace(microsecond=0)
    ws_dir = (tmp_path / "workspace").resolve()
    ws_dir.mkdir(parents=True, exist_ok=True)
    src_root = (tmp_path / "sources").resolve()
    src_root.mkdir(parents=True, exist_ok=True)
    stop_file = (tmp_path / "policy" / "EMERGENCY_STOP").resolve()
    ledger_file = (ws_dir / "audit" / "audit-ledger.jsonl").resolve()

    doc: dict[str, Any] = {
        "schema_id": LOCAL_POLICY_SCHEMA_ID,
        "policy_id": "local-policy-001",
        "authority_mode": "LOCAL_POLICY",
        "owner_directive_ref": "OWNER-DIR-2026-12-19",
        "principal_architect_ruling_ref": "VIP-RUL-380",
        "valid_from": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at": (now + timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "allowed_corpus": {
            "corpus_id": "owner-local-corpus-v1",
            "source_root": str(src_root),
            "declared_inventory_sha256": _hex("declared-inventory"),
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
            "max_encoded_inputs": 16,
            "max_wall_clock_seconds": 120,
            "max_rss_bytes": 8 * 1024 * 1024 * 1024,
            "max_mps_driver_bytes": 8 * 1024 * 1024 * 1024,
            "max_temp_bytes": 1024 * 1024 * 1024,
            "max_cumulative_derived_bytes": 2 * 1024 * 1024 * 1024,
        },
        "attempt_budget": {
            "max_attempts": 5,
            "max_queries": 10,
        },
        "containment": {
            "require_offline_env": True,
            "require_source_immutability": True,
            "emergency_stop_paths": [str(stop_file)],
        },
        "audit_ledger_path": str(ledger_file),
    }
    if overrides:
        doc.update(overrides)
    return doc


# ---------------------------------------------------------------------------
# 18 MANDATORY ACCEPTANCE TESTS (VIP-RUL-380 DECISION 5)
# ---------------------------------------------------------------------------

def test_01_valid_local_policy_loads_and_verifies_exact_sha256_pass(tmp_path):
    doc = _make_policy_doc(tmp_path)
    policy_path, policy_sha = _write_json(tmp_path / "policy" / "local-policy.json", doc)
    verified = load_pinned_local_policy_authority(policy_path, policy_sha)
    assert verified.policy_id == "local-policy-001"
    assert verified.policy_sha256 == policy_sha
    assert verified.authority_mode == "LOCAL_POLICY"
    assert verified.allowed_operations == frozenset({"BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"})


def test_02_missing_authority_mode_fails_closed():
    with pytest.raises(ValueError, match="AUTHORITY_MODE_REQUIRED"):
        resolve_authority_mode(None)
    with pytest.raises(ValueError, match="AUTHORITY_MODE_REQUIRED"):
        resolve_pilot_authority_mode("")


def test_03_unknown_or_invalid_authority_mode_fails_closed():
    with pytest.raises(ValueError, match="AUTHORITY_MODE_INVALID"):
        resolve_authority_mode("AMBIENT_TRUST")
    with pytest.raises(ValueError, match="AUTHORITY_MODE_INVALID"):
        resolve_pilot_authority_mode(123)


def test_04_mixed_local_policy_and_hardware_se_config_fails_closed(tmp_path):
    with pytest.raises(ValueError, match="AUTHORITY_MODE_MIXED_CONFLICT"):
        resolve_authority_mode("LOCAL_POLICY", has_local_policy_inputs=True, has_hardware_se_inputs=True)
    with pytest.raises(ValueError, match="AUTHORITY_MODE_MIXED_CONFLICT"):
        resolve_authority_mode("HARDWARE_SE", has_local_policy_inputs=True, has_hardware_se_inputs=False)

    # Also verify transport config loader rejects mixed LOCAL_POLICY + operational_release_path!
    mixed_cfg = {
        "schema_id": CONFIG_SCHEMA_ID,
        "authority_mode": "LOCAL_POLICY",
        "index_root": str(tmp_path / "idx"),
        "generation_id": _hex("gen"),
        "revision_id": "11111111-2222-4333-8444-555555555555",
        "video_space_id": "space-1",
        "profile_fingerprint": _hex("prof"),
        "runtime_identity": "vip07-real-eg2-direct-modality-v2",
        "admission_receipt_sha256": _hex("adm"),
        "retrieval_authority_path": str(tmp_path / "ret.json"),
        "expected_retrieval_authority_sha256": _hex("ret"),
        "local_policy_path": str(tmp_path / "policy.json"),
        "expected_local_policy_sha256": _hex("pol"),
        "operational_release_path": str(tmp_path / "rel.json"),
        "expected_operational_release_sha256": _hex("rel"),
        "reservation_dir": str(tmp_path / "res"),
        "reservation_id": "res-1",
        "attempt_id": "att-1",
        "max_queries": 2,
    }
    cfg_path, cfg_sha = _write_json(tmp_path / "mixed-cfg.json", mixed_cfg)
    with pytest.raises(ValueError, match="AUTHORITY_MODE_MIXED_CONFLICT"):
        load_actual_pilot_retrieval_config(cfg_path, cfg_sha)


def test_05_hardware_se_failure_never_falls_back_to_local_policy(tmp_path, monkeypatch):
    from vip_fvs import pilot_trust_config

    rel_path, rel_sha = _write_json(tmp_path / "rel.json", {"rel": 1})
    ret_path, ret_sha = _write_json(tmp_path / "ret.json", {"ret": 1})
    hw_cfg = {
        "schema_id": CONFIG_SCHEMA_ID,
        "authority_mode": "HARDWARE_SE",
        "index_root": str(tmp_path / "idx"),
        "generation_id": _hex("gen"),
        "revision_id": "11111111-2222-4333-8444-555555555555",
        "video_space_id": "space-1",
        "profile_fingerprint": _hex("prof"),
        "runtime_identity": "vip07-real-eg2-direct-modality-v2",
        "admission_receipt_sha256": _hex("adm"),
        "retrieval_authority_path": str(ret_path),
        "expected_retrieval_authority_sha256": ret_sha,
        "operational_release_path": str(rel_path),
        "expected_operational_release_sha256": rel_sha,
        "reservation_dir": str(tmp_path / "res"),
        "reservation_id": "res-1",
        "attempt_id": "att-1",
        "max_queries": 2,
    }
    cfg_path, cfg_sha = _write_json(tmp_path / "hw-cfg.json", hw_cfg)

    def _fail_hw():
        raise PilotAuthorityUnavailable("HARDWARE_SE_UNAVAILABLE")

    monkeypatch.setattr(pilot_trust_config, "load_pinned_operational_trust_config", _fail_hw)
    args = argparse.Namespace(
        actual_pilot_retrieval_config=str(cfg_path),
        expected_actual_pilot_retrieval_config_sha256=cfg_sha,
    )
    with pytest.raises(PilotAuthorityUnavailable, match="HARDWARE_SE_UNAVAILABLE"):
        open_actual_pilot_retrieval_from_transport_args(args)


def test_06_symlinked_policy_file_fails_closed(tmp_path):
    doc = _make_policy_doc(tmp_path)
    real_path, policy_sha = _write_json(tmp_path / "policy" / "real.json", doc)
    sym_path = tmp_path / "policy" / "sym.json"
    sym_path.symlink_to(real_path)
    with pytest.raises(ValueError, match="LOCAL_POLICY_FILE_UNAVAILABLE"):
        load_pinned_local_policy_authority(sym_path, policy_sha)


def test_07_policy_sha256_mismatch_fails_closed(tmp_path):
    doc = _make_policy_doc(tmp_path)
    policy_path, _policy_sha = _write_json(tmp_path / "policy" / "local-policy.json", doc)
    with pytest.raises(ValueError, match="LOCAL_POLICY_SHA256_MISMATCH"):
        load_pinned_local_policy_authority(policy_path, "0" * 64)


def test_08_unknown_or_missing_closed_schema_fields_fail_closed(tmp_path):
    # Unknown extra field
    doc_extra = _make_policy_doc(tmp_path, overrides={"unexpected_field": True})
    p_extra, sha_extra = _write_json(tmp_path / "policy" / "extra.json", doc_extra)
    with pytest.raises(ValueError, match="LOCAL_POLICY_UNKNOWN_FIELDS"):
        load_pinned_local_policy_authority(p_extra, sha_extra)

    # Missing required field
    doc_missing = _make_policy_doc(tmp_path)
    del doc_missing["audit_ledger_path"]
    p_missing, sha_missing = _write_json(tmp_path / "policy" / "missing.json", doc_missing)
    with pytest.raises(ValueError, match="LOCAL_POLICY_FIELDS_MISSING"):
        load_pinned_local_policy_authority(p_missing, sha_missing)


def test_09_expired_or_not_yet_valid_policy_fails_closed(tmp_path):
    now = datetime.now(timezone.utc).replace(microsecond=0)

    # Expired
    doc_exp = _make_policy_doc(
        tmp_path / "exp",
        now_utc=now,
        overrides={
            "valid_from": (now - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "expires_at": (now - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    )
    p_exp, sha_exp = _write_json(tmp_path / "exp" / "policy.json", doc_exp)
    with pytest.raises(ValueError, match="LOCAL_POLICY_EXPIRED"):
        load_pinned_local_policy_authority(p_exp, sha_exp, now_utc=now)

    # Not yet valid
    doc_future = _make_policy_doc(
        tmp_path / "future",
        now_utc=now,
        overrides={
            "valid_from": (now + timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "expires_at": (now + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    )
    p_fut, sha_fut = _write_json(tmp_path / "future" / "policy.json", doc_future)
    with pytest.raises(ValueError, match="LOCAL_POLICY_NOT_YET_VALID"):
        load_pinned_local_policy_authority(p_fut, sha_fut, now_utc=now)


def test_10_unauthorized_source_sha256_or_corpus_mismatch_fails_closed(tmp_path):
    doc = _make_policy_doc(tmp_path)
    policy_path, policy_sha = _write_json(tmp_path / "policy" / "p.json", doc)
    policy = load_pinned_local_policy_authority(policy_path, policy_sha)

    # Valid corpus passes
    require_local_policy_corpus(
        policy,
        corpus_id="owner-local-corpus-v1",
        source_sha256s=[_hex("source-video-1")],
        declared_inventory_sha256=_hex("declared-inventory"),
    )
    # Unauthorized source SHA-256 fails closed
    with pytest.raises(ValueError, match="LOCAL_POLICY_CORPUS_NOT_AUTHORIZED"):
        require_local_policy_corpus(
            policy,
            corpus_id="owner-local-corpus-v1",
            source_sha256s=[_hex("unauthorized-video")],
        )
    # Wrong corpus_id fails closed
    with pytest.raises(ValueError, match="LOCAL_POLICY_CORPUS_NOT_AUTHORIZED"):
        require_local_policy_corpus(
            policy,
            corpus_id="wrong-corpus",
            source_sha256s=[_hex("source-video-1")],
        )


def test_11_unauthorized_operation_fails_closed(tmp_path):
    doc = _make_policy_doc(tmp_path, overrides={"allowed_operations": ["RETRIEVAL"]})
    policy_path, policy_sha = _write_json(tmp_path / "policy" / "p.json", doc)
    policy = load_pinned_local_policy_authority(policy_path, policy_sha)

    require_local_policy_operation(policy, "RETRIEVAL")
    with pytest.raises(ValueError, match="LOCAL_POLICY_OPERATION_NOT_AUTHORIZED"):
        require_local_policy_operation(policy, "BUILD")
    with pytest.raises(ValueError, match="LOCAL_POLICY_OPERATION_NOT_AUTHORIZED"):
        require_local_policy_operation(policy, "OUTPUT_ATTESTATION")


def test_12_output_namespace_outside_allowed_workspaces_fails_closed(tmp_path):
    doc = _make_policy_doc(tmp_path)
    policy_path, policy_sha = _write_json(tmp_path / "policy" / "p.json", doc)
    policy = load_pinned_local_policy_authority(policy_path, policy_sha)

    inside = (tmp_path / "workspace" / "run-1").resolve()
    assert require_local_policy_workspace(policy, inside) == inside

    outside = (tmp_path / "outside-dir" / "run-1").resolve()
    with pytest.raises(ValueError, match="LOCAL_POLICY_WORKSPACE_NOT_AUTHORIZED"):
        require_local_policy_workspace(policy, outside)


def test_13_resource_ceiling_derived_bytes_and_attempt_budget_exceedance_fails_closed(tmp_path):
    doc = _make_policy_doc(tmp_path)
    policy_path, policy_sha = _write_json(tmp_path / "policy" / "p.json", doc)
    policy = load_pinned_local_policy_authority(policy_path, policy_sha)

    # Exceed cumulative derived bytes
    with pytest.raises(ValueError, match="LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"):
        require_local_policy_resource_and_budget(
            policy, cumulative_derived_bytes=3 * 1024 * 1024 * 1024,
        )
    # Exceed RSS ceiling
    with pytest.raises(ValueError, match="LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"):
        require_local_policy_resource_and_budget(
            policy, peak_rss_bytes=9 * 1024 * 1024 * 1024,
        )
    # Exceed attempt budget
    with pytest.raises(ValueError, match="LOCAL_POLICY_ATTEMPT_BUDGET_EXCEEDED"):
        require_local_policy_resource_and_budget(policy, attempts_used=6)
    # Exceed query budget
    with pytest.raises(ValueError, match="LOCAL_POLICY_ATTEMPT_BUDGET_EXCEEDED"):
        require_local_policy_resource_and_budget(policy, queries_used=11)


def test_14_missing_offline_env_fails_closed(tmp_path):
    doc = _make_policy_doc(tmp_path)
    policy_path, policy_sha = _write_json(tmp_path / "policy" / "p.json", doc)
    policy = load_pinned_local_policy_authority(policy_path, policy_sha)

    require_local_policy_offline_env(
        policy,
        {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "PYTHONNOUSERSITE": "1"},
    )
    with pytest.raises(ValueError, match="LOCAL_POLICY_OFFLINE_ENV_REQUIRED"):
        require_local_policy_offline_env(
            policy,
            {"HF_HUB_OFFLINE": "0", "TRANSFORMERS_OFFLINE": "1", "PYTHONNOUSERSITE": "1"},
        )
    with pytest.raises(ValueError, match="LOCAL_POLICY_OFFLINE_ENV_REQUIRED"):
        require_local_policy_offline_env(
            policy,
            {"HF_HUB_OFFLINE": "1", "PYTHONNOUSERSITE": "1"},
        )


def test_15_pre_execution_emergency_stop_fails_closed(tmp_path):
    doc = _make_policy_doc(tmp_path)
    stop_path = Path(doc["containment"]["emergency_stop_paths"][0])
    stop_path.parent.mkdir(parents=True, exist_ok=True)
    stop_path.write_text("STOP\n", encoding="utf-8")

    policy_path, policy_sha = _write_json(tmp_path / "policy" / "p.json", doc)
    policy = load_pinned_local_policy_authority(policy_path, policy_sha)
    with pytest.raises(ValueError, match="LOCAL_POLICY_EMERGENCY_STOP_ACTIVE"):
        assert_no_emergency_stop(policy)


def test_16_mid_execution_emergency_stop_creation_halts_next_check_fail_closed(tmp_path):
    doc = _make_policy_doc(tmp_path)
    stop_path = Path(doc["containment"]["emergency_stop_paths"][0])
    policy_path, policy_sha = _write_json(tmp_path / "policy" / "p.json", doc)
    policy = load_pinned_local_policy_authority(policy_path, policy_sha)

    monitor = EmergencyStopMonitor(policy)
    monitor.check()  # Passes before stop file exists

    # Create EMERGENCY_STOP mid-execution
    stop_path.parent.mkdir(parents=True, exist_ok=True)
    stop_path.write_text("HALT\n", encoding="utf-8")
    with pytest.raises(ValueError, match="LOCAL_POLICY_EMERGENCY_STOP_ACTIVE"):
        monitor.check()


def test_17_output_attestation_requires_pass_inspection_and_local_policy_provenance(tmp_path):
    doc = _make_policy_doc(tmp_path)
    policy_path, policy_sha = _write_json(tmp_path / "policy" / "p.json", doc)
    policy = load_pinned_local_policy_authority(policy_path, policy_sha)

    gen_id = _hex("gen-1")
    rev_id = "11111111-2222-4333-8444-555555555555"
    out_sha = _hex("output-evidence")
    seal_sha = _hex("seal-sha")

    # Failed inspection verdict fails closed
    with pytest.raises(ValueError, match="LOCAL_POLICY_INSPECTION_VERDICT_NOT_PASS"):
        create_local_policy_output_attestation(
            policy,
            generation_id=gen_id,
            revision_id=rev_id,
            output_evidence_sha256=out_sha,
            seal_sha256=seal_sha,
            inspection_verdict="FAIL",
            inspector_id="inspector-001",
        )

    # Valid PASS inspection succeeds and carries explicit authority_mode == "LOCAL_POLICY"
    att = create_local_policy_output_attestation(
        policy,
        generation_id=gen_id,
        revision_id=rev_id,
        output_evidence_sha256=out_sha,
        seal_sha256=seal_sha,
        inspection_verdict="PASS",
        inspector_id="inspector-001",
    )
    assert att.authority_mode == "LOCAL_POLICY"
    assert att.to_dict()["authority_mode"] == "LOCAL_POLICY"

    verified = verify_local_policy_output_attestation(
        att,
        policy,
        expected_generation_id=gen_id,
        expected_revision_id=rev_id,
        expected_output_evidence_sha256=out_sha,
        expected_seal_sha256=seal_sha,
    )
    assert verified.attestation_sha256 == att.attestation_sha256

    # Mismatched expected output digest fails closed
    with pytest.raises(ValueError, match="LOCAL_POLICY_OUTPUT_ATTESTATION_INVALID"):
        verify_local_policy_output_attestation(
            att,
            policy,
            expected_generation_id=gen_id,
            expected_revision_id=rev_id,
            expected_output_evidence_sha256=_hex("tampered-output"),
            expected_seal_sha256=seal_sha,
        )


def test_18_audit_ledger_hash_chain_and_standalone_local_policy_session_e2e(tmp_path, monkeypatch):
    now_utc = datetime.now(timezone.utc).replace(microsecond=0)
    test_tmp = tmp_path / "isolated_tmp"
    test_tmp.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("TMPDIR", str(test_tmp))
    monkeypatch.setattr(tempfile, "tempdir", str(test_tmp))
    monkeypatch.setattr(
        actual_pilot_search_transport,
        "TRUSTED_GLOBAL_MPS_LOCK_DIR",
        tmp_path / "trusted-locks",
    )

    # 1. Write pinned LOCAL_POLICY authority file
    doc = _make_policy_doc(tmp_path, now_utc=now_utc)
    policy_path, policy_sha = _write_json(tmp_path / "policy" / "local-policy.json", doc)
    policy = load_pinned_local_policy_authority(policy_path, policy_sha, now_utc=now_utc)

    # 2. Verify hash-chained audit ledger append + tamper detection
    e1 = append_local_policy_audit_entry(
        policy, event_type="POLICY_LOADED", operation="RETRIEVAL", outcome="OK", now_utc=now_utc,
    )
    assert e1["seq"] == 1 and e1["prev_entry_sha256"] == "0" * 64
    entries = verify_local_policy_audit_ledger(policy.audit_ledger_path)
    assert len(entries) == 1

    # 3. End-to-end standalone ActualPilotRetrievalSession in LOCAL_POLICY mode
    #    with ZERO root operational-status.json!
    video_profile = RealEG2Profile(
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
    gen_id = _hex("gen-lp-1")
    rev_id = "11111111-2222-4333-8444-555555555555"
    space_id = "space-lp-1"
    source_sha = _hex("source-video-1")
    win_fp = _hex("win-lp-1")
    admission_sha = _hex("adm-lp-1")
    build_sha = _hex("build-lp-1")
    ret_sha = _hex("ret-lp-1")
    rel_sha = _hex("rel-lp-1")
    workload_sha = _hex("wl-lp-1")
    exec_sha = _hex("exec-lp-1")
    repr_sha = _hex("repr-lp-1")
    query_text = "ocean waves at dusk"
    query_sha = hashlib.sha256(query_text.encode("utf-8")).hexdigest()

    # Reservation inside allowed workspace
    res_dir = (tmp_path / "workspace" / "reservations").resolve()
    res_dir.mkdir(parents=True, exist_ok=True)
    cmd = ["python", "-m", "vip_fvs.pilot_execution"]
    ev_ns = str(res_dir.resolve(strict=True))
    _write_json(res_dir / "att-lp-1.json", {
        "schema_id": "vip07.pilot-attempt.v1",
        "attempt_id": "att-lp-1",
        "status": "RUNNING",
        "evidence_root_sha256": hashlib.sha256(os.fsencode(ev_ns)).hexdigest(),
        "input_sha256": workload_sha,
        "config_sha256": _hex("cfg-lp"),
        "command_sha256": hashlib.sha256(_canonical_json(cmd)).hexdigest(),
        "operational_reservation": {
            "reservation_id": "res-lp-1",
            "workload_sha256": workload_sha,
            "release_sha256": rel_sha,
            "evidence_namespace": ev_ns,
            "configuration_sha256": _hex("cfg-lp"),
            "execution_identity_sha256": exec_sha,
            "build_authority_sha256": build_sha,
            "runtime_representation_identity_sha256": repr_sha,
            "execution_command": cmd,
        },
    })
    reservation_snapshot = {
        "release_sha256": rel_sha,
        "attempt_id": "att-lp-1",
        "workload_sha256": workload_sha,
        "reservation_id": "res-lp-1",
        "evidence_namespace": ev_ns,
        "execution_identity_sha256": exec_sha,
        "runtime_representation_identity_sha256": repr_sha,
        "build_authority_sha256": build_sha,
    }

    ret_file, ret_file_sha = _write_json(tmp_path / "workspace" / "ret-auth.json", {"auth": "ret"})
    index_root = (tmp_path / "workspace" / "index").resolve()
    index_root.mkdir(parents=True, exist_ok=True)

    cfg_doc = {
        "schema_id": CONFIG_SCHEMA_ID,
        "authority_mode": "LOCAL_POLICY",
        "local_policy_path": str(policy_path),
        "expected_local_policy_sha256": policy_sha,
        "index_root": str(index_root),
        "generation_id": gen_id,
        "revision_id": rev_id,
        "video_space_id": space_id,
        "profile_fingerprint": video_profile.profile_fingerprint,
        "runtime_identity": video_profile.runtime_identity,
        "admission_receipt_sha256": admission_sha,
        "retrieval_authority_path": str(ret_file),
        "expected_retrieval_authority_sha256": ret_file_sha,
        "reservation_dir": str(res_dir),
        "reservation_id": "res-lp-1",
        "attempt_id": "att-lp-1",
        "max_queries": 3,
    }
    cfg_path, cfg_sha = _write_json(tmp_path / "workspace" / "transport-cfg.json", cfg_doc)

    trust_snap = PilotTrustSnapshot(TrustStore(anchors={}), {}, _hex("cfg"))
    op_release = VerifiedPilotOperationalRelease(
        release_id="rel-lp-1",
        digest=rel_sha,
        envelope_bytes=b"{}",
        payload={
            "attempt_id": "att-lp-1",
            "reservation_id": "res-lp-1",
            "workload_sha256": workload_sha,
            "evidence_namespace": ev_ns,
            "execution_identity_sha256": exec_sha,
            "runtime_representation_identity_sha256": repr_sha,
            "build_authority_sha256": build_sha,
            "resource_ceilings": dict(doc["resource_ceilings"]),
        },
        trust_snapshot=trust_snap,
        status_revalidator=lambda: trust_snap,
        test_only=False,
        current_status=None,
        trust_config_sha256=_hex("cfg"),
        _seal=_VERIFIED_OPERATIONAL_RELEASE_SEAL,
    )
    limits = {"max_queries": 3, "max_assets": 4, "max_windows": 8, "max_runtime_seconds": 120}
    run_budget = PilotRunBudget("auth-b", build_sha, limits, query_sha, (source_sha,), _seal=PilotRunBudget._SEAL)
    run_budget.bind_assets(((source_sha, "src-rev-1"),))
    build_auth = PilotBuildAuthority(
        "auth-b", build_sha, {"limits": limits}, run_budget,
        _seal=_VERIFIED_AUTHORITY_SEAL, test_only=False, trust_config_sha256=_hex("cfg"),
        operational_release=op_release,
    )
    ret_auth = PilotRetrievalAuthority(
        "auth-r", ret_sha, build_sha,
        {
            "sealed_index": {
                "generation_id": gen_id,
                "revision_id": rev_id,
                "space_id": space_id,
                "immutable_manifest_sha256": _hex("manifest-seal"),
            },
            "artifact_inventory": {"manifest": _hex("manifest")},
            "pilot_admission_receipt_sha256": admission_sha,
            "queries": {"query_sha256": query_sha},
            "planned_index": {"window_fingerprints": [win_fp]},
            "corpus": {"assets": [{"source_sha256": source_sha, "source_revision_id": "src-rev-1"}]},
            "limits": limits,
        },
        build_auth, run_budget,
        _seal=_VERIFIED_AUTHORITY_SEAL, test_only=False, trust_config_sha256=_hex("cfg"),
        operational_release=op_release,
    )
    monkeypatch.setattr(pilot_authority, "revalidate_pinned_pilot_retrieval_authority", lambda auth, now=None: auth)

    vec = np.zeros(768, dtype=np.float32)
    vec[0] = 1.0
    occ = VideoWindowOccurrence("occ-1", "src-rev-1", "auth-ref-1", _hex("tb"))
    rec = AdmittedVideoWindowRecord(
        0, 0,
        {
            "window_fingerprint": win_fp,
            "source_sha256": source_sha,
            "stream_index": 0,
            "start_pts": 0,
            "end_pts_exclusive": 90000,
            "timebase_num": 1,
            "timebase_den": 90000,
            "frames": [{"frame_index": 0, "pts": 0}],
        },
        (occ,), {"processor": "eg2-direct-v2"},
    )
    snapshot = AdmittedVideoRevisionSnapshot(
        generation_id=gen_id,
        revision_id=rev_id,
        video_space_id=space_id,
        runtime_identity=video_profile.profile_fingerprint,
        space=MappingProxyType({
            "representation_kind": "VIDEO_WINDOW",
            "model_identity": video_profile.model_identity,
            "processor_identity": video_profile.processor_identity,
            "encoder_contract_id": video_profile.encoder_contract_id,
            "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
            "dimension": 768,
            "dtype": "<f4",
            "normalization_tolerance": 1e-6,
        }),
        policy=MappingProxyType({
            "window_construction_id": video_profile.window_construction_id,
            "sampling_policy_id": video_profile.sampling_policy_id,
            "sampling_policy_version": video_profile.sampling_policy_version,
            "preprocessing_id": video_profile.preprocessing_id,
            "stream_selection_policy_id": video_profile.stream_selection_policy_id,
            "source_time_policy_id": video_profile.source_time_policy_id,
        }),
        records=(rec,),
        vectors=(vec.tobytes(),),
        seal=MappingProxyType({
            "immutable_manifest_sha256": _hex("manifest-seal"),
            "seal_receipt_sha256": _hex("seal-lp"),
            "output_evidence_sha256": _hex("out-lp"),
        }),
        artifact_commitments=MappingProxyType({"manifest": _hex("manifest"), "admission": admission_sha}),
        authentication_sha256=_hex("snap-auth"),
        _seal=_ADMITTED_VIDEO_SNAPSHOT_SEAL,
    )
    monkeypatch.setattr(pilot_retrieval, "read_actual_pilot_video_revision", lambda _p, _t: snapshot)

    hist = HistoricalBuildEvidence(
        generation_id=gen_id,
        revision_id=rev_id,
        video_space_id=space_id,
        admission_receipt_sha256=admission_sha,
        seal_receipt_sha256=_hex("seal-lp"),
        immutable_manifest_sha256=_hex("manifest-seal"),
        output_evidence_sha256=_hex("out-lp"),
        build_authority_sha256=build_sha,
        historical_video_inputs=1,
        artifact_commitments={"manifest": _hex("manifest"), "admission": admission_sha},
        decision="ACTUAL_PILOT_ONLY_ADMITTED",
    )
    text_rt = CheckedRealEG2Runtime(
        profile=video_profile,
        text_encoder=lambda texts: np.stack([vec for _ in texts], axis=0),
        video_encoder=lambda _w: np.zeros((0, 768), dtype=np.float32),
        is_test_double=False,
    )
    trust = ActualPilotAdmissionTrustExpectation(
        gen_id, rev_id, admission_sha, object(), lambda _a: {},
    )
    ctx = ActualPilotStandaloneContext(
        retrieval_authority=ret_auth,
        admission_trust=trust,
        historical_build_evidence=hist,
        text_runtime_loader=lambda: text_rt,
        operational_status_checker=None,  # Deliberately None: LOCAL_POLICY needs NO operational-status.json!
        reservation_snapshot=reservation_snapshot,
        now_provider=lambda: now_utc,
        env_provider=lambda: {
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "PYTHONNOUSERSITE": "1",
        },
        snapshot_authenticator=pilot_retrieval.authenticate_actual_pilot_video_snapshot,
        reservation_consumer=consume_operational_reservation,
    )
    args = argparse.Namespace(
        actual_pilot_retrieval_config=str(cfg_path),
        expected_actual_pilot_retrieval_config_sha256=cfg_sha,
    )
    session = open_actual_pilot_retrieval_from_transport_args(args, standalone_context=ctx)
    assert type(session) is ActualPilotRetrievalSession

    payload = session.search(query_text, top_k=5)
    assert payload["status"] == "OK"
    assert payload["runtime_mode"] == "REAL_EG2"
    assert payload["limitation_marker"] == DISCOVERY_LIMITATION_MARKER
    assert payload["authority_receipt"]["authority_mode"] == "LOCAL_POLICY"
    assert payload["authority_receipt"]["local_policy_sha256"] == policy_sha
    assert len(payload["hits"]) == 1
    assert payload["hits"][0]["window_fingerprint"] == win_fp

    # Verify audit-ledger.jsonl now has 2 hash-chained entries!
    final_entries = verify_local_policy_audit_ledger(policy.audit_ledger_path)
    assert len(final_entries) == 2
    assert final_entries[1]["seq"] == 2
    assert final_entries[1]["prev_entry_sha256"] == e1["entry_sha256"]
    assert final_entries[1]["event_type"] == "RETRIEVAL_QUERY"

    # Creating EMERGENCY_STOP mid-session halts subsequent query immediately!
    stop_path = Path(doc["containment"]["emergency_stop_paths"][0])
    stop_path.parent.mkdir(parents=True, exist_ok=True)
    stop_path.write_text("STOP\n", encoding="utf-8")
    with pytest.raises(ValueError, match="LOCAL_POLICY_EMERGENCY_STOP_ACTIVE"):
        session.search(query_text, top_k=5)

    session.close()
