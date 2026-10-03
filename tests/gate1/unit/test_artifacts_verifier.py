import pytest

from gate1.artifacts import (
    ArtifactError,
    ARTIFACT_FILENAMES,
    frozen_protocol_digest,
    load_artifact_root,
    write_artifact_root,
)


def root_payload():
    return {
        name: ([{"record_id": "a"}] if name.endswith(".jsonl") else {})
        for name in ARTIFACT_FILENAMES
    }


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
