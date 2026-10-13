# Independent review r4 — VIP V2 fresh-thread control plane

## Candidate identity and scope

- Exact base: `5f94e14d36898d056b85220c81b8a6170048f076`.
- Candidate HEAD: `ebe63b611d51ff5d79fae31ba736ae18cd221a84`.
- Candidate tree: `b1fff63adf9e37d0c5d7a380c594cd188401df26`.
- Reviewed the full base-to-candidate diff, prior r1/r2/r3 memos, event contract, event and peer schemas, manifest, controller entrypoint, Goal template, and throughput protocol.
- Read-only review. No tests/validators, refs, model/media/cache/device, or runtime operations were used. This memo is the only file written.

## Summary

The requested r3 repairs are present: `goal_id` is a required nonempty string on every event; `node_classified` and `lane_allocated` require a classification; lane allocation requires nonempty `run_id` and `lane_id`; `dispatch_failed` restricts status to `BLOCKED` or `DISPATCH_FAILED`; and `terminal_inactive` requires exactly `TERMINAL_INACTIVE`.

**Disposition: REVISE.** The schema still treats key fields as nullable even when its event-specific conditions require those fields. It can therefore validate records that do not establish the exact bindings promised by the event contract.

## Finding

### 🟡 Suggestion — Required event bindings can still be null or empty

`dispatch-events.md` says `node_classified` requires a DAG node, base SHA, grant status, consumed fingerprints and readiness status, and says `lane_allocated` requires exact project/CWD, worktree/branch/base, exclusive paths, operations, commands, grant and resource lease. The conditional `required` lists in `dispatch-events.schema.json` check property presence but do not override nullable property types or require nonempty collections. For example, `node_classified` can have `dag_node_id: null`, `base_sha: null`, `grant_status: null`, `status: NOT_OBSERVED`, and empty fingerprints while satisfying those listed property constraints. `lane_allocated` can similarly provide null project/CWD/branch/worktree/base/grant/resource/lease/reviewer values and an empty exclusive-path array; `run_id`, `lane_id`, and classification can still be valid. This does not meet the prose requirement for a bound allocation. The shared `dag_node_id` remains nullable for both events, despite the prose requiring a DAG node for classification and the event envelope being node-oriented.

There is a related `dispatch_failed` gap: its condition requires `evidence.idempotency_key`, but that property allows null; the envelope's own required `idempotency_key` is nullable too. Thus the schema can accept a failure event without an idempotency key, contrary to the contract. Add event-specific non-null/nonempty constraints (including `minItems` where a nonempty path set is required), and make the failed-dispatch key nonempty; alternatively narrow the event prose to state which bindings may be unobserved.

## Recheck of r3 invariants

- Every event has nonempty `goal_id`: enforced by the root required list and `minLength: 1`.
- `node_classified` and `lane_allocated` bind classification: enforced by conditional required field plus enum.
- `lane_allocated` requires run/lane: enforced as nonempty strings.
- `dispatch_failed` status: constrained to `BLOCKED` or `DISPATCH_FAILED`.
- `terminal_inactive` status: constrained exactly to `TERMINAL_INACTIVE`.
- The first three identity/classification repairs are not generalized to non-null bindings of the other required evidence; the finding above remains open.

## Limits

This is a source review only. I did not run schema validation or observe controller operations, dispatch, thread lifecycle, or remote state. No finding implies that a worker was dispatched or that product/runtime work occurred.
