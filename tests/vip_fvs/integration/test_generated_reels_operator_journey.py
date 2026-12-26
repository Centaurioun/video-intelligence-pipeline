"""Integration tests for W6 / M6 cohesive generated-only Reels operator journey & restart recovery."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

import pytest

import gate0
import gate0.media.source_guard
from gate0.policy import PolicyDecision
import gate3
import gate3.authority
import gate3.container
import gate3.fixturegen
from gate3.plan import EditPlanRevision
from gate3.refinement import is_binding_eligible
import persistent_local_index
import vip_fvs
from vip_fvs import candidate_quality as cq
from vip_fvs import cli_reels_journey as crj
from vip_fvs import multi_source_index as msi
from vip_fvs import multi_source_recovery as msr
from vip_fvs import multi_source_retrieval as msret
from vip_fvs import reels_contracts as rc
from vip_fvs import reels_proposal as rp
from vip_fvs import source_adapter as sa
from vip_fvs import synthetic_recipe as sr
from vip_fvs import temporal_handles as th
from vip_fvs import timeline_interchange as ti


WORKTREE_ROOT = Path(__file__).resolve().parents[3]
EXPECTED_GATE0_TREE_SHA256 = "ea46f41a05ce168607d88fb5516b4e8f3cd30c71af88ef4252e24b4f58ac599d"
EXPECTED_GATE3_TREE_SHA256 = "a25978c99d86ac0d86efd30c38bc832b4f649d6676fa1cd4a0a2b74e4fe17e0d"


def _tree_digest(rel_dir: str, expected_count: int) -> str:
    root = WORKTREE_ROOT / rel_dir
    files = sorted(
        p
        for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    )
    assert len(files) == expected_count
    lines = "".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(WORKTREE_ROOT).as_posix()}\n"
        for p in files
    )
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_erratum_c_runtime_import_origin_and_frozen_assets() -> None:
    modules: list[tuple[str, Any]] = [
        ("vip_fvs", vip_fvs),
        ("vip_fvs.cli_reels_journey", crj),
        ("vip_fvs.reels_contracts", rc),
        ("vip_fvs.reels_proposal", rp),
        ("vip_fvs.timeline_interchange", ti),
        ("vip_fvs.temporal_handles", th),
        ("vip_fvs.candidate_quality", cq),
        ("vip_fvs.multi_source_index", msi),
        ("vip_fvs.multi_source_retrieval", msret),
        ("vip_fvs.multi_source_recovery", msr),
        ("vip_fvs.source_adapter", sa),
        ("vip_fvs.synthetic_recipe", sr),
        ("gate0.media.source_guard", gate0.media.source_guard),
        ("gate3", gate3),
        ("persistent_local_index", persistent_local_index),
    ]
    for name, mod in modules:
        mod_file = getattr(mod, "__file__", None)
        assert mod_file is not None, f"{name} missing __file__"
        resolved = Path(mod_file).resolve()
        assert resolved.is_relative_to(WORKTREE_ROOT), (
            f"Erratum C violation: {name} resolved to {resolved}, outside {WORKTREE_ROOT}"
        )
    for gp in gate0.__path__:
        assert Path(gp).resolve().is_relative_to(WORKTREE_ROOT)

    assert _tree_digest("src/gate0", 59) == EXPECTED_GATE0_TREE_SHA256
    assert _tree_digest("src/gate3", 33) == EXPECTED_GATE3_TREE_SHA256


def test_end_to_end_generated_reels_operator_journey_all_stages(tmp_path: Path) -> None:
    """Scenario A, B, C, D, E, H, J: full generated-only journey across 4 occurrences (2 identical bytes + mixed VFR/CFR)."""
    out_dir = tmp_path / "journey_full"
    receipt = crj.run_generated_reels_journey(
        output_root=out_dir,
        query="ballet rehearsal spin performance",
        seed=42,
        target_duration_seconds=30,
        requested_variant_count=5,
    )

    assert isinstance(receipt, dict)
    assert receipt["schema_version"] == crj.JOURNEY_RECEIPT_SCHEMA
    assert receipt["status"] == "COMPLETED"
    assert receipt["synthetic_only"] is True
    assert receipt["export_eligible"] is False
    assert receipt["human_gold_accepted"] is False
    assert receipt["external_nle_import"] == "NOT_OBSERVED"
    assert receipt["source_bytes_unchanged"] is True
    assert receipt["requested_variant_count"] == 5
    assert receipt["variant_count"] == 5

    # Verify all 6 stages completed in receipt and journal
    journal_path = out_dir / "journey_journal.json"
    receipt_path = out_dir / "journey_receipt.json"
    assert journal_path.is_file()
    assert receipt_path.is_file()

    journal_doc = json.loads(journal_path.read_text(encoding="utf-8"))
    assert journal_doc["schema_version"] == crj.JOURNEY_JOURNAL_SCHEMA
    assert tuple(journal_doc["completed_stages"]) == crj.JOURNEY_STAGES
    for stage_name in crj.JOURNEY_STAGES:
        stage_entry = journal_doc["stages"][stage_name]
        assert stage_entry["status"] == "COMPLETED"
        assert stage_entry["artifact_digests"]

    # Stage 1: Manifest v1.1 + >=3 occurrences + two distinct occurrences with identical bytes + recipe descriptors
    manifest_path = out_dir / "manifest.json"
    manifest = sa.load_multi_source_manifest(manifest_path, allowed_root=out_dir)
    assert manifest.schema_version == rc.MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    assert manifest.manifest_digest == receipt["manifest_digest"]
    assert len(manifest.entries) >= 4

    by_sha: dict[str, list[sa.SourceManifestEntry]] = {}
    for entry in manifest.entries:
        assert entry.occurrence_identity_state == "VERIFIED"
        assert entry.occurrence_id is not None
        assert entry.occurrence_id != entry.revision_id
        assert entry.custody_state == "PRESERVED"
        assert entry.source_path.is_file()
        assert _sha256_file(entry.source_path) == entry.source_sha256
        by_sha.setdefault(entry.source_sha256, []).append(entry)

    identical_byte_groups = [entries for entries in by_sha.values() if len(entries) >= 2]
    assert len(identical_byte_groups) >= 1, "must include two distinct occurrences of identical bytes"
    dup_pair = identical_byte_groups[0]
    assert dup_pair[0].occurrence_id != dup_pair[1].occurrence_id
    assert dup_pair[0].revision_id != dup_pair[1].revision_id
    assert dup_pair[0].source_path != dup_pair[1].source_path

    # Verify synthetic recipe descriptors validate through synthetic_recipe.load_synthetic_recipe
    provenance_doc = json.loads((out_dir / "generated_fixture_provenance.json").read_text(encoding="utf-8"))
    assert provenance_doc["authority"] == "SYNTHETIC_ONLY"
    for occ_info in provenance_doc["occurrences"]:
        recipe_file = Path(occ_info["recipe_path"])
        loaded_recipe = sr.load_synthetic_recipe(recipe_file.read_bytes(), scenario=occ_info["fixture_id"])
        assert loaded_recipe["source_kind"] == "synthetic"

    # Stage 2: Retrieval & candidate quality preserved both identical-byte occurrences
    retrieval_doc = json.loads((out_dir / "retrieval_candidates.json").read_text(encoding="utf-8"))
    cand_occ_ids = {c["occurrence_id"] for c in retrieval_doc["candidates"]}
    assert dup_pair[0].occurrence_id in cand_occ_ids
    assert dup_pair[1].occurrence_id in cand_occ_ids
    for c in retrieval_doc["candidates"]:
        assert c["candidate_type"] == "POINT"
        assert c["evidence_class"] == "MATCHED"
        assert c["binding_eligible"] is False
        assert c["occurrence_identity_state"] == "VERIFIED"
        assert c["stream_attribution_state"] == "VERIFIED"

    quality_doc = json.loads((out_dir / "candidate_quality_report.json").read_text(encoding="utf-8"))
    assert quality_doc["coverage"]["embedding_mode"] == "SYNTHETIC_FAKE_EMBEDDINGS"
    assert quality_doc["coverage"]["semantic_quality_claimed"] is False

    # Stage 3: Temporal refinement produced MeasuredClipWithHandles with Gate-3 binding eligibility
    clips_doc = json.loads((out_dir / "measured_clips.json").read_text(encoding="utf-8"))
    measured_clips = [rc.MeasuredClipWithHandles.from_record(item) for item in clips_doc["clips"]]
    assert len(measured_clips) >= 4
    timebases_seen = set()
    for clip in measured_clips:
        assert clip.evidence_class == "MEASURED"
        assert clip.binding_eligible is True
        assert is_binding_eligible(clip.core_refinement_dict()) is True
        assert is_binding_eligible(clip.handle_refinement_dict()) is True
        timebases_seen.add((clip.source_timebase_num, clip.source_timebase_den))
    assert len(timebases_seen) >= 2, "must exercise mixed timebases across occurrences"

    # Stage 4: Proposal generation produced 5 materially distinct variants
    proposal_set = rp.load_reels_proposal_set(
        out_dir / "proposal_set.json",
        allowed_root=out_dir,
        expected_digest=receipt["proposal_set_digest"],
    )
    assert proposal_set.status == "PROPOSAL"
    assert proposal_set.binding_eligible is False
    assert proposal_set.export_eligible is False
    assert len(proposal_set.variants) == 5
    signatures = {v.structural_signature() for v in proposal_set.variants}
    assert len(signatures) == 5

    # Stage 5: EditableTimelineInterchange + OTIO JSON round-trip + SYNTHETIC_HUMAN EditPlanRevision
    assert len(receipt["interchange_digests"]) == 5
    for var in proposal_set.variants:
        ichg_path = out_dir / "interchange" / f"interchange_{var.variant_id}.json"
        otio_path = out_dir / "interchange" / f"otio_{var.variant_id}.otio.json"
        plan_path = out_dir / "interchange" / f"synthetic_edit_plan_{var.variant_id}.json"
        assert ichg_path.is_file()
        assert otio_path.is_file()
        assert plan_path.is_file()

        expected_ichg_digest = receipt["interchange_digests"][var.variant_id]
        loaded_ichg = ti.load_editable_timeline_interchange(
            ichg_path,
            allowed_root=out_dir,
            expected_digest=expected_ichg_digest,
        )
        roundtripped_otio = ti.load_otio_timeline_json(
            otio_path,
            allowed_root=out_dir,
            expected_digest=expected_ichg_digest,
        )
        assert roundtripped_otio.interchange_digest == loaded_ichg.interchange_digest
        assert roundtripped_otio.external_nle_import == "NOT_OBSERVED"
        assert roundtripped_otio.export_eligible is False
        assert roundtripped_otio.binding_eligible is False

        plan_doc = json.loads(plan_path.read_text(encoding="utf-8"))
        assert plan_doc["plan_scope"] == "SYNTHETIC_FIXTURE"
        assert plan_doc["export_eligible"] is False
        assert plan_doc["real_authority_eligible"] is False
        assert plan_doc["external_nle_import"] == "NOT_OBSERVED"


@pytest.mark.parametrize(
    "stop_stage",
    [
        "FIXTURE_AND_MANIFEST",
        "INDEX_AND_RETRIEVE",
        "TEMPORAL_REFINEMENT",
        "PROPOSAL_GENERATION",
        "INTERCHANGE_AND_QC_DIAGNOSTICS",
    ],
)
def test_deterministic_interruption_and_resume_matches_uninterrupted_run(
    tmp_path: Path, stop_stage: str
) -> None:
    """Scenario I: stop after any intermediate stage, resume from checkpoint journal, verify exact digest equality."""
    import shutil

    run_dir = tmp_path / "journey_run"
    baseline = crj.run_generated_reels_journey(
        output_root=run_dir,
        query="ballet rehearsal spin performance",
        seed=99,
        target_duration_seconds=30,
        requested_variant_count=5,
    )
    shutil.rmtree(run_dir)

    partial = crj.run_generated_reels_journey(
        output_root=run_dir,
        query="ballet rehearsal spin performance",
        seed=99,
        target_duration_seconds=30,
        requested_variant_count=5,
        stop_after_stage=stop_stage,
    )
    assert partial["status"] == "PARTIAL_STOPPED"
    assert partial["stopped_after_stage"] == stop_stage
    assert not (run_dir / "journey_receipt.json").exists()

    completed = crj.run_generated_reels_journey(
        output_root=run_dir,
        query="ballet rehearsal spin performance",
        seed=99,
        target_duration_seconds=30,
        requested_variant_count=5,
        resume=True,
    )
    assert completed["status"] == "COMPLETED"
    assert completed["proposal_set_digest"] == baseline["proposal_set_digest"]
    assert completed["interchange_digests"] == baseline["interchange_digests"]
    assert completed["otio_digests"] == baseline["otio_digests"]
    assert completed["synthetic_edit_plan_digests"] == baseline["synthetic_edit_plan_digests"]
    assert completed["source_bytes_unchanged"] is True

    # Idempotent repeat execution on already-completed directory with resume=True
    repeated = crj.run_generated_reels_journey(
        output_root=run_dir,
        query="ballet rehearsal spin performance",
        seed=99,
        target_duration_seconds=30,
        requested_variant_count=5,
        resume=True,
    )
    assert repeated["status"] == "COMPLETED"
    assert repeated["receipt_digest"] == completed["receipt_digest"]
    assert repeated["proposal_set_digest"] == baseline["proposal_set_digest"]


def test_fail_closed_on_wrong_inputs_corrupt_artifacts_mutated_source_and_symlinks(
    tmp_path: Path,
) -> None:
    """Tampering, wrong pinned inputs, mutated source, unattested source, or symlink injection fail closed."""
    # 1. Resume with mismatched query / seed / target_duration / variant_count -> JOURNEY_INPUT_PIN_MISMATCH
    run_dir = tmp_path / "pin_test"
    crj.run_generated_reels_journey(
        output_root=run_dir,
        query="ballet rehearsal spin performance",
        seed=7,
        stop_after_stage="INDEX_AND_RETRIEVE",
    )
    with pytest.raises(crj.ReelsJourneyRefusal) as exc_query:
        crj.run_generated_reels_journey(
            output_root=run_dir,
            query="different query text",
            seed=7,
            resume=True,
        )
    assert exc_query.value.code == crj.JOURNEY_INPUT_PIN_MISMATCH

    with pytest.raises(crj.ReelsJourneyRefusal) as exc_seed:
        crj.run_generated_reels_journey(
            output_root=run_dir,
            query="ballet rehearsal spin performance",
            seed=8,
            resume=True,
        )
    assert exc_seed.value.code == crj.JOURNEY_INPUT_PIN_MISMATCH

    # 2. Tamper intermediate artifact (proposal_set.json) before resuming -> JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED
    tamper_dir = tmp_path / "tamper_artifact"
    crj.run_generated_reels_journey(
        output_root=tamper_dir,
        query="ballet rehearsal spin performance",
        seed=11,
        stop_after_stage="PROPOSAL_GENERATION",
    )
    pset_file = tamper_dir / "proposal_set.json"
    pset_file.write_bytes(pset_file.read_bytes() + b"\n")
    with pytest.raises(crj.ReelsJourneyRefusal) as exc_tamper:
        crj.run_generated_reels_journey(
            output_root=tamper_dir,
            query="ballet rehearsal spin performance",
            seed=11,
            resume=True,
        )
    assert exc_tamper.value.code == crj.JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED

    # 3. Corrupt journal JSON -> JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED
    corrupt_j_dir = tmp_path / "corrupt_journal"
    crj.run_generated_reels_journey(
        output_root=corrupt_j_dir,
        query="ballet rehearsal spin performance",
        seed=12,
        stop_after_stage="FIXTURE_AND_MANIFEST",
    )
    (corrupt_j_dir / "journey_journal.json").write_text("{corrupt", encoding="utf-8")
    with pytest.raises(crj.ReelsJourneyRefusal) as exc_j:
        crj.run_generated_reels_journey(
            output_root=corrupt_j_dir,
            query="ballet rehearsal spin performance",
            seed=12,
            resume=True,
        )
    assert exc_j.value.code == crj.JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED

    # 4. Mutate generated source MP4 bytes before resuming -> JOURNEY_SOURCE_MUTATED_OR_MISSING
    mut_dir = tmp_path / "mutate_source"
    crj.run_generated_reels_journey(
        output_root=mut_dir,
        query="ballet rehearsal spin performance",
        seed=15,
        stop_after_stage="INDEX_AND_RETRIEVE",
    )
    first_mp4 = sorted((mut_dir / "media").glob("*.mp4"))[0]
    first_mp4.write_bytes(first_mp4.read_bytes() + b"mutated")
    with pytest.raises(crj.ReelsJourneyRefusal) as exc_mut:
        crj.run_generated_reels_journey(
            output_root=mut_dir,
            query="ballet rehearsal spin performance",
            seed=15,
            resume=True,
        )
    assert exc_mut.value.code == crj.JOURNEY_SOURCE_MUTATED_OR_MISSING

    # 5. Unattested external source file supplied -> JOURNEY_UNATTESTED_SOURCE_REFUSED
    rogue_mp4 = tmp_path / "unattested_external.mp4"
    rogue_mp4.write_bytes(gate3.fixturegen.build_mp4(media_timescale=25, sample_deltas=(25, 25, 25)))
    with pytest.raises(crj.ReelsJourneyRefusal) as exc_unattested:
        crj.run_generated_reels_journey(
            output_root=tmp_path / "rogue_run",
            query="ballet rehearsal spin performance",
            seed=21,
            external_sources=(rogue_mp4,),
        )
    assert exc_unattested.value.code == crj.JOURNEY_UNATTESTED_SOURCE_REFUSED

    # 6. Symlink output_root -> JOURNEY_PATH_UNSAFE
    real_target = tmp_path / "real_target"
    real_target.mkdir()
    sym_root = tmp_path / "sym_root"
    sym_root.symlink_to(real_target)
    with pytest.raises(crj.ReelsJourneyRefusal) as exc_sym:
        crj.run_generated_reels_journey(
            output_root=sym_root,
            query="ballet rehearsal spin performance",
            seed=30,
        )
    assert exc_sym.value.code == crj.JOURNEY_PATH_UNSAFE


def test_cli_reels_journey_entrypoint_and_subprocess(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Scenario J: CLI main([...]) and python -m vip_fvs.cli_reels_journey execution."""
    cli_dir = tmp_path / "cli_run"
    rc_stop = crj.main(
        [
            "--output-root",
            str(cli_dir),
            "--query",
            "ballet rehearsal spin performance",
            "--seed",
            "101",
            "--target-duration-seconds",
            "30",
            "--requested-variant-count",
            "5",
            "--stop-after-stage",
            "TEMPORAL_REFINEMENT",
        ]
    )
    assert rc_stop == 0
    out_stop = json.loads(capsys.readouterr().out)
    assert out_stop["status"] == "PARTIAL_STOPPED"
    assert out_stop["stopped_after_stage"] == "TEMPORAL_REFINEMENT"

    # Resume via subprocess (`python -m vip_fvs.cli_reels_journey --resume`)
    env = dict(os.environ)
    env.pop("GIT_CONFIG_COUNT", None)
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = os.pathsep.join(
        (str(WORKTREE_ROOT / "src"), str(WORKTREE_ROOT / "experiments"))
    )
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "vip_fvs.cli_reels_journey",
            "--output-root",
            str(cli_dir),
            "--query",
            "ballet rehearsal spin performance",
            "--seed",
            "101",
            "--target-duration-seconds",
            "30",
            "--requested-variant-count",
            "5",
            "--resume",
        ],
        cwd=WORKTREE_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    sub_out = json.loads(proc.stdout)
    assert sub_out["status"] == "COMPLETED"
    assert sub_out["synthetic_only"] is True
    assert sub_out["export_eligible"] is False
    assert sub_out["external_nle_import"] == "NOT_OBSERVED"
    assert sub_out["variant_count"] == 5

    # Refusal exit code == 1 when re-running without --resume on non-empty output-root
    rc_refuse = crj.main(
        [
            "--output-root",
            str(cli_dir),
            "--query",
            "ballet rehearsal spin performance",
        ]
    )
    assert rc_refuse == 1
    refuse_out = json.loads(capsys.readouterr().out)
    assert refuse_out["status"] == "REFUSED"


def test_multi_source_recovery_v1_1_manifest_schema_forwarding(tmp_path: Path) -> None:
    """Verify multi_source_recovery.start_or_resume works with vip_fvs.multi_source_manifest.v1.1 and synthetic attestations."""
    from vip_fvs.cli_multi_source import _synthetic_admission

    media = tmp_path / "media"
    media.mkdir()
    src = media / "one.mp4"
    src.write_bytes(gate3.fixturegen.build_mp4(media_timescale=25, sample_deltas=(25, 25)))

    pol = PolicyDecision(
        policy_decision_id="pol_v1_1",
        revision_scope=("rev_v1_1",),
        purpose="DISCOVER",
        sensitivity_consent="SYNTHETIC",
        allowed_artifact_types=("source_manifest", "discovery_authorization"),
        provider_model_boundary="local_only",
        retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z",
        revocation_ref=None,
        egress_manifest_digest="a" * 64,
        decision="ALLOW",
        effective_at_use=True,
    )
    binding = sa.inventory_source(
        src,
        tmp_path / "inv_v1_1",
        pol,
        occurrence_id="occ_v1_1",
        revision_id="rev_v1_1",
        now="2026-01-01T00:00:00Z",
    )
    manifest_v1_1 = sa.build_multi_source_manifest(
        (binding,), schema_version=rc.MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    )
    assert manifest_v1_1.schema_version == rc.MULTI_SOURCE_MANIFEST_V1_1_SCHEMA

    adm_dir = tmp_path / "adm"
    adm_dir.mkdir()
    attest_path, bind_path = _synthetic_admission(manifest_v1_1.entries[0], adm_dir)
    attest_doc = json.loads(attest_path.read_text(encoding="utf-8"))
    bind_doc = json.loads(bind_path.read_text(encoding="utf-8"))

    journal_path = tmp_path / "reconcile_journal.json"
    journal = msr.start_or_resume(
        journal_path,
        manifest_v1_1,
        manifest_v1_1,
        generation_id="gen_v1_1",
        space_id="space_v1_1",
        synthetic_attestations=(attest_doc,),
        synthetic_authorizations=(bind_doc["authorization"],),
        authorize_source=lambda _e: True,
        preflight_output_root=tmp_path / "idx_out",
    )
    completed = journal.run(
        index_entry=lambda _e: "SKIPPED_UNCHANGED",
        remove_location=lambda _loc: None,
    )
    assert all(op.state == "COMPLETE" for op in completed.operations)


def test_reels_journey_sampling_cadence_pin_cli_override_and_resume_mismatch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Reels journey derives default window from model_space, pins it, supports CLI override, and fails closed on drift."""
    from fractions import Fraction
    from persistent_local_index import model_space

    default_dir = tmp_path / "cadence_default"
    crj.run_generated_reels_journey(
        output_root=default_dir,
        query="ballet rehearsal spin performance",
        seed=42,
        stop_after_stage="INDEX_AND_RETRIEVE",
    )
    expected_default = Fraction(str(model_space.SAMPLING_INTERVAL_SECONDS))
    journal_doc = json.loads((default_dir / "journey_journal.json").read_text(encoding="utf-8"))
    assert journal_doc["input_pins"]["near_duplicate_window_seconds"] == {
        "numerator": expected_default.numerator,
        "denominator": expected_default.denominator,
    }
    quality_doc = json.loads((default_dir / "candidate_quality_report.json").read_text(encoding="utf-8"))
    assert quality_doc["explicit_duplicate_group_count"] == len(quality_doc["duplicate_groups"])

    # Resuming with a different temporal window fails closed with JOURNEY_INPUT_PIN_MISMATCH.
    with pytest.raises(crj.ReelsJourneyRefusal) as exc_window:
        crj.run_generated_reels_journey(
            output_root=default_dir,
            query="ballet rehearsal spin performance",
            seed=42,
            near_duplicate_window_seconds=Fraction(2, 1),
            resume=True,
        )
    assert exc_window.value.code == crj.JOURNEY_INPUT_PIN_MISMATCH

    # Resuming with an equivalent rational string succeeds.
    resumed = crj.run_generated_reels_journey(
        output_root=default_dir,
        query="ballet rehearsal spin performance",
        seed=42,
        near_duplicate_window_seconds="4.5",
        resume=True,
        stop_after_stage="INDEX_AND_RETRIEVE",
    )
    assert resumed["status"] == "PARTIAL_STOPPED"

    # CLI override widens window to 7s so same-source hits (5.005s-6.5s apart) form temporal groups.
    override_dir = tmp_path / "cadence_override"
    rc_ok = crj.main(
        [
            "--output-root",
            str(override_dir),
            "--query",
            "ballet rehearsal spin performance",
            "--seed",
            "42",
            "--near-duplicate-window-seconds",
            "7",
            "--stop-after-stage",
            "INDEX_AND_RETRIEVE",
        ]
    )
    assert rc_ok == 0
    _ = json.loads(capsys.readouterr().out)
    override_journal = json.loads((override_dir / "journey_journal.json").read_text(encoding="utf-8"))
    assert override_journal["input_pins"]["near_duplicate_window_seconds"] == {
        "numerator": 7,
        "denominator": 1,
    }
    override_quality = json.loads((override_dir / "candidate_quality_report.json").read_text(encoding="utf-8"))
    assert override_quality["explicit_duplicate_group_count"] == len(override_quality["duplicate_groups"])
    group_kinds = {g["group_kind"] for g in override_quality["duplicate_groups"]}
    assert "IDENTICAL_CONTENT_OCCURRENCES" in group_kinds
    assert "TEMPORAL_PROXIMITY_SAME_SOURCE" in group_kinds
    multi_group_views = [
        v for v in override_quality["selected_candidates"] if len(v["duplicate_group_ids"]) >= 2
    ]
    assert multi_group_views, "expected duplicated source candidates to retain both identical and temporal group IDs"
    for view in multi_group_views:
        assert view["duplicate_group_id"] == view["duplicate_group_ids"][0]

    # Invalid CLI overrides fail closed with JOURNEY_INPUT_PIN_MISMATCH.
    for bad_val in ("-1", "not-a-number"):
        rc_bad = crj.main(
            [
                "--output-root",
                str(tmp_path / f"bad_{bad_val}"),
                "--near-duplicate-window-seconds",
                bad_val,
            ]
        )
        assert rc_bad == 1
        err_doc = json.loads(capsys.readouterr().out)
        assert err_doc["status"] == "REFUSED"
        assert err_doc["error"] == crj.JOURNEY_INPUT_PIN_MISMATCH

