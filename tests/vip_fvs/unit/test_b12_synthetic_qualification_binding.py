from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import contextvars
import hashlib
import json
from pathlib import Path
from threading import Barrier

import pytest

from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
from vip_fvs import eg2_model_loader
from vip_fvs.eg2_candidate_identity import (
    B12_SYNTHETIC_QUALIFICATION_BINDING_SCHEMA,
    B12SyntheticQualificationPrecallBinding,
    EG2CandidatePrecallBinding,
    LocalV2ServingPrecallBinding,
    OrdinaryV2BuildPrecallBinding,
    b12_synthetic_qualification_loader_scope,
    consume_b12_synthetic_qualification_claim,
    validate_b12_synthetic_qualification_binding,
)


def _canonical_authority_digest(obj: dict[str, object]) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _make_b12_fixture(tmp_path: Path, *, attempt_id: str = "b12-attempt-001", release_id: str = "b12-rel-001"):
    _record, model_root, identity, profiles, _window, _video_identity = _fixed_fake_runtime_inputs(tmp_path)
    authority_obj = {
        "schema_id": "vip07.b12-authority-binding.v1",
        "release_id": release_id,
        "attempt_id": attempt_id,
        "model_revision": identity.model_revision,
        "weights_sha256": identity.weights_sha256,
        "processor_digest": identity.processor_digest,
        "model_inventory_sha256": identity.model_inventory_sha256,
        "representation_version": "direct-modality-v2",
        "workload_id": "b12-synthetic-1text-2rgb",
        "real_media": False,
        "persistent_index": False,
        "network_egress": False,
    }
    authority_path = tmp_path / f"{attempt_id}-authority.json"
    authority_path.write_text(json.dumps(authority_obj, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    authority_digest = _canonical_authority_digest(authority_obj)

    marker_path = tmp_path / f"{attempt_id}.marker"
    payload = {
        "schema_id": B12_SYNTHETIC_QUALIFICATION_BINDING_SCHEMA,
        "release_id": release_id,
        "attempt_id": attempt_id,
        "authority_binding_sha256": authority_digest,
        "harness_sha256": "1" * 64,
        "model_revision": identity.model_revision,
        "weights_sha256": identity.weights_sha256,
        "processor_digest": identity.processor_digest,
        "model_inventory_sha256": identity.model_inventory_sha256,
        "representation_version": "direct-modality-v2",
        "point_profile_fingerprint": profiles[0].profile_fingerprint,
        "video_profile_fingerprint": profiles[1].profile_fingerprint,
        "workload_id": "b12-synthetic-1text-2rgb",
        "real_media": False,
        "persistent_index": False,
        "network_egress": False,
        "containment_profile_sha256": "2" * 64,
        "max_rss_bytes": 6 * 1024**3,
        "max_mps_bytes": 8 * 1024**3,
        "max_scratch_bytes": 64 * 1024**2,
        "deadline_seconds": 60,
        "attempt_marker_path": str(marker_path),
    }
    binding = validate_b12_synthetic_qualification_binding(payload)
    return {
        "model_root": model_root,
        "identity": identity,
        "profiles": profiles,
        "authority_obj": authority_obj,
        "authority_path": authority_path,
        "authority_digest": authority_digest,
        "marker_path": marker_path,
        "payload": payload,
        "binding": binding,
    }


def _make_mock_runtime(*, fail: bool = False):
    calls: list[dict[str, object]] = []
    created_models: list[object] = []

    class FakeModule:
        def __init__(self):
            self.modality_config = {
                "text": {"enabled": True},
                "image": {"enabled": True},
                "video": {"enabled": True},
                "message": {"enabled": True},
            }
            self.processor = object()
            self.auto_model = object()

    class FakeModel:
        def __init__(self):
            self.module = FakeModule()

        def __getitem__(self, index: int):
            assert index == 0
            return self.module

    class FakeSentenceTransformer:
        def __new__(cls, *args, **kwargs):
            calls.append({"args": args, "kwargs": kwargs})
            if fail:
                raise RuntimeError("synthetic constructor failure")
            model = FakeModel()
            created_models.append(model)
            return model

    class FakeTorch:
        bfloat16 = object()

    return calls, created_models, FakeSentenceTransformer, FakeTorch()


def _loader_kwargs(fx: dict[str, object], *, constructor, torch_module, **overrides) -> dict[str, object]:
    identity = fx["identity"]
    profiles = fx["profiles"]
    kwargs = {
        "model_root": fx["model_root"],
        "model_revision": identity.model_revision,
        "weights_sha256": identity.weights_sha256,
        "processor_digest": identity.processor_digest,
        "processor_observations_out": [],
        "artifact_inventory_sha256": identity.model_inventory_sha256,
        "representation_version": "direct-modality-v2",
        "direct_modality_identity": identity,
        "expected_profile_fingerprints": tuple(p.profile_fingerprint for p in profiles),
        "b12_qualification_binding": fx["binding"],
        "model_entry_observations_out": [],
        "_sentence_transformer_cls": constructor,
        "_torch_module": torch_module,
        "_offline_override_for_test": True,
    }
    kwargs.update(overrides)
    return kwargs


def test_valid_b12_synthetic_qualification_constructs_once_and_strips_message(tmp_path):
    fx = _make_b12_fixture(tmp_path)
    calls, created_models, constructor, torch_module = _make_mock_runtime()

    with b12_synthetic_qualification_loader_scope(
        binding=fx["binding"],
        authority_binding_path=fx["authority_path"],
        expected_trusted_binding_sha256=fx["authority_digest"],
        release_payload={"release_id": fx["binding"].release_id, "attempt_id": fx["binding"].attempt_id, "revoked": False},
    ):
        point_rt, video_rt = eg2_model_loader.load_controlled_local_eg2_runtime(
            **_loader_kwargs(fx, constructor=constructor, torch_module=torch_module),
        )

    assert len(calls) == 1
    assert len(created_models) == 1
    assert "message" not in created_models[0][0].modality_config
    assert set(created_models[0][0].modality_config) == {"text", "image", "video"}
    assert point_rt.profile.representation_kind == "POINT"
    assert video_rt.profile.representation_kind == "VIDEO_WINDOW"
    assert point_rt.profile.profile_fingerprint == fx["profiles"][0].profile_fingerprint
    assert video_rt.profile.profile_fingerprint == fx["profiles"][1].profile_fingerprint
    assert fx["marker_path"].is_file()
    marker_record = json.loads(fx["marker_path"].read_text(encoding="utf-8"))
    assert marker_record["attempt_id"] == fx["binding"].attempt_id
    assert marker_record["authority_binding_sha256"] == fx["authority_digest"]


def test_missing_authority_or_missing_sealed_scope_fails_before_constructor(tmp_path):
    fx = _make_b12_fixture(tmp_path)
    calls, _, constructor, torch_module = _make_mock_runtime()

    # Missing all authority routes
    with pytest.raises(ValueError, match="EG2_PRECALL_BINDING_REQUIRED"):
        eg2_model_loader.load_controlled_local_eg2_runtime(
            **_loader_kwargs(fx, constructor=constructor, torch_module=torch_module, b12_qualification_binding=None),
        )
    assert calls == []

    # B12 binding supplied without sealed scope
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_AUTHORITY_UNAVAILABLE"):
        eg2_model_loader.load_controlled_local_eg2_runtime(
            **_loader_kwargs(fx, constructor=constructor, torch_module=torch_module),
        )
    assert calls == []
    assert not fx["marker_path"].exists()


def test_self_issued_binding_and_mismatched_or_self_selected_digest_rejected(tmp_path):
    fx = _make_b12_fixture(tmp_path)
    calls, _, constructor, torch_module = _make_mock_runtime()

    # Self-selected digest that does not match externally anchored authority file
    fake_digest = "f" * 64
    forged_binding = validate_b12_synthetic_qualification_binding({
        **fx["payload"],
        "authority_binding_sha256": fake_digest,
    })
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_AUTHORITY_DIGEST_MISMATCH"):
        with b12_synthetic_qualification_loader_scope(
            binding=forged_binding,
            authority_binding_path=fx["authority_path"],
            expected_trusted_binding_sha256=fake_digest,
        ):
            eg2_model_loader.load_controlled_local_eg2_runtime(
                **_loader_kwargs(
                    fx, constructor=constructor, torch_module=torch_module,
                    b12_qualification_binding=forged_binding,
                ),
            )
    assert calls == []

    # Mismatched expected_trusted_binding_sha256 vs binding.authority_binding_sha256
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_AUTHORITY_DIGEST_MISMATCH"):
        with b12_synthetic_qualification_loader_scope(
            binding=fx["binding"],
            authority_binding_path=fx["authority_path"],
            expected_trusted_binding_sha256="e" * 64,
        ):
            pass

    # Symlink authority_binding_path rejected (O_NOFOLLOW)
    symlink_path = tmp_path / "authority-symlink.json"
    symlink_path.symlink_to(fx["authority_path"])
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_AUTHORITY_FILE_UNAVAILABLE"):
        with b12_synthetic_qualification_loader_scope(
            binding=fx["binding"],
            authority_binding_path=symlink_path,
            expected_trusted_binding_sha256=fx["authority_digest"],
        ):
            pass

    # Authority file disagrees on release_id even if digest matches that tampered file
    bad_auth = {**fx["authority_obj"], "release_id": "other-release"}
    bad_auth_path = tmp_path / "bad-auth.json"
    bad_auth_path.write_text(json.dumps(bad_auth, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    bad_auth_digest = _canonical_authority_digest(bad_auth)
    binding_with_bad_auth = validate_b12_synthetic_qualification_binding({
        **fx["payload"],
        "authority_binding_sha256": bad_auth_digest,
    })
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_AUTHORITY_FIELD_MISMATCH:RELEASE_ID"):
        with b12_synthetic_qualification_loader_scope(
            binding=binding_with_bad_auth,
            authority_binding_path=bad_auth_path,
            expected_trusted_binding_sha256=bad_auth_digest,
        ):
            pass

    # Revoked or mismatched release_payload rejected
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_RELEASE_MISMATCH"):
        with b12_synthetic_qualification_loader_scope(
            binding=fx["binding"],
            authority_binding_path=fx["authority_path"],
            expected_trusted_binding_sha256=fx["authority_digest"],
            release_payload={"release_id": "wrong-release"},
        ):
            pass
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_RELEASE_REVOKED"):
        with b12_synthetic_qualification_loader_scope(
            binding=fx["binding"],
            authority_binding_path=fx["authority_path"],
            expected_trusted_binding_sha256=fx["authority_digest"],
            release_payload={"release_id": fx["binding"].release_id, "revoked": True},
        ):
            pass
    assert calls == []


def test_closed_schema_rejects_unknown_missing_duplicate_and_malformed_fields(tmp_path):
    fx = _make_b12_fixture(tmp_path)
    base = fx["payload"]

    # Missing field
    for field in ("release_id", "attempt_id", "authority_binding_sha256", "workload_id", "attempt_marker_path"):
        incomplete = dict(base)
        del incomplete[field]
        with pytest.raises(ValueError, match="MISSING_FIELDS"):
            validate_b12_synthetic_qualification_binding(incomplete)

    # Unknown / serving / BUILD / exploratory / production fields
    for forbidden_key in (
        "operational_execution",
        "exploratory_execution",
        "build_scope",
        "reservation_root",
        "operational_scope",
        "source_id",
        "extra_field",
    ):
        with pytest.raises(ValueError, match="UNKNOWN_FIELDS"):
            validate_b12_synthetic_qualification_binding({**base, forbidden_key: "x"})

    # Duplicate keys in JSON
    raw_json = json.dumps(base)
    dup_json = raw_json[:-1] + ',"release_id":"dup"}'
    with pytest.raises(ValueError, match="DUPLICATE_KEY"):
        validate_b12_synthetic_qualification_binding(dup_json)

    # Non-finite JSON
    nonfinite_json = json.dumps({**base, "deadline_seconds": 1}).replace('"deadline_seconds": 1', '"deadline_seconds": NaN')
    with pytest.raises(ValueError, match="NONFINITE"):
        validate_b12_synthetic_qualification_binding(nonfinite_json)

    # Malformed digests, ceilings, and marker paths
    malformed_cases = [
        {"schema_id": "vip07.other.v1"},
        {"authority_binding_sha256": "not-a-digest"},
        {"harness_sha256": "A" * 64},  # uppercase hex rejected
        {"containment_profile_sha256": "1" * 63},
        {"max_rss_bytes": 0},
        {"max_rss_bytes": True},
        {"max_mps_bytes": -10},
        {"max_scratch_bytes": 1.5},
        {"deadline_seconds": 0},
        {"deadline_seconds": True},
        {"deadline_seconds": float("inf")},
        {"attempt_marker_path": "relative/path.marker"},
        {"attempt_marker_path": "/"},
        {"attempt_marker_path": "/tmp/../escape.marker"},
        {"release_id": "   "},
        {"workload_id": "real-video-workload"},
    ]
    for patch in malformed_cases:
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_BINDING_INVALID"):
            validate_b12_synthetic_qualification_binding({**base, **patch})

    # Subclass rejected by exact-type dispatch
    class SubBinding(B12SyntheticQualificationPrecallBinding):
        pass

    sub = SubBinding(**base)
    calls, _, constructor, torch_module = _make_mock_runtime()
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_BINDING_INVALID:TYPE"):
        eg2_model_loader.load_controlled_local_eg2_runtime(
            **_loader_kwargs(fx, constructor=constructor, torch_module=torch_module, b12_qualification_binding=sub),
        )
    assert calls == []


def test_forbidden_flags_p13_and_mixed_authority_routes_rejected(tmp_path):
    fx = _make_b12_fixture(tmp_path)
    base = fx["payload"]
    calls, _, constructor, torch_module = _make_mock_runtime()

    # real_media=True, persistent_index=True, network_egress=True, p13-v1 in binding
    for patch, expected_err in (
        ({"real_media": True}, "REAL_MEDIA_FORBIDDEN"),
        ({"persistent_index": True}, "PERSISTENT_INDEX_FORBIDDEN"),
        ({"network_egress": True}, "NETWORK_EGRESS_FORBIDDEN"),
        ({"representation_version": "p13-v1"}, "REPRESENTATION_VERSION"),
    ):
        with pytest.raises(ValueError, match=expected_err):
            validate_b12_synthetic_qualification_binding({**base, **patch})

    # representation_version="p13-v1" at loader boundary
    with b12_synthetic_qualification_loader_scope(
        binding=fx["binding"],
        authority_binding_path=fx["authority_path"],
        expected_trusted_binding_sha256=fx["authority_digest"],
    ):
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_REQUIRES_DIRECT_MODALITY_V2"):
            eg2_model_loader.load_controlled_local_eg2_runtime(
                **_loader_kwargs(
                    fx, constructor=constructor, torch_module=torch_module,
                    representation_version="p13-v1",
                ),
            )

    # Simultaneous use with ANY of the other 6 authority routes rejected
    dummy_precall = object.__new__(EG2CandidatePrecallBinding)
    dummy_serving = object.__new__(LocalV2ServingPrecallBinding)
    dummy_build = object.__new__(OrdinaryV2BuildPrecallBinding)
    for mixed_override in (
        {"precall_binding": dummy_precall},
        {"precall_binding": dummy_serving},
        {"precall_binding": dummy_build},
        {"personal_local_gate": object()},
        {"personal_local_search_gate": object()},
        {"personal_local_library_search_gate": object()},
    ):
        with b12_synthetic_qualification_loader_scope(
            binding=fx["binding"],
            authority_binding_path=fx["authority_path"],
            expected_trusted_binding_sha256=fx["authority_digest"],
        ):
            with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_AUTHORITY_COMBINATION_REFUSED"):
                eg2_model_loader.load_controlled_local_eg2_runtime(
                    **_loader_kwargs(fx, constructor=constructor, torch_module=torch_module, **mixed_override),
                )

    # Passing B12 binding via precall_binding= is rejected
    with b12_synthetic_qualification_loader_scope(
        binding=fx["binding"],
        authority_binding_path=fx["authority_path"],
        expected_trusted_binding_sha256=fx["authority_digest"],
    ):
        with pytest.raises(ValueError, match="EG2_PRECALL_BINDING_REQUIRED"):
            eg2_model_loader.load_controlled_local_eg2_runtime(
                **_loader_kwargs(
                    fx, constructor=constructor, torch_module=torch_module,
                    b12_qualification_binding=None, precall_binding=fx["binding"],
                ),
            )

    assert calls == []


def test_wrong_runtime_or_profile_fingerprint_rejected_before_constructor(tmp_path):
    fx = _make_b12_fixture(tmp_path)
    calls, _, constructor, torch_module = _make_mock_runtime()

    mismatches = [
        {"model_revision": "wrong-rev"},
        {"weights_sha256": "9" * 64},
        {"processor_digest": "8" * 64},
        {"artifact_inventory_sha256": "7" * 64},
        {"artifact_inventory_sha256": None},
    ]
    with b12_synthetic_qualification_loader_scope(
        binding=fx["binding"],
        authority_binding_path=fx["authority_path"],
        expected_trusted_binding_sha256=fx["authority_digest"],
    ):
        for override in mismatches:
            with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_RUNTIME_MISMATCH"):
                eg2_model_loader.load_controlled_local_eg2_runtime(
                    **_loader_kwargs(fx, constructor=constructor, torch_module=torch_module, **override),
                )
        # Wrong expected_profile_fingerprints
        with pytest.raises(ValueError, match="EG2_DIRECT_MODALITY_PROFILE_BINDING_MISMATCH"):
            eg2_model_loader.load_controlled_local_eg2_runtime(
                **_loader_kwargs(
                    fx, constructor=constructor, torch_module=torch_module,
                    expected_profile_fingerprints=("a" * 64, "b" * 64),
                ),
            )

    # Binding with wrong point/video profile fingerprint vs actual profiles
    wrong_fp_binding = validate_b12_synthetic_qualification_binding({
        **fx["payload"],
        "point_profile_fingerprint": "c" * 64,
    })
    with b12_synthetic_qualification_loader_scope(
        binding=wrong_fp_binding,
        authority_binding_path=fx["authority_path"],
        expected_trusted_binding_sha256=fx["authority_digest"],
    ):
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_RUNTIME_MISMATCH"):
            eg2_model_loader.load_controlled_local_eg2_runtime(
                **_loader_kwargs(
                    fx, constructor=constructor, torch_module=torch_module,
                    b12_qualification_binding=wrong_fp_binding,
                ),
            )
    assert calls == []


def test_repeated_and_copied_context_claims_rejected(tmp_path):
    fx = _make_b12_fixture(tmp_path, attempt_id="b12-attempt-ctx")
    calls, _, constructor, torch_module = _make_mock_runtime()

    with b12_synthetic_qualification_loader_scope(
        binding=fx["binding"],
        authority_binding_path=fx["authority_path"],
        expected_trusted_binding_sha256=fx["authority_digest"],
    ):
        copied_ctx = contextvars.copy_context()
        # First call succeeds
        eg2_model_loader.load_controlled_local_eg2_runtime(
            **_loader_kwargs(fx, constructor=constructor, torch_module=torch_module),
        )
        # Second call in same scope fails
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ALREADY_CLAIMED"):
            eg2_model_loader.load_controlled_local_eg2_runtime(
                **_loader_kwargs(fx, constructor=constructor, torch_module=torch_module),
            )
        # Claim inside copied context also fails
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ALREADY_CLAIMED"):
            copied_ctx.run(
                eg2_model_loader.load_controlled_local_eg2_runtime,
                **_loader_kwargs(fx, constructor=constructor, torch_module=torch_module),
            )

    assert len(calls) == 1


def test_concurrent_threaded_claims_allow_at_most_one_constructor(tmp_path):
    fx = _make_b12_fixture(tmp_path, attempt_id="b12-attempt-threads")
    calls, _, constructor, torch_module = _make_mock_runtime()
    barrier = Barrier(4)

    with b12_synthetic_qualification_loader_scope(
        binding=fx["binding"],
        authority_binding_path=fx["authority_path"],
        expected_trusted_binding_sha256=fx["authority_digest"],
    ):
        contexts = [contextvars.copy_context() for _ in range(4)]

        def worker(ctx: contextvars.Context):
            barrier.wait()
            try:
                return ctx.run(
                    eg2_model_loader.load_controlled_local_eg2_runtime,
                    **_loader_kwargs(fx, constructor=constructor, torch_module=torch_module),
                )
            except ValueError as exc:
                return exc

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(worker, contexts))

    successes = [r for r in results if isinstance(r, tuple)]
    failures = [r for r in results if isinstance(r, ValueError)]
    assert len(successes) == 1
    assert len(failures) == 3
    assert len(calls) == 1


def test_constructor_exception_does_not_restore_authority(tmp_path):
    fx = _make_b12_fixture(tmp_path, attempt_id="b12-attempt-fail")
    calls, _, failing_constructor, torch_module = _make_mock_runtime(fail=True)

    with b12_synthetic_qualification_loader_scope(
        binding=fx["binding"],
        authority_binding_path=fx["authority_path"],
        expected_trusted_binding_sha256=fx["authority_digest"],
    ):
        with pytest.raises(RuntimeError, match="synthetic constructor failure"):
            eg2_model_loader.load_controlled_local_eg2_runtime(
                **_loader_kwargs(fx, constructor=failing_constructor, torch_module=torch_module),
            )
        assert len(calls) == 1
        assert fx["marker_path"].is_file()

        # Second call in same scope fails BEFORE constructor
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ALREADY_CLAIMED"):
            eg2_model_loader.load_controlled_local_eg2_runtime(
                **_loader_kwargs(fx, constructor=failing_constructor, torch_module=torch_module),
            )
        assert len(calls) == 1

    # Even a fresh scope (simulating restart/cross-process) fails BEFORE constructor
    with b12_synthetic_qualification_loader_scope(
        binding=fx["binding"],
        authority_binding_path=fx["authority_path"],
        expected_trusted_binding_sha256=fx["authority_digest"],
    ):
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ATTEMPT_ALREADY_CLAIMED"):
            eg2_model_loader.load_controlled_local_eg2_runtime(
                **_loader_kwargs(fx, constructor=failing_constructor, torch_module=torch_module),
            )
    assert len(calls) == 1


def test_cross_process_replay_with_preexisting_marker_fails_before_constructor(tmp_path):
    fx = _make_b12_fixture(tmp_path, attempt_id="b12-attempt-replay")
    calls, _, constructor, torch_module = _make_mock_runtime()
    fx["marker_path"].write_text('{"prior":"process"}', encoding="utf-8")

    with b12_synthetic_qualification_loader_scope(
        binding=fx["binding"],
        authority_binding_path=fx["authority_path"],
        expected_trusted_binding_sha256=fx["authority_digest"],
    ):
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ATTEMPT_ALREADY_CLAIMED"):
            eg2_model_loader.load_controlled_local_eg2_runtime(
                **_loader_kwargs(fx, constructor=constructor, torch_module=torch_module),
            )
        # Direct consume also fails atomically via O_CREAT | O_EXCL
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ATTEMPT_ALREADY_CLAIMED"):
            consume_b12_synthetic_qualification_claim(
                fx["binding"],
                expected_model_revision=fx["identity"].model_revision,
                expected_weights_sha256=fx["identity"].weights_sha256,
                expected_processor_digest=fx["identity"].processor_digest,
                expected_inventory_sha256=fx["identity"].model_inventory_sha256,
                expected_point_fingerprint=fx["profiles"][0].profile_fingerprint,
                expected_video_fingerprint=fx["profiles"][1].profile_fingerprint,
            )

    assert calls == []


def test_nested_b12_scope_rejected(tmp_path):
    fx = _make_b12_fixture(tmp_path, attempt_id="b12-attempt-nested")
    with b12_synthetic_qualification_loader_scope(
        binding=fx["binding"],
        authority_binding_path=fx["authority_path"],
        expected_trusted_binding_sha256=fx["authority_digest"],
    ):
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_SCOPE_NESTED"):
            with b12_synthetic_qualification_loader_scope(
                binding=fx["binding"],
                authority_binding_path=fx["authority_path"],
                expected_trusted_binding_sha256=fx["authority_digest"],
            ):
                pass
