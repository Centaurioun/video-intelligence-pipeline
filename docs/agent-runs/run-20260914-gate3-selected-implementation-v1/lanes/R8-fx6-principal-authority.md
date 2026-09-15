# Lane R8-fx6-principal-authority

## 1. Lane identity

- Run id: `run-20260914-gate3-selected-implementation-v1`
- Lane id: `R8-fx6-principal-authority`
- Kind: GREEN (remediation generation 1; RED designed and observed in-lane)
- Base SHA (verified, actual): `ec59280d9699c33c11e449a9d272fa2732f391a3` (`git rev-parse HEAD` before any edit; matches the packet's `ec59280`)
- Branch: `rem/R8-fx6-principal-authority`
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R8-fx6-principal-authority`
- Head SHA after commit: recorded in §10 handoff (memo commit is the head).

## 2. Scope and question answered

FX-6: must a fixture-/filler-addressed `principal_ref` still confer **real** editorial
authority when a caller declares `principal_kind="human"` with no `fixture_scope`? The
answer fixed here is **no**. The base `real_authority_eligible` property consulted only
`principal_kind` and `fixture_scope`, never `principal_ref`, so it was a restatement of the
caller's own declaration (self-declared authority). This lane reproduced the defect at both
levels (property and REAL-scoped plan construction), added a permanent regression module,
and applied the minimal fix in `src/gate3/editorial.py` only.

Not done (out of scope / not authorized): no change to `plan.py` (owned by a concurrent lane),
no change to the `EditorialDecision` field set or the `principal_kind` enumeration, no
policy-decision store, no change to `tests/gate3/test_fr11_plan_chain.py`, no FX-5 work, no
network, no subagents.

## 3. Authority read

Read in full, by absolute path, one commit ahead of the lane base:

- `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/selected/docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-15-policy-principal-authority.md` (base of record `ec59280`).
  - §R-15.b.4 VERBATIM: "**Real principal authority requires a non-fixture principal identity.** `real_authority_eligible` must be false when `principal_ref` is filler- or fixture-addressed, in addition to the existing `principal_kind == "human"` and `fixture_scope is None` requirements. `principal_kind` alone is a caller declaration and cannot confer authority."
  - §R-15.b.5 VERBATIM: "**`plan.py` consumption is unchanged in form.** `plan.py:55` keeps consuming `d.real_authority_eligible`; fixing the property fixes both the REAL-scope admission and `export_eligible`'s resolved branch at once. Do **not** duplicate the principal predicate inside `plan.py`."
  - §R-15.b.6 VERBATIM: "**`export_eligible` must remain falsifiable.** Hard-coding `export_eligible = False` is forbidden: an authorized plan with a genuinely pinned real-authority decision must still be export-eligible. The honest path must be *demonstrated*, not assumed away."
  - §R-15.d VERBATIM (FX-6 bullet): "**FX-6** (`editorial.py`): `principal_kind="human"`, `principal_ref="fixture://principal/1"`, no `fixture_scope` → `real_authority_eligible is False`, **and** a REAL-scoped plan pinning that decision cannot be constructed; a genuine non-fixture human decision remains eligible and constructible (positive control)."
  - §R-15.d VERBATIM: "The FX-6 regression must be demonstrated at **both** levels — the property and the plan construction — because the property is what `plan.py:55` consumes."
  - §R-15.e VERBATIM: "In scope: `src/gate3/plan.py` (`export_eligible` only), `src/gate3/editorial.py` (`real_authority_eligible` only), the re-shaped control, and the new regression module."

- `<worktree>/docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` §2 (absolute rules: scope, TDD, git discipline), §5 (GREEN requirements), §6 (memo format).
- `<worktree>/docs/agent-runs/run-20260914-gate3-selected-implementation-v1/certification-round-1/memos/C-B-adversarial-falsegreen.md` §6 (FX-6): "`EditorialDecision("d1","human","fixture://principal/1",<refinement>,1,"ACCEPT","r",["keep"])` (no `fixture_scope`) → `real_authority_eligible is True` and a `plan_scope="REAL"` `EditPlanRevision` constructs. … Permitted by `src/gate3/editorial.py:13` (`real_authority_eligible = principal_kind=="human" and fixture_scope is None`: self-declared) enforced at `src/gate3/plan.py:55`."
- `<worktree>/docs/agent-runs/run-20260914-gate3-selected-implementation-v1/certification-round-1/lane-b-probes/probe5_plan.py` lines 97-106 (attack `f`). Read only; not modified.
- `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §2/§4 (FR-11 scope-authority invariant), `src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md`.

## 4. Observed facts

All commands run from the lane worktree, serially.

1. Base SHA observed: `git rev-parse HEAD` → `ec59280d9699c33c11e449a9d272fa2732f391a3`.
2. Frozen defect (`src/gate3/editorial.py:13` on base):
   `def real_authority_eligible(self):return self.principal_kind=="human" and self.fixture_scope is None`
3. Enforcement point (`src/gate3/plan.py:55`): `if self.plan_scope=="REAL" and not d.real_authority_eligible:raise ValueError("real plan requires real human")`.
4. Pre-fix throwaway probe `/tmp/fx6_probe.py`, command
   `PYTHONPATH=src python3 /tmp/fx6_probe.py` → output verbatim:
   ```json
   {
     "attack.principal_ref": "fixture://principal/1",
     "attack.principal_kind": "human",
     "attack.fixture_scope": null,
     "attack.real_authority_eligible": true,
     "attack.REAL_plan": "CONSTRUCTED",
     "attack[fixture://principal/1]": { "real_authority_eligible": true, "REAL_plan": "CONSTRUCTED" },
     "attack[fixture:principal/1]": { "real_authority_eligible": true, "REAL_plan": "CONSTRUCTED" },
     "attack[SYNTHETIC_FIXTURE/principal/1]": { "real_authority_eligible": true, "REAL_plan": "CONSTRUCTED" },
     "control1.real_authority_eligible": true,
     "control1.REAL_plan": "CONSTRUCTED",
     "control2.real_authority_eligible": false,
     "control2.SYNTHETIC_plan": "CONSTRUCTED"
   }
   ```
   Both levels reproduced: the property returns `True`, and a `plan_scope="REAL"`
   `EditPlanRevision` constructs. The defect did **not** fail to reproduce.
5. Post-fix identical probe command → output verbatim:
   ```json
   {
     "attack.principal_ref": "fixture://principal/1",
     "attack.principal_kind": "human",
     "attack.fixture_scope": null,
     "attack.real_authority_eligible": false,
     "attack.REAL_plan": "REJECTED: real plan requires real human",
     "attack[fixture://principal/1]": { "real_authority_eligible": false, "REAL_plan": "REJECTED: real plan requires real human" },
     "attack[fixture:principal/1]": { "real_authority_eligible": false, "REAL_plan": "REJECTED: real plan requires real human" },
     "attack[SYNTHETIC_FIXTURE/principal/1]": { "real_authority_eligible": false, "REAL_plan": "REJECTED: real plan requires real human" },
     "control1.real_authority_eligible": true,
     "control1.REAL_plan": "CONSTRUCTED",
     "control2.real_authority_eligible": false,
     "control2.SYNTHETIC_plan": "CONSTRUCTED"
   }
   ```
6. The REAL-scope rejection message is `plan.py:55`'s own `"real plan requires real human"`, i.e. the gate remained where R-15.b.5 requires it.
7. `grep` survey of all `EditorialDecision(...)` call sites in `src/` and `tests/` found only string `principal_ref` values `editor://principal/1`, `fixture://principal/1`, `fixture:editor`, `fixture`, `f`, `e`; the genuine human decisions use non-fixture refs (`e`, `editor://principal/1`). No existing genuine decision matches a fixture prefix.
8. **Environmental flakiness (not caused by this change).** `src/gate3/lease.py:7` defines the lease at `tempfile.gettempdir()/"gate3-heavy-lease.lock"` — a machine-global lock shared by every lane worktree. While a concurrent lane runs the Gate-3 suite/runner, FR-09 lease tests error with `RuntimeError: lease held: owner_pid=<other> attempt_id='...'`. Observed intermittently in repeated `discover` runs (e.g. `disc3`: `ERROR: test_honest_baseline_chain_is_claimable (test_fr09_resource_recovery...)` → `lease held`). Clean runs observed before/after; the lock file was absent between runs and the stale owner pid was gone. This module uses no lease and is deterministic.

## 5. Analysis

1. OBSERVED: on base, `real_authority_eligible` was a pure function of `principal_kind` and
   `fixture_scope`; `principal_ref` was never read. Since `principal_kind` is supplied by the
   caller at construction, the property restated the caller's declaration (self-declared
   authority) — exactly the FX-6/§R-15.a finding.
2. OBSERVED: `plan.py:55` consumes only `d.real_authority_eligible` for REAL admission, so the
   property is the single seam; fixing it fixes REAL admission and `export_eligible`'s resolved
   branch (`plan.py:67`) together, with no `plan.py` edit (R-15.b.5 satisfied).
3. INFERENCE (labelled): the prefix test alone is a *necessary* guard for principal identity, not a
   resolution of an external registry. R-15.b.4 asks precisely for a non-fixture *identity* test;
   no principal registry exists in this substrate, and R-15 does not authorize creating one (§R-15.b.2
   applies the same reasoning to policy decisions).
4. Deliberate prefix set: `("fixture:", "fixture://", "SYNTHETIC_FIXTURE")`. Justification: this is
   exactly the set `plan.py:13` already uses for the same synthetic/fixture-identifier purpose
   (`_FIXTURE_REF_PREFIXES`). Reusing the established set (a) keeps one notion of "fixture-addressed"
   across the substrate, (b) is stricter than a shape-only check because `"fixture:"` already subsumes
   `"fixture://"` and both are matched by prefix, and (c) covers the round-1 probe's literal
   `fixture://principal/1` and the `SYNTHETIC_FIXTURE`-prefixed variant the FX-6 test matrix names.
   It is defined locally in `editorial.py` and **not** imported from `plan.py`, because `plan.py`
   imports `gate3.editorial` (`plan.py:6`) and importing back would create a cycle.
5. Fail-closed detail: the property additionally requires `isinstance(self.principal_ref, str)`.
   The dataclass field is annotated `str` but not validated in `__post_init__`; without the guard a
   non-string ref would raise `AttributeError` from `.startswith`. Returning `False` for a
   non-string principal ref is fail-closed and consistent with R-15's fail-closed principle
   (`R-15.b.1`, "An unresolvable reference fails closed"). No existing test supplies a non-string
   `principal_ref` (fact 7).
6. The honest path is preserved, not hard-coded (R-15.b.6): a genuine non-fixture human decision
   (`principal_ref="editor://principal/9"`, no `fixture_scope`) remains `True` and remains
   constructible in a REAL plan; an `SYNTHETIC_HUMAN`/`fixture_scope="SYNTHETIC_FIXTURE"` decision
   remains valid for a `SYNTHETIC_FIXTURE` plan.

## 6. Deliverable detail

RED module added: `tests/gate3/test_fx06_principal_authority.py`.

Pre-fix command `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx06_principal_authority -v`
→ `Ran 6 tests ... FAILED (failures=5)`. Intended RED observed:

| test | pre-fix | observed pre-fix failure (verbatim, abridged) |
|---|---|---|
| `test_fixture_addressed_principal_has_no_real_authority` | FAIL (RED) | `AssertionError: True is not False : a fixture-addressed principal declared as principal_kind='human' with no fixture_scope reports real_authority_eligible=True: editorial.py:13 never consults principal_ref ... (R-15.b.4)` |
| `test_real_scope_plan_cannot_pin_fixture_addressed_principal` | FAIL (RED) | `AssertionError: ValueError not raised` |
| `test_every_fixture_prefix_is_ineligible_at_both_levels` | FAIL (RED, 3 subtests: `fixture:`, `fixture://`, `SYNTHETIC_FIXTURE`) | `AssertionError: True is not False : fixture-prefixed principal_ref '<prefix>principal/1' declared human with no fixture_scope still reports real_authority_eligible=True` |
| `test_control_genuine_nonfixture_human_remains_real_authority` | ok (ALREADY_PASSES control) | — |
| `test_control_fixture_scope_alone_still_denies_real_authority` | ok (ALREADY_PASSES control) | — |
| `test_control_synthetic_human_fixture_scope_remains_valid_for_synthetic_plan` | ok (ALREADY_PASSES control) | — |

The three RED tests fail for the intended authority-derived reason (no import/typo error); the two
positive controls are ALREADY_PASSES pre-fix by design and constrain the fix from over-rejecting.

GREEN change — `src/gate3/editorial.py` only:

```diff
+# Fixture-/filler-addressed principals can never confer real authority (R-15.b.4). This set
+# mirrors, by local definition, ``plan.py``'s ``_FIXTURE_REF_PREFIXES`` for the same purpose;
+# it is deliberately NOT imported from ``plan.py`` because ``plan.py`` imports this module and
+# the import back would create a cycle.
+_FIXTURE_PRINCIPAL_PREFIXES=("fixture:","fixture://","SYNTHETIC_FIXTURE")
@@
-    def real_authority_eligible(self):return self.principal_kind=="human" and self.fixture_scope is None
+    def real_authority_eligible(self):return self.principal_kind=="human" and self.fixture_scope is None and isinstance(self.principal_ref,str) and not self.principal_ref.startswith(_FIXTURE_PRINCIPAL_PREFIXES)
```

No other production file changed; `plan.py:55` unchanged and keeps consuming the property.

Post-fix evidence (serial):
- `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx06_principal_authority -v` → `Ran 6 tests in 0.000s` / `OK`.
- `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx06_principal_authority tests.gate3.test_fr11_plan_chain tests.gate3.test_fr10_appendix_a_conformance tests.gate3.test_fr15_full_chain tests.gate3.test_fr04_mapping_authority tests.gate3.test_schemas tests.gate3.test_fr14_technical_qc_coverage` → `Ran 145 tests in 0.622s` / `OK`.
- `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` → `Ran 416 tests in 1.833s` / `OK`.
- `bash scripts/run-gate3-suite.sh` → exit 0 (`modules_executed: 59`, `modules_expected: 59`, `failures: []`, `suite_completed: true`).
- `python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py --repo . --base f6b4df2638273bcf10140551573fd90b5110b0b9 --check properties,scope,blob,verify,suite` → `[properties] PASS`, `[scope] PASS`, `[blob] PASS`, `[verify] PASS` (agreement=AGREE, 4/4 checks PASS), `[suite] PASS` (unit `Ran 416 ... OK`; runner exit 0), `OVERALL: PASS`.

No pre-existing test in the required list broke. The `[scope]` note that
`tests/gate3/test_fx06_principal_authority.py` is untracked is the expected pre-commit state;
`docs/gate3/` is the runner's own untracked output directory and is not committed.

## 7. Owned paths actually changed

- `src/gate3/editorial.py` (the `real_authority_eligible` property + one module-level
  `_FIXTURE_PRINCIPAL_PREFIXES` constant it reads)
- `tests/gate3/test_fx06_principal_authority.py` (new)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R8-fx6-principal-authority.md` (this memo)

## 8. Candidate-B mapping

Not in scope; no Candidate-B code involved.

## 9. Risks / NOT_OBSERVED

- NOT_OBSERVED: no principal-identity registry exists in this substrate, so "non-fixture
  addressed" is a naming/predicate guard, not a cryptographic resolution of a principal. R-15
  authorizes exactly this scope (§R-15.b.4 identity test; no registry creation).
- NOT_OBSERVED: `principal_ref` is not validated as a non-empty string in `__post_init__`; this
  lane did not add that validation (out of scope: the ruling restricts the change to
  `real_authority_eligible`). The property fails closed for a non-string ref.
- ENVIRONMENTAL, not a defect of this change: the machine-global lease at
  `tempfile.gettempdir()/gate3-heavy-lease.lock` makes FR-09 lease tests intermittently error when
  a concurrent lane holds it. Repeated serial `discover` runs produced both `OK` and
  `FAILED (errors=N)` solely from `lease held`; clean evidence is recorded in §4.8/§6.
- `ROOT_RESERVED_EDIT_REQUEST`: none. No `plan.py` change is required; `plan.py:55` already
  enforces the property and the fix took effect there without touching the file.

## 10. Handoff

- Status: COMPLETE
- Verdict: FX-6 remediated and independently reproduced; GREEN with in-lane RED.
- Base SHA: `ec59280d9699c33c11e449a9d272fa2732f391a3`; head SHA = this memo's commit (see lane branch `rem/R8-fx6-principal-authority`).
- Changed paths: `src/gate3/editorial.py`, `tests/gate3/test_fx06_principal_authority.py`, this memo.
- Blockers: none for FX-6. Request: none (no `plan.py` edit requested).
- Recommended next action: root re-runs the focused module, the discover suite, the runner, and the
  static checks; note the cross-lane `gate3-heavy-lease.lock` contention when scheduling concurrent
  lanes' suite runs.
