from pathlib import Path

import pytest

from vip_fvs.personal_library_reuse import (
    ArtifactKind,
    ArtifactReference,
    ReuseStatus,
    build_artifact_plan,
    build_video_window_profiles,
    evaluate_reuse,
    profile_fingerprint,
)


def _sha(value):
    import hashlib
    return hashlib.sha256(value.encode()).hexdigest()


def _source_plan(revision="rev_" + "a" * 32, sha=None):
    return build_artifact_plan(ArtifactKind.TEMPORAL_SAMPLES, {
        "source_revision_id": revision,
        "source_sha256": sha or _sha("source-v1"),
        "temporal_profile_sha256": _sha("temporal-v1"),
    })


def test_d01_unchanged_compatible_artifact_is_reusable(tmp_path):
    plan = _source_plan()
    artifact = tmp_path / "generated-artifact.bin"
    artifact.write_bytes(b"generated artifact")
    reference = ArtifactReference.create(plan, artifact)
    assert evaluate_reuse(plan, reference).status is ReuseStatus.REUSE


def test_d02_library_rename_does_not_change_content_artifact_key(tmp_path):
    from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
    (tmp_path / "root").mkdir()
    root = InventoryRoot.create(tmp_path / "root", "lib_" + "a" * 32)
    try:
        (root.path / "before.mp4").write_bytes(b"generated source")
        before = scan_inventory(root).entries[0]
        (root.path / "before.mp4").rename(root.path / "after.mp4")
        after = scan_inventory(root).entries[0]
        assert before.relative_path != after.relative_path
        assert before.occurrence_id != after.occurrence_id
        assert before.content_id == after.content_id
        assert before.sha256 == after.sha256
        assert before.source_revision_id != after.source_revision_id
        probe_profile = _sha("probe-v1")
        before_probe = build_artifact_plan(ArtifactKind.SOURCE_PROBE, {
            "source_revision_id": before.source_revision_id,
            "source_sha256": before.sha256,
            "probe_profile_sha256": probe_profile,
        })
        after_probe = build_artifact_plan(ArtifactKind.SOURCE_PROBE, {
            "source_revision_id": after.source_revision_id,
            "source_sha256": after.sha256,
            "probe_profile_sha256": probe_profile,
        })
        assert before_probe.compatibility_key != after_probe.compatibility_key
        projection = _sha("occurrence-projection-v1")
        before_index = build_artifact_plan(ArtifactKind.SEARCH_INDEX, {
            "embedding_keys": (_sha(f"{before.content_id}:{before.sha256}"),),
            "index_schema_id": "vip-index-v1",
            "occurrence_projection_sha256": projection,
        })
        after_index = build_artifact_plan(ArtifactKind.SEARCH_INDEX, {
            "embedding_keys": (_sha(f"{after.content_id}:{after.sha256}"),),
            "index_schema_id": "vip-index-v1",
            "occurrence_projection_sha256": projection,
        })
        assert before_index.compatibility_key == after_index.compatibility_key
    finally:
        (root.path / "after.mp4").unlink(missing_ok=True)
        root.path.rmdir()


def test_d03_verified_relocation_does_not_change_artifact_key(tmp_path):
    from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
    library_id = "lib_" + "b" * 32
    (tmp_path / "old").mkdir()
    old_root = InventoryRoot.create(tmp_path / "old", library_id)
    (tmp_path / "new").mkdir()
    new_root = InventoryRoot.create(tmp_path / "new", library_id)
    try:
        (old_root.path / "before.mp4").write_bytes(b"generated source")
        old_snapshot = scan_inventory(old_root)
        before = old_snapshot.entries[0]
        (old_root.path / "before.mp4").rename(new_root.path / "after.mp4")
        relocated_snapshot = scan_inventory(new_root, previous=old_snapshot)
        after = relocated_snapshot.entries[0]
        assert after.relocation_candidate_for == before.occurrence_id
        assert before.occurrence_id != after.occurrence_id
        assert before.content_id == after.content_id
        assert before.sha256 == after.sha256
        assert before.source_revision_id != after.source_revision_id
        probe_profile = _sha("probe-v1")
        before_probe = build_artifact_plan(ArtifactKind.SOURCE_PROBE, {
            "source_revision_id": before.source_revision_id,
            "source_sha256": before.sha256,
            "probe_profile_sha256": probe_profile,
        })
        after_probe = build_artifact_plan(ArtifactKind.SOURCE_PROBE, {
            "source_revision_id": after.source_revision_id,
            "source_sha256": after.sha256,
            "probe_profile_sha256": probe_profile,
        })
        assert before_probe.compatibility_key != after_probe.compatibility_key
        projection = _sha("occurrence-projection-v1")
        before_index = build_artifact_plan(ArtifactKind.SEARCH_INDEX, {
            "embedding_keys": (_sha(f"{before.content_id}:{before.sha256}"),),
            "index_schema_id": "vip-index-v1",
            "occurrence_projection_sha256": projection,
        })
        after_index = build_artifact_plan(ArtifactKind.SEARCH_INDEX, {
            "embedding_keys": (_sha(f"{after.content_id}:{after.sha256}"),),
            "index_schema_id": "vip-index-v1",
            "occurrence_projection_sha256": projection,
        })
        assert before_index.compatibility_key == after_index.compatibility_key
    finally:
        (new_root.path / "after.mp4").unlink(missing_ok=True)
        new_root.path.rmdir()
        old_root.path.rmdir()


def test_d04_duplicate_occurrences_share_compatible_content_key_but_remain_distinct():
    first_occurrence, second_occurrence = "occ_" + "1" * 32, "occ_" + "2" * 32
    assert first_occurrence != second_occurrence
    assert _source_plan().compatibility_key == _source_plan().compatibility_key
    embedding_key = _sha("shared-content-embedding")
    first_index = build_artifact_plan(ArtifactKind.SEARCH_INDEX, {
        "embedding_keys": (embedding_key,), "index_schema_id": "vip-index-v1",
        "occurrence_projection_sha256": _sha(first_occurrence),
    })
    second_index = build_artifact_plan(ArtifactKind.SEARCH_INDEX, {
        "embedding_keys": (embedding_key,), "index_schema_id": "vip-index-v1",
        "occurrence_projection_sha256": _sha(second_occurrence),
    })
    assert first_index.compatibility_key != second_index.compatibility_key


def test_d05_source_revision_change_invalidates_source_dependent_artifact():
    before = _source_plan(revision="rev_" + "3" * 32)
    after = _source_plan(revision="rev_" + "4" * 32)
    assert before.compatibility_key != after.compatibility_key


def test_d06_embedding_profile_change_invalidates_embeddings_and_indexes():
    temporal = _sha("temporal")
    embedding_a = build_artifact_plan(ArtifactKind.EMBEDDING, {
        "source_revision_id": "rev_" + "5" * 32, "source_sha256": _sha("source"),
        "temporal_sampling_key": temporal, "embedding_profile_sha256": _sha("model-a"),
    })
    embedding_b = build_artifact_plan(ArtifactKind.EMBEDDING, {
        "source_revision_id": "rev_" + "5" * 32, "source_sha256": _sha("source"),
        "temporal_sampling_key": temporal, "embedding_profile_sha256": _sha("model-b"),
    })
    index_a = build_artifact_plan(ArtifactKind.SEARCH_INDEX, {
        "embedding_keys": (embedding_a.compatibility_key,), "index_schema_id": "vip-index-v1",
        "occurrence_projection_sha256": _sha("occurrences"),
    })
    index_b = build_artifact_plan(ArtifactKind.SEARCH_INDEX, {
        "embedding_keys": (embedding_b.compatibility_key,), "index_schema_id": "vip-index-v1",
        "occurrence_projection_sha256": _sha("occurrences"),
    })
    assert embedding_a.compatibility_key != embedding_b.compatibility_key
    assert index_a.compatibility_key != index_b.compatibility_key


def test_d07_preview_only_change_preserves_embedding_plan():
    common = {"source_revision_id": "rev_" + "6" * 32, "source_sha256": _sha("source"),
              "temporal_sampling_key": _sha("temporal")}
    preview_a = build_artifact_plan(ArtifactKind.PREVIEW, {**common, "preview_profile_sha256": _sha("preview-a")})
    preview_b = build_artifact_plan(ArtifactKind.PREVIEW, {**common, "preview_profile_sha256": _sha("preview-b")})
    embedding = build_artifact_plan(ArtifactKind.EMBEDDING, {**common, "embedding_profile_sha256": _sha("model")})
    assert preview_a.compatibility_key != preview_b.compatibility_key
    assert embedding.compatibility_key == build_artifact_plan(
        ArtifactKind.EMBEDDING, {**common, "embedding_profile_sha256": _sha("model")}).compatibility_key


def test_d08_temporal_sampling_change_invalidates_downstream_artifacts():
    source = {"source_revision_id": "rev_" + "7" * 32, "source_sha256": _sha("source")}
    sample_a = build_artifact_plan(ArtifactKind.TEMPORAL_SAMPLES, {**source, "temporal_profile_sha256": _sha("sample-a")})
    sample_b = build_artifact_plan(ArtifactKind.TEMPORAL_SAMPLES, {**source, "temporal_profile_sha256": _sha("sample-b")})
    embed_a = build_artifact_plan(ArtifactKind.EMBEDDING, {**source, "temporal_sampling_key": sample_a.compatibility_key,
                                                          "embedding_profile_sha256": _sha("model")})
    embed_b = build_artifact_plan(ArtifactKind.EMBEDDING, {**source, "temporal_sampling_key": sample_b.compatibility_key,
                                                          "embedding_profile_sha256": _sha("model")})
    assert sample_a.compatibility_key != sample_b.compatibility_key
    assert embed_a.compatibility_key != embed_b.compatibility_key


def test_d09_index_schema_incompatibility_is_explicit():
    embeddings = (_sha("embedding"),)
    common = {"embedding_keys": embeddings, "occurrence_projection_sha256": _sha("projection")}
    first = build_artifact_plan(ArtifactKind.SEARCH_INDEX, {**common, "index_schema_id": "schema-v1"})
    second = build_artifact_plan(ArtifactKind.SEARCH_INDEX, {**common, "index_schema_id": "schema-v2"})
    decision = evaluate_reuse(second, ArtifactReference.for_plan(first, "/missing"))
    assert decision.status is ReuseStatus.INCOMPATIBLE


def test_d10_missing_artifact_is_rejected(tmp_path):
    plan = _source_plan()
    decision = evaluate_reuse(plan, ArtifactReference.for_plan(plan, tmp_path / "missing"))
    assert decision.status is ReuseStatus.MISSING


def test_d11_artifact_digest_mismatch_is_rejected(tmp_path):
    plan = _source_plan()
    artifact = tmp_path / "artifact.bin"
    artifact.write_bytes(b"original")
    reference = ArtifactReference.create(plan, artifact)
    artifact.write_bytes(b"tampered")
    assert evaluate_reuse(plan, reference).status is ReuseStatus.CORRUPT


def test_d12_unknown_compatibility_metadata_fails_closed():
    with pytest.raises(ValueError, match="ARTIFACT_DEPENDENCIES_INVALID"):
        build_artifact_plan(ArtifactKind.TEMPORAL_SAMPLES, {
            "source_revision_id": "rev_" + "8" * 32, "source_sha256": _sha("source"),
            "temporal_profile_sha256": _sha("profile"), "unknown_magic": "yes",
        })


def test_d13_ambiguous_occurrence_identity_is_not_part_of_content_artifact_key():
    first = build_artifact_plan(ArtifactKind.TEMPORAL_SAMPLES, {
        "source_revision_id": "rev_" + "9" * 32, "source_sha256": _sha("same"),
        "temporal_profile_sha256": _sha("temporal"),
    })
    second = build_artifact_plan(ArtifactKind.TEMPORAL_SAMPLES, {
        "source_revision_id": "rev_" + "9" * 32, "source_sha256": _sha("same"),
        "temporal_profile_sha256": _sha("temporal"),
    })
    assert first.compatibility_key == second.compatibility_key
    index_a = build_artifact_plan(ArtifactKind.SEARCH_INDEX, {
        "embedding_keys": (_sha("embedding"),), "index_schema_id": "vip-index-v1",
        "occurrence_projection_sha256": _sha("ambiguous-candidate-set-a"),
    })
    index_b = build_artifact_plan(ArtifactKind.SEARCH_INDEX, {
        "embedding_keys": (_sha("embedding"),), "index_schema_id": "vip-index-v1",
        "occurrence_projection_sha256": _sha("ambiguous-candidate-set-b"),
    })
    assert index_a.compatibility_key != index_b.compatibility_key


def test_d14_reuse_decisions_are_deterministic_and_explainable():
    deps = {"source_revision_id": "rev_" + "a" * 32, "source_sha256": _sha("source"),
            "temporal_profile_sha256": _sha("profile")}
    first = build_artifact_plan(ArtifactKind.TEMPORAL_SAMPLES, deps)
    second = build_artifact_plan(ArtifactKind.TEMPORAL_SAMPLES, dict(reversed(tuple(deps.items()))))
    assert first.compatibility_key == second.compatibility_key
    assert first.dependencies == second.dependencies


def test_video_window_profile_fingerprints_use_existing_contract_fields():
    from vip_fvs.personal_local_library_snapshot import VideoWindowCompatibility
    compatibility = VideoWindowCompatibility.from_dict({
        "video_space_id": "space", "runtime_identity": "runtime", "profile_fingerprint": "profile",
        "representation_kind": "VIDEO_WINDOW", "model_identity": "model", "processor_identity": "processor",
        "encoder_contract": "encoder", "d01_fingerprint": _sha("d01"), "semantic_space_id": "space",
        "dimension": 3, "dtype": "<f4", "normalization_tolerance": 0.01,
        "window_construction": {"id": "windows"}, "sampling_policy": {"id": "sample", "version": 1},
        "preprocessing": {"id": "preprocess"}, "stream_selection": {"id": "stream"},
        "source_time_policy": {"id": "pts"},
    })
    temporal, embedding = build_video_window_profiles(compatibility)
    assert temporal == profile_fingerprint({
        "window_construction": {"id": "windows"}, "sampling_policy": {"id": "sample", "version": 1},
        "preprocessing": {"id": "preprocess"}, "stream_selection": {"id": "stream"},
        "source_time_policy": {"id": "pts"},
    })
    assert embedding == profile_fingerprint({
        "runtime_identity": "runtime", "profile_fingerprint": "profile", "model_identity": "model",
        "processor_identity": "processor", "encoder_contract": "encoder", "d01_fingerprint": _sha("d01"),
        "dimension": 3, "dtype": "<f4", "normalization_tolerance": 0.01,
    })
