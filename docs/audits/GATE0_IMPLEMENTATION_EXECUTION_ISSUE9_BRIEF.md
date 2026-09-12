# Issue #9 brief — Gate-0 T00–T11 local/synthetic implementation

This brief exists so the governing issue can stay compact while the full execution contract remains versioned in-repo.

Read `docs/audits/GATE0_IMPLEMENTATION_EXECUTION_TASK.md` completely before acting. The user's explicit execution authorization is recorded in `docs/audits/GATE0_IMPLEMENTATION_EXECUTION_AUTHORIZATION.md`.

Primary execution authority remains the reviewed specification + erratum + canonical implementation plan. This task authorizes only T00–T11 local/synthetic implementation. It does not authorize real-archive execution, model downloads, provider/cloud calls, external network egress, or Gates 1–3.

Use the native multi-agent mechanism already proven in Issue #8. Parallelize by dependency wave, use verified effective Luna Medium children, TDD every behavior-changing task, persist lane evidence, keep main-agent-only canonical integration, and close children promptly.
