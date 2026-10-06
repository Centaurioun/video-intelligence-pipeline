# E Main NEW Goal Handoff — E03 Successor Authority Adoption and Area Continuation

## Terminal-goal rule

The previous Area-E Goal `E02_RECONCILED_LAUNCH_AND_AREA_CONTINUATION` is complete.

Do **not** steer that completed Goal.

Use the **same E Main Controller instance and existing owner claim** to start:

`E03_SUCCESSOR_AUTHORITY_ADOPTION_AND_AREA_CONTINUATION`

Do not create a second E Main Controller and do not rewrite prior terminal receipts.

## Fresh-fetch first

Before any operational write, fresh-fetch and independently verify:

- `main`
- `controller/area/E`
- `planning/e03-successor-fingerprint-authority-reconciliation-20261006`
- `implementation/e02-mat1-20261006-g01`
- `implementation/h3-e02-r-20261006-g05`
- current Area-Controller runtime package

Read on the reconciliation ref:

1. `docs/superpowers/specs/2026-10-06-e03-successor-fingerprint-authority-reconciliation-design.md`
2. `docs/superpowers/plans/2026-10-06-e03-successor-fingerprint-authority-reconciliation-plan.md`
3. `docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/owner-authorization.json`
4. `docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/authority-map.json`
5. `.orchestration/remaining-work/prompts/H3-E03/overlay-successor-002.json`
6. `docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/candidate-verification.json`
7. `docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/review-packet.md`
8. `docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/exact-verification-packet.json`
9. `docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/response-to-E.json`
10. `docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/reconciliation-receipt.json`

The reconciliation receipt supplies the immutable authority-package candidate SHA. Do not substitute the later receipt-only branch tip for that candidate.

## Phase 1 — Adopt the NEW Goal operationally

Fresh state must still show the old Goal terminal with no active tasks.

Record:
- same controller generation;
- same writer claim;
- prior Goal preserved;
- new Goal id;
- exact reconciliation package SHA;
- current runtime package SHA.

Only this NEW Goal may transition Area E back to `RUNNING`.

## Phase 2 — Run the two authority gates concurrently

Dispatch two fresh independent peer/top-level Codex threads, both Luna / Medium:

### Gate A — independent authority review

Use:
`docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/review-packet.md`

Required terminal result:

`REVIEW=APPROVE`

### Gate B — exact verification

Use:
`docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/exact-verification-packet.json`

Required terminal result:

`VERIFICATION=VERIFIED_PASS`

These two gates are independent and should run concurrently.

If project-bound `create_thread` returns invalid arguments, use the proven projectless bootstrap-only creation path, then immediately corrective-route the created thread to `gpt-6-luna / medium`. Record the routing repair durably.

Do not launch H3-E03 before both gate receipts are durable and tied to the exact authority-package candidate SHA/overlay blob.

If either gate fails:
- keep E03 blocked;
- use `receiving-code-review` for reviewer findings where applicable;
- use `systematic-debugging` for unexpected implementation/tooling failures;
- perform bounded reconciliation only;
- do not widen authority.

## Phase 3 — Resolve the seam and freeze E03 launch authority

Only after `APPROVE + VERIFIED_PASS`:

1. adopt `overlay-successor-002.json` as the exact H3-E03 task-local launch authority;
2. preserve the Frozen Core and old overlay unchanged;
3. record an immutable inbound/adoption receipt resolving `REQ-20261006-E-SEAM-0001` against the exact reconciliation-package candidate SHA and overlay blob;
4. record that global contract-registry mutation was not required;
5. record exact dependency heads:
   - H3-E01 `fe8bb575866522939d93a535ff1dab132bd25c4f`
   - H3-E02 `e18984fb747b1afba81bbd9eedf6c934aa47d240`;
6. record task-local successor fingerprints:
   - `vip_fvs_review_bundle=a9864ca780cf0fb1022a4af66dffdd05fb0fba67`
   - `vip_fvs_human_decision=ab57eede1c435d8d209f3a6160338876152199e0`.

## Phase 4 — H3-E03

Reconcile the Frozen Core against the newly accepted successor overlay.

Then dispatch H3-E03 under its existing `PARALLEL_PORTFOLIO` contract.

Use:
- TDD for all product behavior changes;
- exclusive writer ownership;
- dependency-safe H4 parallelism where write domains are genuinely disjoint;
- systematic debugging before fixes for unexpected failures;
- immutable candidate SHA/tree;
- independent feature review;
- exact verification-before-completion.

Do not fabricate parallel work merely to occupy slots.

H3-E03 remains within the Frozen Core write domain and prohibited scope.

## Phase 5 — Rolling E frontier

After H3-E03 reaches an accepted immutable milestone:

- recompute the E frontier;
- launch H3-E04 only if its hard dependency is actually satisfied;
- launch H3-E05 only after accepted H3-E04;
- parallelize independent review/verification or H4 work when immutable inputs allow;
- preserve all production/protected-media/provider/model/Gate boundaries.

Continue automatically within already approved routine routing. Stop only at a genuine substantive architecture/authority hard gate or an existing Area terminal state.

## Completion discipline

Do not trust worker terminal prose.

Before any acceptance/completion claim:
- fresh-fetch candidate refs;
- bind receipts to exact candidate SHA/tree;
- require independent review;
- require exact verification;
- apply verification-before-completion.

At final Area terminal state, emit the usual durable Area-E terminal receipt and state update.
