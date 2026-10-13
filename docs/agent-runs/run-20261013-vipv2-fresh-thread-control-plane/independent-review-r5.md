# Independent review r5 — VIP V2 fresh-thread control plane

## Candidate identity and scope

- Exact base: `5f94e14d36898d056b85220c81b8a6170048f076`.
- Candidate HEAD: `37de4a5f2cc052c5f85e161f9466b121a4714792`.
- Candidate tree: `fe4daeb1e61675c79c0673f661f0a521c00413d6`.
- Reviewed the complete base-to-candidate diff, the r1–r4 review memos, event contract/schema, peer-state schema, manifest, and relevant controller guidance/template.
- Source-only review. No tests, runtime, network, model/media operations, or ref changes. This memo is the only file written.

## Summary

The requested r4 repairs are present. Each event requires a non-empty `goal_id`. `node_classified` requires a non-empty DAG node ID, classification, and 40-character base SHA; `lane_allocated` requires non-empty run, lane, and DAG node IDs, classification, and a 40-character base SHA, along with non-null/non-empty grant, project/CWD/branch/worktree, exclusive path, operation, reviewer, and resource lease bindings. The `dispatch_failed` envelope idempotency key is constrained to a non-empty string, and its status is restricted to `BLOCKED` or `DISPATCH_FAILED`. The prose, schema, and peer lifecycle status enum are broadly aligned on those points.

**Disposition: REVISE.** The failure-event schema is internally contradictory: it requires an `evidence.idempotency_key`, but the closed evidence object has no such property. Therefore a `dispatch_failed` event cannot validate while satisfying its conditional requirements.

## Finding

### 🟡 Suggestion — `dispatch_failed` requires an undeclared evidence property

In `dispatch-events.schema.json`, `evidence` has `additionalProperties: false` and its `properties` map does not include `idempotency_key` (lines 102–105 and the remainder of the evidence-property declaration). The `dispatch_failed` condition nevertheless lists `idempotency_key` in `evidence.required` (lines 774–779). A record that supplies it fails the closed-object rule; a record that omits it fails the conditional required list. The event contract at `dispatch-events.md:19` requires an idempotency key but does not specify a nested copy. Keep the required non-empty top-level `idempotency_key` (schema lines 789–792) and remove the unsupported nested requirement, or explicitly add and constrain the evidence property if a duplicate is intentional. As written, no failure event can satisfy the schema.

## Recheck of prior findings

- **r1:** Closed typed evidence, lifecycle enum alignment, resource-policy content/Git identity, and READY vocabulary remain present.
- **r2:** Event-specific required evidence for node classification, lane allocation, progress, failure, and terminal retirement remains present.
- **r3:** Every event has non-empty Goal identity; node classification/lane allocation carry classification; failure/retirement statuses are constrained.
- **r4:** Null and empty binding repairs are present for required node/lane fields; failure idempotency is non-empty at the event envelope. The new finding is the contradictory nested evidence requirement.

## Limits

No validator or runtime was run, and no live dispatch or thread lifecycle was observed. This review does not establish that any worker was dispatched or that product/runtime work occurred.
