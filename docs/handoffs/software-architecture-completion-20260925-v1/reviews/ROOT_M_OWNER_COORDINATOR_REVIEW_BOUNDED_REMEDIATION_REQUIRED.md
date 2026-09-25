# Root M Owner/Coordinator Review — Bounded Receipt Remediation Required

**Date:** 2026-09-25
**Reviewed remote head:** `ab113cb9b70e97147a2689df786ecea3094c1522`
**Recorded content/state terminal:** `ecc802d588520afc3fd1b4115b1b02ce8a85c7b5`
**Last source/test-changing commit observed before final docs/state commits:** `929ed0d80bce87d590b8b2fa38727534ed7d9466`
**Base:** `72c71b7474968fa2dc88ecf9145489226a4cc986`

```
STATUS=ROOT_M_BOUNDED_REMEDIATION_REQUIRED
ROOT_M_ACCEPTED_TERMINAL=NO
MAIN_INTEGRATION_READY=NO
```

## Independently verified clean facts

- canonical main remains `72c71b7474968fa2dc88ecf9145489226a4cc986`;
- remote Root-M head is exactly `ab113cb9...`;
- Root-M is 20 ordinary commits ahead of the frozen base;
- the final `ab113cb9...` commit adds only `root-m/handoff.json`;
- the immediately preceding `ecc802d5...` commit changes only Root-M disposition/open-problem/orchestration records;
- Root-M did not modify Root-G protected `real_source_service.py` or `real_plan.py`;
- Root-M source/schema/test changes are concentrated in the declared editorial/render/QC family.

The reported `1071 passed`, `825 passed`, and related runtime results remain Root-M local execution evidence; this coordinator did not rerun those suites.

## Bookkeeping clarification

GitHub base-to-final-branch diff contains **56 paths**, while the handoff's internal changed-path inventory records 55 because it describes the pre-handoff content/state terminal and omits the final handoff file itself.

This is not a product defect.

Future terminal reporting should distinguish:

- `PRODUCT_OR_CONTENT_TERMINAL_SHA`;
- `FINAL_REMOTE_BRANCH_HEAD`;
- `PRODUCT_DELTA_PATH_COUNT`;
- `FINAL_BRANCH_DELTA_PATH_COUNT`.

## Authority ruling

Root M's owner-authorized write family included `src/gate3/**`.

The prior Root-G design's `src/gate3/** = NO DELTA` statement described **Root G's own closure design**, not a permanent prohibition against a later owner-authorized Root-M repair.

Root M may not use a self-imposed narrower survey classification to defer a load-bearing defect in its own declared mission when:

1. current explicit owner authorization grants the relevant path; and
2. the defect directly violates the Root-M terminal capability.

The Root-M master design explicitly requires:

- safe render/QC contracts;
- receipt/QC/provenance binding;
- deterministic generated/synthetic render verification;
- a coherent editorial/render/QC software chain.

## Mandatory remediation

### M-R1 — named-byte stream identity fail-open

```
SOURCE=historical M-DELTA-04 / W8-F01
DISPOSITION=CONFIRMED_LOAD_BEARING_ROOT_M_BLOCKER
```

At the reviewed head, `gate3.receipt.verify_verifier_report` validates internally self-consistent attestation fields and compares them to a persisted measurement record, but it does not independently re-measure the attestation's named bytes.

Root M's own W8 reproduction demonstrated a named file whose actual selected video stream is 1 being accepted with an attestation and measurement artifact claiming stream 0, reaching:

```
m3_would_be_claimable=True
m3_blocked_by=None
evidence_errors=[]
```

This contradicts receipt/QC/provenance binding and is not merely a future Gate-promotion issue.

Required property:

> a receipt/verifier-consumption path must independently bind the accepted stream identity to the named bytes before claimability can be true.

Use existing byte-bound Gate-3 measurement primitives where appropriate. Do not trust a caller-authored stream scalar merely because multiple producer records agree with each other.

### M-R2 — endpoint-membership self-certification

```
SOURCE=historical M-DELTA-07 / W8-F02
DISPOSITION=CONFIRMED_LOAD_BEARING_ROOT_M_BLOCKER
```

At the reviewed head, `endpoints_are_pts_members=True` is consumed as a self-declared boolean. W8 demonstrated an endpoint 7 over measured presentation PTS `(0,40,80)` being accepted by `verify_verifier_report`.

Required property:

> any receipt/verifier path that treats endpoint-membership as verified must rederive that membership from attributable named-byte presentation evidence and the actual subject endpoints, or fail closed when it lacks enough information to do so.

No boolean self-certification may create that authority.

## Residuals that MAY remain routed to N/O

The bounded continuation does **not** reopen the entire Gate-3 architecture.

The following may remain explicit produced-contract/open-problem items unless remediation proves they are necessary to close M-R1/M-R2:

- `M-DELTA-01` / `M-DELTA-08` lower-level Gate-3 plan/digest symmetry issues, because current Root-G REAL planning and Root-M bridge have stricter caller-side predicates;
- `M-DELTA-05` shared `schema_subset` feature incompleteness, provided Root-M's load-bearing human-decision path remains independently closed by its Python/runtime checks and no repaired receipt path relies on ignored schema features;
- `M-DELTA-06` absent historical scripts/docs references;
- `M-OPEN-01` / `M-OPEN-02` optional external plan-artifact readback/attempt-identity architecture questions;
- `M-OPEN-03` generalized Gate-3 output-root architecture;
- low/info hygiene items;
- K-owned revision-resume caller integration.

If the remediation discovers that any of these is actually required for a coherent receipt/QC/provenance chain, it must be promoted to a Root-M blocker rather than silently deferred.

## Required post-repair falsification

Fresh independent lanes must try to falsify at least:

1. named bytes with real stream 1 + forged attestation/measurement stream 0;
2. named bytes with real stream 0 + forged bool/float stream identity;
3. endpoint not in measured presentation PTS with self-declared `endpoints_are_pts_members=True`;
4. missing/unresolvable named bytes;
5. honest positive control;
6. existing Root-G temporal/evidence regressions.

## Required terminal state

A new M terminal claim is acceptable only when:

```
ROOT_M_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE
RECEIPT_NAMED_BYTE_STREAM_BINDING=PASS
RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION=PASS
ROOT_G_COMPATIBILITY=PASS
PROTECTED_MEDIA_ACTIVITY=NONE
PRODUCTION_RENDER_ACTIVITY=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
```

No merge to main is authorized.
