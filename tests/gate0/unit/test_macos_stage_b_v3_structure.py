"""Task 2 — the v3 receipt validator, its derived-field bans and C4 primitive types.

Revision-9 plan, Task 2 Step 1.

Two corrections to the plan's literal test text are recorded in the run ledger
and are *strengthening* corrections, not weakened oracles:

* ``test_v3_forbids_producer_c4_observed_and_boundary`` addressed
  ``r["child_inheritance"]`` at the **receipt** top level.  The v3 envelope
  carries C4 primitives only inside ``worker_receipt.child_inheritance``; the
  literal path raises ``KeyError`` (a test-setup error, which R9-9 states is not
  valid RED).  The oracle now targets the real location and keeps the same
  expected ``FORBIDDEN_DERIVED_FIELD:child_inheritance:<key>`` code.
"""
import pytest
from gate0.feasibility.macos_stage_b_contract import validate_stage_b_v3_receipt


def test_v3_validator_rejects_a_v2_envelope():
    with pytest.raises(ValueError, match="INVALID_SCHEMA_VERSION"):
        validate_stage_b_v3_receipt({"schema_version": "stage-b-app-sandbox.v2"})


def test_v3_validator_requires_worker_surface_fields(make_v3_receipt):
    r = make_v3_receipt(); del r["worker_receipt"]["status"]
    with pytest.raises(ValueError, match="WORKER_REQUIRED_FIELD_MISSING:status"):
        validate_stage_b_v3_receipt(r)


def test_v3_worker_receipt_is_valid_without_a_lifecycle_object(make_v3_receipt):
    r = make_v3_receipt()
    assert "lifecycle" not in r["worker_receipt"]
    validate_stage_b_v3_receipt(r)


def test_v3_forbids_producer_environment_sanitation_state(make_v3_receipt):
    r = make_v3_receipt(); r["environment_sanitation_state"] = "SATISFIED"
    with pytest.raises(ValueError, match="FORBIDDEN_DERIVED_FIELD:receipt:environment_sanitation_state"):
        validate_stage_b_v3_receipt(r)


def test_v3_forbids_producer_c4_observed_and_boundary(make_v3_receipt):
    for key in ("observed", "boundary"):
        r = make_v3_receipt()
        r["worker_receipt"]["child_inheritance"][key] = True if key == "observed" else "APP_SANDBOX"
        with pytest.raises(ValueError, match=f"FORBIDDEN_DERIVED_FIELD:child_inheritance:{key}"):
            validate_stage_b_v3_receipt(r)


def test_v3_forbids_producer_filesystem_outcome(make_v3_receipt):
    r = make_v3_receipt(); r["filesystem"]["operations"][0]["outcome"] = "DENIED"
    with pytest.raises(ValueError, match="FORBIDDEN_DERIVED_FIELD:filesystem:outcome"):
        validate_stage_b_v3_receipt(r)


def test_v3_rejects_unknown_execution_mode(make_v3_receipt):
    r = make_v3_receipt(); r["worker_receipt"]["execution_mode"] = "SOMETHING_ELSE"
    with pytest.raises(ValueError, match="INVALID_EXECUTION_MODE"):
        validate_stage_b_v3_receipt(r)


def test_v3_requires_asserted_stage(make_v3_receipt):
    r = make_v3_receipt(); del r["worker_receipt"]["asserted_stage"]
    with pytest.raises(ValueError, match="WORKER_REQUIRED_FIELD_MISSING:asserted_stage"):
        validate_stage_b_v3_receipt(r)


def test_v3_not_performed_stage_a_is_allowlisted(make_v3_receipt):
    r = make_v3_receipt(); r["worker_receipt"]["stage_a"]["model"] = {"any": 1}
    with pytest.raises(ValueError, match="STAGE_A_FORBIDDEN_FIELD_NOT_PERFORMED:model"):
        validate_stage_b_v3_receipt(r)
