# Persistent Indexer Ledger v1 B01 Base Erratum Proposal

**Task:** `PERSISTENT-INDEXER-LEDGER-V1-B01-OVERLAY-BASE-ERRATUM-PROPOSAL`
**Status:** Proposal only; owner decision pending
**Review base:** planning head `d0693c8906b28213e9adff6028dc3ec59791df28`
**Implementation candidate reviewed:** `6fc6650186e76c8730bd948cb34ae6a30abe92e6`

## Finding

The approved spec and implementation plan each describe the B01 overlay base as
`dbc9fd46c7a9711bbfbdf054f1ecffc990ed2ba7`. That is a factual evidence mismatch.
At fixed genesis commit `0f5b2c22965870578a4f57bd5fdcf84569c07a89`, tree
`6f90ab49e1ecea10b2f416e047891f594e17f447`, the exact B01 overlay blob is
`6d983af355dc72b6b41a3adeaa7fc384c7b483a2`. Its parsed `base_sha` and
`reconciled_at_head` are both
`ee376e50936be6859b4b08dbbf57dbd8642f36fd`.

At `ee376e50936be6859b4b08dbbf57dbd8642f36fd`,
`experiments/persistent_local_index/indexer.py` is V1 blob
`b61db24259cf53f76b687ea572c24bee0037295b`. That base is an ancestor of the
exact B01 candidate `4bbb267c654dbe3c251041da4b297d7ef1f48556`.

The disputed `dbc9fd46c7a9711bbfbdf054f1ecffc990ed2ba7` is a real repository
commit, but its role in the records inspected is
`canonical_main_at_reconciliation`. It appears under that field in
`.orchestration/remaining-work/reconciliation/pre-dispatch-reconciliation-20261003.json`
and the chunk E/F/G closeout JSON records. The commit itself is titled
`docs: checkpoint Remaining Work prompt library after D7`. Those records do not
identify it as the B01 overlay base.

## Implementation assessment

The Tasks 3–7 candidate does not hard-code `dbc9fd…` as the B01 base. In
`scripts/remaining_work_contracts.py`, it reads the B01 overlay from the fixed
genesis commit, checks that its blob equals the pinned overlay blob, parses the
overlay's `base_sha`, then checks the V1 source blob and ancestry to the B01
candidate. The implementation therefore follows the immutable evidence and is
classified as **evidence-correct**. The defective layer is the approved
documentation. No implementation fix is proposed.

## Minimal correction proposed

In the exact approved statements below, replace only this factual literal:

```text
dbc9fd46c7a9711bbfbdf054f1ecffc990ed2ba7
```

with:

```text
ee376e50936be6859b4b08dbbf57dbd8642f36fd
```

The two affected statements at planning head `d0693c8906b28213e9adff6028dc3ec59791df28` are:

1. Spec, “Evidence and immutable inputs” table, “B01 launch-base evidence” row:
   the sentence claiming that the immutable B01 overlay pins base `dbc9fd…`.
2. Plan, Task 5, Step 1:
   the test requirement claiming that the B01 overlay base is `dbc9fd…`.

No other matching uses should be changed: uses that accurately record
`canonical_main_at_reconciliation` retain `dbc9fd…`.

This correction changes no design, implementation behavior, contract, authority,
genesis commit/tree, B01 candidate/tree, V1/V2/V3 blobs, B02 evidence, ledger
semantics, registry semantics, or C03 sequencing.

## Adoption and historical preservation

**Recommendation:** adopt a separately versioned erratum document only. Preserve
the approved spec and plan at their original planning head unchanged as
historical approval records. The erratum should identify the exact two affected
statements and govern their corrected reading after owner approval. Do not
silently rewrite the original approved files. If the owner instead wants edited
spec/plan copies, that is a separate, explicit amendment approval and should
retain the original approved versions and provenance.

## Approval required

No document amendment is authorized by this proposal. Before applying any
amendment or treating the correction as approved planning authority, obtain the
owner's explicit approval bound to the exact source head and scope. Suggested
approval wording:

> I approve the versioned erratum proposal
> `docs/agent-runs/run-20261004-persistent-indexer-ledger-v1-b01-base-erratum/erratum-proposal.md`
> against planning head `d0693c8906b28213e9adff6028dc3ec59791df28`. The
> immutable B01 overlay base is
> `ee376e50936be6859b4b08dbbf57dbd8642f36fd`; the
> `dbc9fd46c7a9711bbfbdf054f1ecffc990ed2ba7` value records
> `canonical_main_at_reconciliation`. I authorize this versioned erratum as the
> factual correction for the two identified B01 overlay-base statements, with
> the original approved spec and plan retained unchanged as historical records.
> This approval changes no design, behavior, contract, authority, or other
> evidence. It does not authorize implementation changes, Atlas/registry changes,
> main integration, network use, or push.

## Task 8 and Task 9 disposition

**Blocked by erratum pending owner approval: YES.** Their plan prerequisites
include Tasks 3–7, and Task 5 Step 1 currently specifies a false base literal.
Keep Tasks 8 and 9 parked until the owner approves the versioned erratum and the
execution record binds that correction to the approved planning head. This is a
planning-evidence blocker; it does not imply an implementation defect or an
expanded implementation scope.

## Verification record

Read-only local Git checks confirmed:

- genesis commit and tree resolve to the stated IDs;
- the exact genesis path resolves to overlay blob
  `6d983af355dc72b6b41a3adeaa7fc384c7b483a2`;
- the blob parses to the stated `base_sha` and `reconciled_at_head`;
- the actual base resolves the indexer path to the V1 blob;
- the actual base is an ancestor of B01 candidate
  `4bbb267c654dbe3c251041da4b297d7ef1f48556`;
- `dbc9fd…` appears in the inspected reconciliation/closeout evidence as
  `canonical_main_at_reconciliation`;
- implementation candidate `6fc6650186e76c8730bd948cb34ae6a30abe92e6` reads
  and authenticates the fixed-genesis B01 overlay evidence rather than
  hard-coding `dbc9fd…` as the base.

No network was used. No approved document, implementation code, Atlas/registry,
or main branch was modified. No push was performed.
