# Authority / preservation / scope review

run_id=run-20260913-macos-stage-b-evidence-closure
lane_id=review-authority
reviewed_sha=0f55e661d9b14cb213237f69a7792120727ec276
model=gpt-5.6-luna
reasoning=medium

## Checks performed

- Reviewed the approved execution plan at
  `origin/planning/macos-stage-b-evidence-closure-20260913@869e1e84931baf746b71d0ac791cea7c0341224c`; its blob matches the ledger's
  `1acd19ea7596f2ea78f46fbbf4dd279bd376133f`.
- Verified the six preservation refs locally and against `origin`; all resolve
  to the exact frozen SHAs recorded in the run ledger:
  `e29af835563bee9a1ca759a2fbeb7d4f1d62f508`,
  `755f5b2776921d02332fce55b2c1562dce982969`,
  `5cf695b47ba03f96984ac955950d57c012b9cef6`,
  `a8e012a67cbe8484d955bdf4bfd921233453f2df`,
  `68c0683ac127ec5bf87cf2c1e1bb73612f803855`, and
  `95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`.
- Confirmed the candidate diff is based on the signed-continuation lineage and
  does not modify any preservation ref. No tracked private key, model weight,
  virtual environment, cache, or provider credential artifact was found.
- Reviewed changed scripts for prohibited build/sign mutation, cloud/provider,
  protected-media, Gate-promotion, Network Extension, system-filtering, force-
  push, hard-reset, or destructive-cleanup behavior. No such operation was
  found in the candidate implementation.

## Finding

`macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift` and
`macos/stage_b/Tests/StageBSandboxRunnerTests/RunnerConfigTests.swift` are
changed by commit `bcbb1cf`, but neither path is in the approved lifecycle
lane ownership or any other lane's exclusive write set in the execution plan
and run ledger. The change adds `VIRTUAL_ENV` and a Python site-packages path,
which may be operationally related, but the run evidence contains no durable
scope exception, interface change request, or RED/GREEN record for this
additional production behavior. Exclusive ownership and the plan's TDD gate
therefore are not fully satisfied at the reviewed SHA. The main controller
should either revert these out-of-scope changes or record an explicit,
plan-authorized remediation with focused RED/GREEN evidence before final
certification.

The run ledger is also stale for closeout: it still marks orchestration
`ACTIVE`/`pending` although the reviewed SHA contains the controller and
repeatability implementation. This is bookkeeping rather than a preservation
drift, but it must be reconciled before certifier handoff.

## Verdict

NEEDS_WORK

blockers=out-of-scope RunnerConfig production/test changes lack durable scope exception and TDD evidence; run ledger orchestration state is stale
