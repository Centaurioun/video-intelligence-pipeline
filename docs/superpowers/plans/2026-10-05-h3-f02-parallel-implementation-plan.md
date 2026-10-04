# H3-F02 Parallel Implementation Plan

> **For future workers:** Use `dispatching-parallel-agents` under the repository lane protocol. Do not use stock `subagent-driven-development` as the executor.

**Goal:** Implement the authorized F02 synthetic workload, fault schedule, and recovery apparatus through three exclusive writer lanes after exact dependency heads and their APIs are frozen.

**Architecture:** Freeze shared value types, identity serialization, and the dependency adapter boundary before BUILD. W owns workload generation and identity hashing, F owns deterministic fault schedules and fault dispositions, and R owns recovery orchestration and its integration test. An aggregator assembles the three disjoint outputs without opportunistic rewrites, then focused suites run concurrently and one combined final regression runs once.

**Tech Stack:** Existing Python package under `src/gate2/`; pytest; canonical UTF-8 JSON and SHA-256; existing exact F01/C04/E05 candidate contracts and synthetic fakes/adapters only.

**Spec:** [H3-F02 Frozen Core](../../../.orchestration/remaining-work/prompts/H3-F02/core.md); [prebuild oracle audit](../../agent-runs/run-20261004-h3-f02-workload-recovery-prebuild-audit/audit.md); [fault matrix](../../agent-runs/run-20261004-h3-f02-workload-recovery-prebuild-audit/fault-matrix.json). Core SHA-256: `59079ef8cdab590c6c0aadb0e421688102fbf6a72b2cd5fa7e4d6c1ba87f8318`. Audit review commit: `58f78abd1a34cef32d22518d639f37dffe60d002`.

## Global Constraints

- Do not launch any BUILD lane until H3-F01, H3-C04, and H3-E05 each have exact compatible `BUILD_GREEN` heads and the launch overlay reconciles all consumed fingerprints; current C04/E05 are `PLANNED` and unsatisfied.
- This is a future implementation plan. It authorizes no implementation, product/test edit, dependency change, real-archive operation, provider/network/model activity, production output, infrastructure adoption, Gate promotion, or canonical-main integration now.
- W/F/R write only their named source/test pair. Shared API changes require reopening API freeze and marking affected in-flight lanes stale; no lane edits another lane's files.
- F02 consumes C04 journal and SQLite state plus E05 verifier/QC/receipt evidence. It does not create or revise product journal, index, receipt, provenance, or policy authority.
- Generated media/data stay in isolated temporary roots. Faults without deterministic injectors remain `NOT_YET_HARNESSED` or evidence-backed `UNREACHABLE`; neither can pass.
- Deterministic identity excludes wall-clock and resource measurements. Those are separate observed outputs.

## Review Focus

- Stale dependency, manifest, generation, space, config, schedule, attempt, or receipt identity blocks before an adapter side effect; tests assert zero action count.
- SQLite committed vector rows/bytes remain authoritative during tail reconciliation; harness checkpoints never repair or override them.
- Duplicate/replayed logical operations converge without duplicate canonical effects; the stable operation identity is preserved across distinct attempts.
- E05 evidence classes and eligibility remain separate: TechnicalQC is `MEASURED`; absent visual/audio evidence stays `NOT_OBSERVED`; production/export eligibility stays false.
- Archive opens, provider/network attempts, model downloads, non-synthetic model execution, infrastructure adoption, and provenance/policy mutation remain zero.

## Files and Ownership

| Lane | Exclusive source/test write paths | Owns | Reads immutable |
|---|---|---|---|
| W | `src/gate2/workload.py`; `tests/gate2/unit/test_workload.py` | Bounded fixture generation; workload config; canonical identity envelope and `workload_id`; attempt ID derivation | Frozen API, exact dependency bindings, F fault schedule type, C04/E05 adapters/contracts |
| F | `src/gate2/faults.py`; `tests/gate2/unit/test_faults.py` | Fault event/schedule schema and deterministic generation; injector taxonomy and fail-closed dispositions | Frozen API, W config fields, exact dependency contracts |
| R | `src/gate2/recovery.py`; `tests/gate2/integration/test_recovery_apparatus.py` | Recovery driver, attempt/checkpoint observations, pre/post state digests, adapter protocol, restart and convergence assertions | Frozen API, W bundle, F schedule, exact C04/E05 adapters/contracts |

The aggregator alone owns integration decisions and `.orchestration/remaining-work/runs/H3-F02/` orchestration receipts. The implementation lanes do not write shared orchestration records. No lane owns or edits the API-freeze document after BUILD starts.

## API Freeze Gate (must pass before W/F/R dispatch)

The root publishes one immutable API-freeze revision bound to the exact launch base SHA, F01/C04/E05 commit and tree identities, consumed-contract fingerprints, configuration schema version, and test entrypoints. The following value/API shapes are frozen together:

1. `FaultSchedule`: ordered tuple of `FaultEvent(sequence, case_id, point, disposition)` from F. Sequence values are unique nonnegative integers; ordering is explicit. Initial dispositions are `NOT_YET_HARNESSED`; a deterministic observed injector is required before any case can become `HARNESSED`.
2. `WorkloadConfig`: versioned bounded integer-only dimensions from the audit (`source_count` 1–4, `operations_per_source` 1–8, `synthetic_payload_bytes_per_operation` 0–4096, `repetitions` 1–3), plus a generator/config schema identity. No machine-derived defaults or floating-point identity fields.
3. `WorkloadIdentity`: `seed`; exact dependency commit heads for F01/C04/E05; complete frozen config; synthetic `manifest_digest`; exact `generation_id`; exact `space_id`; representation/tool config digest or explicit synthetic seam identity; and the canonical fault schedule. W validates and serializes this envelope. No placeholder, abbreviated, malformed, or duplicate dependency identity is admitted.
4. Canonical identity bytes are UTF-8 JSON with lexicographically sorted object keys, compact separators, no floating-point values, and a frozen identity-schema version. Include and validate the representation/tool config digest (SHA-256) or an explicitly typed synthetic seam identity. `workload_id = SHA256(canonical_identity_bytes)`. Generated fixture bytes and stable logical operation keys derive deterministically from that identity. Timing/resource measurements are excluded.
5. Each run has a positive integer `attempt_ordinal`; `attempt_id = SHA256(canonical_json({"attempt_identity_schema": <frozen version>, "workload_id": <digest>, "attempt_ordinal": <ordinal>}))`. Retries retain `workload_id` and receive distinct attempt IDs.
6. `RecoveryResult` records exact workload/dependency/attempt identities, fault outcomes, C04/SQLite observations, E05 receipt binding, pre/post state digests, and sentinel counts. R observes and drives narrow adapters; it never treats its own checkpoint as authoritative recovery state.
7. The frozen call boundary is: F builds a schedule from `(seed, config, generation_id, space_id)`; W builds a bundle from `(seed, dependency_heads, config, manifest_digest, generation_id, space_id, representation_or_tool_config_identity, fault_schedule)`; R runs a bundle with `(attempt_ordinal, exact adapters, exact receipt evidence)` and returns `RecoveryResult`. The launch overlay supplies the representation/tool identity from the exact dependency-bound candidate/config, or supplies an explicitly typed synthetic seam identity; W validates and binds it. Concrete adapter method names and receipt fields must map to the exact green C04/E05 candidates at launch; no speculative compatibility shim or assumed method name is permitted.

API freeze is accepted only when the signature/type ledger, identity serialization examples, dependency adapter mapping, immutable test commands, and changed-contract review all agree. If a dependency head or consumed contract changes after freeze, mark affected lanes `STALE_IN_FLIGHT`, stop integration, reconcile the delta, and freeze a new API revision before replacement work.

## Implementation Tasks

### Task 0: Dependency reconciliation and API freeze

**Files:** API-freeze revision and launch overlay under the F02 run record; no product/test files.

- [ ] Confirm exact `BUILD_GREEN` F01, C04, and E05 heads, trees, verification refs, and contract fingerprints. If any are unavailable or incompatible, stop with `BLOCKED`; do not dispatch BUILD.
- [ ] Map C04 journal/resume/idempotency/SQLite-tail interfaces and E05 verifier/TechnicalQC/receipt interfaces to exact candidate symbols and immutable test entrypoints.
- [ ] Freeze the shared types, signatures, identity serialization, config bounds, adapter mapping, launch base SHA, and test commands described above.
- [ ] Record that `test_recovery_apparatus.py` is an integration contract consumer; it does not invent C04/E05 APIs.

### Task 1: Dispatch W, F, and R concurrently

Dispatch all three writer lanes from the same exact frozen base SHA after Task 0 passes. Give each worker its single source/test path pair, read refs, frozen API revision, required focused command, and durable handoff fields. No lane may widen its write paths.

- [ ] **W:** implement deterministic bounded workload/config generation, canonical identity serialization/digest, and attempt identity. Prove same input bytes/digests and changed-identity separation in `test_workload.py`.
- [ ] **F:** implement deterministic ordered schedule construction and taxonomy enforcement. Prove sequence uniqueness, deterministic output, and that `NOT_YET_HARNESSED`/`UNREACHABLE` cannot pass in `test_faults.py`.
- [ ] **R:** implement candidate-bound recovery/restart observation using only frozen adapters. Cover stale bindings, pre-action and post-effect/pre-completion faults, SQLite tail authority, receipt identity, convergence/no duplicate effect, corrupt harness state, and no-side-effect sentinels in `test_recovery_apparatus.py`.
- [ ] Within each lane, use TDD for owned behavior. W and F may run their own focused tests during development. R may author its test while peers build but only runs it against the assembled real W/F/R candidate.
- [ ] Each lane returns exact base/head, changed paths, API/shared-surface deltas, focused test evidence, open Problems, and durable state path. A successful child report alone is not acceptance.

### Task 2: Aggregate immutable lane outputs

- [ ] Verify all three bases match the frozen base (or are proven disjoint under the stale-base protocol), each changed path is within its ownership, and no API/shared-surface delta invalidates the freeze.
- [ ] Integrate each owned file as submitted; do not opportunistically reformat, rename, refactor, alter test oracles, normalize identities, or rewrite sibling outputs during aggregation.
- [ ] If an output needs a change, return that lane's own paths to a bounded repair from the current aggregate head; record a new candidate generation. Cross-lane edits require a new API freeze and explicit ownership reassignment.
- [ ] Persist the aggregate candidate identity and lane handoffs under the F02 run record; bind the candidate to the frozen dependency heads and API revision.

### Task 3: Focused tests in parallel on the assembled candidate

After aggregation, launch exactly these three separate read-only pytest invocations concurrently against the same immutable aggregate candidate, with pytest's `tmp_path` rooted at distinct paths and cache disabled. Allocate one run root and pass a different, not-yet-existing `--basetemp` child to each process:

```bash
F02_FOCUSED_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/h3-f02-focused.XXXXXX")"
PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q -p no:cacheprovider --basetemp="$F02_FOCUSED_ROOT/workload" tests/gate2/unit/test_workload.py
PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q -p no:cacheprovider --basetemp="$F02_FOCUSED_ROOT/faults" tests/gate2/unit/test_faults.py
PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q -p no:cacheprovider --basetemp="$F02_FOCUSED_ROOT/recovery" tests/gate2/integration/test_recovery_apparatus.py
```

The root starts the three commands concurrently in separate processes and collects all three exit statuses. The W and F suites can also be run independently during their own TDD loop. The R integration suite is not a lane-local pass until real W/F outputs are assembled. Concurrent runs must use separate temporary directories and must not share mutable fixture output. Do not run multiple copies of the combined final regression.

### Task 4: One final regression and handoff

- [ ] Once all three focused invocations pass on the same aggregate head, run the F02 core combined three-file pytest command exactly once. In the same final verification window, run the exact C04 recovery and E05 verifier/receipt entrypoints frozen in Task 0, then `git diff --check` and the required repository verifier/secret audit before any authorized push.
- [ ] Record exact command, environment, candidate/dependency heads, exit status, test counts, sentinel totals, and any `NOT_OBSERVED` results. A missing injector remains a non-pass coverage gap.
- [ ] Queue one feature-level review on the asynchronous VERIFY frontier for the exact candidate generation; this review does not block unrelated BUILD. Do not integrate to canonical `main`.
- [ ] Emit the F02 compact receipt with `STATUS`, `BASE_SHA`, `HEAD_SHA`, `CHANGED_PATHS`, `FOCUSED_TESTS`, `CANDIDATE_GENERATION`, `CONTRACT_DELTAS`, `PROBLEMS`, `DURABLE_HANDOFF`, `UNLOCKS`, and `PUSH_STATUS`.

## Completion Conditions

F02 is ready for downstream use only after all hard dependencies were green at launch, the API freeze remains current, all three lane outputs are accepted without opportunistic rewrites, the parallel focused invocations pass, the one combined regression and exact dependency regressions pass, sentinels remain satisfied, and the exact candidate/review handoff is durable. This plan does not itself satisfy or launch F02 BUILD.
