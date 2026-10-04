# Gate-0 Revision-18 Implementation Plan V7 — Author Final Verification

**Role:** `G0_REV18_PLAN_V7_REMEDIATION_AUTHOR`  
**Date:** 2026-09-23  
**Branch:** `planning/gate0-rev18-implementation-plan-v7`  
**Exact V6 predecessor / V7 base:** `290f09b6363d963ce5b2b8cb699100f3a1ad78ba`  
**Failed V6 plan:** `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v6.md`  
**Failed V6 plan blob:** `8f324fe3951b307b4f634346cff37552d2ef38d8`  
**V7 plan:** `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md`  
**V7 plan blob verified immediately before this memo commit:** `aad90adfedd616eee25b8302ce4f937130462bd6`  
**Verified pre-memo V7 plan head:** `9f273d22bb395392604648a247d569056a26dfde`

This is author-side verification only. It is **not independent certification**, does not authorize implementation, and does not alter Revision-18 architecture.

## 1. Exact V6 predecessor verification

Repository comparison independently resolved the V7 branch merge base to exactly:

`290f09b6363d963ce5b2b8cb699100f3a1ad78ba`

with the branch ahead and not behind that base. The failed V6 plan at that subject resolves to blob:

`8f324fe3951b307b4f634346cff37552d2ef38d8`.

V1–V6 remain immutable historical plan files. The only pre-memo changed path from the V6 review subject is the new V7 plan path; this memo becomes the second changed path in the substantive candidate tree.

## 2. Exact moderator convergence verification

Binding moderator convergence:

- commit: `f7fb6ecc60ea0b135f7bde87c301f2f47309060f`
- path: `docs/agent-runs/run-20260923-gate0-rev18-plan-v6-review-v1/moderator-convergence-and-v7-remediation-direction.md`
- blob: `b49b59c505382a27eaadb4918d96fe49c72166a1`

Binding moderator intake:

- commit: `3b7fc3157419e3c34d69c8b6553c842b594c9b39`
- blob: `e9819950d80532641617083ae729956295539280`

Reviewer evidence re-resolved:

- V6R-1 blob `67155dd74664d4fbc6233a4e0c978b09a242e815`; accepted material finding `V6R1-F01`;
- V6R-2 blob `151d433117ae6e6ee4ed05f0e6b35840e575cd8c`; accepted material findings `V6R2-F01`, `V6R2-F02`;
- V6R-3 blob `6c8b3562e3589eb97fe4d91c3509ddc994a7b9f8`; verdict PASS.

Moderator convergence accepts exactly three unique material plan blockers and records `ARCHITECTURE_DECISION_REQUIRED=NO`.

## 3. Exact Revision-18 authority blobs

Verified final authority remains:

- Revision-18 design subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`;
- spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`;
- ruling blob: `97c8c7e0ebddad715bf1002a44d71720965735d9`;
- final owner approval commit: `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1`;
- final owner approval blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`.

Owner-level tokens remain exactly:

- `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`;
- `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`;
- `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`.

`C2_AMENDMENT_REQUIRED=NO`.

## 4. V7-01 closure — behavior-defining verifier control inputs

**Author result: CLOSED_IN_CANDIDATE.**

V7 adds exact machine fields rather than relying on prose or ordinary environment selection:

- `CommandLedgerEvent.control_inputs`;
- `AllowedControlledCommand.required_control_keys`;
- one serialized control-input policy with exact task-step key sets.

The controlled identities mechanically bind:

- authorization-provided `G0_REV18_IMPLEMENTATION_BASE`;
- exact canonical `G0_REV18_V7_PLAN_PATH`;
- authorization-provided `G0_REV18_APPROVED_PLAN_BLOB`;
- exact `G0_REV18_VERIFY_PHASE = PRE_RECEIPT | POST_RECEIPT`.

Required values are capture-before-START values and the same captured values must be supplied to the child. START/END equality is mandatory. Missing, extra, reordered, or mutated control inputs fail.

Plan identity is not path-only: FV1 and the shared driver independently compute the Git blob identity of the actual V7 plan bytes using Git's blob-object law and require exact equality with the externally supplied approved-plan blob before consuming plan truth. No self-referential final V7 blob is embedded inside the V7 bytes.

Seven explicit V7-01 singleton falsifiers are present:

1. same argv/stdin, different implementation base;
2. same argv/stdin, different plan path;
3. canonical path with wrong/unapproved bytes;
4. PRE/POST phase mutation;
5. START/END control-input mismatch;
6. missing required control input;
7. extra unauthorized control input.

Accepted V6-03 stdin closure remains: `NONE | EXACT_BYTES`, capture-before-execution, same captured bytes to child, START/END stdin equality, exact argv/cwd/sequencing, manifest uniqueness, altered-stdin rejection, and bounded no-host-history claim.

## 5. V7-02 closure — namespace-complete Path default deny

**Author result: CLOSED_IN_CANDIDATE.**

The sole serialized `EffectPolicy` and exact `EffectPolicy` type both contain these V7 fields:

- `path_harmless_call_allowlist`;
- `path_constructor_policy`;
- `path_binding_resolution_policy`;
- `path_unlisted_callable_policy`.

The exact harmless Path allowlist is machine-carried and limited to pure lexical operations:

`Path.as_posix`, `Path.is_absolute`, `Path.joinpath`, `Path.relative_to`, `Path.with_name`, `Path.with_suffix`.

All other normalized `Path.*` callables are fail-closed unless already classified by the policy's traversal rules. `Path.walk` and `Path.exists` therefore become `EFFECT_UNKNOWN`; existing `Path.glob` / `Path.rglob` / `Path.iterdir` remain TRAVERSAL.

The exact sole approved traversal leaf remains:

`macos_stage_b_evidence_runtime._OSBackedCensusFS.list_entries -> os.scandir`.

Six explicit V7-02 singleton falsifiers cover Path.walk, another unlisted Path callable, exact harmless allowlist membership, listed traversal outside the leaf, local-wrapper propagation, and alias/import equivalence.

## 6. V7-03 closure — no scanner-only policy widening

**Author result: CLOSED_IN_CANDIDATE.**

V7 freezes the complete plan-owned `scan_production_effects` source region:

- exact octets: **14929**;
- SHA-256: `80eab8c6915a5c8d292416710e3f84327697b77d34eb2434125b622624b966a8`.

The controlled shared verifier independently:

1. verifies the approved V7 plan blob before reading the source contract;
2. extracts and hashes the exact plan-owned scanner bytes;
3. requires byte-identical implementation marker-region bytes;
4. rejects duplicate/rebound scanner definitions;
5. compiles the plan-owned bytes as the independent reference callable;
6. compares normalized code-object structure, constants, names, variable/free/cell variables, defaults, kwdefaults, and closure shape against the implementation callable;
7. parses the sole plan-owned effect-policy JSON independently;
8. executes the plan-owned reference scanner and implementation scanner over the same policy/current production-root source set and requires exact result equality;
9. independently rejects NETWORK/EFFECT_UNKNOWN and rejects PROCESS/TRAVERSAL findings outside the policy's exact allowed leaves;
10. only then permits implementation `verify_fv3` to run.

The reference truth does not call the implementation classifier as its oracle. Production roots remaining free of a widened symbol cannot make an implementation-only allowance certifiable because source/callable conformance is unconditional.

Five explicit V7-03 singleton falsifiers cover exact source region, extra safe symbol, renamed/extra safe-list constant, hidden special-case branch, and widening when the widened symbol is absent from production roots.

## 7. Adversarial falsification result

Plan-level adversarial review found the required V7 falsifiers mechanically represented and single-owned. No implementation tests were executed.

The final plan contains exactly **18** V7-only singleton nodes: 7 V7-01, 6 V7-02, 5 V7-03. Relative to V6's exact test grammar, V7 removes **0** nodes and adds exactly those 18.

The controlled verifier bodies and manifest are mutually consistent after recomputation; the plan-owned scanner source digest also recomputes exactly.

## 8. Preserved V6R-1 results

**Preserved.**

The complete §4.1 pytest 8.3.3 recorder-semantics section is byte-identical between V6 and V7.

The original V6 grammar's 942 nodes remain a strict subset of V7's grammar; no V6 node was removed.

Preserved semantics include:

- strict XPASS = failed call + exact `[XPASS(strict)]` form + no `wasxfail`;
- non-strict XPASS;
- XFAILED;
- FAILED;
- ERROR;
- SKIPPED;
- duplicate-terminal rejection;
- V5-06 hook-order-independent baseline;
- one recorder semantics shared by baseline/FV1/FV2.

## 9. Preserved V6R-2 results

**Preserved with only the accepted V7 Path-policy extension.**

Every V6 `EffectPolicy` field other than the schema value is unchanged; V7 adds only the four Path namespace fields required by V7-02.

Retained exact values:

- `os_harmless_call_allowlist=[]`;
- `asyncio_harmless_call_allowlist=[]`;
- `multiprocessing_policy=FAIL_CLOSED_IMPORT_OR_CALL`;
- `security_relevant_unlisted_call_policy=EFFECT_UNKNOWN_FAIL_CLOSED`;
- `shell_true_policy=FAIL_CLOSED`;
- `network_allowlist=[]`;
- exact three process leaves;
- exact one CensusFS traversal leaf;
- forbidden-network closure;
- unknown external import fail-closed;
- unresolved/dynamic local edge fail-closed;
- transitive local-wrapper effect propagation.

The final V7 `EffectPolicy` type has 21 fields and its field sequence equals the sole serialized V7 policy key sequence exactly.

## 10. Preserved V6R-3 results

**Preserved byte-for-byte at the machine data surfaces.**

- source-form registry: exact V6 object, 13 records, 13 unique ids;
- used source-form id set == registry id set;
- 316 construction records: exact V6 equality;
- 316 expectation records: exact V6 equality;
- no source-form id `UNKNOWN`;
- `CALLABLE_MEASURER_PARAMETER` retained;
- row160 normative hash:
  `6b5133644514246d1d83ec6a1fd8edf88e0c5c2a354a93b24fb2e35afc1a688d`;
- row160 construction-state hash:
  `377651d3599d2980a011f775116523e40942b17d6d6c80f224033a663f4e846e`;
- expected row160 result:
  `STATIC_REJECT` / `row 5 negative scan fails`;
- construction/expectation separation, oracle anti-echo, and stable-census expectation separation retained.

Also preserved: VerifiedRepositoryContext, AnchoredS1, exact-instance opaque handles, deterministic empty-origin environment, M1R one-argument classifier, RR18-2-N01 0/1/2/3, exact native serialization, 32-hop precedence, Mach-O 8/54/43, five-field N4a retained primitive, P20 closed set, row21 retained-only/no-reobservation, capability/event honesty.

## 11. Fresh test-inventory recomputation

Parsed from the final V7 §7 machine object:

- singleton nodes = **218**;
- parameter families = **24**;
- parameterized nodes = **742**;
- total nodes = **960**;
- unique nodes = **960**;
- duplicate nodes = **0**;
- V7-only added nodes relative to V6 = **18**;
- removed V6 nodes = **0**.

FV1 binds exact set equality, not count-only equality.

## 12. Fresh controlled-command manifest recomputation

Parsed from the final V7 §4.2.1 machine object:

- controlled-command records = **70**;
- unique task-step ids = **70**;
- EXACT_BYTES command records = **3**.

Exact final stdin bodies recompute as:

| Block | Octets | SHA-256 |
|---|---:|---|
| `PRETASK_BASELINE_PY` | 3741 | `988f93f310ff698872539012a0f60cc2516a4dc82a380fda425832170ef9d9b5` |
| `FV1_PY` | 1847 | `c2d804325b95e79abbcba08a2523888e6822125ca69e41aacbeb6cb64e3e217a` |
| `FV_DRIVER_PY` | 7608 | `f7672c1b3f01c99a80bd67929ce7c22b43e6c5e194b5cf6f36a4d2fb6eb8b8e5` |

All three match the serialized manifest exactly.

## 13. Fresh PRE/POST writer-set recomputation

Writer table expansion:

- Task 1–15 raw writer paths = **44**;
- Task 1–15 unique writer paths = **44**;
- serialized PRE set = **44** and exactly equals derived PRE set;
- Task 1–16 raw writer paths = **45**;
- Task 1–16 unique writer paths = **45**;
- serialized POST set = **45** and exactly equals derived POST set;
- POST-only path = `docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md`;
- duplicate writer paths = **0**.

## 14. Task graph / duplicate-writer verification

The plan contains 16 dependency records. Every dependency points backward in the declared topological order 1..16. Cycle detection result: **ACYCLIC**.

Tasks 1–15 each retain all required TDD markers:

- RED command;
- exact RED reason;
- minimal implementation;
- GREEN command;
- expected GREEN result;
- exact commit;
- exact git-add surface.

Duplicate writer ownership: **none**.

## 15. Exact changed surface from the V6 subject

The substantive candidate tree relative to `290f09b6363d963ce5b2b8cb699100f3a1ad78ba` is exactly:

1. add `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md`;
2. add `docs/agent-runs/run-20260923-gate0-rev18-plan-remediation-v7/author-final-verification.md`.

No V1–V6 plan, Revision-18 spec, ruling, owner approval, production source, test source, protected media, or runtime artifact is modified by the candidate.

The later freeze-record commit is intentionally excluded from the independent-review subject.

## 16. Improved Six-Cycle self-review

### Cycle 1 — Authority / Facts: PASS

Exact V6 predecessor, moderator convergence/intake, all three review memos, Revision-18 spec/ruling/approval and authorization state were re-resolved from the repository. Architecture-decision requirement remains NO.

State classification:

- Revision-18 authority: VERIFIED;
- V7 plan mechanics: VERIFIED author-side;
- independent V7 certification: PENDING;
- Python native closure baseline: NOT_OBSERVED;
- Generation-B eligibility: BLOCKED;
- implementation authorization: BLOCKED / NO.

### Cycle 2 — Internal Consistency: PASS

Final scans found:

- no active V6 plan path;
- no stale V6 effect-policy schema;
- no stale 942/200 V7 inventory claim;
- no `TODO`, `TBD`, `FIXME`, or `XXX`;
- exact stdin bodies equal manifest;
- exact scanner block equals declared octet/digest;
- PRE/POST writer lists equal derived sets;
- no contradictory Task-16 V7 path/phase setup remains.

### Cycle 3 — Mechanical Contract Closure: PASS

- behavior-defining verifier inputs are explicit machine data;
- canonical path + externally approved Git blob closes path-retarget bytes;
- phase is exact PRE/POST machine state;
- Path namespace default-deny is machine-carried;
- policy type == serialized object;
- scanner source/callable/reference behavior has an independent plan-owned oracle path;
- no implementation classifier is used as the reference-conformance oracle.

### Cycle 4 — Executability / TDD / Adversarial Falsification: PASS

All 18 required V7 falsifier nodes are present, uniquely named, Task-1-owned, and included in the exact 960-node grammar. Tasks 1–15 retain executable TDD sequencing. No implementation command was executed.

### Cycle 5 — Security / Evidence / Provenance / No Widening: PASS

No plan change authorizes profile-freeze measurement, venv/dependency provisioning, host inspection as evidence, build/sign, Generation B, live Stage B, provider/model activity, protected media, runtime-policy approval, or Gate promotion.

### Cycle 6 — Convergence / Minimal Next Action: PASS

Only V7-01, V7-02 and V7-03 plus mechanically necessary manifest/hash/count/prose updates were changed. Test grammar, command manifest, writer sets and DAG have been freshly recomputed. The next action is targeted independent V7 plan review of the pre-freeze substantive candidate.

## 17. Activity / authorization honesty

`PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`

`GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`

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

Repository work in this authoring turn was limited to authorized GitHub repository reads/writes for planning artifacts; no implementation/runtime/protected-media action was performed.

## Author disposition

`V7_01_STATUS=CLOSED_IN_CANDIDATE`

`V7_02_STATUS=CLOSED_IN_CANDIDATE`

`V7_03_STATUS=CLOSED_IN_CANDIDATE`

`TERMINAL_STATE=READY_FOR_INDEPENDENT_PLAN_REVIEW`
