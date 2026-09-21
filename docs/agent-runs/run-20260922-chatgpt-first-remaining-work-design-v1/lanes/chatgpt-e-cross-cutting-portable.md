# ChatGPT E — Cross-Cutting Portable Verification Design Charter

## Mission

Maximize work that can be executed and reviewed in the ChatGPT Linux sandbox so Codex is not used for portable tasks.

## Scope

- pure-Python and schema/parser/verifier tests;
- generated-media FFmpeg tests;
- portable candidate-code regression tests;
- static security/provenance checks;
- build a reusable environment-comparison matrix;
- attempt exact FFmpeg 9.0.1 source build only if useful and dependency-safe;
- use the uploaded Linux GPL build for portable behavior while labeling its actual `n9.0.2-3-ga5923073bf-20260921` version accurately;
- define the Codex-generated ChatGPT verification bundle.

## Non-goals

- claiming Linux behavior proves Mac behavior;
- real/private-media execution;
- committing large binaries;
- model download/provider calls.

## Deliverables after plan approval

Portable verification report, reusable generated fixtures/tests where appropriate, environment-difference matrix, and Mac-local residual checklist.
