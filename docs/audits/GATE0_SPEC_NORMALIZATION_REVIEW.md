# Gate-0 Specification Normalization Review

Task: GitHub issue #5, Centaurioun/video-intelligence-pipeline
Date: 2026-09-12
Model policy: all delegated reviewers were explicitly pinned to
gpt-5.6-luna, reasoning medium (Luna Medium).
Scope: documentation-only specification normalization and approval-readiness.

## Task envelope

- Requested outcome: make docs/implementation-spec-v1.1.md internally
  canonical and ready for explicit user approval.
- Observed gate: GATE0_SPEC_DRAFT — REVIEW REQUIRED; IMPLEMENTATION NOT APPROVED.
- Governing files: repository-local orchestrator skill, AGENTS.md, docs/INDEX.md,
  post-Astra refinement, architecture decision package/register, canonical
  contracts, Gate-0 experiment contract, current spec, and issue #5.
- Allowed mutations: the implementation spec and this normalization ledger.
  Reviewers were read-only. Pre-existing untracked user files were preserved.
- Non-goals: writing-plans, production code, real media, Gate-0 tests,
  cloud/provider calls, later gates, destructive cleanup, and force-push.
- Approval boundary: this review can establish readiness for explicit user
  approval; it does not approve implementation.
- NOT_OBSERVED: runtime schemas, fixtures, decoder behavior, model feasibility,
  egress enforcement, retention cleanup, rollback, invalidation, and repeatability.

## Independent review lanes

Six disjoint Luna Medium lanes reviewed the pre-edit state:

1. artifact inventory and persistence;
2. schema, identity, and foreign keys;
3. temporal/VFR/determinism and ranking;
4. experiment validity/status/metrics/repeatability;
5. security/policy/retention/rollback/egress; and
6. testability and implementation handoff.

All six independently found the prior draft not yet ready because the Cycle 1–6
appendix claimed closures that were not single-valued in the core artifact
inventory. No reviewer edited the canonical spec or spawned children.

## Normalization rulings

The integrated spec defines exactly 13 persisted files: the architecture
contract's 12 experiment-result files plus standalone
discovery_authorizations.jsonl, because discovery authorization is distinct
from revision-bound processing policy. config.json is a run-input/control file
outside the result inventory. Gate 0 persists no separate vector payload or
index-build file; descriptors, digests, and rebuild recipes are embedded in the
run manifest and referenced by ranking records.

Attempts and local invocations are embedded in run_manifest.json and the failure
ledger. Typed relations are embedded in source_manifest.json; assertion/evidence
envelopes and typed intervals are embedded by reference in claim-bearing
artifacts; representation/space lineage is embedded in run, sample, ranking,
and metrics records; and invalidation, rollback, tombstone, egress, and scan
records belong to the failure ledger. These are record types, interfaces, or
control records, not additional runtime files.

The core sections now own the accepted corrections: namespaced statuses and
blocked-prerequisite projection; frozen relation components and gold-access
boundary; exact rational 2-FPS/VFR rules; deterministic matching, ranking, and
repeatability projections; retry/target conservation; policy invalidation,
rollback, retention/tombstone, and deny-by-default egress semantics; and
fixture/schema/CLI/injectable-seam obligations.

## Six cumulative cycles

| Cycle | Builder/critic emphasis | Disposition and regression check |
|---|---|---|
| 1 | Authority, scope, accuracy, traceability | Folded evidence classes, typed subjects, discovery/policy boundary, and approval/non-goal limits into core sections; checked against Gate-0 contract. |
| 2 | Completeness, structure, schemas, ownership | Added the 13-file table, record ownership, IDs, joins, digest/lineage obligations, and control-file boundary; checked artifact count and FK references. |
| 3 | Verification/evidence, temporal/VFR/determinism | Added rational ticks, stream/time-base comparison, decoded presentation-order selection, malformed-PTS failures, bytewise tie rules, and replay projections; checked 2-FPS arithmetic and authority wording. |
| 4 | Architecture/integration, validity, estimands | Added frozen relation inventory, gold-access boundary, deterministic hit matching, fixed denominators, status precedence, and blocked projection; checked benchmark namespaces and Gate-0 scope. |
| 5 | Repository safety, policy, failure, rollback | Added effective-policy revalidation, dependency invalidation, rollback state machine, retention/tombstone privacy, retry conservation, and no-egress/redaction evidence; checked source immutability and no later-gate leakage. |
| 6 | Strategic refinement, testability, handoff minimalism | Added fixture catalog requirements, machine-readable schema obligations, CLI state/error matrix obligations, injected seams, and current-verifier boundary; checked that runtime claims remain NOT_OBSERVED. |

All six cycles were completed. No early PASS was used to terminate the process.
The existing historical Luna ledger and six review memos remain provenance
records; this file and the integrated spec are the current normalization record.

## Files changed by this task

- docs/implementation-spec-v1.1.md
- docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md

No production source, tests, external checkout, credential file,
repository-local skill, or pre-existing untracked user file was changed.

## Final red-team and verification record

The first fresh red-team found schema/digest/matching/retention gaps. Those were
accepted and closed in the normative annex. A second fresh Luna Medium red-team
then found four residual issues: canonical ownership for embedded records,
physical envelope serialization, the exact technical-to-semantic matching
function, and artifact availability/invalidation scope, plus an uppercase
fixture-ID contradiction. All five were accepted and closed in the final spec.
The required final checks are: authoritative report integrity; no production source;
no tracked external or credential material; local skill location preserved;
tracked normalization artifacts; artifact-count and status-projection searches;
no contradiction with the Gate-0 architecture contract; full workspace
verifier; and pushed-state verification after a safe non-force push.

## Verdict

GATE0_SPEC_READY_FOR_USER_APPROVAL
