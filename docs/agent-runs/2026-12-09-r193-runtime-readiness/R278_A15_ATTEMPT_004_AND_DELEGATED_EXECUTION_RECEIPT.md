# R278 A15 — Attempt-004 and Delegated Execution Receipt

**Attempt disposition:** `ACCEPTED` by the Principal Architect.
**Delegated execution disposition:** bounded correction implemented; final pushed-candidate verification is recorded in the Architect handoff.
**Execution lane:** `codex/vip07-r277-personal-local-readiness-20261212`
**Prior verified base:** `63f83e0a5853a029a9ac30cff6dc6aee2705ca15`

## Attempt-004 terminal evidence

The Owner-provided terminal transcript completed with `SUCCEEDED`, public result `OK`, three hits, and CLI exit status 0. The completion record SHA-256 matched `43c1cbb138d285e984e969cc082b7cbe840cba12d4ce19abc41426d04c5eb23a`. Ranking was W03 (0.6961379746684575), W02 (0.6911725259622377), and W01 (0.6829287510732691).

The bounded post-run verification reported production seal validation and immutable SQLite snapshot integrity `ok`; three persisted windows; 24 expected attributable frame IDs/digests; one constructor; three successful build encodings; one successful query encoding; four total inputs; and three finite normalized 768-dimensional vectors. Observed duration was 6,562 ms. Sampled RSS was 1,298,612,224 bytes, MPS driver use 2,685,353,984 bytes, and temporary storage 119,752 bytes, within the approved ceilings. The retention deadline was `2026-12-26T22:11:42.224353Z`; automatic deletion was disabled.

Native intervals were `[463986,508986)`, `[301824,346824)`, and `[139662,184662)`, stream 0, timebase `1/30000`. All hits retained `binding_eligible=false`; no playback or editorial qualification is claimed.

Restricted evidence reference: the signed A15 attempt-004 terminal receipt, SHA-256 `a7e449a70bb67085c2b72b817d3846da73887f054e7eb7fb4c6e5fe64c8d5eff`; its detached signature was verified locally. Private evidence paths and payloads are intentionally omitted.

### SQLite verifier side-effect and evidence limits

The first SQLite read-only verifier connection created a zero-byte `index.sqlite-wal` and a 32 KiB `index.sqlite-shm`; neither file was open according to `lsof`. Under the Owner authorization then in effect, both were removed before the later instruction to preserve them outside the sealed inventory arrived. They no longer exist and were not recreated. Original sealed artifact hashes and the production seal check passed afterward. A later immutable snapshot check passed without creating sidecars. No database content was modified, no seal was regenerated, and no inference was rerun.

Processor receipts remain `preflight` scope. Model-consumed tensor identity and prepared-input post-run remeasurement are `NOT_OBSERVED`. Playback binding remains ineligible. These limits do not change the Architect's bounded attempt-004 acceptance.

## Bounded delegated authorization correction

The prior implementation created a fresh delegated consent UUID and timestamp inside each execution invocation. The corrected flow separates preparation from execution:

1. `personal-local-prepare-authorization` creates a canonical authorization record once, with a stable ID and timestamp, an explicit reference, the exact preview SHA-256, and one required attempt ID. It writes with create-only/no-follow semantics and reports the record digest.
2. `personal-local-run` / `personal-local-query` consume the independently prepared record only when both its path and expected SHA-256 are supplied. The CLI verifies the canonical digest, exact preview, and exact attempt before entering the workflow.
3. The existing attempt reservation and one-shot consent-use marker consume the stable consent digest. Reusing it is refused. A changed preview is stale; a different attempt is refused before execution.

The preview digest commits the approved execution scope, including workload, input root, output root, query, top-k, application/runtime/model identity, technical commitments, resource ceilings, and retention. Delegated provenance remains distinct from interactive confirmation and contains no fabricated `accepted` field. Interactive behavior and Strict Authority are unchanged. The authorization reference remains a trusted single-owner declaration, not cryptographic identity proof.

## Focused synthetic verification

The initial regression run confirmed that the old record factory could not accept a stable authorization ID and bound attempt; after implementation, the focused model-free suite passed **31 tests** across the Personal Local CLI, attempt reservation, and contract validation modules. Coverage includes stable record digest reuse, exact preview and attempt binding, mismatched-attempt refusal before workflow entry, changed-preview refusal, duplicate consent consumption, truthful delegated provenance, and existing interactive cancellation/success behavior. No model construction, inference, provider call, real-source execution, or media payload access occurred.

The final feature-worktree workspace verifier result is bound to the exact pushed commit and is reported directly in the Architect adjudication; its prescribed missing-reference classification remains `SKIPPED / NOT_OBSERVED`.
