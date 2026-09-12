# Video Intelligence Pipeline

> **Phase 0 research workspace — no final implementation architecture has been approved yet.**

This project is preparing an evidence-rich, provider-independent foundation for
finding usable moments in a large video archive. The core problem is semantic
archive retrieval: locating the right two-to-five-second source footage before
editing begins.

The intended direction is local-first: deterministic FFmpeg/ffprobe inspection,
local embeddings, and Video Duplicate Finder (VDF) for duplicate detection and
source provenance. Optional DeepSeek, Gemini, and TwelveLabs roles remain
architecture-review hypotheses, not dependencies or approved production
choices.

Semantic retrieval and frame-accurate editing are deliberately separate. A
model may identify a useful semantic window; final cuts must be refined from
the original media with deterministic timestamps/frame or PTS evidence.

## Current status

Phase 0 assembles a reproducible, curated research corpus and preserves the
existing design authority at
[Video_Intelligence_Pipeline_Raporu_v1.0.md](Video_Intelligence_Pipeline_Raporu_v1.0.md).
It does **not** implement the production pipeline, database, providers, search
engine, editor, scheduler, or UI.

Read [docs/INDEX.md](docs/INDEX.md) before exploring the workspace. The
committed [reference-pack/](reference-pack/) is the high-signal evidence
surface; ignored [external/](external/) holds full reference checkouts only for
targeted follow-up questions.

## Repository boundaries

- `prototypes/google-video-analyzer/` is a preserved Google/Gemini prototype
  snapshot, not the future provider architecture.
- `reference-pack/` contains selected source evidence and provenance notes,
  not vendored projects.
- `src/` is intentionally reserved until the architecture audit approves an
  implementation specification.

## Next gate

The next substantive decision point is **ASTRA ARCHITECTURE AUDIT + DESIGN
SYNTHESIS**. That audit must challenge the v1.0 report, decide what should be
wrapped/adapted/reimplemented/benchmarked, and define the smallest defensible
PoC before implementation begins.
