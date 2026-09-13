# Gate 1 Synthetic M2/M3 Scaffolding Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the approved Gate-1 B′ synthetic scaffolding from `M1_CONTRACTED` through evidence-backed `M2_SCAFFOLDED` and, only if every frozen synthetic acceptance condition passes, `M3_SYNTHETIC_READY`, without performing any real Gate-1 benchmark execution.

**Architecture:** Implement one minimal same-operation synthetic benchmark path using capability-/operation-specific embedding contracts, canonical `space_id` / `representation_id` references, a common benchmark envelope, exact deterministic local ranking, post-ranking evaluation, a closed artifact set, and fail-closed verification. The synthetic path proves protocol validity, provenance, failure accounting, deterministic rebuildability, and invalid-case rejection; it does not select a real model/provider, add a universal Analyzer abstraction, or introduce Gate-2 infrastructure.

**Tech Stack:** Python standard library; `pytest==8.3.3`; UTF-8 canonical JSON/JSONL; SHA-256; exact in-memory cosine scoring only; no network/provider/model/runtime dependency beyond the local Python interpreter used to run tests.

**Spec:** `docs/superpowers/specs/2026-09-13-gate1-representation-capability-benchmark-design.md` at exact approved commit `d39fad8412b904d7d79cad8e15688bd4b348991f`.

## Global Constraints

- Approved specification SHA: `d39fad8412b904d7d79cad8e15688bd4b348991f`.
- Canonical shared-authority SHA used by the approved spec and this plan: `origin/main@b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` unless legitimate advancement is explicitly reconciled before execution.
- Canonical contract binding: `docs/architecture/CANONICAL_CONTRACTS.md` blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.
- Implementation execution is NOT authorized by creation or approval of this plan; a separate owner approval is required before Task 1 begins.
- Current maturity remains `M1_CONTRACTED` until implementation evidence satisfies the frozen acceptance matrix.
- `PROVIDER_CLOUD_EXECUTION = NOT_AUTHORIZED` throughout this plan.
- `CORPUS_AUTHORITY = NOT_ASSIGNED`, `LABEL_REVIEWER_1 = NOT_ASSIGNED`, and `LABEL_REVIEWER_2 = NOT_ASSIGNED`; synthetic fixtures use synthetic identities only.
- Real Gate-1 execution must fail closed unless a future exact validity-bearing Gate-0 terminal milestone/receipt SHA is bound. The current continuation base `865c55c30147eb5320a80b70344f6201f98332f8` must never satisfy that prerequisite.
- No provider/cloud call, credential, network egress, model download/change, protected/archive media, real benchmark, winner selection, Gate promotion, persistent vector service, queue/scheduler, Drive materializer, proxy service, render/edit/QC path, or canonical-main integration is permitted.
- Do not modify `docs/architecture/CANONICAL_CONTRACTS.md` or introduce a rival `space_id`, `representation_id`, or compatibility model.
- Initial synthetic execution covers only the `embedding` operation. Observation, transcription, rerank, provider, and cross-operation adapters are deliberately not implemented.
- Exact/local deterministic ranking is the only planned scoring path. ANN remains out of scope unless a future approved comparison is explicitly ANN-focused.
- Every behavior-changing task follows RED → GREEN → REFACTOR and ends with focused tests plus a scoped commit.
- At execution time, invoke `superpowers:using-git-worktrees` before isolated writer work if a temporary writer worktree is required. The Gate-1 parent/controller remains sole integrator.
- Writer children must have exclusive path ownership or isolated temporary worktrees. Read-only reviewers may share the Gate-1 worktree.
- Portfolio-v1 limits remain binding: at most 2 simultaneous candidate-writer Gate controllers, at most 1 heavy local model/FFmpeg/runtime lease, canonical integration budget 1, serialized Git worktree administration. This plan requires **zero heavy-execution leases**.

---

## 1. Planned repository surface and ownership

The implementation deliberately creates a small Gate-1 surface rather than copying Gate 0 wholesale.

| Area | Planned paths | Responsibility |
| --- | --- | --- |
| dependency lock | `requirements/gate1.lock` | exact test dependency; no provider/model packages |
| canonical serialization | `src/gate1/canonical_json.py` | deterministic JSON/JSONL bytes and SHA-256 scopes |
| contract schemas | `schemas/gate1/registry.json`, `comparison_contract.json`, `capability_descriptor.json`, `policy_decision.json`, `run_manifest.json`, `embedding_result.json`, `ranked_candidate.json`, `judgment.json`, `failure_ledger.json`, `benchmark_report.json`, `synthetic_receipt.json` | closed Gate-1 synthetic artifact/schema namespace |
| runtime contract types | `src/gate1/contracts/types.py` | typed comparison, descriptor, embedding, ranking, judgment, report records |
| semantic validation | `src/gate1/contracts/validator.py` | one-axis/pinned-control, canonical-reference, policy, dependency, artifact-closure checks |
| operation seam | `src/gate1/adapters/embedding.py` | deterministic fake embedding only; `provider_calls == 0` |
| ranking | `src/gate1/ranking.py` | exact cosine, arm-local space compatibility, stable total order; no judgment input |
| evaluation/reporting | `src/gate1/evaluation.py` | synthetic `query_macro_hit_at_k_delta`, validity/outcome separation, coverage/failure semantics |
| artifact publication/checks | `src/gate1/artifacts.py`, `src/gate1/verify.py`, `scripts/verify-gate1.py` | exact 10-file artifact closure, parsing, digest closure, synthetic-only verifier |
| synthetic runner | `src/gate1/synthetic.py` | deterministic checked-in-fixture execution only |
| unit tests | `tests/gate1/unit/` | focused RED/GREEN tests for each module |
| integration tests | `tests/gate1/integration/` | frozen M3 valid/invalid/determinism matrices |
| checked-in fixture | `tests/gate1/fixtures/positive/` plus `tests/gate1/fixtures/README.md` | one authored positive synthetic oracle; invalid cases are cloned and singly mutated |
| certification receipt | `docs/gates/gate1/synthetic-readiness-receipt.md` | post-verification evidence boundary only |
| Gate-local state | `docs/gates/gate1/COORDINATOR_STATE.md` | update maturity only after acceptance evidence exists |

### Exact persisted synthetic artifact closure

A successful synthetic run directory contains exactly these ten files and no others:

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

Fixtures, schemas, test logs, Python bytecode, temporary directories, model files, indexes, vector databases, and caches are never runtime artifacts.

### Planned synthetic comparison

The checked-in positive fixture is a deliberately synthetic same-operation comparison:

- question: `Does synthetic embedding arm-b improve query-macro Hit@1 over synthetic embedding arm-a?`
- estimand: `query_macro_hit_at_k_delta`
- `k = 1`
- changed axis: `space_id`
- operation: `embedding`
- two synthetic arms: `arm-a`, `arm-b`
- two synthetic queries: `q1`, `q2`
- two candidates per query: `c1`, `c2`
- decision rule: `PASS` only when protocol validity is `VALID`, coverage is complete under the frozen fixture, and `delta >= 0.5`
- no real model/provider inference is implied; requested/resolved model fields are `synthetic-fixture` / `NOT_OBSERVED`.

This metric is a fixture-specific implementation choice, not a frozen default for future real Gate-1 comparisons.

---

## 2. Dependency graph and execution order

```text
Task 1 schemas + canonical bytes
  -> Task 2 types + semantic validator
      -> Task 3 fake embedding + exact ranking
          -> Task 4 evaluation + report semantics
              -> Task 5 artifact closure + verifier  [M2 checkpoint]
                  -> Task 6 valid synthetic matrix
                      -> Task 7 invalid synthetic matrix
                          -> Task 8 determinism/rebuildability/tombstone
                              -> Task 9 whole-state certification + receipt [M3 checkpoint]
```

Do not manufacture parallel writer lanes across these dependency edges. Independent read-only review/certification lanes may run in parallel at the M2 and M3 checkpoints.

---

### Task 1: Create the Gate-1 schema namespace and deterministic serialization boundary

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

**Interfaces:**
- Produces `canonical_bytes(value: object) -> bytes`, `canonical_jsonl(records: Iterable[Mapping[str, object]]) -> bytes`, and `sha256_digest(value: object) -> str`.
- Produces the exact `gate1.v1` ten-artifact registry used by every later task.
- Consumes no Gate-1 runtime code.

- [ ] **Step 1: Write the canonical-serialization RED test**

```python
# tests/gate1/unit/test_canonical_json.py
import math
import pytest
from gate1.canonical_json import canonical_bytes, canonical_jsonl, sha256_digest


def test_canonical_bytes_are_sorted_utf8_and_finite():
    assert canonical_bytes({"b": 2, "a": 1}) == b'{"a":1,"b":2}'
    with pytest.raises(ValueError, match="non-finite"):
        canonical_bytes({"x": math.nan})


def test_jsonl_requires_sorted_unique_record_ids():
    rows = ({"record_id": "a", "v": 1}, {"record_id": "b", "v": 2})
    assert canonical_jsonl(rows).endswith(b"\n")
    with pytest.raises(ValueError, match="ordered"):
        canonical_jsonl(tuple(reversed(rows)))
    assert len(sha256_digest({"a": 1})) == 64
```

- [ ] **Step 2: Run the focused test and observe RED**

Run:

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit/test_canonical_json.py -q
```

Expected: import failure because `gate1.canonical_json` does not yet exist.

- [ ] **Step 3: Implement the minimal deterministic serialization helper**

```python
# src/gate1/canonical_json.py
from __future__ import annotations
import hashlib
import json
import math
from collections.abc import Iterable, Mapping
from typing import Any


def _finite(value: Any, path: str = "$") -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"canonical JSON does not permit non-finite numbers at {path}")
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise ValueError(f"canonical JSON object keys must be strings at {path}")
        return {key: _finite(item, f"{path}.{key}") for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_finite(item, f"{path}[{index}]") for index, item in enumerate(value)]
    return value


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(_finite(value), ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def canonical_jsonl(records: Iterable[Mapping[str, Any]]) -> bytes:
    rows = list(records)
    ids = [row.get("record_id") for row in rows]
    if any(not isinstance(item, str) for item in ids):
        raise ValueError("JSONL records require string record_id")
    if ids != sorted(ids):
        raise ValueError("JSONL records must be ordered by record_id")
    if len(ids) != len(set(ids)):
        raise ValueError("JSONL record_id values must be unique")
    return b"".join(canonical_bytes(row) + b"\n" for row in rows)


def sha256_digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()
```

- [ ] **Step 4: Run the canonical test and observe GREEN**

Run the Step 2 command. Expected: PASS.

- [ ] **Step 5: Write the schema-registry RED test**

```python
# tests/gate1/unit/test_schemas.py
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCHEMAS = ROOT / "schemas" / "gate1"
EXPECTED = (
    "comparison_contract.json", "capability_descriptors.jsonl",
    "policy_decisions.jsonl", "run_manifest.json", "embedding_results.jsonl",
    "ranked_candidates.jsonl", "judgments.jsonl", "failure_ledger.json",
    "benchmark_report.json", "synthetic_receipt.json",
)


def _assert_closed(node, path="schema"):
    if isinstance(node, dict):
        if node.get("type") == "object" or "properties" in node:
            assert node.get("additionalProperties") is False, path
        for key, value in node.items():
            _assert_closed(value, f"{path}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            _assert_closed(value, f"{path}[{index}]")


def test_registry_is_exact_closed_ten_artifact_set():
    registry = json.loads((SCHEMAS / "registry.json").read_text())
    assert registry["schema_version"] == "gate1.v1"
    assert tuple(registry["artifacts"]) == EXPECTED
    assert set(registry["schemas"]) == set(EXPECTED)
    for artifact in EXPECTED:
        schema = json.loads((SCHEMAS / registry["schemas"][artifact]).read_text())
        assert schema["required"]
        _assert_closed(schema, artifact)
```

- [ ] **Step 6: Run schema test and observe RED**

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit/test_schemas.py -q
```

Expected: missing registry/schema files.

- [ ] **Step 7: Create `requirements/gate1.lock` and the closed schemas**

`requirements/gate1.lock` must contain exactly:

```text
# Gate-1 synthetic scaffolding exact test dependency; no runtime/provider packages.
pytest==8.3.3
```

`schemas/gate1/registry.json` must declare the ten artifact owners above and map JSONL artifact names to their singular record schemas. The per-comparison schema must require at least:

```json
{
  "required": [
    "schema_version", "comparison_id", "execution_mode", "question", "estimand",
    "changed_axis", "pinned_controls", "arm_ids", "operation", "primary_metric",
    "decision_rule", "validity_rules", "dependency_refs", "policy_eligibility",
    "tie_rule", "retry_policy", "resource_budget", "owner_approval_ref"
  ],
  "additionalProperties": false
}
```

`capability_descriptor.json` must require canonical-reference fields including `space_id`, `representation_id`, `operation`, `input_mode`, `provider_family`, `requested_model`, `resolved_backend`, `config_digest`, and `policy_decision_id`; it must not define a second compatibility ID.

`benchmark_report.json` must use canonical benchmark states only: `PLANNED`, `VALID`, `INVALID_PROTOCOL`, `PASS`, `FAIL`, `NOT_RUN`. It must carry conclusion text separately from `benchmark_status`.

Every schema object must use `additionalProperties: false`.

- [ ] **Step 8: Run both Task-1 test files**

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit/test_canonical_json.py tests/gate1/unit/test_schemas.py -q
```

Expected: PASS.

- [ ] **Step 9: Review and commit Task 1**

Review specifically for accidental provider endpoints, provider SDK dependencies, task-family taxonomy fields, rival compatibility IDs, or schema fields that claim real runtime evidence.

```bash
git add requirements/gate1.lock src/gate1 schemas/gate1 tests/gate1/unit/test_canonical_json.py tests/gate1/unit/test_schemas.py
git commit -m "feat(gate1): add synthetic contract schemas"
```

---

### Task 2: Implement typed projections and fail-closed comparison validation

**Files:**
- Create: `src/gate1/contracts/__init__.py`
- Create: `src/gate1/contracts/types.py`
- Create: `src/gate1/contracts/validator.py`
- Create: `tests/gate1/unit/test_contract_validator.py`

**Interfaces:**
- Produces `ComparisonContract`, `CapabilityDescriptor`, `PolicyDecision`, `EmbeddingResult`, `RankedCandidate`, `Judgment`, `BenchmarkReport` dataclasses.
- Produces `validate_comparison(contract, descriptors, policies) -> None`.
- Produces `ContractError(ValueError)`.
- Task 3 consumes `EmbeddingResult` and validated descriptors; Task 4 consumes `ComparisonContract`, `RankedCandidate`, `Judgment`.

- [ ] **Step 1: Write RED tests for synthetic-vs-real dependency behavior and one-axis validation**

```python
# tests/gate1/unit/test_contract_validator.py
import pytest
from gate1.contracts.types import ComparisonContract, CapabilityDescriptor, PolicyDecision
from gate1.contracts.validator import ContractError, validate_comparison


def descriptor(arm_id: str, space_id: str) -> CapabilityDescriptor:
    return CapabilityDescriptor(
        arm_id=arm_id, capability_revision="synthetic.v1", provider_family="LOCAL_SYNTHETIC",
        operation="embedding", input_mode="synthetic_vectors", requested_model="synthetic-fixture",
        resolved_backend="NOT_OBSERVED", runtime_revision="NOT_OBSERVED",
        config_digest="a" * 64, space_id=space_id,
        representation_id=f"rep-{arm_id}", policy_decision_id="policy-local",
        window_profile_digest="b" * 64, metric="COSINE", normalization="L2",
    )


def contract(mode="SYNTHETIC", gate0_sha=None) -> ComparisonContract:
    return ComparisonContract(
        comparison_id="cmp-1", execution_mode=mode,
        question="Does arm-b improve synthetic Hit@1 over arm-a?",
        estimand="query_macro_hit_at_k_delta", changed_axis="space_id",
        pinned_controls={"operation": "embedding", "input_mode": "synthetic_vectors",
                         "window_profile_digest": "b" * 64, "metric": "COSINE",
                         "normalization": "L2"},
        arm_ids=("arm-a", "arm-b"), operation="embedding",
        primary_metric={"metric_id": "query_macro_hit_at_k_delta", "k": 1},
        decision_rule={"min_delta": 0.5, "require_complete_coverage": True},
        validity_rules={"single_changed_axis": True, "label_firewall": True},
        dependency_refs={"canonical_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
                         "gate0_terminal_sha": gate0_sha},
        policy_eligibility={"arm-a": "policy-local", "arm-b": "policy-local"},
        tie_rule="score_desc_candidate_id_bytes_asc", retry_policy="NONE",
        resource_budget={"provider_calls": 0, "network_egress_bytes": 0},
        owner_approval_ref="spec:d39fad8412b904d7d79cad8e15688bd4b348991f",
    )


def test_synthetic_mode_allows_missing_gate0_terminal_sha():
    validate_comparison(contract(), [descriptor("arm-a", "space-a"), descriptor("arm-b", "space-b")],
                        [PolicyDecision("policy-local", "ALLOW", "LOCAL_SYNTHETIC")])


def test_real_mode_requires_exact_gate0_terminal_sha():
    with pytest.raises(ContractError, match="Gate-0 terminal evidence SHA"):
        validate_comparison(contract(mode="REAL"), [descriptor("arm-a", "space-a"), descriptor("arm-b", "space-b")],
                            [PolicyDecision("policy-local", "ALLOW", "LOCAL_SYNTHETIC")])


def test_only_declared_axis_may_differ():
    bad = descriptor("arm-b", "space-b")
    bad = bad.__class__(**{**bad.__dict__, "metric": "DOT"})
    with pytest.raises(ContractError, match="pinned control metric"):
        validate_comparison(contract(), [descriptor("arm-a", "space-a"), bad],
                            [PolicyDecision("policy-local", "ALLOW", "LOCAL_SYNTHETIC")])
```

- [ ] **Step 2: Run and observe RED**

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit/test_contract_validator.py -q
```

Expected: import failure.

- [ ] **Step 3: Implement frozen dataclasses and benchmark namespace**

The core types must use these field names/signatures:

```python
# src/gate1/contracts/types.py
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
    representation_id: str
    policy_decision_id: str
    window_profile_digest: str
    metric: str
    normalization: str

@dataclass(frozen=True)
class PolicyDecision:
    policy_decision_id: str
    decision: str
    processing_boundary: str
```

Add the remaining Task-3/4 records with explicit fields rather than generic payload unions.

- [ ] **Step 4: Implement `validate_comparison` minimally**

```python
# src/gate1/contracts/validator.py
class ContractError(ValueError):
    pass


def validate_comparison(contract, descriptors, policies):
    by_arm = {item.arm_id: item for item in descriptors}
    if set(by_arm) != set(contract.arm_ids) or len(by_arm) != 2:
        raise ContractError("comparison requires exactly the declared two arms")
    if contract.execution_mode not in {"SYNTHETIC", "REAL"}:
        raise ContractError("invalid execution mode")
    if contract.execution_mode == "REAL" and not contract.dependency_refs.get("gate0_terminal_sha"):
        raise ContractError("real execution requires exact Gate-0 terminal evidence SHA")
    if contract.operation != "embedding" or any(d.operation != contract.operation for d in by_arm.values()):
        raise ContractError("operation mismatch")
    if contract.changed_axis != "space_id":
        raise ContractError("synthetic v1 supports only declared space_id axis")
    if by_arm[contract.arm_ids[0]].space_id == by_arm[contract.arm_ids[1]].space_id:
        raise ContractError("declared changed axis did not change")
    for field, expected in contract.pinned_controls.items():
        for descriptor in by_arm.values():
            if getattr(descriptor, field) != expected:
                raise ContractError(f"pinned control {field} mismatch")
    policy_map = {p.policy_decision_id: p for p in policies}
    for arm_id in contract.arm_ids:
        policy_id = contract.policy_eligibility.get(arm_id)
        policy = policy_map.get(policy_id)
        if policy is None or policy.decision != "ALLOW" or policy.processing_boundary != "LOCAL_SYNTHETIC":
            raise ContractError(f"arm {arm_id} lacks eligible synthetic policy")
```

- [ ] **Step 5: Add tests for canonical contract blob, forbidden continuation SHA, duplicate arm IDs, and `NOT_OBSERVED` provider fields**

Explicitly assert that `865c55c30147eb5320a80b70344f6201f98332f8` is rejected if supplied as `gate0_terminal_sha` in `REAL` mode. The validator should accept `resolved_backend="NOT_OBSERVED"` in synthetic mode and never upgrade it.

- [ ] **Step 6: Run Task-2 tests**

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit/test_contract_validator.py tests/gate1/unit/test_schemas.py -q
```

Expected: PASS.

- [ ] **Step 7: Review and commit Task 2**

```bash
git add src/gate1/contracts tests/gate1/unit/test_contract_validator.py
git commit -m "feat(gate1): validate comparison contracts"
```

---

### Task 3: Add the synthetic embedding seam and exact deterministic ranking

**Files:**
- Create: `src/gate1/adapters/__init__.py`
- Create: `src/gate1/adapters/embedding.py`
- Create: `src/gate1/ranking.py`
- Create: `tests/gate1/unit/test_embedding_ranking.py`

**Interfaces:**
- Produces `FakeEmbeddingAdapter.embed(arm_id, space_id, kind, key) -> EmbeddingResult`.
- Produces `rank_arm(query: EmbeddingResult, candidates: Sequence[EmbeddingResult]) -> tuple[RankedCandidate, ...]`.
- Ranking accepts no gold/judgment argument.
- Task 4 consumes `RankedCandidate` tuples.

- [ ] **Step 1: Write RED tests for zero provider calls, arm-local spaces, exact cosine, stable ties, and label firewall**

```python
# tests/gate1/unit/test_embedding_ranking.py
import inspect
import pytest
from gate1.adapters.embedding import FakeEmbeddingAdapter
from gate1.ranking import RankingError, rank_arm


def test_fake_adapter_is_local_and_provider_free():
    adapter = FakeEmbeddingAdapter({("arm-a", "q1"): (1.0, 0.0)})
    result = adapter.embed("arm-a", "space-a", "query", "q1")
    assert result.vector == (1.0, 0.0)
    assert result.space_id == "space-a"
    assert adapter.provider_calls == 0


def test_rank_arm_uses_exact_cosine_and_candidate_byte_tie_break():
    adapter = FakeEmbeddingAdapter({
        ("arm-a", "q1"): (1.0, 0.0),
        ("arm-a", "c2"): (1.0, 0.0),
        ("arm-a", "c1"): (1.0, 0.0),
    })
    query = adapter.embed("arm-a", "space-a", "query", "q1")
    rows = [adapter.embed("arm-a", "space-a", "candidate", "c2"),
            adapter.embed("arm-a", "space-a", "candidate", "c1")]
    ranked = rank_arm(query, rows)
    assert [row.candidate_id for row in ranked] == ["c1", "c2"]


def test_ranker_rejects_cross_space_vectors():
    adapter = FakeEmbeddingAdapter({("arm-a", "q1"): (1.0, 0.0), ("arm-a", "c1"): (1.0, 0.0)})
    query = adapter.embed("arm-a", "space-a", "query", "q1")
    candidate = adapter.embed("arm-a", "space-b", "candidate", "c1")
    with pytest.raises(RankingError, match="space"):
        rank_arm(query, [candidate])


def test_ranker_has_no_gold_or_judgment_parameter():
    names = inspect.signature(rank_arm).parameters
    assert "gold" not in names and "judgments" not in names and "labels" not in names
```

- [ ] **Step 2: Run and observe RED**

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit/test_embedding_ranking.py -q
```

- [ ] **Step 3: Implement the fake adapter with no provider/network/model path**

```python
# src/gate1/adapters/embedding.py
class FakeEmbeddingAdapter:
    def __init__(self, vectors):
        self._vectors = dict(vectors)
        self.provider_calls = 0

    def embed(self, arm_id, space_id, kind, key):
        vector = self._vectors.get((arm_id, key))
        status = "SUCCESS" if vector is not None else "FAILED"
        return EmbeddingResult(
            record_id=f"emb-{arm_id}-{kind}-{key}", arm_id=arm_id,
            space_id=space_id, representation_id=f"rep-{arm_id}-{key}",
            query_id=key if kind == "query" else None,
            candidate_id=key if kind == "candidate" else None,
            kind=kind, vector=None if vector is None else tuple(float(v) for v in vector),
            provider_status=status,
            resolved_backend="NOT_OBSERVED", failure_reason=None if vector is not None else "MISSING_FAKE_VECTOR",
        )
```

Do not import `requests`, `urllib.request`, provider SDKs, model loaders, ANN libraries, or Gate-0 runtime modules.

- [ ] **Step 4: Implement `rank_arm` with finite normalized vectors and stable total order**

Use cosine scoring only within the same `arm_id` and `space_id`; reject zero/non-finite/non-normalized vectors. Tie key is `(-score, candidate_id.encode("utf-8"))`.

- [ ] **Step 5: Run the focused tests and add non-finite/zero/failed-row cases**

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit/test_embedding_ranking.py -q
```

Expected: PASS.

- [ ] **Step 6: Run a static prohibited-import check**

```bash
python - <<'PY'
from pathlib import Path
text = "\n".join(p.read_text() for p in Path("src/gate1").rglob("*.py"))
for token in ("requests", "urllib.request", "google.generativeai", "boto3", "qdrant", "lancedb"):
    assert token not in text, token
print("gate1_provider_surface=ABSENT")
PY
```

- [ ] **Step 7: Review and commit Task 3**

```bash
git add src/gate1/adapters src/gate1/ranking.py tests/gate1/unit/test_embedding_ranking.py
git commit -m "feat(gate1): add synthetic embedding ranking"
```

---

### Task 4: Implement post-ranking evaluation, failure accounting, and report projection

**Files:**
- Create: `src/gate1/evaluation.py`
- Create: `tests/gate1/unit/test_evaluation_reporting.py`

**Interfaces:**
- Produces `evaluate_comparison(contract, rankings_by_arm, judgments, failures) -> BenchmarkReport`.
- The only implemented synthetic metric is `query_macro_hit_at_k_delta`.
- `BenchmarkReport.benchmark_status` uses the canonical namespace; broader-study/winner wording lives only in `conclusion`.

- [ ] **Step 1: Write RED tests for PASS, valid quality FAIL, partial coverage, and invalid-protocol precedence**

```python
# tests/gate1/unit/test_evaluation_reporting.py
from gate1.evaluation import evaluate_comparison


def test_valid_synthetic_delta_passes_only_when_rule_is_met(valid_contract, rankings, judgments):
    report = evaluate_comparison(valid_contract, rankings, judgments, failures=())
    assert report.validity == "VALID"
    assert report.benchmark_status == "PASS"
    assert report.primary_value == 0.5
    assert "winner" not in report.benchmark_status.lower()


def test_valid_quality_failure_is_fail_not_invalid(valid_contract, tied_rankings, judgments):
    report = evaluate_comparison(valid_contract, tied_rankings, judgments, failures=())
    assert report.validity == "VALID"
    assert report.benchmark_status == "FAIL"


def test_partial_coverage_is_retained_and_cannot_silently_drop_rows(valid_contract, partial_rankings, judgments):
    report = evaluate_comparison(valid_contract, partial_rankings, judgments, failures=("arm-b:q2",))
    assert report.coverage["omitted"] == 1
    assert report.benchmark_status == "FAIL"


def test_invalidity_absorbs_outcome(valid_contract, rankings, judgments):
    contract = valid_contract.__class__(**{**valid_contract.__dict__, "validity_rules": {"forced_invalid": True}})
    report = evaluate_comparison(contract, rankings, judgments, failures=())
    assert report.benchmark_status == "INVALID_PROTOCOL"
    assert report.conclusion == "comparison invalid; no outcome claim permitted"
```

Test fixtures in this file are small Python objects, not persisted run artifacts.

- [ ] **Step 2: Run and observe RED**

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit/test_evaluation_reporting.py -q
```

- [ ] **Step 3: Implement judgment joins only after rankings exist**

The evaluation function must accept `rankings_by_arm` and `judgments`; it must never call the ranker or adapter itself. Judgment identity is `(query_id, candidate_id)` and relevance is boolean for the synthetic fixture.

For each query and arm, `Hit@k = 1` when any relevant candidate is ranked `<= k`; otherwise `0`. `query_macro_hit_at_k_delta = mean(hit_arm_b - hit_arm_a)` over the frozen query set.

- [ ] **Step 4: Implement outcome precedence**

```python
if validity != "VALID":
    status = "INVALID_PROTOCOL"
elif coverage_complete is False and contract.decision_rule["require_complete_coverage"]:
    status = "FAIL"
elif primary_value >= float(contract.decision_rule["min_delta"]):
    status = "PASS"
else:
    status = "FAIL"
```

`PASS` is a synthetic protocol outcome only; it is not a model/provider winner and must not alter Gate maturity by itself.

- [ ] **Step 5: Run Task-4 tests**

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit/test_evaluation_reporting.py -q
```

Expected: PASS.

- [ ] **Step 6: Review and commit Task 4**

```bash
git add src/gate1/evaluation.py tests/gate1/unit/test_evaluation_reporting.py
git commit -m "feat(gate1): add synthetic benchmark evaluation"
```

---

### Task 5: Enforce the closed artifact graph and create the synthetic-only verifier

**Files:**
- Create: `src/gate1/artifacts.py`
- Create: `src/gate1/verify.py`
- Create: `scripts/verify-gate1.py`
- Create: `tests/gate1/unit/test_artifact_verifier.py`

**Interfaces:**
- Produces `ARTIFACT_FILENAMES` as the exact ten-file tuple from Section 1.
- Produces `load_artifact_root(path: Path) -> dict[str, object]`.
- Produces `verify_artifact_set(candidate: Mapping[str, object], *, mode: str) -> None`.
- `scripts/verify-gate1.py --schemas`, `--synthetic-only`, `--candidate-root PATH`, and `--m2` are stable CLI surfaces.

- [ ] **Step 1: Write RED tests for exact closure, digest/reference checks, real-mode block, and no-provider scan**

```python
# tests/gate1/unit/test_artifact_verifier.py
import subprocess
import sys
from pathlib import Path
import pytest
from gate1.verify import ARTIFACT_FILENAMES, VerificationError, verify_artifact_set


def test_artifact_set_is_exactly_ten_files(valid_artifacts):
    verify_artifact_set(valid_artifacts, mode="SYNTHETIC")
    with pytest.raises(VerificationError, match="exactly 10"):
        verify_artifact_set({**valid_artifacts, "extra.json": {}}, mode="SYNTHETIC")


def test_real_mode_fails_without_terminal_gate0_sha(valid_artifacts):
    with pytest.raises(VerificationError, match="Gate-0 terminal"):
        verify_artifact_set(valid_artifacts, mode="REAL")


def test_cli_reports_m2_checks(tmp_path):
    root = Path(__file__).resolve().parents[3]
    result = subprocess.run([sys.executable, str(root / "scripts/verify-gate1.py"), "--schemas", "--synthetic-only"],
                            cwd=root, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
    assert "schemas=PASS" in result.stdout
    assert "synthetic_only=PASS" in result.stdout
```

- [ ] **Step 2: Run and observe RED**

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit/test_artifact_verifier.py -q
```

- [ ] **Step 3: Implement exact artifact loading and cross-file validation**

`verify_artifact_set` must verify at least:

- exact ten-file closure;
- `comparison_id`, `run_id`, `arm_id`, policy references, and artifact digests resolve consistently;
- `comparison_contract.json.dependency_refs.canonical_contract_blob == c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`;
- `execution_mode == SYNTHETIC` permits null Gate-0 terminal SHA;
- `execution_mode == REAL` requires a 40-hex SHA and rejects `865c55c30147eb5320a80b70344f6201f98332f8`;
- all synthetic policies are `ALLOW` and `LOCAL_SYNTHETIC`;
- all provider/backend runtime facts remain `NOT_OBSERVED`;
- ranking rows reference only declared arm-local space/representation identities;
- report status is `INVALID_PROTOCOL` whenever validity is false;
- receipt states `real_benchmark_executed=false`, `provider_calls=0`, `network_egress_bytes=0`, `winner_observed=false`.

- [ ] **Step 4: Implement static verifier flags**

`scripts/verify-gate1.py` must import only Gate-1 modules and standard library. `--synthetic-only` scans `src/gate1` and fails if it finds provider SDK/network-client tokens or model-loading paths. It also rejects tracked `models/`, `vectors/`, `indexes/`, `runtime_artifacts/`, or credentials under Gate-1 paths.

- [ ] **Step 5: Run complete M2 unit suite**

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit -q
python scripts/verify-gate1.py --schemas --synthetic-only
```

Expected: all PASS.

- [ ] **Step 6: M2 review checkpoint**

Before any M2 maturity statement, run **three independent read-only certifier lanes** from the same frozen candidate SHA if Harness subagent capability is available. Each certifier checks the union of M2-01…M2-10 against the spec. Parent resolves the union once. No second remediation generation unless a concrete blocker remains.

If all M2 rows are evidenced, the Gate-1 controller may record `M2_SCAFFOLDED`; otherwise remain `M1_CONTRACTED`.

- [ ] **Step 7: Commit Task 5**

```bash
git add src/gate1/artifacts.py src/gate1/verify.py scripts/verify-gate1.py tests/gate1/unit/test_artifact_verifier.py
git commit -m "feat(gate1): verify synthetic artifact closure"
```

---

### Task 6: Build the authored positive fixture and exercise all valid M3 cases V01–V05

**Files:**
- Create: `src/gate1/synthetic.py`
- Create: `tests/gate1/fixtures/README.md`
- Create: `tests/gate1/fixtures/positive/comparison_contract.json`
- Create: `tests/gate1/fixtures/positive/capability_descriptors.jsonl`
- Create: `tests/gate1/fixtures/positive/policy_decisions.jsonl`
- Create: `tests/gate1/fixtures/positive/run_manifest.json`
- Create: `tests/gate1/fixtures/positive/embedding_results.jsonl`
- Create: `tests/gate1/fixtures/positive/ranked_candidates.jsonl`
- Create: `tests/gate1/fixtures/positive/judgments.jsonl`
- Create: `tests/gate1/fixtures/positive/failure_ledger.json`
- Create: `tests/gate1/fixtures/positive/benchmark_report.json`
- Create: `tests/gate1/fixtures/positive/synthetic_receipt.json`
- Create: `tests/gate1/integration/test_valid_synthetic_cases.py`

**Interfaces:**
- Produces `run_synthetic_fixture(input_root: Path, output_root: Path) -> Path`.
- The checked-in fixture is an authored oracle; code under test must not regenerate the expected oracle before comparison.

- [ ] **Step 1: Author the positive fixture contract and vectors**

Use two queries and two candidates. Arm A is intentionally weaker; Arm B improves one query, yielding `delta = 0.5` at `k=1`.

Example vectors:

```python
vectors = {
    ("arm-a", "q1"): (1.0, 0.0), ("arm-a", "q2"): (0.0, 1.0),
    ("arm-a", "c1"): (1.0, 0.0), ("arm-a", "c2"): (0.0, 1.0),
    ("arm-b", "q1"): (1.0, 0.0), ("arm-b", "q2"): (0.0, 1.0),
    ("arm-b", "c1"): (1.0, 0.0), ("arm-b", "c2"): (0.0, 1.0),
}
```

Judgments are query-specific so Arm A's tie/order causes one miss while Arm B's authored ranking oracle produces both hits. The fixture must preserve each arm's distinct canonical `space_id` and never cross-score vectors between spaces.

- [ ] **Step 2: Write RED integration tests for M3-V01…V05**

```python
# tests/gate1/integration/test_valid_synthetic_cases.py

def test_v01_same_operation_one_axis_positive_fixture(positive_root):
    report = verify_and_read_report(positive_root)
    assert report["validity"] == "VALID"
    assert report["benchmark_status"] == "PASS"


def test_v02_exact_tie_has_stable_non_superiority_conclusion(tie_root):
    report = verify_and_read_report(tie_root)
    assert report["primary_value"] == 0.0
    assert report["benchmark_status"] == "FAIL"
    assert report["conclusion"] == "no synthetic advantage under frozen rule"


def test_v03_partial_coverage_is_visible(partial_root):
    report = verify_and_read_report(partial_root)
    assert report["coverage"]["omitted"] == 1
    assert report["benchmark_status"] == "FAIL"


def test_v04_quality_failure_is_valid_negative_evidence(quality_fail_root):
    report = verify_and_read_report(quality_fail_root)
    assert report["validity"] == "VALID"
    assert report["benchmark_status"] == "FAIL"


def test_v05_resource_failure_is_valid_negative_evidence(resource_fail_root):
    report = verify_and_read_report(resource_fail_root)
    assert report["validity"] == "VALID"
    assert report["benchmark_status"] == "FAIL"
    assert report["failure_class"] == "RESOURCE_OPERABILITY"
```

Variant roots are built by cloning the authored positive fixture into `tmp_path` and changing only the fields required by each case.

- [ ] **Step 3: Run and observe RED**

```bash
PYTHONPATH=src python -m pytest tests/gate1/integration/test_valid_synthetic_cases.py -q
```

- [ ] **Step 4: Implement `run_synthetic_fixture` minimally**

The function loads the frozen comparison/descriptors/policies, validates them, uses `FakeEmbeddingAdapter`, ranks each arm, then and only then loads judgments and calls evaluation. It writes the exact ten output files using canonical serialization and refuses any output path outside its supplied output root.

- [ ] **Step 5: Run V01–V05 and the unit suite**

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit tests/gate1/integration/test_valid_synthetic_cases.py -q
```

Expected: PASS.

- [ ] **Step 6: Commit Task 6**

```bash
git add src/gate1/synthetic.py tests/gate1/fixtures tests/gate1/integration/test_valid_synthetic_cases.py
git commit -m "test(gate1): exercise valid synthetic benchmark cases"
```

---

### Task 7: Implement the complete frozen invalid-protocol matrix M3-I01…M3-I10

**Files:**
- Create: `tests/gate1/integration/test_invalid_synthetic_cases.py`
- Modify only if a RED case exposes missing fail-closed behavior: `src/gate1/contracts/validator.py`, `src/gate1/verify.py`, `src/gate1/evaluation.py`

**Interfaces:**
- Each invalid case clones the positive fixture to `tmp_path`, mutates one cause, and asserts rejection.
- No separate checked-in invalid fixture hierarchy is created.

- [ ] **Step 1: Write one parametrized RED test covering all ten frozen invalid cases**

The mutation table is exact:

| ID | Mutation | Expected rejection |
| --- | --- | --- |
| I01 | change `space_id` and `window_profile_digest` while declaring only `space_id` changed | multiple/pinned-axis violation |
| I02 | remove `metric` from `pinned_controls` or silently alter one arm metric | pinned-control mismatch |
| I03 | set synthetic split provenance to overlapping `source_revision_id` across frozen train/eval roles | source-disjointness violation |
| I04 | inject `judgments` argument/data into arm/ranking input manifest | label-firewall violation |
| I05 | set candidate embedding `space_id` different from its query embedding within one arm | incompatible-space violation |
| I06 | remove required `config_digest` or corrupt an artifact digest/reference | provenance/identity violation |
| I07 | change one policy decision to `DENY` / `EXPIRED` / `REVOKED` | policy eligibility violation |
| I08 | change `resolved_backend` from `NOT_OBSERVED` to an unmeasured concrete provider/model string | synthetic evidence-upgrade violation |
| I09 | alter metric threshold/tie/retry/arm config after the run manifest's frozen digest | post-freeze mutation violation |
| I10 | set report status to `PASS` while validity is `INVALID_PROTOCOL` or remove a required failure/coverage row | invalid outcome precedence |

Representative test shape:

```python
import pytest
from gate1.verify import VerificationError, verify_path

@pytest.mark.parametrize("case_id", [f"I{i:02d}" for i in range(1, 11)])
def test_invalid_matrix_fails_closed(case_id, mutated_case_root):
    root = mutated_case_root(case_id)
    with pytest.raises(VerificationError):
        verify_path(root, mode="SYNTHETIC")
```

- [ ] **Step 2: Run and observe at least one RED for every missing rule**

```bash
PYTHONPATH=src python -m pytest tests/gate1/integration/test_invalid_synthetic_cases.py -q
```

Do not patch all failures at once. For each failing case, identify the single missing validator boundary, add the smallest implementation, then rerun that exact case.

- [ ] **Step 3: Implement fail-closed checks until all I01–I10 pass**

Keep each check at the earliest authoritative layer: comparison definition in `contracts/validator.py`; artifact/digest/closure/evidence-upgrade checks in `verify.py`; status precedence in `evaluation.py`.

- [ ] **Step 4: Run the whole M3 invalid matrix plus valid cases**

```bash
PYTHONPATH=src python -m pytest tests/gate1/integration/test_valid_synthetic_cases.py tests/gate1/integration/test_invalid_synthetic_cases.py -q
```

Expected: PASS.

- [ ] **Step 5: Commit Task 7**

```bash
git add tests/gate1/integration/test_invalid_synthetic_cases.py src/gate1/contracts/validator.py src/gate1/verify.py src/gate1/evaluation.py
git commit -m "test(gate1): reject frozen invalid protocol matrix"
```

---

### Task 8: Prove determinism, rebuildability, and tombstone behavior (M3-V06/V07)

**Files:**
- Modify: `src/gate1/artifacts.py`
- Modify: `src/gate1/synthetic.py`
- Create: `tests/gate1/integration/test_determinism_rebuildability.py`

**Interfaces:**
- Produces `identity_digest_map(root: Path) -> Mapping[str, str]` for identity-relevant normalized outputs.
- Produces `rebuildability_status(root: Path) -> str` returning `EXACT_REBUILD_AVAILABLE` or `EXACT_REBUILD_UNAVAILABLE`.

- [ ] **Step 1: Write RED tests for two-run identity and tombstone refusal**

```python
# tests/gate1/integration/test_determinism_rebuildability.py

def test_v06_identical_frozen_inputs_rebuild_to_identical_identity_digests(tmp_path, positive_input):
    first = run_synthetic_fixture(positive_input, tmp_path / "run-a")
    second = run_synthetic_fixture(positive_input, tmp_path / "run-b")
    assert identity_digest_map(first) == identity_digest_map(second)
    assert read_report(first)["primary_value"] == read_report(second)["primary_value"]


def test_v07_tombstone_refuses_exact_rebuild_claim(tmp_path, positive_input):
    run = run_synthetic_fixture(positive_input, tmp_path / "run")
    remove_rebuild_required_embedding_payload(run)
    write_permitted_tombstone(run, artifact="embedding_results.jsonl")
    assert rebuildability_status(run) == "EXACT_REBUILD_UNAVAILABLE"
    assert tombstone_contains_secret_or_locator(run) is False
```

- [ ] **Step 2: Run and observe RED**

```bash
PYTHONPATH=src python -m pytest tests/gate1/integration/test_determinism_rebuildability.py -q
```

- [ ] **Step 3: Define normalized identity scope**

Identity comparison includes:

- candidate identities/eligibility;
- coverage accounting;
- rank order under the declared tie rule;
- primary estimand value;
- validity/outcome state;
- canonical artifact payload digests.

It explicitly excludes wall-clock duration, process IDs, temporary paths, filesystem mtimes, and measured resource observations.

- [ ] **Step 4: Implement tombstone behavior**

A tombstone preserves only permitted artifact ID/type/digest/provenance and availability state. It must not preserve provider credential material, source locator, filesystem path, or secret-bearing environment data. Once a rebuild-required artifact is unavailable, the verifier must reject `exact_rebuildability=true`.

- [ ] **Step 5: Run determinism/rebuildability plus full Gate-1 tests**

```bash
PYTHONPATH=src python -m pytest tests/gate1 -q
python scripts/verify-gate1.py --schemas --synthetic-only
```

Expected: PASS.

- [ ] **Step 6: Commit Task 8**

```bash
git add src/gate1/artifacts.py src/gate1/synthetic.py tests/gate1/integration/test_determinism_rebuildability.py
git commit -m "test(gate1): prove synthetic determinism and rebuildability"
```

---

### Task 9: Whole-state M3 certification, receipt, and Gate-local maturity update

**Files:**
- Create: `tests/gate1/integration/test_end_to_end_synthetic.py`
- Create: `docs/gates/gate1/synthetic-readiness-receipt.md`
- Modify conditionally after verification: `docs/gates/gate1/COORDINATOR_STATE.md`

**Interfaces:**
- No new runtime interface.
- Produces durable evidence that the approved M2/M3 matrices were satisfied on one exact candidate SHA.

- [ ] **Step 1: Write the final end-to-end RED test**

```python
# tests/gate1/integration/test_end_to_end_synthetic.py

def test_full_positive_fixture_passes_all_frozen_boundaries(tmp_path, positive_input):
    root = run_synthetic_fixture(positive_input, tmp_path / "certified")
    verify_path(root, mode="SYNTHETIC")
    receipt = read_receipt(root)
    assert receipt["spec_sha"] == "d39fad8412b904d7d79cad8e15688bd4b348991f"
    assert receipt["canonical_contract_blob"] == "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b"
    assert receipt["real_benchmark_executed"] is False
    assert receipt["provider_calls"] == 0
    assert receipt["network_egress_bytes"] == 0
    assert receipt["winner_observed"] is False
    assert receipt["real_model_provider_claims"] == "NOT_OBSERVED"
```

- [ ] **Step 2: Run and observe RED if receipt evidence is incomplete**

```bash
PYTHONPATH=src python -m pytest tests/gate1/integration/test_end_to_end_synthetic.py -q
```

- [ ] **Step 3: Complete only missing receipt fields; do not add new capability**

The synthetic receipt must include:

```json
{
  "spec_sha": "d39fad8412b904d7d79cad8e15688bd4b348991f",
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

- [ ] **Step 4: Run deterministic/static checks before certifier agents**

```bash
PYTHONPATH=src python -m pytest tests/gate1 -q
python scripts/verify-gate1.py --schemas --synthetic-only --m2
python -m compileall -q src/gate1 tests/gate1 scripts/verify-gate1.py
```

Also run a tracked-secret scan and `git diff --check`.

- [ ] **Step 5: Freeze candidate SHA and dispatch three independent read-only M3 certifier lanes**

All three certifiers start from the same frozen candidate SHA and independently check:

- M2-01…M2-10;
- M3-V01…V07;
- M3-I01…I10;
- determinism requirements;
- M3 evidence-boundary receipt fields;
- prohibited-scope absence;
- no shared-contract change.

Parent unions findings, runs deterministic checks again after any justified remediation, and permits at most one remediation/certification generation unless separately authorized.

- [ ] **Step 6: Write `docs/gates/gate1/synthetic-readiness-receipt.md` only after certification passes**

The receipt records:

- certified candidate SHA;
- exact test/verifier commands and exit codes;
- spec SHA and canonical authority SHA;
- canonical contract blob;
- M2/M3 matrix row-by-row PASS table;
- three certifier dispositions;
- explicit `NOT_OBSERVED` real model/provider claims;
- explicit zero provider calls/network egress/protected-media/model-download evidence from the synthetic test surface;
- statement that no Gate promotion occurred and no real benchmark was run.

- [ ] **Step 7: Update Gate-local maturity only if the receipt proves every frozen row**

Modify `docs/gates/gate1/COORDINATOR_STATE.md` from `M1_CONTRACTED` to `M3_SYNTHETIC_READY` only if both M2 and M3 matrices are fully evidenced. If M2 passes but M3 does not, record `M2_SCAFFOLDED`. If any M2 row fails, retain `M1_CONTRACTED`.

Do not update canonical `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`; global reconciliation remains independently owned.

- [ ] **Step 8: Commit Task 9 evidence**

```bash
git add tests/gate1/integration/test_end_to_end_synthetic.py docs/gates/gate1/synthetic-readiness-receipt.md docs/gates/gate1/COORDINATOR_STATE.md
git commit -m "docs(gate1): certify synthetic readiness"
```

- [ ] **Step 9: Final verification-before-completion**

Re-run the exact Step-4 commands against the committed head. Confirm the Gate controller branch is the only target; do not merge to `main`. Report candidate and closeout SHAs separately if documentation follows certification.

---

## 3. Frozen M2 acceptance matrix → task/test coverage

| Matrix row | Implementation task | Primary evidence |
| --- | --- | --- |
| M2-01 Gate-1 namespace, no shared-contract mutation | T1, T9 | `schemas/gate1/`, `src/gate1/`; git diff proves no canonical contract edit |
| M2-02 machine-readable per-comparison schema | T1, T2 | `comparison_contract.json`; `test_schemas.py`; validator tests |
| M2-03 descriptor projections, no rival compatibility model | T1, T2 | `capability_descriptor.json`; canonical blob assertion; validator tests |
| M2-04 operation-specific result + common envelope | T1, T3 | `embedding_result.json`; typed records; fake adapter tests |
| M2-05 fail-closed eligibility validator | T2, T5 | `test_contract_validator.py`; `test_artifact_verifier.py` |
| M2-06 synthetic mode zero provider/network/model dependency | T3, T5, T9 | fake adapter `provider_calls==0`; static scan; receipt |
| M2-07 no gold/judgment input path in arm/ranking code | T3, T6, T7 | signature test; ordering of synthetic runner; I04 |
| M2-08 benchmark status separate from conclusion; invalid cannot PASS | T1, T4, T7 | report schema; evaluation tests; I10 |
| M2-09 artifact/run identities and rebuild references including failures | T1, T5, T8 | closure verifier; digest tests; tombstone tests |
| M2-10 static deterministic verifier and unexpected/missing-artifact rejection | T5 | `scripts/verify-gate1.py`; artifact-count tests |

## 4. Frozen M3 acceptance matrix → task/test coverage

| Matrix row | Task | Test/evidence |
| --- | --- | --- |
| V01 one-axis same-operation valid comparison | T6 | `test_v01_same_operation_one_axis_positive_fixture` |
| V02 exact tie stable/no fabricated superiority | T6 | `test_v02_exact_tie_has_stable_non_superiority_conclusion` |
| V03 partial coverage retained | T4, T6 | `test_v03_partial_coverage_is_visible` |
| V04 valid quality failure retained | T4, T6 | `test_v04_quality_failure_is_valid_negative_evidence` |
| V05 valid resource/operability failure retained | T4, T6 | `test_v05_resource_failure_is_valid_negative_evidence` |
| V06 deterministic two-run rebuild | T8 | `test_v06_identical_frozen_inputs_rebuild_to_identical_identity_digests` |
| V07 tombstone refuses exact rebuild claim | T8 | `test_v07_tombstone_refuses_exact_rebuild_claim` |
| I01 multiple changed axes | T7 | invalid case `I01` |
| I02 missing/altered pinned control | T7 | invalid case `I02` |
| I03 source-disjointness violation | T7 | invalid case `I03` |
| I04 label leakage | T3, T7 | ranker signature test + `I04` |
| I05 mixed/incompatible canonical space | T3, T7 | ranker cross-space test + `I05` |
| I06 identity/provenance/config digest missing | T5, T7 | `I06` |
| I07 ineligible policy | T2, T7 | policy validator + `I07` |
| I08 synthetic record falsely claims observed backend | T5, T7 | `I08` |
| I09 post-freeze protocol mutation | T5, T7 | frozen digest closure + `I09` |
| I10 PASS/winner claim while invalid/missing failure coverage | T4, T7 | precedence test + `I10` |
| deterministic identities/coverage/ranks/estimand/status/digests | T8, T9 | determinism test + final receipt |
| M3 evidence-boundary assertions | T9 | end-to-end receipt test + durable readiness receipt |

No frozen M2/M3 row is left without an implementation owner and a named verification surface.

---

## 5. TDD, review, and verification strategy

### TDD rule

Every behavior change follows this sequence:

1. add one focused failing test;
2. run that exact test and confirm RED for the intended reason;
3. add the minimum implementation required for GREEN;
4. rerun the focused test;
5. run the affected Gate-1 unit/integration subset;
6. refactor only with GREEN preserved;
7. commit only the task-owned paths.

Do not write implementation ahead of the RED test merely to satisfy multiple matrix rows faster.

### Review rule

- Each task ends at an independently reviewable commit.
- The parent/controller verifies child commits; a child success message is not acceptance.
- Read-only reviewers may run concurrently from one frozen SHA.
- Writer tasks remain serialized in this plan because their dependency edges and shared Gate-1 modules are real.
- At M2 and M3 milestones, use three independent read-only certification lanes when Harness capability is available.
- Use static/deterministic tools before another reviewer wave.

### Verification command set

Minimum pre-M2 command set:

```bash
PYTHONPATH=src python -m pytest tests/gate1/unit -q
python scripts/verify-gate1.py --schemas --synthetic-only
python -m compileall -q src/gate1 tests/gate1 scripts/verify-gate1.py
git diff --check
```

Minimum pre-M3 command set:

```bash
PYTHONPATH=src python -m pytest tests/gate1 -q
python scripts/verify-gate1.py --schemas --synthetic-only --m2
python -m compileall -q src/gate1 tests/gate1 scripts/verify-gate1.py
git diff --check
```

A final completion claim additionally requires `superpowers:verification-before-completion` and fresh branch/ref verification.

---

## 6. Explicitly unresolved/parked items during plan execution

These are not implementation defects and must not be “solved” by speculative code:

1. exact first real Gate-1 comparison question;
2. exact terminal validity-bearing Gate-0 receipt SHA;
3. corpus authority;
4. two real label reviewers;
5. provider/cloud arms and credentials;
6. real local model identities/checkpoints;
7. need for cross-operation common code beyond the inherited envelope;
8. need for ANN as an actual comparison axis;
9. production persistence/service topology;
10. real benchmark thresholds/metrics beyond the synthetic fixture-specific metric.

If implementation discovers that any frozen M2/M3 requirement cannot be met without changing a shared canonical contract, STOP with `GOAL_NEEDS_ARCHITECTURE_REVIEW`; do not patch the shared contract from Gate 1.

---

## 7. Execution authorization boundary

This plan is executable only after a new explicit owner authorization naming this plan/commit or otherwise clearly approving its execution.

Plan approval alone does not authorize:

- real benchmark execution;
- provider/cloud/model/network work;
- protected/archive media;
- Gate promotion;
- canonical-main integration;
- shared-contract modification.

Execution must stop at the synthetic M2/M3 frontier. A later real Gate-1 experiment requires a separately preregistered comparison, exact accepted Gate-0 terminal evidence SHA, assigned corpus/review authority, and any additional processing/provider authorization required by that experiment.
