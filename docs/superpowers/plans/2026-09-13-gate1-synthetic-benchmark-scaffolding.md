# Gate 1 Synthetic Benchmark Scaffolding Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the owner-approved Gate-1 B′ synthetic protocol machinery, earn `M2_SCAFFOLDED` only when M2-01…M2-10 are evidenced, and earn `M3_SYNTHETIC_READY` only when the complete frozen M3 valid/invalid/determinism matrix passes—without any real Gate-1 benchmark execution.

**Architecture:** Build one minimal same-operation `embedding` synthetic path: a per-comparison contract, arm-level capability descriptors that project canonical `space_id` semantics, per-input embedding results carrying canonical `representation_id`, a common run/provenance envelope, exact arm-local cosine ranking, post-ranking judgment evaluation, an exact ten-file output closure, and a fail-closed verifier. No observation/transcription/rerank/provider adapter, ANN service, universal Analyzer abstraction, or real-media path is built.

**Tech Stack:** Python standard library; `pytest==8.3.3`; UTF-8 deterministic JSON/JSONL; SHA-256; in-memory float cosine scoring; no provider SDK, network client, model loader, vector database, or new runtime service.

**Spec:** `docs/superpowers/specs/2026-09-13-gate1-representation-capability-benchmark-design.md` at exact owner-approved commit `d39fad8412b904d7d79cad8e15688bd4b348991f`.

**Supersedes planning draft:** `docs/superpowers/plans/2026-09-13-gate1-synthetic-m2-m3-scaffolding.md@3361e4f9c350f8a6ab3f4c15466cd820ac0e64f3`. The draft is preserved as review history; this file is the sole executable plan.

## Global Constraints

- Approved spec SHA: `d39fad8412b904d7d79cad8e15688bd4b348991f`.
- Canonical authority observed for this plan: `origin/main@b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`.
- Gate-1 plan base before planning commits: `controller/gate1/portfolio-v1@d39fad8412b904d7d79cad8e15688bd4b348991f`.
- Canonical contract binding: `docs/architecture/CANONICAL_CONTRACTS.md` blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.
- Current maturity remains `M1_CONTRACTED` until implementation/certification evidence earns a higher state.
- Creation or approval of this plan does **not** authorize execution. A separate owner approval is required before Task 1.
- `PROVIDER_CLOUD_EXECUTION = NOT_AUTHORIZED`.
- `CORPUS_AUTHORITY = NOT_ASSIGNED`, `LABEL_REVIEWER_1 = NOT_ASSIGNED`, `LABEL_REVIEWER_2 = NOT_ASSIGNED`; only synthetic identities appear in fixtures.
- Real Gate-1 execution must fail closed without a future exact validity-bearing Gate-0 terminal milestone/receipt SHA. `865c55c30147eb5320a80b70344f6201f98332f8` is explicitly forbidden as a substitute.
- No provider/cloud calls, credentials, network egress, model download/change, protected/archive media, real benchmark, winner selection, Gate promotion, persistent vector service, queue/scheduler, Drive materializer, proxy service, render/edit/QC path, shared-contract mutation, or canonical-main integration.
- Gate-1 schemas reference/project inherited canonical semantics; they do not create another compatibility truth model.
- The first synthetic operation is exactly `embedding`. Other operation classes remain unimplemented until an approved comparison needs them.
- Exact/local scoring only. ANN remains parked unless a future approved comparison explicitly changes that axis.
- Every behavior change follows RED → GREEN → REFACTOR and a scoped commit.
- At execution time, use `superpowers:using-git-worktrees` when a writer lane needs isolation. Parent/controller alone integrates accepted work.
- Portfolio limits remain: max 2 simultaneous candidate-writer Gate controllers; max 1 heavy local model/FFmpeg/runtime lease; canonical integration budget 1; serialized worktree administration. This plan consumes **zero heavy execution leases**.

---

## 1. File map and exact ownership

| Area | Paths | Responsibility |
| --- | --- | --- |
| lock | `requirements/gate1.lock` | `pytest==8.3.3` only |
| serialization | `src/gate1/canonical_json.py` | canonical UTF-8 bytes/JSONL/digests |
| schemas | `schemas/gate1/registry.json` plus ten schema files | closed machine-readable artifact contracts |
| types | `src/gate1/contracts/types.py` | explicit frozen record types |
| semantic validation | `src/gate1/contracts/validator.py` | one-axis, pinned controls, dependency, policy, source-disjointness, label firewall |
| operation seam | `src/gate1/adapters/embedding.py` | deterministic fake embedding; zero provider calls |
| ranking | `src/gate1/ranking.py` | exact arm-local cosine + stable total order |
| evaluation | `src/gate1/evaluation.py` | post-ranking synthetic Hit@k delta and status precedence |
| artifacts/verifier | `src/gate1/artifacts.py`, `src/gate1/verify.py`, `scripts/verify-gate1.py` | exact closure, digest/provenance, prohibited-scope checks |
| synthetic runner | `src/gate1/synthetic.py` | input→rank→judgment→report pipeline |
| fixtures | `tests/gate1/fixtures/positive/input/`, `tests/gate1/fixtures/positive/expected/` | authored synthetic input and oracle output kept physically distinct |
| tests | `tests/gate1/unit/`, `tests/gate1/integration/` | M2/M3 evidence |
| receipt/state | `docs/gates/gate1/synthetic-readiness-receipt.md`, `docs/gates/gate1/COORDINATOR_STATE.md` | post-certification evidence only |

### 1.1 Exact synthetic run output closure

A successful run root contains exactly these ten files:

1. `comparison_contract.json`
2. `capability_descriptors.jsonl`
3. `policy_decisions.jsonl`
4. `run_manifest.json`
5. `embedding_results.jsonl`
6. `ranked_candidates.jsonl`
7. `judgments.jsonl`
8. `failure_ledger.json`
9. `benchmark_report.json`
10. `synthetic_receipt.json`

### 1.2 Input/oracle separation

`tests/gate1/fixtures/positive/input/` contains only authored inputs:

- `comparison_contract.json`
- `capability_descriptors.jsonl`
- `policy_decisions.jsonl`
- `run_manifest.json`
- `vectors.json`
- `judgments.jsonl`

`tests/gate1/fixtures/positive/expected/` contains the expected ten-file run output. The implementation reads only `input/`; tests compare produced outputs with `expected/`. This prevents code under test from consuming its own expected ranking/report oracle.

### 1.3 Frozen synthetic scientific example

The fixture uses two arms, two queries, two candidates, `k=1`, and changed axis `space_id`.

Judgments:

- `q1` relevant candidate = `c1`
- `q2` relevant candidate = `c2`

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

Therefore Arm A Hit@1 = `1/2`, Arm B Hit@1 = `2/2`, and the fixture-specific estimand is exactly `+0.5`. The frozen decision rule is `PASS` when validity=`VALID`, required coverage is complete, and `delta >= 0.5`.

This fixture metric is not a default for future real Gate-1 comparisons.

---

## 2. Frozen runtime record types

Task 2 must define exactly these public records; later tasks may add private helpers but may not rename these fields.

```python
from dataclasses import dataclass
from typing import Any, Mapping

BENCHMARK_STATUSES = frozenset({"PLANNED", "VALID", "INVALID_PROTOCOL", "PASS", "FAIL", "NOT_RUN"})

@dataclass(frozen=True)
class ComparisonContract:
    comparison_id: str
    execution_mode: str                 # SYNTHETIC | REAL
    question: str
    estimand: str
    changed_axis: str                   # synthetic v1: space_id
    pinned_controls: Mapping[str, Any]
    arm_ids: tuple[str, str]
    operation: str                      # embedding
    primary_metric: Mapping[str, Any]   # {metric_id, k}
    decision_rule: Mapping[str, Any]    # {min_delta, require_complete_coverage}
    validity_rules: Mapping[str, Any]
    dependency_refs: Mapping[str, Any]  # canonical_contract_blob, gate0_terminal_sha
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
    decision: str                       # ALLOW | DENY | EXPIRED | REVOKED
    processing_boundary: str            # LOCAL_SYNTHETIC

@dataclass(frozen=True)
class EmbeddingResult:
    record_id: str
    arm_id: str
    space_id: str
    representation_id: str              # canonical per-input representation identity
    query_id: str | None
    candidate_id: str | None
    kind: str                            # query | candidate
    vector: tuple[float, ...] | None
    provider_status: str
    resolved_backend: str
    failure_reason: str | None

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
    evidence_class: str                 # EDITORIAL_INFERENCE; synthetic=true prevents real-evidence interpretation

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

`CapabilityDescriptor` intentionally does **not** own `representation_id`: canonical `representation_id` is per generated representation and therefore belongs on `EmbeddingResult`. This is the required B′ projection boundary, not a new identity model.

---

## 3. Frozen run-manifest fields required by M3 invalid cases

`run_manifest.json` must require:

```json
{
  "schema_version": "gate1.run.v1",
  "run_id": "syn-<deterministic digest prefix>",
  "comparison_id": "cmp-synthetic-001",
  "execution_mode": "SYNTHETIC",
  "spec_sha": "d39fad8412b904d7d79cad8e15688bd4b348991f",
  "canonical_authority_sha": "b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4",
  "canonical_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
  "source_partitions": {"development": ["syn-src-dev"], "evaluation": ["syn-src-eval"]},
  "ranking_input_artifacts": ["comparison_contract.json", "capability_descriptors.jsonl", "embedding_results.jsonl"],
  "contract_digest": "<sha256>",
  "descriptor_digest": "<sha256>",
  "policy_digest": "<sha256>",
  "frozen_protocol_digest": "<sha256 of contract + descriptors + policies + run controls>",
  "status": "PLANNED"
}
```

Rules:

- development/evaluation source revision sets must be disjoint;
- `judgments.jsonl` may never appear in `ranking_input_artifacts`;
- `frozen_protocol_digest` is recomputed before report acceptance;
- `run_id` is deterministic from the frozen input digest and therefore path/time independent;
- `gate0_terminal_sha` lives only in `comparison_contract.dependency_refs`; it may be null in synthetic mode and is mandatory in real mode.

---

## 4. Dependency order

```text
T1 schemas/serialization
 -> T2 types/comparison validator
   -> T3 fake embedding/exact ranking
     -> T4 evaluation/report semantics
       -> T5 artifact closure/verifier       [M2 checkpoint]
         -> T6 authored positive + V01-V05
           -> T7 I01-I10 invalid matrix
             -> T8 V06/V07 determinism/retention
               -> T9 whole-state certification [M3 checkpoint]
```

Writer tasks are sequential because their module dependencies are real. Read-only milestone certifiers may run in parallel from one frozen candidate SHA.

---

### Task 1: Machine-readable Gate-1 schema namespace and deterministic bytes

**Files:**
- Create: `requirements/gate1.lock`
- Create: `src/gate1/__init__.py`
- Create: `src/gate1/canonical_json.py`
- Create: `schemas/gate1/registry.json`
- Create: `schemas/gate1/comparison_contract.json`
- Create: `schemas/gate1/capability_descriptor.json`
- Create: `schemas/gate1/policy_decision.json`
- Create: `schemas/gate1/run_manifest.json`
- Create: `schemas/gate1/embedding_result.json`
- Create: `schemas/gate1/ranked_candidate.json`
- Create: `schemas/gate1/judgment.json`
- Create: `schemas/gate1/failure_ledger.json`
- Create: `schemas/gate1/benchmark_report.json`
- Create: `schemas/gate1/synthetic_receipt.json`
- Create: `tests/gate1/unit/test_canonical_json.py`
- Create: `tests/gate1/unit/test_schemas.py`

**Interfaces:** `canonical_bytes`, `canonical_jsonl`, `sha256_digest`; exact ten-file schema registry.

- [ ] **RED:** create `test_canonical_json.py` asserting sorted UTF-8 object bytes, finite-number rejection, sorted/unique JSONL `record_id`, and 64-hex SHA-256.
- [ ] Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_canonical_json.py -q`; expect import failure.
- [ ] Implement `src/gate1/canonical_json.py` by adapting the existing Gate-0 deterministic standard-library idiom, without importing Gate-0 runtime modules.
- [ ] **RED:** create `test_schemas.py` asserting registry artifacts equal the exact ten-file tuple, every schema is present/closed (`additionalProperties: false`), every schema has a non-empty `required` list, and benchmark statuses contain no `WINNER`, `SELECTED`, or `PROMOTED` value.
- [ ] Run schema test; expect missing files.
- [ ] Create `requirements/gate1.lock` with exactly `pytest==8.3.3` plus its explanatory comment.
- [ ] Create all eleven schema files. `capability_descriptor.json` requires `space_id` but not `representation_id`; `embedding_result.json` requires both `space_id` and `representation_id`. `benchmark_report.json` keeps `conclusion` separate from `benchmark_status`.
- [ ] Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_canonical_json.py tests/gate1/unit/test_schemas.py -q`; expect PASS.
- [ ] Commit only Task-1 paths: `git commit -m "feat(gate1): add synthetic contract schemas"`.

---

### Task 2: Typed projections and fail-closed comparison validation

**Files:**
- Create: `src/gate1/contracts/__init__.py`
- Create: `src/gate1/contracts/types.py`
- Create: `src/gate1/contracts/validator.py`
- Create: `tests/gate1/unit/test_contract_validator.py`

**Interfaces:** exact dataclasses from Section 2; `ContractError`; `validate_comparison(contract, descriptors, policies, run_manifest) -> None`.

- [ ] **RED:** synthetic contract with null Gate-0 SHA validates; identical contract in `REAL` mode fails with `real execution requires exact Gate-0 terminal evidence SHA`.
- [ ] **RED:** `865c55c30147eb5320a80b70344f6201f98332f8` in real-mode `gate0_terminal_sha` fails with `continuation base is not terminal Gate-0 evidence`.
- [ ] **RED:** changing Arm B `metric` in addition to `space_id` fails pinned-control validation.
- [ ] **RED:** equal arm `space_id` values fail because the declared changed axis did not change.
- [ ] **RED:** duplicate/missing arm descriptors fail.
- [ ] **RED:** `source_partitions.development ∩ source_partitions.evaluation != ∅` fails source-disjointness.
- [ ] **RED:** `judgments.jsonl` in `ranking_input_artifacts` fails label-firewall validation.
- [ ] **RED:** policy decision not `ALLOW/LOCAL_SYNTHETIC` fails; parameterize `DENY`, `EXPIRED`, `REVOKED`.
- [ ] Run the test file; expect RED.
- [ ] Implement the exact Section-2 records and validator. Require canonical contract blob equality with `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`. In synthetic mode require `resolved_backend == "NOT_OBSERVED"` for all descriptors.
- [ ] Re-run; expect PASS.
- [ ] Commit: `git commit -m "feat(gate1): validate synthetic comparison contracts"`.

Minimal validator ordering must be:

```python
validate_schema_shape()
validate_authority_bindings()
validate_execution_dependency()
validate_two_declared_arms()
validate_operation_and_changed_axis()
validate_pinned_controls()
validate_source_disjointness()
validate_label_firewall()
validate_policy_eligibility()
validate_synthetic_evidence_boundary()
```

This ordering keeps authorization/protocol defects from being misreported as quality failures.

---

### Task 3: Deterministic fake embedding seam and arm-local exact ranking

**Files:**
- Create: `src/gate1/adapters/__init__.py`
- Create: `src/gate1/adapters/embedding.py`
- Create: `src/gate1/ranking.py`
- Create: `tests/gate1/unit/test_embedding_ranking.py`

**Interfaces:**

```python
FakeEmbeddingAdapter.embed(arm_id: str, space_id: str, kind: str, key: str) -> EmbeddingResult
rank_arm(query: EmbeddingResult, candidates: Sequence[EmbeddingResult]) -> tuple[RankedCandidate, ...]
```

- [ ] **RED:** fake adapter returns authored vector and `provider_calls == 0`.
- [ ] **RED:** absent fake vector returns `provider_status="FAILED"` with `failure_reason="MISSING_FAKE_VECTOR"` rather than calling anything external.
- [ ] **RED:** ranker rejects different `arm_id` or `space_id` between query and candidate.
- [ ] **RED:** ranker rejects empty, zero, non-finite, or non-L2-normalized vectors.
- [ ] **RED:** equal scores sort by UTF-8 candidate ID bytes and produce stable integer ranks.
- [ ] **RED:** failed embedding rows remain coverage/failure records but have no primary rank.
- [ ] **RED:** inspect `rank_arm` signature and assert no `gold`, `judgment`, `judgments`, or `labels` parameter exists.
- [ ] Run focused tests; expect RED.
- [ ] Implement fake adapter with an in-memory `(arm_id, key) -> vector` mapping only. `representation_id` must be deterministic per input: `rep-<arm_id>-<kind>-<key>`.
- [ ] Implement exact cosine ranking. Never compare vectors across `space_id`; comparison across arms occurs only later through per-query outcome metrics.
- [ ] Run `PYTHONPATH=src python -m pytest tests/gate1/unit/test_embedding_ranking.py -q`; expect PASS.
- [ ] Run static import scan rejecting `requests`, `urllib.request`, provider SDK names, `qdrant`, `lancedb`, and model-loading imports under `src/gate1`.
- [ ] Commit: `git commit -m "feat(gate1): add synthetic embedding ranking"`.

---

### Task 4: Post-ranking evaluation, failure accounting, and report precedence

**Files:**
- Create: `src/gate1/evaluation.py`
- Create: `tests/gate1/unit/test_evaluation_reporting.py`

**Interface:**

```python
evaluate_comparison(
    contract: ComparisonContract,
    rankings_by_arm: Mapping[str, tuple[RankedCandidate, ...]],
    judgments: tuple[Judgment, ...],
    failures: tuple[Mapping[str, Any], ...],
    *,
    protocol_validity: str = "VALID",
) -> BenchmarkReport
```

The evaluator does not import/call the adapter or ranker. Judgment data enters only here.

- [ ] **RED:** positive Section-1 fixture gives Arm A=`0.5`, Arm B=`1.0`, delta=`0.5`, validity=`VALID`, status=`PASS`.
- [ ] **RED:** tie variant gives delta=`0.0`, status=`FAIL`, conclusion `no synthetic advantage under frozen rule`.
- [ ] **RED:** partial coverage remains visible in `coverage.omitted`; with `require_complete_coverage=true` status is `FAIL`, not row deletion.
- [ ] **RED:** valid quality failure remains validity=`VALID`, status=`FAIL`.
- [ ] **RED:** resource/operability failure remains validity=`VALID`, status=`FAIL`, `failure_class="RESOURCE_OPERABILITY"`.
- [ ] **RED:** `protocol_validity="INVALID_PROTOCOL"` is absorbing: status=`INVALID_PROTOCOL`, primary value may be null, conclusion=`comparison invalid; no outcome claim permitted`.
- [ ] **RED:** no report status may be `WINNER`, `PROMOTED`, or `SELECTED`.
- [ ] Run and observe RED.
- [ ] Implement query-macro Hit@k from rankings + post-ranking judgments, then delta=`mean(hit_b-hit_a)` over the frozen query IDs.
- [ ] Implement precedence: invalid protocol → `INVALID_PROTOCOL`; otherwise incomplete required coverage → `FAIL`; otherwise delta ≥ threshold → `PASS`; otherwise `FAIL`.
- [ ] Re-run and expect PASS.
- [ ] Commit: `git commit -m "feat(gate1): add synthetic comparison evaluation"`.

---

### Task 5: Exact artifact closure, frozen-digest verification, and synthetic-only CLI

**Files:**
- Create: `src/gate1/artifacts.py`
- Create: `src/gate1/verify.py`
- Create: `scripts/verify-gate1.py`
- Create: `tests/gate1/unit/test_artifact_verifier.py`

**Interfaces:**

```python
ARTIFACT_FILENAMES: tuple[str, ...]
load_artifact_root(path: Path) -> dict[str, object]
verify_artifact_set(candidate: Mapping[str, object], *, mode: str) -> None
verify_path(path: Path, *, mode: str = "SYNTHETIC") -> None
```

- [ ] **RED:** exact ten-file root passes; missing/extra file fails with `artifact root must contain exactly 10 files`.
- [ ] **RED:** corrupt `contract_digest`, `descriptor_digest`, `policy_digest`, or `frozen_protocol_digest` fails.
- [ ] **RED:** mismatched comparison/run/arm/policy/artifact references fail.
- [ ] **RED:** concrete `resolved_backend` in synthetic descriptor/result fails as unmeasured evidence upgrade.
- [ ] **RED:** report `PASS` while validity invalid fails.
- [ ] **RED:** receipt must state `real_benchmark_executed=false`, `provider_calls=0`, `network_egress_bytes=0`, `winner_observed=false`, `protected_media_used=false`, `model_download_or_change=false`, `gate_promotion=false`.
- [ ] **RED:** real mode with null Gate-0 terminal SHA or continuation-base SHA fails.
- [ ] Run and observe RED.
- [ ] Implement artifact parser and semantic verifier. Compute `frozen_protocol_digest` from canonical contract + ordered descriptors + ordered policies + run controls excluding the digest field itself.
- [ ] Implement `scripts/verify-gate1.py` with flags `--schemas`, `--synthetic-only`, `--candidate-root PATH`, `--m2`. `--synthetic-only` performs prohibited-import/directory/secret-pattern scans and never opens a network client.
- [ ] Run:

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit -q
python scripts/verify-gate1.py --schemas --synthetic-only
python -m compileall -q src/gate1 tests/gate1 scripts/verify-gate1.py
git diff --check
```

- [ ] **M2 checkpoint:** freeze candidate SHA and run three independent read-only certifiers from that same SHA when Harness child capability is available. Each certifier checks M2-01…M2-10. Parent unions findings once; mechanically detected defects are fixed before any second review wave.
- [ ] Claim `M2_SCAFFOLDED` only if all ten M2 rows have evidence. Otherwise remain `M1_CONTRACTED`.
- [ ] Commit: `git commit -m "feat(gate1): verify synthetic artifact closure"`.

---

### Task 6: Authored positive fixture and valid matrix M3-V01…V05

**Files:**
- Create: `src/gate1/synthetic.py`
- Create: `tests/gate1/fixtures/README.md`
- Create six authored input files under `tests/gate1/fixtures/positive/input/`
- Create ten authored oracle files under `tests/gate1/fixtures/positive/expected/`
- Create: `tests/gate1/integration/test_valid_synthetic_cases.py`

**Interface:**

```python
run_synthetic_fixture(input_root: Path, output_root: Path) -> Path
```

Execution order inside the runner is fixed:

```text
load contract/descriptors/policies/run controls/vectors
-> validate comparison without judgments
-> generate embedding results
-> rank each arm
-> only now load judgments
-> evaluate
-> write failure ledger/report/receipt
-> verify produced ten-file root
```

- [ ] Author the Section-1 input vectors/judgments and deterministic metadata. `run_id` is `syn-` plus the first 16 hex chars of SHA-256 over the frozen protocol inputs; it never uses clock/path/random data.
- [ ] Author expected output oracle manually from the frozen inputs; do not generate `expected/` using the code under test.
- [ ] **RED V01:** positive fixture validates and returns status `PASS`, delta `0.5`.
- [ ] **RED V02:** cloned tie variant changes Arm B q2 vector to `(1.0, 0.0)` before freezing, yielding both arms Hit@1=`0.5`, delta=`0.0`, status=`FAIL`, stable ordering.
- [ ] **RED V03:** cloned partial variant removes one Arm B candidate/query result through a declared synthetic failure; omission remains recorded and status=`FAIL` under complete-coverage rule.
- [ ] **RED V04:** cloned quality-failure variant remains protocol-valid but yields delta below its preregistered threshold; status=`FAIL`.
- [ ] **RED V05:** cloned resource-failure variant carries a preregistered synthetic fault marker `RESOURCE_OPERABILITY`; validity=`VALID`, status=`FAIL`, failure class retained.
- [ ] Run tests; observe RED.
- [ ] Implement runner minimally; it must refuse output roots containing pre-existing files and write only the ten artifacts.
- [ ] Compare positive produced output canonical bytes against `expected/` for every identity-relevant file.
- [ ] Run `PYTHONPATH=src python -m pytest tests/gate1/unit tests/gate1/integration/test_valid_synthetic_cases.py -q`; expect PASS.
- [ ] Commit: `git commit -m "test(gate1): exercise valid synthetic cases"`.

---

### Task 7: Frozen invalid-protocol matrix M3-I01…I10

**Files:**
- Create: `tests/gate1/integration/test_invalid_synthetic_cases.py`
- Modify only when a RED case identifies a missing earliest-boundary check: `src/gate1/contracts/validator.py`, `src/gate1/verify.py`, `src/gate1/evaluation.py`

Each test clones `positive/input/` to `tmp_path`, applies exactly one mutation, runs the pipeline/verifier, and asserts fail-closed rejection. No checked-in invalid fixture tree.

| ID | Single mutation | Earliest owner |
| --- | --- | --- |
| I01 | also alter Arm B `window_profile_digest` while declared changed axis remains `space_id` | comparison validator |
| I02 | alter Arm B pinned `metric` or remove required pinned control | comparison validator |
| I03 | put `syn-src-eval` in both development and evaluation source partitions | comparison validator |
| I04 | add `judgments.jsonl` to `ranking_input_artifacts` | comparison validator |
| I05 | change one candidate embedding result to a space different from its arm/query space | ranking/verifier |
| I06 | remove `config_digest` or corrupt a persisted artifact/frozen digest | verifier |
| I07 | change policy decision to `DENY`, `EXPIRED`, or `REVOKED` | comparison validator |
| I08 | set synthetic `resolved_backend="provider-model-x"` | validator/verifier |
| I09 | mutate threshold/tie/retry/descriptor after `frozen_protocol_digest` is recorded | verifier |
| I10 | mutate report to `PASS` while validity invalid, or remove required failure/coverage record | verifier/evaluation precedence |

- [ ] Write parametrized RED tests for I01…I10 with exact error-class assertions (`ContractError`, `RankingError`, or `VerificationError`).
- [ ] Run `PYTHONPATH=src python -m pytest tests/gate1/integration/test_invalid_synthetic_cases.py -q`; record which cases already pass and which reveal missing checks.
- [ ] For each missing rule, add the smallest implementation at the earliest owner; rerun that single case before proceeding.
- [ ] Run valid + invalid matrices together; all V01-V05 still pass and I01-I10 all fail closed.
- [ ] Commit: `git commit -m "test(gate1): reject frozen invalid protocol matrix"`.

---

### Task 8: M3-V06 deterministic rebuild and M3-V07 retention/tombstone semantics

**Files:**
- Modify: `src/gate1/artifacts.py`
- Modify: `src/gate1/synthetic.py`
- Create: `tests/gate1/integration/test_determinism_rebuildability.py`

**Interfaces:**

```python
identity_digest_map(root: Path) -> Mapping[str, str]
rebuildability_status(root: Path) -> str  # EXACT_REBUILD_AVAILABLE | EXACT_REBUILD_UNAVAILABLE
```

- [ ] **RED V06:** run the same frozen input into two different output paths; assert identical deterministic `run_id`, candidate identities, coverage counts, rank order, primary value, validity/status, and canonical digests for identity-relevant outputs.
- [ ] Define volatile exclusions explicitly: output path, filesystem mtime, process ID, wall-clock/resource observations. They may be recorded only in non-identity fields and may not enter frozen/run/artifact identity digests.
- [ ] **RED V07:** after a valid run, simulate retention by deleting `embedding_results.jsonl`, append a permitted tombstone event to `failure_ledger.json`, and assert `rebuildability_status == "EXACT_REBUILD_UNAVAILABLE"`.
- [ ] Assert a post-retention root no longer passes exact ten-file run verification; this is expected. Retention evidence is not misrepresented as an intact run artifact set.
- [ ] Tombstone may retain artifact ID/type/payload digest/producer reference/availability status only. Assert it contains no credential, secret, source locator, filesystem path, provider request body, or environment value.
- [ ] Run determinism tests plus all prior tests; expect PASS.
- [ ] Commit: `git commit -m "test(gate1): prove determinism and rebuildability boundary"`.

---

### Task 9: Whole-state certification, durable receipt, and evidence-backed maturity

**Files:**
- Create: `tests/gate1/integration/test_end_to_end_synthetic.py`
- Create after successful certification: `docs/gates/gate1/synthetic-readiness-receipt.md`
- Modify after successful certification only: `docs/gates/gate1/COORDINATOR_STATE.md`

- [ ] **RED:** end-to-end produced receipt must contain exactly the approved authority/evidence boundary:

```json
{
  "spec_sha": "d39fad8412b904d7d79cad8e15688bd4b348991f",
  "canonical_authority_sha": "b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4",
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

- [ ] Run full deterministic/static suite:

```bash
PYTHONPATH=src python -m pytest tests/gate1 -q
python scripts/verify-gate1.py --schemas --synthetic-only --m2
python -m compileall -q src/gate1 tests/gate1 scripts/verify-gate1.py
git diff --check
```

- [ ] Run a tracked-secret scan using the same repository secret patterns already used by Gate-0 verification. Confirm no Gate-1 models/media/vector DB/index/cache/runtime-artifact directories are tracked.
- [ ] Freeze the substantive candidate SHA.
- [ ] Dispatch three independent read-only certifier lanes from that exact SHA, each checking M2-01…M2-10, M3-V01…V07, M3-I01…I10, determinism, the M3 evidence-boundary receipt, prohibited scope, and shared-contract non-mutation.
- [ ] Parent unions findings once. Use static checks before any remediation. Permit at most one remediation/certification generation unless separately authorized.
- [ ] Only after all frozen rows pass, create `docs/gates/gate1/synthetic-readiness-receipt.md` containing: candidate SHA; exact commands/exit codes; authority/spec/blob bindings; row-by-row M2/M3 PASS table; certifier dispositions; explicit `NOT_OBSERVED` real model/provider evidence; zero provider/network/protected-media/model-download evidence; no real benchmark; no Gate promotion.
- [ ] Update `COORDINATOR_STATE.md` evidence-backed maturity: `M3_SYNTHETIC_READY` only if M2 and M3 fully pass; `M2_SCAFFOLDED` if M2 passes but M3 does not; otherwise retain `M1_CONTRACTED`.
- [ ] Do not modify canonical `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`; independent reconciliation owns global state.
- [ ] Commit certification docs separately from the substantive candidate so `CERTIFIED_CANDIDATE_SHA` and `CLOSEOUT_HEAD_SHA` remain distinct.
- [ ] Invoke `superpowers:verification-before-completion`; rerun the full command set against committed head and report both SHAs.

---

## 5. M2 matrix coverage

| Row | Tasks | Evidence |
| --- | --- | --- |
| M2-01 Gate-1 namespace/no shared-contract mutation | T1, T9 | Gate-1-only paths; diff/certifier audit |
| M2-02 machine-readable comparison schema | T1, T2 | schema + validator tests |
| M2-03 canonical identity/space/representation projections | T1-T3 | descriptor `space_id`; embedding-result `representation_id`; no rival identity |
| M2-04 operation-specific result/common envelope | T1, T3 | embedding schema/types + run/provenance envelope |
| M2-05 fail-closed eligibility validator | T2, T5 | contract/verifier tests |
| M2-06 local-only/no provider/model/network | T3, T5, T9 | fake adapter counter; static scan; receipt |
| M2-07 label firewall | T2, T3, T6, T7 | run-manifest ranking inputs; rank signature; runner order; I04 |
| M2-08 status/conclusion separation | T1, T4, T7 | report schema; precedence tests; I10 |
| M2-09 identities/rebuild refs/failures | T1, T5, T8 | digest closure + retention tests |
| M2-10 static deterministic verifier/closed artifacts | T5 | CLI + exact ten-file tests |

## 6. M3 matrix coverage

| Row | Task/test |
| --- | --- |
| V01 | T6 positive fixture |
| V02 | T6 tie variant |
| V03 | T4/T6 partial coverage |
| V04 | T4/T6 quality failure |
| V05 | T4/T6 resource failure |
| V06 | T8 two-run deterministic rebuild |
| V07 | T8 retention/tombstone refusal |
| I01 | T7 second changed axis |
| I02 | T7 missing/altered pinned control |
| I03 | T2/T7 source overlap |
| I04 | T2/T3/T7 label leakage |
| I05 | T3/T7 mixed arm-local space |
| I06 | T5/T7 identity/provenance/digest defect |
| I07 | T2/T7 policy ineligibility |
| I08 | T2/T5/T7 synthetic backend overclaim |
| I09 | T5/T7 post-freeze mutation |
| I10 | T4/T5/T7 invalid PASS/coverage defect |
| determinism requirements | T8/T9 |
| M3 evidence boundary | T9 |

Every frozen acceptance row has one named owner and one executable verification surface.

---

## 7. TDD/review/verification strategy

For every task:

1. write the smallest focused failing test;
2. run it and record RED for the intended reason;
3. implement minimum GREEN behavior;
4. rerun focused test;
5. run affected Gate-1 regression subset;
6. refactor only while GREEN;
7. request review on the task commit;
8. parent independently verifies before integration.

Milestone certification uses parallel read-only reviewers only after deterministic/static checks. Writer work stays serialized because the dependencies above are genuine; do not create make-work to occupy agent slots.

Minimum M2 verification:

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit -q
python scripts/verify-gate1.py --schemas --synthetic-only
python -m compileall -q src/gate1 tests/gate1 scripts/verify-gate1.py
git diff --check
```

Minimum M3 verification:

```bash
PYTHONPATH=src python -m pytest tests/gate1 -q
python scripts/verify-gate1.py --schemas --synthetic-only --m2
python -m compileall -q src/gate1 tests/gate1 scripts/verify-gate1.py
git diff --check
```

No completion claim without fresh branch/ref verification and `superpowers:verification-before-completion`.

---

## 8. Parked items that implementation must not invent

- first real Gate-1 comparison question;
- terminal validity-bearing Gate-0 receipt SHA;
- corpus authority and two real reviewers;
- provider/cloud execution or credentials;
- real local model/checkpoint identity;
- cross-operation common adapter/service abstraction;
- ANN comparison unless separately approved;
- production vector persistence/service;
- real benchmark metric/threshold defaults;
- Gate promotion or canonical-main integration.

If a frozen M2/M3 requirement appears to require shared-contract modification, STOP and return `GOAL_NEEDS_ARCHITECTURE_REVIEW` for separate portfolio-level approval.

---

## 9. Execution authorization boundary

This final plan is planning evidence only. Implementation may begin only after explicit owner approval of this plan/commit. That later execution authority must remain bounded to synthetic M2/M3 scaffolding and must not be interpreted as authorization for real Gate-1 benchmark execution or any parked item above.
