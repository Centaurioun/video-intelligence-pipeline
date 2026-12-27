from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
from types import MappingProxyType, SimpleNamespace

import numpy as np
import pytest

from persistent_local_index import video_persistence as vp
from persistent_local_index.video_persistence import (
    AdmissionDecision,
    AdmissionTrustExpectation,
    AdmittedVideoRevisionSnapshot,
    MappedVideoVectorSequence,
    VideoBuildSpec,
    _ADMITTED_VIDEO_SNAPSHOT_SEAL,
    _authenticated_snapshot_digest,
    _domain_sha,
    append_video_window,
    begin_video_finalization,
    build_video_identity,
    canonical_json_bytes,
    open_video_revision,
    publish_video_admission,
    resume_video_finalization,
    temporal_binding_sha256,
    video_revision_paths,
)
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ProcessorReceipt,
    ordered_video_window_fingerprint,
)
from vip_fvs.local_semantic import (
    CheckedRealEG2Runtime,
    SyntheticEG2Profile,
    resolve_synthetic_eg2_runtime,
)
from vip_fvs import video_retrieval, video_serving
from vip_fvs.video_serving import VideoServingSessionCache


def _open_fd_count() -> int:
    return len(os.listdir("/proc/self/fd"))


def _make_cache_profile() -> SyntheticEG2Profile:
    return SyntheticEG2Profile(
        profile_id="vip07-session-cache-synthetic-v1",
        model_identity="vip07-session-cache-model-v1",
        processor_identity="vip07-session-cache-processor-v1",
        encoder_contract_id="vip07-session-cache-encoder-v1",
        preprocessing_id="vip07-session-cache-preprocess-v1",
        dimension=16,
        normalization_tolerance=1e-6,
        runtime_identity="vip07-session-cache-runtime-v1",
    )


def _make_space_and_policy(profile: SyntheticEG2Profile) -> tuple[dict[str, object], dict[str, object]]:
    space = {
        "schema_id": "vip07.video-space.v1", "representation_kind": "VIDEO_WINDOW",
        "model_identity": profile.model_identity, "processor_identity": profile.processor_identity,
        "encoder_contract_id": profile.encoder_contract_id, "d01_fingerprint": profile.d01_fingerprint,
        "dimension": profile.dimension, "dtype": "<f4", "normalization_tolerance": profile.normalization_tolerance,
    }
    policy = {
        "schema_id": "vip07.video-policy.v1", "window_construction_id": profile.window_construction_id,
        "sampling_policy_id": profile.sampling_policy_id, "sampling_policy_version": profile.sampling_policy_version,
        "preprocessing_id": profile.preprocessing_id, "stream_selection_policy_id": profile.stream_selection_policy_id,
        "source_time_policy_id": profile.source_time_policy_id,
    }
    return space, policy


def _make_single_window_spec(
    profile: SyntheticEG2Profile, revision_id: str, seed_tag: str,
) -> tuple[VideoBuildSpec, OrderedVideoWindow, ProcessorReceipt]:
    source_sha = hashlib.sha256(f"source-{seed_tag}".encode("ascii")).hexdigest()
    frame_digest = hashlib.sha256(f"frame-{seed_tag}".encode("ascii")).hexdigest()
    frame = OrderedVideoFrame("frame-0", 0, frame_digest, None)
    window = OrderedVideoWindow(
        source_sha256=source_sha, stream_index=0, start_pts=0, end_pts_exclusive=2,
        timebase_num=1, timebase_den=30, construction_id=profile.window_construction_id,
        sampling_policy_id=profile.sampling_policy_id,
        sampling_policy_version=profile.sampling_policy_version, frames=(frame,),
    )
    fp = ordered_video_window_fingerprint(window)
    binding = {
        "occurrence_id": "synthetic-occurrence-0",
        "source_revision_id": "synthetic-source-revision-0",
        "authorization_ref": "synthetic-authorization-0",
        "temporal_binding_sha256": temporal_binding_sha256(
            window_fingerprint=fp, occurrence_id="synthetic-occurrence-0",
            source_revision_id="synthetic-source-revision-0", source_sha256=source_sha,
            authorization_ref="synthetic-authorization-0", stream_index=0,
            start_pts=0, end_pts_exclusive=2, timebase_num=1, timebase_den=30,
        ),
    }
    coverage = ({
        "expected_ordinal": 0, "window_fingerprint": fp, "source_sha256": source_sha,
        "stream_index": 0, "start_pts": 0, "end_pts_exclusive": 2, "timebase_num": 1, "timebase_den": 30,
        "construction_id": profile.window_construction_id,
        "sampling_policy_id": profile.sampling_policy_id,
        "sampling_policy_version": profile.sampling_policy_version, "occurrence_bindings": (binding,),
    },)
    inventory = ({
        "inventory_ordinal": 0, "occurrence_id": "synthetic-occurrence-0",
        "source_revision_id": "synthetic-source-revision-0", "source_sha256": source_sha,
        "authorization_ref": "synthetic-authorization-0",
    },)
    space, policy = _make_space_and_policy(profile)
    spec = VideoBuildSpec(
        space=space, policy=policy, runtime_identity=profile.profile_fingerprint,
        declared_inventory=inventory, expected_coverage=coverage,
        revision_id=revision_id, qualification_mode="SYNTHETIC",
    )
    receipt = ProcessorReceipt(fp, ("frame-0",), (frame_digest,), 1, None, "preflight", None, None)
    return spec, window, receipt


def _persist_admitted_archive(index_root: Path, *, revision_id: str, seed_tag: str = "a"):
    profile = _make_cache_profile()
    spec, window, receipt = _make_single_window_spec(profile, revision_id, seed_tag)
    identity = build_video_identity(spec)
    paths = video_revision_paths(index_root, identity.video_generation_id, identity.video_revision_id)
    vec = np.zeros(profile.dimension, dtype=np.float32)
    vec[0] = 1.0
    with open_video_revision(paths, identity, create=True) as store:
        append_video_window(store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"], vec)
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    admission = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": identity.video_generation_id, "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": _domain_sha(b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00", canonical_json_bytes(seal)),
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE", "decision": "ADMITTED", "trusted_authorization_ref": "session-cache-trust",
    }
    trust = AdmissionTrustExpectation(
        identity.video_generation_id, identity.video_revision_id,
        _domain_sha(b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\x00", canonical_json_bytes(admission)),
        expected_qualification_mode="SYNTHETIC",
    )
    publish_video_admission(paths, seal, AdmissionDecision("ADMITTED", "session-cache-trust"), trust)
    runtime = resolve_synthetic_eg2_runtime(
        profile=profile, text_encoder=lambda texts: np.tile(vec[None, :], (len(texts), 1)),
        video_encoder=lambda _windows: None,
    )
    return profile, identity, paths, trust, runtime


def _search_cached(target: tuple, runtime, query: str, cache: VideoServingSessionCache):
    index_root, identity, trust = target
    with video_serving.use_video_serving_session_cache(cache):
        return video_serving.search_admitted_video(
            index_root=index_root,
            generation_id=identity.video_generation_id,
            revision_id=identity.video_revision_id,
            admission_receipt_sha256=trust.admission_receipt_sha256,
            runtime=runtime,
            query=query,
        )


def test_session_cache_reuses_snapshot_on_warm_queries_and_evicts_lru_with_cleanup(tmp_path: Path, monkeypatch):
    cache = VideoServingSessionCache(max_entries=2)
    load_calls: list[tuple[str, str]] = []
    loaded_snapshots: list[AdmittedVideoRevisionSnapshot] = []
    real_reader = video_retrieval.read_admitted_video_revision

    def counting_reader(paths, trust):
        load_calls.append((trust.video_generation_id, trust.video_revision_id))
        snap = real_reader(paths, trust)
        loaded_snapshots.append(snap)
        return snap

    monkeypatch.setattr(video_retrieval, "read_admitted_video_revision", counting_reader)
    _, id_a, paths_a, trust_a, runtime = _persist_admitted_archive(
        tmp_path / "idx-a", revision_id="11111111-1111-4111-8111-111111111111", seed_tag="a",
    )
    _, id_b, _, trust_b, _ = _persist_admitted_archive(
        tmp_path / "idx-b", revision_id="22222222-2222-4222-8222-222222222222", seed_tag="b",
    )
    _, id_c, _, trust_c, _ = _persist_admitted_archive(
        tmp_path / "idx-c", revision_id="33333333-3333-4333-8333-333333333333", seed_tag="c",
    )
    target_a = (tmp_path / "idx-a", id_a, trust_a)
    res1 = _search_cached(target_a, runtime, "first query", cache)
    res2 = _search_cached(target_a, runtime, "second query", cache)
    assert len(load_calls) == 1 and len(cache) == 1
    assert res1["hits"][0]["score"] == res2["hits"][0]["score"] == 1.0
    assert loaded_snapshots[0].vectors.closed is False

    _search_cached((tmp_path / "idx-b", id_b, trust_b), runtime, "query b", cache)
    _search_cached((tmp_path / "idx-c", id_c, trust_c), runtime, "query c", cache)
    assert len(load_calls) == 3 and len(cache) == 2 and loaded_snapshots[0].vectors.closed is True

    orig_vec = paths_a.vectors.read_bytes()
    paths_a.vectors.write_bytes(bytes([orig_vec[0] ^ 0xFF]) + orig_vec[1:])
    with pytest.raises(ValueError, match="VIDEO_SEALED_PAYLOAD_DIGEST_MISMATCH"):
        _search_cached(target_a, runtime, "query tampered a", cache)
    assert len(load_calls) == 4
    cache.close()
    assert len(cache) == 0 and all(snap.vectors.closed for snap in loaded_snapshots)


def test_session_cache_never_caches_failed_or_tampered_snapshots(tmp_path: Path):
    cache = VideoServingSessionCache(max_entries=2)
    _, id_a, paths_a, trust_a, runtime = _persist_admitted_archive(
        tmp_path / "idx-tamper", revision_id="44444444-4444-4444-8444-444444444444", seed_tag="t",
    )
    raw = paths_a.vectors.read_bytes()
    paths_a.vectors.write_bytes(bytes([raw[0] ^ 0x01]) + raw[1:])
    fds_before = _open_fd_count()
    with pytest.raises(ValueError, match="VIDEO_SEALED_PAYLOAD_DIGEST_MISMATCH"):
        _search_cached((tmp_path / "idx-tamper", id_a, trust_a), runtime, "tampered", cache)
    assert len(cache) == 0
    assert _open_fd_count() == fds_before


def _build_v2_commitment(index_root: Path, gen_id: str, rev_id: str):
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionCommitmentV1

    return OrdinaryV2AdmissionCommitmentV1.from_mapping({
        "owner_manifest_sha256": "1" * 64, "source_id": "src-1", "source_revision": "rev-1",
        "source_rights_grant_sha256": "2" * 64, "source_rights_issuer_ref": "issuer-rights",
        "source_rights_issuer_fingerprint": "3" * 64, "source_rights_trust_config_sha256": "4" * 64,
        "source_rights_trust_status_sha256": "5" * 64, "output_attestation_sha256": "6" * 64,
        "output_issuer_ref": "issuer-output", "output_issuer_fingerprint": "7" * 64,
        "output_trust_config_sha256": "8" * 64, "output_trust_status_sha256": "9" * 64,
        "representation_version": "direct-modality-v2", "effective_modality_config_sha256": "a" * 64,
        "profile_fingerprint": "b" * 64, "model_revision": "model-rev-1",
        "model_inventory_sha256": "c" * 64, "weights_sha256": "d" * 64, "processor_digest": "e" * 64,
        "runtime_lock_sha256": "f" * 64, "package_set_sha256": "0" * 64,
        "index_root_id": str(index_root.resolve()), "generation_id": gen_id, "revision_id": rev_id,
        "vector_inventory_sha256": "1" * 64, "admission_receipt_sha256": "2" * 64,
    })


def _build_v2_snapshot(gen_id: str, rev_id: str) -> AdmittedVideoRevisionSnapshot:
    vec_bytes = np.asarray([1.0, 0.0], dtype="<f4").tobytes()
    cached_vectors = MappedVideoVectorSequence(row_count=1, dimension=2, inline_buffer=vec_bytes)
    base_snapshot = AdmittedVideoRevisionSnapshot(
        generation_id=gen_id, revision_id=rev_id, video_space_id="space-v2", runtime_identity="b" * 64,
        space=MappingProxyType({"dimension": 2, "dtype": "<f4"}), policy=MappingProxyType({}),
        records=(), vectors=cached_vectors, seal=MappingProxyType({"logical_records_sha256": "3" * 64}),
        artifact_commitments=MappingProxyType({
            "manifest": "4" * 64, "database": "5" * 64, "vectors": "1" * 64,
            "seal": "6" * 64, "admission": "2" * 64,
        }),
        _seal=_ADMITTED_VIDEO_SNAPSHOT_SEAL,
    )
    return replace(base_snapshot, authentication_sha256=_authenticated_snapshot_digest(base_snapshot))


def _make_v2_proof_fakes():
    from vip_fvs.ordinary_v2_admission import VerifiedOrdinaryV2OutputEvidence, VerifiedSourceRights

    fake_rights = object.__new__(VerifiedSourceRights)
    object.__setattr__(fake_rights, "envelope_bytes", b"rights")
    object.__setattr__(fake_rights, "test_only", False)
    fake_output = object.__new__(VerifiedOrdinaryV2OutputEvidence)
    object.__setattr__(fake_output, "envelope_bytes", b"output")
    object.__setattr__(fake_output, "test_only", False)
    fake_runtime = object.__new__(CheckedRealEG2Runtime)
    object.__setattr__(fake_runtime, "profile", SimpleNamespace(representation_kind="VIDEO_WINDOW"))
    return fake_rights, fake_output, fake_runtime


def _make_v2_rights_verifier(fake_rights, valid_until: datetime, log: list):
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionDenied

    def _verify(*_a, now_utc, **_kw):
        log.append(now_utc)
        if now_utc >= valid_until:
            raise OrdinaryV2AdmissionDenied("proof trust/status snapshot expired")
        return fake_rights

    return _verify


def _make_v2_output_verifier(fake_output, valid_until: datetime):
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionDenied

    def _verify(*_a, now_utc, **_kw):
        if now_utc >= valid_until:
            raise OrdinaryV2AdmissionDenied("proof trust/status snapshot expired")
        return fake_output

    return _verify


def _make_v2_disk_reader(fake_snapshot, log: list):
    def _read(*_a, **_kw):
        log.append(1)
        return fake_snapshot, SimpleNamespace(kind="cap")

    return _read


def _make_v2_cap_issuer(fake_snapshot, log: list):
    def _issue(snapshot, **_kw):
        assert snapshot is fake_snapshot
        log.append(1)
        return SimpleNamespace(kind="cap-reissued")

    return _issue


def _stub_v2_search(**kwargs):
    from vip_fvs.video_retrieval import VideoWindowSearchResult

    snapshot = kwargs["snapshot"]
    return VideoWindowSearchResult(
        query=kwargs["query"], generation_id=snapshot.generation_id, revision_id=snapshot.revision_id,
        video_space_id=snapshot.video_space_id, profile_fingerprint="b" * 64, hits=(),
    )


def _install_v2_stubs(monkeypatch, fake_snapshot, proofs, valid_until: datetime) -> dict[str, list]:
    from vip_fvs import ordinary_v2_admission as v2_adm

    fake_rights, fake_output = proofs
    counters: dict[str, list] = {"proofs": [], "disk_reads": [], "capabilities": []}
    monkeypatch.setattr("vip_fvs.local_semantic.is_controlled_real_runtime", lambda _rt: True)
    monkeypatch.setattr(v2_adm, "verify_ordinary_v2_source_rights", _make_v2_rights_verifier(fake_rights, valid_until, counters["proofs"]))
    monkeypatch.setattr(v2_adm, "verify_ordinary_v2_output_attestation", _make_v2_output_verifier(fake_output, valid_until))
    monkeypatch.setattr(v2_adm, "require_ordinary_v2_commitment_matches_proofs", lambda *_: None)
    monkeypatch.setattr(v2_adm, "issue_ordinary_v2_admission_capability", _make_v2_cap_issuer(fake_snapshot, counters["capabilities"]))
    monkeypatch.setattr(vp, "read_admitted_ordinary_v2_video_revision", _make_v2_disk_reader(fake_snapshot, counters["disk_reads"]))
    monkeypatch.setattr(video_retrieval, "search_admitted_ordinary_v2_video_snapshot", _stub_v2_search)
    return counters


def test_ordinary_v2_serving_reuses_cached_snapshot_and_revalidates_proofs_per_query(tmp_path: Path, monkeypatch):
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionDenied

    index_root = tmp_path / "v2-index"
    index_root.mkdir()
    gen_id, rev_id = "a" * 64, "55555555-5555-4555-8555-555555555555"
    paths = video_revision_paths(index_root, gen_id, rev_id)
    commitment = _build_v2_commitment(index_root, gen_id, rev_id)
    fake_rights, fake_output, fake_runtime = _make_v2_proof_fakes()
    fake_snapshot = _build_v2_snapshot(gen_id, rev_id)
    valid_until = datetime(2026, 12, 31, tzinfo=timezone.utc)
    counters = _install_v2_stubs(monkeypatch, fake_snapshot, (fake_rights, fake_output), valid_until)
    cache = VideoServingSessionCache(max_entries=2)
    kwargs = dict(
        paths=paths, commitment=commitment, source_rights=fake_rights, output_evidence=fake_output,
        source_rights_trust=object(), output_trust=object(), source_rights_expected_scope=object(),
        output_expected_scope=object(), runtime=fake_runtime, query="dancer", top_k=5,
    )
    with video_serving.use_video_serving_session_cache(cache):
        res1 = video_serving.search_admitted_ordinary_v2_video(**kwargs, now_utc=datetime(2026, 12, 26, tzinfo=timezone.utc))
        assert res1["generation_id"] == gen_id and len(counters["disk_reads"]) == 1
        assert len(counters["proofs"]) == 1 and len(counters["capabilities"]) == 0

        res2 = video_serving.search_admitted_ordinary_v2_video(**kwargs, now_utc=datetime(2026, 12, 27, tzinfo=timezone.utc))
        assert res2["generation_id"] == gen_id and len(counters["disk_reads"]) == 1
        assert len(counters["proofs"]) == 2 and len(counters["capabilities"]) == 1

        with pytest.raises(OrdinaryV2AdmissionDenied, match="expired"):
            video_serving.search_admitted_ordinary_v2_video(**kwargs, now_utc=datetime(2027, 1, 1, tzinfo=timezone.utc))
    assert len(counters["proofs"]) == 3 and len(counters["disk_reads"]) == 1
    cache.close()
    assert fake_snapshot.vectors.closed is True
