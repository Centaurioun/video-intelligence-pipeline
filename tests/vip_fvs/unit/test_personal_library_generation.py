import hashlib
import json
from dataclasses import replace
import os
import uuid

import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs.personal_library_generation import (
    inventory_issue_occurrence_id,
    inventory_snapshot_sha256,
    validate_library_generation_manifest,
    verify_generation_artifacts,
)
from vip_fvs.personal_library_inventory import InventoryIssue, InventoryRoot, InventorySnapshot, scan_inventory

LIBRARY_ID = "lib_" + "1" * 32


def _inventory(tmp_path, names=("one.mp4",)):
    (tmp_path / "library").mkdir(parents=True)
    root = InventoryRoot.create(tmp_path / "library", LIBRARY_ID)
    for index, name in enumerate(names):
        (root.path / name).write_bytes(f"generated source {index}".encode())
    return scan_inventory(root)


def _manifest(inventory, *, coverage="COMPLETE", included=None, excluded=None):
    payload = b"generated index bytes"
    inv_sha = inventory_snapshot_sha256(inventory)
    entries = list(inventory.entries)
    included = [entry.occurrence_id for entry in entries] if included is None else included
    return {
        "schema_id": "vip.personal-local.library-generation-manifest.v1",
        "generation_id": "generation-1", "library_id": LIBRARY_ID,
        "inventory_id": LIBRARY_ID, "inventory_revision_id": inv_sha,
        "inventory_sha256": inv_sha, "inventory_state": "VERIFIED",
        "coverage_state": coverage, "included_occurrence_ids": included,
        "excluded_occurrences": excluded or [],
        "artifacts": [{
            "artifact_id": "artifact-1", "kind": "search-index",
            "relative_path": "artifacts/index.bin", "sha256": hashlib.sha256(payload).hexdigest(),
            "byte_count": len(payload),
        }],
    }


def _validate(value, inventory):
    raw = canonical_bytes(value)
    return validate_library_generation_manifest(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(), inventory=inventory,
    )


def test_partial_coverage_is_valid_only_with_verified_inventory_and_explicit_exclusions(tmp_path):
    inventory = _inventory(tmp_path, ("one.mp4", "two.mp4"))
    included, excluded_id = inventory.entries[0].occurrence_id, inventory.entries[1].occurrence_id
    manifest = _validate(_manifest(inventory, coverage="PARTIAL", included=[included], excluded=[
        {"occurrence_id": excluded_id, "reason_code": "UNSUPPORTED_CONTAINER"},
    ]), inventory)
    assert manifest.coverage_state == "PARTIAL"
    assert manifest.included_occurrence_ids == (included,)
    assert manifest.excluded_occurrences == ((excluded_id, "UNSUPPORTED_CONTAINER"),)

    no_reason = _manifest(inventory, coverage="PARTIAL", included=[included], excluded=[
        {"occurrence_id": excluded_id, "reason_code": ""},
    ])
    with pytest.raises(ValueError, match="EXCLUSION_REASON_INVALID"):
        _validate(no_reason, inventory)
    with pytest.raises(ValueError, match="PARTIAL_EXCLUSIONS_REQUIRED"):
        _validate(_manifest(inventory, coverage="PARTIAL", included=[included]), inventory)


@pytest.mark.parametrize("inventory_state", ["UNAVAILABLE", "REVOKED", "UNKNOWN"])
def test_unavailable_or_revoked_inventory_cannot_establish_coverage(tmp_path, inventory_state):
    inventory = _inventory(tmp_path, ("one.mp4", "two.mp4"))
    value = _manifest(inventory, coverage="PARTIAL",
        included=[inventory.entries[0].occurrence_id], excluded=[
            {"occurrence_id": inventory.entries[1].occurrence_id, "reason_code": "UNSUPPORTED_CONTAINER"},
        ])
    value["inventory_state"] = inventory_state
    with pytest.raises(ValueError, match="INVENTORY_NOT_VERIFIED"):
        _validate(value, inventory)


@pytest.mark.parametrize("mutate,code", [
    (lambda value: value.update(coverage_state="INCOMPLETE"), "COVERAGE_STATE_INVALID"),
    (lambda value: value.update(coverage_state="CORRUPT"), "COVERAGE_STATE_INVALID"),
    (lambda value: value.update(included_occurrence_ids=["occ-1", "occ-1"]), "INCLUDED_OCCURRENCE_INVALID"),
    (lambda value: value.update(excluded_occurrences=[{"occurrence_id": value["included_occurrence_ids"][0], "reason_code": "SKIPPED"}]), "OCCURRENCE_COVERAGE_OVERLAP"),
    (lambda value: value.update(extra="field"), "FIELDS_INVALID"),
    (lambda value: value["artifacts"][0].update(relative_path="../outside"), "ARTIFACT_PATH_INVALID"),
])
def test_incomplete_corrupt_or_ambiguous_manifest_fails_closed(tmp_path, mutate, code):
    inventory = _inventory(tmp_path)
    value = _manifest(inventory)
    mutate(value)
    with pytest.raises(ValueError, match=code):
        _validate(value, inventory)


def test_coverage_must_partition_every_verified_inventory_occurrence(tmp_path):
    inventory = _inventory(tmp_path, ("one.mp4", "two.mp4"))
    omitted_complete = _manifest(inventory, included=[inventory.entries[0].occurrence_id])
    with pytest.raises(ValueError, match="COVERAGE_INVENTORY_MISMATCH"):
        _validate(omitted_complete, inventory)

    three = _inventory(tmp_path / "three", ("one.mp4", "two.mp4", "three.mp4"))
    missing_partial_exclusion = _manifest(three, coverage="PARTIAL",
        included=[three.entries[0].occurrence_id], excluded=[{
            "occurrence_id": three.entries[1].occurrence_id, "reason_code": "FAILED_PROCESSING",
        }])
    with pytest.raises(ValueError, match="COVERAGE_INVENTORY_MISMATCH"):
        _validate(missing_partial_exclusion, three)


def test_inventory_snapshot_digest_is_bound_and_uncertain_scan_issues_fail_closed(tmp_path):
    inventory = _inventory(tmp_path)
    value = _manifest(inventory)
    value["inventory_sha256"] = "f" * 64
    value["inventory_revision_id"] = "f" * 64
    with pytest.raises(ValueError, match="INVENTORY_CONTENT_MISMATCH"):
        _validate(value, inventory)

    incomplete = InventorySnapshot(LIBRARY_ID, inventory.entries,
        (InventoryIssue("blocked", "DIRECTORY_UNAVAILABLE"),))
    with pytest.raises(ValueError, match="INVENTORY_NOT_VERIFIED"):
        _validate(_manifest(incomplete), incomplete)


def test_manifest_identity_refuses_legacy_revision_snapshot_against_corrected_inventory(tmp_path):
    (tmp_path / "library").mkdir(parents=True)
    root = InventoryRoot.create(tmp_path / "library", LIBRARY_ID)
    first_path = root.path / "first.mp4"
    second_path = root.path / "second.mp4"
    payload = b"identical generated video bytes"
    first_path.write_bytes(payload)
    second_path.write_bytes(payload)
    timestamp_ns = 1_700_000_000_123_456_789
    os.utime(first_path, ns=(timestamp_ns, timestamp_ns))
    os.utime(second_path, ns=(timestamp_ns, timestamp_ns))

    corrected = scan_inventory(root)
    first, second = corrected.entries
    assert first.size_bytes == second.size_bytes
    assert first.modified_ns == second.modified_ns
    assert first.sha256 == second.sha256
    assert first.content_id == second.content_id
    assert first.occurrence_id != second.occurrence_id
    assert first.source_revision_id != second.source_revision_id

    namespace = uuid.uuid5(uuid.NAMESPACE_URL, LIBRARY_ID)
    historical_entries = tuple(
        replace(
            entry,
            source_revision_id=(
                "rev_" + uuid.uuid5(
                    namespace,
                    f"{entry.sha256}:{entry.size_bytes}:{entry.modified_ns}",
                ).hex
            ),
        )
        for entry in corrected.entries
    )
    historical = InventorySnapshot(LIBRARY_ID, historical_entries, corrected.issues)

    historical_manifest_value = _manifest(historical)
    historical_manifest = _validate(historical_manifest_value, historical)
    assert historical_manifest.inventory_sha256 == inventory_snapshot_sha256(historical)
    with pytest.raises(ValueError, match="INVENTORY_CONTENT_MISMATCH"):
        _validate(historical_manifest_value, corrected)

    corrected_manifest = _validate(_manifest(corrected), corrected)
    assert corrected_manifest.inventory_sha256 == inventory_snapshot_sha256(corrected)
    assert corrected_manifest.inventory_sha256 != historical_manifest.inventory_sha256


def test_scan_issues_must_be_explicitly_excluded_from_partial_coverage(tmp_path):
    (tmp_path / "issue-library").mkdir(parents=True)
    root = InventoryRoot.create(tmp_path / "issue-library", LIBRARY_ID)
    (root.path / "one.mp4").write_bytes(b"generated source")
    (root.path / ".hidden.mp4").write_bytes(b"generated hidden source")
    inventory = scan_inventory(root)
    issue_id = inventory_issue_occurrence_id(inventory, inventory.issues[0])
    value = _manifest(inventory, coverage="PARTIAL", excluded=[
        {"occurrence_id": issue_id, "reason_code": "HIDDEN_SKIPPED"},
    ])
    _validate(value, inventory)


def test_empty_and_all_excluded_inventory_coverage_are_structurally_distinct(tmp_path):
    empty_inventory = _inventory(tmp_path / "empty", ())
    empty_complete = _manifest(empty_inventory, coverage="COMPLETE", included=[])
    assert _validate(empty_complete, empty_inventory).included_occurrence_ids == ()

    one_source = _inventory(tmp_path / "excluded", ("one.mp4",))
    all_excluded = _manifest(one_source, coverage="PARTIAL", included=[], excluded=[
        {"occurrence_id": one_source.entries[0].occurrence_id, "reason_code": "UNSUPPORTED_CONTAINER"},
    ])
    result = _validate(all_excluded, one_source)
    assert result.coverage_state == "PARTIAL"
    assert result.included_occurrence_ids == ()
    assert result.excluded_occurrences[0][0] == one_source.entries[0].occurrence_id


def test_artifact_reference_digest_verifies_generated_bytes_and_detects_tampering(tmp_path):
    artifact = tmp_path / "artifacts" / "index.bin"
    artifact.parent.mkdir()
    artifact.write_bytes(b"generated index bytes")
    inventory = _inventory(tmp_path)
    manifest = _validate(_manifest(inventory), inventory)
    verify_generation_artifacts(tmp_path, manifest)
    artifact.write_bytes(b"tampered index bytes")
    with pytest.raises(ValueError, match="ARTIFACT_METADATA_MISMATCH|ARTIFACT_DIGEST_MISMATCH"):
        verify_generation_artifacts(tmp_path, manifest)


def test_artifact_reference_rejects_symlinked_parent(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "index.bin").write_bytes(b"generated index bytes")
    root = tmp_path / "root"
    root.mkdir()
    (root / "artifacts").symlink_to(outside, target_is_directory=True)
    inventory = _inventory(tmp_path)
    manifest = _validate(_manifest(inventory), inventory)
    with pytest.raises(OSError):
        verify_generation_artifacts(root, manifest)


def test_validate_manifest_over_4mb_allowed_by_default_and_bounded_when_explicit():
    issues = tuple(
        InventoryIssue(path=f"skipped/dir_{i // 1000:03d}/clip_{i:06d}.txt", code="UNSUPPORTED_FORMAT_LONG_REASON_CODE")
        for i in range(42_000)
    )
    inventory = InventorySnapshot(LIBRARY_ID, (), issues)
    excluded = [
        {"occurrence_id": inventory_issue_occurrence_id(inventory, issue), "reason_code": issue.code}
        for issue in issues
    ]
    manifest_dict = _manifest(inventory, coverage="PARTIAL", included=[], excluded=excluded)
    raw = canonical_bytes(manifest_dict)
    assert len(raw) > 4_000_000
    expected_sha = hashlib.sha256(raw).hexdigest()

    validated = validate_library_generation_manifest(raw, expected_sha256=expected_sha, inventory=inventory)
    assert validated.sha256 == expected_sha
    assert len(validated.excluded_occurrences) == 42_000

    with pytest.raises(ValueError, match="LIBRARY_GENERATION_MANIFEST_SIZE_INVALID"):
        validate_library_generation_manifest(
            raw, expected_sha256=expected_sha, inventory=inventory, max_bytes=4_000_000
        )
    with pytest.raises(ValueError, match="LIBRARY_GENERATION_MANIFEST_SIZE_INVALID"):
        validate_library_generation_manifest(
            raw, expected_sha256=expected_sha, inventory=inventory, max_bytes=0
        )


def test_verify_generation_artifacts_over_1gb_streaming_and_explicit_bound(tmp_path):
    artifact = tmp_path / "artifacts" / "vectors.f32"
    artifact.parent.mkdir()
    size_bytes = 1_000_000_512
    with open(artifact, "wb") as f:
        f.truncate(size_bytes)

    digest = hashlib.sha256()
    zero_block = b"\x00" * (1024 * 1024)
    remaining = size_bytes
    while remaining >= len(zero_block):
        digest.update(zero_block)
        remaining -= len(zero_block)
    if remaining:
        digest.update(b"\x00" * remaining)
    expected_sha = digest.hexdigest()

    inventory = _inventory(tmp_path)
    manifest_dict = _manifest(inventory)
    manifest_dict["artifacts"] = [{
        "artifact_id": "vectors",
        "kind": "vectors",
        "relative_path": "artifacts/vectors.f32",
        "sha256": expected_sha,
        "byte_count": size_bytes,
    }]
    manifest = _validate(manifest_dict, inventory)

    verify_generation_artifacts(tmp_path, manifest)

    with pytest.raises(ValueError, match="LIBRARY_GENERATION_ARTIFACT_SIZE_LIMIT"):
        verify_generation_artifacts(tmp_path, manifest, max_artifact_bytes=1_000_000_000)
    with pytest.raises(ValueError, match="LIBRARY_GENERATION_ARTIFACT_BOUND_INVALID"):
        verify_generation_artifacts(tmp_path, manifest, max_artifact_bytes=0)

