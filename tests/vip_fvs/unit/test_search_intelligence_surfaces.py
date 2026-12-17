from types import SimpleNamespace

from persistent_local_index.search import MetadataFilter

from vip_fvs.cli import _multi_query_discovery, _parser
from vip_fvs.mcp_tools import build_search_intelligence_tool
from vip_fvs.multi_query import QueryScore


def _result():
    candidate = SimpleNamespace(
        candidate_ref="context-bound-reference", generation_ref="g", semantic_space_ref="s",
        source_revision_ref="r", source_occurrence_ref="o", query="plie", rank=1,
        score=0.8, candidate_type="POINT", evidence_class="MATCHED",
        binding_eligible=False, source_sample_pts=12, source_timebase_num=1,
        source_timebase_den=25, selected_stream_index=0, stream_attribution_state="VERIFIED",
        occurrence_identity_state="VERIFIED", source_availability="AVAILABLE",
        preview_availability="NOT_OBSERVED", interval_availability="UNAVAILABLE",
    )
    fused = SimpleNamespace(rank=1, fused_score=0.032, candidate=candidate,
                            query_scores=(QueryScore("plie", 1, 0.8),))
    terminology = SimpleNamespace(lookup_key="plie", canonical_terms=("plié",), status=
                                  SimpleNamespace(value="ALIAS"))
    retrieval = SimpleNamespace(status="OK", error_code=None,
                                metadata_filter_state="PARTIAL", metadata_unknown_rows=2,
                                queries=("plie", "plié"), candidates=(fused,))
    return SimpleNamespace(original_query="plie", terminology=terminology, retrieval=retrieval)


def test_cli_terminology_output_keeps_scores_and_does_not_promise_dead_refs():
    filter_value = MetadataFilter(codec="h264")
    calls = []
    def search(*a, **k):
        calls.append(k)
        return _result()
    result = _multi_query_discovery("plie", top_k=2, per_query_top_k=3, context=object(),
                                    metadata_filter=filter_value, search=search)
    assert result["original_query"] == "plie"
    assert result["queries"] == ["plie", "plié"]
    assert result["candidate_references"] == "NOT_RESOLVABLE_AFTER_COMMAND"
    assert "candidate_ref" not in result["candidates"][0]["candidate"]
    assert result["candidates"][0]["query_scores"][0]["raw_score"] == 0.8
    assert result["metadata_filter_state"] == "PARTIAL"
    assert result["metadata_unknown_rows"] == 2
    assert calls[0]["metadata_filter"] == filter_value


def test_mcp_terminology_handler_returns_live_candidate_reference_and_provenance(monkeypatch):
    import vip_fvs.multi_query as module
    calls = []
    monkeypatch.setattr(module, "discover_with_terminology",
                        lambda *a, **k: (calls.append(k) or _result()))
    result = build_search_intelligence_tool(object())("plie", metadata_filter={"codec": "h264"})
    assert result["status"] == "OK"
    assert result["metadata_filter_state"] == "PARTIAL"
    assert result["metadata_unknown_rows"] == 2
    assert result["candidates"][0]["candidate_ref"] == "context-bound-reference"
    assert result["candidates"][0]["fused_rank"] == 1
    assert result["candidates"][0]["query_scores"][0] == {
        "query": "plie", "rank": 1, "raw_score": 0.8,
    }
    assert calls[0]["metadata_filter"] == MetadataFilter(codec="h264")


def test_mcp_terminology_handler_refuses_unknown_metadata_fields():
    result = build_search_intelligence_tool(object())("plie", metadata_filter={"sql": "1=1"})
    assert result["status"] == "ERROR"
    assert result["error_code"] == "INVALID_METADATA_FILTER"


def test_query_multi_cli_exposes_opt_in_terminology_expansion():
    args = _parser().parse_args([
        "query-multi", "--manifest", "manifest.json", "--query", "plie",
        "--index-root", "index", "--expand-terminology", "--per-query-top-k", "4",
    ])
    assert args.expand_terminology is True
    assert args.per_query_top_k == 4
