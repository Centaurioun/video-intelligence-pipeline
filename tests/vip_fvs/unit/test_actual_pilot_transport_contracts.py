from __future__ import annotations

import hashlib
import json

import pytest


def _write_json_sha256(path, doc: dict) -> str:
    raw = json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("utf-8")
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def _base_pilot_config_doc(tmp_path, *, authority_mode: str = "HARDWARE_SE") -> dict:
    doc = {
        "schema_id": "vip07.actual-pilot-retrieval-config.v1" if False else "vip07.actual-pilot-retrieval-transport-config.v1",
        "index_root": str(tmp_path / "index"),
        "generation_id": "gen-1",
        "revision_id": "rev-1",
        "video_space_id": "space-1",
        "profile_fingerprint": "a" * 64,
        "runtime_identity": "runtime-1",
        "admission_receipt_sha256": "b" * 64,
        "retrieval_authority_path": str(tmp_path / "ret_auth.json"),
        "expected_retrieval_authority_sha256": "c" * 64,
        "reservation_dir": str(tmp_path / "res"),
        "reservation_id": "res-1",
        "attempt_id": "att-1",
        "max_queries": 4,
    }
    if authority_mode == "LOCAL_POLICY":
        doc["authority_mode"] = "LOCAL_POLICY"
        doc["local_policy_path"] = str(tmp_path / "local_policy.json")
        doc["expected_local_policy_sha256"] = "d" * 64
    else:
        doc["operational_release_path"] = str(tmp_path / "op_release.json")
        doc["expected_operational_release_sha256"] = "e" * 64
    return doc


def test_actual_pilot_ambiguity_and_config_loading_characterization(tmp_path) -> None:
    from types import SimpleNamespace
    from vip_fvs import actual_pilot_search_transport as transport

    assert transport.validate_actual_pilot_retrieval_ambiguity(SimpleNamespace()) is False
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_STARTUP_ARGUMENTS_INCOMPLETE"):
        transport.validate_actual_pilot_retrieval_ambiguity(
            SimpleNamespace(actual_pilot_retrieval_config="/tmp/cfg.json", expected_actual_pilot_retrieval_config_sha256=None)
        )
    for extra, code in (
        ({"fake_embedder": True}, "ACTUAL_PILOT_AND_FAKE_EMBEDDER_AMBIGUOUS"),
        ({"real_eg2_model_root": "/tmp/m"}, "ACTUAL_PILOT_AND_LEGACY_REAL_EG2_AMBIGUOUS"),
        ({"local_v2_selected": True}, "ACTUAL_PILOT_AND_LOCAL_V2_AMBIGUOUS"),
        ({"personal_local_search_startup": "/tmp/p"}, "ACTUAL_PILOT_AND_PERSONAL_LOCAL_AMBIGUOUS"),
    ):
        ns = SimpleNamespace(
            actual_pilot_retrieval_config="/tmp/cfg.json",
            expected_actual_pilot_retrieval_config_sha256="a" * 64,
            **extra,
        )
        with pytest.raises(ValueError, match=code):
            transport.validate_actual_pilot_retrieval_ambiguity(ns)

    hw_doc = _base_pilot_config_doc(tmp_path, authority_mode="HARDWARE_SE")
    hw_doc["allowed_query_sha256s"] = ["1" * 64]
    hw_path = tmp_path / "hw_cfg.json"
    hw_sha = _write_json_sha256(hw_path, hw_doc)
    hw_cfg = transport.load_actual_pilot_retrieval_config(hw_path, hw_sha)
    assert hw_cfg.authority_mode == "HARDWARE_SE"
    assert hw_cfg.allowed_query_sha256s == ("1" * 64,)
    assert hw_cfg.mps_lock_path == transport.DEFAULT_GLOBAL_MPS_LOCK_PATH

    lp_doc = _base_pilot_config_doc(tmp_path, authority_mode="LOCAL_POLICY")
    lp_doc.update({
        "query_scope_mode": "OPEN_QUERY",
        "max_query_chars": 256,
        "session_ttl_seconds": 600,
        "max_campaign_model_loads": 8,
        "local_policy_attestation_path": str(tmp_path / "att.json"),
        "expected_local_policy_attestation_sha256": "1" * 64,
        "model_root": str(tmp_path / "model"),
        "direct_modality_identity_path": str(tmp_path / "dm.json"),
        "expected_direct_modality_identity_sha256": "2" * 64,
        "precall_binding_path": str(tmp_path / "pb.json"),
        "expected_precall_binding_sha256": "3" * 64,
    })
    lp_path = tmp_path / "lp_cfg.json"
    lp_sha = _write_json_sha256(lp_path, lp_doc)
    lp_cfg = transport.load_actual_pilot_retrieval_config(lp_path, lp_sha)
    assert lp_cfg.authority_mode == "LOCAL_POLICY"
    assert lp_cfg.query_scope_mode == "OPEN_QUERY"
    assert lp_cfg.max_query_chars == 256
    assert lp_cfg.session_ttl_seconds == 600
    assert lp_cfg.max_campaign_model_loads == 8

    # Error paths: mixed conflict, incomplete local policy, open_query without local policy, bad duplicate json
    bad_mixed = dict(lp_doc)
    bad_mixed["operational_release_path"] = str(tmp_path / "op.json")
    bad_mixed_path = tmp_path / "mixed.json"
    bad_mixed_sha = _write_json_sha256(bad_mixed_path, bad_mixed)
    with pytest.raises(ValueError, match="AUTHORITY_MODE_MIXED_CONFLICT"):
        transport.load_actual_pilot_retrieval_config(bad_mixed_path, bad_mixed_sha)

    bad_oq = _base_pilot_config_doc(tmp_path, authority_mode="HARDWARE_SE")
    bad_oq["query_scope_mode"] = "OPEN_QUERY"
    bad_oq_path = tmp_path / "bad_oq.json"
    bad_oq_sha = _write_json_sha256(bad_oq_path, bad_oq)
    with pytest.raises(ValueError, match="OPEN_QUERY_REQUIRES_LOCAL_POLICY"):
        transport.load_actual_pilot_retrieval_config(bad_oq_path, bad_oq_sha)

    bad_incomplete = _base_pilot_config_doc(tmp_path, authority_mode="LOCAL_POLICY")
    del bad_incomplete["expected_local_policy_sha256"]
    bad_inc_path = tmp_path / "inc.json"
    bad_inc_sha = _write_json_sha256(bad_inc_path, bad_incomplete)
    with pytest.raises(ValueError, match="LOCAL_POLICY_CONFIG_INCOMPLETE"):
        transport.load_actual_pilot_retrieval_config(bad_inc_path, bad_inc_sha)

    dup_path = tmp_path / "dup.json"
    dup_raw = b'{"a":1,"a":2}'
    dup_path.write_bytes(dup_raw)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_RETRIEVAL_CONFIG_DUPLICATE_FIELD"):
        transport.load_actual_pilot_retrieval_config(dup_path, hashlib.sha256(dup_raw).hexdigest())


def test_query_scope_status_serialization_and_emergency_containment_characterization(tmp_path, monkeypatch) -> None:
    from contextlib import nullcontext
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    from persistent_local_index.video_persistence import ActualPilotAdmissionTrustExpectation
    from vip_fvs import actual_pilot_search_transport as transport
    from vip_fvs import local_policy_authority as lpa
    from vip_fvs import pilot_authority
    from vip_fvs.local_semantic import CheckedRealEG2Runtime
    from vip_fvs import pilot_operational_status
    from vip_fvs.pilot_operational_status import VerifiedOperationalStatus
    from vip_fvs.pilot_retrieval import PilotBudgetSnapshot, PilotRetrievalResult
    from vip_fvs.pilot_runtime import PilotRuntime
    from vip_fvs.video_retrieval import VideoWindowOccurrence, VideoWindowSearchHit

    # Open query input validation
    digest = transport._validate_open_query_input("ballet\tpirouette\n", max_query_chars=64)
    assert len(digest) == 64
    with pytest.raises(ValueError, match="ACTUAL_PILOT_QUERY_INVALID"):
        transport._validate_open_query_input("bad\x01query", max_query_chars=64)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_QUERY_TOO_LONG"):
        transport._validate_open_query_input("x" * 65, max_query_chars=64)

    # Operational status validation
    now = datetime(2026, 12, 28, 12, 0, 0, tzinfo=timezone.utc)
    valid_status = VerifiedOperationalStatus(
        issuer_ref="iss", fingerprint="f" * 64, status_ref="ref", config_sha256="c" * 64,
        release_sha256="e" * 64, attempt_id="att-1", sequence=1, status="ACTIVE",
        issued_at="2026-12-28T11:58:00Z", expires_at="2026-12-28T12:08:00Z",
        snapshot_sha256="a" * 64, authenticated_sha256="b" * 64, test_only=False, claims={},
        _seal=pilot_operational_status._VERIFIED_STATUS_SEAL,
    )
    transport._validate_live_operational_status(
        valid_status, expected_release_sha256="e" * 64, expected_attempt_id="att-1", now_utc=now,
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OPERATIONAL_STATUS_EXPIRED"):
        transport._validate_live_operational_status(
            valid_status, expected_release_sha256="e" * 64, expected_attempt_id="att-1",
            now_utc=now + timedelta(minutes=10),
        )

    # Result serialization & handler error wrapping
    class DummyRuntime(CheckedRealEG2Runtime):
        pass
    profile = SimpleNamespace(profile_fingerprint="a" * 64, runtime_identity="runtime-1")
    text_rt = CheckedRealEG2Runtime(
        profile=profile, text_encoder=lambda _q: None, video_encoder=lambda _w: None, is_test_double=False,
    )
    hit = VideoWindowSearchHit(
        rank=1, score=0.9, generation_id="gen-1", revision_id="rev-1", video_space_id="space-1",
        profile_fingerprint="a" * 64, vector_row_id=0, expected_ordinal=0,
        window_fingerprint="w" * 64, source_sha256="9" * 64, stream_index=0,
        start_pts=0, end_pts_exclusive=100, timebase_num=1, timebase_den=30,
        occurrence_bindings=(VideoWindowOccurrence("occ-1", "sha256:" + "9" * 64, "auth-1", "8" * 64),),
        frames=(), policy={}, processor_receipt={}, evidence_class="MATCHED", binding_eligible=True,
    )
    res_obj = PilotRetrievalResult(
        run_id="run-1", query_sha256="a" * 64, generation_id="gen-1", revision_id="rev-1",
        video_space_id="space-1", profile_fingerprint="a" * 64, authority_sha256="f" * 64,
        hits=(hit,),
        budget=PilotBudgetSnapshot("run-1", "f" * 64, {"max_queries": 2}, 1, 1, 1, 0.1, 0, (), False, None),
        execution_budget=pilot_authority.PilotRunBudget(
            "run-1", "f" * 64, {"max_queries": 2}, None, ("9" * 64,),
            allow_open_queries=True, _seal=pilot_authority.PilotRunBudget._SEAL,
        ),
    )
    serialized = transport.serialize_actual_pilot_retrieval_result(
        res_obj, admission_receipt_sha256="b" * 64, operational_release_sha256=None,
        runtime=text_rt, authority_mode="LOCAL_POLICY", local_policy_sha256="d" * 64,
        query_scope_mode="OPEN_QUERY",
    )
    assert serialized["status"] == "OK"
    assert serialized["limitation_marker"] == transport.OPEN_QUERY_LOCAL_POLICY_MARKER
    assert serialized["authority_receipt"]["query_scope_mode"] == "OPEN_QUERY"

    # Emergency containment watcher on _invoke_retriever_with_emergency_containment
    class Lock:
        def __init__(self, *_a, **_k): pass
        def acquire(self): return nullcontext()
        def acquire_nonblocking_fd(self): return 1
        @staticmethod
        def release_fd(_fd): pass

    monkeypatch.setattr(transport, "GlobalMPSConcurrencyLock", Lock)
    cfg_doc = _base_pilot_config_doc(tmp_path, authority_mode="LOCAL_POLICY")
    cfg_doc["query_scope_mode"] = "OPEN_QUERY"
    cfg_path = tmp_path / "lp_open.json"
    cfg_sha = _write_json_sha256(cfg_path, cfg_doc)
    cfg = transport.load_actual_pilot_retrieval_config(cfg_path, cfg_sha)

    stop_file = tmp_path / "STOP"
    policy_path = tmp_path / "local_policy.json"
    policy_doc = {
        "schema_id": lpa.LOCAL_POLICY_SCHEMA_ID,
        "policy_id": "pol-1",
        "authority_mode": "LOCAL_POLICY",
        "owner_directive_ref": "dir-1",
        "principal_architect_ruling_ref": "rul-1",
        "valid_from": "2026-01-01T00:00:00Z",
        "expires_at": "2027-01-01T00:00:00Z",
        "allowed_corpus": {
            "corpus_id": "corp-1",
            "source_root": str(tmp_path / "src"),
            "declared_inventory_sha256": "1" * 64,
            "allowed_source_sha256s": ["9" * 64],
        },
        "allowed_operations": ["RETRIEVAL"],
        "allowed_workspaces": [str(tmp_path)],
        "pinned_identities": {
            "model_revision": "0" * 40,
            "weights_sha256": "1" * 64,
            "processor_digest": "2" * 64,
            "model_inventory_sha256": "3" * 64,
            "runtime_lock_sha256": "4" * 64,
            "representation_version": "direct-modality-v2",
            "source_implementation_digests": {
                "qualification": "5" * 64, "local_semantic": "6" * 64,
                "observer": "7" * 64, "model_loader": "8" * 64,
            },
        },
        "resource_ceilings": {
            "max_model_loads": 1, "max_encoded_inputs": 10, "max_wall_clock_seconds": 300,
            "max_rss_bytes": 1024**3, "max_mps_driver_bytes": 1024**3,
            "max_temp_bytes": 1024**3, "max_cumulative_derived_bytes": 1024**3,
        },
        "attempt_budget": {"max_attempts": 4, "max_queries": 4},
        "containment": {
            "require_offline_env": True, "require_source_immutability": True,
            "emergency_stop_paths": [str(stop_file)],
        },
        "audit_ledger_path": str(tmp_path / "audit.jsonl"),
    }
    policy_sha = _write_json_sha256(policy_path, policy_doc)
    local_policy = lpa.load_pinned_local_policy_authority(policy_path, policy_sha, now_utc=now)
    terminated = []
    fake_auth = SimpleNamespace(run_budget=SimpleNamespace(terminate=lambda reason: terminated.append(reason)))
    session = transport.ActualPilotRetrievalSession(
        config=cfg, retrieval_authority=None, admission_trust=None, local_policy=local_policy,
    )
    aborted = []
    fake_rt = SimpleNamespace(abort=lambda: aborted.append("aborted"))
    monkeypatch.setattr(lpa, "DEFAULT_EMERGENCY_STOP_PATHS", (stop_file,))

    def blocking_retriever(*_a, **_k):
        stop_file.write_text("stop", encoding="utf-8")
        import time as _t
        _t.sleep(0.2)
        return "ok"

    with pytest.raises(ValueError, match="LOCAL_POLICY_EMERGENCY_STOP_ACTIVE"):
        session._invoke_retriever_with_emergency_containment(
            retriever=blocking_retriever, args=(), kwargs={},
            local_policy=local_policy, authority=fake_auth, text_runtime=fake_rt,
        )
    assert terminated == ["LOCAL_POLICY_EMERGENCY_STOP_ACTIVE"]
    assert aborted == ["aborted"]
    session.close()


def test_actual_pilot_open_query_and_hardware_se_search_characterization(tmp_path, monkeypatch) -> None:
    from contextlib import nullcontext
    from datetime import datetime, timezone
    from types import SimpleNamespace
    from persistent_local_index.video_persistence import ActualPilotAdmissionTrustExpectation
    from vip_fvs import actual_pilot_search_transport as transport
    from vip_fvs import local_policy_authority as lpa
    from vip_fvs import pilot_authority, pilot_operational_status
    from vip_fvs.local_semantic import CheckedRealEG2Runtime
    from vip_fvs.pilot_operational_status import VerifiedOperationalStatus
    from vip_fvs.pilot_retrieval import HistoricalBuildEvidence, PilotBudgetSnapshot, PilotRetrievalResult
    from vip_fvs.pilot_runtime import PilotRuntime

    class Lock:
        def __init__(self, *_a, **_k): pass
        def acquire(self): return nullcontext()
        def acquire_nonblocking_fd(self): return 1
        @staticmethod
        def release_fd(_fd): pass

    monkeypatch.setattr(transport, "GlobalMPSConcurrencyLock", Lock)
    monkeypatch.setattr(transport, "_require_offline_containment", lambda *_a, **_k: None)
    monkeypatch.setattr(lpa, "DEFAULT_EMERGENCY_STOP_PATHS", (tmp_path / "NO_STOP",))

    now = datetime(2026, 12, 28, 12, 0, 0, tzinfo=timezone.utc)
    res_dir = tmp_path / "res"
    res_dir.mkdir()
    stop_file = tmp_path / "NO_STOP"
    policy_path = tmp_path / "local_policy.json"
    policy_doc = {
        "schema_id": lpa.LOCAL_POLICY_SCHEMA_ID,
        "policy_id": "pol-char",
        "authority_mode": "LOCAL_POLICY",
        "owner_directive_ref": "dir-1",
        "principal_architect_ruling_ref": "rul-1",
        "valid_from": "2026-01-01T00:00:00Z",
        "expires_at": "2027-01-01T00:00:00Z",
        "allowed_corpus": {
            "corpus_id": "corp-1",
            "source_root": str(tmp_path / "src"),
            "declared_inventory_sha256": "1" * 64,
            "allowed_source_sha256s": ["9" * 64],
        },
        "allowed_operations": ["RETRIEVAL"],
        "allowed_workspaces": [str(tmp_path)],
        "pinned_identities": {
            "model_revision": "0" * 40,
            "weights_sha256": "1" * 64,
            "processor_digest": "2" * 64,
            "model_inventory_sha256": "3" * 64,
            "runtime_lock_sha256": "4" * 64,
            "representation_version": "direct-modality-v2",
            "source_implementation_digests": {
                "qualification": "5" * 64, "local_semantic": "6" * 64,
                "observer": "7" * 64, "model_loader": "8" * 64,
            },
        },
        "resource_ceilings": {
            "max_model_loads": 1, "max_encoded_inputs": 10, "max_wall_clock_seconds": 300,
            "max_rss_bytes": 1024**3, "max_mps_driver_bytes": 1024**3,
            "max_temp_bytes": 1024**3, "max_cumulative_derived_bytes": 1024**3,
        },
        "attempt_budget": {"max_attempts": 4, "max_queries": 4},
        "containment": {
            "require_offline_env": True, "require_source_immutability": True,
            "emergency_stop_paths": [str(stop_file)],
        },
        "audit_ledger_path": str(tmp_path / "audit.jsonl"),
    }
    policy_sha = _write_json_sha256(policy_path, policy_doc)
    lp_auth_path = tmp_path / "ret_auth.json"
    lp_auth_doc = {
        "authority_id": "ret-open-1",
        "sealed_index": {"generation_id": "gen-1", "revision_id": "rev-1", "space_id": "space-1"},
        "limits": {"max_queries": 4, "max_runtime_seconds": 300},
        "pilot_admission_receipt_sha256": "b" * 64,
        "queries": {"mode": "OPEN_QUERY_LOCAL_POLICY", "max_query_chars": 128},
    }
    lp_auth_sha = _write_json_sha256(lp_auth_path, lp_auth_doc)
    cfg_doc = _base_pilot_config_doc(tmp_path, authority_mode="LOCAL_POLICY")
    cfg_doc.update({
        "local_policy_path": str(policy_path),
        "expected_local_policy_sha256": policy_sha,
        "retrieval_authority_path": str(lp_auth_path),
        "expected_retrieval_authority_sha256": lp_auth_sha,
        "query_scope_mode": "OPEN_QUERY",
        "session_ttl_seconds": 100,
    })
    cfg_path = tmp_path / "cfg_open.json"
    cfg_sha = _write_json_sha256(cfg_path, cfg_doc)

    run_budget = pilot_authority.PilotRunBudget(
        "ret-open-1", "7" * 64, {"max_queries": 4}, None, ("9" * 64,),
        allow_open_queries=True, _seal=pilot_authority.PilotRunBudget._SEAL,
    )
    build_auth = pilot_authority.PilotBuildAuthority(
        authority_id="build-1", digest="7" * 64, payload={"limits": {"max_queries": 4}},
        run_budget=run_budget, _seal=pilot_authority._VERIFIED_AUTHORITY_SEAL, test_only=False,
    )
    ret_auth = pilot_authority.PilotRetrievalAuthority(
        authority_id="ret-open-1", digest=lp_auth_sha, build_authority_sha256="7" * 64,
        payload=lp_auth_doc, build_authority=build_auth, run_budget=run_budget,
        _seal=pilot_authority._VERIFIED_AUTHORITY_SEAL, test_only=False,
    )
    trust = ActualPilotAdmissionTrustExpectation(
        video_generation_id="gen-1", video_revision_id="rev-1",
        admission_receipt_sha256="b" * 64, operational_authorization=object(),
        operational_authority_verifier=lambda *_: True,
    )
    profile = SimpleNamespace(profile_fingerprint="a" * 64, runtime_identity="runtime-1")
    text_rt = CheckedRealEG2Runtime(
        profile=profile, text_encoder=lambda _q: None, video_encoder=lambda _w: None, is_test_double=False,
    )
    snap_obj = SimpleNamespace(
        generation_id="gen-1", revision_id="rev-1", video_space_id="space-1", runtime_identity="a" * 64,
    )
    hist_ev = HistoricalBuildEvidence(
        generation_id="gen-1", revision_id="rev-1", video_space_id="space-1",
        admission_receipt_sha256="b" * 64, seal_receipt_sha256="1" * 64,
        immutable_manifest_sha256="2" * 64, output_evidence_sha256="3" * 64,
        build_authority_sha256="7" * 64, historical_video_inputs=1,
        artifact_commitments={}, decision="ACTUAL_PILOT_ONLY_ADMITTED",
    )
    clock = [0.0]
    standalone_ctx = transport.ActualPilotStandaloneContext(
        retrieval_authority=ret_auth, admission_trust=trust, historical_build_evidence=hist_ev,
        text_runtime_loader=lambda: text_rt,
        telemetry_sampler=lambda count: SimpleNamespace(
            model_loads=1, video_inputs=0, image_inputs=0, text_query_inputs=count,
            is_test_double=False, terminal_stopped=False, elapsed_seconds=0.0,
            peak_rss_bytes=1024, mps_driver_bytes=0, temp_bytes=0,
        ),
        now_provider=lambda: now, monotonic_provider=lambda: clock[0],
        env_provider=lambda: {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "PYTHONNOUSERSITE": "1"},
        snapshot_authenticator=lambda *_: SimpleNamespace(snapshot=snap_obj),
    )
    args = SimpleNamespace(
        actual_pilot_retrieval_config=str(cfg_path),
        expected_actual_pilot_retrieval_config_sha256=cfg_sha,
    )
    session = transport.open_actual_pilot_retrieval_from_transport_args(args, standalone_context=standalone_ctx)
    assert session is not None
    monkeypatch.setattr("vip_fvs.pilot_retrieval.verify_historical_build_evidence", lambda *_, **__: None)

    def fake_standalone_retriever(authenticated, rt, query, auth, **_kwargs):
        q_sha = hashlib.sha256(query.encode("utf-8")).hexdigest()
        return PilotRetrievalResult(
            run_id="ret-open-1", query_sha256=q_sha, generation_id="gen-1", revision_id="rev-1",
            video_space_id="space-1", profile_fingerprint="a" * 64, authority_sha256=auth.digest,
            hits=(), budget=PilotBudgetSnapshot("ret-open-1", auth.digest, {"max_queries": 4}, 1, 1, 0, 0.1, 0, (), False, None),
            execution_budget=run_budget,
        )

    session._window_retriever = fake_standalone_retriever
    handler = transport.build_actual_pilot_video_search_handler(session)
    out = handler("pirouette turn", top_k=5)
    assert out["status"] == "NO_MATCH"
    assert out["limitation_marker"] == transport.OPEN_QUERY_LOCAL_POLICY_MARKER

    # TTL expiration path
    clock[0] = 200.0
    expired_out = handler("pirouette turn", top_k=5)
    assert expired_out == {"status": "ERROR", "error_code": "ACTUAL_PILOT_SESSION_EXPIRED", "hits": []}
    session.close()
    audit_lines = (tmp_path / "audit.jsonl").read_text(encoding="utf-8").splitlines()
    assert any("RETRIEVAL_SESSION_OPENED" in line for line in audit_lines)
    assert any("RETRIEVAL_QUERY" in line for line in audit_lines)
    assert any("RETRIEVAL_SESSION_CLOSED" in line for line in audit_lines)

    # HARDWARE_SE supervised same-session path
    op_rel_path = tmp_path / "op_release.json"
    op_rel_sha = _write_json_sha256(op_rel_path, {"attempt_id": "att-1"})
    fixed_query = "fixed query"
    fixed_q_sha = hashlib.sha256(fixed_query.encode("utf-8")).hexdigest()
    hw_auth_doc = {
        "authority_id": "ret-hw-1",
        "sealed_index": {"generation_id": "gen-1", "revision_id": "rev-1", "space_id": "space-1"},
        "limits": {"max_queries": 2},
        "pilot_admission_receipt_sha256": "b" * 64,
        "queries": {"query_sha256": fixed_q_sha},
    }
    hw_auth_path = tmp_path / "hw_ret_auth.json"
    hw_auth_sha = _write_json_sha256(hw_auth_path, hw_auth_doc)
    hw_cfg_doc = _base_pilot_config_doc(tmp_path, authority_mode="HARDWARE_SE")
    hw_cfg_doc.update({
        "operational_release_path": str(op_rel_path),
        "expected_operational_release_sha256": op_rel_sha,
        "retrieval_authority_path": str(hw_auth_path),
        "expected_retrieval_authority_sha256": hw_auth_sha,
    })
    hw_cfg_path = tmp_path / "hw_cfg.json"
    hw_cfg_sha = _write_json_sha256(hw_cfg_path, hw_cfg_doc)
    hw_budget = pilot_authority.PilotRunBudget(
        "ret-hw-1", "7" * 64, {"max_queries": 2}, fixed_q_sha, ("9" * 64,),
        allow_open_queries=False, _seal=pilot_authority.PilotRunBudget._SEAL,
    )
    hw_build = pilot_authority.PilotBuildAuthority(
        authority_id="build-hw", digest="7" * 64, payload={"limits": {"max_queries": 2}},
        run_budget=hw_budget, _seal=pilot_authority._VERIFIED_AUTHORITY_SEAL, test_only=False,
    )
    hw_ret_auth = pilot_authority.PilotRetrievalAuthority(
        authority_id="ret-hw-1", digest=hw_auth_sha, build_authority_sha256="7" * 64,
        payload=hw_auth_doc, build_authority=hw_build, run_budget=hw_budget,
        _seal=pilot_authority._VERIFIED_AUTHORITY_SEAL, test_only=False,
    )
    from vip_fvs import pilot_runtime as pr_mod
    pilot_rt = PilotRuntime(
        point_runtime=text_rt, video_runtime=text_rt, authority_id="build-hw",
        authority_sha256="7" * 64, qualification_receipt_sha256="1" * 64,
        qualification_receipt_canonical_sha256="2" * 64, precall_binding_sha256="3" * 64,
        point_profile_fingerprint="a" * 64, video_profile_fingerprint="a" * 64,
        preconstruction_result=object(), run_budget=hw_budget,
        _seal=pr_mod._PILOT_RUNTIME_SEAL,
    )
    status_obj = VerifiedOperationalStatus(
        issuer_ref="iss", fingerprint="f" * 64, status_ref="ref", config_sha256="c" * 64,
        release_sha256=op_rel_sha, attempt_id="att-1", sequence=1, status="ACTIVE",
        issued_at="2026-12-28T11:58:00Z", expires_at="2026-12-28T12:08:00Z",
        snapshot_sha256="a" * 64, authenticated_sha256="b" * 64, test_only=False, claims={},
        _seal=pilot_operational_status._VERIFIED_STATUS_SEAL,
    )
    sup_ctx = transport.ActualPilotSupervisedContext(
        retrieval_authority=hw_ret_auth, admission_trust=trust, runtime=pilot_rt,
        operational_status_checker=lambda: status_obj,
        reservation_snapshot={"reservation_id": "res-1"},
        now_provider=lambda: now,
        snapshot_authenticator=lambda *_: SimpleNamespace(snapshot=snap_obj),
        window_retriever=lambda authn, rt, q, auth, top_k=10: PilotRetrievalResult(
            run_id="ret-hw-1", query_sha256=fixed_q_sha, generation_id="gen-1",
            revision_id="rev-1", video_space_id="space-1", profile_fingerprint="a" * 64,
            authority_sha256=auth.digest, hits=(),
            budget=PilotBudgetSnapshot("ret-hw-1", auth.digest, {"max_queries": 2}, 1, 1, 0, 0.1, 0, (), False, None),
            execution_budget=hw_budget,
        ),
        reservation_consumer=lambda *_a, **_k: True,
    )
    hw_args = SimpleNamespace(
        actual_pilot_retrieval_config=str(hw_cfg_path),
        expected_actual_pilot_retrieval_config_sha256=hw_cfg_sha,
    )
    hw_session = transport.open_actual_pilot_retrieval_from_transport_args(hw_args, supervised_context=sup_ctx)
    assert hw_session is not None
    hw_res = transport.execute_actual_pilot_video_search(hw_session, query=fixed_query, top_k=5)
    assert hw_res["status"] == "NO_MATCH"
    assert hw_res["limitation_marker"] == transport.DISCOVERY_LIMITATION_MARKER
    with pytest.raises(ValueError, match="ACTUAL_PILOT_QUERY_NOT_AUTHORIZED"):
        transport.execute_actual_pilot_video_search(hw_session, query="unauthorized query")
    hw_session.cancel("CANCELLED_BY_TEST")
    assert hw_session.cancelled is True
