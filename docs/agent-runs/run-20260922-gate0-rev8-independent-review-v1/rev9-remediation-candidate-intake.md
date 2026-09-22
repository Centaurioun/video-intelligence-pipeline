# Gate-0 Revision-9 Remediation Candidate — Moderator Intake and Targeted Re-review Portfolio

Date: 2026-09-22

## 1. Candidate intake

The fresh moderator independently verified the author terminal handoff against GitHub.

Failed frozen predecessor:
- review subject: `e70b46aa3607d8719f06eecb0828f53b066ace0d`
- spec blob: `db7436be7e538fb2d1dc401db900109567c45cd7`

Proposed remediation review subject:
- commit: `44efd6276193590f21ad17620ed8e33111ee579a`
- spec blob: `b241a73a80a51ab2bc477dae0730e62beaf8c65f`
- revision identity: `REVISION 9 — REVISION-8 REVIEW REMEDIATION SUCCESSOR`
- successor ruling:
  `docs/gates/gate0/rulings/2026-09-22-rev8-review-convergence-design-ruling.md`
- successor ruling blob:
  `9570052f5b3af5a180f13bbdcd1dc246566e2c1d`
- author verification memo blob:
  `3f05b3e586baddd5d6810222a4bd566e193999cc`

Later freeze-record commit:
- `d350f984abcdbb3c63e2d8175bf00b4612430586`
- freeze-record blob:
  `ff8ab8b47aeda0c62d632f4d67229030a0092a90`

The freeze-record commit is one commit after the proposed review subject and adds only the freeze record. It is not the review subject.

The remediation branch head currently resolves exactly to the freeze-record commit.

## 2. Ancestry / changed-surface verification

The proposed review subject is exactly five commits ahead of the failed frozen Revision-8 subject with merge base equal to the failed subject.

Changed paths through the proposed review subject are limited to:

- the recovery Evidence-DAG specification;
- the new convergence successor ruling;
- remediation-run architecture reconciliation;
- remediation-run closure map;
- remediation-run Six-Cycle verification;
- remediation-run author-final-verification memo.

No implementation/code path is changed in that comparison.

The frozen recovery implementation plan still resolves to blob:
`827ad4e19f56812562dc93376a36f33204800a8d`.

The historical B+D1 ruling still resolves to:
`82f035fbe45f4af99a72174b7af7bdb54609789e`.

Certified Revision-7 remains:
`9c9d1f7e63b7015cf628aadfd493210a430c02f7`
/
`c2011ad8874a24d8d3459e20cf6d89d53472ccc1`.

Canonical main remains:
`12e3b199591511f46c9e885008ad69237f462fb7`.

Gate-0 controller remains:
`246bc4abadbc74a7ff0690cd45b7b606c5354bbc`.

## 3. Moderator spot checks — not certification

The moderator verified that the proposed candidate contains substantive normative changes rather than closure labels alone:

- CR-01: a verifier-private, opaque, single-use `N4A_TO_N4B_SAME_INVOCATION_CONTINUITY` control-flow handle is specified; N4b has no alternate scalar-input API; Tier-1 row 5 includes recomputation/replay/injection/alternate-source attacks.
- CR-05 / AD-R8-01: P6 now makes the transient verifier-owned sealed signed application the N5 operational `codesign` subject; B is explicitly not that operational subject; later S8/B1 audit uses retained S8 in S13.
- CR-06 / AD-R8-02: `VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1` freezes one canonical root contract at `/private/tmp/vip-gate0/<generation_identity>/root`; S1 paths must be descendants and concrete personal-home leakage fails closed before tracked evidence commit.
- CR-07 / AD-R8-03: P19 arm (d) now resolves exact authority-record bytes and P17 digest; P20 assigns them ordinary Mode A; the old design-record exemption is removed.
- CR-03: S3 now includes `target_safety_validation_ref`; the prior false P3a/P3b claim for `argv` is replaced by N2 + P18a/P18b anchoring.
- CR-04: V-20 now freezes `UNFILLED_WORK_MARKER_TOKENS = {TODO, TBD, FIXME, XXX}`.

These observations are only intake evidence. They do not close the findings and do not constitute independent certification.

The author also reports a dependency-edge count change from 29 to 28 after removing the prior `S8 ⟸ S9 / DERIVES_FROM` edge under the new two-surface N5/S8 model. Independent re-review must derive and adjudicate this change rather than inherit the author's count.

## 4. Targeted re-review portfolio

Use three independent read-only reviewer lanes on the exact same proposed review subject.

### RR9-1 — Authority / successor-ruling / mechanical closure
Focus: the new ruling, owner-delegated provenance, bounded supersession, predecessor preservation, separation from plan/runtime/implementation; plus CR-02/CR-03/CR-04 mechanical closure, stale section references, S3 schema/consumer closure, V-20 deterministic token set, and fresh static counts/cross-references.

### RR9-2 — N4a→N4b continuity and N5/S8 evidence semantics
Focus: CR-01 + CR-05, same-invocation continuity, two-surface N5 model, P3a/P3b/P4 preservation, P6/P7/P8, Tier-1 rows 2/4/5/6/7/21, and the removal of the prior S8←S9 dependency. Independently derive graph consequences rather than inheriting the author's 28-edge count.

### RR9-3 — Privacy / canonical path / retention
Focus: CR-06 + CR-07, canonical-root privacy and exact-S1 semantics, P19/P20 four-class/two-mode closure, authority-record Mode A, no disguised exemption, complete-app retention prohibition, and adversarial path/retention bypasses.

All three lanes:
- start from `44efd6276193590f21ad17620ed8e33111ee579a`;
- review spec blob `b241a73a80a51ab2bc477dae0730e62beaf8c65f`;
- write only their own memo;
- perform no implementation/build/sign/Generation-B/live-Stage-B/provider/protected-media activity;
- may not edit the candidate;
- may not self-remediate findings.

The moderator will reconcile all three returns before any owner approval or plan revision.
