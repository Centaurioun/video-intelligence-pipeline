# Pilot 1 certification — Certifier B

## Identity and preflight

```text
run_id=run-20260913-issue15-pilot1
lane_id=cert-b
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/pilot1-cert-b
branch=agent/pilot1-cert-b
base_sha=db0f357dd2fff05018543094bf9719ffeb7fed57
head_sha_at_preflight=db0f357dd2fff05018543094bf9719ffeb7fed57
write_mode=REVIEW_ONLY
allowed_write_paths=docs/portfolio-runs/run-20260913-issue15-pilot1/certifiers/cert-b.md
model/reasoning=gpt-5.6-luna / medium
```

The preflight passed: this is the assigned non-`main` worktree and the exact
immutable integration SHA was observed before review. No other path was
changed.

## Certification scope

Reviewed the exact target
`db0f357dd2fff05018543094bf9719ffeb7fed57` for cross-controller semantic
compatibility and shared-contract integrity: candidate reachability, disjoint
write/dependency cones, frozen contract hashes, deterministic integration
order, stale-base/semantic/schema/identity/policy conflicts, and the
candidate-versus-closeout identity boundary.

## Checks and evidence

| check | result | evidence |
|---|---|---|
| frozen base reachable from target | PASS | `git merge-base --is-ancestor 57fc65311d2cdf96a1f4b78b9a97c52d31a0c752 db0f357dd2fff05018543094bf9719ffeb7fed57` |
| controller write cones disjoint | PASS | target delta contains A paths only under `controllers/A/` and B paths only under `controllers/B/`; no overlap |
| shared dependency cones | PASS | both packets/receipts consume the parent registry read-only; no controller edits architecture, config, schema, or tests |
| frozen contract hashes | PASS | all five target object hashes equal registry values: `c0b665d…`, `55a90e5…`, `eec0e1c…`, `4b231f0…`, `7d1bf90…` |
| deterministic integration order | PASS | target history records A readiness/binding before B characterization/milestone, followed by intake and measurement documentation |
| source candidate content reachability | PASS with bookkeeping caveat | A/B source artifacts are present in target; cherry-pick integration rewrote commit ancestry, so source candidate SHAs are not ancestors of the target and must not be relabeled as the certified target SHA |
| stale-base conflict | **BLOCKER** | `controllers/B/milestone-receipt.md` labels `abb3af7928466ab434ecbedcf2bd12a93fa4d13e` as `PILOT_BASE_SHA`, while manifest/registry/intake freeze `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752` |
| identity conflict | **BLOCKER** | B receipt conflates the controller lane base with the frozen portfolio base; its `candidate base` row then points back to the mislabeled field |
| semantic/schema/policy conflict | PASS / NOT_OBSERVED as applicable | no shared-contract/schema/policy edits or forbidden side effects found; real runtime/provider/corpus behavior remains `NOT_OBSERVED` |
| static hygiene | **BLOCKER** | `git diff --check 57fc65311d2cdf96a1f4b78b9a97c52d31a0c752 db0f357dd2fff05018543094bf9719ffeb7fed57` exits 2: trailing whitespace in B authorization/receipt and blank-line-at-EOF findings in A memo/packet |
| fixture syntax | PASS | extracted target `synthetic_characterization.py` passes `python3 -m py_compile` |

The B receipt’s value is a concrete contradiction, not merely an alternate
description: `abb3…` is the shared controller starting point, whereas the
portfolio manifest explicitly freezes `PILOT_BASE_SHA=57fc…`. The intake’s
assertion that no identity or stale-base conflict was observed is therefore
not supported by the target contents.

## Candidate/closeout identity discipline

Certification is against the exact target SHA above. The target is not the
later closeout head, and neither controller’s source candidate SHA (`f772…`
or `941…`) may be used as the certified candidate SHA. A closeout report must
separately record the eventual `CERTIFIED_CANDIDATE_SHA`, `CLOSEOUT_HEAD_SHA`,
and remote durability after remediation/recertification.

## Verdict

`NEEDS_WORK` — correct Controller B’s frozen-base identity field and repair
the reported `git diff --check` findings, then run the bounded fresh
recertification wave. No evidence of a cross-controller write-cone,
dependency, frozen-contract, semantic, schema, or authorization-surface
conflict was found beyond the identity inconsistency above.

### NOT_OBSERVED

Real/protected archive and media behavior, model/provider/cloud behavior,
actual `/usr/bin/bwrap` + `/usr/bin/python3.11` execution, heavy-process
contention, archive-scale performance, and production promotion remain
`NOT_OBSERVED` and are outside this certification.

