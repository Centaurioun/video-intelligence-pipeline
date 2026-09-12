# Gate-0 final fresh red-team review #4

## Lane envelope

- Run/lane: `run-20260912-gate0-plan/final-red-team-4`
- Governing issue: #6, Gate-0 implementation planning
- Model/reasoning: `gpt-5.6-luna`, medium; no delegation
- Write mode: `REVIEW_ONLY`; this memo is the only file written by this lane
- Scope: planning-only; no implementation, tests, fixtures, media, providers,
  network operations, model downloads, or runtime claims
- Start SHA observed: `84dfb6c37bcc25a5e20a022c3b30af0771fa6311`

## Evidence and commands

Read the repository guidance and governing documents in the `docs/INDEX.md`
order, including `AGENTS.md`, the main-agent and subagent protocols,
`docs/implementation-spec-v1.1.md`, the normalization review, the Gate-0
experiment contract, canonical contracts, decision register, architecture
refinement audits, the six-cycle implementation-plan review, the durable run
ledger, the current plan, and all prior run lane memos including
`final-red-team.md`, `final-red-team-2.md`, and `final-red-team-3.md`.

Read-only checks run:

```text
git status --short --branch
git fetch --prune origin
git rev-parse HEAD
git rev-parse origin/main
git merge-base --is-ancestor HEAD origin/main
git merge-base --is-ancestor origin/main HEAD
rg -n "profile.yaml|config.json|tests/gate0/test_config.py|vector_digest|mapping_ref|target-slot|deduplicate repeated" docs/plans docs/implementation-spec-v1.1.md docs/agent-runs docs/audits
rg -n "^### T[0-9]+|^Check:|^\| T[0-9]+" docs/plans/2026-09-12-gate0-implementation.md
nl -ba docs/plans/2026-09-12-gate0-implementation.md | sed -n '1,205p'
```

The local checkout and `origin/main` were equal at the observed start SHA.
Pre-existing staged/untracked planning files were preserved. No runtime
evidence was generated; all decoder, PTS, bwrap, model, retention, rollback,
artifact-publication, performance, and repeatability claims remain
`NOT_OBSERVED`.

## Closure audit

### Closed at plan level

- **Artifact authority:** the plan explicitly chooses the v1.1 13-file
  persistence model and makes `discovery_authorizations.jsonl` the thirteenth
  persisted result. The older 12-file list is identified as historical at this
  issue boundary.
- **Target-slot aggregation:** the plan explicitly retains one auditable row
  per target, aggregates valid vectors over target slots, and keeps
  unique-frame occupancy diagnostic-only. This is a static contract decision;
  behavior is not observed.
- **Control, lock, and runtime fields:** the plan names
  `config/gate0/default.json`, `requirements/gate0.lock`, canonical-byte SHA-256
  scopes, Python 3.11.9, and the required runtime/OS/executable/lock/config/
  BLAS-thread fields in `run_manifest.json`.
- **Vector evidence:** rank-eligible representations are owned by
  `run_manifest.json`; the plan fixes SHA-256 over little-endian IEEE-754
  float64 row-major bytes, the encoding descriptor, and
  `ranked_candidates.jsonl.representation_id` as the sole join. Failed,
  zero-vector, and non-finite exceptions are explicit.
- **bwrap boundary:** the plan names `scripts/gate0-run.sh`, Linux
  `bwrap --unshare-net --die-with-parent`, child inheritance, read-only policy,
  attestation/digest recording, and fail-closed exit 20 when unavailable.
- **Evidence discipline and scope:** planning-only status, local-only Gate 0,
  source immutability, no cloud/provider/later-gate capability, and
  `NOT_OBSERVED` runtime boundaries are consistently stated. No production
  readiness claim is supported.

## Findings

### F-01 — HIGH — A second canonical policy path contradicts the one-control-path ruling

Evidence: plan §2 decision 1 and the configuration ownership row make
`config/gate0/default.json` the one canonical control input. T09 then states:
“The policy input schema is `config/gate0/policy.json`” (plan line 110), and
the repository specification separately describes a canonicalized `config.json`
control input (`docs/implementation-spec-v1.1.md:103-105`).

This leaves at least three plausible control surfaces: the requested
`default.json`, the T09 `policy.json`, and the specification's `config.json`.
Two competent implementers can place retention/authority/egress policy in
different files, produce different config digests and policy references, and
still cite current documents. The plan must either put policy in the one
canonical `default.json` or explicitly define `policy.json` as a non-control,
run-supplied effective-policy record with an exact authority/digest boundary.
The current wording does neither. This is a material incompatibility, not a
runtime observation.

### F-02 — HIGH — The normative PTS predicate is internally inconsistent for later windows

Evidence: T05 first defines `relative_num` as normalized origin-subtracted PTS
minus `window_start_num * normalized_pts_den` and uses a relative end of four
seconds (plan line 84). The normative handoff later says the strict end
predicate uses `window_end_num=4*(i+1)` while still comparing the already
relative numerator (plan line 175).

For `i > 0`, the latter permits a relative offset below `4*(i+1)` rather than
below four seconds. That can select frames outside the declared four-second
window and changes target coverage, vectors, ranking, and matching. An agent
following T05 literally and an agent following the normative handoff literally
can therefore produce materially different systems. The plan needs one
literal predicate: either compare the absolute origin-subtracted PTS against
absolute `[4i, 4(i+1))`, or subtract the window start and compare the relative
value against `[0, 4)`; it must not mix the two forms. The nonzero-origin
oracle is present in the matrix, but it cannot close this later-window
arithmetic contradiction.

### F-03 — MEDIUM — The task matrix is substantially repaired, but T11 is not an exact command surface

The stale `tests/gate0/test_config.py` path identified by red-team #3 is gone,
and T00–T10 task-card checks match the matrix paths and focused commands.
However, T11's verifier cell says only “full `pytest`, `verify-gate0.py`,
`verify-workspace.sh`,” while the surrounding command block has several
different verifier invocations and no exact T11 command/flag tuple. Because the
plan declares the matrix the sole authoritative task-to-test command surface,
T11 should name the exact executable commands and expected synthetic/no-side-
effect acceptance condition. This is not as severe as F-01/F-02, but it leaves
the final acceptance scope implementation-dependent.

### F-04 — MEDIUM — Governing-document drift is acknowledged but not fully authority-resolved

The plan's normative handoff says its required clarifications control over
optional draft fields, which closes the plan-level `mapping_ref` and
`vector_digest` ambiguity for a rank-eligible run. The governing specification
still calls the control file `config.json`, marks `typed_interval.mapping_ref`
optional, and marks `space/representation.vector_digest` optional
(`docs/implementation-spec-v1.1.md:103-105,321,325`). The plan explicitly
supersedes the older 12-file inventory but does not equally state that its
control-path and required-field clarifications supersede those exact
specification entries.

This is partly covered by the plan's “single-valued downstream handoff” clause,
so it is not a duplicate of F-01. It should nevertheless be made explicit in
the authority paragraph or synchronized in a versioned specification before
implementation approval, otherwise an agent instructed to follow the full
governing document set can choose the older optional forms.

## Required remediation before READY

1. Resolve the policy path: one canonical `config/gate0/default.json` control
   input, or a precisely typed and digest-bound effective-policy exception that
   is not a second canonical control file. Remove the unresolved `config.json`
   and `config/gate0/policy.json` alternatives from the implementation path.
2. Correct the PTS handoff so the numerator and window-end coordinates are in
   the same domain. Add an oracle for a nonzero-origin source with at least two
   windows, not only a nonzero-origin single-window case.
3. Give T11 exact final commands, flags, and acceptance projections, and make
   the plan's authority paragraph explicitly supersede the stale optional
   specification fields or issue a synchronized spec revision.

## Verdict

**NEEDS_WORK**

The plan is materially stronger than all prior revisions and closes most of
the previous red-team findings. It is not yet safe to hand to implementation
agents: the second policy/control path and the mixed-domain later-window PTS
predicate can still produce incompatible Gate-0 implementations. No runtime or
production-readiness claim is made; runtime evidence remains `NOT_OBSERVED`.

## Re-assessment gate

Run one more fresh red-team after the policy-path and PTS-domain corrections,
with a static contradiction scan and exact T11 command check. Keep the review
planning-only and preserve the same runtime evidence boundary.

