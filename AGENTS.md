# Workspace Guidance

1. Read `docs/INDEX.md` before making architecture or specification decisions.
   Preserve `Video_Intelligence_Pipeline_Raporu_v1.0.md` as historical design
   evidence; it is not the current approved architecture contract.
2. Treat `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`,
   `docs/architecture/ASTRA_DECISION_REGISTER.md`,
   `docs/architecture/CANONICAL_CONTRACTS.md`, and
   `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` as the current architecture
   handoff for Gate-0 specification drafting.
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
14. Architecture audit is complete, but implementation is not approved. The next
    authorized task is a bounded Gate-0 implementation-specification draft. Do
    not begin production implementation or real-archive execution before that
    specification is reviewed and approved.
15. Do not mutate third-party source in `external/`; curated copies belong in
    `reference-pack/<id>/source/` and must retain original path/revision
    provenance.
16. Treat `prototypes/google-video-analyzer/` as a preserved snapshot. Do not
    refactor it into Gate 0 or reuse its browser-key/provider coupling.
17. Gate 0 must remain local-only and minimal: no cloud fallback, ASR, VDF
    execution, vector service, Drive materializer, durable scheduler, custom UI,
    edit/export/render pipeline, AI QC, MCP/agent orchestration, or full-archive
    indexing unless the approved contract is explicitly revised in a new gate.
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
