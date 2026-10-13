from dataclasses import FrozenInstanceError

import pytest

from vip_v2_portfolio.contracts import (
    ControlContractError,
    parse_prep_handoff,
)


def _valid_prep_payload():
    return {
        "schema": "PREP_HANDOFF_V1",
        "portfolio_id": "portfolio-1",
        "h0_id": "h0-1",
        "node_id": "A1",
        "source_sha": "a" * 40,
        "contract_sha": "b" * 64,
        "classification": "PROPOSAL_ONLY",
        "grant_ref": None,
        "evidence": ["local-plan-reviewed"],
        "missing": ["owner-grant-verification"],
        "reviewer": "P-D",
        "stale_triggers": ["source-sha-change"],
    }


def test_prep_cannot_supply_live_grant_or_ready():
    for unsafe_claim in (
        {"classification": "READY"},
        {"grant_ref": "owner-grant-123"},
        {"operational_lease": {"resource": "MODEL_MPS"}},
    ):
        payload = _valid_prep_payload()
        payload.update(unsafe_claim)

        with pytest.raises(ControlContractError):
            parse_prep_handoff(payload, portfolio_id="portfolio-1", h0_id="h0-1")


def test_valid_immutable_prep_round_trip():
    prep = parse_prep_handoff(
        _valid_prep_payload(), portfolio_id="portfolio-1", h0_id="h0-1"
    )

    assert prep.classification == "PROPOSAL_ONLY"
    assert prep.grant_ref is None
    assert prep.portfolio_id == "portfolio-1"
    assert prep.h0_id == "h0-1"
    assert prep.node_id == "A1"
    assert prep.source_sha == "a" * 40
    assert prep.contract_sha == "b" * 64
    assert prep.evidence == ("local-plan-reviewed",)
    assert prep.missing == ("owner-grant-verification",)
    assert prep.reviewer == "P-D"
    assert prep.stale_triggers == ("source-sha-change",)

    with pytest.raises(FrozenInstanceError):
        prep.classification = "READY"
