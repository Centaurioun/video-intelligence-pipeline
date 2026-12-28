from dataclasses import replace
import os
from pathlib import Path
import uuid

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


def test_duplicate_occurrences_have_distinct_stable_source_revisions(tmp_path):
    root = tmp_path / "library"
    root.mkdir()
    first_path = root / "first.mp4"
    second_path = root / "second.mp4"
    payload = b"same generated video bytes"
    first_path.write_bytes(payload)
    second_path.write_bytes(payload)
    timestamp_ns = 1_700_000_000_123_456_789
    os.utime(first_path, ns=(timestamp_ns, timestamp_ns))
    os.utime(second_path, ns=(timestamp_ns, timestamp_ns))
    capability = InventoryRoot.create(root, "lib_" + "a" * 32)

    first_scan = scan_inventory(capability)
    first, second = first_scan.entries
    repeated = scan_inventory(capability, previous=first_scan)
    repeated_by_path = {entry.relative_path: entry for entry in repeated.entries}

    assert first.size_bytes == second.size_bytes
    assert first.modified_ns == second.modified_ns
    assert first.sha256 == second.sha256
    assert first.content_id == second.content_id
    assert first.occurrence_id != second.occurrence_id
    assert first.source_revision_id != second.source_revision_id
    assert repeated_by_path[first.relative_path].occurrence_id == first.occurrence_id
    assert repeated_by_path[second.relative_path].occurrence_id == second.occurrence_id
    assert repeated_by_path[first.relative_path].content_id == first.content_id
    assert repeated_by_path[second.relative_path].content_id == second.content_id
    assert repeated_by_path[first.relative_path].source_revision_id == first.source_revision_id
    assert repeated_by_path[second.relative_path].source_revision_id == second.source_revision_id
    assert verify_source_revision(capability, first) == first

    namespace = uuid.uuid5(uuid.NAMESPACE_URL, capability.library_id)
    legacy_entries = tuple(
        replace(
            entry,
            source_revision_id=(
                "rev_" + uuid.uuid5(
                    namespace,
                    f"{entry.sha256}:{entry.size_bytes}:{entry.modified_ns}",
                ).hex
            ),
        )
        for entry in first_scan.entries
    )
    legacy_snapshot = InventorySnapshot(capability.library_id, legacy_entries, ())
    object.__setattr__(legacy_snapshot, "_stat_by_path", first_scan._stat_by_path)
    cached_legacy = scan_inventory(capability, previous=legacy_snapshot)
    cached_legacy_by_path = {entry.relative_path: entry for entry in cached_legacy.entries}
    assert cached_legacy_by_path[first.relative_path].source_revision_id == first.source_revision_id
    assert cached_legacy_by_path[second.relative_path].source_revision_id == second.source_revision_id
    assert all(entry.source_revision_id != legacy_entries[index].source_revision_id
               for index, entry in enumerate(cached_legacy.entries))

    cross_bound = replace(
        first,
        relative_path=second.relative_path,
        occurrence_id=second.occurrence_id,
    )
    with pytest.raises(InventoryError, match="SOURCE_REVISION_CHANGED"):
        verify_source_revision(capability, cross_bound)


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


def _inventory_before_copy(tmp_path, content, library_digit):
    root = tmp_path / "library"
    root.mkdir()
    (root / "old.mp4").write_bytes(content)
    capability = InventoryRoot.create(root, "lib_" + library_digit * 32)
    return root, capability, scan_inventory(capability)


def test_copy_of_content_is_not_misreported_as_relocation(tmp_path):
    root, capability, previous = _inventory_before_copy(tmp_path, b"same bytes", "8")
    (root / "copy.mp4").write_bytes(b"same bytes")

    copied = next(entry for entry in scan_inventory(capability, previous=previous).entries
                  if entry.relative_path == "copy.mp4")

    assert copied.relocation_candidate_for is None


def test_copy_is_not_relocation_when_old_path_now_has_different_content(tmp_path):
    root, capability, previous = _inventory_before_copy(tmp_path, b"original", "7")
    (root / "old.mp4").write_bytes(b"replacement")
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


def test_ignored_os_metadata_does_not_create_issues_and_asdict_keeps_three_keys(tmp_path):
    from dataclasses import asdict

    root = tmp_path / "library"
    root.mkdir()
    (root / "clip.mp4").write_bytes(b"video bytes")
    (root / ".DS_Store").write_bytes(b"ds")
    (root / "._clip.mp4").write_bytes(b"appledouble")
    (root / "Thumbs.db").write_bytes(b"thumbs")
    (root / ".AppleDouble").mkdir()
    (root / ".Spotlight-V100").mkdir()
    (root / ".Trashes").mkdir()
    (root / ".AppleDouble" / "ignored.mp4").write_bytes(b"ignored")

    snapshot = scan_inventory(InventoryRoot.create(root, "lib_" + "2" * 32))

    assert [e.relative_path for e in snapshot.entries] == ["clip.mp4"]
    assert snapshot.issues == ()
    assert set(asdict(snapshot).keys()) == {"library_id", "entries", "issues"}
    assert hasattr(snapshot, "_stat_by_path")
    assert "clip.mp4" in snapshot._stat_by_path


def test_scan_inventory_reuses_cached_digest_only_with_matching_previous_stat(tmp_path, monkeypatch):
    from vip_fvs import personal_library_inventory as inv

    root = tmp_path / "library"
    root.mkdir()
    clip = root / "clip.mp4"
    clip.write_bytes(b"immutable video")
    capability = InventoryRoot.create(root, "lib_" + "3" * 32)

    digest_calls = 0
    real_digest = inv._stable_file_digest

    def counted_digest(*args, **kwargs):
        nonlocal digest_calls
        digest_calls += 1
        return real_digest(*args, **kwargs)

    monkeypatch.setattr(inv, "_stable_file_digest", counted_digest)

    first = scan_inventory(capability)
    assert digest_calls == 1

    reused = scan_inventory(capability, previous=first)
    assert digest_calls == 1
    assert reused.entries[0].sha256 == first.entries[0].sha256
    assert reused.entries[0].source_revision_id == first.entries[0].source_revision_id

    uncached = scan_inventory(capability, previous=None)
    assert digest_calls == 2
    assert uncached.entries[0].sha256 == first.entries[0].sha256

    clip.write_bytes(b"mutated video payload")
    changed = scan_inventory(capability, previous=first)
    assert digest_calls == 3
    assert changed.entries[0].sha256 != first.entries[0].sha256


def test_hardlinked_user_media_is_accepted(tmp_path):
    import os

    root = tmp_path / "library"
    root.mkdir()
    primary = root / "primary.mp4"
    primary.write_bytes(b"hardlinked source media")
    linked = root / "linked.mp4"
    os.link(primary, linked)
    assert primary.stat().st_nlink == 2

    snapshot = scan_inventory(InventoryRoot.create(root, "lib_" + "4" * 32))

    assert snapshot.issues == ()
    assert len(snapshot.entries) == 2
    assert snapshot.entries[0].sha256 == snapshot.entries[1].sha256


def test_verify_source_stat_passes_in_o1_and_detects_mutation(tmp_path):
    from vip_fvs.personal_library_inventory import verify_source_stat

    root = tmp_path / "library"
    root.mkdir()
    clip = root / "clip.mp4"
    clip.write_bytes(b"stable source")
    capability = InventoryRoot.create(root, "lib_" + "5" * 32)
    snapshot = scan_inventory(capability)
    entry = snapshot.entries[0]
    expected_stat = snapshot._stat_by_path[entry.relative_path]

    assert verify_source_stat(capability, entry, expected_stat=expected_stat) == entry

    clip.write_bytes(b"mutated source data")
    with pytest.raises(InventoryError, match="SOURCE_REVISION_CHANGED"):
        verify_source_stat(capability, entry, expected_stat=expected_stat)


def test_derive_source_revision_id_matches_scan_and_validates_inputs(tmp_path):
    from vip_fvs.personal_library_inventory import (
        SOURCE_REVISION_DERIVATION_ID,
        derive_source_revision_id,
    )

    assert SOURCE_REVISION_DERIVATION_ID == "vip.personal-local.source-revision.occurrence-json-uuid5.v1"

    root = tmp_path / "library"
    root.mkdir()
    first_path = root / "first.mp4"
    second_path = root / "second.mp4"
    first_path.write_bytes(b"identical payload")
    second_path.write_bytes(b"identical payload")
    ts_ns = 1_700_000_000_000_000_123
    os.utime(first_path, ns=(ts_ns, ts_ns))
    os.utime(second_path, ns=(ts_ns, ts_ns))
    library_id = "lib_" + "a" * 32
    capability = InventoryRoot.create(root, library_id)
    snapshot = scan_inventory(capability)

    for entry in snapshot.entries:
        derived = derive_source_revision_id(
            library_id,
            entry.occurrence_id,
            entry.sha256,
            entry.size_bytes,
            entry.modified_ns,
        )
        assert derived == entry.source_revision_id

    first, second = snapshot.entries
    assert first.source_revision_id != second.source_revision_id

    with pytest.raises(ValueError, match="IDENTITY_"):
        derive_source_revision_id("bad", first.occurrence_id, first.sha256, first.size_bytes, first.modified_ns)
    with pytest.raises(ValueError, match="IDENTITY_"):
        derive_source_revision_id(library_id, "rev_" + "a" * 32, first.sha256, first.size_bytes, first.modified_ns)
    with pytest.raises(ValueError, match="SOURCE_SHA256_INVALID"):
        derive_source_revision_id(library_id, first.occurrence_id, "bad", first.size_bytes, first.modified_ns)
    with pytest.raises(ValueError, match="SOURCE_SHA256_INVALID"):
        derive_source_revision_id(library_id, first.occurrence_id, "A" * 64, first.size_bytes, first.modified_ns)
    with pytest.raises(ValueError, match="SOURCE_SIZE_BYTES_INVALID"):
        derive_source_revision_id(library_id, first.occurrence_id, first.sha256, -1, first.modified_ns)
    with pytest.raises(ValueError, match="SOURCE_SIZE_BYTES_INVALID"):
        derive_source_revision_id(library_id, first.occurrence_id, first.sha256, True, first.modified_ns)
    with pytest.raises(ValueError, match="SOURCE_MODIFIED_NS_INVALID"):
        derive_source_revision_id(library_id, first.occurrence_id, first.sha256, first.size_bytes, True)
    with pytest.raises(ValueError, match="SOURCE_MODIFIED_NS_INVALID"):
        derive_source_revision_id(library_id, first.occurrence_id, first.sha256, first.size_bytes, 1.5)
