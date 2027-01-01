from __future__ import annotations

import hashlib
import inspect
from pathlib import Path
import sys
import types
from fractions import Fraction
from types import SimpleNamespace

import numpy as np
import pytest


@pytest.fixture(autouse=True)
def _synthetic_torch_for_generated_fixtures(monkeypatch):
    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(
        zeros=lambda shape: np.zeros(shape), ones=lambda shape: np.ones(shape)))


def _compatibility_values(profile, *, video_space: str | None = None) -> dict:
    space_id = video_space or profile.profile_fingerprint
    return {
        "video_space_id": space_id,
        "runtime_identity": profile.profile_fingerprint,
        "profile_fingerprint": profile.profile_fingerprint,
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": profile.model_identity,
        "processor_identity": profile.processor_identity,
        "encoder_contract": profile.encoder_contract_id,
        "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
        "semantic_space_id": space_id,
        "dimension": profile.dimension,
        "dtype": profile.dtype,
        "normalization_tolerance": profile.normalization_tolerance,
        "window_construction": {"id": profile.window_construction_id},
        "sampling_policy": {"id": profile.sampling_policy_id, "version": profile.sampling_policy_version},
        "preprocessing": {"id": profile.preprocessing_id},
        "stream_selection": {"id": profile.stream_selection_policy_id},
        "source_time_policy": {"id": profile.source_time_policy_id},
    }


def test_library_search_implementation_digest_is_stable_sha256():
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.personal_local_library_search import (
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )

    for digest in (current_personal_local_library_search_implementation_sha256(),
                   current_personal_local_library_implementation_sha256()):
        assert len(digest) == 64
        assert set(digest) <= set("0123456789abcdef")

    root = Path(__file__).resolve().parents[3]
    paths = (
        root / "src/vip_fvs/_implementation_sources.py",
        *sorted(root.glob("src/vip_fvs/_ordinary_v2_evidence_*.py")),
        *sorted(root.glob("experiments/persistent_local_index/_video_persistence_*.py")),
        root / "src/vip_fvs/personal_local_video.py",
        *sorted(root.glob("src/vip_fvs/_personal_local_video_*.py")),
        root / "src/vip_fvs/_eg2_artifact_io.py",
        root / "src/vip_fvs/_preview_auth_io.py",
        root / "src" / "vip_fvs" / "personal_local_library_search.py",
        root / "src" / "vip_fvs" / "eg2_model_loader.py",
        root / "src" / "vip_fvs" / "ordinary_v2_output_evidence.py",
        root / "src" / "vip_fvs" / "personal_local_library_artifacts.py",
        root / "src" / "vip_fvs" / "personal_local_library_session.py",
        root / "src" / "vip_fvs" / "personal_local_library_snapshot.py",
    )
    expected_records = [
        {"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        for path in paths
    ]
    assert current_personal_local_library_implementation_sha256() == hashlib.sha256(
        canonical_bytes(expected_records)
    ).hexdigest()


def test_global_tie_key_uses_occurrence_then_exact_source_native_coordinates():
    from vip_fvs.personal_local_library_search import PersonalLocalLibrarySearchHit, _tie_key

    def hit(occurrence, start, row):
        return PersonalLocalLibrarySearchHit(
            rank=0, score=0.5, generation_id="a" * 64, revision_id="revision",
            row_id=row, expected_ordinal=row, window_fingerprint=f"{row:064x}",
            occurrence_id=occurrence, source_revision_id="source-revision",
            source_sha256="b" * 64, stream_index=0, start_pts=start,
            end_pts_exclusive=start + 10, timebase_num=1, timebase_den=30,
            processor_receipt={}, policy={},
        )

    left = hit("occurrence-a", 90, 2)
    right = hit("occurrence-b", 30, 1)
    assert _tie_key(0.5, left) < _tie_key(0.5, right)
    assert _tie_key(0.50001, right) < _tie_key(0.5, left)
    assert Fraction(left.start_pts * left.timebase_num, left.timebase_den) == Fraction(3, 1)
    assert left.evidence_class == "MATCHED"
    assert left.binding_eligible is False


def test_library_snapshot_compatibility_is_checked_against_one_video_profile(tmp_path):
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchDenied,
        _validate_runtime_compatibility,
    )
    from vip_fvs.personal_local_library_snapshot import VideoWindowCompatibility

    _, _model_root, _identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    profile = profiles[1]
    compatibility_values = _compatibility_values(profile, video_space="semantic-video-space")
    snapshot = SimpleNamespace(compatibility=VideoWindowCompatibility.from_dict(compatibility_values))
    _validate_runtime_compatibility(snapshot, profile)
    with pytest.raises(PersonalLocalLibrarySearchDenied, match="INCOMPATIBLE"):
        altered = {**compatibility_values, "sampling_policy": {"id": "other", "version": 1}}
        _validate_runtime_compatibility(
            SimpleNamespace(compatibility=VideoWindowCompatibility.from_dict(altered)), profile,
        )


@pytest.mark.parametrize("historical_digest", [
    "2060a2f6b004dfd679f36e38fc056cda5655a40ef04dda213088c193f55c1833",
    "5b8119b7da79b8abf961bcb2d201bb4fd1802472681e7e6006c5a0e9b2cc0517",
])
def test_historical_session_query_commitments_fail_at_real_reopen_boundary(
    monkeypatch, tmp_path, historical_digest,
):
    import test_personal_local_search_session as session_contracts
    from vip_fvs.personal_local_search_session import (
        PersonalLocalSearchSessionAuthorization,
        PersonalLocalSearchSessionDenied,
        open_existing_authorized_session,
    )

    authorization, startup, completion_raw, state_root, identity_path, *_ = session_contracts._session_fixture(
        monkeypatch, tmp_path,
    )
    historical_value = dict(authorization._value)
    historical_value["query_implementation_sha256"] = historical_digest
    raw = session_contracts._canonical(historical_value)
    historical_authorization = PersonalLocalSearchSessionAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )

    with pytest.raises(PersonalLocalSearchSessionDenied, match="SESSION_QUERY_IMPLEMENTATION_MISMATCH"):
        open_existing_authorized_session(
            authorization=historical_authorization,
            startup=startup,
            startup_raw=startup.to_canonical_bytes(),
            completion_raw=completion_raw,
            state_root=state_root,
            direct_modality_identity_path=identity_path,
        )

    assert not (state_root / "personal-local-search-attempts" / "sessions").exists()


def test_obsolete_aggregate_library_commitment_fails_before_model_loader(tmp_path):
    from test_personal_local_library_session import _authorization
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchExecutor,
        current_personal_local_library_search_implementation_sha256,
    )
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchDenied,
        initialize_new_authorized_library_session,
    )

    direct_path = tmp_path / "direct-modality.json"
    direct_path.write_bytes(b"trusted local identity")
    value = _authorization(_root=tmp_path, _direct_path=direct_path)
    value["query_implementation_sha256"] = current_personal_local_library_search_implementation_sha256()
    value["library_implementation_sha256"] = (
        "3eddf8bc0a0930d43c6d2c59b727aeecad310ad7e1b9871658e716c8cdb3eccb"
    )
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session = initialize_new_authorized_library_session(
        trusted_local_preview=preview, stable_authorization_record=raw,
    )
    loader_calls = []
    executor = PersonalLocalLibrarySearchExecutor(
        state_root=tmp_path, runtime_loader=lambda **kwargs: loader_calls.append(kwargs),
        loader_request={},
    )

    with pytest.raises(PersonalLocalLibrarySearchDenied, match="LIBRARY_IMPLEMENTATION_COMMITMENT_MISMATCH"):
        session.execute_authorized_query("query", top_k=1, executor=executor)

    assert not loader_calls
    events = [entry["event"] for entry in session.read_ledger_for_test()]
    assert events.count("RESERVED") == 1
    assert events.count("CONSTRUCTOR_CLAIMED") == 0


def test_default_library_loader_request_binds_direct_modality_contract_without_construction(tmp_path):
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from vip_fvs.eg2_model_loader import load_controlled_local_eg2_runtime
    from vip_fvs.personal_local_library_search import PersonalLocalLibrarySearchExecutor

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    executor = PersonalLocalLibrarySearchExecutor(
        state_root=tmp_path,
        loader_request={
            "model_root": model_root,
            "model_revision": identity.model_revision,
            "weights_sha256": identity.weights_sha256,
            "processor_digest": identity.processor_digest,
            "direct_modality_identity": identity,
        },
    )
    assert executor._runtime_loader is load_controlled_local_eg2_runtime

    gate = object()
    request = executor._controlled_library_loader_request(gate)

    inspect.signature(load_controlled_local_eg2_runtime).bind(**request)
    assert request["personal_local_library_search_gate"] is gate
    assert request["representation_version"] == "direct-modality-v2"
    assert request["processor_observations_out"] == []
    assert request["model_entry_observations_out"] == []
    assert request["expected_profile_fingerprints"] == tuple(
        profile.profile_fingerprint for profile in profiles
    )
    assert request["artifact_inventory_sha256"] == identity.model_inventory_sha256
