# Gate 1 Synthetic Benchmark Scaffolding v2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the owner-approved Gate-1 B′ synthetic protocol machinery, earning `M2_SCAFFOLDED` and then `M3_SYNTHETIC_READY` only when the exact frozen acceptance matrices are evidenced, without any real Gate-1 benchmark execution.

**Architecture:** Build one minimal same-operation `embedding` synthetic path. Capability descriptors project canonical `space_id`; per-input embedding payloads carry canonical `representation_id`; every operation result is wrapped by a separate common `BenchmarkEnvelope`; exact arm-local cosine ranking occurs before judgments become available; evaluation/reporting is deterministic and rebuildable; an exact ten-file artifact closure and fail-closed verifier enforce the protocol. No universal Analyzer payload, cross-operation service abstraction, ANN/vector service, provider adapter, model loader, or real-media path is built.

**Tech Stack:** Python standard library; `pytest==8.3.3`; canonical UTF-8 JSON/JSONL; SHA-256; exact in-memory cosine scoring; no external runtime/provider/model/vector dependency.

**Spec:** `docs/superpowers/specs/2026-09-13-gate1-representation-capability-benchmark-design.md` at exact owner-approved commit `d39fad8412b904d7d79cad8e15688bd4b348991f`.

**Supersedes:**
- `docs/superpowers/plans/2026-09-13-gate1-synthetic-m2-m3-scaffolding.md@3361e4f9c350f8a6ab3f4c15466cd820ac0e64f3`
- `docs/superpowers/plans/2026-09-13-gate1-synthetic-benchmark-scaffolding.md@e3243f43ce1d50d307d0fe9009f02da0c34a3149`

Those drafts remain preserved planning/self-review history. **This v2 file is the sole executable implementation plan.**

## Global Constraints

- Approved spec SHA is immutable for this plan: `d39fad8412b904d7d79cad8e15688bd4b348991f`.
- Planning-time canonical authority: `origin/main@b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`.
- Planning base on Gate-1 controller branch: `d39fad8412b904d7d79cad8e15688bd4b348991f`.
- Canonical contract binding is immutable unless separate portfolio approval occurs: blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.
- Before execution, fetch non-destructively and perform stale-base detection. If `origin/main` advanced, re-read current shared authority. Continue only when the approved spec remains applicable and the canonical-contract blob remains exactly `c0b665d7…`; otherwise stop for architecture review. Record the exact execution-time canonical SHA in run/receipt provenance.
- Plan approval does not itself authorize execution; a separate owner execution approval is required.
- Current maturity remains `M1_CONTRACTED` until implementation evidence earns M2/M3.
- `PROVIDER_CLOUD_EXECUTION = NOT_AUTHORIZED`.
- `CORPUS_AUTHORITY = NOT_ASSIGNED`; both real label reviewers remain `NOT_ASSIGNED`.
- Synthetic mode may run without Gate-0 terminal evidence. Real mode fails closed without a future exact validity-bearing Gate-0 terminal receipt SHA. `865c55c30147eb5320a80b70344f6201f98332f8` is never acceptable as that terminal receipt.
- No provider/cloud call, credential, network egress, model download/change, protected/archive media, real benchmark, winner selection, Gate promotion, persistent vector service, scheduler/queue, Drive/proxy infrastructure, edit/render/QC work, shared-contract mutation, or canonical-main integration.
- Initial operation class is exactly `embedding`. Observation/transcription/rerank/provider/cross-operation adapters are not built.
- Exact/local scoring only; ANN remains parked.
- Every behavior task uses RED → GREEN → REFACTOR, scoped commit, independent parent verification.
- Writer children require exclusive paths or isolated temporary worktrees; parent/controller integrates. No make-work parallelism.
- Portfolio limits remain binding; this plan consumes zero heavy-execution leases.

---

## 1. Exact implementation surface

### 1.1 Files

Create:

```text
requirements/gate1.lock
src/gate1/__init__.py
src/gate1/canonical_json.py
src/gate1/contracts/__init__.py
src/gate1/contracts/types.py
src/gate1/contracts/validator.py
src/gate1/adapters/__init__.py
src/gate1/adapters/embedding.py
src/gate1/ranking.py
src/gate1/evaluation.py
src/gate1/artifacts.py
src/gate1/verify.py
src/gate1/synthetic.py
scripts/verify-gate1.py
schemas/gate1/registry.json
schemas/gate1/comparison_contract.json
schemas/gate1/capability_descriptor.json
schemas/gate1/policy_decision.json
schemas/gate1/run_manifest.json
schemas/gate1/embedding_result.json
schemas/gate1/ranked_candidate.json
schemas/gate1/judgment.json
schemas/gate1/failure_ledger.json
schemas/gate1/benchmark_report.json
schemas/gate1/synthetic_receipt.json
tests/gate1/unit/test_canonical_json.py
tests/gate1/unit/test_schemas.py
tests/gate1/unit/test_contract_validator.py
tests/gate1/unit/test_embedding_ranking.py
tests/gate1/unit/test_evaluation_reporting.py
tests/gate1/unit/test_artifact_verifier.py
tests/gate1/integration/test_valid_synthetic_cases.py
tests/gate1/integration/test_invalid_synthetic_cases.py
tests/gate1/integration/test_determinism_rebuildability.py
tests/gate1/integration/test_end_to_end_synthetic.py
tests/gate1/fixtures/README.md
tests/gate1/fixtures/positive/input/{comparison_contract.json,capability_descriptors.jsonl,policy_decisions.jsonl,run_manifest.json,vectors.json,judgments.jsonl}
tests/gate1/fixtures/positive/expected/{comparison_contract.json,capability_descriptors.jsonl,policy_decisions.jsonl,run_manifest.json,embedding_results.jsonl,ranked_candidates.jsonl,judgments.jsonl,failure_ledger.json,benchmark_report.json,synthetic_receipt.json}
```

Create only after successful whole-state certification:

```text
docs/gates/gate1/synthetic-readiness-receipt.md
```

Modify only after successful whole-state certification:

```text
docs/gates/gate1/COORDINATOR_STATE.md
```

Never modify canonical shared contracts or global handoff files in this plan.

### 1.2 Exact persisted run closure

A valid active synthetic run root contains exactly ten files:

```text
comparison_contract.json
capability_descriptors.jsonl
policy_decisions.jsonl
run_manifest.json
embedding_results.jsonl
ranked_candidates.jsonl
judgments.jsonl
failure_ledger.json
benchmark_report.json
synthetic_receipt.json
```

### 1.3 Input/oracle firewall

Implementation reads only `fixtures/positive/input/`. Expected rankings/reports live under `expected/` and are consumed only by tests after execution. Judgment input is physically present in `input/`, but `run_synthetic_fixture` must not open it until all embedding/ranking work has completed.

---

## 2. Frozen public runtime types

Task 2 implements these exact public dataclasses.

```python
from dataclasses import dataclass
from typing import Any, Mapping

BENCHMARK_STATUSES = frozenset({"PLANNED", "VALID", "INVALID_PROTOCOL", "PASS", "FAIL", "NOT_RUN"})

@dataclass(frozen=True)
class ComparisonContract:
    comparison_id: str
    execution_mode: str
    question: str
    estimand: str
    changed_axis: str
    pinned_controls: Mapping[str, Any]
    arm_ids: tuple[str, str]
    operation: str
    primary_metric: Mapping[str, Any]
    decision_rule: Mapping[str, Any]
    validity_rules: Mapping[str, Any]
    dependency_refs: Mapping[str, Any]
    policy_eligibility: Mapping[str, str]
    tie_rule: str
    retry_policy: str
    resource_budget: Mapping[str, Any]
    owner_approval_ref: str

@dataclass(frozen=True)
class CapabilityDescriptor:
    record_id: str
    arm_id: str
    capability_revision: str
    provider_family: str
    operation: str
    input_mode: str
    requested_model: str
    resolved_backend: str
    runtime_revision: str
    config_digest: str
    space_id: str
    policy_decision_id: str
    window_profile_digest: str
    metric: str
    normalization: str

@dataclass(frozen=True)
class PolicyDecision:
    record_id: str
    policy_decision_id: str
    decision: str
    processing_boundary: str

@dataclass(frozen=True)
class BenchmarkEnvelope:
    record_id: str
    comparison_id: str
    run_id: str
    attempt_id: str
    arm_id: str
    input_refs: tuple[str, ...]
    consumed_coverage: Mapping[str, int]
    raw_response_artifact_ref: str | None
    absence_reason: str | None
    requested_model: str
    resolved_backend: str
    config_digest: str
    policy_decision_id: str
    provider_status: str
    per_item_errors: tuple[str, ...]
    wall_time_ms: float | None

@dataclass(frozen=True)
class EmbeddingPayload:
    space_id: str
    representation_id: str
    query_id: str | None
    candidate_id: str | None
    kind: str
    vector: tuple[float, ...] | None
    failure_reason: str | None

@dataclass(frozen=True)
class EmbeddingRecord:
    envelope: BenchmarkEnvelope
    payload: EmbeddingPayload

@dataclass(frozen=True)
class RankedCandidate:
    record_id: str
    arm_id: str
    query_id: str
    candidate_id: str
    representation_id: str
    space_id: str
    score: float | None
    rank: int | None
    tie_key: tuple[Any, ...] | None
    coverage_status: str

@dataclass(frozen=True)
class Judgment:
    record_id: str
    query_id: str
    candidate_id: str
    relevant: bool
    reviewer_id: str
    synthetic: bool
    evidence_class: str

@dataclass(frozen=True)
class BenchmarkReport:
    comparison_id: str
    validity: str
    benchmark_status: str
    primary_metric_id: str
    primary_value: float | None
    arm_values: Mapping[str, float]
    coverage: Mapping[str, int]
    failure_class: str | None
    conclusion: str
```

Boundary decisions:

- `CapabilityDescriptor` owns the arm's canonical `space_id` projection but **not** per-input `representation_id`.
- `EmbeddingPayload.representation_id` is the canonical per-input representation identity.
- `BenchmarkEnvelope` is structurally separate from `EmbeddingPayload`; there is no universal operation payload.
- Synthetic envelopes use `raw_response_artifact_ref=None`, `absence_reason="SYNTHETIC_INLINE_VECTOR"`, `resolved_backend="NOT_OBSERVED"`, `wall_time_ms=None`; no runtime/provider evidence is fabricated.

---

## 3. Frozen run-manifest/test-control surface

`run_manifest.json` requires:

```json
{
  "schema_version": "gate1.run.v1",
  "run_id": "syn-<deterministic digest prefix>",
  "comparison_id": "cmp-synthetic-001",
  "execution_mode": "SYNTHETIC",
  "spec_sha": "d39fad8412b904d7d79cad8e15688bd4b348991f",
  "execution_authority_sha": "<resolved at execution preflight>",
  "canonical_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
  "source_partitions": {"development": ["syn-src-dev"], "evaluation": ["syn-src-eval"]},
  "ranking_input_artifacts": ["comparison_contract.json", "capability_descriptors.jsonl", "embedding_results.jsonl"],
  "contract_digest": "<sha256>",
  "descriptor_digest": "<sha256>",
  "policy_digest": "<sha256>",
  "frozen_protocol_digest": "<sha256>",
  "synthetic_fault": "NONE",
  "status": "PLANNED"
}
```

`synthetic_fault` enum is exactly `NONE | RESOURCE_OPERABILITY`; it is a test-only synthetic fault-injection control. Real mode rejects any value other than `NONE`.

Rules:

- development/evaluation source sets are disjoint;
- `judgments.jsonl` is forbidden in `ranking_input_artifacts`;
- `frozen_protocol_digest` covers canonical comparison contract, ordered descriptors, ordered policies, source partitions, ranking-input list, tie/retry/resource controls, and `synthetic_fault`;
- `run_id = "syn-" + frozen_protocol_digest[:16]`; no clock/path/random contribution;
- execution authority SHA is provenance, not part of scientific identity; legitimate canonical-main advancement therefore does not change the frozen synthetic scientific result.

---

## 4. Frozen positive synthetic comparison

Question: `Does synthetic embedding arm-b improve query-macro Hit@1 over synthetic embedding arm-a?`

```text
estimand = query_macro_hit_at_k_delta
k = 1
changed_axis = space_id
operation = embedding
arms = arm-a, arm-b
queries = q1, q2
candidates = c1, c2
min_delta = 0.5
require_complete_coverage = true
```

Judgments:

```text
q1 -> c1 relevant
q2 -> c2 relevant
```

Vectors:

```python
VECTORS = {
    ("arm-a", "q1"): (1.0, 0.0),
    ("arm-a", "q2"): (1.0, 0.0),
    ("arm-a", "c1"): (1.0, 0.0),
    ("arm-a", "c2"): (0.0, 1.0),
    ("arm-b", "q1"): (1.0, 0.0),
    ("arm-b", "q2"): (0.0, 1.0),
    ("arm-b", "c1"): (1.0, 0.0),
    ("arm-b", "c2"): (0.0, 1.0),
}
```

Arm A Hit@1=`0.5`; Arm B Hit@1=`1.0`; delta=`+0.5`; positive fixture status=`PASS` when protocol validity is `VALID`.

This metric/threshold is synthetic-fixture-specific and creates no real Gate-1 default.

---

## 5. Execution preflight before Task 1

No repository content change.

- [ ] Invoke `superpowers:using-git-worktrees` if isolated writer work is needed.
- [ ] Fetch non-destructively; record current `origin/main`, controller head, approved spec blob/commit, canonical-contract blob.
- [ ] Confirm no simultaneous Codex/Harness writer on Gate 1.
- [ ] If `origin/main` changed, re-read `AGENTS.md`, current project handoff/orchestration/protocol, Harness profile/resource policy. Continue only if current authority does not invalidate the approved spec and canonical-contract blob remains `c0b665d7…`; otherwise stop `GOAL_NEEDS_ARCHITECTURE_REVIEW`.
- [ ] Record exact execution-authority SHA for later `run_manifest`/receipt provenance.
- [ ] Confirm no real benchmark/provider/model/media authority has appeared implicitly; absence of such authority is not a blocker for synthetic tasks.

---

### Task 1: Deterministic serialization and closed machine-readable schemas

**Files:** `requirements/gate1.lock`, `src/gate1/__init__.py`, `src/gate1/canonical_json.py`, all `schemas/gate1/*`, `tests/gate1/unit/test_canonical_json.py`, `tests/gate1/unit/test_schemas.py`.

- [ ] **RED:** canonical bytes test asserts sorted UTF-8 object bytes; non-finite floats rejected; JSONL requires sorted unique `record_id`; SHA digest is 64 lowercase hex.
- [ ] Run focused test and observe missing-module RED.
- [ ] Implement standard-library `canonical_bytes`, `canonical_jsonl`, `sha256_digest`, adapting Gate-0's proven idiom without importing Gate-0 runtime modules.
- [ ] **RED:** schema test asserts exact ten artifact owners; every schema exists, has `required`, and every object schema is closed (`additionalProperties:false`).
- [ ] Assert `embedding_result.json` requires exactly separate top-level `envelope` and `payload` objects; common envelope includes the Section-2 `BenchmarkEnvelope` fields; payload includes only embedding-specific fields.
- [ ] Assert capability descriptor requires `space_id` but does not define a rival compatibility field or arm-level `representation_id`.
- [ ] Assert embedding payload requires canonical `representation_id`.
- [ ] Assert report benchmark-status enum is exactly canonical and excludes winner/promotion vocabulary.
- [ ] Create `requirements/gate1.lock` containing only explanatory comment + `pytest==8.3.3`.
- [ ] Run both Task-1 tests; expect GREEN.
- [ ] Commit `feat(gate1): add synthetic contract schemas`.

---

### Task 2: Typed records and fail-closed preregistration/comparison validator

**Files:** `src/gate1/contracts/{__init__.py,types.py,validator.py}`, `tests/gate1/unit/test_contract_validator.py`.

**Public interface:** exact Section-2 dataclasses; `ContractError`; `validate_comparison(contract, descriptors, policies, run_manifest) -> None`.

Write RED tests first for each boundary:

- [ ] synthetic null Gate-0 terminal SHA is valid;
- [ ] real null Gate-0 terminal SHA is invalid;
- [ ] real continuation-base SHA `865c55c…` is invalid;
- [ ] canonical-contract blob mismatch is invalid;
- [ ] exactly two unique declared arm descriptors required;
- [ ] declared changed axis `space_id` must actually differ;
- [ ] any pinned control mismatch is invalid;
- [ ] source partition overlap is invalid;
- [ ] `judgments.jsonl` in ranking inputs is invalid;
- [ ] policy status `DENY`, `EXPIRED`, or `REVOKED` invalidates arm eligibility;
- [ ] synthetic descriptor `resolved_backend != NOT_OBSERVED` is invalid;
- [ ] real mode with `synthetic_fault != NONE` is invalid.

Run tests and observe RED, then implement validator in this order:

```text
shape
-> authority/blob binding
-> synthetic/real dependency
-> arm cardinality
-> operation + changed axis
-> pinned controls
-> source-disjointness
-> label firewall
-> policy eligibility
-> synthetic evidence boundary
```

Re-run GREEN; commit `feat(gate1): validate synthetic comparison contracts`.

---

### Task 3: Fake embedding operation seam and exact arm-local ranking

**Files:** `src/gate1/adapters/{__init__.py,embedding.py}`, `src/gate1/ranking.py`, `tests/gate1/unit/test_embedding_ranking.py`.

**Interfaces:**

```python
FakeEmbeddingAdapter.embed(arm_id: str, space_id: str, kind: str, key: str, *, envelope: BenchmarkEnvelope) -> EmbeddingRecord
rank_arm(query: EmbeddingRecord, candidates: tuple[EmbeddingRecord, ...]) -> tuple[RankedCandidate, ...]
```

RED tests:

- [ ] fake adapter `provider_calls == 0` always;
- [ ] missing fake vector returns operation payload failure; no fallback;
- [ ] envelope and embedding payload remain distinct and retain the same arm/run/comparison identity;
- [ ] synthetic envelope backend remains `NOT_OBSERVED`, raw response ref null, absence reason `SYNTHETIC_INLINE_VECTOR`;
- [ ] ranker rejects arm mismatch;
- [ ] ranker rejects space mismatch within an arm;
- [ ] ranker rejects empty/zero/non-finite/non-normalized vectors;
- [ ] exact cosine ties use `(-score, candidate_id.encode("utf-8"))` total order;
- [ ] failed records have no primary rank but remain coverage rows;
- [ ] `rank_arm` signature contains no gold/judgment/label argument.

Implementation rules:

- `representation_id = "rep-<arm_id>-<kind>-<key>"` deterministically;
- no network/provider/model/vector-service imports;
- each arm may have a different canonical `space_id`; vectors are never cross-scored between arm spaces;
- only per-query outcome metrics compare arms later.

Run GREEN + prohibited-import static scan; commit `feat(gate1): add synthetic embedding ranking`.

---

### Task 4: Post-ranking evaluation and status/failure precedence

**Files:** `src/gate1/evaluation.py`, `tests/gate1/unit/test_evaluation_reporting.py`.

**Interface:**

```python
evaluate_comparison(
    contract: ComparisonContract,
    rankings_by_arm: Mapping[str, tuple[RankedCandidate, ...]],
    judgments: tuple[Judgment, ...],
    failures: tuple[Mapping[str, Any], ...],
    *,
    protocol_validity: str = "VALID",
    synthetic_fault: str = "NONE",
) -> BenchmarkReport
```

The evaluator never calls/imports adapter/ranker. Judgment data arrives after ranking.

RED tests:

- [ ] positive fixture Arm A=0.5, Arm B=1.0, delta=0.5, status PASS;
- [ ] tie delta=0.0 gives FAIL + exact no-advantage conclusion;
- [ ] partial coverage retained; complete-coverage rule makes FAIL without invalidating protocol;
- [ ] quality failure stays VALID/FAIL;
- [ ] `synthetic_fault=RESOURCE_OPERABILITY` stays VALID/FAIL with failure class;
- [ ] invalid protocol absorbs outcome: INVALID_PROTOCOL and no outcome claim;
- [ ] benchmark-status cannot contain winner/promotion vocabulary.

Implement query-macro Hit@k and precedence:

```text
invalid protocol -> INVALID_PROTOCOL
else RESOURCE_OPERABILITY -> FAIL
else required coverage incomplete -> FAIL
else delta >= frozen threshold -> PASS
else -> FAIL
```

Run GREEN; commit `feat(gate1): add synthetic comparison evaluation`.

---

### Task 5: Exact artifact graph, frozen protocol digest, verifier CLI (M2 checkpoint)

**Files:** `src/gate1/artifacts.py`, `src/gate1/verify.py`, `scripts/verify-gate1.py`, `tests/gate1/unit/test_artifact_verifier.py`.

**Interfaces:**

```python
ARTIFACT_FILENAMES: tuple[str, ...]
load_artifact_root(path: Path) -> dict[str, object]
verify_artifact_set(candidate: Mapping[str, object], *, mode: str) -> None
verify_path(path: Path, *, mode: str = "SYNTHETIC") -> None
```

RED tests:

- [ ] exact ten-file root required; extra/missing file rejected;
- [ ] contract/descriptor/policy/frozen digests recompute exactly;
- [ ] comparison/run/arm/policy/artifact references resolve;
- [ ] common envelope required on every embedding record; payload cannot carry envelope-owned provider/policy fields;
- [ ] synthetic concrete backend claim rejected in descriptor or envelope;
- [ ] invalid protocol cannot produce report PASS;
- [ ] synthetic receipt must state no real benchmark/provider/network/media/model/winner/promotion;
- [ ] real mode null or continuation-base Gate-0 SHA rejected;
- [ ] post-freeze change to threshold/tie/retry/descriptor/policy/source partitions/synthetic fault breaks `frozen_protocol_digest`.

`frozen_protocol_digest` covers canonical contract + ordered descriptors + ordered policies + source partitions + ranking-input list + tie/retry/resource controls + synthetic fault. It excludes execution authority SHA, path, time, PID, and resource observations.

Implement verifier CLI flags:

```text
--schemas
--synthetic-only
--candidate-root PATH
--m2
```

`--synthetic-only` scans Gate-1 source/tracked surfaces for provider/network/model/vector-service imports, credentials, model/media/vector/index/cache/runtime directories. It performs no network operation.

Run:

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit -q
python scripts/verify-gate1.py --schemas --synthetic-only
python -m compileall -q src/gate1 tests/gate1 scripts/verify-gate1.py
git diff --check
```

**M2 certification:** freeze candidate SHA; use three independent read-only certifiers if Harness children are available; each checks M2-01…M2-10. Parent unions findings once. Claim M2 only if every row is evidenced.

Commit `feat(gate1): verify synthetic artifact closure`.

---

### Task 6: Authored positive oracle + valid synthetic cases V01–V05

**Files:** `src/gate1/synthetic.py`, fixture input/expected files, `tests/gate1/fixtures/README.md`, `tests/gate1/integration/test_valid_synthetic_cases.py`.

**Interface:**

```python
run_synthetic_fixture(input_root: Path, output_root: Path, *, execution_authority_sha: str) -> Path
```

Runner order is immutable:

```text
load contract/descriptors/policies/run controls/vectors
-> validate without opening judgments
-> create BenchmarkEnvelope + EmbeddingPayload records
-> rank both arms
-> open judgments only now
-> evaluate
-> write failures/report/receipt
-> verify ten-file output
```

- [ ] Author Section-4 input by hand.
- [ ] Author expected ten-file output oracle by hand; do not generate it through implementation.
- [ ] Run ID is `syn-` + first 16 hex of frozen protocol digest.
- [ ] **V01:** positive fixture validates, delta 0.5, PASS.
- [ ] **V02:** clone input; before freeze set Arm B q2 vector to `(1,0)`; both arms 0.5, delta 0, FAIL, stable order.
- [ ] **V03:** clone input with declared missing fake result; omission visible, FAIL under complete coverage.
- [ ] **V04:** clone input with valid vectors producing delta below preregistered threshold; validity stays VALID, status FAIL.
- [ ] **V05:** clone input with `synthetic_fault=RESOURCE_OPERABILITY` before frozen digest calculation; validity stays VALID, status FAIL, failure class retained.
- [ ] Runner refuses non-empty output directory and writes only ten artifacts.
- [ ] Positive produced canonical identity outputs match authored expected oracle.
- [ ] Run unit + V01-V05 suite; GREEN.
- [ ] Commit `test(gate1): exercise valid synthetic cases`.

---

### Task 7: Invalid protocol matrix I01–I10

**Files:** `tests/gate1/integration/test_invalid_synthetic_cases.py`; modify validator/verifier/evaluation only when RED proves a missing check.

Each case clones the positive input to `tmp_path` and applies **one** mutation:

| ID | Mutation | Expected owner |
| --- | --- | --- |
| I01 | also change Arm B window-profile digest | comparison validator |
| I02 | alter/remove pinned metric control | comparison validator |
| I03 | same synthetic source revision in development + evaluation | comparison validator |
| I04 | add `judgments.jsonl` to ranking inputs | comparison validator |
| I05 | candidate embedding payload uses different space than its arm/query | ranking/verifier |
| I06 | remove config digest or corrupt artifact/reference digest | verifier |
| I07 | policy `DENY`, `EXPIRED`, or `REVOKED` | comparison validator |
| I08 | synthetic descriptor/envelope claims concrete resolved backend | validator/verifier |
| I09 | mutate frozen threshold/tie/retry/descriptor/policy/source/fault after digest | verifier |
| I10 | report PASS while invalid or required failure/coverage record missing | evaluation/verifier |

- [ ] Write parametrized RED tests with exact exception class (`ContractError`, `RankingError`, `VerificationError`).
- [ ] Run matrix; for each missing rule fix only the earliest authoritative layer and rerun that exact case.
- [ ] Run V01-V05 + I01-I10 together; all valid cases remain valid and all invalid cases fail closed.
- [ ] Commit `test(gate1): reject frozen invalid protocol matrix`.

---

### Task 8: Determinism/rebuildability V06 and retention/tombstone V07

**Files:** modify `src/gate1/artifacts.py`, `src/gate1/synthetic.py`; create `tests/gate1/integration/test_determinism_rebuildability.py`.

**Interfaces:**

```python
identity_digest_map(root: Path) -> Mapping[str, str]
rebuildability_status(root: Path) -> str
```

- [ ] **V06 RED:** same frozen input executed to two distinct output paths with same execution-authority SHA produces identical deterministic run ID, candidate identities, coverage, ranks, primary value, validity/status, frozen protocol digest, and canonical identity-relevant artifact digests.
- [ ] Volatile path/mtime/PID/wall-time/resource observations are excluded from identity/frozen digests. If recorded later, they live only in non-identity observation fields.
- [ ] **V07 RED:** after valid run, simulate authorized retention by deleting `embedding_results.jsonl` and writing a permitted tombstone event into retained failure/provenance evidence. `rebuildability_status` becomes `EXACT_REBUILD_UNAVAILABLE`.
- [ ] A post-retention root is expected to fail active-run ten-file closure; do not pretend it remains a valid complete run.
- [ ] Tombstone may retain only artifact ID/type/payload digest/producer reference/availability state. Assert absence of source locators, filesystem paths, credentials, request bodies, environment values.
- [ ] Run all tests; GREEN.
- [ ] Commit `test(gate1): prove determinism and rebuildability boundary`.

---

### Task 9: Whole-state M3 certification, durable receipt, maturity update

**Files:** create `tests/gate1/integration/test_end_to_end_synthetic.py`; after certification create `docs/gates/gate1/synthetic-readiness-receipt.md`; conditionally update `COORDINATOR_STATE.md`.

End-to-end receipt must include:

```json
{
  "spec_sha": "d39fad8412b904d7d79cad8e15688bd4b348991f",
  "execution_authority_sha": "<exact preflight SHA>",
  "canonical_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
  "execution_mode": "SYNTHETIC",
  "real_benchmark_executed": false,
  "provider_calls": 0,
  "network_egress_bytes": 0,
  "protected_media_used": false,
  "model_download_or_change": false,
  "winner_observed": false,
  "real_model_provider_claims": "NOT_OBSERVED",
  "gate0_terminal_sha": null,
  "gate_promotion": false
}
```

- [ ] RED end-to-end receipt test, then implement only missing receipt fields.
- [ ] Run full suite:

```bash
PYTHONPATH=src python -m pytest tests/gate1 -q
python scripts/verify-gate1.py --schemas --synthetic-only --m2
python -m compileall -q src/gate1 tests/gate1 scripts/verify-gate1.py
git diff --check
```

- [ ] Run tracked-secret and prohibited-runtime-artifact scan.
- [ ] Freeze substantive candidate SHA.
- [ ] Three independent read-only certifiers from same SHA check M2-01…10, V01…07, I01…10, determinism, receipt boundary, prohibited scope, shared-contract non-mutation.
- [ ] Parent unions findings once; static checks before remediation; at most one remediation/certification generation unless separately authorized.
- [ ] After full PASS, write durable readiness receipt with candidate SHA, exact commands/exit codes, row-by-row matrix evidence, certifier dispositions, authority bindings, and explicit `NOT_OBSERVED` real evidence.
- [ ] Update Gate-local maturity only from evidence: M3 if M2+M3 all pass; M2 if only M2 passes; else M1. Do not update global canonical handoff.
- [ ] Commit certification documentation separately so `CERTIFIED_CANDIDATE_SHA` and `CLOSEOUT_HEAD_SHA` remain distinct.
- [ ] Invoke `superpowers:verification-before-completion` and rerun committed-state checks.

---

## 6. Acceptance-matrix traceability

### M2

| Row | Owner/evidence |
| --- | --- |
| M2-01 | T1 Gate-1-only namespace + T9 diff audit |
| M2-02 | T1 comparison schema + T2 validator |
| M2-03 | T1 descriptor/embedding schemas + T2/T3 canonical space/representation separation |
| M2-04 | T1/T3 `BenchmarkEnvelope` separate from `EmbeddingPayload` |
| M2-05 | T2/T5 fail-closed eligibility/artifact verifier |
| M2-06 | T3/T5/T9 zero-provider/network/model surface |
| M2-07 | T2 ranking-input manifest + T3 signature + T6 execution order + I04 |
| M2-08 | T1 report schema + T4 precedence + I10 |
| M2-09 | T5 digests/failure closure + T8 rebuildability |
| M2-10 | T5 exact closure + verifier CLI |

### M3

| Row | Owner/evidence |
| --- | --- |
| V01 | T6 positive case |
| V02 | T6 tie case |
| V03 | T4/T6 partial coverage |
| V04 | T4/T6 quality failure |
| V05 | T3 run-control schema + T4/T6 resource failure |
| V06 | T8 two-run deterministic rebuild |
| V07 | T8 retention/tombstone |
| I01 | T7 second axis |
| I02 | T7 pinned control |
| I03 | T2/T7 source overlap |
| I04 | T2/T3/T6/T7 label firewall |
| I05 | T3/T7 space incompatibility |
| I06 | T5/T7 identity/digest defect |
| I07 | T2/T7 policy |
| I08 | T2/T3/T5/T7 backend overclaim |
| I09 | T5/T7 frozen-digest mutation |
| I10 | T4/T5/T7 invalid outcome |
| deterministic identity requirements | T8/T9 |
| M3 evidence boundary | T9 |

Every frozen row has an explicit implementation owner and test/verifier surface.

---

## 7. TDD, review, and verification policy

For each behavior task:

```text
write focused failing test
-> run and observe intended RED
-> minimal implementation
-> focused GREEN
-> affected regression subset
-> refactor while GREEN
-> scoped commit
-> independent parent verification
```

Do not implement ahead of RED. Do not bundle unrelated refactors.

Milestone certifiers are read-only and start from one frozen SHA. Writer tasks remain serialized because shared modules/dependencies are real. Use deterministic/static checks before spending reviewer lanes.

Minimum M2 command set:

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit -q
python scripts/verify-gate1.py --schemas --synthetic-only
python -m compileall -q src/gate1 tests/gate1 scripts/verify-gate1.py
git diff --check
```

Minimum M3 command set:

```bash
PYTHONPATH=src python -m pytest tests/gate1 -q
python scripts/verify-gate1.py --schemas --synthetic-only --m2
python -m compileall -q src/gate1 tests/gate1 scripts/verify-gate1.py
git diff --check
```

No completion claim without `superpowers:verification-before-completion` and fresh branch/ref evidence.

---

## 8. Parked—not to be invented during implementation

- first real Gate-1 comparison question;
- exact terminal Gate-0 receipt SHA;
- corpus authority and real reviewers;
- provider/cloud credentials/execution;
- real local model identity/download;
- additional operation-class adapters;
- cross-operation universal abstraction;
- ANN comparison/service;
- production persistence/scale infrastructure;
- real benchmark metric/threshold defaults;
- Gate promotion;
- canonical-main integration.

If a frozen M2/M3 requirement appears to require shared-contract modification, stop with `GOAL_NEEDS_ARCHITECTURE_REVIEW` for separate portfolio-level approval.

---

## 9. Authorization boundary

This plan is planning evidence only. Implementation begins only after explicit owner approval of this exact v2 plan commit. Any later execution approval remains bounded to synthetic M2/M3 scaffolding and does not authorize real Gate-1 benchmark work or any parked item above.
