# Issue 16 Pilot-1 concurrency closure manifest

- `run_id`: `run-20260913-issue16-pilot1-concurrency-closure`
- `goal_blob_sha`: `8cafbf1e4f8aa00963af926ce0c23db5695c1c03`
- `plan_blob_sha`: `692c7ac147a90015a453950ec55fcf492963e82b`
- `planning_head`: `a4289595cf35c2a6ee9c7c365bb226e71e5a15db`
- `PILOT_BASE_SHA`: `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`
- `CONTINUATION_BASE_SHA`: `da0eaa57e453a953bfdc2353288b1f032f875ba6`
- canonical `main` start sync: `2a0ad6f8d7fa3f88921ae1cd18119a282aac1ff5 == origin/main`
- historical Pilot evidence: `origin/pilot-1/issue15-20260913@f545d24c7cd5271319383cb2c255caaf854e3bad`
- scope: Controller-B committed synthetic fixture and dependent evidence only
- `CERTIFIED_CANDIDATE_SHA`: `a833667d4a541849bd4fad6be027281d21632bd3`
- terminal disposition: `PILOT_1_COMPLETE`; topology: `KEEP_2_CONTROLLERS`
- forbidden scope: Controller A rerun, shared-contract edits, production/runtime edits, real media, providers, cloud, later Gates, and canonical-main integration

## RED baseline

The historical committed fixture at `CONTINUATION_BASE_SHA` was executed with
`python3 <historical fixture> --mode two`. It returned six IDs and a wall-clock
duration, but no `task_records`, explicit start/end intervals, or
`overlap_observed`; its `run_two()` uses sequential sleeps. The exact blocker is
preserved in the historical `recertifiers/recert-b.md` and is not modified.

## Lineage decision

`PILOT_BASE_SHA` is an ancestor of `CONTINUATION_BASE_SHA`. The five frozen
contract hashes are unchanged, and the continuation's historical changed paths
are confined to the Pilot evidence cone. The new run is additive and does not
modify that historical tree.
