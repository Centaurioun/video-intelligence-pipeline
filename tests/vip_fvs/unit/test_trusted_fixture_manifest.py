from __future__ import annotations

import hashlib
import os
from pathlib import Path
import shutil
import tempfile
from types import MappingProxyType

import pytest

from vip_fvs import trusted_fixture_manifest as manifest


@pytest.fixture
def local_root() -> Path:
    # Keep ancestors free of the host's /var -> /private/var symlink.
    with tempfile.TemporaryDirectory(prefix=".vip-fixture-manifest-", dir=Path.cwd()) as path:
        yield Path(path)


def test_pinned_fixture_is_authorized_before_bounded_source_read() -> None:
    admitted = manifest.admit_fixture(
        "cfr_4s_shape", operation="read_timing_recipe", purpose="synthetic_test"
    )

    assert admitted.fixture_id == "cfr_4s_shape"
    assert admitted.source_occurrence_id is None
    assert admitted.source_occurrence_status == "NOT_OBSERVED"
    assert admitted.artifact_kind == "timing_recipe_json"
    assert admitted.policy_evidence == "MATCHED"
    assert admitted.byte_evidence == "MEASURED"
    assert admitted.sha256 == "b1fdef7c7232e1e96f2bc3faff062ffdaa5755af5492c0b351f745cb32e1b975"
    assert admitted.byte_count == 1834
    assert admitted.blob_oid == "ed7780041be153138273848359c8e368493d3057"
    assert admitted.data.startswith(b"{")


@pytest.mark.parametrize("fixture_id", ["unknown", "../cfr_4s_shape", "vfr_nonuniform.json"])
def test_unknown_or_path_like_id_refuses_before_source_bytes(
    fixture_id: str, monkeypatch: pytest.MonkeyPatch,
) -> None:
    reads: list[int] = []
    original = os.read

    def tracked_read(fd: int, size: int) -> bytes:
        reads.append(size)
        return original(fd, size)

    monkeypatch.setattr(os, "read", tracked_read)
    with pytest.raises(manifest.FixtureManifestError, match="FIXTURE_ID_UNKNOWN"):
        manifest.admit_fixture(fixture_id, operation="read_timing_recipe", purpose="synthetic_test")
    assert reads == []


@pytest.mark.parametrize(
    ("operation", "purpose"),
    [("decode_video", "synthetic_test"), ("index_video", "synthetic_test"),
     ("read_timing_recipe", "real_analysis"), ("real", "synthetic_test")],
)
def test_timing_recipe_never_authorizes_video_or_real_operations(
    operation: str, purpose: str, monkeypatch: pytest.MonkeyPatch,
) -> None:
    reads: list[int] = []
    original = os.read

    def tracked_read(fd: int, size: int) -> bytes:
        reads.append(size)
        return original(fd, size)

    monkeypatch.setattr(os, "read", tracked_read)
    with pytest.raises(manifest.FixtureManifestError, match="FIXTURE_SCOPE_REFUSED"):
        manifest.admit_fixture("cfr_4s_shape", operation=operation, purpose=purpose)
    assert reads == []


def test_user_grant_and_caller_paths_cannot_select_a_fixture_or_trust_anchor() -> None:
    forged_grant = {
        "grant_kind": "SYNTHETIC_FIXTURE_ONLY",
        "source_kind": "synthetic",
        "source_locator": "/tmp/attacker.json",
        "source_sha256": hashlib.sha256(b"forged").hexdigest(),
    }
    with pytest.raises(TypeError):
        manifest.admit_fixture(
            "cfr_4s_shape", operation="read_timing_recipe", purpose="synthetic_test",
            grant=forged_grant,
        )
    with pytest.raises(TypeError):
        manifest.admit_fixture(
            "cfr_4s_shape", operation="read_timing_recipe", purpose="synthetic_test",
            root=Path("/tmp"), locator="attacker.json", policy_digest="0" * 64,
        )


@pytest.mark.parametrize(
    ("fixture_id", "expected_sha", "expected_size"),
    [("cfr_4s_shape", "0" * 64, None), ("cfr_4s_shape", None, 1)],
)
def test_frozen_digest_and_size_mismatch_refuse(
    fixture_id: str, expected_sha: str | None, expected_size: int | None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    entry = manifest.FIXTURES[fixture_id]
    modified = entry.__class__(**{
        **entry.__dict__,
        "sha256": expected_sha if expected_sha is not None else entry.sha256,
        "byte_count": expected_size if expected_size is not None else entry.byte_count,
    })
    monkeypatch.setattr(manifest, "FIXTURES", MappingProxyType({**manifest.FIXTURES, fixture_id: modified}))
    with pytest.raises(manifest.FixtureManifestError, match="FIXTURE_BYTES_MISMATCH"):
        manifest.admit_fixture(fixture_id, operation="read_timing_recipe", purpose="synthetic_test")


def test_foreign_occurrence_replay_refuses_before_source_read(
    local_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    reads: list[int] = []
    original = os.read

    def tracked_read(fd: int, size: int) -> bytes:
        reads.append(size)
        return original(fd, size)

    monkeypatch.setattr(manifest, "_repository_fixture_root", lambda: local_root)
    monkeypatch.setattr(os, "read", tracked_read)

    with pytest.raises(manifest.FixtureManifestError, match="FIXTURE_OCCURRENCE_NOT_OBSERVED"):
        manifest.admit_fixture(
            "cfr_4s_shape", operation="read_timing_recipe", purpose="synthetic_test",
            occurrence_id="foreign-copy",
        )
    assert reads == []


def test_identical_fixture_bytes_in_two_roots_have_distinct_observed_file_identity(
    local_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    entry = manifest.FIXTURES["cfr_4s_shape"]
    source = manifest._repository_fixture_root() / entry.relative_path
    roots = (local_root / "root-a", local_root / "root-b")
    admitted = []
    for root in roots:
        root.mkdir()
        (root / entry.relative_path).write_bytes(source.read_bytes())
        monkeypatch.setattr(manifest, "_repository_fixture_root", lambda root=root: root)
        admitted.append(manifest.admit_fixture(
            "cfr_4s_shape", operation="read_timing_recipe", purpose="synthetic_test"
        ))

    first, second = admitted
    assert first.policy_fixture_ref == second.policy_fixture_ref
    assert first.policy_fixture_ref.commit == manifest.SOURCE_COMMIT
    assert first.policy_fixture_ref.path == f"{manifest.FIXTURE_ROOT_RELATIVE}/{entry.relative_path}"
    assert first.policy_fixture_ref.blob_oid == entry.blob_oid
    assert first.policy_fixture_ref.evidence == "MATCHED"
    assert first.file_identity != second.file_identity
    assert first.file_identity_evidence == second.file_identity_evidence == "MEASURED"
    assert first.source_occurrence_id is second.source_occurrence_id is None
    assert first.source_occurrence_status == second.source_occurrence_status == "NOT_OBSERVED"
    assert first.data == second.data
    assert first.sha256 == second.sha256 == entry.sha256


def test_caller_policy_reference_claim_is_not_accepted_as_observed_occurrence(
    local_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    entry = manifest.FIXTURES["cfr_4s_shape"]
    source = manifest._repository_fixture_root() / entry.relative_path
    (local_root / entry.relative_path).write_bytes(source.read_bytes())
    monkeypatch.setattr(manifest, "_repository_fixture_root", lambda: local_root)

    with pytest.raises(manifest.FixtureManifestError, match="FIXTURE_OCCURRENCE_NOT_OBSERVED"):
        manifest.admit_fixture(
            "cfr_4s_shape", operation="read_timing_recipe", purpose="synthetic_test",
            occurrence_id=f"git:{manifest.SOURCE_COMMIT}:{manifest.FIXTURE_ROOT_RELATIVE}/{entry.relative_path}",
        )


def test_fixture_leaf_with_second_hardlink_refuses_after_byte_verification(
    local_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    entry = manifest.FIXTURES["cfr_4s_shape"]
    source_root = manifest._repository_fixture_root()
    allowed_path = local_root / entry.relative_path
    shutil.copyfile(source_root / entry.relative_path, allowed_path)
    os.link(allowed_path, local_root / "foreign-occurrence.json")
    monkeypatch.setattr(manifest, "_repository_fixture_root", lambda: local_root)

    with pytest.raises(manifest.FixtureManifestError, match="FIXTURE_OCCURRENCE_LINKED"):
        manifest.admit_fixture("cfr_4s_shape", operation="read_timing_recipe", purpose="synthetic_test")


def test_symlinked_fixture_root_refuses(
    local_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_root = local_root / "real"
    real_root.mkdir()
    symlink_root = local_root / "link"
    symlink_root.symlink_to(real_root, target_is_directory=True)
    monkeypatch.setattr(manifest, "_repository_fixture_root", lambda: symlink_root)

    with pytest.raises(manifest.FixtureManifestError, match="FIXTURE_SOURCE_REFUSED:SYMLINK_REFUSED"):
        manifest.admit_fixture("cfr_4s_shape", operation="read_timing_recipe", purpose="synthetic_test")


@pytest.mark.parametrize("leaf_kind", ["symlink", "replace"])
def test_symlink_or_replaced_fixture_refuses(
    local_root: Path, monkeypatch: pytest.MonkeyPatch, leaf_kind: str,
) -> None:
    entry = manifest.FIXTURES["cfr_4s_shape"]
    original_root = manifest._repository_fixture_root()
    target = local_root / entry.relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    if leaf_kind == "symlink":
        target.symlink_to(original_root / entry.relative_path)
    else:
        target.write_bytes(b"replaced")
    monkeypatch.setattr(manifest, "_repository_fixture_root", lambda: local_root)

    with pytest.raises(manifest.FixtureManifestError):
        manifest.admit_fixture("cfr_4s_shape", operation="read_timing_recipe", purpose="synthetic_test")


def test_detectable_replacement_during_read_refuses(
    local_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    entry = manifest.FIXTURES["cfr_4s_shape"]
    source = manifest._repository_fixture_root() / entry.relative_path
    target = local_root / entry.relative_path
    target.write_bytes(source.read_bytes())
    monkeypatch.setattr(manifest, "_repository_fixture_root", lambda: local_root)

    from vip_fvs import _bounded_admission_fs as bounded_fs

    original_read = bounded_fs._read_bounded_bytes

    def replace_after_open(fd: int, expected_size: int, chunk_bytes: int) -> bytearray:
        result = original_read(fd, expected_size, chunk_bytes)
        replacement = local_root / "replacement.json"
        replacement.write_bytes(b"replaced")
        replacement.replace(target)
        return result

    monkeypatch.setattr(bounded_fs, "_read_bounded_bytes", replace_after_open)
    with pytest.raises(manifest.FixtureManifestError, match="FIXTURE_SOURCE_REFUSED"):
        manifest.admit_fixture("cfr_4s_shape", operation="read_timing_recipe", purpose="synthetic_test")


def test_json_timing_recipe_is_not_promoted_to_video_or_generation_provenance() -> None:
    admitted = manifest.admit_fixture(
        "vfr_nonuniform", operation="read_timing_recipe", purpose="synthetic_test"
    )
    assert admitted.artifact_kind == "timing_recipe_json"
    assert not hasattr(admitted, "generator_identity")
    assert not hasattr(admitted, "trusted_video")
    assert admitted.blob_oid == "bbb8374548bb2021f9fd62c9c8e2cc6cfeb6c68b"
