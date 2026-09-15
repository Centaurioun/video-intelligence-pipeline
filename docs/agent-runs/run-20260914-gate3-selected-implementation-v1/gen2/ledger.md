# Gate-3 Selected-Candidate — Remediation Generation 2 Ledger

**Run ID:** `run-20260914-gate3-selected-implementation-v1`, sub-directory `gen2`
**Epoch:** Root Epoch 1, remediation generation 2 (fresh DeepSeek Harness instance)
**Status:** `GEN2_OPEN — RED VERIFICATION WAVE IN FLIGHT`
**Maturity:** `M1_CONTRACTED` (unchanged; ceiling `M3_SYNTHETIC_READY`)

> **Non-claim.** Static remediation only. `RT-01`–`RT-04` are **NOT** authorized and **NOT** executed.
> No protected/archive media, no real-media edit/export, no provider/cloud/model call or download,
> no Gate promotion, no maturity promotion, no canonical-`main` write, no destructive Git.

## 1. Recovered and independently verified starting state

All values below were re-derived from local Git and durable repository evidence before any action;
none were accepted from prose.

| Field | Verified value | How verified |
| --- | --- | --- |
| Selected integration worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/selected` | `git worktree list` |
| Branch | `experiment/gate3-selected-candidate-v1` | `git status --branch` |
| Branch HEAD at recovery | `6a38c5522ccac6c385bbcd567aa08633c4d94f26` | `git rev-parse HEAD` |
| `PRODUCTION_CODE_SHA` | `32eb36438149ed307f8044425005838bf0c2c1f3` | `git rev-parse` (object present) |
| `CERTIFICATION_EVIDENCE_TIP` | `6a38c5522ccac6c385bbcd567aa08633c4d94f26` | `git rev-parse` |
| Docs-only relationship | `32eb364..6a38c55` touches **only** `docs/**`; `src`,`tests`,`schemas`,`scripts` subtree objects byte-identical | `git diff --name-only 32eb364 6a38c55 -- . ':(exclude)docs/'` empty; `git diff --stat -- src tests scripts schemas` empty |
| Candidate-A substrate | `b8af3378da7c9b84a07573f5c71ca03ae86f1087`, ancestor of `32eb364` | `git merge-base --is-ancestor` → YES |
| Canonical contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (unchanged) | `git rev-parse 6a38c55:docs/architecture/CANONICAL_CONTRACTS.md` |
| Runtime evidence present? | **No** — no RT-01–RT-04 evidence in any Git history | `git log --all --name-only` filtered |
| Canonical `main` mutated by this execution? | **No** — `main = d7ad5a6`, `origin/main = bcdffb5`; the selected branch is a separate worktree | `git log main`, `git log origin/main` |
| Working-tree state at recovery | clean except **pre-existing untracked** `docs/gate3/**` runner output (6 files), preserved untouched | `git status --short` |
| Candidate-B namespace | absent from `src/`, `tests/`, `schemas/` | tree grep |

Baseline inventory at `6a38c55`: **65** test modules, **486** `def test_` methods.

## 2. Authority read before any production change

`AGENTS.md`; `src/gate3/AGENTS.md`; `tests/gate3/AGENTS.md`; `schemas/gate3/AGENTS.md`;
`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md`;
`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`; the gen-1 freeze/handoff artifact;
`SELECTED_CANDIDATE_STATIC_RECERTIFICATION_1_OUTCOME.md`;
`static-recertification-1/root/ROOT_ADJUDICATION.md`; the three sealed certifier memos and the
fresh re-certification evidence. No chat context was used.

## 3. Gen-2 bounded scope

BLOCKER-1…BLOCKER-9 **and** MAJOR-A…MAJOR-D, where the fresh-certification MAJORs map to the root
adjudication's substantiated non-blocking findings as:

| Gen-2 ID | Reported problem | Root adjudication source |
| --- | --- | --- |
| MAJOR-A | FR-09 empty/incomplete resource evidence | MAJOR-1 |
| MAJOR-B | FR-02/FR-10 bool/float stream seam | MAJOR-2 |
| MAJOR-C | FR-11 empty `source_revision_ids` | MAJOR-3 |
| MAJOR-D | FR-10/FR-15 `placements` type incoherence | MAJOR-4 |

Out of scope: latent string-only enum identity; absence-axis niceties already fail-closed; unrelated
optional-truthiness cleanup; machine-global lease architecture redesign; MINOR-only observations;
the downgraded FR-15 positive-receipt demonstration gap (DEMO-1).

## 4. Fresh dependency / collision map and RED wave

Base for every lane: `6a38c5522ccac6c385bbcd567aa08633c4d94f26`.
Lane worktrees: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/lanes/<lane>`.

| Lane | Branch | Scope | Exclusive new test file |
| --- | --- | --- | --- |
| R1 | `gen2/R1-source-temporal` | BLOCKER-1, BLOCKER-2, BLOCKER-3 | `tests/gate3/test_gen2_r1_source_temporal_authority.py` |
| R2 | `gen2/R2-evidence-qc` | BLOCKER-4 | `tests/gate3/test_gen2_r2_evidence_qc_identity.py` |
| R3 | `gen2/R3-receipt-run` | BLOCKER-5, BLOCKER-6, BLOCKER-7, MAJOR-A | `tests/gate3/test_gen2_r3_receipt_run_integrity.py` |
| R4 | `gen2/R4-tail-schema` | BLOCKER-8, MAJOR-D | `tests/gate3/test_gen2_r4_tail_schema_conformance.py` |
| R5 | `gen2/R5-relations` | BLOCKER-9 | `tests/gate3/test_gen2_r5_relation_mapping_authority.py` |
| R6 | `gen2/R6-planchain` | MAJOR-C | `tests/gate3/test_gen2_r6_plan_chain_provenance.py` |
| R7 | `gen2/R7-verify-integration` | integration seams, collision map | `tests/gate3/test_gen2_r7_integration_seams.py` |
| R8 | `gen2/R8-schema-conformance` | MAJOR-B (+ type-aware generalization) | `tests/gate3/test_gen2_r8_stream_index_type_authority.py` |

Each lane is write-restricted to its own test file plus its own memo
(`gen2/lanes/<lane>.md`), is forbidden from touching production code, schemas, scripts or existing
tests, and must produce a permanent regression that fails on this unfixed base for the intended
authority-derived reason, with explicit positive controls so no fix can be gamed by over-rejection.

## 5. Delegation-policy adjudication (recorded limitation, not a blocker)

Root `AGENTS.md` §21 sets a repository-wide default that every delegated child must be a
**verified effective** `gpt-5.6-luna` at `medium` reasoning, and that if effective model/reasoning
cannot be verified, the limitation/blocker must be recorded and the child must not be spawned.
§21 explicitly carves out direct user instruction as an override.

In this session the executing model is `deepseek-flash` and the harness exposes **no** per-spawn
model/reasoning override on the delegation surface, so effective child model/reasoning identity is
**not verifiable** from the root. The direct user instruction for this epoch, however, both names
the executor (`DEEPSEEK_HARNESS`) and **mandates** aggressive separate-context subagent delegation
for independent bounded work; it further requires the root to remain controller/scheduler/
integrator and to delegate substantial bounded work. Acting on that explicit instruction is the
§21-sanctioned override.

**Recorded limitation:** every lane memo carries `NOT_OBSERVED: effective child model/reasoning
identity`; the root records the same. This is a **process-metadata limitation only** — it does not
affect the technical correctness of any finding, each of which the root independently reproduces
from the exact base SHA before acceptance. No child was ever accepted on self-report. Should a
future epoch require strict §21 conformance, delegation under this harness must be re-authorized or
the harness must expose verifiable model identity.

## 6. Rolling frontier

Sections 7+ are appended as the frontier advances.
