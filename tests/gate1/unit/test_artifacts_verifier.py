import pytest

from gate1.artifacts import (
    ArtifactError,
    ARTIFACT_FILENAMES,
    embedding_record_from_payload,
    embedding_record_payload,
    frozen_protocol_digest,
    load_artifact_root,
    write_artifact_root,
)
from gate1.contracts.types import BenchmarkEnvelope, EmbeddingPayload, EmbeddingRecord


def root_payload():
    return {
        name: ([{"record_id": "a"}] if name.endswith(".jsonl") else {})
        for name in ARTIFACT_FILENAMES
    }


def test_embedding_record_round_trips_all_current_d01_envelope_fields():
    record = EmbeddingRecord(
        envelope=BenchmarkEnvelope(
            record_id="r1", comparison_id="cmp1", run_id="run1", attempt_id="a1",
            arm_id="arm1", input_refs=("input1",), consumed_coverage={"consumed": 1},
            raw_response_artifact_ref=None, absence_reason=None, requested_model="local",
            resolved_backend="NOT_OBSERVED", config_digest="a" * 64,
            policy_decision_id="policy1", request_ref="request1",
            judgment_version_refs=("judgment-v1",),
            resource_observations={"cpu_time_ms": "NOT_OBSERVED"},
            validity_ref="validity1", outcome_ref="outcome1", provider_status="SUCCESS",
            per_item_errors=(), wall_time_ms=12.5,
        ),
        payload=EmbeddingPayload(
            space_id="space1", representation_id="repr1", query_id="q1",
            candidate_id=None, kind="query", vector=(0.25, 0.75), failure_reason=None,
        ),
    )

    payload = embedding_record_payload(record)
    assert payload["envelope"]["request_ref"] == "request1"
    assert payload["envelope"]["judgment_version_refs"] == ["judgment-v1"]
    assert payload["envelope"]["resource_observations"] == {"cpu_time_ms": "NOT_OBSERVED"}
    assert payload["envelope"]["validity_ref"] == "validity1"
    assert payload["envelope"]["outcome_ref"] == "outcome1"
    assert embedding_record_from_payload(payload) == record


def test_writer_emits_canonical_json_and_jsonl_with_exact_ten_file_closure(tmp_path):
    write_artifact_root(tmp_path, root_payload())
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(ARTIFACT_FILENAMES)
    assert (tmp_path / "comparison_contract.json").read_bytes() == b"{}\n"
    assert (tmp_path / "capability_descriptors.jsonl").read_bytes() == b'{"record_id":"a"}\n'
    assert load_artifact_root(tmp_path) == root_payload()


def test_loader_rejects_noncanonical_or_unsorted_jsonl(tmp_path):
    write_artifact_root(tmp_path, root_payload())
    (tmp_path / "capability_descriptors.jsonl").write_text(
        '{"record_id":"z"}\n{"record_id":"a"}\n', encoding="utf-8"
    )
    with pytest.raises(ArtifactError, match="canonical|ordered"):
        load_artifact_root(tmp_path)


def test_writer_refuses_missing_or_extra_artifacts(tmp_path):
    payload = root_payload()
    payload.pop("synthetic_receipt.json")
    with pytest.raises(ArtifactError, match="exactly"):
        write_artifact_root(tmp_path, payload)
    payload = root_payload()
    payload["unexpected.json"] = {}
    with pytest.raises(ArtifactError, match="exactly"):
        write_artifact_root(tmp_path, payload)


def test_loader_refuses_hidden_and_directory_entries(tmp_path):
    write_artifact_root(tmp_path, root_payload())
    (tmp_path / ".hidden").write_text("", encoding="utf-8")
    with pytest.raises(ArtifactError, match="closure"):
        load_artifact_root(tmp_path)


def test_frozen_protocol_binds_current_d01_ranking_input_declarations():
    contract = {"tie_rule": "candidate_id", "retry_policy": "none", "resource_budget": {}}
    run = {
        "source_partitions": {"development": ["d"], "evaluation": ["e"]},
        "candidate_production_inputs": [
            {"kind": "query", "input_id": "q1"},
            {"kind": "candidate", "input_id": "c1"},
        ],
        "synthetic_fault": "NONE",
    }
    original = frozen_protocol_digest(contract, [], [], run)
    mutated = {**run, "candidate_production_inputs": [*run["candidate_production_inputs"],
                                                        {"kind": "query", "input_id": "q2"}]}
    assert original != frozen_protocol_digest(contract, [], [], mutated)
