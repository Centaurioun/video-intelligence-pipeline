# Run ledger — run-20260913-gate2-wp2

**Gate:** Gate 2 — Reliability / Scale
**Work package:** `G2-WP2` — owner-approved architecture continuation: constrained erratum, owner approval persistence, and the `M2_SCAFFOLDED` → `M3_SYNTHETIC_READY` implementation plan
**Run owner (sole integrator):** DeepSeek Harness Gate-2 root controller
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-gate2`
**Controller branch:** `controller/gate2/portfolio-v1`
**Ledger ownership:** root/controller only

---

## 1. Owner authorization bound by this run

The owner explicitly approved the Gate-2 G2-WP1 architecture-review disposition. The authorization was limited to: applying the constrained design erratum; persisting `AR-1`–`AR-6`; transitioning the approved design through `superpowers:writing-plans`; producing one executable implementation plan for reversible `M2_SCAFFOLDED` → `M3_SYNTHETIC_READY` preparation; and committing/pushing those documentation and planning artifacts after verification.

**It does not authorize implementation.** No production/scaffolding code, tests, schemas, runtime harnesses, fixtures, validators or implementation modules are written in this run except literal code snippets inside the implementation-plan Markdown. The plan is not executed.

## 2. Authority envelope (verified at start of run)

| Item | Value |
| --- | --- |
| `CANONICAL_AUTHORITY_SHA` (`origin/main`) | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` |
| `START_SHA` (controller HEAD) | `eeef024c9bd151697d995d8910ee6b482e7cdb3c` |
| `GATE_EXECUTION_BASE_SHA` | `2d9981c1de62b77df6b095aadbc72439a86356a3` |
| Prior reviewed design blob | `3acc03faafa86b02ca4a977c3abf8e0a85d0bd0d` |
| `SHARED_CONTRACT_BLOB` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| `RESOURCE_POLICY_BLOB` | `7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c` |
| `EXECUTOR_AMENDMENT_BLOB` | `24b7e1cf3f75bae8428b420e01bd620a3c353686` |

Every anchor matched the owner-supplied value exactly. The controller branch had not moved (`local == origin/controller/gate2/portfolio-v1`). Working tree was clean except the pre-existing untracked `.agents/` directory.

No rebase, reset, force-move, or canonical-`main` merge was performed; canonical authority was read with `git show origin/main:<path>`.

## 3. Erratum and approval record

The constrained owner-directed erratum modified **only** the residual defects recorded in the WP1 ledger §8.3.

| ID | Correction | Verified |
| --- | --- | --- |
| `REG-5` | The false completeness claim removed; `N-C3` and `N-C5` now named as not addressed | PASS |
| `PRE-1` | Blanket re-verification claim replaced by the precise statement, pointing at §18.1 | PASS |
| `NIT-1` | Residual `(c-live)` replaced with `live-injection` | PASS |
| `NIT-2` | "validator formatting path" corrected to "validator policy-expiry comparison path" | PASS |

Two bookkeeping pointers (§15/§17 → §21.2/§21.3) and one bracketed historical note in §20.1 were added for coherence. The design states this explicitly in `§21.1`; no scientific or architectural substance was altered.

| Item | Value |
| --- | --- |
| `ERRATUM_COMMIT_SHA` | `a546e65b76a990e6e40d3f67619a8fa2e63bc855` |
| `APPROVED_DESIGN_BLOB_SHA` | `0fee9ae94c1640e665edd98ac11305838fd099ec` |
| Approval | `USER_APPROVED_ARCHITECTURE`, 2026-09-13 |
| Maturity after approval | `M1_CONTRACTED` |
| Pre-deficit ceiling | `M3_SYNTHETIC_READY` |
| Implementation authorization | **NOT GRANTED** |

The design's header states explicitly that `OWNER_ARCHITECTURE_APPROVAL` is **not** `INDEPENDENT_CERTIFICATION_HISTORY` and that the new blob has undergone no additional independent certification generation. The historical certification record in §20 is unchanged.

**Recorded deviation:** the erratum and the Gate-local state update are split across two commits (`a546e65b` design; `907a730c` ledger + `COORDINATOR_STATE.md`) rather than one, because the ledger must record the erratum commit's exact SHA and a commit cannot contain its own identity. This is a concrete reason of the kind the governing instruction permits.

## 4. Run accounting clarification (recorded per owner instruction)

The `G2-WP1` run used **14** Harness child invocations: **13 substantive** discovery/certification lanes (5 discovery + 3 + 3 + 2 certification generations), plus **1 separate capability-probe child** that produced no design content. Historical lane memos were **not** rewritten.

## 5. `G2-WP2` plan identity and review

| Item | Value |
| --- | --- |
| Plan path | `docs/superpowers/plans/2026-09-13-gate2-m2-m3-synthetic-reliability-scaffolding.md` |
| Plan blob **under review** (first revision, before corrections) | `477463ebdd8418b5356412cb7dc4f0386712db1e` |
| Review base SHA | `907a730cb924f4992cc8624565e212f892be3594` |
| `PLAN_COMMIT_SHA` | `c576cb688ed2ad97c8e29acfceaff1a52fc9b53a` |
| `DELIVERED_PLAN_BLOB_SHA` | `a4a8e3300a20412397b378b79cbdc613a3cce76b` |
| Plan size | 4,795 lines (first revision: 3,617) |

**Read this before trusting the review verdicts.** The reviewers certified the **first** revision
(`477463eb…`). The delivered revision (`a4a8e330…`) is that revision plus the corrections listed in
§5.1 and §5.2, so the delivered blob has **not** been independently re-reviewed — the reviewers'
verdicts apply to the pre-correction blob, and the controller's own execution verification
(§5.2: 182 tests passing, verifier exit 0) is what covers the corrected code.

Bounded plan review used **two** read-only lanes — `PLAN-COVERAGE` and `PLAN-YAGNI` — deliberately not a 13-lane certification exercise. Each started from the same review base SHA and wrote only its own memo.

| Lane | Identity | Verdict on plan blob `477463eb…` | Disposition |
| --- | --- | --- | --- |
| PLAN-COVERAGE | `11f58b6a-9fb4-48dd-b7f8-ac0a1b012a7f` | `PLAN_BLOCKED` — 17 blocker classes | `ACCEPTED`. Coverage, executability and actionability defects reproduced by the controller; all fixed. It also extracted the plan's code and ran it, obtaining `Ran 119 tests` with 6 failures and 12 errors. |
| PLAN-YAGNI | `fb3b14fd-f1f8-4afe-a40b-030828db34c9` | `PLAN_BLOCKED` — 1 in-lane blocker + 1 supporting | `ACCEPTED`. The `T1`–`T9` mechanism-licence leak and the missing `M2-6` scan were reproduced and fixed. Its item-7 judgement that the single `scripts/verify-workspace.sh` widening is minimal, fail-closed and necessary is accepted and now cited to `AR-2` in the plan. |

Reviewer findings are candidate evidence until the controller reproduces them. Only plan-only corrections were applied. **No further certification generation was opened**: this is plan review, not architecture certification.

### 5.1 Plan review findings and remediation

Both reviewers returned `PLAN_BLOCKED` on the first revision of the plan. The controller independently reproduced every load-bearing finding — including the six code defects, by extracting the plan's own code and running it. The corrected revision addresses:

| # | Finding | Correction |
| --- | --- | --- |
| 1 | Fabricated design references `§7-A`–`§7-K` and `§9.9`; the design's `§7` is the restart/recovery predicates `R-1`–`R-6`, and the numbering gap was closed | `A`–`K` is now attributed to the **governing instruction's** §7; `§7` in the coverage table cites `R-1`–`R-6` instead |
| 2 | `M2-6`, `M2-7`, `M3-8` had no executable work | `scripts/verify-gate2.sh` implements the lock scan, the egress-surface scan and the forbidden-claim scan; each derives its evidence key |
| 3 | Maturity obtainable by fiat — a hard-coded all-`True` bundle | Added `src/gate2/evidence.py`; every key derives from a real check and `collect_evidence` fails closed |
| 4 | `M3-2` clean negative unreachable: the runner emitted `BR-9` while its test asserted `BR-1` | The synthetic run freezes its Gate-2-local bindings so `P6` is met; `BR-1`, `BR-2`, `BR-3` and `BR-9` are each separately exercised |
| 5 | `M3-4` lacked `C5`/`C6` positives and **all** false-suggestion cases | Added `src/gate2/discrimination.py`: a positive **and** a false-suggestion case for every class `C1`–`C7`, including the `errno=8` precedent |
| 6 | `S0`–`S9`, `BR-3`, `BR-6` unexercised; `cmd_run` undefined while `seal`/`decide` were promised | The runner emits a record per step; Task 14 tests all ten steps and four branches; Task 10 covers `BR-4`–`BR-8`; `cli.py` defines every subcommand it advertises |
| 7 | `T1`–`T9` emitted mechanism licences the design refuses (`T8`→materialization, `T4`→scheduler, `T3`→queue, `T6`→lease) | Licences are design-faithful and limb-conditional: `T4`→`DIGEST_BOUND_SUCCESSOR_ATTEMPT`, `T8`→`NOT_NEEDED_BY_GATE2`, `T3`→`NO_MECHANISM_MAPPED`, `T6`→limb-conditional |
| 8 | Code defects: `InjectionResult` missing `fault_class`; union `type` raising `TypeError`; Task 8 bucket oracle double-counting `(b)`/`(c)` | `inject()` passes `fault_class` and asserts the builder registry equals `HARNESSED`; `expected_types()` normalises unions; the three registers are disjoint and complete |
| 9 | Test-count arithmetic | All counts re-derived by executing the plan's code; see §5.2 |
| 10 | Five fixtures described only in prose; `M2-4` narrowed its own literal scope; verifier comment left false | All six fixtures carry full JSON; `M2-4` now uses **content** digests so the check is exact and Git-independent; the verifier comment is updated and cites `AR-2` |
| 11 | Duplicated binding digests in five places | Deliberately **not** consolidated: `src/gate2/__init__.py` is the single Python authority, the config/schema copies are cross-checked by Task 1's test. Recorded as an accepted, tested duplication |
| 12 | Phantom file-map entries; "four" vs "three" markers | File structure table lists every module; the marker count is stated as three |

### 5.2 Execution verification of the plan

The complete code and test content of the plan was extracted mechanically into a scratch tree **outside** the repository (`/tmp/g2probe`), with `src/gate0`, `schemas/gate0`, `config/gate0`, `tests/gate0` and the frozen contract copied in read-only. Result:

| Command | Observed |
| --- | --- |
| `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t .` | `Ran 182 tests ... OK` |
| `bash scripts/verify-gate2.sh` | all seven checks `PASS`; `Gate-2 verification complete`; exit `0` |
| `python3 -m gate2.cli maturity` | `M3_SYNTHETIC_READY`, derived from `collect_evidence` |

Per-task counts (used as the plan's stated expectations): 5, 16, 9, 8, 9, 20, 19, 6, 12, 14, 5, 6, 13, 14, 10, 16 — cumulative 5, 21, 30, 38, 47, 67, 86, 92, 104, 118, 123, 129, 142, 156, 166, 182.

This extraction-and-run step found and fixed six further defect classes that the reviewers' *first* pass had not isolated: a duplicate-keyword argument in two fixture tests, the egress scanner matching its own pattern string, `C3`'s establishing signals written with negative polarity, an off-by-one in the duplicate-work count, an `R-3` predicate that could not hold vacuously, and an M2-criterion expectation written as though `M2-4` were an M3 criterion.

**No repository file was modified by that verification.** It ran entirely in a scratch directory; `git status` after it shows only the untracked run directory, the untracked plan, and the pre-existing untracked `.agents/`.

## 6. Verification performed

| Check | Result |
| --- | --- |
| All seven owner-supplied anchors matched | PASS |
| Controller branch unmoved at run start | PASS |
| Erratum limited to `REG-5`/`PRE-1`/`NIT-1`/`NIT-2` (+ documented pointers) | PASS |
| Every design `§N`/`§N.M` reference resolves in-design or is explicitly ledger-qualified | PASS |
| Identifier namespaces complete and collision-free | PASS |
| Shared-contract blob unchanged at every commit | PASS (`c0b665d7…`; content digest `87d3b05e…`) |
| Gate-0 surface aggregate content digest unchanged | PASS (`2069f2e0…`) |
| No Gate-0 `src/`/`schemas/`/`tests/`/`config/` change | PASS |
| Workspace verifier failures unchanged at 3 pre-existing environmental items | PASS |
| `REG-5`/`PRE-1` live claims removed (only the erratum record quotes them) | PASS |
| `M4` refused in the design and in the plan | PASS |
| Mechanism discipline: all nine remain `NOT justified`/`adoption: false` | PASS |
| Plan code executes: 182 tests, 0 failures | PASS |
| `scripts/verify-gate2.sh` exits 0 with all seven checks | PASS |
| Derived maturity reaches `M3_SYNTHETIC_READY` | PASS |
| No repository file modified by scratch verification | PASS |

## 7. Open items / next frontier

1. Commit the plan together with the plan-review evidence; push; verify remote equality.
2. Return the terminal report. **Do not begin implementation.**
3. Execution requires separate explicit owner approval at the plan's exact commit/blob identity.

Maturity remains `M1_CONTRACTED`; the reliability/scale deficit remains `NOT_OBSERVED`.
