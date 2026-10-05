# H3-B05 T2 V2 Exact Candidate Verification

- Task: `H3-B05-TRUST-LICENSE-T2-V2-EXACT-CANDIDATE-VERIFICATION`
- Status: `VERIFIED_PASS` with the stated schema-validation limitation below
- T1 base: `3e50d77f3bfebd4d212a5ab7015fa3e2744d9564`
- Historical T2 V1: `007049681d9fb24133f9a1d8bd626eef58829053`
- T2 V2 candidate: `ba5578bfdec75939efa328a8790aaa2a03d7c6a2`
- T2 V2 tree: `8acc43fb8d8a3f85b34efae13cc75a8f0d8e3063`
- Verification branch: `verification/h3-b05-trust-license-t2-v2-exact-20261005`

## Candidate and lineage

The candidate commit and tree IDs match the task packet. Git ancestry checks pass for both T1 and historical T2 V1. The immutable chain is T1 -> V1 (`58056239`, then `00704968`) -> V2 (`dec2e162`, then `ba5578bf`). The V1 record remains present in the historical V1 tree with `schema=h3-b05-source-trust-root-record.v1`, `schema_version=1`, and its original `immutable_record_id`; V2 is additive and explicitly sets `supersedes` to that V1 ID. V1 has no `superseded_by` mutation.

Cumulative product paths relative to T1 are exactly:

1. `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/source-trust-root.schema.json`
2. `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/source-trust-root-record.json`

## Record and interface checks

The actual 224 record is schema v2 (`h3-b05-source-trust-root-record.v2`, version 2) and remains `PENDING_CANDIDATE_EVIDENCE`. Candidate identity is `NOT_OBSERVED` with null hash; current byte verification is `NOT_OBSERVED`; owner approval is false; all six authorities (candidate admission, production, deployment, redistribution, absent-byte download, protected media) are false. No SOURCE_TRUST PASS is asserted or inferable from this pending record.

A verification-local synthetic completed fixture is saved beside this report. It populates an observed candidate identity hash, owner identity/authority reference, UTC decision timestamp, exact purpose, and current closed-file-list, artifact, and semantic digests. All three current digests bind to the same synthetic candidate hash. This verifies positive representability by inspection of the schema's `EVIDENCE_COMPLETE` conditional and the constructed fixture. Historical evidence references/digests retain historical scope, separate from current candidate-verified digest scope.

Negative/refusal surface inspection: wildcard repository and revision values conflict with schema `const` values; missing current evidence conflicts with required current digest properties for completed state; historical-only digests conflict with `currentCandidateDigestEvidence`; publisher-authentication assertions conflict with the fixed digest interpretation, closed properties, and non-claim vocabulary; broader authority conflicts with `const: false` and closed authority properties; aggregate-admission bypass fields conflict with `additionalProperties: false`. Candidate mismatch is representable and distinguishable because the candidate identity hash and each digest's `candidate_identity_sha256` are explicit. **T4 must enforce equality of each current digest's candidate hash with the record's candidate identity hash across fields; JSON Schema v2 does not enforce that cross-field equality itself.**

The T4 plan interface is compatible with both the pending actual record and the synthetic completed record without a T2 schema change: T4 can consume either schema-valid shape and independently determine SOURCE_TRUST from the review/evidence fields. T4 remains responsible for cross-field hash equality and for not treating a structurally completed record as sufficient when equality fails.

## Validation and checks

- JSON parsing: both candidate schema and actual record parse successfully with `jq`.
- Full Draft 2020-12 validation: `NOT_RUN`; no installed validator was found (`jsonschema`, `fastjsonschema`, `jschon`, and Node `ajv` unavailable). No dependency was installed.
- `git diff --check` from T1 to candidate: passed.
- Exact cumulative path audit: passed (two paths listed above).
- Gitleaks scan of candidate implementation directory: passed, no leaks found.
- Synthetic positive fixture structural assertions: passed; this is not a substitute for full Draft 2020-12 execution.

## Review findings and problems

No product-scope or lineage discrepancy found. Limitation: full Draft 2020-12 validation could not be run because a validator is not installed. T4 cross-field candidate hash equality is an explicit integration obligation. No product repair was performed.

## Disposition

T2 V2 exact candidate verification passes for the stated structural, lineage, path, pending-record, and representability checks, subject to the validator limitation and T4 equality obligation. T2/T3 integration is unlocked contingent on T3 exact pass. No SOURCE_TRUST positive result is produced by this verification.

Repository workspace verifier ran and exited 1 with three pre-existing/environmental findings: current branch is not `main`; reference-pack source/map integrity check failed; prototype `.env.local` is absent or not ignored. Its source authorization check reported `unauthorized-count=0`. These findings do not modify or invalidate the exact candidate checks above; the verifier is retained as a failed broad repository check.
