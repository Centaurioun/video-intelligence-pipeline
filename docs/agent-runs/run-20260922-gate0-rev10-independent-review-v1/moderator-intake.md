# Gate-0 Revision-10 Successor Candidate — Moderator Intake

Date: 2026-09-22

## 1. Candidate

Failed Revision-9 review subject:
- commit: `44efd6276193590f21ad17620ed8e33111ee579a`
- spec blob: `b241a73a80a51ab2bc477dae0730e62beaf8c65f`

Proposed Revision-10 review subject:
- commit: `47f4456ef813c081f26297237a0801358b5da7fe`
- spec blob: `da2ee29b7162bf6f4c9bd9ca9eac841374a3c6cb`
- revision identity: `REVISION 10 — REVISION-9 TARGETED-REVIEW SUCCESSOR`
- successor ruling path: `docs/gates/gate0/rulings/2026-09-22-rev9-targeted-review-successor-design-ruling.md`
- successor ruling blob: `92d16cfdcb3bf72eb701a51c09c7cbbc5104830b`
- author-verification blob: `ed54c9e291a92723dee11618a5209b8a8dd499c4`

Later freeze-record commit:
- `5cda2aba7cf8db09815d0f7f978ee235dabcef2b`
- freeze-record blob: `e4fc32689142542405c63e2daf04df432f069a05`

The freeze-record commit is one commit after the proposed review subject and is not the review subject.

## 2. Independent moderator intake verification

The author branch currently resolves exactly to the freeze-record commit.

The proposed review subject is exactly five commits ahead of the failed Revision-9 subject with merge base equal to that failed subject.

Changed paths through the proposed review subject are limited to:
- the recovery Evidence-DAG specification;
- the new Revision-10 successor ruling;
- Revision-10 author-run documentation.

No implementation/code path is changed.

The frozen recovery implementation plan remains blob:
`827ad4e19f56812562dc93376a36f33204800a8d`.

The historical B+D1 ruling remains:
`82f035fbe45f4af99a72174b7af7bdb54609789e`.

The Revision-9 convergence ruling remains:
`9570052f5b3af5a180f13bbdcd1dc246566e2c1d`.

Canonical main remains:
`12e3b199591511f46c9e885008ad69237f462fb7`.

Gate-0 controller remains:
`246bc4abadbc74a7ff0690cd45b7b606c5354bbc`.

These are intake observations only, not certification.

## 3. Moderator semantic spot checks

The candidate contains substantive changes corresponding to the moderator direction:

- P7 is now `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1`, not historical fixed-hash B1.
- Historical B1 `c6e5d058...` remains described as historical/superseded rather than deleted.
- `OD_1_B_ONLY` is design-fixed and the candidate states that no runtime A/B selector remains.
- §12.2 provides a closed canonical-role map below the generation-scoped root.
- Tier-1 row 5 requires a test-only per-invocation non-content sentinel measurement oracle to distinguish direct measurement-result flow from content recomputation.
- P19 arm (d) now gives definitions for `commit_id` and `strict_ancestry`.

These are only spot checks. Independent lanes must attempt to falsify them.

## 4. High-risk review questions

The independent review must not merely check that the new words exist.

It must test at least:

1. whether the test-only sentinel seam really proves production measurement-result origin rather than creating another substitutable seam;
2. whether expected entitlement policy is genuinely independent of S2/S8/bundle/producer truth;
3. whether the closed canonical-role map is complete, privacy-safe and compatible with the unchanged renderer;
4. whether selecting `OD_1_B_ONLY` and superseding historical B1 is actually permitted by the recorded owner-delegated successor authority;
5. whether the candidate's claim `C2_AMENDMENT_REQUIRED=NO` is true under C² rev-6 §28's “byte-identical rendered entitlement policy” wording;
6. whether P19 arm (d)'s `commit_id=base_controller_commit` creates any authority bootstrap/circularity problem because the current controller has not yet integrated the new successor ruling;
7. whether graph/count/predicate/code/Tier-1 closure remains mechanically correct after the large Revision-10 diff.

## 5. Independent review portfolio

Use four read-only lanes on exactly the same proposed review subject.

### RR10-1 — Authority / C² / supersession
Owner-delegated scope, OD-1(b)-only authority, historical B1 supersession, higher-authority C² compatibility, authority bootstrap/circularity, non-authorization boundaries.

### RR10-2 — Measurement-origin continuity
RR9-2-F01 closure, production measure-and-handoff boundary, test-only sentinel oracle, replay/recompute/forgery bypasses, P3a/P3b/P4 preservation.

### RR10-3 — Policy closure / canonical roles / privacy
Verifier-derived expected policy independence, exact key/value closure, canonical-role completeness, dependency-list semantics, P7/P8/P10/P25 interactions, historical B1 non-resurrection.

### RR10-4 — Mechanical / graph / reference-retention closure
Fresh counts, edges/non-edges, predicate/code bijection, Tier-1 coverage, P19/P20 counts, arm-(d) mechanics, stale refs, placeholders, changed-region regression.

All lanes:
- review `47f4456ef813c081f26297237a0801358b5da7fe` only;
- require spec blob `da2ee29b7162bf6f4c9bd9ca9eac841374a3c6cb`;
- write only their own review memo;
- do not edit candidate/rulings/plan/code;
- do not implement, build/sign, run Generation B, run live Stage B, call providers/models or touch protected media.

The moderator will reconcile all returns before any specification approval or implementation-plan revision.
