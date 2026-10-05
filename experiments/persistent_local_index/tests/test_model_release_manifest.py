"""T1 structural contract checks for protected model release manifest v2.

Attack-matrix coverage owned by T1: A01 schema version, A02 unknown fields,
A05 immutable revision/family constants, A08 closed role-tagged sets and
required processor paths, A10 distinct raw/set digests, A11 processor/
preprocessor digest fields, A12 closed semantic identity fields, A19/A20
auxiliary and role preservation, and A22 explicit source/release
transformation binding.
These are schema-shape checks only; they do not inspect artifact bytes or
implement transformation verification.
"""

import json
import re
from pathlib import Path

import pytest

from persistent_local_index import model_release_manifest as release_manifest
from persistent_local_index.model_space import SemanticSpace, semantic_space_id


SCHEMA_PATH = (
    Path(__file__).resolve().parents[3]
    / "schemas"
    / "protected-model-release-manifest.v2.json"
)
SCHEMA_VERSION = "protected-model-release-manifest.v2"
ROLES = {
    "runtime_weight",
    "runtime_processor_tokenizer_asset",
    "auxiliary_evidence",
}
PROCESSOR_PATHS = {
    "config.json",
    "preprocessor_config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "spiece.model",
}
SHA256_PATTERN = r"^[0-9a-f]{64}$"


def load_schema():
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def dereference(schema, node):
    ref = node.get("$ref")
    if ref is None:
        return node
    assert ref.startswith("#/$defs/")
    return schema["$defs"][ref.removeprefix("#/$defs/")]


def test_schema_has_exact_v2_version_and_closed_top_level_object():
    schema = load_schema()
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["properties"]["schema_version"]["const"] == SCHEMA_VERSION
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(schema["properties"])


def test_every_governed_nested_object_is_closed():
    schema = load_schema()
    objects = []

    def visit(node):
        if isinstance(node, dict):
            if node.get("type") == "object":
                objects.append(node)
            for child in node.values():
                visit(child)
        elif isinstance(node, list):
            for child in node:
                visit(child)

    visit(schema)
    objects = list({id(node): node for node in objects}.values())
    for node in objects:
        assert node["additionalProperties"] is False
        assert set(node["required"]) == set(node["properties"])


def test_file_records_require_exact_path_role_size_and_digest_fields():
    schema = load_schema()
    record = schema["$defs"]["role_file_record"]
    assert record["additionalProperties"] is False
    assert set(record["required"]) == {"relative_path", "role", "byte_size", "sha256"}
    assert set(record["properties"]) == {"relative_path", "role", "byte_size", "sha256"}
    assert set(record["properties"]["role"]["enum"]) == ROLES
    assert record["properties"]["byte_size"]["minimum"] == 0


def test_all_six_digest_concepts_are_distinct_required_fields():
    schema = load_schema()
    required = set(schema["required"])
    digest_fields = {
        "raw_weights_content_sha256",
        "weight_set_manifest_digest",
        "processor_digest",
        "image_preprocessing_digest",
        "full_release_manifest_digest",
        "space_id",
    }
    assert digest_fields <= required
    for field in digest_fields:
        assert field in schema["properties"]
    assert "weights_sha256" not in schema["properties"]


def test_source_and_release_are_separate_closed_role_file_sets():
    schema = load_schema()
    for field in ("source_file_set", "release_file_set"):
        assert field in schema["required"]
        assert schema["properties"][field]["items"]["$ref"] == "#/$defs/role_file_record"
    assert schema["properties"]["source_file_set"]["x-set-kind"] == "source"
    assert schema["properties"]["release_file_set"]["x-set-kind"] == "release"


def test_each_source_and_release_set_constrains_the_six_processor_paths():
    schema = load_schema()
    for field in ("source_file_set", "release_file_set"):
        required_paths = {
            entry["contains"]["properties"]["relative_path"]["const"]
            for entry in schema["properties"][field]["allOf"]
            if "relative_path" in entry["contains"]["properties"]
        }
        assert required_paths == PROCESSOR_PATHS
        assert set(schema["properties"][field]["x-required-processor-paths"]) == PROCESSOR_PATHS


def test_each_source_and_release_set_requires_at_least_one_runtime_weight():
    schema = load_schema()
    for field in ("source_file_set", "release_file_set"):
        weight_constraints = [
            entry
            for entry in schema["properties"][field]["allOf"]
            if entry.get("x-role-cardinality") == "runtime_weight"
        ]
        assert len(weight_constraints) == 1
        assert weight_constraints[0]["minContains"] == 1


def test_processor_role_paths_are_restricted_to_the_approved_six_names():
    schema = load_schema()
    record = dereference(schema, schema["properties"]["source_file_set"]["items"])
    path_rules = [
        rule
            for rule in record.get("allOf", [])
        if rule.get("if", {}).get("properties", {}).get("role", {}).get("const")
        == "runtime_processor_tokenizer_asset"
    ]
    assert len(path_rules) == 1
    path_rule = path_rules[0]
    allowed = set(path_rule["then"]["properties"]["relative_path"]["enum"])
    assert allowed == PROCESSOR_PATHS


def test_transformation_reference_and_nullable_identity_rule_are_explicit():
    schema = load_schema()
    transform = schema["properties"]["source_release_transformation"]
    assert transform["oneOf"][0] == {"type": "null"}
    ref = transform["oneOf"][1]
    assert ref["$ref"] == "#/$defs/source_release_transformation"
    assert ref["x-null-allowed-only-when"] == (
        "source_file_set and release_file_set have identical "
        "relative_path, role, byte_size, and sha256 projections"
    )
    definition = dereference(schema, ref)
    assert set(definition["required"]) >= {
        "manifest_ref",
        "manifest_sha256",
        "source_file_set_digest",
        "release_file_set_digest",
    }


def test_authority_binds_expected_release_and_transformation_digests():
    schema = load_schema()
    authority = schema["$defs"]["selection_authority"]["properties"]
    expected = {
        "expected_schema_version",
        "expected_role_assignment_digest",
        "expected_source_file_set_digest",
        "expected_release_file_set_digest",
        "expected_transformation_manifest_sha256",
    }
    assert expected <= set(authority)
    assert expected <= set(schema["$defs"]["selection_authority"]["required"])
    assert authority["expected_schema_version"]["const"] == SCHEMA_VERSION


def test_unknown_fields_are_disallowed_in_every_declared_schema_object():
    schema = load_schema()
    assert schema["additionalProperties"] is False
    for name, node in schema["$defs"].items():
        if node.get("type") == "object":
            assert node["additionalProperties"] is False, name


def test_digest_fields_use_lowercase_full_sha256_pattern():
    schema = load_schema()
    digest_fields = [
        "source_file_set_digest",
        "release_file_set_digest",
        "weight_set_manifest_digest",
        "processor_digest",
        "image_preprocessing_digest",
        "space_id",
        "role_assignment_digest",
        "full_release_manifest_digest",
    ]
    for field in digest_fields:
        assert dereference(schema, schema["properties"][field])["pattern"] == SHA256_PATTERN
    pattern = re.compile(SHA256_PATTERN)
    assert pattern.fullmatch("a" * 64)
    assert not pattern.fullmatch("A" * 64)
    assert not pattern.fullmatch("a" * 63)


def test_authority_digest_fields_use_lowercase_full_sha256_pattern():
    schema = load_schema()
    authority = schema["$defs"]["selection_authority"]["properties"]
    for field in (
        "expected_role_assignment_digest",
        "expected_source_file_set_digest",
        "expected_release_file_set_digest",
    ):
        assert dereference(schema, authority[field])["pattern"] == SHA256_PATTERN


def _v1_payload():
    return {
        "schema_version": "protected-model-release-manifest.v1",
        "model_identity": "example/siglip",
        "frozen_revision": "1" * 40,
        "model_family": "SigLIP",
        "weight_shards": [
            {"relative_path": "model.safetensors", "byte_size": 3, "sha256": "a" * 64}
        ],
        "weights_sha256": "b" * 64,
        "processor_tokenizer_assets": [
            {"relative_path": name, "byte_size": 1, "sha256": "c" * 64}
            for name in sorted(PROCESSOR_PATHS)
        ],
        "processor_digest": "d" * 64,
        "image_preprocessing_digest": "e" * 64,
        "text_preprocessing_contract": "padding=max_length",
        "embedding_dim": 768,
        "dtype": "float32",
        "normalization": "l2",
        "space_id": "f" * 64,
        "selection_authority": {
            "authority_source_ref": "authority.json",
            "authority_source_sha256": "a" * 64,
            "expected_model_identity": "example/siglip",
            "expected_frozen_revision": "1" * 40,
            "expected_weights_sha256": "b" * 64,
            "expected_processor_digest": "d" * 64,
            "expected_image_preprocessing_digest": "e" * 64,
            "expected_space_id": "f" * 64,
        },
        "artifact_source_provenance": {
            "source_kind": "already_present_local_bytes",
            "provenance_ref": "inventory.json",
            "provenance_sha256": "a" * 64,
            "source_revision": "local-r1",
        },
        "source_path_identity": {
            "canonical_absolute_path": "/models/example",
            "device_id": 1,
            "inode": 2,
            "owner_uid": 3,
            "owner_gid": 4,
            "mode_octal": "0700",
            "symlink_free": True,
        },
        "protected_release_path": "/protected/releases/example/1",
        "publication_generation": 1,
        "network_policy": {
            "offline_required": True,
            "downloads_allowed": False,
            "network_fallback_allowed": False,
            "caller_cache_or_path_override_allowed": False,
        },
    }


def _valid_v2_payload():
    records = [
        {"relative_path": "model.safetensors", "role": "runtime_weight", "byte_size": 3, "sha256": "a" * 64}
    ] + [
        {"relative_path": name, "role": "runtime_processor_tokenizer_asset", "byte_size": 1, "sha256": "b" * 64}
        for name in sorted(PROCESSOR_PATHS)
    ]
    records.sort(key=lambda record: record["relative_path"].encode("utf-8"))
    digest = "c" * 64
    return {
        "schema_version": SCHEMA_VERSION,
        "model_identity": "example/siglip",
        "frozen_revision": "1" * 40,
        "model_family": "SigLIP",
        "source_file_set": records,
        "source_file_set_digest": digest,
        "release_file_set": records,
        "release_file_set_digest": digest,
        "raw_weights_content_sha256": "a" * 64,
        "weight_set_manifest_digest": "d" * 64,
        "source_release_transformation": None,
        "processor_digest": "e" * 64,
        "image_preprocessing_digest": "f" * 64,
        "text_preprocessing_contract": "padding=max_length",
        "embedding_dim": 768,
        "dtype": "float32",
        "normalization": "l2",
        "space_id": "0" * 64,
        "runtime_processor_tokenizer_implementation": {
            "name": "transformers", "version": "4.0", "revision": None,
            "implementation_digest": None,
        },
        "selection_authority": {
            "authority_source_ref": "authority.json", "authority_source_sha256": digest,
            "expected_model_identity": "example/siglip", "expected_frozen_revision": "1" * 40,
            "expected_raw_weights_content_sha256": "a" * 64,
            "expected_weight_set_manifest_digest": "d" * 64,
            "expected_processor_digest": "e" * 64,
            "expected_image_preprocessing_digest": "f" * 64,
            "expected_space_id": "0" * 64,
            "expected_schema_version": SCHEMA_VERSION,
            "expected_role_assignment_digest": digest,
            "expected_source_file_set_digest": digest,
            "expected_release_file_set_digest": digest,
            "expected_transformation_manifest_sha256": None,
        },
        "artifact_source_provenance": {
            "source_kind": "already_present_local_bytes", "provenance_ref": "inventory.json",
            "provenance_sha256": digest, "source_revision": "local-r1",
        },
        "source_root_identity": {
            "canonical_absolute_path": "/models/example", "device_id": 1, "inode": 2,
            "owner_uid": 3, "owner_gid": 4, "mode_octal": "0700", "symlink_free": True,
        },
        "protected_release_path": "/protected/releases/example/1",
        "publication_generation": 1,
        "network_policy": {
            "offline_required": True, "downloads_allowed": False,
            "network_fallback_allowed": False, "caller_cache_or_path_override_allowed": False,
        },
        "role_assignment_digest": digest,
        "full_release_manifest_digest": digest,
    }


def _encoded(payload):
    return json.dumps(payload, separators=(",", ":"), allow_nan=False).encode()


@pytest.mark.parametrize("payload", [
    b'{"schema_version":"protected-model-release-manifest.v1","schema_version":"protected-model-release-manifest.v1"}',
])
def test_duplicate_json_keys_are_rejected(payload):
    with pytest.raises(ValueError, match="DUPLICATE_JSON_KEY"):
        release_manifest.load_release_manifest(payload, enable_v2=True)


def test_missing_schema_version_is_rejected():
    payload = _v1_payload()
    del payload["schema_version"]
    with pytest.raises(ValueError, match="MISSING_SCHEMA_VERSION"):
        release_manifest.load_release_manifest(_encoded(payload), enable_v2=True)


@pytest.mark.parametrize("version", [None, 2, "protected-model-release-manifest.v2 ", "v2"])
def test_malformed_schema_version_is_rejected(version):
    payload = _v1_payload()
    payload["schema_version"] = version
    with pytest.raises(ValueError, match="MALFORMED_SCHEMA_VERSION"):
        release_manifest.load_release_manifest(_encoded(payload), enable_v2=True)


@pytest.mark.parametrize("raw,enable_v2,expected", [
    (b"{}", True, "MISSING_SCHEMA_VERSION"),
    (b'{"schema_version":null}', True, "MALFORMED_SCHEMA_VERSION"),
    (b'{"schema_version":"protected-model-release-manifest.v3"}', True, "UNKNOWN_SCHEMA_VERSION"),
    (b'{"schema_version":"protected-model-release-manifest.v2"}', False, "V2_DISABLED"),
    (b'{"schema_version":"protected-model-release-manifest.v1","schema_version":"protected-model-release-manifest.v1"}', True, "DUPLICATE_JSON_KEY"),
])
def test_dispatch_refusals_precede_schema_or_artifact_path_reads(monkeypatch, raw, enable_v2, expected):
    def unexpected_read(*args, **kwargs):
        raise AssertionError("path read before version refusal")
    monkeypatch.setattr(Path, "read_text", unexpected_read)
    monkeypatch.setattr(Path, "read_bytes", unexpected_read)
    with pytest.raises(ValueError, match=expected):
        release_manifest.load_release_manifest(raw, enable_v2=enable_v2)


def test_v2_dispatch_requires_explicit_enablement():
    with pytest.raises(ValueError, match="V2_DISABLED"):
        release_manifest.load_release_manifest(_encoded(_valid_v2_payload()), enable_v2=False)


def test_exact_v1_is_accepted_and_original_raw_bytes_are_retained():
    raw = (json.dumps(_v1_payload(), indent=2) + "\n").encode()
    parsed = release_manifest.load_release_manifest(raw, enable_v2=False)
    assert parsed.schema_version == "protected-model-release-manifest.v1"
    assert parsed.raw_bytes == raw
    assert parsed.raw_bytes_sha256 == release_manifest.compute_raw_weights_content_sha256(raw)


def test_v1_aggregate_weights_digest_is_not_relabelled_as_a_v2_digest():
    parsed = release_manifest.load_v1_manifest(_encoded(_v1_payload()))
    assert parsed.value["weights_sha256"] == "b" * 64
    assert parsed.weights_sha256 == "b" * 64
    assert parsed.raw_bytes_sha256 == release_manifest.compute_raw_weights_content_sha256(
        _encoded(_v1_payload())
    )
    assert not hasattr(parsed, "raw_weights_content_sha256")
    assert not hasattr(parsed, "weight_set_manifest_digest")


def test_v2_unknown_property_is_refused():
    payload = _valid_v2_payload()
    payload["unapproved"] = True
    with pytest.raises(ValueError, match="SCHEMA_VALIDATION_FAILED"):
        release_manifest.load_v2_manifest(_encoded(payload))


@pytest.mark.parametrize("field", ["source_file_set", "release_file_set"])
def test_v2_repeated_file_path_with_different_record_data_is_refused(field):
    payload = _valid_v2_payload()
    records = [dict(record) for record in payload[field]]
    weight_record = next(record for record in records if record["role"] == "runtime_weight")
    conflicting_record = dict(weight_record, byte_size=weight_record["byte_size"] + 1)
    records.append(conflicting_record)
    payload[field] = records
    with pytest.raises(ValueError, match="DUPLICATE_DIGEST_PATH"):
        release_manifest.load_v2_manifest(_encoded(payload))


@pytest.mark.parametrize("field", ["source_file_set", "release_file_set"])
def test_v2_file_sets_must_arrive_in_utf8_path_order(field):
    payload = _valid_v2_payload()
    payload[field] = list(reversed(payload[field]))
    with pytest.raises(ValueError, match="FILE_SET_PATH_ORDER_INVALID"):
        release_manifest.load_v2_manifest(_encoded(payload))


def test_v2_single_runtime_weight_requires_raw_content_digest():
    payload = _valid_v2_payload()
    payload["raw_weights_content_sha256"] = None
    with pytest.raises(ValueError, match="RAW_WEIGHT_DIGEST_NULLABILITY_INVALID"):
        release_manifest.load_v2_manifest(_encoded(payload))


def test_v2_null_transformation_requires_identical_file_projections():
    payload = _valid_v2_payload()
    payload["release_file_set"] = [dict(record) for record in payload["release_file_set"]]
    payload["release_file_set"][0]["sha256"] = "9" * 64
    with pytest.raises(ValueError, match="TRANSFORMATION_NULL_REQUIRES_IDENTICAL_FILE_SETS"):
        release_manifest.load_v2_manifest(_encoded(payload))


def test_non_finite_numeric_values_are_refused():
    raw = _encoded(_valid_v2_payload()).replace(b'"embedding_dim":768', b'"embedding_dim":NaN')
    with pytest.raises(ValueError, match="NON_FINITE_NUMBER"):
        release_manifest.load_release_manifest(raw, enable_v2=True)


def test_non_lowercase_digest_is_refused():
    payload = _valid_v2_payload()
    payload["weight_set_manifest_digest"] = "A" * 64
    with pytest.raises(ValueError, match="SCHEMA_VALIDATION_FAILED"):
        release_manifest.load_v2_manifest(_encoded(payload))


@pytest.mark.parametrize("helper,args", [
    ("compute_raw_weights_content_sha256", (b"synthetic model bytes",)),
    ("compute_weight_set_manifest_digest", ([{"relative_path": "model.safetensors", "byte_size": 1, "sha256": "a" * 64}],)),
    ("compute_role_assignment_digest", ([{"relative_path": "model.safetensors", "role": "runtime_weight"}],)),
    ("compute_source_file_set_digest", ([{"relative_path": "model.safetensors", "role": "runtime_weight", "byte_size": 1, "sha256": "a" * 64}],)),
    ("compute_release_file_set_digest", ([{"relative_path": "model.safetensors", "role": "runtime_weight", "byte_size": 1, "sha256": "a" * 64}],)),
])
def test_digest_helpers_match_independent_golden_vectors(helper, args):
    expected = {
        "compute_raw_weights_content_sha256": "daa8eac9dcb9959a436b35d5dedd9a516690af96a3db00ca8125c52ef9652358",
        "compute_weight_set_manifest_digest": "4fc4c9e6c77a783dba9006509b85cadf7adcb0af3aa230965c9359f3120d2aad",
        "compute_role_assignment_digest": "d17a7837daaae787a0e95fecfcb51a88278f5c912bfa47f3162d976b0c6ac2d5",
        "compute_source_file_set_digest": "7ca72229a796243c3c3ed96fff9b3c8221f8b0e1305bf4f95702b75c27b8ee9a",
        "compute_release_file_set_digest": "7ca72229a796243c3c3ed96fff9b3c8221f8b0e1305bf4f95702b75c27b8ee9a",
    }[helper]
    assert getattr(release_manifest, helper)(*args) == expected


def test_full_manifest_digest_omits_only_its_own_field():
    payload = _valid_v2_payload()
    expected = "c5b7a3ec9e123d696c5f38d6aeca28f19d8e1b9b0ece838fff284b78552fdd45"
    assert release_manifest.compute_full_release_manifest_digest(payload) == expected
    changed_self_digest = dict(payload, full_release_manifest_digest="1" * 64)
    assert release_manifest.compute_full_release_manifest_digest(changed_self_digest) == expected
    changed = dict(payload, publication_generation=2)
    assert release_manifest.compute_full_release_manifest_digest(changed) == (
        "71710feda06787d815b096a9ab5579409f687ecfee1343446dca3ccab3143e6e"
    )


def test_one_file_raw_weight_digest_is_not_the_weight_set_digest():
    raw = "2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8"
    weight_set = release_manifest.compute_weight_set_manifest_digest([
        {"relative_path": "model.safetensors", "byte_size": 123, "sha256": raw}
    ])
    assert weight_set != raw


def test_one_file_raw_digest_projection_preserves_existing_semantic_space_id():
    space = SemanticSpace(
        model_identity="example/siglip",
        frozen_revision="1" * 40,
        weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        processor_digest="e" * 64,
        image_preprocessing_digest="f" * 64,
        text_preprocessing_contract="padding=max_length",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )
    assert semantic_space_id(space) == "2252832543452e1f8d4dd996bce7696be77b4a88f58a693fa68975eacc0966ce"


def test_digest_helpers_sort_by_utf8_path_and_use_their_distinct_projections():
    records = [
        {"relative_path": "z.bin", "role": "auxiliary_evidence", "byte_size": 2, "sha256": "b" * 64},
        {"relative_path": "a.bin", "role": "runtime_weight", "byte_size": 1, "sha256": "a" * 64},
    ]
    reversed_records = list(reversed(records))
    assert release_manifest.compute_source_file_set_digest(records) == (
        "7956014d63dfd4696d72903f6d0fde35e71e88a229a8c6db4d961aac1c4a6982"
    )
    assert release_manifest.compute_source_file_set_digest(records) == (
        release_manifest.compute_source_file_set_digest(reversed_records)
    )
    assert release_manifest.compute_role_assignment_digest(records) != (
        release_manifest.compute_source_file_set_digest(records)
    )


@pytest.mark.parametrize("helper,records", [
    ("compute_weight_set_manifest_digest", [
        {"relative_path": "same.bin", "byte_size": 1, "sha256": "a" * 64},
        {"relative_path": "same.bin", "byte_size": 2, "sha256": "b" * 64},
    ]),
    ("compute_role_assignment_digest", [
        {"relative_path": "same.bin", "role": "runtime_weight"},
        {"relative_path": "same.bin", "role": "auxiliary_evidence"},
    ]),
    ("compute_source_file_set_digest", [
        {"relative_path": "same.bin", "role": "runtime_weight", "byte_size": 1, "sha256": "a" * 64},
        {"relative_path": "same.bin", "role": "runtime_weight", "byte_size": 2, "sha256": "b" * 64},
    ]),
    ("compute_release_file_set_digest", [
        {"relative_path": "same.bin", "role": "runtime_weight", "byte_size": 1, "sha256": "a" * 64},
        {"relative_path": "same.bin", "role": "runtime_weight", "byte_size": 2, "sha256": "b" * 64},
    ]),
])
def test_digest_helpers_reject_repeated_paths_with_conflicting_records(helper, records):
    with pytest.raises(ValueError, match="DUPLICATE_DIGEST_PATH"):
        getattr(release_manifest, helper)(records)


@pytest.mark.parametrize("path", [
    "../escape", "/absolute", "a//b", "a/./b", "a/../b", "bad\\path", "bad\x00path",
])
def test_digest_helpers_reject_invalid_posix_paths(path):
    record = {"relative_path": path, "role": "runtime_weight", "byte_size": 1, "sha256": "a" * 64}
    with pytest.raises(ValueError, match="INVALID_DIGEST_PATH"):
        release_manifest.compute_source_file_set_digest([record])


@pytest.mark.parametrize("paths", [
    ("é.bin", "e\u0301.bin"),
    ("Weights/model.bin", "weights/MODEL.bin"),
])
def test_digest_helpers_reject_unicode_and_casefold_path_collisions(paths):
    records = [
        {"relative_path": path, "role": "runtime_weight", "byte_size": index, "sha256": str(index) * 64}
        for index, path in enumerate(paths, start=1)
    ]
    with pytest.raises(ValueError, match="DIGEST_PATH_COLLISION"):
        release_manifest.compute_source_file_set_digest(records)


def test_canonical_manifest_json_matches_model_space_contract():
    value = {"é": [1, True], "a": {"b": "value"}}
    assert release_manifest.canonical_manifest_json(value) == (
        '{"a":{"b":"value"},"é":[1,true]}'.encode("utf-8")
    )


def test_v1_nested_unknown_property_is_refused_without_changing_aggregate_semantics():
    payload = _v1_payload()
    payload["selection_authority"]["v2_digest_alias"] = "b" * 64
    with pytest.raises(ValueError, match="closed_properties"):
        release_manifest.load_v1_manifest(_encoded(payload))


def test_transformation_and_weight_nullability_are_narrowly_documented():
    schema = load_schema()
    assert schema["properties"]["raw_weights_content_sha256"]["x-null-allowed-only-when"] == (
        "the manifest represents more than one runtime_weight file"
    )
    assert schema["x-digest-projection-rules"]["full_release_manifest_digest"] == (
        "SHA-256 of canonical JSON for the complete manifest with only the "
        "full_release_manifest_digest property omitted"
    )
    assert schema["properties"]["source_release_transformation"]["oneOf"]
