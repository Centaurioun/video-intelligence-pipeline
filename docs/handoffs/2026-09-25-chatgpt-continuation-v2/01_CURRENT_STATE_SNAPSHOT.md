# Current State Snapshot — 2026-09-25 chat transition

This is a handoff snapshot, not permanent authority. Re-fetch every mutable ref before acting.

## Global refs at handoff creation

Canonical main:
d3b477db97541d7cd2775e7c42381eb4875de519

Latest reconciliation branch observed before this handoff refresh:
reconciliation/codex-to-deepseek-transfer-20260924-v1
e28d91947b700dfed6c8edb5de84f302fc655979

Re-fetch this mutable ref before use.

Bootstrap/admin branch:
execution/execution-portfolio-20260924-v1/bootstrap
a7778985e69604ddbe5b54830765af6adcd77d42

Portfolio anchor remains historical:
b54f6e2d19cb8b080477669705c115865553034c

Do not confuse portfolio anchor with per-root base SHAs.

## Root A — Gate-0 Revision-18 successor

Branch:
execution/execution-portfolio-20260924-v1/g0-rev18-recovery-v2

Observed remote head at handoff:
84117b6892f9dfa8ec22cd16538c5cdb2f2971ca

Frozen authorized implementation base:
bd8ddce2eb024d927b2c8715d8545105479ae01c

Approved spec blob:
21e651503bff6dc2b369ad45923d16a3af8adf1c

Approved V7 plan blob:
aad90adfedd616eee25b8302ce4f937130462bd6

Prior durable bookkeeping accepted Tasks 1–2.

Latest owner-supplied DeepSeek terminal return reports Task 3 independently verified/reviewed/accepted at:
84117b6892f9dfa8ec22cd16538c5cdb2f2971ca

The remote branch HEAD independently matches that Task-3 product commit, but that controller intentionally created no bookkeeping commit; older state/handoff may still name Task 2 as the accepted frontier.

Therefore preserve the distinction rather than silently collapsing it:
- Task-3 product code is remotely durable at 84117b68.
- latest controller report says Task 3 is accepted and Task 4 is READY/NOT_STARTED.
- durable acceptance bookkeeping may be stale.
- fresh ChatGPT must re-fetch and adjudicate current effective frontier before instructing continuation.

Latest preserved report:
live-root-updates/ROOT_A_TASK3_HANDOFF.md

Preserve:
PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED
GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE

No live Stage B / Generation B / provider / protected media authority is implied.

## Root B — semantic core

Branch:
execution/execution-portfolio-20260924-v1/semantic-core

Terminal head:
c308fe2b8e2a942bbe995e454c044c284de1b1f4

Terminal. Do not rerun or mutate absent new evidence.

Deferred low/nonblocking runtime issue historically recorded:
PROB-SEMCORE-PYTORCH-TEST-RUNTIME

Do not turn it into a root merely to create work.

## Root C — multi-source operational path

Branch:
execution/execution-portfolio-20260924-v1/multisource-operational-path

Terminal head:
6ce41c7a9204eadace99b552af2b384a78a2cafb

Terminal. Root F consumes this as immutable/read-only product base.

## Root D — editorial pipeline

Branch:
execution/execution-portfolio-20260924-v1/editorial-pipeline

Frozen terminal/head:
332bce40bae94a636d32e02f82b8467d8ae41645

Capability code head:
bd291c8b8fe13ff28e6f9eae9859a1985ebab295

Durable open contract boundaries:
D-PROV-1
D-REALPLAN-1

These are real repository Problem/contract-delta records, not merely chat shorthand.

Root G exists specifically to design/close these boundaries under separate authority.

Do not mutate Root D.

## Root E — Gate-1 framework

Branch:
execution/execution-portfolio-20260924-v1/gate1-framework

Final remote bookkeeping head:
9b49e35a66d5bdea424eb12d3406bcabdb244773

Accepted substantive code head:
0c433a20a0da44266c4fac52a7934d1251c1d5f8

Terminal durable status:
GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS

Synthetic-only. NOT certified.
No real benchmark, no winner, no Gate promotion.

E-DELTA-1:
RESOLVED

E-DELTA-3:
RESOLVED_BY_OWNER_RULING

Only remaining produced shared delta:
E-DELTA-2
scripts/verify-workspace.sh source-authorization model

E-DELTA-2 is assigned to Root H.

Do not reopen Root E absent new evidence.

## Root F — Gate-2 reliability

Branch:
execution/execution-portfolio-20260924-v1/gate2-reliability

Observed remote bookkeeping head:
4feffa9c376b67f2380e5d391d736c184743c6ad

Accepted substantive frontier:
063de4075763193468c20e97bbcbac367aebb326

Approved spec blob:
90fe697995f141f25f783fa8a972c11961df9f8d

Approved plan blob:
8f5a7c5115e9885b599d2552807adc1cb759a0fe

Current verified status:
Tasks 1–5 ACCEPTED.

Task 5 closed F-5.1 after two fix/re-review rounds.
F-5.2 remains closed as test/oracle misunderstanding; no contract delta.

Task 6:
READY_NOT_STARTED

Task-6 writer paths:
schemas/gate2/fault_recovery.json
src/gate2/faults.py
src/gate2/recovery.py
tests/gate2/integration/test_fault_recovery.py

Read-only reuse:
tests/gate2/rootc_fixtures.py

Root C remains immutable/read-only.

Current durable status says controller-budget handoff, not technical/authority/architecture blocker.

Before sending a fresh Root-F prompt, re-fetch the branch because DeepSeek may already have advanced again.

Latest preserved report:
live-root-updates/ROOT_F_TASK5_HANDOFF.md

## Root G — real-source editorial contract closure

Branch:
execution/execution-portfolio-20260924-v1/real-source-editorial-contract-closure

Base/head at design time:
d3b477db97541d7cd2775e7c42381eb4875de519

Task packet blob:
e8234c4117318a823c4e2651a8620b41539592d5

Authority v2 blob:
ce93a736295da7154bb1052fe4a3d3fec3ea07cc

State:
READY_FOR_DESIGN
IMPLEMENTATION_AUTHORIZED=false

Design result is preserved under root-g-h/02_ROOT_G_DESIGN_RESULT.md.

Do not approve or implement it from this snapshot. The new ChatGPT must independently assess it under the bias-control protocol.

## Root H — workspace verifier authorization

Branch:
execution/execution-portfolio-20260924-v1/workspace-verifier-authorization

Base/head at design time:
d3b477db97541d7cd2775e7c42381eb4875de519

Task packet blob:
eca71aaf386be165f0ead53b855eb45d681e37fb

Authority v2 blob:
ce93a736295da7154bb1052fe4a3d3fec3ea07cc

State:
READY_FOR_DESIGN
IMPLEMENTATION_AUTHORIZED=false

Design result is preserved under root-g-h/04_ROOT_H_DESIGN_RESULT.md.

Do not implement from this snapshot. The new ChatGPT must independently assess it under the bias-control protocol.

## Root expansion authority

Existing historical expansion authority v1 remains unchanged.

New additive design/materialization authority:
.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-expansion-authorization-20260925-v2.json

G/H materialization was authorized.
G/H design was authorized.
G/H implementation was NOT authorized.

## Shared verifier

scripts/verify-workspace.sh remains historically Gate-0-centric in its source-path allowlist.

Known unrelated/verifier-baseline findings may include:
- branch is not main;
- reference-pack source/map integrity;
- prototype .env.local;
- stale source authorization.

The objective of Root H is not "make the script exit 0".

## Reconciliation branch caution

The reconciliation branch observed at this handoff already contains prior-ChatGPT Root-G corrections.

For unbiased G/H Phase-1 analysis:
DO NOT read the Root-G/Root-H conclusions from that branch.

Use:
- canonical main;
- direct G/H branches;
- bootstrap/admin authority;
- Root G/H prompt/result files in this handoff.

After the fresh independent assessment has been written, reading the reconciliation branch is allowed in Phase 2.

## Global prohibitions unchanged

No:
- protected/archive media;
- provider/cloud/model calls;
- model/checkpoint downloads;
- real benchmark or real workload unless separately authorized;
- Gate promotion;
- production render/export;
- destructive Git;
- force push;
- silent main integration.

Source-native temporal authority remains mandatory.
Never infer VFR positions from seconds × nominal FPS.
