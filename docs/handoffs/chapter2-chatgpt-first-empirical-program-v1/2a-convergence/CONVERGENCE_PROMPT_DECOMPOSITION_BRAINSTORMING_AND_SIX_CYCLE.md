# Chapter 2A Convergence Prompt Decomposition — Brainstorming + Improved Six-Cycle

**Program:** `chapter2-empirical-program-20260925-v1`  
**Phase:** `2A_CONVERGENCE`  
**Frozen convergence branch:** `planning/chapter2-empirical-program-20260925-v1/2a-convergence`  
**Frozen branch start:** `e292e4ea966526a2ceec974454e26c40435f6f1f`  
**Purpose:** reconcile sealed P/Q/R/S/T terminal protocol artifacts into one frozen Chapter-2A protocol set without reopening the root histories.

## Shared understanding

P/Q/R/S/T are terminal 2A inputs. No pre-convergence root remediation is required.

The convergence worker may create new convergence artifacts only. It must not edit:
- `docs/chapter2/2a/gate0/**`;
- `docs/chapter2/2a/gate1/**`;
- `docs/chapter2/2a/gate2/**`;
- `docs/chapter2/2a/gate3/**`;
- `docs/chapter2/2a/common/**`;
- any P/Q/R/S/T branch.

The owner wants the same timeout-safe execution style used for P/Q/R/S/T: medium-sized sequential slices, durable receipts, fresh ChatGPT instances allowed between slices, and GitHub as the recovery memory.

## Options considered

### Option A — one convergence mega-prompt
Rejected. Cross-root conflict resolution, statistical reconciliation, composition, and cold verification in one session recreates the timeout/context-accumulation risk the root decomposition was designed to avoid.

### Option B — three convergence prompts
Rejected. It still forces scientific-method conflict resolution and final composition into overly broad slices.

### Option C — five convergence prompts
**Selected.**

1. **C01 Terminal intake and immutable pinning**
2. **C02 Identity / lineage / missingness / evidence reconciliation**
3. **C03 Statistics / multiplicity / inter-rater / decision-rule reconciliation**
4. **C04 Frozen-set composition and conflict-ledger closure**
5. **C05 Adversarial verification and terminal convergence handoff**

### Option D — seven or more prompts
Rejected. Convergence is integration work, not five independent scientific domains; additional slices would create operator churn and repeated bootstrap cost without improving ownership boundaries.

---

# Improved Six-Cycle

## Cycle 1 — Authority and sealed-input discipline

**Builder:** pin exact P/Q/R/S/T terminal heads, handoff blobs, and terminal artifact blobs.

**Critic/Falsifier:** ask whether convergence is secretly rewriting root history.

**Refinement:** root branches and root-owned `docs/chapter2/2a/{gate0,gate1,gate2,gate3,common}/**` are read-only. All resolutions are new convergence artifacts.

## Cycle 2 — Conflict taxonomy

**Builder:** map every root conflict into the Root-T conflict taxonomy:
- T-C01 primary science;
- T-C02 identity/lineage/freeze;
- T-C03 missingness/exclusion/denominator;
- T-C04 statistical inference;
- T-C05 evidence/provenance;
- T-C06 analysis versioning;
- T-C07 interface binding;
- T-C08 prior-Gate conditional.

**Critic/Falsifier:** test whether `DEFERRED_INTERFACE_BINDING` or `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` is incorrectly treated as a blocking design conflict.

**Refinement:** only unresolved scientific contradiction is `BLOCKING`. Deferred-interface and prior-evidence items may remain unresolved operationally while being **resolved as explicit states** for the 2A freeze.

## Cycle 3 — Common-method versus Gate-owned science

**Builder:** reconcile T defaults against P/Q/R/S.

**Critic/Falsifier:** test whether common methods silently overwrite Gate-specific primary estimands, denominators, practical thresholds, or reviewer science.

**Refinement:** Gate-owned science is preserved unless it violates higher project authority. T supplies defaults/governance. Any scientifically justified Gate-specific deviation is recorded as an explicit versioned override/conflict resolution.

## Cycle 4 — R stale Root-T snapshot

**Builder:** rebind R06 conflict items against terminal Root-T artifacts.

**Critic/Falsifier:** test whether the historical Stage-04 T snapshot is accidentally treated as current authority.

**Refinement:** terminal Root-T head `a7bcb67b37e238d5c1b2d21d9004074da13d65d5` and its terminal artifact blobs control convergence. R's intermediate T snapshot is preserved as history only.

## Cycle 5 — Composition and freeze

**Builder:** create:
- `CHAPTER_2A_FROZEN_PROTOCOL_SET.md`;
- `CONFLICT_LEDGER.json`;
- `PROTOCOL_BLOB_MANIFEST.json`.

**Critic/Falsifier:** test whether the frozen set paraphrases away exact root authority or silently edits roots.

**Refinement:** the manifest pins exact root terminal heads/handoff blobs/artifact blobs plus convergence artifacts. The frozen-set document is an interpretive composition layer; root artifacts remain immutable source authority.

## Cycle 6 — Cold verification

**Builder:** perform a final adversarial pass after composition.

**Critic/Falsifier:** attack:
- blocking conflicts hidden as deferred;
- denominator/missingness drift;
- pseudo-replication;
- evidence-class upgrade;
- semantic timestamp promoted to exact boundary;
- outcome-visible analysis change;
- hidden Gate promotion;
- root artifact mismatch;
- unauthorized changed path.

**Refinement:** C05 may repair convergence-owned artifacts only. It may not edit P/Q/R/S/T. Freeze succeeds only with:
`BLOCKING_CONFLICT_COUNT=0`.

---

## Sealed convergence inputs

### P
- terminal head: `d8e189314736b282e2bcdb840273d1f7ad87989e`
- handoff blob: `dd37d1327948dda13ee701921f6f9352b4558e56`
- protocol: `51267178741da77464153a2cd8776c2a7abd806c`
- preregistration JSON: `f8fba9b6dc2035ac21c57ab0bec4ad35939d9fbe`
- falsification matrix: `32152ecb39d2076640ee35782ccb294fefbeaea9`

### Q
- terminal head: `67f16630a750193949f74cb64033cf810fb628f6`
- handoff blob: `9f2f32feec549cf7558f513a07a6a7f3caf31ad4`
- protocol: `12f8d94719f1018537fd4e193905be448b94f2bb`
- treatment matrix: `8ba7fa76b51ed1db75d6b1f9bb736ee14e3b2a79`
- falsification matrix: `71ff72ab64ee934c7d4935348d23b8eeb35bc207`

### R
- terminal head: `8adf04772d40d6dd1087deb442b7cb5a2ff82f16`
- handoff blob: `f0ed052a63d6b57b8af6ccff1342ad15a9e3d67b`
- protocol: `47c1266ee83408a3b0b427e2831cd8df5e1aefe7`
- workload matrix: `ca576a9169e4d55e8ee0ab629a06134507d21118`
- falsification matrix: `0c594b1c99a7052c84aa9494049aa6ebc60cd54e`

### S
- terminal head: `90a624ffb43b596a71c5dfdd60deb8838f384c69`
- handoff blob: `e244a7fdc7270abdbb91582d0d74d7578b0ba6d3`
- protocol: `88f6eb0b6a95f67b49f87ae2cba6259faf9cc55f`
- review rubric: `80103021cb25e5fa3e7f997ae9c51b2027265b1f`
- falsification matrix: `7473699cb4d7d0cfa8ca12f20648a48b6c08098a`

### T
- terminal head: `a7bcb67b37e238d5c1b2d21d9004074da13d65d5`
- handoff blob: `cd2e480612b736ceaa02491b29d41d4d4807ca9e`
- preregistration/evidence contract: `08a092ea41767c68d5bf8f59978e6632c186c0e7`
- statistical conventions: `bd5752f48327dccbac30a582eda04f7fa19b455d`
- identity/lineage contract: `04d6aa3a80dd18b220a719ff34a500e487b712a0`
- falsification matrix: `97581f4426e6fc35b70902c84116950fcf49656e`

## Prompt map

1. `C01_TERMINAL_INTAKE_AND_INPUT_PINNING.md`
2. `C02_IDENTITY_LINEAGE_MISSINGNESS_EVIDENCE_RECONCILIATION.md`
3. `C03_STATISTICS_MULTIPLICITY_INTERRATER_DECISION_RECONCILIATION.md`
4. `C04_FROZEN_PROTOCOL_SET_COMPOSITION.md`
5. `C05_ADVERSARIAL_VERIFICATION_AND_TERMINAL_FREEZE.md`

## Stage receipt convention

`.orchestration/chapter2-empirical-program-20260925-v1/convergence/2a/stages/C0N-<slug>.json`

Each stage hard-stops before the next stage. A fresh ChatGPT instance may execute every stage. Recovery depends only on the convergence branch and prior stage receipt.

## Final disposition

```
CONVERGENCE_PROMPT_COUNT=5
SEALED_ROOT_INPUTS=P,Q,R,S,T
PRE_CONVERGENCE_ROOT_REMEDIATION=NONE
ROOT_HISTORY_REWRITE=PROHIBITED
BLOCKING_CONFLICT_COUNT_REQUIRED_FOR_FREEZE=0
NEXT_STAGE_AUTO_EXECUTION=PROHIBITED
```
