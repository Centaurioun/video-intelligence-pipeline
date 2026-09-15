# Gate-3 Selected-Candidate — Gen-2 Static Re-Certification 2 — Final A/B/C Union Adjudication

**Status:** `STATIC_RE_CERTIFICATION_BLOCKED_AFTER_GEN2 — ROOT EPOCH 1 STOPPED`
**Certified SHA:** `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932`
**Epoch:** Root Epoch 1, remediation generation 2 (fresh DeepSeek Harness instance)
**Maturity:** `M1_CONTRACTED` (unchanged; ceiling `M3_SYNTHETIC_READY`)

> **Non-claim.** Static adjudication only. `RT-01`–`RT-04` were **NOT** executed. Not runtime
> certification, not a Gate promotion, not production/real-media authority.
> **No remediation generation 3 was begun. No blocker was patched.**

This supersedes §2 of `SELECTED_CANDIDATE_STATIC_RECERTIFICATION_2_OUTCOME.md` by extending it to the
complete three-lane union. Nothing is withdrawn; the earlier artifact remains the record of the
decision point at which B's blockers were confirmed.

## 1. Three sealed lanes, all confirmed at the exact certified SHA

| Lane | Branch | Lane tip | Non-doc/test/schema/script diff vs `a4fb19f4…` | Verdict |
| --- | --- | --- | --- | --- |
| A authority/spec | `gen2cert/A-authority-spec` | `56a3fa8` | **0** | `ACCEPTABLE` (291 probes, 291 PASS / 0 FAIL) |
| B adversarial false-green | `gen2cert/B-adversarial-falsegreen` | `1068c89` | **0** | `BLOCKERS` (62 attacks: 11 EXPLOIT / 51 REJECTED) |
| C integration/completeness | `gen2cert/C-integration-completeness` | `5fe8cd2` | **0** | `ACCEPTABLE` (7 probes; inventory fully reconciled) |

All three started from exactly `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932`, none read another lane or
any prior certifier memo before handoff, and each lane's tip is documentation-only — so all three
certified the same production bytes. Independently confirmed by the root:
`git diff --name-only a4fb19f4 <tip> -- src tests schemas scripts` is empty for all three.

## 2. Union disposition — majority does not decide

A and C returned `ACCEPTABLE`; B returned `BLOCKERS`. The union is resolved by **evidence, not
vote**. The root independently reproduced each of B's three blockers at the certified SHA; two
return `ACCEPTABLE` on the positive path and one attacks the seams, and a substantiated blocker is
not cured by the other lanes' agreement.

**Certification FAILS. The union is BLOCKED.**

### Load-bearing BLOCKERs (root-confirmed)

| ID | Finding | Root evidence | Authority defeated |
| --- | --- | --- | --- |
| **GEN2-BLK-1** | A fabricated 9-scalar-field `MATCHED` support with no byte authority, no C2 entry and no mapping is admitted for a technical PASS. | Root-executed: `may_consume_for_pass → True`; `QCReport(technical).status → PASS`. | FR-14 ("every deterministic support item consumed for technical PASS is independently admissibly verified"); FR-06; "BLOCKER-4 CLOSED" |
| **GEN2-BLK-2** | T8 DTS evidence is enforced only for the `source_frame` domain, so a `source_pts` entry over bytes measuring `has_b_frames=1, pts_equals_dts=False` binds with no DTS evidence. | Root code-confirmed, dispositive: `_dts_evidence_ok` has exactly one call site (`refinement.py:246`) inside `if domain == "source_frame"`, and the `dts_ticks`-presence requirement in `_byte_authority_covers` is gated on `source_frame` (`:327-329`). | Frozen invariant **T8** ("DTS evidence with B-frames or PTS != DTS") — unconditional, not domain-restricted; FR-02; "BLOCKER-2 CLOSED" |
| **GEN2-BLK-3** | A six-scalar bare caller `dict` (no `artifact_type`/`digest`/`parents`/`retention`/`availability`/`producer_attempt_id`) licenses a cross-space FR-12 `DUPLICATE`. | Root-executed: `determine_relations([...],[bare]) → RELATIONS_RECORDED, ['DUPLICATE']`. | FR-12 ("validated mapping"); contract §6 FR-04→FR-12 ordering; "BLOCKER-9 CLOSED" |

**Shared root cause (important for the owner).** All three are the *same* class of defect: a
**provenance-free caller-authored record** is admitted because the repair validated the record's
*shape and internal consistency* but not that it is **artifact-borne**. GEN2-BLK-3 is precisely the
defect the root found and had repaired in `render_adapter.py` during this generation (fabricated
minimal records admitted as A.7 placements) — the same hardening was not applied to the relations and
QC seams. A future epoch should fix the class, not the three instances.

### MAJOR findings (not independently load-bearing, recorded for the owner)

| ID | Lane | Finding | Root/authority status |
| --- | --- | --- | --- |
| MAJOR-A1 | A | The shipped receipt CLI can never be claimable against the shipped runner's manifest: `scripts/make-gate3-receipt.py` hardcodes `expected_verifier_attempt_id='receipt-attempt'` while `runmanifest.build_run_manifest` generates a unique `attempt_id` which the runner persists. | **Root-confirmed by code fact.** Fail-closed (`RUN_MANIFEST_ATTEMPT_ID_NOT_BOUND_TO_EXPECTED_VERIFIER_ATTEMPT`), never authority-widening; the library-level honest chain IS claimable. It is a real end-to-end integration defect on the FR-07 seam and it means the authoritative runner's own manifest cannot be consumed by the shipped entry point. |
| MAJOR-A2 | A + C | The admitted residual: a wholly fabricated but internally consistent run manifest is claimable (reproduced with `47/47`, and via the shipped CLI). | **Root-confirmed.** Correctly characterised by the freeze as NOT closed. Bounded by `maturity_claimed = M1_CONTRACTED`, the explicit-owner-promotion requirement, and the receipt's own `provenance_scope` declaration; closure requires a runner-persisted per-module execution record, and `scripts/run-gate3-suite.sh` is root-reserved (ledger D5). |
| F-C1 | C | `last_frame_extent` is **inert** in the authoritative predicate `_tail_evidence_ok`. | **Root-confirmed:** dropping the key → still binding; setting it to a contradictory `12` on a `DERIVED_NOT_OBSERVED` tail → still binding. Control: dropping `extent_state` → NOT binding. Honest tail value is `None` so absence equals honest emission, and no production consumer reads the field — hence MINOR/non-load-bearing, but the freeze's claim that "dropping the three fields breaks binding eligibility" holds only for `extent_state` and `tail_measurement_ref`. |
| MINOR-1 / MINOR-3 | A + C + freeze | Reordered `pts_ticks` are decode-order; `gate3_does_not_import_other_gates` is AST-shallow. | Both re-confirmed as real, fail-safe, and non-load-bearing by two independent lanes. Left marked `expectedFailure`, not patched. |
| Minor doc | C | The freeze artifact's §5 recorded 183 changed paths; the observed value is 184. | Documentation-only; scope check PASS either way. |

### FR board — union result

Cert A reported all 15 FRs `MET` on the positive path; cert C found no integration blocker. The
union board is nevertheless:

* **`NOT_MET`: FR-02** (T8 not enforced for `source_pts`), **FR-12** (provenance-free mapping
  licenses a Match), **FR-14** (fabricated `MATCHED` support reaches a technical PASS).
* **MET**: FR-01, FR-03, FR-04, FR-05, FR-06, FR-08, FR-09, FR-10, FR-11, FR-13, FR-15 (each with
  root and/or two-lane evidence; FR-07 carries MAJOR-A1/MAJOR-A2 caveats below).
* **`FR-07`**: **`NOT_MET`**. Its named acceptance clause "fake pass count" is only partially
  enforced (MAJOR-A2 residual), and the shipped entry point cannot consume the authoritative
  runner's own manifest (MAJOR-A1).
* **Final static closure count: `FR-01`–`FR-15 = 11/15 MET`**, with 3 FRs carrying a root-confirmed
  load-bearing blocker and FR-07 carrying two MAJOR caveats.

## 3. What generation 2 did achieve (preserved, not withdrawn)

Closed outright with permanent regressions and independent verification: **BLOCKER-1, BLOCKER-3,
BLOCKER-6, BLOCKER-7, BLOCKER-8, and MAJOR-A/B/C/D**. Closed for the reachable exploited paths:
**BLOCKER-4** (the `MATCHED` form remained open → GEN2-BLK-1), **BLOCKER-5** (the fabricated-
consistent-manifest residual remained open → MAJOR-A2), **BLOCKER-9** (every mapping carrying
provenance; defeated only by the provenance-free form → GEN2-BLK-3).

Verification at the certified SHA: suite `Ran 667 tests … OK (expected failures=2)`; authoritative
runner exit 0 with `73/73 modules, failures []`; `verify-gate3: PASS` (`AGREE`, independent);
static checks `OVERALL: PASS` (184 paths, blob MATCH); inventory reconciled exactly by an independent
lane (73 modules = source = certified set; 667 `def test_` = 667 enumerated = 667 executed; 1
artifact-conditional skip; 2 documented `expectedFailure`). Canonical contract blob unchanged;
`main`/`origin/main` untouched; no runtime evidence anywhere in Git history; Candidate-B namespace
absent; all 184 changed paths inside authorization §2.

## 4. Terminal disposition

* `STATIC_CERTIFICATION` is **FAILED/BLOCKED** for `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932`.
* Execution contract §10 is **not** satisfied, so the conditional runtime authorization is **not**
  triggered and `RT-01`–`RT-04` remain unauthorized and unexecuted.
* **Remediation generation 3 was NOT begun and NO blocker was patched.** Authority was not
  reinterpreted to force a pass.
* Returned for owner/controller architectural adjudication. Recommended scope for any future
  authorized epoch, in dependency order: **(1)** require **artifact-borne provenance** for QC support
  and for relation mappings — fixing the shared root cause rather than the three instances, without
  over-rejecting the frozen byte-bound `MATCHED` positive control; **(2)** enforce **T8 DTS evidence
  for both binding domains**; **(3)** reconcile the shipped receipt CLI's verifier-attempt identity
  with the runner's persisted run attempt (MAJOR-A1); **(4)** decide whether the authoritative runner
  should persist a per-module execution record — the only way to close the BLOCKER-5 residual;
  **(5)** decide the `B55` principal-authority conflict (a struct-literal
  `EditorialDecision(principal_kind="human")` yields `plan.export_eligible=True`, which frozen tests
  mandate while contract §2/FR-11 reads against it) — an authority conflict, not a generation-2
  defect.

## 5. Durable artifacts

* Certifier A: `.../gen2-certification-2/lane-A/**` (memo + 5 probe scripts; tip `56a3fa8`).
* Certifier B: `.../gen2-certification-2/lane-B/**` (memo, harness, preregistration, 62 raw attack
  records, control snapshots; tip `1068c89`).
* Certifier C: `.../gen2-certification-2/lane-C/**` (memo, pre-freeze independent conclusions, 7
  probes; tip `5fe8cd2`).
* Gen-2 freeze and remediation matrix: `docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN2_FREEZE.md`.
* Decision-point artifact: `docs/gates/gate3/SELECTED_CANDIDATE_STATIC_RECERTIFICATION_2_OUTCOME.md`.
* Ledger: `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/ledger.md`.
* Historical and unrewritten: gen-1 freeze, `certification-round-1/**`,
  `static-recertification-1/**`, `SELECTED_CANDIDATE_STATIC_RECERTIFICATION_1_OUTCOME.md`.
