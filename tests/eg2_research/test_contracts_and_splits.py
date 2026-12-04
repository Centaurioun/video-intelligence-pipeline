"""Acceptance tests for dataset contracts, evidence classes, rights, and split leakage."""
from __future__ import annotations

import unittest

from gate1.contracts.types import EVIDENCE_CLASSES as GATE1_EVIDENCE_CLASSES
from eg2_research.contracts import (
    EVIDENCE_CLASSES,
    EVIDENCE_STATUSES,
    RELEVANCE_STATES,
    SPLIT_NAMES,
    ConceptSpec,
    DatasetBundle,
    JudgmentRecord,
    QuerySpec,
    RightsRecord,
    SampleRecord,
    SplitLeakageError,
    TripletRecord,
    validate_dataset_bundle,
    validate_group_disjoint_splits,
)
from eg2_research.provenance import TemporalCoordinate


def _rights(*, training_cleared: bool = True, cloud: bool = False) -> RightsRecord:
    return RightsRecord(
        rights_cleared=True,
        training_cleared=training_cleared,
        cloud_transfer_cleared=cloud,
        minors_excluded=True,
        license_or_grant_ref="synthetic-fixture-grant",
        pii_redacted=True,
    )


def _sample(
    sample_id: str,
    *,
    source_id: str,
    source_sha: str,
    group_id: str,
    performer_group_id: str,
    session_id: str,
    derived_from_asset_id: str | None = None,
    modality: str = "image",
    rights: RightsRecord | None = None,
) -> SampleRecord:
    temporal = None
    if modality == "video":
        temporal = TemporalCoordinate(
            stream_index=0,
            timebase_num=1,
            timebase_den=30,
            start_pts=0,
            end_pts_exclusive=60,
            selected_frame_pts=(0, 15, 30, 45),
            time_domain="SOURCE_PTS",
        )
    return SampleRecord(
        sample_id=sample_id,
        source_id=source_id,
        source_revision_sha256=source_sha,
        group_id=group_id,
        performer_group_id=performer_group_id,
        session_id=session_id,
        derived_from_asset_id=derived_from_asset_id,
        modality=modality,
        temporal=temporal,
        rights=rights or _rights(),
        synthetic_only=True,
    )


class TestEvidenceAndSampleContracts(unittest.TestCase):
    """Verify canonical evidence classes, opaque sample IDs, and judgment invariants."""

    def test_evidence_classes_strictly_canonical(self) -> None:
        self.assertEqual(EVIDENCE_CLASSES, GATE1_EVIDENCE_CLASSES)
        self.assertEqual(
            EVIDENCE_CLASSES,
            frozenset({"MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE"}),
        )
        self.assertNotIn("NOT_OBSERVED", EVIDENCE_CLASSES)
        self.assertFalse(any(item.startswith("SYNTHETIC_") for item in EVIDENCE_CLASSES))
        self.assertEqual(SPLIT_NAMES, frozenset({"train", "val", "test"}))
        self.assertEqual(RELEVANCE_STATES, frozenset({"STRICT", "BROAD_ONLY", "IRRELEVANT", "UNKNOWN", "UNJUDGED"}))
        self.assertIn("NOT_OBSERVED", EVIDENCE_STATUSES)
        self.assertIn("SYNTHETIC_FIXTURE", EVIDENCE_STATUSES)

    def test_sample_record_rejects_paths_and_missing_video_temporal(self) -> None:
        for bad_id in ("dir/sample-1", "dir\\sample-1", "file:///tmp/x.mp4"):
            with self.assertRaises(ValueError):
                _sample(
                    bad_id,
                    source_id="src-1",
                    source_sha="a" * 64,
                    group_id="grp-1",
                    performer_group_id="perf-1",
                    session_id="sess-1",
                )

        with self.assertRaises(ValueError):
            SampleRecord(
                sample_id="smp-video-1",
                source_id="src-1",
                source_revision_sha256="a" * 64,
                group_id="grp-1",
                performer_group_id="perf-1",
                session_id="sess-1",
                derived_from_asset_id=None,
                modality="video",
                temporal=None,
                rights=_rights(),
                synthetic_only=True,
            )

    def test_judgment_rejects_grade_on_unknown_or_unjudged(self) -> None:
        for state in ("UNKNOWN", "UNJUDGED"):
            with self.assertRaises(ValueError):
                JudgmentRecord(
                    query_id="q-1",
                    sample_id="smp-1",
                    reviewer_id="rev-1",
                    relevance_state=state,
                    grade=0,
                    evidence_class=None,
                    evidence_status="SYNTHETIC_FIXTURE",
                    rubric_version="v1",
                    synthetic_only=True,
                )

            ok = JudgmentRecord(
                query_id="q-1",
                sample_id="smp-1",
                reviewer_id="rev-1",
                relevance_state=state,
                grade=None,
                evidence_class=None,
                evidence_status="SYNTHETIC_FIXTURE",
                rubric_version="v1",
                synthetic_only=True,
            )
            self.assertIsNone(ok.grade)


class TestSplitLeakageAndBundleValidation(unittest.TestCase):
    """Verify all 6 leakage axes fail closed with SplitLeakageError and bundle gates hold."""

    def _base_disjoint_samples(self) -> tuple[list[SampleRecord], dict[str, str]]:
        samples = [
            _sample("smp-train", source_id="src-train", source_sha="1" * 64, group_id="grp-train", performer_group_id="perf-train", session_id="sess-train"),
            _sample("smp-val", source_id="src-val", source_sha="2" * 64, group_id="grp-val", performer_group_id="perf-val", session_id="sess-val"),
            _sample("smp-test", source_id="src-test", source_sha="3" * 64, group_id="grp-test", performer_group_id="perf-test", session_id="sess-test"),
        ]
        splits = {"smp-train": "train", "smp-val": "val", "smp-test": "test"}
        return samples, splits

    def test_disjoint_splits_succeed(self) -> None:
        samples, splits = self._base_disjoint_samples()
        validated = validate_group_disjoint_splits(samples, splits)
        self.assertEqual(validated, splits)

    def test_leakage_detected_across_every_axis(self) -> None:
        leak_cases = [
            ("group_id", dict(group_id="grp-train")),
            ("source_id", dict(source_id="src-train")),
            ("source_revision_sha256", dict(source_sha="1" * 64)),
            ("performer_group_id", dict(performer_group_id="perf-train")),
            ("session_id", dict(session_id="sess-train")),
            ("derived_from_asset_id", dict(derived_from_asset_id="smp-train")),
        ]
        for axis_name, overrides in leak_cases:
            with self.subTest(axis=axis_name):
                samples = [
                    _sample("smp-train", source_id="src-train", source_sha="1" * 64, group_id="grp-train", performer_group_id="perf-train", session_id="sess-train"),
                    _sample("smp-val", source_id="src-val", source_sha="2" * 64, group_id="grp-val", performer_group_id="perf-val", session_id="sess-val"),
                    _sample(
                        "smp-test",
                        source_id=overrides.get("source_id", "src-test"),
                        source_sha=overrides.get("source_sha", "3" * 64),
                        group_id=overrides.get("group_id", "grp-test"),
                        performer_group_id=overrides.get("performer_group_id", "perf-test"),
                        session_id=overrides.get("session_id", "sess-test"),
                        derived_from_asset_id=overrides.get("derived_from_asset_id"),
                    ),
                ]
                splits = {"smp-train": "train", "smp-val": "val", "smp-test": "test"}
                with self.assertRaises(SplitLeakageError):
                    validate_group_disjoint_splits(samples, splits)

    def test_bundle_rejects_synthetic_human_gold_and_cross_split_triplets_and_missing_rights(self) -> None:
        samples = [
            _sample("smp-tr-1", source_id="src-tr-1", source_sha="1" * 64, group_id="grp-tr-1", performer_group_id="perf-tr-1", session_id="sess-tr-1"),
            _sample("smp-tr-2", source_id="src-tr-2", source_sha="4" * 64, group_id="grp-tr-2", performer_group_id="perf-tr-2", session_id="sess-tr-2", rights=_rights(training_cleared=False)),
            _sample("smp-val", source_id="src-val", source_sha="2" * 64, group_id="grp-val", performer_group_id="perf-val", session_id="sess-val"),
            _sample("smp-test", source_id="src-test", source_sha="3" * 64, group_id="grp-test", performer_group_id="perf-test", session_id="sess-test"),
        ]
        splits = {"smp-tr-1": "train", "smp-tr-2": "train", "smp-val": "val", "smp-test": "test"}
        concepts = (
            ConceptSpec("C01", "arabesque", "static_pose", "Arabesque pose", ("arabesk",), "extended back leg", ("attitude",)),
        )
        queries = (QuerySpec("q-test", "arabesque", "FR", "C01", "image", True, True),)
        judgments = (
            JudgmentRecord("q-test", "smp-test", "rev-1", "STRICT", 3, None, "SYNTHETIC_FIXTURE", "v1", True),
        )

        # synthetic_only=True + human_gold_accepted=True must fail validation
        bad_gold = DatasetBundle(
            bundle_id="b-bad-gold",
            samples=tuple(samples),
            concepts=concepts,
            queries=queries,
            judgments=judgments,
            triplets=(TripletRecord("t-1", "arabesque", "C01", "smp-tr-1", "smp-tr-2", "train", "pose"),),
            split_by_sample_id=splits,
            synthetic_only=True,
            human_gold_accepted=True,
        )
        rep_gold = validate_dataset_bundle(bad_gold)
        self.assertFalse(rep_gold.valid)
        self.assertTrue(rep_gold.errors)

        # Train triplet touching val/test sample must fail validation
        bad_triplet = DatasetBundle(
            bundle_id="b-bad-triplet",
            samples=tuple(samples),
            concepts=concepts,
            queries=queries,
            judgments=judgments,
            triplets=(TripletRecord("t-leak", "arabesque", "C01", "smp-tr-1", "smp-test", "train", "pose"),),
            split_by_sample_id=splits,
            synthetic_only=True,
            human_gold_accepted=False,
        )
        rep_triplet = validate_dataset_bundle(bad_triplet)
        self.assertFalse(rep_triplet.valid)

        # Training rights required -> fails on smp-tr-2 (training_cleared=False)
        ok_structure_missing_rights = DatasetBundle(
            bundle_id="b-rights",
            samples=tuple(samples),
            concepts=concepts,
            queries=queries,
            judgments=judgments,
            triplets=(TripletRecord("t-ok", "arabesque", "C01", "smp-tr-1", "smp-tr-2", "train", "pose"),),
            split_by_sample_id=splits,
            synthetic_only=True,
            human_gold_accepted=False,
        )
        self.assertTrue(validate_dataset_bundle(ok_structure_missing_rights, require_training_rights=False).valid)
        self.assertFalse(validate_dataset_bundle(ok_structure_missing_rights, require_training_rights=True).valid)

    def test_non_synthetic_training_requires_derived_artifact_and_retention_ref(self) -> None:
        r_missing_derived = RightsRecord(
            rights_cleared=True,
            training_cleared=True,
            cloud_transfer_cleared=False,
            minors_excluded=True,
            license_or_grant_ref="grant-001",
            pii_redacted=True,
            derived_artifact_cleared=None,
            retention_deletion_ref=None,
        )
        s_tr = SampleRecord("s-tr", "src-1", "1" * 64, "g-1", "p-1", "se-1", None, "image", None, r_missing_derived, False)
        s_va = SampleRecord("s-va", "src-2", "2" * 64, "g-2", "p-2", "se-2", None, "image", None, r_missing_derived, False)
        s_te = SampleRecord("s-te", "src-3", "3" * 64, "g-3", "p-3", "se-3", None, "image", None, r_missing_derived, False)
        bundle = DatasetBundle(
            bundle_id="real-bundle-01",
            samples=(s_tr, s_va, s_te),
            concepts=(ConceptSpec("C01", "arabesque", "static_pose", "Arabesque", ("arabesk",), "leg", ("attitude",)),),
            queries=(QuerySpec("q-1", "arabesque", "FR", "C01", "image", True, True),),
            judgments=(
                JudgmentRecord(
                    "q-1", "s-te", "rev-1", "STRICT", 3, "VISUALLY_OBSERVED",
                    "OBSERVED", "v1", False, uncertainty="low", adjudication_ref="adj-1",
                ),
            ),
            triplets=(),
            split_by_sample_id={"s-tr": "train", "s-va": "val", "s-te": "test"},
            synthetic_only=False,
            human_gold_accepted=True,
        )
        rep = validate_dataset_bundle(bundle, require_training_rights=True)
        self.assertFalse(rep.valid)
        self.assertTrue(any("DERIVED_ARTIFACT_RIGHTS_MISSING" in e for e in rep.errors))
        self.assertTrue(any("RETENTION_DELETION_REF_MISSING" in e for e in rep.errors))


if __name__ == "__main__":
    unittest.main()
