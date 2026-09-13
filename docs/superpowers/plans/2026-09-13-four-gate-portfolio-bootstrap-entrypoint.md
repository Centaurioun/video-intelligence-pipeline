# Four-Gate Portfolio Bootstrap — Admin Codex Entrypoint

**Status:** EXECUTABLE ONLY WHEN PRECONDITIONS PASS  
**Planning branch:** `planning/four-gate-portfolio-bootstrap-20260913`

Admin-root Codex must execute the four-Gate bootstrap only from the authority chain below, in order:

1. `docs/superpowers/specs/2026-09-13-four-gate-portfolio-orchestration-design.md`
2. `docs/superpowers/specs/2026-09-13-four-gate-portfolio-orchestration-design-approval.md`
3. `docs/superpowers/plans/2026-09-13-four-gate-portfolio-bootstrap-plan.md`
4. `docs/superpowers/plans/2026-09-13-four-gate-portfolio-bootstrap-plan-approval.md`
5. `docs/audits/2026-09-13-four-gate-bootstrap-plan-self-review.md`

The detailed implementation plan is the executable authority. This entrypoint does not widen it.

Before any branch/worktree creation, fetch current repository state and prove that the already-running Gate-0 provider-probe diagnostic is terminal and independently reconciled on canonical `main`, with an unambiguous accepted Gate-0 execution base. If not, stop with the plan's specific blocked disposition and make no controller-worktree mutations.

When the preconditions pass, execute the plan exactly: preserve the existing admin worktree, resolve current authority/base SHAs, create the portfolio bootstrap evidence surface, create and lock the four sibling linked Gate worktrees/controller branches, initialize Gate-local coordinator state, verify isolation/durability, certify bootstrap state, and stop before any actual Gate implementation.

Do not infer authority from this entrypoint for protected/archive media, scored Gate execution, Gate promotion, provider/cloud inference, MPS/CUDA, model changes, destructive Git cleanup, force push, or any Gate implementation.
