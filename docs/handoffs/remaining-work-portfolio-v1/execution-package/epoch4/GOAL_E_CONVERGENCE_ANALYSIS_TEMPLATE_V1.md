# Epoch 4 Template — E: Convergence Analysis V1

**Activation:** DORMANT_CONDITIONAL  
**Mode:** READ-ONLY convergence analysis

## Entry

Require immutable terminal candidate SHAs for the branches being considered and a current owner-approved reason to converge them.

Do not analyze moving worktrees as if they were frozen candidates.

## Mission

Compare selected terminal candidates and produce the complete convergence evidence needed for resolution design.

No merge. No product edits. No preferred winner by convenience.

## Analyze

For each candidate and candidate pair:
- ancestry/base;
- changed paths;
- public APIs;
- schemas/config;
- temporal/evidence semantics;
- source/provenance identity;
- authority assumptions;
- produced/consumed contract deltas;
- tests/verification provenance;
- deferred/open Problems;
- environment deviations;
- same-file textual conflicts;
- semantic conflicts without textual overlap;
- superseded behavior;
- convergence cost.

Use a flat read-only swarm with unique report files.

## Outputs

Write a planning branch with:
- `CONVERGENCE_ANALYSIS.md`
- `CANDIDATE_PAIR_MATRIX.json`
- `CONTRACT_DELTA_MATRIX.json`
- `PROBLEM_MATRIX.json`
- `RESOLUTION_INPUT.json`
- `HANDOFF.json`

## Six cycles

1. fresh immutable refs;
2. candidate/problem coverage;
3. dependency/semantic conflict falsification;
4. authority/contract mismatch;
5. convergence-cost/order challenge;
6. independent red-team of the analysis.

## Terminal

`E_CONVERGENCE_ANALYSIS_COMPLETE`

Return artifact paths and material conflicts only.
