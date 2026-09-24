"""Unit tests for Task 4 deterministic bounded synthetic Gate-2 workloads.

Every fixture identity is derived from the fixed seed and the serialized
``WorkloadSpec``.  Nothing here decodes media, calls a provider or model runtime,
or allocates an unbounded default workload.
"""

from dataclasses import asdict, replace
import json
from pathlib import Path
import re

import pytest

from gate0.canonical_json import canonical_bytes
from gate0.identity import digest_bytes
from gate2 import workload
from gate2.contracts import ArtifactRef, Scope, SyntheticWorkload, WorkloadSpec
from gate2.workload import (
    MAX_TOTAL_FIXTURE_BYTES,
    PREREGISTERED_WARM_BOUNDARY,
    REQUIRED_DIMENSIONS,
    ROOT_C_ARTIFACT_TYPES,
    ROOT_C_CACHE_STATES,
    ROOT_C_DIMENSIONS,
    ROOT_C_DIMENSION_LIMITS,
    ROOT_C_DOCUMENT_FIELDS,
    ROOT_C_FAULT_POINTS,
    ROOT_C_OBSERVATION_ENVIRONMENT,
    ROOT_C_OBSERVATION_METHODS,
    ROOT_C_OBSERVATION_RESOURCES,
    ROOT_C_PARAMETER_NAMES,
    ROOT_C_PROCESS_STATES,
    ROOT_C_REINDEX_MODES,
    ROOT_C_REQUIRED_PARAMETER_NAMES,
    ROOT_C_SCENARIOS,
    ROOT_C_VECTOR_DTYPES,
    WORKLOAD_SCHEMA_VERSION,
    SyntheticQuery,
    SyntheticSource,
    WorkloadResult,
    build_workload,
    fault_point_for_reindex_mode,
    reindex_mode_for_scenario,
    resolve_parameters,
    workload_document,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = REPOSITORY_ROOT / "schemas" / "gate2" / "workload.json"

# Small bounded envelope used by these tests.  The optional controlled warm/cache
# control is deliberately absent from the base declaration.
BASE_BOUNDS = (
    ("source_count", 1, 4),
    ("fixture_bytes", 0, 256),
    ("source_revision", 0, 4),
    ("source_order", 0, 3),
    ("sampling_interval_ms", 1, 100),
    ("sample_count", 0, 8),
    ("vector_dimension", 1, 8),
    ("committed_rows", 0, 8),
    ("committed_bytes", 0, 4096),
    ("active_proportion_pct", 0, 100),
    ("query_count", 1, 4),
    ("top_k", 1, 4),
    ("tie_count", 0, 4),
    ("fault_repetitions", 1, 3),
    ("observation_repetitions", 1, 3),
)
WARM_BOUND = ("cache_warm_state", 0, 1)
COLD_ONLY_BOUND = ("cache_warm_state", 0, 0)


def make_spec(**overrides):
    values = {
        "workload_id": "wl-bounded-1",
        "generator": "gate2.synthetic.rootc",
        "generator_version": "1.0",
        "seed": 7,
        "scenario": "unchanged_reindex",
        "dimension_bounds": BASE_BOUNDS,
    }
    values.update(overrides)
    return WorkloadSpec(**values)


def test_same_seed_and_parameters_produce_identical_workload_digest():
    spec = make_spec()
    first = build_workload(spec)
    second = build_workload(spec)

    assert first.digest == second.digest
    assert first.sources == second.sources
    assert isinstance(first, WorkloadResult)
    assert isinstance(first, SyntheticWorkload)
    assert first.scope is Scope.SYNTHETIC_LOCAL
    assert first.digest and first.identity_digest
    assert first.fixture_refs == second.fixture_refs
    assert first.parameters == second.parameters
    assert first.vectors == second.vectors
    assert first.queries == second.queries
    assert first.identity_digest == second.identity_digest

    # Task-4 digest recipe: canonical spec plus the generated deterministic bytes.
    recomputed = digest_bytes(canonical_bytes({
        "spec": asdict(spec),
        "vectors": first.vectors,
        "queries": tuple(asdict(query) for query in first.queries),
    }))
    assert first.digest == recomputed

    other = build_workload(make_spec(seed=8))
    assert other.digest != first.digest
    assert other.identity_digest != first.identity_digest
    assert other.sources != first.sources


def test_declared_rootc_dimensions_round_trip_with_fixture_and_identity_digests():
    spec = make_spec()
    result = build_workload(spec)
    parameters = dict(result.parameters)

    assert set(parameters) == set(ROOT_C_REQUIRED_PARAMETER_NAMES)
    assert set(name for name, _, _ in spec.dimension_bounds) <= set(ROOT_C_DIMENSIONS)
    for name, minimum, maximum in spec.dimension_bounds:
        assert name in parameters
        assert isinstance(parameters[name], int) and not isinstance(parameters[name], bool)
        assert minimum <= parameters[name] <= maximum

    document = workload_document(result)
    assert document["dimension_bounds"] == {
        name: {"minimum": minimum, "maximum": maximum} for name, minimum, maximum in spec.dimension_bounds
    }
    assert {name: value for name, value in document["parameters"].items()} == parameters

    assert result.identity_digest == digest_bytes(canonical_bytes(asdict(spec)))
    assert len(result.sources) == parameters["source_count"]
    assert result.fixture_refs == result.sources
    for source in result.sources:
        assert len(source.sha256) == 64
        assert source.revision == parameters["source_revision"]
        assert source.byte_size == parameters["fixture_bytes"]
    assert sorted(source.order for source in result.sources) == list(range(parameters["source_count"]))

    changed_bounds = tuple(
        ("query_count", 1, 3) if name == "query_count" else (name, minimum, maximum)
        for name, minimum, maximum in spec.dimension_bounds
    )
    changed = build_workload(replace(spec, dimension_bounds=changed_bounds))
    assert changed.identity_digest != result.identity_digest
    assert [source.sha256 for source in changed.sources] != [source.sha256 for source in result.sources]

    reseeded = build_workload(replace(spec, seed=spec.seed + 1))
    # The seed is part of the serialized spec identity, so both identity and
    # fixture digests must follow the fixed seed.
    assert reseeded.identity_digest != result.identity_digest
    assert [source.sha256 for source in reseeded.sources] != [source.sha256 for source in result.sources]


def test_workload_rejects_parameters_outside_preregistration_bounds(monkeypatch):
    calls = []

    def probe(*args, **kwargs):
        calls.append(args)
        return ()

    monkeypatch.setattr(workload, "_allocate_sources", probe)
    bounded = make_spec()

    for requests, error, match in (
        ({"query_count": 99}, ValueError, "bounds"),
        ({"cache_warm_state": 1}, ValueError, "not declared"),
        ({"not_a_dimension": 1}, ValueError, "undeclared"),
        ({"query_count": True}, TypeError, "integer"),
    ):
        with pytest.raises(error, match=match):
            build_workload(bounded, requests)
        with pytest.raises(error, match=match):
            resolve_parameters(bounded, requests)

    wide = replace(bounded, dimension_bounds=tuple(
        ("source_count", 1, 8) if name == "source_count"
        else ("fixture_bytes", 0, 4096) if name == "fixture_bytes"
        else (name, minimum, maximum)
        for name, minimum, maximum in bounded.dimension_bounds
    ))
    assert 8 * 4096 > MAX_TOTAL_FIXTURE_BYTES
    with pytest.raises(ValueError, match="budget"):
        build_workload(wide, {"source_count": 8, "fixture_bytes": 4096})
    assert calls == []

    undeclared_dimension = replace(bounded, dimension_bounds=bounded.dimension_bounds + (("rows", 1, 10),))
    with pytest.raises(ValueError, match="undeclared"):
        build_workload(undeclared_dimension)
    missing_dimension = replace(bounded, dimension_bounds=tuple(
        entry for entry in bounded.dimension_bounds if entry[0] != "top_k"
    ))
    with pytest.raises(ValueError, match="declare"):
        build_workload(missing_dimension)
    oversized = replace(bounded, dimension_bounds=tuple(
        ("fixture_bytes", 0, 320_000) if name == "fixture_bytes" else (name, minimum, maximum)
        for name, minimum, maximum in bounded.dimension_bounds
    ))
    with pytest.raises(ValueError, match="bounded synthetic scale"):
        build_workload(oversized)
    assert calls == []

    monkeypatch.undo()
    default = build_workload(bounded)
    default_query_count = dict(default.parameters)["query_count"]
    requested_value = 2 if default_query_count != 2 else 3
    requested = build_workload(bounded, {"query_count": requested_value})
    assert dict(requested.parameters)["query_count"] == requested_value
    assert len(requested.queries) == requested_value
    assert requested.digest != default.digest


def test_warm_state_requires_a_controlled_preregistered_boundary():
    cold = build_workload(make_spec())
    assert dict(cold.parameters).get("cache_state") == "cold"
    assert dict(cold.parameters).get("warm_state_boundary") is None
    assert "cache_warm_state" not in dict(cold.parameters)
    assert set(ROOT_C_CACHE_STATES) == {"cold", "controlled_warm"}
    assert "warm" not in ROOT_C_CACHE_STATES

    warm_spec = replace(make_spec(), dimension_bounds=BASE_BOUNDS + (WARM_BOUND,))
    warm = build_workload(warm_spec, {"cache_warm_state": 1})
    warm_parameters = dict(warm.parameters)
    assert warm_parameters["cache_warm_state"] == 1
    assert warm_parameters["cache_state"] == "controlled_warm"
    assert warm_parameters["warm_state_boundary"] == PREREGISTERED_WARM_BOUNDARY
    assert isinstance(PREREGISTERED_WARM_BOUNDARY, str) and PREREGISTERED_WARM_BOUNDARY
    assert workload_document(warm).get("observations", {}).get("warm_state_boundary") == PREREGISTERED_WARM_BOUNDARY

    with pytest.raises(ValueError, match="not declared"):
        build_workload(make_spec(), {"cache_warm_state": 1})
    with pytest.raises(ValueError, match="bounds"):
        build_workload(warm_spec, {"cache_warm_state": 2})
    with pytest.raises(ValueError, match="undeclared"):
        build_workload(warm_spec, {"warm_state_boundary": PREREGISTERED_WARM_BOUNDARY})

    cold_only = replace(make_spec(), dimension_bounds=BASE_BOUNDS + (COLD_ONLY_BOUND,))
    assert dict(build_workload(cold_only).parameters)["cache_state"] == "cold"
    with pytest.raises(ValueError, match="bounds"):
        build_workload(cold_only, {"cache_warm_state": 1})


def test_workload_contains_only_synthetic_local_sources():
    result = build_workload(make_spec())
    assert result.sources
    assert result.scope is Scope.SYNTHETIC_LOCAL
    assert {member.value for member in Scope} == {"synthetic_local"}
    for source in result.sources:
        assert isinstance(source, ArtifactRef)
        assert isinstance(source, SyntheticSource)
        assert source.scope is Scope.SYNTHETIC_LOCAL
        assert source.artifact_type in ROOT_C_ARTIFACT_TYPES
        assert source.path.startswith("synthetic/")
        assert source.path.endswith(".bin")
        assert "archive" not in source.path and "protected" not in source.path
        assert source.artifact_id and source.producer_attempt_id

    document = workload_document(result)
    assert document["scope"] == "synthetic_local"
    assert all(row["scope"] == "synthetic_local" for row in document["sources"])
    assert all(row["artifact_type"] in ROOT_C_ARTIFACT_TYPES for row in document["sources"])

    with pytest.raises(ValueError):
        SyntheticSource(
            artifact_id="fixture-archive",
            path="/protected/archive/media.mov",
            sha256="a" * 64,
            artifact_type="archive_media",
            producer_attempt_id="attempt-1",
        )
    with pytest.raises(ValueError):
        SyntheticQuery(
            query_id="query-1",
            vector=(0.0,),
            top_k=1,
            ties=0,
            provenance="",
            expected_result_ids=(),
        )


def test_declared_dimensions_cover_the_brief_scenario_matrix():
    spec = make_spec()
    built = build_workload(spec)
    document = workload_document(built)
    assert set(document) == set(ROOT_C_DOCUMENT_FIELDS)
    parameters = dict(built.parameters)
    assert set(document["parameters"]) == set(parameters)
    assert tuple(document["dimension_bounds"]) == tuple(name for name, _, _ in spec.dimension_bounds)

    assert document["sampling"]["interval_ms"] == parameters["sampling_interval_ms"]
    assert document["sampling"]["sample_count"] == parameters["sample_count"]
    assert document["sampling"]["span_ms"] == parameters["sampling_interval_ms"] * parameters["sample_count"]

    generation = document["generation"]
    assert generation["generation_id"] == parameters["generation_id"]
    assert generation["vector_dimension"] == parameters["vector_dimension"]
    assert generation["vector_dtype"] in ROOT_C_VECTOR_DTYPES
    assert generation["committed_rows"] == parameters["committed_rows"]
    assert generation["committed_bytes"] == parameters["committed_bytes"]
    assert generation["active_proportion_pct"] + generation["inactive_proportion_pct"] == 100
    assert generation["active_rows"] + generation["inactive_rows"] == generation["committed_rows"]
    assert parameters["inactive_proportion_pct"] == 100 - parameters["active_proportion_pct"]
    assert parameters["sampling_span_ms"] == parameters["sampling_interval_ms"] * parameters["sample_count"]

    assert len(document["vectors"]) == parameters["committed_rows"]
    assert all(len(row) == parameters["vector_dimension"] for row in document["vectors"])
    assert [row["order"] for row in document["sources"]] == list(range(parameters["source_count"]))
    assert all(row["revision"] == parameters["source_revision"] for row in document["sources"])
    assert all(row["byte_size"] == parameters["fixture_bytes"] for row in document["sources"])
    assert parameters["source_count"] * parameters["fixture_bytes"] <= MAX_TOTAL_FIXTURE_BYTES

    assert len(document["queries"]) == parameters["query_count"]
    for query in document["queries"]:
        assert query["top_k"] == parameters["top_k"]
        assert 0 <= query["ties"] <= query["top_k"]
        assert query["result_provenance"] == parameters["result_provenance"]
        assert query["scope"] == "synthetic_local"
        assert len(query["expected_result_ids"]) == min(parameters["top_k"], parameters["committed_rows"])
        assert len(set(query["expected_result_ids"])) == len(query["expected_result_ids"])

    observations = document["observations"]
    assert observations["method"] in ROOT_C_OBSERVATION_METHODS
    assert observations["environment"] == ROOT_C_OBSERVATION_ENVIRONMENT
    assert observations["raw_repetitions"] == parameters["observation_repetitions"] >= 1
    assert tuple(observations["observed_resources"]) == tuple(ROOT_C_OBSERVATION_RESOURCES)
    assert observations["process_state"] in ROOT_C_PROCESS_STATES
    assert observations["cache_state"] in ROOT_C_CACHE_STATES
    assert observations["fault_point"] in ROOT_C_FAULT_POINTS
    assert observations["fault_repetitions"] == parameters["fault_repetitions"] >= 1
    assert observations["reindex_mode"] in ROOT_C_REINDEX_MODES

    for scenario in ROOT_C_SCENARIOS:
        scenario_parameters = dict(build_workload(replace(spec, scenario=scenario)).parameters)
        assert scenario_parameters["scenario"] == scenario
        assert scenario_parameters["reindex_mode"] == reindex_mode_for_scenario(scenario)
        assert scenario_parameters["fault_point"] == fault_point_for_reindex_mode(scenario_parameters["reindex_mode"])
        assert scenario_parameters["fault_point"] in ROOT_C_FAULT_POINTS
    assert set(ROOT_C_REINDEX_MODES) == {reindex_mode_for_scenario(scenario) for scenario in ROOT_C_SCENARIOS}
    assert {fault_point_for_reindex_mode(mode) for mode in ROOT_C_REINDEX_MODES} <= set(ROOT_C_FAULT_POINTS)

    # Fail closed: an unrecognized scenario label must never be recorded with an
    # invented re-index mode or fault point (a NOT_OBSERVED condition must not
    # silently become an "unchanged_reindex" claim).
    for label in ("unrecognised-local-label", "failed-write", "baseline", "unchanged-reindex"):
        with pytest.raises(ValueError, match="unrecognized"):
            reindex_mode_for_scenario(label)
        with pytest.raises(ValueError, match="unrecognized"):
            build_workload(replace(spec, scenario=label))
    with pytest.raises(ValueError, match="unrecognized"):
        fault_point_for_reindex_mode("not-a-declared-reindex-mode")
    with pytest.raises(ValueError, match="nonempty"):
        reindex_mode_for_scenario("")
    assert set(ROOT_C_SCENARIOS) == {
        "unchanged_reindex", "changed_source_reindex", "failed_write", "partial_write", "retry_after_failure",
    }

    seeds = range(8)
    assert {
        dict(build_workload(replace(spec, seed=seed)).parameters)["process_state"] for seed in seeds
    } == set(ROOT_C_PROCESS_STATES)
    assert {
        dict(build_workload(replace(spec, seed=seed)).parameters)["vector_dtype"] for seed in seeds
    } == set(ROOT_C_VECTOR_DTYPES)
    assert {
        dict(build_workload(replace(spec, seed=seed)).parameters)["observation_method"] for seed in seeds
    } == set(ROOT_C_OBSERVATION_METHODS)


def test_query_ties_are_explicitly_bounded_by_declared_ties_and_returned_results():
    spec = make_spec()
    result = build_workload(spec)
    parameters = dict(result.parameters)
    document = workload_document(result)

    assert result.queries
    # The emitted tie group size is the declared tie_count capped by the number of
    # results the query actually returns -- an explicit, checked relation, never a
    # silent clamp.
    for query, row in zip(result.queries, document["queries"]):
        assert row["ties"] == query.ties
        assert query.ties == min(parameters["tie_count"], len(query.expected_result_ids))
        assert query.ties <= parameters["tie_count"]
        assert query.ties <= len(query.expected_result_ids) <= parameters["top_k"]

    # Fail closed at the record boundary: a tie group cannot exceed its results.
    with pytest.raises(ValueError, match="ties"):
        SyntheticQuery(
            query_id="query-ties-1",
            vector=(0.0,),
            top_k=2,
            ties=2,
            provenance="rootc.persistent_index.gen-test",
            expected_result_ids=("row-0-aaaaaaaa",),
        )
    with pytest.raises(ValueError, match="ties"):
        SyntheticQuery(
            query_id="query-ties-2",
            vector=(0.0,),
            top_k=2,
            ties=1,
            provenance="rootc.persistent_index.gen-test",
            expected_result_ids=(),
        )
    # Positive control: a fully consistent record is accepted.
    accepted = SyntheticQuery(
        query_id="query-ties-3",
        vector=(0.0,),
        top_k=2,
        ties=1,
        provenance="rootc.persistent_index.gen-test",
        expected_result_ids=("row-0-aaaaaaaa",),
    )
    assert accepted.ties == 1


def test_workload_schema_is_strict_closed_and_versioned():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert {"$schema", "type", "additionalProperties", "required", "properties"} <= set(schema)
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert schema["properties"]["schema_version"]["const"] == WORKLOAD_SCHEMA_VERSION
    assert schema["properties"]["scope"]["const"] == "synthetic_local"
    assert set(schema["required"]) == set(ROOT_C_DOCUMENT_FIELDS)
    assert set(schema["properties"]) == set(ROOT_C_DOCUMENT_FIELDS)
    assert set(schema["properties"]["dimension_bounds"]["properties"]) == set(ROOT_C_DIMENSIONS)
    assert set(schema["properties"]["dimension_bounds"]["required"]) == set(REQUIRED_DIMENSIONS)
    assert set(schema["properties"]["parameters"]["properties"]) == set(ROOT_C_PARAMETER_NAMES)
    assert set(schema["properties"]["parameters"]["required"]) == set(ROOT_C_REQUIRED_PARAMETER_NAMES)

    strictness = []
    unsupported = []
    for path, node in _walk_schema(schema):
        if not isinstance(node, dict):
            continue
        unsupported.extend(f"{path}: {keyword}" for keyword in sorted(set(node) - SUPPORTED_SCHEMA_KEYWORDS))
        if node.get("type") == "object" and node.get("additionalProperties") is not False:
            strictness.append(f"{path}: object subschema is not strict-closed")
        if "patternProperties" in node:
            strictness.append(f"{path}: patternProperties weakens strict closure")
        if not {"type", "$ref", "anyOf"} & set(node):
            strictness.append(f"{path}: subschema declares no type")
    assert strictness == []
    assert unsupported == []

    document = workload_document(build_workload(make_spec()))
    assert _schema_failures(document, schema, schema) == []

    broken_extra = json.loads(json.dumps(document))
    broken_extra["unexpected"] = 1
    assert _schema_failures(broken_extra, schema, schema)
    broken_missing = json.loads(json.dumps(document))
    del broken_missing["workload_digest"]
    assert _schema_failures(broken_missing, schema, schema)
    broken_type = json.loads(json.dumps(document))
    broken_type["seed"] = "7"
    assert _schema_failures(broken_type, schema, schema)
    broken_parameter = json.loads(json.dumps(document))
    broken_parameter["parameters"]["query_count"] = -1
    assert _schema_failures(broken_parameter, schema, schema)
    broken_source = json.loads(json.dumps(document))
    broken_source["sources"][0]["scope"] = "archive"
    assert _schema_failures(broken_source, schema, schema)


# --- minimal strict JSON-Schema checker (test-local, no third-party dependency) ---

SUPPORTED_SCHEMA_KEYWORDS = {
    "$schema", "$id", "$ref", "$defs", "title", "description", "type", "properties",
    "required", "additionalProperties", "items", "minItems", "maxItems", "uniqueItems",
    "minProperties", "enum", "const", "minLength", "maxLength", "minimum", "maximum",
    "anyOf", "pattern",
}


def _walk_schema(node, path="$"):
    if isinstance(node, dict):
        yield path, node
        for keyword, value in node.items():
            if keyword in ("properties", "$defs") and isinstance(value, dict):
                for name, sub in value.items():
                    yield from _walk_schema(sub, f"{path}.{keyword}.{name}")
            elif keyword in ("items", "additionalProperties") and isinstance(value, dict):
                yield from _walk_schema(value, f"{path}.{keyword}")
            elif keyword == "anyOf" and isinstance(value, list):
                for index, sub in enumerate(value):
                    yield from _walk_schema(sub, f"{path}.anyOf[{index}]")


def _schema_failures(instance, schema, root, path="$"):
    if not isinstance(schema, dict):
        return [f"{path}: schema node must be an object"]
    if "$ref" in schema:
        target = root
        for part in schema["$ref"].removeprefix("#/").split("/"):
            target = target[part]
        return _schema_failures(instance, target, root, path)
    if "anyOf" in schema:
        branches = [_schema_failures(instance, branch, root, path) for branch in schema["anyOf"]]
        return [] if any(not branch for branch in branches) else [f"{path}: no anyOf branch matched"]

    failures = []
    expected = schema.get("type")
    if expected == "object":
        if not isinstance(instance, dict):
            return [f"{path}: expected object"]
        properties = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in instance:
                failures.append(f"{path}: missing required property {name}")
        if len(instance) < schema.get("minProperties", 0):
            failures.append(f"{path}: too few properties")
        for key, value in instance.items():
            if key in properties:
                failures.extend(_schema_failures(value, properties[key], root, f"{path}.{key}"))
            elif schema.get("additionalProperties", True) is False:
                failures.append(f"{path}: unexpected property {key}")
    elif expected == "array":
        if not isinstance(instance, (list, tuple)):
            return [f"{path}: expected array"]
        items = schema.get("items")
        if isinstance(items, dict):
            for index, item in enumerate(instance):
                failures.extend(_schema_failures(item, items, root, f"{path}[{index}]"))
        if len(instance) < schema.get("minItems", 0):
            failures.append(f"{path}: too few items")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            failures.append(f"{path}: too many items")
        if schema.get("uniqueItems") and len({repr(item) for item in instance}) != len(instance):
            failures.append(f"{path}: duplicate items")
    elif expected == "string":
        if not isinstance(instance, str):
            failures.append(f"{path}: expected string")
        else:
            if len(instance) < schema.get("minLength", 0):
                failures.append(f"{path}: string shorter than minLength")
            if "maxLength" in schema and len(instance) > schema["maxLength"]:
                failures.append(f"{path}: string longer than maxLength")
            if "pattern" in schema and re.search(schema["pattern"], instance) is None:
                failures.append(f"{path}: string does not match pattern")
    elif expected == "integer":
        if not isinstance(instance, int) or isinstance(instance, bool):
            failures.append(f"{path}: expected integer")
    elif expected == "number":
        if not isinstance(instance, (int, float)) or isinstance(instance, bool):
            failures.append(f"{path}: expected number")
    elif expected == "boolean":
        if not isinstance(instance, bool):
            failures.append(f"{path}: expected boolean")
    elif expected == "null":
        if instance is not None:
            failures.append(f"{path}: expected null")
    elif expected is not None:
        failures.append(f"{path}: unsupported schema type {expected!r}")

    if "const" in schema and instance != schema["const"]:
        failures.append(f"{path}: value does not match const")
    if "enum" in schema and instance not in schema["enum"]:
        failures.append(f"{path}: value not in enum")
    if "minimum" in schema and (
        not isinstance(instance, (int, float)) or isinstance(instance, bool) or instance < schema["minimum"]
    ):
        failures.append(f"{path}: value below minimum")
    if "maximum" in schema and (
        not isinstance(instance, (int, float)) or isinstance(instance, bool) or instance > schema["maximum"]
    ):
        failures.append(f"{path}: value above maximum")
    return failures
