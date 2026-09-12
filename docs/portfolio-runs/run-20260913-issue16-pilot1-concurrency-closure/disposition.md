# Issue 16 Pilot-1 terminal disposition

## Verdict

`PILOT_1_COMPLETE`

## Immutable identities

- `PILOT_BASE_SHA`: `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`
- `CONTINUATION_BASE_SHA`: `da0eaa57e453a953bfdc2353288b1f032f875ba6`
- initial certification target: `381cc0ce48c6e1b5140a425bc6db8f60eb83bf84`
- `CERTIFIED_CANDIDATE_SHA`: `a833667d4a541849bd4fad6be027281d21632bd3`
- `CLOSEOUT_HEAD_SHA`: `f7dc1ad45a75f586aa940a8c7736c63664a4a4f6`
- `REMOTE_DURABILITY`: authorized continuation ref; final fetched remote SHA is reported in the terminal handoff (the file does not self-attest a future commit)

The certified candidate is the exact immutable target inspected by all three
fresh recertifiers. The later closeout head contains evidence bookkeeping only
and is not substituted for the candidate.

## Fresh recertification

| lane | reviewed SHA | disposition |
|---|---|---|
| recertifier A | `a833667d4a541849bd4fad6be027281d21632bd3` | PASS |
| recertifier B | `a833667d4a541849bd4fad6be027281d21632bd3` | PASS |
| recertifier C | `a833667d4a541849bd4fad6be027281d21632bd3` | PASS |

The initial wave had A PASS, B PASS, and C NEEDS_WORK for the worker-barrier
placement. One bounded remediation corrected that issue; the fresh wave passed.
No further remediation generation is authorized or used.

## Evidence summary

- canonical command: `python3 docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/synthetic_characterization.py --mode two`
- reproducibility: executed directly from the checked-in fixture in fresh lanes; repeated sorted task-ID projections and terminal statuses matched
- accounting: exactly six unique useful children: `A-B-01` … `A-B-03`, `B-B-01` … `B-B-03`
- overlap: explicit monotonic `start_ns`/`end_ns`; `overlap_observed` is derived from interval intersections (`15` pairs in recertification)
- recovery: stable `synthetic_checkpoint_restore`, checkpoint `A-B-02`, `recovered=true`, bounded non-negative duration
- fail-closed: worker, barrier, and duplicate-accounting injection all exit non-zero with structured failure evidence
- pytest: `NOT_OBSERVED` in the available Python runtimes; direct fixture, failure modes, compilation, and diff checks passed

## Topology disposition

`KEEP_2_CONTROLLERS`

This closes the bounded two-controller Pilot-1 reproducibility issue only. It
does not authorize three- or four-controller expansion, real archive/media
execution, provider/cloud calls, later Gates, production promotion, or any
shared-contract/runtime change. Real archive, provider, process-boundary,
archive-scale, and production performance facts remain `NOT_OBSERVED`.
