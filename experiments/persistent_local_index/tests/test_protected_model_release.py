"""Synthetic byte-tree adversarial checks for the T3 verifier."""
import hashlib
import os
import socket
import unicodedata
from dataclasses import replace
from pathlib import Path

import pytest

from persistent_local_index.protected_model_release import (
    FileRecord, ReleaseVerificationError, VerifiedFileSet, inspect_closed_file_set,
    verify_source_set, verify_release_set, verify_transformation_authority,
    verify_transformation_manifest,
)
from persistent_local_index.model_release_manifest import (
    compute_release_file_set_digest, compute_role_assignment_digest,
    compute_source_file_set_digest, compute_weight_set_manifest_digest,
)
from persistent_local_index.model_space import SemanticSpace, semantic_space_id

_BY_DIGEST = {}


def record(name, data=b"x", role="runtime_weight"):
    digest = hashlib.sha256(data).hexdigest()
    _BY_DIGEST[digest] = data
    return FileRecord(name, role, len(data), digest)


def _synthetic_manifest(records):
    import persistent_local_index.model_release_manifest as release_manifest
    values = [{"relative_path": item.relative_path, "role": item.role, "byte_size": item.byte_size, "sha256": item.sha256} for item in records]
    manifest = {
        "source_file_set": values, "release_file_set": values,
        "source_file_set_digest": release_manifest.compute_source_file_set_digest(values),
        "release_file_set_digest": release_manifest.compute_release_file_set_digest(values),
        "full_release_manifest_digest": "0" * 64,
    }
    manifest["full_release_manifest_digest"] = release_manifest.compute_full_release_manifest_digest(manifest)
    return manifest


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
    sock_root = Path("/private/tmp") / f"t3-socket-{os.getpid()}"
    sock_root.mkdir()
    sock = socket.socket(socket.AF_UNIX)
    try:
        sock.bind(str(sock_root / "sock"))
        refusal(sock_root, [record("sock")], "SPECIAL_FILE")
    finally:
        sock.close()
        (sock_root / "sock").unlink(missing_ok=True)
        sock_root.rmdir()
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


def test_unsupported_nofollow_platform_fails_closed(tmp_path, monkeypatch):
    import persistent_local_index.protected_model_release as verifier
    root = tree(tmp_path, {"a": b"x"})
    monkeypatch.setattr(verifier, "_OPEN_SUPPORTS_DIR_FD", False)
    refusal(root, [record("a")], "NOFOLLOW_DIRFD_UNSUPPORTED")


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
    with pytest.raises(ReleaseVerificationError) as err:
        inspect_closed_file_set(root, [record("a")], unicode_data_version=unicodedata.unidata_version)
    assert err.value.reason in {"SOURCE_ROOT_IDENTITY_CHANGED", "TREE_CHANGED_DURING_VERIFICATION"}


def test_nested_directory_replacement_after_open_is_detected(tmp_path, monkeypatch):
    import persistent_local_index.protected_model_release as verifier
    root = tree(tmp_path, {"nested/a": b"x"})
    original_open = verifier.os.open
    replaced = False

    def racing_open(path, *args, **kwargs):
        nonlocal replaced
        fd = original_open(path, *args, **kwargs)
        if path == "nested" and kwargs.get("dir_fd") is not None and not replaced:
            replaced = True
            (root / "nested").rename(root / "old-nested")
            (root / "nested").mkdir()
            (root / "nested" / "a").write_bytes(b"x")
        return fd

    monkeypatch.setattr(verifier.os, "open", racing_open)
    with pytest.raises(ReleaseVerificationError, match="DIRECTORY_PATH_CHANGED"):
        inspect_closed_file_set(root, [record("nested/a")], unicode_data_version=unicodedata.unidata_version)


def test_transient_nested_directory_swap_during_leaf_open_is_detected(tmp_path, monkeypatch):
    import persistent_local_index.protected_model_release as verifier
    root = tree(tmp_path, {"nested/a": b"x"})
    original_open = verifier.os.open
    nested_open_count = 0

    def racing_open(path, *args, **kwargs):
        nonlocal nested_open_count
        if path == "nested" and kwargs.get("dir_fd") is not None:
            nested_open_count += 1
            if nested_open_count == 2:
                original_dir = root / "original-nested"
                replacement_dir = root / "nested"
                replacement_dir.rename(original_dir)
                replacement_dir.mkdir()
                (replacement_dir / "a").write_bytes(b"x")
                fd = original_open(path, *args, **kwargs)
                replacement_dir.rename(root / "temporary-replacement")
                original_dir.rename(root / "nested")
                return fd
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(verifier.os, "open", racing_open)
    with pytest.raises(ReleaseVerificationError, match="PARENT_DIRECTORY_IDENTITY_CHANGED"):
        inspect_closed_file_set(root, [record("nested/a")], unicode_data_version=unicodedata.unidata_version)


def verified_set(tmp_path, records, name):
    root = tmp_path / name
    root.mkdir()
    processor_paths = ("config.json", "preprocessor_config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "spiece.model")
    if not any(rec.relative_path in processor_paths for rec in records):
        records = list(records) + [record(path, ("synthetic-" + path).encode(), "runtime_processor_tokenizer_asset") for path in processor_paths]
    for rec in records:
        p = root / rec.relative_path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(_BY_DIGEST[rec.sha256])
    return verify_source_set(root, records, unicode_data_version=unicodedata.unidata_version)


def transform_bytes(src, dst, dispositions, *, semantic_identity_preserved=True):
    import json
    from persistent_local_index.protected_model_release import _record_objects
    src_records = [(f.path, f.role, f.byte_size, f.sha256) for f in src.files]
    dst_records = [(f.path, f.role, f.byte_size, f.sha256) for f in dst.files]
    src_objects, dst_objects = _record_objects(src_records), _record_objects(dst_records)
    weight_records = [x for x in src_objects if x["role"] == "runtime_weight"]
    processor_paths = ("config.json", "preprocessor_config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "spiece.model")
    processor_by_path = {x["relative_path"]: x for x in src_objects if x["role"] == "runtime_processor_tokenizer_asset"}
    processor_hash = hashlib.sha256()
    for path in sorted(processor_paths):
        processor_hash.update(path.encode("utf-8") + b"\0" + processor_by_path[path]["sha256"].encode("ascii") + b"\n")
    processor_digest = processor_hash.hexdigest()
    image_digest = processor_by_path["preprocessor_config.json"]["sha256"]
    raw_digest = weight_records[0]["sha256"] if len(weight_records) == 1 else None
    space_id = semantic_space_id(SemanticSpace("synthetic-model", "a" * 40, raw_digest or "0" * 64, processor_digest, image_digest, "padding=max_length", 768, "float32", "l2"))
    dispositions = dict(dispositions)
    for path in processor_paths:
        dispositions.setdefault(path, f"copy:{path}")
    identity = {
        "model_identity": "synthetic-model",
        "frozen_revision": "a" * 40,
        "raw_weights_content_sha256": raw_digest,
        "weight_set_manifest_digest": compute_weight_set_manifest_digest(weight_records),
        "processor_digest": processor_digest,
        "image_preprocessing_digest": image_digest,
        "space_id": space_id,
        "role_assignment_digest": compute_role_assignment_digest(dst_objects),
    }
    return json.dumps({
        "schema_version": "protected-model-release-transformation.v1",
        "immutable": True,
        "rule": "copy-or-omit-v1",
        "semantic_identity_preserved": semantic_identity_preserved,
        "source_projection": [list(x) for x in src_records],
        "release_projection": [list(x) for x in dst_records],
        "source_file_set_digest": compute_source_file_set_digest(src_objects),
        "release_file_set_digest": compute_release_file_set_digest(dst_objects),
        **identity,
        "dispositions": dispositions,
    }, sort_keys=True, separators=(",", ":")).encode()


def authority_for(payload, src, dst, *, ref="owner://approved/transform-1", expected_space_id=None):
    import json
    from persistent_local_index.protected_model_release import _record_objects
    src_objects = _record_objects([(f.path, f.role, f.byte_size, f.sha256) for f in src.files])
    dst_objects = _record_objects([(f.path, f.role, f.byte_size, f.sha256) for f in dst.files])
    weight_records = [x for x in src_objects if x["role"] == "runtime_weight"]
    processor_by_path = {x["relative_path"]: x for x in src_objects if x["role"] == "runtime_processor_tokenizer_asset"}
    processor_hash = hashlib.sha256()
    for path in sorted(("config.json", "preprocessor_config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "spiece.model")):
        processor_hash.update(path.encode("utf-8") + b"\0" + processor_by_path[path]["sha256"].encode("ascii") + b"\n")
    processor_digest = processor_hash.hexdigest()
    image_digest = processor_by_path["preprocessor_config.json"]["sha256"]
    raw_digest = weight_records[0]["sha256"] if len(weight_records) == 1 else None
    value = {
        "schema_version": "protected-model-release-transformation-authority.v1",
        "authority_source_ref": ref,
        "status": "OWNER_AUTHORIZED",
        "immutable": True,
        "expected_transformation_manifest_sha256": hashlib.sha256(payload).hexdigest(),
        "expected_source_file_set_digest": compute_source_file_set_digest(src_objects),
        "expected_release_file_set_digest": compute_release_file_set_digest(dst_objects),
        "expected_model_identity": "synthetic-model",
        "expected_frozen_revision": "a" * 40,
        "expected_raw_weights_content_sha256": raw_digest,
        "expected_weight_set_manifest_digest": compute_weight_set_manifest_digest(weight_records),
        "expected_processor_digest": processor_digest,
        "expected_image_preprocessing_digest": image_digest,
        "expected_space_id": expected_space_id or semantic_space_id(SemanticSpace("synthetic-model", "a" * 40, raw_digest or "0" * 64, processor_digest, image_digest, "padding=max_length", 768, "float32", "l2")),
        "expected_role_assignment_digest": compute_role_assignment_digest(dst_objects),
    }
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    selection_authority = {
        "authority_source_ref": ref,
        "authority_source_sha256": hashlib.sha256(raw).hexdigest(),
        "expected_schema_version": "protected-model-release-manifest.v2",
        "expected_model_identity": value["expected_model_identity"],
        "expected_frozen_revision": value["expected_frozen_revision"],
        "expected_raw_weights_content_sha256": value["expected_raw_weights_content_sha256"],
        "expected_weight_set_manifest_digest": value["expected_weight_set_manifest_digest"],
        "expected_processor_digest": value["expected_processor_digest"],
        "expected_image_preprocessing_digest": value["expected_image_preprocessing_digest"],
        "expected_space_id": value["expected_space_id"],
        "expected_role_assignment_digest": value["expected_role_assignment_digest"],
        "expected_source_file_set_digest": value["expected_source_file_set_digest"],
        "expected_release_file_set_digest": value["expected_release_file_set_digest"],
        "expected_transformation_manifest_sha256": value["expected_transformation_manifest_sha256"],
    }
    def resolve_authority_source(source_ref):
        if source_ref != ref:
            raise KeyError(source_ref)
        return raw
    return verify_transformation_authority(
        selection_authority, resolve_authority_source=resolve_authority_source
    )


def _selection_authority_for(raw, *, ref="owner://approved/transform-1", **overrides):
    import json
    value = json.loads(raw)
    binding = {
        "authority_source_ref": ref,
        "authority_source_sha256": hashlib.sha256(raw).hexdigest(),
        "expected_schema_version": "protected-model-release-manifest.v2",
        "expected_model_identity": value["expected_model_identity"],
        "expected_frozen_revision": value["expected_frozen_revision"],
        "expected_raw_weights_content_sha256": value["expected_raw_weights_content_sha256"],
        "expected_weight_set_manifest_digest": value["expected_weight_set_manifest_digest"],
        "expected_processor_digest": value["expected_processor_digest"],
        "expected_image_preprocessing_digest": value["expected_image_preprocessing_digest"],
        "expected_space_id": value["expected_space_id"],
        "expected_role_assignment_digest": value["expected_role_assignment_digest"],
        "expected_source_file_set_digest": value["expected_source_file_set_digest"],
        "expected_release_file_set_digest": value["expected_release_file_set_digest"],
        "expected_transformation_manifest_sha256": value["expected_transformation_manifest_sha256"],
    }
    binding.update(overrides)
    return binding


def _memory_authority_resolver(ref, raw):
    def resolve(source_ref):
        if source_ref != ref:
            raise KeyError(source_ref)
        return raw
    return resolve


def test_authority_requires_a_trusted_resolver_and_independent_digest_binding():
    import json
    raw = json.dumps({
        "schema_version": "protected-model-release-transformation-authority.v1",
        "authority_source_ref": "caller://self-authored",
        "status": "OWNER_AUTHORIZED", "immutable": True,
        "expected_transformation_manifest_sha256": "1" * 64,
        "expected_source_file_set_digest": "2" * 64,
        "expected_release_file_set_digest": "3" * 64,
        "expected_model_identity": "caller-model", "expected_frozen_revision": "a" * 40,
        "expected_raw_weights_content_sha256": "4" * 64,
        "expected_weight_set_manifest_digest": "5" * 64,
        "expected_processor_digest": "6" * 64,
        "expected_image_preprocessing_digest": "7" * 64,
        "expected_space_id": "8" * 64, "expected_role_assignment_digest": "9" * 64,
    }, sort_keys=True, separators=(",", ":")).encode()
    caller_digest = hashlib.sha256(raw).hexdigest()
    caller_selection = _selection_authority_for(raw, ref="caller://self-authored")
    resolver = _memory_authority_resolver("caller://self-authored", raw)
    with pytest.raises(ReleaseVerificationError, match="TRUSTED_AUTHORITY_RESOLVER_REQUIRED"):
        verify_transformation_authority(caller_selection, resolve_authority_source=None)
    with pytest.raises(ReleaseVerificationError, match="AUTHORITY_SOURCE_NOT_RESOLVED"):
        verify_transformation_authority(caller_selection, resolve_authority_source=lambda ref: (_ for _ in ()).throw(KeyError(ref)))
    wrong_pin = {**caller_selection, "authority_source_sha256": "f" * 64}
    with pytest.raises(ReleaseVerificationError, match="AUTHORITY_DIGEST_MISMATCH"):
        verify_transformation_authority(wrong_pin, resolve_authority_source=resolver)
    # A self-computed payload digest alone has no effect unless the separately supplied
    # selection-authority binding independently pins it.
    self_pin_without_binding = {**caller_selection, "authority_source_sha256": "0" * 64}
    assert caller_digest != self_pin_without_binding["authority_source_sha256"]
    with pytest.raises(ReleaseVerificationError, match="AUTHORITY_DIGEST_MISMATCH"):
        verify_transformation_authority(self_pin_without_binding, resolve_authority_source=resolver)


def test_authority_source_reference_and_expectations_match_selection_binding(tmp_path):
    import json
    src, dst = verified_set(tmp_path, [record("a")], "authority-bind-src"), verified_set(tmp_path, [record("b")], "authority-bind-dst")
    payload = transform_bytes(src, dst, {"a": "copy:b"})
    auth = authority_for(payload, src, dst)
    original = json.dumps(dict(auth.expected), sort_keys=True, separators=(",", ":")).encode()
    selection = _selection_authority_for(original, ref=auth.authority_ref)

    with pytest.raises(ReleaseVerificationError, match="AUTHORITY_SOURCE_NOT_RESOLVED"):
        verify_transformation_authority({**selection, "authority_source_ref": "owner://unknown"}, resolve_authority_source=_memory_authority_resolver(auth.authority_ref, original))

    wrong_ref_doc = json.loads(original)
    wrong_ref_doc["authority_source_ref"] = "owner://payload-ref-mismatch"
    wrong_ref = json.dumps(wrong_ref_doc, sort_keys=True, separators=(",", ":")).encode()
    with pytest.raises(ReleaseVerificationError, match="AUTHORITY_REFERENCE_MISMATCH"):
        verify_transformation_authority(
            {**selection, "authority_source_sha256": hashlib.sha256(wrong_ref).hexdigest()},
            resolve_authority_source=_memory_authority_resolver(auth.authority_ref, wrong_ref),
        )

    changed = json.loads(original)
    changed["expected_model_identity"] = "different-model"
    changed_bytes = json.dumps(changed, sort_keys=True, separators=(",", ":")).encode()
    with pytest.raises(ReleaseVerificationError, match="AUTHORITY_EXPECTATION_BINDING_MISMATCH"):
        verify_transformation_authority(
            {**selection, "authority_source_sha256": hashlib.sha256(changed_bytes).hexdigest()},
            resolve_authority_source=_memory_authority_resolver(auth.authority_ref, changed_bytes),
        )


def test_transform_requires_independent_digest_authority_and_complete_accounting(tmp_path):
    src = [record("a", b"x")]
    dst = [record("b", b"x")]
    src_set, dst_set = verified_set(tmp_path, src, "src"), verified_set(tmp_path, dst, "dst")
    with pytest.raises(ReleaseVerificationError, match="MISSING_TRANSFORMATION_EVIDENCE"):
        verify_transformation_manifest(src_set, dst_set, None, None, None)
    assert verify_transformation_manifest(src_set, src_set, None, None, None) is None
    payload = transform_bytes(src_set, dst_set, {"a": "copy:b"})
    with pytest.raises(ReleaseVerificationError, match="TRANSFORMATION_DIGEST_MISMATCH"):
        verify_transformation_manifest(src_set, dst_set, payload, "0" * 64, None)
    good = transform_bytes(src_set, dst_set, {"a": "copy:b"})
    auth = authority_for(good, src_set, dst_set)
    verified = verify_transformation_manifest(src_set, dst_set, good, hashlib.sha256(good).hexdigest(), auth)
    assert verified.dispositions["a"] == "copy:b"
    with pytest.raises(ReleaseVerificationError, match="AUTHORITY_TRANSFORMATION_MISMATCH"):
        swapped = good + b" "
        verify_transformation_manifest(src_set, dst_set, swapped, hashlib.sha256(swapped).hexdigest(), auth)
    with pytest.raises(ReleaseVerificationError, match="SOURCE_RELEASE_MISMATCH"):
        third = verified_set(tmp_path, [record("c", b"x")], "third")
        verify_transformation_manifest(src_set, third, good, hashlib.sha256(good).hexdigest(), auth)
    with pytest.raises(ReleaseVerificationError, match="INCOMPLETE_TRANSFORMATION_DISPOSITION"):
        incomplete = transform_bytes(src_set, dst_set, {})
        verify_transformation_manifest(src_set, dst_set, incomplete, hashlib.sha256(incomplete).hexdigest(), authority_for(incomplete, src_set, dst_set))
    bad_identity = transform_bytes(src_set, dst_set, {"a": "copy:b"}, semantic_identity_preserved=False)
    with pytest.raises(ReleaseVerificationError, match="SEMANTIC_IDENTITY_LAUNDERING"):
        verify_transformation_manifest(src_set, dst_set, bad_identity, hashlib.sha256(bad_identity).hexdigest(), authority_for(bad_identity, src_set, dst_set))


def test_authority_digest_pins_reference_and_expectations(tmp_path):
    src, dst = verified_set(tmp_path, [record("a")], "authority-src"), verified_set(tmp_path, [record("b")], "authority-dst")
    payload = transform_bytes(src, dst, {"a": "copy:b"})
    auth = authority_for(payload, src, dst)
    import json
    original_raw = json.dumps(dict(auth.expected), sort_keys=True, separators=(",", ":")).encode()
    swapped_ref = dict(auth.expected)
    swapped_ref["authority_source_ref"] = "owner://swapped"
    swapped_bytes = json.dumps(swapped_ref, sort_keys=True, separators=(",", ":")).encode()
    with pytest.raises(ReleaseVerificationError, match="AUTHORITY_DIGEST_MISMATCH"):
        verify_transformation_authority(
            _selection_authority_for(original_raw, ref=auth.authority_ref),
            resolve_authority_source=_memory_authority_resolver(auth.authority_ref, swapped_bytes),
        )
    tampered = dict(auth.expected)
    tampered["expected_release_file_set_digest"] = "f" * 64
    raw = json.dumps(tampered, sort_keys=True, separators=(",", ":")).encode()
    selection = _selection_authority_for(original_raw, ref=auth.authority_ref)
    selection["authority_source_sha256"] = hashlib.sha256(raw).hexdigest()
    with pytest.raises(ReleaseVerificationError, match="AUTHORITY_EXPECTATION_BINDING_MISMATCH"):
        verify_transformation_authority(
            selection, resolve_authority_source=_memory_authority_resolver(auth.authority_ref, raw)
        )


def test_verified_result_dataclasses_cannot_be_forged_or_modified(tmp_path):
    from dataclasses import FrozenInstanceError
    from persistent_local_index.protected_model_release import VerifiedFile
    src = verified_set(tmp_path, [record("a")], "sealed-src")
    dst = verified_set(tmp_path, [record("b")], "sealed-dst")
    payload = transform_bytes(src, dst, {"a": "copy:b"})
    auth = authority_for(payload, src, dst)
    with pytest.raises(TypeError):
        auth.expected["expected_model_identity"] = "changed"
    with pytest.raises(FrozenInstanceError):
        auth.authority_ref = "owner://changed"
    forged = VerifiedFileSet(src.root, src.root_device, src.root_inode, (VerifiedFile("a", "runtime_weight", 1, "0" * 64, 1, 2, 1),), True, src.unicode_data_version)
    with pytest.raises(ReleaseVerificationError, match="SOURCE_RELEASE_NOT_VERIFIED"):
        verify_transformation_manifest(forged, dst, payload, hashlib.sha256(payload).hexdigest(), auth)
    modified = replace(src, files=(replace(src.files[0], sha256="0" * 64),))
    with pytest.raises(ReleaseVerificationError, match="SOURCE_RELEASE_NOT_VERIFIED"):
        verify_transformation_manifest(modified, dst, payload, hashlib.sha256(payload).hexdigest(), auth)
    forged_auth = replace(auth, expected={**auth.expected, "expected_release_file_set_digest": "0" * 64})
    with pytest.raises(ReleaseVerificationError, match="MISSING_VERIFIED_INDEPENDENT_AUTHORITY"):
        verify_transformation_manifest(src, dst, payload, hashlib.sha256(payload).hexdigest(), forged_auth)


def test_copy_or_omit_rejects_changed_copied_bytes(tmp_path):
    src = verified_set(tmp_path, [record("a", b"x")], "copy-bytes-src")
    dst = verified_set(tmp_path, [record("b", b"different")], "copy-bytes-dst")
    payload = transform_bytes(src, dst, {"a": "copy:b"})
    with pytest.raises(ReleaseVerificationError, match="TRANSFORMATION_COPIED_BYTES_MISMATCH"):
        verify_transformation_manifest(src, dst, payload, hashlib.sha256(payload).hexdigest(), authority_for(payload, src, dst))


def test_every_omitted_source_record_needs_a_disposition_and_release_copy(tmp_path):
    src = verified_set(tmp_path, [record("a"), record("removed", role="auxiliary_evidence")], "omit-src")
    dst = verified_set(tmp_path, [record("b")], "omit-dst")
    payload = transform_bytes(src, dst, {"a": "copy:b", "removed": "omit:auxiliary_evidence_only"})
    result = verify_transformation_manifest(src, dst, payload, hashlib.sha256(payload).hexdigest(), authority_for(payload, src, dst))
    assert result.dispositions["removed"] == "omit:auxiliary_evidence_only"


def test_transformation_cannot_omit_weight_or_processor_identity(tmp_path):
    src = verified_set(tmp_path, [record("a"), record("processor.bin", role="auxiliary_evidence")], "identity-src")
    dst = verified_set(tmp_path, [record("processor.bin", role="auxiliary_evidence")], "identity-dst")
    payload = transform_bytes(src, dst, {"a": "omit:owner_authorized_auxiliary_exclusion", "processor.bin": "copy:processor.bin"})
    with pytest.raises(ReleaseVerificationError, match="SEMANTIC_IDENTITY_LAUNDERING"):
        verify_transformation_manifest(src, dst, payload, hashlib.sha256(payload).hexdigest(), authority_for(payload, src, dst))


def test_semantic_space_id_is_recomputed_not_trusted_from_transform(tmp_path):
    import json
    src, dst = verified_set(tmp_path, [record("a")], "space-src"), verified_set(tmp_path, [record("b")], "space-dst")
    value = json.loads(transform_bytes(src, dst, {"a": "copy:b"}))
    value["space_id"] = "1" * 64
    payload = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    authority = authority_for(payload, src, dst, expected_space_id="1" * 64)
    with pytest.raises(ReleaseVerificationError, match="SEMANTIC_IDENTITY_LAUNDERING"):
        verify_transformation_manifest(src, dst, payload, hashlib.sha256(payload).hexdigest(), authority)


def test_processor_preprocessor_swap_is_refused(tmp_path):
    paths = ("config.json", "preprocessor_config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "spiece.model")
    source_records = [record("weight.bin", b"weight")]
    release_records = [record("release-weight.bin", b"weight")]
    for path in paths:
        data = b"source-" + path.encode()
        swapped_data = b"release-preprocessor" if path == "preprocessor_config.json" else data
        source_records.append(record(path, data, "runtime_processor_tokenizer_asset"))
        release_records.append(record(path, swapped_data, "runtime_processor_tokenizer_asset"))
    src = verified_set(tmp_path, source_records, "processor-source")
    dst = verified_set(tmp_path, release_records, "processor-release")
    dispositions = {"weight.bin": "copy:release-weight.bin", **{path: f"copy:{path}" for path in paths}}
    payload = transform_bytes(src, dst, dispositions)
    with pytest.raises(ReleaseVerificationError, match="TRANSFORMATION_COPIED_BYTES_MISMATCH"):
        verify_transformation_manifest(src, dst, payload, hashlib.sha256(payload).hexdigest(), authority_for(payload, src, dst))


def test_postcommit_diagnostic_failure_does_not_withdraw_and_never_admits(tmp_path, monkeypatch):
    import persistent_local_index.protected_model_release as verifier
    source = tree(tmp_path, {"weights.bin": b"synthetic"})
    destination = tmp_path / "releases"
    destination.mkdir()
    real_verify = verifier._verify_release_set_at
    def fail_postcommit(fd, label, records, *, unicode_data_version):
        if label.name == "generation-1":
            raise ReleaseVerificationError("DIAGNOSTIC", "INJECTED")
        return real_verify(fd, label, records, unicode_data_version=unicode_data_version)
    monkeypatch.setattr(verifier, "_verify_release_set_at", fail_postcommit)
    with pytest.raises(ReleaseVerificationError) as err:
        verifier.stage_and_publish_synthetic_release(source, [record("weights.bin", b"synthetic")], destination, "generation-1", unicode_data_version=unicodedata.unidata_version, release_manifest=_synthetic_manifest([record("weights.bin", b"synthetic")]))
    assert err.value.stage == "PUBLISHED_DIAGNOSTIC_FAILURE"
    assert (destination / "generation-1" / "weights.bin").read_bytes() == b"synthetic"
    assert not hasattr(err.value, "admitted") or err.value.admitted is False


def test_manifest_digest_mismatch_refuses_before_publication(tmp_path):
    import persistent_local_index.protected_model_release as verifier
    source = tree(tmp_path, {"weights.bin": b"synthetic"})
    destination = tmp_path / "releases"; destination.mkdir()
    manifest = _synthetic_manifest([record("weights.bin", b"synthetic")])
    manifest["release_file_set_digest"] = "0" * 64
    import persistent_local_index.model_release_manifest as release_manifest
    manifest["full_release_manifest_digest"] = release_manifest.compute_full_release_manifest_digest(manifest)
    with pytest.raises(ReleaseVerificationError, match="FILE_SET_DIGEST_MISMATCH"):
        verifier.stage_and_publish_synthetic_release(source, [record("weights.bin", b"synthetic")], destination, "generation", unicode_data_version=unicodedata.unidata_version, release_manifest=manifest)
    assert not (destination / "generation").exists()


def test_precommit_stage_verification_failure_leaves_destination_absent(tmp_path, monkeypatch):
    import persistent_local_index.protected_model_release as verifier
    source = tree(tmp_path, {"weights.bin": b"synthetic"})
    destination = tmp_path / "releases"; destination.mkdir()
    monkeypatch.setattr(verifier, "_verify_release_set_at", lambda *a, **k: (_ for _ in ()).throw(ReleaseVerificationError("STAGE", "INJECTED")), raising=False)
    with pytest.raises(ReleaseVerificationError):
        verifier.stage_and_publish_synthetic_release(source, [record("weights.bin", b"synthetic")], destination, "generation", unicode_data_version=unicodedata.unidata_version, release_manifest=_synthetic_manifest([record("weights.bin", b"synthetic")]))
    assert not (destination / "generation").exists()


def test_tampered_or_extra_stage_refuses_before_publication(tmp_path, monkeypatch):
    import persistent_local_index.protected_model_release as verifier
    source = tree(tmp_path, {"weights.bin": b"synthetic"})
    destination = tmp_path / "releases"; destination.mkdir()
    real_verify = verifier._verify_release_set_at
    def extra(fd, label, records, *, unicode_data_version):
        if label.name.startswith(".release-stage-"):
            extra_fd = os.open("extra", os.O_CREAT | os.O_WRONLY, 0o600, dir_fd=fd)
            try:
                os.write(extra_fd, b"x")
            finally:
                os.close(extra_fd)
        return real_verify(fd, label, records, unicode_data_version=unicode_data_version)
    monkeypatch.setattr(verifier, "_verify_release_set_at", extra, raising=False)
    with pytest.raises(ReleaseVerificationError):
        verifier.stage_and_publish_synthetic_release(source, [record("weights.bin", b"synthetic")], destination, "generation", unicode_data_version=unicodedata.unidata_version, release_manifest=_synthetic_manifest([record("weights.bin", b"synthetic")]))
    assert not (destination / "generation").exists()


def test_existing_generation_refuses_without_mutating_occupant(tmp_path):
    import persistent_local_index.protected_model_release as verifier
    source = tree(tmp_path, {"weights.bin": b"synthetic"})
    destination = tmp_path / "releases"; destination.mkdir(); target = destination / "generation"; target.mkdir()
    marker = target / "keep"; marker.write_bytes(b"keep")
    with pytest.raises(ReleaseVerificationError):
        verifier.stage_and_publish_synthetic_release(source, [record("weights.bin", b"synthetic")], destination, "generation", unicode_data_version=unicodedata.unidata_version, release_manifest=_synthetic_manifest([record("weights.bin", b"synthetic")]))
    assert marker.read_bytes() == b"keep"


def test_nul_generation_refuses_before_staging_and_publication(tmp_path, monkeypatch):
    import persistent_local_index.protected_model_release as verifier
    source = tree(tmp_path, {"weights.bin": b"synthetic"})
    destination = tmp_path / "releases"
    destination.mkdir()
    stage_calls = []
    real_mkdir = verifier.os.mkdir
    def record_stage(name, *args, **kwargs):
        if str(name).startswith(".release-stage-"):
            stage_calls.append(name)
        return real_mkdir(name, *args, **kwargs)
    monkeypatch.setattr(verifier.os, "mkdir", record_stage)
    with pytest.raises(ReleaseVerificationError) as err:
        verifier.stage_and_publish_synthetic_release(
            source, [record("weights.bin", b"synthetic")], destination,
            "chosen\x00suffix", unicode_data_version=unicodedata.unidata_version,
            release_manifest=_synthetic_manifest([record("weights.bin", b"synthetic")]),
        )
    assert (err.value.stage, err.value.reason) == ("PUBLISH", "INVALID_GENERATION")
    assert not stage_calls
    assert not (destination / "chosen").exists()
    assert list(destination.iterdir()) == []


def test_two_writer_atomic_no_replace_race_has_exactly_one_winner(tmp_path):
    import persistent_local_index.protected_model_release as verifier
    if not hasattr(verifier, "_publish_directory_noreplace_at"):
        pytest.fail("atomic no-replace publisher is missing")
    for name in ("one", "two"): (tmp_path / name).mkdir()
    parent = os.open(tmp_path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda n: verifier._publish_directory_noreplace_at(parent, n, "winner"), ("one", "two")))
    finally: os.close(parent)
    assert sorted(results) == [False, True]


def test_atomic_publish_preserves_verified_staged_object_identity(tmp_path):
    import persistent_local_index.protected_model_release as verifier
    source = tree(tmp_path, {"weights.bin": b"synthetic"}); destination = tmp_path / "releases"; destination.mkdir()
    result = verifier.stage_and_publish_synthetic_release(source, [record("weights.bin", b"synthetic")], destination, "generation", unicode_data_version=unicodedata.unidata_version, release_manifest=_synthetic_manifest([record("weights.bin", b"synthetic")]))
    assert (result.published_path.stat().st_dev, result.published_path.stat().st_ino) == (result.verified.root_device, result.verified.root_inode)


def test_no_content_write_occurs_after_publication_commit(tmp_path, monkeypatch):
    import persistent_local_index.protected_model_release as verifier
    source = tree(tmp_path, {"weights.bin": b"synthetic"}); destination = tmp_path / "releases"; destination.mkdir()
    committed = False; real_publish = verifier._publish_directory_noreplace_at; real_write = verifier.os.write
    def publish(*args):
        nonlocal committed
        result = real_publish(*args); committed = result; return result
    def write(*args):
        assert not committed
        return real_write(*args)
    monkeypatch.setattr(verifier, "_publish_directory_noreplace_at", publish)
    monkeypatch.setattr(verifier.os, "write", write)
    verifier.stage_and_publish_synthetic_release(source, [record("weights.bin", b"synthetic")], destination, "generation", unicode_data_version=unicodedata.unidata_version, release_manifest=_synthetic_manifest([record("weights.bin", b"synthetic")]))
    assert committed


def test_source_identity_and_bytes_remain_unchanged(tmp_path):
    import persistent_local_index.protected_model_release as verifier
    source = tree(tmp_path, {"weights.bin": b"synthetic"}); destination = tmp_path / "releases"; destination.mkdir()
    before = (source.stat().st_dev, source.stat().st_ino, (source / "weights.bin").read_bytes())
    verifier.stage_and_publish_synthetic_release(source, [record("weights.bin", b"synthetic")], destination, "generation", unicode_data_version=unicodedata.unidata_version, release_manifest=_synthetic_manifest([record("weights.bin", b"synthetic")]))
    assert (source.stat().st_dev, source.stat().st_ino, (source / "weights.bin").read_bytes()) == before


def test_unsupported_atomic_primitive_refuses_before_publication(tmp_path, monkeypatch):
    import types
    import persistent_local_index.protected_model_release as verifier
    (tmp_path / "stage").mkdir()
    parent = os.open(tmp_path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    monkeypatch.setattr(verifier.os, "uname", lambda: types.SimpleNamespace(sysname="Linux"))
    try:
        with pytest.raises(ReleaseVerificationError, match="ATOMIC_NOREPLACE_UNSUPPORTED"):
            verifier._publish_directory_noreplace_at(parent, "stage", "generation")
        assert not (tmp_path / "generation").exists()
        assert (tmp_path / "stage").is_dir()
    finally:
        os.close(parent)


def test_synthetic_publication_entrypoint_is_available():
    import persistent_local_index.protected_model_release as verifier
    assert callable(getattr(verifier, "stage_and_publish_synthetic_release", None))
