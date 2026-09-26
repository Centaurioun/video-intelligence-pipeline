# Codex — Root-O SOURCE-AUTH Contract Ordinal Remediation

YOU ARE THE FRESH CODEX MAIN EXECUTOR FOR THE TEST-ONLY SOURCE-AUTH CONTRACT REMEDIATION.

Use a NEW / FRESH Codex instance.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

## Frozen refs

Canonical main:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Software base:
`458960a855800ff915a7ab26f7f511f6dcfbf557`

Current admin authority:
`61acbe895adb4fed58e3883f34ca683f090823d3`

Planning ref:
`planning/software-architecture-torrent-completion-v1@f1da4fad5feb3bca35f1ebb03b2cbabf63130458`

Plan:
`docs/superpowers/plans/2026-09-26-root-o-source-auth-contract-ordinal-remediation-plan.md`

Codex parallel profile:
`docs/handoffs/software-architecture-completion-20260925-v1/prompts/CODEX_PARALLEL_SUBAGENT_EXECUTION_PROFILE.md`
blob:
`f3434bd9ccadf499f5169cfe11b826c21d5714ab`

Authority:
`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-source-auth-contract-ordinal-remediation-authorization-20260926-v1.json`
blob:
`4072a4072a8732d3c81ef0c12545884b3c599ab6`

Task packet:
`.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260926-root-o-source-auth-contract-ordinal-remediation/task-packet.json`
blob:
`0b54b8229b55a073cf5b52aa67842fec8f4bfc5a`

## Root identity

root_id:
`root-o-source-auth-contract-ordinal-remediation`

branch:
`execution/software-architecture-completion-20260925-v1/root-o-source-auth-contract-ordinal-remediation`

worktree:
`/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-o-source-auth-contract-ordinal-remediation`

Base:
`458960a855800ff915a7ab26f7f511f6dcfbf557`

## Exact write authority

Modify only:

`tests/scripts/test_verify_workspace_source_authorization.py`

plus the exact evidence files listed in the task packet.

Do not modify:
- src/**
- scripts/verify-workspace.sh
- schemas/**
- config/**
- admin authority from this execution root
- canonical main

## Parallel sub-agent requirement

Read and follow the Codex parallel execution profile.

Before editing, decompose useful independent work and dispatch fresh sub-agents concurrently.

For this small task, use at least these three independent fresh read-only lanes if the harness supports them:

1. CONTRACT-INTENT LANE
   - inspect the failing real-manifest test;
   - determine what contract it is supposed to prove;
   - determine whether removing the fixed amendment count weakens any intended invariant.

2. AUTHORITY-STATE LANE
   - inspect current admin manifest and amendment records;
   - verify current ordinals and identity/base-link semantics;
   - confirm ordinal cardinality is authority-data-driven.

3. NEGATIVE-CONTROL LANE
   - inspect all duplicate/non-monotonic/missing/mismatch ordinal tests;
   - identify which tests preserve the fail-closed behavior independently of the real-manifest test.

These lanes are READ-ONLY.
They must not duplicate implementation.
The main Codex remains the sole writer/integrator.

After implementation, use a fresh reviewer sub-agent on the exact one-file diff.

Do not use agent count as a goal; do not create redundant lanes beyond useful independent analysis.

## Mandatory reproduction

Before edit:

Run the exact complete SOURCE-AUTH contract suite against current admin authority.

Required baseline:
- 66 passed;
- exactly 1 failed;
- failing node:
  `test_real_amendment_records_match_manifest_identity`;
- current real amendment ordinals:
  `[1, 2, 3]`;
- failure caused by stale final assertion expecting `[1, 2]`.

If the failure set differs:
STOP and use systematic-debugging.

## Repair

Preserve every existing generic per-entry assertion in the real-manifest test:
- schema;
- record type;
- status;
- record_id;
- integer positive ordinal;
- strictly increasing order;
- manifest/record ID equality;
- manifest/record ordinal equality;
- manifest/record base-link equality.

Remove or replace only the fixed cardinality assumption.

DO NOT change it to:
`[1, 2, 3]`

The test must remain valid for future non-empty amendment sequences that satisfy the generic contract.

Do not touch the dedicated synthetic ordinal tests.

## Verification

Freshly run:
1. formerly failing real-manifest node;
2. complete SOURCE-AUTH contract suite — require 67 passed, 0 failed;
3. focused duplicate/non-monotonic/missing/mismatch negative-control nodes;
4. workspace SOURCE-AUTH runtime proof using current admin authority.

Required runtime:
- current root identity resolves to this remediation root;
- unauthorized-count=0;
- no SOURCE-AUTH DENY.

Then fresh reviewer sub-agent checks:
- no contract weakening;
- no fixed cardinality moved elsewhere;
- negative controls remain effective;
- only authorized file changed.

After review rerun the full SOURCE-AUTH contract suite.

## Diff / durability

Exact product/test diff from base must contain only:

`tests/scripts/test_verify_workspace_source_authorization.py`

plus authorized evidence paths.

Freeze the test-remediation terminal SHA separately from later evidence-only commits.

Push non-force.
Fetch back.
Require local == remote.

Canonical main must remain unchanged.

## Terminal

Only if every proof passes:

`ROOT_O_SOURCE_AUTH_CONTRACT_ORDINAL_REMEDIATION_COMPLETE`

Report:
- test-remediation terminal SHA;
- final evidence head if different;
- pre-edit 66/1 reproduction;
- exact one-file test diff;
- post-edit 67/67;
- negative-control results;
- SOURCE-AUTH runtime result;
- parallel lane summaries;
- fresh review result;
- main unchanged;
- local==remote.

Otherwise preserve evidence and return exact blocker.
