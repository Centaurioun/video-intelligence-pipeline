from __future__ import annotations

import copy
import json
import subprocess
from collections.abc import Mapping
from pathlib import Path

import pytest

from test_remaining_work_convergence import evidence, matrix_fixture as source_matrix_fixture
from test_remaining_work_convergence import seal


ROOT_TASK_IDS = ["H3-A07", "H3-B05", "H3-C05", "H3-D05", "H3-E05", "H3-F03"]


@pytest.fixture(scope="session")
def matrix_fixture(tmp_path_factory):
    fixture = source_matrix_fixture.__wrapped__(tmp_path_factory)
    fixture["path"] = fixture["repo"].parent / "matrix.json"
    subprocess.run(
        ["git", "-C", str(fixture["repo"]), "branch", "synthetic-target", fixture["base_sha"]],
        check=True,
        capture_output=True,
        text=True,
    )
    return fixture


def write_matrix(matrix_fixture, document=None, *, raw_bytes=None):
    target = matrix_fixture["document"] if document is None else document
    data = seal(target) if raw_bytes is None else raw_bytes
    matrix_fixture["path"].write_bytes(data)
    return data


def requested_binding(document):
    selection_refs = {
        json.dumps(ref, sort_keys=True, separators=(",", ":")): ref
        for ref in document["candidates"][0]["evidence_refs"]
        if ref["locator"]["path"].endswith("selection-manifest.json")
    }
    assert len(selection_refs) == 1
    return {
        "$binding": {
            "matrix_digest": document["matrix_digest"],
            "selection_manifest_ref": copy.deepcopy(next(iter(selection_refs.values()))),
            "root_task_ids": list(document["root_task_ids"]),
            "integration_order_constraints": copy.deepcopy(document["integration_order"]["constraints"]),
            "requested_actions": [],
        },
        **{
            candidate["task_id"]: {
                "candidate_sha": candidate["candidate_sha"],
                "tree_sha": candidate["tree_sha"],
                "candidate_generation": candidate["candidate_generation"],
            }
            for candidate in document["candidates"]
        },
    }


def thaw(value):
    if isinstance(value, Mapping):
        return {key: thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [thaw(item) for item in value]
    return value


def call_validator(matrix_fixture, monkeypatch, requested=None):
    from scripts import remaining_work_convergence_consumer as consumer

    calls = []
    monkeypatch.setattr(consumer, "_apply_integration", lambda *args, **kwargs: calls.append(args), raising=False)
    binding = requested_binding(matrix_fixture["document"]) if requested is None else requested
    result = consumer.validate_g02_candidate_binding(
        matrix_fixture["path"], binding, matrix_fixture["repo"]
    )
    return result, calls


def assert_rejected_without_mutation(matrix_fixture, monkeypatch, *, requested=None, document=None, raw_bytes=None):
    from scripts.remaining_work_convergence import ConvergenceMatrixError
    from scripts import remaining_work_convergence_consumer as consumer

    if document is not None or raw_bytes is not None:
        write_matrix(matrix_fixture, document, raw_bytes=raw_bytes)
    calls = []
    monkeypatch.setattr(consumer, "_apply_integration", lambda *args, **kwargs: calls.append(args), raising=False)
    binding = requested_binding(matrix_fixture["document"]) if requested is None else requested
    with pytest.raises((ConvergenceMatrixError, FileNotFoundError, ValueError)):
        consumer.validate_g02_candidate_binding(matrix_fixture["path"], binding, matrix_fixture["repo"])
    assert calls == []


def test_valid_exact_six_root_binding_returns_only_verified_consumption_data(matrix_fixture, monkeypatch):
    from scripts.remaining_work_convergence_consumer import CandidateIdentity

    write_matrix(matrix_fixture)
    validated, calls = call_validator(matrix_fixture, monkeypatch)

    assert calls == []
    assert validated.matrix_digest == matrix_fixture["document"]["matrix_digest"]
    assert dict(validated.selection_manifest_ref) == requested_binding(matrix_fixture["document"])["$binding"]["selection_manifest_ref"]
    assert validated.root_task_ids == tuple(ROOT_TASK_IDS)
    assert validated.candidates == tuple(
        CandidateIdentity(candidate["task_id"], candidate["candidate_sha"], candidate["tree_sha"], candidate["candidate_generation"])
        for candidate in matrix_fixture["document"]["candidates"]
    )
    assert validated.allowed_mechanical_actions == ()
    assert thaw(validated.integration_order_constraints) == matrix_fixture["document"]["integration_order"]["constraints"]
    assert not hasattr(validated, "apply")

    with pytest.raises(AttributeError):
        validated.matrix_digest = "changed"
    with pytest.raises(TypeError):
        validated.root_task_ids[0] = "changed"
    with pytest.raises(AttributeError):
        validated.candidates[0].candidate_sha = "changed"
    with pytest.raises(TypeError):
        validated.integration_order_constraints[0]["constraint_id"] = "changed"
    with pytest.raises(TypeError):
        validated.integration_order_constraints[0]["evidence_refs"][0]["sha256"] = "changed"


def test_verified_mechanical_action_is_exposed_as_immutable_licensed_data(matrix_fixture, monkeypatch):
    write_matrix(matrix_fixture)
    document = copy.deepcopy(matrix_fixture["document"])
    evidence_ref = matrix_fixture["task_refs"][ROOT_TASK_IDS[0]]["receipt"]
    action = {
        "action_id": "copy-recorded-file",
        "operation": "copy an exact recorded path",
        "paths": ["src/shared.py"],
        "input_refs": [evidence_ref],
        "expected_output_digests": [{"path": "src/shared.py", "sha256": "a" * 64}],
        "supporting_evidence_refs": [evidence_ref],
    }
    document["adjudications"][0]["allowed_mechanical_action"] = action
    write_matrix(matrix_fixture, document)
    binding = requested_binding(document)
    binding["$binding"]["requested_actions"] = [
        {"adjudication_id": "adjudication-00", "subject_task_ids": ROOT_TASK_IDS[:2], "action_id": "copy-recorded-file"}
    ]

    validated, calls = call_validator(matrix_fixture, monkeypatch, binding)

    assert calls == []
    assert len(validated.allowed_mechanical_actions) == 1
    licensed = validated.allowed_mechanical_actions[0]
    assert licensed["scope"] == "adjudication"
    assert licensed["action"]["action_id"] == "copy-recorded-file"
    with pytest.raises(TypeError):
        licensed["action"]["operation"] = "changed"
    with pytest.raises(TypeError):
        licensed["action"]["paths"][0] = "other.py"
    with pytest.raises(AttributeError):
        licensed._items = ()
    with pytest.raises(AttributeError):
        licensed._data = {}

    binding["$binding"]["requested_actions"][0]["subject_task_ids"] = ROOT_TASK_IDS[1:3]
    assert_rejected_without_mutation(matrix_fixture, monkeypatch, requested=binding)


def test_different_matrix_digest_fails_before_mutation(matrix_fixture, monkeypatch):
    write_matrix(matrix_fixture)
    binding = requested_binding(matrix_fixture["document"])
    binding["$binding"]["matrix_digest"] = "f" * 64
    assert_rejected_without_mutation(matrix_fixture, monkeypatch, requested=binding)


def test_different_selection_manifest_ref_fails_before_mutation(matrix_fixture, monkeypatch):
    from scripts.remaining_work_convergence import ConvergenceMatrixError
    from scripts import remaining_work_convergence_consumer as consumer

    write_matrix(matrix_fixture)
    binding = requested_binding(matrix_fixture["document"])
    binding["$binding"]["selection_manifest_ref"]["sha256"] = "f" * 64
    calls = []
    monkeypatch.setattr(consumer, "_apply_integration", lambda *args, **kwargs: calls.append(args), raising=False)
    with pytest.raises(ConvergenceMatrixError) as caught:
        consumer.validate_g02_candidate_binding(matrix_fixture["path"], binding, matrix_fixture["repo"])
    assert caught.value.code == "SELECTION_MANIFEST_MISMATCH", str(caught.value)
    assert calls == []


def test_same_matrix_with_substituted_valid_selection_manifest_fails(matrix_fixture, monkeypatch):
    from scripts import remaining_work_convergence_consumer as consumer
    from scripts.remaining_work_convergence import ConvergenceMatrixError

    write_matrix(matrix_fixture)
    binding = requested_binding(matrix_fixture["document"])
    from test_remaining_work_convergence import evidence

    original_ref = binding["$binding"]["selection_manifest_ref"]
    raw = subprocess.run(
        ["git", "-C", str(matrix_fixture["repo"]), "cat-file", "blob", original_ref["locator"]["object_id"]],
        check=True,
        capture_output=True,
    ).stdout
    alternate = json.loads(raw.decode("utf-8"))
    alternate["created_by"] = "different-valid-selection"
    alternate_ref, _ = evidence(
        matrix_fixture["repo"],
        "evidence/alternate-selection-manifest.json",
        alternate,
        "alternate but valid selection identity",
    )
    binding["$binding"]["selection_manifest_ref"] = alternate_ref
    with pytest.raises(ConvergenceMatrixError) as caught:
        consumer.validate_g02_candidate_binding(matrix_fixture["path"], binding, matrix_fixture["repo"])
    assert caught.value.code == "SELECTION_MANIFEST_MISMATCH"


@pytest.mark.parametrize("mutation", ["missing", "unknown"])
def test_request_selection_binding_is_closed(matrix_fixture, monkeypatch, mutation):
    from scripts import remaining_work_convergence_consumer as consumer
    from scripts.remaining_work_convergence import ConvergenceMatrixError

    write_matrix(matrix_fixture)
    binding = requested_binding(matrix_fixture["document"])
    if mutation == "missing":
        del binding["$binding"]["selection_manifest_ref"]
    else:
        binding["$binding"]["selection_manifest_sha256"] = "f" * 64
    calls = []
    monkeypatch.setattr(consumer, "_apply_integration", lambda *args, **kwargs: calls.append(args), raising=False)
    with pytest.raises(ConvergenceMatrixError) as caught:
        consumer.validate_g02_candidate_binding(matrix_fixture["path"], binding, matrix_fixture["repo"])
    assert caught.value.code == "REQUEST_BINDING_INVALID"
    assert calls == []


def test_approved_target_movement_fails_before_mutation(matrix_fixture, monkeypatch):
    from scripts.remaining_work_convergence import ConvergenceMatrixError
    from scripts import remaining_work_convergence_consumer as consumer

    write_matrix(matrix_fixture)
    moved = subprocess.run(
        ["git", "-C", str(matrix_fixture["repo"]), "commit-tree", matrix_fixture["document"]["candidates"][0]["tree_sha"], "-p", matrix_fixture["base_sha"]],
        input="synthetic target movement\n",
        text=True,
        check=True,
        capture_output=True,
    ).stdout.strip()
    subprocess.run(
        ["git", "-C", str(matrix_fixture["repo"]), "update-ref", "refs/heads/synthetic-target", moved],
        check=True,
        capture_output=True,
    )
    calls = []
    monkeypatch.setattr(consumer, "_apply_integration", lambda *args, **kwargs: calls.append(args), raising=False)
    with pytest.raises(ConvergenceMatrixError) as caught:
        consumer.validate_g02_candidate_binding(
            matrix_fixture["path"], requested_binding(matrix_fixture["document"]), matrix_fixture["repo"]
        )
    assert caught.value.code == "APPROVED_TARGET_MOVED", str(caught.value)
    assert calls == []


def test_different_root_commit_sha_fails_before_mutation(matrix_fixture, monkeypatch):
    write_matrix(matrix_fixture)
    binding = requested_binding(matrix_fixture["document"])
    binding[ROOT_TASK_IDS[0]]["candidate_sha"] = "f" * 40
    assert_rejected_without_mutation(matrix_fixture, monkeypatch, requested=binding)


def test_different_tree_sha_fails_before_mutation(matrix_fixture, monkeypatch):
    write_matrix(matrix_fixture)
    binding = requested_binding(matrix_fixture["document"])
    binding[ROOT_TASK_IDS[0]]["tree_sha"] = "e" * 40
    assert_rejected_without_mutation(matrix_fixture, monkeypatch, requested=binding)


def test_reordered_root_vector_fails_even_when_membership_matches(matrix_fixture, monkeypatch):
    write_matrix(matrix_fixture)
    binding = requested_binding(matrix_fixture["document"])
    binding["$binding"]["root_task_ids"] = list(reversed(ROOT_TASK_IDS))
    assert_rejected_without_mutation(matrix_fixture, monkeypatch, requested=binding)


def test_newer_candidate_generation_with_same_task_id_fails(matrix_fixture, monkeypatch):
    write_matrix(matrix_fixture)
    binding = requested_binding(matrix_fixture["document"])
    binding[ROOT_TASK_IDS[0]]["candidate_generation"] = "generation-H3-A07-002"
    assert_rejected_without_mutation(matrix_fixture, monkeypatch, requested=binding)


def test_matrix_generation_substitution_without_matching_selection_is_refused(matrix_fixture, monkeypatch):
    from scripts.remaining_work_convergence import ConvergenceMatrixError
    from scripts import remaining_work_convergence_consumer as consumer

    document = copy.deepcopy(matrix_fixture["document"])
    candidate = document["candidates"][0]
    generation = "generation-H3-A07-002"

    def read_json(ref):
        blob = ref["locator"]["object_id"]
        data = subprocess.run(
            ["git", "-C", str(matrix_fixture["repo"]), "cat-file", "blob", blob],
            check=True,
            capture_output=True,
        ).stdout
        return json.loads(data.decode("utf-8"))

    review = read_json(candidate["feature_review"]["ref"])
    review["candidate_generation"] = generation
    review_ref, _ = evidence(
        matrix_fixture["repo"],
        "evidence/H3-A07/feature-review-generation-002.json",
        review,
        "alternate candidate generation review",
    )
    candidate["candidate_generation"] = generation
    candidate["feature_review"]["ref"] = review_ref
    candidate["feature_review"]["sha256"] = review_ref["sha256"]

    stale_base = read_json(candidate["stale_base"]["evidence_ref"])
    stale_base["candidate_generation"] = generation
    stale_ref, _ = evidence(
        matrix_fixture["repo"],
        "evidence/H3-A07/generation-002/stale-base.json",
        stale_base,
        "alternate candidate generation stale-base evidence",
    )
    candidate["stale_base"]["evidence_ref"] = stale_ref

    for collection, identifier, filename in (
        ("problems", "problem_id", "problem.json"),
        ("deltas", "delta_id", "delta.json"),
    ):
        item = candidate[collection][0]
        artifact = read_json(item["ref"])
        artifact["candidate_generation"] = generation
        updated_ref, _ = evidence(
            matrix_fixture["repo"],
            f"evidence/H3-A07/generation-002/{filename}",
            artifact,
            f"alternate candidate generation {identifier}",
        )
        item["ref"] = updated_ref
        item["sha256"] = updated_ref["sha256"]

    receipt = read_json(candidate["evidence_refs"][0])
    receipt["candidate_generation"] = generation
    receipt["problems"] = candidate["problems"]
    receipt["deltas"] = candidate["deltas"]
    receipt_ref, _ = evidence(
        matrix_fixture["repo"],
        "evidence/H3-A07/generation-002/terminal-receipt.json",
        receipt,
        "alternate candidate generation receipt",
    )
    candidate["evidence_refs"] = [
        ref for ref in candidate["evidence_refs"]
        if ref["locator"]["path"].rsplit("/", 1)[-1] != "terminal-receipt.json"
    ] + [receipt_ref]

    raw = seal(document)
    matrix_fixture["path"].write_bytes(raw)

    binding = requested_binding(document)
    calls = []
    monkeypatch.setattr(consumer, "_apply_integration", lambda *args, **kwargs: calls.append(args), raising=False)
    with pytest.raises(ConvergenceMatrixError) as caught:
        consumer.validate_g02_candidate_binding(matrix_fixture["path"], binding, matrix_fixture["repo"])
    assert caught.value.code == "CANDIDATE_GENERATION_MISMATCH"
    assert calls == []


def test_changed_candidate_git_object_fails_even_when_tree_is_equivalent(matrix_fixture, monkeypatch):
    write_matrix(matrix_fixture)
    candidate = matrix_fixture["document"]["candidates"][0]
    alternate_commit = subprocess.run(
        ["git", "-C", str(matrix_fixture["repo"]), "commit-tree", candidate["tree_sha"], "-p", candidate["base_sha"]],
        input="synthetic equivalent tree, different commit\n",
        text=True,
        check=True,
        capture_output=True,
    ).stdout.strip()
    assert alternate_commit != candidate["candidate_sha"]
    binding = requested_binding(matrix_fixture["document"])
    binding[ROOT_TASK_IDS[0]]["candidate_sha"] = alternate_commit
    assert_rejected_without_mutation(matrix_fixture, monkeypatch, requested=binding)


def test_missing_matrix_fails_before_mutation(matrix_fixture, monkeypatch):
    matrix_fixture["path"].unlink(missing_ok=True)
    assert not matrix_fixture["path"].exists()
    assert_rejected_without_mutation(matrix_fixture, monkeypatch)


@pytest.mark.parametrize("raw", [b"{", b"[]", b"\xff"], ids=["truncated-json", "wrong-top-level-type", "invalid-utf8"])
def test_malformed_matrix_fails_before_mutation(matrix_fixture, monkeypatch, raw):
    matrix_fixture["path"].write_bytes(raw)
    assert_rejected_without_mutation(matrix_fixture, monkeypatch)


def test_noncanonical_matrix_fails_before_mutation(matrix_fixture, monkeypatch):
    document = copy.deepcopy(matrix_fixture["document"])
    raw = json.dumps(document, indent=2).encode("utf-8")
    assert_rejected_without_mutation(matrix_fixture, monkeypatch, raw_bytes=raw)


def test_unlicensed_mechanical_action_fails_before_mutation(matrix_fixture, monkeypatch):
    write_matrix(matrix_fixture)
    binding = requested_binding(matrix_fixture["document"])
    binding["$binding"]["requested_actions"] = [
        {"adjudication_id": "adjudication-00", "subject_task_ids": ROOT_TASK_IDS[:2], "action_id": "unlicensed"}
    ]
    assert_rejected_without_mutation(matrix_fixture, monkeypatch, requested=binding)


def test_requested_action_outside_adjudication_scope_fails_before_mutation(matrix_fixture, monkeypatch):
    write_matrix(matrix_fixture)
    binding = requested_binding(matrix_fixture["document"])
    binding["$binding"]["requested_actions"] = [
        {"adjudication_id": "missing-adjudication", "subject_task_ids": ROOT_TASK_IDS[:2], "action_id": "synthetic"}
    ]
    assert_rejected_without_mutation(matrix_fixture, monkeypatch, requested=binding)


def test_changed_integration_order_constraints_are_not_consumed(matrix_fixture, monkeypatch):
    write_matrix(matrix_fixture)
    binding = requested_binding(matrix_fixture["document"])
    binding["$binding"]["integration_order_constraints"] = []
    assert_rejected_without_mutation(matrix_fixture, monkeypatch, requested=binding)


@pytest.mark.parametrize("broken", ["digest", "root_order", "tree", "candidate_commit"])
def test_changed_or_invalid_matrix_binding_fails_before_mutation(matrix_fixture, monkeypatch, broken):
    document = copy.deepcopy(matrix_fixture["document"])
    if broken == "digest":
        document["matrix_digest"] = "f" * 64
    elif broken == "root_order":
        document["root_task_ids"].reverse()
    elif broken == "tree":
        document["candidates"][0]["tree_sha"] = "e" * 40
    else:
        document["candidates"][0]["candidate_sha"] = "f" * 40
    if broken == "digest":
        from scripts.remaining_work_convergence_canonical import canonical_json_bytes

        matrix_fixture["path"].write_bytes(canonical_json_bytes(document))
    else:
        write_matrix(matrix_fixture, document)
    assert_rejected_without_mutation(matrix_fixture, monkeypatch, requested=requested_binding(document))
