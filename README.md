# Video Intelligence Pipeline

> **CURRENT UNIFIED GOAL — 2026-12-13 (planning; not started).** [PR #348](https://github.com/Centaurioun/video-intelligence-pipeline/pull/348) is the current control/reading surface for the unified integration. Use its verified governance head and [Owner delegation / instruction reconciliation](docs/project/OWNER_DELEGATION_AND_EXECUTION_CONTINUITY.md), [unified handoff](docs/project/handoffs/2026-12-13-unified-integration/UNIFIED_PROJECT_HANDOFF.md) and [progress](docs/project/handoffs/2026-12-13-unified-integration/PROGRESS.md). R279 M1–M5 and CLI correction accepted; N4 locally accepted/frozen, remote publication held pending delegated technical release; all three handoffs accepted. The sole new Orchestrator has not started. Older status and task-specific restrictions below are historical where superseded. No product source or canonical main change in this planning publication.

> **CURRENT OWNER PRODUCT DIRECTION — 2026-12-01 (docs-only).** VIP is an AI-first, MCP-enabled, local-first video discovery and archive exploration platform. The dedicated desktop UI and independent MCP server share a local search/index core. Quality of retrieval takes precedence over initial indexing speed; use versioned multi-scale representations and independent cached visual previews. AI assistance is the default when available, with direct local search as fallback.

Read [Product](PRODUCT.md), the [consolidated design](docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md), [Charter](docs/project/00_PROJECT_CHARTER.md) and [current handoff](docs/project/01_CURRENT_STATE_AND_HANDOFF.md).

**Deferred, not deleted:** automatic clipping, montage, Reels/rough-cut assembly, edit plans, NLE handoff, render/media export and output QC. Gate 3 is parked at its historical maturity. Existing implementations, contracts, tests and evidence remain intact for possible future Owner-approved reactivation. Discovery, source-native timing, visual previews and original playback remain in scope. No new execution or production authority is granted.

## Historical README context

The original planning-era README below is preserved for provenance. Its status and next-action statements are historical; the current handoff and 2026-12-01 product direction govern.

> **Architecture audit complete — GATE-0 IMPLEMENTATION SPECIFICATION and implementation planning are ready for execution review; production implementation is not approved.**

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
focused evidence memos and six cross-critiques. The architecture audit resolved
the major identity, evidence, status, timing, egress, provider, dedupe, and gate-
boundary contradictions. Gate-0 Implementation Specification v1.1 was then
normalized through six cumulative review cycles plus fresh red-team review and
has received explicit user approval for implementation planning only.

The current architecture/specification handoff is:

- `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`
- `docs/architecture/ASTRA_DECISION_REGISTER.md`
- `docs/architecture/CANONICAL_CONTRACTS.md`
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`
- `docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md`
- `docs/implementation-spec-v1.1.md`
- `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`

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
  separately reviewed implementation plan is completed and later execution is
  explicitly authorized.
- Gate 0 is local-only and read-only with respect to source media. Cloud
  providers, VDF execution, vector services, Drive materialization, editing,
  rendering, and UI work are later-gate questions.
- Codex/subagent process orchestration is governed by
  `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`; it is repository workflow, not
  product/runtime orchestration.
- Every repo-working main-agent turn begins and ends with the safe canonical
  local-`main`/`origin/main` synchronization defined in
  `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`. Subagent lane branches remain
  local by default and become remotely durable through verified main integration.

## Next gate

The current planning artifact is **GATE-0 IMPLEMENTATION PLANNING** using the approved
`docs/implementation-spec-v1.1.md` and the Superpowers `writing-plans` workflow.
The planning task may produce an executable task breakdown, dependencies, test-
first sequence, file/module ownership, verification checkpoints, and bounded
handoff for a later implementation review.

This approval does **not** authorize production code, real archive processing,
model downloads, provider requests, cloud egress, or later-gate infrastructure.
A separate explicit user authorization is required before any implementation
execution begins.
