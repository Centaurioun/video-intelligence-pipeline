from __future__ import annotations

import pytest

from gate0.canonical_json import canonical_bytes


def test_aggregate_library_gate_requires_exact_session_issued_type_before_runtime_setup():
    from vip_fvs.eg2_model_loader import load_controlled_local_eg2_runtime

    with pytest.raises(ValueError, match="LIBRARY_SEARCH_GATE_INVALID"):
        load_controlled_local_eg2_runtime(
            model_root="/unavailable/model",
            model_revision="r1",
            weights_sha256="a" * 64,
            processor_digest="b" * 64,
            processor_observations_out=[],
            representation_version="p13-v1",
            personal_local_library_search_gate=object(),
        )


def test_aggregate_library_gate_cannot_be_combined_with_single_revision_or_precall_authority():
    from vip_fvs.eg2_model_loader import load_controlled_local_eg2_runtime
    from vip_fvs.personal_local_library_session import PersonalLocalLibrarySearchConstructionGate

    gate = object.__new__(PersonalLocalLibrarySearchConstructionGate)
    request = {
        "model_root": "/unavailable/model",
        "model_revision": "r1",
        "weights_sha256": "a" * 64,
        "processor_digest": "b" * 64,
        "processor_observations_out": [],
        "representation_version": "direct-modality-v2",
        "personal_local_library_search_gate": gate,
    }
    for name in ("personal_local_gate", "personal_local_search_gate", "precall_binding"):
        with pytest.raises(ValueError, match="AUTHORITY_COMBINATION_REFUSED"):
            load_controlled_local_eg2_runtime(**{**request, name: object()})
    for name in ("_before_physical_load", "_after_physical_load", "expected_binding_digest",
                 "expected_binding_values"):
        with pytest.raises(ValueError, match="OVERRIDE_REFUSED"):
            load_controlled_local_eg2_runtime(**{**request, name: object()})


def test_m2_issued_aggregate_gate_claims_existing_debit_before_physical_constructor(tmp_path):
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from test_personal_local_library_session import _authorization
    from vip_fvs.eg2_model_loader import load_controlled_local_eg2_runtime
    from vip_fvs.personal_local_library_search import (
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    direct_path = tmp_path / "direct-modality.json"
    direct_path.write_bytes(b"trusted local identity")
    value = _authorization(_root=tmp_path, _direct_path=direct_path,
                           query_budget=1, constructor_budget=1)
    value["runtime_identity"] = identity.runtime_identity
    value["query_implementation_sha256"] = current_personal_local_library_search_implementation_sha256()
    value["library_implementation_sha256"] = current_personal_local_library_implementation_sha256()
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session = initialize_new_authorized_library_session(
        trusted_local_preview=preview, stable_authorization_record=raw,
    )
    physical_entries = []

    class Torch:
        bfloat16 = object()

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    class Constructor:
        def __new__(cls, *_args, **_kwargs):
            physical_entries.append("entered")
            return None

    class Executor:
        def execute(self, lease):
            assert lease.construction_gate.debit_id == lease.query_id
            return load_controlled_local_eg2_runtime(
                model_root=model_root, model_revision=identity.model_revision,
                weights_sha256=identity.weights_sha256, processor_digest=identity.processor_digest,
                artifact_inventory_sha256=identity.model_inventory_sha256,
                representation_version="direct-modality-v2", direct_modality_identity=identity,
                expected_profile_fingerprints=tuple(profile.profile_fingerprint for profile in profiles),
                personal_local_library_search_gate=lease.construction_gate,
                processor_observations_out=[], model_entry_observations_out=[],
                _sentence_transformer_cls=Constructor, _torch_module=Torch(),
                _offline_override_for_test=True,
            )

    with pytest.raises(TypeError):
        session.execute_authorized_query("query", top_k=1, executor=Executor())
    assert physical_entries == ["entered"]
    events = [entry["event"] for entry in session.read_ledger_for_test()]
    assert events.count("RESERVED") == 1
    assert events.count("CONSTRUCTOR_CLAIMED") == 1
    assert events.count("CONSTRUCTOR_COMPLETED") == 1
    assert events.count("OUTCOME") == 1
