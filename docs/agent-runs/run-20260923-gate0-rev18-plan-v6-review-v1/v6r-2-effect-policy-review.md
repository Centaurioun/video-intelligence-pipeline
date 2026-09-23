# Gate-0 Revision-18 Plan V6 — V6R-2 Effect-Policy / Default-Deny Review

**Role:** `V6R-2` — independent effect-policy/default-deny reviewer  
**Review mode:** strict review-only  
**Date:** 2026-09-23  
**Branch:** `review/gate0-rev18-plan-v6-r2-effects-v1`  
**Frozen review subject:** `290f09b6363d963ce5b2b8cb699100f3a1ad78ba`  
**Reviewed plan:** `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v6.md`  
**Required/recomputed plan blob:** `8f324fe3951b307b4f634346cff37552d2ef38d8`

This memo is an independent bounded falsification review of V6-02 only. It does not implement or remediate the plan, reopen general Revision-18 architecture, authorize runtime activity, or upgrade evidence state.

## 1. Frozen identity verification

Independent GitHub resolution established:

- review subject = `290f09b6363d963ce5b2b8cb699100f3a1ad78ba`;
- plan at that subject = `8f324fe3951b307b4f634346cff37552d2ef38d8`;
- author final-verification memo = `896ae51ffa82200cdb54de22438347d54367f37b`;
- later freeze commit = `9a2be99a81eb25dbcd36f5b359cf2dfc1eb0727d`;
- freeze record blob = `03d7d11c5912e921efd455b1f470802a24e81a13`;
- subject -> freeze is exactly one ahead-only metadata commit adding only the freeze record;
- failed V5 plan at its frozen subject resolves to blob `7df69992b520def485eb4a1cda6b7f0fe8982fdd`;
- V5 subject -> V6 subject is ahead-only with merge base exactly the V5 subject.

The freeze commit was not substituted for the review subject.

## 2. Authority read

Read and checked the current repository bootstrap/handoff surfaces:

- `AGENTS.md`;
- `docs/INDEX.md`;
- `docs/project/00_PROJECT_CHARTER.md`;
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`;
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
- `docs/project/STATE_MAINTENANCE_PROTOCOL.md`.

Read completely:

- V6 moderator intake at `3b7fc3157419e3c34d69c8b6553c842b594c9b39`, blob `e9819950d80532641617083ae729956295539280`;
- V5 moderator convergence at `35fcf85b8a3c4858b6613d2d2ab6516de2e61a90`, blob `50cdb498c1646e7d6a4a0d09a64f031345534c17`.

Independently resolved approved Revision-18 authority:

- design subject `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`;
- spec blob `21e651503bff6dc2b369ad45923d16a3af8adf1c`;
- ruling blob `97c8c7e0ebddad715bf1002a44d71720965735d9`;
- final owner-approval commit `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1`;
- final owner-approval blob `3f6230e8663e4267eddf7cada1608ea5396708b2`.

The governing state remains `PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`, `GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`, and implementation/runtime/build/sign/profile-freeze/Generation-B/live-Stage-B/provider/protected-media authority remains absent.

## 3. Extracted `EffectPolicy` machine fields

Mechanical extraction from the frozen §5.2 machine type produced exactly 17 ordered fields:

1. `schema: Literal['G0_REV18_V6_EFFECT_POLICY_V1']`
2. `production_roots: tuple[str, ...]`
3. `safe_import_prefixes: tuple[str, ...]`
4. `forbidden_network_prefixes: tuple[str, ...]`
5. `process_effect_rules: tuple[str, ...]`
6. `traversal_effect_rules: tuple[str, ...]`
7. `os_harmless_call_allowlist: tuple[str, ...]`
8. `asyncio_harmless_call_allowlist: tuple[str, ...]`
9. `multiprocessing_policy: Literal['FAIL_CLOSED_IMPORT_OR_CALL']`
10. `allowed_process_leaves: tuple[str, ...]`
11. `allowed_traversal_leaf: str`
12. `local_module_call_resolution_policy: str`
13. `unresolved_dynamic_local_edge_policy: Literal['FAIL_CLOSED']`
14. `unknown_external_import_policy: Literal['FAIL_CLOSED']`
15. `security_relevant_unlisted_call_policy: Literal['EFFECT_UNKNOWN_FAIL_CLOSED']`
16. `shell_true_policy: Literal['FAIL_CLOSED']`
17. `network_allowlist: tuple[str, ...]`

FV8 is specified to compare exact field names, order, types and frozen state.

## 4. Extracted serialized-policy fields

Mechanical parsing of the sole §10.3 serialized object `G0_REV18_V6_EFFECT_POLICY_V1` produced exactly the same 17 keys in exactly the same order.

Critical values independently extracted:

- `os_harmless_call_allowlist = []`;
- `asyncio_harmless_call_allowlist = []`;
- `multiprocessing_policy = FAIL_CLOSED_IMPORT_OR_CALL`;
- `unresolved_dynamic_local_edge_policy = FAIL_CLOSED`;
- `unknown_external_import_policy = FAIL_CLOSED`;
- `security_relevant_unlisted_call_policy = EFFECT_UNKNOWN_FAIL_CLOSED`;
- `shell_true_policy = FAIL_CLOSED`;
- `network_allowlist = []`.

The exact three process leaves are:

1. `macos_stage_b_evidence_git._run_git`;
2. `macos_stage_b_evidence_boundary._run_stage_b_build_process`;
3. `macos_stage_b_evidence_s8._run_codesign_entitlements`.

The exact bounded traversal leaf is:

`macos_stage_b_evidence_runtime._OSBackedCensusFS.list_entries -> os.scandir`.

## 5. Exact equality result

**PASS at representation/load-contract level.**

- machine field count = 17;
- serialized field count = 17;
- names = exact;
- order = exact;
- serialized JSON arrays are compatible with the frozen tuple fields;
- literal-valued fields carry the required literal values;
- no second occurrence of the policy schema defines a second serialized normative policy;
- `OS_HARMLESS_CALL_ALLOWLIST` and `ASYNCIO_HARMLESS_CALL_ALLOWLIST` are explicitly only projections of the machine fields, not independent policy sources.

`effect_policy_from_mapping` is normatively specified to require exact names/order and exact plan-owned values before construction. Therefore missing, extra and renamed fields are rejected by contract. The concrete meta-test exercises deletion of `shell_true_policy` and rename of `local_module_call_resolution_policy`; the exact-loader rule also makes an inserted extra key invalid.

## 6. Process-policy analysis

**PASS for the machine policy itself.**

The serialized process rules are exactly:

- `subprocess.*`;
- `os.system`;
- `os.popen`;
- `os.posix_spawn`;
- `os.posix_spawnp`;
- `os.fork`;
- `os.forkpty`;
- `os.spawn*`;
- `os.exec*`;
- `asyncio.create_subprocess_exec`;
- `asyncio.create_subprocess_shell`.

The plan additionally freezes:

- any `subprocess.*` callable as PROCESS, including direct-import aliases;
- all unlisted `os.*` callables as EFFECT_UNKNOWN/fail-closed because the `os` harmless allowlist is empty;
- all unlisted `asyncio.*` callables as EFFECT_UNKNOWN/fail-closed because its harmless allowlist is empty;
- `multiprocessing` import or call as fail-closed.

Therefore forgotten literal `os.*` process names do not silently pass. `os.posix_spawn`, `os.fork`, asyncio subprocess creation and multiprocessing are specifically covered. Only the exact three process leaves are present in machine policy.

Static eligibility of those leaves does not constitute current execution/build/sign authority.

## 7. Network-policy analysis

**PASS for the frozen required network cases.**

The forbidden network prefix set is explicit and the network allowlist is empty. §10.3 requires import and alias normalization before classification, and a forbidden-network-prefix import/call is NETWORK. Unknown external imports fail closed. Local wrapper effects propagate to fixed point.

Accordingly:

- direct forbidden import -> fail closed;
- aliased forbidden import -> same classification;
- local wrapper -> network leaf -> propagated NETWORK;
- unknown external package import -> fail closed.

No live provider/cloud action is required or authorized by these checks.

## 8. Traversal-policy analysis

**BLOCKED — V6R2-F01.**

The exact traversal table is:

- `os.walk`;
- `os.fwalk`;
- `os.scandir`;
- `os.listdir`;
- `glob.glob`;
- `glob.iglob`;
- `Path.glob`;
- `Path.rglob`;
- `Path.iterdir`.

The exact approved traversal leaf is only the CensusFS `list_entries -> os.scandir` edge, so every listed traversal outside that leaf is correctly fail-closed.

However the process-class repair is not mirrored for the full `pathlib.Path` traversal namespace. `pathlib` is an allowed safe import prefix, but there is no `pathlib_harmless_call_allowlist`, no `Path.*` default-deny rule, and no other machine field defining the closed set of `Path` callables that are security-relevant. The plan contains no `Path.walk` rule. Mechanical application of the serialized lists yields no machine category for that omitted traversal-capable `Path` callable, whereas `os.getpid` and any omitted `asyncio.*` callable are explicitly routed to EFFECT_UNKNOWN.

The generic `security_relevant_unlisted_call_policy` does not close this by itself because the machine policy does not define how a future scanner determines that an unlisted safe-imported `Path` callable is "security relevant". That determination is exactly the scanner-author judgment V6-02 claims to eliminate.

This is a material default-deny completeness defect, not a request for a different representation.

## 9. Local-call / transitive-effect analysis

**PASS for the expressly frozen cases.**

The machine-carried `local_module_call_resolution_policy` requires:

- `Import` and `ImportFrom` resolution under the production roots;
- module and direct-import alias normalization;
- function-level local call edges;
- fixed-point propagation of PROCESS/NETWORK/TRAVERSAL/EFFECT_UNKNOWN.

The policy separately freezes unresolved/dynamic local edges and unknown external imports to fail closed.

Thus the required cases are single-valued:

- wrapper -> process leaf -> PROCESS propagates;
- wrapper -> wrapper -> process leaf -> PROCESS propagates to fixed point;
- local import alias -> process surface -> normalized;
- unresolved dynamic local call -> fail closed;
- unknown external boundary -> fail closed.

## 10. Adversarial falsification matrix

| Falsifier | Frozen result | Review |
|---|---|---|
| delete `shell_true_policy` | loader/FV3 rejects | PASS |
| rename `local_module_call_resolution_policy` | loader/FV3 rejects | PASS |
| insert extra policy key | exact field/order/value loader rejects | PASS |
| omit required machine field but retain prose | loader rejects before scan | PASS |
| `os.posix_spawn` | PROCESS | PASS |
| `os.fork` | PROCESS | PASS |
| subprocess direct-import alias | PROCESS | PASS |
| unlisted `os.getpid` | EFFECT_UNKNOWN + fail closed | PASS |
| multiprocessing import/call | fail closed | PASS |
| `asyncio.create_subprocess_exec` | PROCESS | PASS |
| `asyncio.create_subprocess_shell` | PROCESS / not an allowed leaf | PASS |
| forbidden network direct import | NETWORK + fail closed | PASS |
| forbidden network aliased import | same after alias normalization | PASS |
| local wrapper -> network/process/traversal effect | fixed-point propagation | PASS |
| unknown external import | fail closed | PASS |
| listed `Path.rglob` outside CensusFS leaf | TRAVERSAL + fail closed | PASS |
| omitted traversal-capable `Path.walk` | no closed machine classification route | **FAIL — F01** |
| unresolved dynamic local edge | fail closed | PASS |
| subprocess `shell=True` | fail closed | PASS |
| implementation adds an unlisted scanner-safe exception while preserving policy object | not mechanically rejected by FV8/FV3 in all cases | **FAIL — F02** |

## 11. Scanner-author-widening analysis

**BLOCKED — V6R2-F02.**

V6 states normatively that no prose/helper/implementation module may add a scanner rule absent from the sole policy and Task 1 says to implement no scanner-authored fallback/safe list. That is necessary, but the frozen verification architecture does not mechanically prove it.

The gap is specific:

1. FV8 verifies the `EffectPolicy` type/interface shape and other §5 machine shapes; it does not verify the implementation body of the scanner against a plan-owned executable/reference classification grammar.
2. FV3 loads the exact policy but then depends on the future implementation-authored `scan_production_effects` to classify production roots.
3. The synthetic falsifiers are finite representatives. They prove the named cases but cannot prove absence of an additional implementation-only safe exception for an unexercised symbol.
4. Therefore a scanner implementation can preserve the exact 17-field policy, pass `effect_policy_from_mapping`, preserve all interface shapes, reject the named `os.getpid`/process/network/traversal cases, yet hard-code one additional untested safe allowance. If the production roots do not exercise that symbol, FV3 has no independent contradictory oracle.

That means the claim "no scanner-author widening" is normative but not mechanically closed by the verifier. This directly satisfies the assigned materiality example: an implementation can widen effect policy without verifier detection.

F01 gives a concrete place where such author discretion is already required; F02 is the independent verifier-binding defect that allows an implementation-only widening to escape mechanical certification.

## 12. Preserved-authority regression result

**PASS. No Revision-18 architecture regression observed in the reviewed V6-02 changes.**

The V6 plan explicitly preserves the Revision-18 DAG and states that V6 closure changes do not alter Option-A/A2R/M1R, C², evidence vocabulary, P19/P20, the five-field N4a retained primitive, or runtime authority. FV6 pins the exact Revision-18 spec/ruling/owner blobs and historical plans.

Independent authority reads also preserve:

- Option A / A2R / M1R owner decisions;
- C² no-amendment state;
- assertion-level evidence classes;
- P19/P20 semantics and closed two-mode retention model;
- five-field N4a primitive;
- `PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`;
- `GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`;
- no implementation/profile-freeze/build/sign/Generation-B/live-Stage-B/provider/protected-media authority.

No static scanner allowance is interpreted here as measured runtime evidence.

## 13. Material findings

### V6R2-F01 — traversal default-deny policy is not namespace-complete

**Severity:** material / blocking  
**Class:** V6-02 machine-policy completeness / scanner-author discretion

`pathlib` is safe-imported, but only three named `Path` traversal methods are machine-classified. Unlike `os` and `asyncio`, there is no closed harmless allowlist plus unlisted-call default-deny for the `Path` namespace. An omitted traversal-capable `Path` callable therefore requires scanner-author semantic judgment to reach `security_relevant_unlisted_call_policy`.

### V6R2-F02 — verifier does not mechanically bind scanner behavior to the sole policy

**Severity:** material / blocking  
**Class:** V6-02 no-widening verification closure

The plan forbids implementation-authored policy widening, but FV8 checks shape and FV3 trusts the implementation scanner. Finite synthetic cases do not establish that the scanner contains no additional safe exception. A policy-preserving scanner-body widening can therefore evade mechanical detection when not exercised by the frozen cases/production roots.

Both findings are correctable within approved Revision-18 authority.

`ARCHITECTURE_REOPEN_REQUIRED=NO`.

## 14. Nonblocking observations

1. The 17-field type/serialized-object equality is mechanically strong and is a real improvement over V5.
2. The exact empty `os` and `asyncio` harmless allowlists successfully close the original `os.posix_spawn` class of forgotten-process-name defect.
3. The concrete meta-test explicitly exercises delete and rename rather than extra-key insertion, but the exact names/order/values loader contract already rejects extras; this is not a material gap.
4. Encoding `local_module_call_resolution_policy` as one exact string is not by itself a blocker for the specific Import/ImportFrom/alias/local-edge/fixed-point cases because those required behaviors are explicitly frozen.

## 15. Verdict

`VERDICT=BLOCKED`

`MATERIAL_FINDING_COUNT=2`

`MATERIAL_FINDING_IDS=V6R2-F01,V6R2-F02`

`ARCHITECTURE_REOPEN_REQUIRED=NO`

Activity state:

`IMPLEMENTATION_AUTHORIZED=NO`  
`IMPLEMENTATION_EXECUTED=NO`  
`RESTRICTED_RUNTIME_ACTIVITY_EXECUTED=NO`

Terminal reviewer state: `REVIEW_COMPLETE`.
