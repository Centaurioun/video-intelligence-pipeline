# Phase 1 — Independent Root-G / Root-H Assessment

**Date:** 2026-09-25  
**Branch:** `handoff/chatgpt-continuation-20260925-v2`  
**Mode:** independent, review/design analysis only  
**Bias gate:** **CLOSED during this assessment.** The three `root-g-h/bias-gated/05-07` files and prior reconciliation-branch Root-G/Root-H conclusions were **not read** before this file was written.

## 1. Verified anchors

### Repository / branches

- Canonical `main`: `d3b477db97541d7cd2775e7c42381eb4875de519`.
- Bootstrap/admin branch: `execution/execution-portfolio-20260924-v1/bootstrap@a7778985e69604ddbe5b54830765af6adcd77d42`.
- Continuation handoff branch at Phase-1 start: `adc8144aef914a689a225dda9b86c3738c092f45`.
- Root G branch: `execution/execution-portfolio-20260924-v1/real-source-editorial-contract-closure@d3b477db97541d7cd2775e7c42381eb4875de519`.
- Root H branch: `execution/execution-portfolio-20260924-v1/workspace-verifier-authorization@d3b477db97541d7cd2775e7c42381eb4875de519`.
- Frozen Root-D branch observed at `332bce40bae94a636d32e02f82b8467d8ae41645`.

### Pinned G/H authority

- Root-G task packet blob: `e8234c4117318a823c4e2651a8620b41539592d5`.
- Root-H task packet blob: `eca71aaf386be165f0ead53b855eb45d681e37fb`.
- G/H additive owner-authority record blob: `ce93a736295da7154bb1052fe4a3d3fec3ea07cc`.
- Bootstrap manifest blob: `d9ed6124cb243332d4599b5137dfd256fe979e67`.
- Both G and H remain `implementation_authorized=false`, `design_phase_only=true`; their reserved paths are reservations only.
- No canonical-main merge, product implementation, protected/archive media execution, provider/model activity, Gate promotion, force push, or destructive Git is authorized by the G/H records.

### Stable target blobs

The following blobs are byte-identical at current `main`, Root G, Root H and frozen Root D:

- `src/vip_fvs/real_source_service.py` = `7840268a5cd7775aeb7c64d09cbdd9a1cfe66058`.
- `src/vip_fvs/real_plan.py` = `02a5798d97b4133f82b69183137fd052f9717bc6`.
- `scripts/verify-workspace.sh` = `7b681fd60408b39b48f15f148e4247a142865b20`.

## 2. Phase-1 verdicts

### Root G

```
PHASE1_ROOT_G_VERDICT=NEEDS_CORRECTION_BEFORE_OWNER_APPROVAL
ARCHITECTURE_CLASSIFICATION=BOUNDED
IMPLEMENTATION_AUTHORIZED=false
```

The Root-G report contains useful code inspection and correctly identifies that D-PROV-1 and D-REALPLAN-1 are real Root-D Problem records, but the proposed design is **not internally or factually closed enough to approve as written**.

Load-bearing disagreements:

1. **D-PROV-1 was shifted to the wrong timebase comparison.**  
   Root D records the defect as: the real-source interval selector **does not compare the retrieval locator timebase with the measured probe timebase**, and it merges frame/packet PTS. Search hits carry `pts`, `timebase_num`, and `timebase_den`. Current `real_source_service.py` validates retrieval source identity, but `_source_pts_interval` ignores the locator timebase before treating the locator `pts` as a source tick. That is the missing comparison that must be closed.

2. **The Root-G report's claim that the probe timebase is never compared with the measured container timescale is false for the full REAL-plan path.**  
   `refinement_adapter.py` builds the Gate-3 `PtsTable` from `parse_iso_bmff_timing(...).media_timescale`; the resulting authoritative refinement record carries that measured `time_base`. Later `real_plan.py::_load_authoritative_refinement` loads the sealed refinement, re-validates byte-bound eligibility, and explicitly refuses when `record["time_base"] != summary["timebase"]`. The summary timebase is the probe timebase. Therefore a probe-vs-Gate-3 measured-timebase cross-check already exists at REAL-plan construction.  
   A separate earlier publication-time check may still be desirable, but it must be justified as **earlier fail-closed validation**, not as closure of a comparison that is entirely absent.

3. **Frame/packet role separation remains a real defect.**  
   `_observed_pts` currently unions `pts_ticks`, frame presentation aliases, and packet `pts`, then collapses them through `sorted(set(...))`. `_source_pts_interval` chooses both endpoints from this merged set. Gate-3 later re-measures presentation PTS from source bytes and will refuse endpoints that are not admissible presentation members, so the current behavior is not an unconditional silent final-plan acceptance. Nevertheless the service is still assigning exact endpoint candidacy from mixed evidence before Gate-3 and can silently treat packet-only evidence as equivalent to frame/presentation evidence. That violates the project's evidence/domain separation discipline. Packets may corroborate; they should not independently create presentation-boundary authority.

4. **G-Q1 is internally contradictory.**  
   The report first says exact `decision.target_plan_revision == plan_revision` is "always required", then later says a decision targeted at revision 1 may legally authorize revision 2 as a carried-forward decision. Both cannot be the governing predicate simultaneously.

5. **The underlying revision model supports a coherent distinction that the report did not state.**  
   Gate-3 intentionally allows `1 <= decided_on_revision <= plan_revision`, while `new_revision(prev,...)` supplies lineage. A direct new plan with revision >1 and no prior chain is currently possible through `build_real_edit_plan`/CLI and is an orphan. The narrow design should distinguish:
   - revision 1: target revision must be 1; no prior revision;
   - revision >1: a verifiable prior-plan chain is required;
   - a **fresh** decision used to create revision N should target N;
   - a decision targeted at an earlier revision may be carried forward only if its exact decision identity/authority is already inherited from the verified prior revision, not merely because its integer is `<= N`.
   
   This closes the mismatch without deleting Gate-3's deliberate carried-forward semantics.

6. **The proposed extra Gate-3 remeasurement inside Root G is not yet justified.**  
   Root G should first close the actual locator↔probe timebase mismatch and presentation-evidence role problem. Duplicating `parse_iso_bmff_timing` in `real_source_service.py` merely to recreate a comparison already enforced by the sealed refinement/plan bridge would create duplicated measurement logic unless an earlier-publication invariant specifically requires it.

### Root H

```
PHASE1_ROOT_H_VERDICT=NEEDS_AUTHORITY_MODEL_CORRECTION_BEFORE_OWNER_APPROVAL
ARCHITECTURE_CLASSIFICATION=BOUNDED_WITH_ADMIN_AUTHORITY_PREREQUISITE
IMPLEMENTATION_AUTHORIZED=false
```

Root H correctly falsifies the hard-coded Gate-0-only verifier and correctly rejects "whatever exists is authorized". Its branch-absent metadata problem is real. However its proposed authority predicate conflates **historical authority for already-tracked source presence** with **current authority to write new source**.

Load-bearing disagreements:

1. **The current source-boundary check is indisputably stale.**  
   `scripts/verify-workspace.sh` still accepts only `src/README.md` and `src/gate0/*`, using first-match `find ... -print -quit`. It cannot represent the current repository's legitimate source tree.

2. **A root's lack of a later `implementation_authorized` field cannot retroactively erase older positive authority.**  
   Roots B and C have execution task packets with explicit exclusive write domains and terminal accepted handoffs, but those older packet schemas do not contain the later G/H boolean. Roots D/E/F have additional owner-authority lineage; v1 explicitly authorizes D/E/F scope. Treating "field absent" as equivalent to "explicit false" would make the verifier reject historically authorized work solely because the schema evolved later.

3. **Presence authorization and future write authorization are different predicates.**  
   The verifier's source-boundary job is to decide whether a source path present in the worktree is consistent with repository authority. For tracked files already produced by a historically authorized root or explicitly owner-integrated milestone, the relevant question is historical source-presence provenance. For new/untracked paths, current positive write authority is required. A single `implementation_authorized` predicate cannot safely serve both roles.

4. **The pre-portfolio `src/vip_fvs/**` lineage must be recorded positively rather than inferred from existence.**  
   Main contains pre-portfolio real-source FVS files that are not covered by the newer root-slot write-domain model. "They exist on main" must not itself authorize them, but neither should the verifier knowingly call owner-integrated historical source unauthorized forever. This requires an explicit admin/portfolio authority amendment or projection that records their historical admission/provenance.

5. **The proposed named-ref + pinned-digest freshness story is internally inconsistent.**  
   A mutable named bootstrap ref can follow future owner amendments, but an embedded pin to the old manifest blob necessarily rejects the amendment as `AUTHORITY_DIGEST_MISMATCH` until the verifier is changed. Conversely, an unpinned local named ref cannot prove it is fresh relative to the remote while network access is prohibited. The honest offline statement is narrower: the verifier can prove authorization **relative to the exact locally resolved admin commit/artifacts** and report that anchor; remote freshness is an external synchronization precondition and remains `NOT_OBSERVED` inside the offline verifier.

6. **`AUTHORIZED_HISTORICAL` is useful as a per-path provenance classification, not as a third overall verdict.**  
   The workspace verifier should still have a conventional PASS/FAIL result. It may report that a tracked path passed because of historical authority, but that label must not become a write grant and should not complicate the process exit-state contract.

7. **Full deterministic enumeration is directionally correct.**  
   Replacing inode-order-dependent `find ... -quit` with a deterministic tracked+untracked enumeration is appropriate, provided path matching stays exact-segment/fail-closed and existing unrelated verifier checks remain independent.

## 3. Common prerequisite discovered independently

```
COMMON_ADMIN_AUTHORITY_AMENDMENT_REQUIRED=YES
```

Before either G or H implementation can be authorized, one bounded owner/admin authority amendment should resolve the shared authority ambiguity **without authorizing product implementation**.

The amendment should, at minimum:

1. Record the historical source-presence lineage needed by H:
   - existing authorized/accepted roots A-F as historical provenance where applicable;
   - positive historical admission for the pre-portfolio real-source FVS source surface, anchored to the exact owner-integrated/main lineage rather than "whatever exists".
2. Preserve the distinction:
   - `HISTORICAL_SOURCE_PRESENCE_AUTHORIZED` (tracked-source verifier provenance);
   - `CURRENT_IMPLEMENTATION_WRITE_AUTHORIZED` (future writer permission).
   Explicit `implementation_authorized=false` for G/H must remain a hard denial of writes.
3. Resolve Root G's test-path ownership conflict explicitly:
   - allocate the two exact new G test paths if the owner chooses to continue G;
   - state that this exact-path allocation narrows/supersedes the overlapping broad test-domain claim **only for those two paths**, without transferring the rest of `tests/vip_fvs/**`.
4. State the authoritative admin lookup anchor semantics H may consume:
   - offline lookup resolves a named local admin ref/commit;
   - every run reports the exact resolved commit and authority artifact digests;
   - the verifier does **not** claim remote freshness without an external fetch/sync step;
   - reservations are never source-write authority.
5. Keep `IMPLEMENTATION_AUTHORIZED=false` for G/H until their corrected designs/specs/plans are separately approved.

This is a governance/content amendment, not a product implementation and not Gate promotion.

## 4. Proposed next sequencing after Phase 1

### G

Do **not** authorize implementation and do not yet write an implementation plan.

Recommended sequence:

1. common admin authority amendment above;
2. correction turn to the **existing Root-G design session** unless Phase-2 evidence proves replacement is safer;
3. corrected G design must answer the actual D-PROV locator↔probe question and reconcile fresh-vs-carried decision semantics;
4. only after owner approval: written spec → `writing-plans` → TDD implementation in isolated Root-G worktree.

### H

Do **not** authorize implementation and do not yet write an implementation plan.

Recommended sequence:

1. same common admin authority amendment;
2. correction turn to the **existing Root-H design session** unless Phase-2 evidence proves replacement is safer;
3. corrected H design must separate historical source presence from current write authority and remove the false offline-freshness implication;
4. only after owner approval: written spec → `writing-plans` → TDD implementation.

G and H correction work may then proceed in parallel because their product write surfaces remain disjoint, but the common admin amendment is a shared predecessor.

## 5. Improved Six-Cycle ledger

### Cycle 1 — Authority/current-state reconstruction

**Builder:** Reconstructed current `main`, admin, G/H branches, task-packet/authority blobs, Root-D Problem records, manifest ownership, and stable target blobs.  
**Critic/Falsifier:** Tested handoff claims against live GitHub rather than assuming the snapshot remained current. Verified later E/F/A remote advancement without treating those heads as G/H authority.  
**Refinement:** Froze Phase-1 reasoning to current verified refs and separated G/H design authority from implementation authority.

### Cycle 2 — Candidate/options

**Builder:** For G, compared equality-only, lineage-only, equality+lineage, and lineage-with-explicit-carried-forward semantics. For H, compared manifest-only, authority-record-only, current-write-only, historical-presence/current-write split, and new standalone governance surface.  
**Critic/Falsifier:** Equality-always failed the carried-forward case; lineage-only failed fresh stale-decision binding; H's single current-write predicate failed historical B/C schema compatibility; "whatever exists" failed fail-closed security.  
**Refinement:** G requires lineage for revision >1 plus explicit classification of fresh vs inherited decision; H requires two distinct authorization predicates. A new independent governance system is unnecessary, but existing admin authority content needs an additive amendment.

### Cycle 3 — Dependency/contract/write-domain falsification

**Builder:** Mapped G's two product paths, proposed tests, Root-D broad test ownership, H verifier path, admin authority records, and downstream Gate-3 predicates.  
**Critic/Falsifier:** Confirmed G's exact new tests collide with Root-D's recorded broad `tests/vip_fvs/**` ownership at portfolio metadata level even if no Root-D lane happened to edit those exact files. Confirmed H cannot manufacture authority from its own product branch because G/H intentionally carry no bootstrap metadata.  
**Refinement:** Common serialized admin amendment is the smallest clean predecessor; no sibling branch mutation or cross-root merge.

### Cycle 4 — Behavioral/adversarial falsification

**Builder:** Traced real-source PTS from SearchHit → probe → merged observed ticks → Gate-3 byte remeasurement → sealed refinement → REAL plan. Traced verifier behavior for authorized historical, explicit-false design-only, unauthorized new, stale local admin ref, and pre-portfolio tracked paths.  
**Critic/Falsifier:** Found Root G's claimed absent measured-timebase check actually exists in `_load_authoritative_refinement`; found the true locator timebase is ignored earlier. Found H cannot simultaneously promise "latest named ref" semantics and an immutable old manifest digest while avoiding updates.  
**Refinement:** G closure focuses on locator↔probe equality plus presentation-only endpoint authority; existing downstream Gate-3 remeasurement remains authoritative. H reports exact resolved authority anchor and does not claim offline remote freshness.

### Cycle 5 — Authority/safety/convergence/wall-clock

**Builder:** Tested whether G/H could proceed independently now.  
**Critic/Falsifier:** Both depend on unresolved admin authority content: G for exact test ownership; H for historical/pre-portfolio source-presence authority. Launching both implementations now would either violate ownership or force each root to invent governance locally.  
**Refinement:** One small common admin amendment first is faster and safer than separate local workarounds; after it, corrected G and H design work can run in parallel.

### Cycle 6 — Final composition

**Builder:** Composed the bounded path: admin amendment → corrected G/H designs → owner approval → specs/plans → later isolated TDD implementation.  
**Critic/Falsifier:** Checked for silent implementation authorization, source/media access, provider/model activity, Gate promotion, main merge, and evidence upgrading. None is required by this Phase-1 proposal.  
**Refinement:** Final Phase-1 conclusion is **not** "start implementation" and **not** "spawn a new portfolio." It is a shared authority-content correction followed by targeted corrections to existing G/H design sessions, subject to Phase-2 comparison.

## 6. Preserved rejected interpretations and reconsideration triggers

### Rejected now

- **G: "probe↔Gate-3 measured timebase is never compared anywhere."** Falsified by current `real_plan.py::_load_authoritative_refinement`.
- **G: "exact revision equality is always required" together with earlier-target carry-forward.** Logically inconsistent unless the carried-forward case is explicitly distinguished.
- **H: absence of a newly introduced `implementation_authorized` field means historical implementation was unauthorized.** Rejected as retroactive schema semantics.
- **H: a source path is authorized merely because it exists.** Rejected; historical presence needs positive provenance.
- **H: a local offline named ref proves current remote authority.** Rejected; remote freshness is not observable without synchronization/network evidence.
- **H: G/H reservations can authorize source writes.** Explicitly rejected by owner authority.

### Reconsider if

- A higher authority explicitly rules that every plan revision must receive a brand-new decision targeted exactly to that revision; then carried-forward Gate-3 decisions must be narrowed by a separate architecture decision.
- The owner declares `build_real_edit_plan` revision >1 out of scope entirely; then G-Q1 can be simplified to revision 1 only, but that narrows an existing interface and must be explicit.
- A current governing spec requires publication-time probe↔container-timescale equality before review-bundle creation rather than only before REAL-plan construction; then an earlier comparison may be required, but it should reuse one authoritative measurement path rather than create silent duplicated semantics.
- The owner requires the workspace verifier to cryptographically authenticate the admin authority source against an external trust root; then H becomes architectural and a new signed/shared authority mechanism may be necessary.
- Canonical main gains an owner-approved, machine-readable source-presence authority projection before H correction; then the bootstrap/admin lookup design may be simplified.

---

**Phase-1 bias-control attestation:** this assessment was completed and written without reading the three bias-gated prior portfolio/partial-note files or reconciliation-branch Root-G/Root-H conclusions.
