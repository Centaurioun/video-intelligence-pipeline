# Goal — Issue #16 (tentative): Close Pilot-1 Concurrency-Measurement Reproducibility

**STATUS: INACTIVE — PREPARED ONLY; DO NOT EXECUTE.**

No GitHub Issue #16 is assumed and none may be created without separate authorization. This Goal is a new bounded continuation after the exhausted Issue #15 remediation generation.

## Approved plan

Use exactly:

`docs/superpowers/plans/2026-09-13-pilot-1-concurrency-reproducibility-closure.md`

The plan was prepared from canonical `main@f6ffca024a336c94528ed2189da941b14f5e3333`, with the historical Pilot evidence separately inspected at `origin/pilot-1/issue15-20260913@f545d24c7cd5271319383cb2c255caaf854e3bad` and fresh recertification target `da0eaa57e453a953bfdc2353288b1f032f875ba6`.

## Mission

Close only `B-RECERT-01`: commit a reproducible Controller-B two-controller synthetic fixture, regenerate the invalidated concurrency evidence from that fixture, rebuild the minimal immutable portfolio candidate, and obtain a fresh bounded certification disposition.

## Required outcome

The fixture must expose exactly six useful synthetic children with deterministic IDs/statuses, explicit start/end interval evidence, a machine-readable overlap predicate, deterministic recovery/accounting, and a canonical command that executes the checked-in fixture itself. Timing is supplemental and cannot establish overlap by itself.

## Strict boundary

Forbidden: second Issue #15 remediation under the old Goal; three- or four-controller experiments; full Pilot replay without a recorded dependency reason; real/protected archive or media execution; model downloads; provider/cloud calls; external runtime egress; Gate 1–3; real-media editing/render/export; production promotion; canonical-main integration; destructive cleanup; and changes to shared contracts or production/runtime behavior.

## Rerun policy

Do not rerun Controller A. Rerun Controller B characterization and evidence only. Use `da0eaa57e453a953bfdc2353288b1f032f875ba6` as the integration ancestor only after explicit ancestry, contract-hash, and changed-path justification; otherwise rebuild from the frozen Pilot base with unchanged A evidence plus the corrected B candidate. Re-run certification against one new immutable candidate with exactly three independent lanes, allowing at most one new bounded remediation/recertification generation.

## Terminal identities and verdicts

- `CERTIFIED_CANDIDATE_SHA`: exact immutable integration SHA reviewed and passed by all required certifiers.
- `CLOSEOUT_HEAD_SHA`: later bookkeeping/evidence SHA, never a substitute for the certified candidate.
- `REMOTE_DURABILITY`: independently fetched remote ref/SHA only if a separately authorized non-force push occurs.
- Allowed terminal verdicts: `PILOT_1_COMPLETE` or `PILOT_1_NEEDS_WORK`.
- Preserve `KEEP_2_CONTROLLERS` unless the new reproducible evidence directly falsifies it; do not infer permission to expand topology.

## Activation sentence

Do not execute this Goal until the user sends a new explicit instruction equivalent to: “Activate and execute the prepared Issue-16 Pilot-1 concurrency reproducibility closure Goal under its plan.”
