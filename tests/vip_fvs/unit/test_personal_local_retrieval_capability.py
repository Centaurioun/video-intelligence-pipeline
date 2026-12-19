from __future__ import annotations

import pytest
import hashlib
import json

from vip_fvs.personal_local_retrieval import (
    PersonalLocalRetrievalAuthority,
    PersonalLocalAdmissionTrustExpectation,
    issue_personal_local_admission_trust_expectation,
    issue_personal_local_retrieval_authority,
    load_personal_local_retrieval_config,
)


def _copy_c11_generation_fixture(tmp_path):
    from pathlib import Path
    import shutil
    from persistent_local_index.video_persistence import video_revision_paths
    generation = "7bfcfae2b1ef2ec198bdeef0005c5410561e46375e84f2736717aae04a82cb19"
    revision = "33333333-4444-4555-8666-777777777777"
    preserved_root = Path("/Users/yusuf/VIP-Workspace/evidence/2026-12-19-antigravity-teamwork/owner-rc01-runtime/index-root")
    fixture_root = tmp_path / "generated-negative-fixture"
    source = video_revision_paths(preserved_root, generation, revision)
    fixture = video_revision_paths(fixture_root, generation, revision)
    fixture.root.parent.mkdir(parents=True)
    shutil.copytree(source.root, fixture.root)
    shutil.copy2(source.lock, fixture.lock)
    return generation, revision, fixture


def test_personal_authority_is_explicit_and_sealed() -> None:
    capability = issue_personal_local_retrieval_authority(
        generation_id="7bfcfae2b1ef2ec198bdeef0005c5410561e46375e84f2736717aae04a82cb19",
        revision_id="33333333-4444-4555-8666-777777777777",
        video_space_id="space",
        profile_fingerprint="a" * 64,
        runtime_identity="eg2-runtime",
        admission_receipt_sha256="b" * 64,
    )
    assert type(capability) is PersonalLocalRetrievalAuthority
    assert capability.mode == "PERSONAL_LOCAL"
    assert not hasattr(capability, "run_budget")
    with pytest.raises(TypeError, match="PERSONAL_LOCAL_RETRIEVAL_AUTHORITY_SEALED"):
        PersonalLocalRetrievalAuthority("x", "x", "x", "x", "x", "x", "x")


def test_personal_config_contains_no_pilot_authority_or_entitlement(tmp_path) -> None:
    doc = {
        "schema_id": "vip07.personal-local-retrieval-config.v1",
        "index_root": str(tmp_path / "index"), "generation_id": "g", "revision_id": "r",
        "video_space_id": "space", "profile_fingerprint": "a" * 64,
        "runtime_identity": "runtime", "admission_receipt_sha256": "b" * 64,
        "artifact_commitments": {k: c * 64 for k, c in zip(("manifest", "database", "vectors", "seal"), "cdef")},
        "model_root": str(tmp_path / "model"), "model_revision": "revision",
        "weights_sha256": "1" * 64, "processor_digest": "2" * 64,
        "model_inventory_sha256": "3" * 64, "representation_version": "direct-modality-v2",
    }
    path = tmp_path / "personal.json"
    raw = json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()
    path.write_bytes(raw)
    config = load_personal_local_retrieval_config(path, hashlib.sha256(raw).hexdigest())
    assert config.generation_id == "g"
    assert not hasattr(config, "max_queries")
    doc["max_queries"] = 64
    raw = json.dumps(doc).encode()
    path.write_bytes(raw)
    with pytest.raises(ValueError, match="PERSONAL_LOCAL_CONFIG_INVALID"):
        load_personal_local_retrieval_config(path, hashlib.sha256(raw).hexdigest())


def test_personal_startup_selection_is_explicit_and_excludes_pilot_config(tmp_path) -> None:
    from types import SimpleNamespace
    from vip_fvs.actual_pilot_search_transport import (
        load_actual_pilot_retrieval_config, validate_actual_pilot_retrieval_ambiguity,
    )

    doc = {
        "schema_id": "vip07.personal-local-retrieval-config.v1",
        "index_root": str(tmp_path / "index"), "generation_id": "g", "revision_id": "r",
        "video_space_id": "space", "profile_fingerprint": "a" * 64,
        "runtime_identity": "runtime", "admission_receipt_sha256": "b" * 64,
        "artifact_commitments": {k: c * 64 for k, c in zip(("manifest", "database", "vectors", "seal"), "cdef")},
        "model_root": str(tmp_path / "model"), "model_revision": "revision",
        "weights_sha256": "1" * 64, "processor_digest": "2" * 64,
        "model_inventory_sha256": "3" * 64, "representation_version": "direct-modality-v2",
    }
    path = tmp_path / "personal.json"
    path.write_text(json.dumps(doc))
    args = SimpleNamespace(personal_local_retrieval_config=str(path))
    assert validate_actual_pilot_retrieval_ambiguity(args) is True
    config = load_actual_pilot_retrieval_config(path, hashlib.sha256(path.read_bytes()).hexdigest())
    assert config.__class__.__name__ == "PersonalLocalRetrievalConfig"
    args.actual_pilot_retrieval_config = "legacy.json"
    args.expected_actual_pilot_retrieval_config_sha256 = "f" * 64
    with pytest.raises(ValueError, match="PERSONAL_LOCAL_AND_PILOT_CONFIG_AMBIGUOUS"):
        validate_actual_pilot_retrieval_ambiguity(args)


def test_shared_bridge_opener_selects_personal_session_without_pilot_startup(monkeypatch, tmp_path) -> None:
    from types import SimpleNamespace
    from vip_fvs import actual_pilot_search_transport as transport

    monkeypatch.setattr(transport, "_require_offline_containment", lambda *_args, **_kwargs: None)
    doc = {
        "schema_id": "vip07.personal-local-retrieval-config.v1",
        "index_root": str(tmp_path / "index"), "generation_id": "g", "revision_id": "r",
        "video_space_id": "space", "profile_fingerprint": "a" * 64,
        "runtime_identity": "runtime", "admission_receipt_sha256": "b" * 64,
        "artifact_commitments": {k: c * 64 for k, c in zip(("manifest", "database", "vectors", "seal"), "cdef")},
        "model_root": str(tmp_path / "model"), "model_revision": "revision",
        "weights_sha256": "1" * 64, "processor_digest": "2" * 64,
        "model_inventory_sha256": "3" * 64, "representation_version": "direct-modality-v2",
    }
    path = tmp_path / "personal.json"
    path.write_text(json.dumps(doc))
    args = SimpleNamespace(
        personal_local_retrieval_config=str(path),
        actual_pilot_retrieval_config=None,
        expected_actual_pilot_retrieval_config_sha256=None,
    )
    session = transport.open_actual_pilot_retrieval_from_transport_args(args)
    assert type(session) is transport.ActualPilotRetrievalSession
    assert session._personal_local_mode is True
    assert session._retrieval_authority.mode == "PERSONAL_LOCAL"
    assert not hasattr(session._retrieval_authority, "run_budget")
    assert session._runtime is None
    assert session._text_runtime_loader is not None
    assert "PersonalLocalModelWorker" in session._text_runtime_loader.__code__.co_names


@pytest.mark.parametrize("field,value", [
    ("generation_id", ""),
    ("revision_id", ""),
    ("video_space_id", ""),
    ("profile_fingerprint", "not-a-digest"),
    ("admission_receipt_sha256", "not-a-digest"),
])
def test_personal_authority_rejects_invalid_index_anchors(field: str, value: str) -> None:
    values = {
        "generation_id": "7bfcfae2b1ef2ec198bdeef0005c5410561e46375e84f2736717aae04a82cb19",
        "revision_id": "33333333-4444-4555-8666-777777777777",
        "video_space_id": "space",
        "profile_fingerprint": "a" * 64,
        "runtime_identity": "eg2-runtime",
        "admission_receipt_sha256": "b" * 64,
    }
    values[field] = value
    with pytest.raises(ValueError, match="PERSONAL_LOCAL_RETRIEVAL_AUTHORITY_INVALID"):
        issue_personal_local_retrieval_authority(**values)


def test_personal_admission_expectation_is_sealed_and_pins_generation() -> None:
    trust = issue_personal_local_admission_trust_expectation(
        generation_id="7bfcfae2b1ef2ec198bdeef0005c5410561e46375e84f2736717aae04a82cb19",
        revision_id="33333333-4444-4555-8666-777777777777",
        admission_receipt_sha256="b" * 64,
        manifest_sha256="c" * 64,
        database_sha256="d" * 64,
        vectors_sha256="e" * 64,
        seal_sha256="f" * 64,
        model_identity="runtime",
    )
    assert type(trust) is PersonalLocalAdmissionTrustExpectation
    assert trust.video_generation_id.startswith("7bfc")
    assert trust.artifact_commitments["database"] == "d" * 64
    assert not hasattr(trust, "operational_authorization")


def test_personal_reader_accepts_preserved_generation_without_current_pilot_authority() -> None:
    from pathlib import Path
    from persistent_local_index.video_persistence import read_personal_local_video_revision, video_revision_paths

    generation = "7bfcfae2b1ef2ec198bdeef0005c5410561e46375e84f2736717aae04a82cb19"
    revision = "33333333-4444-4555-8666-777777777777"
    root = Path("/Users/yusuf/VIP-Workspace/evidence/2026-12-19-antigravity-teamwork/owner-rc01-runtime/index-root")
    trust = issue_personal_local_admission_trust_expectation(
        generation_id=generation,
        revision_id=revision,
        admission_receipt_sha256="97ae4c5df4597ca3419e4d8293d1921e23bfa9313e4e5e28242643dd970b169a",
        manifest_sha256="b834b0c6980cd954e414fdb6dd7616fdbe354c33b134b468d7efdf0ee5cfecae",
        database_sha256="421630079129a8eab109b4bb069aa279c2b8177855063fb257d0f18bf41ee35a",
        vectors_sha256="bf5300f3db21a932dfa8bb0030698e9ca463946454e2ff081922c209f0f219f4",
        seal_sha256="dcd5e72478e3871e2dd3f68cc1558da0ee92b40c6118283ae491a9f39e08fede",
        model_identity="f84fc5264655a7e81a9d336883833bdc019e94f494dae4d4ddaf4a7c05f3413f",
    )
    paths = video_revision_paths(root, generation, revision)
    receipts_before = (paths.seal_receipt.read_bytes(), paths.admission_receipt.read_bytes())
    snapshot = read_personal_local_video_revision(paths, trust)
    assert (snapshot.generation_id, snapshot.revision_id) == (generation, revision)
    assert len(snapshot.records) == 77
    assert receipts_before == (paths.seal_receipt.read_bytes(), paths.admission_receipt.read_bytes())


@pytest.mark.parametrize("anchor", [
    "manifest_sha256", "database_sha256", "vectors_sha256", "seal_sha256", "admission_receipt_sha256",
])
def test_personal_reader_rejects_artifact_anchor_mismatch(anchor: str, tmp_path) -> None:
    from persistent_local_index.video_persistence import read_personal_local_video_revision, video_revision_paths

    generation, revision, fixture_paths = _copy_c11_generation_fixture(tmp_path)
    anchors = {
        "manifest_sha256": "b834b0c6980cd954e414fdb6dd7616fdbe354c33b134b468d7efdf0ee5cfecae",
        "database_sha256": "421630079129a8eab109b4bb069aa279c2b8177855063fb257d0f18bf41ee35a",
        "vectors_sha256": "bf5300f3db21a932dfa8bb0030698e9ca463946454e2ff081922c209f0f219f4",
        "seal_sha256": "dcd5e72478e3871e2dd3f68cc1558da0ee92b40c6118283ae491a9f39e08fede",
    }
    admission_anchor = "97ae4c5df4597ca3419e4d8293d1921e23bfa9313e4e5e28242643dd970b169a"
    if anchor == "admission_receipt_sha256":
        admission_anchor = "0" * 64
    else:
        anchors[anchor] = "0" * 64
    trust = issue_personal_local_admission_trust_expectation(
        generation_id=generation, revision_id=revision,
        admission_receipt_sha256=admission_anchor,
        model_identity="f84fc5264655a7e81a9d336883833bdc019e94f494dae4d4ddaf4a7c05f3413f",
        **anchors,
    )
    with pytest.raises(ValueError):
        read_personal_local_video_revision(fixture_paths, trust)


@pytest.mark.parametrize("field,value", [
    ("generation_id", "0" * 64),
    ("revision_id", "44444444-5555-4666-8777-888888888888"),
])
def test_personal_reader_rejects_wrong_generation_or_revision(field: str, value: str, tmp_path) -> None:
    # Both identity mismatch cases use an isolated generated fixture.
    from persistent_local_index.video_persistence import read_personal_local_video_revision, video_revision_paths

    generation, revision, fixture_paths = _copy_c11_generation_fixture(tmp_path)
    trust_ids = {"generation_id": generation, "revision_id": revision}
    trust_ids[field] = value
    trust = issue_personal_local_admission_trust_expectation(
        **trust_ids,
        admission_receipt_sha256="97ae4c5df4597ca3419e4d8293d1921e23bfa9313e4e5e28242643dd970b169a",
        manifest_sha256="b834b0c6980cd954e414fdb6dd7616fdbe354c33b134b468d7efdf0ee5cfecae",
        database_sha256="421630079129a8eab109b4bb069aa279c2b8177855063fb257d0f18bf41ee35a",
        vectors_sha256="bf5300f3db21a932dfa8bb0030698e9ca463946454e2ff081922c209f0f219f4",
        seal_sha256="dcd5e72478e3871e2dd3f68cc1558da0ee92b40c6118283ae491a9f39e08fede",
        model_identity="f84fc5264655a7e81a9d336883833bdc019e94f494dae4d4ddaf4a7c05f3413f",
    )
    with pytest.raises((ValueError, FileNotFoundError)):
        read_personal_local_video_revision(fixture_paths, trust)


@pytest.mark.parametrize("artifact", ["index.sqlite", "vectors.f32"])
def test_personal_reader_rejects_corrupted_artifact_on_generated_fixture(artifact: str, tmp_path) -> None:
    from pathlib import Path
    import shutil
    from persistent_local_index.video_persistence import read_personal_local_video_revision, video_revision_paths

    generation = "7bfcfae2b1ef2ec198bdeef0005c5410561e46375e84f2736717aae04a82cb19"
    revision = "33333333-4444-4555-8666-777777777777"
    preserved_root = Path("/Users/yusuf/VIP-Workspace/evidence/2026-12-19-antigravity-teamwork/owner-rc01-runtime/index-root")
    fixture_root = tmp_path / "generated-corruption-fixture"
    source = video_revision_paths(preserved_root, generation, revision)
    fixture = video_revision_paths(fixture_root, generation, revision)
    fixture.root.parent.mkdir(parents=True)
    shutil.copytree(source.root, fixture.root)
    shutil.copy2(source.lock, fixture.lock)
    target = fixture.root / artifact
    original = target.read_bytes()
    target.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
    trust = issue_personal_local_admission_trust_expectation(
        generation_id=generation, revision_id=revision,
        admission_receipt_sha256="97ae4c5df4597ca3419e4d8293d1921e23bfa9313e4e5e28242643dd970b169a",
        manifest_sha256="b834b0c6980cd954e414fdb6dd7616fdbe354c33b134b468d7efdf0ee5cfecae",
        database_sha256="421630079129a8eab109b4bb069aa279c2b8177855063fb257d0f18bf41ee35a",
        vectors_sha256="bf5300f3db21a932dfa8bb0030698e9ca463946454e2ff081922c209f0f219f4",
        seal_sha256="dcd5e72478e3871e2dd3f68cc1558da0ee92b40c6118283ae491a9f39e08fede",
        model_identity="f84fc5264655a7e81a9d336883833bdc019e94f494dae4d4ddaf4a7c05f3413f",
    )
    with pytest.raises(ValueError):
        read_personal_local_video_revision(fixture, trust)


def test_personal_reader_rejects_incompatible_model_identity(tmp_path) -> None:
    from persistent_local_index.video_persistence import read_personal_local_video_revision, video_revision_paths

    generation, revision, fixture_paths = _copy_c11_generation_fixture(tmp_path)
    trust = issue_personal_local_admission_trust_expectation(
        generation_id=generation, revision_id=revision,
        admission_receipt_sha256="97ae4c5df4597ca3419e4d8293d1921e23bfa9313e4e5e28242643dd970b169a",
        manifest_sha256="b834b0c6980cd954e414fdb6dd7616fdbe354c33b134b468d7efdf0ee5cfecae",
        database_sha256="421630079129a8eab109b4bb069aa279c2b8177855063fb257d0f18bf41ee35a",
        vectors_sha256="bf5300f3db21a932dfa8bb0030698e9ca463946454e2ff081922c209f0f219f4",
        seal_sha256="dcd5e72478e3871e2dd3f68cc1558da0ee92b40c6118283ae491a9f39e08fede",
        model_identity="0" * 64,
    )
    with pytest.raises(ValueError, match="PERSONAL_LOCAL_INDEX_ANCHOR_MISMATCH"):
        read_personal_local_video_revision(fixture_paths, trust)


def test_personal_retrieval_uses_shared_scorer_without_pilot_budget(monkeypatch) -> None:
    from types import SimpleNamespace
    from vip_fvs import pilot_retrieval
    from vip_fvs.personal_local_retrieval import (
        AuthenticatedPersonalLocalVideoSnapshot,
        PersonalLocalRetrievalAuthority,
        issue_personal_local_retrieval_authority,
    )

    generation = "7bfcfae2b1ef2ec198bdeef0005c5410561e46375e84f2736717aae04a82cb19"
    revision = "33333333-4444-4555-8666-777777777777"
    authority = issue_personal_local_retrieval_authority(
        generation_id=generation, revision_id=revision, video_space_id="space",
        profile_fingerprint="a" * 64, runtime_identity="runtime",
        admission_receipt_sha256="b" * 64,
    )
    runtime = SimpleNamespace(
        profile=SimpleNamespace(runtime_identity="runtime", profile_fingerprint="a" * 64),
        embed_texts=lambda texts: [[0.1, 0.2]],
    )
    snapshot = SimpleNamespace(
        generation_id=generation, revision_id=revision, video_space_id="space",
        runtime_identity="a" * 64,
    )
    authenticated = AuthenticatedPersonalLocalVideoSnapshot(
        snapshot, "b" * 64, _seal=AuthenticatedPersonalLocalVideoSnapshot._SNAPSHOT_SEAL,
    )
    expected_hits = (object(),)
    from vip_fvs import video_retrieval
    monkeypatch.setattr(video_retrieval, "_require_compatible_snapshot", lambda *_: None)
    monkeypatch.setattr(video_retrieval, "_score_video_window_snapshot", lambda *args: expected_hits)

    result = pilot_retrieval.retrieve_personal_local_video_windows(
        authenticated, runtime, "find the turn", authority, top_k=1,
    )
    assert result.hits is expected_hits
    assert result.runtime_mode == "PERSONAL_LOCAL"
    assert not hasattr(result, "authority_sha256")
    assert not hasattr(result, "budget")


def test_personal_session_has_no_cumulative_query_or_restart_entitlement(monkeypatch, tmp_path) -> None:
    from pathlib import Path
    from types import MappingProxyType, SimpleNamespace
    from vip_fvs import actual_pilot_search_transport as transport
    from vip_fvs.personal_local_retrieval import (
        PersonalLocalRetrievalConfig, PersonalLocalRetrievalResult,
        issue_personal_local_admission_trust_expectation,
        issue_personal_local_retrieval_authority,
    )

    class Lock:
        def __init__(self, *_args, **_kwargs): pass
        def acquire(self):
            from contextlib import nullcontext
            return nullcontext()
        def acquire_nonblocking_fd(self): return 1
        @staticmethod
        def release_fd(_fd): pass

    monkeypatch.setattr(transport, "GlobalMPSConcurrencyLock", Lock)
    monkeypatch.setattr(transport, "_verify_standalone_text_runtime_provenance", lambda _runtime: None)
    generation, revision = "g", "r"
    # Stale historical pilot state is deliberately present but is not input to PERSONAL_LOCAL.
    expired_pilot_state = tmp_path / "expired-pilot-state.json"
    expired_pilot_state.write_text(json.dumps({
        "operational_release_expires_at": "2000-01-01T00:00:00Z",
        "remaining_query_entitlement": 0,
        "remaining_model_load_entitlement": 0,
    }), encoding="utf-8")
    commitments = MappingProxyType({k: c * 64 for k, c in zip(("manifest", "database", "vectors", "seal"), "abcd")})
    config = PersonalLocalRetrievalConfig(
        tmp_path / "cfg", "f" * 64, tmp_path, generation, revision, "space",
        "a" * 64, "runtime", "b" * 64, commitments, tmp_path / "model", "model-r1",
        "1" * 64, "2" * 64, "3" * 64, "direct-modality-v2",
    )
    authority = issue_personal_local_retrieval_authority(
        generation_id=generation, revision_id=revision, video_space_id="space",
        profile_fingerprint="a" * 64, runtime_identity="runtime",
        admission_receipt_sha256="b" * 64,
    )
    trust = issue_personal_local_admission_trust_expectation(
        generation_id=generation, revision_id=revision, admission_receipt_sha256="b" * 64,
        manifest_sha256="a" * 64, database_sha256="b" * 64,
        vectors_sha256="c" * 64, seal_sha256="d" * 64, model_identity="runtime",
    )
    runtime = SimpleNamespace()
    hit = SimpleNamespace(
        rank=1, score=0.5, window_fingerprint="w", source_sha256="s",
        occurrence_bindings=(), stream_index=0, start_pts=10, end_pts_exclusive=20,
        timebase_num=1, timebase_den=30, evidence_class="MEASURED",
    )
    retriever = lambda *_args, **_kwargs: PersonalLocalRetrievalResult(
        "c" * 64, generation, revision, "space", "a" * 64, (hit,),
    )

    load_calls = []
    for _session in range(3):
        fake_clock = iter((0.0, 7201.0))
        session = transport.ActualPilotRetrievalSession(
            config=config, retrieval_authority=authority, admission_trust=trust,
            text_runtime_loader=lambda: load_calls.append(1) or runtime, window_retriever=retriever,
            snapshot_authenticator=lambda *_: object(),
            telemetry_sampler=lambda _count: SimpleNamespace(
                model_loads=1, video_inputs=0, image_inputs=0, is_test_double=False,
                terminal_stopped=False, elapsed_seconds=0.0, peak_rss_bytes=1024,
                mps_driver_bytes=0, temp_bytes=0,
            ),
            env_provider=lambda: {
                "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "PYTHONNOUSERSITE": "1",
            },
            monotonic_provider=lambda: next(fake_clock),
        )
        assert session._monotonic_provider() > 3600
        for i in range(65):
            result = session.search(f"query {i}")
            assert result["runtime_mode"] == "PERSONAL_LOCAL"
            assert result["authority_receipt"].get("operational_release_sha256") is None
        session.close()
        assert session._loaded_text_runtime is None
        assert session._resident_mps_lock_fd is None
    assert len(load_calls) == 3
    assert expired_pilot_state.exists()


def test_personal_capability_is_rejected_by_pilot_and_cannot_fallback(tmp_path) -> None:
    from pathlib import Path
    from types import SimpleNamespace
    from vip_fvs import pilot_retrieval
    from vip_fvs.personal_local_retrieval import (
        AuthenticatedPersonalLocalVideoSnapshot,
        issue_personal_local_admission_trust_expectation,
        issue_personal_local_retrieval_authority,
    )

    authority = issue_personal_local_retrieval_authority(
        generation_id="g", revision_id="r", video_space_id="space",
        profile_fingerprint="a" * 64, runtime_identity="runtime",
        admission_receipt_sha256="b" * 64,
    )
    trust = issue_personal_local_admission_trust_expectation(
        generation_id="g", revision_id="r", admission_receipt_sha256="b" * 64,
        manifest_sha256="a" * 64, database_sha256="b" * 64,
        vectors_sha256="c" * 64, seal_sha256="d" * 64, model_identity="runtime",
    )
    with pytest.raises(ValueError, match="PERSONAL_LOCAL_RETRIEVAL_CAPABILITY_REQUIRED"):
        pilot_retrieval.authenticate_personal_local_video_snapshot(tmp_path, object(), trust)

    authenticated = AuthenticatedPersonalLocalVideoSnapshot(
        SimpleNamespace(), "b" * 64,
        _seal=AuthenticatedPersonalLocalVideoSnapshot._SNAPSHOT_SEAL,
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_STANDALONE_RETRIEVAL_INPUTS_REQUIRED"):
        pilot_retrieval.retrieve_actual_pilot_video_windows_standalone(
            authenticated, object(), "query", authority,
            historical_build_evidence=object(), session_telemetry=object(),
        )


def test_personal_session_preserves_input_validation_and_cancellation(monkeypatch, tmp_path) -> None:
    from contextlib import nullcontext
    from types import MappingProxyType, SimpleNamespace
    from vip_fvs import actual_pilot_search_transport as transport
    from vip_fvs.personal_local_retrieval import (
        PersonalLocalRetrievalConfig,
        issue_personal_local_admission_trust_expectation,
        issue_personal_local_retrieval_authority,
    )

    class Lock:
        def __init__(self, *_args, **_kwargs): pass
        def acquire(self): return nullcontext()
        def acquire_nonblocking_fd(self): return 1
        @staticmethod
        def release_fd(_fd): pass

    monkeypatch.setattr(transport, "GlobalMPSConcurrencyLock", Lock)
    monkeypatch.setattr(transport, "_verify_standalone_text_runtime_provenance", lambda _runtime: None)
    commitments = MappingProxyType({k: c * 64 for k, c in zip(("manifest", "database", "vectors", "seal"), "abcd")})
    cfg = PersonalLocalRetrievalConfig(
        tmp_path / "cfg", "f" * 64, tmp_path, "g", "r", "space", "a" * 64,
        "runtime", "b" * 64, commitments, tmp_path / "model", "revision",
        "1" * 64, "2" * 64, "3" * 64, "direct-modality-v2",
    )
    authority = issue_personal_local_retrieval_authority(
        generation_id="g", revision_id="r", video_space_id="space",
        profile_fingerprint="a" * 64, runtime_identity="runtime",
        admission_receipt_sha256="b" * 64,
    )
    trust = issue_personal_local_admission_trust_expectation(
        generation_id="g", revision_id="r", admission_receipt_sha256="b" * 64,
        manifest_sha256="a" * 64, database_sha256="b" * 64,
        vectors_sha256="c" * 64, seal_sha256="d" * 64, model_identity="runtime",
    )
    calls = []
    session = transport.ActualPilotRetrievalSession(
        config=cfg, retrieval_authority=authority, admission_trust=trust,
        runtime=SimpleNamespace(), snapshot_authenticator=lambda *_: object(),
        window_retriever=lambda *_args, **_kwargs: calls.append("retrieved"),
    )
    with pytest.raises(ValueError, match="PERSONAL_LOCAL_TOP_K_INVALID"):
        session.search("query", top_k=101)
    with pytest.raises(ValueError, match="PERSONAL_LOCAL_QUERY_INVALID"):
        session.search("  ")
    assert calls == []
    session.cancel()
    with pytest.raises(ValueError, match="ACTUAL_PILOT_SESSION_CANCELLED"):
        session.search("query")
    assert calls == []


def _personal_stop_session(tmp_path, monkeypatch, marker, *, loader, retriever, monitor=None,
                           telemetry_sampler=None, worker_handles=(), env_provider=None):
    from contextlib import nullcontext
    from types import MappingProxyType, SimpleNamespace
    from vip_fvs import actual_pilot_search_transport as transport
    from vip_fvs.local_policy_authority import EmergencyStopMonitor
    from vip_fvs.personal_local_retrieval import (
        PersonalLocalRetrievalConfig, issue_personal_local_admission_trust_expectation,
        issue_personal_local_retrieval_authority,
    )

    class Lock:
        def __init__(self, *_args, **_kwargs): pass
        def acquire(self): return nullcontext()
        def acquire_nonblocking_fd(self): return 1
        @staticmethod
        def release_fd(_fd): pass
    monkeypatch.setattr(transport, "GlobalMPSConcurrencyLock", Lock)
    monkeypatch.setattr(transport, "_verify_standalone_text_runtime_provenance", lambda _runtime: None)
    commitments = MappingProxyType({k: c * 64 for k, c in zip(("manifest", "database", "vectors", "seal"), "abcd")})
    config = PersonalLocalRetrievalConfig(
        tmp_path / "cfg", "f" * 64, tmp_path, "g", "r", "space", "a" * 64,
        "runtime", "b" * 64, commitments, tmp_path / "model", "revision",
        "1" * 64, "2" * 64, "3" * 64, "direct-modality-v2",
    )
    authority = issue_personal_local_retrieval_authority(
        generation_id="g", revision_id="r", video_space_id="space",
        profile_fingerprint="a" * 64, runtime_identity="runtime", admission_receipt_sha256="b" * 64,
    )
    trust = issue_personal_local_admission_trust_expectation(
        generation_id="g", revision_id="r", admission_receipt_sha256="b" * 64,
        manifest_sha256="a" * 64, database_sha256="b" * 64,
        vectors_sha256="c" * 64, seal_sha256="d" * 64, model_identity="runtime",
    )
    return transport.ActualPilotRetrievalSession(
        config=config, retrieval_authority=authority, admission_trust=trust,
        text_runtime_loader=loader, window_retriever=retriever,
        worker_handles=worker_handles,
        snapshot_authenticator=lambda *_: object(),
        telemetry_sampler=telemetry_sampler or (lambda _count: SimpleNamespace(
            model_loads=1, video_inputs=0, image_inputs=0, is_test_double=False,
            terminal_stopped=False, elapsed_seconds=0.0, peak_rss_bytes=1024,
            mps_driver_bytes=0, temp_bytes=0,
        )),
        env_provider=env_provider or (lambda: {
            "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "PYTHONNOUSERSITE": "1",
        }),
        emergency_stop_monitor=monitor or EmergencyStopMonitor.for_personal_local((marker,)),
    )


def test_personal_offline_flags_fail_before_model_loader(tmp_path, monkeypatch) -> None:
    marker = tmp_path / "policy" / "EMERGENCY_STOP"
    loader_calls = []
    session = _personal_stop_session(
        tmp_path, monkeypatch, marker, loader=lambda: loader_calls.append(True),
        retriever=lambda *_a, **_k: pytest.fail("retrieval must not start"),
        env_provider=lambda: {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "0", "PYTHONNOUSERSITE": "1"},
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OFFLINE_CONTAINMENT_REQUIRED"):
        session.search("query")
    assert loader_calls == []
    session.close()


def test_personal_emergency_stop_marker_absent_without_policy_allows_startup(tmp_path, monkeypatch) -> None:
    from types import SimpleNamespace
    marker = tmp_path / "policy" / "EMERGENCY_STOP"
    session = _personal_stop_session(
        tmp_path, monkeypatch, marker, loader=lambda: SimpleNamespace(),
        retriever=lambda *_a, **_k: object(),
    )
    session.close()


def test_personal_emergency_stop_marker_present_before_startup_blocks_model(tmp_path, monkeypatch) -> None:
    from types import SimpleNamespace
    marker = tmp_path / "policy" / "EMERGENCY_STOP"
    marker.parent.mkdir()
    marker.write_text("stop", encoding="utf-8")
    calls = []
    with pytest.raises(ValueError, match="LOCAL_POLICY_EMERGENCY_STOP_ACTIVE"):
        _personal_stop_session(
            tmp_path, monkeypatch, marker, loader=lambda: calls.append(1) or SimpleNamespace(),
            retriever=lambda *_a, **_k: object(),
        )
    assert calls == []


def test_personal_emergency_stop_during_model_construction_tears_down(tmp_path, monkeypatch) -> None:
    from types import SimpleNamespace
    marker = tmp_path / "policy" / "EMERGENCY_STOP"
    runtime = SimpleNamespace(closed=False)
    runtime.close = lambda: setattr(runtime, "closed", True)
    def loader():
        marker.parent.mkdir()
        marker.write_text("stop", encoding="utf-8")
        return runtime
    session = _personal_stop_session(
        tmp_path, monkeypatch, marker, loader=loader,
        retriever=lambda *_a, **_k: pytest.fail("inference must not start"),
    )
    with pytest.raises(ValueError, match="LOCAL_POLICY_EMERGENCY_STOP_ACTIVE"):
        session.search("query")
    assert runtime.closed is True


def test_personal_emergency_stop_during_inference_aborts_and_releases(tmp_path, monkeypatch) -> None:
    import time
    from threading import Event
    from types import SimpleNamespace
    marker = tmp_path / "policy" / "EMERGENCY_STOP"
    aborted = Event()
    abort_times = []
    runtime = SimpleNamespace(abort=lambda: (abort_times.append(time.monotonic()), aborted.set()))
    marker_times = []
    def retriever(*_args, **_kwargs):
        marker.parent.mkdir(exist_ok=True)
        marker.write_text("stop", encoding="utf-8")
        marker_times.append(time.monotonic())
        assert aborted.wait(2.0)
        return object()
    session = _personal_stop_session(
        tmp_path, monkeypatch, marker, loader=lambda: runtime, retriever=retriever,
    )
    with pytest.raises(ValueError, match="LOCAL_POLICY_EMERGENCY_STOP_ACTIVE"):
        session.search("query")
    assert aborted.is_set()
    assert abort_times and len(marker_times) == 1
    assert 0 <= abort_times[0] - marker_times[0] < 1.0
    assert session._resident_mps_lock_fd is None


def _blocked_subprocess():
    import subprocess
    import sys

    return subprocess.Popen([sys.executable, "-c", "import signal; signal.pause()"])


def test_personal_emergency_stop_terminates_blocked_construction_worker(tmp_path, monkeypatch) -> None:
    import time
    from threading import Event, Thread
    from vip_fvs.local_policy_authority import EmergencyStopMonitor

    marker = tmp_path / "policy" / "EMERGENCY_STOP"
    worker = _blocked_subprocess()
    loader_started = Event()
    finished = Event()
    errors = []
    stopped_at = []

    class TimedMonitor:
        def check(self):
            try:
                EmergencyStopMonitor.for_personal_local((marker,)).check()
            except ValueError:
                if not stopped_at:
                    stopped_at.append(time.monotonic())
                raise

    def loader():
        loader_started.set()
        worker.wait(timeout=5.0)
        raise RuntimeError("supervised construction worker terminated")

    session = _personal_stop_session(
        tmp_path, monkeypatch, marker, loader=loader,
        retriever=lambda *_a, **_k: pytest.fail("inference must not start"),
        worker_handles=(worker,), monitor=TimedMonitor(),
    )

    def search():
        try:
            session.search("query")
        except Exception as exc:
            errors.append(exc)
        finally:
            finished.set()

    started = time.monotonic()
    thread = Thread(target=search)
    thread.start()
    try:
        assert loader_started.wait(1.0)
        marker.parent.mkdir()
        marker_time = time.monotonic()
        marker.write_text("stop", encoding="utf-8")
        assert finished.wait(2.0)
        thread.join(timeout=1.0)
        assert worker.poll() is not None
        terminated_at = time.monotonic()
        lock_released_at = time.monotonic() if session._resident_mps_lock_fd is None else None
        assert errors and "worker terminated" in str(errors[0])
        assert len(stopped_at) == 1
        assert 0 <= stopped_at[0] - marker_time < 1.0
        assert 0 <= terminated_at - marker_time < 2.0
        assert lock_released_at is not None and lock_released_at - marker_time < 2.0
        assert time.monotonic() - started < 3.0
    finally:
        session.close()
        if worker.poll() is None:
            worker.kill()
            worker.wait(timeout=1.0)


def test_personal_emergency_stop_terminates_blocked_inference_worker(tmp_path, monkeypatch) -> None:
    import time
    from threading import Event, Thread
    from types import SimpleNamespace
    from vip_fvs.local_policy_authority import EmergencyStopMonitor

    marker = tmp_path / "policy" / "EMERGENCY_STOP"
    worker = _blocked_subprocess()
    inference_started = Event()
    finished = Event()
    errors = []
    aborted = Event()
    stopped_at = []
    runtime = SimpleNamespace(abort=aborted.set)

    class TimedMonitor:
        def check(self):
            try:
                EmergencyStopMonitor.for_personal_local((marker,)).check()
            except ValueError:
                if not stopped_at:
                    stopped_at.append(time.monotonic())
                raise

    def retriever(*_args, **_kwargs):
        inference_started.set()
        worker.wait(timeout=5.0)
        return object()

    session = _personal_stop_session(
        tmp_path, monkeypatch, marker, loader=lambda: runtime, retriever=retriever,
        worker_handles=(worker,), monitor=TimedMonitor(),
    )

    def search():
        try:
            session.search("query")
        except Exception as exc:
            errors.append(exc)
        finally:
            finished.set()

    started = time.monotonic()
    thread = Thread(target=search)
    thread.start()
    try:
        assert inference_started.wait(1.0)
        marker.parent.mkdir()
        marker_time = time.monotonic()
        marker.write_text("stop", encoding="utf-8")
        assert finished.wait(2.0)
        thread.join(timeout=1.0)
        assert worker.poll() is not None
        terminated_at = time.monotonic()
        assert aborted.is_set()
        assert errors and "EMERGENCY_STOP_ACTIVE" in str(errors[0])
        assert len(stopped_at) == 1
        assert 0 <= stopped_at[0] - marker_time < 1.0
        assert 0 <= terminated_at - marker_time < 2.0
        assert session._resident_mps_lock_fd is None
        assert time.monotonic() - started < 3.0
    finally:
        session.close()
        if worker.poll() is None:
            worker.kill()
            worker.wait(timeout=1.0)


def test_personal_emergency_stop_revokes_idle_session_and_allows_fresh_session_after_removal(tmp_path, monkeypatch) -> None:
    from threading import Event
    from types import SimpleNamespace
    from vip_fvs.personal_local_retrieval import PersonalLocalRetrievalResult
    marker = tmp_path / "policy" / "EMERGENCY_STOP"
    aborted = Event()
    runtime = SimpleNamespace(abort=aborted.set)
    session = _personal_stop_session(
        tmp_path, monkeypatch, marker, loader=lambda: runtime,
        retriever=lambda *_a, **_k: PersonalLocalRetrievalResult("c" * 64, "g", "r", "space", "a" * 64, ()),
    )
    session.search("query")
    marker.parent.mkdir(exist_ok=True)
    marker.write_text("stop", encoding="utf-8")
    assert aborted.wait(2.0)
    assert session.cancelled is True
    with pytest.raises(ValueError, match="ACTUAL_PILOT_SESSION_CANCELLED"):
        session.search("query")
    session.close()
    marker.unlink()
    fresh = _personal_stop_session(
        tmp_path, monkeypatch, marker, loader=lambda: SimpleNamespace(),
        retriever=lambda *_a, **_k: PersonalLocalRetrievalResult("c" * 64, "g", "r", "space", "a" * 64, ()),
    )
    fresh.close()


def test_personal_session_retains_mps_lock_when_worker_termination_is_unconfirmed(tmp_path, monkeypatch) -> None:
    class StuckWorker:
        def is_alive(self): return True
        def close(self): pass
        def terminate(self): pass
        def kill(self): pass
        def wait(self, timeout=None): pass

    session = _personal_stop_session(
        tmp_path, monkeypatch, tmp_path / "stop", loader=lambda: None,
        retriever=lambda *_args, **_kwargs: None, worker_handles=(StuckWorker(),),
    )
    session._resident_mps_lock_fd = 123
    with pytest.raises(RuntimeError, match="SURVIVING_MODEL_WORKERS"):
        session.close()
    assert session._resident_mps_lock_fd == 123


def _crash_after_ready(connection, _config_path, _config_sha256):
    connection.send({"kind": "ready", "profile_fingerprint": "generated",
                     "telemetry": {"peak_rss_bytes": 1024, "mps_driver_bytes": 0}})
    connection.recv()
    raise SystemExit(17)


def _generated_idle_worker(connection, _config_path, _config_sha256):
    connection.send({"kind": "ready", "profile_fingerprint": "generated",
                     "telemetry": {"peak_rss_bytes": 1024, "mps_driver_bytes": 0}})
    while True:
        message = connection.recv()
        if message.get("kind") == "close":
            return
        connection.send({"kind": "vectors", "vectors": (),
                         "telemetry": {"peak_rss_bytes": 1024, "mps_driver_bytes": 0}})


def test_personal_worker_crash_invalidates_session_without_automatic_retry(tmp_path, monkeypatch) -> None:
    from types import SimpleNamespace
    from vip_fvs.personal_local_model_worker import PersonalLocalModelWorker

    worker_session = SimpleNamespace(workers=[], register_worker=lambda item: worker_session.workers.append(item))
    worker = PersonalLocalModelWorker(
        worker_session, SimpleNamespace(config_path="crash", config_sha256="unused"),
        _test_worker_target=_crash_after_ready,
    )
    calls = []
    session = _personal_stop_session(
        tmp_path, monkeypatch, tmp_path / "stop", loader=lambda: calls.append(1) or SimpleNamespace(),
        retriever=lambda *_args, **_kwargs: worker.embed_texts(("crash",)),
        worker_handles=worker_session.workers,
    )
    from vip_fvs.personal_local_retrieval import PersonalLocalRetrievalResult
    session._window_retriever = lambda *_args, **_kwargs: (
        worker.embed_texts(("crash",)) and PersonalLocalRetrievalResult("c" * 64, "g", "r", "space", "a" * 64, ())
    )
    with pytest.raises(RuntimeError):
        session.search("query")
    assert session.cancelled is True
    assert session._resident_mps_lock_fd is None
    with pytest.raises(ValueError, match="ACTUAL_PILOT_SESSION_CANCELLED"):
        session.search("query")
    assert calls == [1]


def test_personal_idle_worker_is_revoked_and_fresh_worker_starts_after_marker_removal(tmp_path, monkeypatch) -> None:
    from types import SimpleNamespace
    from vip_fvs.actual_pilot_search_transport import _terminate_worker_fail_closed
    from vip_fvs.personal_local_model_worker import PersonalLocalModelWorker

    marker = tmp_path / "stop"
    registered = SimpleNamespace(workers=[], register_worker=lambda item: registered.workers.append(item))
    first = PersonalLocalModelWorker(
        registered, SimpleNamespace(config_path="normal", config_sha256="unused"),
        _test_worker_target=_generated_idle_worker,
    )
    session = _personal_stop_session(
        tmp_path, monkeypatch, marker, loader=lambda: None,
        retriever=lambda *_a, **_k: None, worker_handles=registered.workers,
    )
    session._resident_mps_lock_fd = 123
    marker.write_text("stop", encoding="utf-8")
    deadline = __import__("time").monotonic() + 3
    while not session.cancelled and __import__("time").monotonic() < deadline:
        __import__("time").sleep(0.01)
    assert session.cancelled is True
    while first.handle.is_alive() and __import__("time").monotonic() < deadline:
        __import__("time").sleep(0.01)
    assert not first.handle.is_alive()
    assert session._resident_mps_lock_fd is None
    session.close()
    marker.unlink()
    fresh = PersonalLocalModelWorker(
        SimpleNamespace(workers=[], register_worker=lambda item: None),
        SimpleNamespace(config_path="normal", config_sha256="unused"),
        _test_worker_target=_generated_idle_worker,
    )
    assert _terminate_worker_fail_closed(fresh.handle, grace_seconds=0.5)


def test_personal_parent_session_shutdown_reaps_idle_worker(tmp_path, monkeypatch) -> None:
    from types import SimpleNamespace
    from vip_fvs.personal_local_model_worker import PersonalLocalModelWorker

    registered = SimpleNamespace(workers=[], register_worker=lambda item: registered.workers.append(item))
    worker = PersonalLocalModelWorker(
        registered, SimpleNamespace(config_path="normal", config_sha256="unused"),
        _test_worker_target=_generated_idle_worker,
    )
    session = _personal_stop_session(
        tmp_path, monkeypatch, tmp_path / "stop", loader=lambda: None,
        retriever=lambda *_a, **_k: None, worker_handles=registered.workers,
    )
    session._resident_mps_lock_fd = 123
    session.close()
    assert not worker.handle.is_alive()
    assert session._resident_mps_lock_fd is None


def test_personal_emergency_stop_inspection_failure_fails_closed(tmp_path, monkeypatch) -> None:
    from types import SimpleNamespace
    class BrokenMonitor:
        def check(self): raise ValueError("LOCAL_POLICY_EMERGENCY_STOP_INSPECTION_FAILED")
    marker = tmp_path / "unused"
    calls = []
    with pytest.raises(ValueError, match="LOCAL_POLICY_EMERGENCY_STOP_INSPECTION_FAILED"):
        _personal_stop_session(
            tmp_path, monkeypatch, marker, loader=lambda: calls.append(1) or SimpleNamespace(),
            retriever=lambda *_a, **_k: object(), monitor=BrokenMonitor(),
        )
    assert calls == []


def test_personal_runtime_resource_ceiling_fails_closed_and_unloads_model(tmp_path, monkeypatch) -> None:
    from types import SimpleNamespace
    from vip_fvs.personal_local_retrieval import PersonalLocalRetrievalResult
    marker = tmp_path / "policy" / "EMERGENCY_STOP"
    runtime = SimpleNamespace(closed=False)
    runtime.close = lambda: setattr(runtime, "closed", True)
    telemetry = lambda _count: SimpleNamespace(
        model_loads=1, video_inputs=0, image_inputs=0, is_test_double=False,
        terminal_stopped=False, elapsed_seconds=0.0, peak_rss_bytes=13 * 1024**3,
        mps_driver_bytes=0, temp_bytes=0,
    )
    result = PersonalLocalRetrievalResult("c" * 64, "g", "r", "space", "a" * 64, ())
    session = _personal_stop_session(
        tmp_path, monkeypatch, marker, loader=lambda: runtime,
        retriever=lambda *_a, **_k: result, telemetry_sampler=telemetry,
    )
    with pytest.raises(ValueError, match="PERSONAL_LOCAL_RESOURCE_CEILING_EXCEEDED"):
        session.search("query")
    assert runtime.closed is True
    assert session._loaded_text_runtime is None
    assert session._resident_mps_lock_fd is None
