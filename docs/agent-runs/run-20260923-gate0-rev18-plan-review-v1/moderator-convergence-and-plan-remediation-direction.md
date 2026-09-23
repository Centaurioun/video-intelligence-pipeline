# Gate-0 Revision-18 Successor Implementation Plan — Moderator Convergence and Remediation Direction

Date: 2026-09-23

## 1. Frozen review subject

Reviewed plan subject:

`483baf4bdb055111b9ff8e6f57b1a24106314a7e`

Plan:

`docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan.md`

Plan blob:

`18ba38319aa67ed0995cb2cc3f8d04937f188dcc`

Approved Revision-18 design authority remains:

- design subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- ruling blob: `97c8c7e0ebddad715bf1002a44d71720965735d9`
- final owner approval commit: `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1`
- final owner approval blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`

Historical frozen plan blob `827ad4e19f56812562dc93376a36f33204800a8d` remains historical/reference-only.

## 2. Independent-review integrity

All three reviewer branches were independently verified by the moderator.

Each branch:

- has merge base exactly `483baf4bdb055111b9ff8e6f57b1a24106314a7e`;
- is exactly one commit ahead / zero behind;
- changes only its authorized memo;
- preserves the plan blob exactly at `18ba38319aa67ed0995cb2cc3f8d04937f188dcc`.

Verified reviewer memo blobs:

- PR18-1: `e0f7ae1a1c3f4476732a7a8eae21f74cf5c5e831`
- PR18-2: `732e15a5365efa693b9cd2ab53fa7a0120507666`
- PR18-3: `2221c27daf6f430638177dc11c639a8f48e670a1`

No reviewer mutated the plan/spec/code.

## 3. Moderator verdict

`PLAN_VERDICT = NEEDS_WORK`

All reviewer findings were read in full and checked against the frozen plan and approved Revision-18 specification.

There are:

- **16 unique material plan blockers**;
- **2 valid nonblocking plan ambiguities**;
- **0 architecture-decision findings**.

One material issue is duplicated across lanes:

`PR18-1-F03 == PR18-3-F06`

Both identify the same missing executable Tier-1 row-21 retained-evidence re-verification contract.

No reviewer finding justifies reopening Revision 18, changing Option A/A2R/M1R, changing C², adding a DAG node/evidence class/P19 class/P20 mode, or taking a new owner architecture decision.

## 4. Accepted material blockers

### M01 — exact P2 generation-identity implementation contract missing

Source: `PR18-1-F01`.

The plan does not mechanically bind generation identity to the approved four inputs:

`base_controller_commit`,
`applicable_spec_blob`,
`applicable_plan_blob`,
`generation_ordinal`.

It also omits the exact §7.2 source for `applicable_plan_blob`:

`docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`

at the future controller commit, and the exact ordinal rule.

Repair is plan-only.

### M02 — positive P6/N5 extraction implementation path missing

Source: `PR18-1-F02`.

The plan has negative anti-retargeting coverage and S8 post-capture semantics but does not define the positive production interface that carries the exact N4a generation-scoped transient sealed application into N5's operational:

`codesign -d --entitlements :-`

and returns exact S8 bytes.

The repair must preserve the rule that no caller/producer path selects the N5 subject and tests must not execute real `codesign`.

### M03 — Tier-1 row 21 semantic test contract missing

Sources: `PR18-1-F03`, duplicate `PR18-3-F06`.

A repaired plan must explicitly test later retained-evidence re-verification from B/S13/parent-S7, including exact retained S8, exact S1, reconstructed §10.3 expected policy, type-strict P7/P8, and negative assertions that this is not historical host re-observation, historical-B1-as-gate, or `codesign` re-execution.

### M04 — Task-2 `make_thin_arm64` test helper undefined

Source: `PR18-2-F01`.

The helper appears in a RED example but has no actual definition/ownership in the frozen plan. The earlier author intention to define it did not land in the frozen candidate.

### M05 — Task 4 consumes Task-5 Git primitives while scheduled in parallel

Source: `PR18-2-F02`.

Task 4 must depend on Task 5 (or equivalent explicit Git interface producer) before authority-arm and prior-committed-S10 resolution.

### M06 — Task 9 omits dependency on S7 producer

Source: `PR18-2-F03`.

Task 9 must consume Task 7 because P5a requires `parent(B)=S7`.

### M07 — Task 12 ↔ Task 13 Tier-1/S11 cycle

Source: `PR18-2-F04`.

Task 12 records Tier-1 state in S11 while Task 13 first defines the evaluator and itself depends on Task 12.

Repair must remove the cycle without changing the spec. A permissible plan-level pattern is to define the shared Tier-1 result/state data type before both tasks, let Task 12 implement result serialization over an injected already-computed typed state, and let Task 13 implement the evaluator using Task-12 result primitives where required. The repaired graph must remain acyclic.

### M08 — load-bearing interfaces are underspecified

Source: `PR18-2-F05`.

At minimum close exact callable/type signatures for:

- S7 create/verify outputs;
- P19 resolution;
- P20 assignment;
- Tier-1 state/result type;
- Tier-1 evaluator inputs/outputs.

Fresh implementers must not invent incompatible representations.

### M09 — N4a-to-shell build adapter interface missing

Source: `PR18-2-F06`.

The shell-side variables are named but the Python-side origin-preserving invocation contract is not.

Repair must state the exact production adapter location/signature, how exact frozen S2 becomes the signer input, how the verifier-owned sealed destination is passed, how signing identity is conveyed as verifier-owned input, and what typed transient application/capability returns to the boundary.

No test may execute build/sign.

### M10 — task-local RED/GREEN commands are incomplete

Source: `PR18-2-F07`.

Every behavior-changing task must have exact targeted RED command, expected RED reason, exact GREEN command, and commit step per `writing-plans`.

### M11 — final verification steps lack exact commands

Source: `PR18-2-F08`.

The forbidden-side-effect scan, NOT_OBSERVED honesty check, and changed-path/frozen-surface check need reproducible exact commands/scripts and expected outcomes.

### M12 — M1R production wrapper exposes caller-selectable native parser

Source: `PR18-3-F01`.

Production signature:

`m1r_native_candidate_classifier_v1(data, *, native_parser=...)`

is forbidden because the governed native parser becomes caller-selectable.

Repair must make the production wrapper invoke exactly the project-owned parser with no production selector. Test-only invocation counting may instrument/monkeypatch the fixed module call only inside the test process; it must not create a production DI/config/global selector surface.

### M13 — native-manifest serialization contradicts Rev18

Source: `PR18-3-F02`.

The plan incorrectly adds a terminal-newline law.

The repaired plan must copy the exact §12.2.1 serialization:

1. UTF-8 `PYTHON_NATIVE_RUNTIME_CLOSURE_V1`;
2. one NUL octet;
3. u64 big-endian member count;
4. each sorted row with u16 scope length + scope bytes + u32 path length + path bytes + 32 raw digest bytes;
5. no separator, newline, normalization, host path or unspecified metadata.

### M14 — 32-hop canonicalization expected outcomes/precedence are underbound

Source: `PR18-3-F03`.

Tests must assert the normative algorithm, not merely name 31/32/33 cases:

- initialize `symlink_hops=0`;
- before expansion: equality-to-32 check;
- then increment;
- then repeated-pathname check;
- up to 32 expansions may succeed;
- attempted 33rd expansion returns exact `CANONICALIZATION_FAILURE_HOP_LIMIT`;
- a repeated pathname observed before the ceiling returns `SYMLINK_CYCLE`;
- host/library limits never widen authority.

### M15 — N4a oracle isolation test surface is incomplete

Source: `PR18-3-F04`.

Repair must explicitly enumerate all Revision-18 negative-inspection domains A/B/C, not a shortened sample.

Programmatic-domain tests must cover signatures, constructors, DI, setters, mutators, factories, registries, plugin/provider maps, callbacks/hooks, strategies, public/internal helper APIs, module-loader/import hooks, mutable helper globals, callable-bearing config, dynamic dispatch and equivalents.

Package/import tests must cover source roots, package/install manifests, dependency manifests/distributions, ordinary `sys.path`/module search, ordinary import failure and re-export/alias absence.

### M16 — 316-row adversarial matrix is not row-preserving

Source: `PR18-3-F05`.

"One deterministic case per attack family" is insufficient because Tier-1 row 18 requires execution of every falsifier in `TABLE-TIER1-ADVERSARIAL-MATRIX`.

The repaired plan must define a deterministic row-id → executable pytest parameter/test mapping and mechanically assert zero unmapped/duplicate normative rows. This must include every required malformed structural variant, not only one valid fixture per accepted command.

## 5. Accepted nonblocking findings

### N01 — `.gitignore` condition is already resolved

Source: `PR18-2-N01`.

At the frozen base, root `.stage-b-build/` is not ignored. The successor plan should make the exact `.stage-b-build/` entry an unconditional Task-15 change rather than leaving it conditional.

### N02 — “continuity metadata” wording is ambiguous

Source: `PR18-3-N01`.

The successor plan should state that `N4ABoundaryPrimitive` contains exactly five retained fields:

- `format`;
- renderer SHA;
- renderer octets;
- signer-entitlement SHA;
- signer-entitlement octets.

Same-invocation continuity state/capability is private/transient and never a sixth retained field.

## 6. Findings rejected or downgraded

No material reviewer finding is rejected as technically false.

The apparently conflicting reviewer conclusions are reconciled as follows:

- PR18-3 judged P19/P20 semantics closed; PR18-2 correctly identified that the implementation-plan **interfaces** for those semantics were not defined. Both can be true. M08 is retained.
- PR18-3 judged the build-boundary semantic direction closed; PR18-2 correctly identified that the Python→shell adapter contract was not executable. M09 is retained.
- The plan's author-side self-review stated that the `make_thin_arm64` helper had been closed, but inspection of the frozen candidate confirms the definition did not land. M04 is retained.

## 7. Remediation authority

All accepted findings are:

`PLAN_REMEDIATION_WITHIN_APPROVED_REV18`

No new owner architecture choice is required before authoring a corrected successor plan.

The remediation author MUST NOT:

- mutate the approved Revision-18 spec/ruling;
- mutate owner-decision records;
- mutate implementation code/tests/schemas;
- execute runtime/profile/build/sign actions;
- change current evidence state;
- authorize implementation.

## 8. Required successor disposition

The frozen candidate plan at `483baf4b...` is failed and remains historical.

Create one corrected successor implementation-plan candidate on a new planning branch, using the approved Revision-18 design unchanged.

The successor must close M01–M16 and should close N01–N02.

After author self-verification, stop at:

`READY_FOR_INDEPENDENT_PLAN_REVIEW`

A new independent plan-review wave must review the frozen successor candidate before any owner plan approval or implementation authorization.

## 9. Preserved current state

```
REV18_DESIGN_STATUS                         = OWNER_APPROVED
FAILED_PLAN_SUBJECT                         = 483baf4bdb055111b9ff8e6f57b1a24106314a7e
FAILED_PLAN_BLOB                            = 18ba38319aa67ed0995cb2cc3f8d04937f188dcc
PLAN_VERDICT                                = NEEDS_WORK
UNIQUE_MATERIAL_PLAN_BLOCKERS               = 16
NONBLOCKING_PLAN_FINDINGS                   = 2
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
