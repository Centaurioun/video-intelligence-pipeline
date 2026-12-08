# R166 Real-video Retrieval Pilot Protocol Receipt

**Disposition:** `PROTOCOL_PREPARED_ONLY`
**Artifact:** `docs/superpowers/specs/2026-12-08-vip-real-video-retrieval-pilot-protocol.md`
**Evidence base:** P6 engineering anchor `6dbdc3c4c76ee40780fd6a221624e6d33708caa3`, tree `797fabc186cd3df571aaaa84e3d5c7151dfe259e`
**Scope:** Documentation-only preparation; no pilot execution or evaluator qualification.

## Work completed

- Prepared a versioned exploratory/confirmatory protocol with source rights, consent/privacy, retention, lineage grouping, split, query and candidate-pool freeze, reviewer/adjudication, metric denominator/status, reproducibility, disclosure, resource, abort, and stop requirements.
- Reused the R164 gap findings, historical retrieval design, dataset provenance assessment, immutable exploratory PR #325 record, and P6 source contracts.
- Recorded that source list, sample size, threshold, model/runtime, rights clearance, reviewers, holdout, and resource ceilings are not established and must not be guessed.
- Preserved P6 status vocabulary as `OBSERVED` / `NOT_OBSERVED`; the protocol does not add `NOT_COMPUTABLE` as a metric status.
- Explicitly recorded the `QueryMetricInput` restriction to `SYNTHETIC_CONTRACT_VERIFICATION`; real-domain support is unqualified and not implemented through that input.
- Limited tokenizer-warning applicability to the exact prospective checkpoint/tokenizer/processor/runtime; the historical PR #325 warning is not generalized.

## Checks and evidence limits

- Source contract inspection confirmed `ObservationStatus.OBSERVED` / `NOT_OBSERVED`, the `MetricValue` invariant that `NOT_OBSERVED` has no numeric value, and the `QueryMetricInput` domain guard.
- Read-only Markdown reference review was performed during authoring. No tests, benchmark, media, model, provider, dependency, indexing, inference, Gate, or production operation was run or performed.
- No source-media access, media inspection, rights verification, human review, or runtime qualification occurred. These remain `NOT_OBSERVED` / `NOT_ESTABLISHED` as applicable.
- This receipt does not assert that a workspace verifier, secret audit, or automated link/schema checker was run.

## Remaining prerequisites

Separate decisions and evidence are required for exact source admission and permissions; source/session/performer/duplicate grouping; held-out split and complete pool; frozen queries and analysis; qualified human reviewers and adjudicator; an authorized, qualified real-domain evaluator path; exact model/runtime and warning disposition; disclosure, retention and resource policy; and explicit run authorization. Gate promotion and product acceptance remain separate decisions.
