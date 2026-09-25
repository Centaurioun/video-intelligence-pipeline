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
