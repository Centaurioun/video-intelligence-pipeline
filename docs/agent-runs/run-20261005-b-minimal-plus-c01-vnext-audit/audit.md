# H3-B-Minimal+ C01-vNext Core Delta Audit

**Task:** `H3-B-MINIMAL-PLUS-C01-VNEXT-CORE-DELTA-AUDIT`  
**Type:** `READ_ONLY_PREPARATORY`  
**Disposition:** `PARAMETER_REFRESH`  
**Implementation:** None; C01 implementation was not started.  
**Comparison root:** `origin/integration/h3-a07-verified-adoption-20261005` at `b36d2513` (tree recorded in receipt).  
**Plan:** `docs/superpowers/plans/2026-10-05-h3-e02-c01-c02-b-minimal-plus-implementation-plan.md` at `4d32dfe9`; successor maps under `docs/agent-runs/run-20261005-h3-e02-c01-c02-b-minimal-plus-plan/`.

## Decision

The planned `h3-c01-core-v1.0.1` successor remains a requalification/rebuild, not a semantic redesign. The changed input is the `vip_fvs_real_source_service` blob, from `f90ec1430a83e125f42e88d8a76e7c9d4910fb0f` to the planned E02 output `0649d75ef004bf164407d3e69b4b3fe0334f118d`. That service delta tightens publication eligibility by independently rerunning Gate-3 binding eligibility on the measured refinement and requiring its stored measured timebase numerator to be exactly one. It does not change the `SourceBinding`/manifest interface or the Gate-0 inventory identity contract C01 implements.

This classification is conditional on P3 producing and verifying the planned E02 outputs and P6 adopting that exact E02 successor. At C01 execution, refresh the actual E02 SHA/tree and all consumed fingerprints from the adopted controller. If E02's realized outputs differ from the planned blobs below or alter the source-adapter/identity interface, stop and reassess; that would be new evidence, not covered by this audit.

## Exact changed inputs

- C01 v1.0.0 currently consumes `vip_fvs_real_source_service=f90ec1430a83e125f42e88d8a76e7c9d4910fb0f`. Its other recorded inputs are `canonical_contracts=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, `real_source_fvs_reconciliation=18f4817073e24a24661bdb8e8f49fb0c5fdf2d22`, and `vip_fvs_source_adapter=02971473c5fee65e3018ea2ef06f731dc2ba6be5`.
- Planned E02 output blobs are service `0649d75ef004bf164407d3e69b4b3fe0334f118d`, ReviewBundle `0e0f802385e8393caf63c92e9b4629cefb2bc258`, and HumanDecision `ecc7c76ff8153f75c85e7e328a4bd22c38fea18d`. C01 directly consumes only the service output; the other two are E02 outputs used by the broader cutover/downstream consumers.
- The service diff adds an authoritative Gate-3 `is_binding_eligible(authoritative)` check before publication and rejects measured timebases whose numerator is not exactly `1`. Existing authority, source probe, evidence-class, and publication revalidation behavior remains in force.
- The cutover must bind all three registry blobs to the exact E02 candidate SHA (never `@main`), verified against the intended output blob IDs. C01's consumed service fingerprint must resolve from that adopted registry/root.

## Stale C01 assumptions to refresh

- The v1.0.0 core's service fingerprint is stale after the E02 cutover; it cannot be reused as current evidence.
- The historical C01 candidate `c52b1b8089b2f903cab08ceb673913bab736d5d0` / tree `fe0e97ca12ad5855b595affd177afb2c8aa9b40e` was built against the old service blob. It is evidence for the baseline and diff only, not a successor identity.
- Refresh actual adopted E02 SHA/tree, service blob, C01 base/root, C01 core/index hash, current C03 ownership, and any controller outcomes before launch. The audit's fetched comparison root has B05 adoption recorded; use the then-current accepted authority root at execution, not an older recovery snapshot.
- C01's existing `SourceBinding` and inventory APIs must be checked against the exact service output at execution. Present evidence shows no type/signature change; this is a compatibility check, not a reason to redesign the adapter.

## Preserved product behavior

Preserve the C01 v1.0.0 task semantics and require all original manifest behaviors: immutable `SourceBinding` inputs; logical revision, content digest, locator, policy/custody, and inventory provenance remain separate; canonical UTF-8 ordering; reject duplicate revision IDs and duplicate current locators; allow identical byte digests at distinct locators without collapsing occurrences; canonical closed JSON and digest verification; loading does not open/probe/hash/decode/mutate source media; single-source `inventory_source` compatibility; no promotion of `RealSourceProbeBinding` into Gate-0 inventory identity; and no source mutation.

The E02 change adds a fail-closed publication predicate/timebase requirement to the real-source service. It does not authorize interpreting semantic timestamps as cuts, converting probes into inventory bindings, or changing manifest identity rules.

## Expected requalification

Run against the exact adopted E02 service and a fresh C01 candidate identity, with `h3-c01-core-v1.0.1` preserving v1.0.0 bytes and recording the new consumed service fingerprint and exact VERIFIED E02 dependency:

1. `tests/vip_fvs/unit/test_source_adapter.py` — full C01 manifest identity, canonical serialization/digest, tamper rejection, no-source-I/O, and immutability cases.
2. `tests/vip_fvs/unit/test_real_source_service.py` — prepare/refusal/publication behavior against the E02 service; include the E02 authoritative eligibility and exact numerator cases from the adopted suite.
3. Run directly implicated additional tests only if the new service delta exposes a regression; any behavior repair needs a concrete RED first.
4. Verify exact candidate SHA/tree, consumed service blob `0649d75ef004bf164407d3e69b4b3fe0334f118d`, exact E02 dependency SHA/tree, and authority/core/index provenance. Requalification-only is valid only with fresh authority, tests, verification, review, and a genuinely new candidate identity; no historical relabel or empty commit.

## Write-domain overlap

- C01 owns its versioned core/metadata/index/overlay and C01 source-adapter/test/run paths. The minimal expected product write is `src/vip_fvs/source_adapter.py` plus `tests/vip_fvs/unit/test_source_adapter.py` only if implementation changes are evidenced; otherwise these are read-only inputs during requalification.
- The Atlas at the comparison root also lists `src/vip_fvs/real_source_service.py` and `tests/vip_fvs/unit/test_real_source_service.py` in C01's broad write domain. C03's current Atlas write domain independently includes `src/vip_fvs/real_source_service.py`. This is a real potential path overlap. The B-Minimal+ plan already constrains C01 service changes to evidence-backed changes with C03 ownership explicitly resolved; preserve that gate. Do not let C01 and C03 write that path concurrently. C02 also inherits service-path overlap later and must follow the plan's ownership-narrowing rule.
- No overlap is needed for requalification-only C01 work: C01 run/core/evidence paths and its tests can be isolated while the shared service is read-only.

## Controller and registry transition

The approved sequence remains: exact E02 successor verification; one complete controller proposal root that pins all three registry sources to that E02 SHA and records E02 `VERIFIED`, C01/C02/C03/E03 `DIRTY_BY_CONTRACT_DELTA`; whole-root verification; one expected-old non-force authority update; then a fresh C01 successor candidate and exact verification; then a separate controller-root adoption of C01 only after verification. C02 follows C01 adoption. Do not mutate controller state or registry during C01 build/requalification. Preserve unrelated accepted outcomes in each latest-root reconciliation. No pointer bootstrap/cutover is authorized by this audit.

## Final classification

`PARAMETER_REFRESH` — the B-Minimal+ plan remains semantically exact for C01. Refresh execution-time base, E02 SHA/tree and actual outputs, C01 consumed fingerprint/dependency, and shared-path ownership. The planned E02 service delta is bounded and orthogonal to C01 manifest semantics. A semantic redesign is not supported by the inspected evidence.
