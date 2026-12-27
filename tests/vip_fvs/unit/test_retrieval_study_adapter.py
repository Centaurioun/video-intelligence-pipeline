from dataclasses import replace
from fractions import Fraction
import unittest
import sys
from pathlib import Path
from types import SimpleNamespace

# Import the pure module directly so test collection does not trigger unrelated
# eager runtime imports from vip_fvs.__init__.
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src" / "vip_fvs"))
from retrieval_study_adapter import (
    MetadataVideo,
    StudyQuery,
    TemporalCandidate,
    build_judgment_bundles,
    cluster_moments,
    freeze_study_labels,
    localization_overlap,
    recompute_metrics,
    rank_metadata_videos,
    temporal_candidate_from_video_window_hit,
    VideoCandidate,
    video_candidates_from_metadata_ranking,
)


def _candidate(cid, start, end, *, arm="semantic", rank=1, **changes):
    values = dict(
        candidate_id=cid, arm_id=arm, query_id="q1", video_id="v1",
        source_occurrence_id="occ1", source_revision_id="rev1", stream_id="video:0",
        timebase_num=1, timebase_den=30, start_pts=start, end_pts_exclusive=end,
        rank=rank, score=0.99, locator=f"secret/{cid}",
    )
    values.update(changes)
    return TemporalCandidate(**values)


def _video_candidate(cid, arm, *, rank=1):
    return VideoCandidate(cid, arm, "q1", "v1", "rev1", rank, 0.8)


class RetrievalStudyAdapterTests(unittest.TestCase):
  def test_frozen_query_universe_counts_completed_empty_queries_in_fixed_k(self):
    queries = tuple(StudyQuery(f"q{i}", f"query {i}") for i in range(10))
    metrics = recompute_metrics(
        top_k=5,
        slots=tuple({"query_id": "q0", "arm_id": "semantic", "candidate_id": f"c{i}", "rank": i + 1}
                    for i in range(5)),
        labels={f"c{i}": {"judgeability": "JUDGEABLE", "useful": True,
                           "moment_usefulness": 2} for i in range(5)},
        queries=queries, query_ids=frozenset(q.query_id for q in queries),
        arms=("semantic",),
        execution_statuses={(q.query_id, "semantic"): "COMPLETED" for q in queries},
        query_answerability={q.query_id: "ANSWERABLE" for q in queries},
    )
    arm = metrics["arm_metrics"]["semantic"]
    self.assertEqual((arm["fixed_k_useful_yield"]["numerator"],
                      arm["fixed_k_useful_yield"]["denominator"]), (5, 50))
    self.assertEqual((arm["filled_slots"]["numerator"],
                      arm["unfilled_slots"]["numerator"]), (5, 45))
    self.assertEqual((arm["query_success"]["numerator"],
                      arm["query_success"]["denominator"]), (1, 10))

  def test_frozen_query_universe_preserves_all_empty_completed_arm(self):
    metrics = recompute_metrics(top_k=5, slots=(), labels={},
                                queries=(StudyQuery("q1", "one"), StudyQuery("q2", "two")),
                                query_ids=frozenset({"q1", "q2"}), arms=("semantic",),
                                execution_statuses={("q1", "semantic"): "COMPLETED",
                                                    ("q2", "semantic"): "COMPLETED"})
    arm = metrics["arm_metrics"]["semantic"]
    self.assertEqual(arm["fixed_k_useful_yield"]["denominator"], 10)
    self.assertEqual(arm["filled_slots"]["numerator"], 0)
    self.assertEqual(arm["unfilled_slots"]["numerator"], 10)

  def test_missing_execution_is_not_counted_as_completed_zero_result(self):
    metrics = recompute_metrics(top_k=5, slots=(), labels={},
                                queries=(StudyQuery("q1", "one"),), arms=("semantic",),
                                execution_statuses={("q1", "semantic"): "NOT_RUN"})
    arm = metrics["arm_metrics"]["semantic"]
    self.assertFalse(arm["execution_complete"])
    self.assertEqual(arm["fixed_k_useful_yield"]["status"], "NOT_EVALUABLE")
    self.assertEqual(arm["fixed_k_useful_yield"]["denominator"], 5)
    self.assertEqual(arm["per_query"]["q1"]["result_count"], None)

  def test_missing_label_and_cannot_judge_remain_distinct_with_conservative_bounds(self):
    metrics = recompute_metrics(top_k=2,
        slots=({"query_id": "q", "arm_id": "semantic", "candidate_id": "unjudged"},
               {"query_id": "q", "arm_id": "semantic", "candidate_id": "opaque"}),
        labels={"opaque": {"judgeability": "CANNOT_JUDGE", "useful": None,
                           "moment_usefulness": None}},
        arms=("semantic",), query_ids=frozenset({"q"}),
        execution_statuses={("q", "semantic"): "COMPLETED"})
    arm = metrics["arm_metrics"]["semantic"]
    self.assertEqual(arm["unjudgeable_count"], 1)
    self.assertEqual(arm["missing_label_count"], 1)
    self.assertEqual((arm["fixed_k_useful_yield"]["lower_numerator"],
                      arm["fixed_k_useful_yield"]["upper_numerator"]), (0, 2))

  def test_abstention_requires_completed_zero_result_execution(self):
    with self.assertRaisesRegex(ValueError, "INVALID_ABSTENTION_EXECUTION_STATE"):
      recompute_metrics(top_k=1, slots=(), labels={},
                        queries=(StudyQuery("q1", "one"),), arms=("semantic",),
                        execution_statuses={("q1", "semantic"): "FAILED"},
                        query_answerability={"q1": "ANSWERABLE"},
                        abstentions=frozenset({("q1", "semantic")}))

  def test_false_abstention_uses_answerable_truth_even_when_no_results_returned(self):
    metrics = recompute_metrics(
        top_k=1, slots=(), labels={},
        queries=(StudyQuery("answerable", "known in corpus"),),
        arms=("semantic",),
        execution_statuses={("answerable", "semantic"): "COMPLETED"},
        query_answerability={"answerable": "ANSWERABLE"},
        abstentions=frozenset({("answerable", "semantic")}),
    )
    arm = metrics["arm_metrics"]["semantic"]
    self.assertEqual(arm["false_abstention"]["numerator"], 1)

  def test_completed_empty_answerable_search_is_not_false_explicit_abstention(self):
    metrics = recompute_metrics(top_k=1, slots=(), labels={},
        queries=(StudyQuery("q", "answerable"),), arms=("semantic",),
        execution_statuses={("q", "semantic"): "COMPLETED"},
        query_answerability={"q": "ANSWERABLE"})
    arm = metrics["arm_metrics"]["semantic"]
    self.assertEqual(arm["false_abstention"]["numerator"], 0)
    self.assertEqual(arm["completed_empty_result_rate"]["numerator"], 1)
    self.assertEqual(arm["answerable_query_empty_result_failure"]["numerator"], 1)

  def test_execution_and_abstention_metrics_keep_distinct_states(self):
    queries = tuple(StudyQuery(f"q{i}", f"query {i}") for i in range(4))
    metrics = recompute_metrics(top_k=1, slots=(), labels={}, queries=queries,
        arms=("semantic",), execution_statuses={
            ("q0", "semantic"): "COMPLETED", ("q1", "semantic"): "COMPLETED",
            ("q2", "semantic"): "FAILED", ("q3", "semantic"): "NOT_RUN"},
        query_answerability={qid: "ANSWERABLE" for qid in ("q0", "q1", "q2", "q3")},
        abstentions=frozenset({("q1", "semantic")}))
    arm = metrics["arm_metrics"]["semantic"]
    self.assertEqual(arm["explicit_abstention_rate"]["numerator"], 1)
    self.assertEqual(arm["explicit_abstention_rate"]["status"], "NOT_EVALUABLE")
    self.assertEqual(arm["explicit_abstention_rate"]["denominator"], 4)
    self.assertEqual(arm["false_abstention"]["numerator"], 1)
    self.assertEqual(arm["answerable_query_empty_result_failure"]["numerator"], 1)
    self.assertEqual(arm["failed_execution_count"], 1)
    self.assertEqual(arm["missing_execution_count"], 1)

  def test_video_judgments_use_ordinal_scale_and_conservative_bounds(self):
    rankings = tuple({"kind": "video", "query_id": "q", "arm_id": arm,
        "video_id": f"v{i}", "source_revision_id": "r", "judge_id": f"j{i}", "rank": i + 1}
        for arm in ("semantic", "metadata") for i in range(3))
    judgments = {"j0": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                 "j1": {"judgeability": "JUDGEABLE", "usefulness": "PARTLY_USEFUL"},
                 "j2": {"judgeability": "CANNOT_JUDGE", "usefulness": None}}
    metrics = recompute_metrics(top_k=3, slots=(), labels={}, queries=(StudyQuery("q", "query"),),
        arms=("semantic", "metadata"),
        execution_statuses={("q", a): "COMPLETED" for a in ("semantic", "metadata")},
        video_rankings=rankings, video_judgments=judgments)
    arm = metrics["arm_metrics"]["semantic"]
    self.assertEqual(arm["video_useful_count"], 1)
    self.assertEqual(arm["video_partly_useful_count"], 1)
    self.assertEqual((arm["video_useful_lower_count"], arm["video_useful_upper_count"]), (1, 2))
    self.assertEqual(metrics["paired_video_by_query"]["q"]["status"], "EVALUABLE_WITH_UNCERTAINTY")
    self.assertEqual((metrics["paired_video_by_query"]["q"]["difference_lower"],
                      metrics["paired_video_by_query"]["q"]["difference_upper"]), (0, 0))

  def test_canonical_no_match_universe_and_incomplete_frozen_denominator(self):
    queries = (StudyQuery("q1", "confirmed"), StudyQuery("q2", "also confirmed"))
    metrics = recompute_metrics(top_k=2, slots=(), labels={}, queries=queries, arms=("semantic",),
        execution_statuses={("q1", "semantic"): "COMPLETED", ("q2", "semantic"): "NOT_RUN"},
        query_answerability={"q1": "CONFIRMED_NO_MATCH", "q2": "CONFIRMED_NO_MATCH"})
    arm = metrics["arm_metrics"]["semantic"]
    self.assertEqual(arm["confirmed_no_match_any_result_rate"]["status"], "NOT_EVALUABLE")
    self.assertEqual(arm["confirmed_no_match_any_result_rate"]["denominator"], 2)
    self.assertEqual(arm["confirmed_no_match_completed_empty_rate"]["denominator"], 2)

  def test_video_judgments_cannot_contradict_between_arms(self):
    rankings = tuple({"kind": "video", "query_id": "q", "arm_id": arm,
        "video_id": "v", "source_revision_id": "r", "judge_id": judge, "rank": 1}
        for arm, judge in (("semantic", "j1"), ("metadata", "j2")))
    with self.assertRaisesRegex(ValueError, "CONFLICTING_POOLED_VIDEO_LABELS"):
      recompute_metrics(top_k=1, slots=(), labels={}, query_ids=frozenset({"q"}),
          arms=("semantic", "metadata"), video_rankings=rankings,
          video_judgments={"j1": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                           "j2": {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"}})

  def test_no_match_classification_conflicts_are_rejected(self):
    with self.assertRaisesRegex(ValueError, "CONFLICTING_QUERY_ANSWERABILITY"):
      recompute_metrics(top_k=1, slots=(), labels={},
          queries=(StudyQuery("q", "query", True),), arms=("semantic",),
          query_answerability={"q": "ANSWERABLE"})

  def test_moment_endpoints_are_explicitly_not_applicable_without_localization(self):
    metrics = recompute_metrics(top_k=2, slots=(), labels={}, queries=(StudyQuery("q", "query"),),
        arms=("semantic", "metadata"),
        execution_statuses={("q", "semantic"): "COMPLETED", ("q", "metadata"): "COMPLETED"},
        metadata_has_moment_localization=False)
    self.assertEqual(metrics["arm_metrics"]["metadata"]["endpoint_applicability"]["moment_usefulness"], "NOT_APPLICABLE")
    self.assertEqual(metrics["arm_metrics"]["metadata"]["moment_usefulness"]["status"], "NOT_APPLICABLE")
    self.assertEqual(metrics["paired_moment_lift"]["status"], "NOT_APPLICABLE")

  def test_duplicate_rank_slots_and_conflicting_labels_are_rejected(self):
    with self.assertRaisesRegex(ValueError, "DUPLICATE_OR_INVALID_SLOT_RANK_OR_CANDIDATE"):
      recompute_metrics(top_k=2, arms=("semantic",),
                        slots=({"query_id": "q", "arm_id": "semantic", "candidate_id": "a", "rank": 1},
                               {"query_id": "q", "arm_id": "semantic", "candidate_id": "b", "rank": 1}),
                        labels={"a": {"useful": False, "moment_usefulness": 1},
                                "b": {"useful": False, "moment_usefulness": 1}})
    with self.assertRaisesRegex(ValueError, "CONFLICTING_USEFULNESS_BOOLEAN_AND_ORDINAL"):
      recompute_metrics(top_k=1, arms=("semantic",),
                        slots=({"query_id": "q", "arm_id": "semantic", "candidate_id": "a"},),
                        labels={"a": {"useful": True, "moment_usefulness": "PARTLY_USEFUL"}})

  def test_paired_video_endpoint_keeps_queries_with_two_empty_completed_arms(self):
    metrics = recompute_metrics(
        top_k=2, slots=(), labels={}, queries=(StudyQuery("q1", "one"),),
        arms=("semantic", "metadata"),
        execution_statuses={("q1", "semantic"): "COMPLETED",
                            ("q1", "metadata"): "COMPLETED"},
    )
    pair = metrics["paired_video_by_query"]["q1"]
    self.assertEqual(pair["status"], "EVALUABLE")
    self.assertEqual(pair["semantic_success"], 0)
    self.assertEqual(pair["metadata_success"], 0)

  def test_paired_video_includes_each_frozen_query_and_arm_results_are_separate(self):
    queries = (StudyQuery("q1", "find one"), StudyQuery("q2", "find two"))
    statuses = {(query.query_id, arm): "COMPLETED" for query in queries
                for arm in ("semantic", "metadata")}
    rankings = ({"kind": "video", "query_id": "q1", "arm_id": "semantic", "video_id": "v1",
                 "source_revision_id": "r1", "judge_id": "s1", "rank": 1},)
    metrics = recompute_metrics(top_k=1, slots=(), labels={}, queries=queries,
                                arms=("semantic", "metadata"), execution_statuses=statuses,
                                video_rankings=rankings, video_judgments={"s1": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"}})
    self.assertEqual(metrics["paired_video_by_query"]["q1"]["difference"], 1)
    self.assertEqual(metrics["paired_video_by_query"]["q2"]["difference"], 0)
    self.assertEqual(metrics["paired_video_difference"]["denominator"], 2)
    self.assertEqual(metrics["arm_metrics"]["semantic"]["per_query"]["q1"]["result_count"], 0)
    self.assertEqual(metrics["arm_metrics"]["metadata"]["execution_complete"], True)

  def test_approved_three_level_ordinal_scale_and_linear_weighted_agreement(self):
    labels = {
        "x": {"judgeability_labels": ("JUDGEABLE", "JUDGEABLE"),
              "usefulness_labels": ("USEFUL", "PARTLY_USEFUL")},
        "y": {"judgeability_labels": ("JUDGEABLE", "JUDGEABLE"),
              "usefulness_labels": ("NOT_USEFUL", "NOT_USEFUL")},
    }
    metrics = recompute_metrics(top_k=1, slots=(), labels=labels,
                                query_ids=frozenset({"q"}), arms=("semantic",), queries=())
    weighted = metrics["ordinal_weighted_agreement"]["LINEAR"]
    self.assertEqual(weighted["weighting"], "LINEAR")
    self.assertEqual(weighted["denominator"], 2)
    self.assertEqual(weighted["observed_weighted_agreement"], Fraction(3, 4))
    self.assertEqual(weighted["expected_weighted_agreement"], Fraction(1, 2))
    self.assertEqual(weighted["weighted_kappa"], Fraction(1, 2))
    self.assertEqual(metrics["ordinal_weighted_agreement"]["QUADRATIC"]["weighting"], "QUADRATIC")
    self.assertEqual(metrics["ordinal_agreement_counts"]["contingency_3x3"],
                     ((1, 0, 0), (0, 0, 0), (0, 1, 0)))
    self.assertEqual(metrics["ordinal_agreement_counts"]["valid_pair_count"], 2)
    self.assertEqual(metrics["ordinal_agreement_counts"]["excluded_pair_count"], 0)
    self.assertEqual(metrics["ordinal_agreement_designation"],
                     {"primary": "LINEAR", "sensitivity": ("QUADRATIC",)})

  def test_ordinal_kappa_degenerate_denominator_is_not_evaluable_and_excludes_cannot_judge(self):
    metrics = recompute_metrics(top_k=1, slots=(), labels={
        "same": {"judgeability_labels": ("JUDGEABLE", "JUDGEABLE"),
                 "usefulness_labels": ("USEFUL", "USEFUL")},
        "excluded": {"judgeability_labels": ("CANNOT_JUDGE", "JUDGEABLE"),
                     "usefulness_labels": (None, "PARTLY_USEFUL")},
    }, query_ids=frozenset({"q"}), arms=("semantic",))
    self.assertEqual(metrics["ordinal_weighted_agreement"]["LINEAR"]["status"], "NOT_EVALUABLE")
    self.assertEqual(metrics["ordinal_weighted_agreement"]["LINEAR"]["weighted_kappa"], None)
    self.assertEqual(metrics["ordinal_agreement_counts"]["valid_pair_count"], 1)
    self.assertEqual(metrics["ordinal_agreement_counts"]["excluded_pair_count"], 1)

  def test_metadata_ranking_is_deterministic_and_ignores_semantic_scores(self):
    videos = (
        MetadataVideo("v2", "r1", title="A dancer in rehearsal", semantic_score=1000.0),
        MetadataVideo("v1", "r1", description="A dancer rehearses", semantic_score=-1000.0),
        MetadataVideo("v3", "r1", title="Kitchen", semantic_score=1.0),
    )
    expected = rank_metadata_videos("DANCER", videos, top_k=3)
    self.assertEqual(expected, rank_metadata_videos("DANCER", tuple(reversed(videos)), top_k=3))
    self.assertEqual([row[0] for row in expected[:2]], ["v1", "v2"])
    self.assertEqual(expected, rank_metadata_videos(
        "DANCER", tuple(replace(v, semantic_score=-v.semantic_score) for v in videos), top_k=3
    ))
    unicode_rows = rank_metadata_videos("ＣＡＦÉ", (MetadataVideo("c", "r", tags=("café",)),), top_k=1)
    self.assertEqual(unicode_rows[0][3], 1)
    query = StudyQuery("q1", "DANCER", False)
    lexical = video_candidates_from_metadata_ranking(query, expected)
    self.assertTrue(all(row.arm_id == "metadata" and row.query_id == "q1" for row in lexical))
    self.assertEqual(len(lexical), 2)
    no_match_videos = (MetadataVideo("a", "r1", title="Dancing"), MetadataVideo("b", "r1", title="Kitchen"))
    primary_empty = rank_metadata_videos("astronomy", no_match_videos, top_k=2)
    forced = rank_metadata_videos("astronomy", no_match_videos, top_k=2,
                                  zero_match_policy="FORCED_TOP_K")
    matches_only = rank_metadata_videos("astronomy", no_match_videos, top_k=2,
                                        zero_match_policy="MATCHES_ONLY")
    self.assertEqual(primary_empty, ())
    self.assertEqual([row[3] for row in forced], [0, 0])
    self.assertEqual(matches_only, ())
    sensitivity = video_candidates_from_metadata_ranking(
        query, forced, arm_id="metadata_forced_top_k_sensitivity",
        zero_match_policy="FORCED_TOP_K")
    self.assertTrue(all(row.arm_id == "metadata_forced_top_k_sensitivity" for row in sensitivity))
    with self.assertRaisesRegex(ValueError, "FORCED_TOP_K_REQUIRES_SENSITIVITY_ARM_ID"):
      video_candidates_from_metadata_ranking(query, forced, zero_match_policy="FORCED_TOP_K")
    with self.assertRaisesRegex(ValueError, "ZERO_SCORE_IN_MATCHES_ONLY_RANKING"):
      video_candidates_from_metadata_ranking(query, forced[:1])
    with self.assertRaisesRegex(ValueError, "INVALID_METADATA_RANKING_ROW"):
      video_candidates_from_metadata_ranking(query, (("a", "r", 1, 1), ("b", "r", 1, 1)))
    fewer_than_k = rank_metadata_videos("rehearsal dancer", videos, top_k=5)
    more_than_k = rank_metadata_videos("dancer", videos + (
        MetadataVideo("v4", "r1", title="Dancer rehearsal"),
        MetadataVideo("v5", "r1", title="Dancer performance")), top_k=2)
    self.assertLess(len(fewer_than_k), 5)
    self.assertEqual(len(more_than_k), 2)


  def test_complete_link_does_not_collapse_nontransitive_abc_chain(self):
    # A-B and B-C each overlap half of the shorter window; A-C do not overlap.
    clusters = cluster_moments((_candidate("a", 0, 10), _candidate("b", 5, 15), _candidate("c", 10, 20)))
    self.assertEqual(sorted(cluster.member_ids for cluster in clusters), [("a", "b"), ("c",)])
    ab = next(cluster for cluster in clusters if len(cluster.member_ids) == 2)
    self.assertEqual((ab.start_pts, ab.end_pts_exclusive), (0, 15))
    self.assertEqual(ab.representative_id, "a")
    self.assertEqual(ab.duplicate_burden, 1)


  def test_exact_threshold_is_inclusive_and_input_permutation_invariant(self):
    candidates = (_candidate("a", 0, 10), _candidate("b", 5, 15))
    self.assertEqual(cluster_moments(candidates), cluster_moments(tuple(reversed(candidates))))
    self.assertEqual(cluster_moments(candidates)[0].member_ids, ("a", "b"))

  def test_cluster_tie_uses_canonical_member_tuple_and_span_limit(self):
    tied = (_candidate("a", 0, 10), _candidate("b", 5, 15),
            _candidate("c", 20, 30), _candidate("d", 25, 35))
    result = cluster_moments(tied)
    self.assertEqual(sorted(row.member_ids for row in result), [("a", "b"), ("c", "d")])
    span_blocked = (_candidate("a", 0, 10), _candidate("b", 5, 15), _candidate("c", 10, 20))
    self.assertEqual(len(cluster_moments(span_blocked)), 2)

  def test_rational_timebase_must_be_canonical(self):
    with self.assertRaisesRegex(ValueError, "CANONICAL_TIMEBASE"):
      cluster_moments((_candidate("a", 0, 10, timebase_num=2, timebase_den=60),))

  def test_video_window_adapter_preserves_and_requires_unambiguous_source_binding(self):
    hit = SimpleNamespace(
        occurrence_bindings=(SimpleNamespace(occurrence_id="occ1", source_revision_id="rev1"),),
        stream_index=2, timebase_num=1, timebase_den=30, start_pts=7, end_pts_exclusive=19,
        rank=4, score=0.75,
    )
    candidate = temporal_candidate_from_video_window_hit(
        hit, candidate_id="c", arm_id="semantic", query_id="q1", video_id="v1")
    self.assertEqual((candidate.source_occurrence_id, candidate.source_revision_id,
                      candidate.stream_id, candidate.start_pts, candidate.end_pts_exclusive),
                     ("occ1", "rev1", "stream:2", 7, 19))
    ambiguous = SimpleNamespace(**{**vars(hit), "occurrence_bindings": (
        SimpleNamespace(occurrence_id="occ1", source_revision_id="rev1"),
        SimpleNamespace(occurrence_id="occ2", source_revision_id="rev2"))})
    with self.assertRaisesRegex(ValueError, "AMBIGUOUS"):
      temporal_candidate_from_video_window_hit(
          ambiguous, candidate_id="c", arm_id="semantic", query_id="q1", video_id="v1")


  def test_temporal_candidates_with_different_source_identity_do_not_cluster(self):
    for change in [
    {"source_occurrence_id": "other-occ"}, {"source_revision_id": "other-rev"},
    {"stream_id": "audio:0"}, {"timebase_num": 1, "timebase_den": 25},
    ]:
      with self.subTest(change=change):
        self.assertEqual(len(cluster_moments((_candidate("a", 0, 10), _candidate("b", 0, 10, **change)))), 2)


  def test_invalid_or_zero_duration_intervals_are_rejected(self):
    for start, end, num, den in [(2, 2, 1, 30), (3, 2, 1, 30), (0, 10, 0, 30), (0, 10, 1, 0)]:
      with self.subTest(start=start, end=end, num=num, den=den):
        with self.assertRaises(ValueError):
          cluster_moments((_candidate("bad", start, end, timebase_num=num, timebase_den=den),))


  def test_duplicate_candidate_pool_shares_one_public_judgment_and_hides_private_fields(self):
    clusters = cluster_moments((_candidate("sem-1", 0, 10, arm="semantic", rank=1),
                                _candidate("meta-1", 0, 10, arm="metadata", rank=2)))
    query = StudyQuery("q1", "find a dancer", False)
    bundles = build_judgment_bundles(query, (_video_candidate("video-sem", "semantic"),
                                              _video_candidate("video-meta", "metadata", rank=2)), clusters,
                                     run_seed="A" * 32)
    self.assertEqual(len(bundles.public_records), 2)  # one video label and one exact moment label
    self.assertNotEqual(bundles.public_records[0]["judge_id"], bundles.public_records[1]["judge_id"])
    for record in bundles.public_records:
        self.assertEqual(set(record), {"judge_id", "query_id", "query", "kind", "video_label", "moment_label"})
        self.assertFalse({"arm_id", "rank", "score", "locator", "source_hash", "pts", "timebase"} & set(record))
    moment_ids = [r["judge_id"] for r in bundles.public_records if r["kind"] == "moment"]
    self.assertEqual(len(moment_ids), 1)
    self.assertEqual(len([r for r in bundles.private_rankings if r["candidate_id"] in {"sem-1", "meta-1"}]), 2)
    video_public_ids = [r["judge_id"] for r in bundles.public_records if r["kind"] == "video"]
    self.assertEqual(len(video_public_ids), 1)
    video_private = [r for r in bundles.private_rankings if r["candidate_id"].startswith("video-")]
    self.assertEqual({r["judge_id"] for r in video_private}, {video_public_ids[0]})
    resolver = next(r for r in bundles.private_resolvers if r["kind"] == "moment")
    self.assertEqual((resolver["start_pts"], resolver["end_pts_exclusive"]), (0, 10))
    self.assertEqual((resolver["representative_start_pts"], resolver["representative_end_pts_exclusive"]), (0, 10))

  def test_moment_judgment_identity_uses_representative_interval_not_cluster_span(self):
    singleton = cluster_moments((_candidate("a", 0, 10, rank=1),))
    merged = cluster_moments((_candidate("a", 0, 10, rank=1), _candidate("b", 5, 15, rank=2)))
    self.assertEqual((merged[0].start_pts, merged[0].end_pts_exclusive), (0, 15))
    query = StudyQuery("q1", "find a dancer", False)
    single_id = next(r["judge_id"] for r in build_judgment_bundles(query, (), singleton, run_seed="S" * 32).public_records
                     if r["kind"] == "moment")
    merged_id = next(r["judge_id"] for r in build_judgment_bundles(query, (), merged, run_seed="S" * 32).public_records
                     if r["kind"] == "moment")
    self.assertEqual(single_id, merged_id)


  def test_same_seed_is_reproducible_different_seed_separates_public_ids(self):
    clusters = cluster_moments((_candidate("a", 0, 10),))
    videos = (_video_candidate("video-sem", "semantic"), _video_candidate("video-meta", "metadata", rank=2))
    query = StudyQuery("q1", "find a dancer", False)
    a = build_judgment_bundles(query, videos, clusters, run_seed="A" * 32)
    self.assertEqual(a, build_judgment_bundles(query, videos, clusters, run_seed="A" * 32))
    b = build_judgment_bundles(query, videos, clusters, run_seed="B" * 32)
    self.assertTrue({r["judge_id"] for r in a.public_records}.isdisjoint(r["judge_id"] for r in b.public_records))
    with self.assertRaisesRegex(ValueError, "INVALID_RUN_SEED"):
      build_judgment_bundles(query, videos, clusters, run_seed="guessable")


  def test_zero_denominators_fixed_k_and_cannot_judge_are_reported_truthfully(self):
    metrics = recompute_metrics(top_k=3, slots=(
                                    {"query_id": "q1", "candidate_id": "a", "arm_id": "semantic"},
                                    {"query_id": "q1", "candidate_id": "b", "arm_id": "semantic"},
                                ),
                                labels={
                                    "a": {"judgeability": "CANNOT_JUDGE", "usefulness": None,
                                          "judgeability_labels": ("CANNOT_JUDGE", "JUDGEABLE"),
                                          "usefulness_labels": (None, "USEFUL")},
                                    "b": {"judgeability": "JUDGEABLE", "useful": False, "moment_usefulness": 1,
                                          "judgeability_labels": ("JUDGEABLE", "JUDGEABLE"),
                                          "usefulness_labels": ("NOT_USEFUL", "NOT_USEFUL")},
                                },
                                confirmed_no_match_queries=frozenset({"q2"}),
                                abstained_queries=frozenset({"q2"}), arms=("semantic",),
                                query_ids=frozenset({"q1", "q2"}),
                                execution_statuses={("q1", "semantic"): "COMPLETED",
                                                    ("q2", "semantic"): "COMPLETED"})
    arm = metrics["arm_metrics"]["semantic"]
    self.assertEqual((arm["filled_slots"]["numerator"], arm["filled_slots"]["denominator"]), (2, 6))
    self.assertEqual((arm["unfilled_slots"]["numerator"], arm["unfilled_slots"]["denominator"]), (4, 6))
    self.assertEqual(arm["judgeable_useful_fraction"]["denominator"], 1)
    self.assertEqual((metrics["ordinal_exact_agreement"]["numerator"], metrics["ordinal_exact_agreement"]["denominator"]),
                     (1, 1))
    self.assertEqual(metrics["paired_moment_lift"]["status"], "NOT_EVALUABLE")
    self.assertEqual(arm["confirmed_no_match_any_result_rate"]["numerator"], 0)
    self.assertEqual(arm["false_abstention"]["numerator"], 0)
    self.assertEqual(arm["fixed_k_useful_yield"]["lower_numerator"], 0)
    self.assertEqual(arm["fixed_k_useful_yield"]["upper_numerator"], 1)

  def test_localization_requires_independent_compatible_reference(self):
    candidate = _candidate("a", 10, 20)
    self.assertEqual(localization_overlap(candidate, None)["status"], "NOT_EVALUABLE")
    reference = _candidate("gold", 15, 25)
    result = localization_overlap(candidate, reference)
    self.assertEqual((result["intersection_pts"], result["union_pts"]), (5, 15))
    self.assertEqual(result["iou"].numerator, 1)
    self.assertEqual(result["iou"].denominator, 3)
    self.assertEqual(localization_overlap(candidate, replace(reference, source_revision_id="rev2"))["status"],
                     "NOT_EVALUABLE")
    self.assertEqual(localization_overlap(candidate, replace(reference, query_id="another-query"))["status"],
                     "NOT_EVALUABLE")

  def test_video_relevance_is_paired_separately_from_semantic_moment_utility(self):
    slots = (
        {"query_id": "q", "arm_id": "semantic", "candidate_id": "s"},
        {"query_id": "q", "arm_id": "metadata", "candidate_id": "m"},
    )
    labels = {"s": {"useful": False, "moment_usefulness": 1, "video_relevance": True},
              "m": {"useful": True, "moment_usefulness": 2, "video_relevance": True}}
    bundle = build_judgment_bundles(
        StudyQuery("q", "find", False),
        (VideoCandidate("vs", "semantic", "q", "v", "r", 1, .8),
         VideoCandidate("vm", "metadata", "q", "v", "r", 1, 0)),
        (), run_seed="S" * 32)
    video_judgment_id = bundle.private_rankings[0]["judge_id"]
    metrics = recompute_metrics(top_k=1, slots=slots, labels=labels,
                                video_rankings=bundle.private_rankings,
                                video_judgments={video_judgment_id: {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"}})
    self.assertEqual(metrics["paired_video_difference"]["numerator"], 0)
    self.assertEqual(metrics["arm_metrics"]["semantic"]["absolute_semantic_moment_utility"],
                     {"status": "EVALUABLE", "numerator": 0, "denominator": 1, "value": Fraction(0, 1),
                      "lower_numerator": 0, "upper_numerator": 0,
                      "denominator_unit": "frozen_query_arm_slots"})
    self.assertEqual(metrics["paired_moment_lift"]["status"], "NOT_APPLICABLE")

  def test_no_match_result_rate_and_abstention_are_distinct(self):
    slots = ({"query_id": "q0", "arm_id": "semantic", "candidate_id": "x"},)
    metrics = recompute_metrics(top_k=1, slots=slots, labels={"x": {"useful": False, "moment_usefulness": 1}},
                                queries=(StudyQuery("q0", "find nothing", True),
                                         StudyQuery("q1", "find nothing else", True),
                                         StudyQuery("q2", "still nothing", True)),
                                abstentions=frozenset({("q1", "semantic")}), arms=("semantic",),
                                execution_statuses={("q0", "semantic"): "COMPLETED",
                                                    ("q1", "semantic"): "COMPLETED",
                                                    ("q2", "semantic"): "COMPLETED"})
    arm = metrics["arm_metrics"]["semantic"]
    self.assertEqual((arm["confirmed_no_match_any_result_rate"]["numerator"],
                      arm["confirmed_no_match_any_result_rate"]["denominator"]), (1, 3))
    self.assertEqual((arm["abstention"]["numerator"], arm["abstention"]["denominator"]), (1, 3))
    self.assertEqual((arm["confirmed_no_match_completed_empty_rate"]["numerator"],
                      arm["confirmed_no_match_completed_empty_rate"]["denominator"]), (2, 3))
    self.assertEqual(arm["false_abstention"]["numerator"], 0)

  def test_confirmed_no_match_useful_contradiction_has_explicit_denominator(self):
    slots = ({"query_id": "q", "arm_id": "semantic", "candidate_id": "x"},)
    metrics = recompute_metrics(top_k=1, slots=slots, labels={"x": {"useful": True, "moment_usefulness": 2}},
                                confirmed_no_match_queries=frozenset({"q"}))
    self.assertEqual(metrics["arm_metrics"]["semantic"]["confirmed_no_match_judged_useful_slot_count"], 1)

  def test_unknown_confirmed_no_match_query_is_rejected(self):
    with self.assertRaisesRegex(ValueError, "NO_MATCH_UNKNOWN_QUERY"):
      recompute_metrics(top_k=1, slots=(), labels={}, arms=("semantic",),
                        confirmed_no_match_queries=frozenset({"ghost"}))

  def test_false_abstention_is_separate_and_paired_moment_lift_requires_capability(self):
    slots = (
        {"query_id": "q", "arm_id": "semantic", "candidate_id": "s"},
        {"query_id": "q", "arm_id": "metadata", "candidate_id": "m"},
    )
    labels = {"s": {"useful": True, "moment_usefulness": 2}}
    metrics = recompute_metrics(top_k=1, slots=(slots[0],), labels=labels,
                                query_ids=frozenset({"q"}), arms=("semantic", "metadata"),
                                execution_statuses={("q", "semantic"): "COMPLETED",
                                                    ("q", "metadata"): "COMPLETED"},
                                query_answerability={"q": "ANSWERABLE"},
                                abstentions=frozenset({("q", "metadata")}))
    self.assertEqual(metrics["arm_metrics"]["metadata"]["false_abstention"]["numerator"], 1)
    self.assertEqual(metrics["arm_metrics"]["semantic"]["false_abstention"]["numerator"], 0)
    self.assertEqual(metrics["arm_metrics"]["semantic"]["result_count"], 1)
    self.assertEqual(metrics["arm_metrics"]["metadata"]["result_count"], 0)
    self.assertEqual(metrics["paired_moment_lift"]["status"], "NOT_APPLICABLE")

  def test_metric_oracles_recompute_query_success_duplicate_burden_and_ordinal_agreement(self):
    slots = (
        {"query_id": "q", "arm_id": "semantic", "candidate_id": "s", "duplicate_burden": 2},
        {"query_id": "q", "arm_id": "metadata", "candidate_id": "m", "duplicate_burden": 0},
    )
    labels = {
        "s": {"useful": True, "moment_usefulness": 2, "judgeability_labels": ("JUDGEABLE", "JUDGEABLE"),
              "usefulness_labels": ("USEFUL", "USEFUL")},
        "m": {"useful": False, "moment_usefulness": 1, "judgeability_labels": ("JUDGEABLE", "JUDGEABLE"),
              "usefulness_labels": ("PARTLY_USEFUL", "USEFUL")},
    }
    metrics = recompute_metrics(top_k=1, slots=slots, labels=labels,
                                query_answerability={"q": "ANSWERABLE"}, arms=("semantic", "metadata"))
    self.assertEqual((metrics["arm_metrics"]["semantic"]["query_success"]["numerator"],
                      metrics["arm_metrics"]["semantic"]["query_success"]["denominator"]), (1, 1))
    self.assertEqual((metrics["arm_metrics"]["semantic"]["duplicate_burden"]["numerator"],
                      metrics["arm_metrics"]["semantic"]["duplicate_burden"]["denominator"]),
                     (2, 1))
    self.assertEqual((metrics["ordinal_exact_agreement"]["numerator"], metrics["ordinal_exact_agreement"]["denominator"]),
                     (1, 2))

  def test_pooled_video_label_conflict_is_rejected(self):
    rankings = (
        {"kind": "video", "query_id": "q", "arm_id": "semantic", "video_id": "v",
         "source_revision_id": "r", "judge_id": "j1", "rank": 1},
        {"kind": "video", "query_id": "q", "arm_id": "semantic", "video_id": "v",
         "source_revision_id": "r", "judge_id": "j2", "rank": 2},
    )
    with self.assertRaisesRegex(ValueError, "CONFLICTING_POOLED_VIDEO_LABELS"):
      recompute_metrics(top_k=2, slots=(), labels={}, video_rankings=rankings,
                        video_judgments={"j1": {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
                                         "j2": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"}})

  def test_missing_then_judged_duplicate_pooled_video_identity_is_conflict(self):
    rankings = (
        {"kind": "video", "query_id": "q", "arm_id": "semantic", "video_id": "v",
         "source_revision_id": "r", "judge_id": "j-missing", "rank": 1},
        {"kind": "video", "query_id": "q", "arm_id": "semantic", "video_id": "v",
         "source_revision_id": "r", "judge_id": "j-judged", "rank": 2},
    )
    with self.assertRaisesRegex(ValueError, "CONFLICTING_POOLED_VIDEO_LABELS"):
      recompute_metrics(top_k=2, slots=(), labels={}, video_rankings=rankings,
                        video_judgments={"j-judged": {"judgeability": "JUDGEABLE",
                                                       "usefulness": "USEFUL"}})

  def test_all_empty_completed_execution_is_measured_as_zero_slots(self):
    metrics = recompute_metrics(top_k=2, slots=(), labels={}, queries=(StudyQuery("q", "query"),),
                                arms=("semantic",), execution_statuses={("q", "semantic"): "COMPLETED"})
    arm = metrics["arm_metrics"]["semantic"]
    self.assertEqual(arm["fixed_k_useful_yield"]["status"], "EVALUABLE")
    self.assertEqual((arm["fixed_k_useful_yield"]["numerator"],
                      arm["fixed_k_useful_yield"]["denominator"]), (0, 2))
    self.assertEqual(arm["filled_slots"]["numerator"], 0)
    self.assertEqual(arm["unfilled_slots"]["numerator"], 2)
    for key in ("judgeable_useful_fraction", "query_success", "false_abstention",
                "confirmed_no_match_any_result_rate"):
      with self.subTest(metric=key):
        self.assertEqual(arm[key]["status"], "NOT_EVALUABLE")
    self.assertEqual(metrics["paired_moment_lift"]["status"], "NOT_EVALUABLE")

  def test_private_arm_rank_score_and_locator_are_not_in_public_schema(self):
    cluster = cluster_moments((_candidate("a", 0, 10, arm="semantic", rank=3),))[0]
    bundle = build_judgment_bundles(StudyQuery("q1", "find a dancer", False), (), (cluster,), run_seed="S" * 32)
    self.assertEqual((bundle.private_rankings[0]["arm_id"], bundle.private_rankings[0]["rank"],
                      bundle.private_rankings[0]["score"]), ("semantic", 3, 0.99))
    self.assertIn("secret/a", bundle.private_resolvers[0]["candidate_locators"].values())
    self.assertEqual(set(bundle.public_records[0]),
                     {"judge_id", "query_id", "query", "kind", "video_label", "moment_label"})

  def test_independent_and_adjudicated_labels_are_frozen_separately(self):
    independent = {"j1": [{"judgeability": "CANNOT_JUDGE", "usefulness": None,
                           "labels": {"ordinal": [1, 2]}}]}
    adjudicated = {"j1": {"judgeability": "JUDGEABLE", "usefulness": 2}}
    frozen = freeze_study_labels(independent, adjudicated)
    self.assertEqual(frozen.independent["j1"][0]["judgeability"], "CANNOT_JUDGE")
    self.assertEqual(frozen.adjudicated["j1"]["usefulness"], 2)
    with self.assertRaises(TypeError):
      frozen.adjudicated["j1"]["usefulness"] = 3
    with self.assertRaises(TypeError):
      frozen.independent["j1"][0]["labels"]["ordinal"][0] = 4
    self.assertEqual(independent["j1"][0]["usefulness"], None)

  def test_incomplete_query_answerability_validation_and_unknown_denominator(self):
    queries = (
        StudyQuery("q-ans", "dancer turning"),
        StudyQuery("q-no", "helicopter landing", True),
        StudyQuery("q-unk", "unclear prompt"),
    )
    with self.assertRaisesRegex(ValueError, "INCOMPLETE_QUERY_ANSWERABILITY"):
      recompute_metrics(
          top_k=5, slots=(), labels={}, queries=queries, arms=("semantic",),
          execution_statuses={(q.query_id, "semantic"): "COMPLETED" for q in queries},
          query_answerability={"q-ans": "ANSWERABLE"},
      )
    with self.assertRaisesRegex(ValueError, "INCOMPLETE_QUERY_ANSWERABILITY"):
      recompute_metrics(
          top_k=5, slots=(), labels={}, queries=queries, arms=("semantic",),
          execution_statuses={(q.query_id, "semantic"): "COMPLETED" for q in queries},
          require_complete_query_answerability=True,
      )
    metrics = recompute_metrics(
        top_k=5, slots=(), labels={}, queries=queries, arms=("semantic",),
        execution_statuses={(q.query_id, "semantic"): "COMPLETED" for q in queries},
        query_answerability={
            "q-ans": "ANSWERABLE",
            "q-no": "CONFIRMED_NO_MATCH",
            "q-unk": "UNKNOWN_OR_NOT_EVALUABLE",
        },
        abstentions=frozenset({("q-unk", "semantic")}),
        require_complete_query_answerability=True,
    )
    arm = metrics["arm_metrics"]["semantic"]
    self.assertTrue(metrics["query_answerability_complete"])
    self.assertTrue(arm["query_answerability_complete"])
    self.assertEqual(arm["answerable_query_count"], 1)
    self.assertEqual(arm["confirmed_no_match_query_count"], 1)
    self.assertEqual(arm["unknown_or_unclassified_query_count"], 1)
    self.assertEqual(arm["false_abstention"]["numerator"], 0)
    self.assertEqual(arm["false_abstention"]["denominator"], 1)
    self.assertEqual(arm["abstention"]["numerator"], 0)
    self.assertEqual(arm["abstention"]["denominator"], 1)
    self.assertEqual(arm["fixed_k_useful_yield"]["denominator"], 15)

  def test_gallery_size_validation_and_small_gallery_returned_counts(self):
    for bad_size in (0, -2, True, "5"):
      with self.subTest(bad_size=bad_size):
        with self.assertRaisesRegex(ValueError, "INVALID_GALLERY_SIZE"):
          recompute_metrics(
              top_k=1, slots=(), labels={}, queries=(StudyQuery("q1", "dancer"),),
              arms=("semantic",), execution_statuses={("q1", "semantic"): "COMPLETED"},
              gallery_size=bad_size,
          )
    rankings = (
        {"kind": "video", "query_id": "q1", "arm_id": "semantic",
         "video_id": "v1", "source_revision_id": "r1", "judge_id": "jv1", "rank": 1},
    )
    metrics = recompute_metrics(
        top_k=1,
        slots=({"query_id": "q1", "arm_id": "semantic", "candidate_id": "m1", "rank": 1},),
        labels={"m1": {"judgeability": "JUDGEABLE", "useful": True, "moment_usefulness": 2}},
        video_rankings=rankings,
        video_judgments={"jv1": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"}},
        queries=(StudyQuery("q1", "dancer"),), arms=("semantic",),
        execution_statuses={("q1", "semantic"): "COMPLETED"},
        query_answerability={"q1": "ANSWERABLE"},
        gallery_size=5,
    )
    self.assertEqual(metrics["gallery_size"], 5)
    pq = metrics["arm_metrics"]["semantic"]["per_query"]["q1"]
    self.assertEqual(pq["gallery_size"], 5)
    self.assertEqual(pq["returned_video_count"], 1)
    self.assertEqual(pq["returned_moment_count"], 1)

  def test_independent_moment_and_video_weighted_kappa_with_cannot_judge_exclusion(self):
    metrics = recompute_metrics(
        top_k=2,
        slots=({"query_id": "q1", "arm_id": "semantic", "candidate_id": "m1", "rank": 1},),
        labels={"m1": {"judgeability": "JUDGEABLE", "useful": True, "moment_usefulness": 2}},
        queries=(StudyQuery("q1", "dancer"),), arms=("semantic",),
        execution_statuses={("q1", "semantic"): "COMPLETED"},
        query_answerability={"q1": "ANSWERABLE"},
        independent_moment_labels={
            "jm1": {"judgeability_labels": ("JUDGEABLE", "JUDGEABLE"),
                    "usefulness_labels": ("USEFUL", "PARTLY_USEFUL")},
            "jm2": {"judgeability_labels": ("JUDGEABLE", "JUDGEABLE"),
                    "usefulness_labels": ("NOT_USEFUL", "NOT_USEFUL")},
            "jm3": {"judgeability_labels": ("CANNOT_JUDGE", "JUDGEABLE"),
                    "usefulness_labels": (None, "USEFUL")},
        },
        independent_video_labels={
            "jv1": {"judgeability_labels": ("JUDGEABLE", "JUDGEABLE"),
                    "usefulness_labels": ("USEFUL", "USEFUL")},
            "jv2": {"judgeability_labels": ("JUDGEABLE", "JUDGEABLE"),
                    "usefulness_labels": ("NOT_USEFUL", "PARTLY_USEFUL")},
        },
    )
    self.assertEqual(metrics["ordinal_weighted_agreement"]["LINEAR"]["weighted_kappa"], Fraction(1, 2))
    self.assertEqual(metrics["ordinal_weighted_agreement"]["QUADRATIC"]["weighting"], "QUADRATIC")
    self.assertEqual(metrics["moment_ordinal_agreement"]["ordinal_agreement_counts"]["valid_pair_count"], 2)
    self.assertEqual(metrics["moment_ordinal_agreement"]["ordinal_agreement_counts"]["excluded_pair_count"], 1)
    self.assertEqual(metrics["video_ordinal_agreement"]["ordinal_agreement_counts"]["valid_pair_count"], 2)
    self.assertEqual(
        metrics["video_ordinal_agreement"]["ordinal_weighted_agreement"]["LINEAR"]["weighted_kappa"],
        Fraction(1, 2),
    )
    self.assertEqual(
        metrics["video_ordinal_agreement"]["ordinal_weighted_agreement"]["QUADRATIC"]["weighted_kappa"],
        Fraction(2, 3),
    )

  def test_shared_video_revision_across_queries_with_differing_labels_succeeds(self):
    queries = (
        StudyQuery("q1", "query one"),
        StudyQuery("q2", "query two"),
        StudyQuery("q3", "query three"),
        StudyQuery("q4", "query four"),
        StudyQuery("q5", "query five"),
    )
    rankings = (
        {"kind": "video", "query_id": "q1", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q1", "rank": 1},
        {"kind": "video", "query_id": "q1", "arm_id": "metadata", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q1", "rank": 1},
        {"kind": "video", "query_id": "q2", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q2", "rank": 1},
        {"kind": "video", "query_id": "q3", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q3", "rank": 1},
        {"kind": "video", "query_id": "q4", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q4", "rank": 1},
        {"kind": "video", "query_id": "q5", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q5", "rank": 1},
    )
    judgments = {
        "j-q1": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
        "j-q2": {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
        "j-q3": {"judgeability": "JUDGEABLE", "usefulness": "PARTLY_USEFUL"},
        "j-q4": {"judgeability": "CANNOT_JUDGE", "usefulness": None},
        # j-q5 intentionally omitted (unjudged / None)
    }
    statuses = {(q.query_id, arm): "COMPLETED" for q in queries for arm in ("semantic", "metadata")}
    metrics = recompute_metrics(
        top_k=5, slots=(), labels={}, queries=queries, arms=("semantic", "metadata"),
        execution_statuses=statuses,
        query_answerability={q.query_id: "ANSWERABLE" for q in queries},
        video_rankings=rankings, video_judgments=judgments, gallery_size=1,
    )
    sem = metrics["arm_metrics"]["semantic"]
    met = metrics["arm_metrics"]["metadata"]
    self.assertEqual(sem["video_useful_count"], 1)
    self.assertEqual(sem["video_partly_useful_count"], 1)
    self.assertEqual(sem["video_useful_lower_count"], 1)
    self.assertEqual(sem["video_useful_upper_count"], 3)
    self.assertEqual(sem["video_discovery_success"]["value"], Fraction(1, 5))
    self.assertEqual(met["video_useful_count"], 1)
    self.assertEqual(met["video_useful_lower_count"], 1)
    self.assertEqual(met["video_useful_upper_count"], 1)
    self.assertEqual(met["video_discovery_success"]["value"], Fraction(1, 5))
    self.assertEqual(sem["per_query"]["q1"]["video_useful_lower"], 1)
    self.assertEqual(sem["per_query"]["q1"]["video_useful_upper"], 1)
    self.assertEqual(sem["per_query"]["q2"]["video_useful_lower"], 0)
    self.assertEqual(sem["per_query"]["q2"]["video_useful_upper"], 0)
    self.assertEqual(sem["per_query"]["q3"]["video_partly_useful"], 1)
    self.assertEqual(sem["per_query"]["q4"]["video_judgment_incomplete"], True)
    self.assertEqual(sem["per_query"]["q5"]["video_judgment_incomplete"], True)
    self.assertEqual(met["per_query"]["q2"]["video_useful_lower"], 0)
    self.assertEqual(metrics["paired_video_by_query"]["q1"]["difference"], 0)
    self.assertEqual(metrics["paired_video_by_query"]["q2"]["difference"], 0)
    self.assertEqual(metrics["paired_video_difference"]["value"], Fraction(0, 5))
    self.assertEqual(
        recompute_metrics(
            top_k=5, slots=(), labels={}, queries=queries, arms=("semantic", "metadata"),
            execution_statuses=statuses,
            query_answerability={q.query_id: "ANSWERABLE" for q in queries},
            video_rankings=tuple(reversed(rankings)), video_judgments=judgments, gallery_size=1,
        ),
        metrics,
    )

  def test_distinct_source_revisions_for_same_video_remain_distinct_within_and_across_queries(self):
    queries = (StudyQuery("q1", "query one"), StudyQuery("q2", "query two"))
    rankings = (
        {"kind": "video", "query_id": "q1", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "rev-1", "judge_id": "j-q1-r1", "rank": 1},
        {"kind": "video", "query_id": "q1", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "rev-2", "judge_id": "j-q1-r2", "rank": 2},
        {"kind": "video", "query_id": "q2", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "rev-1", "judge_id": "j-q2-r1", "rank": 1},
        {"kind": "video", "query_id": "q2", "arm_id": "metadata", "video_id": "v1",
         "source_revision_id": "rev-2", "judge_id": "j-q2-r2", "rank": 1},
    )
    judgments = {
        "j-q1-r1": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
        "j-q1-r2": {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
        "j-q2-r1": {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
        "j-q2-r2": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
    }
    statuses = {(q.query_id, arm): "COMPLETED" for q in queries for arm in ("semantic", "metadata")}
    metrics = recompute_metrics(
        top_k=5, slots=(), labels={}, queries=queries, arms=("semantic", "metadata"),
        execution_statuses=statuses, video_rankings=rankings, video_judgments=judgments,
    )
    sem = metrics["arm_metrics"]["semantic"]
    self.assertEqual(sem["per_query"]["q1"]["returned_video_count"], 2)
    self.assertEqual(sem["per_query"]["q1"]["video_useful_lower"], 1)
    self.assertEqual(sem["per_query"]["q2"]["video_useful_lower"], 0)
    self.assertEqual(metrics["paired_video_by_query"]["q1"]["difference"], 1)
    self.assertEqual(metrics["paired_video_by_query"]["q2"]["difference"], -1)
    self.assertEqual(metrics["paired_video_difference"]["value"], Fraction(0, 2))

  def test_intra_query_cross_arm_and_duplicate_rank_pooling_rules(self):
    queries = (StudyQuery("q1", "query one"), StudyQuery("q2", "query two"))
    statuses = {(q.query_id, arm): "COMPLETED" for q in queries for arm in ("semantic", "metadata")}

    # 1) Cross-arm shared judge_id on q1 with differing label on q2 -> succeeds.
    shared_jid_rankings = (
        {"kind": "video", "query_id": "q1", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q1-shared", "rank": 1},
        {"kind": "video", "query_id": "q1", "arm_id": "metadata", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q1-shared", "rank": 1},
        {"kind": "video", "query_id": "q2", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q2", "rank": 1},
    )
    shared_jid_metrics = recompute_metrics(
        top_k=2, slots=(), labels={}, queries=queries, arms=("semantic", "metadata"),
        execution_statuses=statuses, video_rankings=shared_jid_rankings,
        video_judgments={
            "j-q1-shared": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
            "j-q2": {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
        },
    )
    self.assertEqual(shared_jid_metrics["paired_video_by_query"]["q1"]["difference"], 0)
    self.assertEqual(shared_jid_metrics["paired_video_by_query"]["q2"]["difference"], 0)

    # 2) Cross-arm distinct judge_ids on q1 with IDENTICAL judgments (plus q2 differing) -> succeeds.
    distinct_identical_rankings = (
        {"kind": "video", "query_id": "q1", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q1-sem", "rank": 1},
        {"kind": "video", "query_id": "q1", "arm_id": "metadata", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q1-meta", "rank": 1},
        {"kind": "video", "query_id": "q2", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q2-sem", "rank": 1},
    )
    distinct_identical_metrics = recompute_metrics(
        top_k=2, slots=(), labels={}, queries=queries, arms=("semantic", "metadata"),
        execution_statuses=statuses, video_rankings=distinct_identical_rankings,
        video_judgments={
            "j-q1-sem": {"judgeability": "JUDGEABLE", "usefulness": "PARTLY_USEFUL"},
            "j-q1-meta": {"judgeability": "JUDGEABLE", "usefulness": "PARTLY_USEFUL"},
            "j-q2-sem": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
        },
    )
    self.assertEqual(
        distinct_identical_metrics["arm_metrics"]["semantic"]["per_query"]["q1"]["video_partly_useful"],
        1,
    )
    self.assertEqual(
        distinct_identical_metrics["arm_metrics"]["semantic"]["per_query"]["q2"]["video_useful_lower"],
        1,
    )

    # 2b) Within-arm duplicate ranks on q1 with IDENTICAL judgments -> succeeds.
    within_arm_identical_rankings = (
        {"kind": "video", "query_id": "q1", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q1-r1", "rank": 1},
        {"kind": "video", "query_id": "q1", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q1-r2", "rank": 2},
        {"kind": "video", "query_id": "q2", "arm_id": "semantic", "video_id": "v1",
         "source_revision_id": "r1", "judge_id": "j-q2", "rank": 1},
    )
    within_arm_identical_metrics = recompute_metrics(
        top_k=2, slots=(), labels={}, queries=queries, arms=("semantic", "metadata"),
        execution_statuses=statuses, video_rankings=within_arm_identical_rankings,
        video_judgments={
            "j-q1-r1": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
            "j-q1-r2": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
            "j-q2": {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
        },
    )
    self.assertEqual(within_arm_identical_metrics["arm_metrics"]["semantic"]["video_useful_count"], 1)

    # 3) Negative controls: intra-query conflict MUST raise CONFLICTING_POOLED_VIDEO_LABELS
    # even when q2 is present with a valid judgment on the same (video_id, source_revision_id).
    conflict_cases = (
        (
            "cross_arm_distinct_judge_ids_conflict",
            distinct_identical_rankings,
            {
                "j-q1-sem": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                "j-q1-meta": {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
                "j-q2-sem": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
            },
        ),
        (
            "cross_arm_missing_vs_judged",
            distinct_identical_rankings,
            {
                "j-q1-meta": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                "j-q2-sem": {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
            },
        ),
        (
            "cross_arm_judged_vs_missing",
            distinct_identical_rankings,
            {
                "j-q1-sem": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                "j-q2-sem": {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
            },
        ),
        (
            "within_arm_duplicate_ranks_conflict",
            within_arm_identical_rankings,
            {
                "j-q1-r1": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                "j-q1-r2": {"judgeability": "CANNOT_JUDGE", "usefulness": None},
                "j-q2": {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
            },
        ),
        (
            "within_arm_duplicate_ranks_judged_vs_missing",
            within_arm_identical_rankings,
            {
                "j-q1-r1": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                "j-q2": {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
            },
        ),
    )
    for case_name, bad_rankings, bad_judgments in conflict_cases:
      with self.subTest(case=case_name):
        with self.assertRaisesRegex(ValueError, "CONFLICTING_POOLED_VIDEO_LABELS"):
          recompute_metrics(
              top_k=2, slots=(), labels={}, queries=queries, arms=("semantic", "metadata"),
              execution_statuses=statuses, video_rankings=bad_rankings, video_judgments=bad_judgments,
          )
