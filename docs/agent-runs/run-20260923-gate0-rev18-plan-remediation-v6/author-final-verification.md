# Gate-0 Revision-18 Implementation Plan v6 — Author Final Verification

**Role:** `G0_REV18_PLAN_V6_REMEDIATION_AUTHOR`  
**Date:** 2026-09-23  
**Branch:** `planning/gate0-rev18-implementation-plan-v6`  
**Exact base:** `66bdb5dac8a7e1fbe1fbb7560c419763d4149a7d`  
**Failed-v5 plan blob:** `7df69992b520def485eb4a1cda6b7f0fe8982fdd`  
**V6 plan path:** `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v6.md`  
**V6 plan blob verified before this memo commit:** `8f324fe3951b307b4f634346cff37552d2ef38d8`

This memo records author-side verification only. It is **not** independent certification and does not authorize implementation.

## 1. Factual authority verification

Fresh repository reads resolved the required authority exactly:

| Surface | Expected blob | Verified blob | Result |
|---|---|---|---|
| implementation plan v1 | `18ba38319aa67ed0995cb2cc3f8d04937f188dcc` | same | PASS |
| implementation plan v2 | `e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2` | same | PASS |
| implementation plan v3 | `aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6` | same | PASS |
| implementation plan v4 | `fc5599caeaabe32878e1b56de75207265bad3b59` | same | PASS |
| failed implementation plan v5 | `7df69992b520def485eb4a1cda6b7f0fe8982fdd` | same | PASS |
| Revision-18 spec | `21e651503bff6dc2b369ad45923d16a3af8adf1c` | same | PASS |
| Revision-18 ruling | `97c8c7e0ebddad715bf1002a44d71720965735d9` | same | PASS |
| final owner approval at `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1` | `3f6230e8663e4267eddf7cada1608ea5396708b2` | same | PASS |
| v5 moderator convergence at `35fcf85b8a3c4858b6613d2d2ab6516de2e61a90` | `50cdb498c1646e7d6a4a0d09a64f031345534c17` | same | PASS |
| V5R-1 | `e5c523a33b73f8b5478ecd424ea34094faebac9b` | same | PASS |
| V5R-2 | `e8c194ead65461cbd7ce64380b4a95e79b2b1cbc` | same | PASS |
| V5R-3 | `13f28f68877ae841691943a5ea0e691c1e03c2dd` | same | PASS |

The v5 moderator convergence classifies all four remaining material findings as plan-remediation defects inside approved Revision 18 and identifies zero architecture-decision findings. No Revision-18 change is required.

Branch ancestry was independently compared against the exact requested base before this memo: branch status was ahead by three commits, behind by zero, and the only changed path was the new v6 plan.

## 2. Six-Cycle refinement result

### Cycle 1 — FACTUAL: PASS

- exact base, failed-v5 blob, moderator/reviewer blobs and Revision-18 authority re-resolved;
- v1-v5 unchanged;
- spec/ruling unchanged;
- final owner approval separately pinned and exact;
- `PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`;
- `GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

### Cycle 2 — CONSISTENCY: PASS

V6 changes only the four validated v5 blocker surfaces. It preserves V5R-1 PASS and the previously accepted hook-order, changed-path, census-expectation and oracle-expectation closures. It does not alter Option-A + A2R + M1R, C², P19/P20, Tier-1 row order, P1-P25 ownership, Mach-O 8/54/43, exact five-field N4a retention, RR18-2-N01, row-21 no-reobservation, exact-instance provenance, VerifiedRepositoryContext or AnchoredS1.

### Cycle 3 — CONTRACT: PASS

Fresh parsing of the authored plan established:

- `EffectPolicy` dataclass field sequence == serialized policy key sequence exactly;
- `OS_HARMLESS_CALL_ALLOWLIST` projection is exactly empty and comes only from the single policy field;
- asyncio harmless allowlist is exactly empty;
- multiprocessing policy is `FAIL_CLOSED_IMPORT_OR_CALL`;
- controlled-command manifest records = 70; unique task-step ids = 70;
- EXACT_BYTES stdin blocks = exactly 3;
- source-form registry records = 13; unique ids = 13; exact `UNKNOWN` source-form id absent;
- every v6-only helper referenced by the new RED code has both a callable contract and one helper owner.

### Cycle 4 — EXECUTABILITY / TDD: PASS

Exact plan-owned test inventory was rebuilt, not copied from v5:

- singleton count = **200**;
- parameter-family count = **24**;
- parameterized node count = **742**;
- total count = **942**;
- unique count = **942**;
- duplicate count = **0**.

All 16 task headings are present. Tasks 1-15 each contain exact files, dependencies, concrete RED Python, RED command, RED reason, minimal implementation, GREEN command(s), GREEN result and exact git add/commit. Task 16 remains verification/receipt only.

The task graph has 16 dependency records, every dependency points backward in topological order 1..16, and no cycle was found.

### Cycle 5 — SECURITY / PROVENANCE: PASS

#### V6-01 — pytest strict XPASS

The plan pins `pytest == 8.3.3` and freezes the exact precedence:

1. setup/teardown failure -> ERROR;
2. non-strict XPASS = passed call + `wasxfail` -> XPASSED;
3. strict XPASS = failed call + no `wasxfail` + string `longrepr` + exact `[XPASS(strict)]` prefix -> XPASSED;
4. expected XFAIL;
5. ordinary failure;
6. ordinary skip;
7. ordinary pass;
8. fallback ERROR.

The strict-XPASS RED test writes and runs a real nested pytest case under the pinned version; the synthetic recorder helper is not allowed to stand in for this case.

#### V6-02 — one machine effect policy + default deny

The sole serialized policy and `EffectPolicy` are field-for-field equivalent. The meta-test mutates a temporary plan clone by deleting/renaming a policy field and calls `verify_fv3`, which must refuse before scanning.

Positive falsifiers include `os.posix_spawn`, `os.posix_spawnp`, `os.fork`, `os.forkpty`, `os.system`, subprocess alias, local wrapper, forbidden-network import, unknown external import, traversal escape and `shell=True`. Unlisted `os.*`/asyncio calls are EFFECT_UNKNOWN and fail closed. Network allowlist remains empty. Only the three exact process leaves and one exact CensusFS traversal leaf are eligible.

#### V6-03 — stdin-bound commands

The final plan contains exactly three `"$GATE0_PY" - <<'PY'` controlled programs. Independent extraction from the final plan text reproduced:

| stdin block | octets | SHA-256 | Manifest match |
|---|---:|---|---|
| `PRETASK_BASELINE_PY` | 3741 | `988f93f310ff698872539012a0f60cc2516a4dc82a380fda425832170ef9d9b5` | YES |
| `FV1_PY` | 1183 | `71c2dc7755156b008b639c9805bc3487c4958bd9be66e0d049265055d031f39b` | YES |
| `FV_DRIVER_PY` | 916 | `e95cac418661c273caab9157bdf17d51f8e9a952f386122dd47bcad25edd69d4` | YES |

Tests cover exact stdin pass, one-byte/digest change, different Python program under identical argv, octet mismatch, START/END mismatch and NONE+nonzero stdin. POST receipt cannot override a mismatch.

#### V6-04 — closed synthetic source forms

The 13 ids used by `INSERT_SOURCE_FORM` equal the 13 registry ids exactly, each once. `REV18-ADV-160` now uses `CALLABLE_MEASURER_PARAMETER`.

The Revision-18 normative row hash was independently recomputed from the exact row cells:

`SHA256("Oracle isolation" + NUL + "callable `measurer` parameter added to production boundary" + NUL + "row 5 negative scan fails")`

= `6b5133644514246d1d83ec6a1fd8edf88e0c5c2a354a93b24fb2e35afc1a688d`.

The normative hash and expected STATIC_REJECT / `row 5 negative scan fails` result remain unchanged. The updated construction action-args canonical digest is:

`377651d3599d2980a011f775116523e40942b17d6d6c80f224033a663f4e846e`.

The row-160 observer parses the inserted Python source and requires the callable `measurer` parameter and call expression; symbolic id/digest storage alone cannot pass.

### Cycle 6 — HANDOFF / CONVERGENCE: PASS

Fresh writer-table expansion gives:

- Task 1-15 raw/unique writer paths = **44 / 44**;
- Task 1-16 raw/unique writer paths = **45 / 45**;
- duplicate writer paths = **0**;
- serialized PRE set equals freshly derived PRE set exactly;
- serialized POST set equals freshly derived POST set exactly.

Placeholder scan for `TODO|TBD|FIXME|XXX` is clean. Duplicate-heading scan is clean. No architecture reconsideration trigger was found.

## 3. Required self-verification checklist

1. v1-v5 unchanged — **YES**
2. Revision-18 spec/ruling/owner unchanged — **YES**
3. V6-01 through V6-04 closed in plan candidate — **YES**
4. strict XPASS contract matches pinned pytest 8.3.3 review evidence — **YES**
5. EffectPolicy dataclass == serialized policy machine truth — **YES**
6. `os.posix_spawn` and `os.fork` positive falsifiers present/fail-closed contract — **YES**
7. every `python -` verification command bound by exact stdin digest/count — **YES**
8. altered here-doc body is rejected by digest/count recomputation — **YES**
9. no exact `UNKNOWN` source-form id remains — **YES**
10. 13/13 source-form ids defined exactly once — **YES**
11. row160 mechanically creates/observes callable `measurer` parameter — **YES**
12. row160 normative hash unchanged — **YES**
13. test inventory freshly recomputed — **YES: 942 unique**
14. PRE/POST writer sets freshly checked — **YES: 44/45**
15. task graph acyclic — **YES**
16. duplicate writer paths zero — **YES**
17. Tasks 1-15 TDD-complete — **YES**
18. placeholder scan clean — **YES**
19. baseline still NOT_OBSERVED — **YES**
20. no runtime/restricted activity occurred — **YES**

## 4. Activity boundary

`IMPLEMENTATION_AUTHORIZED=NO`  
`IMPLEMENTATION_EXECUTED=NO`  
`PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO`  
`VENV_PROVISIONING_EXECUTED=NO`  
`DEPENDENCY_INSTALL_EXECUTED=NO`  
`BUILD_SIGN_EXECUTED=NO`  
`GENERATION_B_EXECUTED=NO`  
`LIVE_STAGE_B_EXECUTED=NO`  
`PROVIDER_MODEL_ACTIVITY=NO`  
`PROTECTED_MEDIA_TOUCHED=NO`  
`INDEPENDENT_CERTIFICATION_CLAIMED=NO`

## 5. Author disposition

`V6_01_V6_04_STATUS=CLOSED_IN_CANDIDATE`

`PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`

`GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`

`TERMINAL_STATE=READY_FOR_INDEPENDENT_PLAN_REVIEW`
