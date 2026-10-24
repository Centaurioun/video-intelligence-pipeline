# Owner Design Decision — Root-H Mutation Admission

**Decision date:** 2026-10-23  
**Decision provenance:** explicit Owner reply "Onaylıyorum." in the project conversation, directly in response to the proposed Root-H design direction and its two clarifications.  
**Decision status:** **OWNER_APPROVED_FOR_IMPLEMENTATION_PLANNING**, **NOT IMPLEMENTATION_AUTHORIZED**.  
**Source proposal:** [ROOT_H_MUTATION_ADMISSION_ERRATUM_PROPOSAL.md](ROOT_H_MUTATION_ADMISSION_ERRATUM_PROPOSAL.md), blob `645b7538be8b20d649578ed901e1038b0c0f06ad`. The source proposal remains preserved as originally published.

## Approved architectural direction

The Owner approved **option 3**: introduce a **mandatory, diff-aware current mutation admission gate** independent of Root-H's historical source-presence classification, without reordering or collapsing the two predicates.

The approval includes these two clarifications:

1. **Ignored paths inside `src/` are in scope** for mutation enumeration; ignore rules must not hide source changes. Their inclusion in enumeration does not confer either tracked historical presence or current-write authority. The existing `SOURCE-AUTH` classification remains operative. If a newly created source path is untracked, the existing presence check may deny it even when a separate mutation predicate recognizes an otherwise valid exact-path grant. That is an intentional fail-closed result, not a new implicit allowance.
2. **Scope must be accurately reported.** The mutation gate is a **`src/` boundary**, not a blanket assertion that edits to `tests/`, `schemas/`, `scripts/`, or other paths are automatically authorized. The task-packet exclusive-write ownership and any other mandated guards for non-`src/` paths remain separate. No other-path admission result may be inferred from a passing source gate.

## Required design invariants

- Existing `SOURCE-AUTH path=… class=…` output semantics and the frozen historical baseline remain unchanged.
- An `AUTHORIZED_HISTORICAL` source path can be modified only if an independent, prospective positive exact-current-write predicate permits **that change** on the exact task branch/root/goal and authenticated packet/witness.
- New gate binds its base to a trusted immutable task-packet/slot identity; no caller-selected base, path list, root or trust ref.
- New check includes committed base→HEAD, staged, unstaged, created, deleted, renamed, untracked and ignored source paths; enumeration must be byte-safe, deterministic and fail-closed for invalid data.
- A positive root identity or historical `unauthorized-count=0` is not proof of current mutation authorization.
- Preserve negative controls: hard denial, ambiguous/wrong identity, invalid or stale ancestry, transferred ownership, broad-domain leakage, unresolvable source/trust inputs and exact-path restrictions.
- No third global verdict: existing overall PASS/FAIL stays operative, with mutation denial producing an overall FAIL.

## Authorization boundary

This approval **permits planning**, including writing a Superpowers implementation plan and identifying exact future tests/interfaces. It does **not** itself:
- amend the original frozen Root-H specification in canonical main;
- authorize edits to `scripts/verify-workspace.sh`, `tests/scripts/test_verify_workspace_source_authorization.py`, any Gate product code, or administrative records;
- activate a Root-H trust grant, permit edits on the dirty primary Mac checkout, or allocate an exclusive writer;
- approve a PR, integrate canonical main, accept/promote any Gate, or authorize protected/archive media, provider/model operations, exports or destructive Git.

The frozen Root-H source spec's historical status is retained. This receipt approves the *successor design direction* for planning; when an authorized implementation is requested, the administrator must issue a separate exact-path current-write grant and the executor must verify it before writing.

## Document set and next handoff

- [Implementation plan](../../../superpowers/plans/2026-10-23-root-h-mutation-admission-implementation-plan.md)
- [Codex planning and authority preflight](CODEX_ROOT_H_NEXT_GOAL.md)

**Next state:** `PLAN_PREPARED_PENDING_EXECUTION_AUTHORIZATION`. No code was changed as part of this decision receipt. 

## Normalization note (2026-10-24)

Historical evidence note appended during documentation normalization. The Owner decision text above, including the quoted reply, is unchanged.

- **Attribution (R2 F1):** The quoted reply is an agent-transcribed receipt recorded in repository history under the Owner's shared Git identity. The commit chain is unsigned and there are no GitHub review attestations or Owner-authored review comments for these planning commits. Independent first-party attestation of the quote is **NOT_OBSERVED**. That is a verifiability gap, not evidence that the reply is false.
- **Grant qualification (R2 F2):** The boundary above is accurate for *this approval*; it must not be read as "no implementation grant exists." A separate, prospective, exact-path administrative grant `root-h-mutation-admission-20261023` exists in the administrative trust tree (branch `execution/root-h-mutation-admission-20261023-v1`, writer thread `01a162d8-71dc-7af3-ad77-2cde09ca3e13`, recorded 2026-10-23) for exactly `scripts/verify-workspace.sh` and `tests/scripts/test_verify_workspace_source_authorization.py`. It is branch-, base-, writer- and date-bound and authorizes neither a different writer nor this documentation work. No accepted-dependency decision and no production Owner trust exist.
