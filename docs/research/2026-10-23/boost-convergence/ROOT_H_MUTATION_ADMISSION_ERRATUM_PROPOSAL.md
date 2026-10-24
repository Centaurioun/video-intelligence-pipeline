# Root-H Mutation Admission Erratum — Proposal

**Status:** `PROPOSED_OWNER_APPROVAL_REQUIRED`. This document proposes a design clarification only. It does not amend the frozen Root-H specification, grant source-write authority, authorize verifier implementation, activate an administrative record, or approve any PR.

**Scope:** Keep historical source presence and prospective write authorization as separate predicates while closing the gap between reporting a current root and proving that actual source changes fit its current grant.

## Observed contract mismatch

Root-H §4 defines `HISTORICAL_SOURCE_PRESENCE_AUTHORIZED` and `CURRENT_IMPLEMENTATION_WRITE_AUTHORIZED` as independent. The verifier resolves the active root and reports `current-write-root`, but its per-path classifier checks frozen/post-baseline presence before calling `current_authorized`. Thus an existing source path is reported only as `AUTHORIZED_HISTORICAL`, even if the active task packet has a current write domain. On PR #128 (`152a89bc2b3f11b5d0350c42dffee5e2795f6d3c`), the live verifier reported a resolved root and `unauthorized-count=0`, while the source paths were classified historical. That output does not prove the current writer may modify those paths.

This is not repaired by moving the current check before the historical check: doing so would replace provenance with a single status and obscure the fact that both predicates may be true.

## Options

1. **Reorder the existing classifier — rejected.** It can label an old path current, but hides its historical-presence status and collapses two independent facts into one.
2. **Add a current-write report only — insufficient.** It can show that a root has a matching domain, but does not bind that permission to files actually changed by the candidate or dirty worktree.
3. **Add a mandatory mutation gate while preserving `SOURCE-AUTH` — recommended.** Keep existing path/class output byte-compatible. Separately enumerate source paths changed from the packet's immutable base through `HEAD`, staged and unstaged changes, creations, deletions, renames, and untracked files. For every affected path, evaluate the unchanged positive current-write chain for the exact root, goal, branch, packet, witness, and path/domain. A changed historical path may therefore retain its historical classification and receive a separate positive current-write result. Any out-of-domain path, absent witness, stale/unresolvable base, ambiguous root, or failed Git enumeration denies the mutation gate.

The gate should emit a distinct, versioned machine-readable result (for example `SOURCE-MUTATION-AUTH`) and an unauthorized-change count. It must preserve the existing `SOURCE-AUTH` line contract and overall `PASS`/`FAIL` vocabulary; mutation denial contributes to overall `FAIL`. A positive root identity alone, a zero historical unauthorized count, or a successful unrelated workspace check is never sufficient.

## Required collection and refusal behavior

- Bind the comparison base to the validated task packet; do not accept a caller-supplied base or path list.
- Require the exact base to resolve and be an ancestor of `HEAD`. A missing, stale, or ambiguous base fails closed.
- Collect committed base-to-`HEAD` changes plus staged, unstaged, deleted, renamed, and untracked source paths. Treat rename sides as path changes; do not let a rename bypass authorization.
- Use NUL-delimited Git output and byte-safe path handling. Reject malformed or unrepresentable path records rather than parsing shell-formatted status lines or splitting on whitespace/newlines.
- Define explicitly whether ignored paths under `src/` are included. The recommendation is to include them in source mutation enumeration so ignore rules cannot conceal a source change; this behavior must be tested and bounded to the source tree.
- Preserve hard denials, ownership-transfer checks, exact literal path matching, and the distinction between historical presence, current write authority, dependency admission, and Owner acceptance.
- Treat a changed source path outside the packet's exact current domain as denied even if it is historically present, dependency-authorized, or covered by an older broad domain.

## Acceptance predicates for a later implementation

1. Existing `SOURCE-AUTH path=... class=...` output and historical classification stay unchanged for identical inputs.
2. A path that is both historical and currently authorized is reported as historical presence **and** as positively current-write-authorized for the mutation check.
3. Exact in-domain edits pass for committed, staged, unstaged, untracked, new, modified, deleted, and renamed paths; no-change source trees pass with zero changed source paths.
4. Wrong root, wrong branch, wrong goal/packet, missing or invalid owner witness, explicit hard denial, historical-only authority, wrong path, stale base, ambiguous roots, and Git-command failure deny.
5. Space, newline, glob, leading-dash, and invalid-byte path cases cannot be confused or dropped. Ignored source-path behavior matches the approved policy.
6. Tests prove the mutation gate is mandatory in the executable verifier path, rather than an optional report helper.
7. Existing Root-H tests and unrelated workspace-check results remain independently visible; an overall exit-1 run is not reported as a pass.

## Tentative bounded implementation surface

Subject to Owner approval and a reviewed implementation plan, the likely first implementation is limited to:

- `scripts/verify-workspace.sh`
- `tests/scripts/test_verify_workspace_source_authorization.py`

No admin trust manifest, historical-source record, source allowlist, Gate product file, or PR candidate is included in this proposal. A plan must confirm whether the current test seam and embedded resolver can support the required byte-safe changed-path enumeration without adding an interface or third path; otherwise stop and return the exact scope delta for approval.

## Rejected shortcuts and reconsideration triggers

- Do not reinterpret `AUTHORIZED_HISTORICAL` as write permission.
- Do not make a positive `current-write-root` or `unauthorized-count=0` stand in for changed-path admission.
- Do not check only committed changes; staged, unstaged, untracked, rename, and delete states are part of the gate.
- Do not use newline-delimited shell loops, broad `src/**` grants, or verifier exceptions to make a candidate pass.
- Reconsider this design if source mutation must be authorized outside `src/`, the owner trust namespace changes, the current task packet no longer binds an immutable base, or byte-safe Git path enumeration cannot be implemented under the existing resolver contract.

## Owner decision required

Review and either approve, revise, or reject the **design direction** in option 3, including the ignored-source-path policy. Only after that decision should a separate executable plan freeze exact interfaces and tests. A written proposal, passing historical Root-H tests, or an existing prospective Owner grant is not approval to implement this architecture or activate a trust amendment.
