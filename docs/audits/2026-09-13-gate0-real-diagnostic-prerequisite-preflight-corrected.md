# Gate-0 Real Diagnostic Prerequisite Preflight — Corrected Authority Addendum

**Date:** 2026-09-13
**Branch:** `planning/superpowers-orchestration-v2`
**Scope:** corrective, non-invasive prerequisite reconciliation only; this is not Issue #17 activation.
**Canonical implementation authority:** `main@4736b2e7ef3fa4646acc4ccfe3f767a0cc823359`
**Planning/audit authority:** `planning/superpowers-orchestration-v2@aba43be1b9462656575c8450ee2b910ace5290df`

## Safety boundary

No protected/archive media path was opened, enumerated, probed, hashed,
decoded, or otherwise accessed. No corpus root was discovered by crawling. No
model, package, runtime, container, VM, system tool, FFmpeg, Python, or bwrap
was downloaded or installed. No provider, cloud, API, or external runtime
network request was made. No inference, scored Gate-0 run, label pass, Issue
#17 activation, production/runtime change, contract weakening, or maturity
promotion occurred. Canonical `main` was not modified.

## Authority correction

The historical preflight audit
(`docs/audits/2026-09-13-gate0-real-diagnostic-prerequisite-preflight.md`, blob
`223d945f32bcab26e2f83feae8efa0dd8f80ef5d`) correctly measured the planning
host and correctly retained the semantic-model, corpus, labeler, query, and
real-execution gaps. Its implementation conclusion was wrong: it inspected the
historical planning-branch code tree and treated missing files there as proof
that the current implementation was absent. Current canonical repository state
is the technical authority for implementation/runtime facts.

The independent reconciliation audit
(`docs/audits/2026-09-13-gate0-preflight-authority-reconciliation.md`, blob
`154336f1a7bc7007c2fbb2743d27b503f7fb91a5`) identified that authority error.
This addendum corrects the matrix without rewriting or replacing the historical
audit.

## Anchor and branch verification

The prepared plan and inactive Goal remain unchanged and exact:

| Artifact | Expected blob | Observed blob | Result |
|---|---|---|---|
| `docs/superpowers/plans/2026-09-13-gate0-real-diagnostic-activation-readiness.md` | `0020d78f91cd50eac59acb33705453f848e86465` | `0020d78f91cd50eac59acb33705453f848e86465` | MATCHED |
| `docs/goals/issue-17-gate0-real-diagnostic-activation-goal.md` | `3664fac54dfb792153fd273e9a7de736ace75db7` | `3664fac54dfb792153fd273e9a7de736ace75db7` | MATCHED |
| historical preflight audit | `223d945f32bcab26e2f83feae8efa0dd8f80ef5d` | `223d945f32bcab26e2f83feae8efa0dd8f80ef5d` | MATCHED |

`main` and `origin/main` were synchronized at
`4736b2e7ef3fa4646acc4ccfe3f767a0cc823359` before inspection. The planning
branch and its remote were synchronized at `aba43be1b9462656575c8450ee2b910ace5290df`.

## Canonical-main implementation evidence

Read-only, ref-qualified inspection of `main` confirms the following tracked
surface exists:

- `scripts/gate0-run.sh`, with the literal `/usr/bin/bwrap` and
  `/usr/bin/python3.11` fail-closed checks and launcher dispatch;
- `src/gate0/cli.py`, exposing the ordered prepare, inventory, split, label,
  preflight, extract, embed, rank, evaluate, report, and repeat commands;
- `src/gate0/launcher_attestation.py`, including exact argv/mount-policy
  validation, config-bound digests, attestation transport, and deny-sentinel
  ledger construction;
- `src/gate0/stages/` implementation modules for lifecycle, prepare, inventory,
  preflight, extraction, embedding seams, ranking, evaluation, and reporting;
- `src/gate0/temporal.py` and the media tests for typed source-native temporal,
  window, sampling, and PTS-related logic;
- `scripts/verify-gate0.py`;
- the canonical Gate-0 schemas under `schemas/gate0/`;
- synthetic fixtures and tests under `tests/gate0/`, including CLI,
  verifier, launcher-attestation, temporal, extraction/media seams, ranking,
  lifecycle, repeatability, and semantic-closure coverage;
- `docs/gate0/implementation-receipt.md`, which records bounded T00–T11
  synthetic evidence and explicitly keeps real host, model, decoder, and
  archive behavior `NOT_OBSERVED`.

Therefore the former implementation/runtime blocker is:

`REMOVED_AS_AUTHORITY_ERROR`

This does not claim that real Linux execution, real decoding, real model
feasibility, or real artifact production has been observed.

## Host and sandbox re-check

Bounded local inspection measured the current host as macOS/Darwin arm64. The
literal contract prerequisites remain absent: `/usr/bin/bwrap`,
`/usr/bin/python3.11`, `/usr/bin/ffmpeg`, and `/usr/bin/ffprobe` are absent,
and `bwrap`, `ffmpeg`, and `ffprobe` are not on `PATH`. No alternate path was
treated as equivalent, and no Linux environment was created or probed.

The frozen contract still requires the literal Linux bwrap process boundary,
clear environment, network namespace denial, child sentinel, and configured
Python/decoder paths. macOS sandboxing, Homebrew Python, Metal, Docker/VM
hypotheses, or alternate Python paths do not satisfy that contract.

Disposition: `BLOCKED_PREREQUISITE` for the eligible real execution host and
literal sandbox boundary; actual boundary behavior remains `NOT_OBSERVED`.

## Semantic-model/runtime re-check

Canonical `config/gate0/default.json` remains intentionally placeholder-bound:

- `model_identity`: `NOT_OBSERVED`;
- `weights_digest`: `null`;
- `processor_digest`: all-zero placeholder;
- `space_id`: `NOT_OBSERVED`;
- `dimension`: `0`;
- local-only/offline provider boundary remains declared.

The checked-in lock contains no complete compatible semantic embedding runtime,
and no already-local compatible model, immutable weights/processor provenance,
license, and runtime completeness was established. No model search was
broadening, no model was loaded, and no inference was run.

Disposition: `MODEL_PREREQUISITE_REQUIRES_SEPARATE_AUTHORIZATION`; relevant
model identity, license, weights/runtime completeness, and smoke-feasibility
rows remain `BLOCKED_PREREQUISITE`.

## Corrected prerequisite matrix

| Prerequisite | State | Evidence / boundary | Next bounded action |
|---|---|---|---|
| T00–T11 executable Gate-0 surface | `READY` | Canonical `main` implementation modules and receipt | None; do not promote maturity |
| CLI, 13-artifact schemas, fixtures, verifier paths | `READY` | Canonical CLI, schemas, synthetic tests, `scripts/verify-gate0.py` | None for synthetic surface |
| Synthetic source-native temporal/extraction logic | `READY` | Canonical temporal/extraction modules and synthetic media tests | Real decoder/media observation remains separate |
| Synthetic artifact/verifier evidence | `READY` | Implementation receipt and checked-in synthetic verification evidence | Do not infer real-run closure |
| Real Linux `/usr/bin/bwrap` boundary | `BLOCKED_PREREQUISITE` | Required binary absent on measured macOS host | Obtain/authorize an eligible existing Linux host; do not provision here |
| Real `/usr/bin/python3.11` and frozen dependency environment | `BLOCKED_PREREQUISITE` | Required interpreter absent; runtime execution unobserved | Resolve eligible host/runtime under separate authorization |
| Real FFmpeg/ffprobe/decoder behavior | `BLOCKED_PREREQUISITE` | Required executables absent; protected media not accessed | Observe only after host and processing authorization |
| Real network-deny process behavior | `BLOCKED_PREREQUISITE` | Static contract/synthetic sentinel only; literal host boundary unobserved | Observe on eligible host |
| Real model identity and compatible local runtime | `BLOCKED_PREREQUISITE` | Placeholder config; no complete compatible local model/runtime established | Identify already-local complete model or seek separate acquisition authorization |
| Model license, weights, processor, provenance, dimension | `BLOCKED_PREREQUISITE` | Required fields unresolved/placeholders | Provide local evidence or separate authorization |
| Model smoke feasibility | `BLOCKED_PREREQUISITE` | No model/runtime and no inference run | Media-free smoke only after model/host authority |
| Real artifact production and report closure | `NOT_OBSERVED` | No real run and no protected corpus access | Observe only after all prerequisites are ready |
| Real source-native PTS/time-base/coverage | `NOT_OBSERVED` | No protected source accessed | Requires corpus processing authorization |
| Storage/RAM/compute/resource gates | `NOT_OBSERVED` | No intended host/model run measured | Measure on eligible host/model |
| Corpus root/identity and source/session/revision inventory | `REQUIRES_USER_INPUT` | Intentionally not discovered | User names owner-approved local corpus and scope |
| Corpus discovery/processing authorization and no-egress policy | `REQUIRES_USER_AUTHORIZATION` | Frozen policy boundary; no processing authorized | Owner supplies distinct discovery/process decisions, retention, expiry, revocation |
| Development/evaluation split feasibility | `REQUIRES_USER_INPUT` | No real inventory or group relations | User supplies corpus context; later authorized inventory freezes split |
| Two independent labelers and adjudicator | `REQUIRES_USER_INPUT` | No named commitments | User names labelers, adjudicator, rubric, availability |
| Evaluation/development query sets | `REQUIRES_USER_INPUT` | No real query sets accessed | User supplies/freezes 24 positive + 8 absent evaluation and 8 development queries |
| Explicit Issue #17 activation | `REQUIRES_USER_AUTHORIZATION` | Goal remains inactive/prepared only | Separate activation instruction after every prerequisite is ready |

## Corrected verdict and critical path

`GATE0_REAL_PREFLIGHT_BLOCKED_HOST_AND_MODEL`

The implementation blocker is removed as an authority error. The actual
technical critical path is host/model resolution in dependency order: first
identify or authorize an eligible existing Linux host satisfying the literal
boundary, then establish an already-local compatible semantic model/runtime or
obtain separate acquisition authorization. Corpus/query/labeler inputs remain
necessary, but collecting protected-corpus or held-out query/labeler material
before host and model feasibility is resolved has limited value and would
create avoidable governance/provenance state. Those user-dependent inputs
should be collected after the host/model path is viable and before activation,
without accessing protected media during this reconciliation.

Issue #17 remains inactive and maturity remains `M3_SYNTHETIC_READY`.
