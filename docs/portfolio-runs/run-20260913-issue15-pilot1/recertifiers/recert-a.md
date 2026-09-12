# Pilot 1 fresh recertification — Recertifier A

## Identity and review boundary

- `run_id`: `run-20260913-issue15-pilot1`
- `recertifier`: `recert-a`
- `reviewed_target_sha`: `da0eaa57e453a953bfdc2353288b1f032f875ba6`
- `substantive_remediation_sha`: `f948e641da057d06d3cfe186bccdc357488046f6`
- `PILOT_BASE_SHA`: `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`
- `pre-remediation_integration_candidate`: `db0f357dd2fff05018543094bf9719ffeb7fed57`
- `controller_A_candidate`: `f772fc41cdeb4ec19ff2a46a0f2362d31b7172e3`
- `controller_B_candidate`: `94114153d88660e7054cf750ee30090cc3b66397`
- `review_mode`: read-only authority/spec/packet recertification; only this memo is written
- `topology_expected`: exactly two top-level controllers, A and B

The requested target is an immutable descendant of the frozen base. The
substantive bounded remediation is `f948e64`; `da0eaa5` is a later memo-ending
normalization head and must not be silently relabeled as the substantive
`CERTIFIED_CANDIDATE_SHA`. The intake receipt's `db0f357` remains the original
pre-remediation integration candidate, not the corrected candidate.

## Checks and results

| check | result | evidence/class |
|---|---|---|
| target identity and frozen-base ancestry | PASS | `HEAD=da0eaa5`; `git merge-base --is-ancestor 57fc653... da0eaa5`; `MEASURED` |
| activation authority | PASS | requested goal objective read; planning refs hash to goal `ed29ae3...` and plan `32b26f4...`; `MEASURED` |
| frozen shared-contract registry | PASS | all five path hashes equal the manifest/registry values; `MEASURED` |
| corrected Controller B frozen-base identity | PASS | B receipt now records `PILOT_BASE_SHA=57fc653...`; `abb3af7...` is no longer misbound as the portfolio base; `MEASURED` |
| corrected intake candidate identity | PASS | intake records `db0f357...` as the pre-remediation immutable candidate and does not call `04ebebe...` the candidate; `MEASURED` |
| exact controller count and ownership cones | PASS | manifest declares only A and B, with disjoint A/B exclusive paths; target delta has no paths outside the run cone; `MEASURED` |
| READY packet completeness | PASS | A readiness packet and milestone receipt plus B canary/two-controller packets and milestone receipt are present with dependencies, bindings, leases, write cones, commands, and terminal decisions; `MEASURED` |
| authorization matrix and remediation scope | PASS | all required forbidden/authorized surfaces are explicit; remediation changes only identity/static-hygiene/concurrency characterization evidence; no product or shared-contract change; `MEASURED` |
| evidence boundaries | PASS | run observations are `MEASURED`, carried-forward M3 is `MATCHED`, unavailable real runtime/corpus/provider/scale facts are `NOT_OBSERVED`; `MEASURED` |
| static hygiene and fixture syntax | PASS | `git diff --check 57fc653... da0eaa5`; `py_compile` for the B fixture; `MEASURED` |

The bounded remediation's synchronized local-thread characterization records
actual overlap (`overlap_observed=true`) for 3-child and 6-child synthetic
runs. It is standard-library-only and remains within the authorized synthetic
boundary. The historical sequential fixture output is explicitly superseded
for concurrency claims by `remediation-1.md`; no real process contention or
archive-scale claim is inferred.

## Authorization and evidence boundary

The packets and receipts consistently deny real/protected archive or media
access, model download/inference, provider/cloud/network egress, Gate 1–3
activity, production promotion, destructive cleanup/reset/force-push, shared
contract edits, and canonical-main writes. Controller A and B records identify
isolated non-`main` lanes, exclusive write cones, and Luna Medium execution;
no undeclared writer or forbidden side effect is evidenced. The carried-forward
`M3_SYNTHETIC_READY` state remains `MATCHED`, not a new real Gate-0 result.

Actual `/usr/bin/bwrap` + `/usr/bin/python3.11` boundary execution, protected
archive/corpus behavior, model feasibility, provider behavior, heavy local
contention, archive-scale performance, and remote durability remain
`NOT_OBSERVED`.

## Disposition

**`PASS`** for Recertifier A's authority/specification/packet scope. No blocker
remains in this lane. The final closeout must preserve the identity split:
`CERTIFIED_CANDIDATE_SHA` should name the substantive certified integration
commit (not the memo-only `da0eaa5` review head), while any later bookkeeping
head is recorded separately as `CLOSEOUT_HEAD_SHA`.

**Topology observation:** the packet remains exactly two controllers. The
synthetic measurements support evaluating `KEEP_2_CONTROLLERS`; they do not
authorize expansion or establish product capability.
