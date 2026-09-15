"""Certifier C / gen2-certification-2 / lane C -- PROBE C7.

Targeted verification of the freeze artifact's own BLOCKER evidence claims, executed
independently (not read from the freeze):

  (1) BLOCKER-1: a fabricated `"b"*64` measurement artifact is refused when binding authority
      requires resolved bytes.
  (2) BLOCKER-2 / T8: the reorder requirement is re-derived from the MEASURED bytes; a masked
      self-declared `dts_evidence_required: False` cannot bind; declared reorder facts must match.
  (3) BLOCKER-3 / T2: `source_frame` endpoints outside `0 <= start < end <= retained` are refused
      by the authoritative predicate, including bool/float coercions.
  (4) BLOCKER-5 residual: a wholly fabricated but internally consistent run manifest is claimable
      inside `receipt.py` alone -- the residual the freeze discloses as NOT closed.

Run:  PYTHONPATH=src python3 <this file>     (from the repository root)
"""
from __future__ import annotations
import json, pathlib, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "src"))

from gate3.container import parse_iso_bmff_timing, verified_measurement_artifact
from gate3.discriminating import REPORT_NAME, build_discriminating_report
from gate3.fixturegen import generate_fixture
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record
from gate3.refinement import is_binding_eligible, is_structurally_eligible, refine
from gate3.runmanifest import build_run_manifest, persist_run_manifest
from gate3.verify import run_verification

CERT_SHA = "a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  :: {detail}" if detail else ""))
    return bool(ok)


def main():
    with tempfile.TemporaryDirectory(prefix="certC-c7-") as td:
        d = pathlib.Path(td)
        fx = generate_fixture("cfr_4s_shape", d, out_name="c7.mp4")
        m = parse_iso_bmff_timing(fx["path"])
        table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
        pts = tuple(m["pts_ticks"])
        art = measurement_record(m)

        # ---------------- (1) BLOCKER-1 fabricated digest ----------------
        fabricated = dict(art, source_bytes_sha256="b" * 64)
        facts, reason = verified_measurement_artifact(fabricated, require_resolved_bytes=True)
        check("(1) fabricated 'b'*64 artifact refused when bytes are required",
              facts is None and reason == "MEASUREMENT_ARTIFACT_DECLARED_BYTES_NOT_RESOLVED",
              str(reason))
        honest_facts, honest_reason = verified_measurement_artifact(
            dict(art, source_path=fx["path"]), require_resolved_bytes=True)
        check("(1) the same artifact WITH a resolvable declared path is admitted",
              honest_facts is not None, str(honest_reason))
        listed = dict(art, files_hashing_to_declared_digest=["/nonexistent", fx["path"]])
        check("(1) a false file listing is ignored; a true one resolves",
              verified_measurement_artifact(listed, require_resolved_bytes=True)[0] is not None)
        lie = dict(art, source_path=fx["path"], media_timescale=999)
        check("(1) facts that contradict the named bytes are refused",
              verified_measurement_artifact(lie, require_resolved_bytes=True)[0] is None,
              str(verified_measurement_artifact(lie, require_resolved_bytes=True)[1]))

        # ---------------- (2) BLOCKER-2 / T8 reorder re-derivation ----------------
        # The reordered fixture's `pts_ticks` is decode-order composition PTS and is NOT monotonic,
        # so it cannot even form the binding table -- the MINOR-1 fail-safe (no false authority).
        reorder = generate_fixture("ctts_reorder_signed", d, out_name="c7r.mp4")
        rm = parse_iso_bmff_timing(reorder["path"])
        try:
            PtsTable(TimeBase(1, rm["media_timescale"]), rm["pts_ticks"])
            non_monotonic_refused = False
        except ValueError as exc:
            non_monotonic_refused = "non-decreasing" in str(exc)
        check("(2) MINOR-1 fail-safe: the reordered decode-order enumeration is refused as a "
              "presentation table (so it can never bind)", non_monotonic_refused,
              json.dumps(list(rm["pts_ticks"])))
        # The predicate's input is the MEASURED facts dict; simulate a reordered source with a
        # monotonic presentation enumeration so the T8 re-derivation logic can be isolated.
        import gate3.container as container_mod
        real_parse = container_mod.parse_iso_bmff_timing
        pts2 = (0, 40, 80, 120)
        dts2 = (0, 120, 40, 80)
        reorder_facts = dict(m)
        reorder_facts.update({"pts_ticks": pts2, "dts_ticks": dts2, "nb_frames": len(pts2),
                              "duration_ts": 160, "duration_consistency": "MATCH",
                              "has_b_frames": 1, "pts_equals_dts": False,
                              "composition_offsets": [0, 80, -40, -40],
                              "source_bytes_sha256": fx["sha256"], "stream_index": 0,
                              "media_timescale": m["media_timescale"], "stream_count": 1,
                              "presentation_origin_ticks": None})
        container_mod.parse_iso_bmff_timing = lambda path, selected_stream_index=None: dict(reorder_facts)
        try:
            rtab = PtsTable(TimeBase(1, reorder_facts["media_timescale"]), pts2)
            rframe = refine(rtab, (0, len(pts2)), attempt_id="c7r",
                            tool_identity={"name": "certC", "version": "1"},
                            time_domain="source_frame", precision="source-frame",
                            source_revision_id="r", source_content_digest=fx["sha256"],
                            stream_index=0, container_path=fx["path"])
            check("(2) an honest reordered source_frame record binds",
                  is_binding_eligible(rframe), json.dumps(rframe.get("blocked")))
            entry = [v for v in rframe["validation_results"]
                     if v.get("check") == "C2_named_byte_binding"][0]
            check("(2) the honest record re-derives dts_evidence_required=True from the bytes",
                  entry.get("dts_evidence_required") is True)
            masked = json.loads(json.dumps(rframe, default=str))
            for v in masked["validation_results"]:
                if v.get("check") == "C2_named_byte_binding":
                    v["dts_evidence_required"] = False
                    v["has_b_frames"] = 0
                    v["pts_equals_dts"] = True
            check("(2) a masked self-declared 'no DTS evidence required' cannot bind",
                  is_binding_eligible(masked) is False)
            dropped = json.loads(json.dumps(rframe, default=str))
            for v in dropped["validation_results"]:
                if v.get("check") == "C2_named_byte_binding":
                    v["dts_ticks"] = []
            check("(2) dropping the declared dts_ticks cannot bind",
                  is_binding_eligible(dropped) is False)
            tampered = json.loads(json.dumps(rframe, default=str))
            for v in tampered["validation_results"]:
                if v.get("check") == "C2_named_byte_binding":
                    v["dts_ticks"] = [0, 1, 2, 3]
            check("(2) declared dts_ticks that contradict the measured DTS cannot bind",
                  is_binding_eligible(tampered) is False)
            noframe = json.loads(json.dumps(rframe, default=str))
            noframe.pop("frame_ordinal_basis", None)
            check("(2) a source_frame record without an ordinal basis cannot bind",
                  is_binding_eligible(noframe) is False)
        finally:
            container_mod.parse_iso_bmff_timing = real_parse

        # ---------------- (3) BLOCKER-3 / T2 ordinal bounds ----------------
        retained = len(pts)
        for start, end, label in ((10 ** 9, 10 ** 9 + 1, "start beyond retained"),
                                  (-5, 3, "negative start"),
                                  (0, retained + 1, "off-by-one past retained"),
                                  (0, retained, "exact retained bound (LEGAL)")):
            r = refine(table, (start, end), attempt_id="c7o",
                       tool_identity={"name": "certC", "version": "1"},
                       time_domain="source_frame", precision="source-frame",
                       source_revision_id="r", source_content_digest=fx["sha256"],
                       stream_index=m["stream_index"], container_path=fx["path"])
            legal = label.endswith("(LEGAL)")
            bound = is_binding_eligible(r) if isinstance(r, dict) else False
            check(f"(3) source_frame {label}",
                  bound if legal else (bound is False), json.dumps(r.get("blocked") if isinstance(r, dict) else r))
        # coercion through a rewritten record (the authoritative predicate, not refine())
        legal = refine(table, (0, retained), attempt_id="c7o",
                       tool_identity={"name": "certC", "version": "1"},
                       time_domain="source_frame", precision="source-frame",
                       source_revision_id="r", source_content_digest=fx["sha256"],
                       stream_index=m["stream_index"], container_path=fx["path"])
        check("(3) the legal ordinal record binds", is_binding_eligible(legal))
        for bad in (True, False, float(retained), str(retained)):
            check(f"(3) rewritten source_frame end={bad!r} refused",
                  is_binding_eligible(dict(legal, end_ticks=bad)) is False)
        for bad in (10 ** 9, retained + 1):
            check(f"(3) rewritten source_frame end={bad} refused",
                  is_binding_eligible(dict(legal, end_ticks=bad)) is False)
        # tail semantics: only end == retained may claim end_is_stream_tail
        check("(3) end_is_stream_tail with end != retained is refused",
              is_binding_eligible(dict(legal, end_is_stream_tail=True, end_ticks=retained)) is True and
              is_binding_eligible(dict(legal, end_is_stream_tail=True,
                                       end_ticks=retained - 1)) is False)

        # ---------------- (4) BLOCKER-5 disclosed residual ----------------
        ev = d / "evidence"
        ev.mkdir(parents=True, exist_ok=True)
        control = generate_fixture("cfr_4s_shape", d, out_name="c7c.mp4")
        vfr = generate_fixture("vfr_nonuniform", d, out_name="c7v.mp4")
        cm = parse_iso_bmff_timing(control["path"])
        (ev / "container-measurement.json").write_text(json.dumps(measurement_record(cm)))
        (ev / "lease-evidence.json").write_text(json.dumps({
            "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
            "observed_wall_clock_seconds": 1.0, "observed_peak_disk_mib": 1.0,
            "observed_max_heavy_children": 1, "configured_concurrency": 1,
            "resource_failure": None}))
        t2 = PtsTable(TimeBase(1, cm["media_timescale"]), cm["pts_ticks"])
        r = refine(t2, (0, 50), attempt_id="receipt-attempt",
                   tool_identity={"name": "c", "version": "1"}, time_domain="source_pts",
                   precision="source-pts", source_revision_id="rev",
                   source_content_digest=control["sha256"], stream_index=0,
                   container_path=control["path"])
        run_verification(evidence_dir=str(ev), subjects=[r], container_path=control["path"],
                         attempt_id="receipt-attempt")
        build_discriminating_report(control_path=control["path"], fixture_path=vfr["path"],
                                    verifier_attempt_id="receipt-attempt", out_dir=str(ev))
        # a wholly self-reported "47/47" run: nothing was actually executed for it
        forged = build_run_manifest(run_id="forged", attempt_id="receipt-attempt",
                                    idempotency_key="gate3-synthetic-implementation-suite",
                                    input_revision_refs=[CERT_SHA], policy_decision_refs=[],
                                    profile_config_digests=[],
                                    tool_runtime_observations={"modules_executed": 47,
                                                               "tests_passed": 47},
                                    output_artifact_digests=[], failures=[],
                                    resource_evidence_ref=str(ev / "lease-evidence.json"))
        persist_run_manifest(forged, ev / "forged-manifest.json")
        rc = build_receipt(candidate_sha=CERT_SHA,
                           suite_command="bash scripts/run-gate3-suite.sh", passed=47,
                           verifier_report_path=str(ev / "verification-report.json"),
                           container_measurement_path=str(ev / "container-measurement.json"),
                           resource_evidence_path=str(ev / "lease-evidence.json"),
                           subject_ref=r["refinement_id"],
                           discriminating_report_path=str(ev / REPORT_NAME),
                           expected_verifier_attempt_id="receipt-attempt",
                           control_container_path=control["path"],
                           fixture_container_path=vfr["path"],
                           run_manifest_path=str(ev / "forged-manifest.json"))
        check("(4) DISCLOSED RESIDUAL CONFIRMED: a wholly self-reported 47/47 run manifest is "
              "claimable inside receipt.py alone",
              rc["m3_would_be_claimable"] is True,
              json.dumps({"blocked_by": rc["m3_blocked_by"],
                          "errors": rc["evidence_errors"],
                          "maturity": rc["maturity_claimed"],
                          "promotion_requires": rc["promotion_requires"]}))
        check("(4) the receipt still refuses self-promotion (M1 + owner promotion record required)",
              rc["maturity_claimed"] == "M1_CONTRACTED" and "owner promotion" in rc["promotion_requires"])

    print("\n=== SUMMARY ===")
    bad = [n for n, ok, _ in RESULTS if not ok]
    print(f"checks={len(RESULTS)} failed={len(bad)}")
    for n in bad:
        print(f"  FAILED: {n}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
