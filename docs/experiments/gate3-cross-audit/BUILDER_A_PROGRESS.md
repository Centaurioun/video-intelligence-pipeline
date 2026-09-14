# Builder A — Progress Ledger

**Branch:** `experiment/gate3-builder-a-reuse-v1`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Gate maturity:** `M1_CONTRACTED`  

## Milestone 0 — Authority/bootstrap

- VERIFIED role assignment on owned branch.
- VERIFIED common authority base and branch parentage.
- READ cross-audit design, execution plan, decision log, status dashboard and operator runbook from `planning/gate3-sandbox-cross-audit-v1`.
- READ `AGENTS.md`, `docs/INDEX.md`, the approved Gate-3 design, the current Gate-3 implementation plan, the latest Gate-3 certification outcome, and `B2_REPAIR_SPEC.md` at the authority base.
- CONFIRMED Builder A must not inspect Challenger B implementation before Candidate A freeze.
- CONFIRMED only this branch is writable.

## Milestone 1 — Reuse classification

Created `BUILDER_A_REUSE_MANIFEST.md` covering Tasks 1–38.

Current strategy:

1. mechanically reuse the latest non-superseded plan implementation;
2. apply only the known later repairs proven by durable evidence;
3. create durable candidate source/tests/schemas/scripts;
4. distinguish static materialization from fresh local runtime evidence;
5. freeze exact Candidate A SHA and stop writing.

## TDD / runtime evidence rule for this GitHub-only builder

The source plan contains historical RED/GREEN commands and disposable rehearsal evidence. Candidate A will preserve those regression tests and their intended RED reason where the evidence is durable. This builder cannot execute the user's Mac-local environment, therefore:

- no fresh RED/GREEN execution is claimed here;
- behavior-changing patches must have explicit regression tests in Candidate A;
- Mac/FFmpeg/full-suite observations remain `NOT_OBSERVED` / `RUNTIME_REVALIDATION_REQUIRED`;
- later DeepSeek validation must execute the exact frozen Candidate A SHA.

## Six-Cycle checkpoint A

### Cycle 1 — authority / traceability
PASS for materialization start: exact base, role, branch, approved spec/plan and latest residual evidence identified.

### Cycle 2 — implementation quality
PENDING: durable code not yet materialized.

### Cycle 3 — verification / adversarial evidence
PENDING: tests will be authored/reused, runtime evidence not claimable here.

### Cycle 4 — architecture / integration
PASS for start: no redesign; T1–T11 and approved Gate-3-local interfaces remain authority.

### Cycle 5 — repository / execution readiness
PENDING: candidate file tree not yet created.

### Cycle 6 — strategic / cost efficiency
PASS for chosen method: reuse-first materialization avoids repeating already-paid Gate-3 R&D.

## Next action

Materialize the candidate implementation and patch the known B2/M-8/mechanical residuals without opening another broad research cycle.