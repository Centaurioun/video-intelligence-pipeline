# Issue 16 Pilot-1 fresh recertification — lane A

## Identity and scope

```text
run_id=run-20260913-issue16-pilot1-concurrency-closure
lane_id=recert-a
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/issue16-recert-a
branch=agent/run-20260913-issue16-concurrency-closure/recert-a
base_sha=a833667d4a541849bd4fad6be027281d21632bd3
reviewed_sha=a833667d4a541849bd4fad6be027281d21632bd3
write_mode=REVIEW_ONLY
allowed_write_paths=docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/recertifiers/recert-a.md
model/reasoning=gpt-5.6-luna / medium
```

This lane reviewed the immutable certification target only. The memo is the
sole lane-owned write and is not part of the reviewed target.

## Authorization and lineage checks

| check | result | evidence |
|---|---|---|
| Goal blob | PASS | `git cat-file -t 8cafbf1e4f8aa00963af926ce0c23db5695c1c03` = `blob`; content is the activated Issue 16 closure Goal |
| Plan blob | PASS | `git cat-file -t 692c7ac147a90015a453950ec55fcf492963e82b` = `blob`; content is the approved bounded closure plan |
| frozen Pilot base reachable | PASS | `git merge-base --is-ancestor 57fc65311d2cdf96a1f4b78b9a97c52d31a0c752 a833667d4a541849bd4fad6be027281d21632bd3` |
| continuation ancestry | PASS | `git merge-base --is-ancestor da0eaa57e453a953bfdc2353288b1f032f875ba6 a833667d4a541849bd4fad6be027281d21632bd3` |
| historical Issue #15 tree | PASS | no path under `docs/portfolio-runs/run-20260913-issue15-pilot1/` changed from `CONTINUATION_BASE_SHA` to reviewed target |
| canonical main separation | PASS | reviewed target is not `main`; no canonical-main integration or production path change |
| two-controller boundary | PASS | fixture exposes only `single` and `two` modes; no three-/four-controller mode or experiment |
| changed cone | PASS | continuation delta is run-scoped Issue 16 evidence plus orchestration ledger; no shared-contract or runtime path changes |

The historical Issue #15 Certifier-B blocker (`B-RECERT-01`) was the
non-reproducible sequential Controller-B fixture and the prose-only threaded
claim, together with the stale-base/identity and static-hygiene findings. The
reviewed continuation binds `PILOT_BASE_SHA` to
`57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`, has clean `git diff --check`, and
executes the committed threaded fixture itself.

## Frozen contract and path checks

The five exact registry bindings were recomputed at the target and match:

```text
canonical-contracts@pilot1   c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
gate0-experiment@pilot1      55a90e54580f116119103e4d8231f73dfc1d7f0d
implementation-spec@v1.1.1  eec0e1cdc5de679863652b2de19863367b80998b
gate0-config@pilot1          4b231f041883a6cf4d8c587d4f95e5e832faf40d
gate0-schema@pilot1          7d1bf9065019b46c8290d00f9b9740f02989910a
```

`git diff --check 57fc65311d2cdf96a1f4b78b9a97c52d31a0c752 a833667d4a541849bd4fad6be027281d21632bd3`
passes. No shared contract, schema, configuration, production/runtime, or
Controller-A path is changed by the Issue 16 continuation delta.

## Committed-fixture reproducibility checks

Canonical command executed against the checked-in target path:

```text
python3 docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/synthetic_characterization.py --mode two
```

It returned one JSON object with six unique useful children and terminal
statuses `completed`:

```text
A-B-01, A-B-02, A-B-03, B-B-01, B-B-02, B-B-03
```

Every record emitted explicit `start_ns < end_ns`. `overlap_observed=true`
and the 15 `overlap_pairs` were derived from interval intersections; wall-clock
spans are supplemental only. Recovery was the deterministic
`synthetic_checkpoint_restore` event for `A-B-02`, with `recovered=true`.

The checked-in fixture failed closed with non-zero exit and structured failure
JSON for each injected `worker`, `barrier`, and `duplicate` mode. It was
syntax-checked with `python3 -m py_compile`. The repository image lacks the
`pytest` module, so the focused pytest command was `NOT_OBSERVED` in this
lane; this does not alter the direct canonical-command or failure-mode results.

## Verdict

`PASS`

The reviewed target closes the prior executable-artifact reproducibility
blocker within the authorized two-controller cone. No authority, lineage,
contract, path-disjointness, accounting, interval, recovery, or forbidden-
scope blocker was found.

### NOT_OBSERVED

Real/protected archive and media execution, provider/cloud behavior, external
runtime egress, model downloads, heavy-process contention, archive-scale
performance, production promotion, canonical-main integration, and the
focused pytest run (pytest is unavailable in this environment) remain
`NOT_OBSERVED` and are outside this lane's authorization.
