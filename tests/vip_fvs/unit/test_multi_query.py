from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from vip_fvs.discovery_service import (
    DiscoveryExecutionContext,
    DiscoveryReferenceStore,
    _resolve_candidate_reference,
)
from vip_fvs.multi_query import discover_multi_query, discover_with_terminology
from persistent_local_index.search import MetadataFilter


def _context(*, capacity=100, manifest=None):
    engine = SimpleNamespace(build_generation_spec=lambda _space: SimpleNamespace(
        generation_id="generation-a", space_id="space-a", schema_version=1
    ))
    return DiscoveryExecutionContext(
        index_root=Path("/synthetic/index"),
        manifest=manifest or SimpleNamespace(manifest_digest="manifest-a"),
        runtime=object(), semantic_space=object(), engine=engine,
        reference_store=DiscoveryReferenceStore(capacity),
    )


def _hit(query, *, occurrence="occ-a", pts=100, score=0.8, revision="revision-a",
         occurrence_state="VERIFIED", stream_state="VERIFIED", stream=0):
    return SimpleNamespace(
        query=query, rank=1, score=score, candidate_type="POINT", evidence_class="MATCHED",
        binding_eligible=False, source_sample_pts=pts, source_timebase_num=1,
        source_timebase_den=25, selected_stream_index=stream,
        stream_attribution_state=stream_state, occurrence_identity_state=occurrence_state,
        revision_id=revision, occurrence_id=occurrence, generation_id="generation-a",
        space_id="space-a", thumbnail_status="MISSING", source_sha256="a" * 64,
        inventory_digest="b" * 64,
    )


def test_alias_expansion_keeps_original_and_canonical_query_and_returns_live_refs():
    context = _context(capacity=2)
    by_query = {
        "arabesk": (_hit("arabesk", occurrence="occ-a", score=0.99),
                    _hit("arabesk", occurrence="occ-b", pts=200, score=0.7)),
        "arabesque": (_hit("arabesque", occurrence="occ-a", score=0.8),
                      _hit("arabesque", occurrence="occ-c", pts=300, score=0.95)),
    }
    with patch("vip_fvs.discovery_service._retrieve_multi_source", side_effect=lambda *a, **k:
               SimpleNamespace(candidates=by_query[a[2]])):
        result = discover_with_terminology("arabesk", context=context, top_k=2,
                                           per_query_top_k=2)

    assert result.original_query == "arabesk"
    assert result.terminology.status.value == "AMBIGUOUS"
    assert result.terminology.canonical_terms == ("arabesque",)
    assert result.retrieval.queries == ("arabesk",)
    assert result.retrieval.status == "OK"
    # Ambiguous aliases are surfaced as suggestions, never auto-rewritten or fanned out.
    assert all(_resolve_candidate_reference(context, item.candidate.candidate_ref)
               for item in result.retrieval.candidates)


def test_turkish_alias_fanout_preserves_early_winner_candidate_refs_after_eviction():
    context = _context(capacity=2)
    with patch("vip_fvs.discovery_service._retrieve_multi_source", side_effect=lambda *a, **k:
               SimpleNamespace(candidates=(
                   _hit(a[2], occurrence="occ-a", score=0.99),
                   _hit(a[2], occurrence="occ-b", pts=200, score=0.6),
               ))):
        result = discover_with_terminology("plie", context=context, top_k=2,
                                           per_query_top_k=2)

    assert result.retrieval.queries[0] == "plie"
    assert "plié" in result.retrieval.queries
    assert len(result.retrieval.queries) <= 4
    assert result.retrieval.status == "OK"
    assert result.retrieval.candidates[0].candidate.query == "plie"
    for fused in result.retrieval.candidates:
        binding = _resolve_candidate_reference(context, fused.candidate.candidate_ref)
        assert binding.public_candidate is fused.candidate
        assert fused.query_scores


def test_missing_occurrence_or_stream_identity_does_not_deduplicate_across_queries():
    context = _context()
    calls = 0

    def retrieval(*args, **kwargs):
        nonlocal calls
        calls += 1
        query = args[2]
        return SimpleNamespace(candidates=(_hit(
            query, occurrence=None, occurrence_state="NOT_OBSERVED",
            stream_state="NOT_OBSERVED", stream=None,
        ),))

    with patch("vip_fvs.discovery_service._retrieve_multi_source", side_effect=retrieval):
        result = discover_multi_query(("original", "canonical"), context=context)

    assert calls == 2
    assert len(result.candidates) == 2
    assert {f.query_scores[0].query for f in result.candidates} == {"original", "canonical"}


def test_partial_fanout_failure_abstains_instead_of_reporting_no_match():
    context = _context()
    responses = [SimpleNamespace(candidates=(_hit("first"),)), OSError("fixture failure")]
    def retrieval(*args, **kwargs):
        value = responses.pop(0)
        if isinstance(value, Exception):
            raise value
        return value

    with patch("vip_fvs.discovery_service._retrieve_multi_source", side_effect=retrieval):
        result = discover_multi_query(("first", "second"), context=context)

    assert result.status == "ABSTAIN"
    assert result.candidates == ()


def test_manifest_scope_change_during_fanout_abstains():
    manifest = SimpleNamespace(manifest_digest="manifest-a")
    context = _context(manifest=manifest)
    calls = 0

    def retrieval(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            manifest.manifest_digest = "manifest-b"
        return SimpleNamespace(candidates=(_hit(args[2]),))

    with patch("vip_fvs.discovery_service._retrieve_multi_source", side_effect=retrieval):
        result = discover_multi_query(("first", "second"), context=context)

    assert result.status == "ABSTAIN"
    assert result.error_code == "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH"


def test_metadata_filter_is_applied_to_each_branch_and_partial_coverage_survives():
    context = _context()
    filter_value = MetadataFilter(codec="h264", min_width=1280)
    calls = []

    def search(request, *, context):
        calls.append(request)
        return SimpleNamespace(status="NO_MATCH", candidates=(),
                               metadata_filter_state="PARTIAL", metadata_unknown_rows=4)

    with patch("vip_fvs.multi_query.discover", side_effect=search):
        result = discover_multi_query(("original", "canonical"), context=context,
                                      metadata_filter=filter_value)

    assert [request.metadata_filter for request in calls] == [filter_value, filter_value]
    assert result.status == "NO_MATCH"
    assert result.metadata_filter_state == "PARTIAL"
    # Coverage describes one shared index snapshot; do not sum it once per fan-out query.
    assert result.metadata_unknown_rows == 4


def test_compound_unknown_query_is_searched_verbatim():
    context = _context()
    calls = []

    def search(request, *, context):
        calls.append(request.query)
        return SimpleNamespace(status="NO_MATCH", candidates=(),
                               metadata_filter_state="NOT_APPLICABLE", metadata_unknown_rows=0)

    with patch("vip_fvs.multi_query.discover", side_effect=search):
        result = discover_with_terminology("sahne ışığında çağdaş dans", context=context)

    assert calls == ["sahne ışığında çağdaş dans"]
    assert result.retrieval.queries == ("sahne ışığında çağdaş dans",)


def test_controlled_turkish_phrase_fans_out_once_and_keeps_original_query():
    context = _context()
    calls = []

    def search(request, *, context):
        calls.append(request.query)
        return SimpleNamespace(status="NO_MATCH", candidates=(),
                               metadata_filter_state="NOT_APPLICABLE", metadata_unknown_rows=0)

    with patch("vip_fvs.multi_query.discover", side_effect=search):
        result = discover_with_terminology("dansçı plie yapıyor", context=context)
    assert calls[0] == "dansçı plie yapıyor"
    assert "plié" in calls
    assert len(calls) <= 4
    assert result.original_query == "dansçı plie yapıyor"
    assert result.terminology.catalog_version
    assert result.terminology.matches[0].provenance.startswith("pinned-ontology:")


def test_english_visual_description_variant_is_bounded_and_attributed():
    context = _context()
    calls = []

    def search(request, *, context):
        calls.append(request.query)
        return SimpleNamespace(status="NO_MATCH", candidates=(),
                               metadata_filter_state="NOT_APPLICABLE", metadata_unknown_rows=0)

    with patch("vip_fvs.multi_query.discover", side_effect=search):
        result = discover_with_terminology("dancer performs an arabesque", context=context)
    assert "ballet dancer standing on one supporting leg with working leg extended straight behind" in calls
    assert len(calls) <= 4
    assert result.terminology.review_state == "PENDING_BALLET_SME_REVIEW"


def test_total_fanout_includes_original_and_never_exceeds_four():
    context = _context()
    calls = []

    def search(request, *, context):
        calls.append(request.query)
        return SimpleNamespace(status="NO_MATCH", candidates=(),
                               metadata_filter_state="NOT_APPLICABLE", metadata_unknown_rows=0)

    query = "dancer performs arabesque attitude plie tendu degage"
    with patch("vip_fvs.multi_query.discover", side_effect=search):
        result = discover_with_terminology(query, context=context)
    assert len(calls) <= 4
    assert result.retrieval.status == "NO_MATCH"


def test_whitespace_equivalent_catalog_variant_does_not_consume_fanout_slot():
    context = _context()
    calls = []

    def search(request, *, context):
        calls.append(request.query)
        return SimpleNamespace(status="NO_MATCH", candidates=(),
                               metadata_filter_state="NOT_APPLICABLE", metadata_unknown_rows=0)

    original = "  plie  "
    with patch("vip_fvs.multi_query.discover", side_effect=search):
        result = discover_with_terminology(original, context=context)

    assert result.original_query == original
    assert result.retrieval.queries[0] == original
    assert sum(query.strip() == "plie" for query in calls) == 1
    assert len(calls) <= 4
