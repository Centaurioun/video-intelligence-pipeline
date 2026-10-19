import pytest

from gate0.contracts.validator import ContractError, PURPOSE_BY_OPERATION, validate_operation_purpose


@pytest.mark.parametrize("operation,purpose", [
    ("DISCOVER", "DISCOVER"),
    ("HASH", "DISCOVER"),
    ("PROBE", "DISCOVER"),
    ("PROCESS", "PROCESS"),
    ("CACHE_READ", "CACHE_READ"),
    ("PROJECTION_READ", "PROJECTION_READ"),
])
def test_validate_operation_purpose_valid_pairs(operation, purpose):
    assert validate_operation_purpose(operation, purpose) is True


def test_validate_operation_purpose_covers_all_defined_operations():
    for operation, purpose in PURPOSE_BY_OPERATION.items():
        assert validate_operation_purpose(operation, purpose) is True


@pytest.mark.parametrize("operation,purpose", [
    ("DISCOVER", "PROCESS"),
    ("HASH", "HASH"),
    ("PROBE", "PROCESS"),
    ("PROCESS", "DISCOVER"),
    ("CACHE_READ", "PROJECTION_READ"),
    ("PROJECTION_READ", "CACHE_READ"),
])
def test_validate_operation_purpose_mismatched_purpose(operation, purpose):
    with pytest.raises(ContractError, match="operation/purpose mismatch"):
        validate_operation_purpose(operation, purpose)


@pytest.mark.parametrize("operation", [
    "INVALID_OPERATION",
    "discover",
    "",
    "UNKNOWN",
    "EXECUTE",
])
def test_validate_operation_purpose_invalid_operation(operation):
    with pytest.raises(ContractError, match="operation/purpose mismatch"):
        validate_operation_purpose(operation, "DISCOVER")
