from __future__ import annotations

import pytest


def test_durable_query_and_open_query_ledgers_characterization(tmp_path) -> None:
    from vip_fvs import actual_pilot_search_transport as transport

    res_dir = tmp_path / "res"
    res_dir.mkdir()
    q_ledger = transport._DurableQueryBudgetLedger(res_dir, "a" * 64)
    assert q_ledger.reserve_query_unit(max_queries=2) == 1
    assert q_ledger.reserve_query_unit(max_queries=2) == 2
    with pytest.raises(ValueError, match="ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED"):
        q_ledger.reserve_query_unit(max_queries=2)

    oq_dir = tmp_path / "oq_state"
    oq_ledger = transport._DurableOpenQueryLedger(
        oq_dir, policy_id="pol-1", retrieval_authority_id="ret-1", generation_id="gen-1",
    )
    opened = oq_ledger.record_session_opened(max_queries=2, max_campaign_model_loads=1)
    assert opened == {"queries_consumed": 0, "model_loads_consumed": 0, "sessions_opened": 1}
    assert oq_ledger.reserve_query_and_optional_model_load(
        need_model_load=True, max_queries=2, max_campaign_model_loads=1,
    ) == 1
    with pytest.raises(ValueError, match="ACTUAL_PILOT_MODEL_LOAD_BUDGET_EXHAUSTED"):
        oq_ledger.reserve_query_and_optional_model_load(
            need_model_load=True, max_queries=2, max_campaign_model_loads=1,
        )
    assert oq_ledger.reserve_query_and_optional_model_load(
        need_model_load=False, max_queries=2, max_campaign_model_loads=1,
    ) == 2
    with pytest.raises(ValueError, match="ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED"):
        oq_ledger.reserve_query_and_optional_model_load(
            need_model_load=False, max_queries=2, max_campaign_model_loads=1,
        )

    # Deleting marker fails closed with corruption error
    oq_ledger.marker_path.unlink()
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED"):
        oq_ledger.reserve_model_load(max_queries=2, max_campaign_model_loads=2)
