# Surface-selection lane memo

## Identity and preflight

```text
run_id=run-20260922-real-source-fvs-mainline-v1
lane_id=surface-selection
model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/private/tmp/run-20260922-surface-selection
branch=agent/run-20260922-real-source-fvs-mainline-v1/surface-selection
base_sha=aed09ca6404c20609d6d14bd11e46e8392254fb9
head_sha_at_preflight=aed09ca6404c20609d6d14bd11e46e8392254fb9
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/lanes/surface-selection.md
```

The preflight was performed in the assigned non-main worktree. The only task
write is this memo.

## Verified refs and question

I read the pasted Goal context, `AGENTS.md`, `docs/INDEX.md`, the project
charter/current handoff/next-plan, state-maintenance and subagent/sync
protocols, and the durable evidence under the named remediation and diagnostic
refs. Independent fetch and resolution produced:

| ref | observed SHA |
|---|---|
| `origin/main` | `aed09ca6404c20609d6d14bd11e46e8392254fb9` |
| `origin/remediation/real-preview-autonomous-v1` | `29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504` |
| `origin/diagnostic/real-preview-failure-portfolio-v1` | `be773e75fb6f2257a63b0cd049d066b3b4fce332` |
| merge base | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` |

`git rev-list --left-right --count origin/main...origin/remediation/real-preview-autonomous-v1`
returned `11 264`. The histories are therefore diverged; wholesale merge,
reset, rebase, or replay of the entire remediation history is unsafe.

## Selection verdict

Use a bounded **accepted-tree/hybrid reconciliation** from the remediation
head, with current `origin/main` as the base. Import only the executable,
test, schema, dependency, and auditable REAL-source evidence surfaces below.
Use final remediation-head blobs as the implementation source; historical
commits are provenance, not a replay set.

### Required executable and schema surface

```text
src/gate3/**                                  # 32 paths; vip_fvs dependency
experiments/persistent_local_index/**         # 20 paths; local runtime + tests
src/vip_fvs/**                                # 21 paths; real-source FVS product
schemas/vip_fvs/**                            # 4 schemas
tests/gate3/test_fvs_synthetic.py             # FVS/Gate-3 regression
tests/vip_fvs/**                              # 46 unit/adversarial/integration paths
```

This dependency closure is load-bearing. `src/vip_fvs/local_semantic.py`
imports `persistent_local_index.model_space`, `indexer`, and `search`; FVS
modules import `gate3.authority`, `editorial`, `placement`, `plan`, `rational`,
`refinement`, and `timeline`. Neither `src/gate3` nor
`experiments/persistent_local_index` exists on current `origin/main`, so
copying only `src/vip_fvs/**` is incomplete/unimportable.

The final adapter-bound generated-media test is mandatory:

```text
tests/vip_fvs/integration/test_local_preview_real_tools_generated.py
```

It was added by `ad9da15e` and is absent from the diagnostic ref. It exercises
the actual local adapter, generated decodable media, ffmpeg/ffprobe, exact PTS
selection, one-stream/timing checks, source immutability, staging cleanup,
publication, and rerun refusal.

### Required policy surface

The semantics of `5565e14e091d7937a3cf46137586390c3b1c4ca9` belong on main, but
current main already contains later edits to the same files. Semantically
transplant the bounded-loop rule into:

```text
AGENTS.md
docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md
docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md
```

Do not cherry-pick `5565e14e` mechanically: it is based on the old merge-base
wording and would overwrite newer executor/rolling-frontier rules. Preserve
current-main text while retaining root-cause-first investigation, RED/GREEN
verification for behavior changes, digest/file-backed attempts, and
architecture reconsideration after three confirmed failed generations.

### Evidence/provenance surface

For a complete auditable chain, import these documentation-only run trees
without rewriting them:

```text
docs/agent-runs/run-20260921-real-source-fvs-acceptance/**
docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/**
docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/**
docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/**
docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/**
docs/agent-runs/run-20260921-real-source-fvs-implementation/**
```

These records contain owner authorization, editorial acceptance, failure
portfolio, root-cause/remediation receipts, certification evidence, v4
authorization/ledger, verifier/receipt audits, and implementation receipt.
The v4 ledger is the verified real-source milestone: source SHA
`3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`, exact
`[35110,35120) @ 1/600`, stream 0, one output stream, 10 output ticks,
verifier/TechnicalQC/receipt revalidation PASS, and production/export `NO`.
Preview media itself is excluded.

At minimum, if the parent deliberately chooses a narrower evidence import,
retain the acceptance `OWNER_AUTHORIZATION_REQUEST.md`,
`owner-authorization-envelope.json`, `editorial-acceptance-evidence.md`,
`preview-authorization-preflight.md`, and `ledger.md`; compliance
`ROOT_CAUSE.md`, `REMEDIATION_RECEIPT.md`, all `RESIDUAL_REMEDIATION_RECEIPT_V*.md`,
and `ledger.md`; autonomous-remediation `ledger.md`, v4 authorization JSON,
and the adapter-generated-media, authority/receipt, PTS, lifecycle,
concurrency, challenger, certification, and verifier lane memos; diagnostic
`manifest.json`, `ledger.md`, synthesis, contradictions, and unresolved
questions; and both implementation receipts/ledgers.

## Provenance and reconciliation notes

The executable FVS lineage starts at `23041610` and reaches the final accepted
tree through the remediation fixes. Do **not** replay `23041610..29d79d0c`:
it contains superseded implementation/review/documentation steps. Record
these load-bearing final-fix commits in the accepted-path manifest while
importing final blobs from `29d79d0c`:

```text
abac1e86  private non-existent preview temp output
d1fbf2a7  verifier sealed-authority digest binding
3df871a6  successful receipt attestation sealing
f5bc8f23  bounded preview failure state
41f480b3  legacy fixture/canonical digest compatibility
d252e61c  authority/receipt boundary closure
ad9da15e  adapter lifecycle closure + generated-media integration test
29d79d0c  final workspace-verification evidence (docs-only)
```

The diagnostic ref is evidence, not a final-code source: it lacks the
adapter-bound generated-media test and final remediation fixes.

## Exclusions and preservation requirements

Do not promote real preview/source/archive media, screenshot bytes, model
weights, virtual environments, caches, build outputs, temporary outputs,
provider/cloud/network fallback, production/export authority, Gate promotion,
abandoned variants, or wholesale remediation history. The owner screenshot is
external `VISUALLY_OBSERVED` conversation evidence only; do not fabricate a
repository artifact or claim audio observation.

All 11 current-main-only commits from merge base through `aed09ca6` must remain
intact. Do not replace current handoff, Gate history, or orchestration docs
with remediation versions.

## Checks and residual blockers

Commands run: `git fetch --prune origin`; ref/merge-base resolution;
`git rev-list --left-right --count`; product path diffs from merge base; and
remediation-vs-diagnostic path comparison. No real media was accessed.

The remediation ledger reports focused FVS and adapter-bound tests passing,
with five unrelated `torch`-dependent full-suite failures and four known
workspace-verifier baseline failures. Main integration/certification lanes
must re-run those claims; this lane does not certify them.

## Final verdict

`SURFACE_SELECTED`: integrate a main-based accepted-tree/hybrid set consisting
of `src/gate3/**`, `experiments/persistent_local_index/**`, `src/vip_fvs/**`,
the FVS schemas/tests, the explicitly selected evidence chain, and a semantic
transplant of bounded autonomous-remediation policy. Preserve current-main
work and exclude media, models/runtime artifacts, experimental variants, and
diverged branch history.

