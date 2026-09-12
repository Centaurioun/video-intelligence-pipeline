# Issue #7 Gate-0 third fresh final red-team review

## Lane identity and mandatory preflight

```text
repository_root=/Users/yusuf/.codex/worktrees/d2e6/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/d2e6/video-intelligence-pipeline
branch=detached-state (HEAD)
base_sha=ffc0553f433638080ed790580e05fded2041396d
head_sha=ffc0553f433638080ed790580e05fded2041396d
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260912-gate0-execution-review/lanes/final-red-team-3.md
```

The exact assigned base and observed HEAD match. The lane is detached and
isolated from the canonical `/Users/yusuf/Repos/video-intelligence-pipeline`
worktree, and it was clean before this memo. No canonical plan, production
source, test, fixture, schema, media, model, provider, or network state was
changed.

## Authority and evidence boundary

Read: `AGENTS.md`, `docs/INDEX.md`, the Issue #7 execution-review audit,
`docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`,
`docs/architecture/SUBAGENT_LANE_PROTOCOL.md`,
`docs/implementation-spec-v1.1.md`,
`docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`, the current plan,
`docs/agent-runs/run-20260912-gate0-execution-review/ledger.md`, all six
integrated review memos, and both prior fresh red-team memos. Also read the
current `writing-plans` skill, repository `implementation-planning` skill, and
orchestrator guidance named by the delegation.

This is a static planning review. Runtime Python availability, bwrap behavior,
mount enforcement, decoder/FFmpeg behavior, model feasibility, performance,
thermal/resource limits, real-archive state, and future test results remain
`NOT_OBSERVED`.

## Compatibility questions and verdict

1. **Can two competent agents still produce materially incompatible Gate-0
   systems? Yes, in the residual findings below.** The plan now chooses one
   runtime path, mount list, argv, and policy-golden path, but its runtime
   acceptance rule and several typed shapes remain open to implementation-level
   invention.
2. **Can any task execute while inventing an interface, oracle, command, or
   architecture decision? Yes.** T04 can still invent what “mismatched” means
   for the recorded runtime/bwrap identities, and T02/T04/T06/T09/T10 can still
   fill in generic or cross-referenced boundary shapes not enumerated in the
   shared table.

Overall verdict: `GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK`.

This is bounded documentation hardening. It does not reopen the architecture
and does not authorize implementation or runtime execution.

## Findings

### FRT3-01 — P1: bwrap/runtime attestation records identities but does not define the acceptance rule

The normalized launcher now specifies `/usr/bin/bwrap`,
`/usr/bin/python3.11`, the `/usr`, `/lib`, `/lib64`, and loader-cache mounts,
the writable output mount, `--clearenv`, the exact child command, and exit 20
for unavailable/mismatched prerequisites. This closes the original missing
runtime/mount/argv problem at the command-description level.

However, the contract only says to record a bwrap version bytes digest,
interpreter SHA-256, Python version, argv digest, mount-policy digest, and
attestation, then to fail if an item is “unavailable/mismatched.” It does not
define the expected-value source or comparison rule for any of those fields.
In particular, there is no pinned bwrap version/digest, interpreter digest,
attestation schema, or statement that the expected values come from the
checked-in config/lock versus being self-consistent values measured at launch.
Two workers can therefore implement “mismatch” as (a) comparison with a
hard-coded local allowlist, (b) comparison with config values, or (c) only
self-consistency between the manifest and the observed command, while all
claiming to satisfy T04. The T04 test likewise asserts the command and mount
list but not the exact expected attestation/acceptance oracle.

Required bounded disposition: define the attestation record fields and
canonical serialization, identify the authoritative expected-value source for
each digest/version, and specify the exact fail-closed comparison cases. If
host identity is intentionally runtime-discovered rather than pinned, say so
explicitly and define “mismatch” as a reproducibility/intra-run comparison
failure; do not leave it as an undefined prerequisite adjective. Add those
cases to the T04 golden/oracle while preserving exit 20 and no fallback.

### FRT3-02 — P1: the shared typed-boundary closure still contains generic or prose-defined shapes

The plan materially improves the boundary table and adds a symbol-closure
requirement. It nevertheless defines several cross-task values by reference or
description rather than an exact field/type/requiredness contract:

- `InventoryPayload` is only “the typed collection of source revision records
  and discovery decisions.”
- `ReplayProjection` is an “ordered tuple” of several categories, without
  tuple member names/types or serialization and omission rules.
- `ArtifactEnvelope` and `RepresentationRecord` defer to Sections 9.1/9.2,
  while `StageResult[Payload]` retains an unconstrained generic `Payload`.
- `ConfigDigest.config` is `Mapping[str, object]`, so the policy/config
  structure that controls retention and runtime identity is not closed by the
  boundary table.
- `PolicyDecision` is listed with one shape and then expanded in a later
  paragraph; its list/enum/nullability types are not fully stated in the
  shared interface itself.

The task cards use these values across T02, T04, T06, T09, and T10. A static
symbol-presence check would pass while two implementers choose different
payload members, omission rules, or representations of replay identity. A
worker would still be forced to invent an interface or oracle, despite the
plan’s claim that the boundary set is exact.

Required bounded disposition: either enumerate every field, type, enum, and
required/optional rule for each cross-task shape in one authoritative table,
including the concrete `InventoryPayload`, `ReplayProjection`, config-policy,
and `StageResult` payload variants, or remove the Python-shape claims and make
the 13 artifact schemas plus named record IDs the sole cross-task contract.
Make the closure check validate field-level shape and generic instantiations,
not only symbol names.

### FRT3-03 — P3: the single policy-golden ownership/path is closed, with one test-contract clarification

The FRT2 policy-golden remediation is effective at the path/ownership level:
the exact fixture map contains
`tests/gate0/fixtures/golden/policy.json`; T04 names that path as a test-only
golden; T09 names the same path as a T04-owned input; and the plan explicitly
states that it is not a runtime control path or persisted artifact. The sole
runtime control remains `config/gate0/default.json`, and the 13-entry schema
registry/result set does not include `policy.json`.

One small hardening is still advisable: T11’s catalog/path assertion should
explicitly reject `policy.json` under a run output root and reject a second
policy control file, rather than relying only on the general 13-artifact and
prohibited-artifact checks. This is a P3 test-contract clarification, not a
remaining ownership ambiguity.

## Positive controls confirmed

- Section 8 plus its matrix is now stated as the sole executable handoff;
  Section 3 is background rather than a competing task surface.
- The seven-entry fixture catalog and six-entry v1.1 minimum are explicitly
  distinguished and asserted.
- T08 metric IDs, populations, formulas, denominator handling, absent-query
  status, and decision precedence are materially specified.
- Equal-PTS ordering, target-slot pooling, fresh-process replay, vector digest
  ownership, 13 result artifacts, source preservation, provider neutrality,
  no-egress/no-later-gate scope, and `NOT_OBSERVED` runtime labeling remain
  intact.
- T04 now has a concrete host runtime and mount policy; the remaining issue is
  acceptance/attestation semantics, not a request for a different architecture.

## Checks performed

- Repository/worktree/base preflight: PASS; exact SHA matched.
- Read-only review of the current plan, spec, audit, ledger, six integrated
  memos, both prior red-team memos, and required skills/guidance: PASS.
- Targeted search for policy golden references, schema/fixture map, task-card
  symbols, bwrap/runtime/mount/attestation terms: PASS.
- No implementation, test, fixture, schema, media, model, provider, or network
  execution was performed.

## NOT_OBSERVED and blockers

- Actual bwrap availability, `/usr/bin/python3.11` availability/version,
  dynamic-loader behavior, mount enforcement, child DNS/proxy behavior, and
  future test/verifier outcomes are `NOT_OBSERVED`.
- The current remote canonical synchronization/push receipt is not asserted
  from this child lane; the main-agent end-of-turn protocol remains the
  authority.
- FRT3-01 and FRT3-02 are P1 documentation blockers to a final READY verdict.
  FRT3-03 is a P3 strengthening recommendation.

## Compact handoff envelope

```text
STATUS: COMPLETE
RUN/LANE: run-20260912-gate0-execution-review/final-red-team-3
BRANCH: detached-state
BASE_SHA: ffc0553f433638080ed790580e05fded2041396d
HEAD_SHA: ffc0553f433638080ed790580e05fded2041396d (before memo commit)
MEMO: docs/agent-runs/run-20260912-gate0-execution-review/lanes/final-red-team-3.md
CHANGED_PATHS: memo only
VERDICT: GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK
FINDINGS: FRT3-01 P1; FRT3-02 P1; FRT3-03 P3
BLOCKERS: attestation acceptance rule; field-level typed-boundary closure
RUNTIME_EVIDENCE: NOT_OBSERVED
DETAILS_PERSISTED: YES
```
