"""Adversarial check: refused N4B validation must not publish Git objects."""
import subprocess

import pytest

pytest_plugins = ["tests.gate0.unit.test_evidence_seal"]
from tests.gate0.unit import test_evidence_seal as helpers


def _object_ids(root):
    result = subprocess.run(
        ("git", "cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype)"),
        cwd=root, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    return dict(line.split(" ", 1) for line in result.stdout.decode("ascii").splitlines())


def test_refused_seal_publishes_no_partial_objects(n4b_case, monkeypatch):
    module = helpers._seal_module()
    before = _object_ids(n4b_case["root"])
    helpers._install_tree_drift(module, n4b_case, monkeypatch, "extra-path")
    with pytest.raises(helpers.EvidenceDagError):
        module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    after = _object_ids(n4b_case["root"])
    added = {oid: kind for oid, kind in after.items() if oid not in before}
    assert not added, f"refusal left {len(added)} new Git objects by type: {added}"


def test_successful_b_matches_independent_fixed_contract(n4b_case):
    module = helpers._seal_module()
    expected = {
        "S9/executable-code-region.bin": "executable_code_region_bytes",
        "S9/Info.plist": "info_plist_bytes",
        "S9/CodeResources": "code_resources_bytes",
        "S9/superblob-index.bin": "superblob_index_bytes",
        "S9/CodeDirectory": "code_directory_bytes",
        "S9/Entitlements.blob": "entitlements_blob_bytes",
        "S9/DER-Entitlements.blob": "der_entitlements_blob_bytes",
        "S9/identity.json": "canonical_identity_json_bytes",
    }
    result = module.seal_n4b(n4b_case["s7"], n4b_case["handoff"])
    parent = helpers.git_mod.commit_parent(result.commit_sha)
    assert parent == n4b_case["s7"].commit_sha
    before = helpers._tree_entries(n4b_case["s7"].commit_sha, n4b_case["root"])
    after = helpers._tree_entries(result.commit_sha, n4b_case["root"])
    assert set(after) - set(before) == set(expected)
    assert not (set(before) - set(after))
    assert {path: after[path] for path in before} == before
    for path, field_name in expected.items():
        mode, kind, oid = after[path]
        assert (mode, kind) == ("100644", "blob")
        readback = subprocess.run(
            ("git", "cat-file", "blob", oid), cwd=n4b_case["root"],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ).stdout
        assert readback == getattr(n4b_case["handoff"].projection, field_name)
    identity = after["S9/identity.json"][2]
    identity_bytes = subprocess.run(
        ("git", "cat-file", "blob", identity), cwd=n4b_case["root"],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout
    assert result.commit_sha.encode("ascii") not in identity_bytes
    assert result.tree_sha.encode("ascii") not in identity_bytes
