# G01 Evidence Contract Proposal — Independent Review Record

**Run:** `G01-CANDIDATE-EVIDENCE-CONTRACT-RECONCILIATION-DESIGN`
**Base SHA:** `9095573c3090700859a8c7f445b545f2daa9a358`
**Reviewed artifact:** `../proposal.md`
**Mode:** read-only design review; no files edited by reviewers.
**Requested reviewer model/reasoning:** `gpt-6-luna` / `medium` for both lanes.

## Lane G01-REVIEW-001 — initial review

**Reviewer role:** Code Reviewer
**Disposition:** `APPROVE_WITH_CHANGES`

The reviewer agreed Family A fits the contract gap and found the matrix v1 field mapping, receipt/Atlas separation, immutable Problem/delta records, contract snapshots, and six-root order coherent. It identified three Important gaps and two Minor clarifications:

1. The selector did not prove its supersession history complete, so an old handoff could look like a current leaf in a partial inventory.
2. The stale-base target could advance between the last comparison and matrix publication without a defined snapshot boundary.
3. Concurrent closure attempts could publish different UUIDs for the same exact closure event.
4. UUID uniqueness was described over a vague “visible” history.
5. Pending/not-observed feature-review values needed an explicit mapping to the approved G01 wording.

## Lane G01-REVIEW-002 — post-remediation review

**Reviewer role:** Code Reviewer
**Disposition:** `APPROVE_WITH_CHANGES`

The reviewer confirmed the initial snapshot and race issues were substantially addressed, then requested:

1. State that UUID uniqueness applies across all six roots' complete histories, not only the publishing root.
2. State that G02 validates the exact selected handoff and supporting evidence against the pinned histories and checks for supersession without silently replacing the selection.
3. Create the referenced review record before claiming durable review evidence.

## Parent disposition and response

The proposal was revised to:

- check UUIDs across any available complete root history at publication and across all six complete histories at selection; on a collision, block selection and reissue the colliding closure with an explicit supersession;
- make the selection manifest pin the six immutable root-ledger heads and exact handoffs, with that committed manifest serving as the matrix attempt's snapshot boundary;
- require G02 to verify the exact selected handoff and supporting evidence against the pinned snapshot and current complete histories, then stop on target movement or supersession without substituting a newer record;
- explicitly preserve the approved pending/not-observed feature-review values, backed by an immutable state ref and never inferred as approval.

## Lane G01-REVIEW-003 — collision/idempotency review

**Reviewer role:** Code Reviewer
**Disposition:** `APPROVE_WITH_CHANGES`

The reviewer identified an Important contradiction: after-publication UUID collision recovery required a fresh UUID for identical evidence, but the idempotency rule required reuse of the existing handoff for that exact tuple. The reviewer confirmed the other history, target, G02, and pending-review issues were addressed.

## Parent disposition and response to Lane 003

Rather than add an exceptional UUID-reissue path, the proposal now uses an explicit structured per-root sequence ID: `g01-root-generation/<TASK_ID>/<8-digit-ordinal>`. The ordinal comes from the complete pinned per-root history under serialized publication. Task IDs make the six root namespaces disjoint; exact retries reuse the record and a new closure gets the next ordinal. An incomplete history blocks allocation. This removes probabilistic cross-root collisions and preserves a single idempotency rule. A fresh review lane is checking this revision.

## Lane G01-REVIEW-004 — sequence rollback review

**Reviewer role:** Code Reviewer
**Disposition:** `APPROVE_WITH_CHANGES`

The reviewer confirmed the structured ID namespaces, idempotency behavior, selection-manifest boundary, G02 check, stale-base handling, and review-state mapping. One Important gap remained: a mutable ledger branch could move backward, causing a shorter visible history and ordinal reuse.

## Parent disposition and response to Lane 004

The proposal now requires each successor to bind `prior_ledger_head_sha`, obtain the expected prior head from an immutable prior handoff/launch record, and require local and remote designated ledger heads to equal it before publishing. The new handoff commit must be a fast-forward descendant; remote durability is verified with non-force push/fetch. Initial sequence zero is permitted only from a pinned snapshot proving an empty history. Missing checkpoint or a behind/diverged/replaced history fails closed. Selection validates these prior-head links across the complete pinned history.

A fresh independent review is checking the rollback protection. The proposal remains design-only and awaits owner approval. Reviewer agents returned final handoffs and are terminal/inactive.

## Lane G01-REVIEW-005 — ledger rollback review

**Reviewer role:** Code Reviewer
**Disposition:** `APPROVE_WITH_CHANGES`

The reviewer found that binding a successor to its prior handoff SHA and requiring a fast-forward did not independently pin the newly accepted ledger head. If a mutable ledger ref and the local view were both reset, the shorter history could still appear authoritative. The reviewer also requested that future push/fetch behavior be explicitly conditional on authority for the assigned root execution branch.

## Parent disposition and response to Lane 005

The proposal now requires a separate append-only parent-controller publication checkpoint outside the mutable root execution-branch ref after each accepted handoff. It records the exact resulting handoff commit SHA, generation ID, candidate SHA/tree, and root-ledger head. The next allocation must present this exact checkpoint and prove that the prior handoff is in candidate ancestry; missing or mismatched checkpoint fails closed. G01 selection pins the checkpoint for every root, and G02 verifies against it. Future push/fetch is explicitly conditional on authority for that root's assigned execution branch; otherwise remote durability is not claimed.

## Lane G01-REVIEW-006 — independent checkpoint review

**Reviewer role:** Code Reviewer
**Disposition:** `APPROVE`

The reviewer confirmed that the separate append-only parent-controller checkpoint pins each accepted resulting handoff commit and root-ledger head outside the mutable root branch, is required for the next allocation and six-root selection, and prevents ordinal reuse after root refs roll back. The reviewer found the local candidate tip / remote ancestor / fast-forward publication rules coherent, with pushes conditional on authority for the assigned execution branch. Earlier identity, idempotency, selection, supersession, stale-base, evidence, and boundary concerns were confirmed resolved.

## Final review disposition

The design proposal is independently approved for owner review as a design artifact. Approval does not authorize implementation. Reviewer agents returned final handoffs and are terminal/inactive.
