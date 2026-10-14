# H3-F03 — Frozen Core h3-f03-core-v1.1.1 (proposal for independent review)

This versioned document is a **contract proposal only**. It does not alter the existing v1.0.0 core, Atlas, overlays, Problems, task state, or authorization. It does not mark H3-F03 READY or accept an implementation candidate. The v1.0.0 core and its source pin remain preserved historical evidence.

## Authority and current binding

Use the controller entrypoint, current Atlas and launch overlay, this core, and the exact source/dependency identities listed below. A launch overlay must independently bind the actual worktree, branch, base, dependency heads, consumed-contract fingerprints, current Problems, and an active resource lease. This proposal alone does not grant a launch or resource lease.

The admitted base for this draft is `7c09fc15e13fb92279614f91a88e70696324dc55` (tree `e26ae8e266c12d930c23d299e4975dd8291153bb`). At that base:

- `src/gate2/decision.py` is blob `83e2260d5c00f504169d6e377be6a842ad36af5a`.
- `src/gate2/verify.py` is blob `9fa4a0ef05c5495ed2b2a16fbfc1362a3e5e8e35`.
- `src/gate2/cli.py` is blob `4e79a1b7ba662bd0eaa90b3cb602b6b6fdc06593`.
- `schemas/gate2/disposition.json` is blob `b0d8781755d5e6b3ab9cd52852f44a9defcd51f4`.
- `src/gate2/experiments.py` and `src/gate2/discrimination.py` are absent. Do not assume either module or any capability it might have supplied. Any implementation must be grounded in observed current source and the scoped write domain.

The v1.0.0 core pins source commit `88bff2e1be00bf3717a48c00a3529cabce3d16b5`. That commit is not an ancestor of the admitted base, and its six Gate-2 source/schema pins do not describe the current base. Preserve those pins as historical provenance; do not consume or silently port them as current source.

## Goal

Produce bounded synthetic/generated workload evidence and a fail-closed BR-1..BR-9 evidence-to-mechanism disposition using the current Gate-2 components and exact F01/F02 dependency identities. Do not preselect or adopt infrastructure. Keep all claims limited to the actual carriers and synthetic/fake-adapter evidence produced by the authorized run.

## Dependencies and current status

- `HARD_BUILD_DEPENDENCY: H3-F01` — exact candidate identity for reconciliation: commit `c58217730e1b07b91969175e24e56419c465cfa0`, tree `3c27fa92f48d0da5c971282a8a6318202656b135`. The F01 dependency remains unresolved with an owner-reported `REVISE` disposition; this candidate identity does not clear that finding or establish F01 acceptance/READY. Reconcile the exact F01 review disposition and required repair before treating the pair as executable.
- `HARD_BUILD_DEPENDENCY: H3-F02` — candidate commit `4c182bdf1fa0b1addb9961dc4fea6e905a4de633`, tree `018bdfaab51cb5c27b6cdba9f00d9342027af61e`. Its exact verification records `VERIFIED_PASS_WITH_LIMITS` and feature review `ACCEPT_WITH_LIMITS`. The recorded 60 focused tests are historical, reported at the tested parent, and were not rerun by that exact verification. This is synthetic/fake-adapter apparatus evidence only; it establishes no real concurrency, live dependency behavior, archive reliability, or archive scale.

Every fresh preregistration and observation set must bind both exact F01 and F02 SHA/tree pairs. A joint F01+F02 observation is executed against F02 while retaining both dependency identities. The exact F01 candidate is c58217730e1b07b91969175e24e56419c465cfa0/tree 3c27fa92f48d0da5c971282a8a6318202656b135; its unresolved owner-reported REVISE disposition is a hard blocker. F02 is 4c182bdf1fa0b1addb9961dc4fea6e905a4de633/tree 018bdfaab51cb5c27b6cdba9f00d9342027af61e. Reconcile exact dependency evidence at launch; stale or missing evidence fails closed.

## Required deliverables

- Create a fresh bounded synthetic/generated-only preregistration before collecting observations. Bind the exact current F01/F02 heads, workload and configuration digests, fault schedule, metrics and units, repetitions, numeric bounds, classification rules, evidence declarations, policy authority, and resource-policy identity. The existing F03 preregistration currently binds stale F02 commit `83bfb1732e18d58688a008fae27785c9f6c6e4ee`; preserve it as historical evidence and do not reuse it as the current freeze.
- Exercise only the deterministic F02 workload/fault/recovery surfaces available at the exact dependency heads. Respect their declared bounds and HARNESSED / NOT_YET_HARNESSED / UNREACHABLE distinctions. An unavailable injector or absent carrier cannot be scored PASS or filled with an inferred value.
- Record only metrics with real, digest-bound carriers. Keep supported measurements and units tied to repetitions and the preregistered bounds. Use `NOT_OBSERVED` where the carrier is absent; it is a status/value condition, not an evidence class. Do not infer measurements from source inspection or historical experiments.
- Apply the current decision component's BR-1..BR-9 dispositions and C1..C7 deficit classes without request-provided mechanism/class preselection. Preserve the clean negative path. Every mechanism row must retain adoption false; a reproduced measured deficit may at most make a mechanism eligible for a separately authorized later evaluation.
- Bind verification to the fresh freeze digest, exact F01/F02 heads, workload/configuration/fault identities, metric definitions and units, repetitions, bounds, evidence states/classes, carrier digests, and disposition digest. Stale, incomplete, mismatched, or unverifiable evidence fails closed.
- Keep outputs explicitly synthetic/generated, with `production_eligible=false`, `gate_promotion=false`, and `mechanism_adopted=false`.
- Treat the persistent-index Attempt-4 320k measurements only as historical context and oracle constraints, never as fresh current-pipeline outcome evidence.

## Source and contract reconciliation

The current source surface has decision, verification, CLI, and disposition-schema files at the exact blobs above. Implementation must first inspect their current APIs and preserve their actual contracts; the proposal does not assert capabilities merely from historical Gate-2 source. `experiments.py` and `discrimination.py` are absent at the admitted base and are not current inputs.

The current decision source defines BR-1 through BR-9, deficit classes C1 through C7, the mechanism catalog, and non-adoption output fields. The current verifier and CLI source, plus the current disposition schema, are the exact source identities to reconcile. They do not by themselves establish that F03 execution, current measurements, or a successful disposition already exists.

## Scope and prohibitions

The future implementation write domain is limited to:

- `src/gate2/decision.py`
- `src/gate2/verify.py`
- `src/gate2/cli.py`
- `schemas/gate2/disposition.json`
- `tests/gate2/unit/test_decision.py`
- `tests/gate2/unit/test_verify.py`
- `tests/gate2/integration/test_cli.py`
- `tests/gate2/integration/test_scale_restart_decision.py`
- `.orchestration/remaining-work/runs/H3-F03/`

No other task/core/Atlas/overlay/Problem paths are in scope. Execution requires its own current authorization and applicable resource lease. This contract draft grants no implementation or measurement authority and performed no measurements. F03 is NOT_READY. Any later work requires separate applicable authorization, a fresh dependency-bound preregistration before observations, and a current HEAVY_CPU lease bound to the exact admitted worktree/branch/base. Outputs must retain `production_eligible=false`, `gate_promotion=false`, and `mechanism_adopted=false`.

Prohibited: protected/archive media access; provider/cloud inference or unrelated network egress; model/checkpoint/weight downloads or runtime substitutions; production render/export/publication; Gate promotion, production eligibility, archive-scale readiness, or real Gate-2 outcome claims; mechanism preselection/adoption; fabricated or promoted timestamps; source-media mutation; and destructive Git operations. Do not infer F01 acceptance, unobserved capabilities, or task READY from matching Git identities.

## Focused verification for a separately authorized implementation

- Decision behavior: a complete clean set can reach BR-1; missing carriers produce an observability disposition, not a fabricated negative; invalid identity/policy, invalid protocol, unreproduced crossing, ambiguous class, unmapped mechanism, insufficient observability, later-evaluation eligibility, and unmet preconditions resolve deterministically to fail-closed branches.
- Mechanism policy: every output mechanism row has adoption false; no CLI/request field preselects a mechanism, class, or adoption.
- Verification identity: changed freeze, dependency SHA/tree, workload/configuration/fault identity, metric definition/unit/bound/repetition, evidence state/class, carrier digest, or disposition digest is rejected.
- Historical separation: Attempt-4 measurements and the stale F03 preregistration cannot satisfy current-run carriers or the fresh freeze.
- Output/schema: deterministic identity fields and the closed disposition schema preserve synthetic/generated scope and all three false safety fields.
- Run the smallest authorized focused test set for the implementation and `git diff --check`; tests are outside this documentation-only drafting turn.

## Open uncertainties and limits

- F01 candidate SHA/tree above is an identity only. The owner-reported F01 `REVISE` disposition remains unresolved; this successor does not repair, supersede, or accept F01.
- F02 evidence is bounded by its exact verification receipt and synthetic/fake-adapter scope. Its historical test report is not a rerun in that verification.
- F03's stale preregistration must be replaced by a separately frozen current preregistration after exact dependency and resource-lease reconciliation.
- The absence of `experiments.py` and `discrimination.py` means no capability from those absent files can be asserted. Whether the current components provide every required measurement carrier remains to be established by source inspection and authorized execution.
- No F03 implementation candidate, current scale measurement, F03 verification, acceptance, or READY state is established by this proposal. F03 remains NOT_READY; the separate authorization, current preregistration, resolved F01 disposition, exact F02 evidence, and current HEAVY_CPU lease gates remain unmet.
