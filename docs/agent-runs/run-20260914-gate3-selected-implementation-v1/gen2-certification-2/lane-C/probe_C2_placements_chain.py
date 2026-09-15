"""Certifier C / gen2-certification-2 / lane C -- PROBE C2.

Item 2: the MAJOR-D placements chain.
  (a) `edit_plan_revision.json` is byte-identical to the authority-consistent shape:
      (i) unchanged from the gen-2 base blob, (ii) equal, field for field, to the normative
      Appendix A.6 block in the implementation plan.
  (b) The plan record's `placements` satisfies A.6 (`array` of placement-id strings) while the
      INTERNAL placements stay full L4 records.
  (c) FR-13 same-track no-overlap is still enforced by construction over the REAL placement
      records (not vacuously over the id strings).
  (d) `render_adapter` resolves A.6 ids with strict A.7 admission + plan cross-binding.

Run:  PYTHONPATH=src python3 <this file>     (from the repository root)
"""
from __future__ import annotations
import json, pathlib, re, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "src"))

from gate3.editorial import EditorialDecision
from gate3.fixturegen import generate_fixture
from gate3.placement import TimelinePlacement, check_no_overlap, placement_interval, validate_placement_set
from gate3.plan import EditPlanRevision, new_revision
from gate3.render_adapter import SyntheticRenderAdapter
from gate3.timeline import TimelineDomain
from gate3.rational import TimeBase
from gate3.container import parse_iso_bmff_timing
from gate3.pts import PtsTable
from gate3.refinement import refine
from gate3.schema_subset import validate as schema_validate

GEN2_BASE = "6a38c5522ccac6c385bbcd567aa08633c4d94f26"
CERT_SHA = "a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932"
PLAN_DOC = "docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  :: {detail}" if detail else ""))
    return bool(ok)


def git(*args):
    return subprocess.run(["git", *args], cwd=str(ROOT), text=True, capture_output=True).stdout.strip()


def placement(pid, start, end, *, track="V1", plan_id="PLAN_D", rev=1, domain=("tlA", 1, 1000),
              src="ref_x", dec="d1", mapref="map1"):
    return TimelinePlacement(
        pid, plan_id, rev, source_interval_ref=src, editorial_decision_ref=dec, track=track,
        order_index=1, timeline_start_ticks=start, timeline_end_ticks=end,
        mapping_artifact_ref=mapref,
        timeline_domain=TimelineDomain(domain[0], TimeBase(domain[1], domain[2]))).to_record()


def main():
    # ---------------- (a) edit_plan_revision.json authority identity ----------------
    schema_text = (ROOT / "schemas/gate3/edit_plan_revision.json").read_text()
    blob_head = git("rev-parse", f"{GEN2_BASE}:schemas/gate3/edit_plan_revision.json")
    blob_cert = git("rev-parse", f"{CERT_SHA}:schemas/gate3/edit_plan_revision.json")
    blob_head_now = git("rev-parse", "HEAD:schemas/gate3/edit_plan_revision.json")
    check("edit_plan_revision.json blob unchanged from gen-2 base",
          blob_head == blob_cert == blob_head_now, f"{blob_head} / {blob_cert} / {blob_head_now}")
    check("edit_plan_revision.json not in the gen-2 changed-path set",
          "schemas/gate3/edit_plan_revision.json" not in git(
              "diff", "--name-only", f"{GEN2_BASE}..{CERT_SHA}").splitlines())

    # Extract the normative A.6 block from the implementation plan and compare to the file.
    doc = (ROOT / PLAN_DOC).read_text().splitlines()
    start = next(i for i, ln in enumerate(doc) if ln.startswith("### A.6 "))
    fence = [i for i in range(start, start + 60) if doc[i].strip() == "```json"][0]
    end = next(i for i in range(fence + 1, fence + 60) if doc[i].strip() == "```")
    authority_text = "\n".join(doc[fence + 1:end]) + "\n"
    authority = json.loads(authority_text)
    shipped = json.loads(schema_text)
    check("A.6 authority block in the plan parses", isinstance(authority, dict))
    check("edit_plan_revision.json == normative Appendix A.6 (deep equality)",
          authority == shipped,
          "differing keys: " + str(sorted(set(authority) ^ set(shipped)) if authority != shipped else []))
    check("A.6 `placements` is an array of STRING ids",
          shipped["properties"]["placements"] == {"type": "array", "items": {"type": "string"}},
          json.dumps(shipped["properties"]["placements"]))
    check("A.6 additionalProperties false / no A.6 loosening",
          shipped.get("additionalProperties") is False and
          set(shipped["required"]) == set(authority["required"]))

    with tempfile.TemporaryDirectory(prefix="certC-c2-") as d:
        d = pathlib.Path(d)
        fx = generate_fixture("cfr_4s_shape", d, out_name="c2.mp4")
        m = parse_iso_bmff_timing(fx["path"])
        table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
        ref = refine(table, (tuple(m["pts_ticks"])[0], tuple(m["pts_ticks"])[-1]),
                     attempt_id="c2", tool_identity={"name": "certC", "version": "1"},
                     time_domain="source_pts", precision="source-pts",
                     source_revision_id="rev1", source_content_digest=fx["sha256"],
                     stream_index=m["stream_index"], container_path=fx["path"])
        check("c2 honest refinement is binding eligible", ref is not None and "blocked" not in ref)
        dec = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor", ref["refinement_id"], 1,
                                "ACCEPT", "certC", ["keep"], fixture_scope="SYNTHETIC_FIXTURE")
        p1 = placement("p1", 0, 100)
        p2 = placement("p2", 100, 200)
        p3 = placement("p3", 0, 100, track="V2")

        plan = EditPlanRevision("PLAN_D", 1, placements=[p1, p2, p3],
                                pinned_refinements={ref["refinement_id"]: dict(ref)},
                                pinned_decisions={ref["refinement_id"]: dec},
                                source_revision_ids=["rev1"], plan_scope="SYNTHETIC_FIXTURE")
        rec = plan.to_record()

        # ---------------- (b) A.6 emission + schema + internal records ----------------
        check("plan record `placements` == ['p1','p2','p3'] (id strings)",
              rec["placements"] == ["p1", "p2", "p3"], json.dumps(rec["placements"]))
        check("plan record validates against edit_plan_revision.json",
              not schema_validate(rec, shipped), "; ".join(schema_validate(rec, shipped)[:3]))
        check("plan INTERNAL placements remain full L4 records",
              [placement_interval(p)[:3] for p in plan.placements] ==
              [("V1", 0, 100), ("V1", 100, 200), ("V2", 0, 100)],
              str([placement_interval(p) for p in plan.placements]))
        check("adjacent half-open same-track intervals [0,100)/[100,200) are NOT an overlap",
              validate_placement_set([p1, p2]) is None)

        # ---------------- (c) FR-13 enforced over the REAL records ----------------
        overlap = [placement("px", 0, 150), placement("py", 120, 300)]
        try:
            EditPlanRevision("PLAN_OV", 1, placements=overlap,
                             pinned_refinements={ref["refinement_id"]: dict(ref)},
                             pinned_decisions={ref["refinement_id"]: dec},
                             source_revision_ids=["rev1"], plan_scope="SYNTHETIC_FIXTURE")
            check("FR-13 overlapping same-track plan is REFUSED by construction", False,
                  "construction succeeded")
        except ValueError as exc:
            check("FR-13 overlapping same-track plan is REFUSED by construction",
                  "overlap" in str(exc), str(exc))
        # cross-track overlap is allowed; same-track non-comparable domains are refused
        try:
            validate_placement_set([placement("a", 0, 100, track="V1"),
                                    placement("b", 0, 100, track="V1",
                                              domain=("tlB", 1, 1000))])
            check("same-track non-comparable timeline domains refused", False, "accepted")
        except ValueError as exc:
            check("same-track non-comparable timeline domains refused",
                  "comparable" in str(exc), str(exc))
        check("cross-track overlap admitted", validate_placement_set(
            [placement("a", 0, 100, track="V1"), placement("b", 0, 100, track="V2")]) is None)
        # new_revision routes through the same invariant
        try:
            new_revision(plan, placements=overlap,
                         pinned_refinements={ref["refinement_id"]: dict(ref)},
                         pinned_decisions={ref["refinement_id"]: dec})
            check("new_revision also enforces FR-13", False, "accepted")
        except ValueError:
            check("new_revision also enforces FR-13", True)
        # id-only internals would make FR-13 vacuous -> prove id strings yield no interval
        check("a bare id string yields NO placement interval (so an id-only internal set would "
              "make FR-13 vacuous)", placement_interval("p1") is None)
        # the plan digest still covers the REAL records, not the projected ids
        twin = EditPlanRevision("PLAN_D", 1, placements=[placement("p1", 0, 100), p2, p3],
                                pinned_refinements={ref["refinement_id"]: dict(ref)},
                                pinned_decisions={ref["refinement_id"]: dec},
                                source_revision_ids=["rev1"], plan_scope="SYNTHETIC_FIXTURE")
        moved = EditPlanRevision("PLAN_D", 1, placements=[placement("p1", 0, 99), p2, p3],
                                 pinned_refinements={ref["refinement_id"]: dict(ref)},
                                 pinned_decisions={ref["refinement_id"]: dec},
                                 source_revision_ids=["rev1"], plan_scope="SYNTHETIC_FIXTURE")
        check("plan digest covers the real placement records (interval change -> digest change)",
              twin.digest == plan.digest and moved.digest != plan.digest)
        # an internal placement with no placement_id must fail closed at emission
        anon = EditPlanRevision("PLAN_N", 1,
                                placements=[{"track": "V1", "timeline_start_ticks": 0,
                                             "timeline_end_ticks": 100,
                                             "timeline_domain": {"domain_id": "tlA",
                                                                 "time_base": {"num": 1, "den": 1000}}}],
                                pinned_refinements={ref["refinement_id"]: dict(ref)},
                                pinned_decisions={ref["refinement_id"]: dec},
                                source_revision_ids=["rev1"], plan_scope="SYNTHETIC_FIXTURE")
        check("id-less internal placement fails closed at A.6 emission",
              _refuses(anon.to_record))

        # ---------------- (d) render_adapter A.6 id resolution ----------------
        adapter = SyntheticRenderAdapter()
        out = adapter.render(rec, placement_records=[p1, p2, p3], out_path=str(d / "r.bin"))
        check("adapter resolves A.6 id strings via placement_records",
              [s["placement_id"] for s in out["segments"]] == ["p1", "p2", "p3"],
              json.dumps([s.get("placement_id") for s in out["segments"]]))
        check("rendered artifact is attributed synthetic, never production",
              out["artifact"]["production_eligible"] is False and
              out["artifact"]["scope"] == "SYNTHETIC_FIXTURE" and
              out["artifact"]["production_renderer_selected"] is False)
        check("adapter re-measures its own output bytes",
              adapter.verify_rendered_output(out["artifact"]) is True)
        # an unresolvable id must be refused
        check("unresolved A.6 id is refused",
              _refuses(lambda: adapter.render(rec, placement_records=[p1, p2], out_path=str(d / "x.bin"))))
        # a partial (non-A.7) record must not resolve
        partial = {"placement_id": "p1", "timeline_start_ticks": 0, "timeline_end_ticks": 100}
        check("partial record cannot resolve an A.6 id (strict A.7 admission)",
              _refuses(lambda: adapter.render(rec, placement_records=[partial, p2, p3],
                                              out_path=str(d / "y.bin"))))
        # a record whose plan identity contradicts the plan record must be refused
        alien = placement("p1", 0, 100, plan_id="OTHER_PLAN")
        check("cross-bound plan_id contradiction is refused",
              _refuses(lambda: adapter.render(rec, placement_records=[alien, p2, p3],
                                              out_path=str(d / "z.bin"))))
        alien_rev = placement("p1", 0, 100, plan_id="PLAN_D", rev=9)
        check("cross-bound plan_revision contradiction is refused",
              _refuses(lambda: adapter.render(rec, placement_records=[alien_rev, p2, p3],
                                              out_path=str(d / "w.bin"))))
        # an id-only record set (aliasing the A.6 list as the "records") must NOT resolve
        check("plan's own A.6 id list is NOT accepted as the record source",
              _refuses(lambda: adapter.render(rec, placements=rec["placements"],
                                              out_path=str(d / "v.bin"))))
        # a production-scoped plan is refused
        prod = dict(rec, plan_scope="REAL")
        check("production-scoped plan refused by the synthetic adapter",
              _refuses(lambda: adapter.render(prod, placement_records=[p1, p2, p3],
                                              out_path=str(d / "u.bin"))))
        # ambiguous duplicate id refused
        check("ambiguous duplicate placement_id refused",
              _refuses(lambda: adapter.render(rec, placement_records=[p1, dict(p1), p2, p3],
                                              out_path=str(d / "t.bin"))))
        # reversed/inverted A.7 interval refused
        bad_iv = dict(p1, timeline_end_ticks=0)
        check("inverted A.7 interval refused on resolution",
              _refuses(lambda: adapter.render(rec, placement_records=[bad_iv, p2, p3],
                                              out_path=str(d / "s.bin"))))

    print("\n=== SUMMARY ===")
    bad = [n for n, ok, _ in RESULTS if not ok]
    print(f"checks={len(RESULTS)} failed={len(bad)}")
    for n in bad:
        print(f"  FAILED: {n}")
    return 1 if bad else 0


def _refuses(fn):
    try:
        fn()
        return False
    except ValueError:
        return True


if __name__ == "__main__":
    raise SystemExit(main())
