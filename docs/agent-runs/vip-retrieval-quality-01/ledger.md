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
| RQ3 offline metrics | `experiments/retrieval_quality/metrics.py` | Nine focused tests; separate from Gate-0 semantics. Incomplete-pool false no-positive behavior corrected; reviews also led to fail-closed handling of unjudged ranked items, duplicate judgments, and duplicate ranking candidates, and undeclared query IDs. |
| RQ4 retrieval integrity | `RETRIEVAL_AND_BASELINE_AUDIT.md` | Static source/test audit; no private rankings inspected. |
| RQ6 authentic query run | Private artifacts only | 12 successful bounded executions, exact accepted generation, offline and network-denied; index fingerprint unchanged. |

## Evidence and deviations

- Frozen matrix: 12 distinct formulations, 3 intents × 4 roles. Freeze occurred before any new ranking was opened. Exact text and digest remain private.
- One first-query CLI invocation failed before model inference because the Python environment imported a stale worktree package whose function signature did not match the CLI. The failure was preserved. Explicit source checkout binding corrected the resolution; all 12 inference executions then returned successfully.
- Review used the union of retrieved Top-10 frames (39 unique frames) after rankings existed. Only one AI reviewer assessed them, with initial query membership concealed. This is a retrieval-biased candidate pool and does not satisfy the approved complete-pool, two-reviewer acceptance protocol. All relevance labels and metrics remain exploratory pending independent human review and Owner disposition.
- Current tokenizer warning IDs 49406 and 49407 appeared in all 12 successful run stderr logs. Their retrieval effect is `NOT_OBSERVED`.
- No product retrieval behavior change was justified from unaccepted labels. No source/index, model, provider, or canonical-main change occurred.

## Current status

`PARTIAL — AUTHENTIC EXECUTION COMPLETE; RELEVANCE ACCEPTANCE AND INDEPENDENT CODE REVIEW PENDING.` Draft publication is allowed only with these limitations visible. No Gate promotion or canonical-main integration is claimed.
