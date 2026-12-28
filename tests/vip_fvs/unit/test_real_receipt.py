import hashlib
from pathlib import Path

import pytest

from tests.vip_fvs.unit.test_human_decision import bundle, decision_args
from vip_fvs.human_decision import create_human_decision, save_human_decision
from vip_fvs.real_receipt import (
    SCHEMA_V1,
    SCHEMA_V2,
    RealReceipt,
    build_decision_receipt,
    load_real_receipt,
    receipt_digest,
    save_real_receipt,
)
from vip_fvs.source_snapshot import SourceSnapshotError, SourceSnapshotStore


def _valid_artifacts():
    return {"review_bundle_ref": "bundle:a", "review_bundle_digest": "e" * 64,
            "review_bundle_dependency_digest": "f" * 64, "probe_ref": "probe:a",
            "probe_digest": "b" * 64}


def _valid_v1_source():
    return {
        "source_revision_id": "revision:a",
        "source_sha256": "a" * 64,
        "source_byte_count": 1,
        "selected_stream_index": 0,
        "timebase": {"num": 1, "den": 1000},
        "probe_artifact_ref": "probe:a",
        "probe_digest": "b" * 64,
    }


def _valid_v1_record(**overrides):
    record = {
        "schema": SCHEMA_V1,
        "receipt_id": "receipt:a",
        "run_id": "a",
        "attempt_id": "a",
        "status": "AWAITING_EDITORIAL_DECISION",
        "scope": "REAL_LOCAL_ONLY",
        "source": _valid_v1_source(),
        "authorization": {
            "discovery_policy_ref": "policy:discover",
            "refinement_policy_ref": "policy:refine",
            "policy_digest": "c" * 64,
            "scope_digest": "d" * 64,
        },
        "artifacts": _valid_artifacts(),
        "decision": None,
        "plan": None,
        "export_eligible": False,
        "network_allowed": False,
        "model_download_allowed": False,
        "NOT_OBSERVED": ["rendering or export"],
        "refusal": None,
    }
    record.update(overrides)
    return record


def _valid_v2_record(tmp_path: Path, **overrides):
    tmp_path.mkdir(parents=True, exist_ok=True)
    source_path = (tmp_path / "synthetic.bin").resolve()
    payload = b"synthetic-real-receipt-v2-bytes"
    source_path.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    store_root = (tmp_path / "snapshot-store").resolve()
    store = SourceSnapshotStore(store_root, max_source_bytes=1024, max_store_bytes=64 * 1024)
    snapshot = store.capture(
        source_path,
        expected_sha256=digest,
        authorization_id="auth:v2",
        source_revision_id="revision:v2",
    )
    source = {
        "source_revision_id": "revision:v2",
        "source_sha256": digest,
        "source_byte_count": len(payload),
        "selected_stream_index": 0,
        "timebase": {"num": 1, "den": 1000},
        "probe_artifact_ref": "probe:v2",
        "probe_digest": "b" * 64,
        "source_locator": str(source_path),
        "snapshot": snapshot.as_evidence(),
    }
    return _valid_v1_record(schema=SCHEMA_V2, source=source, **overrides)


def _valid_decision():
    return {
        "decision_ref": "decision:a",
        "decision_digest": "1" * 64,
        "decision_class": "ACCEPT",
        "disposition": "editorial_accept",
    }


def _valid_plan():
    return {
        "plan_ref": "plan:a",
        "plan_digest": "2" * 64,
        "mapping_digest": "3" * 64,
        "placement_digest": "4" * 64,
    }


def _valid_refusal():
    return {"reason_code": "POLICY_REFUSED", "message": "synthetic refusal"}


def test_real_receipt_is_sealed_and_explicitly_non_production(tmp_path: Path):
    source = {
        "source_revision_id": "revision:a", "source_sha256": "a" * 64,
        "source_byte_count": 1, "selected_stream_index": 0,
        "timebase": {"num": 1, "den": 1000},
        "probe_artifact_ref": "probe:a", "probe_digest": "b" * 64,
    }
    record = {
        "schema": "vip_fvs.real_receipt.v1", "receipt_id": "receipt:a", "run_id": "a",
        "attempt_id": "a", "status": "AWAITING_EDITORIAL_DECISION", "scope": "REAL_LOCAL_ONLY",
        "source": source, "authorization": {"discovery_policy_ref": "policy:discover",
        "refinement_policy_ref": "policy:refine", "policy_digest": "c" * 64, "scope_digest": "d" * 64},
        "artifacts": _valid_artifacts(), "decision": None, "plan": None, "export_eligible": False,
        "network_allowed": False, "model_download_allowed": False,
        "NOT_OBSERVED": ["rendering or export"], "refusal": None,
    }
    receipt = RealReceipt.create(record)
    path = save_real_receipt(receipt, tmp_path / "receipt.json")
    assert load_real_receipt(path).record_digest == receipt.record_digest
    tampered = path.read_text().replace("REAL_LOCAL_ONLY", "SYNTHETIC")
    path.write_text(tampered)
    with pytest.raises(ValueError):
        load_real_receipt(path)


def test_resume_receipt_records_accept_without_gate3_fields(tmp_path: Path):
    sealed = bundle(tmp_path)
    bundle_path = tmp_path / "bundle.json"
    from vip_fvs.review_bundle import save_review_bundle
    save_review_bundle(sealed, bundle_path)
    decision = create_human_decision(bundle=sealed, **decision_args(sealed))
    decision_path = tmp_path / "decision.json"
    save_human_decision(decision, decision_path)
    receipt = build_decision_receipt(bundle=sealed, decision=decision, run_id="r", attempt_id="a",
                                     bundle_path=bundle_path, decision_path=decision_path)
    assert receipt.record["status"] == "PLAN_BUILT"
    assert "gate3_receipt" not in receipt.record
    assert receipt.record["export_eligible"] is False


@pytest.mark.parametrize("field", ["gate3_receipt", "synthetic", "render", "technical_qc"])
def test_real_receipt_rejects_non_real_claims(field):
    source = {
        "source_revision_id": "revision:a", "source_sha256": "a" * 64,
        "source_byte_count": 1, "selected_stream_index": 0,
        "timebase": {"num": 1, "den": 1000},
        "probe_artifact_ref": "probe:a", "probe_digest": "b" * 64,
    }
    record = {
        "schema": "vip_fvs.real_receipt.v1", "receipt_id": "receipt:a", "run_id": "a",
        "attempt_id": "a", "status": "AWAITING_EDITORIAL_DECISION", "scope": "REAL_LOCAL_ONLY",
        "source": source, "authorization": {"discovery_policy_ref": "policy:discover",
        "refinement_policy_ref": "policy:refine", "policy_digest": "c" * 64, "scope_digest": "d" * 64},
        "artifacts": {**_valid_artifacts(), field: {"status": "PASS"}}, "decision": None, "plan": None,
        "export_eligible": False, "network_allowed": False, "model_download_allowed": False,
        "NOT_OBSERVED": ["rendering or export"], "refusal": None,
    }
    with pytest.raises(ValueError, match="non-REAL|unknown"):
        RealReceipt.create(record)


def test_real_receipt_schema_closes_nested_envelopes_and_requires_authority():
    import json
    from gate3.schema_subset import validate

    schema = json.loads(Path("schemas/vip_fvs/real_receipt.v1.json").read_text())
    source = {"source_revision_id": "revision:a", "source_sha256": "a" * 64,
              "source_byte_count": 1, "selected_stream_index": 0,
              "timebase": {"num": 1, "den": 1000}, "probe_artifact_ref": "probe:a",
              "probe_digest": "b" * 64}
    record = {"schema": "vip_fvs.real_receipt.v1", "receipt_id": "receipt:a", "run_id": "a",
              "attempt_id": "a", "status": "AWAITING_EDITORIAL_DECISION", "scope": "REAL_LOCAL_ONLY",
              "source": source, "authorization": {"discovery_policy_ref": "policy:discover",
              "refinement_policy_ref": "policy:refine", "policy_digest": "c" * 64, "scope_digest": "d" * 64},
              "artifacts": _valid_artifacts(), "decision": None, "plan": None,
              "export_eligible": False, "network_allowed": False, "model_download_allowed": False,
              "NOT_OBSERVED": ["rendering"], "refusal": None}
    record = RealReceipt.create(record).to_record()
    assert validate(record, schema) == []
    bad = json.loads(json.dumps(record)); bad["authorization"].pop("scope_digest")
    assert validate(bad, schema)
    bad = json.loads(json.dumps(record)); bad["artifacts"]["nested_unknown"] = {"status": "PASS"}
    assert validate(bad, schema)


def test_sealed_real_receipt_record_validates_against_checked_in_schema():
    import json
    from gate3.schema_subset import validate

    source = {"source_revision_id": "revision:a", "source_sha256": "a" * 64,
              "source_byte_count": 1, "selected_stream_index": 0,
              "timebase": {"num": 1, "den": 1000}, "probe_artifact_ref": "probe:a",
              "probe_digest": "b" * 64}
    receipt = RealReceipt.create({
        "schema": "vip_fvs.real_receipt.v1", "receipt_id": "receipt:a", "run_id": "a",
        "attempt_id": "a", "status": "AWAITING_EDITORIAL_DECISION", "scope": "REAL_LOCAL_ONLY",
        "source": source, "authorization": {"discovery_policy_ref": "policy:discover",
        "refinement_policy_ref": "policy:refine", "policy_digest": "c" * 64, "scope_digest": "d" * 64},
        "artifacts": _valid_artifacts(), "decision": None, "plan": None,
        "export_eligible": False, "network_allowed": False, "model_download_allowed": False,
        "NOT_OBSERVED": ["rendering"], "refusal": None,
    })
    schema = json.loads(Path("schemas/vip_fvs/real_receipt.v1.json").read_text())
    assert validate(receipt.to_record(), schema) == []


@pytest.mark.parametrize(
    "status",
    [
        "PREPARED",
        "AWAITING_EDITORIAL_DECISION",
        "DECISION_RECORDED",
        "PLAN_BUILT",
        "REJECTED",
        "MODIFICATION_REQUESTED",
        "REFUSED",
    ],
)
def test_real_receipt_accepts_all_valid_statuses_and_empty_artifacts(status: str):
    receipt = RealReceipt.create(_valid_v1_record(status=status, artifacts={}))
    assert receipt.record["status"] == status
    assert receipt.record["artifacts"] == {}


@pytest.mark.parametrize(
    ("overrides", "expected_message"),
    [
        ({"schema": "vip_fvs.real_receipt.v3"}, "unexpected real receipt schema"),
        ({"receipt_id": "   "}, "receipt_id must be a non-empty string"),
        ({"run_id": ""}, "run_id must be a non-empty string"),
        ({"attempt_id": None}, "attempt_id must be a non-empty string"),
        ({"scope": "SYNTHETIC"}, "real receipt scope required"),
        ({"status": "UNKNOWN"}, "invalid real receipt status"),
        ({"export_eligible": True}, "real receipt must remain non-production and local-only"),
        ({"network_allowed": 0}, "real receipt must remain non-production and local-only"),
        ({"model_download_allowed": None}, "real receipt must remain non-production and local-only"),
        ({"NOT_OBSERVED": []}, "NOT_OBSERVED must be explicit"),
        ({"NOT_OBSERVED": "rendering"}, "NOT_OBSERVED must be explicit"),
        ({"source": "not-an-object"}, "source must be an object"),
        ({"authorization": []}, "authorization must be an object"),
        ({"artifacts": "not-an-object"}, "artifacts must be an object"),
    ],
)
def test_real_receipt_top_level_and_envelope_validation(overrides: dict, expected_message: str):
    with pytest.raises(ValueError, match=expected_message):
        RealReceipt.create(_valid_v1_record(**overrides))


def test_real_receipt_rejects_missing_or_extra_top_level_fields():
    missing = _valid_v1_record()
    missing.pop("refusal")
    with pytest.raises(ValueError, match="real receipt fields mismatch"):
        RealReceipt.create(missing)

    extra = _valid_v1_record(extra_field="x")
    with pytest.raises(ValueError, match="real receipt fields mismatch"):
        RealReceipt.create(extra)


@pytest.mark.parametrize("bad_value", [True, False, -1, "0", 1.5, None])
@pytest.mark.parametrize("field", ["source_byte_count", "selected_stream_index"])
def test_real_receipt_rejects_bool_and_invalid_non_negative_source_ints(field: str, bad_value):
    record = _valid_v1_record()
    record["source"][field] = bad_value
    with pytest.raises(ValueError, match=f"source\\.{field} must be a non-negative integer"):
        RealReceipt.create(record)


@pytest.mark.parametrize("bad_value", [True, False, 0, -1, "1", 1.5, None])
@pytest.mark.parametrize("field", ["num", "den"])
def test_real_receipt_rejects_bool_and_invalid_positive_timebase_ints(field: str, bad_value):
    record = _valid_v1_record()
    record["source"]["timebase"][field] = bad_value
    with pytest.raises(ValueError, match=f"source\\.timebase\\.{field} must be a positive integer"):
        RealReceipt.create(record)


def test_real_receipt_v2_accepts_verified_snapshot_and_rejects_identity_mismatch(tmp_path: Path):
    valid = _valid_v2_record(tmp_path)
    receipt = RealReceipt.create(valid)
    assert receipt.record["schema"] == SCHEMA_V2

    bad_locator = _valid_v2_record(tmp_path / "loc")
    bad_locator["source"]["source_locator"] = str((tmp_path / "other.bin").resolve())
    with pytest.raises(ValueError, match="receipt snapshot identity does not match source"):
        RealReceipt.create(bad_locator)

    bad_sha = _valid_v2_record(tmp_path / "sha")
    bad_sha["source"]["source_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="receipt snapshot identity does not match source"):
        RealReceipt.create(bad_sha)

    bad_size = _valid_v2_record(tmp_path / "size")
    bad_size["source"]["source_byte_count"] += 1
    with pytest.raises(ValueError, match="receipt snapshot identity does not match source"):
        RealReceipt.create(bad_size)

    bad_snapshot = _valid_v2_record(tmp_path / "snap")
    bad_snapshot["source"]["snapshot"] = {"invalid": True}
    with pytest.raises(SourceSnapshotError, match="SNAPSHOT_EVIDENCE_FIELDS_INVALID"):
        RealReceipt.create(bad_snapshot)


@pytest.mark.parametrize(
    ("decision", "plan", "refusal"),
    [
        (None, None, None),
        (_valid_decision(), None, None),
        ({**_valid_decision(), "decision_class": "REJECT"}, None, None),
        ({**_valid_decision(), "decision_class": "MODIFY"}, None, None),
        (_valid_decision(), _valid_plan(), None),
        (None, None, _valid_refusal()),
        (_valid_decision(), _valid_plan(), _valid_refusal()),
    ],
)
def test_real_receipt_accepts_valid_optional_section_combinations(decision, plan, refusal):
    receipt = RealReceipt.create(_valid_v1_record(decision=decision, plan=plan, refusal=refusal))
    assert receipt.record["decision"] == decision
    assert receipt.record["plan"] == plan
    assert receipt.record["refusal"] == refusal


@pytest.mark.parametrize(
    ("overrides", "expected_message"),
    [
        ({"decision": {**_valid_decision(), "decision_class": "APPROVE"}}, "decision.decision_class is invalid"),
        ({"decision": {**_valid_decision(), "decision_ref": ""}}, "decision.decision_ref must be a non-empty string"),
        ({"decision": {**_valid_decision(), "decision_digest": "bad"}}, "decision.decision_digest must be a SHA-256 digest"),
        ({"decision": {**_valid_decision(), "disposition": " "}}, "decision.disposition must be a non-empty string"),
        ({"plan": {**_valid_plan(), "plan_ref": ""}}, "plan.plan_ref must be a non-empty string"),
        ({"plan": {**_valid_plan(), "mapping_digest": "bad"}}, "plan.mapping_digest must be a SHA-256 digest"),
        ({"refusal": {"reason_code": "X"}}, "refusal keys mismatch"),
    ],
)
def test_real_receipt_rejects_invalid_optional_sections(overrides: dict, expected_message: str):
    with pytest.raises(ValueError, match=expected_message):
        RealReceipt.create(_valid_v1_record(**overrides))


@pytest.mark.parametrize(
    ("overrides", "expected_path"),
    [
        ({"NOT_OBSERVED": [{"render": True}]}, r"receipt\.NOT_OBSERVED\[0\] contains non-REAL claim"),
        ({"NOT_OBSERVED": ["ok", [{"qc": 1}]]}, r"receipt\.NOT_OBSERVED\[1\]\[0\] contains non-REAL claim"),
        (
            {"refusal": {"reason_code": "R", "message": {"nested": [{"export": True}]}}},
            r"receipt\.refusal\.message\.nested\[0\] contains non-REAL claim",
        ),
        (
            {"refusal": {"reason_code": "R", "message": {"production_eligible": False}}},
            r"receipt\.refusal\.message contains non-REAL claim",
        ),
    ],
)
def test_real_receipt_formats_nested_list_and_mapping_forbidden_claim_paths(overrides: dict, expected_path: str):
    with pytest.raises(ValueError, match=expected_path):
        RealReceipt.create(_valid_v1_record(**overrides))


def test_real_receipt_canonical_digest_is_key_order_independent_and_save_is_idempotent(tmp_path: Path):
    first = _valid_v1_record(decision=_valid_decision(), plan=_valid_plan())
    reversed_record = dict(reversed(list(first.items())))
    reversed_record["source"] = dict(reversed(list(first["source"].items())))
    reversed_record["authorization"] = dict(reversed(list(first["authorization"].items())))
    reversed_record["artifacts"] = dict(reversed(list(first["artifacts"].items())))

    r1 = RealReceipt.create(first)
    r2 = RealReceipt.create(reversed_record)
    assert r1.record_digest == r2.record_digest == receipt_digest(first)

    target = tmp_path / "sealed.json"
    assert save_real_receipt(r1, target) == target
    assert save_real_receipt(r2, target) == target

    different = RealReceipt.create(_valid_v1_record(receipt_id="receipt:other"))
    with pytest.raises(ValueError, match="sealed real receipt differs"):
        save_real_receipt(different, target)

    with pytest.raises(TypeError, match="receipt must be RealReceipt"):
        save_real_receipt(first, target)  # type: ignore[arg-type]


def test_real_receipt_preserves_exact_validation_and_exception_order():
    # Non-mapping record fails with TypeError during dict(record) before field checks.
    with pytest.raises(TypeError):
        RealReceipt.create(None)  # type: ignore[arg-type]

    # Unhashable schema fails with TypeError before _id checks.
    bad_schema = _valid_v1_record(schema=[], receipt_id="")
    with pytest.raises(TypeError):
        RealReceipt.create(bad_schema)

    # _closed_mapping on artifacts runs before source field-level checks.
    envelope_before_source = _valid_v1_record(artifacts="not-a-mapping")
    envelope_before_source["source"]["source_byte_count"] = -1
    with pytest.raises(ValueError, match="artifacts must be an object"):
        RealReceipt.create(envelope_before_source)

    # authorization fields are validated before source.probe_digest.
    auth_before_probe = _valid_v1_record()
    auth_before_probe["authorization"]["policy_digest"] = "bad"
    auth_before_probe["source"]["probe_digest"] = "bad"
    with pytest.raises(ValueError, match="authorization.policy_digest must be a SHA-256 digest"):
        RealReceipt.create(auth_before_probe)

    # source.probe_digest is validated after authorization fields and before artifacts fields.
    probe_before_artifacts = _valid_v1_record()
    probe_before_artifacts["source"]["probe_digest"] = "bad"
    probe_before_artifacts["artifacts"]["review_bundle_ref"] = ""
    with pytest.raises(ValueError, match="source.probe_digest must be a SHA-256 digest"):
        RealReceipt.create(probe_before_artifacts)

    # Optional sections are validated before forbidden-claim recursion.
    optional_before_forbidden = _valid_v1_record(
        decision={**_valid_decision(), "decision_class": []},
        NOT_OBSERVED=[{"render": True}],
    )
    with pytest.raises(TypeError):
        RealReceipt.create(optional_before_forbidden)

    # artifacts optional digests accept None and reject malformed non-None strings.
    nullable_artifacts = _valid_v1_record(
        artifacts={
            "review_bundle_ref": "bundle:a",
            "review_bundle_digest": None,
            "review_bundle_dependency_digest": None,
        }
    )
    assert RealReceipt.create(nullable_artifacts).record["artifacts"]["review_bundle_digest"] is None

    bad_artifact_digest = _valid_v1_record(
        artifacts={"review_bundle_digest": "not-a-sha256"}
    )
    with pytest.raises(ValueError, match="artifacts.review_bundle_digest must be a SHA-256 digest"):
        RealReceipt.create(bad_artifact_digest)


@pytest.mark.parametrize(
    ("mutator", "expected_message"),
    [
        (lambda r: r["source"].pop("probe_digest"), "source keys mismatch"),
        (lambda r: r["source"].__setitem__("extra", "x"), "source keys mismatch"),
        (lambda r: r["source"].__setitem__("source_locator", "/tmp/a.bin"), "source keys mismatch"),
        (lambda r: r["source"]["timebase"].pop("den"), "source.timebase keys mismatch"),
        (lambda r: r["source"]["timebase"].__setitem__("extra", 1), "source.timebase keys mismatch"),
        (lambda r: r["source"].__setitem__("timebase", "1/1000"), "source.timebase must be an object"),
        (lambda r: r["authorization"].pop("scope_digest"), "authorization keys mismatch"),
        (lambda r: r["authorization"].__setitem__("extra", "x"), "authorization keys mismatch"),
        (lambda r: r["artifacts"].__setitem__("unknown_artifact", "x"), "artifacts contains unknown fields"),
        (
            lambda r: r.__setitem__("decision", {k: v for k, v in _valid_decision().items() if k != "disposition"}),
            "decision keys mismatch",
        ),
        (lambda r: r.__setitem__("decision", {**_valid_decision(), "extra": "x"}), "decision keys mismatch"),
        (lambda r: r.__setitem__("decision", "not-an-object"), "decision must be an object"),
        (
            lambda r: r.__setitem__("plan", {k: v for k, v in _valid_plan().items() if k != "placement_digest"}),
            "plan keys mismatch",
        ),
        (lambda r: r.__setitem__("plan", {**_valid_plan(), "extra": "x"}), "plan keys mismatch"),
        (lambda r: r.__setitem__("plan", "not-an-object"), "plan must be an object"),
        (lambda r: r.__setitem__("refusal", {**_valid_refusal(), "extra": "x"}), "refusal keys mismatch"),
        (lambda r: r.__setitem__("refusal", "not-an-object"), "refusal must be an object"),
    ],
)
def test_real_receipt_closed_fields_reject_missing_extra_and_non_objects(mutator, expected_message: str):
    record = _valid_v1_record()
    mutator(record)
    with pytest.raises(ValueError, match=expected_message):
        RealReceipt.create(record)


def test_real_receipt_v2_closed_source_fields(tmp_path: Path):
    missing_snapshot = _valid_v2_record(tmp_path / "missing")
    missing_snapshot["source"].pop("snapshot")
    with pytest.raises(ValueError, match="source keys mismatch"):
        RealReceipt.create(missing_snapshot)

    extra_source_field = _valid_v2_record(tmp_path / "extra")
    extra_source_field["source"]["unexpected"] = "x"
    with pytest.raises(ValueError, match="source keys mismatch"):
        RealReceipt.create(extra_source_field)


@pytest.mark.parametrize(
    ("overrides", "drop_key", "expected_message"),
    [
        # Top-level closed field check runs before schema lookup (even if schema is unhashable).
        ({"schema": []}, "refusal", "real receipt fields mismatch"),
        # Schema check runs before _id checks.
        ({"schema": "vip_fvs.real_receipt.v99", "receipt_id": ""}, None, "unexpected real receipt schema"),
        # _id checks run in field order before scope/status policy checks.
        ({"receipt_id": "", "scope": "SYNTHETIC"}, None, "receipt_id must be a non-empty string"),
        ({"scope": "   ", "status": "UNKNOWN"}, None, "scope must be a non-empty string"),
        ({"status": "", "export_eligible": True}, None, "status must be a non-empty string"),
        # scope policy runs before status policy.
        ({"scope": "SYNTHETIC", "status": "UNKNOWN"}, None, "real receipt scope required"),
        # status policy runs before non-production flag checks.
        ({"status": "UNKNOWN", "export_eligible": True}, None, "invalid real receipt status"),
        # non-production flag checks run before NOT_OBSERVED check.
        ({"export_eligible": True, "NOT_OBSERVED": []}, None, "real receipt must remain non-production and local-only"),
        # NOT_OBSERVED check runs before closed-envelope checks.
        ({"NOT_OBSERVED": [], "source": "bad"}, None, "NOT_OBSERVED must be explicit"),
        # Closed envelopes run in order: source -> authorization -> artifacts.
        ({"source": "bad", "authorization": "bad", "artifacts": "bad"}, None, "source must be an object"),
        ({"authorization": "bad", "artifacts": "bad"}, None, "authorization must be an object"),
    ],
)
def test_real_receipt_top_level_and_envelope_failure_precedence(
    overrides: dict, drop_key: str | None, expected_message: str
):
    record = _valid_v1_record(**overrides)
    if drop_key is not None:
        record.pop(drop_key)
    with pytest.raises(ValueError, match=expected_message):
        RealReceipt.create(record)


def test_real_receipt_immutable_provenance_and_sealed_tamper_rejection(tmp_path: Path):
    source_input = _valid_v1_record()
    receipt = RealReceipt.create(source_input)
    original_digest = receipt.record_digest

    # RealReceipt dataclass is frozen.
    with pytest.raises(AttributeError):
        receipt.record = {}  # type: ignore[misc]
    with pytest.raises(AttributeError):
        receipt.record_digest = "0" * 64  # type: ignore[misc]

    # Mutating caller's top-level dict or to_record() output does not alter sealed provenance.
    source_input["receipt_id"] = "receipt:mutated"
    exported = receipt.to_record()
    exported["receipt_id"] = "receipt:exported-mutated"
    exported["record_digest"] = "0" * 64
    assert receipt.record["receipt_id"] == "receipt:a"
    assert receipt.record_digest == original_digest

    # Sealed file resists conflicting overwrite and keeps original bytes intact.
    target = tmp_path / "immutable.json"
    save_real_receipt(receipt, target)
    original_bytes = target.read_bytes()
    conflicting = RealReceipt.create(_valid_v1_record(receipt_id="receipt:conflict"))
    with pytest.raises(ValueError, match="sealed real receipt differs"):
        save_real_receipt(conflicting, target)
    assert target.read_bytes() == original_bytes

    # Non-canonical framing (missing trailing newline) is rejected.
    no_newline = tmp_path / "no_newline.json"
    no_newline.write_bytes(original_bytes[:-1])
    with pytest.raises(ValueError, match="real receipt is not canonical sealed JSON"):
        load_real_receipt(no_newline)

    # Non-canonical JSON spacing is rejected even with valid fields.
    non_canonical = tmp_path / "non_canonical.json"
    non_canonical.write_bytes(original_bytes.replace(b'":', b'": '))
    with pytest.raises(ValueError, match="real receipt digest or canonical encoding mismatch"):
        load_real_receipt(non_canonical)

    # Tampered record_digest is rejected.
    tampered_digest = tmp_path / "tampered_digest.json"
    tampered_digest.write_bytes(original_bytes.replace(original_digest.encode("utf-8"), b"0" * 64))
    with pytest.raises(ValueError, match="real receipt digest or canonical encoding mismatch"):
        load_real_receipt(tampered_digest)


