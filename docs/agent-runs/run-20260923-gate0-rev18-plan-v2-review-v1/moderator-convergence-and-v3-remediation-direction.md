# Gate-0 Revision-18 Implementation Plan v2 — Moderator Convergence and v3 Remediation Direction

Date: 2026-09-23

## 1. Frozen v2 subject

Reviewed subject:

`9062eb3309fd6286088731aa91dbf2fe05f639b8`

Plan:

`docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v2.md`

Plan blob:

`e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2`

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

## 2. Reviewer integrity verification

All three reviewer branches were independently verified:

### P2R-1

- head: `31e4343d7d0c1fd0b6b36ad813f7ba877483a739`
- memo blob: `1f4f1ca3cc718a968d12a2495ee7ee7766d9fb20`
- exactly one commit ahead / zero behind the frozen subject;
- merge base exactly the frozen subject;
- only the authorized P2R-1 memo changed.

### P2R-2

- head: `c2fe049cfe955e884a78e04f93f7546ea5ebee75`
- memo blob: `a5f202bff458a06646608599b0795f891f428f05`
- exactly one commit ahead / zero behind;
- exact merge base;
- only the authorized P2R-2 memo changed.

### P2R-3

- head: `f9333bc76f6fd2ba6e33757b82a19cbe843247f2`
- memo blob: `0dd741de049ae51dfaa8ef528a3bc7458479dcaa`
- exactly one commit ahead / zero behind;
- exact merge base;
- only the authorized P2R-3 memo changed.

No reviewer mutated the plan/spec/ruling/code.

## 3. Moderator verdict

`PLAN_V2_VERDICT = NEEDS_WORK`

The three lanes reported 18 material findings. After full memo review and cross-check against the exact v2 plan, current repository and approved Revision-18 spec, all 18 are accepted as technically valid plan-level closure findings.

Several findings overlap in security domain, but none is a pure duplicate: each exposes a distinct executable proof/interface defect.

No finding requires a new owner architecture decision.

All repairs are:

`PLAN_REMEDIATION_WITHIN_APPROVED_REV18`

Revision 18 remains final and owner-approved.

## 4. Accepted material findings

### V3-01 — P2 malformed/overflow falsification missing

Source: `P2R1-F01`.

The concrete v2 SHA-256 encoding is a lawful implementation closure, but executable tests are missing for malformed repository identities, ordinal < 1, wrong type, u64 overflow and length-prefix overflow.

### V3-02 — N5 stale/wrong-generation transient handle falsification missing

Source: `P2R1-F02`.

The one-argument P6 API is directionally correct, but Task 10 does not prove stale and wrong-generation exact-type handles fail before the private operational leaf.

### V3-03 — row-21 no-reobservation proof is not connected to production call sites

Source: `P2R1-F03`.

The row-21 prose is correct, but fixture-local callback attributes do not prove actual production host/census/build/codesign call sites are unreachable. The test also lacks an explicit retained event-time provenance-record assertion.

### V3-04 — historical pytest fixture-name collision

Source: `P2R2-F01`.

`tests/gate0/conftest.py` already defines `verifier_identity` with a Stage-B v3 mapping contract. The v2 plan attempts to append a new incompatible `verifier_identity` fixture. The successor must use a unique Evidence-DAG fixture name and preserve the existing fixture unchanged.

### V3-05 — test helper/fixture implementations remain undefined

Source: `P2R2-F02`.

Examples include `build_minimal_command_fixture`, `exercise_command_fixture`, `mutate_lower_hex`, and multiple fixture factories/types used in RED snippets. Merely listing a callable shape is not sufficient for a fresh implementation agent.

### V3-06 — load-bearing type closure remains incomplete

Source: `P2R2-F03`.

The plan still uses `object`/`tuple[object,...]` in load-bearing cross-task shapes and leaves types/enums such as `EvidenceFailureCode`, `NativeCandidateClassification`, `CanonicalizationResult`, `CensusFS`, `VerifierSnapshotInputs`, `ProducerSnapshotInputs`, `ReferenceClass` and `RetentionMode` insufficiently specified.

### V3-07 — build environment is not deterministic / origin-controlled

Sources: `P2R2-F04` and the environment portion of `P2R3-F04`.

Starting from `dict(os.environ)` and scrubbing only Stage-B-prefixed keys leaves operational inheritance, including shell startup variables such as `BASH_ENV`, command-resolution state and other build-affecting variables.

The successor must define a minimal verifier-owned environment allowlist from an empty mapping, including a fixed PATH or absolute tool paths as needed; no inherited environment may silently affect the boundary.

### V3-08 — exact S1 renderer handoff / S2 role binding is underdefined

Source: `P2R2-F05`.

`measure_and_handoff_n4a(s1, s2,...)` does not mechanically prove the exact S1 object was consumed by the renderer that produced the exact S2 object later handed to the signer. Wrong-role `FrozenArtifact` values are not explicitly rejected.

The repaired plan must bind exact S1 → sole renderer → exact S2 within the production N4a boundary and test identity, role and substitution.

### V3-09 — Task-15 shell static proof is too weak

Source: `P2R2-F06`.

String presence/absence plus `bash -n` does not prove the required variables are non-empty and actually feed codesign/build/copy operations with no fallback.

The successor must define a stronger non-executing structural/static proof of shell variable origin and use sites.

### V3-10 — FV1/FV2 do not prove zero skips or regression equivalence

Source: `P2R2-F07`.

Plain pytest exit zero does not prove zero skips. Full-suite exit zero does not prove collection/deselection/result equivalence to the recorded pre-change baseline.

The successor must make these properties machine-checkable.

### V3-11 — FV3 forbidden-side-effect scan is syntactically incomplete

Source: `P2R2-F08`.

The current AST scan misses aliases/direct imports and alternate process/network execution APIs. The successor must use a closed import/call-site allowlist over the new production surface rather than a small blacklist.

### V3-12 — FV8 interface verification is incomplete

Source: `P2R2-F09`.

FV8 checks only a subset of callables and only parameter names. The successor must verify all load-bearing callable signatures, annotations, return types, dataclass field shapes, enum value closure and error representation that the plan makes normative.

### V3-13 — exact hop-limit-vs-cycle ceiling precedence lacks a competing-condition test

Source: `P2R3-F01`.

The plan must construct a deterministic observation history where `symlink_hops == 32` and the next pathname is also repeated, and prove HOP_LIMIT wins without expansion. It must also define exact semantics of chain fixtures rather than rely on helper naming.

### V3-14 — stable Census A/B executable law is incomplete

Source: `P2R3-F02`.

The repaired plan must mechanically test, independently:

- both bounded roots exhausted;
- lstat-first classification;
- recurse only into real directories;
- directory symlink fail/no traversal;
- file-symlink raw target bytes;
- file-symlink canonical target and target-owning scope;
- exact namespace-row grammar;
- independently repeated Census B;
- exact A/B namespace-set equality;
- same classifier A/B;
- Census-A native immutable bytes govern later parsing/digest/materialization;
- native digest stability;
- NON_NATIVE content mutation rule;
- native/non-native transitions fail;
- transient census/path/link state not retained;
- no atomic-snapshot claim.

### V3-15 — N4a oracle A/B/C prose is not a mechanical inspection algorithm

Source: `P2R3-F03`.

The successor must specify exact inspection inputs and executable assertions for every A/B/C sub-domain, including source/package/import closure and explicit measurer/setter/registry attacks. A hand-maintained short signature list is insufficient.

### V3-16 — verifier-owned N4a/N5 subjects remain forgeable/retargetable

Source: remaining portions of `P2R3-F04`, also reinforcing V3-02/V3-07/V3-09.

The plan must close:

- exact-type forged destination/signing/application handles;
- stale/wrong-generation/replayed transient handles;
- caller-chosen paths;
- symlink/path substitution of scratch/S2/application paths;
- inherited environment retargeting;
- commit-B represented through a forged exact-type transient handle.

A frozen public dataclass name is not proof of verifier ownership. Use module-private factory/guard identity or equivalent fail-closed provenance mechanism, with exact pre-leaf tests.

### V3-17 — P20 closed Mode-B membership is caller-selectable

Source: `P2R3-F05`.

Production `RetentionContext.measurement_only_digest_keys` contradicts the verifier-owned closed set.

The production interface must remove that selector. The closed constant is exactly the two owner/spec-defined keys for Requirements and CMS-Signature digests.

### V3-18 — 316-row projection proves IDs/counts, not behavior

Source: `P2R3-F06`.

A generic always-pass/no-op executor can satisfy the current count/id mapping.

The successor must define row-preserving executable descriptors that bind, for each normative row:

- row id;
- normalized deterministic-case identity;
- concrete fixture/builder;
- concrete mutation/action;
- governing callable/subsystem;
- exact expected outcome/failure code or exact pass result.

The matrix test must execute the actual descriptor and compare the observed result with the row-specific expected outcome. Unknown/catch-all/no-op behavior is forbidden. Shared executor functions are allowed only with row-specific parameters that actually enact the row's distinct mutation.

## 5. Findings explicitly closed by v2 and not to be reopened without new evidence

The next remediation/review must preserve these v2 closures:

- concrete P2 H choice is lawful and does not widen architecture;
- exact final Rev18 authority / owner binding;
- failed-v1 preservation;
- task graph numerical acyclicity;
- M1R production classifier has no parser selector;
- RR18-2-N01 exact 0/1/2/3 family is present;
- exact native-manifest serialization is correct;
- direct Mach-O 8/54/43 surface is closed;
- N4a retained primitive is exactly five fields;
- capability/event honesty and current NOT_OBSERVED state are preserved;
- implementation remains unauthorized.

## 6. Required v3 planning strategy

The v3 plan should not merely add prose to v2.

It must convert the remaining closure claims into exact executable contracts.

Recommended restructuring under the same approved architecture:

1. give every shared production/test type a complete declaration before tasks;
2. use uniquely prefixed Evidence-DAG fixtures rather than modifying historical fixture semantics;
3. define verifier-owned opaque handles through guarded factories, not public caller-constructible path containers;
4. make the N4a boundary itself call the sole S1 renderer and produce/measure the exact S2 signer object;
5. build the shell environment from an empty verifier-owned mapping;
6. move P20 Mode-B membership to a module constant, not context input;
7. define stable-census and oracle-domain tests as explicit matrices;
8. define the 316-row projection as executable row descriptors, not merely row ids;
9. strengthen final verification around pytest collection/skip equivalence, closed import/call-site allowlists and full interface-shape inspection.

These are implementation-plan choices within frozen Revision 18, not new architecture.

## 7. Required disposition

The v2 plan is failed and remains historical.

Create one v3 successor plan on a new planning branch from the frozen v2 subject.

Do not mutate v1 or v2.

After self-verification stop at:

`READY_FOR_INDEPENDENT_PLAN_REVIEW`

No implementation authorization is implied.

## 8. Preserved state

```
REV18_DESIGN_STATUS                         = OWNER_APPROVED
FAILED_PLAN_V2_SUBJECT                      = 9062eb3309fd6286088731aa91dbf2fe05f639b8
FAILED_PLAN_V2_BLOB                         = e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2
PLAN_V2_VERDICT                             = NEEDS_WORK
UNIQUE_MATERIAL_PLAN_FINDINGS               = 18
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
