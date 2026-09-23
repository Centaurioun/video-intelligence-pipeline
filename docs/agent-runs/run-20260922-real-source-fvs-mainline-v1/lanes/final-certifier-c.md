# Final certifier C — regression, reproducibility, and sync readiness

## Identity and preflight

- Run: `run-20260922-real-source-fvs-mainline-v1`
- Lane: `final-certifier-c`
- Worktree: `/tmp/goal-real-fvs-cert-c`
- Branch: `agent/run-20260922-real-source-fvs-mainline-v1/cert-c`
- Base/head supplied: `d7710c505bbd731407bdec3013a12f9a36a73a56`
- Effective model/reasoning: `gpt-5.6-luna / medium`
- Write mode: `REVIEW_ONLY`; only this memo is written.
- Worktree was clean at preflight and remains clean apart from this memo.

## Scope reviewed

I reviewed current-main preservation, the three policy/handoff overlays, the
accepted-tree/path-union surface, test-matrix evidence, and final
fast-forward/synchronization readiness. No real/archive media, provider,
network, model download, production/export, or destructive Git operation was
performed.

## Current-main preservation and policy/handoff overlay

PASS for ancestry and preservation. `HEAD` is a descendant of the requested
current-main base `aed09ca6404c20609d6d14bd11e46e8392254fb9`; the 11
current-main-only commits from merge base `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`
remain in ancestry. There are no candidate-side deletions, and
`docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md` is unchanged from current
main. The candidate retains the current handoff/FVS and local-pilot material
while adding the real-source overlay.

PASS for policy content. `AGENTS.md` contains the bounded-remediation rule as
item 51; the remote-durability protocol contains section `10A`; and the
next-plan section 4 contains the corresponding bounded retry/scope rule. The
current-main items 44–50 are retained. The handoff overlay preserves the
bounded local/non-production status and explicitly retains `production_eligible`
and `export_eligible` as false, visual/audio as `NOT_OBSERVED`, and provider/
network as `NO_OBSERVED` rather than OS-level egress proof.

## Path-union and exclusion review

PASS for sensitive-artifact exclusion in the candidate diff. No added path
matches source media, generated media, model weights, virtual environments,
caches, temporary outputs, `external/`, or credential-key patterns. The
candidate contains 206 added documentation files, 20 persistent-index files,
four schemas, 53 source files, and 46 tests; these are source/evidence paths,
not media or model payloads.

FOLLOW-UP: the candidate adds several historical implementation/evidence run
trees beyond the six evidence trees listed by the surface-selection memo
(including functional-vertical-slice, FVS-closure, local-semantic-pilot, and
preview-debug records). They appear to be inherited provenance rather than
product/runtime leakage, but the main integration ledger does not contain a
final selected-path manifest or explicit disposition for these extra trees.
Before canonical push, record the path-union allowlist and mark every omitted
or retained historical tree `INTEGRATED`, `REJECTED`, or `PARKED`.

## Reproducibility and regression checks

All commands below used the existing bundled Python runtime
`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python`;
no dependency installation was performed.

| Surface | Result |
| --- | --- |
| `tests/vip_fvs/unit tests/vip_fvs/integration tests/vip_fvs/adversarial` | **254 passed** |
| explicit adapter/receipt/verifier/QC/CLI subset | **55 passed** |
| `tests/gate0` | **179 passed** |
| `tests/gate3` (with FVS suite) | included in combined run: **255 passed** |
| persistent-index tests excluding documented torch module | **160 passed, 10 skipped** |
| `python3 -m compileall -q src/vip_fvs src/gate3 experiments/persistent_local_index` | **PASS** |
| tracked-secret pattern audit | **no matches** |

The ten persistent-index skips are the documented absent synthetic media
fixtures. The torch-dependent module was not run because torch is absent; no
model/package download was attempted. The workspace verifier independently
reported the four documented baseline failures: non-main branch, reference-
pack integrity, prototype `.env.local` policy, and the pre-existing
`src/vip_fvs/real_receipt.py` source-boundary exception. These are not relabeled
as passes.

## Findings blocking final certification

### FC-C-01 — P1: candidate-wide diff hygiene fails

`git diff --check aed09ca6404c20609d6d14bd11e46e8392254fb9..HEAD` reports **142
violations across 80 paths**, including trailing whitespace and new blank lines
at EOF in imported run/evidence records, `experiments/persistent_local_index`,
and two FVS tests. This is a candidate-introduced failure, not one of the four
workspace-verifier baseline exclusions. The certification plan explicitly
requires `git diff --check` to pass; clean or explicitly disposition these
imported files, then rerun the check on the frozen candidate.

### FC-C-02 — P1: integration ledger and final sync are not closed

`docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/ledger.md` still
states `surface_selection=PENDING`, `implementation=PENDING`,
`provenance=PENDING`, `policy=PENDING`, `adversarial=PENDING`,
`certification=PENDING`, and `final_sync=PENDING`, despite the candidate
containing the integration and certification inputs. No final candidate SHA,
pre-push fetch/fast-forward check, pushed SHA, or post-push
`local main == origin/main` evidence is present. This lane therefore cannot
certify canonical sync readiness. The main integrator must update the ledger
after all dispositions and perform the required final fetch/compare/push
sequence on canonical `main`.

## Verdict

`NEEDS_WORK` — regression and secret checks pass with the documented
environment exclusions, and current-main/policy preservation is sound. Final
certification is blocked by FC-C-01 (candidate-wide diff-check failures) and
FC-C-02 (unclosed integration ledger and absent final synchronization
evidence). The extra historical evidence trees also require an explicit
selected-path disposition before push.

candidate_product_files_modified_by_this_lane=NONE
real_media_accessed=NO
provider_network_model_activity=NO_OBSERVED
details_persisted=YES
