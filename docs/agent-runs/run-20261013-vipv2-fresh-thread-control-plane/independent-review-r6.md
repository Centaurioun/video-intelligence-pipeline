# Independent review r6 — VIP V2 fresh-thread control plane

## Candidate identity and scope

- Exact base: `5f94e14d36898d056b85220c81b8a6170048f076` (tree `75b31a0af5ddfeb1157ce2edca050a6a1404f756`).
- Candidate HEAD: `7488cdfbc4036011b45eecea90f875564b53f679` (tree `a4188052a53c76f5ae9b95215e01bf99ba466e5f`).
- Reviewed the complete base-to-candidate diff, preparation receipt and r1–r5 review receipts, including manifest, peer-state/event schemas and prose contract, controller entrypoint, Goal template, AGENTS guidance and throughput protocol.
- Source-only review. No tests, validators, network, runtime, model/media/cache/device operations, or ref changes. This memo is the only file written.

## Summary

The r5 defect is repaired. `dispatch_failed` conditionally requires a non-empty envelope-level `idempotency_key`; its evidence requirement contains only the declared `status` and `reason` properties. The closed evidence schema declares every property required by every event-specific condition. Prior r1–r5 findings are resolved in this candidate, and I found no new material issue in the reviewed diff.

**Disposition: ACCEPT.** Acceptance applies to this exact documentary/control-plane candidate only. The manifest remains non-operative, with no READY authorized nodes or workers; this review does not authorize dispatch, product work, or canonical-main integration.

## Requested invariant checks

- **Failure idempotency:** root schema requires the envelope `idempotency_key`; for `dispatch_failed`, the event-specific condition overrides its nullable base type with `type: string` and `minLength: 1`. No nested `evidence.idempotency_key` is required.
- **Evidence requirements are declared:** inspected all event-specific evidence `required` lists against `evidence.properties`. Every required name is declared, including the `dispatch_failed` fields `status` and `reason`.
- **r1:** event evidence remains typed and closed; lifecycle status vocabulary, resource-policy v5 digest/blob pin, and READY vocabulary remain present.
- **r2:** event-specific evidence requirements remain present for node classification, lane allocation, progress, dispatch failure and terminal retirement.
- **r3:** non-empty Goal identity and classification requirements remain; failure and terminal statuses remain constrained to their valid outcomes.
- **r4:** required node/lane bindings remain non-null/non-empty where specified, including nonempty lane path/operation bindings and the non-empty dispatch-failure envelope key.
- **r5:** the contradictory undeclared nested idempotency requirement is removed, with matching prose stating that the required key is in the envelope.
- **Scope and authority:** the candidate remains documentary; manifest and guidance preserve blocked/no-ready state, separate controller-driven activity from autonomous scheduling, and disclaim Task 4/5 source authority and canonical-main integration authority.

## Limits

No schema validator or test suite was run. This review does not independently verify the historical diagnostic thread/worktree observations, live controller capabilities, or remote state. It does not establish that any worker was dispatched or that product/runtime work occurred.
