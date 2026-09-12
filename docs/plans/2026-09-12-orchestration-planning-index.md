# Orchestration Planning Index

**Status:** navigation/index for planning history  
**Current preferred branch:** `planning/superpowers-orchestration-v2`  
**Repository-backed living handoff:** canonical `main` under `docs/project/`; Project-uploaded files are bootstrap/orientation only  
**Fresh canonical main observed during Issue #14 planning:** `main@d1db45ceb300d227793e2e901a0eb98660221bde`  
**Execution status:** Issue #13 terminated `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK`; Pilot 1 remains blocked. A new narrow launcher-evidence closure plan and exact Codex Goal are prepared, but the Goal is **not activated** and no implementation is authorized by this index.

For current project state, always read canonical `main` first:

1. `AGENTS.md`
2. `docs/INDEX.md`
3. `docs/project/00_PROJECT_CHARTER.md`
4. `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
5. `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
6. `docs/project/STATE_MAINTENANCE_PROTOCOL.md`

The repository handoff wins over stale planning-history assumptions.

---

## A. Architecture lineage

Read these planning-history documents in order when architectural rationale is needed:

1. `docs/superpowers/specs/2026-09-12-hierarchical-orchestration-design-v2.md`
2. `docs/audits/2026-09-12-independent-six-cycle-orchestration-review-v3.md`
3. `docs/audits/2026-09-12-v3-user-clarifications-and-consistency-pass.md`
4. `docs/audits/2026-09-12-post-issue12-terminal-reconciliation.md`
5. `docs/audits/2026-09-12-post-issue13-terminal-reconciliation.md`

The architecture north star remains:

`Gate-0 synthetic COMPLETE -> 2-controller Pilot 1 -> measured disposition -> possible 3–4-controller / broader separately authorized cross-Gate expansion`.

Issue #13 and the new narrow continuation do not change this topology.

---

## B. Preserved Issue #13 planning/execution history

Supporting repository/code audit:

- `docs/audits/2026-09-12-issue13-residual-closure-planning-audit.md`

Base `superpowers:writing-plans` artifact:

- `docs/superpowers/plans/2026-09-12-gate0-residual-synthetic-certification-closure.md`
- blob: `7db42f3cad4cf48c8ae957641e3769f556d95021`

Normative launcher evidence-binding amendment:

- `docs/superpowers/plans/2026-09-12-gate0-residual-closure-amendment-1-launcher-evidence-binding.md`
- blob: `0e8db8d78aaaa05f1843753ee893a42032c7a921`
- approved plan-set commit: `43b88062056a9f4df3d7b12103e7c37b34ac219c`

Executed Goal:

- `docs/goals/issue-13-close-gate0-residual-synthetic-certification-blockers-goal.md`
- Goal preparation commit: `93abfa3aa3fa035e556fd1654f032168bb9205d0`
- Goal blob: `4099164efb2ce5d56955079cccd714875fef16d2`

Durable run evidence:

- `docs/agent-runs/run-20260912-issue13-residual/ledger.md`
- `docs/agent-runs/run-20260912-issue13-residual/lanes/`

Issue #13 terminal implementation/certification state:

- `CERTIFIED_CANDIDATE_SHA = ce42cdc8e9137963e8941b4fed0c0a5accfacbd7`
- `CLOSEOUT_HEAD_SHA = fc8320ac0b4bce628627497cf6f9045dfb55fce2`
- final Issue #13 bookkeeping head observed before independent handoff refresh: `8091dc1710838fd891790482c571f50a86932e05`
- full synthetic suite evidence: `168 passed`
- CERT-A: PASS
- CERT-B: NEEDS_WORK
- CERT-C: PASS
- final substantive verdict: `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK`

Detailed independent reconciliation:

- `docs/audits/2026-09-12-post-issue13-terminal-reconciliation.md`

---

## C. Current residual scope

The broad Issue #13 R1/R2/R3 closure must not be reopened wholesale.

The remaining bounded CERT-B dependency cone is only:

1. durable Amendment-1 regression coverage for launcher flag, mount mode/order, environment binding, interpreter invocation, CLI argument shape, and config-digest drift;
2. an injectable/observable exec seam proving the exact last-validated final argv reaches exec;
3. explicit final observed `argv_digest` / `mount_policy_digest` equality against the exact transported attestation fields and config-bound values;
4. focused + full deterministic verification and fresh certification under a new bounded remediation budget.

Actual Linux `/usr/bin/bwrap` + required Python host execution may remain `NOT_OBSERVED` if unavailable; it is not the current certification blocker.

Because Issue #13 already consumed its one permitted whole-branch remediation generation, this residual work is a new bounded task/Goal rather than an unrecorded second Issue #13 remediation loop.

GitHub Issue #14 was queried during planning and was **not found**. The Issue #14 label below is therefore only a prepared Goal/file naming convention, not evidence that a tracker Issue exists.

---

## D. Prepared narrow continuation

`superpowers:writing-plans` artifact:

- `docs/superpowers/plans/2026-09-13-gate0-launcher-evidence-certification-closure.md`
- plan creation commit: `2552d20cf651b2b79627ca60db3d9512528ca8c3`
- plan blob: `350d19de9895534c98a405ee5c694ee643219da4`

Prepared exact Codex Goal:

- `docs/goals/issue-14-close-gate0-launcher-evidence-certification-blockers-goal.md`
- Goal preparation commit: `7f6041599bd3e974785a61a6fa1fc7e5ce5d5af5`
- Goal blob: `b10ec2c10e5d87cdf903e34f30f895455a8029c5`
- status: `PREPARED — DO NOT EXECUTE UNTIL THE USER EXPLICITLY ACTIVATES THIS GOAL`

The plan intentionally uses one serialized implementation writer for B1 -> B3 -> B2 because the work shares one launcher/test ownership cone. It permits concurrency only for fresh review-only certifier lanes after an immutable certification SHA exists.

Evidence-discipline clarification:

- B1 mutation tests that already pass on the current implementation are recorded as baseline characterization/regression GREEN; do not fabricate RED history;
- every actual behavior change required for B2/B3 must have observed RED -> minimal GREEN -> regression;
- any unexpected B1 mutation that does not fail closed becomes a real behavior defect and enters `systematic-debugging` + TDD.

No fresh architectural or contract ambiguity was found while writing the plan. No new mechanism, schema, package, provider, runtime, or Gate was introduced.

---

## E. Activation boundary

The prepared Goal is not execution authority by itself.

Execution requires an explicit current user activation instruction. At activation, the executor must freshly fetch canonical `main`; the planning anchor is not a frozen execution base promise.

The Goal authorizes only the narrow B1/B2/B3 dependency cone and one new bounded whole-branch remediation generation followed by one fresh recertification generation.

It does not authorize:

- tracker Issue creation;
- Pilot 1;
- real archive/media execution;
- model downloads;
- provider/cloud calls;
- external runtime network egress;
- package/dependency changes;
- Gate 1–3 execution;
- source mutation;
- real-media editing/render/export;
- production promotion;
- destructive cleanup.

Pilot 1 remains blocked until a fresh Gate-0 synthetic `COMPLETE` result is independently reconciled into the repository-backed living handoff.

---

## F. Durable state ownership

Repository protocol remains:

- execution controllers own task-local code/tests/ledgers/lane memos/receipts/candidate SHAs;
- execution controllers do not normally update global `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` as part of their own success claim;
- an independent reconciliation agent updates the canonical handoff after material terminal results;
- `02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` changes only if orchestration architecture materially changes;
- `00_PROJECT_CHARTER.md` changes only if durable mission/invariants change;
- the user is not required to manually synchronize ChatGPT Project files.

---

## G. Empirical / authorization boundaries

Do not infer or manufacture:

- actual Linux host sandbox execution when unavailable;
- real archive/media execution;
- local-model feasibility/inference;
- provider/cloud behavior;
- Gate-0 real-corpus outcome;
- Gate 1–3 execution authorization;
- two-controller speedup/capacity;
- CPU/RAM/IO/FFmpeg safe concurrency envelope;
- Pilot-1 `PILOT_BASE_SHA`;
- final 3–4-controller scale decision.

No planning artifact by itself authorizes implementation, real media/archive execution, model downloads, provider/cloud calls, later Gates, destructive actions, or Pilot 1.

## H. Prepared Pilot-1 activation planning

After independent Issue #14 reconciliation established `M3_SYNTHETIC_READY`, the next planning artifacts are:

- `docs/superpowers/plans/2026-09-13-pilot-1-activation.md`
- `docs/goals/issue-15-pilot-1-activation-goal.md`
- status: planning-only; Goal not activated

The plan preserves exactly two top-level controllers, immutable `PILOT_BASE_SHA`, bounded concurrency characterization, deferred portfolio integration, three-lane whole-state certification, and a measured 3–4-controller expansion decision. It does not authorize real/protected archive execution, model downloads, provider/cloud calls, external egress, later Gates, production promotion, or destructive cleanup.
