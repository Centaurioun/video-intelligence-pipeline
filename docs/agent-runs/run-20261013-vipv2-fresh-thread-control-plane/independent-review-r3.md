# Independent review r3 — VIP V2 fresh-thread control plane

## Candidate identity and scope

- Exact base: `5f94e14d36898d056b85220c81b8a6170048f076` (tree `75b31a0af5ddfeb1157ce2edca050a6a1404f756`).
- Candidate HEAD: `22de601fb586fee15c34207b35a037f4ab5557a5`.
- Candidate tree: `6dafb4fddc2e9dd94eee91d770331f52e69656f2`.
- Reviewed the complete base-to-candidate diff, the preserved r1/r2 reviews, preparation receipt, Goal template, AGENTS guidance, throughput protocol, manifest and event/peer contracts and schemas.
- Read-only review. No tests, schema validators, network calls, or Git mutations were performed. This memo is the only file written.

## Summary

The candidate remains documentary and non-operative. The fresh native thread requirement is clearly stated; the single Portfolio manifest preserves blocked/no-ready status, pins resource-policy v5, and does not grant work; the Goal template separates controller-driven dispatch/refill from background scheduling. The r1 concerns about typed/closed event properties, lifecycle enum alignment, policy identity, and READY vocabulary are closed. The r2 addition of conditional evidence requirements for node classification, lane allocation, progress, failure and terminal retirement is present.

**Disposition: REVISE.** Two residual schema gaps still allow lifecycle records to omit identity/classification evidence or claim an impossible state transition while validating.

## Findings

### 🟡 Suggestion — Event identity and classification are still incomplete

`dispatch-events.md:14-15` defines `node_classified` and `lane_allocated` as bound to a classified work item and a unique Goal/run/lane. In `dispatch-events.schema.json:7-19`, the envelope has `run_id` and `lane_id`, but both are nullable and there is no `goal_id` property. The `node_classified` requirements at lines 545-565 require node ID, dependencies, grant status, base SHA, consumed fingerprints and readiness status, but there is no `classification` property for the event. `lane_allocated` requires its project/worktree/path/resource evidence (lines 569-601), but cannot require or carry Goal identity. As a result, an event can validate without identifying which Goal it belongs to, and `node_classified` can validate without recording what kind of node was classified. Add typed Goal/classification fields and make applicable identity fields non-null/required for these lifecycle events; otherwise narrow the prose contract.

### 🟡 Suggestion — Event status values are not constrained to the event transition

`dispatch-events.schema.json:195-211` gives `evidence.status` the complete peer-state enum for every event type. Event-specific conditions require a status for `dispatch_failed` and `terminal_inactive` (lines 627-669), but do not constrain it to `DISPATCH_FAILED` and `TERMINAL_INACTIVE` respectively. Thus a failure record with `status: RUNNING`, or retirement record with `status: READY`, satisfies the schema's status constraint despite contradicting the contract at `dispatch-events.md:19,21`. Similar mismatches are possible for observed lifecycle events. Constrain statuses per event type or use distinct event-result fields so the journal rejects contradictory transitions.

## Prior review closure

- **r1:** closed. Event evidence is closed/typed, event status vocabulary matches the peer lifecycle states, policy v5 is content/Git-blob pinned, and READY appears in manifest vocabulary.
- **r2:** the listed missing conditional evidence requirements are closed: node classification, lane allocation, progress, dispatch failure, and terminal retirement now have conditions. However, the lane allocation contract's Goal/run/lane identity is only partially enforced (no Goal field; nullable run/lane), so that part of the r2 concern remains open. Event classification is also absent from the schema.

## Limits

This is source review only. I did not execute validators/tests or independently observe controller operation, dispatch, thread lifecycle, or remote state. No finding implies a worker was dispatched or that product/runtime work occurred.
