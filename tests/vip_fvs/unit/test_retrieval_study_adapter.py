from dataclasses import replace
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
    self.assertEqual(len(lexical), 3)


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
                                     run_seed="run-A")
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
    single_id = next(r["judge_id"] for r in build_judgment_bundles(query, (), singleton, run_seed="same").public_records
                     if r["kind"] == "moment")
    merged_id = next(r["judge_id"] for r in build_judgment_bundles(query, (), merged, run_seed="same").public_records
                     if r["kind"] == "moment")
    self.assertEqual(single_id, merged_id)


  def test_same_seed_is_reproducible_different_seed_separates_public_ids(self):
    clusters = cluster_moments((_candidate("a", 0, 10),))
    videos = (_video_candidate("video-sem", "semantic"), _video_candidate("video-meta", "metadata", rank=2))
    query = StudyQuery("q1", "find a dancer", False)
    a = build_judgment_bundles(query, videos, clusters, run_seed="A")
    self.assertEqual(a, build_judgment_bundles(query, videos, clusters, run_seed="A"))
    b = build_judgment_bundles(query, videos, clusters, run_seed="B")
    self.assertTrue({r["judge_id"] for r in a.public_records}.isdisjoint(r["judge_id"] for r in b.public_records))


  def test_zero_denominators_fixed_k_and_cannot_judge_are_reported_truthfully(self):
    metrics = recompute_metrics(top_k=3, slots=(
                                    {"query_id": "q1", "candidate_id": "a", "arm_id": "semantic"},
                                    {"query_id": "q1", "candidate_id": "b", "arm_id": "semantic"},
                                ),
                                labels={
                                    "a": {"judgeability": "CANNOT_JUDGE", "usefulness": None,
                                          "judgeability_labels": ("CANNOT_JUDGE", "JUDGEABLE"),
                                          "usefulness_labels": (4, 5)},
                                    "b": {"judgeability": "JUDGEABLE", "useful": False, "moment_usefulness": 3,
                                          "judgeability_labels": ("JUDGEABLE", "JUDGEABLE"),
                                          "usefulness_labels": (3, 3)},
                                },
                                confirmed_no_match_queries=frozenset({"q2"}),
                                abstained_queries=frozenset({"q2"}))
    self.assertEqual((metrics["filled_slots"]["numerator"], metrics["filled_slots"]["denominator"]), (2, 3))
    self.assertEqual((metrics["unfilled_slots"]["numerator"], metrics["unfilled_slots"]["denominator"]), (1, 3))
    self.assertEqual(metrics["judgeable_useful_fraction"]["denominator"], 1)
    self.assertEqual((metrics["ordinal_agreement"]["numerator"], metrics["ordinal_agreement"]["denominator"]),
                     (1, 1))
    self.assertEqual(metrics["paired_moment_lift"]["status"], "NOT_EVALUABLE")
    self.assertEqual(metrics["no_match_any_result_rate"]["numerator"], 0)
    self.assertEqual(metrics["abstention"]["numerator"], 1)
    self.assertEqual(metrics["fixed_k_useful_yield"]["lower_numerator"], 0)
    self.assertEqual(metrics["fixed_k_useful_yield"]["upper_numerator"], 1)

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

  def test_video_relevance_is_paired_separately_from_semantic_moment_utility(self):
    slots = (
        {"query_id": "q", "arm_id": "semantic", "candidate_id": "s"},
        {"query_id": "q", "arm_id": "metadata", "candidate_id": "m"},
    )
    labels = {"s": {"useful": False, "moment_usefulness": 1, "video_relevance": True},
              "m": {"useful": True, "moment_usefulness": 3, "video_relevance": True}}
    bundle = build_judgment_bundles(
        StudyQuery("q", "find", False),
        (VideoCandidate("vs", "semantic", "q", "v", "r", 1, .8),
         VideoCandidate("vm", "metadata", "q", "v", "r", 1, 0)),
        (), run_seed="seed")
    video_judgment_id = bundle.private_rankings[0]["judge_id"]
    metrics = recompute_metrics(top_k=1, slots=slots, labels=labels,
                                video_rankings=bundle.private_rankings,
                                video_judgments={video_judgment_id: True})
    self.assertEqual(metrics["paired_video_difference"]["numerator"], 0)
    self.assertEqual(metrics["absolute_semantic_moment_utility"], {"status": "EVALUABLE", "numerator": 1,
                                                                    "denominator": 1, "value": 1})
    self.assertEqual(metrics["paired_moment_lift"]["status"], "NOT_EVALUABLE")

  def test_no_match_result_rate_and_abstention_are_distinct(self):
    slots = ({"query_id": "q0", "arm_id": "semantic", "candidate_id": "x"},)
    metrics = recompute_metrics(top_k=1, slots=slots, labels={"x": {"useful": False, "moment_usefulness": 1}},
                                queries=(StudyQuery("q0", "find nothing", True),
                                         StudyQuery("q1", "find nothing else", True)),
                                abstained_queries=frozenset({"q1"}))
    self.assertEqual((metrics["no_match_any_result_rate"]["numerator"],
                      metrics["no_match_any_result_rate"]["denominator"]), (1, 2))
    self.assertEqual((metrics["abstention"]["numerator"], metrics["abstention"]["denominator"]), (1, 2))
    self.assertEqual(metrics["false_abstention"]["numerator"], 0)
    self.assertEqual(metrics["no_match_any_result_rate"]["numerator_unit"],
                     "confirmed_no_match_queries_with_any_result")

  def test_confirmed_no_match_useful_contradiction_has_explicit_denominator(self):
    slots = ({"query_id": "q", "arm_id": "semantic", "candidate_id": "x"},)
    metrics = recompute_metrics(top_k=1, slots=slots, labels={"x": {"useful": True, "moment_usefulness": 5}},
                                confirmed_no_match_queries=frozenset({"q"}))
    self.assertEqual((metrics["no_match_useful_contradiction_rate"]["numerator"],
                      metrics["no_match_useful_contradiction_rate"]["denominator"]), (1, 1))

  def test_false_abstention_is_separate_and_paired_moment_lift_requires_capability(self):
    slots = (
        {"query_id": "q", "arm_id": "semantic", "candidate_id": "s"},
        {"query_id": "q", "arm_id": "metadata", "candidate_id": "m"},
    )
    labels = {"s": {"useful": True, "moment_usefulness": 4},
              "m": {"useful": False, "moment_usefulness": 2}}
    metrics = recompute_metrics(top_k=1, slots=slots, labels=labels, abstained_queries=frozenset({"q"}),
                                metadata_has_moment_localization=True)
    self.assertEqual(metrics["false_abstention"]["numerator"], 1)
    self.assertEqual(metrics["paired_moment_lift"]["value"], 2)

  def test_metric_oracles_recompute_query_success_duplicate_burden_and_ordinal_agreement(self):
    slots = (
        {"query_id": "q", "arm_id": "semantic", "candidate_id": "s", "duplicate_burden": 2},
        {"query_id": "q", "arm_id": "metadata", "candidate_id": "m", "duplicate_burden": 0},
    )
    labels = {
        "s": {"useful": True, "moment_usefulness": 4, "judgeability_labels": ("JUDGEABLE", "JUDGEABLE"),
              "usefulness_labels": (4, 4)},
        "m": {"useful": False, "moment_usefulness": 2, "judgeability_labels": ("JUDGEABLE", "JUDGEABLE"),
              "usefulness_labels": (2, 3)},
    }
    metrics = recompute_metrics(top_k=1, slots=slots, labels=labels)
    self.assertEqual((metrics["query_success"]["numerator"], metrics["query_success"]["denominator"]), (1, 2))
    self.assertEqual((metrics["duplicate_burden"]["numerator"], metrics["duplicate_burden"]["denominator"]),
                     (2, 2))
    self.assertEqual((metrics["ordinal_agreement"]["numerator"], metrics["ordinal_agreement"]["denominator"]),
                     (1, 2))

  def test_pooled_video_label_conflict_is_rejected(self):
    rankings = (
        {"kind": "video", "query_id": "q", "arm_id": "semantic", "video_id": "v",
         "source_revision_id": "r", "judge_id": "j1"},
        {"kind": "video", "query_id": "q", "arm_id": "semantic", "video_id": "v",
         "source_revision_id": "r", "judge_id": "j2"},
    )
    with self.assertRaisesRegex(ValueError, "CONFLICTING_POOLED_VIDEO_LABELS"):
      recompute_metrics(top_k=1, slots=(), labels={}, video_rankings=rankings,
                        video_judgments={"j1": False, "j2": True})

  def test_all_empty_metric_denominators_are_not_evaluable(self):
    metrics = recompute_metrics(top_k=2, slots=(), labels={})
    for key in ("fixed_k_useful_yield", "judgeable_useful_fraction", "filled_slots", "unfilled_slots",
                "query_success", "paired_video_difference", "absolute_semantic_moment_utility",
                "no_match_any_result_rate", "no_match_useful_contradiction_rate", "abstention",
                "false_abstention", "judgeability_agreement", "ordinal_agreement", "paired_moment_lift"):
      with self.subTest(metric=key):
        self.assertEqual(metrics[key]["status"], "NOT_EVALUABLE")

  def test_private_arm_rank_score_and_locator_are_not_in_public_schema(self):
    cluster = cluster_moments((_candidate("a", 0, 10, arm="semantic", rank=3),))[0]
    bundle = build_judgment_bundles(StudyQuery("q1", "find a dancer", False), (), (cluster,), run_seed="seed")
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
