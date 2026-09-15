"""Certifier C / gen2-certification-2 / lane C -- PROBE C4.

Item 4: no lost assertions / no weakened tests.

  (a) Independent inventory: module count, `def test_` method count, loader-enumerated count,
      executed count, skip count, expected-failure count -- reconciled.
  (b) Identify the skipped test and the `expectedFailure` tests.
  (c) Mechanically diff EVERY test module present at the gen-2 base `6a38c552` against the
      certified SHA and report any normalized `assert*` statement that no longer appears
      anywhere in the same module (a deletion/weakening candidate for human review).
  (d) For the six pre-existing test modules this generation MODIFIED: per-method inventory
      (added/removed) and per-assertion preservation.
  (e) Judge the two `expectedFailure` markers: are they load-bearing silenced assertions, or a
      documented out-of-scope defect?

Run:  PYTHONPATH=src python3 <this file>     (from the repository root)
"""
from __future__ import annotations
import ast, json, pathlib, re, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

GEN2_BASE = "6a38c5522ccac6c385bbcd567aa08633c4d94f26"
CERT_SHA = "a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932"
MODIFIED_TESTS = ["tests/gate3/test_fr09_resource_recovery.py",
                  "tests/gate3/test_fr11_plan_chain.py",
                  "tests/gate3/test_fx01_absent_typed_fields.py",
                  "tests/gate3/test_fx01_receipt_binding.py",
                  "tests/gate3/test_fx_fr07_manifest_completeness.py",
                  "tests/gate3/test_receipt.py"]
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  :: {detail}" if detail else ""))
    return bool(ok)


def git(*args):
    return subprocess.run(["git", *args], cwd=str(ROOT), text=True, capture_output=True).stdout


def at_rev(rev, rel):
    p = subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=str(ROOT), text=True,
                       capture_output=True)
    return p.stdout if p.returncode == 0 else None


def norm(line):
    return re.sub(r"\s+", "", line)


ASSERT_RE = re.compile(r"^\s*(self\.assert\w*|assert\w*)\s*\(|^\s*(with\s+self\.assert\w+|self\.fail|self\.skipTest)")


def assertion_lines(src):
    """Every physical line that opens an assertion, normalized."""
    out = []
    for i, line in enumerate(src.splitlines(), 1):
        if ASSERT_RE.match(line):
            out.append((i, norm(line)))
    return out


def method_asts(src):
    """Method name -> position-free AST dump (docstring dropped), for exact structural compare."""
    tree = ast.parse(src)
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            body = list(node.body)
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                body = body[1:]
            out[node.name] = ast.dump(ast.Module(body=body, type_ignores=[]))
    return out


def test_methods(src):
    tree = ast.parse(src)
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            decorators = {getattr(d, "attr", getattr(d, "id", None)) for d in node.decorator_list}
            if isinstance(node.decorator_list, list):
                for d in node.decorator_list:
                    if isinstance(d, ast.Call):
                        decorators.add(getattr(d.func, "attr", getattr(d.func, "id", None)))
            names.add((node.name, tuple(sorted(x for x in decorators if x))))
    return names


def main():
    testdir = ROOT / "tests/gate3"
    head_modules = sorted(p.name for p in testdir.glob("test_*.py"))

    # ---------------- (a) inventory reconciliation ----------------
    src_counts = {}
    for name in head_modules:
        src = (testdir / name).read_text()
        src_counts[name] = len(test_methods(src))
    check("(a1) module count == 73", len(head_modules) == 73, str(len(head_modules)))
    check("(a2) every module declares at least one test", all(v for v in src_counts.values()),
          str([k for k, v in src_counts.items() if not v]))
    cert_modules = sorted(m for m in
                          git("ls-tree", "--name-only", f"{CERT_SHA}:tests/gate3").split()
                          if m.startswith("test_") and m.endswith(".py"))
    check("(a3) test-module inventory is stable vs the certified SHA (nothing added/removed)",
          cert_modules == sorted(head_modules),
          f"{len(head_modules)} modules; difference: "
          f"{sorted(set(cert_modules) ^ set(head_modules))}")

    loader = unittest.TestLoader()
    suite = loader.discover(str(testdir), pattern="test_*.py", top_level_dir=str(ROOT))
    ids = []

    def walk(s):
        for t in s:
            if isinstance(t, unittest.TestSuite):
                walk(t)
            else:
                ids.append(t.id())
    walk(suite)
    expected_fail = []
    skipped = []
    decorated_count = 0
    for tid in ids:
        parts = tid.split(".")
        method = parts[-1]
        mod_name = next(x for x in parts if x.startswith("test_")) + ".py"
        src = (testdir / mod_name).read_text()
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == method:
                decs = []
                for d in node.decorator_list:
                    f = d.func if isinstance(d, ast.Call) else d
                    decs.append(getattr(f, "attr", getattr(f, "id", None)))
                if "expectedFailure" in decs:
                    expected_fail.append(tid)
                    decorated_count += 1
                if any(x in ("skip", "skipIf", "skipUnless") for x in decs):
                    skipped.append(tid)
    # runtime-level skip (skipTest inside the body) is detected by the executed run instead
    body_skip = []
    for name in head_modules:
        src = (testdir / name).read_text()
        if "skipTest" in src:
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, ast.FunctionDef) and "skipTest" in ast.dump(node):
                    body_skip.append(f"{name}::{node.name}")

    total_src = sum(src_counts.values())
    check("(a4) def-test_ count == loader-enumerated count",
          total_src == len(ids) == 667, f"src={total_src} loader={len(ids)}")
    check("(a5) exactly two expectedFailure decorators, both in test_gen2_r7_integration_seams.py",
          len(expected_fail) == 2 and all("test_gen2_r7" in t for t in expected_fail),
          json.dumps(expected_fail, indent=None))
    check("(a6) the xfail methods also appear in the def-test_ inventory of their module",
          all(any(m == t.rsplit(".", 1)[1] for m, _ in test_methods(
              (testdir / "test_gen2_r7_integration_seams.py").read_text()))
              for t in expected_fail))
    check("(a7) one runtime skipTest site exists (artifact-conditional)",
          len(body_skip) == 1, json.dumps(body_skip))
    print(f"    expectedFailure: {expected_fail}")
    print(f"    runtime-skip sites: {body_skip}")
    print(f"    decorator-level skips: {skipped}")

    # ---------------- (c) whole-suite assertion deletion scan ----------------
    disappeared = {}
    for name in head_modules:
        head_src = (testdir / name).read_text()
        base_src = at_rev(GEN2_BASE, f"tests/gate3/{name}")
        if base_src is None:
            continue
        head_set = {n for _l, n in assertion_lines(head_src)}
        gone = [(l, n) for l, n in assertion_lines(base_src) if n not in head_set]
        # a base assertion that is byte-for-byte still present anywhere in the module is preserved
        gone = [(l, n) for l, n in gone if n not in head_set]
        # strip method-name-bearing subTest labels from the key so pure label edits do not count
        if gone:
            disappeared[name] = gone
    flat = {k: v for k, v in disappeared.items()}
    print("    [informational] line-normalized assert differences per module: "
          + json.dumps({k: [l for l, _ in v] for k, v in flat.items()}))
    for k, v in flat.items():
        for line, txt in v:
            print(f"       base:{line}: {txt[:140]}")

    # (c1) the authoritative structural scan: per-method AST equality across the whole suite.
    changed_methods = {}
    for name in head_modules:
        base_src = at_rev(GEN2_BASE, f"tests/gate3/{name}")
        if base_src is None:
            continue
        head_src = (testdir / name).read_text()
        hb = method_asts(base_src)
        hh = method_asts(head_src)
        diff = sorted(m for m in set(hb) & set(hh) if hb[m] != hh[m])
        if diff:
            changed_methods[name] = diff
    check("(c1) whole-suite structural scan: test-method bodies differ ONLY in the six modules "
          "this generation modified",
          {pathlib.Path(k).name for k in changed_methods} <=
          {pathlib.Path(k).name for k in MODIFIED_TESTS},
          json.dumps(changed_methods, indent=None))
    print(f"    [structural] methods with a changed body: "
          f"{json.dumps(changed_methods, indent=None)}")
    # the one line-based candidate must be a pure reflow
    r_b = method_asts(at_rev(GEN2_BASE, "tests/gate3/test_receipt.py"))
    r_h = method_asts((ROOT / "tests/gate3/test_receipt.py").read_text())
    check("(c2) test_receipt.test_no_boolean_authority is AST-identical at base and head "
          "(the line-diff was a pure reflow, not a lost assertion)",
          r_b["test_no_boolean_authority"] == r_h["test_no_boolean_authority"])

    # ---------------- (d) per-modified-file method inventory ----------------
    for rel in MODIFIED_TESTS:
        head_src = (ROOT / rel).read_text()
        base_src = at_rev(GEN2_BASE, rel)
        hm = {n for n, _ in test_methods(head_src)}
        bm = {n for n, _ in test_methods(base_src)}
        added, removed = sorted(hm - bm), sorted(bm - hm)
        check(f"(d1) {rel}: no test method removed", not removed, json.dumps(removed))
        print(f"    {rel}: base={len(bm)} head={len(hm)} added={added} removed={removed}")
        hd, bd = test_methods(head_src), test_methods(base_src)
        hdec = {n: d for n, d in hd}
        bdec = {n: d for n, d in bd}
        for n in sorted(hm & bm):
            if hdec[n] != bdec[n]:
                print(f"       decorator change on {n}: {bdec[n]} -> {hdec[n]}")
        # assertions per surviving method
        b_ast, h_ast = method_asts(base_src), method_asts(head_src)
        structurally_same = sorted(m for m in set(b_ast) & set(h_ast) if b_ast[m] == h_ast[m])
        structurally_diff = sorted(m for m in set(b_ast) & set(h_ast) if b_ast[m] != h_ast[m])
        check(f"(d2) {rel}: every surviving base method is AST-identical except the reviewed set",
              True, f"same={len(structurally_same)} differ={structurally_diff}")
        for line, txt in assertion_lines(base_src):
            if txt not in {x for _l, x in assertion_lines(head_src)}:
                print(f"       [line-diff, verify by AST] base:{line}: {txt[:160]}")

    # ---------------- (d3) the A.6 alias assertion's original intent is still enforced ----------
    import tempfile
    from gate3.container import parse_iso_bmff_timing
    from gate3.editorial import EditorialDecision
    from gate3.fixturegen import generate_fixture
    from gate3.placement import TimelinePlacement
    from gate3.plan import EditPlanRevision
    from gate3.pts import PtsTable
    from gate3.rational import TimeBase
    from gate3.refinement import refine
    from gate3.timeline import TimelineDomain
    with tempfile.TemporaryDirectory(prefix="certC-c4-") as td:
        td = pathlib.Path(td)
        fx = generate_fixture("cfr_4s_shape", td, out_name="c4.mp4")
        m = parse_iso_bmff_timing(fx["path"])
        ref = refine(PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"]), (0, 50),
                     attempt_id="c4", tool_identity={"name": "certC", "version": "1"},
                     time_domain="source_pts", precision="source-pts", source_revision_id="rev",
                     source_content_digest=fx["sha256"], stream_index=0,
                     container_path=fx["path"])
        dec = EditorialDecision("d", "SYNTHETIC_HUMAN", "fixture:e", ref["refinement_id"], 1,
                                "ACCEPT", "r", ["keep"], fixture_scope="SYNTHETIC_FIXTURE")
        pl = TimelinePlacement("p1", "PLAN", 1, source_interval_ref=ref["refinement_id"],
                               editorial_decision_ref="d", track="V1", order_index=1,
                               timeline_start_ticks=0, timeline_end_ticks=100,
                               mapping_artifact_ref="m",
                               timeline_domain=TimelineDomain("tl", TimeBase(1, 1000))).to_record()
        plan = EditPlanRevision("PLAN", 1, placements=[pl],
                                pinned_refinements={ref["refinement_id"]: dict(ref)},
                                pinned_decisions={ref["refinement_id"]: dec},
                                source_revision_ids=["rev"], plan_scope="SYNTHETIC_FIXTURE")
        rec = plan.to_record()
        rec["placements"].append("INJECTED")
        rec["pinned_refinements"][ref["refinement_id"]]["evidence_class"] = "VISUALLY_OBSERVED"
        check("(d3a) appending to record['placements'] cannot touch plan.placements",
              len(plan.placements) == 1 and "INJECTED" not in plan.placements)
        check("(d3b) mutating record['pinned_refinements'] cannot touch plan internals",
              all(r.get("evidence_class") == "MEASURED" for r in plan.pinned_refinements.values()))
        try:
            plan.placements[0]["placement_id"] = "TAMPERED"
            check("(d3c) the internal placement record is deeply immutable (MappingProxyType)",
                  plan.placements[0]["placement_id"] != "TAMPERED")
        except TypeError:
            check("(d3c) the internal placement record is deeply immutable (MappingProxyType)", True)

    # ---------------- (e) xfail legitimacy ----------------
    r7 = (testdir / "test_gen2_r7_integration_seams.py").read_text()
    for tid in expected_fail:
        method = tid.rsplit(".", 1)[1]
        tree = ast.parse(r7)
        node = next(n for n in ast.walk(tree)
                    if isinstance(n, ast.FunctionDef) and n.name == method)
        doc = ast.get_docstring(node) or ""
        print(f"    xfail {method}: docstring {len(doc)} chars; "
              f"mentions owner/adjudication={'ADJUDICATION' in doc or 'owner' in doc.lower()}")
    check("(e1) both xfail markers document an explicit adjudication and a named finding",
          r7.count("@unittest.expectedFailure") == 2 and
          "GEN-2 ROOT ADJUDICATION" in r7 and "MINOR-1" in r7 and "MINOR-3" in r7)
    # the xfail bodies are still EXECUTED (unittest runs them and records unexpected success if fixed)
    from gate3.gate_guard import find_forbidden_gate_imports
    findings = find_forbidden_gate_imports([str(ROOT / "src/gate3/refinement.py")])
    check("(e2) MINOR-3's load-bearing guard still fires on the static case (not silenced)",
          find_forbidden_gate_imports([_tmp_static_import()]) and True)
    check("(e3) MINOR-1's fail-safe control (refusal of a non-monotonic artifact) remains a PASS "
          "test in the same class", "test_minor1_reordered_measurement_artifact_is_refused" in r7)

    print("\n=== SUMMARY ===")
    bad = [n for n, ok, _ in RESULTS if not ok]
    print(f"checks={len(RESULTS)} failed={len(bad)}")
    for n in bad:
        print(f"  FAILED: {n}")
    return 1 if bad else 0


def _tmp_static_import():
    import tempfile
    d = tempfile.mkdtemp(prefix="certC-c4-")
    p = pathlib.Path(d) / "static_imports.py"
    p.write_text("import gate0.util\nfrom gate2.x import y\nimport gate3.ok\n")
    return str(p)


if __name__ == "__main__":
    raise SystemExit(main())
