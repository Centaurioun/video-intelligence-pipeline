# Root I Final Closure Design — True Replay Repeatability, Sandbox Authority, and Global Temporal Monotonicity

**Date:** 2026-09-25  
**Program:** `software-architecture-completion-20260925-v1`  
**Root:** `root-i-gate0-runtime-software-closure`  
**Repository:** `Centaurioun/video-intelligence-pipeline`

## 1. Purpose

This design closes the remaining Root-I software-architecture defects discovered after the first bounded remediation, without widening into real Gate-0 empirical execution.

The accepted objective is:

> Root I may be terminal only when its repeatability software actually compares independently produced repeat observations, its production sandbox boundary cannot persist unobserved launcher identity, and observable non-monotone presentation timing cannot silently project to a valid selected result.

This design does **not** authorize:

- signed/live Stage-B execution;
- provider calls;
- model downloads;
- protected/archive media;
- real diagnostic retrieval evaluation;
- Gate-0 promotion;
- production deployment;
- canonical-main mutation.

## 2. Verified current-state anchor

Current independently reviewed Root-I state:

- canonical main: `72c71b7474968fa2dc88ecf9145489226a4cc986`;
- Root-I remote branch head: `ca1666b21614589ef8d50a07418489490bf201b2`;
- last source/schema/test-changing product commit: `14eb24687360aac2bbe45c18f31781f6de07fd03`;
- current Gate-0 suite reported by Root I: 623 passed, 0 failed;
- current durable handoff records no load-bearing blockers, but fresh falsification still carries four design limitations:
  - V3-002 single-record repeat;
  - V2-002 caller-supplied config as sandbox identity authority;
  - V2-003 synthetic transport persisting sandbox identity when configured binaries are absent;
  - V2-004 cross-window/global non-monotone presentation order not detected.

The last three are not accepted as ordinary residual debt for Root-I terminal closure.

## 3. Governing authority

This design is subordinate to:

1. explicit owner authorization;
2. current project charter/instructions;
3. current frozen Gate-0 implementation specification and errata;
4. the software-architecture-completion master design and execution plan.

Relevant governing repeatability semantics from the implementation specification remain:

- both `frozen-index` and `full-pipeline` are separate repeat attempts;
- repeatability compares canonical identity-bearing projections;
- runtime/host/RSS/thermal/timing observations are excluded from identity;
- any first differing identity-bearing record blocks PASS;
- changed repeat identity is not silently accepted;
- repeat is read-only with respect to predecessor authority except for append-only repeat evidence/receipts.

## 4. Architectural classification

This is an **architectural interface correction**, not a local patch.

Reason:

- V3-002 cannot be closed honestly by changing one comparison predicate;
- the current production CLI compares two projections derived from the same persisted record;
- fixing that requires separating predecessor authority from independently produced repeat observation(s);
- repeat attempt persistence and decision consumption must therefore be clarified as a subsystem interface.

## 5. Considered approaches

### 5.1 Approach A — true repeat attempts and canonical projection comparison — SELECTED

Each repeat invocation produces a new independent repeat observation for one mode:

- `frozen-index`; or
- `full-pipeline`.

The predecessor run remains immutable authority.

The repeat attempt observes/recomputes its mode-specific outputs and writes an append-only repeat-attempt observation. Comparison is between:

- the frozen predecessor's canonical repeatability baseline/projection; and
- the independently produced repeat-attempt projection.

A `MEASURED EQUAL` result requires two distinct provenance identities and two independently materialized projections.

This matches the governing repeatability design most closely.

### 5.2 Approach B — compare two arbitrary persisted runs — REJECTED

This would solve the same-file problem but weakens the intended replay semantics into generic artifact comparison.

Reconsider only if the governing Gate-0 repeat contract is explicitly changed later.

### 5.3 Approach C — keep single-record self-consistency but rename the state — REJECTED

This is honest but does not complete Root-I repeatability software. It would leave true replay deferred and Root I non-terminal.

## 6. Selected repeatability architecture

### 6.1 Core invariant

```
MEASURED_EQUAL
REQUIRES
DISTINCT_PREDECESSOR_AUTHORITY
AND
DISTINCT_REPEAT_ATTEMPT_OBSERVATION
```

The same persisted file, same attempt identity, or same observation identity may not serve as both sides of a measured repeat comparison.

### 6.2 Predecessor authority

The predecessor is an existing `REPORTED` Gate-0 run.

It supplies the frozen control identity:

- run identity;
- frozen source-revision identity;
- sample/window/target identity;
- representation identity;
- ranking identity;
- metrics/config identity;
- declared tool/runtime identity;
- canonical predecessor repeatability projection;
- mode-bound frozen-input digest.

The predecessor bytes are not rewritten by repeat execution.

### 6.3 Repeat attempt identity

Each repeat execution gets a new immutable attempt identity with at least:

- `attempt_id`;
- predecessor run reference;
- repeat mode;
- mode-bound frozen-input digest;
- tool/runtime identity;
- repeat execution state;
- canonical repeat observation/projection;
- comparison result or named refusal.

A repeat attempt is not the predecessor run itself.

### 6.4 Frozen-index repeat semantics

The frozen-index path reuses frozen upstream artifacts that the governing design declares frozen for this mode.

It must still produce a **new repeat observation** for the downstream computation covered by frozen-index repeatability.

It may not obtain `MEASURED EQUAL` by re-reading predecessor result bytes and using them as both expected and observed.

Synthetic/fake adapters may exercise this software path in Root I.

Real archive/model execution remains separately unauthorized.

### 6.5 Full-pipeline repeat semantics

The full-pipeline path performs a fresh in-memory/software recomputation under the same frozen identities using the authorized synthetic/fake fixture environment during Root-I software closure.

It produces a new repeat observation/projection.

If a later real runtime lacks required prerequisites, the real execution path returns `BLOCKED_PREREQUISITE`; software closure must not reinterpret missing prerequisites as a successful repeat.

### 6.6 Canonical projection

The canonical repeatability projection includes identity-bearing content needed by the governing specification, including as applicable:

- source/window/target mapping;
- selected frame identity and exact source-native PTS/timebase evidence;
- representation/vector identity or canonical representation values;
- complete candidate identity/order;
- exact finite scores;
- failure/omission accounting;
- primary and secondary metrics;
- configuration identity;
- identity-bearing runtime/tool fields.

Observation-only host data remains excluded:

- host;
- RSS;
- timing;
- thermal state;
- temperature;
- other explicitly observation-only runtime measurements.

### 6.7 Comparison outcomes

Exactly three semantic outcomes remain:

- `EQUAL` — two independent projections were measured and equal;
- `DIFFERENT` — two independent projections were measured and differ, with first-difference evidence;
- `COMPARISON_NOT_PERFORMED` — one or both authoritative sides were unavailable, invalid, or not independently produced.

A self-comparison must never yield `EQUAL/MEASURED`.

## 7. Persistence and idempotency

### 7.1 Append-only evidence

Repeat must preserve predecessor authority and append only new repeat attempt / comparison evidence.

No existing predecessor result row is rewritten.

### 7.2 Same-terminal/idempotent behavior

Idempotency means:

- rerunning the exact same already-completed repeat request may return the previously sealed repeat result;
- it must not create duplicate attempts or duplicate comparison rows;
- idempotency is keyed by the exact predecessor identity + mode + frozen-input identity + relevant tool/config identity;
- it must not be implemented by comparing a current manifest to itself and calling that measured repeatability.

### 7.3 Self-rewrite resistance

If any identity-bearing predecessor or repeat-observation field changes:

- the relevant digest/projection is recomputed;
- the modified side no longer equals the other unless the independently produced data truly matches;
- caller-supplied digest literals cannot force equality;
- a self-consistent rewrite of one side does not redefine the other side.

## 8. Sandbox authority closure

### 8.1 Current defect family

V2-002 and V2-003 demonstrate that the production preflight path can still persist sandbox identity from a caller-supplied or synthetic-marked config without proving that the configured launcher binaries actually exist and match the observed host identity.

This contradicts the prior owner/coordinator ruling.

### 8.2 Frozen production rule

```
PRODUCTION_SANDBOX_IDENTITY_AUTHORITY
=
SCHEMA_VALIDATED_CONFIG
+
HOST_OBSERVATION_OF_CONFIGURED_BINARY
```

The production preflight path must:

1. load/validate config through the canonical Gate-0 config-validation path or an exactly equivalent schema-bound loader;
2. reject unknown/invalid sandbox fields before using them as authority;
3. require attested binary path to equal the configured binary path;
4. require configured binary existence/observability for a production persistence path;
5. re-observe version/digest identity where the contract declares a real observation;
6. if configured binary cannot be observed, return named `BLOCKED_PREREQUISITE`;
7. persist no sandbox evidence on that refusal.

### 8.3 Synthetic/hermetic test rule

Synthetic/hermetic tests may use:

- a test-specific validated config; and/or
- explicit test-only injected probe objects.

They may not enable a production configuration knob or environment variable that bypasses production host-observation requirements.

A production CLI invocation using the shipped config cannot persist sandbox identity merely because the attestation declares `synthetic`.

## 9. Global temporal monotonicity closure

### 9.1 Current defect

V2-004 shows that presentation order may decrease across window boundaries while every per-target row remains `VALID/SELECTED`.

That violates the accepted requirement:

> observable non-monotone-but-covering presentation timing may not silently become VALID/SELECTED.

### 9.2 Selected rule

Do not add a new status namespace.

Use the existing frozen status vocabulary:

- `NON_MONOTONE`;
- `FAILED`.

At the earliest producer/manifest boundary that sees the relevant observed presentation sequence, perform a whole-observed-sequence monotonicity check over source-native presentation timing.

If the observed presentation sequence contains a strict decrease:

- affected sampling output cannot remain entirely `VALID/SELECTED`;
- the producer or immediate validator must fail closed with the existing `NON_MONOTONE/FAILED` semantics;
- no seconds × nominal FPS inference is permitted;
- decode-order-only differences do not substitute for presentation-order evidence.

The exact row projection may reuse existing row-level semantics, but the global condition must be observable in the serialized/validated software result.

## 10. Interaction with existing Root-I closures

The new work must preserve:

- unconditional config-path equality;
- evidence-class discipline;
- producer/schema coherence;
- frozen temporal vocabulary;
- no silent schema widening;
- measured comparison object forgery resistance;
- Gate-0 verifier closure;
- no provider/model/protected-media activity.

The previous repairs remain valid unless a regression proves otherwise.

## 11. Non-goals

This design does not require Root I to implement:

- live signed Stage-B sandbox execution;
- real archive replay;
- real model inference;
- real provider calls;
- Gate-0 empirical retrieval evaluation;
- sequence-wide scientific benchmark scoring;
- Gate-1/2/3 behavior;
- Root-H shared source-authority resolver reconciliation.

## 12. Expected write surfaces

A later implementation plan may authorize the minimum necessary subset of:

- `src/gate0/cli.py`;
- `src/gate0/repeat.py`;
- Gate-0 repeat attempt/report/lifecycle modules already in Root-I authority;
- `src/gate0/config.py` only if canonical config loading must be reused at CLI boundary;
- `src/gate0/temporal.py`;
- `schemas/gate0/**` only if an existing repeat-attempt artifact needs explicit versioned fields;
- `tests/gate0/**`;
- `scripts/verify-gate0.py`;
- Root-I durable state.

No shared verifier or sibling-root product surface is implied by this design.

## 13. Required implementation properties

### Repeatability

- two independent provenance identities;
- no same-file/same-attempt self-comparison;
- synthetic fixtures can exercise both modes without real media/provider/model activity;
- `EQUAL` requires independent projections;
- mutation of `ranked_candidates` or any other repeat identity key is detectable against an independent baseline/observation;
- non-performed comparison cannot reach PASS.

### Sandbox

- caller config is schema-validated;
- unknown/invalid sandbox fields fail before authority use;
- absent configured binaries produce named `BLOCKED_PREREQUISITE`;
- production synthetic-marker bypass is impossible;
- blocked path persists no sandbox evidence.

### Temporal

- global/cross-window presentation inversion is detected;
- no new status enum is introduced;
- source-native presentation PTS/timebase remains authority;
- monotone positive controls remain valid.

## 14. Required falsification targets

Fresh non-author lanes must attack at least:

### Repeat

- same manifest on both sides;
- same attempt ID with two paths;
- same bytes copied to two locations without independent repeat provenance;
- mutate only `ranked_candidates`;
- mutate scores/order;
- mutate tool/runtime identity;
- tamper caller digest;
- missing repeat observation;
- frozen-index honest positive;
- full-pipeline synthetic honest positive;
- idempotent rerun after a sealed successful repeat.

### Sandbox

- invalid caller config;
- unknown sandbox key;
- substitute executable;
- configured binary absent;
- `synthetic` version marker in production CLI;
- hermetic test seam leakage into production;
- honest observed configured binaries.

### Temporal

- cross-window strict decrease;
- within-window decrease;
- duplicate PTS without decrease;
- missing PTS;
- monotone VFR;
- decode-order inversion with monotone presentation PTS.

## 15. Completion semantics

Root I is accepted for Root N only when all are true:

```
ROOT_I_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE

TRUE_REPEAT_ATTEMPT_SEPARATION=PASS
INDEPENDENT_REPEAT_PROJECTION_COMPARISON=PASS
SAME_RECORD_SELF_COMPARISON_CANNOT_MEASURE_EQUAL=PASS
REPEAT_IDENTITY_MUTATION_DETECTED=PASS

PRODUCTION_CONFIG_SCHEMA_BINDING=PASS
ABSENT_CONFIGURED_BINARY_FAIL_CLOSED=PASS
PRODUCTION_SYNTHETIC_BYPASS=REFUSED

GLOBAL_PRESENTATION_MONOTONICITY=PASS
FROZEN_TEMPORAL_STATUS_NAMESPACE=PRESERVED

GATE0_SUITE=PASS
GATE0_VERIFIER_FULL_BATTERY=PASS

PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
PROTECTED_MEDIA_ACTIVITY=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO
```

## 16. Rejected-alternative reconsideration triggers

Reconsider Approach B only if the owner explicitly changes the Gate-0 repeat contract from replay execution to persisted-run comparison.

Reconsider a new temporal status field only if the existing `NON_MONOTONE/FAILED` projection is proven incapable of representing the global condition without losing required row semantics.

Reconsider production synthetic sandbox identity only under a separately approved runtime architecture that explicitly defines synthetic launcher provenance as a distinct non-real claim class.

## 17. Root-N / later routing

Still routed outside Root I:

- Root-H/current-root source-authority resolver mismatch -> Root N;
- Stage-B signed/live probe -> later explicit authorization;
- real diagnostic retrieval outcome -> Chapter 2;
- archive/model/provider execution -> Chapter 2/authorized runtime;
- Gate promotion -> separate owner decision.

## 18. Owner-approved design decision

The owner explicitly approved:

```
APPROACH_A=
TRUE_TWO-SIDE_REPLAY_ATTEMPT
+
CANONICAL_PROJECTION_COMPARISON
```

This design therefore supersedes the single-record repeat semantics as an acceptable terminal implementation for Root I.
