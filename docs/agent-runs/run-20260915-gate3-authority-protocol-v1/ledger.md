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

## 5. Task closure matrix

| # | Task | State | Commit | Notes |
| --- | --- | --- | --- | --- |
| 0 | Branch from exact base | DONE | (this commit) | base verified, payload diff empty, contract blob unchanged |
| 1 | Protocol module core | PLANNED | — | |
| 2 | Bounded traversal + cycle refusal | PLANNED | — | |
| 3 | Evidence identity | PLANNED | — | |
| 4 | Shared protocol fixtures | PLANNED | — | |
| 5 | MEASURED/refinement + digest emit | PLANNED | — | |
| 6 | T8 both domains | PLANNED | — | R-P1 applies |
| 7 | FR-01 preserved-gain lock | PLANNED | — | |
| 8 | MATCHED authority | PLANNED | — | |
| 9 | Mapping / FR-12 | PLANNED | — | |
| 10 | Verifier evidence observation | PLANNED | — | |
| 11 | QC / FR-14 admission | PLANNED | — | |
| 12 | Export authority split | PLANNED | — | |
| 13 | Plan pinning | PLANNED | — | |
| 14 | RED corpus: origins | PLANNED | — | |
| 15 | RED corpus: identity | PLANNED | — | |
| 16 | RED corpus: temporal/T8 | PLANNED | — | R-P1.4 applies |
| 17 | RED corpus: QC laundering | PLANNED | — | |
| 18 | RED corpus: run/receipt | PLANNED | — | |
| 19 | Module execution evidence | PLANNED | — | |
| 20 | Receipt derivation | PLANNED | — | |
| 21 | Receipt CLI surfaces | PLANNED | — | |
| 22 | CLI + discriminating identity | PLANNED | — | |
| 23 | Runner persists collection | PLANNED | — | root-reserved |
| 24 | Typed identity consolidation | PLANNED | — | |
| 25 | Full-chain integration | PLANNED | — | root-reserved |
| 26 | Historical compat + inventory | PLANNED | — | root-reserved |

## 6. Task / commit matrix

_(appended as tasks land)_

## 7. RED regression inventory

_(appended as tasks land with verbatim RED output)_

## 8. Review inventory / findings

_(appended per task)_

## 9. Current frontier

```
integration HEAD : 96b1ba41f52e34fd4c7b6bdafce895cb4703960a (pre-Task-0 commit)
frontier         : T0 ACTIVE (root) -> then T1..T3 READY_RED (single exclusive authority.py lane)
running children : none
pending reviews  : none
verification     : not started
certification    : not started
```
