# ChatGPT F — Input Manifest

Status: COMPLETE
Run: run-20260922-chatgpt-f-synthesis-v1

## Immutable planning inputs

- PLANNING_REF: c79452810718f114e3b21beed01756c602e41f27
- SYNTHESIS_INPUT_REF: 9d2de15951c10522263f831ed75fb0bb51d95d84
- canonical main at synthesis start: 12e3b199591511f46c9e885008ad69237f462fb7
- canonical main changed from expected launch value: NO
- synthesis branch: chatgpt/portfolio-synthesis-v1
- synthesis branch base: 12e3b199591511f46c9e885008ad69237f462fb7

## Accepted lane heads

| Lane | Branch | Accepted head | Controlling disposition |
| --- | --- | --- | --- |
| A | chatgpt/gate0-prep-v1 | 2833c24364db1b4a57db7d80fa7db47037e36e0f | PASS |
| B | chatgpt/gate1-prep-v1 | 4e1ab18cde0398f1c390b203005e0a67905d7329 | PASS after correction/re-review |
| C | chatgpt/gate2-prep-v1 | aeb35c442568da70372c12ccff66d3b30e07cd16 | PASS_WITH_FINDINGS |
| D | chatgpt/gate3-prep-v1 | 42ddc4e6f5d223b8ebbc11adfec92dac4b05c4e8 | PASS_WITH_FINDINGS |
| E | chatgpt/cross-cutting-portable-v1 | 1e46352bc12cafd5745f48268e711d44b12171d1 | PASS_WITH_FINDINGS after correction/re-review |

All five remote branch refs were freshly re-resolved at synthesis time and matched these accepted frozen heads exactly.

## Review heads

- R1: review/chatgpt-a-c-e-v1@4b60fa6188c94b080e19c8c977aec1517beebe79
- R2: review/chatgpt-b-d-v1@26217e83eed14902e97b804518c608963783f610

Both remote review refs were freshly re-resolved and matched the supplied controlling heads exactly.

## Mutable Gate authority

| Gate | Lane-time controller | Synthesis-time controller | Movement |
| --- | --- | --- | --- |
| Gate 0 | 246bc4abadbc74a7ff0690cd45b7b606c5354bbc | 246bc4abadbc74a7ff0690cd45b7b606c5354bbc | NONE |
| Gate 1 | fdb39ea358cbf8690321df2790696669818d91d6 | fdb39ea358cbf8690321df2790696669818d91d6 | NONE |
| Gate 2 | 2ff37268d032af7287fc1f685e0e76f5b7654d2d | 2ff37268d032af7287fc1f685e0e76f5b7654d2d | NONE |
| Gate 3 | af60ab8d42c481dbbd2ecb141f3d130ab16accc1 | af60ab8d42c481dbbd2ecb141f3d130ab16accc1 | NONE |

No controller advanced between lane execution and synthesis. No authority-movement delta is therefore required before consuming the lane conclusions.

## Current-main reconciliation

Current main remained exactly 12e3b199591511f46c9e885008ad69237f462fb7. No canonical-main delta exists to reconcile against the frozen lanes.

The current repository-level handoff contains a stale Gate-0 controller/frontier surface. That staleness is not treated as current authority. The freshly verified Gate-0 controller and reviewed Lane-A evidence establish the current Gate-0 frontier: certified and owner-approved evidence-DAG rev7 specification; frozen implementation plan remains PLAN_NEEDS_WORK; PB-1..PB-12 plan repair plus clean plan review must precede owner plan review.

## Raw lane material consumed

A: current-state.md; reproducibility-recovery-audit.md; capability-map.md; plan-remediation-packet.md; portable-verification.md; codex-residual.md; owner-decisions.md; summary.md.

B: manifest.md; current-state.md; benchmark-readiness-audit.md; metric-contract.md; evidence-templates.md; node-register.md; portable-verification.md; codex-residual.md; owner-decisions.md; summary.md.

C: current-state.md; measurement-contract-audit.md; real-workload-preregistration-candidate.md; portable-verification.md; codex-residual.md; owner-decisions.md; summary.md.

D: current-state.md; fvs-gate3-crosswalk.md; residual-reassessment.md; portable-verification.md; codex-residual.md; owner-decisions.md; summary.md. A dedicated D manifest does not exist; R2-D-02 establishes that immutable identities are reconstructable from current-state.md and summary.md, so this is non-blocking.

E: environment.md; test-surface-map.md; test-results.md; ffmpeg-portable-provenance.md; candidate-improvements.md; mac-verification-bundle-v1.md; codex-residual.md; summary.md.

## Raw review material consumed

- R1 lane-a-cold-review.md
- R1 lane-c-cold-review.md
- R1 lane-e-cold-review.md
- R1 lane-e-targeted-rereview.md
- R1 r1-contradictions.md
- R1 r1-overview.md
- R1 r1-remediation-requests.md
- R2 lane-b-cold-review.md
- R2 lane-b-targeted-rereview.md
- R2 lane-d-cold-review.md
- R2 r2-contradictions.md
- R2 r2-overview.md
- R2 r2-remediation-requests.md

Controlling review semantics:
- historical B NEEDS_WORK is superseded by the targeted B re-review at R2 final head;
- historical E NEEDS_WORK is superseded by the targeted E re-review at R1 final head;
- C-N1/C-N2 and R2-D-01/02/03 remain non-blocking findings that must survive synthesis.

## Synthesis-readiness result

Every required lane and review input was readable by exact ref. No required input is missing.
