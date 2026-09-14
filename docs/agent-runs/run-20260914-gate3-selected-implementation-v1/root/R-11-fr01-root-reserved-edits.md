# Root Ruling R-11 — pre-approved root-reserved caller edits for FR-01 byte binding

**Owner:** Gate-3 root controller (Root Epoch 1)
**Status:** BINDING. These are the root-applied edits required by FR-01's mandatory named-byte binding.
Recorded **before** W2 reports, so integration is immediate and a replacement root can apply them
without re-deriving anything. Ledger decision D2 makes these files root-reserved; W2 must request
rather than edit them, and the root must preserve every existing assertion.

## R-11.a — The one genuine hazard, to be steered to W2 now

`tests/gate3/test_refinement.py:10` (`test_non_source`) calls

```python
refine(self.t,(0,50), ..., time_domain='timeline_time', precision='timeline-rational', source_revision_id='r', source_content_digest='d', stream_index=0)['blocked'] == 'UNSUPPORTED_BINDING_DOMAIN'
```

with a hand-built table and **no named bytes**. `src/gate3/refinement.py:40` currently returns
`UNSUPPORTED_BINDING_DOMAIN` before any byte work.

**Ruling:** W2 must keep the **domain guard reachable and earlier** than — or at least independent of —
the byte-binding gate, so a non-source `time_domain` still yields `UNSUPPORTED_BINDING_DOMAIN` with no
named bytes. If W2 orders byte binding first, `test_non_source` breaks and the repair would have to
weaken a legacy assertion, which is forbidden. W2 is being steered to this explicitly.

Likewise `tests/gate3/test_refinement.py:11-12` (`test_old_tail_channels_absent`) requires
`refine(..., tail={})` to raise `TypeError`. W2 must therefore **not** introduce a parameter named
`tail`.

And `tests/gate3/test_evidence.py:5` requires `may_consume_for_binding({'evidence_class':'MEASURED',
'time_domain':'source_pts'})` to remain `False`; W2's byte-binding change to that predicate must
preserve it (a record with no `produced_by_gate3_refinement_attempt` stays non-binding).

## R-11.b — Pre-approved edit set

Each edit below is minimal, preserves the existing assertion text unchanged, and only supplies the
byte-bound input the required result demands ("named bytes **or a verified persisted measurement
artifact**").

### 1. `tests/gate3/test_refinement.py` — `test_binding` (line 8-9)

Current inputs are a hand-built `PtsTable` plus `source_content_digest='d'` and no named bytes. Under
FR-01 that **must not bind**, so the assertion cannot stand on those inputs. Replace `test_binding`'s
body with a byte-bound construction, **keeping `self.assertTrue(is_binding_eligible(r))` verbatim**:

```python
 def test_binding(self):
  with scratch_dir('rb') as d:
   o=generate_fixture('cfr_4s_shape',d,out_name='a.mp4');m=parse_iso_bmff_timing(o['path'])
   t=PtsTable(TimeBase(1,m['media_timescale']),m['pts_ticks'])
   r=refine(t,(0,50),attempt_id='a',tool_identity=TOOL,time_domain='source_pts',precision='source-pts',
            source_revision_id='r',source_content_digest=o['sha256'],stream_index=0,
            container_path=o['path']);self.assertTrue(is_binding_eligible(r))
```

Add imports `from gate3.fixturegen import generate_fixture,scratch_dir` and
`from gate3.container import parse_iso_bmff_timing`. Leave `setUp`, `test_non_source` and
`test_old_tail_channels_absent` untouched.

This is the strongest form of the edit: the test stops asserting a caller-declared digest and starts
asserting a genuinely byte-derived one, which is what FR-01 exists to guarantee.

### 2. `tests/gate3/test_verify.py:11` — add the byte-bound input

Append `,container_path=o['path']` to the `refine(...)` call in the `chain` helper. Every existing
assertion in `test_agree`, `test_same_pts_wrong_bytes_disagree` and `test_fake_tail_disagree` stays
verbatim. Note `test_same_pts_wrong_bytes_disagree` becomes stronger, not weaker: with byte binding in
`refine`, the wrong-bytes case is now rejected at refinement time as well as at verification time, and
the assertion (`agreement == 'DISAGREE'`) is unchanged either way.

### 3. `tests/gate3/test_receipt.py:14` — add `container_path=c['path']` to the `refine(...)` call.

### 4. `tests/gate3/test_m3_end_to_end.py:14` — add `container_path=o['path']` to the `refine(...)` call.

### 5. `scripts/make-gate3-receipt.py:19` — add the container/measurement path to the `refine(...)`
call so the end-to-end script remains honest. This script is FR-07's (W12) long-term, but the FR-01
edit is applied here by the root now so the selected branch is never left with a caller that cannot
produce a binding-eligible record.

## R-11.c — Files that need NO edit (verified by the root)

| File | Why it is safe |
| --- | --- |
| `tests/gate3/test_container_timing.py` | `test_measure_bytes` asserts `pts_ticks == (0,13,25,38,50,63,75,88)` for `cfr_4s_shape`; that fixture carries **no** `ctts` (W2 owns `fixturegen.py` and must not add one to this recipe), so presentation order equals decode order and the assertion holds. `test_origin` asserts `media_time_offset == 125` for `origin_nonzero`; R-07/L11/R02 all require that to keep being reported. `test_media_timescale_1000_...` is untouched by FR-01/02/03. W2 supplies its new `ctts`/multi-`trak`/`elst` cases in its **own** RED modules, so this file needs no extension. |
| `tests/gate3/test_catalog.py` | Asserts only that `fixtures` is non-empty and every `recipe` is in `RECIPES`. W2's additive recipes + catalog entries keep it green; no exact count or set is pinned. |
| `tests/gate3/test_fixturegen.py` | Asserts `ftyp` at bytes 4:8, `stts` present, and that the `generate_fixture` return has **no** `pts_ticks` key. W2 must keep the `generate_fixture` return shape and must not add `pts_ticks` to it. |
| `tests/gate3/test_evidence.py` | See R-11.a; `may_consume_for_binding` must stay `False` for a record lacking `produced_by_gate3_refinement_attempt`. |

## R-11.d — Rejection rule

If W2's request would require **changing** (rather than supplying input to) an existing assertion in
any file above, the root rejects it and re-scopes the repair. No repair in this run may close an FR by
weakening a legacy assertion, and none of the edits in R-11.b does.

## R-11.f — Exhaustive caller audit (root-completed, establishes R-11.b is COMPLETE)

The root grepped the whole tree for every `refine(`, `is_binding_eligible` and
`may_consume_for_binding` reference and classified each caller. Result: **R-11.b's five edits are
complete; no additional caller needs an edit.**

| Caller | Verdict |
| --- | --- |
| `tests/gate3/test_refinement.py:9` | **needs the R-11.b item 1 edit** (hand-built table, caller digest, no bytes) |
| `tests/gate3/test_verify.py:11`, `test_receipt.py:14`, `test_m3_end_to_end.py:14`, `scripts/make-gate3-receipt.py:19` | **need the R-11.b items 2–5 edit** (`container_path=<measured path>`) |
| `tests/gate3/test_fr10_appendix_a_conformance.py`, `tests/gate3/test_schemas.py` | already fixed by **R-12** (real named bytes + `container_path`) |
| `tests/gate3/test_fr01_source_authority.py` (6 calls) | the FR-01 RED itself — deliberately exercises forged/absent bytes |
| `tests/gate3/test_fr02_presentation_ordinal.py` (`_refine` helper) | already passes `container_path=str(path)` |
| `tests/gate3/test_fr03_tail_state.py:173`, `:378` | already pass `container_path=path` |
| `tests/gate3/test_fr03_tail_state.py:357` | **intentionally omits it** — it is the `test_absent_tail_measurement_evidence_is_refused` control asserting `blocked == "TAIL_REQUIRES_MEASURED_CONTAINER"`. Correct as written; must keep failing closed. |
| `tests/gate3/test_fr06_verifier_attestation.py`, `test_fr07_receipt_claimability.py`, `test_fr09_resource_recovery.py`, `test_fr14_technical_qc_coverage.py`, `test_fr15_full_chain.py` | already reference `container_path` (authored byte-bound-aware) |
| `src/gate3/plan.py:42` (`is_binding_eligible`) | W4's FR-11 consumption — already integrated and green |
| `src/gate3/evidence.py:18` (`may_consume_for_binding`) | W2's byte-binding change must keep `tests/gate3/test_evidence.py:5` green (R-11.a) |

This closes the completeness question: the only pre-existing callers FR-01 breaks are the five the
root already pre-approved.

## R-11.g — Non-claims

These edits are compatibility plumbing for a behaviour change the authority already mandates. They
close no FR by themselves; FR-01 remains open until the RED module is green and the root has re-run
everything on the integrated SHA.
