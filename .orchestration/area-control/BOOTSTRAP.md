# Area Controller Coordination Bootstrap v1

## Purpose

Bootstrap one non-authoritative, single-writer area coordination ref for a pinned Main Controller.

This procedure does **not** create or replace canonical project authority.

## Area refs

- B-AUX: `refs/heads/controller/area/B-AUX`
- C: `refs/heads/controller/area/C`
- E: `refs/heads/controller/area/E`

D/F/G are created only when their activation rules are satisfied.

## Preconditions

Before assuming an area ref, the Main Controller must:

1. fetch current remote refs;
2. read the Area Goal and runtime policy;
3. fresh-read current accepted project/Remaining-Work authority;
4. inspect whether the area ref already exists;
5. determine whether another controller generation is actively writing it.

A pinned chat is not ownership proof.

## New ref

If the area ref is absent:

1. record the rollout package SHA/tree used for the operational control-plane files;
2. create the area ref **non-force** from that rollout package commit;
3. create only the area's own subtree:
   - `state.json`
   - `ledger/`
   - `outbox/`
   - `receipts/`
   - `deferred-seams/`
4. record the current authoritative project refs separately in `state.json`;
5. never call the area ref canonical project authority.

## Existing ref / restart

If the ref exists:

1. fetch its exact remote head;
2. read `state.json`, ledger, outbox, receipts, and deferred seams;
3. prove the previous controller writer is quiescent from available operational evidence;
4. ensure the exact ref head being assumed matches the recovered ledger/state;
5. only then continue writing the same ref.

If writer ownership or exact head is ambiguous:

`AREA_STATUS=OWNER_ACTION_REQUIRED`

Do not:
- force push;
- use force-with-lease as an improvised lock;
- delete/recreate the ref;
- invent a remote CAS guarantee.

This operational fail-closed behavior deliberately does not solve or modify the separate B-Minimal+ P0a expected-old/CAS architecture problem.

## Initial state

A newly bootstrapped area writes:

```json
{
  "schema_version": "area-state-v1",
  "area": "<AREA>",
  "controller_generation": "bootstrap-unclaimed-<AREA>-20261005",
  "writer_ownership": "UNCLAIMED",
  "writer_claimed_at": null,
  "coordination_ref": "refs/heads/controller/area/<AREA>",
  "runtime_package_ref": "refs/heads/implementation/area-controller-v1-rollout-20261005",
  "runtime_package_sha": "<ROLLOUT_PACKAGE_SHA>",
  "area_status": "RUNNING",
  "goal_ref": ".orchestration/area-control/goals/<AREA>-GOAL.md",
  "last_reconciled_authority_refs": [],
  "active_tasks": [],
  "dependency_waits": [],
  "open_outbound_request_ids": [],
  "open_seam_ids": [],
  "latest_receipt_refs": [],
  "updated_at": "<RFC3339>",
  "authority_semantics": "OPERATIONAL_NON_AUTHORITATIVE"
}
```

B-AUX uses `B-AUX-GOAL.md`.

The bootstrap state is not a writer claim. On startup, the real pinned Main Controller must, after proving quiescence and exact head:
- replace `controller_generation` with its unique generation ID;
- set `writer_ownership` to `CLAIMED`;
- set `writer_claimed_at` to the claim timestamp.

The runtime package fields identify orchestration policy only and MUST NOT appear in `last_reconciled_authority_refs`.

The controller fills `last_reconciled_authority_refs` only after fresh-fetching current accepted project-authority refs.

## Reconciliation before work

Before the first worker is dispatched:

1. fresh-fetch current authoritative project state;
2. validate the area Goal against current facts;
3. update only operational area state/ledger;
4. classify candidate tasks by dependency and ownership;
5. dispatch only dependency-safe work.

## Directory ownership

An area controller writes only:

`.orchestration/area-control/<AREA>/**`

on its own coordination ref, plus product/evidence branches explicitly delegated to its bounded worker tasks.

It does not write another area's subtree/ref.

## Coordination events

Requests and responses are append-only immutable files in the sender's own `outbox/`.

Seam packets are immutable files in the sender's own `deferred-seams/`.

Recipients read other refs and respond from their own refs.

## Shared project-state adoption

An area controller may produce an adoption proposal/receipt.

It does not apply canonical Remaining-Work Atlas/controller transitions unless separately authorized as the exclusive shared-controller writer.