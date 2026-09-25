# Chapter 2 ChatGPT-First Empirical Program Orchestration Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Orchestrate Chapter 2 so ChatGPT completes all safe software-independent empirical design now, completes final-interface-bound harness engineering after Chapter 1/O freezes, uses one consolidated DeepSeek technical-closure pass for remaining local/runtime gaps, and only then permits separately authorized real/scored execution.

**Architecture:** Model 4R-C. Five branch-isolated ChatGPT 2A roots (P/Q/R/S/T) run concurrently from one immutable planning anchor and converge into a frozen protocol set. After an owner-accepted immutable Root-O software candidate exists, T2 binds shared executable contracts, P2/Q2/R2/S2 bind gate-specific harnesses in parallel, U2 integrates them, one DeepSeek 2B-CLOSURE Goal closes all remaining local/runtime/verification gaps, and packetized 2C execution begins only under separate authority.

**Tech Stack:** Git/GitHub, Markdown/JSON planning artifacts, Python/Bash only in later 2B harness work, existing Gate-0/Gate-1/Gate-2/Gate-3/VIP-FVS software interfaces after Root O, repository orchestration protocols, Superpowers workflows.

**Spec:** `docs/superpowers/specs/2026-09-25-chapter2-chatgpt-first-empirical-program-design.md` @ blob `bf6f1aa3d1a90c2470d896877d02dcedc4399ff1`

**Post-draft review:** `docs/handoffs/chapter2-chatgpt-first-empirical-program-v1/CHAPTER2_POST_DRAFT_BRAINSTORMING_AND_SIX_CYCLE_REVIEW.md` @ blob `b0e6ccf4ec9d9b14fe114163cc8472c341b2f04e`

## Global Constraints

- Canonical main observed at plan-writing time is `72c71b7474968fa2dc88ecf9145489226a4cc986`.
- Planning branch is `planning/chapter2-chatgpt-first-empirical-program-v1`.
- Selected architecture is `MODEL_4R_C`.
- 2A roots are exactly P/Q/R/S/T and use separate branches from one immutable 2A anchor.
- 2A writes documentation/protocol artifacts only; it does not write Chapter-1 product code.
- 2A decisions use exactly `FROZEN_SCIENTIFIC_CORE`, `DEFERRED_INTERFACE_BINDING`, or `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`.
- If final software cannot support a frozen load-bearing empirical requirement, record `SOFTWARE_OBSERVABILITY_GAP`; do not silently weaken the protocol.
- 2B does not start until an immutable Root-O candidate is explicitly accepted by the owner/coordinator as the Chapter-1 software binding base.
- T2 completes before P2/Q2/R2/S2 begin because T2 owns shared executable run/result/provenance contracts.
- P2/Q2/R2/S2 use separate branches and disjoint Gate-specific harness families.
- U2 is the only normal 2B integration path.
- After U2, one consolidated `2B-CLOSURE` DeepSeek Goal closes all remaining load-bearing local/runtime/verification gaps; piecemeal DeepSeek verification during 2A/2B is not the default topology.
- `2B-CLOSURE` is not scored empirical execution and cannot alter the preregistered scientific protocol.
- 2C is executor-agnostic real/local execution; possible actors include machine-local executor, human observer, and separately authorized provider executor.
- No scored 2C packet may start while any load-bearing 2B-CLOSURE item remains unresolved.
- Post-2C ChatGPT artifact/statistical/falsification review occurs before portfolio-level outcome synthesis.
- Canonical evidence classes remain exactly `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` is not an evidence class.
- Exact temporal authority remains source-native PTS/timebase evidence.
- Synthetic/design artifacts never become empirical observations merely by being well-formed.
- Provider/model calls, model downloads, protected/archive media, production render/export, scored benchmark execution, Gate promotion, and canonical-main mutation remain unauthorized by this plan.
- Root contexts are control planes; substantive delegable work should use fresh contexts where useful.
- Concurrent writers never own the same path.
- Git + durable handoffs are recovery memory; chat text is not the source of truth.
- No force push, destructive Git, or sibling-branch mutation.
- Routine engineering failures remain inside the authorized Goal; owner return is reserved for genuine authority, architecture, destructive, external-interaction, or exhausted-remediation boundaries.

## Review Focus

- **Premature interface binding:** a 2A root must fail review if it names current I/J/K/L/M implementation details as frozen scientific requirements; Tasks 2–6 require an interface-dependency scan.
- **Cross-root methodological conflict:** P/Q/R/S/T may independently choose incompatible denominator/missingness/multiplicity conventions; Task 7 requires a machine-readable conflict ledger and explicit reconciliation before freeze.
- **Silent product widening in 2B:** a final-software observability gap must not be “fixed” by quietly editing Chapter-1 product surfaces; Tasks 9–13 require changed-path audits and `SOFTWARE_OBSERVABILITY_GAP` handling.
- **Unverified harness entering scored execution:** U2 output must not become 2C-eligible while local/runtime verification is unresolved; Tasks 14–15 require an explicit closure ledger and zero load-bearing unresolved items.
- **Outcome-visible analysis drift:** statistics/metric code must be frozen before scored execution and versioned if changed after results exist; Tasks 13 and 16 pin analysis identity into execution packets.

---

## File and branch map

### Durable planning/control surfaces

- Master spec: `docs/superpowers/specs/2026-09-25-chapter2-chatgpt-first-empirical-program-design.md`
- This plan: `docs/superpowers/plans/2026-09-25-chapter2-chatgpt-first-empirical-program-orchestration-plan.md`
- Program control: `.orchestration/chapter2-empirical-program-20260925-v1/**`

### 2A root branches

- P: `planning/chapter2-empirical-program-20260925-v1/root-p-gate0-diagnostic-protocol`
- Q: `planning/chapter2-empirical-program-20260925-v1/root-q-gate1-benchmark-protocol`
- R: `planning/chapter2-empirical-program-20260925-v1/root-r-gate2-scale-protocol`
- S: `planning/chapter2-empirical-program-20260925-v1/root-s-gate3-validation-protocol`
- T: `planning/chapter2-empirical-program-20260925-v1/root-t-cross-gate-methods`
- 2A convergence: `planning/chapter2-empirical-program-20260925-v1/2a-convergence`

### 2A root write families

- P: `docs/chapter2/2a/gate0/**` + `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-p/**`
- Q: `docs/chapter2/2a/gate1/**` + `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-q/**`
- R: `docs/chapter2/2a/gate2/**` + `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-r/**`
- S: `docs/chapter2/2a/gate3/**` + `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-s/**`
- T: `docs/chapter2/2a/common/**` + `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-t/**`
- Convergence only: `docs/chapter2/2a/frozen/**` + `.orchestration/chapter2-empirical-program-20260925-v1/convergence/2a/**`

### Required 2A root artifacts

P:
- `docs/chapter2/2a/gate0/GATE0_DIAGNOSTIC_PROTOCOL.md`
- `docs/chapter2/2a/gate0/GATE0_PREREGISTRATION_CONTRACT.json`
- `docs/chapter2/2a/gate0/GATE0_FALSIFICATION_MATRIX.md`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-p/handoff.json`

Q:
- `docs/chapter2/2a/gate1/GATE1_BENCHMARK_PROTOCOL.md`
- `docs/chapter2/2a/gate1/GATE1_TREATMENT_MATRIX.json`
- `docs/chapter2/2a/gate1/GATE1_FALSIFICATION_MATRIX.md`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-q/handoff.json`

R:
- `docs/chapter2/2a/gate2/GATE2_SCALE_RELIABILITY_PROTOCOL.md`
- `docs/chapter2/2a/gate2/GATE2_WORKLOAD_MATRIX.json`
- `docs/chapter2/2a/gate2/GATE2_FALSIFICATION_MATRIX.md`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-r/handoff.json`

S:
- `docs/chapter2/2a/gate3/GATE3_EDITORIAL_QC_PROTOCOL.md`
- `docs/chapter2/2a/gate3/GATE3_REVIEW_RUBRIC.json`
- `docs/chapter2/2a/gate3/GATE3_FALSIFICATION_MATRIX.md`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-s/handoff.json`

T:
- `docs/chapter2/2a/common/CROSS_GATE_PREREGISTRATION_AND_EVIDENCE_CONTRACT.md`
- `docs/chapter2/2a/common/STATISTICAL_CONVENTIONS.md`
- `docs/chapter2/2a/common/EXPERIMENT_ID_AND_LINEAGE_CONTRACT.json`
- `docs/chapter2/2a/common/CROSS_GATE_FALSIFICATION_MATRIX.md`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-t/handoff.json`

### 2B future branches

These are not created until Task 8 binds an owner-accepted Root-O candidate.

- T2: `execution/chapter2-empirical-program-20260925-v1/t2-common-binding`
- P2: `execution/chapter2-empirical-program-20260925-v1/p2-gate0-binding`
- Q2: `execution/chapter2-empirical-program-20260925-v1/q2-gate1-binding`
- R2: `execution/chapter2-empirical-program-20260925-v1/r2-gate2-binding`
- S2: `execution/chapter2-empirical-program-20260925-v1/s2-gate3-binding`
- U2: `execution/chapter2-empirical-program-20260925-v1/u2-integration`
- Closure: `execution/chapter2-empirical-program-20260925-v1/2b-closure`

### 2B harness write families

T2:
- `experiments/chapter2/common/**`
- `schemas/chapter2/common/**`
- `tests/chapter2/common/**`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/t2/**`

P2:
- `experiments/chapter2/gate0/**`
- `schemas/chapter2/gate0/**`
- `tests/chapter2/gate0/**`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/p2/**`

Q2:
- `experiments/chapter2/gate1/**`
- `schemas/chapter2/gate1/**`
- `tests/chapter2/gate1/**`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/q2/**`

R2:
- `experiments/chapter2/gate2/**`
- `schemas/chapter2/gate2/**`
- `tests/chapter2/gate2/**`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/r2/**`

S2:
- `experiments/chapter2/gate3/**`
- `schemas/chapter2/gate3/**`
- `tests/chapter2/gate3/**`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/s2/**`

U2:
- may integrate the above families only;
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/u2/**`;
- it has no default authority to edit Chapter-1 `src/**`.

2B-CLOSURE:
- `experiments/chapter2/**`
- `schemas/chapter2/**`
- `tests/chapter2/**`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/2b-closure/**`
- no Chapter-1 `src/**` write authority by default.

---

### Task 1: Freeze the 2A portfolio bootstrap

**Files:**
- Read: master spec and this plan
- Create at execution time: `.orchestration/chapter2-empirical-program-20260925-v1/bootstrap.json`
- Remote branches: P/Q/R/S/T and 2A convergence branch listed above

**Interfaces:**
- Consumes: approved spec blob `bf6f1aa3d1a90c2470d896877d02dcedc4399ff1`, approved plan blob determined after this plan is committed, current canonical-main observation, current Chapter-1 state
- Produces: immutable `CHAPTER2_2A_ANCHOR_SHA`, six branch refs, exact root write domains, root IDs, common frozen contract refs

- [ ] **Step 1: Fetch and verify immutable planning inputs**

Run:

```bash
git fetch origin --prune
git rev-parse origin/planning/chapter2-chatgpt-first-empirical-program-v1
git rev-parse origin/main
git cat-file -e bf6f1aa3d1a90c2470d896877d02dcedc4399ff1^{blob}
```

Expected: spec blob exists; main and planning heads are recorded exactly before bootstrap.

- [ ] **Step 2: Create one immutable 2A anchor commit/ref**

The bootstrap operation derives all mutable values from Git and writes them directly; no guessed SHA is permitted.

```bash
CHAPTER2_2A_ANCHOR_SHA="$(git rev-parse HEAD)"
APPROVED_PLAN_BLOB="$(git rev-parse HEAD:docs/superpowers/plans/2026-09-25-chapter2-chatgpt-first-empirical-program-orchestration-plan.md)"
CANONICAL_MAIN_OBSERVED="$(git rev-parse origin/main)"

python3 - "$CHAPTER2_2A_ANCHOR_SHA" "$APPROVED_PLAN_BLOB" "$CANONICAL_MAIN_OBSERVED" <<'PY'
import json
import pathlib
import sys

anchor_sha, plan_blob, main_sha = sys.argv[1:4]
payload = {
    "program_id": "chapter2-empirical-program-20260925-v1",
    "phase": "2A",
    "anchor_sha": anchor_sha,
    "approved_design_blob": "bf6f1aa3d1a90c2470d896877d02dcedc4399ff1",
    "approved_plan_blob": plan_blob,
    "canonical_main_observed": main_sha,
    "implementation_authorized": False,
    "real_empirical_execution_authorized": False,
}
path = pathlib.Path(".orchestration/chapter2-empirical-program-20260925-v1/bootstrap.json")
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(json.dumps(payload, sort_keys=True, indent=2) + "\n", encoding="utf-8")
PY
```

Expected: the JSON values exactly match Git-observed object IDs from the current checkout.

- [ ] **Step 3: Create P/Q/R/S/T + convergence branches from the exact same anchor**

Verify:

```bash
for b in   planning/chapter2-empirical-program-20260925-v1/root-p-gate0-diagnostic-protocol   planning/chapter2-empirical-program-20260925-v1/root-q-gate1-benchmark-protocol   planning/chapter2-empirical-program-20260925-v1/root-r-gate2-scale-protocol   planning/chapter2-empirical-program-20260925-v1/root-s-gate3-validation-protocol   planning/chapter2-empirical-program-20260925-v1/root-t-cross-gate-methods   planning/chapter2-empirical-program-20260925-v1/2a-convergence
do
  test "$(git rev-parse "origin/$b")" = "$CHAPTER2_2A_ANCHOR_SHA"
done
```

Expected: all six refs equal the frozen anchor before root work.

- [ ] **Step 4: Verify write-domain disjointness mechanically**

Create a bootstrap ownership table with exact prefixes. Reject bootstrap if any two root writable prefixes overlap.

- [ ] **Step 5: Commit/push only the bootstrap state and branch refs**

No P/Q/R/S/T protocol output is authored by the bootstrap task.

---

### Task 2: Root P — Gate-0 diagnostic protocol

**Files:**
- Create: `docs/chapter2/2a/gate0/GATE0_DIAGNOSTIC_PROTOCOL.md`
- Create: `docs/chapter2/2a/gate0/GATE0_PREREGISTRATION_CONTRACT.json`
- Create: `docs/chapter2/2a/gate0/GATE0_FALSIFICATION_MATRIX.md`
- Create: `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-p/handoff.json`

**Interfaces:**
- Consumes: master 2A scientific/evidence kernel, current Gate-0 architecture only as background, not as final API
- Produces: interface-independent Gate-0 useful-moment diagnostic protocol and machine-readable preregistration contract

- [ ] **Step 1: Freeze the scientific question without naming final APIs**

The protocol must define population, evaluation unit, metadata baseline semantics, semantic arm semantics, query taxonomy, relevance rubric, held-out/leakage rules, estimands, denominator, no-result/failure handling, uncertainty, and diagnostic interpretation.

- [ ] **Step 2: Classify every material decision**

Each decision row must contain one of:

```
FROZEN_SCIENTIFIC_CORE
DEFERRED_INTERFACE_BINDING
CONDITIONAL_ON_PRIOR_GATE_EVIDENCE
```

- [ ] **Step 3: Build the preregistration JSON contract**

The JSON must contain explicit keys for:

```json
{
  "protocol_version": "gate0-diagnostic-v1",
  "population_definition": {},
  "evaluation_unit": {},
  "arms": {},
  "primary_estimand": {},
  "secondary_estimands": [],
  "denominator_rule": {},
  "missingness_rule": {},
  "exclusion_rule": {},
  "uncertainty_rule": {},
  "leakage_controls": [],
  "decision_states": {}
}
```

No repository function/class/CLI name is allowed in a `FROZEN_SCIENTIFIC_CORE` field.

- [ ] **Step 4: Falsify the protocol**

The falsification matrix must include at least: query leakage, denominator shrinkage, no-result handling, label leakage, metadata baseline unfairness, outcome-selected metric, and semantic timestamp overclaim.

- [ ] **Step 5: Verify interface independence**

Run a text review/grep that flags `src/`, Python import paths, CLI command names, and active Chapter-1 branch SHAs inside frozen-core sections. Every hit must be removed or explicitly marked `DEFERRED_INTERFACE_BINDING`.

- [ ] **Step 6: Emit compact handoff and push**

Handoff must include terminal SHA, document blob SHAs, unresolved scientific questions, and `CHAPTER1_INTERFACE_DEPENDENCY=NONE_FOR_FROZEN_CORE`.

---

### Task 3: Root Q — Gate-1 representation/capability benchmark protocol

**Files:**
- Create: `docs/chapter2/2a/gate1/GATE1_BENCHMARK_PROTOCOL.md`
- Create: `docs/chapter2/2a/gate1/GATE1_TREATMENT_MATRIX.json`
- Create: `docs/chapter2/2a/gate1/GATE1_FALSIFICATION_MATRIX.md`
- Create: `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-q/handoff.json`

**Interfaces:**
- Consumes: master 2A kernel and Gate-1 conceptual capability taxonomy
- Produces: model/provider-neutral treatment and comparison protocol; no winner, no provider selection

- [ ] Define treatment axes and material capability dimensions without final implementation symbols.
- [ ] Define frozen population, comparison units, quality/cost/latency/resource estimands, failures/missing-output accounting, and nonclaim semantics.
- [ ] Require `NO_ELIGIBLE_WINNER` as a valid possible outcome.
- [ ] Build a treatment matrix that distinguishes `FROZEN_SCIENTIFIC_CORE` from later model/provider availability binding.
- [ ] Falsify against label leakage, denominator shrinkage, arm asymmetry, unavailable arm handling, provider-specific assumptions, and synthetic-to-real claim leakage.
- [ ] Run the same interface-independence scan as Root P.
- [ ] Emit compact handoff and non-force push.

---

### Task 4: Root R — Gate-2 reliability/scale empirical protocol

**Files:**
- Create: `docs/chapter2/2a/gate2/GATE2_SCALE_RELIABILITY_PROTOCOL.md`
- Create: `docs/chapter2/2a/gate2/GATE2_WORKLOAD_MATRIX.json`
- Create: `docs/chapter2/2a/gate2/GATE2_FALSIFICATION_MATRIX.md`
- Create: `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-r/handoff.json`

**Interfaces:**
- Consumes: master 2A kernel and Gate-2 reliability objectives
- Produces: workload/restart/recovery/scale measurement protocol and mechanism-eligibility logic without infrastructure adoption

- [ ] Define workload tiers by measurable dimensions rather than guessed production architecture.
- [ ] Define cold/warm/restart/interruption/contention/idempotency scenarios.
- [ ] Define throughput/latency/RAM/disk/IO/recovery estimands and failure accounting.
- [ ] Define mechanism-eligibility evidence requirements while preserving `NO_MECHANISM_JUSTIFIED` as a valid outcome.
- [ ] Explicitly prohibit preregistered Redis/Kafka/vector-service/scheduler adoption.
- [ ] Falsify against survivor-only throughput, hidden failed attempts, retry masking, synthetic crash mislabeled as observed failure, and premature infrastructure selection.
- [ ] Run interface-independence scan and emit compact handoff.

---

### Task 5: Root S — Gate-3 editorial/QC validation protocol

**Files:**
- Create: `docs/chapter2/2a/gate3/GATE3_EDITORIAL_QC_PROTOCOL.md`
- Create: `docs/chapter2/2a/gate3/GATE3_REVIEW_RUBRIC.json`
- Create: `docs/chapter2/2a/gate3/GATE3_FALSIFICATION_MATRIX.md`
- Create: `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-s/handoff.json`

**Interfaces:**
- Consumes: master evidence/temporal invariants
- Produces: human/editorial/technical validation protocol; no protected-media observation

- [ ] Define editorial usefulness, source attribution, temporal-boundary QC, visual/audio review, technical render/QC, and reviewer disagreement handling.
- [ ] Define inter-rater methodology and reviewer blinding where applicable.
- [ ] Preserve `VISUALLY_OBSERVED` and `AUDIO_OBSERVED` as future human-observation evidence only.
- [ ] Require source-native PTS/timebase for exact temporal checks.
- [ ] Build falsification cases for semantic timestamp substitution, self-certified QC, source/render aliasing, reviewer leakage, and synthetic-media overclaim.
- [ ] Run interface-independence scan and emit compact handoff.

---

### Task 6: Root T — cross-gate preregistration/statistics/evidence methods

**Files:**
- Create: `docs/chapter2/2a/common/CROSS_GATE_PREREGISTRATION_AND_EVIDENCE_CONTRACT.md`
- Create: `docs/chapter2/2a/common/STATISTICAL_CONVENTIONS.md`
- Create: `docs/chapter2/2a/common/EXPERIMENT_ID_AND_LINEAGE_CONTRACT.json`
- Create: `docs/chapter2/2a/common/CROSS_GATE_FALSIFICATION_MATRIX.md`
- Create: `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-t/handoff.json`

**Interfaces:**
- Consumes: master common kernel
- Produces: common identity/lineage, preregistration timing, missingness/exclusion, uncertainty/multiplicity, evidence and analysis-versioning conventions

- [ ] Define experiment/run/attempt identity and immutable lineage.
- [ ] Define when protocol, sample, metric code, and analysis code become frozen relative to outcome visibility.
- [ ] Define common missingness/exclusion bookkeeping without forcing a Gate-specific estimand.
- [ ] Define confidence-interval/resampling/multiplicity conventions as defaults plus explicit Gate-specific override procedure.
- [ ] Define evidence-class and `NOT_OBSERVED` rules.
- [ ] Define post-outcome analysis changes as versioned secondary/exploratory analysis rather than preregistered primary analysis.
- [ ] Falsify against ID reuse, lineage rewrite, outcome-visible primary metric change, hidden exclusions, and evidence-class upgrade.
- [ ] Emit compact handoff and non-force push.

---

### Task 7: Converge and freeze Chapter 2A

**Files:**
- Read: all P/Q/R/S/T terminal artifacts
- Create: `docs/chapter2/2a/frozen/CHAPTER_2A_FROZEN_PROTOCOL_SET.md`
- Create: `docs/chapter2/2a/frozen/CONFLICT_LEDGER.json`
- Create: `docs/chapter2/2a/frozen/PROTOCOL_BLOB_MANIFEST.json`
- Create: `.orchestration/chapter2-empirical-program-20260925-v1/convergence/2a/handoff.json`

**Interfaces:**
- Consumes: five immutable root terminal SHAs and blob manifests
- Produces: `CHAPTER_2A_FROZEN_PROTOCOL_SET_SHA`, reconciled conflict ledger, exact blobs consumed later by 2B

- [ ] **Step 1: Verify all five roots descend from the same 2A anchor**

Reject convergence if any root has a different base or unauthorized changed path.

- [ ] **Step 2: Build the conflict ledger mechanically**

At minimum compare:

- experiment/run/attempt identity;
- denominator semantics;
- missingness;
- exclusions;
- uncertainty;
- multiplicity;
- evidence classes;
- preregistration timing;
- analysis-versioning rules.

Every conflict receives:

```json
{
  "conflict_id": "2A-CONFLICT-...",
  "roots": ["P", "T"],
  "status": "RESOLVED|BLOCKING",
  "resolution_source": "MASTER_SPEC|OWNER_DECISION|ROOT_RECONCILIATION",
  "resolution": "..."
}
```

- [ ] **Step 3: Refuse freeze while any conflict is BLOCKING**

No “best effort” partial 2A freeze.

- [ ] **Step 4: Freeze exact root blobs, not paraphrases**

`PROTOCOL_BLOB_MANIFEST.json` lists exact file blob SHAs from P/Q/R/S/T plus convergence resolution artifacts.

- [ ] **Step 5: Re-run Chapter-1 independence audit**

No frozen scientific-core requirement may depend on current I/J/K/L/M symbols.

- [ ] **Step 6: Push convergence branch and read back**

Require local convergence head == remote convergence head. Record `CHAPTER_2A_FROZEN_PROTOCOL_SET_SHA`.

---

### Task 8: Bind the future 2B bootstrap to Root O

**Files:**
- Future create: `.orchestration/chapter2-empirical-program-20260925-v1/2b-bootstrap.json`
- Future remote anchor: `execution/chapter2-empirical-program-20260925-v1/2b-anchor`

**Interfaces:**
- Consumes: owner-accepted immutable Root-O product/software candidate SHA; `CHAPTER_2A_FROZEN_PROTOCOL_SET_SHA`
- Produces: `CHAPTER2_2B_ANCHOR_SHA`, exact final software interface inventory, T2 branch

- [ ] **Step 1: Gate on explicit O acceptance**

Until an owner/coordinator record names an immutable accepted O candidate:

```
2B_STATUS=FUTURE_BINDING_REQUIRED
```

No 2B branch is created.

- [ ] **Step 2: Create a 2B anchor from the accepted O candidate**

The bootstrap may import/copy only the frozen 2A protocol artifacts and binding metadata needed for 2B; it may not mutate O product behavior.

- [ ] **Step 3: Record exact software/public interface inventory**

The bootstrap records final API/CLI/schema/artifact identifiers by exact path/blob/SHA.

- [ ] **Step 4: Detect 2A observability gaps**

For every frozen 2A requirement classify:

```
DIRECTLY_OBSERVABLE
BINDABLE_BY_HARNESS
SOFTWARE_OBSERVABILITY_GAP
CONDITIONAL_NOT_YET_ELIGIBLE
```

Any load-bearing `SOFTWARE_OBSERVABILITY_GAP` is owner-visible and cannot be silently repaired by 2B.

- [ ] **Step 5: Create T2 branch only after bootstrap passes**

P2/Q2/R2/S2 branches do not yet start.

---

### Task 9: T2 — bind shared executable contracts

**Files:**
- Create under `experiments/chapter2/common/**`
- Create under `schemas/chapter2/common/**`
- Create under `tests/chapter2/common/**`
- Create `.orchestration/chapter2-empirical-program-20260925-v1/goals/t2/handoff.json`

**Interfaces:**
- Consumes: 2B anchor, frozen cross-gate T protocol, final O interfaces
- Produces: versioned run/attempt manifest, result envelope, provenance/lineage validator, common statistics/analysis identity contract

- [ ] Use TDD for executable behavior.
- [ ] Implement exact common run/attempt IDs and lineage.
- [ ] Implement protocol/software/harness/analysis identity binding.
- [ ] Implement common evidence/missingness/exclusion serialization without hard-coding Gate-specific primary estimands.
- [ ] Implement fail-closed schema validation.
- [ ] Falsify duplicate IDs, lineage rewrite, schema downgrade, extra/missing fields, and outcome-visible analysis identity substitution.
- [ ] Run common tests and produce immutable T2 terminal SHA.
- [ ] Only after T2 terminal is accepted, create P2/Q2/R2/S2 branches from the T2 terminal base.

---

### Task 10: P2 — bind Gate-0 protocol to final software

**Files:**
- `experiments/chapter2/gate0/**`
- `schemas/chapter2/gate0/**`
- `tests/chapter2/gate0/**`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/p2/handoff.json`

**Interfaces:**
- Consumes: T2 common contracts, frozen P protocol, final O Gate-0 interfaces
- Produces: Gate-0 metadata/semantic runner adapters, validators, metric computation, non-scored synthetic rehearsal, 2C packet generator

- [ ] Bind protocol semantics to exact final interfaces without changing the frozen estimand.
- [ ] Build deterministic run manifests and expected artifact trees.
- [ ] Implement metric/recomputation code and synthetic rehearsals.
- [ ] Refuse unresolved `SOFTWARE_OBSERVABILITY_GAP`.
- [ ] Verify changed paths are confined to Gate-0 Chapter-2 harness family.
- [ ] Emit handoff with local-verification requirements explicitly listed.

---

### Task 11: Q2 — bind Gate-1 benchmark protocol to final software

**Files:**
- Create/modify only: `experiments/chapter2/gate1/**`
- Create/modify only: `schemas/chapter2/gate1/**`
- Create/modify only: `tests/chapter2/gate1/**`
- Create/update: `.orchestration/chapter2-empirical-program-20260925-v1/goals/q2/handoff.json`
- Read-only: final Chapter-1 product surfaces outside Chapter-2 harness families

**Interfaces:**
- Consumes: T2 + frozen Q + final Gate-1 framework
- Produces: treatment-arm binding, manifest/config generator, deterministic comparison/recomputation code, 2C packet generator

- [ ] Bind only scientifically legal/available treatment axes.
- [ ] Preserve unavailable arms as explicit availability states; never fabricate capability.
- [ ] Implement synthetic multi-arm rehearsal.
- [ ] Preserve `NO_ELIGIBLE_WINNER` as a valid result.
- [ ] Record any provider/model operation as future 2C authority, not 2B execution.
- [ ] Emit handoff with local-verification requirements.

---

### Task 12: R2 — bind Gate-2 reliability/scale protocol to final software

**Files:**
- Create/modify only: `experiments/chapter2/gate2/**`
- Create/modify only: `schemas/chapter2/gate2/**`
- Create/modify only: `tests/chapter2/gate2/**`
- Create/update: `.orchestration/chapter2-empirical-program-20260925-v1/goals/r2/handoff.json`
- Read-only: final Chapter-1 product surfaces outside Chapter-2 harness families

**Interfaces:**
- Consumes: T2 + frozen R + final reliability substrate
- Produces: workload/config generators, restart/fault runners, metric collectors, deficit reducer, 2C packet generator

- [ ] Bind workload tiers to final substrate without presupposing infrastructure adoption.
- [ ] Implement synthetic/non-scored rehearsal paths where possible.
- [ ] Preserve constructed fault versus observed real failure distinction.
- [ ] Implement mechanism-eligibility output separately from adoption.
- [ ] Emit handoff with local-verification requirements.

---

### Task 13: S2 — bind Gate-3 editorial/QC protocol to final software

**Files:**
- Create/modify only: `experiments/chapter2/gate3/**`
- Create/modify only: `schemas/chapter2/gate3/**`
- Create/modify only: `tests/chapter2/gate3/**`
- Create/update: `.orchestration/chapter2-empirical-program-20260925-v1/goals/s2/handoff.json`
- Read-only: final Chapter-1 product surfaces outside Chapter-2 harness families

**Interfaces:**
- Consumes: T2 + frozen S + final editorial/render/QC candidate
- Produces: review-form schemas, QC validators, PTS/timebase comparison helpers, generated/synthetic rehearsal, 2C packet generator

- [ ] Bind rubric fields to final decision/plan/receipt/QC contracts.
- [ ] Preserve exact PTS/timebase authority.
- [ ] Preserve real human visual/audio observation as future 2C evidence.
- [ ] Implement generated/synthetic rehearsal without protected media.
- [ ] Freeze analysis/review-code identity before scored use.
- [ ] Emit handoff with local-verification requirements.

---

### Task 14: U2 — integrate all 2B harness families

**Files:**
- Integrates only T2/P2/Q2/R2/S2 Chapter-2 families
- Create: `.orchestration/chapter2-empirical-program-20260925-v1/goals/u2/handoff.json`
- Create: `.orchestration/chapter2-empirical-program-20260925-v1/goals/u2/closure-ledger.json`

**Interfaces:**
- Consumes: accepted T2/P2/Q2/R2/S2 terminal SHAs
- Produces: one immutable integrated Chapter-2 harness candidate and consolidated closure ledger

- [ ] Verify branch bases and exact changed-path domains.
- [ ] Integrate common T2 first, then Gate-specific families.
- [ ] Run all repository-executable Chapter-2 synthetic tests available in the ChatGPT/GitHub environment.
- [ ] Classify every execution-relevant artifact:

```
CHATGPT_VERIFIED
DEEPSEEK_LOCAL_CLOSURE_REQUIRED
NON_BLOCKING_DEFERRED
```

- [ ] For every `DEEPSEEK_LOCAL_CLOSURE_REQUIRED` item record exact command, expected result, allowed write paths, and evidence needed to close it.
- [ ] Refuse U2 completion if a load-bearing issue has neither a verification path nor an explicit `SOFTWARE_OBSERVABILITY_GAP` disposition.
- [ ] Freeze the integrated U2 candidate and closure-ledger blob.

---

### Task 15: 2B-CLOSURE — one DeepSeek technical-closure Goal

**Files:**
- Writable: `experiments/chapter2/**`, `schemas/chapter2/**`, `tests/chapter2/**`, closure Goal state
- Read-only by default: Chapter-1 `src/**`, O product surfaces, 2A frozen protocols
- Create/update: `.orchestration/chapter2-empirical-program-20260925-v1/goals/2b-closure/**`

**Interfaces:**
- Consumes: immutable U2 candidate + exact closure ledger
- Produces: technically closed pre-2C harness candidate, fresh local verification evidence, zero load-bearing unresolved closure items

- [ ] Verify the U2 SHA and closure-ledger blob before any write.
- [ ] Build an internal dependency DAG over closure items and dispatch useful DeepSeek subagents with exclusive paths.
- [ ] Reproduce each local/runtime defect before repair; environment/import failures are not behavioral RED.
- [ ] Use TDD/systematic-debugging for behavior changes.
- [ ] Run exact synthetic/generated/non-protected verification commands.
- [ ] Do not run the scored/real Chapter-2 experiment.
- [ ] Do not change frozen protocol semantics.
- [ ] If a closure item requires Chapter-1 product mutation, stop that item as `SOFTWARE_OBSERVABILITY_GAP_REQUIRES_SEPARATE_PRODUCT_AUTHORITY`; do not edit `src/**`.
- [ ] Require:

```
OPEN_LOAD_BEARING_CLOSURE_ITEMS=0
SCORED_EMPIRICAL_RUN=NO
PROTECTED_MEDIA_ACTIVITY=NONE
UNAUTHORIZED_PROVIDER_ACTIVITY=NONE
```

- [ ] Freshly falsify the closed candidate with independent children.
- [ ] Push non-force, fetch, and prove local == remote.
- [ ] Emit `2B_CLOSURE_TERMINAL_SHA`.

---

### Task 16: Freeze 2C execution packets

**Files:**
- Create under `.orchestration/chapter2-empirical-program-20260925-v1/packets/**` or another owner-approved non-secret packet family
- No real execution in this task

**Interfaces:**
- Consumes: 2B-CLOSURE terminal SHA, frozen 2A protocols, accepted O SHA
- Produces: separately authorizable gate/run packets

- [ ] Each packet binds:

```json
{
  "packet_id": "...",
  "gate": "G0|G1|G2|G3",
  "protocol_version": "...",
  "protocol_blob_manifest": "...",
  "software_candidate_sha": "...",
  "harness_sha": "...",
  "analysis_code_sha": "...",
  "run_manifest_digest": "...",
  "authorized_input_population": "...",
  "expected_outputs": [],
  "stop_conditions": [],
  "refusal_conditions": [],
  "runtime_metrics": [],
  "rerun_semantics": {},
  "empirical_execution_authorized": false
}
```

- [ ] Do not store credentials/secrets in packets.
- [ ] Bind metric/statistics code identity before outcome visibility.
- [ ] Mark each packet unauthorized until a later explicit owner execution decision.
- [ ] Respect Gate outcome dependencies; do not assume all packets run serially or all Gates must run.

---

### Task 17: Execute 2C only under separate authority

**Files:** determined by each later execution packet; this plan grants none.

**Interfaces:**
- Consumes: one explicitly authorized packet
- Produces: real/local empirical artifacts only for that packet

- [ ] Verify packet identity and owner authorization.
- [ ] Execute without altering protocol/sample/metric/threshold/analysis definitions.
- [ ] Preserve all attempts/failures.
- [ ] Separate machine-local, human-observation, and provider-execution authority.
- [ ] Return artifacts to ChatGPT before portfolio-level interpretation.

---

### Task 18: Post-run ChatGPT audit, statistics, falsification, and rerun adjudication

**Files:**
- Create/modify: `analysis/chapter2/common/**`
- Create/modify as applicable: `analysis/chapter2/gate0/**`
- Create/modify as applicable: `analysis/chapter2/gate1/**`
- Create/modify as applicable: `analysis/chapter2/gate2/**`
- Create/modify as applicable: `analysis/chapter2/gate3/**`
- Create/update: `.orchestration/chapter2-empirical-program-20260925-v1/audits/**`
- Read-only: immutable 2C result artifacts and their frozen protocol/harness identities

**Interfaces:**
- Consumes: immutable 2C result artifacts
- Produces: integrity verdict, preregistered analysis, explicitly labeled exploratory analysis, anomaly/failure clusters, targeted rerun recommendation if justified

- [ ] Verify artifact/manifest/provenance integrity before statistics.
- [ ] Recompute preregistered metrics independently where possible.
- [ ] Separate primary preregistered analysis from any post-hoc/exploratory analysis.
- [ ] Falsify claims against missingness, exclusions, denominator drift, evidence-class upgrade, and outcome-selected analysis.
- [ ] Recommend only targeted reruns justified by protocol/runtime evidence.
- [ ] Do not convert a null result into a need to “try until positive.”
- [ ] Produce the next owner-visible evidence package; Gate decisions remain separate.

---

## Program-level dependency DAG

```
APPROVED DESIGN + APPROVED PLAN
          |
          v
      TASK 1 bootstrap
          |
     +----+----+----+----+
     P    Q    R    S    T
     |    |    |    |    |
     +----+----+----+----+
          |
       TASK 7
      2A FREEZE
          |
          | parallel wait for Chapter-1 O
          v
 OWNER-ACCEPTED O CANDIDATE
          |
       TASK 8
      2B BOOTSTRAP
          |
       TASK 9 T2
          |
     +----+----+----+----+
     P2   Q2   R2   S2
     |    |    |    |
     +----+----+----+
          |
       TASK 14 U2
          |
       TASK 15
     2B-CLOSURE
          |
       TASK 16
     PACKET FREEZE
          |
       TASK 17
   AUTHORIZED 2C RUN
          |
       TASK 18
 CHATGPT AUDIT / STATS
```

## Program state vocabulary

Use these exact states in durable coordination artifacts where applicable:

```
2A_NOT_STARTED
2A_RUNNING
2A_BLOCKED
2A_FROZEN

2B_FUTURE_BINDING_REQUIRED
2B_BOOTSTRAPPED
2B_RUNNING
2B_BLOCKED_SOFTWARE_OBSERVABILITY_GAP
2B_INTEGRATED

2B_CLOSURE_NOT_STARTED
2B_CLOSURE_RUNNING
2B_CLOSURE_BLOCKED_PRODUCT_AUTHORITY
2B_CLOSURE_COMPLETE

2C_NOT_AUTHORIZED
2C_PACKET_AUTHORIZED
2C_RUNNING
2C_RESULT_DURABLE

POST_RUN_AUDIT_PENDING
POST_RUN_AUDIT_COMPLETE
```

## Root prompt contract

Every future P/Q/R/S/T/T2/P2/Q2/R2/S2/U2/2B-CLOSURE prompt must include:

1. repository and exact branch;
2. exact frozen start SHA;
3. exact design and plan blobs;
4. exact read/write paths;
5. prohibited paths/actions;
6. required Superpowers skill routing;
7. required durable handoff path;
8. stale-target gate;
9. owner-return boundaries;
10. terminal conditions;
11. normal non-force remote durability verification;
12. explicit statement that no authority is inferred for provider/model/protected-media/scored execution unless that exact prompt grants it.

## Self-review

### 1. Spec coverage

Covered:

- 2A five-root topology: Tasks 1–7;
- separate branches/disjoint ownership: Task 1 + file map;
- 2A decision-state vocabulary: Tasks 2–7;
- Chapter-1 isolation: global constraints + Tasks 2–7;
- O-gated 2B transition: Task 8;
- T2-first shared binding: Task 9;
- P2/Q2/R2/S2 parallel Gate binding: Tasks 10–13;
- U2 integration: Task 14;
- consolidated DeepSeek technical closure: Task 15;
- executor-agnostic packetized 2C: Tasks 16–17;
- post-run ChatGPT return loop: Task 18;
- analysis identity/preregistration freeze: T + Tasks 9, 13, 16, 18;
- `SOFTWARE_OBSERVABILITY_GAP`: Tasks 8, 10–15;
- no hidden empirical/provider/media/Gate/main authority: global constraints + Tasks 15–17.

No uncovered design requirement was found.

### 2. Placeholder scan

The future Root-O SHA is intentionally not guessed. Before Root O exists, the plan represents that dependency only with the explicit state `FUTURE_BINDING_REQUIRED`; once the candidate is observed and owner-accepted, Task 8 records its exact Git SHA. The approved plan blob is always derived directly from Git in Task 1. Execution artifacts must not contain unresolved placeholder markers.

### 3. Type/name consistency

Checked:

- program ID: `chapter2-empirical-program-20260925-v1`;
- root names P/Q/R/S/T, T2/P2/Q2/R2/S2/U2, 2B-CLOSURE;
- `CHAPTER_2A_FROZEN_PROTOCOL_SET_SHA`;
- `CHAPTER2_2B_ANCHOR_SHA`;
- `SOFTWARE_OBSERVABILITY_GAP`;
- closure classifications;
- program state vocabulary.

### 4. Review Focus coverage

- premature interface binding -> Tasks 2–7;
- cross-root methodological conflicts -> Task 7;
- silent product widening -> Tasks 8–15;
- unverified harness entering 2C -> Tasks 14–16;
- outcome-visible analysis drift -> Tasks 6, 9, 13, 16, 18.

## Verification before plan completion

Before accepting this plan as durable:

```bash
git diff --check
git status --short
git diff --name-only 72c71b7474968fa2dc88ecf9145489226a4cc986..HEAD
```

Expected changed planning artifacts only.

Then verify:

- approved spec blob remains `bf6f1aa3d1a90c2470d896877d02dcedc4399ff1`;
- six-cycle review blob remains `b0e6ccf4ec9d9b14fe114163cc8472c341b2f04e`;
- no Chapter-1 execution branch was modified by plan writing;
- canonical main remains independently unchanged;
- no P/Q/R/S/T execution branch has been launched merely by writing this plan;
- no provider/model/protected-media/scored execution occurred.

## Execution handoff

The approved execution method is already supplied by the owner: separate ChatGPT instances for P/Q/R/S/T, coordinated through GitHub, with DeepSeek reserved for the later consolidated 2B-CLOSURE and real/local 2C work.

Therefore, after owner review of this plan, the next action is:

1. freeze/commit this plan;
2. create the Task-1 2A bootstrap/anchor;
3. generate exact P/Q/R/S/T ChatGPT prompts as separate durable GitHub files;
4. launch all five 2A ChatGPT roots concurrently;
5. do **not** launch 2B or DeepSeek closure work yet.
