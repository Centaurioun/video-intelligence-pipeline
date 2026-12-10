# VIP07-R228 Receipt-First Pilot Implementation Report

**Disposition:** `READY_FOR_R228_PILOT_IMPLEMENTATION_REVIEW`
**Subordinate state:** `MODEL_FREE_PILOT_COMPOSITION_COMPLETE / ACTUAL_PILOT_INDEX_ADMISSION_PENDING / REAL_MEDIA_EXECUTION_HELD`
**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Task:** `VIP07-R228-RECEIPT-FIRST-PILOT-AUTHORITY-IMPLEMENTATION`

## Candidate

- Implementation candidate: `266a57c4aa1c4dd40724c8d8283692513666a4d4`
- Candidate tree: `efe15c8ef4935085af5b4a911876b4af0e2e48c4`
- Parent: `4fc6d5fa027a3e3250679f7bbf5c886f66598867`
- Branch: `codex/vip07-r193-runtime-readiness-20261209`
- Signature: verified valid for the repository signing identity.
- Canonical main: `8b726fdb38835b808deddf6a654b22575abb3889` (unchanged at verification).
- Execution remote at review time: `1342a2e35a382723be954bc98b06676544036a7b`; it is an ancestor of the candidate and had not yet been updated with R228.

The successor adds one authority-bound `PilotRunBudget` per signed authority digest. The process-local registry reuses that same budget across authority revalidation. The budget is attached to receipt-first startup and the sealed runtime, and the returned retrieval result carries both the same budget object and an immutable accounting snapshot. Signed asset limits are checked against the complete source allowlist and canonical `(source_sha256, source_revision_id)` identities; the exact frozen query population is checked against `max_queries`; atomic reservation occurs before query encoding and is not refunded after an encoding failure. Runtime is cumulative from verified-authority creation, checked before startup and before encoding and after encoding/ranking. Authority expiry, revocation, budget exhaustion, and authority substitution latch terminal states. Pre-reservation rejections record bounded refusal reason codes without incrementing encoded query invocations.

The original independent review of predecessor `4fc6d5fa...` found that the signed query/asset/runtime ceilings were not enforced (`NEEDS_WORK`). That review is preserved at [R228_INDEPENDENT_REVIEW.md](R228_INDEPENDENT_REVIEW.md). R230 accepted the finding and froze the run-budget contract. The corrected successor was reviewed independently at the exact candidate identity and received `PASS` with no blocking source-level findings; see [R228_R230_INDEPENDENT_REVIEW.md](R228_R230_INDEPENDENT_REVIEW.md). The reviewer could not run pytest in its isolated checkout (`pytest` unavailable), so the test result below is Controller-run evidence.

## Verification

- Focused R228 and regression suite: **75 passed** using the existing Python 3.13 test environment at `/Users/yusuf/VIP-Workspace/runtime/environments/vip07-r215-test-py313/bin/python`.
- The suite includes synthetic-only authority/startup/retrieval composition; oversized source allowlist and source/revision asset ceilings; exact query reservation and final-unit concurrency; failed-encoding non-refund; refusal attribution without query consumption; startup/runtime deadline refusal; expiry during encoding with no ranking/result; authority revalidation/revocation; and ordinary retrieval/serving regressions.
- `git diff --check`: passed on the candidate changes.
- `scripts/verify-workspace.sh --mode feature-worktree --expected-head 266a57c4aa1c4dd40724c8d8283692513666a4d4`: passed with one `reference-pack source/map integrity` check skipped as `NOT_OBSERVED` because external reference sources were unavailable in the isolated worktree. The source-authorization control reported `DISABLED_BY_OWNER`, consistent with ADR-0003.
- Gitleaks 8.30.1 scanned the one-commit successor range: no leaks found.
- Candidate signature verification: passed.
- Independent review of `266a57c4...`: source review passed; reviewer tests were not run because pytest was unavailable there. The independent review does not establish real-pilot readiness.

## Operational and evidence limits

The complete model-free startup and retrieval path was exercised with authenticated disposable synthetic VIDEO_WINDOW fixtures and an explicitly nonqualifying injected factory. R223 evidence is reconciled in [R228_QUALIFICATION_EVIDENCE_SUPPLEMENT.json](R228_QUALIFICATION_EVIDENCE_SUPPLEMENT.json); its raw and canonical receipt digests remain unchanged.

No R228 actual model load, actual inference, real or protected media access, provider/network call, download, production activation, ordinary admission, persistent pilot-index write, or Gate promotion occurred. No real-video retrieval-quality claim is made. Actual pilot index admission and first real-corpus index construction remain `NOT_IMPLEMENTED` / `NOT_AUTHORIZED`; real-video results remain `NOT_OBSERVED`. The operational packet records the missing real-source allowlist, rights/lineage, workload ceilings, retention/disclosure and production issuer/status prerequisites. The process-local budget does not provide restart-resistant quota accounting, and cooperative deadline checks cannot interrupt an already running loader or encoder. Those runtime properties remain unqualified for any future actual pilot.

This report requests the Architect's implementation review under the R228 terminal disposition. It does not authorize actual pilot execution.
