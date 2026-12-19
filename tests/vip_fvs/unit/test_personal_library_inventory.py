from pathlib import Path

import pytest

from vip_fvs.personal_library_inventory import (
    InventoryError,
    InventorySnapshot,
    InventoryRoot,
    scan_inventory,
    verify_source_revision,
)


def test_duplicate_files_keep_separate_occurrences_and_share_content(tmp_path):
    root = tmp_path / "library"
    root.mkdir()
    (root / "one.mp4").write_bytes(b"same generated video")
    (root / "two.MOV").write_bytes(b"same generated video")

    result = scan_inventory(InventoryRoot.create(root, "lib_" + "a" * 32))

    assert len(result.entries) == 2
    assert result.entries[0].occurrence_id != result.entries[1].occurrence_id
    assert result.entries[0].content_id == result.entries[1].content_id
    assert result.entries[0].sha256 == result.entries[1].sha256


def test_occurrence_identity_survives_rename_but_relocation_is_only_a_candidate(tmp_path):
    root = tmp_path / "library"
    root.mkdir()
    old = root / "old.mp4"
    old.write_bytes(b"generated")
    capability = InventoryRoot.create(root, "lib_" + "b" * 32)
    before = scan_inventory(capability).entries[0]
    old.rename(root / "new.mp4")

    after = scan_inventory(capability, previous=InventorySnapshot(
        capability.library_id, (before,), ())).entries[0]

    assert after.occurrence_id != before.occurrence_id
    assert after.content_id == before.content_id
    assert after.relocation_candidate_for == before.occurrence_id


def test_changed_bytes_at_same_path_keep_occurrence_and_change_revision(tmp_path):
    root = tmp_path / "library"
    root.mkdir()
    source = root / "clip.mp4"
    source.write_bytes(b"revision one")
    capability = InventoryRoot.create(root, "lib_" + "c" * 32)
    before = scan_inventory(capability).entries[0]
    source.write_bytes(b"revision two")

    after = scan_inventory(capability).entries[0]

    assert after.occurrence_id == before.occurrence_id
    assert after.source_revision_id != before.source_revision_id
    assert after.content_id != before.content_id


def test_symlink_escape_is_reported_without_traversal_or_hashing(tmp_path):
    root = tmp_path / "library"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    (outside / "secret.mp4").write_bytes(b"outside")
    (root / "escape.mp4").symlink_to(outside / "secret.mp4")
    (root / "escape-dir").symlink_to(outside, target_is_directory=True)

    result = scan_inventory(InventoryRoot.create(root, "lib_" + "d" * 32))

    assert result.entries == ()
    assert {issue.code for issue in result.issues} == {"SYMLINK_SKIPPED"}


def test_selected_root_symlink_is_rejected(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "clip.mp4").write_bytes(b"outside")
    root_link = tmp_path / "selected-library"
    root_link.symlink_to(outside, target_is_directory=True)

    with pytest.raises(InventoryError, match="INVENTORY_ROOT_SYMLINK_REJECTED"):
        InventoryRoot.create(root_link, "lib_" + "9" * 32)


def test_copy_of_content_is_not_misreported_as_relocation(tmp_path):
    root = tmp_path / "library"
    root.mkdir()
    old = root / "old.mp4"
    old.write_bytes(b"same bytes")
    capability = InventoryRoot.create(root, "lib_" + "8" * 32)
    previous = scan_inventory(capability)
    (root / "copy.mp4").write_bytes(b"same bytes")

    copied = next(entry for entry in scan_inventory(capability, previous=previous).entries
                  if entry.relative_path == "copy.mp4")

    assert copied.relocation_candidate_for is None


def test_copy_is_not_relocation_when_old_path_now_has_different_content(tmp_path):
    root = tmp_path / "library"
    root.mkdir()
    old = root / "old.mp4"
    old.write_bytes(b"original")
    capability = InventoryRoot.create(root, "lib_" + "7" * 32)
    previous = scan_inventory(capability)
    old.write_bytes(b"replacement")
    (root / "copy.mp4").write_bytes(b"original")

    copied = next(entry for entry in scan_inventory(capability, previous=previous).entries
                  if entry.relative_path == "copy.mp4")

    assert copied.relocation_candidate_for is None


def test_unavailable_root_is_a_deferred_coverage_error(tmp_path):
    root = tmp_path / "missing"
    capability = InventoryRoot.create(root, "lib_" + "e" * 32, allow_missing=True)

    with pytest.raises(InventoryError, match="INVENTORY_ROOT_UNAVAILABLE"):
        scan_inventory(capability)
    root.mkdir()
    with pytest.raises(InventoryError, match="INVENTORY_ROOT_INVALID"):
        scan_inventory(capability)
    assert not scan_inventory(InventoryRoot.create(root, capability.library_id)).entries


def test_revision_verification_detects_mutation_without_changing_source(tmp_path):
    root = tmp_path / "library"
    root.mkdir()
    source = root / "clip.mp4"
    original = b"immutable fixture"
    source.write_bytes(original)
    capability = InventoryRoot.create(root, "lib_" + "f" * 32)
    entry = scan_inventory(capability).entries[0]
    source.write_bytes(b"changed fixture")

    with pytest.raises(InventoryError, match="SOURCE_REVISION_CHANGED"):
        verify_source_revision(capability, entry)
    assert source.read_bytes() == b"changed fixture"


def test_hidden_and_unsupported_files_are_explicitly_classified(tmp_path):
    root = tmp_path / "library"
    root.mkdir()
    (root / ".hidden.mp4").write_bytes(b"hidden")
    (root / "notes.txt").write_text("not media")

    result = scan_inventory(InventoryRoot.create(root, "lib_" + "1" * 32))

    assert result.entries == ()
    assert {(issue.path, issue.code) for issue in result.issues} == {
        (".hidden.mp4", "HIDDEN_SKIPPED"),
        ("notes.txt", "UNSUPPORTED_FORMAT"),
    }


def test_selected_directory_cannot_be_rebound_after_selection(tmp_path):
    selected = tmp_path / "selected"
    selected.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "outside.mov").write_bytes(b"out of scope generated")
    root = InventoryRoot.create(selected, "lib_" + "e" * 32)
    selected.rename(tmp_path / "disconnected")
    selected.symlink_to(outside, target_is_directory=True)
    with pytest.raises(InventoryError):
        scan_inventory(root)
    selected.unlink()
    outside.rename(selected)
    with pytest.raises(InventoryError):
        scan_inventory(root)
