import sys
import unittest
from dataclasses import fields, is_dataclass, replace
from fractions import Fraction
from types import MappingProxyType
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace

# Import the pure modules directly; package initialization imports unrelated runtimes.
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src" / "vip_fvs"))

from retrieval_study_adapter import MetadataVideo, StudyLabels, StudyQuery, TemporalCandidate, VideoCandidate
from retrieval_study_run import (
    ArmSpec,
    PairResult,
    StudyRunSpec,
    pair_result_from_metadata_ranking,
    pair_result_from_multi_source_retrieval,
    pair_result_from_personal_local_library_search,
    pair_result_from_personal_local_search,
    run_study,
)


def _spec():
    return StudyRunSpec(
        study_id="study-1",
        queries=(StudyQuery("q1", "find a person crossing"),),
        arms=(ArmSpec("semantic", "PRIMARY"), ArmSpec("metadata", "PRIMARY"),
              ArmSpec("metadata_forced_top_k_sensitivity", "SENSITIVITY")),
        source_snapshot_digest="a" * 64,
        corpus_manifest_digest="b" * 64,
        retrieval_config_digests=(("semantic", "c" * 64), ("metadata", "d" * 64),
                                  ("metadata_forced_top_k_sensitivity", "e" * 64)),
        model_tool_identity="fixture-semantic-v1",
        run_id="run-1",
    )


def _pair(arm, status="COMPLETED", videos=(), moments=(), abstained=False, failure_code=None, query_id="q1", spec=None):
    spec = spec or _spec()
    return PairResult(query_id, arm, status, tuple(videos), tuple(moments), abstained, failure_code,
                      spec.study_id, spec.run_id, spec.source_snapshot_digest,
                      spec.corpus_manifest_digest, dict(spec.retrieval_config_digests).get(arm),
                      spec.model_tool_identity)


class RetrievalStudyRunTests(unittest.TestCase):
    def test_generated_personal_local_hits_reach_scorer_and_empty_is_not_abstention(self):
        spec = _spec()
        hit = SimpleNamespace(rank=1, score=0.0, occurrence_id="occ1",
                              source_revision_id="source-r1", stream_index=0,
                              timebase_num=1001, timebase_den=30000,
                              start_pts=1001, end_pts_exclusive=2003,
                              window_fingerprint="wf")
        result = SimpleNamespace(snapshot_sha256="a" * 64, hits=(hit,))
        adapted = pair_result_from_personal_local_search(
            result, query_id="q1", arm_id="semantic", spec=spec,
            video_id_by_occurrence={"occ1": "video1"})
        self.assertEqual(adapted.execution_status, "COMPLETED")
        self.assertFalse(adapted.explicit_abstention)
        self.assertEqual(adapted.video_candidates[0].score, 0.0)
        self.assertEqual(adapted.temporal_candidates[0].start_pts, 1001)
        self.assertEqual(adapted.temporal_candidates[0].end_pts_exclusive, 2003)
        # The empty generated output is completed-empty; callers must not infer abstention.
        empty = SimpleNamespace(snapshot_sha256="a" * 64, hits=())
        empty_pair = pair_result_from_personal_local_search(
            empty, query_id="q1", arm_id="semantic", spec=spec,
            video_id_by_occurrence={})
        studied = run_study(spec, (empty_pair, _pair("metadata")), run_seed=b"S" * 32)
        self.assertEqual(studied.ledger[0].status, "COMPLETED_EMPTY")
        self.assertFalse(studied.ledger[0].explicit_abstention)

    def test_partial_judgments_are_recomputed_with_unjudged_candidates_retained(self):
        pairs = (_pair("semantic", videos=(
            VideoCandidate("s1", "semantic", "q1", "v1", "r1", 1),
            VideoCandidate("s2", "semantic", "q1", "v2", "r1", 2))),
            _pair("metadata"))
        initial = run_study(_spec(), pairs, run_seed=b"P" * 32)
        one_judge = next(row for row in initial.private_resolvers
                         if row["kind"] == "video" and row["video_id"] == "v1")["judge_id"]
        partial = run_study(_spec(), pairs, run_seed=b"P" * 32,
                            adjudicated_labels={one_judge: {"judgeability": "JUDGEABLE",
                                                           "usefulness": "USEFUL",
                                                           "moment_usefulness": 0}})
        metrics = partial.primary_metrics_k5["arm_metrics"]["semantic"]
        query_metrics = metrics["per_query"]["q1"]
        self.assertEqual(query_metrics["video_judgment_incomplete"], 1)
        self.assertEqual(query_metrics["video_useful_lower"], 1)
        self.assertEqual(query_metrics["video_useful_upper"], 2)

    def test_blind_presentation_round_trip_keeps_labels_out_and_recomputes(self):
        pairs = (_pair("semantic", videos=(VideoCandidate("s", "semantic", "q1", "v1", "r1", 1),)),
                 _pair("metadata"))
        first = run_study(_spec(), pairs, run_seed=b"R" * 32)
        exported_judgments = {row["judge_id"]: {"judgeability": "JUDGEABLE",
                                                 "usefulness": "USEFUL",
                                                 "moment_usefulness": 0}
                              for row in first.public_judgments}
        self.assertTrue(all("arm_id" not in row and "rank" not in row
                            for row in first.public_judgments))
        second = run_study(_spec(), pairs, run_seed=b"R" * 32,
                           adjudicated_labels=exported_judgments)
        self.assertEqual(second.primary_metrics_k5["paired_video_difference"]["denominator"], 1)

    def test_rejects_pair_result_with_missing_or_mismatched_execution_provenance(self):
        good = _pair("semantic")
        bad_pairs = (
            (replace(good, source_snapshot_digest="f" * 64), "PAIR_SOURCE_SNAPSHOT_MISMATCH"),
            (replace(good, corpus_manifest_digest="f" * 64), "PAIR_CORPUS_MANIFEST_MISMATCH"),
            (replace(good, retrieval_config_digest="f" * 64), "PAIR_RETRIEVAL_CONFIG_MISMATCH"),
            (replace(good, model_tool_identity="other-model"), "PAIR_MODEL_TOOL_IDENTITY_MISMATCH"),
            (replace(good, run_id="other-run"), "PAIR_RUN_IDENTITY_MISMATCH"),
            (replace(good, study_id="other-study"), "PAIR_STUDY_IDENTITY_MISMATCH"),
            (replace(good, source_snapshot_digest=None), "MISSING_EXECUTION_PROVENANCE"),
        )
        for pair, error in bad_pairs:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                run_study(_spec(), (pair,), run_seed=b"S" * 32)

    def test_sensitivity_reports_paired_semantic_vs_forced_top_k_oracle(self):
        spec = replace(_spec(), queries=(StudyQuery("q1", "find a person crossing"),
                                         StudyQuery("q2", "find a vehicle")))
        pairs = (
            _pair("semantic", videos=(VideoCandidate("s1", "semantic", "q1", "sv1", "r1", 1),)),
            _pair("metadata", videos=(VideoCandidate("m1", "metadata", "q1", "mv1", "r1", 1),)),
            _pair("metadata_forced_top_k_sensitivity", videos=(VideoCandidate("f1", "metadata_forced_top_k_sensitivity", "q1", "fv1", "r1", 1),)),
            _pair("semantic", videos=(VideoCandidate("s2", "semantic", "q2", "sv2", "r1", 1),), query_id="q2"),
            _pair("metadata", videos=(VideoCandidate("m2", "metadata", "q2", "mv2", "r1", 1),), query_id="q2"),
            _pair("metadata_forced_top_k_sensitivity", videos=(VideoCandidate("f2", "metadata_forced_top_k_sensitivity", "q2", "fv2", "r1", 1),), query_id="q2"),
        )
        initial = run_study(spec, pairs, run_seed=b"S" * 32)
        labels = {r["judge_id"]: {"judgeability": "JUDGEABLE",
                                  "usefulness": "USEFUL" if r["video_id"] in {"sv1", "mv2"} else "NOT_USEFUL",
                                  "moment_usefulness": 0} for r in initial.private_resolvers if r["kind"] == "video"}
        result = run_study(spec, pairs, run_seed=b"S" * 32, adjudicated_labels=labels)
        primary = result.primary_metrics_k5["paired_video_difference"]
        sensitivity = result.sensitivity_metrics_k5["paired_video_difference_semantic_vs_forced_top_k"]
        sensitivity_coverage = result.sensitivity_metrics_k5["paired_semantic_forced_top_k_coverage"]
        self.assertEqual((primary["numerator"], primary["denominator"], primary["value"]),
                         (0, 2, Fraction(0)))
        self.assertEqual((sensitivity["numerator"], sensitivity["denominator"], sensitivity["value"]),
                         (1, 2, Fraction(1, 2)))
        self.assertEqual((sensitivity_coverage["frozen_query_count"],
                          sensitivity_coverage["completed_paired_queries"],
                          sensitivity_coverage["not_evaluable_queries"]), (2, 2, 0))

    def test_result_artifact_digest_binds_content_and_nested_values_are_frozen(self):
        pairs = (_pair("semantic", videos=(VideoCandidate("sv", "semantic", "q1", "v1", "r1", 1),)),
                 _pair("metadata"))
        result = run_study(_spec(), pairs, run_seed=b"D" * 32)
        repeated = run_study(_spec(), pairs, run_seed=b"D" * 32)
        changed = run_study(_spec(), (_pair("semantic"), _pair("metadata")), run_seed=b"D" * 32)
        self.assertRegex(result.artifact_digest, r"^[0-9a-f]{64}$")
        self.assertEqual(result.artifact_digest, repeated.artifact_digest)
        self.assertNotEqual(result.artifact_digest, changed.artifact_digest)

        def assert_frozen(value):
            if is_dataclass(value):
                self.assertTrue(value.__dataclass_params__.frozen)
                for field in fields(value):
                    assert_frozen(getattr(value, field.name))
            elif isinstance(value, Mapping):
                self.assertIsInstance(value, MappingProxyType)
                for item in value.values():
                    assert_frozen(item)
            elif isinstance(value, (tuple, list)):
                self.assertIsInstance(value, tuple)
                for item in value:
                    assert_frozen(item)
            elif isinstance(value, (set, frozenset)):
                self.assertIsInstance(value, frozenset)
                for item in value:
                    assert_frozen(item)

        assert_frozen(result)

    def test_secret_seed_is_fixed_length_bytes_and_never_returned(self):
        with self.assertRaisesRegex(ValueError, "INVALID_RUN_SEED"):
            run_study(_spec(), (), run_seed="guessable-seed" * 4)
        with self.assertRaisesRegex(ValueError, "INVALID_RUN_SEED"):
            run_study(_spec(), (), run_seed=b"short")
        secret = bytes(range(32))
        pairs = (_pair("semantic", videos=(VideoCandidate("sv", "semantic", "q1", "v1", "r1", 1),)),
                 _pair("metadata"))
        result = run_study(_spec(), pairs, run_seed=secret)
        rendered_result = repr(result)
        self.assertNotIn(repr(secret), rendered_result)
        self.assertNotIn(secret.hex(), rendered_result)
        other_seed_result = run_study(_spec(), pairs, run_seed=bytes(reversed(range(32))))
        self.assertNotEqual(
            tuple(row["judge_id"] for row in result.public_judgments),
            tuple(row["judge_id"] for row in other_seed_result.public_judgments),
        )

    def test_materializes_complete_pair_universe_and_keeps_missing_distinct(self):
        result = run_study(_spec(), (
            _pair("semantic", videos=(VideoCandidate("s1", "semantic", "q1", "v1", "r1", 1, .9),)),
            _pair("metadata", "COMPLETED"),
        ), run_seed=b"S" * 32)
        self.assertEqual(tuple((r.query_id, r.arm_id, r.status) for r in result.ledger), (
            ("q1", "semantic", "COMPLETED_WITH_RESULTS"),
            ("q1", "metadata", "COMPLETED_EMPTY"),
            ("q1", "metadata_forced_top_k_sensitivity", "MISSING"),
        ))
        self.assertEqual(result.coverage["frozen_pair_count"], 3)
        self.assertEqual(result.coverage["completed_primary_pairs"], 2)

    def test_rejects_duplicate_unknown_and_inconsistent_pairs(self):
        with self.assertRaisesRegex(ValueError, "DUPLICATE_PAIR"):
            run_study(_spec(), (_pair("semantic"), _pair("semantic")), run_seed=b"S" * 32)
        with self.assertRaisesRegex(ValueError, "UNKNOWN_PAIR"):
            run_study(_spec(), (_pair("ghost"),), run_seed=b"S" * 32)
        with self.assertRaisesRegex(ValueError, "RESULTS_WITH_NONCOMPLETED_STATUS"):
            run_study(_spec(), (_pair("semantic", "FAILED", videos=(
                VideoCandidate("s1", "semantic", "q1", "v1", "r1", 1),),
                failure_code="RETRIEVAL_ERROR"),), run_seed=b"S" * 32)
        with self.assertRaisesRegex(ValueError, "DUPLICATE_STUDY_CANDIDATE_ID"):
            run_study(_spec(), (
                _pair("semantic", videos=(VideoCandidate("shared", "semantic", "q1", "v1", "r1", 1),)),
                _pair("metadata", videos=(VideoCandidate("shared", "metadata", "q1", "v2", "r2", 1),)),
            ), run_seed=b"S" * 32)

    def test_failed_not_run_and_explicit_abstention_remain_distinct(self):
        confirmed_no_match_spec = replace(_spec(), queries=(StudyQuery("q1", "confirmed absent", True),))
        result = run_study(confirmed_no_match_spec, (
            _pair("semantic", "FAILED", failure_code="RETRIEVAL_ERROR"),
            _pair("metadata", "COMPLETED", abstained=True),
            _pair("metadata_forced_top_k_sensitivity", "NOT_RUN"),
        ), run_seed=b"S" * 32)
        self.assertEqual(tuple(row.status for row in result.ledger),
                         ("FAILED", "EXPLICIT_ABSTENTION", "NOT_RUN"))
        self.assertEqual(result.ledger[0].failure_code, "RETRIEVAL_ERROR")
        self.assertEqual(result.primary_metrics_k5["paired_video_difference"]["denominator"], 0)
        self.assertEqual(result.primary_metrics_k5["arm_metrics"]["metadata"]["abstention"]["numerator"], 1)

    def test_answerable_abstention_is_counted_as_false_abstention(self):
        spec = replace(_spec(), query_answerability=(("q1", "ANSWERABLE"),))
        result = run_study(spec, (
            _pair("semantic", "COMPLETED"),
            _pair("metadata", "COMPLETED", abstained=True),
        ), run_seed=b"S" * 32)
        self.assertEqual(result.primary_metrics_k5["arm_metrics"]["metadata"]["false_abstention"]["numerator"], 1)

    def test_public_judgment_export_is_blinded_and_seeded_order_is_deterministic(self):
        moments = (
            TemporalCandidate("s1", "semantic", "q1", "v1", "occ1", "r1", "stream-0", 1, 25,
                              250, 300, 1, .9, "private/locator"),
        )
        pairs = (_pair("semantic", videos=(VideoCandidate("s1v", "semantic", "q1", "v1", "r1", 1, .9),),
                       moments=moments), _pair("metadata"))
        first = run_study(_spec(), pairs, run_seed=b"S" * 32)
        again = run_study(_spec(), pairs, run_seed=b"S" * 32)
        self.assertEqual(first.public_judgments, again.public_judgments)
        self.assertTrue(first.public_judgments)
        # Query text is intentionally visible so judges can assess relevance;
        # the study blinds arm, rank, score, source identity, and locator.
        self.assertEqual({row["query_id"] for row in first.public_judgments}, {"q1"})
        self.assertEqual({row["query"] for row in first.public_judgments}, {"find a person crossing"})
        forbidden = {"arm_id", "rank", "score", "video_id", "source_revision_id", "locator",
                     "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den", "labels"}
        for row in first.public_judgments:
            self.assertFalse(forbidden.intersection(row))
            self.assertIsNone(row["video_label"])
            self.assertIsNone(row["moment_label"])
        moment_resolver = next(row for row in first.private_resolvers if row["kind"] == "moment")
        self.assertEqual((moment_resolver["source_occurrence_id"], moment_resolver["source_revision_id"],
                          moment_resolver["stream_id"], moment_resolver["timebase_num"],
                          moment_resolver["timebase_den"], moment_resolver["start_pts"],
                          moment_resolver["end_pts_exclusive"]), ("occ1", "r1", "stream-0", 1, 25, 250, 300))
        self.assertEqual(first.provenance["source_snapshot_digest"], "a" * 64)
        with self.assertRaises(TypeError):
            first.coverage["frozen_pair_count"] = 0
        with self.assertRaises(TypeError):
            first.private_resolvers[0]["video_id"] = "rewritten"

    def test_invalid_source_timebase_and_pts_interval_are_rejected(self):
        base = TemporalCandidate("bad", "semantic", "q1", "v1", "occ1", "r1", "stream-0",
                                 1, 25, 250, 300, 1, .9, "private/locator")
        for invalid, expected_error in (
            (replace(base, timebase_den=0), "INVALID_CANONICAL_TIMEBASE"),
            (replace(base, end_pts_exclusive=250), "INVALID_HALF_OPEN_PTS_INTERVAL"),
        ):
            with self.subTest(expected_error=expected_error):
                with self.assertRaisesRegex(ValueError, expected_error):
                    run_study(_spec(), (_pair("semantic", moments=(invalid,)), _pair("metadata")),
                              run_seed=b"S" * 32)

    def test_sensitivity_does_not_change_primary_denominator_or_metrics(self):
        base = (_pair("semantic"), _pair("metadata"))
        extra = (*base, _pair("metadata_forced_top_k_sensitivity", videos=(
            VideoCandidate("forced", "metadata_forced_top_k_sensitivity", "q1", "v2", "r2", 1, .1),)))
        a = run_study(_spec(), base, run_seed=b"S" * 32)
        b = run_study(_spec(), extra, run_seed=b"S" * 32)
        self.assertEqual(a.primary_metrics_k5, b.primary_metrics_k5)
        self.assertEqual(a.coverage["primary_pair_universe"], b.coverage["primary_pair_universe"])

    def test_accepts_frozen_adjudicated_labels_and_is_reproducible(self):
        initial = run_study(_spec(), (_pair("semantic", videos=(
            VideoCandidate("sv", "semantic", "q1", "v1", "r1", 1, .9),)), _pair("metadata")),
            run_seed=b"S" * 32)
        labels = {row["judge_id"]: {"judgeability": "JUDGEABLE", "usefulness": "USEFUL",
                                    "moment_usefulness": 1}
                  for row in initial.private_resolvers if row["kind"] == "video"}
        first = run_study(_spec(), (_pair("semantic", videos=(
            VideoCandidate("sv", "semantic", "q1", "v1", "r1", 1, .9),)), _pair("metadata")),
            run_seed=b"S" * 32, adjudicated_labels=labels)
        again = run_study(_spec(), (_pair("semantic", videos=(
            VideoCandidate("sv", "semantic", "q1", "v1", "r1", 1, .9),)), _pair("metadata")),
            run_seed=b"S" * 32, adjudicated_labels=labels)
        self.assertEqual(first.primary_metrics_k5, again.primary_metrics_k5)
        self.assertNotEqual(initial.primary_metrics_k5, first.primary_metrics_k5)

    def test_two_query_numerical_oracle_and_no_match_denominators(self):
        spec = StudyRunSpec(
            "oracle", (StudyQuery("q-answerable", "person crossing"),
                       StudyQuery("q-no-match", "confirmed absent", True)),
            (ArmSpec("semantic", "PRIMARY"), ArmSpec("metadata", "PRIMARY"),
             ArmSpec("metadata_forced_top_k_sensitivity", "SENSITIVITY")),
            "a" * 64, "b" * 64,
            (("semantic", "c" * 64), ("metadata", "d" * 64),
             ("metadata_forced_top_k_sensitivity", "e" * 64)), "fixture-v1", "oracle-run")
        pairs = (
            _pair("semantic", videos=(VideoCandidate("sa", "semantic", "q-answerable", "vs", "r1", 1),), query_id="q-answerable", spec=spec),
            _pair("metadata", videos=(VideoCandidate("ma", "metadata", "q-answerable", "vm", "r1", 1),), query_id="q-answerable", spec=spec),
            _pair("semantic", query_id="q-no-match", spec=spec),
            _pair("metadata", videos=(VideoCandidate("mn", "metadata", "q-no-match", "vn", "r1", 1),), query_id="q-no-match", spec=spec),
        )
        initial = run_study(spec, pairs, run_seed=b"N" * 32)
        labels = {}
        for resolver in initial.private_resolvers:
            labels[resolver["judge_id"]] = {
                "judgeability": "JUDGEABLE",
                "usefulness": "NOT_USEFUL" if resolver["video_id"] in {"vm", "vn"} else "USEFUL",
                "moment_usefulness": 0,
            }
        result = run_study(spec, pairs, run_seed=b"N" * 32, adjudicated_labels=labels)
        paired = result.primary_metrics_k5["paired_video_difference"]
        self.assertEqual((paired["numerator"], paired["denominator"], paired["value"]), (1, 2, Fraction(1, 2)))
        semantic = result.primary_metrics_k5["arm_metrics"]["semantic"]
        metadata = result.primary_metrics_k5["arm_metrics"]["metadata"]
        self.assertEqual((semantic["confirmed_no_match_any_result_rate"]["numerator"],
                          semantic["confirmed_no_match_any_result_rate"]["denominator"]), (0, 1))
        self.assertEqual((metadata["confirmed_no_match_any_result_rate"]["numerator"],
                          metadata["confirmed_no_match_any_result_rate"]["denominator"]), (1, 1))
        self.assertEqual((semantic["confirmed_no_match_judged_useful_rate"]["numerator"],
                          semantic["confirmed_no_match_judged_useful_rate"]["denominator"]), (0, 5))
        self.assertEqual((metadata["confirmed_no_match_judged_useful_rate"]["numerator"],
                          metadata["confirmed_no_match_judged_useful_rate"]["denominator"]), (0, 5))

    def test_pair_result_from_personal_local_library_search_pooling_empty_abstention_failure(self):
        import hashlib
        from vip_fvs.personal_local_library_search import (
            PersonalLocalLibrarySearchHit,
            PersonalLocalLibrarySearchResult,
        )

        spec = replace(_spec(), query_answerability=(("q1", "ANSWERABLE"),))
        query_sha = hashlib.sha256(b"find a person crossing").hexdigest()
        compat_sha = "f" * 64
        hits = (
            PersonalLocalLibrarySearchHit(
                rank=1, score=0.95, generation_id="g1", revision_id="vr1", row_id=0,
                expected_ordinal=0, window_fingerprint="wf-1", occurrence_id="occ-a",
                source_revision_id="src-a", source_sha256="1" * 64, stream_index=0,
                start_pts=100, end_pts_exclusive=200, timebase_num=1, timebase_den=30,
                processor_receipt={}, policy={},
            ),
            PersonalLocalLibrarySearchHit(
                rank=2, score=0.95, generation_id="g1", revision_id="vr1", row_id=1,
                expected_ordinal=1, window_fingerprint="wf-2", occurrence_id="occ-a",
                source_revision_id="src-a", source_sha256="1" * 64, stream_index=0,
                start_pts=300, end_pts_exclusive=400, timebase_num=1, timebase_den=30,
                processor_receipt={}, policy={},
            ),
            PersonalLocalLibrarySearchHit(
                rank=3, score=0.80, generation_id="g2", revision_id="vr2", row_id=0,
                expected_ordinal=0, window_fingerprint="wf-3", occurrence_id="occ-b",
                source_revision_id="src-b", source_sha256="2" * 64, stream_index=0,
                start_pts=50, end_pts_exclusive=150, timebase_num=1, timebase_den=25,
                processor_receipt={}, policy={},
            ),
        )
        result = PersonalLocalLibrarySearchResult(
            query_id="lib-q-1", snapshot_sha256="a" * 64,
            query_sha256=query_sha, compatibility_sha256=compat_sha, hits=hits,
        )
        adapted = pair_result_from_personal_local_library_search(
            result, query_id="q1", arm_id="semantic", spec=spec,
            video_id_by_occurrence={"occ-a": "vid-a", "occ-b": "vid-b"},
            expected_compatibility_sha256=compat_sha,
        )
        self.assertEqual([c.rank for c in adapted.temporal_candidates], [1, 2, 3])
        self.assertEqual([(c.video_id, c.rank) for c in adapted.video_candidates],
                         [("vid-a", 1), ("vid-b", 2)])

        empty = PersonalLocalLibrarySearchResult(
            query_id="lib-q-2", snapshot_sha256="a" * 64,
            query_sha256=query_sha, compatibility_sha256=compat_sha, hits=(),
        )
        empty_pair = pair_result_from_personal_local_library_search(
            empty, query_id="q1", arm_id="semantic", spec=spec, video_id_by_occurrence={},
        )
        abstained_pair = pair_result_from_personal_local_library_search(
            empty, query_id="q1", arm_id="semantic", spec=spec,
            video_id_by_occurrence={}, explicit_abstention=True,
        )
        failed_pair = pair_result_from_personal_local_library_search(
            None, query_id="q1", arm_id="semantic", spec=spec,
            video_id_by_occurrence={}, execution_status="FAILED",
            failure_code="LIBRARY_QUERY_DEADLINE_EXCEEDED",
        )
        self.assertEqual(empty_pair.execution_status, "COMPLETED")
        self.assertFalse(empty_pair.explicit_abstention)
        self.assertTrue(abstained_pair.explicit_abstention)
        self.assertEqual((failed_pair.execution_status, failed_pair.failure_code),
                         ("FAILED", "LIBRARY_QUERY_DEADLINE_EXCEEDED"))

    def test_pair_result_from_personal_local_library_search_rejections(self):
        import hashlib
        from vip_fvs.personal_local_library_search import (
            PersonalLocalLibrarySearchHit,
            PersonalLocalLibrarySearchResult,
        )

        spec = _spec()
        query_sha = hashlib.sha256(b"find a person crossing").hexdigest()
        base_hit = PersonalLocalLibrarySearchHit(
            rank=1, score=0.5, generation_id="g1", revision_id="vr1", row_id=0,
            expected_ordinal=0, window_fingerprint="wf-1", occurrence_id="occ-a",
            source_revision_id="src-a", source_sha256="1" * 64, stream_index=0,
            start_pts=10, end_pts_exclusive=20, timebase_num=1, timebase_den=30,
            processor_receipt={}, policy={},
        )
        base_res = PersonalLocalLibrarySearchResult(
            query_id="lib-q", snapshot_sha256="a" * 64,
            query_sha256=query_sha, compatibility_sha256="c" * 64, hits=(base_hit,),
        )
        with self.assertRaisesRegex(ValueError, "PAIR_QUERY_DIGEST_MISMATCH"):
            pair_result_from_personal_local_library_search(
                replace(base_res, query_sha256="0" * 64),
                query_id="q1", arm_id="semantic", spec=spec,
                video_id_by_occurrence={"occ-a": "vid-a"},
            )
        with self.assertRaisesRegex(ValueError, "PAIR_COMPATIBILITY_DIGEST_MISMATCH"):
            pair_result_from_personal_local_library_search(
                base_res, query_id="q1", arm_id="semantic", spec=spec,
                video_id_by_occurrence={"occ-a": "vid-a"},
                expected_compatibility_sha256="9" * 64,
            )
        with self.assertRaisesRegex(ValueError, "INVALID_EVIDENCE_CLASS"):
            pair_result_from_personal_local_library_search(
                replace(base_res, hits=(replace(base_hit, evidence_class="NOT_OBSERVED"),)),
                query_id="q1", arm_id="semantic", spec=spec,
                video_id_by_occurrence={"occ-a": "vid-a"},
            )
        with self.assertRaisesRegex(ValueError, "INVALID_OR_OUT_OF_ORDER_HIT_RANK"):
            pair_result_from_personal_local_library_search(
                replace(base_res, hits=(replace(base_hit, rank=2), replace(base_hit, rank=1))),
                query_id="q1", arm_id="semantic", spec=spec,
                video_id_by_occurrence={"occ-a": "vid-a"},
            )
        with self.assertRaisesRegex(ValueError, "STUDY_VIDEO_IDENTITY_MISSING"):
            pair_result_from_personal_local_library_search(
                base_res, query_id="q1", arm_id="semantic", spec=spec,
                video_id_by_occurrence={},
            )

    def test_pair_result_from_multi_source_retrieval_point_interval_and_rejections(self):
        from vip_fvs.multi_source_retrieval import (
            MultiSourceRetrievalCandidate,
            MultiSourceRetrievalResult,
        )

        spec = replace(_spec(), query_answerability=(("q1", "ANSWERABLE"),))
        point_cand = MultiSourceRetrievalCandidate(
            query="find a person crossing", rank=1, score=0.88,
            revision_id="rev-1", content_id="cnt-1", source_path="/private/a.mp4",
            source_sha256="1" * 64, generation_id="gen-1", space_id="space-1",
            source_sample_pts=120, source_timebase_num=1, source_timebase_den=30,
            timestamp_human="00:00:04.000", thumbnail_path=None,
            thumbnail_status="NOT_OBSERVED", candidate_type="POINT",
            evidence_class="MATCHED", occurrence_id="occ-1",
            occurrence_identity_state="VERIFIED", selected_stream_index=0,
            stream_attribution_state="VERIFIED", interval_availability="UNAVAILABLE",
        )
        interval_cand = MultiSourceRetrievalCandidate(
            query="find a person crossing", rank=2, score=0.77,
            revision_id="rev-2", content_id="cnt-2", source_path="/private/b.mp4",
            source_sha256="2" * 64, generation_id="gen-1", space_id="space-1",
            source_sample_pts=90, source_timebase_num=1, source_timebase_den=30,
            timestamp_human="00:00:03.000", thumbnail_path=None,
            thumbnail_status="NOT_OBSERVED", candidate_type="INTERVAL",
            evidence_class="MATCHED", occurrence_id="occ-2",
            occurrence_identity_state="VERIFIED", selected_stream_index=0,
            stream_attribution_state="VERIFIED", interval_availability="AVAILABLE",
            interval_start_pts=60, interval_end_pts_exclusive=120,
            interval_timebase_num=1, interval_timebase_den=30,
            interval_provenance="RETRIEVAL_WINDOW",
        )
        ms_result = MultiSourceRetrievalResult(
            manifest_digest="b" * 64, generation_id="gen-1", space_id="space-1",
            candidates=(point_cand, interval_cand),
        )
        adapted = pair_result_from_multi_source_retrieval(
            ms_result, query_id="q1", arm_id="semantic", spec=spec,
            video_id_by_occurrence={"occ-1": "vid-1", "occ-2": "vid-2"},
        )
        self.assertEqual(len(adapted.video_candidates), 2)
        self.assertEqual(len(adapted.temporal_candidates), 1)
        self.assertEqual((adapted.temporal_candidates[0].video_id, adapted.temporal_candidates[0].start_pts,
                          adapted.temporal_candidates[0].end_pts_exclusive), ("vid-2", 60, 120))
        self.assertNotIn("/private/", adapted.temporal_candidates[0].locator)

        with self.assertRaisesRegex(ValueError, "INVALID_EVIDENCE_CLASS"):
            pair_result_from_multi_source_retrieval(
                replace(ms_result, candidates=(replace(point_cand, evidence_class="NOT_OBSERVED"),)),
                query_id="q1", arm_id="semantic", spec=spec,
                video_id_by_occurrence={"occ-1": "vid-1"},
            )
        with self.assertRaisesRegex(ValueError, "PAIR_CORPUS_MANIFEST_MISMATCH"):
            pair_result_from_multi_source_retrieval(
                replace(ms_result, manifest_digest="9" * 64),
                query_id="q1", arm_id="semantic", spec=spec,
                video_id_by_occurrence={"occ-1": "vid-1", "occ-2": "vid-2"},
            )
        with self.assertRaisesRegex(ValueError, "MULTI_SOURCE_QUERY_MISMATCH"):
            pair_result_from_multi_source_retrieval(
                replace(ms_result, candidates=(replace(point_cand, query="wrong query"),)),
                query_id="q1", arm_id="semantic", spec=spec,
                video_id_by_occurrence={"occ-1": "vid-1"},
            )

    def test_pair_result_from_metadata_ranking_and_top1_top3_secondary_diagnostics(self):
        spec = replace(
            _spec(),
            queries=(
                StudyQuery("q1", "person crossing"),
                StudyQuery("q2", "absent tiger", True),
            ),
            query_answerability=(("q1", "ANSWERABLE"), ("q2", "CONFIRMED_NO_MATCH")),
            gallery_size=5,
            require_complete_query_answerability=True,
        )
        videos = (
            MetadataVideo("v1", "r1", title="stage lights"),
            MetadataVideo("v2", "r1", title="person stage"),
            MetadataVideo("v3", "r1", title="crossing hall"),
            MetadataVideo("v4", "r1", title="person crossing alley"),
            MetadataVideo("v5", "r1", title="outdoor rehearsal"),
        )
        # Semantic places v4 (the truly useful video) at rank 1; metadata matches v4 at rank 1
        # if both tokens match, so use distinct lexical ordering to separate Top-1/Top-3 vs Top-5:
        meta_q1_videos = (
            MetadataVideo("v1", "r1", title="person crossing stage"),   # matches 2 -> rank 1 (NOT_USEFUL)
            MetadataVideo("v2", "r1", title="person"),                  # matches 1 -> rank 2 (NOT_USEFUL)
            MetadataVideo("v3", "r1", title="crossing"),                # matches 1 -> rank 3 (NOT_USEFUL)
            MetadataVideo("v4", "r1", title="person alley"),            # matches 1 -> rank 4 (USEFUL!)
            MetadataVideo("v5", "r1", title="empty scene"),             # matches 0 -> excluded in MATCHES_ONLY
        )
        meta_q1 = pair_result_from_metadata_ranking(meta_q1_videos, query_id="q1", arm_id="metadata", spec=spec)
        meta_q2 = pair_result_from_metadata_ranking(meta_q1_videos, query_id="q2", arm_id="metadata", spec=spec)
        forced_q1 = pair_result_from_metadata_ranking(
            meta_q1_videos, query_id="q1", arm_id="metadata_forced_top_k_sensitivity", spec=spec,
        )
        forced_q2 = pair_result_from_metadata_ranking(
            meta_q1_videos, query_id="q2", arm_id="metadata_forced_top_k_sensitivity", spec=spec,
        )
        self.assertEqual([c.video_id for c in meta_q1.video_candidates], ["v1", "v2", "v3", "v4"])
        self.assertEqual(meta_q2.video_candidates, ())
        self.assertEqual(len(forced_q2.video_candidates), 5)

        sem_q1 = _pair("semantic", query_id="q1", spec=spec, videos=(
            VideoCandidate("sv4", "semantic", "q1", "v4", "r1", 1, 0.99),
        ))
        sem_q2 = _pair("semantic", query_id="q2", spec=spec)
        pairs = (sem_q1, meta_q1, forced_q1, sem_q2, meta_q2, forced_q2)
        initial = run_study(spec, pairs, run_seed=b"G" * 32)
        adjudicated = {
            row["judge_id"]: {
                "judgeability": "JUDGEABLE",
                "usefulness": "USEFUL" if row["video_id"] == "v4" else "NOT_USEFUL",
            }
            for row in initial.private_resolvers
        }
        result = run_study(spec, pairs, run_seed=b"G" * 32, adjudicated_labels=adjudicated)
        # Top-5 primary endpoint sees v4 in both semantic (rank 1) and metadata (rank 4) -> diff = 0
        self.assertEqual(result.primary_metrics_k5["paired_video_difference"]["value"], Fraction(0))
        # Top-1 and Top-3 secondary diagnostics discriminate (semantic=1, metadata=0 on q1 -> diff = 1/2)
        self.assertEqual(result.secondary_metrics_k1["paired_video_difference"]["value"], Fraction(1, 2))
        self.assertEqual(result.secondary_metrics_k3["paired_video_difference"]["value"], Fraction(1, 2))
        self.assertEqual(result.secondary_metrics_k1["gallery_size"], 5)
        self.assertEqual(
            result.secondary_metrics_k3["arm_metrics"]["metadata"]["per_query"]["q1"]["returned_video_count"],
            3,
        )
        self.assertEqual(result.provenance["gallery_size"], 5)
        self.assertTrue(result.provenance["query_answerability_complete"])
        self.assertEqual(
            result.sensitivity_metrics_k1["paired_video_difference_semantic_vs_forced_top_k"]["value"],
            Fraction(1, 2),
        )

    def test_rejects_partial_or_missing_required_query_answerability(self):
        partial = replace(
            _spec(),
            queries=(StudyQuery("q1", "a"), StudyQuery("q2", "b")),
            query_answerability=(("q1", "ANSWERABLE"),),
        )
        with self.assertRaisesRegex(ValueError, "INCOMPLETE_QUERY_ANSWERABILITY"):
            run_study(partial, (), run_seed=b"A" * 32)
        required = replace(_spec(), require_complete_query_answerability=True)
        with self.assertRaisesRegex(ValueError, "INCOMPLETE_QUERY_ANSWERABILITY"):
            run_study(required, (), run_seed=b"A" * 32)

    def test_run_study_independent_labels_weighted_kappa_and_cluster_dedup(self):
        spec = replace(_spec(), query_answerability=(("q1", "ANSWERABLE"),))
        # Overlapping moments on semantic & metadata cluster into 1 shared moment judge_id,
        # plus 1 distinct moment judge_id, and 1 pooled video judge_id.
        pairs = (
            _pair(
                "semantic", spec=spec,
                videos=(VideoCandidate("sv1", "semantic", "q1", "v1", "r1", 1, 0.9),),
                moments=(
                    TemporalCandidate("sm1", "semantic", "q1", "v1", "occ1", "r1",
                                      "stream:0", 1, 30, 0, 30, 1, 0.9, "wf1"),
                    TemporalCandidate("sm2", "semantic", "q1", "v1", "occ1", "r1",
                                      "stream:0", 1, 30, 100, 130, 2, 0.8, "wf2"),
                ),
            ),
            _pair(
                "metadata", spec=spec,
                videos=(VideoCandidate("mv1", "metadata", "q1", "v1", "r1", 1, 1.0),),
                moments=(
                    TemporalCandidate("mm1", "metadata", "q1", "v1", "occ1", "r1",
                                      "stream:0", 1, 30, 0, 30, 1, 0.7, "wf1"),
                ),
            ),
        )
        initial = run_study(spec, pairs, run_seed=b"K" * 32)
        moment_resolvers = [r for r in initial.private_resolvers if r["kind"] == "moment"]
        video_resolver = next(r for r in initial.private_resolvers if r["kind"] == "video")
        self.assertEqual(len(moment_resolvers), 2)
        m_clustered = next(r for r in moment_resolvers if len(r["member_ids"]) == 2)
        m_single = next(r for r in moment_resolvers if len(r["member_ids"]) == 1)

        adjudicated = {
            video_resolver["judge_id"]: {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
            m_clustered["judge_id"]: {"judgeability": "JUDGEABLE", "useful": True, "moment_usefulness": 2},
            m_single["judge_id"]: {"judgeability": "JUDGEABLE", "useful": False, "moment_usefulness": 0},
        }
        independent = {
            video_resolver["judge_id"]: (
                {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
            ),
            m_clustered["judge_id"]: (
                {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                {"judgeability": "JUDGEABLE", "usefulness": "PARTLY_USEFUL"},
            ),
            m_single["judge_id"]: (
                {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
                {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
            ),
        }
        result = run_study(
            spec, pairs, run_seed=b"K" * 32,
            adjudicated_labels=adjudicated,
            independent_labels=independent,
        )
        # Clustered moment (2 candidates) must count once, giving valid_pair_count == 2, not 3!
        counts = result.primary_metrics_k5["ordinal_agreement_counts"]
        self.assertEqual(counts["valid_pair_count"], 2)
        self.assertEqual(
            result.primary_metrics_k5["ordinal_weighted_agreement"]["LINEAR"]["weighted_kappa"],
            Fraction(1, 2),
        )
        self.assertEqual(
            result.primary_metrics_k5["moment_ordinal_agreement"]["ordinal_weighted_agreement"]["QUADRATIC"]["weighting"],
            "QUADRATIC",
        )
        self.assertEqual(
            result.primary_metrics_k5["video_ordinal_agreement"]["judgeability_agreement"]["numerator"],
            1,
        )
        self.assertEqual(len(result.independent_labels), 3)

        with self.assertRaisesRegex(ValueError, "UNKNOWN_INDEPENDENT_LABEL"):
            run_study(spec, pairs, run_seed=b"K" * 32,
                      independent_labels={"ghost": independent[m_single["judge_id"]]})
        with self.assertRaisesRegex(ValueError, "ORDINAL_LABEL_ON_UNJUDGEABLE_PAIR"):
            run_study(spec, pairs, run_seed=b"K" * 32, independent_labels={
                m_single["judge_id"]: (
                    {"judgeability": "CANNOT_JUDGE", "usefulness": "USEFUL"},
                    {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                ),
            })


if __name__ == "__main__":
    unittest.main()
