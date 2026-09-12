# Phase-0 Workspace Guidance

1. Read `Video_Intelligence_Pipeline_Raporu_v1.0.md` before making architecture
   decisions. It is preserved evidence, not automatically approved design.
2. Read `reference-pack/` before `external/`. Inspect full external repositories
   only for a concrete, recorded question.
3. Use targeted searches and key-file reads; do not recursively ingest or
   vendor external projects, generated assets, datasets, binaries, or history.
4. Preserve provider neutrality. Local, DeepSeek, Gemini, and TwelveLabs are
   roles to be evaluated, not settled dependencies.
5. Keep evidence classes distinct: `MEASURED`, `MATCHED`,
   `VISUALLY_OBSERVED`, and `EDITORIAL_INFERENCE`.
6. Never fabricate sub-second or frame-accurate timestamps. A semantic
   timestamp is not a frame-accurate cut.
7. Preserve source media and never automatically delete duplicate media.
8. Never commit API keys, credentials, model weights, large media, caches, or
   vector stores. Keep `.env.local` local and use `.env.example` placeholders.
9. Record source identity, analyzed revision, capture date, source path, and
   provenance for copied or adapted concepts.
10. Prefer wrappers/adapters around mature tools to unnecessary rewrites.
11. Do not treat the v1.0 report's hypotheses, provider models, prices, or
    future schemas as settled facts.
12. When evidence is absent, write `NOT_OBSERVED` rather than guessing.
13. Do not begin major implementation before an explicit architecture audit and
    approved implementation specification.
14. Do not mutate third-party source in `external/`; curated copies belong in
    `reference-pack/<id>/source/` and must retain their original path/revision.
15. Treat `prototypes/google-video-analyzer/` as a snapshot. Do not refactor it
    into an abstraction during Phase 0.
16. Verify important claims with actual commands. Do not label unobserved state
    as `VERIFIED`.
17. Keep the workspace compact enough for a limited-duration architecture
    review. Prefer omission with an explicit note over indiscriminate copying.
18. Before a push, run the workspace verifier and the secret audit; never use
    force-push to make this repository fit a plan.
