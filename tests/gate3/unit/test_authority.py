"""Unit tests for gate3.authority module (refuse factory and is_refusal helper)."""
from gate3.authority import Refusal, is_refusal, refuse


def test_refuse_with_reason_only():
    result = refuse("TEST_REASON")
    assert isinstance(result, Refusal)
    assert result.reason == "TEST_REASON"
    assert result.detail is None


def test_refuse_with_reason_and_detail():
    result = refuse("TEST_REASON", detail="specific error details")
    assert isinstance(result, Refusal)
    assert result.reason == "TEST_REASON"
    assert result.detail == "specific error details"


def test_is_refusal_returns_true_for_refusal_instance():
    refusal_obj = refuse("SOME_REASON")
    assert is_refusal(refusal_obj) is True

    direct_refusal = Refusal(reason="DIRECT_REASON", detail="detail")
    assert is_refusal(direct_refusal) is True


def test_is_refusal_returns_false_for_other_types():
    assert is_refusal(None) is False
    assert is_refusal("REFUSAL") is False
    assert is_refusal({"reason": "SOME_REASON"}) is False
    assert is_refusal(123) is False
    assert is_refusal(Exception("error")) is False
