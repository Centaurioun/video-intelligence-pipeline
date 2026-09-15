# Gate-3 Selected-Candidate — Gen-2 Static Re-Certification 2 — Root Adjudication

**Status:** `STATIC_RE_CERTIFICATION_BLOCKED_AFTER_GEN2 — ROOT EPOCH 1 STOPPED`
**Certified SHA:** `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932`
**Epoch:** Root Epoch 1, remediation generation 2 (fresh DeepSeek Harness instance)
**Maturity:** `M1_CONTRACTED` (unchanged; ceiling `M3_SYNTHETIC_READY`)

> **Non-claim.** Static adjudication only. `RT-01`–`RT-04` were **NOT** executed. Not runtime
> certification, not a Gate promotion, not production/real-media authority.
> **No remediation generation 3 was begun. No blocker below was patched.**

## 1. Decision

Remediation generation 2 is the **final** automatically authorized normal remediation generation.
Certifier B returned `BLOCKERS` with three load-bearing findings. The root **independently
reproduced** them at the exact certified SHA. Per the bounded-convergence rule, certification is
**BLOCKED** and Root Epoch 1 **stops** for owner/controller architectural adjudication.

This is not a vote: the blockers are dispositive on their own. Certifiers A and C had not yet
handed off when B's blockers were root-confirmed; their results cannot cure a substantiated
load-bearing blocker in any case, and are preserved below as they land.

## 2. Root-confirmed load-bearing blockers (evidence produced by the root, not accepted from B)

### GEN2-BLK-1 — fabricated `MATCHED` support reaches a technical-QC PASS (FR-14 / FR-06)
B's `B16`. **Root-reproduced, verbatim:**
```
B16 may_consume_for_pass: True
B16 QC status: PASS
```
A 9-scalar-field caller-authored record —
`{"refinement_id", "evidence_class":"MATCHED", "method_kind":"deterministic",
"replay_availability":"replayable", "source_content_digest", "stream_index", "start", "end",
"time_domain"}` — with **no byte authority, no C2 entry, no mapping and no provenance, is admitted
by `evidence.may_consume_for_pass` and drives `QCReport(technical).status == "PASS"`.

Gen-2 added a `may_consume_for_binding` requirement for `MEASURED` support only
(`evidence.py::may_consume_for_pass`), because applying it to `MATCHED` broke the frozen positive
control `tests/gate3/test_fr14_technical_qc_coverage.py:277`. That control *relabels a genuinely
byte-bound record* as `MATCHED`, so it cannot distinguish "MATCHED support that is byte-bound" from
"a fabricated MATCHED record". The equivalence requirement is therefore still satisfiable by a
caller-provided table — the exact class of defect BLOCKER-4 existed to close. FR-14 requires every
deterministic support item consumed for a technical PASS to be independently admissibly verified.

### GEN2-BLK-2 — T8 DTS evidence is not enforced for `source_pts` (frozen invariant T8 / FR-02)
B's `B14`. **Root-confirmed structurally from the code**, which is dispositive without a fixture:
`_dts_evidence_ok` is invoked from exactly one place, `refinement.py:246`, inside the
`if domain == "source_frame":` block; and in `_byte_authority_covers` the requirement that
`dts_ticks` be *present* is gated on `record.get("time_domain") == "source_frame"` (`:327-329`).
Consequently a `source_pts` binding entry over bytes that really measure `has_b_frames=1,
pts_equals_dts=False` is never required to carry DTS evidence, so deleting `dts_ticks` leaves
`is_binding_eligible` true and the record consumable for a technical PASS.

Frozen invariant T8 is unconditional — "DTS evidence with B-frames or PTS != DTS" — and is not
restricted to the `source_frame` domain. BLOCKER-2's repair re-derived *whether* evidence is
required but applied the requirement only to one of the two binding domains.

### GEN2-BLK-3 — a bare caller dict licenses a cross-space `DUPLICATE` (FR-12; contract §6 FR-04→FR-12)
B's `B38`/`B41`/`B42`. **Root-reproduced, verbatim:**
```
B38 determination: RELATIONS_RECORDED relations: ['DUPLICATE']
```
from
```
a = {"assertion_id":"a","start":0,"end":10,"time_domain":"source_pts"}
b = {"assertion_id":"b","start":0,"end":10,"time_domain":"source_frame"}
bare = {"mapping_id":"bare","hop":"source_pts_to_frame","method":"identity","params":{},
        "validated_sample":[0,1,2],"residual":0,"reconstruction":False}
```
BLOCKER-9's repair asks only that the mapping's recomputed FR-04 status be `exact`/`quantized` and
that its declared domain pair connect the two records. It never requires the mapping to be an
**artifact** at all: no `artifact_type`, `digest`, `parents`, `retention`, `availability` or
`producer_attempt_id`. Six caller-authored scalars therefore manufacture relation authority. This is
the same defect class the root found and had repaired in `render_adapter.py` during this very
generation (fabricated minimal records admitted as A.7 placements) — the relations seam was not
hardened equivalently.

## 3. Other findings recorded (not independently root-verified before the stop)

B reported, and the root did not re-verify before stopping: `B44`/`B45` unhandled `KeyError`/
`AttributeError` escaping `determine_relations`; `B53` the plan revision digest omits pinned
refinement content; `B60` the shipped CLI verifier self-check is cwd-relative (already known and
previously judged fail-closed); `B08` reordered `ctts` bytes cannot bind end-to-end, making part of
BLOCKER-2's path unreachable; `B55` a struct-literal `EditorialDecision(principal_kind="human")`
yields `plan.export_eligible=True`, which frozen tests mandate while contract §2/FR-11 reads against
it — escalated to the owner as an authority conflict, not a generation-2 defect.

The **admitted residual** is confirmed and remains correctly characterised as NOT closed: a wholly
fabricated but arithmetically consistent run manifest reaches `m3_would_be_claimable: true`,
including through the shipped `scripts/make-gate3-receipt.py` with a complete real digest inventory.
`receipt.py` alone cannot detect it because the authoritative runner persists no per-module
execution record and `scripts/run-gate3-suite.sh` is root-reserved (ledger D5).

## 4. What generation 2 did achieve (preserved, not withdrawn)

Generation 2 closed, with permanent regressions and independent verification: BLOCKER-1, BLOCKER-3,
BLOCKER-6, BLOCKER-7, BLOCKER-8 and MAJOR-A/B/C/D outright; BLOCKER-4 and BLOCKER-5 for the
reachable exploited paths (`MATCHED` remained open, see GEN2-BLK-1); BLOCKER-9 for every mapping
carrying provenance (`mapping.py`'s `BINDING_STATUSES` recomputation and domain connectivity are
genuine improvements, defeated only by the provenance-free form).

Verification at the frozen SHA: suite `Ran 667 tests … OK (expected failures=2)`; authoritative
runner exit 0 `73/73 modules, failures []`; `verify-gate3: PASS`; static checks
`OVERALL: PASS` (183 paths); canonical contract blob unchanged; `main`/`origin/main` untouched; no
runtime evidence anywhere in Git history; Candidate-B namespace absent.

## 5. Terminal disposition

* `STATIC_CERTIFICATION` remains **FAILED/BLOCKED** for `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932`.
* The execution-contract §10 static-certification gate is **not** satisfied, so the conditional
  runtime authorization is **not** triggered and `RT-01`–`RT-04` remain unauthorized and unexecuted.
* **Remediation generation 3 was NOT begun.** No blocker above was patched. Authority was not
  reinterpreted to force a pass.
* Returned for owner/controller architectural adjudication. Recommended scope for any future
  authorized epoch, in dependency order: (1) require byte-bound/artifact-borne provenance for
  `MATCHED` QC support without over-rejecting the frozen byte-bound `MATCHED` positive control;
  (2) enforce T8 DTS evidence for **both** binding domains; (3) require a genuine mapping artifact
  (not a bare dict) for relation authority; (4) decide the `B55` principal-authority conflict
  between frozen tests and contract §2; (5) decide whether the authoritative runner should persist a
  per-module execution record, which is the only way to close the admitted BLOCKER-5 residual.

## 6. Durable artifacts

Certifier B memo/harness/raw evidence:
`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2-certification-2/lane-B/**`
(lane tip `1068c8903ecc46b58af80d682685ec2a5e749072`, docs-only vs the certified SHA).
Certifier A and C memos land under `.../gen2-certification-2/lane-A/**` and `lane-C/**` and are
additive to this adjudication. Gen-2 freeze and remediation matrix:
`docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN2_FREEZE.md`.
Ledger: `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/ledger.md`.
