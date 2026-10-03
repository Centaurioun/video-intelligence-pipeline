from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "fixtures"))

from contract_transition_ledger import SOURCE_PATH, make_linear_contract_history


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def git_status(root: Path, *args: str) -> int:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
    ).returncode


def assert_object(root: Path, object_id: str, object_type: str) -> None:
    assert re.fullmatch(r"[0-9a-f]{40}", object_id)
    _ = git(root, "cat-file", "-e", f"{object_id}^{{{object_type}}}")
    assert git(root, "cat-file", "-t", object_id) == object_type


def test_linear_fixture_returns_resolvable_git_objects(tmp_path: Path) -> None:
    fixture = make_linear_contract_history(tmp_path / "linear")
    root = fixture["root"]
    assert {
        "root",
        "baseline_commit",
        "baseline_tree",
        "v1_blob",
        "b01_commit",
        "b01_tree",
        "v2_blob",
        "b02_commit",
        "b02_tree",
        "v3_blob",
        "overlay_commit",
        "overlay_blob",
        "ledger",
        "registry_by_id",
        "atlas_by_id",
    } <= fixture.keys()

    for commit_key in ("baseline_commit", "b01_commit", "b02_commit", "overlay_commit"):
        assert_object(root, fixture[commit_key], "commit")

    for tree_key in ("baseline_tree", "b01_tree", "b02_tree"):
        assert_object(root, fixture[tree_key], "tree")

    for blob_key in ("v1_blob", "v2_blob", "v3_blob", "overlay_blob"):
        assert_object(root, fixture[blob_key], "blob")

    assert git(root, "rev-parse", f'{fixture["baseline_commit"]}:{SOURCE_PATH}') == fixture["v1_blob"]
    assert git(root, "rev-parse", f'{fixture["b01_commit"]}:{SOURCE_PATH}') == fixture["v2_blob"]
    assert git(root, "rev-parse", f'{fixture["b02_commit"]}:{SOURCE_PATH}') == fixture["v3_blob"]
    assert git(root, "rev-parse", f'{fixture["overlay_commit"]}:') == fixture["overlay_tree"]
    assert git(root, "merge-base", "--is-ancestor", fixture["b01_commit"], fixture["b02_commit"]) == ""

    edge = fixture["ledger"]["edges"][1]
    dependency = edge["dependency_evidence"]
    assert dependency["commit"] == fixture["overlay_commit"]
    assert dependency["blob"] == fixture["overlay_blob"]
    assert dependency["dependency_head"] == fixture["b01_commit"]
    overlay = json.loads(git(root, "show", f'{dependency["commit"]}:{dependency["path"]}'))
    assert overlay["dependency_heads"]["H3-B01"] == fixture["b01_commit"]

    assert fixture["registry_by_id"]["persistent_index_indexer"]["fingerprint"] == fixture["v3_blob"]
    assert {node_id for node_id in fixture["atlas_by_id"]} == {"H3-B01", "H3-B02"}
    assert fixture["ledger"]["genesis_anchor"] == {
        "commit": fixture["baseline_commit"],
        "tree": fixture["baseline_tree"],
    }
    assert git(root, "rev-parse", f'{dependency["commit"]}^{{tree}}') == dependency["tree"]
    assert git(root, "rev-parse", f'{dependency["commit"]}:{dependency["path"]}') == dependency["blob"]
    assert git(root, "rev-parse", f'{dependency["base_commit"]}:{SOURCE_PATH}') == dependency["base_source_blob"] == fixture["v1_blob"]


def test_fixture_can_declare_a_wrong_source_path_with_real_objects(tmp_path: Path) -> None:
    fixture = make_linear_contract_history(tmp_path / "wrong-source-path", variant="wrong_source_path")
    edge = fixture["ledger"]["edges"][1]

    assert edge["source_path"] != SOURCE_PATH
    assert edge["source_blob"] == fixture["v3_blob"]
    assert git(fixture["root"], "rev-parse", f'{edge["candidate_commit"]}:{edge["source_path"]}') == fixture["v3_blob"]


def test_fixture_can_declare_a_wrong_tree_with_real_objects(tmp_path: Path) -> None:
    fixture = make_linear_contract_history(tmp_path / "wrong-tree", variant="wrong_declared_tree")
    edge = fixture["ledger"]["edges"][1]

    assert edge["candidate_tree"] == fixture["b01_tree"]
    assert edge["candidate_tree"] != git(fixture["root"], "rev-parse", f'{edge["candidate_commit"]}^{{tree}}')
    assert_object(fixture["root"], edge["candidate_tree"], "tree")


def test_fixture_can_pin_a_wrong_dependency_head_with_real_objects(tmp_path: Path) -> None:
    fixture = make_linear_contract_history(tmp_path / "wrong-dependency-head", variant="wrong_dependency_head")
    dependency = fixture["ledger"]["edges"][1]["dependency_evidence"]
    overlay = json.loads(git(fixture["root"], "show", f'{dependency["commit"]}:{dependency["path"]}'))

    assert dependency["dependency_head"] != fixture["b01_commit"]
    assert overlay["dependency_heads"]["H3-B01"] == dependency["dependency_head"]
    assert_object(fixture["root"], dependency["dependency_head"], "commit")


def test_fixture_can_make_an_unrelated_successor_with_real_objects(tmp_path: Path) -> None:
    fixture = make_linear_contract_history(tmp_path / "unrelated-successor", variant="unrelated_successor")
    edge = fixture["ledger"]["edges"][1]

    assert_object(fixture["root"], edge["candidate_commit"], "commit")
    assert git_status(fixture["root"], "merge-base", "--is-ancestor", fixture["b01_commit"], edge["candidate_commit"]) != 0
    assert git(fixture["root"], "rev-parse", f'{edge["candidate_commit"]}:{SOURCE_PATH}') == fixture["v3_blob"]


def test_fixture_can_make_two_successors_from_one_predecessor(tmp_path: Path) -> None:
    fixture = make_linear_contract_history(tmp_path / "two-successors", variant="two_successors")
    edges = fixture["ledger"]["edges"]

    assert len(edges) == 3
    assert edges[1]["predecessor_fingerprint"] == fixture["v2_blob"]
    assert edges[2]["predecessor_fingerprint"] == fixture["v2_blob"]
    assert edges[1]["candidate_commit"] != edges[2]["candidate_commit"]
    assert_object(fixture["root"], edges[1]["candidate_commit"], "commit")
    assert_object(fixture["root"], edges[2]["candidate_commit"], "commit")
    assert git(fixture["root"], "merge-base", "--is-ancestor", fixture["b01_commit"], edges[1]["candidate_commit"]) == ""
    assert git(fixture["root"], "merge-base", "--is-ancestor", fixture["b01_commit"], edges[2]["candidate_commit"]) == ""
    assert fixture["atlas_by_id"]["H3-B02-ALTERNATE"]["candidate_generation"]["sha"] == fixture["alternate_successor_commit"]
