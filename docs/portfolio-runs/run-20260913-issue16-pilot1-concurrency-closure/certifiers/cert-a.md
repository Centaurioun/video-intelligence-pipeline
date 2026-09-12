# Issue 16 Pilot-1 certification — Certifier A

## Preflight and immutable identity

```text
run_id=run-20260913-issue16-pilot1-concurrency-closure
lane_id=cert-a
repository_root=/Users/yusuf/.codex/worktrees/issue16-cert-a
worktree_path=/Users/yusuf/.codex/worktrees/issue16-cert-a
branch=agent/run-20260913-issue16-concurrency-closure/cert-a
base_sha=381cc0ce48c6e1b5140a425bc6db8f60eb83bf84
reviewed_sha=381cc0ce48c6e1b5140a425bc6db8f60eb83bf84
write_mode=REVIEW_ONLY
allowed_write_paths=docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/certifiers/cert-a.md
```

The reviewed SHA is the frozen immutable certification target supplied to all
three lanes. This lane wrote only this memo. No canonical-main or historical
Issue #15 path was changed.

## Authority, lineage, and contract checks

| check | result | evidence/class |
|---|---|---|
| Goal blob equals `8cafbf1e4f8aa00963af926ce0c23db5695c1c03` | PASS | `git cat-file -t/-p`; `MEASURED` |
| Plan blob equals `692c7ac147a90015a453950ec55fcf492963e82b` | PASS | `git cat-file -t/-p`; `MEASURED` |
| reviewed SHA is the frozen target | PASS | `git rev-parse HEAD`; `MEASURED` |
| `PILOT_BASE_SHA` reaches reviewed target | PASS | `git merge-base --is-ancestor 57fc65311d2cdf96a1f4b78b9a97c52d31a0c752 HEAD`; `MEASURED` |
| `CONTINUATION_BASE_SHA` reaches reviewed target | PASS | `git merge-base --is-ancestor da0eaa57e453a953bfdc2353288b1f032f875ba6 HEAD`; `MEASURED` |
| frozen five-contract registry bindings | PASS | recomputed hashes match registry: `c0b665d`, `55a90e5`, `eec0e1c`, `4b231f0`, `7d1bf90`; `MEASURED` |
| continuation changed-path disjointness | PASS | `git diff --name-status CONTINUATION_BASE_SHA HEAD` contains only Issue 16 run evidence and the orchestration ledger; no `src/`, `schemas/`, `config/`, architecture, or historical Issue #15 path; `MEASURED` |
| historical Issue #15 immutability | PASS | no Issue #15 path occurs in continuation delta; historical `recertifier-b.md` retains exact B-RECERT-01 blocker; `MATCHED` |
| authorization and forbidden boundaries | PASS | matrix keeps local synthetic fixture authorized and archive/media, providers/cloud/network, later gates, production, topology expansion, and canonical-main integration forbidden; `MEASURED` |
| A evidence handling | PASS | manifest/integration ledger carry Controller-A evidence as `MATCHED`; no A execution is recorded; `MEASURED` |
| exact two-controller scope | PASS | fixture modes are `single` and `two`; no three/four-controller path; `MEASURED` |

The planning Goal was inactive when authored, but the current user activation
provides the explicit execution authorization required by that Goal. No plan
reconciliation condition is exposed by the reviewed run cone.

## Candidate compliance

The run-scoped Controller-B fixture is checked in at the path named by the
measurement receipt and emits interval records, interval-derived overlap,
deterministic IDs/statuses, recovery evidence, and structured fail-closed
errors. The receipt explicitly distinguishes primary interval evidence from
supplemental timing. The run remains local/synthetic and provider-neutral.

Static checks executed:

```text
python3 .../controllers/B/synthetic_characterization.py --mode two  -> 0
python3 -m py_compile .../controllers/B/synthetic_characterization.py -> 0
git diff --check 381cc0ce48c6e1b5140a425bc6db8f60eb83bf84 HEAD -> 0
```

The canonical fixture command was run twice in each declared mode by the
measurement receipt and the current direct two-controller run returned six
unique completed task IDs with `overlap_observed=true`; the interval-pair
predicate is the evidence, not elapsed time. Focused `pytest` execution is
`NOT_OBSERVED` in this lane because pytest is not installed in the available
Python runtimes; this is an environment limitation, not a candidate defect.

## Disposition

**VERDICT: PASS**

No authority, lineage, frozen-contract, path-ownership, or scope blocker was
found. Certifier A accepts the candidate for the independent B/C reviews. This
does not establish real archive/media behavior, process-boundary execution,
provider behavior, archive-scale performance, or production promotion; those
facts remain `NOT_OBSERVED`. The topology disposition remains
`KEEP_2_CONTROLLERS`; this bounded synthetic evidence does not authorize any
three- or four-controller expansion.

## Terminal identity status

- `PILOT_BASE_SHA`: `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`
- `CONTINUATION_BASE_SHA`: `da0eaa57e453a953bfdc2353288b1f032f875ba6`
- `CERTIFICATION_TARGET_SHA`: `381cc0ce48c6e1b5140a425bc6db8f60eb83bf84`
- `CERTIFIED_CANDIDATE_SHA`: `NOT_OBSERVED` pending union of all three certifiers
- `CLOSEOUT_HEAD_SHA`: `NOT_OBSERVED` pending closeout
- `REMOTE_DURABILITY`: `NOT_OBSERVED` in this lane

