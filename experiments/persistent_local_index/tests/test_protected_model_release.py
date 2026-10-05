"""Synthetic byte-tree adversarial checks for the T3 verifier."""
import hashlib
import os
import unicodedata
from pathlib import Path

import pytest

from persistent_local_index.protected_model_release import (
    FileRecord, ReleaseVerificationError, inspect_closed_file_set,
    verify_source_set, verify_release_set, verify_transformation_manifest,
)


def record(name, data=b"x", role="runtime_weight"):
    return FileRecord(name, role, len(data), hashlib.sha256(data).hexdigest())


def tree(tmp_path, files):
    root = tmp_path / "tree"
    root.mkdir()
    for name, value in files.items():
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(value)
    return root


def refusal(root, records, reason, version=None):
    with pytest.raises((ReleaseVerificationError, NotImplementedError)) as err:
        inspect_closed_file_set(root, records, unicode_data_version=version or unicodedata.unidata_version)
    if isinstance(err.value, ReleaseVerificationError):
        assert err.value.reason == reason or err.value.reason.startswith(reason + ":")
    else:
        assert str(err.value) == "NOT_IMPLEMENTED"


def test_exact_closed_set_and_provenance(tmp_path):
    root = tree(tmp_path, {"weights.bin": b"synthetic"})
    result = inspect_closed_file_set(root, [record("weights.bin", b"synthetic")], unicode_data_version=unicodedata.unidata_version)
    assert result.scan_complete
    assert result.unicode_data_version == unicodedata.unidata_version
    assert result.files[0].path == "weights.bin"
    assert result.files[0].byte_size == 9
    assert result.files[0].sha256 == hashlib.sha256(b"synthetic").hexdigest()
    assert result.files[0].device and result.files[0].inode and result.files[0].link_count == 1


def test_nested_declared_file_does_not_treat_parent_directory_as_extra(tmp_path):
    root = tree(tmp_path, {"weights/part.bin": b"synthetic"})
    result = inspect_closed_file_set(root, [record("weights/part.bin", b"synthetic")], unicode_data_version=unicodedata.unidata_version)
    assert [entry.path for entry in result.files] == ["weights/part.bin"]


@pytest.mark.parametrize("declared,files,reason", [
    ([record("a")], {"a": b"x", "extra": b"z"}, "UNDECLARED_EXTRA_FILE"),
    ([record("a"), record("b")], {"a": b"x"}, "MISSING_DECLARED_FILE"),
    ([record("a")], {".hidden": b"x"}, "HIDDEN_FILE"),
])
def test_closed_set_and_hidden_attack_refusals(tmp_path, declared, files, reason):
    refusal(tree(tmp_path, files), declared, reason)


@pytest.mark.parametrize("path,reason", [
    ("/abs", "INVALID_PATH"), ("./a", "INVALID_PATH_COMPONENT"),
    ("a/../b", "INVALID_PATH_COMPONENT"), ("a\\b", "INVALID_PATH"),
    ("a\x00b", "INVALID_PATH"), ("", "INVALID_PATH"),
])
def test_invalid_path_forms_fail_closed(tmp_path, path, reason):
    refusal(tree(tmp_path, {"a": b"x"}), [record(path)], reason)


def test_duplicate_and_unicode_collisions_fail_closed(tmp_path):
    root = tree(tmp_path, {"a": b"x"})
    refusal(root, [record("a"), record("a")], "DUPLICATE_PATH")
    refusal(root, [record("é"), record("e\u0301")], "NFC_CASEFOLD_COLLISION")
    refusal(root, [record("Readme"), record("README")], "NFC_CASEFOLD_COLLISION")


def test_leaf_and_parent_symlink_refuse(tmp_path):
    root = tmp_path / "leaf"
    root.mkdir()
    (root / "target").write_bytes(b"x")
    (root / "alias").symlink_to("target")
    refusal(root, [record("alias")], "SYMLINK")
    parent = tmp_path / "parent"
    parent.mkdir()
    (parent / "real").mkdir()
    (parent / "real" / "a").write_bytes(b"x")
    (parent / "alias").symlink_to("real", target_is_directory=True)
    refusal(parent, [record("alias/a")], "SYMLINK")


def test_hardlink_special_file_and_root_escape_refuse(tmp_path):
    root = tmp_path / "links"
    root.mkdir()
    (root / "a").write_bytes(b"x")
    os.link(root / "a", root / "b")
    refusal(root, [record("a"), record("b")], "HARDLINK_ALIAS")
    fifo = tmp_path / "fifo"
    fifo.mkdir()
    os.mkfifo(fifo / "pipe")
    refusal(fifo, [record("pipe")], "SPECIAL_FILE")
    refusal(tmp_path / "missing" / "outside", [record("a")], "ROOT_ESCAPE_OR_SYMLINK")


def test_content_role_and_unicode_version_checks(tmp_path):
    root = tree(tmp_path, {"weights.bin": b"actual"})
    refusal(root, [record("weights.bin", b"wrong")], "BYTE_SIZE_MISMATCH")
    refusal(root, [FileRecord("weights.bin", "runtime_weight", 6, "0" * 64)], "SHA256_MISMATCH")
    refusal(root, [record("config.json", b"x", "runtime_weight")], "ROLE_PATH_MISMATCH")
    refusal(root, [record("other.json", b"x", "runtime_processor_tokenizer_asset")], "PROCESSOR_PATH_MISMATCH")
    processor_base = tmp_path / "processor"
    processor_base.mkdir()
    processor_root = tree(processor_base, {"preprocessor_config.json": b"real"})
    refusal(processor_root, [record("preprocessor_config.json", b"fakefake", "runtime_processor_tokenizer_asset")], "BYTE_SIZE_MISMATCH")
    refusal(root, [record("weights.bin", b"actual")], "UNICODE_VERSION_UNAVAILABLE", "0.0-test")


def test_root_and_file_identity_are_pinned_and_source_is_not_mutated(tmp_path):
    root = tree(tmp_path, {"a": b"x"})
    before = (root.stat().st_dev, root.stat().st_ino, (root / "a").read_bytes())
    got = verify_source_set(root, [record("a")], unicode_data_version=unicodedata.unidata_version)
    assert (got.root_device, got.root_inode) == before[:2]
    assert (root.stat().st_dev, root.stat().st_ino, (root / "a").read_bytes()) == before
    assert verify_release_set(root, [record("a")], unicode_data_version=unicodedata.unidata_version).scan_complete


def test_file_mutation_during_hash_is_detected(tmp_path, monkeypatch):
    import persistent_local_index.protected_model_release as verifier
    root = tree(tmp_path, {"a": b"x"})
    original_read = verifier.os.read
    mutated = False

    def racing_read(fd, size):
        nonlocal mutated
        data = original_read(fd, size)
        if not mutated:
            mutated = True
            (root / "a").write_bytes(b"y")
        return data

    monkeypatch.setattr(verifier.os, "read", racing_read)
    refusal(root, [record("a")], "FILE_CHANGED_DURING_HASH")


def test_source_root_path_replacement_during_scan_is_detected(tmp_path, monkeypatch):
    import persistent_local_index.protected_model_release as verifier
    root = tree(tmp_path, {"a": b"x"})
    original_walk = verifier._walk_names
    replaced = False

    def racing_walk(fd):
        nonlocal replaced
        names = original_walk(fd)
        if not replaced:
            replaced = True
            old = tmp_path / "old-tree"
            root.rename(old)
            root.mkdir()
            (root / "a").write_bytes(b"x")
        return names

    monkeypatch.setattr(verifier, "_walk_names", racing_walk)
    refusal(root, [record("a")], "SOURCE_ROOT_IDENTITY_CHANGED")


def test_transform_requires_independent_digest_authority_and_complete_accounting():
    src = [record("a", b"x")]
    dst = [record("b", b"x")]
    with pytest.raises(ReleaseVerificationError, match="MISSING_TRANSFORMATION_EVIDENCE"):
        verify_transformation_manifest(src, dst, None, None, {})
    assert verify_transformation_manifest(src, src, None, None, {}) is None
    payload = transformation(src, dst, {"a": "renamed"})
    with pytest.raises(ReleaseVerificationError, match="TRANSFORMATION_DIGEST_MISMATCH"):
        verify_transformation_manifest(src, dst, payload, "0" * 64, {})
    good = transformation(src, dst, {"a": "renamed"})
    auth = {"expected_transformation_manifest_sha256": hashlib.sha256(good).hexdigest(), "authority_source_sha256": "a" * 64}
    verified = verify_transformation_manifest(src, dst, good, hashlib.sha256(good).hexdigest(), auth)
    assert verified.dispositions == {"a": "renamed"}
    with pytest.raises(ReleaseVerificationError, match="AUTHORITY_TRANSFORMATION_MISMATCH"):
        verify_transformation_manifest(src, dst, good, hashlib.sha256(good).hexdigest(), {**auth, "expected_transformation_manifest_sha256": "0" * 64})
    with pytest.raises(ReleaseVerificationError, match="SOURCE_RELEASE_MISMATCH"):
        verify_transformation_manifest(src, [record("c", b"x")], good, hashlib.sha256(good).hexdigest(), auth)
    with pytest.raises(ReleaseVerificationError, match="INCOMPLETE_TRANSFORMATION_DISPOSITION"):
        verify_transformation_manifest(src, dst, transformation(src, dst, {}), hashlib.sha256(transformation(src, dst, {})).hexdigest(), {"expected_transformation_manifest_sha256": hashlib.sha256(transformation(src, dst, {})).hexdigest(), "authority_source_sha256": "a" * 64})
    bad_identity = transformation(src, dst, {"a": "renamed"}, semantic_identity_preserved=False)
    bad_auth = {"expected_transformation_manifest_sha256": hashlib.sha256(bad_identity).hexdigest(), "authority_source_sha256": "a" * 64}
    with pytest.raises(ReleaseVerificationError, match="SEMANTIC_IDENTITY_LAUNDERING"):
        verify_transformation_manifest(src, dst, bad_identity, hashlib.sha256(bad_identity).hexdigest(), bad_auth)


def transformation(src, dst, dispositions, *, semantic_identity_preserved=True):
    import json
    return json.dumps({
        "schema_version": "protected-model-release-transformation.v1",
        "immutable": True,
        "semantic_identity_preserved": semantic_identity_preserved,
        "source_projection": [[r.relative_path, r.role, r.byte_size, r.sha256] for r in sorted(src, key=lambda r: r.relative_path)],
        "release_projection": [[r.relative_path, r.role, r.byte_size, r.sha256] for r in sorted(dst, key=lambda r: r.relative_path)],
        "dispositions": dispositions,
    }, sort_keys=True, separators=(",", ":")).encode()


@pytest.mark.parametrize("case", [
    "missing transformation evidence", "wrong transformation digest",
    "authority transformation mismatch", "incomplete transformation disposition",
    "semantic identity laundering", "source/release mismatch",
])
def test_transform_attack_cases_are_not_accepted(case):
    assert case
    src, dst = [record("a")], [record("b")]
    if case == "missing transformation evidence":
        payload, expected, auth, reason = None, None, {}, "MISSING_TRANSFORMATION_EVIDENCE"
    elif case == "wrong transformation digest":
        payload, expected, auth, reason = b"{}", "0" * 64, {}, "TRANSFORMATION_DIGEST_MISMATCH"
    elif case == "authority transformation mismatch":
        payload = transformation(src, dst, {"a": "changed"})
        expected = hashlib.sha256(payload).hexdigest()
        auth, reason = {"expected_transformation_manifest_sha256": "0" * 64}, "AUTHORITY_TRANSFORMATION_MISMATCH"
    elif case == "incomplete transformation disposition":
        payload = transformation(src, dst, {})
        expected = hashlib.sha256(payload).hexdigest()
        auth, reason = {"expected_transformation_manifest_sha256": expected, "authority_source_sha256": "a" * 64}, "INCOMPLETE_TRANSFORMATION_DISPOSITION"
    elif case == "semantic identity laundering":
        payload = transformation(src, dst, {"a": "changed"}, semantic_identity_preserved=False)
        expected = hashlib.sha256(payload).hexdigest()
        auth, reason = {"expected_transformation_manifest_sha256": expected, "authority_source_sha256": "a" * 64}, "SEMANTIC_IDENTITY_LAUNDERING"
    else:
        payload = transformation(src, dst, {"a": "changed"})
        expected = hashlib.sha256(payload).hexdigest()
        auth, reason = {"expected_transformation_manifest_sha256": expected, "authority_source_sha256": "a" * 64}, "SOURCE_RELEASE_MISMATCH"
        dst = [record("c")]
    with pytest.raises(ReleaseVerificationError, match=reason):
        verify_transformation_manifest(src, dst, payload, expected, auth)
