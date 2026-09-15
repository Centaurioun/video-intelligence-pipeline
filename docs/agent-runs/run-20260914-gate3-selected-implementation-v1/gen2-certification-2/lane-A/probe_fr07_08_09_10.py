#!/usr/bin/env python3
"""Certifier A (probe) — FR-07 receipt, FR-08 run-manifest, FR-09 resources, FR-10 schemas,
plus the canonical evidence-class discipline.

Authority basis: contract Sec.3 (five canonical classes; NOT_OBSERVED is a status marker),
contract Sec.4 FR-07/FR-08/FR-09/FR-10, contract Sec.10, Appendix A.1-A.13, CANONICAL_CONTRACTS
Sec.2/Sec.3/Sec.6.

Run from the repository root:  PYTHONPATH=src python3 <this file>
"""
import copy, hashlib, json, os, pathlib, shutil, subprocess, sys, tempfile, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / "src"))

from gate3 import runmanifest
from gate3.container import parse_iso_bmff_timing
from gate3.lease import (
    DISK_CEILING_MIB, MAX_CONCURRENCY, WALL_CLOCK_CEILING_SECONDS, Lease, _lock_path,
    resource_consistency_errors,
)
from gate3.fixturegen import generate_fixture
from gate3.mapping import HOP_TIMELINE_TO_RENDERED, MappingArtifact
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.rational import TimeBase
from gate3.receipt import (
    build_receipt, measurement_record, manifest_identity_errors, manifest_inventory_errors,
    resource_evidence_substance_errors, suite_completeness_errors,
)
from gate3.refinement import refine, is_binding_eligible
from gate3.schema_subset import validate as schema_validate
from gate3.verify import CONTRACT_BLOB, canonical_contract_blob_digest, run_verification

TOOL = {"name": "certA-probe", "version": "1"}
CAND = "a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932"
ATT = "certA-receipt-attempt"
SCHEMAS = pathlib.Path("schemas/gate3")
REQUIRED = ("ingress_candidate", "prerevision", "refinement", "editorial_decision",
            "presentation_manifest", "edit_plan_revision", "timeline_placement",
            "mapping_artifact", "qc_report", "verifier_attestation", "fixture_attestation",
            "run_manifest")
CANONICAL_EVIDENCE = {"MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED",
                      "EDITORIAL_INFERENCE"}
CANONICAL_STATUS = {"DRAFT", "REFINED", "REVIEWED", "RENDERED", "PASS", "REVISE", "BLOCKED"}
CANONICAL_DOMAINS = {"semantic_seconds", "technical_window", "matched_offset", "source_pts",
                     "source_frame", "proxy_time", "timeline_time", "rendered_output"}
EXPECTED_REQUIRED = {
    "ingress_candidate": {"assertion_id", "source_revision_id", "interval_id", "stream_index",
                          "time_domain", "origin_description", "start", "end", "endpoint_semantics",
                          "evidence_assertion_refs", "producer_attempt_id", "evidence_class",
                          "producer_kind", "invocation_ref", "precision", "uncertainty",
                          "assertion_status", "refinement_eligibility", "observation_group_key",
                          "binding_eligible"},
    "prerevision": {"record_id", "occurrence_ref", "revision_resolution"},
    "refinement": {"refinement_id", "attempt_id", "source_revision_id", "source_content_digest",
                   "stream_index", "evidence_class", "time_domain", "precision", "start_ticks",
                   "end_ticks", "endpoint_semantics", "time_base", "method", "method_kind",
                   "replay_availability", "produced_by_gate3_refinement_attempt"},
    "editorial_decision": {"decision_id", "principal_kind", "principal_ref", "decided_on_refinement",
                           "decided_on_revision", "decision_class", "rationale", "options_considered"},
    "presentation_manifest": {"shown", "order", "visible_scores", "ordering_policy",
                              "tie_break_policy", "scores_authority"},
    "edit_plan_revision": {"plan_id", "plan_revision", "digest", "placements", "pinned_refinements",
                           "pinned_decisions", "source_revision_ids", "plan_scope"},
    "timeline_placement": {"placement_id", "plan_id", "plan_revision", "source_interval_ref",
                           "editorial_decision_ref", "track", "order_index", "timeline_start_ticks",
                           "timeline_end_ticks", "mapping_artifact_ref", "timeline_domain",
                           "playback_speed", "transition"},
    "mapping_artifact": {"mapping_id", "artifact_type", "digest", "parents", "producer_attempt_id",
                         "retention", "availability", "hop", "method", "mapping_form",
                         "validated_sample", "residual", "reconstruction"},
    "qc_report": {"report_id", "artifact_id", "qc_scope", "edit_qc_status", "checks",
                  "supporting_evidence_refs"},
    "verifier_attestation": {"attestation_id", "subject_assertion_refs", "verifier_entry_point_id",
                             "verifier_attempt_id", "producing_entry_point_ids", "named_inputs",
                             "named_input_digest", "method", "configuration_digest",
                             "observed_result", "agreement", "independent_of_producer",
                             "NOT_OBSERVED"},
    "fixture_attestation": {"fixture_id", "fixture_scope", "principal_kind", "production_eligible",
                            "real_authority_eligible", "generated_from_recipe_ref", "recipe_digest",
                            "oracle_refs", "NOT_OBSERVED"},
    "run_manifest": {"run_id", "attempt_id", "idempotency_key", "input_revision_refs",
                     "policy_decision_refs", "profile_config_digests", "tool_runtime_observations",
                     "output_artifact_digests", "failures"},
}
CANONICAL_VOCABULARIES = {
    "time_domain": CANONICAL_DOMAINS,
    "edit_qc_status": CANONICAL_STATUS,
    "evidence_class": CANONICAL_EVIDENCE,
    "producer_kind": {"human", "deterministic_tool", "model", "comparison_method"},
    "assertion_status": {"ACTIVE", "UNCERTAIN", "NOT_OBSERVED", "SUPERSEDED"},
    "provider_status": {"SUCCESS", "PARTIAL", "FAILED", "UNSUPPORTED", "ESCALATED"},
    "refinement_eligibility": {"ELIGIBLE", "NOT_ELIGIBLE", "BLOCKED"},
    "method_kind": {"deterministic", "model_scored", "human_judged"},
    "precision": {"semantic-window", "source-pts", "source-frame", "timeline-rational",
                  "rendered-output"},
    "qc_scope": {"technical", "editorial"},
}
RESULTS = []


def check(tag, ok, detail=""):
    RESULTS.append((tag, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'}  {tag}  {detail}")


def note(tag, detail):
    print(f"NOTE  {tag}  {detail}")


def schema(name):
    return json.loads((SCHEMAS / f"{name}.json").read_text())


def write_json(path, payload):
    pathlib.Path(path).write_text(json.dumps(payload, indent=2, sort_keys=True))


def schema_tokens(doc):
    out, stack = set(), [doc]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            if isinstance(node.get("const"), str):
                out.add(node["const"])
            if isinstance(node.get("enum"), list):
                out.update(v for v in node["enum"] if isinstance(v, str))
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
    return out


def resource_evidence(wall=1.0, disk=1.0, children=1, failure=None):
    return {"observed_wall_clock_seconds": wall, "observed_peak_disk_mib": disk,
            "observed_max_heavy_children": children, "configured_concurrency": MAX_CONCURRENCY,
            "ceilings": {"wall_clock_seconds": WALL_CLOCK_CEILING_SECONDS, "disk_mib": DISK_CEILING_MIB,
                         "concurrency": MAX_CONCURRENCY},
            "resource_failure": failure}


def honest_chain(work):
    work = pathlib.Path(work)
    fx = generate_fixture("cfr_4s_shape", work, out_name="selected-candidate.mp4")
    m = parse_iso_bmff_timing(fx["path"])
    table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
    ref = refine(table, (0, 50), attempt_id=ATT, tool_identity=TOOL, time_domain="source_pts",
                 precision="source-pts", source_revision_id="rev", source_content_digest=fx["sha256"],
                 stream_index=0, container_path=fx["path"])
    run_verification(evidence_dir=str(work), subjects=[ref], container_path=fx["path"], attempt_id=ATT)
    write_json(work / "container-measurement.json", measurement_record(m))
    write_json(work / "resource-evidence.json", resource_evidence())
    # scripts/make-gate3-receipt.py reads `<evidence-dir>/lease-evidence.json`.
    write_json(work / "lease-evidence.json", resource_evidence())
    manifest = runmanifest.build_run_manifest(
        run_id="certA-run", attempt_id=ATT, idempotency_key="certA-idem",
        input_revision_refs=[CAND], policy_decision_refs=[], profile_config_digests=[],
        tool_runtime_observations={"modules_executed": 7, "tests_passed": 1},
        output_artifact_digests=[], failures=[],
        resource_evidence_ref=str(work / "resource-evidence.json"))
    runmanifest.persist_run_manifest(manifest, work / "run-manifest.json")
    vfr = generate_fixture("vfr_nonuniform", work, out_name="fixture.mp4")
    # A second, self-consistent CFR control from a DIFFERENT candidate (B2 wrong-candidate attack).
    other = generate_fixture("cfr_30000_1001", work, out_name="other-control.mp4")
    from gate3.discriminating import REPORT_NAME, build_discriminating_report
    build_discriminating_report(control_path=fx["path"], fixture_path=vfr["path"],
                                verifier_attempt_id=ATT, out_dir=str(work))
    other_out = work / "b2-other-candidate"
    build_discriminating_report(control_path=other["path"], fixture_path=vfr["path"],
                                verifier_attempt_id=ATT, out_dir=str(other_out))
    base = {
        "candidate_sha": CAND, "suite_command": "bash scripts/run-gate3-suite.sh", "passed": 1,
        "verifier_report_path": str(work / "verification-report.json"),
        "container_measurement_path": str(work / "container-measurement.json"),
        "resource_evidence_path": str(work / "resource-evidence.json"),
        "subject_ref": ref["refinement_id"],
        "discriminating_report_path": str(work / REPORT_NAME),
        "expected_verifier_attempt_id": ATT,
        "control_container_path": fx["path"], "fixture_container_path": vfr["path"],
        "run_manifest_path": str(work / "run-manifest.json"),
    }
    return {"work": work, "fx": fx, "m": m, "ref": ref, "vfr": vfr, "other": other,
            "base": base, "manifest": manifest,
            "other_b2_path": str(other_out / REPORT_NAME)}


def main():
    if not pathlib.Path("src/gate3").is_dir():
        print("ABORT: run from the repository root (load-bearing inventory is cwd-relative)")
        return 2

    # ================================================================= FR-07
    with tempfile.TemporaryDirectory(prefix="certA-fr07-") as d:
        chain = honest_chain(d)
        rc = build_receipt(**chain["base"])
        check("FR-07.honest_chain_is_claimable",
              rc["m3_would_be_claimable"] is True and rc["m3_blocked_by"] is None
              and rc["evidence_errors"] == [],
              f"blocked_by={rc['m3_blocked_by']} errors={rc['evidence_errors']}")
        check("FR-07.receipt_records_exact_candidate_and_attempt_binding",
              rc["candidate_sha"] == CAND
              and rc["suite_completeness_evidence"]["derived_from"] == "persisted_run_manifest"
              and rc["suite_completeness_evidence"]["modules_executed"] == 7,
              f"derived_from={rc['suite_completeness_evidence']['derived_from']}")
        check("FR-07.maturity_not_promoted", rc["maturity_claimed"] == "M1_CONTRACTED", "")

        attacks = [
            ("wrong_sha", {"candidate_sha": "0" * 40}, "CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA"),
            ("unbound_sha", {"candidate_sha": "UNBOUND"}, "CANDIDATE_SHA_UNBOUND"),
            ("fake_pass_count", {"passed": 1000000}, "PASS_COUNT_NOT_ATTRIBUTABLE"),
            ("attempt_unbound", {"expected_verifier_attempt_id": None}, "VERIFIER_ATTEMPT_ID_UNBOUND"),
            ("wrong_attempt", {"expected_verifier_attempt_id": "other"},
             "VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT"),
            ("manifest_absent", {"run_manifest_path": str(pathlib.Path(d) / "absent.json")},
             "RUN_MANIFEST_FILE_ABSENT"),
            ("measurement_absent",
             {"container_measurement_path": str(pathlib.Path(d) / "absent-meas.json")},
             "CONTAINER_MEASUREMENT_FILE_ABSENT"),
            ("resource_absent",
             {"resource_evidence_path": str(pathlib.Path(d) / "absent-res.json")},
             "RESOURCE_EVIDENCE_FILE_ABSENT"),
            ("b2_other_candidate",
             {"discriminating_report_path": chain["other_b2_path"],
              "control_container_path": chain["other"]["path"]},
             "DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE"),
        ]
        for label, patch, axis in attacks:
            try:
                out = build_receipt(**{**chain["base"], **patch})
            except Exception as exc:  # noqa: BLE001
                check(f"FR-07.attack_{label}_blocked", False, f"RAISED {type(exc).__name__}: {exc}")
                continue
            vocab = [out.get("m3_blocked_by")] + list(out.get("evidence_errors") or [])
            hit = any(axis in v for v in vocab)
            check(f"FR-07.attack_{label}_blocked",
                  out["m3_would_be_claimable"] is False and hit,
                  f"blocked_by={out['m3_blocked_by']} axis_present={hit}")

        # manifest-content attacks
        man = copy.deepcopy(chain["manifest"])
        man_fail = copy.deepcopy(man); man_fail["failures"] = [{"module": "x", "kind": "FAILED"}]
        p = pathlib.Path(d) / "man-failures.json"; write_json(p, man_fail)
        out = build_receipt(**{**chain["base"], "run_manifest_path": str(p)})
        check("FR-07.manifest_with_failures_blocks",
              out["m3_would_be_claimable"] is False
              and any("RUN_MANIFEST_RECORDS_FAILURES" in e for e in out["evidence_errors"]),
              f"blocked_by={out['m3_blocked_by']}")

        man_noinv = copy.deepcopy(man); man_noinv.pop("output_artifact_digests")
        p = pathlib.Path(d) / "man-noinv.json"; write_json(p, man_noinv)
        out = build_receipt(**{**chain["base"], "run_manifest_path": str(p)})
        check("FR-07.manifest_without_inventory_blocks",
              out["m3_would_be_claimable"] is False
              and any("RUN_MANIFEST_INVENTORY_ABSENT" in e for e in out["evidence_errors"]),
              f"errors={out['evidence_errors'][:2]}")

        man_tamper = copy.deepcopy(man)
        first = man_tamper["output_artifact_digests"][0]
        rel, dig = first.rsplit(":", 1)
        man_tamper["output_artifact_digests"][0] = rel + ":" + ("0" * 64)
        p = pathlib.Path(d) / "man-tamper.json"; write_json(p, man_tamper)
        out = build_receipt(**{**chain["base"], "run_manifest_path": str(p)})
        check("FR-07.tampered_inventory_digest_blocks",
              out["m3_would_be_claimable"] is False
              and any("RUN_MANIFEST_INVENTORY_INCONSISTENT" in e for e in out["evidence_errors"]),
              f"errors={out['evidence_errors'][:2]}")

        man_short = copy.deepcopy(man)
        removed = man_short["output_artifact_digests"].pop()
        p = pathlib.Path(d) / "man-short.json"; write_json(p, man_short)
        out = build_receipt(**{**chain["base"], "run_manifest_path": str(p)})
        check("FR-07.incomplete_inventory_blocks",
              out["m3_would_be_claimable"] is False
              and any("RUN_MANIFEST_INVENTORY_INCOMPLETE" in e for e in out["evidence_errors"]),
              f"removed={removed.rsplit(':', 1)[0]}")

        man_overclaim = copy.deepcopy(man)
        man_overclaim["tool_runtime_observations"] = {"modules_executed": 2, "tests_passed": 5}
        p = pathlib.Path(d) / "man-overclaim.json"; write_json(p, man_overclaim)
        out = build_receipt(**{**chain["base"], "run_manifest_path": str(p), "passed": 5})
        check("FR-07.pass_count_exceeding_modules_blocks",
              out["m3_would_be_claimable"] is False
              and any("PASS_COUNT_EXCEEDS_MODULES_EXECUTED" in e for e in out["evidence_errors"]),
              f"errors={out['evidence_errors'][:2]}")

        # tampered persisted measurement digest (one-sided) => named-input digest mismatch
        meas = json.loads((pathlib.Path(d) / "container-measurement.json").read_text())
        meas["source_bytes_sha256"] = "f" * 64
        p = pathlib.Path(d) / "meas-tampered.json"; write_json(p, meas)
        out = build_receipt(**{**chain["base"], "container_measurement_path": str(p)})
        check("FR-07.tampered_measurement_digest_blocks",
              out["m3_would_be_claimable"] is False
              and (out["m3_blocked_by"] == "VERIFIER_REPORT_INVALID"
                   or any("NAMED_INPUT_DIGEST_MISMATCH" in e for e in out["evidence_errors"])),
              f"blocked_by={out['m3_blocked_by']}")

        # tampered verifier report strings
        rep = json.loads((pathlib.Path(d) / "verification-report.json").read_text())
        rep2 = copy.deepcopy(rep); rep2["attestation"]["subject_assertion_refs"] = ["other"]
        p = pathlib.Path(d) / "report-tampered.json"; write_json(p, rep2)
        out = build_receipt(**{**chain["base"], "verifier_report_path": str(p)})
        check("FR-07.tampered_report_subjects_block",
              out["m3_would_be_claimable"] is False
              and any("SUBJECT_NOT_COVERED" in e for e in out["evidence_errors"]),
              f"errors={out['evidence_errors'][:2]}")

        # resource ceiling breach
        write_json(pathlib.Path(d) / "res-breach.json", resource_evidence(wall=9999.0))
        out = build_receipt(**{**chain["base"],
                               "resource_evidence_path": str(pathlib.Path(d) / "res-breach.json")})
        check("FR-07.resource_ceiling_breach_blocks",
              out["m3_would_be_claimable"] is False
              and any("RESOURCE_CEILING" in e or "RESOURCE_EVIDENCE_SELF_INCONSISTENT" in e
                      for e in out["evidence_errors"]),
              f"blocked_by={out['m3_blocked_by']}")

        write_json(pathlib.Path(d) / "res-vacuous.json", {})
        out = build_receipt(**{**chain["base"],
                               "resource_evidence_path": str(pathlib.Path(d) / "res-vacuous.json")})
        check("FR-07.vacuous_resource_evidence_blocks",
              out["m3_would_be_claimable"] is False
              and any("RESOURCE_EVIDENCE_NOT_SUBSTANTIVE" in e for e in out["evidence_errors"]),
              f"blocked_by={out['m3_blocked_by']}")

        # FR-07 disclosed residual (gen2 BLOCKER-5 "characterised residual, NOT closed"): a wholly
        # fabricated but internally consistent manifest is not distinguishable from a real execution
        # inside receipt.py, because the runner persists no per-module execution record.
        forged_manifest = runmanifest.build_run_manifest(
            run_id="forged", attempt_id=ATT, idempotency_key="forged",
            input_revision_refs=[CAND], policy_decision_refs=[], profile_config_digests=[],
            tool_runtime_observations={"modules_executed": 47, "tests_passed": 47},
            output_artifact_digests=[], failures=[],
            resource_evidence_ref=str(chain["work"] / "resource-evidence.json"))
        fpath = chain["work"] / "forged-manifest.json"
        runmanifest.persist_run_manifest(forged_manifest, fpath)
        out = build_receipt(**{**chain["base"], "run_manifest_path": str(fpath), "passed": 47})
        note("FR-07.RESIDUAL_fabricated_internally_consistent_manifest",
             f"claimable={out['m3_would_be_claimable']} blocked_by={out['m3_blocked_by']} "
             f"errors={out['evidence_errors']}")
        check("FR-07.fabricated_manifest_residual_characterised",
              out["m3_would_be_claimable"] is True,
              "REPRODUCED residual: a self-consistent fabricated manifest is claimable")
        # The shipped CLI cannot be claimable against the shipped runner's manifest: the CLI names
        # its OWN verifier attempt (`receipt-attempt`) as the expected run attempt, while the
        # authoritative runner persists a generated per-execution attempt_id.
        cli = subprocess.run([sys.executable, "scripts/make-gate3-receipt.py",
                              "--candidate-sha", CAND, "--passed", "1",
                              "--evidence-dir", str(chain["work"]),
                              "--run-manifest", str(chain["work"] / "run-manifest.json")],
                             text=True, capture_output=True,
                             env={**os.environ, "PYTHONPATH": "src"})
        try:
            cli_json = json.loads(cli.stdout)
            note("FR-07.shipped_cli_vs_shipped_runner_attempt_identity",
                 f"exit={cli.returncode} claimable={cli_json.get('m3_would_be_claimable')} "
                 f"blocked_by={cli_json.get('m3_blocked_by')} "
                 f"errors={cli_json.get('evidence_errors')}")
        except Exception:  # noqa: BLE001
            note("FR-07.shipped_cli_vs_shipped_runner_attempt_identity",
                 f"exit={cli.returncode} stdout={cli.stdout[:200]} stderr={cli.stderr[:200]}")

    # ================================================================= FR-08
    ids = {runmanifest.generate_attempt_id() for _ in range(50)}
    check("FR-08.attempt_identity_unique_per_execution", len(ids) == 50, f"{len(ids)}/50")
    m1 = runmanifest.build_run_manifest(run_id="r", idempotency_key="k", input_revision_refs=[],
                                        policy_decision_refs=[], profile_config_digests=[],
                                        tool_runtime_observations={}, output_artifact_digests=[],
                                        failures=[], resource_evidence_ref="p")
    m2 = runmanifest.build_run_manifest(run_id="r", idempotency_key="k", input_revision_refs=[],
                                        policy_decision_refs=[], profile_config_digests=[],
                                        tool_runtime_observations={}, output_artifact_digests=[],
                                        failures=[], resource_evidence_ref="p")
    check("FR-08.idempotency_separate_from_attempt",
          m1["attempt_id"] != m2["attempt_id"] and m1["idempotency_key"] == m2["idempotency_key"] == "k",
          f"{m1['attempt_id'][:24]} != {m2['attempt_id'][:24]}")

    files = runmanifest.load_bearing_files(".")
    check("FR-08.load_bearing_surface_is_recursive",
          "scripts/run-gate3-suite.sh" in files and "tests/gate3/fixtures/catalog.json" in files
          and "src/gate3/refinement.py" in files and "schemas/gate3/refinement.json" in files,
          f"{len(files)} files")
    check("FR-08.load_bearing_excludes_bytecode",
          not any(p.endswith(".pyc") or "__pycache__" in p for p in files), "")
    digests = runmanifest.load_bearing_digests(".")
    check("FR-08.digest_inventory_covers_every_load_bearing_file",
          len(digests) == len(files) and all(":" in d for d in digests), f"{len(digests)} entries")
    bad = runmanifest.reconcile_output_artifact_digests(
        ["src/gate3/refinement.py:" + "0" * 64, "src/gate3/nope.py:" + "1" * 64, "malformed",
         "scripts/verify-gate3.py:" + hashlib.sha256(
             pathlib.Path("scripts/verify-gate3.py").read_bytes()).hexdigest()], root=".")
    kinds = sorted({f["kind"] for f in bad[1]})
    check("FR-08.reconcile_flags_mismatch_unverifiable_and_malformed",
          kinds == ["DIGEST_MALFORMED", "DIGEST_MISMATCH", "DIGEST_UNVERIFIABLE"], f"kinds={kinds}")
    check("FR-08.reconcile_completes_inventory_from_load_bearing_surface",
          len(bad[0]) == len(files), f"{len(bad[0])} entries")

    with tempfile.TemporaryDirectory(prefix="certA-fr08-") as d:
        target = pathlib.Path(d) / "run-manifest.json"
        payload = {"run_id": "r", "attempt_id": "a"}
        digest = runmanifest.persist_run_manifest(payload, target)
        on_disk = target.read_bytes()
        check("FR-08.persist_atomic_and_returns_digest_of_persisted_bytes",
              digest == hashlib.sha256(on_disk).hexdigest()
              and json.loads(on_disk) == payload
              and list(pathlib.Path(d).glob("run-manifest.json.*")) == [],
              f"digest={digest[:16]} no temp residue")
        code = ("import hashlib,json,pathlib,sys\n"
                "raw=pathlib.Path(sys.argv[1]).read_bytes()\n"
                "m=json.loads(raw)\n"
                "print(json.dumps({'digest':hashlib.sha256(raw).hexdigest(),"
                "'matches':hashlib.sha256(raw).hexdigest()==sys.argv[2]}))\n")
        pr = subprocess.run([sys.executable, "-c", code, str(target), digest],
                            text=True, capture_output=True)
        check("FR-08.fresh_process_recomputes_persisted_manifest",
              pr.returncode == 0 and json.loads(pr.stdout)["matches"] is True, pr.stdout.strip())

        # a mutation of a load-bearing byte changes the recomputed inventory
        root = pathlib.Path(d) / "fake-repo"
        for surface in runmanifest.LOAD_BEARING_SURFACES:
            (root / surface).mkdir(parents=True, exist_ok=True)
        f = root / "src/gate3/mod.py"
        f.write_text("x = 1\n")
        before = runmanifest.load_bearing_digests(root)
        f.write_text("x = 2\n")
        after = runmanifest.load_bearing_digests(root)
        (root / "scripts/new.sh").write_text("#!/bin/sh\n")
        added = runmanifest.load_bearing_digests(root)
        now = runmanifest.load_bearing_digests(root)
        check("FR-08.load_bearing_mutation_changes_inventory",
              before != after and len(added) == len(after) + 1
              and runmanifest.reconcile_output_artifact_digests(now, root=root)[1] == [],
              "content mutation and new file both change the inventory")

    # ================================================================= FR-09
    lock = _lock_path()
    try:
        lock.unlink()
    except OSError:
        pass
    try:
        with Lease(evidence_dir=tempfile.mkdtemp(prefix="certA-fr09-"), watched_dir=".") as lease:
            try:
                Lease(evidence_dir=tempfile.mkdtemp(prefix="certA-fr09b-")).__enter__()
                blocked = False
            except RuntimeError as exc:
                blocked = "lease held" in str(exc)
        check("FR-09.live_lease_blocks_second_acquire", blocked is True, "")

        # whole-suite wall clock covers the final phase and is unavailable while held
        with Lease(evidence_dir=tempfile.mkdtemp(prefix="certA-fr09c-"), watched_dir=".",
                   attempt_id="certA-lease", run_id="certA-run") as lease2:
            try:
                lease2.observed_wall_clock_seconds
                held_raises = False
            except RuntimeError:
                held_raises = True
            lease2.phase_enter("C")
            time.sleep(0.05)
            lease2.phase_exit("C")
            wall_at_release = None
        ev = lease2.evidence()
        wall_at_release = ev["observed_wall_clock_seconds"]
        phase_c = [w for w in ev["phase_windows"] if w["name"] == "C"]
        check("FR-09.whole_suite_wall_clock_includes_final_phase",
              held_raises is True and wall_at_release is not None and phase_c
              and phase_c[0]["completed"] is True and wall_at_release >= phase_c[0]["seconds"] > 0,
              f"wall={wall_at_release:.4f} phaseC={phase_c[0]['seconds']:.4f}")
        check("FR-09.resource_evidence_shape_is_substantive",
              resource_evidence_substance_errors(ev) == []
              and ev["ceilings"]["concurrency"] == 1 and ev["resource_failure"] is None,
              f"keys={sorted(ev)[:6]}")

        # provably dead owner recovers deterministically
        dead = subprocess.Popen([sys.executable, "-c", "pass"])
        dead.wait()
        dead_pid = dead.pid
        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.write_text(json.dumps({"owner_pid": dead_pid, "attempt_id": "dead-owner",
                                    "acquired_at": time.time()}, sort_keys=True))
        with Lease(evidence_dir=tempfile.mkdtemp(prefix="certA-fr09d-"), attempt_id="recoverer") as rec:
            check("FR-09.dead_stale_owner_recovers", rec._recovered is True,
                  f"dead pid={dead_pid}")
        after = json.loads(lock.read_text())
        check("FR-09.recovered_lock_names_new_owner_after_release",
              after.get("owner_pid") == os.getpid() and after.get("attempt_id") == "recoverer"
              and after.get("released_at") is not None, f"record={after}")

        # live owner is never stale
        lock.write_text(json.dumps({"owner_pid": os.getpid(), "attempt_id": "me",
                                    "acquired_at": time.time()}, sort_keys=True))
        try:
            Lease(evidence_dir=tempfile.mkdtemp(prefix="certA-fr09e-")).__enter__()
            live_not_stale = False
        except RuntimeError:
            live_not_stale = True
        check("FR-09.live_owner_never_recovered", live_not_stale is True, "")

        # unreadable lock with a bounded age recovers; a fresh unreadable lock does not
        lock.write_text("not json")
        os.utime(lock, (time.time() - (WALL_CLOCK_CEILING_SECONDS + 10),) * 2)
        with Lease(evidence_dir=tempfile.mkdtemp(prefix="certA-fr09f-"), attempt_id="aged") as aged:
            check("FR-09.unreadable_lock_older_than_ceiling_recovers",
                  aged._recovered is True, "")
        lock.write_text("not json")
        try:
            Lease(evidence_dir=tempfile.mkdtemp(prefix="certA-fr09g-")).__enter__()
            fresh_unreadable = False
        except RuntimeError:
            fresh_unreadable = True
        check("FR-09.fresh_unreadable_lock_blocks", fresh_unreadable is True, "")
    finally:
        try:
            lock.unlink()
        except OSError:
            pass

    # FR-09 record-level recomputation
    check("FR-09.ceiling_violations_are_negative_evidence",
          any("WALL_CLOCK" in e for e in
              resource_consistency_errors(resource_evidence(wall=WALL_CLOCK_CEILING_SECONDS + 1)))
          and any("DISK" in e for e in
                  resource_consistency_errors(resource_evidence(disk=DISK_CEILING_MIB + 1)))
          and any("CONCURRENCY" in e for e in
                  resource_consistency_errors(resource_evidence(children=MAX_CONCURRENCY + 1))),
          "")
    check("FR-09.declared_ceiling_contradiction_detected",
          "RESOURCE_EVIDENCE_INCONSISTENT_CEILINGS" in
          resource_consistency_errors({**resource_evidence(),
                                       "ceilings": {"wall_clock_seconds": 99999, "disk_mib": 1,
                                                    "concurrency": 1}}), "")
    check("FR-09.vacuous_record_has_no_errors_but_fails_substance",
          resource_consistency_errors({}) == []
          and len(resource_evidence_substance_errors({})) == 4,
          f"substance_errors={resource_evidence_substance_errors({})}")
    check("FR-09.failure_verdict_contradiction_detected",
          "RESOURCE_EVIDENCE_INCONSISTENT_FAILURE_VERDICT" in
          resource_consistency_errors(resource_evidence(wall=9999.0, failure=None)), "")

    # ================================================================= FR-10 + evidence classes
    for name in REQUIRED:
        doc = schema(name)
        ok = (doc.get("additionalProperties") is False
              and doc.get("title", "").startswith("gate3.")
              and set(doc.get("required", [])) == EXPECTED_REQUIRED[name])
        check(f"FR-10.schema_{name}_required_set_and_closedness", ok,
              f"required={len(doc.get('required', []))}")

    refinement_doc = schema("refinement")
    for field in ("extent_state", "last_frame_extent", "tail_measurement_ref"):
        node = refinement_doc["properties"].get(field)
        check(f"FR-10.FR03_field_{field}_optional_additive",
              field not in refinement_doc["required"] and isinstance(node, dict)
              and "enum" not in node and "const" not in node,
              f"node={node}")

    # canonical vocabularies are used, never extended, and NOT_OBSERVED is never a class
    for field, canonical in CANONICAL_VOCABULARIES.items():
        for name in REQUIRED:
            node = schema(name)["properties"].get(field)
            if isinstance(node, dict) and "enum" in node:
                extra = set(node["enum"]) - canonical
                check(f"FR-10.{name}.{field}_does_not_extend_canonical", not extra, f"extra={extra}")
    check("FR-10.evidence_class_vocabulary_is_exactly_the_five_canonical_classes",
          set(schema("ingress_candidate")["properties"]["evidence_class"]["enum"])
          == CANONICAL_EVIDENCE
          and set(schema("qc_report")["properties"]["checks"]["items"]["properties"]
                  ["evidence_class"]["enum"]) == CANONICAL_EVIDENCE, "")
    check("FR-10.NOT_OBSERVED_is_not_an_evidence_class_anywhere",
          all("NOT_OBSERVED" not in (node.get("enum") or [])
              for name in REQUIRED for field, node in schema(name).get("properties", {}).items()
              if field == "evidence_class")
          and "NOT_OBSERVED" not in schema("qc_report")["properties"]["edit_qc_status"]["enum"],
          "assertion_status keeps it as a status value, qc status excludes it")
    check("FR-10.edit_qc_status_enum_is_exactly_canonical",
          set(schema("qc_report")["properties"]["edit_qc_status"]["enum"]) == CANONICAL_STATUS, "")
    check("FR-10.canonical_contract_blob_unchanged",
          canonical_contract_blob_digest() == CONTRACT_BLOB, f"{canonical_contract_blob_digest()}")
    check("FR-10.no_placeholder_text_in_schemas",
          all(bad not in (SCHEMAS / f"{n}.json").read_text()
              for n in REQUIRED for bad in ("TBD", "TODO", "FIXME")), "")

    # representative honest records conform
    with tempfile.TemporaryDirectory(prefix="certA-fr10-") as d:
        fx = generate_fixture("cfr_4s_shape", d, out_name="src.mp4")
        m = parse_iso_bmff_timing(fx["path"])
        table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
        rec = refine(table, (0, 50), attempt_id=ATT, tool_identity=TOOL, time_domain="source_pts",
                     precision="source-pts", source_revision_id="rev", source_content_digest=fx["sha256"],
                     stream_index=0, container_path=fx["path"])
        tail = refine(table, (0, m["duration_ts"]), attempt_id=ATT, tool_identity=TOOL,
                      time_domain="source_pts", precision="source-pts", source_revision_id="rev",
                      source_content_digest=fx["sha256"], stream_index=0, container_path=fx["path"])
        frame = refine(table, (0, 4), attempt_id=ATT, tool_identity=TOOL, time_domain="source_frame",
                       precision="source-frame", source_revision_id="rev",
                       source_content_digest=fx["sha256"], stream_index=0, container_path=fx["path"])
        check("FR-10.honest_source_pts_record_conforms", schema_validate(rec, schema("refinement")) == [],
              f"errors={schema_validate(rec, schema('refinement'))}")
        check("FR-10.honest_tail_record_conforms", schema_validate(tail, schema("refinement")) == [],
              f"errors={schema_validate(tail, schema('refinement'))}")
        check("FR-10.honest_source_frame_record_conforms",
              schema_validate(frame, schema("refinement")) == [],
              f"errors={schema_validate(frame, schema('refinement'))}")
        bad_tail = copy.deepcopy(tail); bad_tail["undeclared_field"] = 1
        check("FR-10.undeclared_field_rejected",
              schema_validate(bad_tail, schema("refinement")) != [], "")
        bad_ingress = {"assertion_id": "a", "source_revision_id": "r", "interval_id": "i",
                       "stream_index": 0, "time_domain": "source_pts", "origin_description": "o",
                       "start": 0, "end": 1, "endpoint_semantics": "half_open",
                       "evidence_assertion_refs": [], "producer_attempt_id": "p",
                       "evidence_class": "MEASURED", "producer_kind": "deterministic_tool",
                       "invocation_ref": "v", "precision": "source-pts", "uncertainty": "u",
                       "assertion_status": "ACTIVE", "refinement_eligibility": "ELIGIBLE",
                       "observation_group_key": "g", "binding_eligible": True}
        check("FR-10.ingress_binding_eligible_true_rejected",
              schema_validate(bad_ingress, schema("ingress_candidate")) != [], "")
        bad_qc = {"report_id": "q", "artifact_id": "a", "qc_scope": "technical",
                  "edit_qc_status": "PASS", "checks": [], "supporting_evidence_refs": []}
        check("FR-10.qc_technical_pass_without_attestation_ref_rejected",
              schema_validate(bad_qc, schema("qc_report")) != [], "")
        bad_manifest = {"run_id": "r"}
        check("FR-10.run_manifest_missing_required_rejected",
              schema_validate(bad_manifest, schema("run_manifest")) != [], "")

    failed = [t for t, ok, _ in RESULTS if not ok]
    print(f"\nTOTAL {len(RESULTS)} probes, {len(RESULTS) - len(failed)} PASS, {len(failed)} FAIL")
    if failed:
        print("FAILED: " + "; ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
