# Issue #8 Envelope Cardinality / FK Review

## Identity

- run_id: `run-20260912-issue8-dispatch-repair`
- lane_id: `envelope-cardinality`
- repository_root: `/Users/yusuf/Repos/video-intelligence-pipeline-envelope-cardinality`
- branch: `agent/run-20260912-issue8-dispatch-repair/envelope-cardinality`
- base_sha: `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: this memo only
- model: `gpt-5.6-luna`
- reasoning: `medium`
- preflight: PASS; `HEAD`, `origin/main`, and merge-base all equal the expected base SHA; worktree clean before memo creation.

## Read scope and question

Reviewed `docs/INDEX.md`, `docs/implementation-spec-v1.1.md`,
`docs/implementation-spec-v1.1.1-erratum.md`,
`docs/plans/2026-09-12-gate0-implementation.md`,
`docs/architecture/CANONICAL_CONTRACTS.md`,
`docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`, and the relevant
architecture/audit handoff files. The question was whether multi-revision
discovery has one coherent decision/envelope cardinality and scalar FK
semantics across the normative erratum, implementation plan, canonical
contracts, and normalization audit.

## Findings

### F1 — BLOCKER: plan alias-to-schema contract still contradicts the v1.1.1 erratum

`docs/plans/2026-09-12-gate0-implementation.md:301-312` correctly states that
`DiscoveryAuthorizationRecord` has only a scalar `policy_decision_id`, that
the policy decision is serialized only in the sole `policy_decisions.jsonl`
owner, and that one T02 attempt creates exactly one discovery decision whose
complete ordered revision scope covers the source manifest. The same plan
also repeats the scalar-ID requirement for both discovery artifact envelopes
and all authorization rows at `:348-361`, and the T02 card repeats the
single-decision/multi-revision rule at `:724-731`.

However, the plan's supposedly closed alias-to-schema table at
`docs/plans/2026-09-12-gate0-implementation.md:436-441` says:
`DiscoveryAuthorizationRecord` maps to `discovery_authorization` with
"required `policy_decision_id` and embedded `discovery_policy_decision`
fields owned by `schemas/gate0/discovery_authorizations.json`." This is a
direct contradiction, not merely an implementation detail: the erratum
explicitly requires the authorization row to contain only the scalar
`policy_decision_id` reference and forbids embedding, copying, or
reserializing a second `PolicyDecision` (`docs/implementation-spec-v1.1.1-erratum.md:15-30`).
It also violates the erratum's one-decision-to-many-records invariant for a
multi-revision T02 attempt (`:32-43`) and would make the discovery schema a
second owner of the decision record, contrary to the sole-owner rule.

**Disposition:** `NEEDS_WORK` until the plan alias table is corrected to name
only the scalar FK and the policy-decision schema as the sole decision owner.
The correction should retain the existing plan language that the two
discovery envelopes and every authorization row carry the same scalar ID,
and should explicitly preserve the pre-publication cross-file FK, exact
ordered scope, purpose, allowed-artifact, expiry/revocation, and duplicate
checks.

### F2 — No independent contradiction found in canonical contracts or audit

`docs/architecture/CANONICAL_CONTRACTS.md:118-140` establishes policy
decision identity, revision/occurrence context, purpose, and deny-by-default
dispatch, while preserving discovery authorization as a distinct boundary.
It does not define a competing per-row or set-valued discovery decision
shape. `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md:43-57,70-75`
recognizes the separate discovery authorization artifact and one-owner/FK
normalization, but does not override or contradict the erratum's more
specific cardinality rule. The erratum therefore remains the governing
source for this issue; the plan's stale alias sentence is the actionable
cross-document defect.

## Checks run

- `git status --short --branch`
- `git rev-parse HEAD`
- `git rev-parse --verify origin/main`
- `git merge-base HEAD 13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- targeted `rg` searches for discovery, revision scope, cardinality, FK, and embedded-decision language
- targeted `sed` reads around the normative erratum, plan interface/alias/T02 sections, canonical policy section, and normalization audit

## Verdict

`NEEDS_WORK` — one blocking plan contradiction remains at the alias-to-schema
mapping. No production files, tests, fixtures, schemas, or external sources
were changed.

