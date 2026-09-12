# Pilot 1 terminal disposition

## Verdict

`PILOT_1_NEEDS_WORK`

The run completed the authorized local/synthetic two-controller experiment,
but the bounded fresh recertification did not unanimously pass. Recertifiers A
and C passed. Recertifier B found that the committed
`controllers/B/synthetic_characterization.py --mode two` fixture remains
sequential and reports no overlap, while `remediation-1.md` records a separate
threaded/barrier overlap command. Therefore the corrected concurrency claim is
not reproducible from the immutable candidate artifact. The one permitted
remediation generation has been exhausted; no further remediation was started.

## Identities

- `PILOT_BASE_SHA`: `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`
- Controller A milestone candidate: `f772fc41cdeb4ec19ff2a46a0f2362d31b7172e3`; receipt binding `228a21746e4b2bf0709c3f27fa916642f7def3ea`
- Controller B milestone candidate: `94114153d88660e7054cf750ee30090cc3b66397`; receipt binding `1efcf1b0a3f18d7093484c4ffc517e68abd8589b`
- `CERTIFIED_CANDIDATE_SHA`: **not established**; fresh recertification B did not pass
- closeout branch head before this report: `3cef17e`
- `CLOSEOUT_HEAD_SHA`: `324d4464bf06263a3648c52962690caedabadfe6` (terminal disposition commit)
- `REMOTE_DURABILITY`: `origin/pilot-1/issue15-20260913@324d4464bf06263a3648c52962690caedabadfe6` (non-force push, fetch, and compare PASS)

The immutable SHA inspected by all fresh recertifiers was
`da0eaa57e453a953bfdc2353288b1f032f875ba6`; it must not be relabeled as
certified because the whole-state recertification was not unanimous.

## Measurements

`MEASURED` synthetic observations include: single-controller comparator of 3
useful children; original two-controller characterization of 6 useful children;
corrected threaded rerun output of 3 children in `0.025204 s` and 6 in
`0.025227 s`, with overlap observed; ready frontier 1 vs 2; integration backlog
high-water 0 vs 1; and injected recovery latency `0.012534 s`. The corrected
rerun is preserved but not accepted as reproducible because its command is not
the committed Controller B fixture.

No stale-base or semantic conflict remained after remediation. No forbidden
network, provider, model, archive/media, destructive, or canonical-main action
was observed. The known workspace-verifier contextual failures remain
non-candidate baseline/environment facts.

## Topology disposition

`KEEP_2_CONTROLLERS`

The measured synthetic run supports retaining exactly two as the next bounded
topology: twice the useful-child count at effectively equal corrected wall-clock
(`0.025227 s` vs `0.025204 s`), with zero semantic conflicts and measured
recovery. It does **not** justify expansion to three because reproducibility of
the committed concurrency fixture failed certification. Four controllers are
not authorized by this run.

## NOT_OBSERVED

Actual `/usr/bin/bwrap` + `/usr/bin/python3.11` process-boundary execution,
real/protected archive or corpus outcomes, model feasibility, provider/cloud
behavior, heavy local-process contention, archive-scale performance, production
promotion, and canonical-main integration remain `NOT_OBSERVED`.
