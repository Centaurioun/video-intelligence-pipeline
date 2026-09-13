import pytest

from gate0.feasibility.macos_stage_b_contract import (
    STAGE_B_SCHEMA_VERSION_V1,
    STAGE_B_SCHEMA_VERSION_V2,
    WORKER_SCHEMA_VERSION_V1,
    WORKER_SCHEMA_VERSION_V2,
    validate_stage_b_receipt,
    validate_stage_b_v2_receipt,
)


def test_version_constants_are_exact_and_distinct_and_no_alias_exists():
    assert STAGE_B_SCHEMA_VERSION_V1 == "stage-b-app-sandbox.v1"
    assert STAGE_B_SCHEMA_VERSION_V2 == "stage-b-app-sandbox.v2"
    assert WORKER_SCHEMA_VERSION_V1 == "stage-b-worker.v1"
    assert WORKER_SCHEMA_VERSION_V2 == "stage-b-worker.v2"
    import gate0.feasibility.macos_stage_b_contract as contract

    assert not hasattr(contract, "STAGE_B_SCHEMA_VERSION"), (
        "no flip-able version alias may exist"
    )


@pytest.mark.parametrize(
    "bad",
    [
        "stage-b-app-sandbox.v2 ",
        " stage-b-app-sandbox.v2",
        "STAGE-B-APP-SANDBOX.V2",
        "stage-b-app-sandbox.v02",
        2,
        None,
    ],
)
def test_version_discrimination_is_exact_string_equality_only(bad):
    with pytest.raises(ValueError, match="INVALID_SCHEMA_VERSION"):
        validate_stage_b_receipt({"schema_version": bad})


def test_incomplete_v2_receipt_is_rejected_from_the_first_v2_dispatch_commit():
    """A v2 envelope missing required v2 fields must hard-fail.

    There is no partial-v2 mode: the complete validator exists before any v2
    producer does.
    """
    with pytest.raises(
        ValueError, match="MISSING_REQUIRED_FIELDS|MISSING_NETWORK_PROBE|SCOPE_MISSING"
    ):
        validate_stage_b_v2_receipt(
            {
                "schema_version": STAGE_B_SCHEMA_VERSION_V2,
                "backend_id": "macos_app_sandbox_v1",
            }
        )


def test_field_presence_never_upgrades_a_v1_receipt():
    """v2-shaped fields on a v1 envelope are inert; v1 completeness still applies."""
    with pytest.raises(ValueError):
        validate_stage_b_receipt(
            {
                "schema_version": STAGE_B_SCHEMA_VERSION_V1,
                "hostname_resolver_shaped": {"denied_stage": "RESOLVER_SUPPORT"},
            }
        )


def test_prefixed_or_suffixed_version_strings_are_not_accepted_by_dispatch():
    """Dispatch never falls back to the v1 ruleset for an unrecognised version."""
    with pytest.raises(ValueError, match="INVALID_SCHEMA_VERSION"):
        validate_stage_b_receipt({"schema_version": "stage-b-app-sandbox.v1.1"})
