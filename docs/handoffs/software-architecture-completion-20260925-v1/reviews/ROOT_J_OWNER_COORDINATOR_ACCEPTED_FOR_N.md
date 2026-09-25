# Root J Owner/Coordinator Review — Accepted for Root N

**Date:** 2026-09-25

```
STATUS=ROOT_J_ACCEPTED_FOR_N
ROOT_J_PRODUCT_TERMINAL_SHA=bf861a9de7925f91aecdb9c88ffda026864f0c55
ROOT_J_DURABLE_HANDOFF_HEAD=5cc12163cb251b3fc0b48d5785f5690a1701342e
MAIN_INTEGRATION_READY=YES_FOR_CONTROLLED_ROOT_N_INTEGRATION
DIRECT_MAIN_MERGE_AUTHORIZED=NO
```

## Independently verified repository facts

- canonical main remains `72c71b7474968fa2dc88ecf9145489226a4cc986`;
- Root-J remote branch head is exactly `5cc12163cb251b3fc0b48d5785f5690a1701342e`;
- the second continuation is six ordinary commits ahead of `5585fed27cc1343074bffb62005d9ffa011222ef`;
- the second-continuation delta contains 11 paths and remains inside Root-J product/schema/test/durable-state authority;
- `bf861a9d...` is the last source/schema/test-changing commit;
- later commits add only E1/E2/E3 falsification memos and the durable handoff;
- the reported 556 Gate-1 / 179 Gate-0 / 1168 combined test counts remain Root-J local execution evidence; this coordinator did not rerun those suites.

## Accepted load-bearing closures

```
J2_R1_ENVELOPE_CLAIM_CLASS=PASS
J2_R1_REFERENCE_CLOSURE=PASS
J2_R2_QUERY_UNIVERSE=PASS
J2_R2_CANDIDATE_UNIVERSE=PASS

J_R2_SCHEMA_RUNTIME=PASS
J_R3_PAYLOAD_CLOSURE=PASS
J_R4_REGISTRY_CONFINEMENT=PASS
J_R5_SYNTHETIC_AXIS_REPRESENTABILITY=PASS
J_R6_STATE_MATRIX_ORACLE=PASS
J_R7_PRODUCER_INDEPENDENCE=PASS
```

The second continuation correctly closed two first-attempt gaps discovered by fresh falsification:

1. three envelope typed-ref families (`invocation_refs`, `policy_decision_refs`, `resource_observation_refs`) were previously omitted from reference closure;
2. candidate-universe enforcement was subset-only, allowing ranking distortion by candidate omission.

The repaired state now binds both query and candidate universes to the comparison contract and requires exact ranking coverage.

## E2-3 preregistration externality

```
DISPOSITION=REAL_BUT_NON_BLOCKING_FOR_ROOT_J
ROUTE=CHAPTER_2_PREREGISTRATION_AND_FINAL_INTERFACE_BINDING
```

The fresh E2 lane correctly demonstrated that a self-contained run cannot prove that its own `comparison.json` was committed out-of-band before outcome access: an attacker able to rewrite the comparison, all governed artifacts and all in-root digests can create a different internally coherent run.

This does **not** invalidate Root J's software-framework terminal condition.

Reasons:

1. Root J's master mission is to complete a coherent **synthetic software framework** for future benchmark execution, not to conduct or scientifically certify the real benchmark.
2. The historical approved Gate-1 design explicitly states that Gate-1 query counts, strata, thresholds, retries, stop budgets and scientific primary metric must be frozen by the **specific future preregistration before outcome access**.
3. The current synthetic producer receives the declared query/candidate universes before ranking and refuses inconsistent producer inputs; the internal run verifier correctly proves coherence against that declared run contract.
4. An external preregistration commitment/digest is therefore a real-experiment authority/binding requirement, not missing synthetic-framework computation.

Chapter 2A/2B must not lose this finding. The future real benchmark protocol must provide an owner/preregistration-controlled commitment that exists outside the mutable result bundle and bind the executable run packet/verifier to it before outcome access.

Root N must preserve the finding but should not invent the scientific preregistration commitment while integrating software roots.

## Stage-status / execution-status finding

```
DISPOSITION=NON_LOAD_BEARING_FOR_CURRENT_SYNTHETIC_CLAIM_CLASS
ROUTE=O_COLD_CLOSURE_AND_CHAPTER_2_BINDING_REVIEW
```

`stage_status` and `execution_status` are separate contract namespaces today. The synthetic envelope's provider-observation leakage is independently closed, and the final run outcome is recomputed from the existing execution/validity/accounting contract.

No current evidence shows that a legal `stage_status` value can manufacture a real provider/model observation or a Gate-1 outcome under the synthetic claim class.

Do not collapse the namespaces in Root J merely for symmetry. O/Chapter 2 may revisit the relationship when binding real execution stages.

## Claim-prose finding

```
DISPOSITION=NON_LOAD_BEARING
ROUTE=CHAPTER_2_PROTOCOL_NAMING_AND_REPORTING
```

Global natural-language censorship over opaque IDs remains rejected. Structural claim channels are the authority. Human-facing protocol/report wording can be constrained separately in Chapter 2.

## Shared workspace authority delta

```
J_DELTA_1=ROOT_N_CONVERGENCE
J_DELTA_2=ROOT_N_CONVERGENCE
```

The current workspace resolver's observed-path behavior does not fully represent the explicit current write domain `src/gate1/**`, so `src/gate1/schema_validator.py` is reported unauthorized even though the owner authorized that domain.

Root J correctly did not edit the shared verifier.

Root N must reconcile the current software-completion root/domain authority model and workspace verification contract.

## Other residual routing

- exact coverage rule -> Chapter 2 preregistration;
- TOCTOU symlink-swap hardening -> O / final cold hardening unless it becomes load-bearing;
- validator dialect minors -> O / hardening;
- independence-oracle coverage refinements -> O / test hardening;
- real benchmark/provider/model/winner/Gate promotion -> Chapter 2 empirical work.

## Root-N binding

Root N may consume Root J using:

```
ROOT_J_PRODUCT_TERMINAL_SHA=bf861a9de7925f91aecdb9c88ffda026864f0c55
ROOT_J_DURABLE_HANDOFF_HEAD=5cc12163cb251b3fc0b48d5785f5690a1701342e
```

Root N should integrate the durable branch head so the falsification/handoff evidence remains preserved, while treating `bf861a9d...` as the exact product/test state.

No direct merge to canonical main is authorized by this review.
