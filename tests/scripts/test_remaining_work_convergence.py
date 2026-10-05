from __future__ import annotations

import hashlib
import json
import subprocess
from itertools import combinations
from pathlib import Path

import pytest
from scripts.remaining_work_convergence import ConvergenceMatrixError

ROOT = Path(__file__).resolve().parents[2]
ROOT_TASK_IDS = ["H3-A07", "H3-B05", "H3-C05", "H3-D05", "H3-E05", "H3-F03"]


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return result.stdout.strip()


def commit_file(repo: Path, path: str, content: bytes, message: str) -> str:
    file_path = repo / path
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_bytes(content)
    git(repo, "add", "--", path)
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def init_repo(repo: Path) -> str:
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    git(repo, "config", "user.name", "Synthetic Matrix Test")
    git(repo, "config", "user.email", "matrix-test@example.invalid")
    return commit_file(repo, "seed.txt", b"synthetic base\n", "seed")


def json_bytes(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def commit_json(repo: Path, path: str, value: object, message: str) -> tuple[str, str, str]:
    payload = json_bytes(value)
    revision = commit_file(repo, path, payload, message)
    blob = git(repo, "rev-parse", f"{revision}:{path}")
    return revision, blob, hashlib.sha256(payload).hexdigest()


def immutable_ref(path: str, revision: str, blob: str, digest: str) -> dict:
    return {
        "locator": {"type": "GIT_BLOB", "object_id": blob, "path": path},
        "source_identity": f"synthetic:{path}",
        "source_revision": revision,
        "sha256": digest,
    }


def evidence(repo: Path, path: str, payload: object, message: str) -> tuple[dict, bytes]:
    revision, blob, digest = commit_json(repo, path, payload, message)
    return immutable_ref(path, revision, blob, digest), json_bytes(payload)


def _candidate(task_id: str, candidate_sha: str, tree_sha: str, generation: str, base_sha: str, head_sha: str, refs: dict) -> dict:
    contracts = [{"contract_id": "contract-shared", "fingerprint": refs["contract_blob"]}]
    problem_ref = refs["problem"]
    delta_ref = refs["delta"]
    return {
        "task_id": task_id,
        "candidate_sha": candidate_sha,
        "tree_sha": tree_sha,
        "candidate_generation": generation,
        "base_sha": base_sha,
        "feature_review": {"status": "PASS", "ref": refs["review"], "sha256": refs["review"]["sha256"]},
        "changed_paths": [f"synthetic/{task_id}.txt"],
        "consumed_contracts": contracts,
        "produced_contracts": [],
        "stale_base": {
            "status": "CURRENT",
            "compared_integration_head_sha": head_sha,
            "evidence_ref": refs["stale"],
        },
        "compared_integration_head_sha": head_sha,
        "problems": [{"problem_id": f"problem-{task_id}", "ref": problem_ref, "sha256": problem_ref["sha256"]}],
        "deltas": [{"delta_id": f"delta-{task_id}", "ref": delta_ref, "sha256": delta_ref["sha256"]}],
        "evidence_refs": [refs["receipt"]],
        "owner": f"owner-{task_id}",
        "allowed_mechanical_action": "NONE",
    }


def _pair(a: str, b: str, i: int, ref: dict) -> dict:
    return {
        "task_id_a": a,
        "task_id_b": b,
        "path_overlap": [],
        "shared_contract_overlap": [],
        "git_ancestry_relation": "UNRELATED",
        "dependency_generation_relationship": "INDEPENDENT",
        "git_conflict_status": {"status": "NOT_OBSERVED", "reason": "synthetic fixture"},
        "semantic_contract_conflict_status": {"status": "NOT_OBSERVED", "reason": "synthetic fixture"},
        "supporting_evidence_refs": [ref],
        "adjudication_id": f"adjudication-{i:02d}",
    }


def _adjudication(a: str, b: str, i: int, ref: dict) -> dict:
    return {
        "adjudication_id": f"adjudication-{i:02d}",
        "subject_task_ids": [a, b],
        "disposition": "NO_OVERLAP",
        "owner_id": "synthetic-owner",
        "allowed_mechanical_action": "NONE",
        "problem_ids": [],
        "delta_ids": [],
        "evidence_refs": [ref],
    }


@pytest.fixture(scope="session")
def matrix_fixture(tmp_path_factory):
    repo = tmp_path_factory.mktemp("synthetic-matrix-repo") / "synthetic-repo"
    repo.mkdir()
    base_sha = init_repo(repo)
    matrix_refs: dict[str, dict] = {}

    frozen_payload = {"task_id": "H3-G01", "hard_build_dependencies": ROOT_TASK_IDS}
    matrix_refs["frozen_core"], _ = evidence(repo, "frozen/core.json", frozen_payload, "frozen core")

    contract_payload = {"contract_id": "contract-shared", "version": 1}
    contract_revision, contract_blob, contract_digest = commit_json(
        repo, "evidence/contract-shared.json", contract_payload, "contract"
    )

    candidates = []
    task_refs: dict[str, dict] = {}
    selections = []
    for task_id in ROOT_TASK_IDS:
        generation = f"g01-root-generation/{task_id}/00000001"
        candidate_sha = commit_file(repo, f"synthetic/{task_id}.txt", f"{task_id}\n".encode(), f"candidate {task_id}")
        tree_sha = git(repo, "rev-parse", f"{candidate_sha}^{{tree}}")
        head_sha = base_sha
        changed_paths = [f"synthetic/{task_id}.txt"]
        contracts = [{"contract_id": "contract-shared", "fingerprint": contract_blob}]
        problem_id = f"problem-{task_id}"
        delta_id = f"delta-{task_id}"

        review_payload = {
            "artifact_kind": "FEATURE_REVIEW",
            "task_id": task_id,
            "candidate_sha": candidate_sha,
            "tree_sha": tree_sha,
            "candidate_generation": generation,
            "status": "PASS",
        }
        review_ref, _ = evidence(repo, f"evidence/{task_id}/feature-review.json", review_payload, f"review {task_id}")

        stale_payload = {
            "task_id": task_id,
            "candidate_sha": candidate_sha,
            "candidate_generation": generation,
            "base_sha": base_sha,
            "compared_integration_head_sha": head_sha,
            "status": "CURRENT",
        }
        stale_ref, _ = evidence(repo, f"evidence/{task_id}/stale-base.json", stale_payload, f"stale base {task_id}")

        problem_payload = {"problem_id": problem_id, "task_id": task_id, "candidate_generation": generation, "summary": "synthetic"}
        problem_ref, _ = evidence(repo, f"evidence/{task_id}/problem.json", problem_payload, f"problem {task_id}")
        delta_payload = {"delta_id": delta_id, "task_id": task_id, "candidate_generation": generation, "contract_id": "contract-shared", "summary": "synthetic"}
        delta_ref, _ = evidence(repo, f"evidence/{task_id}/delta.json", delta_payload, f"delta {task_id}")

        problem_item = {"problem_id": problem_id, "ref": problem_ref, "sha256": problem_ref["sha256"]}
        delta_item = {"delta_id": delta_id, "ref": delta_ref, "sha256": delta_ref["sha256"]}

        receipt_payload = {
            "artifact_kind": "TERMINAL_RECEIPT",
            "task_id": task_id,
            "candidate_sha": candidate_sha,
            "tree_sha": tree_sha,
            "candidate_generation": generation,
            "base_sha": base_sha,
            "compared_integration_head_sha": head_sha,
            "changed_paths": changed_paths,
            "consumed_contracts": contracts,
            "produced_contracts": [],
            "problems": [problem_item],
            "deltas": [delta_item],
            "problem_ids": [problem_id],
            "delta_ids": [delta_id],
        }
        receipt_ref, _ = evidence(repo, f"evidence/{task_id}/terminal-receipt.json", receipt_payload, f"receipt {task_id}")

        refs = {
            "contract_blob": contract_blob,
            "review": review_ref,
            "stale": stale_ref,
            "problem": problem_ref,
            "delta": delta_ref,
            "receipt": receipt_ref,
        }
        task_refs[task_id] = refs
        candidate_row = _candidate(task_id, candidate_sha, tree_sha, generation, base_sha, head_sha, refs)
        candidates.append(candidate_row)
        consumed_snapshot_ref, _ = evidence(repo, f"evidence/{task_id}/consumed-contract-snapshot.json", {"contracts": contracts}, f"consumed snapshot {task_id}")
        produced_snapshot_ref, _ = evidence(repo, f"evidence/{task_id}/produced-contract-snapshot.json", {"contracts": []}, f"produced snapshot {task_id}")
        inventory_ref, _ = evidence(repo, f"evidence/{task_id}/problem-delta-inventory.json", {"problems": [problem_id], "deltas": [delta_id]}, f"inventory {task_id}")
        handoff = {
            "schema_version": "g01-root-candidate-handoff.v1", "artifact_kind": "G01_ROOT_CANDIDATE_HANDOFF",
            "task_id": task_id, "generation_id": generation, "generation_ordinal": 1, "candidate_sha": candidate_sha,
            "tree_sha": tree_sha, "base_sha": base_sha, "changed_paths": changed_paths,
            "owner": f"owner-{task_id}", "allowed_mechanical_action": "NONE", "created_by": "synthetic-test", "created_at": "2026-10-05T00:00:00Z",
            "disposition_ref": receipt_ref, "prior_ledger_head_sha": None, "prior_publication_checkpoint_ref": stale_ref,
            "consumed_contracts": contracts, "produced_contracts": [],
            "contract_snapshot_refs": {"consumed": {"contracts": contracts, "snapshot_ref": consumed_snapshot_ref}, "produced": {"contracts": [], "snapshot_ref": produced_snapshot_ref}},
            "feature_review": {"status": "PASS", "candidate_sha": candidate_sha, "tree_sha": tree_sha, "generation_id": generation, "ref": review_ref, "sha256": review_ref["sha256"]},
            "stale_base": {"target_identity": "synthetic-target", "status": "CURRENT", "compared_integration_head_sha": head_sha, "comparison_procedure": "EXACT_SHA_EQUALITY", "evidence_ref": stale_ref},
            "problems": [problem_item], "deltas": [delta_item], "problem_delta_inventory_ref": inventory_ref,
            "evidence_refs": sorted([receipt_ref, review_ref, stale_ref], key=lambda ref: (ref["locator"]["object_id"], ref["locator"]["path"], ref["source_identity"], ref["source_revision"], ref["sha256"])), "terminal_receipt_refs": [receipt_ref],
            "supersedes": None, "history": {"prior_generation_id": None, "prior_handoff_ref": None, "supersession_reason": None},
        }
        handoff_ref, _ = evidence(repo, f"evidence/{task_id}/selected-handoff.json", handoff, f"selected handoff {task_id}")
        checkpoint_ref, _ = evidence(repo, f"evidence/{task_id}/selected-checkpoint.json", {"task_id": task_id, "generation_id": generation, "root_ledger_head_sha": handoff_ref["source_revision"], "handoff_digest": handoff_ref["sha256"]}, f"selected checkpoint {task_id}")
        refs.update({"handoff": handoff_ref, "checkpoint": checkpoint_ref})
        candidate_row["evidence_refs"].extend([handoff_ref, checkpoint_ref, consumed_snapshot_ref, produced_snapshot_ref, inventory_ref])
        from scripts.g01_root_candidate_handoff import _all_refs
        candidate_row["evidence_refs"].extend(_all_refs(handoff))
        candidate_row["evidence_refs"] = list({
            json.dumps(ref, sort_keys=True, separators=(",", ":")): ref
            for ref in candidate_row["evidence_refs"]
        }.values())
        selections.append({"task_id": task_id, "generation_id": generation, "generation_ordinal": 1, "handoff_ref": handoff_ref, "root_ledger_head_sha": handoff_ref["source_revision"], "controller_checkpoint_ref": checkpoint_ref, "artifact_revision": handoff_ref["source_revision"]})

    selection_manifest = {"schema_version": "g01-root-selection-manifest.v1", "artifact_kind": "G01_ROOT_SELECTION_MANIFEST", "created_by": "synthetic-test", "created_at": "2026-10-05T00:00:00Z", "repository_revision": base_sha, "selections": selections}
    selection_manifest_ref, _ = evidence(repo, "evidence/selection-manifest.json", selection_manifest, "selection manifest")
    for row in candidates:
        row["evidence_refs"].append(selection_manifest_ref)

    pair_ref = matrix_refs["frozen_core"]
    pairs = list(combinations(ROOT_TASK_IDS, 2))
    pairwise = [_pair(a, b, i, pair_ref) for i, (a, b) in enumerate(pairs)]
    adjudications = [_adjudication(a, b, i, pair_ref) for i, (a, b) in enumerate(pairs)]

    document = {
        "schema_version": "convergence-matrix.v1",
        "artifact_kind": "G01_CONVERGENCE_MATRIX",
        "frozen_core": {"ref": matrix_refs["frozen_core"], "sha256": matrix_refs["frozen_core"]["sha256"]},
        "root_task_ids": ROOT_TASK_IDS.copy(),
        "candidates": candidates,
        "pairwise": pairwise,
        "adjudications": adjudications,
        "integration_order": {
            "constraints": [
                {
                    "constraint_id": "order-01",
                    "before_task_id": ROOT_TASK_IDS[0],
                    "after_task_id": ROOT_TASK_IDS[1],
                    "reason": "synthetic ordering evidence",
                    "related_pair_id": "adjudication-00",
                    "evidence_refs": [pair_ref],
                }
            ]
        },
        "matrix_digest": "0" * 64,
    }
    return {"repo": repo, "document": document, "task_refs": task_refs, "base_sha": base_sha, "contract_blob": contract_blob}


def seal(document: dict) -> bytes:
    from scripts.remaining_work_convergence_canonical import canonical_json_bytes, compute_matrix_digest

    document["matrix_digest"] = compute_matrix_digest(document)
    return canonical_json_bytes(document)


def assert_refused(matrix_fixture, expected_code: str, *, document: dict | None = None, raw_bytes: bytes | None = None):
    from scripts.remaining_work_convergence import ConvergenceMatrixError, verify_matrix_identity_and_evidence

    target = matrix_fixture["document"] if document is None else document
    raw = seal(target) if raw_bytes is None else raw_bytes
    with pytest.raises(ConvergenceMatrixError) as caught:
        verify_matrix_identity_and_evidence(target, raw, matrix_fixture["repo"])
    assert caught.value.code == expected_code


def replace_terminal_receipt_ref(candidate: dict, receipt_ref: dict) -> None:
    candidate["evidence_refs"] = [
        ref for ref in candidate["evidence_refs"]
        if ref["locator"]["path"].rsplit("/", 1)[-1] != "terminal-receipt.json"
    ] + [receipt_ref]


def _copy_document(matrix_fixture) -> dict:
    return json.loads(json.dumps(matrix_fixture["document"]))


def test_valid_synthetic_matrix_identity_and_immutable_evidence_are_accepted(matrix_fixture):
    from scripts.remaining_work_convergence import verify_matrix_identity_and_evidence

    document = matrix_fixture["document"]
    raw = seal(document)
    before = json.loads(json.dumps(document))
    assert verify_matrix_identity_and_evidence(document, raw, matrix_fixture["repo"]) is None


@pytest.mark.parametrize(
    ("mutation", "expected"),
    [
        ("manifest_digest", "EVIDENCE_INVALID"),
        ("handoff_digest", "EVIDENCE_INVALID"),
        ("candidate_sha", "CANDIDATE_IDENTITY_INVALID"),
        ("tree_sha", "CANDIDATE_IDENTITY_INVALID"),
        ("checkpoint_ref", "SELECTION_HANDOFF_MISMATCH"),
        ("contract_snapshot", "CONTRACT_FINGERPRINT_MISMATCH"),
        ("problem", "PROBLEM_EVIDENCE_MISMATCH"),
        ("feature_review", "REVIEW_EVIDENCE_MISMATCH"),
        ("stale_base", "STALE_BASE_MISMATCH"),
        ("root_order", "CANDIDATE_ROOT_SET_MISMATCH"),
    ],
)
def test_selected_handoff_substitution_refuses(matrix_fixture, mutation, expected):
    document = _copy_document(matrix_fixture)
    row = document["candidates"][0]
    if mutation in {"manifest_digest", "handoff_digest"}:
        suffix = "selection-manifest.json" if mutation == "manifest_digest" else "selected-handoff.json"
        ref = next(ref for ref in row["evidence_refs"] if ref["locator"]["path"].endswith(suffix))
        ref["sha256"] = "0" * 64
    elif mutation == "candidate_sha":
        row["candidate_sha"] = document["candidates"][1]["candidate_sha"]
    elif mutation == "tree_sha":
        row["tree_sha"] = document["candidates"][1]["tree_sha"]
    elif mutation == "checkpoint_ref":
        selected = next(ref for ref in row["evidence_refs"] if ref["locator"]["path"].endswith("selected-checkpoint.json"))
        substitute = next(ref for ref in document["candidates"][1]["evidence_refs"] if ref["locator"]["path"].endswith("selected-checkpoint.json"))
        row["evidence_refs"].remove(selected)
        row["evidence_refs"].append(substitute)
    elif mutation == "contract_snapshot":
        row["consumed_contracts"] = []
    elif mutation == "problem":
        row["problems"][0]["problem_id"] = "substituted-problem"
    elif mutation == "feature_review":
        row["feature_review"]["status"] = "NEEDS_WORK"
    elif mutation == "stale_base":
        row["compared_integration_head_sha"] = document["candidates"][1]["candidate_sha"]
    else:
        document["candidates"][0], document["candidates"][1] = document["candidates"][1], document["candidates"][0]
    assert_refused(matrix_fixture, expected, document=document)


def test_manifest_and_selected_handoff_generation_disagreement_refuses(matrix_fixture):
    document = _copy_document(matrix_fixture)
    first = document["candidates"][0]
    manifest_ref = next(ref for ref in first["evidence_refs"] if ref["locator"]["path"].endswith("selection-manifest.json"))
    raw = subprocess.run(["git", "-C", str(matrix_fixture["repo"]), "cat-file", "blob", manifest_ref["locator"]["object_id"]], check=True, stdout=subprocess.PIPE).stdout
    manifest = json.loads(raw)
    manifest["selections"][0]["generation_id"] = "g01-root-generation/H3-A07/00000002"
    manifest["selections"][0]["generation_ordinal"] = 2
    new_ref, _ = evidence(matrix_fixture["repo"], "evidence/replacement-selection-manifest.json", manifest, "substitute selection manifest")
    for candidate in document["candidates"]:
        candidate["evidence_refs"] = [new_ref if ref == manifest_ref else ref for ref in candidate["evidence_refs"]]
    assert_refused(matrix_fixture, "CANDIDATE_GENERATION_MISMATCH", document=document)


def test_matrix_must_carry_every_immutable_reference_from_selected_handoff(matrix_fixture):
    document = _copy_document(matrix_fixture)
    row = document["candidates"][0]
    inventory_ref = next(
        ref for ref in row["evidence_refs"]
        if ref["locator"]["path"].endswith("problem-delta-inventory.json")
    )
    row["evidence_refs"].remove(inventory_ref)
    assert_refused(matrix_fixture, "SELECTION_HANDOFF_MISMATCH", document=document)


@pytest.mark.parametrize(
    "mutation",
    [
        pytest.param(lambda d: d["root_task_ids"].pop(), id="missing-root"),
        pytest.param(lambda d: d["root_task_ids"].__setitem__(1, d["root_task_ids"][0]), id="duplicate-root"),
        pytest.param(lambda d: d["root_task_ids"].reverse(), id="wrong-root-order"),
    ],
)
def test_root_vector_must_match_the_exact_ordered_frozen_set(matrix_fixture, mutation):
    document = _copy_document(matrix_fixture)
    mutation(document)
    assert_refused(matrix_fixture, "SCHEMA_INVALID", document=document)


def test_candidate_root_set_must_equal_the_exact_ordered_roots(matrix_fixture):
    document = _copy_document(matrix_fixture)
    document["candidates"][0]["task_id"] = ROOT_TASK_IDS[1]
    assert_refused(matrix_fixture, "CANDIDATE_ROOT_SET_MISMATCH", document=document)


def test_candidate_task_must_match_its_receipt_task(matrix_fixture):
    document = _copy_document(matrix_fixture)
    candidate = document["candidates"][0]
    receipt = {
        "artifact_kind": "TERMINAL_RECEIPT",
        "task_id": ROOT_TASK_IDS[1],
        "candidate_sha": candidate["candidate_sha"],
        "tree_sha": candidate["tree_sha"],
        "candidate_generation": candidate["candidate_generation"],
        "base_sha": candidate["base_sha"],
        "compared_integration_head_sha": candidate["compared_integration_head_sha"],
        "changed_paths": candidate["changed_paths"],
        "consumed_contracts": candidate["consumed_contracts"],
        "produced_contracts": candidate["produced_contracts"],
        "problems": list(candidate["problems"]),
        "deltas": list(candidate["deltas"]),
        "problem_ids": [item["problem_id"] for item in candidate["problems"]],
        "delta_ids": [item["delta_id"] for item in candidate["deltas"]],
    }
    receipt_ref, _ = evidence(
        matrix_fixture["repo"],
        "evidence/H3-A07/terminal-receipt.json",
        receipt,
        "mismatched receipt task",
    )
    replace_terminal_receipt_ref(candidate, receipt_ref)
    assert_refused(matrix_fixture, "CANDIDATE_TASK_MISMATCH", document=document)


def test_missing_tree_sha_is_a_structural_refusal(matrix_fixture):
    document = _copy_document(matrix_fixture)
    del document["candidates"][0]["tree_sha"]
    assert_refused(matrix_fixture, "SCHEMA_INVALID", document=document)


def test_malformed_candidate_sha_is_a_structural_refusal(matrix_fixture):
    document = _copy_document(matrix_fixture)
    document["candidates"][0]["candidate_sha"] = "not-a-commit"
    assert_refused(matrix_fixture, "SCHEMA_INVALID", document=document)


def test_branch_only_candidate_identity_is_refused_by_git_object_resolution(matrix_fixture):
    document = _copy_document(matrix_fixture)
    branch_only = "f" * 40
    git(matrix_fixture["repo"], "branch", branch_only, document["candidates"][0]["candidate_sha"])
    document["candidates"][0]["candidate_sha"] = branch_only
    document["candidates"][0]["tree_sha"] = document["candidates"][0]["tree_sha"]
    assert_refused(matrix_fixture, "CANDIDATE_IDENTITY_INVALID", document=document)


def test_named_mutable_branch_ref_is_not_an_immutable_candidate_identity(matrix_fixture):
    from scripts.remaining_work_convergence_git import GitEvidenceError, require_commit

    git(matrix_fixture["repo"], "branch", "task09-mutable-ref", matrix_fixture["document"]["candidates"][0]["candidate_sha"])

    with pytest.raises(GitEvidenceError, match="full 40- or 64-character lowercase Git object ID"):
        require_commit(matrix_fixture["repo"], "refs/heads/task09-mutable-ref", "candidate_sha")


def test_forged_candidate_commit_is_refused(matrix_fixture):
    document = _copy_document(matrix_fixture)
    document["candidates"][0]["candidate_sha"] = "f" * 40
    assert_refused(matrix_fixture, "CANDIDATE_IDENTITY_INVALID", document=document)


def test_missing_placeholder_candidate_is_refused(matrix_fixture):
    document = _copy_document(matrix_fixture)
    document["candidates"][0]["candidate_sha"] = "0" * 40
    assert_refused(matrix_fixture, "CANDIDATE_IDENTITY_INVALID", document=document)


def test_forged_candidate_tree_is_refused(matrix_fixture):
    document = _copy_document(matrix_fixture)
    document["candidates"][0]["tree_sha"] = "f" * 40
    assert_refused(matrix_fixture, "CANDIDATE_IDENTITY_INVALID", document=document)


def test_candidate_generation_must_match_terminal_receipt(matrix_fixture):
    document = _copy_document(matrix_fixture)
    document["candidates"][0]["candidate_generation"] = "generation-forged"
    assert_refused(matrix_fixture, "CANDIDATE_GENERATION_MISMATCH", document=document)


def test_stale_base_and_compared_head_must_agree_with_immutable_receipt(matrix_fixture):
    document = _copy_document(matrix_fixture)
    document["candidates"][0]["stale_base"]["compared_integration_head_sha"] = document["candidates"][1]["candidate_sha"]
    assert_refused(matrix_fixture, "STALE_BASE_MISMATCH", document=document)


def test_feature_review_must_bind_the_same_candidate_generation(matrix_fixture):
    document = _copy_document(matrix_fixture)
    other = document["candidates"][1]
    document["candidates"][0]["feature_review"] = json.loads(json.dumps(other["feature_review"]))
    assert_refused(matrix_fixture, "REVIEW_GENERATION_MISMATCH", document=document)


def test_missing_evidence_digest_is_a_structural_refusal(matrix_fixture):
    document = _copy_document(matrix_fixture)
    del document["candidates"][0]["feature_review"]["ref"]["sha256"]
    assert_refused(matrix_fixture, "SCHEMA_INVALID", document=document)


def test_stale_evidence_digest_is_refused(matrix_fixture):
    document = _copy_document(matrix_fixture)
    document["candidates"][0]["feature_review"]["ref"]["sha256"] = "0" * 64
    document["candidates"][0]["feature_review"]["sha256"] = "0" * 64
    assert_refused(matrix_fixture, "EVIDENCE_INVALID", document=document)


def test_mutable_only_evidence_is_refused(matrix_fixture):
    document = _copy_document(matrix_fixture)
    document["candidates"][0]["feature_review"]["ref"]["locator"] = {
        "type": "REPOSITORY_ARTIFACT",
        "object_id": "a" * 40,
        "path": "evidence/H3-A07/feature-review.json",
    }
    assert_refused(matrix_fixture, "EVIDENCE_INVALID", document=document)


def test_candidate_changed_after_matrix_creation_is_refused_by_receipt_binding(matrix_fixture):
    document = _copy_document(matrix_fixture)
    newer = commit_file(matrix_fixture["repo"], "synthetic/H3-A07.txt", b"changed after matrix\n", "new candidate")
    document["candidates"][0]["candidate_sha"] = newer
    document["candidates"][0]["tree_sha"] = git(matrix_fixture["repo"], "rev-parse", f"{newer}^{{tree}}")
    assert_refused(matrix_fixture, "CANDIDATE_EVIDENCE_MISMATCH", document=document)


def test_review_changed_after_matrix_creation_is_refused(matrix_fixture):
    document = _copy_document(matrix_fixture)
    task_id = ROOT_TASK_IDS[0]
    payload = {
        "artifact_kind": "FEATURE_REVIEW",
        "task_id": task_id,
        "candidate_sha": document["candidates"][0]["candidate_sha"],
        "tree_sha": document["candidates"][0]["tree_sha"],
        "candidate_generation": "different-generation",
        "status": "PASS",
    }
    new_ref, _ = evidence(matrix_fixture["repo"], f"evidence/{task_id}/feature-review-v2.json", payload, "changed review")
    document["candidates"][0]["feature_review"] = {"status": "PASS", "ref": new_ref, "sha256": new_ref["sha256"]}
    assert_refused(matrix_fixture, "REVIEW_GENERATION_MISMATCH", document=document)


def test_review_status_changed_after_matrix_creation_is_refused(matrix_fixture):
    document = _copy_document(matrix_fixture)
    task_id = ROOT_TASK_IDS[0]
    payload = {
        "artifact_kind": "FEATURE_REVIEW",
        "task_id": task_id,
        "candidate_sha": document["candidates"][0]["candidate_sha"],
        "tree_sha": document["candidates"][0]["tree_sha"],
        "candidate_generation": document["candidates"][0]["candidate_generation"],
        "status": "FAIL",
    }
    new_ref, _ = evidence(matrix_fixture["repo"], f"evidence/{task_id}/feature-review-status-v2.json", payload, "changed review status")
    document["candidates"][0]["feature_review"]["ref"] = new_ref
    document["candidates"][0]["feature_review"]["sha256"] = new_ref["sha256"]

    assert_refused(matrix_fixture, "REVIEW_EVIDENCE_MISMATCH", document=document)


def test_problem_evidence_cannot_be_substituted_after_selection(matrix_fixture):
    document = _copy_document(matrix_fixture)
    task_id = ROOT_TASK_IDS[0]
    payload = {"problem_id": "different-problem", "task_id": task_id, "candidate_generation": document["candidates"][0]["candidate_generation"]}
    new_ref, _ = evidence(matrix_fixture["repo"], f"evidence/{task_id}/problem-v2.json", payload, "changed problem")
    document["candidates"][0]["problems"][0] = {"problem_id": "different-problem", "ref": new_ref, "sha256": new_ref["sha256"]}
    assert_refused(matrix_fixture, "PROBLEM_EVIDENCE_MISMATCH", document=document)


def test_contract_delta_evidence_cannot_be_substituted_after_selection(matrix_fixture):
    document = _copy_document(matrix_fixture)
    task_id = ROOT_TASK_IDS[0]
    payload = {"delta_id": "different-delta", "task_id": task_id, "candidate_generation": document["candidates"][0]["candidate_generation"]}
    new_ref, _ = evidence(matrix_fixture["repo"], f"evidence/{task_id}/delta-v2.json", payload, "changed delta")
    document["candidates"][0]["deltas"][0] = {"delta_id": "different-delta", "ref": new_ref, "sha256": new_ref["sha256"]}
    assert_refused(matrix_fixture, "DELTA_EVIDENCE_MISMATCH", document=document)


def test_same_identity_problem_state_substitution_is_refused_by_handoff_binding(matrix_fixture):
    document = _copy_document(matrix_fixture)
    task_id = ROOT_TASK_IDS[0]
    candidate = document["candidates"][0]
    original_problem = candidate["problems"][0]
    problem_id = original_problem["problem_id"]
    generation = candidate["candidate_generation"]

    mutated_payload = {
        "problem_id": problem_id,
        "task_id": task_id,
        "candidate_generation": generation,
        "summary": "tampered problem state with identical identity fields",
        "status": "MUTATED_STATE",
        "classification": "ADVERSARIAL_SUBSTITUTION",
        "closure_status": "TAMPERED",
    }
    substituted_ref, _ = evidence(
        matrix_fixture["repo"],
        f"evidence/{task_id}/problem-substituted.json",
        mutated_payload,
        "substituted problem with same identity but changed state",
    )
    candidate["problems"][0] = {
        "problem_id": problem_id,
        "ref": substituted_ref,
        "sha256": substituted_ref["sha256"],
    }
    assert_refused(matrix_fixture, "PROBLEM_EVIDENCE_MISMATCH", document=document)


def test_same_identity_contract_delta_state_substitution_is_refused_by_receipt_binding(matrix_fixture):
    document = _copy_document(matrix_fixture)
    task_id = ROOT_TASK_IDS[0]
    candidate = document["candidates"][0]
    original_delta = candidate["deltas"][0]
    delta_id = original_delta["delta_id"]
    generation = candidate["candidate_generation"]

    mutated_payload = {
        "delta_id": delta_id,
        "task_id": task_id,
        "candidate_generation": generation,
        "contract_id": "contract-shared-tampered",
        "summary": "tampered contract delta with identical identity fields",
        "status": "MUTATED_DELTA_STATUS",
        "disposition": "CONFIRMED_OUT_OF_SCOPE",
    }
    substituted_ref, _ = evidence(
        matrix_fixture["repo"],
        f"evidence/{task_id}/delta-substituted.json",
        mutated_payload,
        "substituted delta with same identity but changed state",
    )
    candidate["deltas"][0] = {
        "delta_id": delta_id,
        "ref": substituted_ref,
        "sha256": substituted_ref["sha256"],
    }
    assert_refused(matrix_fixture, "DELTA_EVIDENCE_MISMATCH", document=document)


def test_receipt_problem_collection_is_not_required_when_handoff_binds_problems(matrix_fixture):
    document = _copy_document(matrix_fixture)
    task_id = ROOT_TASK_IDS[0]
    candidate = document["candidates"][0]

    # Receipt only carries problem_ids but omits immutable evidence collections
    receipt = {
        "artifact_kind": "TERMINAL_RECEIPT",
        "task_id": task_id,
        "candidate_sha": candidate["candidate_sha"],
        "tree_sha": candidate["tree_sha"],
        "candidate_generation": candidate["candidate_generation"],
        "base_sha": candidate["base_sha"],
        "compared_integration_head_sha": candidate["compared_integration_head_sha"],
        "changed_paths": candidate["changed_paths"],
        "consumed_contracts": candidate["consumed_contracts"],
        "produced_contracts": candidate["produced_contracts"],
        "problem_ids": [item["problem_id"] for item in candidate["problems"]],
        "delta_ids": [item["delta_id"] for item in candidate["deltas"]],
        "deltas": list(candidate["deltas"]),
    }
    receipt_ref, _ = evidence(
        matrix_fixture["repo"],
        f"evidence/{task_id}/no-problem-evidence/terminal-receipt.json",
        receipt,
        "receipt missing problem evidence",
    )
    replace_terminal_receipt_ref(candidate, receipt_ref)
    from scripts.remaining_work_convergence import verify_matrix_identity_and_evidence
    with pytest.raises(ConvergenceMatrixError) as caught:
        verify_matrix_identity_and_evidence(document, seal(document), matrix_fixture["repo"])
    assert caught.value.code == "SELECTION_HANDOFF_MISMATCH"


def test_receipt_delta_collection_is_not_required_when_handoff_binds_deltas(matrix_fixture):
    document = _copy_document(matrix_fixture)
    task_id = ROOT_TASK_IDS[0]
    candidate = document["candidates"][0]

    # Receipt only carries delta_ids but omits immutable evidence collections
    receipt = {
        "artifact_kind": "TERMINAL_RECEIPT",
        "task_id": task_id,
        "candidate_sha": candidate["candidate_sha"],
        "tree_sha": candidate["tree_sha"],
        "candidate_generation": candidate["candidate_generation"],
        "base_sha": candidate["base_sha"],
        "compared_integration_head_sha": candidate["compared_integration_head_sha"],
        "changed_paths": candidate["changed_paths"],
        "consumed_contracts": candidate["consumed_contracts"],
        "produced_contracts": candidate["produced_contracts"],
        "problem_ids": [item["problem_id"] for item in candidate["problems"]],
        "delta_ids": [item["delta_id"] for item in candidate["deltas"]],
        "problems": list(candidate["problems"]),
    }
    receipt_ref, _ = evidence(
        matrix_fixture["repo"],
        f"evidence/{task_id}/no-delta-evidence/terminal-receipt.json",
        receipt,
        "receipt missing delta evidence",
    )
    replace_terminal_receipt_ref(candidate, receipt_ref)
    from scripts.remaining_work_convergence import verify_matrix_identity_and_evidence
    with pytest.raises(ConvergenceMatrixError) as caught:
        verify_matrix_identity_and_evidence(document, seal(document), matrix_fixture["repo"])
    assert caught.value.code == "SELECTION_HANDOFF_MISMATCH"


def test_receipt_unanchored_problem_is_not_authoritative_over_selected_handoff(matrix_fixture):
    document = _copy_document(matrix_fixture)
    task_id = ROOT_TASK_IDS[0]
    candidate = document["candidates"][0]

    # Receipt contains problem entry without ref or sha256 (cannot anchor bytes)
    receipt = {
        "artifact_kind": "TERMINAL_RECEIPT",
        "task_id": task_id,
        "candidate_sha": candidate["candidate_sha"],
        "tree_sha": candidate["tree_sha"],
        "candidate_generation": candidate["candidate_generation"],
        "base_sha": candidate["base_sha"],
        "compared_integration_head_sha": candidate["compared_integration_head_sha"],
        "changed_paths": candidate["changed_paths"],
        "consumed_contracts": candidate["consumed_contracts"],
        "produced_contracts": candidate["produced_contracts"],
        "problems": [{"problem_id": candidate["problems"][0]["problem_id"]}],
        "deltas": list(candidate["deltas"]),
    }
    receipt_ref, _ = evidence(
        matrix_fixture["repo"],
        f"evidence/{task_id}/unanchored-problem/terminal-receipt.json",
        receipt,
        "receipt unanchored problem entry",
    )
    replace_terminal_receipt_ref(candidate, receipt_ref)
    from scripts.remaining_work_convergence import verify_matrix_identity_and_evidence
    with pytest.raises(ConvergenceMatrixError) as caught:
        verify_matrix_identity_and_evidence(document, seal(document), matrix_fixture["repo"])
    assert caught.value.code == "SELECTION_HANDOFF_MISMATCH"


def test_contract_fingerprint_must_match_receipt_evidence(matrix_fixture):
    document = _copy_document(matrix_fixture)
    valid_other_blob = git(
        matrix_fixture["repo"],
        "rev-parse",
        f"{document['candidates'][1]['candidate_sha']}:synthetic/{ROOT_TASK_IDS[1]}.txt",
    )
    document["candidates"][0]["consumed_contracts"][0]["fingerprint"] = valid_other_blob
    assert_refused(matrix_fixture, "CONTRACT_FINGERPRINT_MISMATCH", document=document)


def test_bad_frozen_core_reference_is_refused(matrix_fixture):
    document = _copy_document(matrix_fixture)
    document["frozen_core"]["ref"]["locator"]["object_id"] = "f" * 40
    assert_refused(matrix_fixture, "FROZEN_CORE_INVALID", document=document)


def test_bad_frozen_core_digest_is_refused(matrix_fixture):
    document = _copy_document(matrix_fixture)
    document["frozen_core"]["sha256"] = "0" * 64
    assert_refused(matrix_fixture, "FROZEN_CORE_DIGEST_MISMATCH", document=document)


def test_matrix_digest_mismatch_is_refused(matrix_fixture):
    document = _copy_document(matrix_fixture)
    document["matrix_digest"] = "0" * 64
    from scripts.remaining_work_convergence_canonical import canonical_json_bytes

    assert_refused(matrix_fixture, "MATRIX_DIGEST_MISMATCH", document=document, raw_bytes=canonical_json_bytes(document))


def test_digest_self_inclusion_mistake_is_refused(matrix_fixture):
    document = _copy_document(matrix_fixture)
    from scripts.remaining_work_convergence_canonical import canonical_json_bytes

    document["matrix_digest"] = hashlib.sha256(canonical_json_bytes(document)).hexdigest()
    assert_refused(matrix_fixture, "MATRIX_DIGEST_MISMATCH", document=document, raw_bytes=canonical_json_bytes(document))


@pytest.mark.parametrize(
    "raw_transform",
    [
        pytest.param(lambda value: json.dumps(value, indent=2, ensure_ascii=False).encode(), id="whitespace-drift"),
        pytest.param(lambda value: b"{" + b", ".join(json.dumps(k).encode() + b": " + json.dumps(v, ensure_ascii=False).encode() for k, v in reversed(list(value.items()))) + b"}", id="key-order-drift"),
        pytest.param(lambda value: json_bytes(value) + b"\n", id="trailing-newline"),
    ],
)
def test_raw_bytes_must_equal_canonical_json_including_digest(matrix_fixture, raw_transform):
    document = _copy_document(matrix_fixture)
    raw = seal(document)
    assert_refused(matrix_fixture, "NONCANONICAL_BYTES", document=document, raw_bytes=raw_transform(document))


def test_realistic_frozen_core_receipt_with_uppercase_evidence_collections_is_accepted(matrix_fixture):
    document = _copy_document(matrix_fixture)
    task_id = ROOT_TASK_IDS[0]
    candidate = document["candidates"][0]

    # Realistic terminal receipt matching Frozen Core required fields (uppercase PROBLEMS, CONTRACT_DELTAS)
    receipt = {
        "TASK": task_id,
        "STATUS": "BUILD_GREEN",
        "task_id": task_id,
        "candidate_sha": candidate["candidate_sha"],
        "tree_sha": candidate["tree_sha"],
        "candidate_generation": candidate["candidate_generation"],
        "base_sha": candidate["base_sha"],
        "compared_integration_head_sha": candidate["compared_integration_head_sha"],
        "changed_paths": candidate["changed_paths"],
        "consumed_contracts": candidate["consumed_contracts"],
        "produced_contracts": candidate["produced_contracts"],
        "PROBLEMS": list(candidate["problems"]),
        "CONTRACT_DELTAS": list(candidate["deltas"]),
        "problem_ids": [item["problem_id"] for item in candidate["problems"]],
        "delta_ids": [item["delta_id"] for item in candidate["deltas"]],
        "DURABLE_HANDOFF": f".orchestration/remaining-work/runs/{task_id}/handoff.json",
        "UNLOCKS": [],
        "PUSH_STATUS": "SUCCESS_NON_FORCE",
    }
    receipt_ref, _ = evidence(
        matrix_fixture["repo"],
        f"evidence/{task_id}/frozen-core-receipt/terminal-receipt.json",
        receipt,
        "realistic receipt matching frozen core contract",
    )
    replace_terminal_receipt_ref(candidate, receipt_ref)
    from scripts.remaining_work_convergence import verify_matrix_identity_and_evidence

    raw_bytes = seal(document)
    with pytest.raises(ConvergenceMatrixError) as caught:
        verify_matrix_identity_and_evidence(document, raw_bytes, matrix_fixture["repo"])
    assert caught.value.code == "SELECTION_HANDOFF_MISMATCH"


def test_empty_matrix_inventory_must_match_selected_handoff_even_if_receipt_is_empty(matrix_fixture):
    document = _copy_document(matrix_fixture)
    task_id = ROOT_TASK_IDS[0]
    candidate = document["candidates"][0]
    candidate["problems"] = []
    candidate["deltas"] = []

    # Realistic clean receipt with empty collections matching template terminal-receipt.json
    receipt = {
        "TASK": task_id,
        "STATUS": "BUILD_GREEN",
        "task_id": task_id,
        "candidate_sha": candidate["candidate_sha"],
        "tree_sha": candidate["tree_sha"],
        "candidate_generation": candidate["candidate_generation"],
        "base_sha": candidate["base_sha"],
        "compared_integration_head_sha": candidate["compared_integration_head_sha"],
        "changed_paths": candidate["changed_paths"],
        "consumed_contracts": candidate["consumed_contracts"],
        "produced_contracts": candidate["produced_contracts"],
        "PROBLEMS": [],
        "CONTRACT_DELTAS": [],
        "problem_ids": [],
        "delta_ids": [],
        "DURABLE_HANDOFF": f".orchestration/remaining-work/runs/{task_id}/handoff.json",
        "UNLOCKS": [],
        "PUSH_STATUS": "SUCCESS_NON_FORCE",
    }
    receipt_ref, _ = evidence(
        matrix_fixture["repo"],
        f"evidence/{task_id}/clean-empty-receipt/terminal-receipt.json",
        receipt,
        "clean empty receipt matching frozen core contract",
    )
    replace_terminal_receipt_ref(candidate, receipt_ref)
    assert_refused(matrix_fixture, "SELECTION_HANDOFF_MISMATCH", document=document)


def test_receipt_string_only_problem_ids_do_not_replace_handoff_problem_evidence(matrix_fixture):
    document = _copy_document(matrix_fixture)
    task_id = ROOT_TASK_IDS[0]
    candidate = document["candidates"][0]

    # Receipt carries string-only problem IDs under PROBLEMS
    receipt = {
        "artifact_kind": "TERMINAL_RECEIPT",
        "task_id": task_id,
        "candidate_sha": candidate["candidate_sha"],
        "tree_sha": candidate["tree_sha"],
        "candidate_generation": candidate["candidate_generation"],
        "base_sha": candidate["base_sha"],
        "compared_integration_head_sha": candidate["compared_integration_head_sha"],
        "changed_paths": candidate["changed_paths"],
        "consumed_contracts": candidate["consumed_contracts"],
        "produced_contracts": candidate["produced_contracts"],
        "PROBLEMS": [candidate["problems"][0]["problem_id"]],
        "CONTRACT_DELTAS": list(candidate["deltas"]),
    }
    receipt_ref, _ = evidence(
        matrix_fixture["repo"],
        f"evidence/{task_id}/string-only-problems/terminal-receipt.json",
        receipt,
        "receipt with string-only problem IDs",
    )
    replace_terminal_receipt_ref(candidate, receipt_ref)
    from scripts.remaining_work_convergence import verify_matrix_identity_and_evidence
    with pytest.raises(ConvergenceMatrixError) as caught:
        verify_matrix_identity_and_evidence(document, seal(document), matrix_fixture["repo"])
    assert caught.value.code == "SELECTION_HANDOFF_MISMATCH"
