# Gate-0 Recovery Evidence-DAG — Spec Revision 3 Remediation Closeout

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-remediation`
**Ledger:** `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/ledger.md`
**Root-cause lanes:** `…/lanes/RA-authority-ruling-state.md`, `RB-s9-identity-s8-graph.md`,
`RC-privacy-measured-facts.md`, `RD-verification-completeness-record-honesty.md`
**State lane:** `…/lanes/S-STATE-coordinator-state-reconciliation.md`
**Certifier lanes:** `…/lanes/RR1-graph-identity-topology.md`,
`RR2-authority-b1-ruling-provenance.md`, `RR3-security-tier1-privacy.md`,
`RR4-record-honesty-completeness.md`

---

## Disposition

**`PENDING_CERTIFICATION`** — filled in §8 after the certifier wave and the parent's independent
verification.

The architecture was not found impossible: the independent review of revision 2 returned
`NEW_ARCHITECTURAL_BLOCKERS = NONE`, and no lane this turn found A′ impossible. Every correction in this
turn is a local specification, authority-provenance or record-honesty correction.
`GATE0_EVIDENCE_DAG_ARCHITECTURE_RECONSIDERATION_REQUIRED` therefore does not apply.

No remediation was performed after the certification wave. Planning was not invoked.

## Subject

```
BASE_SHA               d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1
SUBJECT_REVISION       revision 2 (the remediated-against revision)
SUBJECT_BLOB           1c0bc3e95ceee06935f35fae407ea01389ca9550   (all four RCA lanes MATCH)
SUBJECT_SHA256         37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43   (MATCH)
SUBJECT_LINES          1099                                        (MATCH)
CANONICAL_MAIN         e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b  UNCHANGED
RESULT_REVISION        revision 3
```

## What this turn did

1. **Formalized the owner-delegated design-scope decisions** in a new durable decision record at
   `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`
   (`GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`), distinguishing **design authority** from a
   **future generation-specific runtime policy decision**, claiming only
   `DURABLY_RECORDED_DESIGN_DECISION` + `REPOSITORY_RESOLVABLE`, and explicitly **not** claiming
   cryptographic owner attestation.
2. **Narrowed the specification to `OD-1(a)` only.** The live `OD-1(b)` branch, the generation-scoped
   owner-ruling artifact, the owner delta artifact, the resolver, the branch selector and all
   supersession/delta machinery are **removed as executable structure** and preserved by reference only.
   There is no producer-selectable security branch and no runtime field that can disable B1.
3. **Reconciled `COORDINATOR_STATE.md`** through a separate independent `CANDIDATE_WRITE` lane with
   exclusive ownership, forward-only and history-preserving.
4. **Closed all thirteen material blockers `MB-1`…`MB-13`** and re-dispositioned all eighteen groups
   `P-MB-1`…`P-MB-18`, including the two statuses revision 2 overclaimed.
5. **Made every declared count a mechanically derived echo** of its table, and replaced the
   non-deterministic completeness instrument with two finite, explicitly enumerated closure domains.

## `MB-1`…`MB-13` closure

All thirteen are recorded `CLOSED_BY_REVISION_3` in ledger §7, each with the independent re-derivation
that established the defect and the minimum correction that closed it. Two of the thirteen deserve
specific note:

- **`MB-6`** was closed by making the **exact verifier-extraction bytes** the retained and bound object
  and demoting the payload→`S8` transformation to optional extra evidence — consistent everywhere, and
  absent from every load-bearing gate. The incorrect alternative fix (freeze the transformation's
  algorithm) was **rejected**: it would contradict the required end state and would freeze an algorithm
  demonstrated on one fixture.
- **`MB-13`** was closed by truthful scope, no new recurrence, and durable residual disclosure — **not**
  by rewriting history.

## `P-MB-1`…`P-MB-18` closure

All eighteen are dispositioned in ledger §8. `P-MB-16` and `P-MB-18`, whose revision-2 statuses were
overclaimed, now carry honest statuses:

- **`P-MB-16`** → `CLOSED_BY_REVISION_3_WITH_DISCLOSED_STRUCTURAL_RESIDUAL`. The designated-requirement
  form, the common name, the email address, the personal name, the subject-digest proxy and every
  redundant team-identifier **field** are eliminated. The team identifier remains **structurally embedded
  in the un-elidable `CodeDirectory`** and is now disclosed as a named residual rather than overclaimed
  absent.
- **`P-MB-18`** → `CLOSED_BY_REVISION_3`. Every count-bearing check re-counts the table it names; the
  completeness instrument is deterministic; no check claims a result its method cannot produce.

## Certifier wave

`PENDING` — four fresh `REVIEW_ONLY` certifier lanes from the exact frozen candidate; see §13 of the
ledger.

## Parent independent verification

`PENDING` — run from the same battery from the frozen candidate before reading the certifier memos.

## Non-activity attestation

No implementation, implementation plan, build, signing, `codesign` mutation, `swift build`, live Stage-B
probe, provider/cloud activity, model download, dependency install, protected/archive/scored-media touch,
Gate promotion, destructive Git operation, force push, `git clean`, or hard reset was performed.
Read-only inspection of the preserved local Stage-B artifacts under `.stage-b-build/` was performed by
the parent and by the RCA lanes, which is permitted. **No personal value** — certificate common name,
email address, personal name, or team-identifier string — was transcribed into the revised specification,
the design record, the ledger, or any lane memo. No new local-user-path occurrence was admitted:
`MEASURED` 0 in every file this turn created or modified.

```
CANONICAL_MAIN_CHANGED   NO
C2_SPEC_CHANGED          NO
REV9_PLAN_CHANGED        NO
RUNTIME_CODE_CHANGED     NO
SCHEMAS_CHANGED          NO
TESTS_CHANGED            NO
SCRIPTS_CHANGED          NO
WRITING_PLANS_INVOKED    NO
IMPLEMENTATION_AUTHORIZED NO
LIVE_PROBE_AUTHORIZED    NO
LIVE_PROBE_EXECUTED      NO
NETWORK_PROVIDER_ACTIVITY NO
MODEL_DOWNLOAD           NO
DEPENDENCY_INSTALL       NO
PROTECTED_MEDIA_TOUCHED  NO
```
