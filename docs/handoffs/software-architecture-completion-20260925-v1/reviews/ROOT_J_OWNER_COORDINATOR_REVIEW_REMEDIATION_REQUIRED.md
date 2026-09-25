# Root J Owner/Coordinator Review — Remediation Required

**Date:** 2026-09-25
**Reviewed remote Root-J head:** `44ac8ffe40f2ce75162c63425bd62d899a44637d`
**Product/code terminal before handoff commit:** `cf060f09f62dfe01aeea9e2cbf5e910a02e0bf5a`
**Base:** `72c71b7474968fa2dc88ecf9145489226a4cc986`

```
STATUS=ROOT_J_REMEDIATION_REQUIRED
ROOT_J_ACCEPTED_TERMINAL=NO
MAIN_INTEGRATION_READY=NO
```

## Verified clean facts

- Remote Root-J ref is exactly `44ac8ffe...`.
- Canonical main remains `72c71b74...`.
- Root-J is nine ordinary commits ahead of its frozen base.
- The base-to-head delta contains exactly 55 paths and all are inside the authorized Root-J product/test/schema or Root-J durable-state domains.
- The final `44ac8ffe...` commit adds only the durable `handoff.json`; product/test code is unchanged after `cf060f09...`.
- The reported 343 Gate-1 / 179 Gate-0 / 955 combined test results are Root-J execution evidence; no GitHub CI attestation is claimed.

## Finding dispositions

### J-R1 — L06 frozen-denominator finding

```
DISPOSITION=REJECTED_AS_FRAMED_CONFIRMED
BLOCKER=NO
```

The historical binding Gate-1 design explicitly requires metrics to retain the frozen denominator and forbids runtime failures/empty outputs from shrinking the denominator to successful outputs. Root J was correct not to exclude OMITTED/NOT_RUN units from the frozen estimand merely to satisfy L06.

The residual absence of a concrete preregistered coverage-rule surface is preserved as future protocol/preregistration work unless later software closure proves a representation carrier is required. It must not be “fixed” by changing the frozen denominator.

### J-R2 — schema/runtime contract contradiction

```
DISPOSITION=CONFIRMED_LOAD_BEARING_SOFTWARE_BLOCKER
```

At the reviewed head:

- `schemas/gate1/evaluation_inputs.v1.json` declares `evaluation_input_id / label_version_ref / judgment_refs ...`;
- the producer and verifier actually persist/consume `schema_version / label_version / labels / metric_name / threshold / comparison`;
- `schemas/gate1/result.v1.json` is closed to three status fields while emitted `result.json` also contains schema/mode/synthetic-nonclaim fields;
- registry schema identifiers exist without corresponding runtime schema files/mappings.

This contradicts the historical approved plan's explicit statement that `frozen_evaluation_inputs.json` is schema-closed by `evaluation_inputs.v1.json`, and that `result.json` contains the independent status fields plus synthetic nonclaims.

Root J owns both `src/gate1/**` and `schemas/gate1/**`; this is not outside Root-J write authority.

### J-R3 — incomplete artifact/payload closure

```
DISPOSITION=CONFIRMED_LOAD_BEARING_SOFTWARE_BLOCKER
```

The historical design requires a versioned closed artifact registry and fail-closed rejection of malformed/unsupported schemas. Remaining payload-key/schema closure gaps therefore cannot be deferred while claiming a coherent framework.

### J-R4 — registry/path confinement

```
DISPOSITION=CONFIRMED_LOAD_BEARING_SOFTWARE_BLOCKER
```

Caller-supplied registry paths must not escape the run root, and write/load entry points must not accept an unvalidated registry. The historical plan explicitly requires writing only within the supplied synthetic destination and exact run-root closure.

### J-R5 — treatment-axis synthetic representability

```
DISPOSITION=CONFIRMED_SOFTWARE_CAPABILITY_BLOCKER
```

The approved software-completion design says J completes machinery required to **express, run synthetically, seal, compare, verify, and account for future representation/capability benchmarks**.

The reviewed top-level `run_synthetic` path hard-codes `config_digest` as the treatment and emits only a partial material descriptor projection. Lower-level `comparison.py` can express other treatment fields, but the current end-to-end synthetic path cannot exercise a representation/model-oriented treatment such as `canonical_representation_ref` or `requested_model`.

Remediation must make the synthetic harness capable of exercising legally synthetic treatment axes needed to falsify future representation/capability benchmark machinery, while preserving synthetic nonclaims and refusing fields whose variation would falsely claim a real resolved/observed state.

### J-R6 — verifier outcome-matrix test efficacy

```
DISPOSITION=REMEDIATION_REQUIRED
```

The verifier's FAILED / NOT_RUN / BLOCKED / INVALID_PROTOCOL branches need persisted-root coverage sufficient to detect a forged PASS if those branches regress.

### J-R7 — producer-independence oracle

```
DISPOSITION=REMEDIATION_REQUIRED
```

A narrow source-text substring scan is insufficient as the principal oracle for verifier independence. Replace/supplement it with a structural/runtime test that would fail if the verifier depends on producer ranking/evaluation implementation.

### J-R8 — terminal SHA naming

```
DISPOSITION=BOOKKEEPING_CLARIFICATION
BLOCKER=NO
```

The durable handoff lives in a later docs/state commit than the product terminal it records. A commit cannot trivially contain its own final Git SHA. Future handoff wording must distinguish:

- `PRODUCT_TERMINAL_SHA` — exact product/test state being certified;
- `DURABLE_HANDOFF_PARENT_OR_PRODUCT_SHA`;
- final remote branch head reported after the handoff commit.

Do not manufacture recursive self-SHA semantics.

## Required next state

Root J must resume on its existing execution branch and close J-R2 through J-R7 with TDD/systematic debugging and fresh falsification.

The only architecture item permitted to remain deferred is the exact future scientific/preregistered coverage rule itself; frozen-denominator semantics remain unchanged.

A new terminal claim is acceptable only when:

```
ROOT_J_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE
SCHEMA_RUNTIME_COHERENCE=PASS
ARTIFACT_CLOSURE=PASS
REGISTRY_PATH_CONFINEMENT=PASS
SYNTHETIC_REPRESENTATION_AXIS_EXERCISE=PASS
VERIFIER_STATE_MATRIX_ORACLE=PASS
VERIFIER_PRODUCER_INDEPENDENCE_ORACLE=PASS
```

No merge to main is authorized.
