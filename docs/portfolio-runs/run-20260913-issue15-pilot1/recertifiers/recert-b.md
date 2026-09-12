# Pilot-1 fresh recertification B

- `run_id`: `run-20260913-issue15-pilot1`
- `lane_id`: `recertifier-b`
- `reviewed_sha`: `da0eaa57e453a953bfdc2353288b1f032f875ba6`
- `frozen_pilot_base`: `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`
- `verdict`: `NEEDS_WORK`

## Scope and identity

This is a read-only/static review of the exact immutable remediated SHA. The
reviewed target is reachable from the frozen base (`git merge-base
--is-ancestor` passes). The substantive integration payload remains the
`db0f357dd2fff05018543094bf9719ffeb7fed57` candidate named by the intake
receipt; `da0eaa5` adds certification-memo normalization after that payload.
Those identities are kept separate from the Controller A/B source candidate
SHAs and from any eventual closeout head.

## Checks

| check | result | evidence |
|---|---|---|
| frozen base reachability | PASS | `57fc653...` is an ancestor of reviewed `da0eaa5...` |
| shared-contract hashes | PASS | all five registry hashes match `git hash-object`: `c0b665d...`, `55a90e5...`, `eec0e1c...`, `4b231f0...`, `7d1bf90...` |
| controller A/B compatibility | PASS | A readiness/milestone and B orchestration/milestone consume the same frozen registry and remain within the declared local/synthetic authorization boundary |
| exclusive path ownership | PASS | A changes are confined to `controllers/A/**`; B changes are confined to `controllers/B/**`; no A/B intersection; portfolio integration is separate |
| deterministic integration | PASS | history records A readiness/binding before B characterization/milestone, then deferred intake and measurement documentation; base-to-target `git diff --check` passes |
| candidate reachability/identity | PASS with caveat | target contains the source artifacts and `db0f357...` is an ancestor; cherry-pick/source milestone SHAs `f772fc4...` and `9411415...` are provenance identifiers, not the certified target SHA |
| stale-base conflict | PASS | active B authorization and milestone receipts now bind `PILOT_BASE_SHA` to `57fc653...`; `abb3af7...` is explicitly retained as lane/bootstrap base |
| semantic/schema/policy conflict | PASS / NOT_OBSERVED | no shared-contract/schema/policy edits or forbidden side effects found; real corpus/provider/runtime behavior remains `NOT_OBSERVED` |
| static hygiene | PASS | `git diff --check 57fc653... da0eaa5...`; Python compilation of B fixture |
| workspace verifier | BASELINE FAIL | three known contextual failures: non-main lane, reference-pack source/map integrity, and prototype `.env.local`; these are not introduced by this candidate |

## Blocking finding

**B-RECERT-01 — corrected concurrent measurement is not reproducible (blocking).**

`remediation-1.md` records a threaded/barrier experiment and claims that the
corrected synchronized fixture observed overlap at approximately `0.025227 s`
for six useful children. However, the committed executable fixture remains
`controllers/B/synthetic_characterization.py`: `run_two()` performs ordinary
sequential `time.sleep()` calls, contains no threads/barrier/start-end
timestamps, and reports no `overlap_observed` field. Running the canonical
command on the reviewed SHA produced a sequential two-controller result of
approximately `0.077221 s` with no executable overlap evidence. Therefore the
measurement-table claim that the corrected fixture supersedes the original
sequential fixture is a receipt-only assertion, not a reproducible artifact.
The remediation must either commit the synchronized fixture (with deterministic
task accounting and recovery) and rerun/record it, or withdraw the corrected
concurrency claim and topology inference. No further remediation generation is
authorized by this lane.

## Disposition

The corrected identity, frozen contracts, controller compatibility, path
disjointness, and authorization checks are acceptable. Certification cannot
pass while the claimed corrected concurrent measurement is absent from the
committed executable artifact. Real/protected archive execution, model
feasibility, provider behavior, `/usr/bin/bwrap` + `/usr/bin/python3.11`, and
archive-scale performance remain `NOT_OBSERVED`.
