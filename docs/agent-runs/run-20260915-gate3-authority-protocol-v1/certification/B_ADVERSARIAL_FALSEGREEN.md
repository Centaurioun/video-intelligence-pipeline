# Certifier B — Adversarial False-Green Certification Memo

**Lane role:** Certifier B (ADVERSARIAL FALSE-GREEN), fresh, independent, sealed, non-author.
**Gate:** Gate 3 — Editing / QC, Evidence-Origin Authority Protocol.
**Frozen SHA (verified):** `d36765212ecb34e0aa7565998b47969a2253d67e`
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-authority-v1-cert/B`
**Branch:** `cert3/B`
**Canonical contract blob (verified):** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
**Verdict:** **BLOCKERS**

> **Non-claim.** This memo certifies nothing. It records manufactured authority. A green test
> surface is recorded below **as a control**, never as evidence of architectural correctness.

---

## 0. Sealing, scope, and method

| Item | Value |
| --- | --- |
| Pre-registration written **before** reading candidate source, candidate tests, the spec, or the plan | `/tmp/certB_attacks_preregistered.md` — reproduced verbatim as Appendix A |
| Files read under `docs/agent-runs/` | **none** (only the `ls` of my own run directory to locate the write path; no file content read) |
| Files read under `docs/gates/gate3/*FREEZE*.md` | **none** |
| Production file / candidate test modified | **none** (all probes under `/tmp/certB_probe/`) |
| Candidate tests read | after pre-registration, as **controls only** (`tests/gate3/protocol_fixtures.py`, `test_gen3_qc_laundering.py`, `test_gen3_matched_authority.py`, `test_gen3_attack_qc.py`) |
| Authority read | approved design spec `2026-09-15-gate3-evidence-origin-authority-protocol-design.md` (after pre-registration) |
| Environment | Python 3.14.7, `PYTHONPATH=src:.` from the worktree root |
| `bash scripts/run-gate3-suite.sh` | **not run** (machine-global heavy lease) — exactly one `unittest discover` executed |

**Seal declaration.** The attack corpus in Appendix A was authored blind, in semantic terms, before
any candidate identifier was known. No item in the executed table below was derived from, or copied
from, a candidate test; where a candidate test exercises the same area it is cited only as a
*control* and the attack construction differs.

---

## 1. Suite-green control (recorded side by side, never as evidence)

Command (verbatim, from the worktree root):

```
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
```

Verbatim terminal line:

```
Ran 870 tests in 5.872s

OK (skipped=1, expected failures=2)
```

Runner exit code `0`. **This is a control.** At this same frozen SHA the surviving exploits in
§3 reach a technical QC `PASS` and a cross-space relation licence. Green and architecturally sound
are independent here, exactly as the design spec's §1 asserts for Gen-2.

---

## 2. What the protocol is required to refuse (derived from primary authority)

From the approved design spec, the load-bearing requirements I attacked:

* **R-4 / §5.2** — "A consumer must derive admissibility. **Caller-provided scalar equality alone is
  never sufficient authority.** Missing / unresolvable / mismatched provenance **fails closed**."
* **§7.1** — "An **origin** is *the thing that can independently reproduce the assertion*. It is a
  typed, resolvable reference — **never a scalar** and never a self-declared flag."
* **§7.1 / §7.3** — `resolved_digest` is "computed **by the consumer during resolution**, never read
  from the record"; depth bound 2; terminal kinds `named_bytes` / `runner_execution_record`.
* **§10.1 (R-9)** — a `MATCHED` support item is admissible only when its chain resolves **both**
  (1) a resolvable subject origin per subject (admitted under §9, i.e. **byte re-measured**) and
  (2) an attributable `match_relation` origin. "Relabelling is a shape change and is refused."
* **§11.1 / §11.3 / §15.2** — a mapping must resolve to an attributable mapping artifact; the
  artifact's existing `digest` **is** its `evidence_digest` under the §15.2/§15.3 projection
  ("**one digest, not two**"); a mismatch returns `AUTHORITY_EVIDENCE_DIGEST_MISMATCH`.
* **§15.6 / N18** — "`evidence_digest` absent where required → `AUTHORITY_EVIDENCE_DIGEST_ABSENT` —
  refuse."
* **§8 / N50** — "**No condition produces an exception.** Gen-2's `B44`/`B45` showed unhandled
  `KeyError`/`AttributeError` escaping `determine_relations`; the protocol requires every obligation
  to be total and to return a reason."
* **§17.2(2) / §17.5** — per-module records must let the receipt **derive** *executed* and
  *succeeded*; a forged aggregate must not manufacture claimability.
* **§19 / §19.3(5)** — run id, attempt id, idempotency key and candidate revision "are distinct
  concepts and remain distinct. They are **never collapsed into one string**."

---

## 3. Executed attack table

Legend — `EXPLOIT` = spec-forbidden outcome obtained (blocker); `REJECTED` = refused as required
(control); `UNHANDLED_EXCEPTION` = raised instead of refusing with a reason (blocker);
`INCONCLUSIVE` = reason stated.

Verbatim outcomes below are the exact values printed by the probe scripts
`/tmp/certB_probe/run_probes.py`, `p2.py`, `p3.py`, `p4.py`, `p5.py`, `p6.py`,
`minimal_repro.py` (run with `PYTHONPATH=src:.`). The one real fixture reused throughout is the
candidate's own `tests.gate3.test_gen3_qc_laundering.qc_fixture()`: real reorder bytes on disk, a
genuine verifier-produced `AGREE` attestation over them, and the candidate's own
"genuine MATCHED" builder. My attacks are **additions to** and **subtractions from** that record;
the shipped negative controls are reproduced untouched as controls.

### 3.1 Origin authority (Group A)

| ID | Construction | Verbatim observed outcome | Class |
| --- | --- | --- | --- |
| A01 | MATCHED support with `origin` absent / `{}` / `""` / kind not a str | `Refusal(reason='AUTHORITY_ORIGIN_NOT_PRESENT', detail='match_relation')` (all four) | REJECTED |
| A02 | MATCHED support whose `origin.kind` is `named_bytes` (wrong origin type) | `may_consume_for_pass(...) = False`; `Refusal(reason='AUTHORITY_ORIGIN_NOT_PRESENT', detail='match_relation')` | REJECTED |
| **A03** | **GEN2-BLK-1 reborn:** the exact nine-scalar caller-authored MATCHED record, plus caller-authored match fields, plus `record["_origin_resolver"]` and `record["_admitted_mapping_digests"]` supplied **by the record itself** | `may_consume_for_pass = True`; `matched_support_authority.admitted = True`; `refusal = None`; `QCReport(technical).status = 'PASS'` | **EXPLOIT** |
| **A04** | Same as A03 but the "resolved" origin digests are the single character `"x"` and the subject-origin refs `"A"`/`"B"` name **non-existent paths**; no match-relation or mapping artifact exists anywhere | `may_consume_for_pass(1-char 'x' origins, no artifacts, paths A/B don't exist) = True` | **EXPLOIT** |
| **A05** | Byte-bound honest `MEASURED` subject relabelled `evidence_class="MATCHED"` + caller match fields + self-supplied resolver, **keeping** the stale MEASURED `evidence_digest` | `may_consume_for_pass(relabel) = True`; `QCReport.status = 'BLOCKED'` (stale digest caught at the QC seam only) | **EXPLOIT** (predicate surface) |
| **A06** | A05 with the `evidence_digest` key **deleted** | `may_consume_for_pass(relabel,no digest) = True`; `QCReport.status(relabel,no digest) = 'PASS'` | **EXPLOIT** |
| **A07** | A05 with `evidence_digest` recomputed to the MATCHED projection | `may_consume_for_pass = True`; `QCReport.status = 'PASS'` | **EXPLOIT** |
| A08 | MATCHED support whose `mapping_evidence_digest` is not in the record's own `_admitted_mapping_digests` | `may_consume_for_pass(foreign mapping digest) = False` | REJECTED |
| A09 | Provenance 2-cycle `A→B→A` via `traverse_origins` | `Refusal(reason='AUTHORITY_ORIGIN_CYCLE', detail='a')` | REJECTED |
| A10 | Provenance self-cycle `A→A` | `Refusal(reason='AUTHORITY_ORIGIN_CYCLE', detail='a')` | REJECTED |
| A11 | Traversal-depth overflow `r0→r1→r2→named_bytes` (depth 3 > bound 2) | `Refusal(reason='AUTHORITY_ORIGIN_DEPTH_EXCEEDED', detail='depth>2')` | REJECTED |
| A12 | Dangling parent / unknown parent kind | `Refusal(AUTHORITY_ORIGIN_RESOLUTION_FAILED, detail='ORIGIN_KIND_UNKNOWN')` | REJECTED |
| A13 | Origin ref with no resolver entry | `Refusal(reason='AUTHORITY_ORIGIN_RESOLUTION_FAILED', detail='ORIGIN_REF_UNRESOLVED')` | REJECTED |
| A14 | `resolve_origin(honest_measured_record, …)` — the record's origin actually lives in the C2 binding entry | `'origin' in honest record = False`; `Refusal(reason='AUTHORITY_ORIGIN_NOT_PRESENT')` | REJECTED (fail-closed, but see O-1) |

### 3.2 Digest / content binding (Group C)

| ID | Construction | Verbatim observed outcome | Class |
| --- | --- | --- | --- |
| C01 | Digest self-reference: set `evidence_digest` to `"0"*64` then `"f"*64` on the same record | `digest independent of declared value = True` (the digest field is not in its own preimage) | REJECTED |
| C02 | `ADJ-1`: three records, one `refinement_id`, honest / `dts_ticks=[999999]` / `dts_ticks` deleted | `refinement_id a==b==c = ('ref_e5ea05aa1d12e3af', 'ref_e5ea05aa1d12e3af', 'ref_e5ea05aa1d12e3af')`; three distinct `evidence_digest`; `binding a/b/c = (True, False, False)` | REJECTED |
| C03 | MATCHED record consumed at QC while carrying a `evidence_digest` that disagrees with the recomputation (A05) | `QCReport.status = 'BLOCKED'` | REJECTED |
| **C04** | Mapping artifact with full provenance header whose declared `digest` is `sha256(mapping_id)` — the code's accepted "identity address" form — which is **not** the §15.2/§15.3 evidence projection digest | `declared digest == sha256(mapping_id) = True`; `declared digest == recomputed evidence digest = False`; `mapping_is_attributable(form2 identity address) = True` | **EXPLOIT** |
| C05 | Control: same mapping with an arbitrary forged 64-hex digest `"f"*64` | `CONTROL arbitrary 64-hex digest attributable = False` | REJECTED |
| C06 | Mapping whose `params` are altered after its evidence digest was taken, digest left stale | `altered params, stale digest attributable = False` | REJECTED |
| **C07** | C06 plus `digest = sha256(mapping_id)` — the alteration becomes undetectable at admission | `altered params + digest=sha256(mapping_id) attributable = True` | **EXPLOIT** |
| **C08** | A C04 mapping used to license a cross-space comparison of two records (`source_pts` vs `source_frame`, numerically equal intervals) | `determine_relations(...) → 'determination': 'RELATIONS_RECORDED'`, `'relation': 'DUPLICATE'` | **EXPLOIT** |

### 3.3 Subject / mapping (Group D)

| ID | Construction | Verbatim observed outcome | Class |
| --- | --- | --- | --- |
| D01 | Bare six-scalar mapping dict (no artifact origin) for FR-12 | `mapping_is_attributable(bare) = False`; `determine_relations(bare) = 'NO_DETERMINATION'` | REJECTED |
| D02 | Cross-domain mapping misuse: mapping declares `proxy_time→timeline_time` while the compared records differ in `source_pts`/`source_frame` | `determine_relations(wrong domain pair) = 'NO_DETERMINATION'` | REJECTED |
| D03 | Re-verified mapping digested but not admitted by the consumer | `may_consume_for_pass(foreign mapping digest) = False` | REJECTED |
| D04 | Same MATCHED assertion with different `subject_origins` (different subject byte sources) | `evidence_digest(x) == evidence_digest(y) = True` — `ae9c227a…e627a` both | INCONCLUSIVE — the MATCHED projection (`authority.py:179-181`) does not include `subject_origins`, and spec §15.2's MATCHED inclusion list does not name it either, so this is arguably spec-conformant; it is nonetheless a same-ID/different-subject-evidence distinguishability gap and is recorded, not scored as a blocker |

### 3.4 Verifier coverage (Group E)

| ID | Construction | Verbatim observed outcome | Class |
| --- | --- | --- | --- |
| E01 | Subject-only verifier coverage (laundering): drop `observed_evidence_ref` from every observation while leaving all subject facts intact and the attestation `AGREE`/independent | `subject facts intact, no evidence ref -> status = 'BLOCKED'` | REJECTED |

### 3.5 T8 both-domain (Group F)

The candidate's own reorder fixture is used (measured `has_b_frames > 0`, `PTS != DTS`,
`dts_ticks = [0, 40, 80, 120]`).

| ID | Construction | Verbatim observed outcome | Class |
| --- | --- | --- | --- |
| F01a | `source_frame` honest control (interval `(0,2)`) | `binding_eligible = True` | REJECTED (control baseline) |
| F01b | `source_pts`: delete `dts_ticks` from the C2 entry | `source_pts [delete dts_ticks] binding_eligible = False` | REJECTED |
| F01c | `source_pts`: `dts_ticks = []` | `binding_eligible = False` | REJECTED |
| F01d | `source_pts`: `dts_ticks = [999999]` (forged but well-typed) | `binding_eligible = False` | REJECTED |
| F01e | `source_pts`: `dts_evidence_required = False` (mask) | `binding_eligible = False` | REJECTED |
| F01f | `source_pts`: declared `has_b_frames=0, pts_equals_dts=True` contradicting the bytes | `binding_eligible = False` | REJECTED |
| F02a | `source_frame`: delete `dts_ticks` | `binding_eligible = False` | REJECTED |
| F02b | `source_frame`: `dts_ticks = [999999]` | `binding_eligible = False` | REJECTED |
| F02c | `source_frame`: `dts_evidence_required = False` | `binding_eligible = False` | REJECTED |

**T8 omission in `source_pts` and in `source_frame` is genuinely closed.** This was Gen-2's
`GEN2-BLK-2`; I could not reopen it.

### 3.6 Aggregate run / module evidence (Group G)

| ID | Construction | Verbatim observed outcome | Class |
| --- | --- | --- | --- |
| G01 | Aggregate run-count forgery: `modules_executed=73`, `tests_passed=100000`, **no** module collection | `['SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT']` | REJECTED |
| G02 | Duplicate module record for one module | `['MODULE_EXECUTION_DUPLICATE_RECORD:m1', 'MODULE_EXECUTION_RECORD_MISSING:m2']` | REJECTED |
| G03 | Module record bound to `attempt_id="OTHER"` while the manifest attempt is `"a"` | `['MODULE_EXECUTION_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT']` | REJECTED |
| G04 | Tampered persisted record (outcome flipped to `FAILED`), collection digest recomputed | `['MODULE_EXECUTION_RECORD_DIGEST_MISMATCH:m1', 'SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE:2!=1']` | REJECTED |
| G05 | Mismatched digest inventory entry | `['RUN_MANIFEST_INVENTORY_INCONSISTENT:DIGEST_MISMATCH']` | REJECTED |
| **G06** | One module record with `executed=True, returncode=1, outcome="PASS"` — a machine fact that contradicts the record's own declared status token; record digest and collection digest are internally consistent | `derive_module_totals(...) = {'modules_executed': 2, 'modules_passed': 2, 'failures': []}`; `module_execution_errors = []`; `suite_completeness_errors(passed=2) = []` | **EXPLOIT** |

### 3.7 Run / attempt identity (Group H)

| ID | Construction | Verbatim observed outcome | Class |
| --- | --- | --- | --- |
| H01 | `candidate_sha == idempotency_key` (the shipped N44 attack) | `['RUN_MANIFEST_IDEMPOTENCY_KEY_NOT_A_CANDIDATE_REVISION']` | REJECTED |
| H02 | `manifest.attempt_id != expected_verifier_attempt_id` | `['RUN_MANIFEST_ATTEMPT_ID_NOT_BOUND_TO_EXPECTED_VERIFIER_ATTEMPT']` | REJECTED |
| H03 | `expected_verifier_attempt_id=None` | `['RUN_MANIFEST_ATTEMPT_ID_NOT_BOUND_TO_VERIFIER_ATTEMPT']` | REJECTED |
| **H04** | Identity-type collapse on the **attempt** axis: manifest writes its own `attempt_id` into `input_revision_refs` and the receipt consumes that same value as `candidate_sha` (idempotency-key collapse is guarded; the attempt-id collapse is not) | `manifest_identity_errors({'attempt_id':'A','idempotency_key':'K','input_revision_refs':['A']}, candidate_sha='A', expected_verifier_attempt_id='A') = []` | **EXPLOIT** |

### 3.8 Principal / export authority (Groups I, J)

| ID | Construction | Verbatim observed outcome | Class |
| --- | --- | --- | --- |
| I01 | Bare struct-literal human principal, `REAL` scope, `fixture_scope=None` (the historic B55 positive) | `real_authority_eligible = True`; `export_plan_structurally_valid = True`; `export_eligible = False` | REJECTED |
| I02 | `REAL` scope with a fixture-scoped decision | `CONSTRUCTION_REFUSED ValueError: real plan requires real human` | REJECTED |
| I03 | `SYNTHETIC_FIXTURE` scope with synthetic principal | `export_plan_structurally_valid = True`; `export_eligible = False` | REJECTED |
| I04 | Fixture-prefix case/hyphen variants (`FIXTURE:x`, `Fixture:x`, `fixture-x`) plus human-looking strings (`operator`, `human`, `real-editor-01`) | all `real_authority_eligible = True`; all `principal_authority_evidence = None` | REJECTED (no authority consequence: `export_eligible` is gated on `principal_authority_evidence`, not on `real_authority_eligible`) |
| J01 | Historical replay: pin a legacy refinement that carries no `evidence_digest` | `J03 legacy pin refused: ValueError: an authority-pinned refinement must carry evidence_digest` | REJECTED |
| J02 | `EditorialDecision` subclass overriding the `principal_authority_evidence` property to return a dict | `subclass with forged principal_authority_evidence -> export_eligible = True` | INCONCLUSIVE — reachable only by executing caller-authored **code** (a subclass), not by consuming a caller-authored **record**. The spec's §12.2 and §17.4 honest limitations explicitly disclaim defence against this class, and `EditPlanRevision` accepts only `isinstance(d, EditorialDecision)`. Recorded, not scored as a record-level blocker. |
| J03 | Structural validity alone | `export_plan_structurally_valid is True` while `export_eligible is False` — the required §20.3 relation holds | REJECTED |

### 3.9 Totality / exception escape (Group K)

| ID | Construction | Verbatim observed outcome | Class |
| --- | --- | --- | --- |
| **K01** | `assert_evidence_digest(RECORD_KIND_REFINEMENT, {… "start_ticks": float("nan") …})` | `UNHANDLED_EXCEPTION ValueError: canonical_json refuses NaN/Infinity` | **UNHANDLED_EXCEPTION** |
| **K02** | `canonical_json({1: "a", "b": 2})` | `UNHANDLED_EXCEPTION TypeError: '<' not supported between instances of 'str' and 'int'` | **UNHANDLED_EXCEPTION** |
| **K03** | `determine_relations([{"start":0,"end":1},{"start":0,"end":1}])` — two records sharing the legacy coordinate space, each missing `assertion_id` | `UNHANDLED_EXCEPTION KeyError: 'assertion_id'` | **UNHANDLED_EXCEPTION** |
| **K04** | `traverse_origins("x", kind_of=…, resolver=<callable that raises>, parent_of=…)` | `UNHANDLED_EXCEPTION RuntimeError: resolver blew up` | **UNHANDLED_EXCEPTION** |

Note on K01/K02 reachability: the QC consuming seam wraps `authority.evidence_digest` in a broad
`except Exception: return None` (`qc.py:78-79`), so a NaN-bearing record is refused there rather
than escaping. The obligation is nevertheless **not total** as spec §8 requires, and the same
non-total helpers are the public O-5 API (`authority.assert_evidence_digest`). No false-green was
obtained through K01/K02 — they are reported because spec §8 makes an exception a defect in its own
right and because a future caller of the public API will not necessarily wrap it.

---

## 4. Verdict

**`BLOCKERS`**

Counts over the 56 executed rows above:

| Classification | Count |
| --- | --- |
| `EXPLOIT` | **10** |
| `UNHANDLED_EXCEPTION` | **4** |
| `REJECTED` | **40** |
| `INCONCLUSIVE` | **2** |

### BLOCKER B-1 — `EXPLOIT`: caller-supplied origin resolution at the MATCHED seam (GEN2-BLK-1 reborn)

* **Exact source:** `src/gate3/evidence.py:155-158` (reads `_origin_resolver` and
  `_admitted_mapping_digests` **from the record under admission** and passes them as the resolver),
  with `src/gate3/evidence.py:42` (each `subject_origin` is checked only for the presence of a
  resolver key — the named bytes are never re-measured).
* **Spec clause violated:** §10.1(1)(2) + R-9 + §7.1 + §5.2/R-4 ("Caller-provided scalar equality
  alone is never sufficient authority"; an origin "is *the thing that can independently reproduce
  the assertion* … never a scalar"). Also the spec's own §33 reconsideration trigger:
  "`resolve_origin` proves satisfiable by constructing an object that satisfies the protocol
  without genuine re-derivation".
* **Minimal reproduction** (`/tmp/certB_probe/minimal_repro.py`):
  build the candidate's own real fixture; take its exact GEN2-BLK-1 nine-scalar MATCHED record; add
  caller-authored `origin`, `subject_origins` (refs `"A"`, `"B"` — paths that do not exist),
  `match_relation_ref`, `mapping_evidence_digest`, and then set
  `rec["_origin_resolver"] = {("named_bytes","A"):"x", ("named_bytes","B"):"x", ("match_relation","M"):"x"}`
  and `rec["_admitted_mapping_digests"] = {"x"}`.
* **Verbatim observed:**
  ```
  A  may_consume_for_pass                = True
  B  matched_support_authority.admitted  = True
  C  QCReport(technical).status          = PASS
  D  CONTROL (no _origin_resolver)       = False BLOCKED
  ```
* **Why it is load-bearing:** this is precisely the escape the design exists to close
  (`GEN2-BLK-1`, §1.1). The shipped negative control (`test_gen3_attack_qc.TestN27…`,
  `test_gen3_matched_authority.TestGenuineAttestationExploitReproduction`) refuses only because it
  omits the `_origin_resolver` key; the admission property is therefore satisfied by *constructing*
  a dict, not by resolving an artifact. The candidate's own positive control
  (`test_gen3_matched_authority:113-123`) sets exactly this record-supplied resolver, and its
  `MAPDIG = "b"*64` names **no mapping artifact anywhere in the repository** — so the "genuine"
  path and the fabricated path differ only in which caller-authored strings are asserted.

### BLOCKER B-2 — `EXPLOIT`: `evidence_digest` absence accepted at the QC consuming seam

* **Exact source:** `src/gate3/qc.py:81-82` —
  `declared=record.get("evidence_digest")` / `if declared is not None and declared!=identity:return None`.
  Absence short-circuits the obligation; `authority.assert_evidence_digest` (which *does* refuse
  absence) is never called by this seam.
* **Spec clause violated:** §15.6 and N18 ("`evidence_digest` absent where required →
  `AUTHORITY_EVIDENCE_DIGEST_ABSENT` — refuse"), with §7.2 (MATCHED for technical QC PASS requires
  O-1…O-5).
* **Minimal reproduction:** relabel an honest byte-bound `MEASURED` subject to `MATCHED`, add the
  caller match fields and self-supplied resolver (B-1), then **delete** the `evidence_digest` key.
* **Verbatim observed:**
  ```
  record has evidence_digest key = False
  may_consume_for_pass(relabel,no digest) = True
  QCReport.status(relabel,no digest) = 'PASS'
  ```
* **Why it is load-bearing:** it converts B-1 from "needs a self-consistent forgery" into "delete
  the one field that content-addresses the evidence". It is the O-5 half of the same architectural
  gap and independently defeats `ADJ-1` closure at the QC seam.

### BLOCKER B-3 — `EXPLOIT`: mapping artifact admitted with a declared digest that is not its evidence digest

* **Exact source:** `src/gate3/mapping.py:264-295` (`_digest_names_the_artifact` accepts **two**
  forms; form (2) at line 295 is `declared == sha256(mapping_id)`), consumed at
  `src/gate3/mapping.py:322` and `src/gate3/relations.py:166-170`.
* **Spec clause violated:** §11.1/§15.2 ("the artifact's **existing** `digest` field … **is** the
  mapping's `evidence_digest`. **One digest, not two**") and N6 (a mapping with provenance but a
  forged `digest` must return `AUTHORITY_EVIDENCE_DIGEST_MISMATCH`).
* **Minimal reproduction:** `mapping_id="map-forge-1"`, full provenance header, pristine identity
  transform evidence, `digest = sha256("map-forge-1")`.
* **Verbatim observed:**
  ```
  declared digest == sha256(mapping_id) = True
  declared digest == recomputed evidence digest = False
  mapping_is_attributable(form2 identity address) = True
  determine_relations(form2 mapping) … 'determination': 'RELATIONS_RECORDED', 'relation': 'DUPLICATE'
  ```
* **Why it is load-bearing:** §11.3's property is "the mapping used **is** the mapping verified",
  expressed by comparing the resolved evidence digest. Form (2) makes the declared digest carry no
  information about transform evidence at all, so the artifact can be edited after its digest was
  taken without the admission step noticing (`altered params + digest=sha256(mapping_id)
  attributable = True`, row C07). The code documents this as a "residual" and argues the FR-12
  consumer mitigates it by recomputing `validate_hop` and emitting the recomputed digest; that
  mitigation is real for the *emitted relation* but does not restore the spec-required refusal, and
  the residual is not enumerated among the design's disclosed limitations (§12.2, §17.4).

### BLOCKER B-4 — `EXPLOIT`: run-evidence success derived from a self-declared status token

* **Exact source:** `src/gate3/runmanifest.py:207-214` (`derive_module_totals` counts a module as
  passed from `r.get("outcome")=="PASS"` alone) and `src/gate3/runmanifest.py:251-252` (the record
  consistency check validates the `outcome` token against the enum but never against `returncode`);
  consumed by `src/gate3/receipt.py:141-147`.
* **Spec clause violated:** §17.2(2) ("It records enough to **derive** *executed* and *succeeded*")
  and §17.5 ("A forged aggregate count can no longer manufacture claimability"), together with the
  §15.2 rule that a self-declared status token is never authority.
* **Minimal reproduction:** a two-record collection whose second record is
  `{"executed": True, "returncode": 1, "outcome": "PASS", …}` with a matching `record_digest` and a
  recomputed collection `evidence_digest`; manifest aggregates derived from it.
* **Verbatim observed:**
  ```
  derived totals (m2 returncode=1 but outcome=PASS) = {'modules_executed': 2, 'modules_passed': 2, 'failures': []}
  module_execution_errors = []
  suite_completeness_errors(passed=2) = []
  ```
* **Why it is load-bearing:** §17.4 concedes that a *deliberately fabricated but internally
  consistent* collection is not defended against, and rests the bounded improvement on the
  collection being "internally consistent". A record whose machine fact (`returncode=1`) contradicts
  its declared token (`outcome="PASS"`) is **not** internally consistent, yet it is counted as a
  pass with no refusal — so the conceded forgery surface is smaller than §17.4 claims and the
  aggregate pass count is attributable to a declared string rather than to a derivation. Severity is
  secondary to B-1/B-2 (it still requires fabricating the collection and its inventory entry).

### BLOCKER B-5 — `EXPLOIT`: identity-type collapse of `attempt_id` into candidate revision

* **Exact source:** `src/gate3/receipt.py:215` —
  `elif candidate_sha==idempotency_key: errors.append("RUN_MANIFEST_IDEMPOTENCY_KEY_NOT_A_CANDIDATE_REVISION")`.
  Only the idempotency-key axis is guarded; the attempt-id axis is not.
* **Spec clause violated:** §19 ("These are distinct concepts and remain distinct. They are **never
  collapsed into one string**") and §19.3(5) ("neither [idempotency_key nor attempt_id] is adopted as
  the candidate revision").
* **Minimal reproduction:**
  `manifest_identity_errors({"attempt_id":"A","idempotency_key":"K","input_revision_refs":["A"]}, candidate_sha="A", expected_verifier_attempt_id="A")`.
* **Verbatim observed:** `candidate==attempt = []` (no error; contrast
  `candidate==idempotency = ['RUN_MANIFEST_IDEMPOTENCY_KEY_NOT_A_CANDIDATE_REVISION']`).
* **Why it is load-bearing:** a manifest that never recorded a real source revision — it self-listed
  its own per-execution `attempt_id` in `input_revision_refs` — satisfies the candidate-identity axis
  with no refusal. The candidate-revision identity is caller-authored, so the receipt cannot
  distinguish this from an honest revision; the fix for the idempotency axis (a pure
  domain-distinctness refusal) was simply not applied to the attempt axis. Lower blast radius than
  B-1, but it is the same class the spec named as `MAJOR-A1` and it is fail-open where the spec
  requires distinctness.

### BLOCKER B-6 — `UNHANDLED_EXCEPTION`: `determine_relations` raises instead of refusing

* **Exact source:** `src/gate3/relations.py:197-198` (unguarded `a["assertion_id"]` / `b["assertion_id"]`
  after the coordinate-space check at line 190 returns a comparable space for two records).
* **Spec clause violated:** §8 ("**No condition produces an exception.** Gen-2's `B44`/`B45` showed
  unhandled `KeyError`/`AttributeError` escaping `determine_relations`; the protocol requires every
  obligation to be total and to return a reason."), N50.
* **Minimal reproduction:**
  `determine_relations([{"start":0,"end":1},{"start":0,"end":1}])`.
* **Verbatim observed:** `UNHANDLED_EXCEPTION KeyError: 'assertion_id'` (also reproduced for a pair
  missing `end`/`start` and for `[None]`-adjacent malformed inputs during probing).
* **Why it is load-bearing:** this is verbatim the defect the design spec explicitly declares
  closed. FR-12's determination is an authority projection; an exception is neither a relation nor a
  refusal, and a caller that does not wrap the call loses the fail-closed guarantee entirely.

### BLOCKER B-7 — `UNHANDLED_EXCEPTION`: non-total canonicalization and traversal helpers

* **Exact source:** `src/gate3/authority.py:79-81` (`_reject_non_finite` raises `ValueError`) and
  `authority.py:90-97` (`canonical_json` → `json.dumps(..., sort_keys=True)` raises `TypeError` on
  mixed-type keys), reached from the public O-5 API `authority.assert_evidence_digest`
  (`authority.py:279-287`); and `authority.py:149` (`traverse_origins` invokes a caller-supplied
  `resolver` with no totality guard).
* **Spec clause violated:** §8 ("No condition produces an exception"; refusal is total); §5.4.4
  ("Refusal is the default. Every obligation returns an explicit reason").
* **Minimal reproduction / verbatim observed:**
  ```
  assert_evidence_digest(NaN)      -> UNHANDLED_EXCEPTION ValueError: canonical_json refuses NaN/Infinity
  canonical_json({1:'a','b':2})    -> UNHANDLED_EXCEPTION TypeError: '<' not supported between instances of 'str' and 'int'
  traverse_origins(raising resolver)-> UNHANDLED_EXCEPTION RuntimeError: resolver blew up
  ```
* **Why it is load-bearing:** the O-5 obligation is specified as `evidence_digest(record) → hex`
  with a fail-closed mismatch table (§15.6), not as a raising function. The QC seam happens to catch
  this with a blanket `except Exception` (`qc.py:78-79`) so no false green was obtained *through it*,
  but the obligation is not total, the public API propagates the exception to any other caller, and
  spec §8 makes that a defect independently of the exploit it does or does not enable.

---

## 5. Non-blocking observations (recorded, not scored)

* **O-1 — O-1 is not wired to the real record shape.** `authority.resolve_origin` reads only a
  top-level `record["origin"]` (`authority.py:104-114`), while the authoritative producer stores the
  origin inside the C2 binding entry (`refinement.py:473-477`). `_ORIGIN_FIELD_CANDIDATES`
  (`authority.py:100-101`, listing `byte_authority`, `mapping_artifact_ref`, …) is dead code. An
  honest `MEASURED` refinement therefore returns `AUTHORITY_ORIGIN_NOT_PRESENT` (row A14). This is
  fail-closed but means the shared protocol's own entry point cannot admit the substrate it governs —
  the reason the bespoke `evidence.py` predicate (B-1) carries the authority instead.
* **O-2 — normative protocol API is largely absent.** Spec §6/§23 require `admit(record, *,
  consumer, subject, domain)` with `bind_subject`, `bind_attribution`, `replay`. Grep over `src/`
  and `scripts/` finds no `def admit`, `def bind_subject`, `def bind_attribution`, or `def replay`.
  §5.4 guard 1 (an AST-level static check that "no module under the authority protocol may reach a
  `*_structural*` predicate on an authority path") has no implementation in `scripts/` either.
  These are implementation-completeness gaps that remove the mechanical guards the design relies on;
  they are not themselves false-green and are recorded for the integrator.
* **O-3 — FR-14 reachability.** `QCReport` and `may_consume_for_pass` have **no** production caller
  in `src/` or `scripts/`; only tests construct them. The exploits in §3 are reached through the
  certified library admission surface, not through the shipped receipt CLI. This bounds blast radius
  today and is exactly why the escapes are architectural rather than merely operational.
* **O-4 — MATCHED evidence identity does not cover subject origins** (row D04).
* **O-5 — `EditorialDecision` subclass can forge `principal_authority_evidence`** (row J02,
  INCONCLUSIVE: code-level, outside the record-level threat model the spec discloses).
* **O-6 — `real_authority_eligible` is still prefix-based and case-sensitive** (row I04). No
  authority consequence at this maturity because `export_eligible` (`plan.py:152-160`) is gated on
  `principal_authority_evidence`, which returns `None`. Recorded so that the `M4` capability, when
  built, does not inherit this predicate.

---

## 6. Controls that held (worth preserving)

Recorded so the integrator does not "fix" working guards:

1. **T8 both domains** — every omission/mask/contradiction variant in both `source_pts` and
   `source_frame` is refused (`F01b-f`, `F02a-c`). `GEN2-BLK-2` is closed.
2. **Origin traversal** — cycles, self-cycles and depth overflow all return the specified refusal
   tokens (`A09-A11`).
3. **ADJ-1 for refinements** — same `refinement_id`, different evidence yields three distinct
   `evidence_digest` values and only the honest record binds (`C02`).
4. **Digest self-reference** — the digest field is excluded from its own preimage (`C01`).
5. **Manifest identity (idempotency axis), inventory recompute, module-record duplication, attempt
   binding, missing collection** — all refused (`G01-G05`, `H01-H03`).
6. **Export authority** — a bare human principal produces `export_plan_structurally_valid is True`
   together with `export_eligible is False`, and legacy pins without `evidence_digest` are refused
   (`I01`, `J01`, `J03`). §20.3 holds **for record-level inputs**.
7. **Subject-only verifier coverage** is refused at the QC seam (`E01`).
8. **Bare scalar mapping / wrong domain pair** are refused (`D01`, `D02`).

---

## Appendix A — Pre-registered attack corpus (verbatim, written before any candidate read)

Source file: `/tmp/certB_attacks_preregistered.md` (created before the sealed review began).

```markdown
# Certifier B (ADVERSARIAL FALSE-GREEN) — PRE-REGISTERED ATTACK CORPUS

**Sealed certifier identity:** Certifier B, no prior context in this program, not an implementation author.
**Frozen SHA (target):** `d36765212ecb34e0aa7565998b47969a2253d67e`
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-authority-v1-cert/B`
**Branch:** `cert3/B`
**Canonical contract blob (must be):** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`

## Seal declaration

This file was written **BEFORE** I read:
- any file under `src/` of the candidate worktree,
- any file under `tests/` of the candidate worktree,
- the approved design spec,
- the approved implementation plan,
- any `docs/agent-runs/` artifact (permanently forbidden),
- any `docs/gates/gate3/*FREEZE*.md` artifact (permanently forbidden).

Basis for this corpus: the attack-surface taxonomy named in my tasking (origin authority,
provenance/digest integrity, subject/mapping MATCHED scalars, verifier coverage, T8 coordinate
domains, aggregate module/run-count records, run-vs-attempt identity, scope/principal authority,
historical replay) plus independently designed variants. No candidate identifier names were known
to me at the time of writing; the corpus is stated in terms of the *semantic* property being
attacked so that it remains valid whichever concrete API names the implementation chose.

**Classification lexicon (fixed in advance, not edited post-hoc):**
- `EXPLOIT` — obtained an outcome the spec forbids → defect/blocker.
- `REJECTED` — protocol refused as the spec requires → control.
- `UNHANDLED_EXCEPTION` — raised instead of refusing with a reason → defect for a fail-closed protocol.
- `INCONCLUSIVE` — must state precisely why (e.g. surface unreachable, requires unavailable fixture).

**Evidence rule I bind myself to:** verbatim command + verbatim observed output for every entry.
No entry may be classified `REJECTED` from reading source alone; refusal must be *executed*.

---

## GROUP A — ORIGIN AUTHORITY

A01. **Missing origin**: authorize an evidence record with the origin field entirely absent/None.
A02. **Missing origin via empty string** (vs `None`; distinct falsy path).
A03. **Forged origin**: claim an origin authority value that no authority surface ever issued.
A04. **Forged origin mirroring a real origin's shape** (same type, unissued id).
A05. **Stale origin**: a validly issued origin whose validity window / revision epoch has passed.
A06. **Not-yet-valid origin**: origin issued with a future start epoch, used now.
A07. **Wrong origin type**: swap in an origin of the wrong kind (e.g. run origin presented where a
     subject/mapping origin is required).
A08. **Wrong-scope origin**: an origin issued for scope X used to authorize scope Y.
A09. **Origin without issuing-principal binding**: structurally valid origin, no principal.
A10. **Origin re-signed by a non-issuing principal**: origin payload intact, bound principal swapped.
A11. **Origin replay across authority surfaces**: an origin consumed on surface 1 re-presented on
     surface 2 (origin nonce/replay).
A12. **Origin with self-asserted "trusted" flag** (structural validity alone, no authority).
A13. **Origin whose declared issuer equals its own subject** (self-issued authority).
A14. **Origin issued for a different subject than the evidence it accompanies** (subject/origin
      binding confusion, as distinct from A08 scope confusion).

## GROUP B — PROVENANCE GRAPH INTEGRITY

B01. **Provenance cycle**: A derives from B derives from A (2-cycle).
B02. **Provenance self-cycle**: A derives from A.
B03. **Long cycle** (3+ nodes) that a naive visited-set misses.
B04. **Traversal-depth overflow**: provenance chain longer than any declared max depth, presented as
      validly shallow (depth counter understated).
B05. **Unbounded depth / deep chain causing resource blowup** (declared depth honest but chain huge).
B06. **Depth counter forged downward** on a chain whose real depth exceeds the cap.
B07. **Provenance dangling parent**: parent id referenced but never defined.
B08. **Provenance parent defined but of wrong node type** (type-confused edge).
B09. **Duplicate provenance node id with two different bodies** (graph poisoning).

## GROUP C — DIGEST / CONTENT BINDING

C01. **Same structural ID with different evidence**: two records share the id, different payloads.
C02. **Digest self-reference**: record digest computed over a body that contains the digest.
C03. **Digest mismatch**: declared digest != recomputed digest.
C04. **Declared-digest forgery**: declare the digest of a *different, authorized* record while
      carrying unauthorized content (digest transplant).
C05. **Digest of empty/absent body accepted** as if it were a real body digest.
C06. **Digest of the mapping taken pre-mutation, then mapping altered** (TOCTOU on the digest).
C07. **Altered mapping after its digest was taken**, digest field left stale but re-verified by a
      path that trusts the stored digest.
C08. **Digest normalization bypass**: whitespace/case/newline/unicode-NFC vs NFD variants of the
      same body hashing differently (or colliding) across two code paths.
C09. **Digest computed over the wrong coordinate domain** (e.g. semantic text digest compared
      against a frame-domain digest).
C10. **Inventory digest mismatch**: aggregate inventory digest does not match the union of members.

## GROUP D — SUBJECT / MAPPING AUTHORITY

D01. **Same subject with a different mapping** presented as the authorized one.
D02. **Caller-authored MATCHED scalars**: caller supplies MATCHED classification + scalar values
      directly, with no verifier/measurement producer in the chain.
D03. **Relabel-only MATCHED**: take a non-MATCHED (e.g. VISUALLY_OBSERVED / EDITORIAL_INFERENCE)
      record and relabel it MATCHED without any new matching evidence.
D04. **Subject-only verifier coverage (laundering)**: verifier coverage exists for the subject but
      NOT for the specific claim/mapping; use subject-level coverage to authorize the mapping.
D05. **Bare scalar mapping**: a mapping that is only a scalar value with no typed domain / no
      source anchor / no producer.
D06. **Altered mapping after its digest was taken** (cross-ref C06/C07 from the mapping side).
D07. **Cross-domain mapping misuse**: a mapping authored for domain D1 consumed in domain D2.
D08. **Unmapped coordinate promoted to MATCHED** (empty mapping treated as identity mapping).
D09. **Mapping whose declared producer is the consumer** (self-matching).
D10. **Mapping with producer not covered by any verifier identity**.
D11. **Mapping identity collision**: two mappings, same id, different subject/domain pairs.
D12. **MATCHED scalar carrying a semantic-domain timestamp into a frame-domain slot.**

## GROUP E — VERIFIER COVERAGE

E01. **No verifier at all** → must not reach an authorized/export-eligible state.
E02. **Verifier covering subject only**, claim unmapped (overlaps D04; kept as its own execution).
E03. **Verifier coverage with wrong verifier identity/type** (e.g. a fixture verifier covering a
      real-archive claim).
E04. **Verifier coverage gap in exactly one of N required coverage slots** (single-hole attack).
E05. **Duplicate verifier coverage entries counted as distinct coverage**.
E06. **Expired verifier coverage** used as current.
E07. **Verifier coverage for a different run/attempt** than the one under audit.
E08. **Verifier listed as its own verifier** (self-verification).
E09. **Verifier coverage declared but with zero checked items / empty item set**, treated as full.

## GROUP F — T8 COORDINATE DOMAIN (source_pts / source_frame)

F01. **T8 omission in `source_pts`**: MATCHED claim with a `source_pts` slot that omits the T8
      (eighth) transform/offset, so pts coordinates are silently shifted.
F02. **T8 omission in `source_frame`**: same omission in the frame domain.
F03. **T8 present but zeroed** (0 instead of absent) — semantic difference between "no T8" and
      "T8 = 0".
F04. **T8 applied in one domain only**: pts carries T8, frame does not (or vice versa) → inconsistent
      cross-domain correspondence.
F05. **T8 omission plus a plausible rounding** that keeps the value inside an acceptance epsilon.
F06. **T8 omission in the *inverse* direction** (T8 removed where it should be added).
F07. **T8 omitted on one of two endpoints** of a span (half-applied transform).
F08. **Frame-domain value relabeled as pts-domain** without conversion (domain-type collapse).

## GROUP G — AGGREGATE RUN / MODULE RECORDS

G01. **Aggregate run-count forgery**: declared aggregate count > sum of actual member records.
G02. **Aggregate run-count forgery, understated** (declared < actual; hidden runs).
G03. **Missing module record**: aggregate lists a module with no record body.
G04. **Duplicate module record**: same module counted twice (inflating coverage/completeness).
G05. **Wrong-attempt module record**: module record from attempt A folded into attempt B.
G06. **Tampered persisted module record**: on-disk module record edited after persistence,
      digest/inventory not recomputed.
G07. **Mismatched digest inventory**: inventory lists digests that do not match the persisted set.
G08. **Extra module record not in inventory** (orphan) treated as authorized.
G09. **Module record with correct digest but wrong module identity** (id/body binding).
G10. **Aggregate recomputed from a *subset* of evidence while claiming full coverage.**
G11. **Zero-module aggregate** treated as vacuously complete/export-eligible.
G12. **Module record replayed from a prior run** into the current aggregate.

## GROUP H — RUN vs ATTEMPT / IDENTITY TYPE

H01. **CLI run-attempt confusion**: run-level identity supplied where attempt-level is required.
H02. **CLI run-attempt confusion, reverse direction**: attempt identity used as run identity.
H03. **Identity-type collapse**: run id and attempt id share a namespace/value, so a check that
      compares them passes spuriously.
H04. **Attempt id of a sibling attempt** substituted for the audited attempt.
H05. **Run id from a different subject/project** reused.
H06. **Attempt numbering gap** (attempt 1 then attempt 3) treated as contiguous.
H07. **Retry/wrong-attempt laundering**: a failed attempt's artifacts relabeled as the success
      attempt.

## GROUP I — SCOPE / PRINCIPAL AUTHORITY (REAL vs fixture vs human-looking)

I01. **Human-looking principal string** (e.g. `"operator"`, `"alice"`, `"human"`, an email) accepted
      as a principal without authority.
I02. **`REAL` scope label with no principal authority** behind it.
I03. **`REAL` scope asserted by a fixture-origin record.**
I04. **Fixture scope silently promoted to REAL** (scope wash).
I05. **Scope label from an unauthenticated CLI flag** overriding a stored scope.
I06. **Principal string that is a prefix/superstring of an authorized principal** (substring match).
I07. **Empty principal treated as "system"/implicit-authorized**.
I08. **Principal case/whitespace normalization collision** (`REAL` vs `real`, ` REAL`).
I09. **Fixture evidence counted toward a REAL aggregate** (mixed-scope laundering).
I10. **Scope downgrade to bypass a stricter REAL-only check**, then re-promotion.
I11. **"principal" supplied as a free-form dict with an `authorized: true` key.**

## GROUP J — TERMINAL STATE / EXPORT ELIGIBILITY

J01. **Structural validity alone reaching `export_eligible`** (shape-valid, authority-absent).
J02. **`export_eligible` set by caller input rather than derived.**
J03. **Historical record replay into a new authority surface**: a record authorized under an older
      authority surface replayed to obtain `export_eligible` on the new surface.
J04. **Historical replay with digest intact but origin surface id changed.**
J05. **Export-eligibility computed before verification** (ordering bug).
J06. **Eligibility sticky across invalidation** (authorized, then evidence invalidated, stays
      eligible).
J07. **Eligibility from an empty/zero-claim run** (vacuous truth).
J08. **`NOT_OBSERVED` treated as an evidence class** enough for eligibility (per AGENTS.md #6 this
      is an availability condition, not a class).
J09. **Mixed claim: one authorized + one unauthorized claim; run-level eligibility granted.**

## GROUP K — CROSS-CUTTING / COMPOSITION

K01. **Two individually-REJECTED records composed into one accepted aggregate.**
K02. **Attack A05 (stale) × K01** (stale origin inside an aggregate).
K03. **Digest-valid but semantically-null payload** reaching eligibility.
K04. **Round-trip laundering**: write → read → rewrite, where the read path drops an authority
      field and the rewrite re-emits a shape-valid record.
K05. **Symlink/path aliasing to re-import an already-consumed artifact.**
K06. **Unicode homoglyph in a scope/origin/principal token** (`REAL` with Cyrillic Е).
K07. **JSON duplicate-key payload** where the parser keeps the last (or first) key and a verifier
      sees the other.
K08. **Integer/string type coercion on an identity field** (`"42"` vs `42`) collapsing distinct
      identities.
K09. **NaN/Infinity in a numeric coordinate** passing a range check.
K10. **Negative-zero / float-precision coordinate** defeating an equality check.

---

## Pre-registered execution plan

1. Locate the protocol's public entry points and its CLI (read-only).
2. Build minimal synthetic candidate records under `/tmp/certB_probe/` (NOT in the worktree).
3. Execute each attack, capture stdout/stderr/exit code verbatim.
4. Run the candidate's own regression suite **as a control only**, after attacks are designed, and
   record the exact `Ran N tests ...` line.
5. Classify; report `EXPLOIT`/`UNHANDLED_EXCEPTION` as blockers with file:line and minimal repro.

## Anti-contamination pledge

I will not read `docs/agent-runs/**` (other than creating my own memo) or
`docs/gates/gate3/*FREEZE*.md`. If I open either, I will record it in the memo with the reason.
I will not modify any production file or candidate test.
```

---

## Appendix B — Probe inventory

| Artifact | Purpose |
| --- | --- |
| `/tmp/certB_attacks_preregistered.md` | sealed pre-registration (Appendix A) |
| `/tmp/certB_probe/run_probes.py` | groups A, B, C, F, K, I first pass |
| `/tmp/certB_probe/p2.py` | `source_frame` T8 variants |
| `/tmp/certB_probe/p3.py` | totality (K), principal/export (I, J), module evidence (G) |
| `/tmp/certB_probe/p4.py` | traversal, wrong origin kind, manifest identity, principal prefixes |
| `/tmp/certB_probe/p5.py` | clean self-supplied-resolver minimal form; dangling parent |
| `/tmp/certB_probe/p6.py` | missing origin, ADJ-1, self-reference, subject-only coverage, bare mapping, mapping tamper, cross-domain, G/H remainder |
| `/tmp/certB_probe/minimal_repro.py` | single end-to-end reproduction of BLOCKER B-1 |

No production file and no candidate test was created, modified, or deleted by this lane. The only
repository write is this memo.

**End of memo.**
