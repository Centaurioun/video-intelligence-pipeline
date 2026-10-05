# H3-E02 / H3-C02 Real-Source Service Transition Design

**Task:** `H3-E02-C02-REAL-SOURCE-SERVICE-CONTRACT-TRANSITION-DESIGN`

**Status:** `E02_C02_CONTRACT_TRANSITION_DESIGN_READY`

**Approval gate:** Owner design approval pending before implementation planning.

**Scope:** Architecture and evidence design only. No Atlas, controller, contract registry, or product implementation changes are authorized by this document.

## Decision to be approved

Use **Alternative B: governed contract advancement with a new C02-compatible successor candidate and reverification**, preserving the old E02 and C02 candidate evidence and frozen cores byte-identically. The stable controller at `8c80fe3…` records C02 as `VERIFIED` on candidate `44a7d4d…` using core v1.0.2 and records E02 as `READY` with a null candidate; the blocked evidence branch also captures the attempted E02 adoption as blocked. Keep the current registry pin at `f90ec1430a83e125f42e88d8a76e7c9d4910fb0f` until the producer and consumer successor evidence is complete and separately authorized for controller/registry publication.

Alternative A is the smallest idea, but the evidence does not show a way to preserve the exact E02 fail-closed behavior while restoring the prior `real_source_service.py` blob and making no new shared-surface change. ReviewBundle v2 rejects numerator values other than one, but current E02 also independently reruns Gate-3's byte-bound eligibility predicate and rejects before writing either artifact. The frozen service writes the refinement record before calling ReviewBundle creation. Simply deleting the early service checks therefore weakens C2 validation and can leave a refinement artifact after bundle rejection.

## Immutable inputs and current state

| Evidence | Exact identity |
|---|---|
| Stable controller authority | `8c80fe356a94e20eb7a7fbb1b6e19643029a9284` |
| Blocked evidence branch / HEAD | `integration/h3-e02-verified-adoption-e03-ready-20261005` / `5fe47047671d928614325f7a9fff954751a58f48` |
| E02 candidate / tree | `68e43c3c4e833f3ec4b8cf40a5445c3bdef61b6e` / `cac6717d105f0c803ba1af4cce367b144ced5ca2` |
| E02 service blob / old registry fingerprint | `0649d75ef004bf164407d3e69b4b3fe0334f118d` / `f90ec1430a83e125f42e88d8a76e7c9d4910fb0f` |
| C02 candidate / tree / consumed fingerprint | `44a7d4d931d5219efc781f8da54fab850ba8bcc1` / `5206b1f5c326596a02ec2295202db374f8d42ce5` / `f90ec1430a83e125f42e88d8a76e7c9d4910fb0f` |
| C02 frozen-core rule | Stable core v1.0.2 says a changed consumed fingerprint invalidates the core until reconciled (`.orchestration/remaining-work/prompts/H3-C02/v1.0.2/core.md`, lines 37–48). |
| Stable controller state | C02 is `VERIFIED`; E02 is `READY` with candidate null; E03 is `DIRTY_BY_CONTRACT_DELTA`; A06 and E02 are in the stable `ready_h3_ids` list (`atlas/atlas.json` and `atlas/progress.json` at `8c80fe3…`). |
| Blocked E02 attempt | Focused tests passed (142, 0 failures), but that attempted candidate adoption was blocked; independent registry review was STOP. Both records are in the supplied evidence branch under `.orchestration/remaining-work/runs/H3-E02/`. |

## Behavior and boundary analysis

### What E02 changes in the service

The exact E02 diff adds (1) `gate3.refinement.is_binding_eligible(authoritative)` revalidation rather than trusting only the adapter wrapper's boolean, and (2) an exact stored-timebase rule requiring `num == 1`. The service then validates the measured timebase against the probe and validates the normalized, persisted evidence projection. It completes these checks before the first refinement write (`src/vip_fvs/real_source_service.py` at E02 candidate lines 402–419 and 454–497). The refinement artifact is written at lines 507–519; ReviewBundle validation and publication follow at lines 525–549.

### ReviewBundle v2

The already-existing ReviewBundle v2 validator rejects `source.timebase.num != 1` and `refinement.timebase.num != 1` (`src/vip_fvs/review_bundle.py`, E02 candidate lines 139–141 and 175–177). So it does reject the numerator condition before the **bundle** is published. It does not by itself establish that the named source bytes satisfy the Gate-3 C2 measurement predicate, and its current call occurs after the service has written the refinement artifact. It is not an equivalent replacement for the service's prepublication validation.

### Exact E02 C2 adversarial cases

The E02 integration test matrix covers wrong source digest, wrong evidence digest, wrong source revision, missing named-byte authority, probe-only agreement, rationally equivalent `2/50`, non-equivalent `2/25`, and measurement-artifact mismatch. Each test requires refusal and absence of both `review-bundle.json` and refinement artifacts (`tests/vip_fvs/integration/test_real_source_prepare.py` at E02 candidate lines 226–301). A separate `1/50` probe versus measured timescale-25 attack also requires no refinement artifact (lines 167–224).

The frozen registered service does not have the newly added independent Gate-3 eligibility recheck. ReviewBundle alone cannot prove all of these cases fail before any artifact is published. An Alternative A successor would need a newly specified E02-owned guard invoked before `refinement_path.write_bytes`; merely relying on ReviewBundle v2 would fail the no-partial-publication oracle. A guard hook in `real_source_service.py` itself would still change that shared blob. No existing independent prepublication hook has been evidenced.

### Tests required to prove any eventual Alternative A proposal

If owner review asks to reopen A, its proponent must first identify the exact prepublication call boundary without altering the registered service blob. Then the proof must run against that exact candidate tree and include:

1. all eight named-byte/timebase attacks above, asserting named refusal and no refinement or bundle file;
2. ReviewBundle v2 direct create/from-record rejection for non-unit source and refinement numerators, plus a positive `1/N` case;
3. an adversarial adapter that returns `binding_eligible=True` with a self-consistent but byte-ineligible record, proving independent revalidation;
4. source-byte, revision, stream, evidence-digest, and measurement-artifact substitution attacks;
5. a publication-order test proving every rejection occurs before the first file write;
6. baseline C02 focused tests and a verifier check showing the C02 candidate still consumes exactly the registered old service blob.

For the stable C02 v1.0.2 core, its frozen focused command is:

```sh
PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q \
  tests/vip_fvs/integration/test_multi_source_indexing.py \
  experiments/persistent_local_index/tests/test_indexer.py
```

That command must be rerun on the exact new C02 candidate tree for B. For A, it is an additional compatibility check; it does not replace E02's byte-authority attack suite.

Passing only the ReviewBundle timebase tests is insufficient.

## Alternatives

### A. E02 successor without shared contract delta

**Disposition: not currently demonstrated; do not select on present evidence.** Restore the service blob to `f90ec143…` and place E02-only validation at an existing owned boundary. ReviewBundle v2 already rejects non-unit numerators, but the current service write order makes that late for the no-partial-publication guarantee. The new Gate-3 byte eligibility recheck also covers more than bundle shape. A new prepublication boundary may be possible, but none is shown to be callable before the refinement write while leaving the registered service blob unchanged. If that hook requires changing the service, A is no longer a no-shared-contract-delta option. No historical verified evidence is invalidated if the exact old blob remains registered, but E02's verified behavior is not yet proven equivalent under the proposed relocation.

### B. Governed contract advancement and C02 successor compatibility

**Disposition: recommended, subject to exact producer-transition authorization.** Preserve E02 candidate `68e43c3…` as historical verified evidence. The blocked Problem record says the candidate's producer consumed snapshot does not contain `vip_fvs_real_source_service`, its `produced_contracts` is empty, and its source pin remains `@main`. Therefore the existing E02 candidate cannot be treated as an authorized self-transition merely because its tree contains blob `0649d75…`. Before registry advancement, establish a versioned producer successor binding that explicitly consumes old fingerprint `f90ec143…`, produces blob `0649d75…`, pins immutable candidate/source provenance, and carries focused verification. This may require a new E02 successor core/overlay and candidate-generation binding; the governing verifier must accept that exact producer-specific transition. If it cannot, stop and obtain separate narrow authority for the exact E02 transition. Do not add a generic historical-consumer exception.

Preserve stable C02 frozen core v1.0.2 unchanged; create a successor core or versioned overlay that explicitly reconciles the new fingerprint and unchanged C02 semantics. Produce a **new C02 candidate generation** on a tree containing the advanced service blob and C02 candidate changes, then rerun C02's required focused test command. A compatibility-only test on a temporary overlay is useful diagnostic evidence but cannot make the old candidate tree or old consumed snapshot current.

Registry source/fingerprint, producer and consumer snapshots, candidate and overlay identities, and any exact verifier rule must advance together under an approved controller action. Prefer a commit-pinned source such as `src/vip_fvs/real_source_service.py@<exact-E02-successor-commit>` (or a formally supported immutable blob source), not `@main`. Recompute candidate tree identity after every source or governed metadata change. Do not mark the old C02 candidate VERIFIED under the new fingerprint.

### C. Generalized contract transition ledger

**Disposition: reject for this task.** The located B04 `contract-transition-reconciliation.json` is a bounded producer self-transition reconciliation for specified contract IDs and candidate evidence; the persistent indexer's row/location lifecycle is not a generic contract-transition ledger. A universal historical-consumer ledger would need new event schemas, lifecycle/selection semantics, verifier branches, retention rules, and false-green controls. It risks turning stale consumers into implicitly compatible consumers based on a recorded transition. The exact E02-to-C02 relationship is better captured by immutable producer/consumer successor evidence and exact fingerprints. Do not generalize machinery without a separate demonstrated cross-contract requirement and consumers.

### D. Split contract

**Disposition: highest churn; not recommended.** A narrower E02-owned refinement-authority contract could theoretically separate byte-bound eligibility from general real-source preparation. But the current service is the call site that performs the Gate-3 check and controls artifact publication. Extracting an independently versioned boundary, routing the preparation flow through it, registering/pinning it, reconciling imported callers, and proving no false compatibility would add schema, interface, source, registry, packet, and verifier work. It is justified only if A cannot be made safe and B's repeated consumer re-verification becomes a demonstrated long-term maintenance problem. No such evidence is present.

## Downstream impact map

| Node / work | Alternative A | Recommended B |
|---|---|---|
| C02 | Old verified candidate remains contract-current only if old service blob truly stays registered and all C2 behavior is preserved; equivalence is currently unproven. | Old evidence remains historical; new service pin makes its consumed snapshot stale. New C02 successor core/overlay, candidate tree, focused tests, and verifier reconciliation are required before a successor is VERIFIED. |
| E02 | Existing verified candidate remains historical; adoption still requires proof the moved guard reproduces all E02 tests and no partial writes. | Existing candidate remains historical and its behavior retained. Producer successor evidence is needed to bind the exact old input/new output transition before registry publication. |
| C03 | No direct service fingerprint is listed in C03's frozen core; it remains hard-dependent on C02. | C03 must reconcile its exact C02 dependency head after C02 successor disposition. Its current frozen core lists no direct real-source-service contract; no direct service contract delta is claimed. |
| E03 | Must consume exact adopted E02 successor and pass repaired overlay/preflight; E02 adoption alone is not a VERIFIED/BUILD_GREEN promotion. | Same, with exact E02 producer successor identity. Current evidence says E03 is DIRTY/null and its supplied overlay preflight had an `overlay_ref_mismatch`; fresh authorized overlay/preflight is required. |
| E04/E05 | Transitively wait on E03/E04 exact dependencies and accepted candidates. | Same; registry choice does not authorize downstream execution or promotion. |
| Task15 | No evidence links it to this transition; impact `NOT_OBSERVED`. | `NOT_OBSERVED`. |
| G01-root trajectory | Cannot safely treat E03/E04/E05 as complete from registry movement alone. | E05 remains a hard prerequisite to G01; exact BUILD_GREEN root candidate evidence still governs G01. This transition is not G01 completion evidence. |

The stable controller and supplied Problem record agree that C02 is `VERIFIED` on the old fingerprint, E03 is `DIRTY_BY_CONTRACT_DELTA` with no candidate, and A06 is `READY`. E02's stable state is `READY` with no candidate; the later attempted adoption evidence is blocked. Keep these states distinct when describing current controller state versus the failed adoption attempt.

## Ranking

Scores use 1 (least favorable) to 5 (most favorable). `Required reverifications` scores higher when fewer existing verified nodes must be rerun. A score is comparative design judgment, not measured runtime evidence.

| Criterion | A | B | C | D |
|---|---:|---:|---:|---:|
| Authority correctness | 2 | 5 | 2 | 3 |
| Previously VERIFIED nodes preserved without invalidation | 5* | 3 | 2 | 4* |
| New implementation surface | 4 | 3 | 1 | 1 |
| New verifier surface | 5 | 3 | 1 | 2 |
| Historical evidence preservation | 4 | 5 | 3 | 4 |
| Few re-verifications | 5* | 2 | 1 | 4* |
| Low risk of generic exception machinery | 5 | 5 | 1 | 4 |
| Time to unblock E03 | 2 | 3 | 1 | 1 |
| Time to unblock C03 | 3 | 2 | 1 | 2 |
| Future maintainability | 3 | 4 | 1 | 2 |

`*` A/D could retain C02 only if the exact service blob is unchanged and equivalence is proved at a genuinely separate prepublication boundary; that boundary is presently `NOT_OBSERVED`. Scores do not imply this condition is satisfied.

## Authority boundary and next step

This document makes no controller, registry, Atlas, packet, candidate, product, or branch mutation. It does not create an implementation plan. Owner approval of this design is required before an implementation plan is authored. If B is approved, the plan must separately enumerate authority for the exact E02 producer transition (or a narrow new transition rule if the current verifier cannot represent it), C02 successor-core/overlay authority, exact tree and test gates, registry source pin, verifier requirements, and C03/E03 launch reconciliation. Until then, the prior registry fingerprint and all existing verified records remain as recorded.
