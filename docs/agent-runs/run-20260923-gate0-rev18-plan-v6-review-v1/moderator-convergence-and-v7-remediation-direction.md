# Gate-0 Revision-18 Implementation Plan v6 — Moderator Convergence and v7 Remediation Direction

Date: 2026-09-23

## 1. Frozen v6 review subject

Reviewed subject:

`290f09b6363d963ce5b2b8cb699100f3a1ad78ba`

Plan:

`docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v6.md`

Plan blob:

`8f324fe3951b307b4f634346cff37552d2ef38d8`

Later metadata-only freeze:

- commit: `9a2be99a81eb25dbcd36f5b359cf2dfc1eb0727d`
- freeze blob: `03d7d11c5912e921efd455b1f470802a24e81a13`

The freeze commit is not the review subject.

Final approved Revision-18 design authority remains:

- design subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- ruling blob: `97c8c7e0ebddad715bf1002a44d71720965735d9`
- final owner approval commit: `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1`
- final owner approval blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`

Current authority/evidence state remains:

```
PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED
GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE

IMPLEMENTATION_AUTHORIZED = NO
PROFILE_FREEZE_MEASUREMENT_AUTHORIZED = NO
BUILD_SIGN_AUTHORIZED = NO
GENERATION_B_AUTHORIZED = NO
LIVE_STAGE_B_AUTHORIZED = NO
PROVIDER_MODEL_ACTIVITY_AUTHORIZED = NO
PROTECTED_MEDIA_AUTHORIZED = NO
```

No architecture decision is reopened by this convergence.

## 2. Reviewer integrity verification

All three reviewer branches were independently verified against the exact frozen v6 subject.

### V6R-1

- branch: `review/gate0-rev18-plan-v6-r1-recorder-stdin-v1`
- head: `3fc599180c10ca1edc3227cb3365fa3e0d92d20b`
- memo: `docs/agent-runs/run-20260923-gate0-rev18-plan-v6-review-v1/v6r-1-recorder-stdin-review.md`
- memo blob: `67155dd74664d4fbc6233a4e0c978b09a242e815`
- exactly one commit ahead / zero behind the frozen subject
- merge base exactly the frozen subject
- only the authorized memo path changed
- current branch head is exactly the reported head
- verdict: `BLOCKED`
- material finding: `V6R1-F01`

### V6R-2

- branch: `review/gate0-rev18-plan-v6-r2-effects-v1`
- head: `1e3f1cc9fc39d3ed131b090c57e81550104f2a3d`
- memo: `docs/agent-runs/run-20260923-gate0-rev18-plan-v6-review-v1/v6r-2-effect-policy-review.md`
- memo blob: `151d433117ae6e6ee4ed05f0e6b35840e575cd8c`
- exactly one commit ahead / zero behind the frozen subject
- merge base exactly the frozen subject
- only the authorized memo path changed
- current branch head is exactly the reported head
- verdict: `BLOCKED`
- material findings: `V6R2-F01`, `V6R2-F02`

### V6R-3

- branch: `review/gate0-rev18-plan-v6-r3-sourceform-v1`
- head: `9d1bf908f55931d0fc1d5a6c1e9e68b804af86d9`
- memo: `docs/agent-runs/run-20260923-gate0-rev18-plan-v6-review-v1/v6r-3-source-form-review.md`
- memo blob: `6c8b3562e3589eb97fe4d91c3509ddc994a7b9f8`
- exactly one commit ahead / zero behind the frozen subject
- merge base exactly the frozen subject
- only the authorized memo path changed
- current branch head is exactly the reported head
- verdict: `PASS`
- material findings: none

No reviewer mutated the plan, specs, rulings, source, tests, schemas, fixtures, intake, author memo, or freeze record.

## 3. Moderator verdict

`PLAN_V6_VERDICT = NEEDS_WORK`

Unique material plan blockers accepted after independent memo review and direct v6-plan inspection:

1. `V7-01` — controlled verifier identity omits behavior-defining control inputs;
2. `V7-02` — traversal default-deny policy is not namespace-complete;
3. `V7-03` — verifier does not mechanically bind scanner behavior to the sole machine policy.

`UNIQUE_MATERIAL_PLAN_FINDINGS = 3`

`ARCHITECTURE_DECISION_REQUIRED = NO`

All three are plan-level closure defects within already approved Revision-18 authority.

## 4. Accepted finding V7-01 — behavior-defining verifier inputs are not bound

Source: `V6R1-F01`.

V6 closes exact stdin bytes, argv, cwd and seven selected environment keys, but its frozen verifier programs consume additional behavior-defining environment values that are not part of the machine command identity:

- `PRETASK_BASELINE_PY` reads `G0_REV18_IMPLEMENTATION_BASE`;
- `FV1_PY` reads `G0_REV18_V6_PLAN_PATH`;
- `FV_DRIVER_PY` reads:
  - `G0_REV18_V6_PLAN_PATH`;
  - `G0_REV18_IMPLEMENTATION_BASE`;
  - `G0_REV18_VERIFY_PHASE`.

The selected-environment policy binds only:

- `GATE0_PY`
- `PYTHONPATH`
- `PATH`
- `LC_ALL`
- `LANG`
- `TZ`
- `PYTHONHASHSEED`

Therefore two executions may have identical recorded command identity while consuming different plan truth, implementation base, or PRE/POST phase.

### Required v7 closure

V7 must make every behavior-defining controller/verifier input part of one machine-checkable command identity.

At minimum:

- bind the exact authorized implementation-base SHA;
- bind the exact plan-selection input used by FV1/FV4;
- bind verification phase as an exact closed PRE/POST value;
- make START/END and FV4 validate those values;
- ensure plan selection cannot be retargeted to arbitrary alternate bytes under an otherwise identical command record;
- mechanically distinguish PRE_RECEIPT and POST_RECEIPT driver use;
- add RED tests showing mutation of each behavior-defining control input fails under identical argv/stdin.

The closure must avoid impossible self-hashing. It may use the later explicit implementation authorization / frozen approval identity as the external authority for the approved plan blob, provided that identity itself is machine-bound during the controlled run.

Do not widen this into host-history attestation.

## 5. Accepted finding V7-02 — traversal namespace default-deny is incomplete

Source: `V6R2-F01`.

V6 has strong default-deny treatment for `os.*`, `asyncio.*`, subprocess and multiprocessing, but not for the full pathlib `Path` callable namespace.

The sole policy safe-imports `pathlib` and classifies only:

- `Path.glob`
- `Path.rglob`
- `Path.iterdir`

among `Path` traversal methods.

A concrete omitted traversal-capable callable is `Path.walk`.

The future scanner would need external semantic judgment to decide that an unlisted `Path.walk` is security-relevant and should map to TRAVERSAL/EFFECT_UNKNOWN. That violates the v6 claim that scanner classification is mechanically derived from the sole machine policy.

### Required v7 closure

Do not repair only the literal `Path.walk` name.

Close the namespace/class mechanically.

V7 must freeze a machine rule that makes unlisted security-relevant `Path` callables fail closed without scanner-author judgment. A valid plan-level approach may use, for example:

- an exact harmless `Path` callable allowlist plus default-deny for every other `Path.*` callable; or
- another equally explicit machine-carried namespace rule.

Whichever representation is chosen:

- it must live in the sole `EffectPolicy` truth;
- type and serialized policy must remain exactly equivalent;
- `Path.walk` must be a positive falsifier;
- an additional unlisted `Path.*` callable must also demonstrate class-level default-deny;
- existing exact CensusFS `list_entries -> os.scandir` allowance remains the sole approved traversal leaf unless Revision-18 authority already states otherwise.

No new architecture decision is required.

## 6. Accepted finding V7-03 — no mechanical proof against scanner-only widening

Source: `V6R2-F02`.

V6 normatively says no helper or implementation module may add a scanner rule absent from the sole machine policy.

However:

- FV8 verifies machine shape/type equivalence;
- FV3 loads the policy and then trusts implementation-authored `scan_production_effects`;
- finite falsifier cases prove only their enumerated examples.

An implementation could preserve the exact policy object and all existing named tests while hard-coding an additional safe exception for an unexercised symbol. If current production roots never exercise that symbol, FV3/FV8 do not independently contradict it.

Thus the no-widening rule is stated but not mechanically certified.

### Required v7 closure

V7 must bind scanner behavior mechanically to plan-owned policy truth.

The author may choose the smallest mechanically enforceable plan representation, but it must close the class rather than add more finite examples only.

Acceptable families of closure include:

- a plan-owned executable/reference classification grammar against which implementation classification is exhaustively compared over the closed syntactic categories used by the scanner; or
- an exact plan-owned scanner implementation/source contract with independent source/AST/digest conformance verification; or
- another independent verifier that proves the implementation classifier contains no safe exception/rule absent from the sole machine policy.

Requirements:

- implementation-only safe widening must fail even when the widened symbol is absent from current production roots;
- policy-carried allowances remain the only source of scanner-safe behavior;
- the verifier must be independent of the implementation classifier it certifies;
- the closure must not require live process/network/provider activity.

Finite representative tests may remain, but they are not by themselves sufficient for this finding.

## 7. Preserved v6 closures

V7 must preserve without redesign the independently accepted v6 results.

From V6R-1:

- V6-01 pytest-8.3.3 strict/non-strict XPASS closure;
- V5-06 hook-order-independent recorder/baseline closure;
- exact three stdin body extraction law;
- exact stdin body bindings:
  - `PRETASK_BASELINE_PY`: 3741 octets,
    `988f93f310ff698872539012a0f60cc2516a4dc82a380fda425832170ef9d9b5`
  - `FV1_PY`: 1183 octets,
    `71c2dc7755156b008b639c9805bc3487c4958bd9be66e0d049265055d031f39b`
  - `FV_DRIVER_PY`: 916 octets,
    `e95cac418661c273caab9157bdf17d51f8e9a952f386122dd47bcad25edd69d4`
- v6 inventory arithmetic as reviewed:
  - singleton = 200
  - parameter families = 24
  - parameterized = 742
  - total = 942
  - duplicates = 0
- V5-09 PRE/POST path closure:
  - PRE = 44
  - POST = 45
  - only POST-only path = implementation receipt.

Important: because v7 will add plan-owned tests for the accepted findings, the v7 test inventory MUST be freshly recomputed. Do not hard-code 942 as the v7 total unless recomputation still yields it.

From V6R-2:

- exact `EffectPolicy` / serialized-object field equality principle;
- `os_harmless_call_allowlist=[]`;
- `asyncio_harmless_call_allowlist=[]`;
- `multiprocessing_policy=FAIL_CLOSED_IMPORT_OR_CALL`;
- `security_relevant_unlisted_call_policy=EFFECT_UNKNOWN_FAIL_CLOSED`;
- exact three process leaves;
- forbidden-network closure;
- unknown-external and unresolved-dynamic fail-closed rules;
- local-wrapper fixed-point propagation;
- shell-true fail-closed behavior.

From V6R-3:

- V6-04 source-form registry closure;
- exact 13-entry registry;
- used-id set == registry-id set;
- `CALLABLE_MEASURER_PARAMETER` row-160 source form;
- row160 normative hash:
  `6b5133644514246d1d83ec6a1fd8edf88e0c5c2a354a93b24fb2e35afc1a688d`;
- row160 expected outcome remains `STATIC_REJECT` / `row 5 negative scan fails`;
- expectation separation;
- preserved VerifiedRepositoryContext, AnchoredS1, opaque-handle, M1R, RR18-2-N01, native serialization, 32-hop precedence, Mach-O 8/54/43, five-field N4a, P20, row21 and capability/event closures.

## 8. V7 scope rule

Create exactly one v7 implementation-plan successor from the frozen v6 review subject:

`290f09b6363d963ce5b2b8cb699100f3a1ad78ba`

Do not mutate v1-v6.

Close only:

- V7-01;
- V7-02;
- V7-03;

plus directly necessary inventory/manifest/count/path updates.

Do not reopen:

- Option A;
- A2R;
- M1R;
- C²;
- evidence classes;
- P19/P20;
- retained N4a shape;
- source-form architecture;
- unrelated Revision-18 architecture.

Recompute mechanically:

- complete planned-test inventory;
- duplicate count;
- allowed-command manifest if its machine shape changes;
- PRE/POST writer sets;
- task graph and writer ownership.

Perform the improved Six-Cycle self-review before freezing the v7 candidate.

Stop after author verification at:

`READY_FOR_INDEPENDENT_PLAN_REVIEW`

No implementation or restricted runtime activity is authorized.

## 9. Required v7 review strategy

After v7 author freeze, do not launch another general review wave.

Use only targeted certification of the three accepted v6-review blockers plus preserved-closure regression.

The next review portfolio should be the smallest one that independently covers:

1. control-input/command-identity closure;
2. effect-policy namespace completeness + scanner-policy conformance;
3. preserved row160/source-form and prior accepted closures as regression-only checks.

Do not add a fourth/general reviewer unless new evidence demonstrates an independent load-bearing question.

## 10. Preserved authority state

```
REV18_DESIGN_STATUS                         = OWNER_APPROVED
FAILED_PLAN_V6_SUBJECT                      = 290f09b6363d963ce5b2b8cb699100f3a1ad78ba
FAILED_PLAN_V6_BLOB                         = 8f324fe3951b307b4f634346cff37552d2ef38d8
PLAN_V6_VERDICT                             = NEEDS_WORK
UNIQUE_MATERIAL_PLAN_FINDINGS               = 3
ARCHITECTURE_DECISION_REQUIRED              = NO
IMPLEMENTATION_AUTHORIZED                   = NO
IMPLEMENTATION_EXECUTED                     = NO
PYTHON_NATIVE_CLOSURE_BASELINE              = NOT_OBSERVED
GENERATION_B_ELIGIBILITY                    = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE
PROFILE_FREEZE_MEASUREMENT_AUTHORIZED       = NO
BUILD_SIGN_AUTHORIZED                       = NO
GENERATION_B_AUTHORIZED                     = NO
LIVE_STAGE_B_AUTHORIZED                     = NO
PROVIDER_MODEL_ACTIVITY_AUTHORIZED          = NO
PROTECTED_MEDIA_AUTHORIZED                  = NO
```
