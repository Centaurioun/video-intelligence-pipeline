# Gate-3 Evidence-Origin Authority Protocol — Execution Ledger (Root Epoch 1)

Durable recovery surface. If context is lost: recover from **Git + this ledger + exact SHAs**.

| Field | Value |
| --- | --- |
| Run id | `run-20260915-gate3-authority-protocol-v1` |
| Implementation branch | `experiment/gate3-authority-protocol-v1` |
| Branch point (exact) | `96b1ba41f52e34fd4c7b6bdafce895cb4703960a` |
| Implementation worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-authority-v1` |
| Production payload at base | `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932` |
| Authoritative spec commit | `b974582134f193bdd262edc4f80eadca5bf74d3e` |
| Authoritative plan commit | `c926195b19edea00171f1824299dbb9d4cbdde02` |
| Spec blob | `ecda1a42a81e30cb8d575363e7949c501bc533a2` |
| Plan blob | `2545ad20ee109eec347439e34e03592cdd96c1ed` |
| Canonical contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (unchanged at base and at HEAD) |
| Starting HEAD | `96b1ba41f52e34fd4c7b6bdafce895cb4703960a` |
| Baseline suite | `Ran 667 tests ... OK (skipped=1, expected failures=2)` |

## 1. Authority recovery — independently verified from local Git

| # | Check | Result |
| --- | --- | --- |
| 1 | All worktrees / branches inspected | PASS (see `git worktree list`) |
| 2 | Planning branch == `c926195`, design == `b974582`, base == `96b1ba4`, prod payload == `a4fb19f` | PASS |
| 3 | Design spec present at approved commit | PASS (blob `ecda1a42…`) |
| 4 | Implementation plan present at approved commit | PASS (blob `2545ad20…`) |
| 5 | Planning branch differs from base **only** by approved documentation | PASS — `git diff --stat 96b1ba4 planning/…` = exactly 2 added docs, 6696 insertions, 0 deletions, 0 code paths |
| 6 | Canonical contract blob `c0b665d7…` | PASS at base, at planning tip, and in the implementation worktree |
| 7 | `gen2/integration` preserved | PASS (`96b1ba4`, untouched; immutable historical/certification evidence) |
| 8 | `experiment/gate3-selected-candidate-v1` preserved | PASS (`1ac03aa`; historical lineage, 21 commits behind, pre-Gen-2, **not** the implementation base) |
| 9 | `experiment/gate3-authority-protocol-v1` did not already exist | PASS — created fresh in Task 0 from exact base |
| 10 | RT-01–RT-04 unexecuted | PASS — only planning/certification *mentions* exist; no runtime epoch was run |
| 11 | Canonical `main` has no selected-candidate or Gen-2/authority-protocol mutation | PASS — `main` (`d7ad5a6`) contains **no** `src/gate3/**` at all; common ancestor with base is `2d9981c`; `96b1ba4` is not an ancestor of `main` |
| 12 | Production payload identity at base | PASS — `git diff --name-only a4fb19f HEAD -- src tests schemas scripts` is **empty** |

## 2. Approved spec/plan exposure (read-only, base unchanged)

The implementation branch starts at exact `96b1ba4`, where the approved spec/plan do **not** physically exist.
They are exposed read-only without changing the approved base:

| Item | Value |
| --- | --- |
| Source | `planning/gate3-authority-protocol-v1` @ `c926195` |
| Materialized copies | `docs/superpowers/authority-readonly/SPEC.md`, `docs/superpowers/authority-readonly/PLAN.md` |
| Hash verification | copies hash to the **exact** approved blobs `ecda1a42…` / `2545ad20…` |
| Git exposure | excluded via `$GIT_COMMON_DIR/info/exclude`; never committed; absent from `git status` |
| Also available | the permanent controller worktree `/Users/yusuf/Repos/video-intelligence-pipeline-gate3` at `c926195` |

## 3. Preflight table (before any production writer)

### 3.1 Per-task internal consistency

Every task's own files/interfaces/tests were checked against the plan text. Findings are recorded in §4 (rulings).
All 27 tasks otherwise internally consistent: each names exact files, exact interfaces, exact reason tokens,
a RED step, a GREEN step, an adjacent regression, an exact commit message, and a review point.

### 3.2 Producer → consumer edges sharing a writable path or an interface

| Producer | Consumer | Shared path / interface | Dependency | Ownership | Parallel safe? |
| --- | --- | --- | --- | --- | --- |
| T1 | T2, T3 | `src/gate3/authority.py` | strict sequence | one lane, exclusive | **NO — serialize** |
| T2, T3 | T4 | `resolve_origin`, `traverse_origins`, `evidence_digest` | T4 after T2+T3 | T4 owns `protocol_fixtures.py` | NO (depends) |
| T4 | T5–T26 | `tests/gate3/protocol_fixtures.py` | single writer | T4 exclusive | readers only |
| T5 | T6 | `src/gate3/refinement.py` | T6 after T5 | T5 then T6 sequentially | **NO — serialize** |
| T5 | T8, T9, T10, T12, T13 | `admitted binding + evidence_digest` | T5 first | per-file owners | YES (disjoint files) |
| T5 | `tests/gate3/test_schemas.py` | schema conformance | T5 is sole owner | T5 exclusive | others add to own modules |
| T8 | T11 | `matched_support_authority` | T11 after T8 | T8 owns `evidence.py` | NO (depends) |
| T9 | T11 | `mapping_is_attributable`, `mapping_evidence_digest` | interface | T9 owns `relations.py`+`mapping.py` | YES vs T8/T12 |
| T10 | T11, T22 | `observed_evidence_ref` | T11/T22 after T10 | T10 owns `verify.py` | YES vs T9/T19 |
| T12 | T13 | `src/gate3/plan.py` | T13 after T12 | T12 then T13 sequentially | **NO — serialize** |
| T12 | T25, T26 | `export_plan_structurally_valid`, `principal_authority_evidence` | interface | T12 owns | YES |
| T13 | T25 | `pinned_evidence_digests` | interface | T13 owns `plan.py` | YES |
| T19 | T20, T21, T23 | `build_module_execution_records`, `module_execution_errors`, `derive_module_totals`, `record_digest`, `COLLECTION_REL_PATH`, `MODULE_OUTCOMES` | T20/T21/T23 after T19 | T19 owns `runmanifest.py`+schema | YES vs T5/T10 |
| T20 | T21 | `src/gate3/receipt.py` | T21 after T20 | sequentially | **NO — serialize** |
| T20 | T23, T25 | `suite_completeness_errors(..., module_execution=, expected_modules=)` | interface | T20 owns | YES |
| T22 | T23, T24 | `_load_manifest_attempt` | interface | T22 owns CLI+discriminating | YES vs T19 |
| T14–T18 | T25 | their own test modules | must be green before T25 | exclusive new files | **YES — all parallel** |
| T23 | T25 | `scripts/run-gate3-suite.sh` | root-reserved | root only | NO |
| T19 | T20 | `tests/gate3/test_gen3_attack_run.py` (T18 owns) | T19/T20 **read** it | T18 exclusive writer | readers only |
| T8 | T14, T17, T26 | `tests/gate3/test_gen3_matched_authority.py` (T8 owns) | consumers import helpers | T8 exclusive writer | readers only |
| T13 | T15 | `tests/gate3/test_gen3_plan_pinning.py` (T13 owns) | T15 imports helpers | T13 exclusive writer | readers only |

### 3.3 Collision surfaces honoured

`src/gate3/authority.py` (T1→T2→T3), `refinement.py` (T5→T6), `plan.py` (T12→T13),
`receipt.py` (T20→T21), `protocol_fixtures.py` (T4 only), `test_schemas.py` (T5 only),
`scripts/run-gate3-suite.sh` (root only), `schemas/gate3/*.json` (one owner per file).
No two concurrently-active writers own the same path.

### 3.4 Rulings on defects

All defects found are recorded in §4. No defect requires an architecture change.
**No architecture drift**: one shared Gate-3-local admission protocol; domain artifact types stay
distinct; no universal record; no stored authority flag; no sixth evidence class; no new trust root.

## 4. Root rulings made during execution

### Ruling R-P1 — PLAN-EXECUTION RULING: Task 6 / Task 16 `source_frame` T8 test (MANDATORY preflight)

`Ruling: the plan's Task-6 source_frame T8 case is re-shaped into a real executable regression, and
the plan's stated reason for the early return is corrected — approved spec §14 + owner ruling R-6 —
risk if wrong: a source_frame T8 regression would remain non-executable, so the symmetry of the
shared T8 predicate would be asserted only by construction and not by a live test.`

**Plan text inspected.** Task 6 Step 1 (§Phase 2) and Task 16 Step 1 (N21) each guard the
`source_frame` case with `if "validation_results" not in rec: return/skipTest(...)`.
Plan "defects found and fixed inline" item 4 justifies this as *"Task 6's `source_frame` RED case
could not be constructed over reorder bytes … `refine()` refuses `TAIL_NOT_BINDING_ELIGIBLE` for
that shape."*

**Independent verification contradicts the stated reason.**
The plan chose interval `(0, len(pts_ticks))` = `(0, 4)`. Over that 4-frame reorder stream that
interval *is* the stream tail, so `refine()` legitimately refuses it.
But a **non-tail** `source_frame` record over the *same* reorder bytes at interval `(0, 3)` **is
constructible and honest**. Measured at the exact base:

```
--- source_frame (0, 3) tail=False ---
  honest binding        : True
  C2 dts_ticks present  : [0, 40, 80, 120]
--- source_pts  (0, 80) tail=False ---
  honest binding        : True
  C2 dts_ticks present  : [0, 40, 80, 120]
```

So the fixture **can** be built honestly; the plan used the wrong interval.

**Second, decisive finding.** Probing the *current* base behaviour:
`is_binding_eligible(strip_dts(source_frame (0,3)))` is **already `False`** — the `source_frame`
domain's T8 enforcement **already exists** at the base (via `_dts_evidence_ok` inside the
`if domain=="source_frame"` branch of `is_structurally_eligible`, and the
`if record.get("time_domain")=="source_frame"` guard in `_byte_authority_covers`).
Task 6's change is **purely additive to `source_pts`** and **behaviour-preserving for
`source_frame`**. Consequently a `source_frame`-only case can never be a valid RED: it passes both
before and after. Under Global Constraint 25 and §10, presenting it as RED evidence would be false.

**Required outcome (satisfies the owner's §8 mandate):**

1. **Preserve the end-to-end `source_pts` RED** (interval `(0, 80)`): it genuinely fails at the base
   (`is_binding_eligible(strip_dts(source_pts)) is True`) — the `GEN2-BLK-2` defect reproduced. It is
   the dispositive RED.
2. **Replace the early-returning `source_frame` case with a REAL executable `source_frame` authority
   regression** at interval `(0, 3)` that runs the real production authority path and asserts, with
   no early return / skip / xfail / assertion-free branch:
   honest `is_binding_eligible` is `True` → DTS-deleted refuses → requirement-masked refuses →
   contradicting-reorder-facts refuses. Classified **preserved-gain lock, not RED**, and recorded as
   such here so it is not passed off as TDD RED evidence.
3. **Add a shared-predicate symmetry regression** that exercises the exact common T8 admission
   function used by **both** domains: build honest records in `source_pts` **and** `source_frame`
   over the *same* reorder bytes, then assert that deleting the required DTS evidence makes
   `_byte_authority_covers(record, entry)` refuse for **both** domains. At the base this genuinely
   **fails**, and it fails for the intended missing-T8 reason, in the `source_pts` parameter —
   after GREEN it passes. This is the non-vacuous, domain-symmetric T8 authority regression the
   owner's §8 requires.
4. **Fix Task 16 N21** to use interval `(0, 3)` with a real assertion instead of the bare `return`.

Rejected: keeping the early return; converting to `skipTest`; `xfail`; asserting only on a
disconnected helper; inventing an impossible end-to-end fixture. The purpose — proving the shared
production authority predicate enforces T8 symmetrically — is met by (2) + (3).

### Ruling R-P2 — Global: no vacuous tests

`Ruling: every new regression must execute real production behaviour and fail for the intended
reason during RED — approved spec §26/§28 + the owner's §9 mandate — risk if wrong: a claimed RED
could be non-dispositive.`
Applied globally. Concrete consequences recorded: Task 16 N24's `return`-early and N21's `return`-early
are the only two other assertion-free paths in the plan; N21 is fixed by R-P1.4. N24's guard
(`has_b_frames != 0 or not pts_equals_dts`) is a **generator-incapacity** guard on a *no-over-rejection*
control, not a missing-behaviour guard; it is retained but must be recorded, and the in-repo
generator does produce an intra-only stream (verified), so the guard does not fire.

### Ruling R-P4 — PLAN-EXECUTION RULING: Task 2 traversal tests contradict the Task 2 implementation

`Ruling: two plan-supplied Task-2 tests are corrected to match the plan-supplied implementation's
documented behaviour — approved spec §7.3 (bounded traversal, depth bound 2) — risk if wrong: the
bound/indirection behaviour would be asserted by a test that cannot pass, forcing a writer to weaken
the production predicate to obtain GREEN.`

**Defect.** Task 2's `TestTraversal` uses
`resolver=lambda k, r: D("a") if r == "/tmp/a.mp4" else None`, but its `parent`/`kinds` maps start
at `"art1"`/`"map1"`, whose refs the resolver does **not** resolve. Traced against the plan's own
`traverse_origins`:

* `test_single_indirection_is_admitted` starts at `"art1"` → `resolver(MEASUREMENT_ARTIFACT,"art1")`
  is `None` → returns `R_ORIGIN_RESOLUTION_FAILED`, **not** a 2-tuple. Expected `len(out)==2`.
* `test_depth_overflow_is_refused` starts at `"map1"` → resolver returns `None` at depth 0 →
  `R_ORIGIN_RESOLUTION_FAILED`, **not** `R_ORIGIN_DEPTH_EXCEEDED`.

Neither test can pass against the plan's implementation.

**Corrected tests must preserve the documented behaviour, not relax it:**
1. *single indirection admitted* — one non-terminal intermediate (`measurement_artifact`) whose
   parent is a terminal `named_bytes`, with a resolver that resolves **every** ref: expect a tuple of
   length 2.
2. *depth overflow refused* — a chain of **three** non-terminal intermediates before any terminal
   (`x → y → z → None`, all `measurement_artifact`), resolver resolving every ref: expect
   `R_ORIGIN_DEPTH_EXCEEDED`. (This matches the plan's own Task 14 `test_depth_overflow`, which is
   already internally correct.)
3. *cycle refused* — unchanged and already consistent.
4. *`ORIGIN_DEPTH_BOUND == 2`* — unchanged.

A `source_frame`-style early exit, `skipTest`, or relaxation of `ORIGIN_DEPTH_BOUND` to obtain GREEN
is forbidden.

### Ruling R-P5 — Minor plan interface-text drift (Task 2)

`Ruling: where the plan's "Interfaces produced" prose block and the plan's own test/implementation
disagree on a signature, the test + implementation govern — approved spec §7.3 — risk if wrong: an
interface name mismatch between producer and consumer.`
Task 2's interface block lists `traverse_origins(start_ref, *, kind_of, resolver)` while its test and
implementation use `traverse_origins(start_ref, *, kind_of, resolver, parent_of)`. The
test + implementation form is authoritative; it is also what Task 14 (`test_depth_overflow`) calls.

### Ruling R-P3 — Subagent model policy acknowledgement

`Ruling: this repository's AGENTS.md §21 Luna-Medium child-model policy cannot be satisfiable in this
DeepSeek Harness session, so children are dispatched on the harness's own model and the limitation is
recorded — AGENTS.md §21 (explicitly permits a direct user instruction to override) + the owner's §15
mandate to use fresh subagent contexts — risk if wrong: a child runs on a model other than the
repository default.`
The session exposes no `gpt-5.6-luna` target and approval prompts are disabled. The direct owner
instruction for this epoch mandates Superpowers subagent-driven execution on this harness. The
limitation is recorded and **not** used to justify skipping verification: every child's commit is
independently re-verified by the root.

### Ruling R-P6 — Root integration correction: Task 18 `__main__` guard placement

`Ruling: the mid-file __main__ guard in tests/gate3/test_gen3_attack_run.py is moved to the end of
the module — approved spec §28 + the owner's no-vacuous-tests mandate — risk if wrong: N36-N44 could
be silently skipped under direct script execution.`
Plan Task 18 Step 3 says "append the remaining controls to the same module", which literally placed
Step 1's `if __name__ == "__main__": unittest.main()` guard **mid-file** (line 66), before the
appended N36-N44 classes. Under the canonical `python3 -m unittest tests.gate3.<module>` invocation
all controls were still collected, but executing the module **directly as a script** would have run
`unittest.main()` after N34/N35 and exited, silently skipping eleven-to-nine controls. That is a
latent test-integrity trap of exactly the class the owner forbids. Fixed by the root at integration
(`fix(gate3): R-P6 …`); **no assertion was changed**, and all 11 controls (N34-N44) remain.

### Ruling R-P7 — Ownership-map `admit()` is stale descriptive prose

`Ruling: do NOT invent an admit() function — approved spec §5.4 and the plan's own authoritative
"Type consistency" table (§Plan Self-Review item 3) — risk if wrong: an unspecified public symbol
could become a de-facto second admission surface.`
The File/Interface Ownership Map describes `src/gate3/authority.py` as containing "`admit()`", but
**no task step in the plan specifies it**, and the plan's authoritative type-consistency table lists
exactly `Origin`, `Refusal`, `Admission`, `canonical_json`, `refuse`, `resolve_origin`,
`traverse_origins`, `evidence_digest`, `assert_evidence_digest`, `evidence_projection` and the
`RECORD_KIND_*` constants — `admit()` is not among them. The composition of obligations is realized
by the per-domain admission functions specified in Tasks 8-11. The map line is characterized as
stale descriptive prose and **no** `admit()` was created. Neither producer nor consumer references it.

### Ruling R-P8 — PLAN-EXECUTION RULING: Task 17 N28 first assertion is a near-always-passing guard

`Ruling: Task 17's TestN28 "assertIn(rep.status, ('PASS','BLOCKED'))" is replaced by the specific
expected status — approved spec §13.2 (the consumed set is closed and enumerated; a duplicated
reference cannot be enumerated twice) + Global Constraint 7 (fail closed) + the owner's §9 mandate
against always-passing guards — risk if wrong: a laundering control would read as satisfied without
exercising its behaviour.`

Plan Task 17 (`tests/gate3/test_gen3_attack_qc.py`,
`TestN28DuplicateReferenceWithDifferentEvidence`) writes:

```python
rep = _qc(["ref_x", "ref_x"], {"ref_x": _genuine("ref_x")})
self.assertIn(rep.status, ("PASS", "BLOCKED"))
```

`QCReport.status` returns one of `DRAFT`/`REVISE`/`BLOCKED`/`PASS`; `DRAFT` is excluded (checks are
present) and `REVISE` is excluded (all checks are PASS), so the assertion is satisfied by **both** of
the only two reachable outcomes. It cannot distinguish correct from incorrect behaviour — an
always-passing guard of exactly the class the owner forbids.

The T11 implementation makes the behaviour determinate: the per-item loop tracks `admitted_evidence`
and returns `"BLOCKED"` when an evidence identity repeats, so a duplicated reference is refused. The
correction is therefore:

```python
rep = _qc(["ref_x", "ref_x"], {"ref_x": _genuine("ref_x")})
self.assertEqual(rep.status, "BLOCKED",
                 "a duplicated support reference must not be enumerable twice (FR-14 closed set)")
```

The second half of N28 (`rep2`) is already specific and is unchanged. This correction is applied at
the root only once T8/T10/T11 have landed and the behaviour can be **executed and observed**; it is
never applied speculatively. Tracked as pending root correction **RC-1**.

### Ruling R-P10 — PLAN-EXECUTION RULING: Task 20 write set extended by one frozen caller

`Ruling: Task 20's write set additionally includes tests/gate3/test_gen2_r3_receipt_run_integrity.py
— approved plan Task 20 Step 5 (which explicitly authorizes re-shaping frozen assertions that
expected a pass without records: "the pre-remediation expectation was the admitted MAJOR-A2
residual") — risk if wrong: the fail-closed signature change would leave a frozen caller red and
tempt a subsequent writer to weaken the new obligation to make it pass.`

Enumerated callers of `suite_completeness_errors` at the integration base `0f25c25`:
`src/gate3/receipt.py` (T20's own file), `tests/gate3/test_gen3_attack_run.py` (T18's corpus — already
asserts errors are truthy, so the fail-closed default does not break it), and
`tests/gate3/test_gen2_r3_receipt_run_integrity.py` (**not** in the plan's ownership map, and the only
caller whose pre-remediation expectation is "a pass without records").

That third file is assigned to Task 20 by this ruling. Re-shaping there must **preserve every
assertion that is still authority-correct** and convert the pre-remediation expectation into an
explicit, documented negative control. Deleting, weakening, `skip`ping, or marking it
`expectedFailure` is forbidden.

### Ruling R-P13 — PLAN-EXECUTION RULING: Task 10's `mandatory_checks_passed` call is unsatisfiable

`Ruling: Task 10's assertion "mandatory_checks_passed({"attestation": self.att}) is True" is replaced
by the same property asserted against a REAL run_verification report — approved spec §12/FR-06 +
Global Constraint 21 (tests are below governing authority; a control that encoded
under-specification is re-shaped, never deleted or weakened) — risk if wrong: a writer would be
pushed to relax a frozen fail-closed control to obtain GREEN.`

Plan Task 10 Step 1 (line ~2340) asserts
`ok, fails = mandatory_checks_passed({"attestation": self.att}); self.assertTrue(ok, fails)`.
`mandatory_checks_passed` fail-closes on `report["checks"]`, and the frozen FR-06 control
`test_fr06_bare_forged_report_without_attestation_fails_closed` **forbids** relaxing that. The call
is therefore structurally unsatisfiable, and Task 10 Step 3 does not authorize touching
`mandatory_checks_passed`.

**Independently reproduced by the root** against the lane's integrated code:

```
plan literal mandatory_checks_passed({"attestation":att}) -> (False, ['checks: MISSING'])
real report                                              -> True
```

The lane's re-shape asserts `mandatory_checks_passed(run_verification(...))` on the **real report**,
which is **strictly stronger** than the plan's literal call: it exercises the full mandatory
self-check (including `observation_identity_errors`) rather than a truncated dict. Approved. Nothing
was deleted, weakened, `skip`ped, or `expectedFailure`-marked, and no production change was made for
this defect.

### Ruling R-P11 — AUTHORIZED write-set extension: Task 20 honest-chain positive controls

`Ruling: Task 20's write set additionally includes tests/gate3/test_receipt.py and
tests/gate3/test_fx01_receipt_binding.py (and conditionally tests/gate3/test_gen2_r7_integration_seams.py)
— approved plan Task 20 Step 5 ("Every existing suite_completeness_errors caller must be updated to
pass module_execution= … Re-shape any frozen assertion that expected a pass without records") — risk
if wrong: honest-chain positive controls would be left red and a later writer could be tempted to
relax the new fail-closed obligation.`

Under the new fail-closed `suite_completeness_errors` default, `build_receipt` requires a persisted
per-module collection. The two honest-chain **positive** controls must therefore construct a real
`build_module_execution_records(...)` collection and pass `module_execution_path=` plus
`expected_modules`, **preserving every existing assertion**. Re-shaping is by re-authoring the
fixture through the authoritative producer path, never by weakening the obligation.
For `test_gen2_r7_integration_seams.py` the existing `expectedFailure` markers (the baseline
`expected failures=2`) must remain **exactly** as they are.
**Not authorized:** `tests/gate3/test_fr15_full_chain.py` — root-reserved Task 25.

### Ruling R-P12 — T18's RED state is by design; the N44 miss was a genuine unassigned defect

`Ruling: T18's corpus being red at integration is correct per the plan ("expected to fail during the
implementation window … must be green before Task 25 completes"); its module_execution_errors
ImportError is reconciled by re-export (R-P9), and the N44 identity repair in receipt.py is
authorized as an in-file, spec-§19 obligation — approved plan Phase 4 + spec §19 — risk if wrong: a
genuine identity defect could be mistaken for a scheduling artifact and left open.`

The 6 `ImportError: cannot import name 'module_execution_errors' from 'gate3.receipt'` failures are
by design (Tasks 14-18 are RED-by-construction corpora). The re-export from `gate3.receipt` (ruled
R-P9 before lane T20 began) keeps T18's plan-supplied corpus byte-exact.

The `test_n44_idempotency_key_is_not_a_candidate_revision` miss is **different**: a label used as a
candidate revision was admitted, which is a real §19 typed-identity defect with no explicit task
assignment. Its repair is authorized because `manifest_identity_errors` lives in
`src/gate3/receipt.py`, lane T20's exclusive file. The repair was required to prove four things
(N43 green, N44 green, the honest path still `[]`, and that a genuine revision-SHA label is not
refused merely for equalling the idempotency key); **a string-shape heuristic may not be shipped as
authority** — if the four cannot hold structurally, the lane must stop and report.

### Ruling R-P9 — PLAN-EXECUTION RULING: `module_execution_errors` is re-exported from `gate3.receipt`

`Ruling: Task 20 adds a module-scope re-export of derive_module_totals/module_execution_errors in
src/gate3/receipt.py rather than editing Task 18's plan-supplied corpus imports — approved plan
Task 19 interface placement + Task 18 Step 1/Step 3 corpus text — risk if wrong: a permanent
regression corpus would be edited to fit an interface placement detail.`

Task 19 places `module_execution_errors`/`derive_module_totals` in `src/gate3/runmanifest.py`, while
Task 18's corpus does `from gate3.receipt import module_execution_errors`. `suite_completeness_errors`
(in `receipt.py`) must import both anyway as part of Task 20, so a module-scope re-export is the
minimal, additive reconciliation that keeps the plan's corpus **byte-exact**. No test edit is made
for this reason, and no second implementation of either function exists.

### Ruling R-P14 — Conditional write-set extension for Task 6 frozen T8 controls

`Ruling: Task 6 may re-shape tests/gate3/test_gen2_r1_source_temporal_authority.py (or
test_fr02_presentation_ordinal.py) if and only if a frozen assertion there encoded the
domain-limited T8 reading and genuinely fails under owner ruling R-6 — approved spec §14 + owner
ruling R-6 + Global Constraint 21 — risk if wrong: a frozen control could stay red and pressure a
writer to weaken the both-domain obligation.`

The re-shape must **GAIN** an assertion: invert the domain-limited expectation to assert the
stream-conditioned both-domain refusal **while keeping the original honesty assertion**
(`assertTrue(is_binding_eligible(honest))`). If neither file fails, neither may be edited. Deleting,
weakening, `skip`ping, or `expectedFailure`-marking is forbidden.

### Ruling R-P15 — Task 8 `_resolve` origin-resolver hardening (APPROVED deviation)

`Ruling: origin_resolver must be a real Mapping, checked with isinstance, and the protocol must never
invoke a method on a caller-supplied object — Global Constraint 6 + spec §7.1 — risk if wrong: a
caller object exposing .get could execute arbitrary code inside the admission path.`
The plan's `_resolve` used `hasattr(origin_resolver,"get")` and then **called** `.get()`. Lane T8
proved with a spy that this invokes a caller-supplied method, contradicting the plan's own stated
intent ("a plain mapping … so no caller object method is ever invoked"). Changed to
`isinstance(origin_resolver, collections.abc.Mapping)`. Identical behaviour for dict inputs and
`MappingProxyType`; arbitrary `.get`-exposing objects now fail closed **uninvoked**. This is a
hardening, not a weakening. Approved.

### Ruling R-P16 — Task 12's two plan-text defects (APPROVED in-lane corrections)

`Ruling: (A) the Task-12 Step-1 fixture is re-authored through the authoritative named-byte producer
and (B) the new structural property tests Mapping, not dict — approved plan Step 1/Step 3 +
Global Constraint 21 + the FX-2 binding split — risk if wrong: the Task-12 RED would be unreachable
and the new property would be vacuous.`

**(A)** The plan's Step-1 `plan()` pinned `{"r": {"refinement_id": "r"}}`, a **declaration-only**
refinement. After the FX-2 binding split that is not authoritatively binding-eligible, so all 8 tests
error **at construction** with
`ValueError: not an authoritatively binding-eligible gate3 refinement (FR-01 byte-bound evidence required)`
— the plan's predicted `AttributeError` was unreachable. Re-authored with the same named-byte fixture
pattern the plan itself documents for FR-11/FX-6; after that the RED reproduced the plan's prediction
exactly (3× `AttributeError` on the new property + 2× B55 `AssertionError`).
**(B)** The plan's `export_plan_structurally_valid` body tests `isinstance(self.pinned_refinements, dict)`,
but `__post_init__` freezes mappings to `MappingProxyType`, making the property **vacuously False**
and contradicting the plan's own assertions. Changed to `isinstance(..., Mapping)`.
Every assertion preserved; nothing deleted, weakened, skipped or `expectedFailure`-marked.

### Ruling R-P17 — Task 20's unratified write-set extension (RATIFIED with process note)

`Ruling: the R-P13 re-shape already applied and committed by lane T20 is RATIFIED, and the lane's
transparency plus revert instructions are recorded — Global Constraint 21 + plan Task 20 Step 5 —
risk if wrong: six honest positive controls would have been left red and a later writer could have
been tempted to relax the new obligation.`
Process deviation recorded: lane T20 applied the R-P13 extension **before** the root's authorization
arrived, then disclosed it explicitly with exact revert instructions. Root verification confirms:
the change is the identical mechanical R-P10/R-P11 treatment (persist a real
`build_module_execution_records` collection + pass `module_execution_path=` + `expected_modules`),
every pre-existing assertion is preserved, and the strongest attack controls still refuse.
In `test_fx_fr07_manifest_completeness.py` the manifest-binding assertion is **preserved positively**
and the honest `EXPECTED_TOTAL_TESTS` bound was changed from a hard-coded `12` to the suite's real
executed-module count so the honest chain is internally consistent with its own derived records; its
attacks still refuse. Ratified.

### Ruling R-P18 — PLAN-EXECUTION RULING: mapping digest admission narrowed to re-derivable identities

`Ruling: the mapping artifact's declared digest is admitted only when it equals the recomputed
evidence identity or sha256(mapping_id); the "legacy opaque label" substring branch is REJECTED —
spec §11.1 + §15.2 + §15.6 (spec wins over the plan and over tests) + Global Constraint 21 — risk if
wrong: a caller-authored string merely CONTAINING the mapping_id would satisfy an authority
predicate.`
Lane T9 implemented Task 9 and disclosed that the plan's clause
`mapping_evidence_digest(record) == record["digest"]` is **unimplementable against the plan's own
fixtures**, and resolved it by accepting three forms — the third being `mapping_id in declared`, a
**substring test**. Root review rejects that branch.

Root-verified facts:
* `src/gate3/render_adapter.py:265` builds a `MappingArtifact` whose `digest` is the **rendered-output
  byte digest**, so a strict "digest == evidence digest only" rule would break frozen production
  semantics and would require editing a file the plan freezes.
* The render chain's mapping is **never** passed to `determine_relations`/`_mapping_proof` (verified by
  grep over `tests/` and `src/`), so narrowing cannot break the production chain.
* Only **three test-fixture builders** declare opaque `digest-<mapping_id>` labels:
  `tests/gate3/test_fr12_match_comparability.py` (`validated_mapping`, `unvalidated_mapping`) and
  `tests/gate3/test_gen2_r5_relation_mapping_authority.py`.

Therefore the forced, reversible resolution is two re-derivable forms only, and the three fixture
builders are re-shaped to a re-derivable identity. Dispatched as lane **T9b**, together with required
permanent negative regressions (substring label → REFUSE; 64-hex neither form → REFUSE; both accepted
forms → ADMIT; status contradiction → REFUSE; recomputed `unverified` → still REFUSE), the last
proving spec §11.2 that T10 is not replaced.
**Architectural observation recorded for certification (NOT silently reinterpreted):** spec §11.1
asserts the artifact's existing `digest` field *is* its `evidence_digest` ("one digest, not two"),
which is inconsistent with the frozen production `MappingArtifact.digest` semantics. Form (2) admits
an artifact without binding its transform evidence; this is mitigated because `_mapping_proof`
independently recomputes T10 status from the record's own transform evidence and always **emits the
recomputed evidence digest** (§11.3). Certifier A must adjudicate this explicitly.

### Ruling R-P19 — AUTHORIZED re-shape sweep for three frozen controls (lane T-RS)

`Ruling: three frozen controls that assert retired authority semantics are re-shaped under Global
Constraint 21 — risk if wrong: the suite would remain red on assertions that contradict the approved
architecture, pressuring a later writer to weaken it.`
| File | Control | Retired semantics |
| --- | --- | --- |
| `test_gen2_r2_evidence_qc_identity.py` | `test_honest_matched_support_still_passes` | R-9 relabel-only MATCHED (`GEN2-BLK-1`) |
| `test_fx05_policy_decision_authority.py` | `test_ref_resolving_to_pinned_real_authority_decision_is_export_eligible` | `B55` `export_eligible` |
| `test_fx02_authoritative_binding.py` | `test_structural_surface_remains_available_but_never_authorizes` | domain-limited T8 (owner ruling R-6) |

The third was discovered by the **root** during full-suite assessment and was reported by no lane: it
sits in a file no lane ran, and its `forged_record` omits the reorder facts, which the pre-T6
`source_frame`-only reading tolerated. Under R-6 the forgery is no longer shape-complete, so the
control encoded the superseded reading. Re-shape must preserve **both** its assertions (structural
reachability AND never-authority) by making the forgery genuinely shape-complete under the both-domain
rule. Every other control in that module must keep its original intent.

### Ruling R-P20 — Task 11 write-set extension: re-ground the QC fixtures on real bytes

`Ruling: Task 11 additionally owns tests/gate3/test_gen3_attack_qc.py and (limited to ONE control)
tests/gate3/test_gen3_attack_origins.py, so the shared QC fixture infrastructure is verifier-produced
over real named bytes — the owner's §9 no-vacuous-tests mandate + Global Constraint 21 — risk if
wrong: N27-N33 and N1 would assert "BLOCKED" for an unrelated reason and prove nothing.`
Root-verified finding: `tests/gate3/test_gen3_matched_authority.py::attestation()` names
`"/tmp/a.mp4"` with `named_input_digest = "a"*64`. That file does not exist, so
`gate3.evidence.is_verifier_produced` → `_named_inputs_digest_ok` returns `False`, so
`QCReport.status` returns `"BLOCKED"` **at the verifier-produced guard for every input**. Consequences:
the plan's Task-11 positive control (`test_status_is_derived_not_persisted`, expecting `"PASS"`)
cannot pass; and every N27-N33 control plus N1's QC control is **over-determined** — BLOCKED for the
wrong reason, never reaching the laundering/coercion/identity logic it claims to exercise. Task 11 must
build a real fixture (real reorder bytes; digest = sha256 of those bytes; verifier-produced attestation;
`_named_bytes_stream_index` can re-measure it) so the PASS control is genuine and each N-control fails
for its **intended** reason, adding a specific reason assertion wherever the reason is deterministic.

### Ruling R-P21 — Task 11's two disclosed `qc.py` additions (APPROVED — both are hardenings)

`Ruling: the consuming seam must enforce observed_evidence_ref and must RECOMPUTE the consumed
item's evidence identity rather than trust a declared 64-hex value — spec §13.2 item 3 + §15.5/§15.6
("the producer is therefore never trusted for this value — it is a check, not an assertion") —
risk if wrong: two of the Task-11 controls would be vacuous and the per-evidence dedupe set would be
defeatable by declaring a bogus evidence_digest.`

Lane T11 disclosed two additions inside `src/gate3/qc.py` beyond the plan's literal helper body,
same helper name/signature, no new reason token, no schema change, no new dependency:

1. **`observed_evidence_ref` consumption.** Spec §13.2 item 3 requires the consumed item's evidence to
   be observed, not merely its subject key. Without it, control **N30** (observation names no evidence)
   was vacuous — proved in the lane's RED.
2. **Recompute-over-declaration for evidence identity.** Spec §15.5 makes the declared digest a
   *check*, not an assertion. Without it the task's own hard constraint ("`admitted_evidence` must
   refuse a repeated evidence identity") is defeatable by declaring a bogus `evidence_digest` — also
   proved in the lane's RED.

Both are hardenings consistent with the spec and with the brief's hard constraints. Approved.
**Interaction recorded:** addition (2) is what surfaced Problem B in the `T-FX` ruling (see R-P22) —
the `gen2_r2` genuine-MATCHED fixture inherits a *refinement* evidence identity, which the
recomputation correctly refuses. That is the fixture's defect, not the predicate's.

### Ruling R-P22 — RATIFIED out-of-mandate fixture delta; remaining fixture drift assigned to T-FX

`Ruling: lane T13's disclosure is ratified (its 3 extra fixture files are assertion-preserving and
required by plan Task 13 Step 5), and every remaining fixture-drift site is assigned to a single
bounded final lane (T-FX) — plan Task 13 Step 5 + Global Constraint 21 — risk if wrong: 27
integration errors would remain and pressure a later writer to relax the §16 pin obligation.`

**Ratified.** `88083e9` touched `test_gen3_export_authority.py` (T12's), `test_plan.py` and
`test_schemas.py` (T5's per plan line ~5185), adding a 1-5 line **assertion-preserving**
`pinned_evidence_digests=` declaration each. Root verification: the diff adds only fixture pins; the
assertion counts are **unchanged or increased** (`test_fr10` 92→92, `test_fr11` 49→50,
`test_gen3_export_authority` 14→14, `test_m3_end_to_end` 1→1, `test_plan` 2→3, `test_schemas`
40→40); no `skipTest`/`expectedFailure`/`xfail` appears in any changed file. Plan Task 13 Step 5
mandates exactly this for "any frozen plan-chain fixture". Ratified with a process note: the lane
disclosed it explicitly and in an isolated, revertible commit.

**Root full-suite assessment at `9cba230`** (first full discovery since the 667-test baseline):
`Ran 847 tests ... FAILED (failures=1, errors=27, skipped=1, expected failures=2)`. Root diagnosis:
**every** remaining problem is fixture drift caused by two *correct* production changes — Task 13's
mandatory `(refinement_id, evidence_digest)` pin (26 errors:
`ValueError: an authority-pinned refinement requires a pinned evidence_digest`) and Task 11's
recompute-over-declaration (1 failure: the `gen2_r2` genuine-MATCHED fixture inherits the
*refinement's* evidence identity). No production defect. Assigned to lane **T-FX** with an explicit
per-file table; `test_fr15_full_chain.py` remains root-reserved for Task 25.

### Ruling R-P23 — PLAN-EXECUTION RULING: Task 25 chain fixture used a non-matching pin key

`Ruling: the full-chain fixture's plan pin key is the record's own authoritative refinement_id —
plan Task 25 Step 1 + spec §16 + the producer's own output — risk if wrong: the chain test could not
construct its plan, and "fixing" it by weakening plan.py:74 would remove the §16 cross-link.`

Plan Task 25 Step 1 writes `pinned_refinements={"r": rec}` / `pinned_decision_ref="r"` with the
literal key `"r"`, while `rec` is produced by `refine` and therefore carries
`refinement_id = "ref_<hash>"`. `EditPlanRevision.__post_init__` (`plan.py:74`) requires
`refinement_key == refinement["refinement_id"]`, so the plan's literal key contradicts the plan's own
producer-derived fixture (`ValueError: refinement key must equal refinement_id`). Corrected to
`rid = rec["refinement_id"]` used consistently as the pin key, the decision key and
`policy_decision_ref`. No production change.

### Ruling R-P24 — PLAN-EXECUTION RULING: Task 26 hard-coded a sibling fixture's identity literal

`Ruling: the historical-compat readability control asserts the round-trip property (the structural id
survives) rather than a hard-coded literal owned by another task's fixture — Global Constraint 21 +
spec §24 — risk if wrong: the control would couple to a value another task may legitimately re-author.`

Plan Task 26 Step 1 asserts `rec["refinement_id"] == "ref_constant"`. The pinned `binding_ref()`
fixture was legitimately re-authored by Task 13 Step 5 to a producer-derived, binding-eligible
identity (`"r"`, because the pinned `decision()` has `decided_on_refinement == "r"`) so that the §16
pair could be declared. The control is re-shaped to capture the structural id before removing the
evidence identity and assert it survives — which is exactly the readability property the control is
named for — instead of hard-coding `"ref_constant"`.

### Ruling R-P25 — AUTHORIZED: three shipped-CLI placeholder controls re-shaped to positive form

`Ruling: the three T20-authored placeholder controls asserting "the CLI does not consume the
collection yet" are re-shaped to their positive form now that Task 22 closes MAJOR-A1 — plan Task 22
+ Global Constraint 21 — risk if wrong: the suite would keep asserting a wiring gap that no longer
exists.`
Authorized paths: `test_gen2_r3_receipt_run_integrity.py`
(`test_honest_chain_through_shipped_entry_point_is_refused_pending_cli_wiring`),
`test_fx_fr07_manifest_completeness.py`
(`test_entry_point_consumes_the_persisted_run_manifest_by_default`), and
`test_gen2_r7_integration_seams.py` (`test_demo1_shipped_cli_reaches_a_positively_claimable_receipt`).
Each must assert the POSITIVE outcome (`rc==0`, `m3_would_be_claimable is True`,
`m3_blocked_by is None`, `evidence_errors == []`), keep every other assertion verbatim, be RENAMED off
a refused/pending name, and — critically — **retain or add a live fail-closed negative** proving the
CLI refuses when the collection/manifest is absent, ill-typed or foreign-attempt. No deletion,
weakening, `skip` or `expectedFailure`.

## 10. Task 23 (root-reserved) — runner persists the collection

**RED (verbatim).** `/tmp/gen3_runner_red.sh` at base `dc1b1b5`:
`RED: docs/gate3/evidence/module-execution-records.json absent -- runner persists no per-module execution evidence`, exit=1.
**Defect statement.** The manifest's `tool_runtime_observations` counts were computed from
`len(executed)` inside the same process that ran the suite — a self-report with no per-module
persisted record (`grep -n "modules_executed\|tests_passed" scripts/run-gate3-suite.sh`).
**GREEN.** Runner exit `0`; `modules_executed=94 == modules_expected=94`; `modules_passed=94`;
`failures=[]`; collection `evidence_digest` recomputes; collection `attempt_id` == manifest
`attempt_id`; `module-execution-records.json` present in `output_artifact_digests`;
`/tmp/gen3_runner_red.sh` now prints `GREEN: collection attempt-bound, inventoried, and populated`
(exit 0).
Committed as `d110cda` (scripts only). `docs/gate3/**` remains **untracked runtime output**,
snapshotted to `/tmp/gate3-authority-evidence-snapshot/` for the freeze and never committed.

**Persisted run identity for that run:** `attempt-20260915T145118Z-58961-6ad411aa68bd7f03`
candidate revision `dc1b1b5d78731ab3778b5ac334d39fdd5af96321`.

### Runner durable artifact digests at `dc1b1b5` (snapshot, NOT committed)

| Artifact | sha256 |
| --- | --- |
| `docs/gate3/run-manifest.json` | `4b1f9e0fc8582bb878228e812ac179397bf4a35a162a532c497c9bd5659e70b1` |
| `docs/gate3/evidence/module-execution-records.json` | `f0c30d792d766fe9eee00fbb6d350163ed4c881ab00dc2a0b3bb3dd4d5432212` |
| `docs/gate3/evidence/lease-evidence.json` | `788a8c006ab6bd8c6e042a9e372d117cb2bc5d13cd3506d586db2f1329295fca` |
| `docs/gate3/evidence/verification-report.json` | `8a48c8e1db881ddb12fac42b278d102119d04389e6430035d028af5b457667cd` |
| `docs/gate3/evidence/container-measurement.json` | `86dd06c502017d826a05ab566bf12f925a1d8b70892d202e29932d5de07fe246` |
| `docs/gate3/evidence/discriminating-vfr-report.json` | `b4aef03ee8198134b14489e02b0f6caf7bd5d30be98061f52e877e29401fe412` |
| `docs/gate3/evidence/receipt.json` | `ef8df831b439438eb3998315f40dc387f41a28786c04c05dc29c447c153ae13a` |
| `docs/gate3/evidence/staging-set.json` | `3c5203d2ff14a2608b90960121ba39f384b3cf79449cbfb8d790a8001f5202a9` |
| `docs/gate3/implementation-receipt.md` | `3a268821989fa93b9a0ac4f7a768dbb65038d8f9303cfebdebb4addf3860a306` |

**Note (pre-T22 CLI).** With the CLI at `d110cda` the shipped receipt still reports
`m3_would_be_claimable: False` / `blocked_by: SUITE_COMPLETENESS_NOT_DERIVED`, exactly as lane T20
predicted (`make-gate3-receipt.py` did not yet pass `module_execution_path`). Task 22 closes this.

### Ruling R-P26 — ROOT RULING: the manifest's binding inventory must exclude downstream-derived artifacts

`Ruling: the runner binds in the manifest's output_artifact_digests only artifacts whose bytes are
fixed at manifest time (source/test/schema/scripts surfaces plus the runner-owned durable
lease-evidence.json and module-execution-records.json); the receipt-chain artifacts remain recorded,
with digests, in staging-set.json — approved spec FR-08 + FR-07 + the receipt's own
recompute-every-declared-digest discipline — risk if wrong: the shipped receipt CLI stays
unreachable and a later writer might be tempted to relax the inventory check to make it pass.`

**Defect (root-discovered, pre-existing but masked).** The runner unioned the whole
`staging` set into the manifest's binding digest inventory — including
`verification-report.json`, `container-measurement.json`, `discriminating-vfr-report.json`,
`receipt.json` and `implementation-receipt.md`. The shipped receipt CLI **consumes** that manifest and
then **re-derives** those same artifacts before `build_receipt` revalidates the inventory, so the
declared digests can never match. This is a self-reference cycle, not a digest error: the manifest
cannot honestly bind the digests of artifacts derived from it.

Observed (root, before the fix): `m3_would_be_claimable: False`,
`blocked_by: CANDIDATE_IDENTITY_UNBOUND`,
`evidence_errors: ['RUN_MANIFEST_INVENTORY_INCONSISTENT:DIGEST_MISMATCH']`, with exactly those four
artifacts mismatching. It was masked before this epoch because MAJOR-A1 (`receipt-attempt`
hard-coding) already blocked claimability at an earlier gate.

**Fix (runner only; `src/gate3/runmanifest.py` untouched).** The manifest's inventory is the union of
`load_bearing_digests(ROOT)` — which covers `src/gate3`, `tests/gate3`, `schemas/gate3`, `scripts` and
already excludes `docs/gate3` entirely — plus the **runner-owned** durable artifacts
(`COLLECTION_REL_PATH`, `docs/gate3/evidence/lease-evidence.json`). `staging_candidates` is
unchanged, so `staging-set.json` still records every durable artifact with its digest, and
`fresh_process_readback` still proves they exist. **No check was relaxed:** the receipt still
recomputes every digest the manifest declares.

**After the fix (plan Step 6 / positive control P16):** counterexample-free end-to-end:
runner exit `0`, `modules_executed=95 == modules_passed=95`, `failures=[]`; then
`make-gate3-receipt.py --candidate-sha <HEAD> --passed 95` → exit `0`,
`m3_would_be_claimable: True`, `m3_blocked_by: None`, `evidence_errors: []`.

**Flagged for certifier C (integration/completeness):** the manifest inventory is deliberately not a
superset of every file under `docs/gate3/evidence/`; the downstream-derived receipt-chain artifacts
are covered by `staging-set.json` instead. This is an intentional ordering boundary, asserted here so
it is not read as an unexplained completeness gap.

## 11. Sealed A/B/C certification and root adjudication

**Frozen SHA certified:** `d36765212ecb34e0aa7565998b47969a2253d67e` (three fresh sealed contexts, one
docs-only memo commit each, none an implementation writer/reviewer, all three at the same SHA).

| Certifier | Memo commit | Memo blob verified | Verdict |
| --- | --- | --- | --- |
| A AUTHORITY / SPEC | `fde6325` | `ab83f384ea48…` = preserved | `BLOCKERS` |
| B ADVERSARIAL FALSE-GREEN | `628eb84` | `550ec1f6bb80…` = preserved (attack corpus pre-registered) | `BLOCKERS` |
| C INTEGRATION / COMPLETENESS | `b9b901c` | `50a706c9b8e4…` = preserved | `BLOCKERS` |

**Root adjudication: `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED`** — see
`docs/agent-runs/run-20260915-gate3-authority-protocol-v1/certification/ROOT_ADJUDICATION.md`.

Substantiated **load-bearing** blockers, all independently reproduced by the root from the frozen SHA:

* **A-B1 = B-1 (decisive, same authority class).** `src/gate3/evidence.py:155-158` reads a MATCHED
  record's `_origin_resolver` / `_admitted_mapping_digests` **from the record itself**, contradicting
  design spec **§7.1** ("`resolved_digest` is computed by the consumer during resolution, **never read
  from the record**"). Root reproduction against the real verifier-produced fixture: the exact
  `GEN2-BLK-1` nine-scalar fabrication, with the record supplying its own resolver pointing at
  `/nonexistent/*.mp4` subject origins that are never re-measured →
  `admitted == True`, `may_consume_for_pass == True`, **`QCReport.status == 'PASS'`**. This is the
  same class the approved architecture was created to close, and the plan itself specifies the
  contradicting design, so it is an **architectural** question — §39 forbids an automatic fix.
* **A-B4.** Plan pin identity is compared but never recomputed (`plan.py:101-108`); a mutated evidence
  with a self-consistent recomputed digest pinned in both places constructs successfully (spec §16.2).
* **A-B2.** Verifier coverage is presence-only (`qc.py:60-86`): the declared `observed_evidence_ref`
  is required to be a 64-char string but is **never compared** to the recomputed identity (spec §12.1 G).
* **B-4.** Receipt success trusts the self-declared `outcome` token; `{returncode:1, outcome:"PASS"}`
  is counted as passed with no error (spec §17.2(2)).
* **C-B1.** The `§28` run/receipt permanent negatives are over-determined (`assertTrue(errs)` refusing
  for `MODULE_EXECUTION_EVIDENCE_ABSENT`); root deleted the duplicate-record **and** record-digest
  checks from `runmanifest.py` and the whole corpus stayed green — `Ran 870 tests … OK (expected
  failures=2)`.

Substantiated observations (escalated, not auto-fixed): `B-3`/`A-Q14` mapping `sha256(mapping_id)`
digest form (already flagged in R-P18); `A-B3`/`B-2` historical/absent-`evidence_digest` authority;
`B-5` manifest identity collapse (R-P12 residual, needs a frozen schema change); `B-6`
`determine_relations` `KeyError` totality; `B-7` non-total public protocol APIs.

**No `NOT-SUBSTANTIATED` claims** — every blocker the root attempted was reproduced.

**No production file, test or schema was modified after certification.** The branch holds the frozen
candidate plus docs-only certification evidence. RT-01–RT-04 were not run; no Gate or maturity
promotion was made.

## 5. Task closure matrix

| # | Task | State | Commit | Notes |
| --- | --- | --- | --- | --- |
| 0 | Branch from exact base | DONE | `2e9ed53` | base identity proof |
| 1 | Protocol module core | DONE | `1e78fca` | 12/12 OK |
| 2 | Bounded traversal + cycle refusal | DONE | `c75dfea` | 9/9 OK; R-P4/R-P5 |
| 3 | Evidence identity | DONE | `70a6f2e` | 15/15 OK |
| 4 | Shared protocol fixtures | DONE | `aa9274c` | smoke binding True; helper durability fix |
| 5 | MEASURED/refinement + digest emit | DONE | `83a4b09` | 5/5 OK; schema optional-only |
| 6 | T8 both domains | DONE | `fef4631` | R-6 both domains; R-P1 test design; N20-N26 green |
| 7 | FR-01 preserved-gain lock | DONE | `d7f296f` | FR-01 lock; predicate-substitution proof (1 test flips) |
| 8 | MATCHED authority | DONE | `bfd2929` | R-9 MATCHED; GEN2-BLK-1 closed; MEASURED path proven unchanged |
| 9 | Mapping / FR-12 | DONE | `288da3e` | GEN2-BLK-3 closed; T10 retained; followed by T9b R-P18 narrowing |
| 10 | Verifier evidence observation | DONE | `1c1a196` | observed_evidence_ref; attestation identity; R-P13 plan-defect re-shape |
| 11 | QC / FR-14 admission | DONE | `3465f4e` | FR-14 closed enum + per-item admission; R-P20 fixtures re-grounded |
| 12 | Export authority split | DONE | `16c07c8` | B55 split; neither identifier aliases; not hard-coded False |
| 13 | Plan pinning | DONE | `462e5b9` | §16 pin pair; N13-N19 green; B55 re-shape |
| 14 | RED corpus: origins | DONE | `eea364f` | RED corpus origins |
| 15 | RED corpus: identity | DONE | `30cbe34` | RED corpus identity -> GREEN via T13 |
| 16 | RED corpus: temporal/T8 | DONE | `33c5aa4` | RED corpus temporal/T8 -> GREEN via T6 |
| 17 | RED corpus: QC laundering | DONE | `ef3e782` | RED corpus QC -> GREEN via T11 |
| 18 | RED corpus: run/receipt | DONE | `cb75b48` | RED corpus run/receipt -> GREEN via T19/T20 |
| 19 | Module execution evidence | DONE | `cc996b7` | one collection; aggregates derived; 14/14 OK |
| 20 | Receipt derivation | DONE | `780f19f` | derivation from records; R-P10/R-P11 re-shapes |
| 21 | Receipt CLI surfaces | DONE | `58c1d02` | receipt surfaces module_execution_evidence |
| 22 | CLI + discriminating identity | DONE | `8e90d3a` | CLI consumes the persisted attempt identity; MAJOR-A1 closed; module_execution_path wired; R-P25 re-shapes |
| 23 | Runner persists collection | DONE | `d110cda` | root-reserved: runner persists the collection, aggregates derived; R-P26 inventory ordering fix |
| 24 | Typed identity consolidation | DONE | `41015bf` | typed identity separation locked; shipped-CLI positive path |
| 25 | Full-chain integration | DONE | `dc1b1b5` | root-reserved: fr15 plan-pin re-authoring + B55-style control strengthened; honest full chain |
| 26 | Historical compat + inventory | DONE | `dc1b1b5` | root-reserved: historical compatibility, AGENTS record, inventory + freeze prep |

## 6. Task / commit matrix

**Integration HEAD progression (all after the base `96b1ba4`):** `2e9ed53` (T0) → `e445544` (T14-T18)
→ `2595bfd` (R-P6) → `0f25c25` (T4, T19) → `6fab56f` (T5, T10) → `ea3d342` (T6, T8, T9, T12, T20)
→ `9cba230` (T-RS, T9b, T7, T11, T13) → `673b028` (T-FX) → `dc1b1b5` (T22/T24 + T23 + T25/T26)
→ **`d367652` = `GEN3_CANDIDATE_SHA`** → `1883510`/`9cde643` (docs-only freeze + certification evidence).


| Task | Lane commit(s) | Integration | Changed paths |
| --- | --- | --- | --- |
| T0 | `2e9ed53` | ff | `docs/agent-runs/…/ledger.md` |
| T1 | `1e78fca` | ff via lane T1-T3 | `src/gate3/authority.py`, `tests/gate3/test_authority_protocol.py` |
| T2 | `c75dfea` | ff via lane T1-T3 | `src/gate3/authority.py`, `tests/gate3/test_authority_traversal.py` |
| T3 | `70a6f2e` | ff via lane T1-T3 | `src/gate3/authority.py`, `tests/gate3/test_authority_evidence_identity.py` |
| T14 | `eea364f` | merge `e445544` | `tests/gate3/test_gen3_attack_origins.py` |
| T15 | `30cbe34` | merge `e445544` | `tests/gate3/test_gen3_attack_identity.py` |
| T16 | `33c5aa4` | merge `e445544` | `tests/gate3/test_gen3_attack_temporal.py` (+R-P1, R-P2) |
| T17 | `ef3e782` | merge `e445544` | `tests/gate3/test_gen3_attack_qc.py` |
| T18 | `cb75b48` | merge `e445544` | `tests/gate3/test_gen3_attack_run.py` |
| R-P6 | `2595bfd` | root | `tests/gate3/test_gen3_attack_run.py` (`__main__` moved to end) |
| T4 | `aa9274c` | merge `0f25c25` | `tests/gate3/protocol_fixtures.py` |
| T19 | `cc996b7` | merge `0f25c25` | `src/gate3/runmanifest.py` (+108/-0), `schemas/gate3/module_execution_records.json`, `tests/gate3/test_gen3_run_evidence.py` |

```
integration HEAD : 0f25c25428dd475299c5f7510ccc97ee6f3b206b
```

## 7. RED regression inventory

### The dispositive T8 RED (`GEN2-BLK-2`) — observed live

At integration HEAD `0f25c25`, with Tasks 1-4 and 19 landed and Task 6 **not yet** landed,
`tests/gate3/test_gen3_attack_temporal.py` executes **7 controls, exactly 1 failing**:

```
test_n20_source_pts  ... FAIL   AssertionError: True is not false   <-- GEN2-BLK-2, the defect
test_n21_source_frame ... ok    <-- T8 already enforced in this domain at base
test_n22_requirement_mask ... ok
test_n23_contradicted_reorder_facts ... ok
test_intra_stream_without_dts_still_binds ... ok   <-- N24 guard does NOT fire; assertion live
test_n25_out_of_bounds_source_frame ... ok
test_n26_source_frame_tail_as_duration_ticks ... ok
```

This is the empirical confirmation of **R-P1**: the `source_pts` omission is the real defect and is
genuinely RED; the `source_frame` domain was **already** enforced at the base, so its corrected
control is correctly classified a *preserved-gain lock*, not a RED. Task 6 must make this module
fully green without altering N21's assertion.

### Other corpus RED states at `0f25c25` (by construction; each awaits its producer)

| Module | Blocking producer | RED class |
| --- | --- | --- |
| `test_gen3_attack_origins` | T8 (`matched_support_authority` in `evidence.py`) | ImportError |
| `test_gen3_attack_identity` | T13 (`test_gen3_plan_pinning.py`) | ModuleNotFoundError |
| `test_gen3_attack_qc` | T8 (`test_gen3_matched_authority.py`) | ModuleNotFoundError |
| `test_gen3_attack_run` | T20 (`module_execution_errors` importable from `gate3.receipt`) | ImportError |

### Lane-level RED evidence (verbatim, per task)

| Task | RED observed | GREEN observed |
| --- | --- | --- |
| T1 | `ImportError: cannot import name 'authority' from 'gate3'` | 12/12 OK |
| T2 | `ImportError: cannot import name 'resolve_origin' from 'gate3.authority'` | 9/9 OK |
| T3 | `ImportError: cannot import name 'evidence_digest'` | 15/15 OK |
| T4 | `honest_measured binding: False` (dead `scratch_dir` path) → helper corrected | `binding: True`, `has dts_ticks: True` |
| T14-T18 | see table above | pending producers |
| T19 | `ImportError: cannot import name 'MODULE_OUTCOMES' from 'gate3.runmanifest'` | 14/14 OK |



## 8. Review inventory / findings

_(appended per task)_

## 9. Current frontier

```
integration HEAD : 2595bfd4a70682794494658993d0b607847fd51e
                   (T0 ledger, lane T1-T3 ff-merged, lane T14-T18 merged, R-P6 root fix)
frontier         : T4  ACTIVE_WRITE (lane T4, tests/gate3/protocol_fixtures.py)
                   T19 ACTIVE_WRITE (lane T19, src/gate3/runmanifest.py + schema)
                   T5,T6,T7,T8,T9,T10,T11,T12,T13,T20-T26 PLANNED (gated on T4 / T19)
running children : T4, T19
pending reviews  : T1-T3 (A: substrate, B: bound/cycle defeats), T14-T18 (C: corpus integrity), T4 (A), T19 (A+B)
verification     : not started
certification    : not started
```

### Lane/branch/worktree registry

| Lane | Branch | Worktree | Base | Tip | Disposition |
| --- | --- | --- | --- | --- | --- |
| T1-T3 | `authority-lane/T1-T3` | `…-lanes/T1-T3` | `2e9ed53` | `78695b7` | INTEGRATED (ff) |
| T14-T18 | `authority-lane/T14-T18` | `…-lanes/T14-T18` | `2e9ed53` | `594de80` | INTEGRATED (merge) |
| T4 | `authority-lane/T4` | `…-lanes/T4` | `2595bfd` | — | ACTIVE |
| T19 | `authority-lane/T19` | `…-lanes/T19` | `2595bfd` | — | ACTIVE |
