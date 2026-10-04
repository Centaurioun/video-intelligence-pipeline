# Owner Decision: T1 Approval and Query Authority Plan

**Task:** `H3-B05-T1-CONTROLLER-MEDIATED-AUTHORITY-OWNER-APPROVAL-AND-PLAN`
**Decision date:** 2026-10-04
**Decision source:** Owner launched this exact task prompt.
**Design branch:** `codex/h3-b05-query-policy-scope-reconciliation-20261004`
**Design HEAD at decision:** `0c57402ff2fae3e713083f8e554ba5a7c9ae7b2c`
**Design artifact:** `trust-root-refinement.md` (v1.1)
**Governing core:** `h3-b05-core-v1.0.2`
**Open Problem:** `H3-B05-QUERY-AUTHORITY-SOURCE-UNRESOLVED` remains open.

## Owner decision

The owner selects **T1** as the supported threat boundary and approves the **A1 + A2** design direction: real query-local authority is selected by a live trusted controller invocation using the controller's independently selected current snapshot and revocation view.

Under T1, the ordinary query caller may control query inputs and caller-owned files but may not select the trusted controller's current launch snapshot, substitute its selected authority reference, change the exact candidate identity used by the trusted invocation, or impersonate the trusted controller invocation/channel.

**T2 is not claimed solved.** If an attacker can replay an older internally valid repository/controller snapshot and present it as current, real query-local is outside this approved authority model unless a separately approved non-rollbackable trust anchor is introduced.

## Authorization granted by this decision

- Record the owner decision and create the executable implementation plan at `docs/superpowers/plans/2026-10-04-h3-b05-t1-query-authority-implementation-plan.md`.
- The plan may specify future milestones and their test/verification design.
- The current implementation-plan task may update only that plan and reconciliation evidence under this H3-B05 path, plus an independent review memo in its exclusive review lane.
- Push the authorized documentation and decision record non-force to the exact design branch after review and verification.

## Explicitly not authorized

- Product implementation, tests, Frozen Core v1.0.3 creation, Atlas or registry edits, query runtime or CLI edits.
- Closing `H3-B05-QUERY-AUTHORITY-SOURCE-UNRESOLVED` or marking H3-B05 ready/verified.
- Real query-local execution/adoption, provider/model use, archive/media work, or any T2 trust anchor.
- Canonical-main integration or merge.

Each future stage named in the plan—(A) owner-approved successor/Frozen Core, (B) controller authority-source implementation, (C) product query integration, (D) exact adversarial verification, and (E) controller adoption—requires separate explicit authorization. This record does not pre-authorize those stages.

## Preserved runtime policy

Until separately authorized and implemented against an approved contract, direct real-mode query-local remains fail-closed with `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`. An immutable `revoked=false` value is not a current revocation decision. If trusted current controller state or the controller invocation channel is unavailable or cannot be verified, the query must fail before runtime construction and engine dispatch.

## Durable artifacts

- Plan: `docs/superpowers/plans/2026-10-04-h3-b05-t1-query-authority-implementation-plan.md`
- Design: `.orchestration/remaining-work/runs/H3-B05/reconciliations/query-authority-source-design-v1.1/trust-root-refinement.md`
- Problem: `.orchestration/remaining-work/runs/H3-B05/problems/H3-B05-QUERY-AUTHORITY-SOURCE-UNRESOLVED.json`
- Machine-readable decision: `owner-decision-t1-approval-20261004.json`
- Initial independent review: `plan-review-independent.json` (candidate `d28525a5c54b52ab903810813042a6ba12327794`, disposition `NEEDS_CHANGES`). Its findings required binding the candidate identity to the actual executed code tree and adding explicit restart, stale-invocation, and consumed-context replay cases. The plan was revised to address those items; a fresh review is required before push.
- Follow-up independent review: `plan-review-followup.json` (candidate `9238898fa1d34e4fd9fa16d4b23102ef0d595dc1`, disposition `NEEDS_CHANGES`). It confirmed restart/stale-context/channel findings resolved and identified a remaining need to bind/protect interpreter and imported dependency bytes. The plan now requires a supervisor-owned immutable runtime image identity/digest and explicit executable/dependency substitution tests; final independent review remains pending.
- The follow-up also established that the already available local semantic-model/checkpoint, tokenizer, and configuration bytes must be controller-selected and protected from caller cache/path substitution. The plan now includes their artifact identity/digest, explicit no-download behavior, and a pre-runtime substitution test. A final independent review of that revision is pending.
- Third independent review: `plan-review-final.json` (candidate `74a17d9e28d1f1a78640b33ae45a7198d0515a94`, disposition `NEEDS_CHANGES`). It confirmed prior findings 001–004 resolved and requested distinct tests that ordinary callers cannot steal, proxy, or reassign the live authority handle. The plan now names host/process acceptance tests separately from consumed-context replay; final review remains pending.
- Final independent review: `plan-review-approval.json` (candidate `56b944119d0429488180d4f260c7c7d9a29103c0`, disposition `APPROVE`). It resolved findings 001–005, found no new blockers, confirmed the current task remains plan-only, and verified the open Problem and unsupported T2 boundary remain explicit.
- The approved documentation is ready for the requested non-force push to the design branch. Final remote equality is reported from post-push Git evidence.
