# Video Intelligence Pipeline

> **Architecture audit complete — Gate-0 specification draft complete for review; no production implementation is approved.**

This project is preparing an evidence-rich, provider-independent foundation for
finding usable moments in a large video archive. The first approved architecture
question is deliberately narrower than the full product vision: determine whether
one local sampled-visual semantic retrieval method can reliably surface useful
visual moments on a small, authorized local corpus.

The architecture remains local-first and evidence-preserving. Deterministic
FFmpeg/ffprobe inspection, source identity/provenance, local retrieval, later VDF
relation evidence, and optional DeepSeek/Gemini/TwelveLabs benchmark roles are
separated by explicit gates rather than treated as one immediate pipeline.

Semantic retrieval and frame-accurate editing remain separate. A model may
identify a useful semantic candidate window; final cuts require deterministic
source-native frame/PTS refinement and a later human/editorial decision.

## Current status

Phase 0 assembled the reproducible research corpus. Phase 0.5 produced twelve
focused evidence memos and six cross-critiques. The architecture audit then
resolved the major identity, evidence, status, timing, egress, provider, dedupe,
and gate-boundary contradictions.

The current architecture handoff is:

- `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`
- `docs/architecture/ASTRA_DECISION_REGISTER.md`
- `docs/architecture/CANONICAL_CONTRACTS.md`
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`
- `docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md`

The repository still does **not** contain an approved production pipeline,
provider stack, database, scheduler, search UI, editor, or archive-scale runtime.

Read [docs/INDEX.md](docs/INDEX.md) before exploring the workspace. The committed
[reference-pack/](reference-pack/) is the high-signal evidence surface; ignored
[external/](external/) holds full reference checkouts only for targeted follow-up
questions.

## Repository boundaries

- `prototypes/google-video-analyzer/` remains a preserved Google/Gemini prototype
  snapshot, not the future provider architecture.
- `reference-pack/` contains selected source evidence and provenance notes, not
  vendored production dependencies.
- `src/` remains intentionally empty of production implementation until a
  separate Gate-0 implementation specification is drafted and approved.
- Gate 0 is local-only and read-only with respect to source media. Cloud
  providers, VDF execution, vector services, Drive materialization, editing,
  rendering, and UI work are later-gate questions.

## Next gate

The current authorized planning artifact is the **GATE-0 IMPLEMENTATION SPECIFICATION DRAFT** in `docs/implementation-spec-v1.1.md`; it remains review only and is not implementation approval.

That task may define bounded executable tasks, schemas, tests, fixtures, and
preflight checks for Gate 0. It must not execute the real archive, introduce
later-gate infrastructure, enable cloud fallback, or start production
implementation before the specification itself is reviewed and approved.
