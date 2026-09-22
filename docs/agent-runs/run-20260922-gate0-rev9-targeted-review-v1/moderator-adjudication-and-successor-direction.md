# Gate-0 Revision-9 Targeted Re-review — Moderator Adjudication and Successor Architecture Direction

Date: 2026-09-22

## 1. Reviewed subject

Targeted-review subject:

- commit: `44efd6276193590f21ad17620ed8e33111ee579a`
- spec blob: `b241a73a80a51ab2bc477dae0730e62beaf8c65f`
- revision identity: `REVISION 9 — REVISION-8 REVIEW REMEDIATION SUCCESSOR`

Later freeze-record commit `d350f984abcdbb3c63e2d8175bf00b4612430586` is metadata only and is not substituted for the review subject.

## 2. Reviewer integrity

The moderator independently verified all three targeted reviewer branches.

- RR9-1 head `6ad8c92fd20eeb1caa43a0b33ff472a7b9ac6e58`, memo blob `6ff39a4883e0bc7a3a63152380bfab569b43492a`
- RR9-2 head `caa0c26032ea1d6e554e5bb9dae40bf6a48ba196`, memo blob `6a10d524a4a5173b2ff87e6e71bc37cd21904876`
- RR9-3 head `fdc18815572fbe58711dd0e2505cc94105d2df0e`, memo blob `bd35a31e28cbafe7051a22edbe1b03ab330e6c6a`

Each branch is exactly two commits ahead of the review subject, has that subject as merge base, and changes only its own memo path.

## 3. Moderator finding adjudication

### RR9-1

Disposition: `CLOSED_BY_REVIEW`.

The authority/scope/mechanical lane independently derives:

- nodes 12
- conditional nodes 0
- stages 9
- sub-stages 5
- rank groups 10
- dependency edges 28
- non-edges 3
- predicates 29
- failure codes 29
- verification checks 21
- Tier-1 rows 21
- load-bearing tables 8

No RR9-1 blocker survives moderator adjudication.

### RR9-2-F01

Disposition: `MATERIAL_BLOCKER`.

The finding is valid.

Revision 9 specifies a fresh opaque single-use handle, but the Tier-1 method can still be satisfied by an implementation that performs the real N4a measurements, discards their scalar results, internally recomputes/copies equal values, wraps the replacement values in a fresh current-invocation handle, and hands that handle to N4b.

Value equality cannot distinguish direct dataflow from same-value recomputation. CR-01 therefore remains mechanically open.

This does not require a new retained field or DAG node.

### RR9-2-F02

Disposition: `NONBLOCKING_FIX_IN_SUCCESSOR`.

P7 points to §10.3 for the B1 constant while the B1 constant is actually defined in §10.2. The successor must correct the stale reference or remove it as a direct consequence of the baseline architecture decision below.

### RR9-3-AD-01

Disposition: `NEEDS_ARCHITECTURE_DECISION — VALID`.

The finding is valid and decisive.

The current Revision-9 rules are jointly unsatisfiable for repeated lawful generations:

1. P2 requires distinct generation identities.
2. `VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1` embeds `<generation_identity>` in every renderer-effective path.
3. The frozen renderer serializes those resolved absolute path strings into the entitlement policy.
4. P4 binds the signer to exact S2 and P8 binds S8 semantics to the signed payload.
5. P7 nevertheless requires every generation's exact S8 bytes to hash to one fixed historical constant `c6e5d058...`.

At least the path-bearing policy bytes differ across lawful generations, so one fixed historical byte hash cannot be an unconditional pass condition for all such generations.

This is not repairable by Tier-1 implementation.

### RR9-3-NB-01

Disposition: `NONBLOCKING_FIX_IN_SUCCESSOR`.

P19 arm (d)'s tuple components `commit_id` and `strict_ancestry` need one exact verifier-derived definition. This can be clarified without a fifth reference class or third retention mode.

## 4. Owner-delegated decision authority

Earlier in this convergence the owner/user explicitly delegated the necessary resolution path to the moderator:

> "Ne gerekiyorsa onu yapalım. Sorun değil. Yani sen burada yöneteceksin. Çözüm neyse oradan devam edeceğiz."

That delegation is used here for architecture/specification convergence only.

No cryptographic owner attestation is claimed.

It authorizes no implementation, build/sign, Generation B, live Stage B, provider/model call, protected-media processing, runtime-policy ALLOW, Gate promotion, or canonical-main integration.

## 5. Selected successor architecture

### AD-R9-01 — mechanically distinguish actual N4a measurement-result dataflow

Keep the existing four-field retained N4a primitive and no new DAG node.

The Tier-1 capability proof must include a **test-only measurement-oracle seam** that makes direct measurement-result flow mechanically distinguishable from content recomputation:

1. Production N4a uses one verifier-owned `measure-and-handoff` boundary that both measures the exact immutable handoff object and constructs the opaque continuity handle from those measurement-operation results.
2. Production N4b can consume only that opaque handle and has no scalar constructor/input.
3. The production handle constructor / measurement-result injection path is not producer-, caller-, build-, runtime-adapter-, or artifact-selectable.
4. Tier-1 tests replace the internal measurement primitive with a **test-only non-content-derived oracle** returning unique sentinel digest/octet values for the current invocation while preserving the handoff-object control path.
5. N4b must serialize exactly those sentinel results in the test fixture.
6. Any implementation that discards the measurement results and recomputes from S7/current bytes produces different values and fails the test.
7. Separate tests reject prior-invocation handle replay, forged handles, alternate scalar APIs and producer/build/runtime-adapter sources.
8. The test-only oracle is capability evidence only. It is never available in production Generation-B configuration and never becomes retained generation evidence.

This closes measurement-origin testability without adding a sixth primitive field, runtime nonce, retained witness, new evidence node or changed P3a/P3b/P4 truth condition.

### AD-R9-02 — select OD-1(b)-only successor; historical B1 is explicitly superseded as future Generation-B pass condition

The demonstrated privacy/path contradiction triggers the historical reconsideration path `FUTURE_OD1_B_REQUIRES_NEW_OWNER_RULING_AND_SPEC_REVISION`.

The next successor specification SHALL support **OD-1(b) only**.

There is no runtime A/B branch and no producer-selectable baseline mode.

The historical B1 value:

`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`

remains immutable historical evidence of the earlier codesign extraction and remains preserved in historical rulings/audits. It is not rewritten, erased or declared false.

However, it is explicitly superseded as the unconditional pass condition for future Generation-B candidates because the newly approved privacy-safe generation-scoped canonical-path architecture makes one cross-generation byte literal unsatisfiable.

The successor design ruling must record:

- superseded value: historical B1 constant;
- superseded role: universal future-generation exact-S8 pass condition;
- reason: deterministic collision with generation-scoped absolute-path entitlement values;
- replacement security model below;
- owner-visible delta;
- no silent weakening.

### AD-R9-03 — replacement security baseline: VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1

Future Generation-B entitlement anti-widening is governed by one verifier-derived, generation-specific but producer-nonselectable policy closure.

The successor may reuse existing predicate ids where coherent, but the normative security condition must include all of the following:

1. **Exact S1 authority:** P3a binds the renderer to exact frozen S1.
2. **Closed canonical path roles:** the canonical-root rule is strengthened from “arbitrary descendant” to a deterministic closed relative-role mapping under the verifier-derived generation root. Each named S1 root and each dependency-list entry has a verifier-derived canonical role/path; producer/caller arbitrary descendants are not admissible.
3. **Exact output-root binding:** P3b binds the effective write root to the verifier-governed canonical output role and S3 declaration/provenance.
4. **Deterministic renderer output:** S2 is rendered from exact S1 by the frozen renderer and remains byte-reproducible under P14/P15.
5. **Exact signer binding:** P4 requires the signer to consume exact S2.
6. **Signed-payload/extraction binding:** P8 requires exact S8 retention and parsed S8 equality to the embedded signed entitlement payload.
7. **Verifier-derived expected policy:** the verifier independently derives the expected entitlement policy from frozen S1 plus the frozen renderer/canonical-role contract and compares the observed signed S8 policy to that expected policy. No producer-authored expected policy is admissible.
8. **Key closure:** P10 retains exact permitted-key closure and prohibited network-key absence.
9. **Value/path closure:** the absolute-path entitlement values must equal exactly the verifier-derived canonical role values implied by frozen S1; no extra path, broader ancestor, wildcard-equivalent, arbitrary in-root descendant or alternate alias is admissible.
10. **Privacy:** P25 continues to prohibit concrete personal home/user paths, outside-root indirection, raw-discovery bytes/digests/fingerprints and tracked-ledger leakage.
11. **Durable application record:** S11 records that the current generation applied the new policy-closure predicate under the current successor design authority. This record is a result, not primitive evidence.
12. **Historical supersession visibility:** the current successor ruling and P17 authority consumption make the B1 supersession durable and independently repository-resolvable. No runtime baseline selector is introduced.

The successor author should choose the minimum coherent predicate/failure-code allocation. It may repurpose the current B1 predicate/application rows if that minimizes churn, but it must not preserve misleading “fixed historical byte hash still mandatory” semantics.

### AD-R9-04 — retain the generation-scoped privacy-safe canonical root

The generation-scoped canonical root introduced by AD-R8-02 remains selected.

Its exact relative-role mapping must be closed as required by AD-R9-03.

Do not retreat to concrete historical user-home/worktree paths merely to satisfy the old B1 literal.

Do not replace the generation identity with a fixed shared path solely to keep historical byte equality.

### AD-R9-05 — arm-(d) tuple clarification

Without changing P19's four classes or P20's two modes:

- `commit_id` is verifier-derived, not producer supplied;
- the successor specification must state exactly which repository commit is used to resolve `commit_id:repository_path`;
- `strict_ancestry` must have one deterministic verifier-evaluated meaning;
- both terms must be reproducible by independent implementers from repository authority alone;
- the exact authority-record bytes and P17 digest remain Mode-A retained-object evidence under arm (d).

## 6. Current convergence disposition

```
REV9_REVIEW_SUBJECT              = FAILED_TARGETED_REVIEW
RR9_1                            = CLOSED_BY_REVIEW
RR9_2_F01                        = MATERIAL_BLOCKER
RR9_2_F02                        = NONBLOCKING_FIX_IN_SUCCESSOR
RR9_3_AD_01                      = ARCHITECTURE_DECISION_RESOLVED_HERE
RR9_3_NB_01                      = NONBLOCKING_FIX_IN_SUCCESSOR
NEXT_SPEC_ARCHITECTURE           = OD_1_B_ONLY
HISTORICAL_B1                    = PRESERVED_BUT_SUPERSEDED_AS_FUTURE_PASS_CONDITION
IMPLEMENTATION_AUTHORIZED        = NO
IMPLEMENTATION_PLAN_MODIFICATION = NO
BUILD_SIGN_AUTHORIZED            = NO
GENERATION_B_AUTHORIZED          = NO
LIVE_STAGE_B_AUTHORIZED          = NO
RUNTIME_POLICY_APPROVED          = NO
```

## 7. Next step

Dispatch one exclusive successor-spec remediation author.

The author must:

- preserve Revision 9 as failed targeted-review evidence;
- create a new successor revision and a new successor design ruling;
- encode AD-R9-01..05;
- fix RR9-2-F02 and RR9-3-NB-01;
- leave implementation plan and code untouched;
- freeze a new review-subject SHA/blob;
- stop for independent targeted re-review.

