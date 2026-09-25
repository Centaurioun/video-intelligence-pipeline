import hashlib
import json
from pathlib import Path

import pytest

from gate1.accounting import freeze_population, frozen_population_document
from gate1.artifacts import (
    ARTIFACT_MANIFEST_PATH,
    synthetic_v1_registry,
    write_run,
)
from gate1.canonical import canonical_json_bytes, canonical_jsonl_bytes, sha256_hex
from gate1.comparison import ComparisonSpec, PinnedControls, TreatmentAxis, material_projection
from gate1.descriptors import MATERIAL_DESCRIPTOR_FIELDS, validate_descriptor
from gate1.errors import ErrorCode, Gate1Error
from gate1.splits import SourceRelation
from gate1.types import UnitId
from gate1.verify import VerifiedRun, verify_run


def complete_descriptor(**updates):
    value = {
        "capability_id": "cap-a", "capability_revision": "synthetic-rev-1",
        "operation": "synthetic_rank",
        "input_modalities": [{"modality": "text", "mode": "query"}],
        "output_modalities": [{"modality": "vector"}],
        "config_digest": "a" * 64,
        "provenance_refs": [{"artifact_id": "synthetic-provenance"}],
        "fixture_kind": "SYNTHETIC",
    }
    value.update(updates)
    return value


def descriptor_pair():
    return [
        complete_descriptor(capability_id="cap-arm-a", config_digest="a" * 64),
        complete_descriptor(capability_id="cap-arm-b", config_digest="b" * 64),
    ]


def comparison_document():
    """A genuine single-axis comparison: config_digest varies, everything else is pinned."""
    arms = [validate_descriptor(row) for row in descriptor_pair()]
    axis = "config_digest"
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f != axis}
    spec = ComparisonSpec("cmp-1", ("arm-a", "arm-b"), TreatmentAxis(axis, ("a" * 64, "b" * 64)),
                          PinnedControls(pins), ("q1", "q2"), ("c1", "c2", "c3"))
    return spec.to_canonical_projection()


_REPORT_DIGEST_FIELDS = (
    "schema_version", "execution_status", "validity", "outcome", "metric_name",
    "metric_value", "threshold", "comparison", "accounted_units", "label_version",
)


def _report(**fields):
    """Build an evaluation_report whose digest is computed from its own declared fields.

    The verifier recomputes this digest, so a fixture must not hard-code it.
    """
    document = {name: fields[name] for name in _REPORT_DIGEST_FIELDS}
    report = dict(fields)
    report["digest"] = sha256_hex(document)
    return report


def payloads():
    population = freeze_population([UnitId("u1"), UnitId("u2")], [])
    members = [
        {"occurrence_id": "a", "revision_id": "r1", "byte_identity": None, "leakage_groups": [],
         "split": "DEVELOPMENT", "custody": "UNKNOWN", "canonicality": "UNKNOWN"},
        {"occurrence_id": "b", "revision_id": "r2", "byte_identity": None, "leakage_groups": [],
         "split": "EVALUATION", "custody": "UNKNOWN", "canonicality": "UNKNOWN"},
    ]
    return {
        "comparison.json": comparison_document(),
        "capability_descriptors.jsonl": descriptor_pair(),
        "source_split.json": {"schema_version": "source_split.v1", "members": members,
                              "relations": [], "relations_digest": SourceRelation.relations_digest(())},
        "frozen_population.json": frozen_population_document(population),
        "ranking_inputs.jsonl": [
            {"arm_id": "arm-a", "query_id": "q1", "scores": {"c1": 0.5, "c2": 0.9, "c3": 0.1}},
            {"arm_id": "arm-a", "query_id": "q2", "scores": {"c1": 0.2, "c2": 0.2, "c3": 0.7}},
            {"arm_id": "arm-b", "query_id": "q1", "scores": {"c1": 0.9, "c2": 0.1, "c3": 0.4}},
            {"arm_id": "arm-b", "query_id": "q2", "scores": {"c1": 0.3, "c2": 0.8, "c3": 0.3}},
        ],
        "candidate_outputs.jsonl": [{"candidate_id": "c1"}, {"candidate_id": "c2"}, {"candidate_id": "c3"}],
        "arm_outputs.jsonl": [{"arm_id": "arm-a"}, {"arm_id": "arm-b"}],
        "ranked_outputs.jsonl": [
            {"arm_id": "arm-a", "query_id": "q1", "ranking": ["c2", "c1", "c3"]},
            {"arm_id": "arm-a", "query_id": "q2", "ranking": ["c3", "c1", "c2"]},
            {"arm_id": "arm-b", "query_id": "q1", "ranking": ["c1", "c3", "c2"]},
            {"arm_id": "arm-b", "query_id": "q2", "ranking": ["c2", "c1", "c3"]},
        ],
        "unit_dispositions.jsonl": [
            {"unit_id": "u1", "disposition": "SUCCEEDED",
             "attempts": [{"attempt_id": "a-u1", "execution_status": "SUCCEEDED"}], "terminal_attempt_id": "a-u1"},
            {"unit_id": "u2", "disposition": "SUCCEEDED",
             "attempts": [{"attempt_id": "a-u2", "execution_status": "SUCCEEDED"}], "terminal_attempt_id": "a-u2"},
        ],
        "frozen_evaluation_inputs.json": {
            "schema_version": "evaluation_inputs.v1", "label_version": "labels-v1",
            "labels": {"u1": 0.9, "u2": 0.9}, "metric_name": "mean_label",
            "threshold": 0.5, "comparison": ">=",
        },
        "evaluation_envelope.json": {
            "comparison_id": "cmp-1", "protocol_id": "proto-1", "arm_id": "arm-a",
            "run_id": "run-1", "attempt_id": "attempt-1", "stage_status": "SUCCEEDED",
            "ranking_artifact_ref": {"artifact_id": "ranked_outputs"},
            "ranking_artifact_digest": sha256_hex([
                {"arm_id": "arm-a", "query_id": "q1", "ranking": ["c2", "c1", "c3"]},
                {"arm_id": "arm-a", "query_id": "q2", "ranking": ["c3", "c1", "c2"]},
                {"arm_id": "arm-b", "query_id": "q1", "ranking": ["c1", "c3", "c2"]},
                {"arm_id": "arm-b", "query_id": "q2", "ranking": ["c2", "c1", "c3"]},
            ]),
            "evaluation_input_refs": [{"artifact_id": "frozen_evaluation_inputs"}],
        },
        "evaluation_report.json": _report(
            schema_version="gate1.evaluation_report.v1", execution_status="SUCCEEDED",
            validity="VALID", outcome="PASS", metric_name="mean_label", metric_value=0.9,
            threshold=0.5, comparison=">=", accounted_units=2, label_version="labels-v1",
            conclusion="the preregistered decision rule was met",
        ),
        "result.json": {
            "schema_version": "result.v1", "mode": "SYNTHETIC", "execution_status": "SUCCEEDED",
            "validity": "VALID", "outcome": "PASS",
            "synthetic_nonclaim": (
                "synthetic fixture only; no real capability, provider, runtime, corpus, or benchmark claim"
            ),
        },
    }


def build(root):
    write_run(payloads(), root)
    return root


def rewrite(root, path, payload):
    """Rewrite one artifact and recompute every outer digest so only semantics can catch it."""
    spec = synthetic_v1_registry().spec_for(path)
    raw = canonical_json_bytes(payload) if spec.encoding == "json" else canonical_jsonl_bytes(payload)
    (root / path).write_bytes(raw)
    manifest_path = root / ARTIFACT_MANIFEST_PATH
    manifest = json.loads(manifest_path.read_text())
    digest = hashlib.sha256(raw).hexdigest()
    for entry in manifest["entries"]:
        if entry["path"] == path:
            entry["digest"] = digest
    manifest_path.write_bytes(canonical_json_bytes(manifest))


def test_valid_synthetic_run_verifies(tmp_path):
    root = build(tmp_path / "run")
    verified = verify_run(root)
    assert isinstance(verified, VerifiedRun)
    assert set(verified.artifact_bytes) == synthetic_v1_registry().expected_paths
    assert verified.report["outcome"] == "PASS"
    assert verified.manifest["run_shape"] == "synthetic-v1"


def test_missing_required_artifact_and_unexpected_artifact_rejected(tmp_path):
    root = build(tmp_path / "a")
    (root / "result.json").unlink()
    with pytest.raises(Gate1Error, match="ARTIFACT_CLOSURE"):
        verify_run(root)
    root = build(tmp_path / "b")
    (root / "extra.json").write_bytes(canonical_json_bytes({"a": 1}))
    with pytest.raises(Gate1Error, match="ARTIFACT_CLOSURE"):
        verify_run(root)


def test_dangling_reference_rejected(tmp_path):
    root = build(tmp_path / "run")
    manifest_path = root / ARTIFACT_MANIFEST_PATH
    manifest = json.loads(manifest_path.read_text())
    manifest["entries"].append({"path": "ghost.json", "kind": "RESULT", "schema_version": "1.0",
                                "producer": "runner", "digest": "b" * 64})
    manifest_path.write_bytes(canonical_json_bytes(manifest))
    with pytest.raises(Gate1Error, match="ARTIFACT_CLOSURE"):
        verify_run(root)


def test_forged_ranking_rejected_after_digest_recomputed(tmp_path):
    root = build(tmp_path / "run")
    forged = payloads()["ranked_outputs.jsonl"]
    forged[0] = {"arm_id": "arm-a", "query_id": "q1", "ranking": ["c1", "c2", "c3"]}
    rewrite(root, "ranked_outputs.jsonl", forged)
    with pytest.raises(Gate1Error, match="RECOMPUTATION_MISMATCH"):
        verify_run(root)


def test_semantic_forgery_still_rejected_when_outer_digest_recomputed(tmp_path):
    root = build(tmp_path / "run")
    # Every outer SHA is recomputed by rewrite(); only independent recomputation can catch this.
    report = dict(payloads()["evaluation_report.json"])
    report["metric_value"] = 0.99
    rewrite(root, "evaluation_report.json", report)
    with pytest.raises(Gate1Error, match="RECOMPUTATION_MISMATCH"):
        verify_run(root)


def test_forged_metric_and_report_rejected(tmp_path):
    root = build(tmp_path / "run")
    report = dict(payloads()["evaluation_report.json"])
    report["outcome"] = "FAIL"
    rewrite(root, "evaluation_report.json", report)
    with pytest.raises(Gate1Error, match="RECOMPUTATION_MISMATCH"):
        verify_run(root)


def test_forged_persisted_aggregate_conclusion_rejected(tmp_path):
    root = build(tmp_path / "run")
    result = dict(payloads()["result.json"])
    result["validity"] = "INVALID_PROTOCOL"
    result["outcome"] = "PASS"
    rewrite(root, "result.json", result)
    with pytest.raises(Gate1Error, match="RECOMPUTATION_MISMATCH"):
        verify_run(root)


def test_invalid_protocol_cannot_verify_pass_or_winner(tmp_path):
    root = build(tmp_path / "run")
    result = dict(payloads()["result.json"])
    result["validity"] = "INVALID_PROTOCOL"
    result["outcome"] = "PASS"
    result["conclusion_text"] = "arm-a is the winner and should be promoted"
    rewrite(root, "result.json", result)
    # Either defect is a legitimate rejection: the invalid-protocol PASS, or the winner text.
    with pytest.raises(Gate1Error, match="RECOMPUTATION_MISMATCH|SYNTHETIC_NONCLAIM_VIOLATION"):
        verify_run(root)


def test_comparison_split_label_accounting_and_frozen_denominator_revalidated(tmp_path):
    root = build(tmp_path / "run")
    # Drop a planned unit's disposition: the frozen denominator is no longer conserved.
    rewrite(root, "unit_dispositions.jsonl", payloads()["unit_dispositions.jsonl"][:1])
    with pytest.raises(Gate1Error, match="UNIT_DISPOSITION_BIJECTION"):
        verify_run(root)

    root = build(tmp_path / "b")
    # An exact-byte link across the split boundary must be rejected on revalidation.
    split = dict(payloads()["source_split.json"])
    identity = {"digest_algorithm": "SHA-256", "digest": "c" * 64, "byte_count": 5}
    split["members"] = [dict(member) for member in split["members"]]
    split["members"][0]["byte_identity"] = identity
    split["members"][1]["byte_identity"] = identity
    rewrite(root, "source_split.json", split)
    with pytest.raises(Gate1Error, match="SOURCE_SPLIT_OVERLAP"):
        verify_run(root)


def test_synthetic_nonclaims_reject_real_performance_claims(tmp_path):
    root = build(tmp_path / "run")
    result = dict(payloads()["result.json"])
    result["synthetic_nonclaim"] = ""
    result["real_performance_claim"] = "outperforms the production provider"
    rewrite(root, "result.json", result)
    with pytest.raises(Gate1Error, match="SYNTHETIC_NONCLAIM_VIOLATION"):
        verify_run(root)


def test_not_observed_rejected_as_evidence_class(tmp_path):
    root = build(tmp_path / "run")
    rewrite(root, "capability_descriptors.jsonl",
            [{"capability_id": "cap-a", "evidence_class": "NOT_OBSERVED"}])
    with pytest.raises(Gate1Error, match="INVALID_EVIDENCE_CLASS"):
        verify_run(root)


@pytest.mark.parametrize("mode", ["REAL", "PRODUCTION", "FUTURE", ""])
def test_real_and_unknown_persisted_mode_rejected(tmp_path, mode):
    root = build(tmp_path / "run")
    result = dict(payloads()["result.json"])
    result["mode"] = mode
    rewrite(root, "result.json", result)
    with pytest.raises(Gate1Error, match="MODE_OUT_OF_SCOPE"):
        verify_run(root)


def test_verifier_does_not_import_runner_producer_entrypoints():
    import gate1.verify as verify

    source = Path(verify.__file__).read_text()
    for forbidden in ("from .ranking import rank", "from .evaluation import", "from .synthetic import"):
        assert forbidden not in source


# --- Task-10 independent review remediations (Critical findings, reproduced) ---

def _mutate(root, path, mutate):
    payload = payloads()[path]
    mutate(payload)
    rewrite(root, path, payload)


def test_forged_winner_conclusion_is_rejected(tmp_path):
    root = build(tmp_path / "winner")
    def mutate(p): p["conclusion"] = "arm-a is the winner; recommend promotion to Gate 2"
    _mutate(root, "evaluation_report.json", mutate)
    with pytest.raises(Gate1Error, match="RECOMPUTATION_MISMATCH"):
        verify_run(root)


def test_unknown_execution_status_is_rejected(tmp_path):
    """An out-of-vocabulary status is refused. The shipped schema constrains the closed
    status enum, so schema conformance now refuses it before semantic dispatch. Either
    layer is an acceptable typed refusal; the status must never be accepted."""
    root = build(tmp_path / "status")
    for path in ("result.json", "evaluation_report.json"):
        _mutate(root, path, lambda p: p.__setitem__("execution_status", "PROBABLY_FINE"))
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code in {
        ErrorCode.INVALID_ARTIFACT_PAYLOAD, ErrorCode.INVALID_EXECUTION_STATUS,
    }


def test_short_label_denominator_is_rejected(tmp_path):
    root = build(tmp_path / "short")
    _mutate(root, "frozen_evaluation_inputs.json", lambda p: p.__setitem__("labels", {"u1": 0.9}))
    with pytest.raises(Gate1Error, match="FROZEN_DENOMINATOR_MISMATCH"):
        verify_run(root)


def test_evaluated_unit_identity_in_pre_evaluation_artifact_is_rejected(tmp_path):
    """A pre-evaluation artifact carrying evaluated-unit identity is refused.

    ``arm_outputs.v1`` declares exactly one property, so an added ``provenance`` key is an
    undeclared property and the closed-schema layer refuses it first. The refusal is what
    matters; the label firewall remains a second, independent layer.
    """
    root = build(tmp_path / "nested")
    rewrite(root, "arm_outputs.jsonl", [{"arm_id": "arm-a", "provenance": {"targets": {"u1": 0.9}}}])
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code == ErrorCode.INVALID_ARTIFACT_PAYLOAD
    assert "undeclared" in caught.value.detail


def test_duplicate_ranking_rows_are_rejected(tmp_path):
    root = build(tmp_path / "dup")
    rows = list(payloads()["ranked_outputs.jsonl"])
    rows.append({"arm_id": "arm-a", "query_id": "q1", "ranking": ["c1", "c2", "c3"]})
    rewrite(root, "ranked_outputs.jsonl", rows)
    with pytest.raises(Gate1Error, match="DUPLICATE_RANKING_ROW"):
        verify_run(root)


def test_malformed_disposition_row_is_a_typed_error(tmp_path):
    root = build(tmp_path / "malformed")
    rewrite(root, "unit_dispositions.jsonl", [{"disposition": "SUCCEEDED"}])
    with pytest.raises(Gate1Error, match="INVALID_ARTIFACT_PAYLOAD"):
        verify_run(root)


def test_incomplete_capability_descriptor_is_rejected(tmp_path):
    """T10-3 (descriptor half): the verifier must reject an incomplete descriptor.

    ``capability_descriptor.v1`` is the closed descriptor contract, so schema conformance
    now refuses the incomplete row before semantic dispatch. Either typed refusal is
    acceptable; an incomplete descriptor must never verify.
    """
    root = build(tmp_path / "desc")
    rewrite(root, "capability_descriptors.jsonl", [{"capability_id": "cap-a", "fixture_kind": "SYNTHETIC"}])
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code == ErrorCode.INVALID_ARTIFACT_PAYLOAD
    assert "missing required property" in caught.value.detail


def test_valid_synthetic_descriptor_is_accepted(tmp_path):
    root = build(tmp_path / "desc-ok")
    verify_run(root)


def test_stripped_comparison_document_is_rejected(tmp_path):
    """T10-3 (comparison half): the verifier must reject a stripped comparison document."""
    root = build(tmp_path / "cmp")
    rewrite(root, "comparison.json", {"schema_version": "1.0", "comparison_id": "cmp-1"})
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code == ErrorCode.INVALID_ARTIFACT_PAYLOAD
    assert "missing required property" in caught.value.detail


def test_two_changed_material_axes_are_rejected_by_the_verifier(tmp_path):
    root = build(tmp_path / "axes")
    rows = descriptor_pair()
    rows[1]["operation"] = "synthetic_other"          # a second material change
    rewrite(root, "capability_descriptors.jsonl", rows)
    with pytest.raises(Gate1Error, match="UNDECLARED_MATERIAL_DRIFT|MULTIPLE_MATERIAL_AXES|PINNED_CONTROL"):
        verify_run(root)


def test_placeholder_evaluation_envelope_is_rejected(tmp_path):
    """Stage-D closure: the evaluation envelope must satisfy the accepted contract."""
    root = build(tmp_path / "env")
    rewrite(root, "evaluation_envelope.json", {"schema_version": "evaluation_envelope.v1"})
    with pytest.raises(Gate1Error, match="MISSING_ENVELOPE_FIELD|UNKNOWN_ENVELOPE_FIELD|INVALID"):
        verify_run(root)


def test_payload_schema_version_drift_is_rejected(tmp_path):
    """T9-1: a payload whose schema_version drifts from the registry must fail closed."""
    root = build(tmp_path / "drift")
    rewritten = dict(payloads()["source_split.json"])
    rewritten["schema_version"] = "legacy.split.v0"
    rewrite(root, "source_split.json", rewritten)
    with pytest.raises(Gate1Error, match="UNSUPPORTED_SCHEMA_VERSION"):
        verify_run(root)


# --- final re-review Important findings (each reproduced before fixing) ---

def test_forged_envelope_ranking_digest_is_rejected(tmp_path):
    """Finding 1: the envelope's claimed ranking digest must be recomputed, not shape-checked."""
    root = build(tmp_path / "envdigest")
    payload = payloads()["evaluation_envelope.json"]
    payload["ranking_artifact_digest"] = "b" * 64
    rewrite(root, "evaluation_envelope.json", payload)
    with pytest.raises(Gate1Error, match="RECOMPUTATION_MISMATCH"):
        verify_run(root)


def test_comparison_document_extra_key_is_rejected(tmp_path):
    """Finding 2: comparison.json is a closed document. The shipped schema declares
    additionalProperties:false, so the closed-schema layer refuses the extra key."""
    root = build(tmp_path / "cmpkeys")
    payload = payloads()["comparison.json"]
    payload["labels"] = {"u1": 1.0}
    rewrite(root, "comparison.json", payload)
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code == ErrorCode.INVALID_ARTIFACT_PAYLOAD
    assert "undeclared property" in caught.value.detail


# --- Root-J Cycle-5 repairs: closed machine-readable failures on the verify read path ---

@pytest.mark.parametrize("attempts", [
    5,                                        # not iterable
    "x",                                      # iterating yields characters
    [[1, 2]],                                 # element is not a mapping
    [7],                                      # element is not a mapping
    ["x"],                                    # element is not a mapping
    [{"attempt_id": "a-u1"}],                 # missing execution_status
    [{"execution_status": "SUCCEEDED"}],      # missing attempt_id
    [{"attempt_id": "a-u1", "execution_status": 7}],   # non-string status
])
def test_malformed_disposition_attempts_fail_closed_with_a_typed_error(tmp_path, attempts):
    """Every malformed persisted row must raise ``Gate1Error``, never a raw Python error.

    The closed machine-readable error vocabulary is a frozen Gate-1 contract; a
    ``TypeError`` or ``KeyError`` escaping the read path is not a typed refusal and
    cannot be dispatched on by a consumer.
    """
    root = build(tmp_path / "malformed")
    rows = payloads()["unit_dispositions.jsonl"]
    rows[0] = {**rows[0], "attempts": attempts}
    rewrite(root, "unit_dispositions.jsonl", rows)
    with pytest.raises(Gate1Error):
        verify_run(root)


@pytest.mark.parametrize("field,value", [
    ("quality_unit_ids", 7),                  # non-iterable membership
    ("operational_unit_ids", 7),
    ("quality_unit_ids", [1, 2]),             # non-string members
])
def test_malformed_frozen_population_members_fail_closed(tmp_path, field, value):
    root = build(tmp_path / "badpop")
    payload = payloads()["frozen_population.json"]
    payload[field] = value
    rewrite(root, "frozen_population.json", payload)
    with pytest.raises(Gate1Error):
        verify_run(root)


def test_frozen_population_undeclared_key_is_rejected(tmp_path):
    """The shipped schema sets ``additionalProperties: false``; the verifier must enforce it.

    Without key closure the artifact's own declared shape has no force, and the only
    thing refusing this tamper is the outer manifest digest. Contrast
    ``test_comparison_document_extra_key_is_rejected``, which proves the project already
    treats undeclared payload keys as a rejection class.
    """
    root = build(tmp_path / "popkeys")
    payload = payloads()["frozen_population.json"]
    payload["smuggled_extra_field"] = 1
    rewrite(root, "frozen_population.json", payload)
    with pytest.raises(Gate1Error):
        verify_run(root)


def test_disposition_undeclared_key_is_rejected(tmp_path):
    """``unit_disposition.v1.json`` also declares ``additionalProperties: false``."""
    root = build(tmp_path / "dispkeys")
    rows = payloads()["unit_dispositions.jsonl"]
    rows[0] = {**rows[0], "undeclared_field": 123}
    rewrite(root, "unit_dispositions.jsonl", rows)
    with pytest.raises(Gate1Error):
        verify_run(root)


@pytest.mark.parametrize("reason", [5, True, ["x"]])
def test_non_string_reason_is_rejected(tmp_path, reason):
    """The schema requires ``reason`` to be a non-empty string where it is present."""
    root = build(tmp_path / "reason")
    rows = payloads()["unit_dispositions.jsonl"]
    rows[0] = {**rows[0], "disposition": "FAILED", "reason": reason}
    rewrite(root, "unit_dispositions.jsonl", rows)
    with pytest.raises(Gate1Error):
        verify_run(root)


# --- Root-J Cycle-5 repairs: closed decision rule (lane L05/L07 CRITICAL) ---

@pytest.mark.parametrize("operator", ["!=", "!", "=<", "", "GE", "NOT_A_COMPARISON", ">", "<", None, 1, True])
def test_out_of_vocabulary_comparison_operator_is_refused(tmp_path, operator):
    """An unknown operator must never be reinterpreted as one of the real ones.

    The decision rule is a frozen protocol input. Coercing an out-of-vocabulary operator
    to ``<=`` inverts the benchmark decision, so a genuine FAIL under ``>=`` would verify
    as PASS. Every value outside the closed vocabulary must fail closed instead.
    """
    root = build(tmp_path / "operator")
    inputs = payloads()["frozen_evaluation_inputs.json"]
    inputs["comparison"] = operator
    rewrite(root, "frozen_evaluation_inputs.json", inputs)
    report = payloads()["evaluation_report.json"]
    report["comparison"] = operator
    rewrite(root, "evaluation_report.json", report)
    with pytest.raises(Gate1Error):
        verify_run(root)


@pytest.mark.parametrize("threshold", ["0.5", True, None, [1]])
def test_non_numeric_threshold_is_refused(tmp_path, threshold):
    """A numeric string or boolean must not be coerced into a real threshold."""
    root = build(tmp_path / "threshold")
    inputs = payloads()["frozen_evaluation_inputs.json"]
    inputs["threshold"] = threshold
    rewrite(root, "frozen_evaluation_inputs.json", inputs)
    with pytest.raises(Gate1Error):
        verify_run(root)


@pytest.mark.parametrize("claim", [
    "arm-a is the winner; recommend promotion",
    "arm-a shows real superiority",
    "superior to the baseline",
])
def test_claim_language_in_an_added_report_key_is_rejected(tmp_path, claim):
    """Closing the report document denies the winner-prose channel.

    Before the closure, winner/superiority/promotion prose rode into a verified run on an
    added key: only ``result.json`` was text-scanned, and its terms were underscore-shaped
    so ordinary claim sentences were never matched.
    """
    root = build(tmp_path / "claim")
    payload = payloads()["evaluation_report.json"]
    payload["conclusion_text"] = claim
    rewrite(root, "evaluation_report.json", payload)
    with pytest.raises(Gate1Error):
        verify_run(root)


def test_report_and_result_execution_status_must_agree(tmp_path):
    """The two persisted execution statuses are one fact and must not drift."""
    root = build(tmp_path / "statusdrift")
    payload = payloads()["evaluation_report.json"]
    payload["execution_status"] = "FAILED"
    rewrite(root, "evaluation_report.json", payload)
    with pytest.raises(Gate1Error):
        verify_run(root)


def test_out_of_vocabulary_report_execution_status_is_rejected(tmp_path):
    root = build(tmp_path / "statusoov")
    payload = payloads()["evaluation_report.json"]
    payload["execution_status"] = "PROBABLY_FINE"
    rewrite(root, "evaluation_report.json", payload)
    with pytest.raises(Gate1Error):
        verify_run(root)


def test_both_real_comparison_operators_still_verify(tmp_path):
    """The closed vocabulary must keep both legitimate operators working."""
    for index, (operator, expected) in enumerate(((">=", "PASS"), ("<=", "FAIL"))):
        root = build(tmp_path / f"op{index}")
        inputs = payloads()["frozen_evaluation_inputs.json"]
        inputs["comparison"] = operator
        rewrite(root, "frozen_evaluation_inputs.json", inputs)
        report = payloads()["evaluation_report.json"]
        report["comparison"] = operator
        report["outcome"] = expected
        report["conclusion"] = (
            "the preregistered decision rule was met" if expected == "PASS"
            else "the preregistered decision rule was not met"
        )
        rewrite(root, "evaluation_report.json", _report(**report))
        result = payloads()["result.json"]
        result["outcome"] = expected
        rewrite(root, "result.json", result)
        assert verify_run(root).report["outcome"] == expected


# --- Root-J Cycle-5 repairs: frozen split integrity on the verify path (lane L03/L08) ---

def _repair_manifest_digest(root, name, new_bytes):
    """Rewrite an artifact and repair its manifest digest, so only semantic checks remain.

    Without this the outer manifest digest refuses the tamper first, which would let a
    missing semantic check pass unnoticed.
    """
    (root / name).write_bytes(new_bytes)
    manifest_path = root / ARTIFACT_MANIFEST_PATH
    manifest = json.loads(manifest_path.read_text())
    entries = manifest["entries"] if isinstance(manifest, dict) and "entries" in manifest else manifest
    for entry in entries:
        if entry.get("path") == name:
            entry["digest"] = hashlib.sha256(new_bytes).hexdigest()
    manifest_path.write_bytes(canonical_json_bytes(manifest))


def _forged_split(root, mutate):
    document = payloads()["source_split.json"]
    mutate(document)
    new_bytes = canonical_json_bytes(document)
    _repair_manifest_digest(root, "source_split.json", new_bytes)


def test_forged_relations_digest_is_rejected(tmp_path):
    """The persisted relations_digest must be recomputed, never trusted as opaque bytes."""
    root = build(tmp_path / "reldigest")
    _forged_split(root, lambda doc: doc.__setitem__("relations_digest", "0" * 64))
    with pytest.raises(Gate1Error):
        verify_run(root)


def test_injected_relation_with_stale_digest_is_rejected(tmp_path):
    """A relation injected after freezing must invalidate the split, not verify."""
    root = build(tmp_path / "relinject")

    def inject(doc):
        doc["relations"] = [{
            "left": "a", "right": "b", "relation_class": "MATCHED", "evidence_class": "MATCHED",
            "threshold": None, "review_rule": None, "declaration": None,
        }]

    _forged_split(root, inject)
    with pytest.raises(Gate1Error):
        verify_run(root)


def test_undeclared_split_member_key_is_rejected(tmp_path):
    root = build(tmp_path / "memberkeys")
    _forged_split(root, lambda doc: doc["members"][0].__setitem__("smuggled", 1))
    with pytest.raises(Gate1Error):
        verify_run(root)


def test_missing_split_member_revision_fails_closed(tmp_path):
    root = build(tmp_path / "memberrev")

    def drop(doc):
        del doc["members"][0]["revision_id"]

    _forged_split(root, drop)
    with pytest.raises(Gate1Error):
        verify_run(root)


def test_legitimate_split_still_verifies(tmp_path):
    """The closure must not break a genuine run."""
    root = build(tmp_path / "splitsok")
    assert verify_run(root).report["outcome"] in {"PASS", "FAIL", "NO_CONCLUSION"}


# --- Root-J continuation: complete artifact payload closure (J-R3) ---

_CLOSED_ARTIFACTS = (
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
)


@pytest.mark.parametrize("artifact", _CLOSED_ARTIFACTS)
def test_re_digested_artifact_with_an_undeclared_key_cannot_verify(tmp_path, artifact):
    """Every declared artifact is closed, not just the historically tested subset.

    The artifact is rewritten AND its manifest entry digest is recomputed, so the outer
    digest cannot be what refuses it: the artifact's own declared schema must.
    """
    root = build(tmp_path / artifact.replace(".", "-"))
    spec = synthetic_v1_registry().spec_for(artifact)
    if spec.encoding == "jsonl":
        rows = [json.loads(line) for line in (root / artifact).read_text().splitlines() if line.strip()]
        rows[0] = {**rows[0], "smuggled_extra_field": 1}
        rewrite(root, artifact, rows)
    else:
        document = json.loads((root / artifact).read_text())
        document["smuggled_extra_field"] = 1
        rewrite(root, artifact, document)
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.INVALID_ARTIFACT_PAYLOAD
    assert "undeclared" in caught.value.detail or "smuggled_extra_field" in caught.value.detail


def test_artifact_manifest_undeclared_key_cannot_verify(tmp_path):
    """The manifest is the trust anchor and is itself a schema-closed document."""
    root = build(tmp_path / "manifestkeys")
    manifest_path = root / ARTIFACT_MANIFEST_PATH
    manifest = json.loads(manifest_path.read_text())
    manifest["smuggled"] = 1
    manifest_path.write_bytes(canonical_json_bytes(manifest))
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.INVALID_ARTIFACT_PAYLOAD


def test_re_digested_malformed_row_shapes_fail_closed_for_every_jsonl_artifact(tmp_path):
    """Malformed row shapes must be typed refusals, per artifact, under the same attack."""
    import dataclasses  # noqa: F401  (kept local: only this test needs it)
    malformed = {
        "ranking_inputs.jsonl": {"scores": "not-an-object"},
        "ranked_outputs.jsonl": {"ranking": "not-an-array"},
        "candidate_outputs.jsonl": {"candidate_id": 7},
        "arm_outputs.jsonl": {"arm_id": 7},
        "capability_descriptors.jsonl": {"capability_id": 7},
        "unit_dispositions.jsonl": {"attempts": 5},
    }
    for artifact, patch in malformed.items():
        root = build(tmp_path / f"shape-{artifact.replace('.', '-')}")
        rows = [json.loads(line) for line in (root / artifact).read_text().splitlines() if line.strip()]
        rows[0] = {**rows[0], **patch}
        rewrite(root, artifact, rows)
        with pytest.raises(Gate1Error) as caught:
            verify_run(root)
        assert caught.value.code is ErrorCode.INVALID_ARTIFACT_PAYLOAD, (artifact, caught.value.code)


# --- Root-J continuation: bind ranking/candidate/arm identity to the declared universe ---

def test_disjoint_candidate_universe_cannot_verify(tmp_path):
    """C2-D4: a candidate universe nothing preregisters must be refused.

    The candidate authority is now the preregistered comparison contract, so replacing
    candidate_outputs alone is refused against that contract before any ranking check.
    """
    root = build(tmp_path / "disjoint")
    rewrite(root, "candidate_outputs.jsonl", [{"candidate_id": f"x{i}"} for i in range(3)])
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH
    assert "preregistered candidate universe" in caught.value.detail


def test_ranking_over_an_undeclared_arm_is_refused(tmp_path):
    root = build(tmp_path / "ghostarm")
    rows = [dict(row) for row in payloads()["ranking_inputs.jsonl"]]
    rows[0] = {"arm_id": "ghost-arm", "query_id": "q1", "scores": {"c1": 1.0, "c2": 0.0, "c3": 0.0}}
    rewrite(root, "ranking_inputs.jsonl", rows)
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH
    assert "undeclared arm" in caught.value.detail


def test_ranking_row_naming_an_undeclared_candidate_is_refused(tmp_path):
    root = build(tmp_path / "ghostcand")
    rows = [dict(row) for row in payloads()["ranked_outputs.jsonl"]]
    rows[0] = {"arm_id": "arm-a", "query_id": "q1", "ranking": ["c9", "c1", "c2"]}
    rewrite(root, "ranked_outputs.jsonl", rows)
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH


def test_envelope_arm_must_be_a_declared_arm(tmp_path):
    root = build(tmp_path / "envelope-arm")
    document = json.loads((root / "evaluation_envelope.json").read_text())
    document["arm_id"] = "ghost-arm"
    rewrite(root, "evaluation_envelope.json", document)
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH


def test_comparison_and_arm_outputs_must_agree(tmp_path):
    root = build(tmp_path / "arm-agree")
    rewrite(root, "arm_outputs.jsonl", [{"arm_id": "arm-a"}])
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH
    assert "arm_ids" in caught.value.detail


# --- Root-J continuation: arm/treatment attribution must be index-bound (D1-D1, D1-D4) ---

def test_swapped_descriptor_rows_break_treatment_attribution(tmp_path):
    """A descriptor-row swap must not certify a false arm->configuration attribution."""
    root = build(tmp_path / "swapdesc")
    rows = payloads()["capability_descriptors.jsonl"]
    rewrite(root, "capability_descriptors.jsonl", [rows[1], rows[0]])
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.TREATMENT_VALUES_MISMATCH


def test_reversed_comparison_arm_ids_are_refused(tmp_path):
    """arm_ids is index-aligned with the descriptor rows, so its order is load-bearing."""
    root = build(tmp_path / "reversed")
    document = json.loads((root / "comparison.json").read_text())
    document["arm_ids"] = list(reversed(document["arm_ids"]))
    rewrite(root, "comparison.json", document)
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH


def test_duplicate_candidate_and_capability_ids_are_refused(tmp_path):
    root = build(tmp_path / "dupids")
    candidates = payloads()["candidate_outputs.jsonl"]
    rewrite(root, "candidate_outputs.jsonl", [candidates[0], candidates[0], candidates[1]])
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH

    root = build(tmp_path / "dupdesc")
    rows = payloads()["capability_descriptors.jsonl"]
    duplicate = dict(rows[0])                                # same capability_id, distinct revision
    duplicate["capability_revision"] = "rev-other"
    duplicate["config_digest"] = rows[1]["config_digest"]     # keep the treatment axis varying
    rewrite(root, "capability_descriptors.jsonl", [rows[0], duplicate])
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH
    assert "duplicate capability_id" in caught.value.detail


# --- Root-J second continuation: preregistered query/candidate universe (J2-R2) ---

def _rewrite_comparison(root, mutate):
    document = json.loads((root / "comparison.json").read_text())
    mutate(document)
    rewrite(root, "comparison.json", document)


def test_query_universe_relabel_is_refused(tmp_path):
    """A consistent q2->q9 relabel in input and output must not redefine its own universe."""
    root = build(tmp_path / "relabel")
    rewrite(root, "ranking_inputs.jsonl", [
        {**row, "query_id": ("q9" if row["query_id"] == "q2" else row["query_id"])}
        for row in payloads()["ranking_inputs.jsonl"]
    ])
    rewrite(root, "ranked_outputs.jsonl", [
        {**row, "query_id": ("q9" if row["query_id"] == "q2" else row["query_id"])}
        for row in payloads()["ranked_outputs.jsonl"]
    ])
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH


def test_query_universe_drop_and_addition_are_refused(tmp_path):
    root = build(tmp_path / "drop")
    rewrite(root, "ranking_inputs.jsonl",
            [r for r in payloads()["ranking_inputs.jsonl"] if r["query_id"] != "q2"])
    rewrite(root, "ranked_outputs.jsonl",
            [r for r in payloads()["ranked_outputs.jsonl"] if r["query_id"] != "q2"])
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH

    root = build(tmp_path / "add")
    rewrite(root, "ranking_inputs.jsonl", list(payloads()["ranking_inputs.jsonl"]) + [
        {"arm_id": "arm-a", "query_id": "q3", "scores": {"c1": 1.0, "c2": 0.0, "c3": 0.0}}])
    rewrite(root, "ranked_outputs.jsonl", list(payloads()["ranked_outputs.jsonl"]) + [
        {"arm_id": "arm-a", "query_id": "q3", "ranking": ["c1", "c2", "c3"]}])
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH


def test_comparison_must_preregister_the_query_universe(tmp_path):
    """comparison.json is the authority; it may not omit or narrow the universe."""
    root = build(tmp_path / "noq")
    _rewrite_comparison(root, lambda doc: doc.pop("query_ids"))
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    # The closed schema refuses a missing required field first; either typed refusal is
    # acceptable, and the universe must never be silently derived instead.
    assert caught.value.code in {
        ErrorCode.INVALID_COMPARISON_QUERIES, ErrorCode.INVALID_ARTIFACT_PAYLOAD,
    }

    root = build(tmp_path / "subset")
    _rewrite_comparison(root, lambda doc: doc.__setitem__("query_ids", ["q1"]))
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH


def test_comparison_must_preregister_the_candidate_universe(tmp_path):
    root = build(tmp_path / "nocand")
    _rewrite_comparison(root, lambda doc: doc.pop("candidate_ids"))
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code in {
        ErrorCode.INVALID_COMPARISON_CANDIDATES, ErrorCode.INVALID_ARTIFACT_PAYLOAD,
    }


def test_consistent_candidate_relabel_is_refused(tmp_path):
    """The isomorphic candidate attack must be closed by the same preregistration rule."""
    root = build(tmp_path / "candrelabel")
    mapping = {"c1": "x1", "c2": "x2", "c3": "x3"}
    rewrite(root, "candidate_outputs.jsonl",
            [{"candidate_id": mapping[r["candidate_id"]]} for r in payloads()["candidate_outputs.jsonl"]])
    rewrite(root, "ranking_inputs.jsonl", [
        {**row, "scores": {mapping[c]: v for c, v in row["scores"].items()}}
        for row in payloads()["ranking_inputs.jsonl"]
    ])
    new_rows = [
        {**row, "ranking": [mapping[c] for c in row["ranking"]]}
        for row in payloads()["ranked_outputs.jsonl"]
    ]
    rewrite(root, "ranked_outputs.jsonl", new_rows)
    envelope = json.loads((root / "evaluation_envelope.json").read_text())
    envelope["ranking_artifact_digest"] = sha256_hex(new_rows)
    rewrite(root, "evaluation_envelope.json", envelope)
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH
    assert "preregistered candidate universe" in caught.value.detail


def test_envelope_query_refs_must_match_the_preregistered_universe(tmp_path):
    root = build(tmp_path / "envq")
    envelope = json.loads((root / "evaluation_envelope.json").read_text())
    envelope["query_refs"] = [{"query_id": "q9"}]
    rewrite(root, "evaluation_envelope.json", envelope)
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    # A foreign query resolves to neither the closed run nor the preregistered universe;
    # either typed refusal closes it.
    assert caught.value.code in {
        ErrorCode.RECOMPUTATION_MISMATCH, ErrorCode.INVALID_TYPED_REFERENCE,
    }

    # A matching declaration is legitimate and must still verify.
    root = build(tmp_path / "envq-ok")
    envelope = json.loads((root / "evaluation_envelope.json").read_text())
    envelope["query_refs"] = [{"query_id": "q1"}, {"query_id": "q2"}]
    rewrite(root, "evaluation_envelope.json", envelope)
    assert verify_run(root).report["outcome"] in {"PASS", "FAIL", "NO_CONCLUSION"}


# --- Root-J second continuation: evaluation-envelope claim class + reference closure ---

def _rewrite_envelope(root, **fields):
    document = json.loads((root / "evaluation_envelope.json").read_text())
    document.update(fields)
    rewrite(root, "evaluation_envelope.json", document)


@pytest.mark.parametrize("status", ["SUCCESS", "PARTIAL", "FAILED", "ESCALATED"])
def test_synthetic_envelope_cannot_assert_a_real_provider_invocation(tmp_path, status):
    """J2-R1: those four statuses all describe an actual provider invocation.

    Under a synthetic claim class they are fabricated observations, not statuses, so they
    must fail closed rather than let a synthetic run structurally assert real execution.
    """
    root = build(tmp_path / f"prov-{status}")
    _rewrite_envelope(root, provider_status=status)
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.SYNTHETIC_RESOLUTION_FORBIDDEN


def test_synthetic_envelope_allows_the_fail_closed_provider_status(tmp_path):
    """UNSUPPORTED asserts no invocation, so it stays legal and is not faked."""
    root = build(tmp_path / "prov-unsupported")
    _rewrite_envelope(root, provider_status="UNSUPPORTED")
    assert verify_run(root).report["outcome"] in {"PASS", "FAIL", "NO_CONCLUSION"}


@pytest.mark.parametrize("field,tag,value", [
    ("gold_label_refs", "artifact_id", "ghost"),
    ("judgment_refs", "artifact_id", "ghost"),
    ("reviewer_refs", "artifact_id", "ghost"),
    ("adjudication_refs", "artifact_id", "ghost"),
    ("capability_ref", "capability_id", "ghost"),
    ("coverage_refs", "unit_id", "ghost"),
    ("failure_refs", "unit_id", "ghost"),
    ("source_refs", "source_occurrence_id", "ghost"),
    ("revision_refs", "source_revision_id", "ghost"),
])
def test_foreign_or_dangling_envelope_reference_is_refused(tmp_path, field, tag, value):
    """J2-R1: a typed ref may exist only if this closed run declares the identity."""
    root = build(tmp_path / f"ref-{field}")
    ref = {tag: value}
    _rewrite_envelope(root, **{field: [ref] if field not in {"capability_ref"} else ref})
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code in {
        ErrorCode.INVALID_TYPED_REFERENCE, ErrorCode.INVALID_ARTIFACT_PAYLOAD,
    }


@pytest.mark.parametrize("field,tag,value", [
    ("gold_label_refs", "artifact_id", "frozen_evaluation_inputs"),
    ("judgment_refs", "artifact_id", "frozen_evaluation_inputs"),
    ("reviewer_refs", "artifact_id", "frozen_evaluation_inputs"),
    ("adjudication_refs", "artifact_id", "frozen_evaluation_inputs"),
    ("capability_ref", "capability_id", "cap-arm-a"),
    ("report_artifact_ref", "report_artifact_id", "evaluation_report"),
    ("evaluation_input_refs", "artifact_id", "frozen_evaluation_inputs"),
    ("coverage_refs", "unit_id", "u1"),
    ("failure_refs", "unit_id", "u1"),
])
def test_legitimate_synthetic_evaluation_reference_still_verifies(tmp_path, field, tag, value):
    """The closure must not remove valid downstream synthetic evaluation."""
    root = build(tmp_path / f"ok-{field}")
    ref = {tag: value}
    scalar = field in {"capability_ref", "report_artifact_ref"}
    _rewrite_envelope(root, **{field: ref if scalar else [ref]})
    assert verify_run(root).report["outcome"] in {"PASS", "FAIL", "NO_CONCLUSION"}


def test_legitimate_full_envelope_query_refs_still_verify(tmp_path):
    """query_refs declares the whole query universe, so a complete declaration is legal."""
    root = build(tmp_path / "ok-query-refs")
    _rewrite_envelope(root, query_refs=[{"query_id": "q1"}, {"query_id": "q2"}])
    assert verify_run(root).report["outcome"] in {"PASS", "FAIL", "NO_CONCLUSION"}


def test_envelope_reference_with_the_wrong_tag_is_refused(tmp_path):
    root = build(tmp_path / "wrongtag")
    _rewrite_envelope(root, capability_ref={"artifact_id": "ranked_outputs"})
    with pytest.raises(Gate1Error):
        verify_run(root)


# --- Second-continuation falsification E1: omitted ref fields + field-specific authority ---

@pytest.mark.parametrize("field,tag,value", [
    ("invocation_refs", "invocation_id", "gemini-real-invocation-1"),
    ("policy_decision_refs", "policy_decision_id", "egress-approved-2026"),
    ("resource_observation_refs", "evaluation_input_id", "real-gpu-telemetry"),
])
def test_real_world_invocation_and_resource_refs_are_refused(tmp_path, field, tag, value):
    """E1-D1: these typed-ref fields were omitted from the closure table entirely.

    A synthetic run declares no real invocation, policy decision or resource
    observation, so any such reference is a fabricated real-world identity.
    """
    root = build(tmp_path / f"e1-{field}")
    _rewrite_envelope(root, **{field: [{tag: value}]})
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.INVALID_TYPED_REFERENCE


@pytest.mark.parametrize("field,tag,value", [
    ("ranking_artifact_ref", "artifact_id", "evaluation_report"),
    ("evaluation_input_refs", "artifact_id", "evaluation_report"),
    ("gold_label_refs", "artifact_id", "comparison"),
    ("report_artifact_ref", "report_artifact_id", "comparison"),
    ("judgment_refs", "artifact_id", "comparison"),
    ("reviewer_refs", "artifact_id", "evaluation_report"),
])
def test_artifact_ref_must_name_the_specific_declared_artifact(tmp_path, field, tag, value):
    """E1-D2: a global artifact set let a ref point at the wrong artifact entirely."""
    root = build(tmp_path / f"e1-{field}-{value}")
    ref = {tag: value}
    scalar = field in {"ranking_artifact_ref", "report_artifact_ref"}
    _rewrite_envelope(root, **{field: ref if scalar else [ref]})
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.INVALID_TYPED_REFERENCE


@pytest.mark.parametrize("field,tag,value", [
    ("ranking_artifact_ref", "artifact_id", "ranked_outputs"),
    ("evaluation_input_refs", "artifact_id", "frozen_evaluation_inputs"),
    ("gold_label_refs", "artifact_id", "frozen_evaluation_inputs"),
    ("report_artifact_ref", "report_artifact_id", "evaluation_report"),
])
def test_correctly_targeted_artifact_ref_still_verifies(tmp_path, field, tag, value):
    root = build(tmp_path / f"e1ok-{field}")
    ref = {tag: value}
    scalar = field in {"ranking_artifact_ref", "report_artifact_ref"}
    _rewrite_envelope(root, **{field: ref if scalar else [ref]})
    assert verify_run(root).report["outcome"] in {"PASS", "FAIL", "NO_CONCLUSION"}


# --- Second-continuation falsification E2: exact candidate coverage + query_ref cardinality ---

def _omit_candidate(root, candidate, rows=None):
    """Drop one candidate from ranking inputs and outputs, repairing the envelope digest."""
    inputs = [dict(row) for row in payloads()["ranking_inputs.jsonl"]]
    outputs = [dict(row) for row in payloads()["ranked_outputs.jsonl"]]
    for row in inputs:
        if rows is None or row["query_id"] in rows:
            row["scores"] = {k: v for k, v in row["scores"].items() if k != candidate}
    for row in outputs:
        if rows is None or row["query_id"] in rows:
            row["ranking"] = [c for c in row["ranking"] if c != candidate]
    rewrite(root, "ranking_inputs.jsonl", inputs)
    rewrite(root, "ranked_outputs.jsonl", outputs)
    envelope = json.loads((root / "evaluation_envelope.json").read_text())
    envelope["ranking_artifact_digest"] = sha256_hex(outputs)
    rewrite(root, "evaluation_envelope.json", envelope)


def test_candidate_omitted_from_every_ranking_is_refused(tmp_path):
    """E2-1: subset coverage let a shortened ranking flip the outcome and still verify."""
    root = build(tmp_path / "omit-all")
    _omit_candidate(root, "c3")
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH


def test_candidate_omitted_from_one_row_is_refused(tmp_path):
    root = build(tmp_path / "omit-one")
    _omit_candidate(root, "c3", rows={"q1"})
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH


def test_ranking_input_cannot_introduce_an_unknown_candidate(tmp_path):
    root = build(tmp_path / "extra-cand")
    inputs = [dict(row) for row in payloads()["ranking_inputs.jsonl"]]
    inputs[0]["scores"] = {**inputs[0]["scores"], "c9": 1.0}
    rewrite(root, "ranking_inputs.jsonl", inputs)
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH


def test_envelope_query_refs_reject_a_duplicate(tmp_path):
    """E2-2: exact cardinality, matching comparison.query_ids' own duplicate refusal."""
    root = build(tmp_path / "dup-qrefs")
    _rewrite_envelope(root, query_refs=[{"query_id": "q1"}, {"query_id": "q1"}, {"query_id": "q2"}])
    with pytest.raises(Gate1Error) as caught:
        verify_run(root)
    assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH
