# Lane W11-fr13-no-overlap

## 1. Lane identity

| Item | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `W11-fr13-no-overlap` |
| Kind | **GREEN** (minimal production implementation; no test/schema edits, no nested delegation, no network) |
| Exact base SHA | `f9580b429ff43fe9e44f969ca086062a9e3cd810` (verified: `git rev-parse HEAD` at lane start) |
| Branch | `green/W11-fr13-no-overlap` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/W11-fr13-no-overlap` |
| Code commit | `9634d8a75215e6593c178e5dd8f807fcc08046b2` |
| Head SHA after commit | code commit `9634d8a7…`; memo commit is one commit later and is the final lane HEAD (reported in §10) |
| Parent agent | `session-aaf916cd-3124-43f9-801f-f6ee3c6ea4b2` |

Working tree was clean on `green/W11-fr13-no-overlap` at the exact base before any edit.

## 2. Scope and question answered

I was asked to make the integrated FR-13 RED module
`tests/gate3/test_fr13_no_overlap_invariant.py` green without weakening any assertion: enforce
same-track no-overlap by construction on both entry paths (`EditPlanRevision.__post_init__` and
`new_revision`), resolve R13's cross-`TimelineDomain` comparability ambiguity from authority (fail
closed if no conversion is licensed), keep the T1 half-open adjacency and different-track positive
controls valid, and preserve every FR-11/W4 invariant in `plan.py`. I touched only
`src/gate3/placement.py` (new aggregate validator; `check_no_overlap` kept as a wrapper) and
`src/gate3/plan.py` (one import + one call on the validation path). I did **not** edit any test, any
schema, `plan.py` semantics beyond the added validation, or any other lane's path; I did not spawn
subagents and did not use the network. Scratch probes live only in `/tmp`.

## 3. Authority read

All quotes read at base SHA `f9580b429ff43fe9e44f969ca086062a9e3cd810` (files unchanged between
`f6b4df26…` and this base for these paths).

1. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`
   - §2 frozen invariant (line 21): *"T1 half-open interval/tail rule;"*
   - §4 FR-13 (lines 126–130): *"**Required result:** same-track no-overlap is enforced by
     construction/validation, not an optional helper call."* / *"**Acceptance:** overlapping
     same-track placements cannot produce a valid plan."*
   - §6 (line 168): *"FR-11 precedes FR-13."*
   - §4 FR-12 (lines 123–124), read only to test whether it licenses a conversion: *"overlap/duplicate
     relations require same attributable coordinate space or validated mapping."* / *"numerically
     equal incompatible-domain intervals cannot become Match relations without proof."* — scoped to
     `relations.py`/Match relations, not to `placement.py`/`plan.py`.
2. `docs/agent-runs/.../reference/FINAL_RECONCILIATION.79b8b526.md` §FR-13 (lines 325–335):
   *"**Remedy:** plan/placement construction or validation must always enforce same-track
   non-overlap."* / *"**Acceptance test:** overlapping same-track placements cannot produce a valid
   plan even when caller omits explicit helper invocation."* / *"**Candidate B contribution:** none."*
3. `docs/agent-runs/.../reference/MASTER_AUDIT_A.79b8b526.md` A-MIN-1 (lines 164–168):
   *"**Repair:** enforce no-overlap at the aggregate plan/placement validation boundary…"*
4. `docs/agent-runs/.../lanes/R13-fr13-no-overlap.md` — §4 observed failures, §6 designs 13R-a…13R-f,
   §9.1 cross-domain ambiguity and §9.2 the invariant's home.
5. `docs/agent-runs/.../lanes/W4-fr11-plan-chain.md` §5 (items 1–6), §6, §9 — the accepted FR-11
   interface I had to preserve.
6. `src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md` (scoped rules; TDD, no weakening, ownership).
7. `docs/agent-runs/.../root/checks/` + `scripts/run-gate3-suite.sh` — acceptance tooling only.

## 4. Observed facts

All commands run from the lane worktree.

- R13's RED module re-run at this base (`PYTHONPATH=src python3 -m unittest
  tests.gate3.test_fr13_no_overlap_invariant -v`) → `Ran 10 tests … FAILED (failures=6)`. The six
  failing functions are exactly R13 §6's 13R-a…13R-f and every observed failure text is
  `AssertionError: ValueError not raised` — **the failure reasons did not change under W4's
  integration**; no FR-11/`is_binding_eligible`/`supersedes`/`policy_decision_ref` reason appears.
- W4's accepted `plan.py` (base, `src/gate3/plan.py:33-51`) freezes containers then validates
  `plan_scope`, binding-eligibility, exact links, supersession and scope/principal rules, but never
  inspects placement geometry; `new_revision` (`:73`) constructs through that constructor.
- `grep -rn "check_no_overlap" src tests scripts` → definition `src/gate3/placement.py` and exactly
  one call site, `tests/gate3/test_placement.py:10`; no production caller.
- Authority search for a licensed conversion (`grep -rn "conversion|convert|comparable|comparability|
  coordinate space|domain_id" src/gate3/`, plus `docs/`): the only conversion in the tree is
  `TimelineDomain.tick_to_seconds` (`src/gate3/timeline.py:8`, per-domain exact rational ticks →
  seconds). No cross-domain tick conversion API or "validated mapping" constructor for timeline
  domains exists anywhere in `src/`, the contract, the reconciliation, the master audit, or Appendix
  A/Task 11 (`docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md:1496-1508`, which
  defines only `domain_id`, `time_base`, `tick_to_seconds`).
- Baseline full suite, measured read-only by overlaying HEAD copies of the two files on `/tmp`
  (`cp -R src/gate3 /tmp/w11_base/gate3 && git show HEAD:src/gate3/{placement,plan}.py > …`;
  `PYTHONPATH=/tmp/w11_base python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`) →
  `Ran 332 tests … FAILED (failures=127, errors=2, skipped=1)`.

## 5. Analysis (per required result; OBSERVED unless labelled INFER)

1. **Helper bypass closed (OBSERVED GREEN).** `placement.py` now exposes
   `validate_placement_set(placements)` holding the aggregate invariant, and
   `EditPlanRevision.__post_init__` calls it directly (not `check_no_overlap`). An overlapping
   same-track pair `[0,100)`/`[50,150)` on `V1` now raises `ValueError` from the constructor while
   `check_no_overlap` is never invoked by the test. `check_no_overlap` remains the public helper and
   is a one-line wrapper, so it cannot diverge from the construction path.
2. **`new_revision` cannot launder (OBSERVED GREEN).** `new_revision` builds through
   `EditPlanRevision`, so it inherits the invariant; `test_new_revision_rejects_overlapping_placements`
   is green with no edit to `new_revision`.
3. **Domain awareness resolved from authority → fail closed (OBSERVED; resolution).** No authority
   read licenses converting ticks between two declared `TimelineDomain`s: the contract's
   "validated mapping" sentence is FR-12/`relations.py` (Match relations), the FR-13 remedy is
   construction-time enforcement only, and Appendix Task 11 offers only per-domain
   `tick_to_seconds`. Per the lane packet's rule ("if you can find no authority that licenses a
   conversion, keep fail-closed"), comparability is decided by declared domain identity
   `(domain_id, time_base.num, time_base.den)`; any same-track pair with unequal identity raises
   `ValueError("same-track placements are not in a comparable timeline domain")` **before** any raw
   tick comparison. `domain_name` is a classification label, not a coordinate-space parameter, so it
   is excluded (INFER: including it would add strictness with no authority sentence; excluding it
   cannot make two different declared spaces compare equal because `domain_id`/`time_base` are in
   the identity). The RED assertions were **not** reshaped or relaxed.
4. **Anti-over-rejection controls (OBSERVED GREEN).** `[0,100)`/`[100,200)` on one track is accepted
   (only `b.start < a.end` rejects, T1); identical intervals on `V1`/`V2` are accepted; the helper
   still rejects a genuine same-track overlap; the legal `new_revision` control is accepted with
   `rev.supersedes == base.digest`.
5. **Non-placement entries are tolerated (OBSERVED).** `placement_interval` returns `None` for
   entries with no track/ticks/domain, so FR-11's partial dict placements
   (`{"placement_id","track"}`) and the string placements in `test_plan.py`/`test_m3_end_to_end.py`/
   `test_fr15_full_chain.py` keep constructing. Probe (`/tmp/w11_probe.py`) additionally observed:
   `to_record()`-shaped dict placements enforce the same invariant; a dict `timeline_domain` with
   the same `(domain_id, num, den)` compares equal to a `TimelineDomain`; an unidentifiable
   `timeline_domain` (e.g. the bare string `"source_pts"`) fails closed with
   `ValueError("unidentifiable timeline domain")`.
6. **FR-11 preserved (OBSERVED GREEN).** The only `plan.py` change is an import plus one
   `validate_placement_set(self.placements)` call placed **after** W4's freeze block and **before**
   W4's scope/eligibility/link validation. No W4 line was modified, so
   `is_binding_eligible` consumption, exact link validation, `prior_revision`-based supersession,
   `export_eligible`'s `policy_decision_ref` requirement and deep-frozen state are byte-identical to
   the integrated hunk.

## 6. Deliverable detail

**Changed:** `src/gate3/placement.py` (+35/−4), `src/gate3/plan.py` (+5). Diff scope is the two
assigned production files only; no test, schema, script, signature or positional-argument change.

`placement.py`:
- added `timeline_domain_identity(domain)` → `(domain_id, num, den)` for `TimelineDomain` or the
  A.7 `to_record()` mapping shape; raises for an unidentifiable domain;
- added `placement_interval(p)` → `(track, start, end, domain_identity)` or `None` for entries that
  are not complete timeline placements;
- added `validate_placement_set(ps)` → groups by track, sorts by start, and on each adjacent pair
  raises on unequal domain identity, else raises when `b.start < a.end` (half-open, T1);
- `check_no_overlap(ps)` is retained and delegates to `validate_placement_set`.

`plan.py`:
- `from gate3.placement import validate_placement_set`;
- `EditPlanRevision.__post_init__` calls `validate_placement_set(self.placements)` immediately after
  the W4 freeze block.

**FR-13 RED before/after**

| Command | Before (base `f9580b42…`) | After (head `9634d8a7…`) |
| --- | --- | --- |
| `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr13_no_overlap_invariant -v` | `Ran 10 tests … FAILED (failures=6)` — 13R-a…13R-f, each `AssertionError: ValueError not raised` | `Ran 10 tests … OK` |

**Required regression set**

`PYTHONPATH=src python3 -m unittest tests.gate3.test_fr11_plan_chain tests.gate3.test_plan
tests.gate3.test_placement tests.gate3.test_m3_end_to_end` →

```
............................
----------------------------------------------------------------------
Ran 28 tests in 0.016s

OK
```

FR-11 stays OK and the root-reserved legacy modules (`test_plan`, `test_placement`,
`test_m3_end_to_end`) stay OK. **No `ROOT_RESERVED_EDIT_REQUEST` is raised by this lane.**

**Full discover suite** (`PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`)

| | Tests | Result |
| --- | --- | --- |
| Before (`/tmp/w11_base` overlay) | 332 | `FAILED (failures=127, errors=2, skipped=1)` |
| After | 332 | `FAILED (failures=121, errors=2, skipped=1)` |

Per-module failure diff (before → after) removes exactly one entry: `6
test_fr13_no_overlap_invariant.Fr13NoOverlapInvariant`. No module was added to the failing set and
no error count changed (−6 failures = the six FR-13 REDs). Remaining failing modules (others' REDs,
listed not fixed): `test_fr01_source_authority` (5), `test_fr02_presentation_ordinal` (12),
`test_fr03_tail_state` (5), `test_fr04_mapping_authority` (5), `test_fr05_ingress_constrained` (35),
`test_fr06_verifier_attestation` (10), `test_fr07_receipt_claimability` (7),
`test_fr09_resource_recovery` (6+3+3), `test_fr12_match_comparability` (10),
`test_fr14_technical_qc_coverage` (11), `test_fr15_full_chain` (6+2+2+1).

**Runner** (`bash scripts/run-gate3-suite.sh`) → exit code **1** (not forced to 0);
`modules_executed = 53`, `modules_expected = 53`, `failures` list length **11**;
`test_fr13_no_overlap_invariant` is **not** in the failing list. Remaining failing modules:
`test_fr01_source_authority`, `test_fr02_presentation_ordinal`, `test_fr03_tail_state`,
`test_fr04_mapping_authority`, `test_fr05_ingress_constrained`, `test_fr06_verifier_attestation`,
`test_fr07_receipt_claimability`, `test_fr09_resource_recovery`, `test_fr12_match_comparability`,
`test_fr14_technical_qc_coverage`, `test_fr15_full_chain` (attempt
`attempt-20260914T221133Z-69151-23a7e36c11b5244f`, wall clock 3.338 s).

**Static checks** (`gate3_static_checks.py --repo . --base f6b4df26… --check scope,blob,properties`,
re-run at the committed head `9634d8a7…`): `[scope] PASS` (29 integrated paths checked),
`[blob] PASS` (canonical contract blob unchanged), `[properties] PASS` (12 schemas),
`OVERALL: PASS`.

## 7. Owned paths actually changed

- `src/gate3/placement.py` (modified)
- `src/gate3/plan.py` (modified, validation path only)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/W11-fr13-no-overlap.md` (this memo)

Subset of the assigned writable paths. No test/schema/script/root-reserved path was written.
Untracked-only: `docs/gate3/` (the authoritative runner's generated output directory; classified
`is_generated`, deliberately not committed — same as W4 §7).

## 8. Candidate-B mapping

FR-13: **REJECT (no B artifact)** — the contract §5 matrix records *"Candidate B contribution:
none"* (FINAL_RECONCILIATION §FR-13, line 335) and no `src/gate3_challenger_b/**` /
`tests/gate3_challenger_b/**` path was created, read, or referenced.

## 9. Risks / NOT_OBSERVED

1. **Range not certified.** `validate_placement_set` is deliberately fail-closed for an
   unidentifiable `timeline_domain` value on an otherwise complete placement. No authority tests
   that shape (all in-repo plan placements are `TimelinePlacement` objects, partial dicts, or
   strings), so this branch is `INTERFACE_ASSUMED`: it can only reject, never accept, and it is not
   asserted by any frozen test.
2. **Comparability is identity-based, not conversion-based.** Two placements in different domains
   are rejected even when their *seconds* extents provably do not overlap, because no authority
   licenses the comparison. A future authority that defines a validated cross-domain mapping would
   have to extend `timeline_domain_identity`/`validate_placement_set`; that is a new-authority change,
   not a defect of this lane. This matches the lane packet's fail-closed instruction.
3. **Over-rejection risk assessed, not exhaustively proven.** All in-repo construction sites of
   `EditPlanRevision` were enumerated (`grep -rn "EditPlanRevision(|new_revision("`): only the FR-13
   module builds multi-placement plans with real intervals; no existing call site places two
   same-track placements in different domains, and the full-suite delta confirms zero collateral
   failures. A future FR-15 render chain that mixes domains on one track would now fail closed by
   design.
4. **NOT_OBSERVED:** `schemas/gate3/**` (no JSON-Schema-expressible no-overlap constraint; this lane
   made no schema change), real/media/render/target-Mac behaviour, network, provider calls, and any
   concurrency/ordering effect of the static-check `head` field (`docs/gate3/` artifact excluded).
5. The memo commit SHA cannot be embedded in this memo; §1 pins the code commit and §10 reports the
   final lane HEAD.

## 10. Handoff

- **Status:** GREEN implemented and committed on `green/W11-fr13-no-overlap`; memo commit is the
  final lane HEAD (code commit `9634d8a75215e6593c178e5dd8f807fcc08046b2`).
- **FR-13:** RED `Ran 10 … failures=6` → `Ran 10 … OK`; helper bypass closed from
  `EditPlanRevision.__post_init__` itself; `new_revision` inherits it; cross-domain same-track pairs
  fail closed on declared domain identity; T1 adjacency and different-track controls stay valid.
- **FR-11/legacy:** `test_fr11_plan_chain + test_plan + test_placement + test_m3_end_to_end` →
  `Ran 28 tests … OK`; full discover 332 tests `127F/2E` → `121F/2E` with only `test_fr13` leaving the
  failing set; runner exit 1 with 53/53 modules and 11 remaining failing modules (none FR-13);
  static checks `OVERALL: PASS` (`scope` PASS, `properties` PASS).
- **Domain-ambiguity resolution:** fail-closed retained; no licensed conversion exists in any
  authority read (§5.3); no test assertion was relaxed; no `ROOT_RESERVED_EDIT_REQUEST`.
- **Verdict:** FR-13 **GREEN_LOCAL**.
- **Blockers:** none for this lane. Remaining full-suite/runner failures belong to other FRs.
- **Recommended next action (root):** verify the two-file diff against the W4 hunk, then integrate
  per contract §6 (FR-13 feeds FR-15).
