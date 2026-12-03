# VIP-07 P0 Successor-Base Reconciliation Implementation Plan

> For agentic workers: run only as the serialized P0 root/Worktree Admin on an exact granted base. This plan is not permission to reconcile now.

**Goal:** Create one immutable successor candidate containing the accepted product tree and canonical governance with explicit three-way path dispositions.

**Architecture:** Use canonical main 92788977033515770c58444592dbcc65fde31ae6 as first parent and accepted product candidate 8fcae9665f34b6952899a730fd8c4567516f1f2a as second parent. Reconcile against common base 3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d.

**Tech Stack:** Git commit/tree objects, repository verifier and secret audit only as separately authorized.

**Spec:** Approved design §4 and §11.

## Global Constraints

- Do not alter canonical main or PR #331.
- Keep parent commits immutable and record them in the stated order.
- No blind snapshot union or overwrite of intentional deletion/rename semantics.
- No P0 execution without an explicit grant naming exact refs and allowed checks.

## Review Focus

- Ref advancement invalidates the static 30/85 zero-overlap comparison; recompute ancestry, paths, rename and deletion evidence before writing.
- Same-path auto-resolution may be semantically incompatible; require owner disposition and targeted checks.
- Candidate-only product blobs and main-only governance blobs must be preserved unless an explicit conflict disposition says otherwise.
- Branch head race must refuse update unless expected head matches and update is fast-forward safe.

## Inputs and Ownership

Read exact main, candidate, PR #331 and common-base refs. P0 alone owns reconciliation paths and successor ref. First parent is main, second candidate. No other writer may update the successor branch. Add plan docs only after the receipt, as a separate authorized docs commit; do not mix them into P0.

## Tasks

### Task 1: Freeze input graph and classify paths

Record exact inputs in the assigned Goal ledger. Re-fetch three commits and PR status; verify ancestry; recompute changed-path comparison; classify every path as main-only, candidate-only, same-path, rename, deletion or ambiguous with contract owner/disposition. If any granted ref differs or path set changed materially, stop for Architect adjudication.

**Acceptance:** input SHAs match grant and no path is unclassified.

### Task 2: Build true three-way successor

Use Git merge with exact parents and merge base. Retain automatic resolutions only where content and contract intent are clear. Obtain explicit disposition for every conflict, rename/delete interaction or semantic ambiguity. Preserve every nonconflicting candidate-only file. Do not run tests until authorized; do not reset, clean or force-update.

**Acceptance:** successor has both exact parents; no unresolved conflicts; every manual choice has rationale and reviewer.

### Task 3: Verify successor tree and compatibility surface

Compare result tree against both parents. Verify governance, product source, schemas, tests and approved design/plan paths. Confirm nonconflicting blobs retain exact identities. Compare contracts consumed by P1/P2/P3. Run only grant-listed checks on exact successor SHA; bind skips/failures as reported. Independent reviewer verifies parents, ledger, product/governance preservation and PR/main immutability.

**Acceptance:** tree and path dispositions independently verified; compatibility failures are named Problems blocking affected descendants.

### Task 4: Admit successor and preserve evidence

Create/update only the authorized successor ref with expected-head and non-force fast-forward rules. Record successor SHA/tree/parents, path manifest, exact checks and reviewer disposition. Confirm main and PR #331 unchanged afterward. Workers start only once the grant’s admission predicate is met.

**Acceptance:** receipt and remote branch point to the admitted commit; otherwise P0 is blocked.

## Rollback, Stops and Reconsideration

Preserve failed/rejected candidate by immutable SHA and stop integration. Do not amend parents or force-update. Changed path comparison, unknown semantic conflict, lost content or changed authority returns to Architect. Rollback selects prior immutable candidate for investigation and never rewrites main, PR #331 or history.

**Not executed:** no reconciliation, Git write, test, secret audit or verifier run occurred while drafting this plan.
