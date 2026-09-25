# Root M — OPEN problems and produced contract deltas

Root M is software closure only. Everything below is RECORDED, not silently fixed.
Load-bearing blocker for the declared M capability: **NONE** (see the classification column).

## PRODUCED_CONTRACT_DELTAS (shared/frozen surfaces M did not edit)

| id | severity | surface | delta |
|---|---|---|---|
| M-DELTA-01 | MEDIUM | `src/gate3/plan.py:94` | `EditPlanRevision.__post_init__` enforces only `1 <= decided_on_revision <= plan_revision`; there is no absolute equality predicate for a freshly supplied decision, so a revision-5 plan pinned to a revision-1 decision is accepted, is structurally valid, and digest-collides with the correct plan. `:163` also hashes only `decision_id`, not `decided_on_revision`. Root M closed this for its own `build_edit_plan` callers; the Gate-3 constructor remains open. Evidence: S2-1, S2-15, F1-A4 (falsification-verified). |
| M-DELTA-02 | MEDIUM | `src/vip_fvs/cli.py:235` (K-owned) | REAL `plan_revision > 1` is unreachable from the CLI: no `prior_revision` is passed and `real_plan.py` fails closed by design. Root M did not widen the CLI. Evidence: S5-F13. |
| M-DELTA-03 | LOW | `src/vip_fvs/real_plan.py` + `src/vip_fvs/editorial_plan.py` | Two revision-chain implementations coexist (protected REAL plan constructor; the synthetic editorial bridge). The bridge must never become a REAL authority; Root M did not relax the REAL refusal codes. Evidence: S5-F11. |
| M-DELTA-04 | **HIGH** | `src/gate3/receipt.py:101-117,296-300` | `verify_verifier_report` accepts a hand-written attestation whose `claimed_stream_index`/`measured_stream_index` contradict the NAMED BYTES: `container.verified_measurement_artifact` is never called, while `src/gate3/qc.py:5-21,127` performs the equivalent re-measurement for QC. Reproduction (falsification lane W8): an attestation claiming stream 0 over named bytes that measure stream 1, with `container-measurement.json` forced to stream 0, yields `m3_would_be_claimable == True`, `m3_blocked_by is None`, `evidence_errors == []`. **CLOSED IN THE BOUNDED CONTINUATION as M-R1** (owner/coordinator review `7ac57b73` promoted it to `CONFIRMED_LOAD_BEARING_ROOT_M_BLOCKER` and overruled Root-M's self-imposed read-only classification of this file). See the continuation section below. |
| M-DELTA-05 | MEDIUM | `src/gate3/schema_subset.py:26-51` | The stdlib schema validator ignores `$ref`, `anyOf`, `pattern`, `maxLength` and `exclusiveMinimum`. Consequences verified by the A1 audit and F1/B2: every `$ref` constraint in `schemas/vip_fvs/human_decision.json` (12), `real_preview_receipt.v1.json` (`lifecycle`/`verifier`/`technical_qc` are bare `$ref`s), `real_receipt.v1.json` (16 inlined digest `pattern`s) and `review_bundle.json` (47 `$ref`s, zero load sites) is a no-op. Root M made `human_decision.json` LOAD-BEARING (first runtime `validate` consumer in the repo) and confirmed its `$ref`-free `allOf`/`if`-`then` coupling IS enforced; the `$ref` capability itself belongs to the shared-validator owner. |
| M-DELTA-06 | MEDIUM | absent repository surfaces | M-owned code and `src/gate3/AGENTS.md` reference paths that do not exist: `scripts/run-gate3-suite.sh`, `scripts/verify-gate3.py`, `scripts/make-gate3-receipt.py`, `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`, `docs/gate3/evidence/receipt.json`, `schemas/gate3`, and several `tests/gate3/` module names cited in docstrings. `scripts/**` and `docs/**` are outside Root M's write authority. Eleven references total (A1-20). |
| M-DELTA-07 | MEDIUM | `src/gate3/receipt.py:40-95` | `endpoints_are_pts_members` is consumed as an unattributable self-declared boolean: an observation claiming `start=0/end=7` over named bytes whose measured PTS are `(0,40,80)` is accepted with `errors == []`. **CLOSED IN THE BOUNDED CONTINUATION as M-R2.** See the continuation section below. |
| M-DELTA-08 | LOW-MEDIUM | `src/gate3/plan.py:163` | `derived_from_refs` and `prior_revision` are not in the plan-digest preimage, so two plans differing only there share a digest. F1-A3. |
| M-DELTA-09 | LOW | `src/vip_fvs/real_source_probe.py` | Unowned in every root's task packet, yet it enforces source identity/digest and emits the frames payload Root G projects. Root M did not modify it (the W6b repair was designed to avoid needing to). Needs an explicit ownership decision. S5-F04. |
| M-DELTA-10 | LOW | `src/gate3/schema_subset.py` duplication of the evidence-class vocabulary | `gate3/qc.py:92` inlines the five canonical evidence classes rather than importing a single declaration, so the vocabulary has three independent declarations (`ingress.py:13`, `qc.py:92`, `pilot_report.py:11`). A1-13. |

## OPEN_PROBLEMS (M-ownable or M-adjacent, deliberately unfixed)

| id | severity | surface | problem | why not fixed |
|---|---|---|---|---|
| M-OPEN-01 | MEDIUM | `src/vip_fvs/real_preview_receipt.py:226-227,279-290` | With `plan_artifacts=None` — the DEFAULT of `RealPreviewReceipt.create` and `load_real_preview_receipt` — a forged lineage identity block is ACCEPTED; lifecycle file refs are never re-resolved. Evidence: F3-F01. | Making `plan_artifacts` mandatory would change the read-back contract of an audit artifact (reading a receipt should not require the artifacts), and the internal save→load round-trips plus the read-only CLI call shape would have to change. Needs an owner decision on the read-back contract. Non-load-bearing: the lineage identity is digest-bound and the cross-check IS available and tested when `plan_artifacts` is supplied. |
| M-OPEN-02 | MEDIUM | `src/vip_fvs/real_preview_receipt.py:126-128` | `preview.producer_attempt_id` is inside the record digest but is NOT cross-checked against any plan artifact — no plan artifact in this epoch carries an attempt identity, so a forged value is detectable but never refused. Evidence: F3-F02. | Requires a new identity contract between the plan and the receipt; no design basis in the current charter. |
| M-OPEN-03 | MEDIUM | `src/gate3/**` render writers | No allowed non-production OUTPUT-ROOT concept exists for Gate-3 render writers; `run_chain(out_dir=...)` is unconstrained (the operator supplies it). The `vip_fvs` preview path has one (`local_preview` authorized output root + `real_preview_receipt` `authorized_output_root`). Evidence: S3-05, W4-R5, F2-F6. | Introducing a mandatory output-root parameter would add a new public contract across the Gate-3 render surface without a design basis. The destructive-source risk is closed by the alias guard (W1/W4/W12); this is a placement-containment residual. Deferred to N/O. |
| M-OPEN-04 | LOW-MEDIUM | `src/gate3/schema_subset.py` validator gap | See M-DELTA-05 — the declarative half of three schemas is decorative. | Shared-validator owner. |
| M-OPEN-05 | LOW | `src/vip_fvs/real_preview_receipt.py` NOT_OBSERVED entries | The receipt writes the literal strings `VISUALLY_OBSERVED` / `AUDIO_OBSERVED` as VALUES of its `NOT_OBSERVED` list, creating a machine-readable token collision with the canonical evidence classes for any token scanner. No evidence-class upgrade occurs (the classes are never admitted as classes). Evidence: A1-15. | Renaming the strings changes a persisted record shape that falsification lane F3 has already locked; the integration risk exceeded the (low) severity inside this closure. The canonical taxonomy is NOT violated. |
| M-OPEN-06 | LOW | `tests/vip_fvs/adversarial/test_preview_qc_verifier_binding.py` / `src/vip_fvs/real_preview_verifier.py:215` | The `strict_artifact_digests` parameter is dead (present, never read). Two independent lanes proved it from bytecode. | Removing it requires an atomic edit of the READ-ONLY `src/vip_fvs/cli.py:63` call site. Interface hygiene only; not a fail-open. |
| M-OPEN-07 | LOW | `src/vip_fvs/real_preview_verifier.py:285-291` | `SOURCE_DIGEST_MISMATCH` is unreachable on the sealed path (the measured-bytes check fires first), and an omitted `evidence.media_timescale` still skips that particular cross-check. `stream_index` omission IS guarded. Evidence: F3-F03, F3-F05. | Not load-bearing: the sealed refinement plus the independent probe still bind the timebase and stream. Dead-code/uniformity hygiene. |
| M-OPEN-08 | LOW | `src/vip_fvs/editorial_plan.py:201-202`, `render_adapter.py:257-260`, `real_preview_qc.py:53`, `real_preview_verifier.py:364`, `refinement_adapter.py:174` | Nine exported aliases have no in-repo caller. | Deliberate public-surface stability; the A1 audit's false comment about coordinator usage was corrected by W10. |
| M-OPEN-09 | INFO | `src/gate3/functional_prototype.py` (pre-existing) | `select_intervals` refuses the index pair `(0, len(ticks))` although intervals are half-open; `src/gate3/fixturegen.py:115` remains an unchecked truncating writer outside the M render-adapter/harness write set. Evidence: W4-R3, W4-R4. | Pre-existing, non-load-bearing, and outside the two files Root M restricted itself to inside `src/gate3/**`. |
| M-OPEN-11 | MEDIUM | `src/vip_fvs/coordinator.py:171,177` + `src/vip_fvs/cli.py:126,235` (both K-owned / READ-ONLY to M) | There is NO end-to-end revision-RESUME path: the coordinator hard-codes `plan_revision=1` twice, and `--plan-revision` on the CLI is a fail-closed dead end because no `prior_revision` is threaded. The revision/versioned edit-plan SEMANTICS are now complete and adversarially locked on the M-writable bridge (`build_edit_plan` supports revision N with predecessor lineage, authoritatively verified by 40 falsification locks), but no in-repo caller walks revision 2. | The revision walk would require edits to K-owned `coordinator.py`/`cli.py`. Root M did not widen its surface. Design §9.3 makes resumability conditional ("where part of the existing architecture"), so this is recorded rather than load-bearing. |
| M-OPEN-10 | INFO | `src/gate3/functional_prototype.py:201-203,604-605` | The ffmpeg trim instruction is built from 9-decimal `float(Fraction)` seconds rather than integer `start_pts`/`end_pts`, and the summary emits a presentation-only float `duration_seconds` next to the exact integer `ticks`. Conformance verification PROVED no mismatch on every chain case (error ≤ 5e-10 s at timescale 15360) and the output is now independently re-measured, so no exact boundary is derived from seconds × nominal FPS anywhere. | Converting the filter graph to integer PTS touches an ffmpeg mechanism adjacent to the frozen chain; with the F-2 conformance binding in place (W4/W12) the residual is a representation choice, not an unverified assumption. |

## DEFERRED_EMPIRICAL_WORK (outside this software closure by charter)

- Real (non-generated) media execution and any protected/archive media processing: NOT_AUTHORIZED / NOT_OBSERVED.
- Visual and audio editorial quality observation: NOT_OBSERVED. No M artifact claims `VISUALLY_OBSERVED` or `AUDIO_OBSERVED`.
- Production render, export authorization, and Gate-3 promotion: NONE.
- Real human editorial authority: still unreachable by construction (`gate3/editorial.py` returns `principal_authority_evidence = None`), so `export_eligible` is False on every surface M touched.

---

# Continuation — bounded receipt remediation (M-R1 / M-R2)

Owner continuation authority: prompt blob `796e8f8690ca09168106fd7951ce4bc8d6d785d0`;
owner/coordinator adjudication blob `7ac57b739fd8f9ed8f433da95090b9668d7b4feb`; authorized start
`ab113cb9b70e97147a2689df786ecea3094c1522`. Full record: `CONTINUATION.md` and
`continuation/{R1_mr1_reproduction,R2_mr2_reproduction,GM_root_g_regression_surface}.json`.

The adjudication overruled Root-M's self-imposed read-only classification of `src/gate3/receipt.py`
(prior adjudication A5) and promoted M-DELTA-04 and M-DELTA-07 to
`CONFIRMED_LOAD_BEARING_ROOT_M_BLOCKER`. Both are now CLOSED:

```
M-R1 RECEIPT_NAMED_BYTE_STREAM_BINDING        = CLOSED (PASS)
M-R2 RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION = CLOSED (PASS)
```

## New residual open problems from this continuation (routed to N/O, none load-bearing)

| id | severity | surface | problem | disposition |
|---|---|---|---|---|
| M-OPEN-12 | MEDIUM | `src/gate3/receipt.py` attestation consumption; `src/gate3/authority.py:240-241,262-274` | The attestation's `evidence_digest` is NEVER recomputed on the receipt path. `authority.evidence_digest(RECORD_KIND_ATTESTATION, …)` is produced only by `verify.py:135`, and `assert_evidence_digest` is only ever called with `RECORD_KIND_REFINEMENT`. Reproduced by R1/R2/G-M: an attestation carrying a forged `'0'*64` digest, or with the key deleted entirely, is still ACCEPTED (`accepted=True, errors=[]`); a post-persist observation tamper is undetected by the digest. | Deliberately NOT fixed: it is a third defect outside the two the continuation authorises, the adjudication forbids a broad Gate-3 refactor, and the post-persist endpoint-tampering vector it enables is already defeated by the M-R2 rederivation (adjudication GM-Q5). Promoting it would be a persisted-contract change requiring explicit owner authorisation. |
| M-OPEN-13 | LOW | `src/gate3/verify.py:55-61` | `_re_derive`'s own `endpoints_are_pts_members` summary boolean is DOMAIN-BLIND: it compares `source_frame` 0-based retained ORDINALS against tick-valued `pts_ticks`. Measured by R2: honest `source_frame` records are QC-side `is_binding_eligible=True` yet yield attestation `agreement=DISAGREE`. | Not load-bearing: no in-repo caller feeds a `source_frame` subject to `run_verification`. The receipt now refuses non-`source_pts` domains under its own named axis rather than silently comparing ordinals to ticks. |
| M-OPEN-14 | LOW | `src/gate3/receipt.py:24` `measurement_record` | The persisted measurement record drops every byte-source naming field (`source_path`/`container_path`/`files_hashing_to_declared_digest`), so `container.verified_measurement_artifact(record, require_resolved_bytes=True)` refuses the HONEST persisted record with `MEASUREMENT_ARTIFACT_DECLARED_BYTES_NOT_RESOLVED`. Consequence: `verified_measurement_artifact` cannot be the receipt's stream-identity authority; the continuation uses `container.parse_iso_bmff_timing` on `att["named_inputs"][0]` instead (the same primitive `gate3.qc._named_bytes_stream_index` already uses). | Recorded, not fixed: it would change the persisted measurement-record contract. G-M additionally proved `verified_measurement_artifact` is NOT sound for stream identity even with byte resolution, because it re-measures with `selected_stream_index=<declared>` (`container.py:258`) and therefore trusts the declared stream. |

## Continuation — post-fix falsification adjudications

Fresh falsification (lane F-M, `lanes/FM.json`) and honest-path preservation (lane H-M,
`lanes/HM.json`) ran against the fixed state. Result:

```
FRESH_FALSIFICATION_RESULT = M-R1 and M-R2 hold against every attack attempted; 0 fail-open survived.
                             H-M: 0 false refusals (nothing honest is refused or made non-claimable).
```

- **FM-F1 (MEDIUM, persisted-input reachable) — FIXED in lane W-M3.** `_measure_named_bytes` caught
  only `(OSError, ValueError)`, while `container.parse_iso_bmff_timing` also raises `struct.error`
  (container.py:92, truncated `stts`) and `IndexError` (container.py:104, truncated `ctts`), so a
  byte-consistent malformed container made `verify_verifier_report`/`build_receipt` RAISE instead of
  refusing. Parent-adjudicated as in scope because the fix itself introduced the raise on the M-R1
  measurement path and the frozen contract requires "fails closed by APPENDING errors — never
  raising". Now any parser fault normalizes to a refusal.
- **FM-F2 / FM-F3 (LOW, in-process only) — FIXED in W-M3.** `_exact_int` is now `type(value) is int`
  and the M-R2 domain check is `type(domain) is str` — an `int`/`str` SUBCLASS with a lying
  `__eq__`/`__ne__` can no longer bypass membership or the domain admission.
- **FM-F4 (INFO) — FIXED in W-M3.** The named bytes are now parsed exactly once on every path
  (the fail-closed reason is threaded from the single measurement instead of re-parsing).
- **WM3-N1 (parent adjudication, ACCEPTED ASYMMETRY).** Literal "append the exception type name for
  ANY exception" would have required amending four independent F-M locks that assert the exact bare
  reason string `NAMED_BYTES_UNMEASURABLE` on the `ValueError`/`OSError` paths. The established axis
  string is preserved for those two classes and the type name is appended for every newly covered
  fault class (`struct.error`, `IndexError`, …). Both forms are refusals with a diagnosable reason;
  the requirement that matters ("never raise, refuse closed") is met. Uniform suffixing is a
  cosmetic change that would require rewriting falsification locks and was not worth it.
- **M-OPEN-15 (LOW, NEW, routed to N/O).** The same narrow-catch defect class exists in
  `src/gate3/discriminating.py` / `verify_discriminating_report`: the control container is parsed
  with only `(OSError, ValueError)` caught, so a malformed CONTROL container raises before
  `build_receipt` can return a blocked receipt. Reported by W-M3 as WM3-N2. Deliberately NOT fixed:
  it is a pre-existing surface outside M-R1/M-R2, outside the continuation's minimum-necessary path
  list, and it neither creates a fail-open nor blocks either closure. It is the same small,
  well-scoped hardening if the owner wants uniform parser-fault behaviour.

---

# Third continuation — attestation evidence identity + observed-evidence-ref binding

Owner continuation authority: prompt blob `4d03be8ca050d0d3193c728f842da73057bf1a6e`; owner/coordinator
adjudication blob `1880a6f4d8fba5fa137a41a809da55167e8816be`; authorized start
`be2fdf1e9a4d293765578db5980d7a075a2ff4a6`. Full record: `CONTINUATION3.md` and
`continuation3/{RA_m3r1_reproduction,RB_m3r2_reproduction}.json`.

M-OPEN-12 is CLOSED (M3-R1). The observed-evidence-ref mismatch is CLOSED (M3-R2).

```
M3_R1_ATTESTATION_EVIDENCE_DIGEST = PASS
M3_R2_OBSERVED_EVIDENCE_REF       = PASS
M_R1_RECEIPT_NAMED_BYTE_STREAM_BINDING = PASS (unchanged, accepted)
M_R2_RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION = PASS (unchanged, accepted)
```

## Parent adjudications recorded in this continuation

- **W-B's single test rewrite ACCEPTED.** `tests/gate3/test_gate3_qc_receipt_negative_controls.py::test_qc_two_subjects_sharing_one_evidence_identity_are_blocked`
  hand-mutated an attestation without recomputing its `evidence_digest`, so under M3-R1 the
  differential would have been decided by a stale declared digest instead of the per-evidence
  coverage the test exists to measure. W-B re-sealed the record (7 lines) and preserved EVERY
  assertion, including the two individual PASS positive controls and the ADJ-1 BLOCKED lock. That is
  a strengthening, and `tests/gate3/**` receipt/QC-focused tests are inside the continuation's write
  authority.
- **W-LU's fixture update ACCEPTED as non-weakening.** The 50 failing accepted locks hand-authored
  attestations with NO `evidence_digest` — a shape the honest producer
  (`build_verifier_attestation_from_re_derivation`, which always sets it) can never emit. The
  fixtures now declare the recomputed identity. Proof: replaying the identical 50 node ids against the
  PRE-M3-R1 `receipt.py` yields a BYTE-IDENTICAL non-digest axis set (0 differences; 45 still refuse,
  5 positive controls still accept), the new digest family fires on 0/50, and no assertion, axis string
  or expected refusal was changed. `ASSERTIONS_CHANGED=[]`.
- **W-B2's raise-safety repair ACCEPTED.** `authority.assert_evidence_digest` reaches
  `canonical_json`, which refuses non-finite numbers and cannot serialize bytes, so the QC gate RAISED
  (ValueError/TypeError) on an adversarial record instead of failing closed. It now returns `BLOCKED`
  for any recomputation failure; 10 new locks. This is the same never-raise contract the second
  continuation enforced for the named-byte measurement (FM-F1).
- **W-B2's non-reproducible `test_vertical_slice` flake: ENVIRONMENTAL, not a regression.** It passes
  3/3 in isolation on the integrated head; a sibling root's pytest process
  (`experiments/persistent_local_index/tests`) and its ffmpeg children were running concurrently in the
  shared repository, and the suite has a process-global lease lock. Recorded, not dismissed.
- **No new named refusal AXIS at the QC seam (W-B2 item 2): ACCEPTED.** `QCReport.status` is a fixed
  four-value enum; the primitive's named refusal (`AUTHORITY_EVIDENCE_DIGEST_ABSENT`/`_MISMATCH`)
  normalizes to `BLOCKED`. Introducing a new status value would change the QC contract outside the
  lane's authority.

## M3-OPEN-1 (PROMOTED, explicitly disclosed) — composition limit of the attestation digest

The attestation `evidence_digest` is CONTENT-ADDRESSED TAMPER-EVIDENCE, not authenticity. An attacker
who can rewrite the attestation AND recompute the digest can restate any field that has no EXTERNAL
binding. Parent-verified case-B matrix at the fixed head (mutate + rehash, receipt seam):

| mutation | refused? | independent binding that fired |
|---|---|---|
| `subject_assertion_refs` emptied | YES | `ATTESTATION_INVALID` + `MANDATORY_CHECK_NOT_PASS` |
| `verifier_attempt_id` changed | YES | `VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT` |
| `named_input_digest` changed | YES | `ATTESTATION_INVALID` (named-input byte re-hash) |
| `measured_stream_index` -> 1 | YES | `NAMED_BYTE_STREAM_IDENTITY_MISMATCH` + `MEASUREMENT_STREAM_INDEX_MISMATCH` + `ATTESTATION_OBSERVATION_INCONSISTENT` |
| `end_ticks` -> non-member (7) | YES | `ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER` |
| verifier id added to `producing_entry_point_ids` | YES | disjointness (`ATTESTATION_INVALID`) |
| `agreement` -> DISAGREE | YES | `VERIFIER_DID_NOT_AGREE` |
| `observed_evidence_ref` != consumed support identity | YES | M3-R2 equality (QC seam) |
| `end_ticks` -> a DIFFERENT VALID PTS member (40) | **NO** | none — the interval is not bound to the subject refinement |
| `method` changed | **NO** | none — no expected method is supplied to any consumer |
| `configuration_digest` changed | **NO** | none |
| `tool_and_runtime_identity` changed | **NO** | none |
| `observed_result` replaced | **NO** | none |

Closing the five NO rows requires an EXTERNAL expectation at the consumer: the subject refinement (to
bind the interval) and/or an expected method/config/tool identity. That is precisely the
external plan-artifact readback / attempt-identity family that the owner continuation prompt §6 routes
to N/O (`M-OPEN-01`/`M-OPEN-02`), together with the earlier `M3-R2` scope ruling that the RECEIPT seam
holds no consumed support record. Per prompt §5 this limit is disclosed rather than oversold: the
security property IS the composition of the independent bindings above, and Root M does not claim that a
self-hash protects against a rehash-capable attacker.

## Remaining routed to N/O (unchanged)

`M-OPEN-13` (source_frame/tick-domain verifier asymmetry — adjudicated NON_LOAD_BEARING),
`M-OPEN-14` (persisted measurement-record byte-source naming redesign — NON_LOAD_BEARING_CONTRACT_DEBT),
`M-OPEN-15` (malformed discriminating-control exception normalization —
NON_LOAD_BEARING_FAIL_CLOSED_ROBUSTNESS_DEBT), `M3-OPEN-1` above, prior `M-DELTA-01/02/03/05/06/08/09/10`,
prior `M-OPEN-01..11`, generalized output-root architecture, and cross-root revision-resume caller
integration.

## Third continuation — final closure record

Fresh falsification (lane F3, `lanes/F3_third_continuation.json`) and honest-path/Root-G regression
(lane H3, `lanes/H3_third_continuation.json`) ran against the fixed state, and the parent then closed
the two composition seams whose independent counterpart was already available to the consumer (lane
W-C, `lanes/WC.json`):

```
M3_R1_ATTESTATION_EVIDENCE_DIGEST = PASS
M3_R2_OBSERVED_EVIDENCE_REF       = PASS
FRESH_FALSIFICATION_RESULT        = every enumerated attestation-digest and observed-evidence-ref axis HOLDS
                                    (F3: 106 locks); H3: 0 honest-path findings (465 locks)
```

Parent-verified at the final product state:

- **Exit-gate transitivity CONFIRMED without touching `src/gate3/verify.py`** (which is outside this
  continuation's surfaces): a missing/forged attestation digest yields `QCReport.status == "BLOCKED"`,
  which makes `technical_qc_pass` False, which makes `evaluate_exit_gate` return
  `(False, ['technical_qc_pass'])`. Honest control: `(True, [])`.
- **Honest paths intact**: coordinator `cfr_4s_shape` → `m3_would_be_claimable=True / m3_blocked_by=None
  / evidence_errors=[]`; `vfr_nonuniform` unchanged (`CANDIDATE_IDENTITY_UNBOUND`); audio-first
  sole-video-trak-ordinal-1 still reaches a complete claimable receipt (H3 P8); Root-G 8-file subset
  132 passed; `real_source_service.py` / `real_plan.py` untouched.
- **W-C closed two §5 case-B seams whose counterpart was already in hand**: the QC seam now requires
  the matched observation's endpoint interval (`time_domain`/`start_ticks`/`end_ticks`/
  `end_is_stream_tail`, exact types, `bool(record.get(...))` normalization, REFINEMENT-only so an
  honest MATCHED record is not falsely refused) to BE the consumed support record's interval; and the
  receipt seam now requires the declared `subject_assertion_refs` to be exactly the observed subject
  set (order-insensitive, duplicate declared entries refused, appended last so `SUBJECT_NOT_COVERED`
  still co-reports).

### M3-OPEN-2 (PROMOTED) — receipt-seam endpoint-interval identity

`build_receipt`/`verify_verifier_report` cannot bind the attestation's observation interval to the
subject refinement, because the receipt is given neither the refinement record nor an origin resolver.
Parent-verified: a rehashed observation interval of `(40,80)` over measured PTS `(0,40,80,120)` against
a consumed record asserting `(0,120)` is still ACCEPTED at the receipt seam (`errors == []`) although
the QC seam now returns `BLOCKED` and the exit gate therefore fails on `technical_qc_pass` for any
caller that consumes the QC report. Closing the receipt seam requires an external expectation — the
subject refinement or an origin resolver at the consumer — which is the `M-OPEN-01`/`M-OPEN-02`
external plan-artifact readback family routed to N/O by the continuation prompt §6. Recorded, not
silently deferred; no test asserts the residual in either direction.

### M3-OPEN-3 (PROMOTED) — attestation metadata outside the evidence projection

`authority._ATTESTATION_EVIDENCE_FIELDS` omits `attestation_id`, `expected_total_tests` and the CONTENT
of `producing_entry_point_ids` (the load-bearing disjointness direction IS refused). F3-F3 shows those
fields can be rewritten even WITHOUT rehashing the attestation digest, and `attestation_id` is then
persisted as the receipt's `verifier_attestation_id` and the QC record's `verifier_attestation_ref`.
Root M did NOT enlarge the shared projection: the adjudication enumerated the projection's contents,
and enlarging it changes the persisted evidence identity of every attestation — a shared-contract
change, not a Root-M repair. Routed to N/O. `expected_total_tests` is a cross-check bound only (the
manifest's own per-module records remain the derivation authority for suite completeness).

### Informational (recorded, not load-bearing)

- A `str` subclass whose canonical JSON equals `"source_pts"` is refused by the receipt seam
  (exact type) but leaves QC `PASS`; it is unreachable from any producer because JSON round-tripping
  normalizes subclasses, and the QC interval equality added by W-C uses exact types as well.
- The top-level `attestation["observed_evidence_ref"]` is not part of the evidence projection and is
  consumed nowhere (only the per-observation field is bound), so mutating it neither refuses nor
  changes a PASS.

---

# Final A-prime continuation — authoritative subject binding

Owner authority: prompt blob `00d3de2c3233f76d2271dab84ae990fef70ff7fb`; approved design blob
`1b09a5361ca4efc18654d4a22e3045d64a01177c`; approved plan blob `829dce4682cf2eb4abf92ae96057f1556a305068`;
authorized start `32a587a0e1e00ecedc213a4b51afb6a9629efb42`. Full record: `CONTINUATION4.md`.

M3-OPEN-2 is INSIDE final closure and is closed by this continuation. M3-OPEN-3 remains
`NON_LOAD_BEARING_SHARED_IDENTITY_CONTRACT_DEBT` routed to N/O cold review and is NOT bundled.

## Parent adjudication A-prime-1 — kind-specific proofs in the neutral primitive

The prompt requires the neutral primitive to prove the record is a MEASURED refinement-like support record
(§8 item 1) while also requiring QC's public `may_consume_for_binding_origin` to become a thin wrapper over
it with all accepted QC positive/negative semantics UNCHANGED (§9, plan Task 3 Steps 3–4). Those are
mutually exclusive read literally, because `tests/gate3/test_qc_observed_evidence_ref_binding.py` holds an
ACCEPTED MATCHED positive control through both the predicate AND `QCReport.status == "PASS"`, and
`evidence.may_consume_for_pass` admits `evidence_class in ("MEASURED","MATCHED")`.

**Ruling:** `authoritative_observation_binding` performs KIND-SPECIFIC proofs. For `MEASURED` it enforces all
nine §8 proofs (kind admission, source digest, evidence identity + declared cross-check,
`expected_subject_ref`, canonical subject-ID rederivation, `may_consume_for_binding` byte authority,
exactly-one observation, exact interval identity, exact evidence-ref equality). For `MATCHED` it preserves
today's MATCHED semantics exactly and applies NO interval/canonical-ID/byte-binding proofs, because a MATCHED
record carries no byte-bound interval. Consequently MATCHED can never be receipt subject authority (the
receipt lane additionally requires `evidence_class == "MEASURED"`), QC semantics are byte-for-byte unchanged,
and there is exactly ONE interval/evidence-ref implementation.

## Accepted closures that must not regress

M3-R1 attestation evidence digest; M3-R2 observed-evidence-ref equality; M-R1 named-byte/stream binding;
M-R2 endpoint-membership rederivation; subject-set equality; verifier-attempt binding; named-input digest
binding; exact stream identity; stream-tail rederivation; suite-completeness derivation; resource-evidence
substance; discriminating-VFR evidence; run-manifest identity/inventory checks; the five-class evidence
vocabulary; fail-closed malformed-input behaviour; source-native PTS/timebase authority; Root-G protected
product behaviour.

## Third continuation closure record for M3-OPEN-2 / M3-OPEN-3

**M3-OPEN-2 — CLOSED by the final A-prime continuation.** Receipt-side positive M3 claimability now
requires an explicit, canonically revalidated, byte-bound authoritative refinement record whose subject,
interval, source, stream and evidence identity exactly match the verifier observation
(`src/gate3/evidence.py::authoritative_observation_binding` + `src/gate3/receipt.py::build_receipt`
`authoritative_subject_record`). Absence is diagnostic-but-nonclaimable
(`SUBJECT_AUTHORITY_NOT_BOUND`); a MATCHED substitution is refused
(`SUBJECT_AUTHORITY_KIND_NOT_ADMITTED`); a rehashed different-valid-PTS-member interval is refused
(`SUBJECT_AUTHORITY_INTERVAL_MISMATCH`); a stale canonical subject ID is refused
(`SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH`); a missing/malformed/foreign declared refinement
evidence identity is refused (`SUBJECT_AUTHORITY_EVIDENCE_IDENTITY_INVALID`); byte-authority failures are
refused (`SUBJECT_AUTHORITY_NOT_BYTE_BOUND`, `SUBJECT_AUTHORITY_SOURCE_DIGEST_MISMATCH`,
`SUBJECT_AUTHORITY_STREAM_MISMATCH`). The receipt seam is one of the two consumers of a SINGLE shared
binding implementation, so the QC consuming seam keeps its accepted M3-R2 semantics exactly.

**M3-OPEN-3 — remains `NON_LOAD_BEARING_SHARED_IDENTITY_CONTRACT_DEBT`, routed to N/O cold review.** It
was NOT bundled, per the continuation prompt. Fresh falsification found no concrete pass/claimability
forgery depending on `attestation_id`, `expected_total_tests` or the CONTENT of
`producing_entry_point_ids`; the load-bearing disjointness direction is already refused. Enlarging
`authority._ATTESTATION_EVIDENCE_FIELDS` would change the persisted identity of every attestation.

## Fresh falsification cycle — findings and dispositions (final A-prime continuation)

Four independent non-author lanes (TF1 subject identity, TF2 byte authority, TF3 composition/regression,
TF4 honest path) plus a bounded repair lane (W3). Every lock is committed; every finding is adjudicated.

| finding | severity | disposition |
|---|---|---|
| **TF1-F1** — the A-prime binding primitive propagated a traceback on a `dict` subclass whose `.get` raises, violating prompt §8's "must not raise" | MEDIUM, fail-closed contract | **CLOSED by W3** — a single totality boundary around `evidence._observation_binding_identity` makes both entry points and `qc.may_consume_for_binding_origin` return `None`. Parent-verified: all three seams return `None`, no exception. |
| **TF1-F2** — the receipt-authority proof did not apply the mandated `authority.assert_evidence_digest(RECORD_KIND_REFINEMENT, record)`, so a record with a MISSING/`None` declared evidence digest was admitted as authority and reached claimability | MEDIUM, divergence from design §10 | **CLOSED by W3** — receipt-authority path only now requires the declared digest to be an exact 64-lowercase-hex `str` equal to the recomputation (`SUBJECT_AUTHORITY_EVIDENCE_IDENTITY_INVALID`). Parent-verified that the honest producer always declares it (`refinement.py:558`, unchanged since base) so no honest path regresses, and that the QC consuming seam still tolerates absence (accepted M3-R2 semantics preserved). |
| **TF2-F1** — junk in UNPROJECTED refinement fields is not refused | NON_LOAD_BEARING | Accepted as recorded. The refusal boundary is the frozen whitelist evidence projection; the identity is byte-identical to honest authority, so no forgery is gained. Adjacent to M3-OPEN-3. |
| **TF2-F2 / F-TF3-01 / F-TF4-01** — `is_binding_eligible`, `QCReport.status`'s per-item loop and the pre-existing predicates can raise on adversarial Mapping subclasses | NON_LOAD_BEARING, PRE-EXISTING | Recorded, NOT bundled. F-TF4-01 was PROVED pre-existing by executing base `32a587a0:src/gate3/qc.py` and observing the same failure before any A-prime change. The A-prime surfaces are now total; the pre-existing QC/verification totality gap is routed to N/O as robustness debt with `build_receipt` proven total. |
| **F-TF4-02** — `verify_verifier_report` raises when `subject_ref` has a raising `__eq__` | LOW, PRE-EXISTING | Recorded, byte-identical at base, adversarial-only, not bundled. |
| **OBS-TF3-01** — `subject_authority_advisory=True` would let a MATCHED record be advisory-only and claimable, because `SUBJECT_AUTHORITY_KIND_NOT_ADMITTED` is not one of the two frozen always-gating axes | INFO | Recorded. Advisory mode is non-default and no production caller uses it; the two frozen axes (`SUBJECT_AUTHORITY_NOT_BOUND`, `SUBJECT_AUTHORITY_INTERVAL_MISMATCH`) always gate in both modes. Explicit constraint recorded: **advisory mode must never be wired from a production caller without first promoting `SUBJECT_AUTHORITY_KIND_NOT_ADMITTED` into the always-gating set.** |
| false refusals | — | **NONE FOUND.** All honest shapes (CFR, VFR, tail/half-open, duplicate PTS, rational 30000/1001, B-frame, multi-subject, audio-first sole-video-trak-ordinal-1, `run_chain` F1/F2/F3 × {real,recipe}) remain correct. |

## Root-N prerequisite (frozen, unedited)

`ROOT_N_M_RECEIPT_AUTHORITY_WIRING` is recorded machine-readably in
`root_n_receipt_authority_wiring.json`: `src/vip_fvs/coordinator.py` must add
`authoritative_subject_record=authoritative` to its `build_receipt` call (the record is already the local
`authoritative`) with `no_new_resolver: true`. Until then its receipt is correctly
diagnostic-nonclaimable, which is the cause of exactly three `tests/vip_fvs/integration/**` nodes. A
SECOND unwired M-owned caller (`src/gate3/functional_prototype.py:867`) is recorded in the same file and
was deliberately left unedited (outside the approved plan's file list; its receipt is blocked first by
the pre-existing `SUITE_COMPLETENESS_NOT_DERIVED`, so the omission is fail-closed).
