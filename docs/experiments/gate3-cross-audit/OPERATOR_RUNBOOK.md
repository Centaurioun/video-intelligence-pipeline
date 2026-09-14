# Gate 3 Sandbox Cross-Audit — Owner Operator Runbook

## What to watch

Primary dashboard:

`docs/experiments/gate3-cross-audit/STATUS.md`

Design:

`docs/superpowers/specs/2026-09-14-gate3-sandbox-cross-audit-design.md`

Execution plan:

`docs/superpowers/plans/2026-09-14-gate3-sandbox-cross-audit-execution.md`

Decision history:

`docs/experiments/gate3-cross-audit/DECISION_LOG.md`

## Session map

### Session A — Builder A

Create by branching the existing context-rich Gate-3 coordinator chat. Give it the Builder A kickoff prompt. It writes only:

`experiment/gate3-builder-a-reuse-v1`

Goal: reuse existing Gate-3 R&D and materialize the primary durable candidate. Stop at frozen Candidate A SHA.

### Session B — Challenger B

Create as a fresh ChatGPT session. Give it the Challenger B kickoff prompt. It writes only:

`experiment/gate3-challenger-b-v1`

Goal: independently attack only the load-bearing residual/high-risk surfaces. It must not read Candidate A before Candidate B freeze.

### Session C — Master Auditor

This original chat. It writes audit reports only to:

`audit/gate3-master-auditor-v1`

Do not start candidate audit until candidate freeze SHA exists.

### Session D — Cold Code Auditor

Create as a fresh ChatGPT session. Give it the Cold Auditor bootstrap prompt. It writes audit reports only to:

`audit/gate3-cold-code-auditor-v1`

It must not read Master reports until its own A-only, B-only, and A-vs-B reports are frozen.

## Execution order

### Stage 1 — Candidate work

Builder A and Challenger B may run in parallel.

Wait until both freeze exact SHAs.

### Stage 2 — Baseline audits

Use separate prompts for every report.

Master:
1. A-only
2. B-only
3. A-vs-B

Cold:
1. A-only
2. B-only
3. A-vs-B

The two auditors may work in parallel, but neither reads the other's reports yet.

### Stage 3 — Cross-audit

Only after both baseline triples are frozen:

1. Master reviews Cold triple.
2. Cold reviews Master triple.

No default response-to-response loop.

### Stage 4 — Reconciliation

Master produces `FINAL_RECONCILIATION.md` after both cross-reviews exist.

Owner reviews reconciliation.

### Stage 5 — Selected candidate

Only after owner checkpoint, create the selected/hybrid branch from the reconciliation-approved base SHA. Integrate only explicitly approved candidate changes. Freeze SHA.

### Stage 6 — DeepSeek runtime validation

Only then create the DeepSeek validation/repair branch from the selected frozen SHA.

DeepSeek runs local Python/filesystem/FFmpeg/ffprobe/full-suite/adversarial/resource checks. It does not redesign Gate 3.

### Stage 7 — Bounded repair / disposition

Default maximum two targeted repair generations after first full local validation. Then either accept for a separate Gate-3 integration decision or stop `NEEDS_WORK`.

## User transfer rule

When a session reports completion, paste its final report back into the Master Auditor chat. The Master Auditor independently verifies GitHub state before advancing `STATUS.md` or issuing the next prompt.

Do not advance based only on an agent narrative.

## Safety shortcut

If confused about where to send a prompt, consult `STATUS.md`. The first unchecked stage determines the next actor. If branch ownership is unclear, stop rather than sending a writer to another role's branch.