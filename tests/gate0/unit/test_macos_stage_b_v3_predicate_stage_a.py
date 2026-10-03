"""Task 13 — allowlisted Stage-A provenance surface.

Revision-9 plan, Task 13.

When Stage-A was NOT performed, the ``stage_a`` block may carry provenance
fields only.  Fabricating a current-run Stage-A *observation*
(``model``/``ffmpeg``/``image``/``text``/``pts_oracle``/…) in network-only mode is
the exact defect this predicate exists to catch: the historical certified
candidate SHA alone is admissible, an observation is not.
"""
from __future__ import annotations

import pytest

from gate0.feasibility.macos_stage_b_v3_predicates import predicate_stage_a

OBSERVATION_KEYS = ("status", "model", "ffmpeg", "ffprobe", "image", "text",
                    "pts_oracle", "processor_digest", "preprocessing_digest", "resources")

NETWORK_ONLY = "STAGE_B_NETWORK_EVIDENCE_ONLY"
STAGE_A_MODE = "STAGE_A_AND_STAGE_B"


def test_historical_provenance_alone_is_satisfied(make_v3_receipt):
    assert predicate_stage_a(make_v3_receipt())[0] == "SATISFIED"


@pytest.mark.parametrize("key", OBSERVATION_KEYS)
def test_a_fabricated_current_run_observation_is_rejected(key, make_v3_receipt):
    receipt = make_v3_receipt()
    receipt["worker_receipt"]["stage_a"][key] = {"any": 1}
    status, _detail, code = predicate_stage_a(receipt)
    assert status == "FAILED"
    assert code == f"STAGE_A_FABRICATED_OBSERVATION:{key}"


def test_mode_state_disagreement_is_invalid(make_v3_receipt):
    receipt = make_v3_receipt(mode=STAGE_A_MODE)
    receipt["worker_receipt"]["stage_a"]["execution_state"] = "NOT_PERFORMED"
    _status, _detail, code = predicate_stage_a(receipt)
    assert code == "STAGE_A_EXECUTION_STATE_INVALID"


def test_a_performed_stage_a_without_run_linkage_is_rejected(make_v3_receipt):
    receipt = make_v3_receipt(mode=STAGE_A_MODE)
    receipt["worker_receipt"]["stage_a"].pop("stage_a_receipt_digest")
    _status, _detail, code = predicate_stage_a(receipt)
    assert code == "STAGE_A_CURRENT_RUN_LINKAGE_MISSING"


def test_a_performed_stage_a_with_run_linkage_is_satisfied(make_v3_receipt):
    assert predicate_stage_a(make_v3_receipt(mode=STAGE_A_MODE))[0] == "SATISFIED"


def test_network_only_may_not_claim_a_current_run_observation(make_v3_receipt):
    receipt = make_v3_receipt()
    receipt["worker_receipt"]["stage_a"]["current_run_observation"] = True
    _status, _detail, code = predicate_stage_a(receipt)
    assert code == "STAGE_A_EXECUTION_STATE_INVALID"
