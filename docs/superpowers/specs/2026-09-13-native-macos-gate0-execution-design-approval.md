# Native macOS Gate-0 Execution Design Approval

**Date:** 2026-09-13  
**Approved design:** `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md`  
**Design commit before planning:** `09df2c82e860dbe9f6137471fe98b523b43026c8`  
**Planning branch:** `planning/native-macos-gate0-execution-20260913`

## User-approved architecture

> Native Apple Silicon macOS ana platform olacak; mevcut scientific Gate-0 core korunacak; platforma özgü execution layer ayrılacak; önce unsandboxed synthetic CPU feasibility yapılacak, ardından scored/protected kullanım için minimal App Sandbox boundary doğrulanacak; Linux/bwrap ise frozen dormant backend olarak korunacak.

The user subsequently authorized proceeding with the necessary next planning/execution preparation and asked that the Codex execution path use useful dependency-safe parallel subagents as aggressively as practical.

## Interpretation and execution boundary

This approval authorizes creation of the implementation plan and preparation of the next Stage-A execution prompt. The minimum Stage-A execution authorization may include bounded native runtime/tool prerequisite setup, loading the already-acquired frozen SigLIP bundle locally, synthetic/non-protected CPU-only inference, native FFmpeg/ffprobe synthetic tests, and local resource measurement.

It does **not** silently authorize:

- protected/archive media crawling, decoding, indexing, or inference;
- scored/held-out Gate-0 execution or Gate promotion;
- Issue #17 activation;
- Stage-B App Sandbox execution before Stage-A evidence is reconciled;
- MPS execution before CPU Stage-A closes;
- provider/cloud inference;
- downloading a different model/revision;
- Linux preservation ref modification;
- destructive cleanup or force operations.

Those boundaries preserve the approved staged design and project authority hierarchy.
