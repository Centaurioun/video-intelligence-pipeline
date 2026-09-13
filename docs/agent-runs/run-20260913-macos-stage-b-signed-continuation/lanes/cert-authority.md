# Authority / Safety / Preservation Review

## Identity

- run_id: `run-20260913-macos-stage-b-signed-continuation`
- lane_id: `cert-authority`
- task: review authority, preservation, scope, forbidden fallbacks, and whether the terminal `NEEDS_WORK` disposition is justified
- model/reasoning: `gpt-5.6-luna` / `medium` (dispatch contract)
- worktree_path: `/private/tmp/vip-stageb-cert-authority`
- branch: `agent/run-20260913-macos-stage-b-signed-continuation/cert-authority`
- base_sha: `b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3`
- head_sha: `b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3`
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/agent-runs/run-20260913-macos-stage-b-signed-continuation/lanes/cert-authority.md`

## Commands and evidence

The lane preflight was clean: isolated non-main worktree, expected branch, and exact assigned base/head SHA. I read the repository guidance, project charter/current handoff, orchestration/maintenance protocol, run ledger, and terminal report. I also ran:

```text
git diff --stat a8e012a67cbe8484d955bdf4bfd921233453f2df HEAD
git diff --check a8e012a67cbe8484d955bdf4bfd921233453f2df HEAD
git merge-base --is-ancestor a8e012a67cbe8484d955bdf4bfd921233453f2df HEAD
git show-ref
git ls-files (large-file size check)
```

The continuation HEAD is a descendant of the preserved blocked Stage-B head. The changed-path set is limited to the Stage-B runner/configuration, its focused tests, and the run ledger/terminal report; no protected media, model weights, venv, cache, or binary is tracked. The named preservation refs resolve to the exact required SHAs:

```text
archive/linux-bwrap-pre-macos-pivot-20260913        e29af835563bee9a1ca759a2fbeb7d4f1d62f508
archive/macos-native-pivot-base-20260913            755f5b2776921d02332fce55b2c1562dce982969
implementation/macos-stage-a-20260913              5cf695b47ba03f96984ac955950d57c012b9cef6
implementation/macos-stage-b-app-sandbox-feasibility-20260913
                                                       a8e012a67cbe8484d955bdf4bfd921233453f2df
```

The signing diagnostic and Stage-A certification refs are present at the expected SHAs. Canonical `main` resolves to `e9914e06b9175e06e183b45b95ccb19ed4dff2c5` in this clone. No evidence in the changed files indicates protected/archive processing, held-out/scored Gate-0, Issue #17 activation, Gate promotion, MPS/CUDA, provider/cloud inference, model mutation/download, Network Extension/system filtering, or a Linux preservation mutation. No force push, hard reset, clean, destructive cleanup, private-key export, or credential handling is evidenced.

## Scope and disposition review

The run stayed on synthetic/non-protected inputs and preserved the historical blocked branch. The terminal report explicitly records the fresh signing gate, real signed synthetic execution, App Sandbox filesystem allow/deny evidence, runtime/model/tool identities, and focused regression results.

The terminal `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK` disposition is justified. Required evidence remains absent, not merely unreported:

1. The five required network probes (remote TCP, loopback TCP, DNS/UDP, proxy-shaped, provider-shaped) were not materialized into the Stage-B receipt, so no measured App Sandbox network-denial result or zero-payload evidence exists.
2. An explicit lifecycle/no-orphan record was not emitted into the receipt.
3. The same signed app was not run twice with a repeatability comparison.
4. Review-wave closure and three independent certifier PASS results were not performed.

These gaps prevent PASS under the supplied strict criteria. The appropriate outcome is `NEEDS_WORK`, not `BLOCKED`: signing is usable and the signed synthetic execution completed, while the remaining work is bounded evidence/receipt closure rather than an external signing or host prerequisite.

## Findings / caveats

- `git diff --check` reports one trailing-whitespace warning in the pre-existing terminal report line containing Markdown hard-break spaces. This is a hygiene issue, not an authority/preservation blocker; it should be corrected by the canonical integrator only if included in a bounded remediation.
- The three audit filenames named in the continuation prompt are not present at this historical continuation base; this does not invalidate the run because the run ledger/report contain the direct predecessor linkage and exact preservation refs, but canonical reconciliation should verify those current-main audit paths separately.
- The project handoff read from this base is older than the continuation prompt's expected current-main state; explicit prompt authority and the measured Git refs control this lane review.

## Verdict

`NEEDS_WORK`

Authority and preservation checks pass. The terminal disposition is correctly conservative because required network, lifecycle, repeatability, receipt, review, and certification evidence remains `NOT_OBSERVED`/incomplete. No scope violation was found.

