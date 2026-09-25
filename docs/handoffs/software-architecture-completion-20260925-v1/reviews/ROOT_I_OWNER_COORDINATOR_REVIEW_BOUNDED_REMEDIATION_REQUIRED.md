# Root I Owner/Coordinator Review — Bounded Remediation Required

**Date:** 2026-09-25
**Reviewed remote branch head:** `acd875a1b3a945885034d212fc88ff31fdd0332a`
**Last source/schema/test-changing commit observed:** `74c478e807fb98255674c3c1342b38919d41c39d`
**Base:** `72c71b7474968fa2dc88ecf9145489226a4cc986`

```
STATUS=ROOT_I_BOUNDED_REMEDIATION_REQUIRED
ROOT_I_ACCEPTED_TERMINAL=NO
MAIN_INTEGRATION_READY=NO
```

## Independently verified clean facts

- canonical main remains `72c71b7474968fa2dc88ecf9145489226a4cc986`;
- Root-I remote head is exactly `acd875a1...`;
- Root-I is six ordinary commits ahead of the frozen base;
- the base-to-branch delta is confined to Root-I-authorized Gate-0 product/schema/test/script surfaces plus Root-I durable state;
- Root-I did not mutate canonical main or sibling roots;
- the reported 478-pass result and other runtime checks are Root-I local execution evidence; this coordinator did not rerun the suite.

## Bookkeeping clarification

The user-facing report calls `acd875a1...` TERMINAL_SHA, but the last source/schema/test-changing commit is `74c478e8...`.

Later commits are Root-I durable state / handoff / falsification-record changes.

Future reporting must distinguish:

- `PRODUCT_TERMINAL_SHA`;
- `FINAL_REMOTE_BRANCH_HEAD`.

## Terminal-rule application

The master software-completion design requires Root I to terminate only when no load-bearing software defect remains in the declared Gate-0 runtime/software capability.

Root I's own final adversarial re-verification records multiple MATERIAL defects that are inside Root-I authority and directly contradict the declared software closure.

Therefore `TERMINAL_WITH_RECORDED_OPEN_PROBLEMS` is not accepted as a builder terminal for Root N.

## I-R1 — sandbox path-binding fail-open

```
SOURCE=PROB-ROOT-I-002 / V1-001
DISPOSITION=CONFIRMED_LOAD_BEARING_BLOCKER
```

The generation-3 conditional path-binding repair reopens the original attack whenever the configured sandbox binaries are absent on the host. On the current Darwin host, attacker-authored or unrelated executables can self-attest and be persisted as launcher evidence.

This is not merely a future live-probe issue: the persisted attestation is software evidence.

### Architecture ruling

No new owner architecture choice is required.

Root I's own frozen Cycle-1 GAP-I-005 remediation already states:

- require exact 13-field sandbox-attestation equality with configured values;
- remove zero-digest/path substitution acceptance;
- on the current Darwin host, absent configured `/usr/bin/bwrap` / `/usr/bin/python3.11` must yield a named `BLOCKED_PREREQUISITE`, not false success.

Therefore:

```
PRODUCTION_PATH_BINDING=UNCONDITIONAL_CONFIG_PATH_IDENTITY
UNCHECKABLE_CONFIGURED_BINARY=BLOCKED_PREREQUISITE
HERMETIC_TEST_SUBSTITUTION=MUST_NOT_WEAKEN_PRODUCTION_PATH
```

Hermetic tests must use a test-specific config or explicit test-only injection seam that cannot be reached by the production CLI/config path.

## I-R2 — evidence-class fabrication in labels

```
SOURCE=FALSIFY-F2-003
DISPOSITION=CONFIRMED_LOAD_BEARING_BLOCKER
```

`src/gate0/labels.py` currently defaults a missing evidence class to `VISUALLY_OBSERVED` and can place `NOT_OBSERVED` into the assertion-level evidence-class field.

This violates the project-wide canonical evidence taxonomy.

Required behavior:

- missing evidence class does not become an observation;
- `NOT_OBSERVED` is refused as an assertion-level evidence class;
- only the five canonical classes are admitted;
- no silent upgrade to `VISUALLY_OBSERVED`.

## I-R3 — producer/schema closure remains incomplete

```
SOURCES=V1-002,V1-003,V1-006,V1-007
DISPOSITION=CONFIRMED_LOAD_BEARING_BLOCKER_FAMILY
```

The Root-I verifier/schema mission explicitly aimed to make Gate-0 producers and machine-readable validators coherent. Final V1 evidence shows that closure is incomplete:

- a real produced sample row can be rejected because `mapping_ref` pairing is over-constrained;
- ledger ArtifactRef vocabulary still rejects dotted registered artifact names;
- representation `accumulation_order` is inconsistent between schema, validator and producer;
- the producer's legitimate FAILED representation shape with `dimension=0` is rejected by the schema.

These are not empirical deferrals. They are software contract contradictions.

Repair each against the frozen implementation contract rather than simply widening schemas to whatever current code emits.

In particular, `docs/implementation-spec-v1.1.md §9.2` is explicit that the field/enum matrix is the implementation contract and machine-readable validators must encode it **without widening it**.

## I-R4 — temporal status / enum widening

```
SOURCE=FALSIFY-F2-005
DISPOSITION=CONFIRMED_CONTRACT_BLOCKER
```

Root I widened Gate-0 schema enums beyond the frozen §9.2 namespace while the producer does not actually detect/emit several frozen temporal failure states.

Required closure:

- restore the frozen coverage/PTS vocabulary unless a higher authority explicitly changes it;
- make temporal production fail closed / classify non-monotone and other frozen invalid states where the current code can observe them;
- do not call a non-monotone-but-covering sequence VALID merely because it happens to select a frame;
- do not solve this by silently widening the schema.

## I-R5 — repeatability is still asserted, not measured

```
SOURCES=FALSIFY-F2-004/GAP-I-007, FALSIFY-F4-012
DISPOSITION=CONFIRMED_ROOT_I_SOFTWARE_BLOCKER
```

Root I added a tri-state replay-comparison primitive, but the CLI still contains an asserted `equal: true` / caller-echoed digest path and the decision layer can accept an asserted repeat status.

The Root-I mission explicitly includes deterministic repeat/replay software behavior.

Required closure:

- wire the measured comparison primitive into the actual Root-I repeat path;
- derive observed input/output identities from artifacts, not caller literals;
- a comparison that was not performed must remain `COMPARISON_NOT_PERFORMED` / NOT_RUN or equivalent fail-closed state;
- no public production path may manufacture EQUAL by literal assignment.

The pure reducer may continue to consume a repeat status if its caller boundary proves the status came from the measured comparison; otherwise strengthen that boundary.

## Items permitted to remain deferred

The bounded continuation does NOT need to close every V1 note.

The following may remain explicit N/O or empirical residuals unless repair work proves them load-bearing:

- PROB-ROOT-I-001 Root-H/new-root source-authority resolver normalization -> N convergence/admin reconciliation;
- V1-004 Python/ECMA regex constructs not used by any shipped schema -> N/O validator-hardening debt;
- V1-005 ECMA `\s` fidelity -> non-load-bearing validator fidelity debt;
- V1-008 duplicate test-only preflight path -> hygiene unless it gains a production caller;
- V1-009 claim-record corrections;
- V1-010 / V1-011 defense-in-depth static-check scope;
- signed sandbox/live Stage-B probe, real archive, provider/model work, and Gate-0 outcome -> later empirical/authorized work;
- Gate-2 crash-safe scheduling/resume -> Root L.

## Required fresh falsification

After remediation, fresh independent lanes must attack:

1. configured sandbox path absent -> substitute executable must be BLOCKED, never persisted;
2. hermetic test fixtures -> pass only through explicit test config/injection without weakening production;
3. missing evidence class and `NOT_OBSERVED` evidence-class injection;
4. real producer-driven success and failure artifacts through `--schemas`;
5. non-monotone PTS / frozen status vocabulary;
6. repeat path with tampered input/output and no comparison performed;
7. no provider/model/protected-media activity.

## Required terminal conditions

A new Root-I terminal claim is acceptable only when:

```
ROOT_I_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE
SANDBOX_CONFIG_PATH_BINDING=PASS
UNCHECKABLE_SANDBOX_BINARY_FAIL_CLOSED=PASS
EVIDENCE_CLASS_DISCIPLINE=PASS
PRODUCER_SCHEMA_COHERENCE=PASS
FROZEN_TEMPORAL_STATUS_CONTRACT=PASS
MEASURED_REPEATABILITY_PATH=PASS
GATE0_SUITE=PASS
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
PROTECTED_MEDIA_ACTIVITY=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
```

No merge to main is authorized.
