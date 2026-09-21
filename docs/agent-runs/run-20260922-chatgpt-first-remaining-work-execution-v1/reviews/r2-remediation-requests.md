# R2 Remediation Requests

R2 is review-only. No B/D product or lane artifact is modified here.

## R2-B-01

- Severity: **BLOCKING**
- Affected lane: **B**
- File: `docs/agent-runs/run-20260922-chatgpt-b-gate1-v1/evidence-templates.md`
- Exact evidence: negative/failure record and assertion-level evidence record both contain `evidence_class: NOT_OBSERVED`, while the same document and canonical project authority state that `NOT_OBSERVED` is not an evidence class.
- Risk: future copy/use can silently create an invalid sixth evidence-class value and allow F synthesis to ingest taxonomy-invalid evidence.
- Minimal correction requested:
  1. preserve availability as `state: NOT_OBSERVED` (or equivalent);
  2. omit/set null the evidence-class field until an actual class exists;
  3. restrict populated evidence classes to the five canonical classes.
- Re-review target: exact corrected B head, with a targeted scan proving no `evidence_class: NOT_OBSERVED` remains in the lane artifacts.

## R2-B-02

- Severity: **NON-BLOCKING**
- Affected lane: **B**
- Files: `node-register.md`, `codex-residual.md`
- Exact evidence: B-C01, B-C06 and B-C07 are classified wholly as `CODEX_MAC_LOCAL_REQUIRED`.
- Risk: later F synthesis may reserve scarce local execution for work that is repository-native or portable.
- Minimal correction requested:
  - split B-C01 into repository-native accepted-receipt provenance verification plus local execution-packet binding;
  - split B-C06 into portable deterministic evaluation/verifier work plus any genuinely local-only artifact/runtime checks;
  - classify B-C07 evidence packaging/static verification as native/portable while retaining local measurements as inputs;
  - describe provider execution as owner-authorized/executor-dependent rather than intrinsically macOS when appropriate.

## R2-D-01

- Severity: **NON-BLOCKING**
- Affected lane: **D**
- Files: `current-state.md`, `residual-reassessment.md`
- Exact evidence: D proves four principal residual-bearing files byte-identical, but `src/gate3/container.py` changed from blob `58e6f7cc6862b381bee93cce4a8f5efd1293712f` at accepted functional SHA to `dc8b8ef7a26d52e05bd6a86a95aadc26c5ef5966` on current main.
- R2 adjudication: the dependency change makes PTS enumeration presentation-order aware and does not close F-1...F-5.
- Minimal correction requested: add the dependency-delta fact and non-closure rationale; keep the residual verdict unchanged.

## R2-D-02

- Severity: **NON-BLOCKING**
- Affected lane: **D**
- File surface: run root `docs/agent-runs/run-20260922-chatgpt-d-gate3-v1/`
- Exact evidence: no dedicated run manifest exists even though the D execution plan required one recording `PLANNING_REF` and `BASE_MAIN`.
- Minimal correction requested: if D receives a correction generation, add a compact manifest that records existing exact identities without changing substantive claims.

## R2-D-03

- Severity: **NON-BLOCKING**
- Affected lane: **D**
- Files: `codex-residual.md`, `owner-decisions.md`
- Exact evidence: O-1 correctly asks for owner authorization to reopen F-1...F-5 repair because current Gate-3 controller state explicitly requires it.
- Risk: F synthesis could incorrectly infer that each residual requires a new architecture decision.
- Minimal correction requested:
  - label O-1 as **owner reopening/scope authorization**;
  - after reopening, classify F-1/F-3/F-5 as implementation fixes to existing frozen behavior;
  - classify F-4 as measurement/runtime closure;
  - classify F-2 as an existing FR-15 repair unless a proposed mechanism widens interfaces/schemas/subsystems, in which case stop for architecture approval.

## Required targeted re-review

Only **R2-B-01** is synthesis-blocking. After B correction, freeze the new B head and perform targeted R2-equivalent review of the template and any touched capability-partition text. D may enter synthesis with its current head if the synthesis consumes this review and preserves R2-D-01...03 as explicit findings.
