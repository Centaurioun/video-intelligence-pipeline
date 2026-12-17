"""Generated A12 -> B22 -> C21 retrieval-to-study composition regression."""

from __future__ import annotations

import importlib.util
from pathlib import Path


def test_generated_personal_local_hits_reach_study_runner(monkeypatch, tmp_path):
    from vip_fvs.personal_local_library_search import PersonalLocalLibrarySearchResult
    from vip_fvs.personal_local_library_session import PersonalLocalLibrarySearchSession
    from vip_fvs.retrieval_study_adapter import StudyQuery
    from vip_fvs.retrieval_study_run import (
        ArmSpec,
        StudyRunSpec,
        pair_result_from_personal_local_search,
        run_study,
    )

    existing_test_path = Path(__file__).with_name("test_personal_local_library_snapshot.py")
    fixture_spec = importlib.util.spec_from_file_location(
        "_vip_c21_a12_snapshot_fixture", existing_test_path,
    )
    assert fixture_spec is not None and fixture_spec.loader is not None
    fixture_module = importlib.util.module_from_spec(fixture_spec)
    fixture_spec.loader.exec_module(fixture_module)

    original_execute = PersonalLocalLibrarySearchSession.execute_authorized_query
    studies = []
    retrieval_results = []

    def observe_generated_result(session, query, *, top_k, executor):
        result = original_execute(session, query, top_k=top_k, executor=executor)
        assert type(result) is PersonalLocalLibrarySearchResult
        assert result.hits, "the generated B22 retrieval must return at least one hit"
        retrieval_results.append(result)

        spec = StudyRunSpec(
            study_id="c21-generated-study",
            queries=(StudyQuery("study-query-1", query),),
            arms=(
                ArmSpec("semantic", "PRIMARY"),
                ArmSpec("metadata", "PRIMARY"),
                ArmSpec("metadata_forced_top_k_sensitivity", "SENSITIVITY"),
            ),
            source_snapshot_digest=result.snapshot_sha256,
            corpus_manifest_digest="b" * 64,
            retrieval_config_digests=(
                ("semantic", "c" * 64),
                ("metadata", "d" * 64),
                ("metadata_forced_top_k_sensitivity", "e" * 64),
            ),
            model_tool_identity="deterministic-generated-query-runtime",
            run_id=f"c21-run-{len(retrieval_results)}",
        )
        video_ids = {
            hit.occurrence_id: f"generated-video-{index}"
            for index, hit in enumerate(result.hits)
        }
        pair = pair_result_from_personal_local_search(
            result,
            query_id="study-query-1",
            arm_id="semantic",
            spec=spec,
            video_id_by_occurrence=video_ids,
        )
        initial_study = run_study(spec, (pair,), run_seed=b"C" * 32)
        synthetic_labels = {}
        for row in initial_study.private_resolvers:
            synthetic_labels[row["judge_id"]] = (
                {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"}
                if row["kind"] == "video"
                else {"judgeability": "JUDGEABLE", "useful": True,
                      "moment_usefulness": "USEFUL"}
            )
        study = run_study(
            spec,
            (pair,),
            run_seed=b"C" * 32,
            adjudicated_labels=synthetic_labels,
        )
        studies.append((result, pair, study, video_ids))
        return result

    monkeypatch.setattr(
        PersonalLocalLibrarySearchSession,
        "execute_authorized_query",
        observe_generated_result,
    )

    fixture_module.test_two_member_snapshot_session_reopens_without_rebuilding_and_refuses_stale_or_incompatible_inputs(
        monkeypatch, tmp_path,
    )

    assert len(retrieval_results) == 2
    assert len(studies) == 2
    for result, pair, study, video_ids in studies:
        assert pair.execution_status == "COMPLETED"
        assert pair.explicit_abstention is False
        assert len(pair.video_candidates) == len(result.hits)
        assert len(pair.temporal_candidates) == len(result.hits)
        assert {
            candidate.source_occurrence_id for candidate in pair.temporal_candidates
        } == set(video_ids)
        assert {
            candidate.source_revision_id for candidate in pair.temporal_candidates
        } == {hit.source_revision_id for hit in result.hits}
        assert [candidate.rank for candidate in pair.temporal_candidates] == [
            hit.rank for hit in result.hits
        ]
        assert [candidate.score for candidate in pair.temporal_candidates] == [
            hit.score for hit in result.hits
        ]
        assert [
            (
                candidate.start_pts,
                candidate.end_pts_exclusive,
                candidate.timebase_num,
                candidate.timebase_den,
                candidate.stream_id,
            )
            for candidate in pair.temporal_candidates
        ] == [
            (
                hit.start_pts,
                hit.end_pts_exclusive,
                hit.timebase_num,
                hit.timebase_den,
                f"stream:{hit.stream_index}",
            )
            for hit in result.hits
        ]
        semantic_row = next(
            row for row in study.ledger
            if row.query_id == pair.query_id and row.arm_id == pair.arm_id
        )
        assert semantic_row.status == "COMPLETED_WITH_RESULTS"
        assert semantic_row.candidate_count == len(result.hits) * 2
        assert semantic_row.candidate_count > 0
        semantic_metrics = study.primary_metrics_k5["arm_metrics"]["semantic"]["per_query"]
        assert semantic_metrics["study-query-1"]["video_useful_lower"] == len(result.hits)
