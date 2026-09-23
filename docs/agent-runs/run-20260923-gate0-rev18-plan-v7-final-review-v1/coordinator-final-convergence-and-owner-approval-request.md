# Gate-0 Revision-18 Implementation Plan V7 — Coordinator Final Convergence and Owner Approval Request

Date: 2026-09-23

## 1. Review mode

This is the coordinator's direct final mechanical review of the frozen V7 implementation-plan candidate.

Per current owner direction, no additional multi-reviewer certification wave is opened. The purpose is to end the planning/review loop unless a concrete load-bearing defect remains.

This review does not authorize implementation or restricted runtime activity.

## 2. Frozen V7 candidate

Review subject:

`bd8ddce2eb024d927b2c8715d8545105479ae01c`

Plan:

`docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md`

Plan blob:

`aad90adfedd616eee25b8302ce4f937130462bd6`

Author verification memo blob:

`0d969a3c33e783c664a3db88c4e4ad9968306438`

Metadata-only freeze commit:

`7c82d2fac872c4e08b6490eb1c1a3cf33a9b10a9`

Freeze blob:

`32c3a6c492673d1769db06db8851cb249aa370bf`

The freeze commit is not substituted for the review subject.

V6 predecessor:

`290f09b6363d963ce5b2b8cb699100f3a1ad78ba`

Failed V6 plan blob:

`8f324fe3951b307b4f634346cff37552d2ef38d8`

Binding V6 moderator convergence:

- commit: `f7fb6ecc60ea0b135f7bde87c301f2f47309060f`
- blob: `b49b59c505382a27eaadb4918d96fe49c72166a1`

Final approved Revision-18 authority remains:

- design subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- ruling blob: `97c8c7e0ebddad715bf1002a44d71720965735d9`
- owner approval blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`

## 3. Lineage / change-surface verification

Independent GitHub verification established:

- V6 subject -> V7 review subject is ahead-only;
- merge base is exactly the V6 review subject;
- V7 review subject changes only:
  - V7 plan;
  - V7 author-verification memo;
- V7 subject -> freeze is exactly one metadata-only commit adding only the candidate-freeze record;
- the V7 branch head equals the reported freeze commit.

No source/test/schema implementation was executed or committed by the V7 author.

## 4. V7-01 — control-input closure

`V7_01_STATUS = CLOSED_FOR_PLANNING`

V7 adds exact machine-carried `control_inputs` to `CommandLedgerEvent` and exact `required_control_keys` to `AllowedControlledCommand`.

The plan-owned control-input policy freezes:

- `G0_REV18_IMPLEMENTATION_BASE`;
- `G0_REV18_V7_PLAN_PATH`;
- `G0_REV18_APPROVED_PLAN_BLOB`;
- `G0_REV18_VERIFY_PHASE`.

Required-key projection is task-step-specific:

- PRETASK baseline capture binds implementation base;
- FV1 binds canonical V7 plan path + externally approved V7 plan blob;
- shared FV driver binds plan path + approved plan blob + implementation base + PRE/POST phase;
- all other controlled commands require no control inputs.

FV1 and the shared driver independently compute Git blob identity from the canonical V7 plan bytes before consuming plan-derived truth.

FV4 requires exact START/END equality and rejects missing/extra/reordered/mutated control inputs.

The planned V7 test set includes explicit rejection for:

- changed implementation base under identical argv/stdin;
- changed plan path;
- canonical path with wrong bytes;
- PRE/POST phase mutation;
- START/END mismatch;
- missing required control input;
- extra control input.

The original V6R1-F01 root cause is mechanically closed.

## 5. V7-02 — Path namespace default-deny closure

`V7_02_STATUS = CLOSED_FOR_PLANNING`

The sole `EffectPolicy` machine type and serialized policy now contain exactly 21 fields in identical order.

New Path-policy fields are machine-carried:

- `path_harmless_call_allowlist`;
- `path_constructor_policy`;
- `path_binding_resolution_policy`;
- `path_unlisted_callable_policy`.

Exact harmless Path callables are limited to lexical operations:

- `Path.as_posix`
- `Path.is_absolute`
- `Path.joinpath`
- `Path.relative_to`
- `Path.with_name`
- `Path.with_suffix`

Every other normalized `Path.*` callable not already classified by the explicit traversal table is EFFECT_UNKNOWN/fail-closed.

`Path.walk` and another unlisted Path callable are explicit plan-owned falsifiers.

Alias/direct-import/local-wrapper behavior is also covered.

Existing process/network/default-deny properties remain preserved:

- os harmless allowlist empty;
- asyncio harmless allowlist empty;
- multiprocessing fail closed;
- network allowlist empty;
- exact three approved process leaves;
- exact CensusFS `list_entries -> os.scandir` traversal leaf;
- shell-true fail closed;
- unknown external / unresolved dynamic local edges fail closed.

The original V6R2-F01 root cause is mechanically closed.

## 6. V7-03 — scanner-policy conformance closure

`V7_03_STATUS = CLOSED_FOR_PLANNING`

V7 introduces an exact plan-owned scanner source contract rather than relying only on finite behavior examples.

Independent extraction using the plan's final-LF-inclusive byte law recomputed:

- scanner source octets: `14929`;
- scanner SHA-256:
  `80eab8c6915a5c8d292416710e3f84327697b77d34eb2434125b622624b966a8`.

The shared controlled FV driver independently:

- extracts scanner bytes from the already blob-verified V7 plan;
- checks the exact implementation marker region byte-for-byte;
- requires exactly one top-level `scan_production_effects` definition with no rebinding;
- compares normalized callable code-object identity;
- rejects unexpected defaults/closures;
- compiles the plan-owned scanner as an independent reference callable;
- compares implementation/reference results under the sole machine policy;
- independently enforces allowed process/traversal leaves;
- performs those checks before relying on implementation `verify_fv3`.

Plan-owned tests explicitly reject:

- extra safe symbol;
- renamed/extra safe-list indirection;
- hidden special-case branch;
- scanner widening even when the widened symbol is absent from production roots.

The verifier no longer depends solely on the implementation classifier as its own oracle.

The original V6R2-F02 root cause is mechanically closed.

## 7. Independent mechanical recomputation

### Planned test inventory

V7:

- singleton nodes: 218
- parameter families: 24
- parameterized nodes: 742
- total nodes: 960
- unique nodes: 960
- duplicate nodes: 0

Direct V6-vs-V7 set comparison:

- V6 nodes: 942
- V7 nodes: 960
- removed V6 nodes: 0
- added V7 remediation nodes: 18

Thus V7 is an exact additive 18-node successor with no planned-test regression.

### Controlled-command manifest

- records: 70
- unique task-step ids: 70
- duplicates: 0
- EXACT_BYTES commands: 3

Independent here-doc extraction recomputed:

- `PRETASK_BASELINE_PY`:
  - 3741 octets
  - SHA-256 `988f93f310ff698872539012a0f60cc2516a4dc82a380fda425832170ef9d9b5`
- `FV1_PY`:
  - 1847 octets
  - SHA-256 `c2d804325b95e79abbcba08a2523888e6822125ca69e41aacbeb6cb64e3e217a`
- `FV_DRIVER_PY`:
  - 7608 octets
  - SHA-256 `f7672c1b3f01c99a80bd67929ce7c22b43e6c5e194b5cf6f36a4d2fb6eb8b8e5`

### Writer/path closure

- PRE paths: 44 / 44 unique
- POST paths: 45 / 45 unique
- PRE-only: none
- POST-only:
  `docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md`
- Task-1..16 writer table: 16 rows
- unique writer paths: 45
- duplicate writer ownership: 0

### Task graph

- tasks: 16
- all declared dependency edges point backward in topological order 1..16
- acyclic: YES

## 8. Preserved V6R-3 closure

The V6 source-form registry is structurally unchanged in V7:

- schema retained;
- records: 13;
- unique source-form ids: 13;
- V6/V7 registry JSON equality: exact.

Row `REV18-ADV-160` remains:

- normative hash:
  `6b5133644514246d1d83ec6a1fd8edf88e0c5c2a354a93b24fb2e35afc1a688d`;
- source form:
  `CALLABLE_MEASURER_PARAMETER`;
- observer:
  `observe_callable_measurer_parameter`;
- governing callable:
  `measure_and_handoff_n4a`.

No source-form/row160 redesign occurred.

## 9. Nonblocking editorial observations

Two stale/format-only observations were found.

### NB-01 — stale prose phrase

One early future-implementation precondition still says:

`the exact approved v5 plan blob`

The operative V7 machine contracts, control-input policy, FV1/shared driver and Task-16 environment all bind the externally approved **V7** plan blob.

No V5-plan-blob control field exists and no machine verifier consumes such a value.

This is classified NONBLOCKING editorial residue. The eventual Codex implementation handoff must explicitly bind the approved V7 plan blob and must not interpret this stale phrase as authority to use V5.

### NB-02 — duplicated heading text

The §4.2.1 heading text is duplicated inline once.

This has no machine-contract or implementation semantic effect and is NONBLOCKING.

No further plan revision is justified by either note.

## 10. Coordinator final verdict

`PLAN_V7_COORDINATOR_FINAL_REVIEW = PASS`

`MATERIAL_FINDING_COUNT = 0`

`V7_01 = CLOSED`

`V7_02 = CLOSED`

`V7_03 = CLOSED`

`ARCHITECTURE_REOPEN_REQUIRED = NO`

`ADDITIONAL_PLAN_REVIEW_WAVE_REQUIRED = NO`

The planning/review phase should not be extended for additional certification-only cycles.

The next action is owner FINAL IMPLEMENTATION-PLAN APPROVAL.

This approval is approval of the implementation plan only. It is not by itself authorization for profile-freeze measurement, build/sign, Generation B, live Stage B, provider/model activity, protected media, runtime-policy approval or Gate promotion.

## 11. Preserved authority state

```
REV18_DESIGN_STATUS                         = OWNER_APPROVED
FINAL_PLAN_SUBJECT                          = bd8ddce2eb024d927b2c8715d8545105479ae01c
FINAL_PLAN_BLOB                             = aad90adfedd616eee25b8302ce4f937130462bd6
PLAN_V7_COORDINATOR_FINAL_REVIEW            = PASS
MATERIAL_FINDING_COUNT                      = 0
ARCHITECTURE_REOPEN_REQUIRED                = NO
ADDITIONAL_PLAN_REVIEW_WAVE_REQUIRED        = NO

PYTHON_NATIVE_CLOSURE_BASELINE              = NOT_OBSERVED
GENERATION_B_ELIGIBILITY                    = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE

IMPLEMENTATION_AUTHORIZED                   = NO
IMPLEMENTATION_EXECUTED                     = NO
PROFILE_FREEZE_MEASUREMENT_AUTHORIZED       = NO
BUILD_SIGN_AUTHORIZED                       = NO
GENERATION_B_AUTHORIZED                     = NO
LIVE_STAGE_B_AUTHORIZED                     = NO
PROVIDER_MODEL_ACTIVITY_AUTHORIZED          = NO
PROTECTED_MEDIA_AUTHORIZED                  = NO
```

## 12. Owner decision requested

Requested decision:

`FINAL IMPLEMENTATION-PLAN APPROVAL`

If approved, the next coordinator action is to apply the improved Six-Cycle once to the Codex implementation handoff and produce the final implementation prompt bound to this exact V7 plan subject/blob and the later separately explicit implementation authorization boundary.
