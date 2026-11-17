# VIP Real Validation 01 — Execution Ledger

- Goal: `VIP/REAL-VALIDATION/01`.
- Governing objective: the owner authorization file read at Goal start.
- Canonical main start: `main = origin/main = c40a9336b86b70330fcda317155daa8f6b94dc4a` after fresh fetch.
- Execution base: PR #299 open draft head `57b01d8d13b5892f8f27aa32d17605c11b42f920`.
- H0 branch: `codex/vip-real-validation-01`.
- Primary checkout: preserved at its pre-existing dirty state; no tracked/untracked files there were changed by H0.
- Authority record: the tracked Owner authorization contains one exact local-source identity and bounded local processing purpose. Source bytes have not yet been accessed in this Goal. The independent authority lane must decide whether this record plus the current Goal fully establishes current source-use rights.
- Model record: current code pins SigLIP2 Base revision and weights identity; no local model asset was accessed or loaded by H0 at ledger creation.
- Parallel lanes: S1 source authority; S2 model/runtime; S3 AC06 workflow; S4 prior query/label basis. All target independent read-only worktrees and unique memo paths; requested model `gpt-6-luna`, reasoning `medium`; effective metadata `NOT_OBSERVED` unless observable.

## Current state

- No source file read/hash/probe/decode has been performed in this Goal.
- No model asset read/load/inference has been performed in this Goal.
- No new index/output directory has been created.
- Fresh H0 worktree based on exact PR #299 head; local `main` remains aligned with `origin/main`.

## Hard sequence

Source-use and identity checks → local model/runtime checks → one authenticated index → independent AC06 verification/attestation → Owner accepts exact attestation digest → fresh-process authenticated natural-language query → final review/PR.

Stop before source access if source-use rights are not established. Stop before query until Owner acceptance of the exact attestation digest. Keep all paths, source/model details, query text, raw media-derived artifacts and full logs outside Git.
