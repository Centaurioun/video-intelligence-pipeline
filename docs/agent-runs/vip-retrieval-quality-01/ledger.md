# VIP/RETRIEVAL-QUALITY/01 execution ledger

## Authority and anchors

- Owner authorization: attached Goal objective plus master design and execution plan, reviewed before work began.
- Canonical `main` anchor: `c40a9336b86b70330fcda317155daa8f6b94dc4a` (read-only; no merge).
- Execution base: PR #300 head `50a92a3f743a14a3c73c07ab8115a10757d88c65`.
- Private source, model, accepted generation, and authorization identifiers are recorded only in owner-private artifacts.

## Workstreams

| Lane | Result | Verification / disposition |
|---|---|---|
| RQ1 query and label protocol | `QUERY_AND_LABEL_PROTOCOL.md` | Static review; accepted design protocol preserved; exact private matrix stored outside Git. |
| RQ2 runtime warning audit | `TOKENIZER_AND_RUNTIME_RECONCILIATION.md` | Static inspection only; current warning occurrence later observed in private query logs; causal effect remains not observed. |
| RQ3 offline metrics | `experiments/retrieval_quality/metrics.py` | Ten focused tests; separate from Gate-0 semantics. Incomplete-pool false no-positive behavior corrected; reviews also led to fail-closed handling of unjudged ranked items, duplicate judgments, and duplicate ranking candidates, and undeclared query IDs. |
| RQ4 retrieval integrity | `RETRIEVAL_AND_BASELINE_AUDIT.md` | Static source/test audit; no private rankings inspected. |
| RQ6 authentic query run | Private artifacts only | 12 successful bounded executions, exact accepted generation, offline and network-denied; index fingerprint unchanged. |

## Evidence and deviations

- Frozen matrix: 12 distinct formulations, 3 intents × 4 roles. Freeze occurred before any new ranking was opened. Exact text and digest remain private.
- One first-query CLI invocation failed before model inference because the Python environment imported a stale worktree package whose function signature did not match the CLI. The failure was preserved. Explicit source checkout binding corrected the resolution; all 12 inference executions then returned successfully.
- The initial review used the union of retrieved Top-10 frames (39 unique frames) after rankings existed. A second assistant-only pass covered all 59 active indexed thumbnails, in randomized neutral-ID order, without ranks or first-pass grades; it remains post-ranking and is not independent human evidence. A private 59-frame/177-row human review pack is ready with local UI and CSV export. The Owner accepted post-run timing for exploratory diagnosis only and rejected prospective-benchmark/Gate-acceptance treatment; the original frozen protocol/results/provenance remain preserved. Human judgments are pending. The Owner may review personally; independence must be recorded accurately. AI labels remain provisional and `GOLD_ACCEPTED` is false until actual judgments and explicit Owner acceptance.
- Current tokenizer warning IDs 49406 and 49407 appeared in all 12 successful run stderr logs. Their retrieval effect is `NOT_OBSERVED`.
- A digest-bound offline adapter recalculation of the existing provisional AI labels found discrepancies in the older private per-query artifact: strict nDCG on 4 queries, broad recall on 8, broad nDCG on 3. Corrected private metrics were written as a new artifact; the original was preserved. The public intent-level precision/recall/MRR and assistant-graded nDCG table matched the independent recomputation. These remain AI-only and unaccepted.
- No product retrieval behavior change was justified from unaccepted labels. No source/index, model, provider, or canonical-main change occurred.

## Current status

`PARTIAL — AUTHENTIC EXECUTION COMPLETE; HUMAN RELEVANCE REVIEW AND LABEL ACCEPTANCE PENDING. POST-RUN TIMING ACCEPTED FOR EXPLORATORY DIAGNOSIS ONLY.` Draft publication is allowed only with these limitations visible. Prior independent code review is complete; an earlier hosted CodeScene check failed on adapter complexity, while the CodeScene check on PR head `ad1a91f7` failed; no score-driven refactor cycle was started. The required fresh native exact-head review remains `BLOCKED/NOT_OBSERVED`: first thread `01a1ebca-c061-74c0-938b-eb2833f43c3f` on `local` found detached HEAD and stopped before diff inspection; follow-on creation remains an unresolved pending client key because no compatible resolver is exposed. No concurrent root overlap is verified for this Goal. No Gate promotion or canonical-main integration is claimed.
