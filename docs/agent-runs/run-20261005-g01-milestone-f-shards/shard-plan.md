# G01 Milestone F Adversarial Test Shard Design

**Task:** `G01-MILESTONE-F-ADVERSARIAL-SHARD-DESIGN`
**Authority:** approved G01 plan commit `e3385f99571590fe72319524775781e3df68c192`
**Status:** `G01_F_SHARDS_READY` (design artifacts ready; future Milestone F tests are not executed)
**Scope:** Future Milestone F tests and synthetic fixtures only. This design creates no tests, implementation, handoffs, selection manifests, or runtime evidence.

## Design rule

Milestone F is split into exactly four independently assignable test tasks. Each task owns one new pytest module and one shard-local fixture directory; no shard edits a shared fixture helper or another shard's module. Tests use synthetic repositories and artifacts. They assert externally visible fail-closed behavior and do not prescribe implementation internals. A behavior gap routes to separately authorized repair work; test tasks do not edit implementation.

The existing approved Milestone F scope remains authoritative. This split allocates all required adversarial cases among the four shards without expanding that scope. `shard-oracles.json` is the machine-readable case-to-oracle ledger; `writer-ownership.json` is the exact path authority for future writers.

## F1 — Publication/history race

**Future task:** `G01-MF-F1-PUBLICATION-HISTORY-RACE`
**Module:** `tests/scripts/test_g01_milestone_f1_publication_history_races.py`
**Fixtures:** `tests/fixtures/g01_milestone_f/f1_publication_history_races/`

Cover competing generation allocation/publication, controller-checkpoint rollback or mismatch, remote branch replacement, ordinal reuse after history loss, and the distinction between exact same-SHA retry and a new same-SHA closure with changed evidence/disposition. Exercise both success/idempotency and failure outcomes where the approved contract defines them. Assert no second incompatible publisher is accepted, no ordinal is reused, and no accepted record/checkpoint is silently rewritten.

## F2 — Candidate contract integrity

**Future task:** `G01-MF-F2-CANDIDATE-CONTRACT-INTEGRITY`
**Module:** `tests/scripts/test_g01_milestone_f2_candidate_contract_integrity.py`
**Fixtures:** `tests/fixtures/g01_milestone_f/f2_candidate_contract_integrity/`

Cover stable-ID Problem and delta byte substitution, consumed/produced contract-snapshot substitution, feature-review evidence bound to a different candidate/tree/generation, and stale-base comparison evidence/head substitution or target movement across closure/publication. Assert exact immutable-byte and candidate binding is required; movement invalidates the in-progress comparison and requires re-verification. Do not duplicate publication-history races assigned to F1 or post-selection behavior assigned to F4.

## F3 — Six-root selection integrity

**Future task:** `G01-MF-F3-SIX-ROOT-SELECTION-INTEGRITY`
**Module:** `tests/scripts/test_g01_milestone_f3_six_root_selection_integrity.py`
**Fixtures:** `tests/fixtures/g01_milestone_f/f3_six_root_selection_integrity/`

Cover selected-handoff supersession at selection time, mixed histories across roots, incomplete histories/checkpoints, manifest source or entry substitution, and duplicate generation identity across otherwise individually valid root histories. Assert selection accepts only the complete frozen six-root ordered snapshot with one eligible unsuperseded leaf per root, complete pinned histories/checkpoints, valid digests, and globally unique generation IDs. Fixture roots and artifacts remain synthetic and are never written to runtime selection paths.

## F4 — Convergence/G02 boundary

**Future task:** `G01-MF-F4-CONVERGENCE-G02-BOUNDARY`
**Module:** `tests/scripts/test_g01_milestone_f4_convergence_g02_boundary.py`
**Fixtures:** `tests/fixtures/g01_milestone_f/f4_convergence_g02_boundary/`

Cover selection-manifest/matrix digest mismatch, a selected leaf superseded after selection, G02 attempting to choose a newer leaf rather than stopping on the exact selected evidence, and approved-target movement between preflight validation and mutation. Assert the exact matrix/manifest binding is required, post-selection changes refuse before mutation, and no newer handoff is substituted. Preserve the approved honest stale-matrix analysis and pending-review cases where they are part of the frozen G01 contract.

## Final aggregator regression

After F1–F4 are accepted, one integrator owns `tests/scripts/test_g01_milestone_f_aggregate_regression.py` and `tests/fixtures/g01_milestone_f/aggregate_regression/`. This is one final regression task, not a fifth adversarial shard. It runs the four shard modules against one coherent synthetic cross-boundary lifecycle, proves their fixtures/case IDs compose without contradiction, checks the four-module suite alongside existing convergence and G02 preflight regression modules, and records exact command/exit status. It does not edit F1–F4 paths or implementation. The detailed acceptance gate is in `aggregation-plan.json`.

## Dependencies and launch constraints

Launch F1–F4 as four separate future top-level Codex tasks only after Milestones A–E are accepted at the exact implementation candidate and the shared interfaces are frozen. They are independent test-only writers and may run concurrently because their owned paths do not overlap. The aggregator starts only after all four shard handoffs have been reviewed for path ownership and accepted against the same exact base/interface fingerprint. Any candidate base movement or shared-contract change makes affected in-flight shard work stale until reconciled. Each future task is separately authorized; this design does not itself authorize those tasks or modify the approved milestone dependency order.

## Explicit non-work

No implementation edits, test/fixture file creation, schema changes, matrix/Atlas updates, root handoffs, selection-manifest instances, archive/provider/model/cloud operations, real G01/G02 execution, or canonical-main integration are included in this task.
