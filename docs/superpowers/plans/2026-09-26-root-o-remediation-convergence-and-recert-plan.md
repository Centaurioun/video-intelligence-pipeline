# Root-O Remediation Convergence and Re-certification Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development for the two independent remediation roots and fresh review; use superpowers:using-git-worktrees for every execution branch. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Converge independently reviewed fixes for PROB-ROOT-O-012 and PROB-ROOT-O-001 into one immutable software candidate, consume the durable PROB-ROOT-O-002 admin fix, and run a fresh Root-O cold re-certification.

**Architecture:** R1 and R2 remain independent product histories rooted at the original certified candidate. A separate convergence root history-preservingly merges the two accepted product heads and makes no new product edits. Admin authority remains external metadata. A new fresh Root-O re-certification root then reviews the converged candidate from zero assumptions.

**Tech Stack:** Git worktrees, Python 3.11 Gate-0 environment, Python 3.14 project environment, pytest, existing verification scripts, installed local ffmpeg/ffprobe only for generated-media checks.

**Spec:** `docs/superpowers/specs/2026-09-26-root-o-remediation-package-v1-design.md`

## Global Constraints

- Original Root-O subject: `458960a855800ff915a7ab26f7f511f6dcfbf557`.
- R1 and R2 must each start from that exact subject.
- R3 is admin-only and must never be merged into a product branch.
- Convergence merge order: VIP-FVS 012 remediation -> Gate-2 001 remediation.
- No conflict resolution is authorized in convergence. Any product merge conflict is a STOP.
- No canonical-main merge/mutation.
- No Gate promotion.
- No provider/model calls, downloads/install, protected/archive media, production export, Chapter-2 execution, destructive Git, rebase of accepted histories, or force push.
- Fresh Root-O re-certification must use a new context, not the authoring remediation contexts.

## Review Focus

- Convergence tree must be exactly the union of two accepted remediation product/test diffs.
- PROB-ROOT-O-012 must be reproduced RED on the old subject and green on the converged candidate using the real installed ffprobe/generated-media path.
- PROB-ROOT-O-001 must be reproduced RED on the old subject and refused on the converged candidate with producer and verifier independent.
- SOURCE-AUTH must be 0 unauthorized under the fresh re-certification identity due to historical presence, not current product-write authority.
- All Root-O material/deferred findings remain classified; successful blocker remediation must not silently erase unrelated debt.

---

### Task 1: Accept each remediation root independently

- [ ] **Step 1: Verify R1 terminal**

Require:
- exact base subject;
- TDD RED->GREEN evidence;
- fresh code review;
- only authorized paths changed;
- VIP-FVS and protected temporal regressions green;
- command-only real ffprobe/generated-media proof green;
- local == remote.

Freeze:
`R1_PRODUCT_TERMINAL_SHA`.

- [ ] **Step 2: Verify R2 terminal**

Require:
- exact base subject;
- TDD RED->GREEN evidence;
- fresh code review;
- only authorized paths changed;
- Gate-2 suite green;
- Root-O workload exploit refused;
- producer/verifier independence proven;
- K public-interface digest unchanged;
- local == remote.

Freeze:
`R2_PRODUCT_TERMINAL_SHA`.

- [ ] **Step 3: Verify R3 admin terminal**

Require:
- new admin SHA;
- no verifier-script edit;
- exact 1 Root-J + 5 Root-L historical source-presence entries;
- Root-O/re-cert identity SOURCE-AUTH `unauthorized-count=0`;
- no current-write grant to review-only root;
- local == remote.

Freeze:
`R3_ADMIN_SHA`.

### Task 2: Materialize remediation convergence

**Root id:** `root-o-remediation-convergence-v1`

**Base:** original subject `458960a8...`.

- [ ] **Step 1: Create isolated worktree/branch from exact base**

Verify clean exact base before merge.

- [ ] **Step 2: Merge R1 product terminal history-preservingly**

No squash/tree overlay.

If conflict: `ROOT_O_REMEDIATION_CONVERGENCE_BLOCKED_CONFLICT_R1`.

- [ ] **Step 3: Merge R2 product terminal history-preservingly**

If conflict: `ROOT_O_REMEDIATION_CONVERGENCE_BLOCKED_CONFLICT_R2`.

- [ ] **Step 4: Audit union**

Diff from original subject must consist only of:
- R1 authorized source/test paths;
- R2 authorized source/test paths;
- convergence evidence paths.

No extra product/test/script/schema/config path.

### Task 3: Certify the converged candidate

- [ ] **Step 1: PROB-ROOT-O-012 closure proof**

Using generated local media and installed ffprobe, run the product exact probe/preparation path.

Require measured frame PTS observed and real-source preparation proceeds through the former failure boundary.

- [ ] **Step 2: PROB-ROOT-O-001 closure proof**

Run the exact semantically-forged key-complete workload reproducer.

Require producer refusal; also construct/re-digest a bundle bypassing producer and require independent verifier refusal.

- [ ] **Step 3: SOURCE-AUTH proof**

With admin fixed to `R3_ADMIN_SHA`, run contract tests and workspace verifier.

Require `unauthorized-count=0`, no DENY.

- [ ] **Step 4: Gate-0 partition**

Run Gate-0 sanctioned Python 3.11 suite and complete verifier axes correctly, including config/digest axes in a command form that actually executes them.

Require full green.

- [ ] **Step 5: Non-Gate-0 whole-tree partition**

Run the established Python 3.14/importlib command excluding Gate-0 and sanctioned embedding test.

Require 0 failed/errors; reconcile skips/xfails.

- [ ] **Step 6: Focused final suites**

Freshly run/reconcile:
- Gate-1;
- Gate-2;
- Gate-3;
- VIP-FVS;
- persistent-index;
- Root-G exact 132 nodes;
- CFR exact 3;
- DEF-8;
- A-prime;
- compile/import;
- K digest;
- SOURCE-AUTH;
- secret/prohibited scans.

- [ ] **Step 7: Freeze candidate**

Set:
`ROOT_O_REMEDIATION_CANDIDATE_SHA=<exact tested merge candidate>`.

Any later evidence-only commits must not relabel candidate.

### Task 4: Fresh Root-O re-certification

**Root id:** `root-o-recertification-v1`

- [ ] **Step 1: Start a new/fresh DeepSeek context**

Do not reuse R1/R2/convergence execution context.

- [ ] **Step 2: Materialize review root from exact remediation candidate**

Review-only first pass. No repair authority inside re-certification.

- [ ] **Step 3: Consume original Root-O evidence**

Revisit:
- PROB-ROOT-O-012;
- PROB-ROOT-O-001;
- PROB-ROOT-O-002;
- all MATERIAL_NONBLOCKING/deferred Root-O findings.

Do not mark an item closed solely from author reports.

- [ ] **Step 4: Independently falsify blocker closures**

At minimum one lane each for:
- real-source toolchain;
- Gate-2 evidence boundary;
- SOURCE-AUTH/governance;
- test-efficacy/false-green;
- whole-pipeline E2E.

- [ ] **Step 5: Repeat deterministic final verification**

Require full green under correct environment partitioning.

- [ ] **Step 6: Terminal disposition**

Only if no load-bearing blocker remains:

`SOFTWARE_ARCHITECTURE_COMPLETE_FOR_CURRENT_CHARTER`

Otherwise:
`ROOT_O_RECERT_BLOCKED_<CAUSE>`

No canonical-main integration occurs in either case.
