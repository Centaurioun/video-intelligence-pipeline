"""Generated-only checks for the two library adapters and their shared ranker."""

import hashlib
from types import SimpleNamespace

import numpy as np
import pytest

from vip_fvs import personal_library_publication as pub, portable_catalog
from vip_fvs.terminology_catalog import CATALOG_VERSION


@pytest.fixture(params=["live", "portable"])
def run_query(request, monkeypatch, tmp_path):
    calls = []
    loads = []
    manifest = SimpleNamespace(sha256="a" * 64, excluded_occurrences=[], coverage_state="COMPLETE")
    identity = SimpleNamespace(generation={"qualification_mode": "SYNTHETIC"},
                               video_space_id="space", video_policy_id="policy",
                               runtime_identity={}, video_generation_id="g", video_revision_id="r")

    def matrix(*_, **kw):
        loads.append(1)
        return np.array([[1., 0.], [0., 1.]])

    def embed(texts, **kw):
        calls.extend(texts)
        return [[1., 0.]] if len(calls) == 1 else [[0., 1.]]

    def ranked(_, scores, **kw):
        return [dict(score=float(s), occurrence_id=str(i), source_revision_id=str(i))
                for i, s in enumerate(scores)]

    client = SimpleNamespace(embed_texts=embed)
    monkeypatch.setattr(pub, "_ranked_windows", ranked)
    monkeypatch.setattr(pub, "_search_generation", lambda *a: (manifest, identity, "token"))
    monkeypatch.setattr(pub, "_matrix", matrix)
    monkeypatch.setattr(portable_catalog, "inspect", lambda *a: (manifest, identity, matrix()))

    def run(q, **kw):
        if request.param == "live":
            return pub.search(tmp_path, "lib", None, client, q, top_k=2, **kw)
        return portable_catalog.search(tmp_path, "lib", client, q, top_k=2, **kw)
    return run, calls, loads, client


def test_unchanged_direct_search(run_query):
    run, calls, loads, _ = run_query
    before = run("piruet")
    assert calls == ["piruet"]
    assert "query_assistance" not in before
    calls.clear()
    assert run("piruet", expand_terms=False) == before


def test_assisted_scoring_preserves_identity_and_loads_once(run_query):
    run, calls, loads, _ = run_query
    query = "  piruet  "
    answer = run(query, expand_terms=True)
    plan = answer["query_assistance"]
    assert plan["catalog_version"] == CATALOG_VERSION
    assert plan["mode"] == "LOCAL_TERMS"
    assert plan["variants"][0] == {"text": query, "role": "original"}
    assert [v["text"] for v in plan["variants"]] == calls
    assert 2 <= len(calls) <= 4
    assert calls[:2] == [query, "pirouette"]
    assert len({" ".join(text.split()) for text in calls}) == len(calls)
    assert answer["query_sha256"] == hashlib.sha256(query.encode()).hexdigest()
    assert [hit["score"] for hit in answer["hits"]] == [1., 1.]
    assert loads == [1]


@pytest.mark.parametrize(
    "query",
    ["arabesk", "piruet müziksiz", "no turn", "plié + piruet", "piruet, no turn", "unknown"],
)
def test_ambiguous_or_constrained_text_keeps_verbatim_direct_query(run_query, query):
    run, calls, _, _ = run_query
    answer = run(query, expand_terms=True)
    assert answer["query_assistance"]["mode"] == "DIRECT"
    assert calls == [query]


@pytest.mark.parametrize("query", ["piruet?", '"pirouette"', "plié!", "  (piruet),  "])
def test_punctuated_single_terms_expand_in_local_terms_mode(run_query, query):
    run, calls, _, _ = run_query
    answer = run(query, expand_terms=True)
    plan = answer["query_assistance"]
    assert plan["mode"] == "LOCAL_TERMS"
    assert plan["variants"][0] == {"text": query, "role": "original"}
    assert [variant["text"] for variant in plan["variants"]] == calls
    assert 2 <= len(calls) <= 4
    assert answer["query_sha256"] == hashlib.sha256(query.encode()).hexdigest()


@pytest.mark.parametrize("value", [1, 0, None, "false", []])
def test_non_boolean_never_reads_or_encodes(run_query, value):
    run, calls, loads, _ = run_query
    with pytest.raises(ValueError, match="^BRIDGE_ARGUMENTS_INVALID$"):
        run("piruet", expand_terms=value)
    assert not calls and not loads


def test_expansion_failure_never_presents_partial_scoring(run_query):
    run, calls, _, client = run_query
    def second_fails(texts, **kw):
        calls.extend(texts)
        if len(calls) > 1:
            raise OSError("synthetic encoder failure")
        return [[1., 0.]]
    client.embed_texts = second_fails
    with pytest.raises(OSError, match="synthetic encoder failure"):
        run("plié", expand_terms=True)


def test_generated_generation_preserves_results_across_client_routes(tmp_path):
    from test_personal_query_vector_lru import (
        _close_service, _CountingTextClient, _make_delivery_service, _publish_synthetic_library,
    )
    from vip_fvs.personal_delivery import DeliveryService
    from vip_fvs.personal_mcp_cli import parse

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    key, _ = _publish_synthetic_library(state, tmp_path / "dance", "sample.mp4", [1.0, 0.0])
    service = _make_delivery_service(state, _CountingTextClient())
    try:
        desktop = DeliveryService(state, service.registry, service.jobs, service.client,
                                  allowed=None, desktop=True)
        op, parsed = parse(["search", key, "--english-query", "piruet", "--expand-terms",
                            "--mode", "MOMENT", "--top-k", "10"])
        assert parsed.pop("page") == 1
        single = service.mcp_handlers([key])[op](**parsed)
        all_videos = service.mcp_handlers([key])[op](**{k: v for k, v in parsed.items() if k != "library_id"})
        native = desktop.desktop(op, {k: v for k, v in parsed.items() if k != "mode"})
        assert single["generation"] == native["generation"] == all_videos["generations"][key]
        for result in (single, all_videos, native):
            assert result["status"] == "OK"
            assert result["query_assistance"] == single["query_assistance"]
            assert result["query_assistance"]["mode"] == "LOCAL_TERMS"
            assert len(result["hits"]) == 1
            for field in ("score", "window_fingerprint", "source_revision_id", "occurrence_id",
                          "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
                          "matched_variant"):
                assert result["hits"][0][field] == single["hits"][0][field]
        expected_variant = single["hits"][0]["matched_variant"]
        assert expected_variant in single["query_assistance"]["variants"]
        compact_single = service.mcp_handlers([key])[op](**parsed, compact=True)
        compact_all = service.mcp_handlers([key])[op](
            **{k: v for k, v in parsed.items() if k != "library_id"}, compact=True,
        )
        assert compact_single["hits"][0]["matched_variant"] == expected_variant
        assert compact_all["hits"][0]["matched_variant"] == expected_variant
        direct_args = {k: v for k, v in parsed.items() if k != "expand_terms"}
        for compact in (False, True):
            direct = service.mcp_handlers([key])[op](**direct_args, compact=compact)
            assert "query_assistance" not in direct
            assert "matched_variant" not in direct["hits"][0]
    finally:
        _close_service(service)


def _three_window_identity():
    inventory = [
        {"occurrence_id": f"occ-{i}", "source_sha256": f"{i}" * 64}
        for i in range(3)
    ]
    coverage = [
        {
            "window_fingerprint": f"win-{i}",
            "expected_ordinal": i,
            "stream_index": 0,
            "start_pts": i * 10,
            "end_pts_exclusive": (i + 1) * 10,
            "timebase_num": 1,
            "timebase_den": 10,
            "occurrence_bindings": [{"occurrence_id": f"occ-{i}", "source_revision_id": f"rev-{i}"}],
        }
        for i in range(3)
    ]
    return SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_space_id="space",
        video_policy_id="policy",
        runtime_identity={},
        video_generation_id="g",
        video_revision_id="r",
        declared_inventory=inventory,
        expected_coverage=coverage,
    )


@pytest.mark.parametrize("adapter", ["live", "portable"])
def test_winning_variant_attribution_and_earliest_tie_break(adapter, monkeypatch, tmp_path):
    manifest = SimpleNamespace(sha256="a" * 64, excluded_occurrences=[], coverage_state="COMPLETE")
    identity = _three_window_identity()
    matrix = np.eye(3, dtype=np.float64)
    variant_vectors = (
        [0.8, 0.0, 0.6],
        [0.8, 0.6, 0.0],
        [0.0, 0.6, 0.8],
        [-1.0, 0.0, 0.0],
    )
    calls = []

    def embed(texts, **kw):
        idx = len(calls)
        calls.extend(texts)
        return [variant_vectors[min(idx, len(variant_vectors) - 1)]]

    client = SimpleNamespace(embed_texts=embed)
    monkeypatch.setattr(pub, "_search_generation", lambda *a: (manifest, identity, "token"))
    monkeypatch.setattr(pub, "_matrix", lambda *a, **kw: matrix)
    monkeypatch.setattr(portable_catalog, "inspect", lambda *a: (manifest, identity, matrix))

    def execute(query, **kw):
        if adapter == "live":
            return pub.search(tmp_path, "lib", None, client, query, top_k=3, **kw)
        return portable_catalog.search(tmp_path, "lib", client, query, top_k=3, **kw)

    direct = execute("piruet?", expand_terms=False)
    assert all("matched_variant" not in hit for hit in direct["hits"])

    calls.clear()
    assisted = execute("piruet?", expand_terms=True)
    variants = assisted["query_assistance"]["variants"]
    by_window = {hit["window_fingerprint"]: hit for hit in assisted["hits"]}
    assert by_window["win-0"]["matched_variant"] == variants[0]
    assert by_window["win-1"]["matched_variant"] == variants[1]
    assert by_window["win-2"]["matched_variant"] == variants[2]

    calls.clear()
    constrained = execute("piruet, no turn", expand_terms=True)
    assert constrained["query_assistance"]["mode"] == "DIRECT"
    assert all(
        hit["matched_variant"] == {"text": "piruet, no turn", "role": "original"}
        for hit in constrained["hits"]
    )
