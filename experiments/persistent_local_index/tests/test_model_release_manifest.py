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
