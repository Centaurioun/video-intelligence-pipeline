# Independent review r2 — VIP V2 fresh-thread control plane

## Scope and identity

- Exact base: `5f94e14d36898d056b85220c81b8a6170048f076` (tree `75b31a0af5ddfeb1157ce2edca050a6a1404f756`).
- Reviewed candidate: `44ae5ae8f4a022fef41d848e18cbd3d2b19d32ad` (tree `c5a4801104fdf4559945e3f86127053508d99609`).
- Prior candidate: `51d42d73cb9188f865eb887a1a7438da4c4c05db` (prior disposition REVISE).
- Review method: inspected the full base-to-candidate diff and the relevant event contract, schemas, manifest, controller entrypoint, Goal template, and throughput protocol. No tests, validators, ref changes, model/media/cache/device access, commit, or push were performed.

## Summary

The prior review's four stated issues are repaired: the event evidence object is typed and closed; event-dependent required evidence exists for several principal lifecycle events; the event status enum now matches the peer-state enum; the v5 resource policy has a content SHA-256 and Git blob identity; and READY is present in the manifest status vocabulary.

**Disposition: REVISE.** A material schema gap remains: `node_classified` and `lane_allocated` events have no conditional required evidence despite the prose contract defining their essential evidence. Consequently, minimally populated events of these types can validate while omitting the DAG/dependency/grant/source binding or the Goal/run/lane/project/worktree/path/resource lease binding. Several other defined event types also lack conditional evidence requirements. The event journal therefore cannot yet enforce its own documented event contract.

## Findings

### 🟡 Suggestion — Event evidence requirements remain incomplete for defined event types

In `dispatch-events.md`, `node_classified` is specified to bind the DAG node, dependencies, grant status, source/base SHA, and consumed fingerprints; `lane_allocated` is specified to bind Goal/run/lane, project/CWD, worktree/branch/base, exclusive paths, reviewer, resource class, and lease. But `dispatch-events.schema.json` has conditional `allOf` requirements only for `thread_create_requested`, `thread_created`, `turn_observed`, `handoff_recorded`, `disposition_recorded`, `stale_marked`, and `frontier_refill_decision`. There are no conditions for `node_classified` or `lane_allocated`; because the root event fields and `evidence` itself do not require those event-specific values, an event with empty evidence can pass the declared schema constraints.

The same gap affects `progress_observed` (the contract says monitor cursor and safe state), `dispatch_failed`, and `terminal_inactive`, all of which are event types in the enum but have no conditional required evidence. This makes durable dispatch/lifecycle records materially weaker than the prose contract and prevents schema validation from distinguishing a recorded event from an unsubstantiated event. Add event-specific conditional required evidence for every event type, including the two explicit cases above, or remove event types/claims that are not yet schema-enforced.

## Recheck of requested invariants

- **Typed/closed event evidence and event-dependent requirements:** properties are typed and `additionalProperties: false`; requirements are present for principal events, but incomplete as described above.
- **Lifecycle enum:** `evidence.status` uses the same full lifecycle set as peer state, including `READY`, `DISPATCH_REQUESTED`, `VERIFY_PENDING`, `REPAIR_PENDING`, `DISPATCH_FAILED`, and `TERMINAL_INACTIVE`.
- **Policy pin and READY:** manifest pins the v5 policy SHA-256 (`c1304abb…c060bfcd`) and Git blob (`4e6f887…ea5da9`); `READY` appears in `status_vocabulary`.
- **Scope and fresh-thread invariant:** changes are documentary/control-plane scoped. The Goal template and protocols explicitly require fresh native `create_thread`, reject fork/subagent substitutes for ordinary workers, and require observed project/worktree/branch/base binding before write turns.
- **Non-operative state and readiness:** manifest declares `NON_OPERATIVE_DOCUMENTARY_CONFIGURATION`, empty ready-authorized nodes and workers, no autonomous scheduler, pending exact branch binding, and controller refill as designed/not observed. It states Task 4/5 native source work is not authorized by this grant, Task 0/Gate B remain blocked, and canonical-main integration is unauthorized. No fabricated live lifecycle or scheduler evidence was found.
- **Authority boundary:** no Task 4/5 implementation or source/test authorization is claimed by the candidate; manifest explicitly disclaims source/test, model, media, environment, Gate, and canonical-main authority.

## Limits

This was a source review only. I did not run tests or schema validation, use remote state, or independently validate the recorded diagnostic threads or workspace checks. This disposition does not establish that any worker was dispatched or that the candidate performed product/runtime work.
