# Policy Audit Lane Memo

Run: `run-20260922-real-source-fvs-mainline-v1`
Lane: `policy-audit`
Role: review-only
Effective model/reasoning: `gpt-5.6-luna / medium`
Base audited: `aed09ca6404c20609d6d14bd11e46e8392254fb9`

## Verdict

`5565e14e091d7937a3cf46137586390c3b1c4ca9` is the required repository-process
policy commit for bounded autonomous remediation. It is an ancestor of the
verified remediation tip `29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504`, but is not
reachable from current `main`. The policy should be integrated selectively;
blind cherry-pick of the commit onto current main will conflict in `AGENTS.md`.

## Evidence and topology

- `git fetch --prune origin` completed successfully.
- `origin/main` and local `main` both resolve to `aed09ca6404c20609d6d14bd11e46e8392254fb9` at audit time.
- `origin/remediation/real-preview-autonomous-v1` resolves to `29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504`.
- `origin/diagnostic/real-preview-failure-portfolio-v1` resolves to `be773e75fb6f2257a63b0cd049d066b3b4fce332`.
- `git rev-list --left-right --count main...remediation` reports `11 264` (main-only, remediation-only), consistent with the stated divergence.
- `5565e14` parent is `dfeb94bfe397fbeceb5ae334c2f4015868f3cd1d`; its merge-base with main is `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`; `git merge-base --is-ancestor 5565e14 remediation` passes.

## Exact policy surface

The policy commit changes exactly these three paths:

1. `AGENTS.md`: adds the bounded autonomous remediation requirement.
2. `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`: adds section `10A`, requiring preserved failure evidence, root-cause investigation before mutation, RED/GREEN TDD for behavior changes, digest-bound attempts, bounded retry, architecture reconsideration after three confirmed failed generations, standing-authorization limits, and compact Six-Cycle review when reconsideration or terminal repeated-failure blocking occurs.
3. `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`: adds the same policy to section `4. Durable Goal Semantics`, including the explicit prohibition on widening source, timing, provider/model, production/export, destructive, or Gate-promotion scope.

## Current-main conflict and integration recommendation

Current main already contains the remote-durability policy in `AGENTS.md` items
44–50, added after the policy commit's parent. The policy commit also adds a
new item numbered 44, so its `AGENTS.md` patch does not apply cleanly:

```text
error: patch failed: AGENTS.md:190
```

This is an additive numbering/context collision, not evidence that current
items 44–50 should be replaced. Preserve current main items 44–50 and add the
bounded-remediation requirement as a new item (renumbered after item 50, or
folded explicitly into the existing item 44 with all policy substance retained).

The protocol and project-document hunks were checked independently with
`git apply --check` against current main and apply cleanly. Integrate those
changes without importing unrelated remediation history or the remediation
branch's divergent document snapshots. The remediation tip's versions confirm
the intended policy markers (`10A`, `STANDING REMEDIATION AUTHORIZATION`,
`Six-Cycle`, and the section-4 paragraph).

Recommended minimum coherent policy set on the integration branch:

- current-main `AGENTS.md` items 44–50, plus the bounded-remediation rule as a
  new item 51 (or an equivalent explicit merge into item 44);
- current-main protocol with policy section `10A` inserted between sections 10
  and 11;
- current-main orchestration document with the policy paragraph inserted in
  section 4 after its heading and before “Each Gate root Harness session …”.

No source/runtime/test changes are recommended by this lane. The policy commit
should not be promoted as a raw three-file cherry-pick unless the `AGENTS.md`
conflict is resolved while preserving current-main-only governance text.

## Handoff

Status: `PASS_WITH_SELECTIVE_INTEGRATION`
Changed paths: this memo only.
Blockers: none for policy integration; raw cherry-pick conflict in
`AGENTS.md` must be resolved by the canonical integrator.
