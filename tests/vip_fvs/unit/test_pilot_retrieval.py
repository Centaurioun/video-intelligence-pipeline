from __future__ import annotations

import base64
import hashlib

import numpy as np
import pytest

from vip_fvs.local_semantic import SyntheticEG2Profile, resolve_synthetic_eg2_runtime
from vip_fvs.pilot_authority import IssuerStatus, PilotTrustSnapshot, SCHEMA_VERSION, SIGNATURE_DOMAIN_PREFIX, _RUN_BUDGETS, verify_pilot_authority
from vip_fvs.pilot_retrieval import authenticate_pilot_video_snapshot, retrieve_pilot_video_windows
from vip_fvs.source_authority.contracts import TrustAnchor, fingerprint_public_key
from vip_fvs.source_authority.signature_check import TrustStore
from gate0.canonical_json import canonical_bytes


_TEST_KEY = b"synthetic-test-key"
_NOW = "2026-12-10T12:00:00Z"


@pytest.fixture(autouse=True)
def isolate_process_budget_registry():
    _RUN_BUDGETS.clear()
    yield
    _RUN_BUDGETS.clear()


class _AcceptTestSignature:
    def verify(self, public_key, message, signature):
        assert public_key == _TEST_KEY
        assert message.startswith(SIGNATURE_DOMAIN_PREFIX)
        assert signature == b"synthetic-signature"
        return True


def _fixture(tmp_path):
    import importlib.util
    from pathlib import Path

    repo_root = Path(__file__).resolve().parents[3]
    helper_path = repo_root / "tests/vip_fvs/integration/test_video_reference_retrieval.py"
    spec = importlib.util.spec_from_file_location("r228_sealed_index_fixture", helper_path)
    helper = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(helper)
    fixture = helper._make_reference_fixture(tmp_path)
    query = "synthetic ballet turn"
    calls = []
    profile = fixture["profile"]
    runtime = resolve_synthetic_eg2_runtime(
        profile=profile,
        text_encoder=lambda texts: (calls.append(tuple(texts)) or
            np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(texts), 1))),
        video_encoder=lambda _windows: None,
    )
    identity = fixture["identity"]
    fingerprint = fingerprint_public_key(_TEST_KEY)
    payload = {
        "schema_version": SCHEMA_VERSION, "authority_id": "pilot-run-synthetic-01",
        "issuer_ref": "test-issuer", "issuer_fingerprint": fingerprint,
        "issued_at": "2026-12-10T11:00:00Z", "expires_at": "2026-12-10T13:00:00Z",
        "status_ref": "issuer-status-7", "operation": "EXPLORATORY_REAL_PILOT",
        "denied_operations": ["ORDINARY_ADMISSION", "PRODUCTION_USE", "EXPORT", "TRAINING"],
        "corpus": {"manifest_digest": "1" * 64, "asset_scope_digest": "2" * 64,
                   "rights_evidence_digest": "3" * 64, "group_split_digest": "4" * 64,
                   "source_sha256s": [identity.expected_coverage[0]["source_sha256"]]},
        "queries": {"manifest_digest": "5" * 64, "crosswalk_digest": "6" * 64,
                    "ordered_judgments_digest": "7" * 64, "ordered_pool_digest": "8" * 64,
                    "query_sha256": hashlib.sha256(query.encode("utf-8")).hexdigest()},
        "runtime": {"representation_pair_digest": "9" * 64, "model_inventory_digest": "a" * 64,
                    "processor_digest": "b" * 64, "tokenizer_inventory_digest": "c" * 64,
                    "lock_digest": "d" * 64, "package_set_digest": "e" * 64,
                    "code_identity_digest": "f" * 64},
        "index": {"point_generation_digest": "0" * 64,
                  "video_window_generation_digest": "1" * 64,
                  "schema_compatibility_digest": "2" * 64,
                  "video_window_generation_id": identity.video_generation_id,
                  "video_window_revision_id": identity.video_revision_id,
                  "video_space_id": identity.video_space_id,
                  "video_profile_fingerprint": profile.profile_fingerprint,
                  "admission_receipt_sha256": fixture["admission_digest"],
                  "window_fingerprints": [item["window_fingerprint"] for item in identity.expected_coverage]},
        "limits": {"max_queries": 3, "max_assets": 5, "max_runtime_seconds": 60},
        "handling": {"retention_until": "2026-12-11T00:00:00Z", "recipients": ["synthetic-test"]},
    }
    signature = base64.b64encode(b"synthetic-signature").decode("ascii")
    envelope = canonical_bytes({"algorithm": "ECDSA_P256_SHA256", "payload": payload, "signature": signature})
    trust = PilotTrustSnapshot(
        TrustStore({"test-issuer": TrustAnchor("test-issuer", fingerprint, _TEST_KEY)}, _AcceptTestSignature()),
        {"test-issuer": IssuerStatus("test-issuer", fingerprint, "issuer-status-7", "ACTIVE", _NOW)},
    )
    authority = verify_pilot_authority(
        envelope, expected_digest=hashlib.sha256(canonical_bytes(payload)).hexdigest(),
        trust_snapshot=trust, now=_NOW,
        expected_scope={key: payload[key] for key in ("corpus", "queries", "runtime", "index")},
    )
    authenticated = authenticate_pilot_video_snapshot(fixture["index_root"], authority)
    return authenticated, runtime, query, authority, calls


def test_pilot_retrieval_uses_exact_query_scope_and_shared_scorer_attribution(tmp_path, monkeypatch):
    import vip_fvs.video_retrieval as video_retrieval

    snapshot, runtime, query, authority, calls = _fixture(tmp_path)
    score_calls = []
    original = video_retrieval._score_video_window_snapshot

    def score(*args, **kwargs):
        score_calls.append((args, kwargs))
        return original(*args, **kwargs)

    monkeypatch.setattr(video_retrieval, "_score_video_window_snapshot", score)
    from vip_fvs import pilot_retrieval
    monkeypatch.setattr(pilot_retrieval, "_score_video_window_snapshot", score)

    result = retrieve_pilot_video_windows(snapshot, runtime, query, authority, authority_revalidator=lambda current: current)

    assert calls == [(query,)]
    assert len(score_calls) == 1
    assert result.run_id == authority.authority_id
    assert result.query_sha256 == authority.queries["query_sha256"]
    assert [hit.rank for hit in result.hits] == [1]
    assert [hit.vector_row_id for hit in result.hits] == [0]
    first = result.hits[0]
    assert (first.generation_id, first.revision_id, first.video_space_id) == (
        snapshot.snapshot.generation_id, snapshot.snapshot.revision_id, snapshot.snapshot.video_space_id,
    )
    assert first.source_sha256 == "a" * 64
    metadata = snapshot.snapshot.records[0].metadata
    assert (first.stream_index, first.start_pts, first.end_pts_exclusive) == (
        metadata["stream_index"], metadata["start_pts"], metadata["end_pts_exclusive"],
    )
    assert (first.timebase_num, first.timebase_den) == (metadata["timebase_num"], metadata["timebase_den"])


def test_pilot_retrieval_refuses_query_and_substituted_authority_before_encoding(tmp_path):
    snapshot, runtime, query, authority, calls = _fixture(tmp_path)

    before = authority.run_budget.snapshot()
    with pytest.raises(ValueError, match="PILOT_RETRIEVAL_QUERY_SCOPE_MISMATCH"):
        retrieve_pilot_video_windows(snapshot, runtime, query + " ", authority, authority_revalidator=lambda current: current)
    after = authority.run_budget.snapshot()
    assert after.query_invocations == before.query_invocations == 0
    assert after.refusal_count == before.refusal_count + 1
    assert after.refusal_reasons[-1] == "PILOT_RETRIEVAL_QUERY_SCOPE_MISMATCH"
    with pytest.raises(ValueError, match="PILOT_RETRIEVAL_AUTHENTICATED_SNAPSHOT_REQUIRED"):
        retrieve_pilot_video_windows(snapshot.snapshot, runtime, query, authority, authority_revalidator=lambda current: current)
    assert calls == []
    with pytest.raises(TypeError, match="reader-issued"):
        type(snapshot)(snapshot.snapshot, authority.digest, snapshot.admission_receipt_sha256)


def test_pilot_retrieval_rejects_unchecked_runtime_before_embedding(tmp_path):
    snapshot, runtime, query, authority, calls = _fixture(tmp_path)
    with pytest.raises(ValueError, match="PILOT_RETRIEVAL_SYNTHETIC_RUNTIME_REQUIRED"):
        retrieve_pilot_video_windows(snapshot, object(), query, authority, authority_revalidator=lambda current: current)
    assert calls == []


def test_pilot_retrieval_revalidates_authority_before_query_encoding(tmp_path):
    snapshot, runtime, query, authority, calls = _fixture(tmp_path)
    with pytest.raises(ValueError, match="PILOT_RETRIEVAL_AUTHORITY_NO_LONGER_VALID"):
        retrieve_pilot_video_windows(
            snapshot, runtime, query, authority,
            authority_revalidator=lambda _current: (_ for _ in ()).throw(ValueError("revoked")),
        )
    assert calls == []
    state = authority.run_budget.snapshot()
    assert state.terminal
    assert state.stop_reason == "AUTHORITY_REVALIDATION_FAILED"
    assert state.refusal_count == 1


def test_query_budget_reserves_before_encoding_and_never_refunds_failed_encoding(tmp_path):
    from dataclasses import replace

    snapshot, runtime, query, authority, calls = _fixture(tmp_path)
    failed_calls = []

    def fail_encoding(texts):
        failed_calls.append(tuple(texts))
        raise RuntimeError("synthetic encoder failure")

    with pytest.raises(RuntimeError, match="synthetic encoder failure"):
        retrieve_pilot_video_windows(
            snapshot, replace(runtime, text_encoder=fail_encoding), query, authority,
            authority_revalidator=lambda current: current,
        )
    assert failed_calls == [(query,)]
    assert authority.run_budget.snapshot().query_invocations == 1

    retrieve_pilot_video_windows(snapshot, runtime, query, authority,
                                 authority_revalidator=lambda current: current)
    retrieve_pilot_video_windows(snapshot, runtime, query, authority,
                                 authority_revalidator=lambda current: current)
    assert authority.run_budget.snapshot().query_invocations == 3
    assert authority.run_budget.snapshot().stop_reason == "MAX_QUERIES_EXCEEDED"
    prior_calls = list(calls)
    with pytest.raises(ValueError, match="PILOT_RUN_BUDGET_TERMINAL:MAX_QUERIES_EXCEEDED"):
        retrieve_pilot_video_windows(snapshot, runtime, query, authority,
                                     authority_revalidator=lambda current: current)
    assert calls == prior_calls


def test_runtime_expiry_during_encoding_latches_without_ranking_or_result(tmp_path, monkeypatch):
    from dataclasses import replace
    import vip_fvs.pilot_authority as authority_module
    import vip_fvs.pilot_retrieval as retrieval_module

    clock = [1_000_000]
    monkeypatch.setattr(authority_module.time, "monotonic_ns", lambda: clock[0])
    snapshot, runtime, query, authority, calls = _fixture(tmp_path)
    score_calls = []

    def score(*args, **kwargs):
        score_calls.append((args, kwargs))
        return ()

    monkeypatch.setattr(retrieval_module, "_score_video_window_snapshot", score)
    original_encoder = runtime.text_encoder

    def expire_during_encoding(texts):
        vectors = original_encoder(texts)
        clock[0] += 61_000_000_000
        return vectors

    with pytest.raises(ValueError, match="MAX_RUNTIME_SECONDS_EXCEEDED"):
        retrieve_pilot_video_windows(
            snapshot, replace(runtime, text_encoder=expire_during_encoding), query, authority,
            authority_revalidator=lambda current: current,
        )
    assert calls == [(query,)]
    assert score_calls == []
    state = authority.run_budget.snapshot()
    assert state.query_invocations == 1
    assert state.terminal
    assert state.stop_reason == "MAX_RUNTIME_SECONDS_EXCEEDED"
    assert state.refusal_count == 1


def test_pilot_retrieval_does_not_reopen_persistence_after_reader_capture(tmp_path, monkeypatch):
    snapshot, runtime, query, authority, _ = _fixture(tmp_path)
    import persistent_local_index.video_persistence as persistence

    def forbidden(*_args, **_kwargs):
        raise AssertionError("pilot retrieval must consume the supplied snapshot")

    monkeypatch.setattr(persistence, "read_admitted_video_revision", forbidden)
    result = retrieve_pilot_video_windows(snapshot, runtime, query, authority, authority_revalidator=lambda current: current, top_k=1)
    assert len(result.hits) == 1
