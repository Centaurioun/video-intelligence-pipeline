# Gate-2 Execution Ledger — run-20260913-gate2-exec

**Gate:** Gate 2 — Reliability / Scale
**Run:** `run-20260913-gate2-exec` — owner-authorized execution of the approved `M2`/`M3` synthetic reliability scaffolding plan
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-gate2`
**Branch:** `controller/gate2/portfolio-v1`
**Ledger ownership:** root/controller only
**Plan of record:** `docs/superpowers/plans/2026-09-13-gate2-m2-m3-synthetic-reliability-scaffolding.md`

---

## 1. Owner execution authorization

The owner explicitly authorized execution of the exact pinned plan. Authorized scope: implementation of the approved Gate-2 `M2_SCAFFOLDED` → `M3_SYNTHETIC_READY` synthetic reliability scaffolding only.

Not authorized: `M4_OUTCOME_GATED_READY`; real/protected/archive media; provider/cloud inference; network egress; model download or change; Gate-0 remediation; real pipeline capacity measurement; mechanism adoption; Redis/Kafka/Qdrant/LanceDB/durable queue/scheduler/lease/cache infrastructure; canonical-main integration; force push; hard reset; `git clean`; destructive worktree/branch cleanup; shared-contract mutation; source-media mutation.

**One shared-file change separately authorized:** the exact narrow `src/` allowlist widening in `scripts/verify-workspace.sh` described by Task 1.

## 2. Binding authority

| Item | Value |
| --- | --- |
| `EXECUTION_BASE_SHA` | `70575fc7ce127cfc9c154be1733e7b8558ff527e` |
| `CANONICAL_AUTHORITY_SHA` (start) | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` |
| `PLAN_COMMIT_SHA` | `c576cb688ed2ad97c8e29acfceaff1a52fc9b53a` |
| `DELIVERED_PLAN_BLOB_SHA` | `a4a8e3300a20412397b378b79cbdc613a3cce76b` |
| `APPROVED_DESIGN_BLOB_SHA` | `0fee9ae94c1640e665edd98ac11305838fd099ec` |
| `ERRATUM_COMMIT_SHA` | `a546e65b76a990e6e40d3f67619a8fa2e63bc855` |
| `SHARED_CONTRACT_BLOB` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| `SHARED_CONTRACT_SHA256` | `87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa` |
| `GATE0_SURFACE_AGGREGATE_SHA256` | `a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af` (re-derived; see §9 R3) |
| `RESOURCE_POLICY_BLOB` | `7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c` |
| `EXECUTOR_AMENDMENT_BLOB` | `24b7e1cf3f75bae8428b420e01bd620a3c353686` |
| Maturity at start | `M1_CONTRACTED` |
| Maturity at end | `M3_SYNTHETIC_READY` (M2 and M3 both verified; `M4` refused) |
| Reliability/scale deficit at start and end | `NOT_OBSERVED` |
| Mechanism justified | NONE (nine mechanisms, zero adoption) |
| `IMPLEMENTATION_CANDIDATE_SHA` | `88bff2e1be00bf3717a48c00a3529cabce3d16b5` |
| `CERTIFIED_CANDIDATE_SHA` | `88bff2e1be00bf3717a48c00a3529cabce3d16b5` |
| `CONTROLLER_TERMINAL_SHA` | `2f6cce8af67807c1c72f963de37e55481f28a0c1` (documentation-only) |

Preflight: repository root, worktree and branch matched; local `HEAD` equalled `origin/controller/gate2/portfolio-v1` (0/0); `origin/main` matched; working tree clean except the pre-existing untracked `.agents/`; every artifact blob matched; runtime `Python 3.14.7` with the stdlib `unittest` runner. No mutable ref had moved. No rebase, reset, force-move or canonical-`main` merge.

## 3. Delivered-plan sanity review

| Lane | Identity | Target | Verdict | Disposition |
| --- | --- | --- | --- | --- |
| DELIVERED-PLAN-SANITY | `2503e2b0-7f2a-4583-9ef7-a6ecc3a69e06` | delivered plan blob `a4a8e330…` | `PLAN_EXECUTABLE_WITH_COMMENTS` | `ACCEPTED` — 0 blockers, 9/9 items PASS, 7 comments. Task 1's expected diff was predicted exactly and matched the actual diff (7 insertions / 5 deletions; 1 predicate line; 7 unchanged lines byte-identical). All comments are plan-text-only; none changes the architecture. Recorded but **not applied** to the plan document, so the approved plan blob identity is preserved. |

## 4. Task execution register

Implemented strictly in plan order. `BASE` is the controller HEAD the task started from. RED and GREEN are the plan's own targeted commands.

| Task | BASE | RED (observed) | GREEN (observed) | Regression | COMMIT | Disposition |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `70575fc7` | `ModuleNotFoundError: No module named 'gate2'` (5 errors) | 5 tests OK | workspace verifier: widened-boundary PASS, FAIL count still exactly 3 | `9adba5cb` | `INTEGRATED` |
| 2 | `9adba5cb` | `ModuleNotFoundError: No module named 'gate2.protocol'` | 16 tests OK | 21 tests OK | `00b90cdd` | `INTEGRATED` |
| 3 | `00b90cdd` | `ModuleNotFoundError: No module named 'gate2.schema'` | 9 tests OK | 30 tests OK | `4663a3b0` | `INTEGRATED` |
| 4 | `4663a3b0` | fixtures absent (1 failure, 6 errors) | 8 tests OK | 38 tests OK | `a3978de4` | `INTEGRATED` |
| 5 | `a3978de4` | `ModuleNotFoundError: No module named 'gate2.workload'` | 9 tests OK | 47 tests OK | `350b02ea` | `INTEGRATED` |
| 6 | `350b02ea` | `ModuleNotFoundError: No module named 'gate2.model'` | 20 tests OK | 67 tests OK | `1bf5e5eb` | `INTEGRATED` after fixes (§8 B1–B3) |
| 7 | `1bf5e5eb` | `ModuleNotFoundError: No module named 'gate2.faults'` | 19 tests OK | 86 tests OK | `88cc5670` | `INTEGRATED` after fix (§8 C-3) |
| 8 | `88cc5670` | `ModuleNotFoundError: No module named 'gate2.branch_closure'` | 6 tests OK | 92 tests OK | `d4d34de0` | `INTEGRATED` after fix (§8 C-5) |
| 9 | `d4d34de0` | `ModuleNotFoundError: No module named 'gate2.measure'` | 12 tests OK | 104 tests OK | `07ff21ea` | `INTEGRATED` |
| 10 | `07ff21ea` | `ModuleNotFoundError: No module named 'gate2.decision'` | 14 tests OK | 118 tests OK | `4414466d` | `INTEGRATED` |
| 11 | `4414466d` | `ModuleNotFoundError: No module named 'gate2.discrimination'` | 5 tests OK | 123 tests OK | `d2cf58d0` | `INTEGRATED` |
| 12 | `d2cf58d0` | `ModuleNotFoundError: No module named 'gate2.metaguard'` | 6 tests OK | 129 tests OK | `4139eeb7` | `INTEGRATED` |
| 13 | `4139eeb7` | `ModuleNotFoundError: No module named 'gate2.experiments'` | 13 tests OK | 142 tests OK | `721a00d3` | `INTEGRATED` |
| 14 | `721a00d3` | `ModuleNotFoundError: No module named 'gate2.runner'` | 14 tests OK | 156 tests OK | `1615d2a3` | `INTEGRATED` |
| 15 | `1615d2a3` | `ModuleNotFoundError: No module named 'gate2.maturity'` | 10 tests OK | 166 tests OK | `ce422fb5` | `INTEGRATED` |
| 16 | `ce422fb5` | `ModuleNotFoundError: No module named 'gate2.evidence'` | 16 tests OK | 182 tests OK; `verify-gate2.sh` exit 0 | `1e965c27` | `INTEGRATED` after rulings R1/R2 |
| FIX | `1e965c27` | — (review-driven) | — | **217 tests OK**; `verify-gate2.sh` exit 0 | `0ea081a4` | `INTEGRATED` |
| FIX2 | `0ea081a4` | — (whole-branch review-driven) | — | **233 tests OK**; `verify-gate2.sh` exit 0 | `88bff2e1` | `INTEGRATED` — candidate |
| DOCS | `88bff2e1` | — | — | receipts re-issued only | `2f6cce8a` | `INTEGRATED` — terminal bookkeeping |

Per-task durable RED/GREEN transcripts: `docs/agent-runs/run-20260913-gate2-exec/evidence/task-NN.txt`.

**Controller ruling on review batching.** The plan's tasks are strictly sequential and structurally identical in shape (one module plus its test, TDD, commit). The governing instruction permits review after "every task **or** genuinely inseparable same-shape task batch", so independent read-only review lanes ran at checkpoints — after Tasks 1–4 and 5–8, then the fix-closure and whole-branch reviews after Task 16 — each reviewing the actual base-to-candidate diff of its range. Per-task RED/GREEN/regression evidence was still captured individually and is never inferred from a batch.

## 5. Independent review outcomes

| Lane | Identity | Range | Verdict | Disposition |
| --- | --- | --- | --- | --- |
| BATCH-1-REVIEW | `45c44d51-cc50-4627-84fd-12c6bafb7fce` | `70575fc7..a3978de4` (Tasks 1–4) | `BATCH_BLOCKED` — 1 blocker | `ACCEPTED`. Diff shape, the authorized shared-file edit, spec compliance, prohibitions and RED/GREEN independence all PASS. BLOCKER-1 reproduced by the controller and fixed (§8). |
| BATCH-2-REVIEW | `fb2d2322-69b0-4ce9-99fd-dff0e265e764` | `a3978de4..d4d34de0` (Tasks 5–8) | `BATCH_BLOCKED` — 3 blockers | `ACCEPTED`. Determinism, registers and prohibitions PASS. Three blockers and five comments reproduced and fixed (§8). Its mutation testing (9 surviving mutants) was the single highest-value finding of the run. |
| FIX-CLOSURE-REVIEW | `5aa359f8-23c2-4e96-acb0-f2f6a2ae306d` | `1e965c27..0ea081a4` | `FIXES_CLOSED_WITH_COMMENTS` | `ACCEPTED` — all five earlier blockers closed with mutation-verified evidence (11 required mutants: 10 KILLED; the single survivor is a removed redundant module-level assert whose invariant is separately asserted and which is KILLED as a compound mutant under `python -O`). Four non-blocking residuals, all fixed in the final cycle. |
| FINAL-WHOLE-BRANCH-REVIEW | `4ca3accb-c855-407f-b8c4-0eb92b00d54f` | `70575fc7..0ea081a4` | `BRANCH_BLOCKED` — 5 blockers | `ACCEPTED`. All five were in the M2/M3 **evidence derivation**, not in the modules the earlier reviews covered, and all were reproduced before fixing. Its per-item PASSes were broad: no Gate-0 repair, no mechanism or production-claim leakage, no shared-contract mutation, correct evidence classes, `BR` reachability, determinism, and the single authorized shared-file edit. |
| M2-9 INDEPENDENT CERTIFIER | `b9614166-989a-4660-ac3d-0fef5ead46c6` | `0ea081a4` working tree | `SIGNED` | `ACCEPTED`. Written confirmation at `docs/gates/gate2/receipts/metaguard-certifier-confirmation.md`. Its limitation L1 (it certified a working tree while the controller was editing) is **resolved**: its pinned blobs `metaguard 3e199755`, `decision 061d8b9b`, `evidence d1df4428`, `protocol 04ea5cd5`, `runner 80422d59` are exactly the blobs of `CERTIFIED_CANDIDATE_SHA` `88bff2e1`. |
| FINAL-FIX-REREVIEW | `TBD` | `0ea081a4..88bff2e1` | see §7 | see §7 |

## 6. Final verification at `IMPLEMENTATION_CANDIDATE_SHA`

Full 24-check verification run against `0ea081a425e7e705e2c297c95ded4cec0521aaf9`; transcript at `docs/agent-runs/run-20260913-gate2-exec/evidence/final-verification.txt`.

**All 24 checks PASS.** Highlights: Gate-2 suite `Ran 217 tests ... OK`; `scripts/verify-gate2.sh` exit 0 with all seven checks PASS; workspace verifier still exactly the 3 pre-existing environmental failures; shared contract blob and content digest unchanged; Gate-0 surface aggregate digest `a814a038…` recomputed and matching; mechanism-dependency, egress-surface and forbidden-claim scans clean; every `M2-1`–`M2-9` and `M3-1`–`M3-8` evidence key derived True; `BR-1` returned by a real run with `BR-2`/`BR-3`/`BR-9` separately reachable and `BR-4`–`BR-8` test-covered; all `C1`–`C7` cases pass both limbs; the `errno=8` case owned by `C1` with the `C7` discriminator; `T1`–`T9` licences design-faithful; all ten `S0`–`S9` steps recorded in order; the three fault registers disjoint and complete over 13 classes; `N=2` with byte-identical identity surfaces and a real distribution; projection rebuild deterministic with retained records unmutated; nine mechanisms with zero adoption; `M4` refused by the CLI, by `evaluate_maturity` and on the report; no media reference; no Gate-0 or architecture change.

## 7. Open items / final review

_(completed when the two final review lanes report)_

## 8. Review findings and the bounded fix cycle

Every finding was reproduced by the controller before acceptance. All fixes are implementation-level: no approved-architecture and no approved-plan-scope change. The approved plan blob remains `a4a8e330`.

| ID | Finding | Fix |
| --- | --- | --- |
| BATCH-1 BLOCKER-1 | `GATE0_SURFACE_AGGREGATE_SHA256` was derived over a working tree including 10 gitignored `src/gate0/**/__pycache__/*.pyc` files (109 files), so it could not reproduce on a clean checkout (99 committed files) and `M2-4` would have failed for an environmental reason | `gate0_surface_digest` now excludes `__pycache__` and bytecode; the constant is re-derived to `a814a038…` in all four copies; three new tests recompute the digest from repository bytes and prove bytecode cannot affect it |
| BATCH-2 B1 | `R-5` was a tautology — a projection digest compared with itself | `JobLedger.materialize()` and `recorded_projection_digest`; `R-5` compares a fresh rebuild against the recorded digest and fails before materialization or after a retained record changes |
| BATCH-2 B2 | `R-2` tested `Attempt.sealed` rather than artifact re-hash; `R-6` tested a caller-declared set rather than the closed retention map | `R-2` checks retained digests against fresh re-hashes or an explicit rebuildable declaration; `R-6` is driven by `LEGAL_RETENTION` |
| BATCH-2 B3 | Nine mutants survived, including one that added `target_set_digest` to the idempotency key (92/92 still green) | Predicate-falsification tests for `R-1`/`R-2`/`R-5`/`R-6`; a direct idempotency-key-excludes-target-set-digest test; negative-direction injector tests; a builder-registry test that survives `python -O` |
| BATCH-2 C-1 | `WorkloadSpec(concurrency=5)` constructed and serialized unvalidated; `concurrency` accepted 0 and negatives | `__post_init__` validates at construction; `concurrency >= 1` enforced |
| BATCH-2 C-2 | The false-success guard overclaimed (class (h) can legitimately report a false success for a swallowed failure) | Guard renamed to state exactly what it asserts; class (h)'s swallowed-failure oracle asserted separately |
| BATCH-2 C-3 | Class (a)'s injector was payload-independent | The injector is payload-dependent and admits when the predecessor succeeded |
| BATCH-2 C-4 | `inject("a", {})` returned a bare-string class whose `to_dict()` raised `AttributeError` | `inject` coerces a string to `FaultClass` and raises `InjectionError` for an unknown value |
| BATCH-2 C-5 | `cross_reference` was `None` on all 13 closure rows | Parked classes carry `UPSTREAM_PARKED_DEP-2` / `UPSTREAM_PARKED_DEP-4` |
| BATCH-1 C | A substring mechanism-token test rejected ordinary words such as "release" | Word-boundary regex |
| BATCH-1 C | The `stale_contract` and `placeholder` fixtures failed for the wrong reason | Placeholder rejection now precedes pattern rejection; both fixtures use non-placeholder digests so the failing rule is the named one; tests assert the reason |
| BATCH-1 C | Three copies of the concurrency ceiling | Single authority in `gate2`, imported by `protocol` and `workload`; a test asserts identity |
| BATCH-1 C | `P1`/`P2`/`P3`/`P7` were untested | Four tests added, one per precondition |

Full transcripts: `docs/agent-runs/run-20260913-gate2-exec/lanes/BATCH-1-REVIEW.md`, `BATCH-2-REVIEW.md`.

## 9. Controller rulings and plan deviations

The approved plan document was **never modified**; its blob remains `a4a8e330`. Three deviations from the plan's literal implementation text were recorded as controller rulings. All are value- or wiring-level; none changes the approved architecture, scope, task structure, or any design requirement.

| ID | Ruling | Basis |
| --- | --- | --- |
| R1 | `M2-8`'s derived evidence now requires **both** the 13-class fault register **and** a machine-readable closure condition for each of the nine mechanisms | Sanity-review comment C2: design `M2-8` cites the design §10.1 per-mechanism branch-closure conditions, not the §4 fault register alone |
| R2 | An unused constant was removed from the `Task 16` test module | Sanity-review comment C6 (dead code) |
| R3 | `GATE0_SURFACE_AGGREGATE_SHA256` was re-derived from committed bytes only, and `gate0_surface_digest` now excludes gitignored bytecode | BATCH-1 BLOCKER-1. The plan's literal value was derived from an unclean working tree and cannot reproduce on a clean checkout. This is a **plan-text defect corrected by re-derivation**, recorded rather than applied to the plan blob. It changes no requirement: the plan's own stated intent is that the digest is a content address of the frozen surface, verified from committed bytes |

## 10. Parked dependencies (unchanged)

`DEP-1` `PARKED_UPSTREAM_GATE0` · `DEP-2` `PARKED_GATE0_REMEDIATION` · `DEP-3` `PARKED_GATE0_REMEDIATION` · `DEP-4` `PARKED_UPSTREAM_GATE0` · `DEP-5` `PARKED_UPSTREAM_DEPENDENCY` · `DEP-6` `PARKED_UPSTREAM_DEPENDENCY` · `DEP-7` `PARKED_FOR_REAL_OUTCOME_PROTOCOL` · `DEP-8` `RESOLVED` for this synthetic scope only · `DEP-9` `PARKED_UPSTREAM_DEPENDENCY` · `DEP-10` `PARKED_GATE0_REMEDIATION`.

Represented only by synthetic fakes and `UPSTREAM_PARKED_*` markers. None is presented as repairing the upstream system.

## 11. Evidence discipline

`MEASURED` = deterministic observations from named synthetic artifacts and runs. `NOT_OBSERVED` = a missing real reliability/scale outcome or unavailable surface. A maturity/disposition value is a governed conclusion **from** evidence and is never promoted into `MEASURED`.

`M3_SYNTHETIC_READY` is never read as a real reliability deficit, archive-scale sufficiency, production readiness, mechanism justification, or `M4` readiness.

## 12. Candidate versus bookkeeping identity

`CERTIFIED_CANDIDATE_SHA` = `88bff2e1be00bf3717a48c00a3529cabce3d16b5` — the implementation revision that produced the verified evidence, and the revision the receipts cite. `CONTROLLER_TERMINAL_SHA` = `594bc880f9f84fa8d1960eebab5175d031bf18ed` (documentation-only commits after the candidate). No verification is claimed to have run on the terminal bookkeeping SHA, and the evidence is valid for the terminal SHA only because every post-candidate commit is documentation-only. If a future commit changes implementation, tests, schemas, config or verification behaviour, certification is stale and is rerun.

## 13. Queued non-blocking follow-ups (do not affect the M3 conclusion)

The final fix re-review returned `FIXES_CLOSED_WITH_COMMENTS` with **no blockers**. Its ten
non-blocking comments are recorded here rather than fixed, because the authorised final
fix/re-review cycle is complete and changing an implementation file now would make the verification
at `CERTIFIED_CANDIDATE_SHA` stale without an authorised second cycle to re-certify the change.

| Priority | Comment | Why it does not affect the M3 conclusion | What a follow-up would change |
| --- | --- | --- | --- |
| 1 | C-6: the media-access pattern misses forms such as `from cv2 import VideoCapture`, `import decord`, `torchvision.io.read_video`, `ffprobe`, and the `open("clip.mp4")` alternative is degenerate | The scan's **finding** is true and unaffected: no network, media-access or provider API exists anywhere in the Gate-2 artifact set. Only the pattern's **coverage** is narrower than it could be | Broaden `_MEDIA_ACCESS_PATTERN` to import-from and file-open forms; add a probe per form |
| 2 | C-7: the attestation scope is asserted against code constants, so an artifact created **outside** the six declared roots would be neither scanned nor noticed | Same as above: the audited set contains no such surface. The attestation's own `basis` text is slightly stronger than the implementation, and that wording should be narrowed | Derive the scope from the repository (any `gate2`-named path) and fail when one lies outside the declared roots |
| 3 | C-3: a wrong-but-present closure mapping (e.g. `persistence`→`T9`) is not detected | The mapping is correct in the delivered revision; this is a hardening gap in the check, not a defect in the mapping | Derive the mechanism from the experiment's oracle/limb outcome instead of trusting the map's key |
| 4 | C-1: `M2-9`'s confirmation gate is three substring checks, so a forged three-line file would satisfy it | The confirmation present is genuine, independently produced, and pins blob hashes that match the candidate | Parse and validate the confirmation's structured fields rather than matching substrings |
| 5 | C-10: two tables in this ledger briefly disagreed about `CERTIFIED_CANDIDATE_SHA` | Corrected in this revision | none |
| 6-10 | C-2, C-4, C-5, C-8, C-9 and three weak-test coverage gaps | Harmless or latent: e.g. `decide()` does not consume `classify_signals`, so the unexercised precedence ordering cannot be bypassed | Tidy bound duplication; broaden the receipts glob; assert the scanner self-exclusion; strengthen three tests |

Maturity is unaffected: every one of the 17 `M2`/`M3` criteria derives true, and none of the above
loosens a criterion or makes a false statement true.

---

# 14. POST-TERMINAL RECONCILIATION (appended; earlier sections are historical and unaltered)

This section is **appended** after the terminal report. Nothing above it has been rewritten, and no
historical TDD, review or verification evidence was altered.

## 14.1 Trigger

Independent ChatGPT reconciliation of the terminal report found that the substantive M3 receipt and
verification evidence supported the reported conclusion, but that Gate-local durable state was
**stale**: `docs/gates/gate2/COORDINATOR_STATE.md` at head `ffe06da2…` still said maturity
`M1_CONTRACTED`, implementation authorization `NOT GRANTED`, and that `G2-WP3` execution awaited
initial owner approval. That was no longer true after the authorised execution run completed.

## 14.2 Reconciled facts

| Field | Value |
| --- | --- |
| `CERTIFIED_CANDIDATE_SHA` | `88bff2e1be00bf3717a48c00a3529cabce3d16b5` |
| Pre-reconciliation terminal head | `ffe06da2cc1b26ea9f77125b108ed88312d352f4` |
| `STATE_RECONCILIATION_COMMIT_SHA` | recorded in the terminal report for this reconciliation; a commit cannot cite its own identity |
| Final technical maturity | `M3_SYNTHETIC_READY` |
| Reliability/scale deficit | `NOT_OBSERVED` |
| Mechanism justified | `NONE` |
| `M4` | `NOT AUTHORIZED / NOT READY` |
| Terminal Goal state | `GOAL_PARKED_UPSTREAM_DEPENDENCY` |
| Implementation authorization | executed and **exhausted** at the certified `M3` frontier; authorizes no further implementation |

## 14.3 Historical `CONTROLLER_TERMINAL_SHA` fields

The `CONTROLLER_TERMINAL_SHA` values recorded in §2 and §12 (`2f6cce8a…` and `594bc88…`) became
**historical** as further documentation-only commits were appended after them. That is expected
behaviour of a branch head, not an error: each was accurate for the head at the moment it was
recorded. The identity that matters for evidence is `CERTIFIED_CANDIDATE_SHA`, which is unchanged and
still the revision the receipts cite. This reconciliation commit itself becomes the new terminal head
and will in turn become historical if further documentation commits are appended.

## 14.4 Verification re-confirmed during reconciliation

Re-run at the start of this reconciliation against the certified candidate: **233 tests OK**;
`scripts/verify-gate2.sh` exit `0`; `M2` evidence 9/9 true; `M3` evidence 8/8 true; the `M4` request
refused with exit `2`; nine mechanism rows with `adoption` false and `reliability_deficit_observed`
false in the derived report; and the three commits after the certified candidate are
documentation-only.

## 14.5 BR-1 verification-transcript nuance (preserved, not hidden)

`evidence/final-verification.txt` check 11 contains a real, recorded `JSONDecodeError`. Its first
ad-hoc display pipeline piped the harness `run` wrapper's echoed command line into `json.load`, so the
non-JSON echo line broke the parse. Checks 9 and 10 had the identical wrapper defect; those were fixed
and the whole script re-run, while check 11's display pipeline was left as it stood and the check
passed on its substantive limbs.

Consequences, recorded rather than hidden:

- the `JSONDecodeError` is **not** an `M3` blocker and the historical transcript is **not** rewritten;
- it is **not** claimed that every diagnostic subcommand was clean;
- in the same check the targeted test
  `tests.gate2.integration.test_runner.TestBranchReachability.test_clean_negative_BR1_is_reachable`
  ran and passed, and the independently derived `M3-2` evidence key (`clean_negative_exercised`)
  records `True`, because `gate2.runner.run_synthetic_protocol` returns `BR-1`
  `NO_DEFICIT_OBSERVED` for a real synthetic run;
- `BR-1` is therefore supported by a passing targeted test plus derived evidence, **not** by the
  failed ad-hoc display pipeline. Anyone re-deriving the claim should read the `M3-2` evidence key and
  re-run the targeted test rather than parsing the echoed transcript line.

## 14.6 Queued hardening is unchanged and unexecuted

The `C-1` … `C-10` items in §13 remain `QUEUED_NON_BLOCKING_HARDENING`. None was implemented in this
reconciliation run, and no implementation, test, schema, config or script file was modified. The
independent final re-review classified them as non-blocking; acting on them now would stale the
certification of `CERTIFIED_CANDIDATE_SHA` and require a newly authorised recertification cycle, which
does not exist.
