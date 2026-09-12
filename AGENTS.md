# Workspace Guidance

1. Read `docs/INDEX.md` before making architecture, specification, or implementation-planning decisions.
   Preserve `Video_Intelligence_Pipeline_Raporu_v1.0.md` as historical design
   evidence; it is not the current approved architecture contract.
2. Treat `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`,
   `docs/architecture/ASTRA_DECISION_REGISTER.md`,
   `docs/architecture/CANONICAL_CONTRACTS.md`, and
   `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` as the current architecture
   handoff; treat `docs/implementation-spec-v1.1.md` and
   `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md` as the current approved-for-
   planning Gate-0 implementation specification handoff.
3. Read `reference-pack/` before `external/`. Inspect full external repositories
   only for a concrete, recorded question.
4. Use targeted searches and key-file reads; do not recursively ingest or vendor
   external projects, generated assets, datasets, binaries, model weights, or
   history.
5. Preserve provider neutrality. Local, DeepSeek, Gemini, and TwelveLabs are
   capability/benchmark roles to be evaluated at their named gates, not settled
   production dependencies.
6. Evidence classification is assertion-level. Keep the five approved classes
   distinct: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and
   `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is an availability/status condition, not
   an evidence class.
7. Never fabricate sub-second or frame-accurate timestamps. Semantic/model,
   technical-window, matched-offset, source-PTS/frame, proxy, timeline, and
   rendered-output coordinates are distinct typed domains. A semantic timestamp
   is not a frame-accurate cut.
8. Preserve source media and never automatically delete, rewrite, canonicalize,
   demote, exclude, or scheduler-skip media because of a duplicate/match result.
9. Never commit API keys, credentials, model weights, large media, caches, or
   vector stores. Keep `.env.local` local and use `.env.example` placeholders.
10. Record source identity/revision, run/attempt identity, artifact provenance,
    model/tool/configuration identity, evidence state, and applicable policy for
    every derived claim that later work materializes.
11. Prefer wrappers/adapters around mature tools to unnecessary rewrites, but
    preserve license/reuse boundaries and do not treat public source as automatic
    reuse permission.
12. Do not treat the v1.0 report's provider models, prices, FPS values, schemas,
    vector-store choices, segmentation settings, or future product stack as
    settled facts.
13. When evidence is absent, write `NOT_OBSERVED` rather than guessing. Current
    public documentation is not runtime validation.
14. Gate-0 Implementation Specification v1.1 has received explicit user approval
    for **implementation planning only**. The next authorized task is a bounded
    `writing-plans` implementation-planning pass. This approval does not authorize
    production implementation, real-archive execution, model downloads, provider
    requests, cloud egress, or later gates.
15. Do not mutate third-party source in `external/`; curated copies belong in
    `reference-pack/<id>/source/` and must retain original path/revision
    provenance.
16. Treat `prototypes/google-video-analyzer/` as a preserved snapshot. Do not
    refactor it into Gate 0 or reuse its browser-key/provider coupling.
17. Gate 0 must remain local-only and minimal: no cloud fallback, ASR, VDF
    execution, vector service, Drive materializer, durable scheduler, custom UI,
    edit/export/render pipeline, AI QC, MCP/agent product orchestration, or full-
    archive indexing unless the approved contract is explicitly revised in a new
    gate. Repository process orchestration for Codex/subagents is governed
    separately by `docs/architecture/SUBAGENT_LANE_PROTOCOL.md` and does not
    authorize product/runtime orchestration.
18. Verify important claims with actual commands or primary current documentation
    as appropriate. Do not label unobserved state as `VERIFIED`.
19. Keep the workspace compact enough for limited-duration review. Prefer omission
    with an explicit note over indiscriminate copying.
20. Before a push, run the workspace verifier and secret audit; never use
    force-push to make the repository fit a plan.
21. Repository-wide subagent model policy: every Codex subagent spawned for this
    repository MUST be explicitly pinned to `gpt-5.6-luna` with reasoning effort
    `medium` ("Luna Medium"). Do not spawn Terra, Sol, Astra, or any other model,
    and do not rely on inherited/default child-agent model selection. This applies
    to implementers, reviewers, critics, researchers, red-team agents, and any
    other delegated role. If the current harness cannot explicitly pin both the
    child model and reasoning effort to Luna Medium, do not spawn that subagent;
    record the limitation/blocker instead. A direct user instruction in a later
    task may explicitly override this repository-wide model policy.
22. For substantial multi-agent work, follow
    `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`. The main agent is the sole
    canonical integrator. Every child uses an isolated branch/worktree lane and
    never writes directly to `main`.
23. Every spawned child receives an explicit run/lane identity, exact base SHA,
    task, model/reasoning, read scope, and write mode. Review lanes write only
    their unique lane memo/supporting artifacts; candidate-write lanes may edit
    only an exclusive path set assigned by the main agent. Concurrent child
    writers may not own the same path.
24. Persist detailed child work under
    `docs/agent-runs/<run_id>/lanes/<lane_id>.md` (plus explicitly assigned lane
    artifacts) and commit it before handoff. The shared
    `docs/agent-runs/<run_id>/ledger.md` is main-agent-owned. Do not use chat as
    the only durable record.
25. Child-to-main handoffs must be compact pointers: status, lane/branch, base and
    head SHAs, memo path/commit, short changed-path list, verdict, and blockers.
    Do not paste full lane memos, full diffs, long logs, or complete child analysis
    into the main context; retrieve persisted detail on demand.
26. Child completion is not acceptance. The main agent verifies the referenced
    memo/commit and records an explicit `INTEGRATED`, `REJECTED`, or `PARKED`
    disposition before cleanup. Preserve lane evidence even when candidate edits
    are rejected.
27. After durable handoff/disposition, explicitly close/terminate the child when
    the harness provides such an operation. If explicit closure is unavailable,
    record it as closed/completed-inactive and never reuse that child for new
    work. Historical UI visibility does not imply an active child.
28. Remove a child's worktree only after evidence is preserved. Delete its local
    branch only after its candidate disposition and required lane evidence are
    durable. Do not push remote per-agent branches by default; canonical main
    integration is the normal remote durability surface unless the user directs
    otherwise.
29. Default to no nested child delegation. A subagent may not spawn grandchildren
    unless the governing task explicitly permits it and the same Luna Medium,
    isolation, persistence, compact-handoff, and closure rules can be enforced.
30. Treat the repository as durable memory across context compaction or fresh
    sessions. Recover orchestrated work from `AGENTS.md`, the governing issue,
    `docs/agent-runs/` ledger/memos, git SHAs, and current contracts rather than
    asking completed children to restate their full work.
31. Every repo-working **main-agent** turn follows
    `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`. Synchronize the canonical
    local `main` and `origin/main` at both turn boundaries: before substantive
    work/spawning children and again before the main agent sends its final
    response.
32. Start-of-turn synchronization is non-destructive: inspect branch/status,
    preserve pre-existing tracked/untracked state, `git fetch --prune origin`,
    compare ancestry, and fast-forward only when safe. Do not auto-stash, hard
    reset, clean, force-push, or silently merge/rebase divergence. No child may be
    spawned until the exact synchronized base SHA or an explicit sync blocker is
    recorded.
33. Before any end-of-turn push, fetch again to detect remote advancement, run
    required verifier/secret/task checks, commit only authorized current-turn
    tracked changes, and require a fast-forward-safe non-force push. After push,
    fetch/compare again and require local `HEAD == origin/main`, then run the
    pushed-state verifier when applicable.
34. A read-only repo turn still performs final fetch/compare; it creates no
    artificial commit. If safely behind-only, fast-forward before ending. Never
    auto-add or delete pre-existing untracked files merely to make the trees look
    identical.
35. A repo-working main-agent turn ends either `SYNCED` with fresh local/remote SHA
    equality evidence, or `SYNC_BLOCKED_<reason>` with all work preserved and the
    blocker reported. Do not claim push/sync success from stale observation.
36. Subagent lane branches remain local by default and are excluded from the
    canonical sync requirement. Accepted child work becomes remotely durable only
    after main-agent integration into `main` and successful end-of-turn canonical
    synchronization.
