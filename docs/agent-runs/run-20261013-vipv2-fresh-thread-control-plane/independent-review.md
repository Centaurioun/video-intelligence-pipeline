# Independent review — Fresh-thread Portfolio control plane

## Candidate identity

- Exact base SHA: `5f94e14d36898d056b85220c81b8a6170048f076`
- Candidate HEAD SHA: `51d42d73cb9188f865eb887a1a7438da4c4c05db`
- Candidate tree: `4de28eb7fd463748f15c54437bd2422a931676af`
- Review scope: read-only review of this exact diff and the requested governing files. No tests or runtime/model/media/cache/device operations were performed; no refs were fetched or changed.

## Changed-path inventory

- `.orchestration/portfolios/vip-v2-execution-portfolio-20261009-v1/dispatch-events.md` (added)
- `.orchestration/portfolios/vip-v2-execution-portfolio-20261009-v1/dispatch-events.schema.json` (added)
- `.orchestration/portfolios/vip-v2-execution-portfolio-20261009-v1/manifest.json` (added)
- `.orchestration/portfolios/vip-v2-execution-portfolio-20261009-v1/peer-state.schema.json` (added)
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md` (modified)
- `AGENTS.md` (modified)
- `docs/agent-runs/run-20261013-vipv2-fresh-thread-control-plane/preparation-receipt.md` (added)
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md` (modified)
- `docs/goals/vipv2-portfolio-controller-goal-template.md` (added)

## Summary

The candidate stays within the named documentary/control-plane scope. It does not silently substitute forks or in-process subagents for fresh native threads, correctly separates controller-driven refill from unattended scheduling, and preserves the distinction between accepted profile plumbing, synthetic-only Tasks 2–5, and blocked Task 0/Gate B. The first isolated-worktree diagnostic and second pending branch-binding diagnostic are described accurately in the preparation receipt. The whole-workspace verifier and secret-scan baseline findings are attributed to untouched paths and are not misrepresented as candidate passes.

The main concerns are the durability schemas' incomplete alignment with the event/state contracts and the missing resource-policy content hash. These weaken machine validation and exact provenance if this control plane is later used operationally.

## Findings

### 🟡 Suggestion — Event schema does not enumerate required event evidence

`dispatch-events.md` says events bind exact creation target, requested model/reasoning, reviewer, resource class/lease, consumed fingerprints, immutable head/tree, changed paths, and verification results. `dispatch-events.schema.json` has no named fields for several of these (and permits arbitrary `evidence` properties via `additionalProperties: true`). This means records can omit contract-required data while still validating, and consumers cannot rely on a stable typed shape. Add explicit schema properties and requiredness by event type, or narrow the prose contract to the actual schema.

### 🟡 Suggestion — Event status enum cannot represent peer lifecycle states

`peer-state.schema.json` permits `DISPATCH_REQUESTED`, `VERIFY_PENDING`, `REPAIR_PENDING`, and `DISPATCH_FAILED`, among other peer states. The `dispatch-events.schema.json` `evidence.status` enum omits these values, so legitimate event records reflecting those states fail validation. Align the enums (or define a distinct event-status enum and document its mapping).

### 🟡 Suggestion — Resource policy identity is not pinned

`manifest.json` records the v5 policy path but sets `policy_sha256` to `NOT_RECORDED`. The control plane otherwise emphasizes exact consumed fingerprints and policy-bound leases. Record the policy blob/content digest (and preferably Git blob or commit identity) so a later controller can detect policy drift before allocating leases.

### 💭 Nit — Manifest status vocabulary is narrower than its state model

The manifest's `status_vocabulary` omits `READY`, even though `frontier.ready_authorized_nodes` and the peer schema use READY as an explicit state. The current list is empty, so this does not change today's disposition, but aligning the vocabulary avoids ambiguity in future updates.

## Disposition

**REVISE** — retain the candidate structure and correct the schema/provenance gaps above before treating the control plane as operationally consumable. This is not a finding that any worker was dispatched or that the candidate performed unauthorized product/runtime work.

## Limitations

This review did not execute validators/tests, observe a live controller refill, or independently verify remote/worktree state. It relies on the candidate's recorded diagnostics for the first/second worktree attempts and workspace verifier/secret scan results. Exact explicit candidate branch binding remains `PENDING` as the preparation receipt states.
