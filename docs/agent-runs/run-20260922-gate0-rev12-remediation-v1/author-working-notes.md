# Gate-0 Revision-12 Remediation — Author Working Notes

**Run:** `run-20260922-gate0-rev12-remediation-v1`  
**Role:** `G0_REV12_REMEDIATION_AUTHOR`  
**Branch:** `chatgpt/gate0-rev12-owner-decision-remediation-v1`  
**Exact base:** `11f210a59175bc351aab766ba1a78a8035bdb72b`  
**Mode:** architecture/specification remediation only; sole writer

## Checkpoint A — authority and selected architecture

The branch was created from exactly the frozen Revision-11 review subject
`11f210a59175bc351aab766ba1a78a8035bdb72b`. The Revision-11 freeze commit, reviewer branches, and moderator branch
are not bases for this candidate.

The three RR11 reviewer memos were read completely and resolved at their pinned
heads:

- RR11-1: blob `07b9b291d310e60e88dc9b6b51f0ea730e1ff33d`, verdict `PASS`, with
  `RR11-1-NB01` and `RR11-1-NB02`;
- RR11-2: blob `60652d7889ae3cdb63452b05b0bc843f2c637f47`, verdict `BLOCKED`
  solely on `RR11-2-F01`;
- RR11-3: blob `cbece883cb897ec2209c280aa63e4bb9308832b5`, verdict
  `NEEDS_ARCHITECTURE_DECISION` on `RR11-3-AD-01`.

The explicit owner decision was read at the separately pinned repository object:

- decision id: `GATE0-RR11-DEPENDENCY-CLOSURE-OWNER-DECISION-2026-09-22`;
- commit: `164bec97f720683504bc740c6b4a0abccc85def9`;
- path:
  `docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md`;
- blob: `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`.

The selected architecture is fixed and is not reopened:

`G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`

This means dependency entitlement membership, cardinality, family assignment and
ordering derive only from closed verifier-governed event-time seed subjects and
one deterministic Mach-O closure algorithm. Open-ended host scanning, producer
dependency universes, and runtime-configurable optional-seed populations are not
authority.

## Review-feedback interpretation

`RR11-2-F01` is accepted as a mechanical proof-surface defect only. Revision 12
must preserve the already-closed same-production-core, exact call-site,
leaf-only test substitution, one-shot capability, P3a/P3b/P4 truth, and
capability-versus-event separation. The repair is to enumerate governed
production programmatic selector surfaces in addition to configuration/data
surfaces and require deterministic negative falsifiers.

`RR11-1-NB01` is a lossy formal-record projection defect. Revision 12 will make
the formal table and canonical machine-readable projection field-complete and
mechanically equal.

`RR11-1-NB02` is a repository-topology wording defect. Revision 12 will
distinguish candidate-lineage objects, separately pinned immutable authority
objects, and the later future-controller resolution phase.

## Optional-seed factual finding

Repository evidence at the Revision-11 lineage shows historical special-case
logic for Homebrew `mpg123` and `zstd` in
`scripts/stage-b-discover-host.py`, introduced in the signed-continuation
epoch. The same run records addition of tool-dependency entitlement roots and a
successful signed synthetic run. However, no retained component-specific
failure, load trace, or other repository evidence establishes that either
`mpg123` or `zstd` was individually required by the supported local FFmpeg
stack. Raw discovery was not retained.

Therefore the Revision-12 production optional-seed registry is deliberately
closed as the empty set:

`OPTIONAL_SEEDS = []`

This is not a claim that either package is unnecessary. Their requirement is
not established strongly enough to grant a new entitlement seed. A future
non-empty registry requires a new design-authority revision.

## Scope boundary

No implementation, implementation-plan mutation, build/sign, `otool`
execution, dependency scan, Generation B, live Stage B, provider/model activity,
download, protected/archive-media action, runtime-policy approval, Gate
promotion, canonical-main mutation, or Gate-0 controller mutation is authorized
or performed by this run.
