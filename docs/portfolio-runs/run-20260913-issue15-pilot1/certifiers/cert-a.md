# Pilot 1 certification — Certifier A

## Identity and review boundary

- `run_id`: `run-20260913-issue15-pilot1`
- `certifier`: `cert-a`
- `reviewed_candidate_sha`: `db0f357dd2fff05018543094bf9719ffeb7fed57`
- `PILOT_BASE_SHA`: `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`
- `review_mode`: read-only certification; no integration artifact or shared contract was changed
- `topology_expected`: exactly two top-level controllers, A and B

The reviewed SHA is the immutable integration candidate supplied to all three
certification lanes. This memo is the only file written by this lane.

## Checks performed

| check | result | evidence/class |
|---|---|---|
| candidate is the requested immutable SHA | PASS | local `git rev-parse HEAD`; `MEASURED` |
| frozen base is an ancestor of candidate | PASS | `git merge-base --is-ancestor`; `MEASURED` |
| Goal blob matches expected `ed29ae3e3c54ecc64a3659b411ed90c7872a873a` | PASS | hash of planning-branch goal object; `MEASURED` |
| plan blob matches expected `32b26f42f428b839055badf6a351eb957f7d32a5` | PASS | hash of planning-branch plan object; `MEASURED` |
| five shared-contract bindings match registry | PASS | `git hash-object` for each frozen path; `MEASURED` |
| exactly two controller cones and no path overlap | PASS | manifest plus A/B changed-path inspection; `MEASURED` |
| READY metadata and terminal packets present | PASS | A readiness packet/receipt and B canary/two-controller packets/receipt; `MEASURED` |
| authorization matrix and forbidden boundaries | PASS | matrix and lane authorization checks; no forbidden operation evidenced; `MEASURED` |
| evidence taxonomy | PASS | `MEASURED`, `MATCHED`, and `NOT_OBSERVED` are kept distinct; `MEASURED` |
| Python fixture compilation and whitespace checks | PASS | `python3 -m py_compile .../synthetic_characterization.py`; `git diff --check`; `MEASURED` |
| workspace verifier | 3 contextual failures | non-main lane, reference-pack integrity, prototype `.env.local`; not candidate behavior; `MEASURED` |

The carried-forward Gate-0 state remains `M3_SYNTHETIC_READY` as `MATCHED`.
Real bwrap/Python boundary execution, real corpus/media behavior, model
feasibility, provider/cloud behavior, and archive-scale performance remain
`NOT_OBSERVED` and are not inferred from this synthetic run.

## Findings

### Blocker 1 — Controller B misbinds the frozen-base identity

`controllers/B/milestone-receipt.md` labels
`abb3af7928466ab434ecbedcf2bd12a93fa4d13e` as `PILOT_BASE_SHA`, while the
immutable portfolio manifest and Controller A receipt identify
`57fc65311d2cdf96a1f4b78b9a97c52d31a0c752` as `PILOT_BASE_SHA` and `abb3af...`
as the post-bootstrap lane base. This collapses the required distinction
between `PILOT_BASE_SHA` and a controller lane base and makes B's immutable
milestone receipt internally inconsistent with the registry/manifest.

### Blocker 2 — Deferred-intake receipt names a stale integration head

`intake-receipt.md` records `Integration candidate SHA: 04ebebe`, but the
reviewed immutable integration candidate is `db0f357dd2fff05018543094bf9719ffeb7fed57`
and the integration ledger says intake was accepted before the later measured
characterization commit. The receipt must be reconciled to the exact candidate
before closeout identities can be trusted. Do not relabel a bookkeeping or
closeout commit as the substantive certification SHA.

These are documentation/identity blockers, not evidence of forbidden runtime
execution. The candidate otherwise preserves the declared local/synthetic
authorization boundary and exactly-two-controller topology.

## Disposition

**`PILOT_1_NEEDS_WORK`**

Certification cannot pass until the two identity/traceability blockers above
are corrected in a bounded remediation generation and all certifiers inspect
the resulting single immutable candidate SHA. The final topology disposition
is **`KEEP_2_CONTROLLERS` provisionally**: the measured fixture doubled useful
synthetic children (3 to 6) with a 12.534 ms injected recovery interval and
zero stale-base/semantic conflicts, but its approximately 6.4% wall-clock
overhead and synthetic-only scope do not justify expansion. This provisional
topology statement is not a substitute for the required final Pilot-1
closeout disposition.

## Closeout identity status

- `CERTIFIED_CANDIDATE_SHA`: **not established** (this lane did not certify)
- `CLOSEOUT_HEAD_SHA`: **NOT_OBSERVED / pending remediation and closeout**
- `REMOTE_DURABILITY`: **NOT_OBSERVED in this lane**
- Controller A milestone candidate: `f772fc41cdeb4ec19ff2a46a0f2362d31b7172e3`
- Controller B milestone candidate: `94114153d88660e7054cf750ee30090cc3b66397`

