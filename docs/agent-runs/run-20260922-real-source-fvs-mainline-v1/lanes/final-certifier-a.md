# Final certifier A — real-source FVS mainline reconciliation

## Identity and preflight

- run_id=`run-20260922-real-source-fvs-mainline-v1`
- lane_id=`cert-a`
- effective_model=`gpt-5.6-luna`
- reasoning=`medium`
- repository_root=`/tmp/goal-real-fvs-cert-a`
- worktree_path=`/tmp/goal-real-fvs-cert-a`
- branch=`agent/run-20260922-real-source-fvs-mainline-v1/cert-a`
- base_sha=`d7710c505bbd731407bdec3013a12f9a36a73a56`
- head_sha_at_preflight=`d7710c505bbd731407bdec3013a12f9a36a73a56`
- write_mode=`REVIEW_ONLY`
- allowed_write_paths=`docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/lanes/final-certifier-a.md`
- preflight=`PASS`; worktree was clean and isolated, and the assigned head matched the expected SHA.

## Scope and evidence reviewed

Reviewed the pasted goal, repository guidance, `docs/INDEX.md`, current project
handoff overlays, the mainline ledger, the selected-path/reconciliation memos,
the test-matrix memo, implementation source under `src/vip_fvs/`, schemas under
`schemas/vip_fvs/`, and the adversarial/integration tests. The selected mainline
surface is additive and retains the current-main documentation overlays; the
candidate does not replay the remediation branch wholesale.

The implementation and evidence preserve the intended boundary: source-native
PTS/timebase measurements are distinct from semantic matches; REAL preparation,
editorial decision, sealed plan, local preview, independent verifier/QC, and
digest-bound receipt are separate lifecycle stages; `production_eligible` and
`export_eligible` remain false; visual/audio observation and archive-wide quality
remain `NOT_OBSERVED`.

## Commands and observed results

All commands ran read-only except creation of this memo; no real/archive media,
provider, cloud, network, model download, or production/export execution was
performed.

1. `PYTHONPATH=.:src:experiments uv run --with pytest --with numpy --with Pillow python -m pytest -q tests/vip_fvs/unit tests/vip_fvs/integration tests/vip_fvs/adversarial`
   — **254 passed**.
2. Explicit adapter/receipt/verifier/CLI isolation subset from the mapped
   matrix — **55 passed**.
3. `... pytest -q tests/gate0 tests/gate3` — **180 passed**.
4. Persistent-index suite excluding the documented torch-dependent
   `test_embedding.py` — **160 passed, 10 skipped**. Skips are the inherited
   absent `/tmp/opt_media/cfr.mp4` and `/tmp/opt_media/vfr.mp4` fixtures; they
   are not relabeled as passes.
5. `git diff --check aed09ca6404c20609d6d14bd11e46e8392254fb9..HEAD` found
   historical whitespace diagnostics in imported run records only; no new
   product correctness issue was identified.
6. `bash scripts/verify-workspace.sh` — expected context/baseline failures:
   local branch is not `main` (certifier isolation), reference-pack source/map
   integrity, prototype `.env.local` policy, and the verifier's stale source
   allowlist rejecting the accepted `src/vip_fvs/real_receipt.py`. The script's
   high-confidence tracked-secret scan **passed**. These failures are reported,
   not “fixed” by mutating unrelated files.

## Adversarial direct-API assessment

No load-bearing bypass was found in the reviewed seams or tests. The measured
source probe rejects URL/protocol-like locators, missing/ambiguous video
streams, invalid timebases, malformed/nonzero probe results, missing explicit
executables, and source mutation; it invokes argv with `shell=False` and
requests frame/packet PTS evidence. The local preview adapter binds the sealed
authorization to source/output paths, source revision/digest, measured PTS and
timebase, tool digests/configuration, plan/mapping digests, and non-production
scope; it uses non-overwriting staging/publication and refuses production/export
claims. The independent verifier re-probes source/output and rechecks source,
tool, stream, timebase, PTS, output digest/size, and scope. Closed receipt
schemas and receipt constructors reject unknown fields and nested synthetic,
Gate-3, render, QC, export, or production claims.

The direct source-probe API intentionally accepts an explicitly supplied local
executable path and records policy/probe identity; later preview authorization
and verification bind the executable bytes/configuration by SHA-256. I found no
evidence that this seam reaches a provider/cloud/network path or can turn a
semantic timestamp into a binding cut. This is a contract observation, not an
OS-level egress guarantee.

## Provenance, policy, and artifact hygiene

- Source media, model weights, caches, credentials, generated preview outputs,
  and external checkouts are not tracked in the candidate.
- The checked-in schemas are closed (`additionalProperties: false`) and require
  digest-bound measured records with explicit non-production/non-observed fields.
- The autonomous-remediation policy addition is present in `AGENTS.md` and is
  consistent with the remote-durability protocol: preserve failure evidence,
  investigate root cause, use RED/TDD for behavior changes, retry only within
  authority, and reconsider architecture after three confirmed failed
  generations. It does not widen Gate, provider, production, archive, or
  destructive scope.
- Handoff documents describe the milestone as
  `REAL_SOURCE_FVS_LOCAL_NON_PRODUCTION_PREVIEW_PASS` and retain the v4
  evidence lineage and explicit non-claims. The workspace verifier's stale
  `src/gate0`-only allowlist is a repository-process baseline mismatch, not a
  missing implementation file.

## Verdict

`PASS` — implementation, evidence/provenance boundaries, policy integration,
focused regressions, and direct-API adversarial checks satisfy the certifier-A
scope. The four workspace-verifier failures and ten persistent-index skips are
explicitly qualified environment/baseline conditions; none is a newly observed
load-bearing FVS failure. No blocker requires remediation before the other
independent certifiers or final mainline reconciliation.

status=`COMPLETE`
blockers=`NONE`
details_persisted=`YES`
