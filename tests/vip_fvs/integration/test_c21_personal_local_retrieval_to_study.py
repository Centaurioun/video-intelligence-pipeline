"""Generated A12 -> B22 -> C21 retrieval-to-study composition regression."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


def test_generated_personal_local_hits_reach_study_runner(monkeypatch, tmp_path):
    unit_dir = str(Path(__file__).resolve().parents[1] / "unit")
    integration_dir = str(Path(__file__).resolve().parent)
    for extra_path in (unit_dir, integration_dir):
        if extra_path not in sys.path:
            sys.path.insert(0, extra_path)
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


def test_b22_library_search_and_b21_metadata_arms_end_to_end_study():
    from fractions import Fraction
    import hashlib
    from vip_fvs.multi_source_retrieval import (
        MultiSourceRetrievalCandidate,
        MultiSourceRetrievalResult,
    )
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchHit,
        PersonalLocalLibrarySearchResult,
    )
    from vip_fvs.retrieval_study_adapter import MetadataVideo, StudyLabels, StudyQuery, freeze_study_labels
    from vip_fvs.retrieval_study_run import (
        ArmSpec,
        StudyRunSpec,
        pair_result_from_metadata_ranking,
        pair_result_from_multi_source_retrieval,
        pair_result_from_personal_local_library_search,
        run_study,
    )

    snapshot_sha = "a" * 64
    manifest_sha = "b" * 64
    compat_sha = "f" * 64
    spec = StudyRunSpec(
        study_id="c21-b22-b21-e2e",
        queries=(
            StudyQuery("q-ans", "ballet pirouette"),
            StudyQuery("q-neg", "snowy mountain", confirmed_no_match=True),
            StudyQuery("q-unk", "ambiguous stage"),
        ),
        arms=(
            ArmSpec("semantic", "PRIMARY"),
            ArmSpec("metadata", "PRIMARY"),
            ArmSpec("metadata_forced_top_k_sensitivity", "SENSITIVITY"),
        ),
        source_snapshot_digest=snapshot_sha,
        corpus_manifest_digest=manifest_sha,
        retrieval_config_digests=(
            ("semantic", "c" * 64),
            ("metadata", "d" * 64),
            ("metadata_forced_top_k_sensitivity", "e" * 64),
        ),
        model_tool_identity="b22-eg2-b21-test",
        run_id="c21-e2e-run-1",
        query_answerability=(
            ("q-ans", "ANSWERABLE"),
            ("q-neg", "CONFIRMED_NO_MATCH"),
            ("q-unk", "UNKNOWN_OR_NOT_EVALUABLE"),
        ),
        gallery_size=5,
        require_complete_query_answerability=True,
    )

    # B22 PersonalLocalLibrarySearchResult for q-ans (2 hits: same video twice at ranks 1..2, then v2 at rank 3)
    b22_ans = PersonalLocalLibrarySearchResult(
        query_id="lib-q-ans",
        snapshot_sha256=snapshot_sha,
        query_sha256=hashlib.sha256(b"ballet pirouette").hexdigest(),
        compatibility_sha256=compat_sha,
        hits=(
            PersonalLocalLibrarySearchHit(
                rank=1, score=0.92, generation_id="g1", revision_id="r1", row_id=0,
                expected_ordinal=0, window_fingerprint="wf-1", occurrence_id="occ-1",
                source_revision_id="sr-1", source_sha256="1" * 64, stream_index=0,
                start_pts=100, end_pts_exclusive=200, timebase_num=1, timebase_den=30,
                processor_receipt={}, policy={},
            ),
            PersonalLocalLibrarySearchHit(
                rank=2, score=0.89, generation_id="g1", revision_id="r1", row_id=1,
                expected_ordinal=1, window_fingerprint="wf-2", occurrence_id="occ-1",
                source_revision_id="sr-1", source_sha256="1" * 64, stream_index=0,
                start_pts=250, end_pts_exclusive=350, timebase_num=1, timebase_den=30,
                processor_receipt={}, policy={},
            ),
            PersonalLocalLibrarySearchHit(
                rank=3, score=0.71, generation_id="g2", revision_id="r2", row_id=0,
                expected_ordinal=0, window_fingerprint="wf-3", occurrence_id="occ-2",
                source_revision_id="sr-2", source_sha256="2" * 64, stream_index=0,
                start_pts=0, end_pts_exclusive=90, timebase_num=1, timebase_den=25,
                processor_receipt={}, policy={},
            ),
        ),
    )
    b22_neg = PersonalLocalLibrarySearchResult(
        query_id="lib-q-neg",
        snapshot_sha256=snapshot_sha,
        query_sha256=hashlib.sha256(b"snowy mountain").hexdigest(),
        compatibility_sha256=compat_sha,
        hits=(),
    )
    b21_unk = MultiSourceRetrievalResult(
        manifest_digest=manifest_sha,
        generation_id="ms-g1",
        space_id="space-1",
        candidates=(
            MultiSourceRetrievalCandidate(
                query="ambiguous stage", rank=1, score=0.65,
                revision_id="sr-3", content_id="cnt-3", source_path="/masked/stage.mp4",
                source_sha256="3" * 64, generation_id="ms-g1", space_id="space-1",
                source_sample_pts=45, source_timebase_num=1, source_timebase_den=30,
                timestamp_human="00:00:01.500", thumbnail_path=None,
                thumbnail_status="NOT_OBSERVED", candidate_type="POINT",
                evidence_class="MATCHED", occurrence_id="occ-3",
                occurrence_identity_state="VERIFIED", selected_stream_index=0,
                stream_attribution_state="VERIFIED", interval_availability="UNAVAILABLE",
            ),
        ),
    )
    occ_to_video = {"occ-1": "vid-1", "occ-2": "vid-2", "occ-3": "vid-3"}

    corpus_metadata = (
        MetadataVideo("vid-1", "sr-1", title="rehearsal studio"),
        MetadataVideo("vid-2", "sr-2", title="solo turn"),
        MetadataVideo("vid-3", "sr-3", title="stage curtain"),
        MetadataVideo("vid-4", "sr-4", title="ballet pirouette clip"),
        MetadataVideo("vid-5", "sr-5", title="warm up"),
    )

    pairs = (
        pair_result_from_personal_local_library_search(
            b22_ans, query_id="q-ans", arm_id="semantic", spec=spec,
            video_id_by_occurrence=occ_to_video, expected_compatibility_sha256=compat_sha,
        ),
        pair_result_from_personal_local_library_search(
            b22_neg, query_id="q-neg", arm_id="semantic", spec=spec,
            video_id_by_occurrence=occ_to_video, explicit_abstention=True,
        ),
        pair_result_from_multi_source_retrieval(
            b21_unk, query_id="q-unk", arm_id="semantic", spec=spec,
            video_id_by_occurrence=occ_to_video,
        ),
        pair_result_from_metadata_ranking(
            corpus_metadata, query_id="q-ans", arm_id="metadata", spec=spec,
        ),
        pair_result_from_metadata_ranking(
            corpus_metadata, query_id="q-neg", arm_id="metadata", spec=spec,
        ),
        pair_result_from_metadata_ranking(
            corpus_metadata, query_id="q-unk", arm_id="metadata", spec=spec,
        ),
        pair_result_from_metadata_ranking(
            corpus_metadata, query_id="q-ans", arm_id="metadata_forced_top_k_sensitivity", spec=spec,
        ),
        pair_result_from_metadata_ranking(
            corpus_metadata, query_id="q-neg", arm_id="metadata_forced_top_k_sensitivity", spec=spec,
        ),
        pair_result_from_metadata_ranking(
            None, query_id="q-unk", arm_id="metadata_forced_top_k_sensitivity", spec=spec,
            execution_status="FAILED", failure_code="SENSITIVITY_SKIPPED",
        ),
    )

    initial = run_study(spec, pairs, run_seed=b"Z" * 32)
    adjudicated = {}
    independent = {}
    for row in initial.private_resolvers:
        jid = row["judge_id"]
        if row["kind"] == "video":
            if row["video_id"] == "vid-1":
                adjudicated[jid] = {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"}
                independent[jid] = (
                    {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                    {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                )
            elif row["video_id"] == "vid-3":
                adjudicated[jid] = {"judgeability": "CANNOT_JUDGE", "usefulness": None}
                independent[jid] = (
                    {"judgeability": "CANNOT_JUDGE", "usefulness": None},
                    {"judgeability": "JUDGEABLE", "usefulness": "PARTLY_USEFUL"},
                )
            else:
                adjudicated[jid] = {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"}
                independent[jid] = (
                    {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
                    {"judgeability": "JUDGEABLE", "usefulness": "PARTLY_USEFUL"},
                )
        else:
            useful = row["video_id"] == "vid-1"
            adjudicated[jid] = {
                "judgeability": "JUDGEABLE",
                "useful": useful,
                "moment_usefulness": "USEFUL" if useful else "PARTLY_USEFUL",
            }
            independent[jid] = (
                {"judgeability": "JUDGEABLE", "usefulness": "USEFUL" if useful else "PARTLY_USEFUL"},
                {"judgeability": "JUDGEABLE", "usefulness": "PARTLY_USEFUL" if useful else "NOT_USEFUL"},
            )

    study_labels = freeze_study_labels(independent, adjudicated)
    assert isinstance(study_labels, StudyLabels)
    study = run_study(
        spec, pairs, run_seed=b"Z" * 32,
        adjudicated_labels=study_labels.adjudicated,
        independent_labels=study_labels,
    )
    assert study.primary_metrics_k5["paired_video_difference"]["status"] == "EVALUABLE_WITH_UNCERTAINTY"
    assert study.primary_metrics_k5["paired_video_difference"]["numerator"] == 1
    assert study.primary_metrics_k5["paired_video_difference"]["denominator"] == 3
    assert study.secondary_metrics_k1["paired_video_difference"]["value"] == Fraction(1, 3)
    assert study.secondary_metrics_k3["arm_metrics"]["semantic"]["per_query"]["q-ans"]["returned_video_count"] == 2
    assert study.secondary_metrics_k3["arm_metrics"]["semantic"]["per_query"]["q-ans"]["returned_moment_count"] == 3
    assert study.primary_metrics_k5["arm_metrics"]["semantic"]["abstention"]["numerator"] == 1
    assert study.primary_metrics_k5["arm_metrics"]["metadata"]["confirmed_no_match_completed_empty_rate"]["numerator"] == 1
    assert study.primary_metrics_k5["moment_ordinal_agreement"]["ordinal_weighted_agreement"]["LINEAR"]["status"] == "EVALUABLE"
    assert study.primary_metrics_k5["video_ordinal_agreement"]["ordinal_weighted_agreement"]["QUADRATIC"]["status"] == "EVALUABLE"
    assert any(row.status == "FAILED" and row.failure_code == "SENSITIVITY_SKIPPED" for row in study.ledger)
