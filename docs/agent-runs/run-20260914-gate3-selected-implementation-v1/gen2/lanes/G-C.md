# Lane G-C — GREEN writer: FR-06/FR-14 byte-bound technical-QC support consumption

| Field | Value |
|---|---|
| Lane | G-C (GREEN writer lane) |
| Branch | `gen2/G-C` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/writers/G-C` |
| Base SHA | `6a38c5522ccac6c385bbcd567aa08633c4d94f26` (verified clean at start: `git rev-parse HEAD` = base, `git status --short` empty) |
| Head SHA | filled at commit time (see §12) |
| Closes | BLOCKER-4 (FR-06 + FR-14) — technical QC can PASS over support that is not bound to the attestation's bytes |
| Owned paths written | `src/gate3/evidence.py`, `src/gate3/qc.py`, `tests/gate3/test_gen2_r2_evidence_qc_identity.py`, this memo |

Authority read before writing: `src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md`,
`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §3 (evidence discipline) and §4
FR-06/FR-14. TDD followed: RED observed on the unfixed base **before** any production edit.

---

## 1. The defect being closed (BLOCKER-4)

`evidence.py::may_consume_for_pass` (base `:55-56`) checked evidence class, `method_kind`,
`replay_availability`, `attestation_covers`, `agreement`, `independent_of_producer` and
`_stream_binding_ok` — but never consulted the record's **own byte authority** and never compared
the record's `source_content_digest` against the attestation's resolved digest.
`qc.py::status` iterated `supporting_evidence_refs` through that predicate alone; and
`qc.py::_consumed_subject_identity_ok` verified only the **observation's** digest/stream, never the
record's. Consequently a support record bound to a *different byte source*, or stripped of byte
authority entirely, could ride a shared `refinement_id` to `qc_status = PASS`.

---

## 2. Verbatim base RED (observed before touching production)

Command:

```
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r2_evidence_qc_identity -v
```

The module was taken **byte-identical** from the R2 RED lane
(`lanes/R2-evidence-qc` @ `f3bab2c`), sha256
`571b070ea57a11b6c2b9f1b476af81381863941dd4c0c3c9e6cf6f3617d06852`; `diff` against the R2 source
is empty (recorded in §11). Verbatim tail:

```
Ran 14 tests in 0.308s

FAILED (failures=9)
```

Exit code `1`. The nine failures, verbatim test ids:

```
FAIL: test_cross_source_matched_support_cannot_pass (tests.gate3.test_gen2_r2_evidence_qc_identity.TestGen2R2ByteSourceIdentity.test_cross_source_matched_support_cannot_pass)
FAIL: test_cross_source_support_cannot_pass_when_explicit_digest_keyword_is_omitted (tests.gate3.test_gen2_r2_evidence_qc_identity.TestGen2R2ByteSourceIdentity.test_cross_source_support_cannot_pass_when_explicit_digest_keyword_is_omitted)
FAIL: test_cross_source_support_with_colliding_refinement_id_cannot_pass (tests.gate3.test_gen2_r2_evidence_qc_identity.TestGen2R2ByteSourceIdentity.test_cross_source_support_with_colliding_refinement_id_cannot_pass)
FAIL: test_support_stripped_of_byte_authority_cannot_pass (tests.gate3.test_gen2_r2_evidence_qc_identity.TestGen2R2ByteSourceIdentity.test_support_stripped_of_byte_authority_cannot_pass)
FAIL: test_support_whose_byte_authority_names_absent_bytes_cannot_pass (tests.gate3.test_gen2_r2_evidence_qc_identity.TestGen2R2ByteSourceIdentity.test_support_whose_byte_authority_names_absent_bytes_cannot_pass)
FAIL: test_support_with_absent_or_empty_source_content_digest_cannot_pass (…variant='key-absent')
FAIL: test_support_with_absent_or_empty_source_content_digest_cannot_pass (…variant='key-none')
FAIL: test_support_with_absent_or_empty_source_content_digest_cannot_pass (…variant='key-empty')
FAIL: test_support_without_c2_binding_entry_cannot_pass (tests.gate3.test_gen2_r2_evidence_qc_identity.TestGen2R2ByteSourceIdentity.test_support_without_c2_binding_entry_cannot_pass)
```

Representative verbatim assertion (variant `key-absent`):

```
AssertionError: True is not false : a support record with a key-absent source_content_digest must not be consumable
```

Every failure is the intended authority reason: `may_consume_for_pass` returned `True` (and
`QCReport.status` returned `PASS`) for support that is *not* byte-bound to the attestation. This is
the defect — not a typo, import or helper error. The five positive controls in the same module were
already green at base and stayed green (see §7).

### 2.1 Independently re-measured base reproduction (before/after table)

Fixture pair, base SHA, `may_consume_for_pass` / `QCReport.status`:

| Case | base SHA | after G-C fix |
|---|---|---|
| (a) foreign byte source, explicit digest | `True` / `PASS` | `False` / `BLOCKED` |
| (a) foreign byte source, digest defaulted | `True` / `PASS` | `False` / `BLOCKED` |
| (a) foreign byte source, `MATCHED` relabel | `True` / `PASS` | `False` / `BLOCKED` |
| (b) byte authority stripped | `True` / `PASS` | `False` / `BLOCKED` |
| (c) digest key absent | `True` / `PASS` | `False` / `BLOCKED` |
| (c) digest `None` | `True` / `PASS` | `False` / `BLOCKED` |
| (c) digest empty `""` | `True` / `PASS` | `False` / `BLOCKED` |
| (d) named bytes absent, digest matches | `True` / `PASS` | `False` / `BLOCKED` |
| (d) no C2 entry at all | `True` / `PASS` | `False` / `BLOCKED` |

Collision digits re-measured in this worktree (R2 shared key: one attempt id, one revision id, one
stream, same interval):

```
cfr_4s_shape      digest = 56ab06f3  refinement_id = ref_c184affa4624d0ab
revision_reencode digest = 92f3cf18  refinement_id = ref_c184affa4624d0ab
shared refinement_id = True   digest_a != digest_b = True
is_binding_eligible(r_a) = True   is_binding_eligible(r_b) = True
```

Note: the absolute `ref_…` suffix differs from the root adjudication's `ref_c7e2f7762da10056`
because that reproduction used a different `attempt_id`/`source_revision_id`; the *collision* and
the two digest prefixes (`56ab06f3…` vs `92f3cf18…`) reproduce exactly, and the preimage still
contains no digest at this SHA. After the fix the same collision yields `BLOCKED`.

---

## 3. The guard added — file:line before → after

### `src/gate3/evidence.py`

**Before** (`:55-56`, single expression):

```python
def may_consume_for_pass(r,a,*,source_content_digest=None):
    return bool(r.get("evidence_class") in ("MEASURED","MATCHED") and method_kind_of(r)=="deterministic" and r.get("replay_availability")=="replayable" and attestation_covers(a,r,source_content_digest) and a["agreement"]=="AGREE" and a["independent_of_producer"] is True and _stream_binding_ok(a,r))
```

**After** (`:55-85`; the original expression is preserved verbatim as the first guard, so no
previously-refused item becomes admissible):

```python
def may_consume_for_pass(r,a,*,source_content_digest=None):
    if not (r.get("evidence_class") in ("MEASURED","MATCHED")          # :65
            and method_kind_of(r)=="deterministic"
            and r.get("replay_availability")=="replayable"
            and attestation_covers(a,r,source_content_digest)
            and a["agreement"]=="AGREE"
            and a["independent_of_producer"] is True
            and _stream_binding_ok(a,r)):return False
    # Fail-closed byte-source identity (NEW)
    declared=r.get("source_content_digest")                             # :75
    if not isinstance(declared,str) or not declared or declared!=source_content_digest:return False   # :76
    # Authoritative byte authority for MEASURED support (NEW)
    if r.get("evidence_class")=="MEASURED" and not may_consume_for_binding(r):return False            # :84
    return True
```

Semantics added:

1. **`:75-76` identity guard (fail-closed).** The record's own `source_content_digest` must be a
   non-empty `str` **and equal** the resolved report digest. Missing key, `None`, `""`, non-string
   and mismatch all block — a digest is never satisfied "by omission".
2. **`:84` byte-authority guard for `MEASURED` only.** `may_consume_for_binding(r)` — the FR-01
   authoritative predicate that *re-measures the named bytes* — must hold for `MEASURED` support.
   `is_structurally_eligible` is never substituted. The guard is deliberately **not** unconditional
   (see §5).

### `src/gate3/qc.py`

Per-item loop (`:87`; only added a comment, no predicate change — the strengthened predicate is
reached through the existing call, which is the point of FR-14):

```python
            # BLOCKER-4/G-C: the per-item predicate now also enforces the record's OWN
            # `source_content_digest` against this resolved `digest` and, for MEASURED support,
            # the record's own re-measurable byte authority (FR-01). The observation-side identity
            # check below is NOT a substitute: it validates the attestation's claim about the
            # subject, never the byte source the consumed record itself was derived from.
            if not may_consume_for_pass(record,self.verifier_attestation,source_content_digest=digest):return "BLOCKED"
```

`_consumed_subject_identity_ok` was left as the observation-side corroboration it is. It is **not**
the fix path: it compares the *attestation's* `measured_source_digest`, never the record's own
declared byte source. Identity equality is not evidence equivalence.

---

## 4. GREEN + full-suite results

| Command | Result |
|---|---|
| `PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r2_evidence_qc_identity -v` | `Ran 14 tests … OK`, exit `0` |
| `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | `Ran 500 tests in 2.894s` / `OK (skipped=1)`, exit `0` |
| Same full-suite discovery at base SHA **without** the new module (pre-existing modules only) | `Ran 486 tests` / `OK (skipped=1)`, exit `0` |

486 pre-existing + 14 new = 500. The 1 skip is pre-existing and unchanged.

Named high-risk ground, each run individually (all `OK`):

| Module | Result |
|---|---|
| `tests/gate3/test_fr14_technical_qc_coverage.py` | `Ran 14 … OK` |
| `tests/gate3/test_fx04_qc_identity_seam.py` | `Ran 14 … OK` |
| `tests/gate3/test_fr15_full_chain.py` | `Ran 17 … OK` |
| `tests/gate3/test_qc.py` | `Ran 2 … OK` |
| `tests/gate3/test_evidence.py` | `Ran 2 … OK` |
| `tests/gate3/test_fr06_verifier_attestation.py` | `Ran 11 … OK` |
| `tests/gate3/test_fx02_authoritative_binding.py` | `Ran 9 … OK` |
| `tests/gate3/test_fx01_receipt_binding.py` | `Ran 8 … OK` |

---

## 5. Measured MATCHED-vs-unconditional-predicate tradeoff (reproduced here)

Three candidate predicates were simulated in four throwaway **detached git worktrees** at the exact
base SHA (removed afterwards; no effect on the lane tree), each with the gen2 module copied in:

* **P1** — digest equality **+** `may_consume_for_binding` **only for `MEASURED`** (the adopted fix).
* **P2** — digest equality only.
* **P3** — digest equality **+** unconditional `may_consume_for_binding`.

| Candidate | gen2 module | Full suite | Failure inventory |
|---|---|---|---|
| P1 (adopted) | `Ran 14 … OK` | `Ran 500 … OK (skipped=1)`, exit 0 | none |
| P2 digest-only | `FAILED (failures=3)` | `FAILED (failures=3, skipped=1)` | gen2 `(b) stripped-of-byte-authority`, `(d) absent bytes`, `(d) no C2 entry` still PASS |
| P3 unconditional | `FAILED (failures=1)` | `FAILED (failures=2, skipped=1)` | `test_fr14_technical_qc_coverage.py:277` `test_matched_deterministic_replayable_support_is_admissible` **over-rejected** + gen2 `test_honest_matched_support_still_passes` |

Conclusions, matching the R2 in-memory simulation exactly:

* **Digest-only (P2) does not close variant (b).** Three gen2 blockers stay RED.
* **Unconditional binding (P3) breaks the authoritative FR-14 `MATCHED` positive control**
  (`tests/gate3/test_fr14_technical_qc_coverage.py:277-294`). Reason: `is_binding_eligible` /
  `is_structurally_eligible` are `MEASURED`-only shapes (`refinement.py:193`), so any `MATCHED`
  record fails them **by construction**, not because its bytes are wrong. `MATCHED` support must not
  be forced through the `MEASURED`-only structural predicate.
* **P1 is the only candidate that is both sufficient and non-over-rejecting** — 500/500.

`tests/gate3/test_fr14_technical_qc_coverage.py:252` (explicit-digest `0`*64 mismatch) also
exercises the new path and is `OK`; the explicit contradiction is caught by the pre-existing
`_consumed_digest` guard before the per-item loop.

---

## 6. Broken pre-existing test list with (a)/(b) judgement

**None. Zero pre-existing tests break.** The complete list is empty.

Supporting evidence: 486/486 pre-existing gate3 tests are green at base SHA and 486/486 are green
after the fix; the only delta is the 14 previously-RED gen2 tests now passing. Every module named as
high-risk in the task (`test_fr14_technical_qc_coverage.py:252` and `:277`,
`test_fx04_qc_identity_seam.py:260/:266/:277`, `test_fr15_full_chain.py:313/:524`,
`test_qc.py`, `test_evidence.py`) is `OK`, so there is no (a) "encoded the closed defect" and no (b)
"genuine over-rejection" item to report.

For completeness on the two candidate predicates that *would* have created over-rejection: the P2
and P3 failures in §5 are **not** pre-existing-test breaks of the adopted fix — they are the
measured rejection of those candidates. Had P3 been adopted, the `:277` MATCHED control would have
been over-rejected; that is exactly why P1 was adopted.

---

## 7. Anti-over-rejection evidence (honest support still PASSes)

Independently executed against the fixed tree with real synthetic in-repo fixtures and a real
`gate3.verify.run_verification` attestation:

| Honest case | Result |
|---|---|
| Honest fully-verified `MEASURED` support, explicit digest | `PASS` |
| Honest fully-verified `MEASURED` support, attested-digest default | `PASS` |
| Honest multi-subject (2 subjects, one byte source) | `PASS` |
| Honest `MATCHED` support of the **same** bytes | `may_consume_for_pass=True`, `PASS` |
| Honest full chain, technical QC | `mandatory_checks_passed=True`, `verification_verdict=PASS`, chain QC `PASS` |
| Honest chain predicates | `may_consume_for_binding=True`, `is_structurally_eligible=True` |

These correspond to the positive controls at `test_gen2_r2_evidence_qc_identity.py` (5 of them),
`test_fr14_technical_qc_coverage.py:251-294`, `test_fx04_qc_identity_seam.py:259-280` and
`test_fr15_full_chain.py` `:313`/`:524`, all `OK` in the full-suite run.

---

## 8. Residual cross-source identity risk

The `refinement_id` preimage at this base SHA still contains **no** `source_content_digest`
(`refinement.py:317/:334`), so two byte sources can still collide on one coverage key — re-measured
above as `ref_c184affa4624d0ab` for both `56ab06f3…` and `92f3cf18…`. Lane G-A owns
`refinement.py` and is adding the digest to the preimage so cross-byte-source collisions cannot
share an identity. **G-C does not rely on that.**

The G-C guards are **self-sufficient and defensive**: they compare the record's declared byte digest
with the resolved report digest and (for `MEASURED`) re-measure the record's named bytes, so a
colliding `refinement_id` confers nothing. The guards are correct whether or not G-A's collision
elimination lands, and remain correct if it does.

**Residual limitation, stated explicitly (NOT hidden):** for `MATCHED` support the `MEASURED`-only
byte-authority predicate cannot be applied without over-rejecting the authoritative FR-14 control
(§5). A `MATCHED` support whose byte authority has been stripped but whose `source_content_digest`
still matches is therefore admitted. This risk is bounded, and the reasoning is:

* `refinement.py` is the only producer of refinement records and emits `evidence_class="MEASURED"`
  only (`:322`, `:362`); no production path emits a `MATCHED` refinement record, so a
  `MATCHED` support is reachable only by relabeling.
* Such a relabel still must pass `attestation_covers` (subject covered, `named_input_digest` re-hashed
  against the real named bytes), `agreement == "AGREE"`, `independent_of_producer is True`,
  `_stream_binding_ok`, and the new digest-identity guard in §3 rule 1.
* Closing the remainder would require relaxing `is_binding_eligible` to admit byte-bound `MATCHED`
  records — that is `refinement.py`, outside G-C's write scope. Recorded as a cross-lane item for the
  root/G-A, not silently accepted.

---

## 9. NOT_OBSERVED items

Recorded per AGENTS.md rule 13 (absence of evidence is written `NOT_OBSERVED`, never guessed):

* **Effective child model/reasoning identity — `NOT_OBSERVED`.** This delegated session exposes no
  supported runtime/config/metadata surface by which the lane could verify its own effective child
  model/reasoning effort (repository policy names `gpt-5.6-luna` / `medium`). The lane therefore
  does not claim Luna Medium; it reports the effective identity as unverifiable from inside the
  session. This is a verification-coverage limitation, not a work-product defect.
* **G-A's remediation state — `NOT_OBSERVED` for integration.** `refinement.py` is untouched and
  uninstantiated on this branch, so G-C cannot observe whether the digest-in-preimage change is
  final; G-C's guards are written not to depend on it either way.
* **Cross-branch integration — `NOT_OBSERVED`.** No merge/rebase against G-A/G-B/G-D/G-E or the
  canonical `main` was performed or observed; that is root-owned.
* **Real-media / provider / model behaviour — `NOT_OBSERVED`, and out of scope by contract.** All
  fixtures are synthetic in-repo containers; no network, provider, model or archive media was used.

---

## 10. Test-integrity statement

* The RED module is byte-identical to the R2 authoritative RED:
  `diff` vs `lanes/R2-evidence-qc/tests/gate3/test_gen2_r2_evidence_qc_identity.py` is **empty**;
  sha256 `571b070ea57a11b6c2b9f1b476af81381863941dd4c0c3c9e6cf6f3617d06852`.
* No test was weakened, deleted, skipped, xfailed, loosened or rewritten. No production file outside
  the exclusive write paths was touched: `git status --short` shows only
  ` M src/gate3/evidence.py`, ` M src/gate3/qc.py`, `?? tests/gate3/test_gen2_r2_evidence_qc_identity.py`
  and this memo. `schemas/**`, `scripts/**`, `refinement.py`, `receipt.py`, `plan.py` and all
  pre-existing `tests/gate3/test_*.py` are untouched.
* All four throwaway comparison worktrees under `/tmp/gc-sim` and `/tmp/gc-base-verify` were removed
  (`git worktree list` shows none), so the lane tree is the only artifact.

---

## 11. Exact commands run

```
# base orientation
git rev-parse HEAD && git status --short
# 6a38c5522ccac6c385bbcd567aa08633c4d94f26, clean

# RED (before any production edit)
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r2_evidence_qc_identity -v   # Ran 14 / failures=9, exit 1

# integrity of the RED module
diff -u <R2 lane>/tests/gate3/test_gen2_r2_evidence_qc_identity.py tests/gate3/test_gen2_r2_evidence_qc_identity.py   # empty

# GREEN
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r2_evidence_qc_identity -v   # Ran 14 / OK, exit 0
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'             # Ran 500 / OK (skipped=1), exit 0

# pre-existing baseline at base SHA (detached worktree, pre-existing modules only)
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'             # Ran 486 / OK (skipped=1), exit 0

# predicate tradeoff (3 detached worktrees at base SHA, P1/P2/P3), then removed
```

---

## 12. Commit

```
gen2(G-C): GREEN FR-06/FR-14 byte-bound technical QC support consumption
```

`git add` restricted to the four owned paths:
`src/gate3/evidence.py`, `src/gate3/qc.py`,
`tests/gate3/test_gen2_r2_evidence_qc_identity.py`, this memo.
Head SHA is recorded in the handoff message and by `git rev-parse HEAD` on branch `gen2/G-C`.

## 13. Verdict (BLOCKER-4 generation)

`GREEN` — BLOCKER-4 closed for variants (a)(b)(c)(d): all nine adversarial paths BLOCK, all honest
paths still PASS, 500/500 with zero pre-existing breakage, and the MATCHED-vs-unconditional
tradeoff is measured and reported rather than assumed.

---

# ADDENDUM — follow-up turn: MAJOR-B typed stream identity (FR-06)

**Honest process note:** this change was applied on a **follow-up turn**, after the BLOCKER-4 commit
`c422fcf` and after the memo above was written. The ROOT steering directive that assigned it crossed
with this lane's handoff message, so it was not part of the first commit. The addendum records the
second commit rather than rewriting the first commit's narrative — the BLOCKER-4 RED/GREEN evidence
above stands unaltered and un-reinterpreted.

## 14. What MAJOR-B is

`evidence.py::_stream_binding_ok` compared stream identity with a bare `!=`. Python coerces, so
`False != 0.0` is `False` — i.e. the predicate read a `float`/`bool` "stream" as **equal** to the
integer `0` and returned `True`. A type-confused identity therefore passed the FR-06 stream gate and
`may_consume_for_pass` could consume a record whose stream identity is not an exact integer. The
same bare comparisons sat in `qc.py`'s stream sites.

## 15. The guard added — file:line before → after

### `src/gate3/evidence.py`

**Before** (`:48-53`):

```python
def _stream_binding_ok(a,r):
    """A subject's stream must match the stream the verifier actually measured (FR-06)."""
    o=_observation_for(a,r)
    if o is None:return False
    if o.get("measured_stream_index")!=r.get("stream_index"):return False
    return True
```

**After** (new helper `:48-56`, rewritten `_stream_binding_ok` `:58-70`):

```python
def _exact_int(v):                                                    # :48
    """An EXACT Python integer, never a ``bool`` (``bool`` is an ``int`` subclass)."""
    return isinstance(v,int) and not isinstance(v,bool)               # :56

def _stream_binding_ok(a,r):                                          # :58
    o=_observation_for(a,r)
    if o is None:return False
    measured=o.get("measured_stream_index");declared=r.get("stream_index")
    if not _exact_int(measured) or not _exact_int(declared):return False
    return measured==declared
```

`_exact_int` follows the in-repo normative pattern already used at `container.py:93-94` (selected
stream index) and `ordinal.py:14` (retained ordinal). `bool`, `float`, `str`, `None` or a missing
key on **either** side now returns `False` (fail closed).

### `src/gate3/qc.py`

* `:2` — `_exact_int` imported from `gate3.evidence` (no duplicated predicate).
* `:20` — `_named_bytes_stream_index`: `isinstance(stream,int) and not isinstance(stream,bool)`
  replaced by `not _exact_int(stream)` (behaviour-preserving; single normative form).
* `:36-40` — `_consumed_subject_identity_ok` now checks **both** the observation's
  `measured_stream_index` and the record's `stream_index` against the re-measured `named_stream`
  with `_exact_int` on all three sides before the `!=` comparisons. Previously
  `observation.get("measured_stream_index")!=named_stream` and
  `record.get("stream_index")!=named_stream` coerced identically.

`verify.py` and `receipt.py` were **not** touched (outside this lane's write paths) — routed
residuals in §18.

## 16. Before/after probe (independently executed)

`_stream_binding_ok` and `QCReport.status`, base SHA `6a38c55` vs fixed working tree, real synthetic
fixture with a genuine `run_verification` attestation:

| Input | `_stream_binding_ok` base → after | `QCReport.status` base → after |
|---|---|---|
| honest `int 0` / `int 0` | `True` → `True` | `PASS` → `PASS` |
| `float 0.0` / `int 0` | `True` → **`False`** | `PASS` → **`BLOCKED`** |
| `int 0` / `float 0.0` | `True` → **`False`** | `PASS` → **`BLOCKED`** |
| `bool False` / `int 0` | `True` → **`False`** | `PASS` → **`BLOCKED`** |
| `int 0` / `bool False` | `True` → **`False`** | `PASS` → **`BLOCKED`** |
| `float 0.0` / `float 0.0` | `True` → **`False`** | n/a |
| `str "0"` / `int 0` | `False` → `False` | n/a |
| `None` / `int 0` | `False` → `False` | n/a |
| genuine mismatch `int 1` / `int 0` | `False` → `False` | `BLOCKED` → `BLOCKED` |

Five coercion paths that reached `PASS` at base are now `BLOCKED`; the honest integer path and the
pre-existing genuine-mismatch behaviour are unchanged.

## 17. R8 module result — exact observed counts

The R8 module was imported as an untracked file for local verification, byte-identical to lane R8's
source (`sha256 ed29f7f9cfa30aacada540d6071af9739412d426d900c46c25e20b446cf37c43`, `diff` empty):

```
git show gen2/R8-schema-conformance:tests/gate3/test_gen2_r8_stream_index_type_authority.py \
  > tests/gate3/test_gen2_r8_stream_index_type_authority.py
```

| Command | Observed |
|---|---|
| `PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r8_stream_index_type_authority` **before my change** | `Ran 43 tests` / `FAILED (failures=31)`, exit 1 |
| same **after my change** | `Ran 43 tests` / `FAILED (failures=29)`, exit 1 |
| `…TestVerifierStreamIdentitySeamIsTypeAware` (my surface, 3 tests) **before** | `Ran 3` / `FAILED (failures=2)` |
| same **after** | `Ran 3 tests` / `OK`, exit 0 |

I am **not** claiming module-level `OK`: it is **not** observed. My change closed exactly the 2
`evidence.py` seam tests named in the directive, taking the module from 31 to 29 failures. The
remaining **29** failures are producer-side assertions over
`refinement.py` / `container.py` / schema (G-A's write scope) and this worktree does not contain
G-A's production change. Verified mechanically: a scan of the 29 residual failure texts for
`evidence.py` / `qc.py` returns **NONE**.

Residual failing test names (29), all G-A-scope:

```
test_binding_predicate_refuses_{boolean_false_on_stream_zero,boolean_true_on_stream_one,
  float_one_on_stream_one,float_zero_on_stream_zero}
test_{boolean,float}_{binding_entry_nb_frames,binding_entry_media_timescale,
  binding_entry_dts_ticks,end_ticks_is_not_admitted_as_authority,start_ticks_is_not_admitted_as_authority,
  time_base_den_is_not_binding_eligible}
test_{boolean,float}_ordinal_is_not_admitted_as_authority
test_boolean_ordinal_tail_is_not_admitted_as_authority
test_{boolean,float}_end_ticks_on_the_one_tick_enumeration_is_not_admitted
test_float_facts_duration_ts_versus_tail_end_is_not_admitted
test_float_ordinal_refuses_deterministically_and_never_raises_typeerror
test_hand_authored_{boolean_start_ticks,float_start_ticks,float_end_ticks}_is_not_binding_eligible
test_no_binding_eligible_producer_record_is_schema_invalid
test_one_source_interval_does_not_mint_two_binding_identities
test_recompute_tail_refuses_{boolean_false_on_stream_zero,boolean_true_on_stream_one,
  float_one_on_stream_one,float_zero_on_stream_zero}
test_verified_measurement_artifact_refuses_float_nb_frames
```

Expected to reach `Ran 43 / OK` once G-A's `refinement.py`/`container.py` change is present in the
integration tree; the directive's stated baseline was `Ran 43 / failures=31`, consistent with this
observation.

## 18. Routed residuals (NOT mine — outside write paths, not touched)

Lane R8 identified the same bare `==`/`!=` stream-identity coercion at sites this lane does **not**
own. Reported, not edited, per the directive:

* `src/gate3/verify.py:34` — bare `==` stream identity.
* `src/gate3/verify.py:75` — bare `==` stream identity.
* `src/gate3/receipt.py:64` — bare `==`/`!=` stream identity.
* `src/gate3/receipt.py:71` — bare `==`/`!=` stream identity.

These belong to the verify/receipt owners and should be routed there (G-A's report and R8's module
are the evidence surface). Until they are fixed, a type-confused stream identity can still be
accepted on the verifier/receipt side even though `evidence.py` and `qc.py` now refuse it.

## 19. Verification after the MAJOR-B change

| Command | Result |
|---|---|
| `PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r2_evidence_qc_identity` | `Ran 14 tests` / `OK`, exit 0 (`sha256 571b070e…` unchanged, **not edited**) |
| `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | `Ran 543 tests` / `FAILED (failures=29, skipped=1)`, exit 1 |
| Pre-existing test failures outside the R8 module | **NONE** (mechanical scan of all failure lines) |
| Anti-over-rejection re-run (honest MEASURED explicit/default, MATCHED, multi-subject, full chain) | all `PASS` / `mandatory_checks_passed=True`, verdict `PASS` |

543 = 486 pre-existing + 14 R2 + 43 R8. The 29 failures are exactly the R8 G-A-scope residuals in
§17; every pre-existing module stays green.

### Broken pre-existing test list with (a)/(b) judgement

**Empty — no pre-existing test breaks.** There is therefore no (a) "encoded the closed defect" and
no (b) "genuine over-rejection" item. The 29 R8 failures are **not** pre-existing-test breaks: they
are new RED tests owned by lane R8 asserting producer-side behaviour in `refinement.py`/
`container.py`, absent from this worktree by design (§17).

## 20. Addendum verdict

`GREEN (scoped)` — the `MAJOR-B` consumer/evidence seam assigned to this lane is closed:
`evidence.py::_stream_binding_ok` and the `qc.py` stream sites are type-aware and fail closed, the
two named R8 tests pass for the intended authority reason, BLOCKER-4 stays closed, and zero
pre-existing tests break. The R8 module as a whole is **not** `OK` in this worktree; 29 producer-side
residuals remain with G-A, and 4 `verify.py`/`receipt.py` sites are routed as residuals. Neither is
a defect of this lane's change.

