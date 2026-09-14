# L09 — QC Verifier Coverage (FR-14)

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run | `run-20260914-gate3-selected-implementation-v1` |
| Lane | `L09-qc-verifier-coverage` |
| Kind | Read-only discovery (RED design + coverage audit) |
| Branch | `disc/L09-qc-verifier-coverage` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/L09-qc-verifier-coverage` |
| Base SHA | `ce4208037ea50c04984562f5e91af4e64a9f2ae2` (verified `git rev-parse HEAD`, tree clean at start) |
| Write mode | Memo only; no production/test/schema edit |
| FR scope | FR-14 (MAJOR) — complete technical-QC verifier coverage |

## 2. Scope / question

1. What "deterministic support items" does technical QC consume — enumerate exactly.
2. Per item: is it independently admissibly verified before contributing to a technical PASS?
3. Can a technical QC report PASS today with ONE verified plus ONE unverified support? Prove empirically.
4. Can synthetic/structural evidence create editorial authority or production eligibility via the QC path?
5. What are the exact FR-06 attestation-representation and FR-10 schema-shape dependencies of `qc.py`?

Out of scope: any repair. No nested delegation, no network, no repo writes.

## 3. Authority read (FR-14 verbatim)

`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:132-136`:

> ### FR-14 — Complete technical-QC verifier coverage
> **Severity:** MAJOR
> **Affected:** `qc.py`, `evidence.py`, verifier/QC schema/tests.
> **Required result:** every deterministic support item consumed for technical PASS is independently admissibly verified.
> **Acceptance:** one verified plus one unverified support cannot PASS; fully verified support can; synthetic editorial authority remains blocked.

Binding frozen rules (`:38-40`): "technical and editorial QC remain distinct"; "synthetic human structural testing does not create real editorial authority"; "no production eligibility from synthetic or merely REAL-scoped structural records."

Binding dependency (`:169`): "**FR-06 and FR-10 precede FR-14.**"

Reconciliation root defect (`reference/FINAL_RECONCILIATION.79b8b526.md:341-346`):

> **Root defect:** A can PASS technical QC when only one supporting ref intersects verifier-attested subjects while other consumed evidence remains unverified.
> **Remedy:** bind evidence per check or require complete consumed-support coverage; every support item contributing to PASS must be admissibly covered by an `AGREE`, independent verifier attestation.
> **Acceptance test:** one verified + one unverified support cannot PASS; full verified support can; editorial synthetic QC remains blocked.
> **Dependency:** FR-06 verifier; FR-10 schemas.

State board: `docs/agent-runs/.../ledger.md:118` records FR-14 as `PLANNED` with no RED/writer/integration SHA — consistent with the defect being live at base.

## 4. Observed current behavior

### 4.1 Support-item enumeration (exact, from code + schema)

Technical QC consumes exactly **two** structural surfaces. There is no per-check evidence binding.

| # | Support item | Where consumed | Where produced | Currently independently admissibly verified? | Gap |
| --- | --- | --- | --- | --- | --- |
| S1 | `supporting_evidence_refs[i]` — a claimed deterministic subject ref (normally a `refinement_id`) | `qc.py:19` — `set(att["subject_assertion_refs"]) & set(self.supporting_evidence_refs)`; projected at `qc.py:23-24` | `refinement.refine()` → `refinement_id` (`refinement.py:55`); attestation subject list built at `verify.py:30` | **NO — only ONE of N needs to intersect.** Any member not in `subject_assertion_refs` is never checked | **FR-14 primary defect** |
| S2 | `checks[i]` — three keys only: `check`, `result`, `evidence_class` | `qc.py:8-11` (validates `result` ∈ PASS/FAIL/NOT_RUN, `evidence_class` canonical, technical ⇒ `MEASURED`), `qc.py:16-17` | test fixtures / future Task-36 QC producer | Shape-validated but **not bound to any evidence ref at all** — no `evidence_ref` key exists | Secondary: the "bind evidence per check" remedy option is unimplemented |

Deterministic-admissibility machinery exists but is **orphaned from the QC path**:

- `evidence.py:19` `may_consume_for_pass(r,a,*,source_content_digest=None)` requires `evidence_class ∈ (MEASURED,MATCHED)`, `method_kind == "deterministic"`, `replay_availability == "replayable"`, `attestation_covers(...)`, `agreement == "AGREE"`, `independent_of_producer is True`. It is **called from nowhere in `src/` or `scripts/`** (`grep -rn may_consume_for_pass src/ scripts/` → only its definition).
- `evidence.py:16` `attestation_covers(a,r,source_content_digest)` — the per-item coverage predicate FR-14 needs — is also uncalled in production code.
- `qc.py:19` substitutes a **set intersection** for that predicate. This is the exact mechanism the reconciliation names.

Related surfaces (checked, not part of S1/S2):

- `qc.py:11` — technical scope rejects non-`MEASURED` check classes ⇒ `EDITORIAL_INFERENCE` cannot ride a technical check. **ENFORCED.**
- `qc.py:15` — `qc_scope == "editorial"` returns `BLOCKED` unconditionally. **ENFORCED.**
- `qc.py:18` — `is_verifier_produced` gates a fabricated `{agreement, independent_of_producer}` dict. **ENFORCED.**
- `bare_pass_is_insufficient` (`qc.py:26`) is also uncalled in `src/`/`scripts/`.
- `QCReport` carries no `production_eligible` / `real_authority_eligible` / maturity field; status vocabulary is DRAFT/REVISE/BLOCKED/PASS only.

### 4.2 Exact commands run

```
cd <worktree> && git rev-parse HEAD                        # ce4208037ea50c04984562f5e91af4e64a9f2ae2
cd <worktree> && PYTHONPATH=src python3 -m unittest \
  tests.gate3.test_qc tests.gate3.test_evidence \
  tests.gate3.test_verify tests.gate3.test_m3_end_to_end  # Ran 8 tests ... OK  (baseline green)
cd <worktree> && PYTHONPATH=src python3 /tmp/l09_probe_fr14.py
cd <worktree> && PYTHONPATH=src python3 /tmp/l09_probe_fr14_red.py
```

Probes live **only** under `/tmp` (never in the repo): `/tmp/l09_probe_fr14.py`, `/tmp/l09_probe_fr14_red.py`.

### 4.3 OBSERVED probe output — one verified + one unverified CAN PASS

`/tmp/l09_probe_fr14.py` (real fixture → real refinement → real verifier attestation, `agreement=AGREE`):

```
attestation agreement      : AGREE
attestation subjects       : ['ref_26e0ded0a1cd79a5']
is_verifier_produced(att)  : True

--- Q-A: ONE verified + ONE unverified support ---
supporting_evidence_refs   : ['ref_26e0ded0a1cd79a5', 'support_unverified_0001']
verified subset            : ['ref_26e0ded0a1cd79a5']
unverified subset          : ['support_unverified_0001']
status                     : PASS
to_record edit_qc_status   : PASS
PROBE-A RESULT             : DEFECT_REPRODUCED (PASS with unverified support)

--- Q-A2: growth control, MANY unverified + ONE verified ---
n_support=10 n_verified=1 -> status: PASS

--- Q-A3: ALL unverified (negative control) ---
status                     : BLOCKED

--- Q-B: fabricated self-declared attestation ---
status                     : BLOCKED

--- Q-C: synthetic EDITORIAL_INFERENCE in technical scope ---
raised ValueError          : technical qc must measured

--- Q-D: editorial scope ---
editorial status           : BLOCKED

--- Q-E: may_consume_for_pass on the UNVERIFIED support record ---
may_consume_for_pass(unverified, att) : False
may_consume_for_pass(verified,   att) : True
```

Decisive: Q-E shows the orphaned admissibility predicate **already returns `False`** for the unverified support, yet Q-A shows the report still returns `PASS` — the verdict is simply not consulted. The `PASS` is not an artifact of a weak predicate; it is an unwired one.

### 4.4 OBSERVED probe output — RED failure mode, oracle non-vacuity, positive case

`/tmp/l09_probe_fr14_red.py`:

```
=== RED #1: one verified + one unverified CANNOT technical-PASS ===
  required assertion : status != 'PASS'
  observed status    : PASS
  RED#1 outcome      : ASSERTION FAILED -> RED#1 FAILED: unverified support reached PASS

=== RED #2: n unverified + 1 verified must still not PASS ===
  n_unverified=1   status=PASS
  n_unverified=5   status=PASS
  n_unverified=50  status=PASS

=== ORACLE: strict per-item coverage on the same records ===
  strict(all-verified)   : True
  strict(1 ver + 1 unver): False
  strict(no support)     : False

=== POSITIVE CASE: fully verified support CAN pass (post-fix must stay true) ===
  attempt-2 agreement    : AGREE subjects: ['ref_26e0ded0a1cd79a5', 'ref_f6b7ffcd98fd2002']
  fully-verified status  : PASS
  strict(fully verified) : True
```

The oracle column proves the required assertion is satisfiable on the *same* records (not vacuous), and the positive case proves full coverage PASSes both today and under strict coverage — so the FR-14 fix is a strict tightening that must not regress the honest path.

### 4.5 Schema admits the defective PASS (FR-10 boundary)

```
schema validate(defective PASS record): []
schema validate(PASS, no att ref)     : ["$: missing required 'verifier_attestation_ref'"]
schema validate(PASS, empty support)  : []
```

`schemas/gate3/qc_report.json:4-26` conditionally requires only `verifier_attestation_ref` when `qc_scope=technical ∧ edit_qc_status=PASS`. It cannot express "every `supporting_evidence_refs` member is attestation-covered", and it does not require `supporting_evidence_refs` to be non-empty. A persisted one-verified-plus-one-unverified PASS record therefore validates.

## 5. Gap analysis

**G1 (primary, FR-14 owner = `qc.py:19`).** `QCReport.status` uses set *intersection* where complete *coverage* is required. Formally: PASS is issued when `∃ s ∈ supporting_evidence_refs : s ∈ attestation.subject_assertion_refs`, but FR-14 requires `∀ s ∈ supporting_evidence_refs : admissible_cover(s, attestation)`. Unbounded unverified support can ride one legitimate subject (proved: n=50 still PASS).

**G2 (secondary, same hunk).** No per-check evidence binding: `checks[i]` cannot name the evidence it consumed (`qc.py:8-11` admits no `evidence_ref` key), so the reconciliation's first remedy option is structurally unavailable and the counting of "consumed support" rests entirely on `supporting_evidence_refs`.

**G3 (interface).** `qc.py` never imports or calls `may_consume_for_pass` / `attestation_covers`; it re-implements a weaker test inline. Any fix must not duplicate a third admissibility dialect. Note `may_consume_for_pass` needs the support **record** (for `method_kind`/`replay_availability`) and the source digest, neither of which `QCReport` currently receives — this is a real interface-shape decision, not a one-line change (see §7).

**G4 (FR-10 boundary, not FR-14-owned).** The QC schema cannot express coverage; a schema-level fix belongs to the FR-10/schema owner (`schemas/gate3/qc_report.json`), and FR-10 precedes FR-14.

**G5 (positive, no gap).** Technical/editorial separation holds: `qc.py:11` (technical ⇒ `MEASURED`), `qc.py:15` (editorial ⇒ `BLOCKED`), `qc.py:18` (attestation must be verifier-produced). Editorially-classed evidence cannot reach a technical check, and no QC status confers production eligibility. Confirmed empirically (§4.3 Q-B/Q-C/Q-D, §4.6).

### 4.6 Synthetic editorial authority / production eligibility via QC (question 4)

Cited code:

- `qc.py:15` — editorial scope is unconditionally `BLOCKED`; no editorial PASS exists.
- `qc.py:11` — a technical check may only carry `evidence_class == "MEASURED"`, so `VISUALLY_OBSERVED`/`AUDIO_OBSERVED`/`EDITORIAL_INFERENCE` cannot contribute to a technical PASS.
- `qc.py:18` — `is_verifier_produced(self.verifier_attestation)` (`evidence.py:7-14`) rejects caller-authored agreement/independence claims.
- `editorial.py:13` — `real_authority_eligible` requires `principal_kind == "human"` **and** `fixture_scope is None`; a `SYNTHETIC_HUMAN` decision is never real-authority eligible. `editorial.py:7` rejects model/tool principals outright.
- `attestation.py:4` — fixture attestations hard-code `production_eligible: False`, `real_authority_eligible: False` and require `fixture_scope == "SYNTHETIC_FIXTURE"`.
- `qc.py` exposes no `production_eligible`/`maturity`/`export` field anywhere in `status` or `to_record`.

Observed: synthetic decision `real_authority_eligible: False`; fixture attestation `production_eligible: False`, `real_authority_eligible: False`; `MODEL` principal → `ModelToolPrincipalError`; editorial report → `BLOCKED`. **No synthetic/structural path to editorial authority or production eligibility was observed through the QC path.** This is the one FR-14 acceptance clause that already holds at base; the RED design must keep it true (regression guard, not a repair).

## 6. RED test design

All three designs target the existing in-scope file `tests/gate3/test_qc.py` (currently only 5 lines / 2 tests). Existing tests must not be weakened; add, do not modify. Per contract §8 each is authority-derived and must be observed failing **before** any implementation.

### R1 — one verified + one unverified cannot technical-PASS (primary)

- **File / function:** `tests/gate3/test_qc.py` → `TestQC.test_one_verified_plus_one_unverified_support_cannot_pass`
- **Setup:** build a real fixture (`generate_fixture("cfr_4s_shape", d, out_name="a.mp4")`), parse it, `refine(..., stream_index=0, source_content_digest=o["sha256"])`, then `run_verification(evidence_dir=d, subjects=[r], container_path=o["path"])` to obtain a genuine `AGREE` attestation; read `verified = r["refinement_id"]`.
- **Act:** `QCReport("q1","a1","technical",[{"check":"T1","result":"PASS","evidence_class":"MEASURED"}], supporting_evidence_refs=[verified, "support_unverified_0001"], verifier_attestation=att)`.
- **Assertion:** `self.assertNotEqual(report.status, "PASS")` (and `self.assertNotEqual(report.to_record()["edit_qc_status"], "PASS")`).
- **Pre-fix failure mode (OBSERVED):** `AssertionError: 'PASS' == 'PASS'` — actual `status` is `PASS` with an unverified support attached. Reproduced in `/tmp/l09_probe_fr14_red.py` RED #1; identical record shape reproduced in `/tmp/l09_probe_fr14.py` Q-A.

### R2 — unverified support cannot be diluted by verified volume (defeats "count" fixes)

- **File / function:** `tests/gate3/test_qc.py` → `TestQC.test_support_coverage_is_per_item_not_majority`
- **Setup:** as R1; `refs = [verified] + [f"unv_{i}" for i in range(9)]`.
- **Assertion:** `self.assertNotEqual(QCReport(...).status, "PASS")`.
- **Pre-fix failure mode (OBSERVED):** `status == PASS` at n=1, 5 and 50 (`/tmp/l09_probe_fr14_red.py` RED #2). Guards against a majority/quorum implementation of FR-14.

### R3 — positive case: fully verified support CAN pass (anti-overfit)

- **File / function:** `tests/gate3/test_qc.py` → `TestQC.test_fully_verified_support_can_pass`
- **Setup:** as R1 but two genuine refinements (`(0,50)` and `(25,50)`), verified together via `run_verification(subjects=[r, r2], ...)`; `att2["agreement"] == "AGREE"` with two subjects.
- **Assertion:** `self.assertEqual(QCReport(..., supporting_evidence_refs=list(att2["subject_assertion_refs"]), verifier_attestation=att2).status, "PASS")`.
- **Pre-fix behaviour (OBSERVED):** already `PASS`; must remain `PASS` post-fix. `strict(fully verified): True` in the probe oracle shows the tightened rule preserves it.

### R4 — synthetic editorial authority stays blocked (regression guard)

- **File / function:** `tests/gate3/test_qc.py` → `TestQC.test_synthetic_editorial_authority_remains_blocked`
- **Setup/assertions:** (a) `QCReport(qc_scope="editorial", ...)` → `BLOCKED`; (b) a technical report whose check carries `evidence_class="EDITORIAL_INFERENCE"` raises `ValueError`; (c) `EditorialDecision(..., "SYNTHETIC_HUMAN", ..., fixture_scope="SYNTHETIC_FIXTURE").real_authority_eligible is False`; (d) `build_fixture_attestation(...)["production_eligible"] is False`.
- **Pre-fix behaviour (OBSERVED):** already holds; must hold post-fix. No RED here — it is a non-regression lock so an FR-14 repair cannot loosen scope separation.

### 6.1 OBSERVED failure text (R1/R2, current base SHA `ce42080`)

```
  required assertion : status != 'PASS'
  observed status    : PASS
  RED#1 outcome      : ASSERTION FAILED -> RED#1 FAILED: unverified support reached PASS
  n_unverified=1   status=PASS
  n_unverified=5   status=PASS
  n_unverified=50  status=PASS
```

## 7. Write-collision file list

FR-14's affected set is `qc.py`, `evidence.py`, verifier/QC schema/tests, but both files are shared. Exact scoping for the eventual writer:

**`src/gate3/qc.py` — shared with FR-15** (`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:140` lists `qc.py` under FR-15; `:170` makes FR-14 precede FR-15).

- `QCReport.status` (`qc.py:13-21`) — the FR-14 fix target; **this exact property is also FR-15's technical-QC endpoint**. FR-15 must consume the tightened result, not fork a second status.
- `QCReport.__post_init__` (`qc.py:6-12`) — shared if per-check `evidence_ref` binding (G2) is implemented; touches check-shape validation that FR-15's Task-36 producer feeds.
- `QCReport` field list + `to_record()` (`qc.py:5`, `:22-25`) — interface change if the support records/digest must travel with the report (G3); this changes the FR-15 call site.
- `bare_pass_is_insufficient` (`qc.py:26`) — currently uncalled; no collision, but do not repurpose.

**`src/gate3/evidence.py` — shared with FR-01/03/06** (`:56`, `:68`, `:86`).

- `may_consume_for_pass` (`evidence.py:19-20`) — FR-14's natural coverage predicate; concurrent with FR-06's attestation work. Prefer **consuming** it unchanged over editing it.
- `attestation_covers` (`evidence.py:16-17`) — per-item coverage predicate; FR-06 owns attestation binding semantics (`named_input_digest`/subject identity). A semantic change here would silently re-scope FR-01/FR-06.
- `is_verifier_produced` (`evidence.py:7-14`) — FR-06's representation gate; **do not touch from FR-14**.
- `VERIFIER_PROVENANCE_FIELDS` / `A10_REQUIRED_FIELDS` (`evidence.py:3-5`) — FR-06-owned frozen shape.
- `may_consume_for_binding` (`evidence.py:18`) — FR-01/FR-03 territory; outside FR-14.
- `method_kind_of` (`evidence.py:6`) — shared read-only helper.

**`schemas/gate3/qc_report.json` — shared with FR-10/FR-15.** G4 (coverage/non-empty `supporting_evidence_refs`) is an FR-10-owned shape change; `:4-26` conditional block. Must not be edited by the FR-14 writer (FR-10 precedes FR-14).

**Tests.** `tests/gate3/test_qc.py` is exclusive to FR-14. `tests/gate3/test_verify.py`, `test_m3_end_to_end.py` are FR-06/FR-15 surfaces — FR-14 RED belongs in `test_qc.py` only.

**Exact dependency interfaces (question 5).**

`qc.py` → FR-06 attestation representation, consumed keys only:

| `qc.py` site | Attestation key (frozen by FR-06) | Requirement |
| --- | --- | --- |
| `qc.py:12` | `attestation_id` (via `is_verifier_produced`) | set `verifier_attestation_ref`; requires the 9 `VERIFIER_PROVENANCE_FIELDS` + `A10_REQUIRED_FIELDS` + `independent_of_producer` per `evidence.py:3-14` |
| `qc.py:18` | full shape | `is_verifier_produced` must be `True` |
| `qc.py:19` | `subject_assertion_refs` | currently only **needs one** to intersect; FR-14 needs it to cover **all** supports |
| `qc.py:20` | `agreement`, `independent_of_producer` | `AGREE` and `True` |

FR-06 note: `verify.py:22-30` emits per-subject `observations[i]["refinement_id"]`, so per-item coverage **could** be evaluated from the frozen attestation, but the observation objects carry re-derivation facts only — they do **not** carry `evidence_class` / `method_kind` / `replay_availability` / the source digest context needed by `may_consume_for_pass`. Any strict-coverage fix must therefore either (a) pass support records + source digest into QC (interface change, collides with FR-15), or (b) restrict QCReport to `subject_assertion_refs` equality plus an explicit per-item admissibility input. This is the single most important unresolved interface decision for FR-14 and should be routed to the FR-06/FR-10 owners before a writer lane starts.

`qc.py` → FR-10 schema shapes: `to_record()` (`qc.py:22-25`) must emit exactly Appendix-A.9's key set; `qc_report.json:64-71` requires `report_id, artifact_id, qc_scope, edit_qc_status, checks, supporting_evidence_refs` with `additionalProperties:false` (`:3`) and the `allOf/if/then` PASS conditional (`:4-26`). The current `to_record` omits `verifier_attestation_ref` when blocked (`qc.py:24`) — correct, since the schema requires it only on PASS.

## 8. Candidate-B observations

Per the adoption matrix (`:144-159`) and the FR-14 dependency line, B contributes only "adapted digest/subject/stream checks [that] may strengthen upstream identity only" — no B code path should be adopted for FR-14 itself. No B artifact was inspected beyond the reconciliation's own statement; no independent B source review was performed in this lane (**NOT_OBSERVED**). Nothing in B bears on the `qc.py:19` intersection-vs-coverage defect, which is a Candidate-A defect.

## 9. Risks / NOT_OBSERVED

- **R-1:** The full Task-36 chain does **not** currently reach technical QC — `tests/gate3/test_m3_end_to_end.py` (14 lines) never constructs a `QCReport`, and no test outside `test_qc.py` references it. So an isolated `QCReport` unit RED is the only executable surface today; end-to-end RED is blocked until FR-15 lands. This does not weaken R1/R2, which use a *real* attestation from a real fixture.
- **R-2:** Interface ambiguity (G3) — whether QC receives support records/digest is unsettled. A writer that picks option (b) without owner sign-off could satisfy R1/R2 with a weakened predicate while leaving unverified supports consumable elsewhere.
- **R-3:** Any fix that counts rather than covers would pass R1 but fail R2 — both must be integrated.
- **R-4:** The schema half of the defect (G4) is FR-10-owned; a runtime-only fix leaves persisted defective PASS records schema-valid.
- **R-5:** `__pycache__` directories exist under `src/gate3/` and `tests/gate3/` (untracked build residue, observed by `grep`/`ls`); not touched, not committed.
- **NOT_OBSERVED:** runtime certification RT-01–RT-04; protected/archive media; provider/model inference; real human editorial QC; production render/export; Candidate-B source at SHA `5a983d14`; target-Mac execution. These were not run and are not authorized for this lane.
- **NOT_OBSERVED:** no independent verification of a post-fix GREEN exists in this lane — this lane proves RED only.

## 10. Handoff

| Field | Value |
| --- | --- |
| Status | Discovery complete; FR-14 `RED_PROVEN`-equivalent evidence produced (RED not yet committed to a test file — read-only lane) |
| Verdict | **FR-14 confirmed live at `ce42080`**: technical QC can PASS with 1 verified + N unverified support (N up to 50 observed); synthetic editorial authority remains blocked at base |
| Primary defect site | `src/gate3/qc.py:19` (intersection where complete coverage is required) |
| Orphaned machinery | `src/gate3/evidence.py:16` `attestation_covers`, `:19` `may_consume_for_pass` — correct predicates, zero production callers |
| Secondary | per-check evidence binding absent (`qc.py:8-11`); schema cannot express coverage (`qc_report.json:4-26`, FR-10-owned) |
| RED designs ready | R1 (one-verified-plus-one-unverified), R2 (volume dilution), R3 (positive fully-verified PASS), R4 (synthetic/editorial non-regression) in `tests/gate3/test_qc.py` |
| Blocking interface decision | Does FR-14 pass support records + source digest into QC, or bind per check? Needs FR-06/FR-10 owner ruling before a writer lane starts (§7, R-2) |
| Ordering | FR-06 and FR-10 precede FR-14 (contract `:169`); FR-14 precedes FR-15 (`:170`) |
| Changed paths | lane memo only |
| Blockers | None for this discovery lane |
