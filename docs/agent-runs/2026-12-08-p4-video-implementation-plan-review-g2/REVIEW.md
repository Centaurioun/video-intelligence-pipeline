# Independent Review — Revised P4 Video Implementation Plan

**Run/lane:** `VIP07-P4-VIDEO-PLAN-135-REVIEW-G2`
**Candidate:** `65057956a9cadd3d64db7a3bbfc6f2253fac3c0f`
**Tree:** `e51ef212081e2cb2e17c3a0b0dc7d362f419a5fb`
**Parent:** `0ca73a9255b1dade0153f2733c7e81b2ca9b4c45`
**Disposition:** `READY_FOR_P4_IMPLEMENTATION_PLAN_ADJUDICATION`

## Candidate verification

- Checkout was clean and detached at the exact candidate commit. Candidate tree, parent, and signed-commit status (`G`) matched the task packet.
- The only changed paths are `docs/superpowers/plans/2026-12-08-p4-video-implementation.md` and `docs/agent-runs/2026-12-08-p4-video-implementation-plan/D135-BINDING-ADDENDUM.md`.
- The accepted design blob at `085de608cf22b58057d6a9eb38d8c273c2402f1f` is unchanged (`cb7ccba02b4c4383be3578c613b7bef056a6f809`). Engineering baseline `43cb2a70ea7b94d53b62eacedd6836046b6668b7` remains the recorded baseline.
- `git diff --check` across the revision produced no whitespace errors.

## Review findings

### 1. MCP and Bridge session identity/isolation — closed in the plan

The plan scopes a server-generated opaque key and one bounded store to a newly constructed, supported one-peer MCP stdio server instance, and to one `BridgeServer` JSONL stream/client instance. It specifies an empty new store on reconnect, `NOT_OBSERVED` on lost history, and fail-closed behavior if multiplexing lacks trusted per-session identity. It explicitly rules out request IDs, client-supplied identifiers, and process-global history.

The test plan covers distinct MCP server instances and Bridge instances, reconnect reset, and missing trusted identity on simulated multiplexed transports (Tasks 2–4 and 6). This is a concrete lifecycle and isolation contract, not merely a requirement to “use session history.” No implementation-time identity source is being inferred from the currently ignored MCP request context.

### 2. Canonical provenance store and visual-evidence projection — closed in the plan

The plan names one bounded server-owned store as canonical and requires a read-only projection from it into the existing candidate-keyed `session_retrieval_history` consumed by `build_visual_evidence_tool` and `_retrieval_evidence_block`. Projection keys are `window_fingerprint`; `MATCHED` requires the full video candidate and authoritative source/occurrence identity. Ambiguity maps to `AMBIGUOUS`; expiry, loss, reconnect, unknown and cross-session identity abstain as `NOT_OBSERVED` (with existing unknown-candidate refusal preserved). It retains query/rank/score/receipt attribution while excluding embeddings, image bytes, paths, credentials, and trust secrets.

The current resolver’s `VIDEO_WINDOW` branch checks generation, index revision, video space, profile and window fingerprints, plus source revision and occurrence identity (directly or through occurrence bindings). The plan names those fields and tasks a synthetic search-by-video → inspect-visual-evidence flow for MCP and Bridge, including isolation, reconnect, expiry, stale/forged/cross-session cases. `visual_rag_evidence.py` remains the consuming contract; any need to alter P3/WP-NT3 core is explicitly escalated. The projection dictionary is an adapter-facing view of the canonical store, not a second source of truth by the plan’s stated contract.

## Binding and completeness checks

- D135-01 through D135-06 are represented: canonical CLI/MCP/Bridge/service names and legacy compatibility; P4-only adapter/session scope; independently anchored synthetic bootstrap binding and disabled normal startup; bounded history and collision/expiry behavior; prohibited sensitive retention/disclosure authority; and disabled-state plus semantic parity behavior.
- The accepted design remains unchanged. Addendum and plan both state that this is planning only and does not authorize implementation, startup enablement, P3 changes, real-reference registration, model/provider activity, or qualification.
- Source-native temporal attribution is retained as integer half-open PTS and rational timebase; query and candidate coordinate/provenance domains remain distinct. Synthetic/model-free test evidence is not presented as real inference or production qualification.
- File ownership is enumerated for context/session modules, MCP, Bridge, CLI, and tests. Shared MCP/test files are explicitly serialized or assigned exclusive slices. No P3/WP-NT3 core changes are silently planned.
- The tasks have failing-test-first steps, focused commands, dependencies, and final scoped regression. The plan’s orchestration instructions are consistent with the repository’s execution-first and exclusive-path ownership requirements; implementation execution still requires its own authorized lane and repository protocol.

## Evidence limitation

The task packet named `docs/agent-runs/2026-12-08-p4-video-implementation-plan-review/REVIEW.md` as the prior memo, but that file is absent from this checkout and from the candidate parent tree. The addendum summarizes the prior two findings, and this review independently checked the corresponding revised plan clauses and source resolver contract. Therefore this disposition verifies substantive closure of the two described blockers, but cannot compare against the missing memo’s exact wording or any additional findings it may have contained.

No tests were run: this was a read-only plan review. No candidate or test files were edited. This disposition is technical plan review only; it is not owner adjudication or implementation authorization.
