# Conditional H3-C04 Launch Packet — Prepared, Not Dispatchable

**Status:** `CONDITIONAL_NOT_DISPATCHABLE`
**Current Atlas state:** `PLANNED`; hard build dependency `H3-C03`
**Current C04 core:** `h3-c04-core-v1.0.1`, sha256 `329f8d03235b0c705a7bde4dee0d867cd58a5ac286d071dac1df886c6991bb5f`

## Required C03 completion gate

C03 must first have an exact current candidate SHA/tree, exact-candidate `VERIFIED_PASS`, declared produced contracts, resolved open Problems, and current controller adoption/reconciliation. A Task3+Task4-only verification cannot satisfy this dependency. Re-fetch the current execution/controller head before creating the launch overlay.

## Exact launch inputs to bind

- C03 candidate SHA/tree and exact verification receipt.
- Exact C03 output API for deterministic operation plans, operation ordering and dependency-safe removals; generation/space identity and explicit failed/deferred outcomes.
- Current `persistent_index_terminal`, `persistent_index_storage`, `resource_policy_v5`, and `locator_source_observation_semantics_v1` fingerprints from the exact accepted root.
- Exact C03/B02 dependency heads and any C03 produced-contract fingerprints.
- Open Problem IDs, task ownership, exclusive path map, resource lease, resolved current model identity per controller policy, branch/worktree and exact base SHA.
- Whole-root launch preflight and candidate-generation verification rules.

Retain C04 core v1.0.1 only if its restart/replay semantics and all consumed fingerprints remain valid against those exact heads. If an interface or consumed fingerprint changes, reconcile or version the C04 core and rerun launch preflight before any build.

## Exclusive write domains and required serial order

C03 and C04 both own:

- `src/vip_fvs/real_source_service.py`
- `experiments/persistent_local_index/storage.py`
- `experiments/persistent_local_index/indexer.py`
- `experiments/persistent_local_index/tests/test_source_lifecycle.py`

C03 additionally owns `src/vip_fvs/multi_source_lifecycle.py`, `tests/vip_fvs/integration/test_multi_source_lifecycle.py`, and `.orchestration/remaining-work/runs/H3-C03/`.

C04 additionally owns `src/vip_fvs/multi_source_recovery.py`, `tests/vip_fvs/integration/test_multi_source_recovery.py`, and `.orchestration/remaining-work/runs/H3-C04/`.

Because C04 hard-depends on C03 and the four shared paths overlap, C04 must wait until C03's writers are terminal and its exact candidate is verified/adopted. Then C04 receives exclusive ownership of all paths in its launch packet. No concurrent C03/C04 writer is safe on the overlaps.

## C04 build boundary

When eventually READY, implement only the local file-backed deterministic run journal, manifest-pair/generation/space-bound resume, stable operation IDs, atomic journal replacement, explicit failure/deferred state, and idempotent replay described by the frozen C04 core. Keep SQLite authoritative for committed vector bytes/rows. No daemon, distributed queue, archive execution, provider activity, or production workflow.

**This packet does not dispatch C04 and does not change Atlas state.**
