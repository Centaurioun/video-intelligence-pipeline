"""Contract-level identity and canonical digest oracles for T01."""

import math
import pytest

from gate0.identity import digest_json, opaque_id


def test_opaque_id_boundary_and_digest_shape():
    assert opaque_id("run", "1_extra") == "run_1_extra"
    assert opaque_id("revision", "a-b") == "revision_a-b"
    assert len(digest_json({"b": 1, "a": "ü"})) == 64
    assert digest_json({"a": 1}) != digest_json({"a": 2})


@pytest.mark.parametrize("bad", ["", "UPPER", "a/b", "a\\b", "é", "x" * 129])
def test_opaque_id_rejects_non_contract_values(bad):
    with pytest.raises((ValueError, TypeError)):
        opaque_id("id", bad)


def test_digest_rejects_nonfinite_numbers():
    with pytest.raises((ValueError, TypeError)):
        digest_json({"value": math.nan})
    with pytest.raises((ValueError, TypeError)):
        digest_json({"value": math.inf})
