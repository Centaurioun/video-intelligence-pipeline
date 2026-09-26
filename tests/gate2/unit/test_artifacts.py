"""Task-8 unit tests: closed, deterministic, fail-closed Gate-2 evidence bundles.

The nine node ids are the blueprint's exact Task-8 node ids; the extra node pins
the D-L-9 schema/validator structural agreement.  Every mutation node
materializes ONE valid bundle and applies exactly ONE mutation, so a failure is
attributable to the mutation rather than to a broken fixture.
"""

from __future__ import annotations

from dataclasses import replace
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

import pytest

from gate0.canonical_json import canonical_bytes, canonical_jsonl_bytes
from gate0.identity import digest_bytes
from gate2 import artifacts as artifacts_module
from gate2 import faults as faults_module
from gate2 import measurement as measurement_module
from gate2.artifacts import (
    ARTIFACT_ENTRY_FIELDS,
    CLOSED_OBJECT_FIELDS,
    EXPECTED_BUNDLE_FILES,
    EXPECTED_BUNDLE_PATHS,
    FAILURE_CODES,
    GOVERNED_PAYLOAD_ARTIFACT_TYPES,
    INPUT_REF_FIELDS,
    MANIFEST_FORBIDDEN_KEYS,
    MANIFEST_KEYS,
    MANIFEST_RECORD_TYPE,
    MANIFEST_SCHEMA_VERSION,
    MANIFEST_SCOPE,
    OBSERVATION_ROW_FIELDS,
    PAYLOAD_PATHS,
    POLICY_REF_FIELDS,
    PRODUCER_FIELDS,
    PRODUCER_KIND,
    RECOVERY_ROW_FIELDS,
    RUN_SENTINEL_RECORD_ID,
    RUN_SENTINEL_STATUS,
    SCHEMA_DISPATCH,
    ArtifactError,
    BundleManifest,
    BundlePayload,
    BundleSource,
    attempt_population,
    build_payloads,
    derive_bundle_digest,
    run_has_started,
    run_sentinel_rows,
    validate_bundle_directory,
    validate_manifest_record,
    write_bundle,
)
from gate2.contracts import (
    AttemptRecord,
    Availability,
    AttemptTerminalState,
    DecisionResult,
    Disposition,
    FaultEvent,
    MetricObservation,
    ProtocolValidity,
    RecoveryAssessment,
    Scope,
    seal_preregistration as t1_seal_preregistration,
)
from gate2.preregistration import seal_preregistration
from gate2.workload import WorkloadSpec, build_workload, workload_document

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = REPOSITORY_ROOT / "schemas" / "gate2" / "evidence_bundle.json"
SRC = str(REPOSITORY_ROOT / "src")
EXPERIMENTS = str(REPOSITORY_ROOT / "experiments")
GOVERNED_TYPES = ("preregistration", "workload", "attempts", "observations",
                  "fault_recovery", "decision", "bundle")


@pytest.fixture(autouse=True)
def _stable_execution_identity(monkeypatch):
    """The documented preregistration identity seam (tests/gate2/unit/test_preregistration.py)."""
    monkeypatch.setattr(
        "gate2.preregistration.resolve_execution_identity",
        lambda: ("a" * 40, "1" * 64),
    )


def host_runtime_identity():
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "architecture": platform.machine(),
    }


def policy_refs(types=GOVERNED_TYPES):
    return {name: {"decision": "ALLOW", "decision_id": f"policy-{name}"} for name in types}


def preregistration_payload(*, permitted=True, policy_types=GOVERNED_TYPES):
    return {
        "schema_version": "1.0",
        "protocol_version": "1.0",
        "preregistration_id": "prereg-bundle-1",
        "generation_id": "generation-1",
        "parent_generation_id": None,
        "execution_commit": "a" * 40,
        "execution_digest": "1" * 64,
        "root_c_commit": "ba4e0f84d957c048fd77f6b48e32506fd5975b73",
        "workload_generator": "gate2.synthetic.rootc",
        "workload_version": "1.0",
        "seed": 7,
        "scenario": "unchanged_reindex",
        "fixture_digests": {"fixture-1": "2" * 64},
        "dimension_bounds": {"rows": {"minimum": 1, "maximum": 10}},
        "expected_run_ids": ["run-1"],
        "expected_attempt_ids": ["attempt-1", "attempt-2", "attempt-3"],
        "fresh_process_requirements": {"attempt-1": True, "attempt-2": True, "attempt-3": True},
        "fault_point": "none",
        "fault_schedule": "none",
        "fault_injection_confirmation": {"required": False, "method": "not-applicable"},
        "metrics": [{
            "metric_id": "query_latency", "unit": "ms", "derivation": "monotonic-clock",
            "aggregation": "raw", "required": True, "denominator": "all-attempts", "exclusions": [],
        }],
        "threshold": {"metric_id": "query_latency", "operator": "lte", "value": 100},
        "threshold_rationale": "Bounded local comparison question",
        "runtime_identity": host_runtime_identity(),
        "environment_identity": {"platform": "local"},
        "configuration_identity": {"mode": "baseline"},
        "resource_bounds": {"max_rows": 10, "max_seconds": 30},
        "artifact_policy_refs": policy_refs(policy_types),
        "scope": "synthetic_local",
        "allowed_exclusions": [],
        "candidate_mechanisms": [{
            "mechanism_id": "mechanism-a",
            "cause_id": "cause-a",
            "addresses_metric_id": "query_latency",
            "description": "short vector append truncates the committed generation",
        }],
        "blocked_pre_attempt_state": {
            "permitted": permitted,
            "reason": "the frozen protocol permits a blocked pre-attempt state",
        },
    }


def sealed(payload=None, **overrides):
    """Seal through the production boundary, patching the identity seam locally.

    The local patch keeps this helper usable from an isolated subprocess (the
    determinism node) as well as in-process.
    """
    import gate2.preregistration as preregistration_module

    original = preregistration_module.resolve_execution_identity
    preregistration_module.resolve_execution_identity = lambda: ("a" * 40, "1" * 64)
    try:
        return seal_preregistration(payload or preregistration_payload(**overrides))
    finally:
        preregistration_module.resolve_execution_identity = original


def single_attempt_preregistration():
    payload = preregistration_payload()
    payload["expected_attempt_ids"] = ["attempt-1"]
    payload["fresh_process_requirements"] = {"attempt-1": True}
    return sealed(payload)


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


def workload_payload():
    spec = WorkloadSpec(
        workload_id="wl-bundle-1",
        generator="gate2.synthetic.rootc",
        generator_version="1.0",
        seed=7,
        scenario="unchanged_reindex",
        dimension_bounds=BASE_BOUNDS,
    )
    return workload_document(build_workload(spec))


def attempt_row(attempt_id, *, terminal_state=AttemptTerminalState.COMPLETED,
                validity=ProtocolValidity.VALID, run_id="run-1"):
    return AttemptRecord(run_id=run_id, attempt_id=attempt_id,
                         process_id=f"proc-{attempt_id}", terminal_state=terminal_state,
                         validity=validity)


def observation_row(attempt_id, *, value=42, run_id="run-1"):
    return MetricObservation(metric_id="query_latency", unit="ms", value=value,
                             derivation="monotonic-clock", source_digest="2" * 64,
                             run_id=run_id, attempt_id=attempt_id, evidence_class=None)


def recovery_row(attempt_id="attempt-1", *, run_id="run-1"):
    return RecoveryAssessment(assessment_id=f"assessment-{attempt_id}", run_id=run_id,
                              attempt_id=attempt_id, predicate_results=(("cause-a", True),),
                              invariant_preserved=True, availability=Availability.OBSERVED,
                              observed_fault_point="none", injection_confirmed=True,
                              harness_failed=False, reason=None)


def started_decision():
    return DecisionResult(validity=ProtocolValidity.VALID,
                          disposition=Disposition.NO_DEFICIT_OBSERVED, eligible_candidate_id=None,
                          reasons=("OUTCOME_CLEAN_NEGATIVE",),
                          supporting_attempt_ids=("attempt-1", "attempt-2", "attempt-3"),
                          rule_version="gate2-decision-v1")


def blocked_decision():
    return DecisionResult(validity=ProtocolValidity.VALID,
                          disposition=Disposition.INSUFFICIENT_EVIDENCE, eligible_candidate_id=None,
                          reasons=("INSUFFICIENT_REPETITIONS:0",), supporting_attempt_ids=(),
                          rule_version="gate2-decision-v1")


def valid_bundle_source(*, started=True, permitted=True, payloads=None, decision=None,
                        overrides=None, preregistration=None):
    """One valid producer source (module-level so an isolated subprocess can build it)."""
    sealed_preregistration = preregistration or sealed(preregistration_payload(permitted=permitted))
    if started:
        attempts = tuple(attempt_row(f"attempt-{index}") for index in (1, 2, 3))
        observations = tuple(observation_row(f"attempt-{index}", value=value)
                             for index, value in ((1, 42), (2, 44), (3, 52)))
        chosen = decision if decision is not None else started_decision()
    else:
        attempts, observations = (), ()
        chosen = decision if decision is not None else blocked_decision()
    source = BundleSource(
        bundle_id="bundle-1", preregistration_id="prereg-bundle-1", run_id="run-1",
        attempt_records=attempts, metric_observations=observations, artifact_refs=(),
        scope=Scope.SYNTHETIC_LOCAL, preregistration=sealed_preregistration,
        workload=workload_payload(), faults=(), recovery=(), decision=chosen,
        producer_id="gate2-producer", producer_version="1.0", payloads=payloads,
    )
    return replace(source, **overrides) if overrides else source


def publish(tmp_path, name="bundle", **overrides):
    root = tmp_path / name
    source = valid_bundle_source(**overrides)
    return root, source, write_bundle(source, root)


def tree_digest(root: Path) -> str:
    entries = [{"path": path.name, "digest": digest_bytes(path.read_bytes())}
               for path in sorted(root.iterdir(), key=lambda item: item.name)]
    return digest_bytes(canonical_bytes(entries))


def raw(root: Path, name: str) -> bytes:
    return (root / name).read_bytes()


def manifest_record(root: Path):
    return json.loads(raw(root, "bundle.json"))


def rewrite_manifest(root: Path, mutate) -> None:
    record = manifest_record(root)
    mutate(record)
    (root / "bundle.json").write_bytes(canonical_bytes(record))


def entry_for(record, name):
    return next(entry for entry in record["artifacts"] if entry["path"] == name)


def sign_raw(root: Path, name: str, payload: bytes, *, record_count: int) -> None:
    """Write arbitrary payload bytes AND re-seal the manifest entry so the
    directory stays digest-consistent.  Only a semantic/closure check can then
    produce the refusal."""
    (root / name).write_bytes(payload)
    record = manifest_record(root)
    entry = entry_for(record, name)
    entry["digest"] = digest_bytes(payload)
    entry["byte_count"] = len(payload)
    entry["record_count"] = record_count
    (root / "bundle.json").write_bytes(canonical_bytes(record))


def rewrite_payload(root: Path, name: str, value) -> bytes:
    """Rewrite one payload canonically and re-seal its manifest entry."""
    if name.endswith(".jsonl"):
        payload = canonical_jsonl_bytes(value) if value else b""
        count = len(value)
    else:
        payload = canonical_bytes(value)
        count = 1
    (root / name).write_bytes(payload)
    record = manifest_record(root)
    entry = entry_for(record, name)
    entry["digest"] = digest_bytes(payload)
    entry["byte_count"] = len(payload)
    entry["record_count"] = count
    (root / "bundle.json").write_bytes(canonical_bytes(record))
    return payload


def truncate(root: Path, name: str, *, reseal: bool) -> None:
    (root / name).write_bytes(b"")
    if reseal:
        record = manifest_record(root)
        entry = entry_for(record, name)
        entry["digest"] = digest_bytes(b"")
        entry["byte_count"] = 0
        entry["record_count"] = 0
        (root / "bundle.json").write_bytes(canonical_bytes(record))


def refusal(callable_, code):
    with pytest.raises(ArtifactError) as excinfo:
        callable_()
    assert excinfo.value.code == code, f"expected {code}, got {excinfo.value.code}"
    assert excinfo.value.code in FAILURE_CODES
    return excinfo.value


@pytest.mark.parametrize("mutation", [
    lambda workload: workload.update(sources=[]),
    lambda workload: workload.update(generator=""),
    lambda workload: workload.update(dimension_bounds={}),
    lambda workload: workload.update(scenario="INVENTED_SCENARIO"),
    lambda workload: workload.update(identity_digest="0" * 64),
    lambda workload: workload.update(workload_digest="0" * 64),
    lambda workload: workload.update(vectors=[]),
    lambda workload: workload.update(queries=[]),
    lambda workload: workload["sources"][0].update(scope="archive"),
    lambda workload: workload["observations"].update(method="invented"),
    lambda workload: workload.update(seed=True),
    lambda workload: workload.update(seed=-1),
], ids=("empty-sources", "empty-generator", "empty-dimensions", "unknown-scenario",
       "forged-identity-digest", "forged-workload-digest", "empty-vectors", "empty-queries",
       "source-enum", "observation-enum", "boolean-seed", "negative-seed"))
def test_write_bundle_rejects_semantically_invalid_workload(tmp_path, mutation):
    """Key-complete canonical workloads must be checked before publication."""
    source = valid_bundle_source()
    forged = dict(source.workload)
    mutation(forged)
    destination = tmp_path / "invalid-workload"

    with pytest.raises(ArtifactError):
        write_bundle(replace(source, workload=forged), destination)

    assert not destination.exists()


def test_write_bundle_binds_workload_to_sealed_preregistration(tmp_path):
    source = valid_bundle_source()
    changed_workload = workload_document(build_workload(WorkloadSpec(
        workload_id="wl-bundle-1", generator="gate2.synthetic.rootc", generator_version="1.0",
        seed=7, scenario="failed_write", dimension_bounds=BASE_BOUNDS,
    )))

    with pytest.raises(ArtifactError) as excinfo:
        write_bundle(replace(source, workload=changed_workload), tmp_path / "identity-drift")

    assert excinfo.value.code == "IDENTITY_DRIFT"


def typed_refusal(callable_, codes):
    with pytest.raises(ArtifactError) as excinfo:
        callable_()
    assert excinfo.value.code in codes, f"expected one of {codes}, got {excinfo.value.code}"
    assert excinfo.value.code in FAILURE_CODES
    return excinfo.value


# --------------------------------------------------------------------------- #
# Node 1 - determinism across runs, processes and PYTHONHASHSEED
# --------------------------------------------------------------------------- #
def test_bundle_bytes_are_deterministic_for_same_records(tmp_path):
    source = valid_bundle_source()
    root_a, root_b, root_c = tmp_path / "a", tmp_path / "b", tmp_path / "c"
    write_bundle(source, root_a)
    write_bundle(source, root_b)
    # equal-valued bundle rebuilt with the payload mapping in reversed key order
    write_bundle(valid_bundle_source(payloads=tuple(reversed(build_payloads(source)))), root_c)

    roots = [root_a, root_b, root_c]
    for label in ("d", "e"):
        target = tmp_path / label
        driver = (
            "import pathlib, sys\n"
            f"sys.path.insert(0, {str(Path(__file__).parent)!r})\n"
            "import test_artifacts as suite\n"
            "from gate2.artifacts import write_bundle\n"
            "write_bundle(suite.valid_bundle_source(), pathlib.Path(sys.argv[1]))\n"
        )
        completed = subprocess.run(
            [sys.executable, "-c", driver, str(target)], capture_output=True, text=True,
            timeout=180, env={**os.environ, "PYTHONPATH": f"{SRC}:{EXPERIMENTS}",
                              "PYTHONHASHSEED": "0" if label == "d" else "1"},
        )
        assert completed.returncode == 0, completed.stderr
        roots.append(target)

    assert len(roots) == 5
    assert len({tree_digest(root) for root in roots}) == 1

    for name in EXPECTED_BUNDLE_PATHS:
        payload = raw(root_a, name)
        assert b"\r" not in payload
        if name.endswith(".json"):
            assert not payload.endswith(b"\n")
            assert payload == canonical_bytes(json.loads(payload.decode("utf-8")))
        elif payload:
            assert payload.endswith(b"\n") and b"\n\n" not in payload
            assert payload == canonical_jsonl_bytes(
                [json.loads(line) for line in payload.decode("utf-8").splitlines()])
    assert derive_bundle_digest(root_a) == derive_bundle_digest(root_b)
    assert derive_bundle_digest(root_a) == derive_bundle_digest(roots[3])
    for name in EXPECTED_BUNDLE_PATHS:
        assert raw(root_a, name) == raw(roots[3], name)
    # the same records were actually serialized (not placeholder bytes)
    assert json.loads(raw(root_a, "decision.json"))["disposition"] == "NO_DEFICIT_OBSERVED"
    assert [entry["path"] for entry in json.loads(raw(root_a, "bundle.json"))["artifacts"]] == list(
        PAYLOAD_PATHS)


# --------------------------------------------------------------------------- #
# Node 2 - MANDATORY POSITIVE CONTROL
# --------------------------------------------------------------------------- #
def test_bundle_has_exact_seven_paths_and_six_payload_refs(tmp_path):
    root, source, manifest = publish(tmp_path)

    assert {path.name for path in root.iterdir()} == set(EXPECTED_BUNDLE_FILES)
    assert len(list(root.iterdir())) == 7
    assert EXPECTED_BUNDLE_PATHS == (
        "preregistration.json", "workload.json", "attempts.jsonl",
        "observations.jsonl", "fault_recovery.jsonl", "decision.json", "bundle.json",
    )
    assert isinstance(manifest, BundleManifest)
    assert len(manifest.artifacts) == 6
    assert [entry.path for entry in manifest.artifacts] == list(PAYLOAD_PATHS)
    assert all(entry.path in PAYLOAD_PATHS for entry in manifest.artifacts)
    assert all(entry.path != "bundle.json" for entry in manifest.artifacts)
    assert [entry.artifact_type for entry in manifest.artifacts] == [
        SCHEMA_DISPATCH[path].artifact_type for path in PAYLOAD_PATHS]
    assert [entry.schema_version for entry in manifest.artifacts] == [
        SCHEMA_DISPATCH[path].schema_version for path in PAYLOAD_PATHS]

    record = manifest.to_record()
    assert set(record) == set(MANIFEST_KEYS)
    assert set(manifest_record(root)) == set(MANIFEST_KEYS)
    assert not (set(record) & set(MANIFEST_FORBIDDEN_KEYS))
    assert record["schema_version"] == MANIFEST_SCHEMA_VERSION
    assert record["record_type"] == MANIFEST_RECORD_TYPE
    assert record["scope"] == MANIFEST_SCOPE
    assert manifest_record(root)["schema_version"] == MANIFEST_SCHEMA_VERSION
    assert [entry["path"] for entry in manifest_record(root)["artifacts"]] == list(PAYLOAD_PATHS)
    assert SCHEMA_DISPATCH["attempts.jsonl"].schema_document == "measurement.json"
    assert SCHEMA_DISPATCH["observations.jsonl"].schema_document == "measurement.json"
    assert SCHEMA_DISPATCH["fault_recovery.jsonl"].schema_document == "fault_recovery.json"
    assert SCHEMA_DISPATCH["bundle.json"].schema_document == "evidence_bundle.json"
    assert SCHEMA_DISPATCH["bundle.json"].schema_version == MANIFEST_SCHEMA_VERSION
    assert validate_manifest_record(manifest_record(root)).to_record() == manifest_record(root)
    assert derive_bundle_digest(root) == digest_bytes(canonical_bytes([
        {"path": path, "digest": digest_bytes(raw(root, path))} for path in EXPECTED_BUNDLE_PATHS
    ]))


# --------------------------------------------------------------------------- #
# Node 3 - missing / unexpected / duplicate / dangling / unreferenced / denied
# --------------------------------------------------------------------------- #
def test_bundle_rejects_missing_unexpected_duplicate_and_dangling_artifacts(tmp_path):
    # (h) valid control
    control, source, _ = publish(tmp_path, name="control")
    assert {path.name for path in control.iterdir()} == set(EXPECTED_BUNDLE_FILES)

    # (a) drop observations.jsonl from the declared payload set
    missing = tmp_path / "missing"
    dropped = tuple(item for item in build_payloads(source) if item.path != "observations.jsonl")
    refusal(lambda: write_bundle(valid_bundle_source(payloads=dropped), missing), "MISSING_ARTIFACT")
    assert not missing.exists()

    # (b) add a seventh payload ref
    extra = tmp_path / "extra"
    added = build_payloads(source) + (BundlePayload("extra.json", {"extra": True}),)
    refusal(lambda: write_bundle(valid_bundle_source(payloads=added), extra), "UNEXPECTED_ARTIFACT")
    assert not extra.exists()

    # (c) './decision.json' and 'decision.json' are the same resolved path
    duplicate_path = tmp_path / "duplicate-path"
    decision_value = next(item.value for item in build_payloads(source)
                          if item.path == "decision.json")
    mangled = build_payloads(source) + (BundlePayload("./decision.json", decision_value),)
    refusal(lambda: write_bundle(valid_bundle_source(payloads=mangled), duplicate_path),
            "DUPLICATE_RESOLVED_PATH")
    assert not duplicate_path.exists()

    # (d) two payloads carrying the same opaque record id
    duplicate_id = tmp_path / "duplicate-id"
    duplicated = valid_bundle_source(overrides={
        "attempt_records": (attempt_row("attempt-1"), attempt_row("attempt-1"))})
    refusal(lambda: write_bundle(duplicated, duplicate_id), "DUPLICATE_ID")
    assert not duplicate_id.exists()

    # (e) a decision supporting attempt id absent from the bundle -> dangling reference
    dangling = tmp_path / "dangling"
    dangling_source = valid_bundle_source(
        decision=replace(started_decision(), supporting_attempt_ids=("attempt-9",)))
    refusal(lambda: write_bundle(dangling_source, dangling), "DANGLING_REFERENCE")
    assert not dangling.exists()

    # (f) a payload file on disk whose ref is absent from the manifest array
    unreferenced = tmp_path / "unreferenced"
    write_bundle(source, unreferenced)
    rewrite_manifest(unreferenced, lambda record: record.__setitem__(
        "artifacts", [entry for entry in record["artifacts"]
                      if entry["path"] != "observations.jsonl"]))
    refusal(lambda: validate_bundle_directory(unreferenced), "UNREFERENCED_ARTIFACT")

    # (g) a governed artifact type with no effective ALLOW decision -> no bundle at all
    denied = tmp_path / "denied"
    partial = preregistration_payload(policy_types=GOVERNED_TYPES[:-1])
    denied_source = valid_bundle_source(overrides={
        "preregistration": t1_seal_preregistration(partial)})
    with pytest.raises(Exception) as excinfo:
        write_bundle(denied_source, denied)
    assert excinfo.value.__class__.__name__ == "PreconditionUnmetError"
    assert getattr(excinfo.value, "disposition", None) is Disposition.PRECONDITION_UNMET
    assert not denied.exists()
    assert list(tmp_path.glob("denied*")) == []


# --------------------------------------------------------------------------- #
# Node 4 - digest / byte-count / path safety
# --------------------------------------------------------------------------- #
def test_bundle_rejects_digest_mismatch_and_path_escape(tmp_path):
    source = valid_bundle_source()

    # (a) payload bytes changed without updating the manifest digest
    digest_root = tmp_path / "digest"
    write_bundle(source, digest_root)
    (digest_root / "workload.json").write_bytes(canonical_bytes({"tampered": True}))
    refusal(lambda: validate_bundle_directory(digest_root), "DIGEST_MISMATCH")

    # (b) two manifest refs whose digests are paired with the wrong payload path
    swapped = tmp_path / "swapped"
    write_bundle(source, swapped)

    def swap_digests(record):
        left, right = entry_for(record, "workload.json"), entry_for(record, "decision.json")
        left["digest"], right["digest"] = right["digest"], left["digest"]

    rewrite_manifest(swapped, swap_digests)
    typed_refusal(lambda: validate_bundle_directory(swapped),
                  {"DIGEST_MISMATCH", "REFERENCE_DIGEST_MISMATCH"})

    # (c) declared byte_count disagrees with the actual byte length
    counted = tmp_path / "byte-count"
    write_bundle(source, counted)
    rewrite_manifest(counted, lambda record: entry_for(record, "workload.json").__setitem__(
        "byte_count", 999999))
    refusal(lambda: validate_bundle_directory(counted), "BYTE_COUNT_MISMATCH")

    # (c2) declared record_count disagrees with the actual JSONL row count
    counted_rows = tmp_path / "record-count"
    write_bundle(source, counted_rows)
    rewrite_manifest(counted_rows, lambda record: entry_for(record, "attempts.jsonl").__setitem__(
        "record_count", 9))
    refusal(lambda: validate_bundle_directory(counted_rows), "RECORD_COUNT_MISMATCH")

    # (d) '../outside.json' must not escape the bundle root
    escape = tmp_path / "escape"
    write_bundle(source, escape)
    decoy = escape.parent / "outside.json"
    decoy.write_bytes(b"{}")
    rewrite_manifest(escape, lambda record: entry_for(record, "workload.json").__setitem__(
        "path", "../outside.json"))
    refusal(lambda: validate_bundle_directory(escape), "PATH_ESCAPE")
    assert decoy.read_bytes() == b"{}"

    # (e) absolute path
    absolute = tmp_path / "absolute"
    write_bundle(source, absolute)
    rewrite_manifest(absolute, lambda record: entry_for(record, "workload.json").__setitem__(
        "path", "/tmp/x.json"))
    refusal(lambda: validate_bundle_directory(absolute), "ABSOLUTE_PATH")

    # (f) interior dot segment
    dotted = tmp_path / "dotted"
    write_bundle(source, dotted)
    rewrite_manifest(dotted, lambda record: entry_for(record, "workload.json").__setitem__(
        "path", "a/../preregistration.json"))
    refusal(lambda: validate_bundle_directory(dotted), "DOT_SEGMENT")

    # (g) non-normalized forms: leading './', trailing '/', doubled '//'
    for index, bad_path in enumerate(("./decision.json", "decision.json/", "a//decision.json")):
        root = tmp_path / f"nonnormal-{index}"
        write_bundle(source, root)
        rewrite_manifest(root, lambda record, bad=bad_path: entry_for(
            record, "decision.json").__setitem__("path", bad))
        refusal(lambda path=root: validate_bundle_directory(path), "NON_NORMALIZED_PATH")

    # (h) backslash, empty, NUL and newline forms
    for index, bad_path in enumerate(("..\\outside.json", "", "decision\x00.json", "decision\n.json")):
        root = tmp_path / f"invalid-{index}"
        write_bundle(source, root)
        rewrite_manifest(root, lambda record, bad=bad_path: entry_for(
            record, "decision.json").__setitem__("path", bad))
        refusal(lambda path=root: validate_bundle_directory(path), "INVALID_PATH")


# --------------------------------------------------------------------------- #
# Node 5 - synthetic_local scope closure
# --------------------------------------------------------------------------- #
def test_producer_bundle_labels_scope_synthetic_local(tmp_path):
    root, source, manifest = publish(tmp_path, name="scope")
    assert manifest_record(root)["scope"] == "synthetic_local"
    assert manifest.scope == "synthetic_local"
    assert json.loads(raw(root, "preregistration.json"))["scope"] == "synthetic_local"
    assert json.loads(raw(root, "workload.json"))["scope"] == "synthetic_local"
    assert set(Scope) == {Scope.SYNTHETIC_LOCAL}
    assert Scope.SYNTHETIC_LOCAL.value == "synthetic_local"

    for index, bad in enumerate(("archive", "production", "ARCHIVE", "Production", "real",
                                 "protected", "synthetic", "", None)):
        relabelled = tmp_path / f"relabel-{index}"
        write_bundle(source, relabelled)
        rewrite_manifest(relabelled, lambda record, value=bad: record.__setitem__("scope", value))
        error = refusal(lambda path=relabelled: validate_bundle_directory(path), "INVALID_SCOPE")
        assert error.detail

    for index, (path, mutate) in enumerate((
        ("preregistration.json", lambda payload: payload.__setitem__("scope", "archive")),
        ("workload.json", lambda payload: payload.__setitem__("provenance", {"scope": "production"})),
    )):
        relabelled = tmp_path / f"payload-relabel-{index}"
        write_bundle(source, relabelled)
        payload = json.loads(raw(relabelled, path))
        mutate(payload)
        rewrite_payload(relabelled, path, payload)
        refusal(lambda path=relabelled: validate_bundle_directory(path), "INVALID_SCOPE")

    # an in-memory payload scope relabel is refused before any byte is written
    not_created = tmp_path / "scope-refused"
    relabelled_payloads = tuple(
        BundlePayload(item.path, {"scope": "production"}) if item.path == "workload.json" else item
        for item in build_payloads(source))
    refusal(lambda: write_bundle(valid_bundle_source(payloads=relabelled_payloads), not_created),
            "INVALID_SCOPE")
    assert not not_created.exists()


# --------------------------------------------------------------------------- #
# Node 6 - exactly one run-level sentinel
# --------------------------------------------------------------------------- #
def test_blocked_pre_attempt_bundle_has_exactly_one_run_sentinel(tmp_path):
    root, source, manifest = publish(tmp_path, name="blocked", started=False, permitted=True)
    rows = [json.loads(line) for line in raw(root, "attempts.jsonl").decode("utf-8").splitlines()]
    assert len(rows) == 1
    assert rows[0] == {
        "record_id": RUN_SENTINEL_RECORD_ID,
        "record_kind": "RUN",
        "run_id": source.run_id,
        "status": RUN_SENTINEL_STATUS,
        "attempt_id": None,
        "reason": source.preregistration.payload["blocked_pre_attempt_state"]["reason"],
    }
    assert set(rows[0]) == set(artifacts_module.RUN_SENTINEL_ROW_FIELDS)
    assert not any(row.get("attempt_id") in source.preregistration.payload["expected_attempt_ids"]
                   for row in rows)
    assert entry_for(manifest.to_record(), "attempts.jsonl")["record_count"] == 1
    assert {path.name for path in root.iterdir()} == set(EXPECTED_BUNDLE_FILES)

    # zero attempts under a blocked state the protocol never permitted -> nothing written
    denied = tmp_path / "blocked-denied"
    refusal(lambda: write_bundle(valid_bundle_source(started=False, permitted=False), denied),
            "BLOCKED_STATE_NOT_PERMITTED")
    assert not denied.exists()

    # zero rows on disk
    empty = tmp_path / "sentinel-empty"
    write_bundle(source, empty)
    truncate(empty, "attempts.jsonl", reseal=False)
    refusal(lambda: validate_bundle_directory(empty), "ATTEMPTS_FILE_EMPTY")

    # two RUN rows
    doubled = tmp_path / "sentinel-doubled"
    write_bundle(source, doubled)
    rewrite_payload(doubled, "attempts.jsonl",
                    [rows[0], {**rows[0], "record_id": "run_sentinel-2", "reason": "second"}])
    refusal(lambda: validate_bundle_directory(doubled), "SENTINEL_COUNT")

    # non-null attempt_id
    non_null = tmp_path / "sentinel-attempt"
    write_bundle(source, non_null)
    rewrite_payload(non_null, "attempts.jsonl", [{**rows[0], "attempt_id": "attempt-1"}])
    refusal(lambda: validate_bundle_directory(non_null), "SENTINEL_ATTEMPT_ID_NOT_NULL")

    # missing / empty / whitespace-only reason
    for index, reason in enumerate((None, "", "   ")):
        blank = tmp_path / f"sentinel-reason-{index}"
        write_bundle(source, blank)
        row = dict(rows[0])
        if reason is None:
            del row["reason"]
        else:
            row["reason"] = reason
        rewrite_payload(blank, "attempts.jsonl", [row])
        refusal(lambda path=blank: validate_bundle_directory(path), "SENTINEL_REASON_REQUIRED")

    # variant confusion: the RUN row carrying attempt-only fields.
    # NOTE: ``run_id`` is NOT usable here any more -- it is a legitimate sentinel
    # field (the sentinel names the run that never began an attempt), so it is
    # asserted present by test_blocked_sentinel_row_validates_against_the_measurement_schema.
    for index, extra in enumerate(({"terminal_state": "COMPLETED"}, {"validity": "VALID"},
                                   {"process_id": "process-1"})):
        confused = tmp_path / f"sentinel-variant-{index}"
        write_bundle(source, confused)
        rewrite_payload(confused, "attempts.jsonl", [{**rows[0], **extra}])
        typed_refusal(lambda path=confused: validate_bundle_directory(path),
                      {"SENTINEL_VARIANT_CONFUSION", "UNKNOWN_VARIANT"})

    # record_kind swapped to ATTEMPT while the RUN status remains
    kind_confused = tmp_path / "sentinel-kind"
    write_bundle(source, kind_confused)
    rewrite_payload(kind_confused, "attempts.jsonl", [{**rows[0], "record_kind": "ATTEMPT"}])
    typed_refusal(lambda: validate_bundle_directory(kind_confused),
                  {"UNKNOWN_VARIANT", "ATTEMPT_CONSERVATION_VIOLATION",
                   "SENTINEL_VARIANT_CONFUSION"})


# --------------------------------------------------------------------------- #
# Node 7 - attempts.jsonl is never ambiguously empty
# --------------------------------------------------------------------------- #
def test_attempts_file_is_never_ambiguously_empty_when_bundle_is_published(tmp_path):
    # (i) blocked pre-attempt published bundle
    blocked, _, _ = publish(tmp_path, name="blocked", started=False, permitted=True)
    assert len(raw(blocked, "attempts.jsonl")) > 0

    # (ii) one attempt begun and terminal (one-attempt preregistration: exact conservation)
    one = tmp_path / "one"
    write_bundle(valid_bundle_source(preregistration=single_attempt_preregistration(), overrides={
        "attempt_records": (attempt_row("attempt-1"),),
        "metric_observations": (observation_row("attempt-1"),),
        "decision": replace(started_decision(), supporting_attempt_ids=("attempt-1",)),
    }), one)
    assert len(raw(one, "attempts.jsonl")) > 0

    # (iii) an OMITTED attempt keeps its preregistered identity in the file
    omitted = tmp_path / "omitted"
    write_bundle(valid_bundle_source(preregistration=single_attempt_preregistration(), overrides={
        "attempt_records": (attempt_row("attempt-1",
                                        terminal_state=AttemptTerminalState.OMITTED),),
        "metric_observations": (),
        "decision": blocked_decision(),
    }), omitted)
    rows = [json.loads(line) for line in raw(omitted, "attempts.jsonl").decode("utf-8").splitlines()]
    assert len(raw(omitted, "attempts.jsonl")) > 0
    assert [row["attempt_id"] for row in rows] == ["attempt-1"]
    assert rows[0]["terminal_state"] == "OMITTED"

    # (iv) an artificially truncated attempts.jsonl is always refused, resealed or not
    truncated = tmp_path / "truncated"
    write_bundle(valid_bundle_source(started=False, permitted=True), truncated)
    truncate(truncated, "attempts.jsonl", reseal=False)
    refusal(lambda: validate_bundle_directory(truncated), "ATTEMPTS_FILE_EMPTY")
    truncate(truncated, "attempts.jsonl", reseal=True)
    refusal(lambda: validate_bundle_directory(truncated), "ATTEMPTS_FILE_EMPTY")


# --------------------------------------------------------------------------- #
# Node 8 - the sentinel is not an attempt record
# --------------------------------------------------------------------------- #
def test_pre_attempt_sentinel_is_not_counted_as_attempt_record(tmp_path):
    root, source, manifest = publish(tmp_path, name="blocked", started=False, permitted=True)
    payloads = build_payloads(source)
    assert entry_for(manifest.to_record(), "attempts.jsonl")["record_count"] == 1
    assert attempt_population(payloads) == ()
    assert len(run_sentinel_rows(payloads)) == 1
    assert run_has_started(payloads) is False

    preregistered = set(source.preregistration.payload["expected_attempt_ids"])
    row = json.loads(raw(root, "attempts.jsonl").decode("utf-8").splitlines()[0])
    assert row["record_id"] == RUN_SENTINEL_RECORD_ID
    assert RUN_SENTINEL_RECORD_ID not in preregistered
    assert RUN_SENTINEL_STATUS not in {member.value for member in AttemptTerminalState}
    with pytest.raises((TypeError, ValueError)):
        AttemptRecord(row.get("run_id"), row["attempt_id"], row.get("process_id"),
                      row.get("terminal_state"), row.get("validity"))
    assert set(preregistered) == {"attempt-1", "attempt-2", "attempt-3"}
    assert json.loads(raw(root, "observations.jsonl") or b"[]") == []
    assert json.loads(raw(root, "decision.json"))["disposition"] == "INSUFFICIENT_EVIDENCE"
    assert row["reason"].strip()

    # a preregistered attempt id may never collide with the sentinel literal
    collision = tmp_path / "collision"
    collision_payload = preregistration_payload()
    collision_payload["expected_attempt_ids"] = ["attempt-1", "attempt-2", RUN_SENTINEL_RECORD_ID]
    collision_payload["fresh_process_requirements"] = {
        "attempt-1": True, "attempt-2": True, RUN_SENTINEL_RECORD_ID: True}
    collision_source = valid_bundle_source(overrides={
        "preregistration": t1_seal_preregistration(collision_payload),
        "attempt_records": (attempt_row("attempt-1"), attempt_row("attempt-2"),
                            attempt_row(RUN_SENTINEL_RECORD_ID)),
        "metric_observations": (observation_row("attempt-1"), observation_row("attempt-2"),
                                observation_row(RUN_SENTINEL_RECORD_ID)),
        "decision": replace(started_decision(), supporting_attempt_ids=()),
    })
    refusal(lambda: write_bundle(collision_source, collision), "SENTINEL_ID_COLLISION")
    assert not collision.exists()


# --------------------------------------------------------------------------- #
# Node 9 - empty observation / fault files only under the frozen blocked rule
# --------------------------------------------------------------------------- #
def test_observation_and_fault_files_may_be_empty_only_under_frozen_blocked_rule(tmp_path):
    assert OBSERVATION_ROW_FIELDS[1] == "record_kind"
    assert RECOVERY_ROW_FIELDS[1] == "record_kind"

    for name in ("observations.jsonl", "fault_recovery.jsonl"):
        recovery = (recovery_row("attempt-1"),) if name == "fault_recovery.jsonl" else ()

        # (i) blocked pre-attempt bundle, blocked state permitted, no record of the class
        blocked = tmp_path / f"blocked-{name}"
        _, _, manifest = publish(tmp_path, name=f"blocked-{name}", started=False, permitted=True)
        assert raw(blocked, name) == b""
        entry = entry_for(manifest.to_record(), name)
        assert entry["byte_count"] == 0 and entry["record_count"] == 0

        # (ii) attempts begun, no record of the class, and the frozen rule does not cover it
        not_permitted_root = tmp_path / f"not-permitted-{name}"
        empty_class = {
            "observations.jsonl": {"recovery": (recovery_row("attempt-1"),),
                                   "metric_observations": ()},
            "fault_recovery.jsonl": {"metric_observations": (
                observation_row("attempt-1"), observation_row("attempt-2"), observation_row("attempt-3"))},
        }[name]
        refusal(lambda overrides=empty_class, root=not_permitted_root: write_bundle(
            valid_bundle_source(started=True, permitted=False, overrides=overrides), root),
            "EMPTY_ARTIFACT_NOT_PERMITTED")
        assert not not_permitted_root.exists()

        # (iii) the class has begun -> the file is non-empty by construction
        begun = tmp_path / f"begun-{name}"
        write_bundle(valid_bundle_source(started=True, permitted=True,
                                        overrides={"recovery": recovery}), begun)
        assert len(raw(begun, name)) > 0
        truncate(begun, name, reseal=False)
        typed_refusal(lambda path=begun: validate_bundle_directory(path),
                      {"DIGEST_MISMATCH", "BYTE_COUNT_MISMATCH", "RECORD_COUNT_MISMATCH",
                       "NON_CANONICAL_BYTES"})
        # resealed emptiness under a non-permitting blocked rule is refused
        resealed = tmp_path / f"started-not-permitted-{name}"
        write_bundle(valid_bundle_source(
            started=True, permitted=False,
            overrides={"recovery": (recovery_row("attempt-1"),)}), resealed)
        truncate(resealed, name, reseal=True)
        refusal(lambda path=resealed: validate_bundle_directory(path),
                "EMPTY_ARTIFACT_NOT_PERMITTED")

        # (iv) whitespace-only and lone-'{}' files are non-empty and non-canonical.
        # The manifest entry is re-signed so the refusal cannot be the digest check:
        # only len(raw) == 0 may be treated as emptiness.
        for index, junk in enumerate((b"\n", b"   \n", b"{}\n")):
            junk_root = tmp_path / f"junk-{index}-{name}"
            write_bundle(valid_bundle_source(started=False, permitted=True), junk_root)
            sign_raw(junk_root, name, junk, record_count=0)
            typed_refusal(lambda path=junk_root: validate_bundle_directory(path),
                          {"NON_CANONICAL_BYTES", "UNKNOWN_VARIANT", "DIGEST_MISMATCH",
                           "EMPTY_ARTIFACT_NOT_PERMITTED"})


# --------------------------------------------------------------------------- #
# Schema / validator structural agreement (decision D-L-9)
# --------------------------------------------------------------------------- #
def object_nodes(schema, label="$"):
    if not isinstance(schema, dict):
        return
    if "properties" in schema:
        yield label, schema
    for key, value in schema.get("properties", {}).items():
        yield from object_nodes(value, f"{label}.properties.{key}")
    for key, value in schema.get("$defs", {}).items():
        yield from object_nodes(value, f"{label}.$defs.{key}")
    if isinstance(schema.get("items"), dict):
        yield from object_nodes(schema["items"], f"{label}.items")
    for index, value in enumerate(schema.get("prefixItems", [])):
        yield from object_nodes(value, f"{label}.prefixItems[{index}]")


def no_bare_min_length(node):
    """Non-blank strings are anchored with a pattern, never a bare minLength."""
    if isinstance(node, dict):
        if "minLength" in node:
            return False
        return all(no_bare_min_length(value) for value in node.values())
    if isinstance(node, list):
        return all(no_bare_min_length(value) for value in node)
    return True


def test_evidence_bundle_schema_and_validator_structures_agree(tmp_path):
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(schema["properties"]) == set(MANIFEST_KEYS)
    assert schema["properties"]["schema_version"]["const"] == MANIFEST_SCHEMA_VERSION
    assert schema["properties"]["record_type"]["const"] == MANIFEST_RECORD_TYPE
    assert schema["properties"]["scope"]["const"] == MANIFEST_SCOPE

    # strict-closed at EVERY object node: additionalProperties false and required == properties
    nodes = dict(object_nodes(schema))
    assert "$.$defs.producer" in nodes and "$.properties.artifacts.prefixItems[0]" in nodes
    for label, node in nodes.items():
        assert node.get("additionalProperties") is False, label
        assert set(node.get("required", [])) == set(node["properties"]), label

    assert {name for name, node in schema["$defs"].items() if "properties" in node} == {
        "producer", "policyRef", "inputRef"}

    def defs_fields(name):
        return set(schema["$defs"][name]["properties"]), set(schema["$defs"][name]["required"])

    assert defs_fields("producer") == (set(PRODUCER_FIELDS), set(PRODUCER_FIELDS))
    assert defs_fields("policyRef") == (set(POLICY_REF_FIELDS), set(POLICY_REF_FIELDS))
    assert defs_fields("inputRef") == (set(INPUT_REF_FIELDS), set(INPUT_REF_FIELDS))

    prefix = schema["properties"]["artifacts"]["prefixItems"]
    assert schema["properties"]["artifacts"]["items"] is False
    assert [set(item["properties"]) for item in prefix] == [set(ARTIFACT_ENTRY_FIELDS)] * 6
    assert [set(item["required"]) for item in prefix] == [set(ARTIFACT_ENTRY_FIELDS)] * 6
    assert [item["properties"]["path"]["const"] for item in prefix] == list(PAYLOAD_PATHS)
    assert [item["properties"]["artifact_type"]["const"] for item in prefix] == [
        SCHEMA_DISPATCH[path].artifact_type for path in PAYLOAD_PATHS]
    assert [item["properties"]["schema_version"]["const"] for item in prefix] == [
        SCHEMA_DISPATCH[path].schema_version for path in PAYLOAD_PATHS]
    assert [item["properties"]["media_type"]["const"] for item in prefix] == [
        SCHEMA_DISPATCH[path].media_type for path in PAYLOAD_PATHS]

    assert tuple(schema["$defs"]["policyRef"]["properties"]["artifact_type"]["enum"]) == tuple(
        GOVERNED_PAYLOAD_ARTIFACT_TYPES)
    assert schema["$defs"]["producer"]["properties"]["producer_kind"]["const"] == PRODUCER_KIND
    assert schema["$defs"]["policyRef"]["properties"]["decision"]["const"] == "ALLOW"
    assert schema["properties"]["protocol_version"] == {"$ref": "#/$defs/nonBlank"}
    assert schema["$defs"]["producer"]["properties"]["producer_version"] == {
        "$ref": "#/$defs/nonBlank"}
    assert schema["$defs"]["nonBlank"]["pattern"] == "\\S"
    assert no_bare_min_length(schema)

    # the validator's own declared closed-object structures EQUAL the document's structures
    assert dict(CLOSED_OBJECT_FIELDS) == {
        "manifest": MANIFEST_KEYS,
        "producer": PRODUCER_FIELDS,
        "policy_ref": POLICY_REF_FIELDS,
        "input_ref": INPUT_REF_FIELDS,
        "artifact": ARTIFACT_ENTRY_FIELDS,
    }
    assert set(CLOSED_OBJECT_FIELDS["manifest"]) == set(schema["properties"])
    assert set(CLOSED_OBJECT_FIELDS["producer"]) == defs_fields("producer")[0]
    assert set(CLOSED_OBJECT_FIELDS["policy_ref"]) == defs_fields("policyRef")[0]
    assert set(CLOSED_OBJECT_FIELDS["input_ref"]) == defs_fields("inputRef")[0]
    assert set(CLOSED_OBJECT_FIELDS["artifact"]) == set(prefix[0]["properties"])

    # the validator, not only the document, refuses a whitespace-only non-blank string
    valid_root, _, _ = publish(tmp_path, name="valid")
    record = manifest_record(valid_root)
    record["protocol_version"] = "   "
    with pytest.raises(ArtifactError) as excinfo:
        validate_manifest_record(record)
    assert excinfo.value.code in {"INVALID_MANIFEST_VALUE", "IDENTITY_DRIFT"}
    unknown = dict(manifest_record(valid_root))
    unknown["bundle_digest"] = "0" * 64
    refusal(lambda: validate_manifest_record(unknown), "MANIFEST_FIELD_MISMATCH")
    assert "bundle_digest" in MANIFEST_FORBIDDEN_KEYS


# --------------------------------------------------------------------------- #
# GAP 2 - the produced JSONL rows must dispatch to the bound row schemas
# --------------------------------------------------------------------------- #

def jsonl_rows(root: Path, name: str) -> list:
    return [json.loads(line) for line in raw(root, name).decode("utf-8").splitlines()]


def faulted_bundle_source():
    """One valid producer source that also carries fault/recovery rows.

    ``observed_fault_point`` is a declared :data:`faults.INJECTION_POINTS` value:
    the committed schema closes that slot to the declared point vocabulary, and
    the shared ``recovery_row`` fixture's ``"none"`` placeholder is outside it.
    """
    source = valid_bundle_source()
    event = FaultEvent("event-1", "fault-1", "run-1", "attempt-1",
                       "indexer.sample_one_pass", True)
    assessed = replace(recovery_row("attempt-1"),
                       observed_fault_point="indexer.sample_one_pass")
    return replace(source, faults=(event,), recovery=(assessed,))


def test_produced_bundle_rows_validate_against_the_bound_row_schemas(tmp_path):
    """A real serialized bundle's rows pass the hand-written row validators.

    ``jsonschema`` is not installed and must not be added, so the row schemas are
    enforced by ``gate2.measurement`` (attempt/observation) and ``gate2.faults``
    (fault/recovery) exactly as the committed documents declare them.
    """
    root = tmp_path / "rows"
    write_bundle(faulted_bundle_source(), root)

    for name in ("attempts.jsonl", "observations.jsonl"):
        rows = jsonl_rows(root, name)
        assert rows, name
        parsed = measurement_module.validate_measurement_rows(rows)
        assert len(parsed) == len(rows)
        for row, record in zip(rows, parsed):
            assert measurement_module.measurement_record_id(record) == row["record_id"]
            assert measurement_module.measurement_record_id(row) == row["record_id"]

    fault_rows = jsonl_rows(root, "fault_recovery.jsonl")
    assert [row["record_kind"] for row in fault_rows] == ["FAULT_EVENT", "RECOVERY_ASSESSMENT"]
    assert faults_module.validate_fault_rows(fault_rows) == tuple(fault_rows)
    for row in fault_rows:
        assert faults_module.fault_record_id(row) == row["record_id"]

    # the produced rows are exactly the canonical_jsonl contract's rows
    for name in ("attempts.jsonl", "observations.jsonl", "fault_recovery.jsonl"):
        rows = jsonl_rows(root, name)
        ids = [row["record_id"] for row in rows]
        assert ids == sorted(ids) and len(set(ids)) == len(ids)
        assert raw(root, name) == canonical_jsonl_bytes(rows)


def test_blocked_sentinel_row_validates_against_the_measurement_schema(tmp_path):
    """The produced RUN sentinel row IS dispatchable to the committed document.

    This node previously pinned the opposite: ``run_sentinel_document`` omitted
    the schema-required ``run_id``, so a blocked pre-attempt ``attempts.jsonl``
    could not be validated against ``schemas/gate2/measurement.json``.  That gap
    is now closed, so the pin is inverted into a mandatory assertion: the row
    produced by the real serializer parses as-is, with no added field.
    """
    root, source, _ = publish(tmp_path, name="blocked", started=False, permitted=True)
    rows = jsonl_rows(root, "attempts.jsonl")
    assert len(rows) == 1
    sentinel = rows[0]
    assert sentinel["record_kind"] == "RUN"
    assert sentinel["record_id"] == RUN_SENTINEL_RECORD_ID
    assert sentinel["status"] == RUN_SENTINEL_STATUS
    assert sentinel["attempt_id"] is None
    assert sentinel["run_id"] == source.run_id
    assert set(sentinel) == set(artifacts_module.RUN_SENTINEL_ROW_FIELDS)
    assert set(sentinel) == {
        "record_id", "record_kind", "run_id", "status", "attempt_id", "reason",
    }

    # the produced row validates DIRECTLY, with nothing added
    parsed = measurement_module.parse_measurement_record(sentinel)
    assert parsed is not None
    assert measurement_module.measurement_record_id(sentinel) == RUN_SENTINEL_RECORD_ID
    measurement_module.validate_measurement_rows((sentinel,))

    # the pin is not vacuous: dropping run_id must be refused
    without = {key: value for key, value in sentinel.items() if key != "run_id"}
    with pytest.raises(measurement_module.MeasurementError, match=r"missing=\['run_id'\]"):
        measurement_module.parse_measurement_record(without)
