"""Generated A12 -> B22 -> C21 retrieval-to-study composition regression."""

from __future__ import annotations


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
