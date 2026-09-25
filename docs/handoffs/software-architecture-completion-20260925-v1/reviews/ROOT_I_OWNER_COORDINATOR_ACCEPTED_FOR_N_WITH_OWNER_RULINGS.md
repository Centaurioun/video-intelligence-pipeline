# Root I Owner/Coordinator Final Review — Accepted for Root N with Explicit Owner Rulings

**Date:** 2026-09-25  
**Reviewed Root-I remote head:** `9a71350365d94e296255991d9628aeaf213bf459`  
**Product terminal:** `49a4ad780a3e6791ea34bc5e6ddb6c009e40a22f`  
**Final-closure start:** `ca1666b21614589ef8d50a07418489490bf201b2`  
**Canonical main:** `72c71b7474968fa2dc88ecf9145489226a4cc986`

```
STATUS=ROOT_I_ACCEPTED_FOR_N
ROOT_I_ACCEPTED_TERMINAL=YES
MAIN_INTEGRATION_READY=NO
```

## Independently verified repository facts

- canonical main remains exactly `72c71b7474968fa2dc88ecf9145489226a4cc986`;
- the actual Root-I branch is `execution/software-architecture-completion-20260925-v1/root-i-gate0-runtime-closure`;
- that remote branch points exactly to `9a71350365d94e296255991d9628aeaf213bf459`;
- `9a713503...` is a handoff/state-only child of `49a4ad780...`;
- `49a4ad780...` is the last source/schema/test-changing commit;
- the final closure is ten commits ahead of `ca1666b2...` and zero behind that continuation start;
- all changed product paths are inside the Root-I-authorized Gate-0 surfaces;
- no canonical-main mutation is observed.

Reported suite/verifier counts are Root-I execution evidence and were not independently rerun by this coordinator.

## Accepted Root-I closures

The final product state substantively closes the four load-bearing families that previously blocked Root-I acceptance:

```
TRUE_REPEAT_ATTEMPT_SEPARATION=PASS
INDEPENDENT_REPEAT_PROJECTION_COMPARISON=PASS
SAME_RECORD_SELF_COMPARISON_CANNOT_MEASURE_EQUAL=PASS
REPEAT_IDENTITY_MUTATION_DETECTED=PASS

PRODUCTION_CONFIG_SCHEMA_BINDING=PASS
ABSENT_CONFIGURED_BINARY_FAIL_CLOSED=PASS
PRODUCTION_SYNTHETIC_BYPASS=REFUSED

GLOBAL_PRESENTATION_MONOTONICITY=PASS
FROZEN_TEMPORAL_STATUS_NAMESPACE=PRESERVED
```

### Repeatability

The old single-record fresh-read self-comparison route is gone.

A measured comparison now uses provenance-distinct `RepeatObservation` instances, and both projection identity and mode-bound frozen-input identity are rederived from observation content.

Production CLI has no real repeat executor and fails closed with `REPEAT_EXECUTOR_UNAVAILABLE`; synthetic/fake execution is reachable only through the keyword-only internal test seam.

The final re-attack defects concerning malformed produced rows, arbitrary frozen-input digests and verifier/schema disagreement were repaired at the product terminal.

### Sandbox

The caller config is consumed through the canonical Gate-0 config loader.

Absent configured binaries fail closed before persistence.

Observed binary version/digest is now the durable identity source for placeholder declarations; a concrete declaration that contradicts host observation refuses rather than persisting false evidence.

The production synthetic bypass remains refused when configured binaries are unavailable.

### Temporal

Whole-observed-sequence presentation-PTS monotonicity is checked with exact rational source-native timing.

Cross-window strict decreases cannot silently remain all `VALID/SELECTED`.

The existing `NON_MONOTONE/FAILED` vocabulary is preserved.

## Owner ruling 1 — V-REPEAT-001

```
ID=V-REPEAT-001
DISPOSITION=ACCEPTED_THREAT_MODEL_BOUNDARY
ROOT_I_BLOCKER=NO
ROUTE=ROOT_O_COLD_REVIEW_AND_FUTURE_TRUST_ANCHOR_ARCHITECTURE_IF_REQUIRED
```

A malicious actor with arbitrary write access to the entire `run_manifest.json` can hand-author a globally self-consistent predecessor/attempt/comparison state and make the idempotent sealed-result reader accept `EQUAL/MEASURED` without invoking the executor.

That finding is real.

However, the current approved Root-I architecture provides **content binding and internally consistent provenance**, not cryptographic authenticity of the entire persisted run directory.

No external signing key, MAC key, append-only external ledger or immutable trust service exists in the approved architecture.

Therefore a software-only digest inside the same attacker-writable manifest cannot distinguish:

- a genuine previously sealed repeat; from
- a fully rewritten self-consistent forgery.

Closing that class honestly requires a new external trust anchor.

### Interpretation of the approved self-rewrite rule

The approved design requirement:

> a self-consistent rewrite of one side does not redefine the other side

continues to hold for the software comparison/content-binding model:

- mutating one measured projection cannot redefine the independent other projection;
- caller-supplied digest literals cannot force equality;
- same attempt / same observation provenance cannot become measured equality;
- production cannot manufacture equality from predecessor bytes.

It does **not** establish hostile-at-rest authenticity when the attacker is allowed to replace all persistence records that assert both observation provenance and the sealed receipt.

Owner ruling:

> Arbitrary malicious whole-manifest replacement is outside Root-I software-closure threat scope. A future runtime that requires hostile-at-rest tamper resistance must introduce a separately approved external trust-anchor architecture.

Do not describe the current manifest as cryptographically authenticated or tamper-proof.

Root O must re-test that this boundary has not been silently widened by integration.

## Owner ruling 2 — F-SANDBOX-001

```
ID=F-SANDBOX-001
DISPOSITION=ACCEPTED_CURRENT_CONFIG_AUTHORITY_BOUNDARY
ROOT_I_BLOCKER=NO
ROUTE=CHAPTER_2_OR_LIVE_STAGE_B_RUNTIME_POLICY
```

The approved frozen rule is:

```
PRODUCTION_SANDBOX_IDENTITY_AUTHORITY
=
SCHEMA_VALIDATED_CONFIG
+
HOST_OBSERVATION_OF_CONFIGURED_BINARY
```

That rule does not contain a launcher/interpreter path allow-list, signed-config root or repository-pinned executable-path policy.

Therefore a caller-authored config that is genuinely schema-valid and names existing binaries satisfies the current rule once those binaries are observed.

That is not a violation of the frozen Root-I design.

The remaining question is a **runtime policy** question:

> Which config/path authorities are acceptable for a later live Stage-B execution?

That decision is deferred until the separately authorized live/runtime chapter.

Mitigating current fact: the caller-nominated path is not itself the actual launcher execution path; the current launcher template remains separately fixed. This does not remove the policy question, but it prevents this Root-I preflight observation boundary from silently selecting the executed launcher.

Do not add an allow-list or signed-config policy inside Root N as an integration patch.

## Non-blocking residuals

The remaining Root-I residuals stay explicit and non-blocking, including:

- F-TEMPORAL-002 whole-sequence conservative over-refusal;
- F-TEMPORAL-003 iterable-order assumption on the current synthetic adapter boundary;
- F-TEMPORAL-004 equivalent-timebase conservative refusal;
- V-ST-002/004/005 probe observation/liveness hardening debt;
- V-REPEAT-006 dead divergent helper;
- V-REPEAT-007 no-production-caller record-route semantics;
- PROB-ROOT-I-001 Root-H/current-root source-authority resolver normalization -> Root N;
- GAP-I-009 live signed Stage-B probe -> separate authorization;
- GAP-I-010 Gate-2 reliability -> Root L;
- GAP-I-011 currently NOT_OBSERVED stage-policy revalidation;
- GAP-I-012 cwd-dependent test harness hygiene;
- latent validator-hardening debt;
- real archive/model/provider/Gate-0 outcome/Gate promotion work.

## Root-N contract

Root N may consume immutable Root-I input:

`9a71350365d94e296255991d9628aeaf213bf459`

with product terminal:

`49a4ad780a3e6791ea34bc5e6ddb6c009e40a22f`.

Root N must preserve:

- production no-executor fail-closed repeat semantics;
- provenance-distinct repeat comparison;
- schema/producer/verifier coherence;
- canonical config-loader boundary;
- host-observed sandbox identity persistence;
- absent-binary fail-closed behavior;
- frozen temporal status vocabulary;
- whole-sequence presentation monotonicity;
- canonical evidence taxonomy.

Root N owns only the already-known cross-root convergence item `PROB-ROOT-I-001` and any new integration defect actually caused by combining accepted roots.

Root N is not authorized to invent a trust-anchor/signature architecture or a sandbox executable allow-list merely because these owner rulings exist.

## Final disposition

```
ROOT_I_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE
ROOT_I_ACCEPTED_FOR_N=YES
DO_NOT_MERGE_MAIN
```

This acceptance is software-architecture acceptance under the current charter, not Gate-0 empirical completion, live Stage-B approval, provider authorization or Gate promotion.
