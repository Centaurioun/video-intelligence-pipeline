import json
import pathlib
import os
from pathlib import Path

import pytest

from gate1.artifacts import (
    ArtifactRegistry,
    ArtifactSpec,
    validate_registry,
    ARTIFACT_MANIFEST_PATH,
    ArtifactManifest,
    load_closed_run,
    walk_run_root,
    registry_digest,
    synthetic_v1_registry,
    write_run,
)
from gate1.canonical import canonical_json_bytes, canonical_jsonl_bytes
from gate1.errors import ErrorCode, Gate1Error

EXPECTED_PATHS = {
    "comparison.json",
    "capability_descriptors.jsonl",
    "source_split.json",
    "frozen_population.json",
    "ranking_inputs.jsonl",
    "candidate_outputs.jsonl",
    "arm_outputs.jsonl",
    "ranked_outputs.jsonl",
    "unit_dispositions.jsonl",
    "frozen_evaluation_inputs.json",
    "evaluation_envelope.json",
    "evaluation_report.json",
    "result.json",
    "artifact_manifest.json",
}


def payloads():
    return {
        "comparison.json": {"schema_version": "1.0", "comparison_id": "cmp-1"},
        "capability_descriptors.jsonl": [{"capability_id": "cap-a"}],
        "source_split.json": {"schema_version": "source_split.v1"},
        "frozen_population.json": {"schema_version": "gate1.frozen_population.v1"},
        "ranking_inputs.jsonl": [{"arm_id": "arm-a"}],
        "candidate_outputs.jsonl": [{"candidate_id": "c1"}],
        "arm_outputs.jsonl": [{"arm_id": "arm-a"}],
        "ranked_outputs.jsonl": [{"arm_id": "arm-a"}],
        "unit_dispositions.jsonl": [{"unit_id": "u1"}],
        "frozen_evaluation_inputs.json": {"schema_version": "evaluation_inputs.v1"},
        "evaluation_envelope.json": {"schema_version": "evaluation_envelope.v1"},
        "evaluation_report.json": {"schema_version": "gate1.evaluation_report.v1"},
        "result.json": {"schema_version": "result.v1"},
    }


def tmp_path_run():
    import tempfile
    root = pathlib.Path(tempfile.mkdtemp()) / "run"
    write_run(payloads(), root)
    return root


def build_run(tmp_path):
    root = tmp_path / "run"
    manifest = write_run(payloads(), root)
    return root, manifest


def test_synthetic_v1_registry_has_exact_fourteen_artifacts():
    registry = synthetic_v1_registry()
    assert set(registry.expected_paths) == EXPECTED_PATHS
    assert len(registry.specs) == 14
    assert registry.run_shape == "synthetic-v1"
    assert registry_digest(registry) == registry.digest


def test_registry_requires_every_declared_artifact(tmp_path):
    incomplete = payloads()
    incomplete.pop("result.json")
    with pytest.raises(Gate1Error, match="ARTIFACT_CLOSURE"):
        write_run(incomplete, tmp_path / "run")
    extra = payloads()
    extra["undeclared.json"] = {"schema_version": "1.0"}
    with pytest.raises(Gate1Error, match="ARTIFACT_CLOSURE"):
        write_run(extra, tmp_path / "run")


def test_canonical_serialization_digest_and_reference_integrity(tmp_path):
    root, manifest = build_run(tmp_path)
    assert isinstance(manifest, ArtifactManifest)
    assert manifest.registry_digest == synthetic_v1_registry().digest
    loaded = load_closed_run(root)
    assert set(loaded) == EXPECTED_PATHS - {ARTIFACT_MANIFEST_PATH}
    assert loaded["comparison.json"] == payloads()["comparison.json"]
    # Canonical bytes on disk are exactly the canonical encoding of the payload.
    assert (root / "comparison.json").read_bytes() == canonical_json_bytes(payloads()["comparison.json"])
    assert (root / "ranking_inputs.jsonl").read_bytes() == canonical_jsonl_bytes(payloads()["ranking_inputs.jsonl"])


def test_missing_required_and_unexpected_file_or_directory_rejected(tmp_path):
    root, _ = build_run(tmp_path)
    (root / "result.json").unlink()
    with pytest.raises(Gate1Error, match="ARTIFACT_CLOSURE"):
        load_closed_run(root)

    root, _ = build_run(tmp_path / "b")
    (root / "undeclared.json").write_bytes(canonical_json_bytes({"a": 1}))
    with pytest.raises(Gate1Error, match="ARTIFACT_CLOSURE"):
        load_closed_run(root)

    root, _ = build_run(tmp_path / "c")
    (root / "empty_nested").mkdir()
    with pytest.raises(Gate1Error, match="ARTIFACT_CLOSURE"):
        load_closed_run(root)


def test_exact_walk_matches_manifest_path_set_including_symlinks_and_empty_dirs(tmp_path):
    root, _ = build_run(tmp_path)
    assert {entry.relative for entry in _walk(root)} == EXPECTED_PATHS
    target = tmp_path / "outside.json"
    target.write_bytes(canonical_json_bytes({"a": 1}))
    os.symlink(target, root / "linked.json")
    with pytest.raises(Gate1Error, match="ARTIFACT_CLOSURE"):
        load_closed_run(root)


def _walk(root):
    from gate1.artifacts import walk_run_root

    return walk_run_root(root)


def test_noncanonical_json_and_jsonl_rejected(tmp_path):
    root, _ = build_run(tmp_path)
    (root / "result.json").write_bytes(b'{"schema_version": "result.v1", "a": 1}')
    with pytest.raises(Gate1Error, match="NON_CANONICAL"):
        load_closed_run(root)

    root, _ = build_run(tmp_path / "b")
    (root / "ranking_inputs.jsonl").write_bytes(b'{"arm_id":"arm-a"}\r\n')
    with pytest.raises(Gate1Error, match="NON_CANONICAL"):
        load_closed_run(root)


def test_duplicate_json_keys_and_trailing_data_rejected(tmp_path):
    root, _ = build_run(tmp_path)
    (root / "result.json").write_bytes(b'{"a":1,"a":2}\n')
    with pytest.raises(Gate1Error, match="NON_CANONICAL"):
        load_closed_run(root)

    root, _ = build_run(tmp_path / "b")
    (root / "result.json").write_bytes(b'{"a":1} {"b":2}\n')
    with pytest.raises(Gate1Error, match="NON_CANONICAL"):
        load_closed_run(root)


def test_unsupported_schema_version_rejected(tmp_path):
    root, _ = build_run(tmp_path)
    manifest_path = root / ARTIFACT_MANIFEST_PATH
    manifest = json.loads(manifest_path.read_text())
    for entry in manifest["entries"]:
        if entry["path"] == "result.json":
            entry["schema_version"] = "result.v99"
    manifest_path.write_bytes(canonical_json_bytes(manifest))
    with pytest.raises(Gate1Error, match="UNSUPPORTED_SCHEMA_VERSION"):
        load_closed_run(root)


def test_duplicate_and_dangling_identity_rejected(tmp_path):
    root, _ = build_run(tmp_path)
    manifest_path = root / ARTIFACT_MANIFEST_PATH
    manifest = json.loads(manifest_path.read_text())
    manifest["entries"].append(dict(manifest["entries"][0]))
    manifest_path.write_bytes(canonical_json_bytes(manifest))
    with pytest.raises(Gate1Error, match="DUPLICATE_ARTIFACT_ENTRY"):
        load_closed_run(root)

    root, _ = build_run(tmp_path / "b")
    manifest_path = root / ARTIFACT_MANIFEST_PATH
    manifest = json.loads(manifest_path.read_text())
    manifest["entries"].append({
        "path": "ghost.json", "kind": "RESULT", "schema_version": "1.0",
        "producer": "runner", "digest": "a" * 64,
    })
    manifest_path.write_bytes(canonical_json_bytes(manifest))
    with pytest.raises(Gate1Error, match="ARTIFACT_CLOSURE"):
        load_closed_run(root)


def test_tampered_artifact_digest_rejected(tmp_path):
    root, _ = build_run(tmp_path)
    # Rewrite an artifact so its bytes no longer match the manifest digest.
    (root / "result.json").write_bytes(canonical_json_bytes({"schema_version": "result.v1", "tampered": True}))
    with pytest.raises(Gate1Error, match="ARTIFACT_DIGEST_MISMATCH"):
        load_closed_run(root)


def test_load_closed_run_ignores_a_registry_supplied_by_the_run_directory(tmp_path):
    root, _ = build_run(tmp_path)
    # A run directory cannot smuggle its own trust anchor.
    (root / "registry.v1.json").write_bytes(canonical_json_bytes({"run_shape": "attacker"}))
    with pytest.raises(Gate1Error, match="ARTIFACT_CLOSURE"):
        load_closed_run(root)


def test_shipped_registry_schema_declares_the_same_fourteen_paths():
    """T9-2: the code-shipped registry schema must name exactly the registry's paths."""
    schema = json.loads((Path(__file__).parents[3] / "schemas" / "gate1" / "registry.v1.json").read_text())
    declared = [item["properties"]["path"]["const"]
                for item in schema["properties"]["artifacts"]["prefixItems"]]
    assert declared == [spec.path for spec in synthetic_v1_registry().specs]
    assert set(declared) == EXPECTED_PATHS


def test_payload_failure_does_not_poison_the_destination(tmp_path):
    """T9-3: a bad payload must not leave a partially written run root."""
    broken = payloads()
    broken["unit_dispositions.jsonl"] = None
    destination = tmp_path / "partial"
    with pytest.raises(Gate1Error):
        write_run(broken, destination)
    assert not (destination / ARTIFACT_MANIFEST_PATH).exists()
    # The destination was left usable: a corrected run into the same root succeeds.
    manifest = write_run(payloads(), destination)
    assert manifest.registry_digest == synthetic_v1_registry().digest
    assert set(load_closed_run(destination)) == EXPECTED_PATHS - {ARTIFACT_MANIFEST_PATH}


def test_registry_declares_unique_artifact_identity_and_parent_graph():
    registry = synthetic_v1_registry()
    ids = [spec.artifact_id for spec in registry.specs]
    assert len(ids) == len(set(ids)) == 14
    assert all(spec.parents for spec in registry.specs if spec.artifact_id == "artifact_manifest")
    assert len([s for s in registry.specs if s.artifact_id == "artifact_manifest"][0].parents) == 13
    validate_registry(registry)


def test_duplicate_artifact_identity_fails_closed():
    base = synthetic_v1_registry().specs
    duplicated = (base[0], base[1].__class__(**{**base[1].to_projection(), "artifact_id": base[0].artifact_id,
                                                 "parents": ()}))
    with pytest.raises(Gate1Error, match="DUPLICATE_ARTIFACT_ID"):
        validate_registry(ArtifactRegistry("synthetic-v1", duplicated))


def test_dangling_parent_reference_fails_closed():
    base = list(synthetic_v1_registry().specs)
    broken = ArtifactSpec(**{**base[1].to_projection(), "parents": ("nonexistent",)})
    base[1] = broken
    with pytest.raises(Gate1Error, match="DANGLING_ARTIFACT_REFERENCE"):
        validate_registry(ArtifactRegistry("synthetic-v1", tuple(base)))


def test_stage_inappropriate_parent_reference_fails_closed():
    base = list(synthetic_v1_registry().specs)
    # a first-stage artifact may not depend on a late-stage one
    broken = ArtifactSpec(**{**base[0].to_projection(), "parents": ("evaluation_report",)})
    base[0] = broken
    with pytest.raises(Gate1Error, match="STAGE_INAPPROPRIATE_REFERENCE"):
        validate_registry(ArtifactRegistry("synthetic-v1", tuple(base)))


def test_registry_payload_versions_agree_with_the_shipped_schemas():
    """The declared payload-local version must equal the shipped schema's const where present."""
    registry = synthetic_v1_registry()
    for spec in registry.specs:
        schema_path = Path(__file__).parents[3] / "schemas" / "gate1" / f"{spec.artifact_id}.v1.json"
        if not schema_path.exists():
            continue
        const = json.loads(schema_path.read_text()).get("properties", {}).get("schema_version", {}).get("const")
        if const is not None:
            assert spec.payload_schema_version == const, spec.artifact_id


def test_cyclic_parent_reference_fails_closed():
    """Equal-order artifacts could otherwise form a cycle that the order rule allows."""
    first = ArtifactSpec("a", "a.json", "RESULT", "a.v1", None, "runner", "result", "json", 0, ("b",))
    second = ArtifactSpec("b", "b.json", "RESULT", "b.v1", None, "runner", "result", "json", 0, ("a",))
    with pytest.raises(Gate1Error, match="CYCLIC_ARTIFACT_REFERENCE"):
        validate_registry(ArtifactRegistry("synthetic-v1", (first, second)))


def test_manifest_entry_must_be_closed():
    """T9-4: an entry with a missing or extra key must fail closed.

    The manifest is now validated against artifact_manifest.v1 at load, so the closed
    schema layer names the missing and undeclared entry keys before the semantic
    manifest checks run. Either typed refusal is acceptable; the entry must not pass.
    """
    root = tmp_path_run()
    manifest = json.loads((root / ARTIFACT_MANIFEST_PATH).read_text())
    manifest["entries"][0] = {k: v for k, v in manifest["entries"][0].items() if k != "producer"}
    manifest["entries"][0]["smuggled"] = True
    (root / ARTIFACT_MANIFEST_PATH).write_bytes(canonical_json_bytes(manifest))
    with pytest.raises(Gate1Error) as caught:
        load_closed_run(root)
    assert caught.value.code in {
        ErrorCode.INVALID_ARTIFACT_PAYLOAD, ErrorCode.INVALID_ARTIFACT_MANIFEST,
    }
    assert "producer" in caught.value.detail


def test_manifest_entry_producer_must_match_the_registry():
    root = tmp_path_run()
    manifest = json.loads((root / ARTIFACT_MANIFEST_PATH).read_text())
    manifest["entries"][0]["producer"] = "attacker"
    (root / ARTIFACT_MANIFEST_PATH).write_bytes(canonical_json_bytes(manifest))
    with pytest.raises(Gate1Error, match="INVALID_ARTIFACT_MANIFEST"):
        load_closed_run(root)


def test_non_regular_entry_at_a_declared_path_is_refused(tmp_path):
    """L04-01: a FIFO at a declared artifact path must be refused, not opened.

    Opening a FIFO blocks until a writer appears, so classifying it as a regular file
    turned the trust-anchor walk into an unbounded hang (and a sparse artifact into an
    unbounded read). The entry must be classified without opening it and refused.
    """
    root = tmp_path / "run"
    root.mkdir()
    fifo = root / "result.json"
    os.mkfifo(fifo)
    with pytest.raises(Gate1Error, match="ARTIFACT_CLOSURE"):
        load_closed_run(root)


def test_run_root_walk_reports_exact_entry_types(tmp_path):
    """Entry kinds are observed, not assumed."""
    root = tmp_path / "walk"
    (root / "sub").mkdir(parents=True)
    (root / "plain.json").write_bytes(b"{}")
    (root / "link.json").symlink_to(root / "plain.json")
    os.mkfifo(root / "pipe")
    kinds = {entry.relative: entry.kind for entry in walk_run_root(root)}
    assert kinds["plain.json"] == "file"
    assert kinds["sub"] == "dir"
    assert kinds["link.json"] == "symlink"
    assert kinds["pipe"] == "other"


# --- Root-J continuation: registry/path confinement (J-R4) ---

def _mutated_registry(index, **changes):
    import dataclasses
    base = synthetic_v1_registry()
    specs = list(base.specs)
    specs[index] = dataclasses.replace(specs[index], **changes)
    return ArtifactRegistry(base.run_shape, tuple(specs))


@pytest.mark.parametrize("changes", [
    {"path": "../pwned.json"},
    {"path": "a/../../pwned.json"},
    {"path": "/tmp/pwned.json"},
    {"path": "a\\b.json"},
    {"path": ""},
    {"path": "./result.json"},
])
def test_non_confined_artifact_path_is_rejected(changes):
    """No caller-supplied registry path may escape the supplied run root."""
    with pytest.raises(Gate1Error, match="INVALID_ARTIFACT_PATH"):
        validate_registry(_mutated_registry(0, **changes))


@pytest.mark.parametrize("changes,code", [
    ({"kind": "NOT_A_KIND"}, "INVALID_ARTIFACT_KIND"),
    ({"encoding": "xml"}, "INVALID_ARTIFACT_ENCODING"),
    ({"order": -1}, "INVALID_ARTIFACT_STAGE"),
    ({"order": True}, "INVALID_ARTIFACT_STAGE"),
    ({"producer": ""}, "INVALID_ARTIFACT_ID"),
    ({"stage": ""}, "INVALID_ARTIFACT_STAGE"),
    ({"required": "yes"}, "INVALID_ARTIFACT_MANIFEST"),
    ({"parents": ("comparison", "comparison")}, "DUPLICATE_ARTIFACT_ID"),
    ({"parents": ["comparison"]}, "INVALID_ARTIFACT_REFERENCE"),
])
def test_invalid_registry_declaration_is_rejected(changes, code):
    with pytest.raises(Gate1Error, match=code):
        validate_registry(_mutated_registry(0, **changes))


def test_duplicate_id_and_path_across_specs_are_rejected():
    base = synthetic_v1_registry()
    with pytest.raises(Gate1Error, match="DUPLICATE_ARTIFACT_ID"):
        validate_registry(_mutated_registry(1, artifact_id=base.specs[0].artifact_id))
    with pytest.raises(Gate1Error, match="DUPLICATE_ARTIFACT_PATH"):
        validate_registry(_mutated_registry(1, path=base.specs[0].path))


def test_valid_registry_still_validates():
    validate_registry(synthetic_v1_registry())


def test_write_run_refuses_an_escaping_registry_and_writes_nothing_outside(tmp_path):
    """The confinement property is about effects, not only about validation."""
    destination = tmp_path / "run"
    escaping = _mutated_registry(0, path="../escaped.json")
    with pytest.raises(Gate1Error, match="INVALID_ARTIFACT_PATH"):
        write_run({}, destination, registry=escaping)
    assert not (tmp_path / "escaped.json").exists()
    assert not destination.exists()


def test_load_closed_run_validates_a_caller_supplied_registry(tmp_path):
    """An unvalidated registry must not reach the load path either."""
    root, _ = build_run(tmp_path)
    escaping = _mutated_registry(0, path="../escaped.json")
    with pytest.raises(Gate1Error, match="INVALID_ARTIFACT_PATH"):
        load_closed_run(root, registry=escaping)
