# Gate-0 Revision-18 Implementation Plan v3 — Moderator Convergence and v4 Remediation Direction

Date: 2026-09-23

## 1. Frozen v3 subject

Reviewed subject:

`753a98f59e9f1e7ca3f3772de1b6b6dee80e410b`

Plan:

`docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v3.md`

Plan blob:

`aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6`

Approved Revision-18 authority remains:

- design subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- ruling blob: `97c8c7e0ebddad715bf1002a44d71720965735d9`
- final owner approval commit: `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1`
- final owner approval blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`

Current evidence state remains:

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`

Implementation remains unauthorized.

## 2. Reviewer integrity

All three reviewer branches were independently verified.

### V3R-1

- head: `39e5cc714d3b816b9b22354c715defa93304ecd1`
- memo blob: `49665cac86ca209aeedd3dc72751230c44b72a96`
- exactly one commit ahead / zero behind;
- exact merge base = v3 subject;
- only authorized memo path changed;
- verdict: PASS;
- one nonblocking finding: `V3R1-N01`.

### V3R-2

- head: `001e3e2275b6ec467a0fa8facbd122cb702f69b2`
- memo blob: `5da8ec9247e1a03c1f873f5c5bc6d648b2c1afef`
- exactly one commit ahead / zero behind;
- exact merge base;
- only authorized memo path changed;
- verdict: BLOCKED;
- seven material findings.

### V3R-3

- head: `249fcada9a25389d5fd0c15c85e0573a0d27a565`
- memo blob: `3b419d0e019d34515ae691d70c14dd48ebb0985b`
- exactly one commit ahead / zero behind;
- exact merge base;
- only authorized memo path changed;
- verdict: BLOCKED;
- six material findings.

No reviewer mutated the plan/spec/ruling/code.

## 3. Moderator verdict

`PLAN_V3_VERDICT = NEEDS_WORK`

After full memo review and direct comparison with the exact v3 plan and approved Revision-18 spec:

- unique material plan blockers = 13;
- valid nonblocking findings = 1;
- architecture-decision findings = 0.

All accepted material findings are:

`PLAN_REMEDIATION_WITHIN_APPROVED_REV18`

Revision 18 remains final and owner-approved.

No new owner architecture decision is required before authoring v4.

## 4. V3 closures preserved

The following v3 closures are accepted and MUST NOT regress:

- final Rev18 authority binding;
- v1/v2 historical preservation;
- V3-01 P2 malformed/overflow closure;
- V3-02 P6/N5 stale/wrong-generation exact-type negative closure;
- V3-03 row-21 production-call-site no-reobservation closure;
- P1–P25 traceability;
- Tier-1 rows 1–21 presence and phase separation;
- V3-04 historical fixture-name collision closure;
- declared task graph acyclic;
- rolling frontier topology safe;
- duplicate writer paths = 0;
- V3-07 empty-origin deterministic build environment;
- V3-16 exact 32-hop precedence;
- V3-19 P20 closed two-member Mode-B key set;
- M1R parser nonselection;
- RR18-2-N01 exact 0/1/2/3 test family;
- exact native serialization;
- direct Mach-O 8/54/43 closure;
- exact five-field N4a retained primitive;
- capability/event honesty;
- current NOT_OBSERVED state;
- implementation non-authorization.

## 5. Accepted nonblocking finding

### V4-N01 — Tier-1 name-order prose is literally false

Source: `V3R1-N01`.

§9.2 says names are “in row order” while §9.1 lists row03 before row02.

All 21 row ids remain unique/correctly mapped, so this is not a closure blocker.

Because v4 is already required, v4 SHOULD correct the prose/order so the statement becomes mechanically true. No semantic change.

## 6. Accepted material findings

### V4-01 — test helper / fixture closure remains incomplete

Source: `V3R2-F01`.

At minimum v3 still leaves undefined or conflicted:

- unprefixed `authority` fixture used in Task 5;
- `build_reference_case(reference_class)`;
- `descriptor_for(...)`;
- `execute_descriptor(...)`;
- typed construction/ownership of `NORMATIVE_ADVERSARIAL_ROWS`;
- typed/owned `P2_INVALID_CASES`;
- Mach-O helper ownership conflict between §7.2 and Task-1 helper module;
- `mutate_lower_hex` owner;
- `EvidenceDagOrchestrator` fixture return contract.

Repair: every helper/fixture used by a RED test gets one exact owner, signature, return type, construction semantics and unique Evidence-DAG fixture name.

### V4-02 — load-bearing production/test type interfaces remain incomplete

Source: `V3R2-F02`.

At minimum define exactly:

- `LoadCommandDisposition`;
- `derive_generation_identity(...)`;
- `project_signed_image(...)` and result type;
- `EvidenceDagOrchestrator`;
- `Tier1RowDefinition`;
- production row-21 retained input type distinct from test fixture type;
- `ExpectedInterface`;
- `ExpectedEnum`;
- `ExpectedDataclass`.

Repair must remove production/test type ownership ambiguity.

### V4-03 — Task-15 shell structural proof lacks alias/data-flow closure

Source: `V3R2-F03`.

Current proposed parser does not mechanically model shell assignments/aliases/data-flow sufficiently to prove sealed destination/build-copy origin and no alternate output path.

Repair must define a bounded governed shell grammar/IR that includes:

- assignment resolution;
- variable expansion for the governed subset;
- normalized command argv;
- source→sink binding;
- forbidden alternate sink detection.

Static proof remains non-executing plus `bash -n`.

### V4-04 — FV1 expected new test inventory is self-authored and run proof is incomplete

Source: `V3R2-F04`.

The same implementation can currently author tests and `EXPECTED_NEW_TEST_NODE_IDS`.

Repair must make expected inventory derive from an independently frozen plan-owned manifest/table in v4, not implementation-authored discovery.

FV1 must require at least:

- collect-only ids equal expected set;
- runtime report contains same exact executed ids;
- `passed == expected_count`;
- failed/errors/skipped/xfailed/xpassed/deselected all zero for new suite.

### V4-05 — FV2 historical regression equivalence lacks per-node outcome map

Source: `V3R2-F05`.

Aggregate counts permit compensating per-node outcome swaps.

Repair: pre-change baseline must store a deterministic map:

`node_id -> outcome/status`

plus collection metadata.

Post-change comparison must preserve every historical node's status exactly unless a separately explicit plan-owned exception exists. New Evidence-DAG nodes are additive only.

### V4-06 — FV3 side-effect proof is not closed over equivalent/transitive surfaces

Source: `V3R2-F06`.

Repair must:

- enumerate equivalent host traversal APIs, not only three examples;
- use a closed exact production effect allowlist;
- resolve local imports/call graph transitively enough that a scanned new module cannot evade policy by calling an unscanned repository wrapper that performs subprocess/network/host-wide traversal;
- fail unknown/unresolved effect-bearing edges closed.

No new dependency installation.

### V4-07 — FV8 interface manifest can omit load-bearing surfaces

Source: `V3R2-F07`.

Repair must define the complete expected-interface manifest from the plan itself, including all load-bearing public/private security boundaries used cross-task.

At minimum include V4-02 interfaces plus:

- N4a private operational leaves where security-scanned;
- P19/P20 interfaces;
- adversarial descriptor dispatch interfaces;
- shell-contract parser/IR interfaces;
- stable-census matrix descriptor interfaces;
- oracle inspection record interfaces.

### V4-08 — exact anchored S1 provenance is not mechanically represented

Source: `V3R3-F01`.

A caller-created equal-value `FrozenArtifact(role=S1,...)` can satisfy v3's inside-function object continuity because the boundary receives no verifier-origin proof for the exact anchored S1 subject.

Repair within approved Rev18:

- do not accept a raw/public value-only S1 as sufficient verifier provenance;
- obtain S1 through a verifier-owned anchored snapshot handle/result whose lawful construction is bound to S7/Git object authority;
- the N4a boundary receives that verifier-owned anchored-S1 handle (or equivalent unforgeable plan-level provenance token) and extracts the exact immutable S1 object;
- equal-value caller-created S1 fails before renderer/measurement leaf.

No new retained evidence field is created.

### V4-09 — verifier-owned handle provenance remains copy/seed forgeable

Source: `V3R3-F02`.

A currently valid guard can be copied/reused, and raw factory seed values are underbound.

Repair:

- lawful opaque handle instances must be registered by verifier-owned object identity/nonce capability at factory creation;
- validation requires exact registered handle identity and live generation/lifecycle state;
- copying/reconstructing an exact-type object with copied guard fails;
- verifier factory seed values themselves come only from already-verified authority objects, not raw caller strings/paths;
- destination, signing identity, capability and transient application tests cover fresh copy before consumption as well as stale/replay.

No retained N4a primitive expansion.

### V4-10 — repository root of trust is caller-supplied

Source: `V3R3-F03`.

The factory's raw `repository_root: Path` can define a self-consistent attacker-controlled origin.

Repair:

- repository root must come from a verifier-owned `VerifiedRepositoryContext` (or equivalent exact type) constructed by bounded Git/repository authority plumbing;
- raw path cannot be passed to N4a factories as origin authority;
- build scratch/S2/destination are derived only from that verified context;
- alternate-root exact-type forgery/substitution fails before filesystem/process leaf.

### V4-11 — 21 stable-census tests remain name/result-bound rather than behavior-bound

Source: `V3R3-F04`.

Repair: define an executable `StableCensusExecutableCase` (or equivalent) for each of the 21 rows with:

- case id;
- fixture builder id;
- mutation/action id;
- observed instrumentation/trace expectations;
- exact expected result/failure code;
- governed callable.

The test must execute builder → action → production census → compare real observed result/trace. No table row may be satisfiable by merely returning the declared PASS/failure.

### V4-12 — oracle A/B/C records are enumerated but not concretely instantiated

Source: `V3R3-F05`.

Repair: v4 itself must give the exact 30 inspection records, not just the ids/categories.

Each A01–A07/B01–B16/C01–C07 record must bind:

- exact production path(s);
- exact mechanism;
- exact forbidden form/pattern/AST property/import edge;
- exact expected outcome.

Count/id equality alone is insufficient.

### V4-13 — 316 adversarial behavior contract still permits expectation echo

Source: `V3R3-F06`.

Repair must bind each row to an actual governing callable/effect observation, not only ids/text hashes.

The descriptor must include at least:

- row id;
- exact normative row hash;
- builder id;
- action id;
- governing callable id;
- observation/probe id;
- expected result/failure.

Execution must be externally observed by a probe/sentinel tied to the governing production call. A generic dispatcher cannot legally construct `observed_*` from descriptor expectation fields.

Meta-tests must intentionally replace an executor with expectation-echo/no-op and prove the suite fails.

For the 316 mappings, v4 need not print 316 large code bodies, but it must provide one immutable plan-owned mapping table/manifest or a deterministic rule that is independently checkable from the frozen normative matrix and cannot be chosen by implementation code.

## 7. Required v4 strategy

V4 should be a closure plan, not another prose expansion.

Recommended structure:

1. one complete shared type/interface manifest at the top;
2. one complete test-helper/fixture ownership manifest;
3. one plan-owned expected new-test node-id manifest;
4. one stable-census executable-case manifest;
5. one exact 30-record oracle manifest;
6. one plan-owned adversarial row mapping manifest with governing-callable/observation ids;
7. one verifier-origin object model:
   - VerifiedRepositoryContext;
   - AnchoredSnapshot/S1 handle;
   - opaque registered handle instances;
8. one bounded shell data-flow IR;
9. one full verification manifest for FV1/FV2/FV3/FV8.

Do not add a new architecture semantic; these are implementation-plan contracts under existing Rev18 authority.

## 8. Required v4 disposition

The v3 plan is failed and remains historical.

Create one v4 successor plan on a new branch from the exact v3 review subject.

Do not mutate v1/v2/v3.

After author self-verification stop at:

`READY_FOR_INDEPENDENT_PLAN_REVIEW`

A new independent review should focus only on V4-01 through V4-13, V4-N01, and regression of already accepted closures.

## 9. Preserved state

```
REV18_DESIGN_STATUS                         = OWNER_APPROVED
FAILED_PLAN_V3_SUBJECT                      = 753a98f59e9f1e7ca3f3772de1b6b6dee80e410b
FAILED_PLAN_V3_BLOB                         = aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6
PLAN_V3_VERDICT                             = NEEDS_WORK
UNIQUE_MATERIAL_PLAN_FINDINGS               = 13
NONBLOCKING_PLAN_FINDINGS                   = 1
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
