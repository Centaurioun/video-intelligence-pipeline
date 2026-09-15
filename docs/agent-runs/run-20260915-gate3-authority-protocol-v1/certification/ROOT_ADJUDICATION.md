# Root Certification Adjudication — Gen-3 Authority Protocol

**Frozen SHA certified:** `d36765212ecb34e0aa7565998b47969a2253d67e`
**Terminal state:** `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED`

This adjudication follows the owner's §38 (union findings **by evidence**, never by vote; a single
substantiated load-bearing blocker defeats certification; unsupported/speculative claims are not
blockers) and §39 (a substantiated load-bearing blocker in the **same authority/provenance class the
approved architecture was meant to close** ⇒ **STOP**; do not patch automatically; do not begin another
remediation generation; preserve evidence and return for architectural adjudication).

## 1. Sealed-certifier identity verification

Each certifier ran in its own worktree branched from the frozen SHA and produced exactly one docs-only
memo commit. Root verified each commit's memo blob byte-for-byte against the preserved copy.

| Certifier | Branch | Memo commit | Frozen SHA | Docs-only over candidate | Memo blob (certifier = preserved) | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| **A** AUTHORITY / SPEC | `cert3/A` | `fde6325` | verified | empty `src tests schemas scripts` diff | `ab83f384ea48…` = `ab83f384ea48…` | `BLOCKERS` |
| **B** ADVERSARIAL FALSE-GREEN | `cert3/B` | `628eb84` | verified | empty diff | `550ec1f6bb80…` = `550ec1f6bb80…` | `BLOCKERS` |
| **C** INTEGRATION / COMPLETENESS | `cert3/C` | `b9b901c` | verified | empty diff | `50a706c9b8e4…` = `50a706c9b8e4…` | `BLOCKERS` |

All three were fresh contexts, none was an implementation writer or reviewer, and all three certified
exactly the same SHA. B pre-registered its attack corpus before reading any candidate source
(Appendix A of its memo). Sealing was self-reported as respected by all three; no certifier read
another's memo or the run ledger.

## 2. Union of findings, adjudicated by evidence

Root independently reproduced each load-bearing claim against the frozen SHA. Status vocabulary:
`SUBSTANTIATED-LOAD-BEARING` / `SUBSTANTIATED-OBSERVATION` / `NOT-SUBSTANTIATED` /
`CHARACTERIZED-LIMITATION`.

### 2.1 `SUBSTANTIATED-LOAD-BEARING` — same authority/provenance class the architecture was meant to close

**A-B1 = B-1 — MATCHED origin resolution is caller-authored.**

* **Finding.** `src/gate3/evidence.py:155-158` resolves a MATCHED record's origins from
  `r.get("_origin_resolver")` and `r.get("_admitted_mapping_digests")` — **read from the record
  itself** — and passes them as the authority table to `matched_support_authority`.
* **Governing authority.** Design spec **§7.1**: *"An origin is never a caller-authored authority
  boolean. The `Origin` object carries `(kind, ref, resolved_digest, resolved_at_consumer_time)`;
  `resolved_digest` is computed **by the consumer during resolution**, never read from the record."*
  Also spec §10.1/§10.2, §5.2/R-4, §5.4(2)/§6, and Global Constraint 6 ("no caller-provided
  table/digest/stream may independently manufacture authority").
* **Root reproduction (real verifier-produced fixture, no fabricated attestation).**
  Starting from the exact `GEN2-BLK-1` nine-scalar fabrication bound to real bytes:
  * without a self-supplied resolver → `matched_support_authority.admitted == False` (refused);
  * with the record supplying its own `_origin_resolver` whose `subject_origins` point at
    **`/nonexistent/a.mp4`** and **`/nonexistent/b.mp4`** →
    `admitted == True`, `may_consume_for_pass == True`, **`QCReport.status == 'PASS'`**.
  The subject-origin byte paths are **never re-measured**; only the caller's string keys are compared.
* **Why this is the decisive blocker.** The approved plan's stated Goal was to close *"the certified
  recurring authority class (`GEN2-BLK-1`, `GEN2-BLK-2`, `GEN2-BLK-3`, `ADJ-1`)"*. `GEN2-BLK-1` is
  precisely **caller-authored MATCHED authority**. The submitted candidate still admits it, with the
  caller supplying the whole origin proof. **This is the same class the architecture was built to
  close**, and it is not a local defect: the spec does not specify where a MATCHED consumer is
  supposed to obtain its origin resolver if not from the record, so any fix is an **architectural
  decision**. Per §39 the root must **not** patch it.
* **Note on provenance of the defect.** The caller-supplied resolver is what the **approved
  implementation plan** itself specifies (Task 8 Step 3). The plan therefore **contradicts the
  binding spec** on an authority rule. Under the standing authority order the spec wins and the
  conflict must be escalated, not silently reinterpreted.

### 2.2 `SUBSTANTIATED-LOAD-BEARING` — further authority/escalation defects

| ID | Finding (file:line) | Root reproduction | Governing clause |
| --- | --- | --- | --- |
| **A-B4** | Plan pin identity is compared but never **recomputed** (`src/gate3/plan.py:101-108`) | Mutate the pinned evidence, recompute a self-consistent `evidence_digest`, and pin that same value → `EditPlanRevision(...)` **constructs successfully** with the plan digest covering a forged identity | spec §16.2 ("On consumption, the consumer **RECOMPUTES** … a mismatch refuses"), §15.5, §15.6, negatives `N13`–`N15` |
| **A-B2** | Verifier coverage is **presence-only** (`src/gate3/qc.py:60-86`): observations are filtered by `refinement_id` and by `observed_evidence_ref` being a *64-character string*; the recomputed `identity` is **never compared** to the declared ref | An attestation carrying `observed_evidence_ref = "z"*64` (not the item's identity) is accepted; two distinct evidence identities sharing one subject key with a single observation still reach `PASS` | spec §12.1 G (O-3), §13.2 item 3, negative `N30` |
| **B-4** | Receipt success derives from the **self-declared `outcome` token**; `returncode` is never cross-checked (`src/gate3/runmanifest.py:207-214`, `:251-252`) | After recomputing the record digest and the collection digest, a record `{executed:True, returncode:1, outcome:"PASS"}` yields `modules_passed: 2`, `failures: []`, `module_execution_errors: []` | spec §17.2(2)/§17.5 |
| **C-B1** | The permanent `§28` run/receipt negatives are **over-determined**: `N34`–`N44` assert only `assertTrue(errs)` and refuse for `MODULE_EXECUTION_EVIDENCE_ABSENT` (because `module_execution=None`) rather than the reason they name (`PASS_COUNT_NOT_ATTRIBUTABLE`, `MODULE_EXECUTION_DUPLICATE_RECORD`, `MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY`, `MODULE_EXECUTION_RECORD_DIGEST_MISMATCH` — those literals occur **0 times** in `tests/gate3/**`) | Root deleted **both** the duplicate-record check and the record-level `record_digest` check from `runmanifest.py` → **`Ran 870 tests … OK (expected failures=2)`**, i.e. two production checks are removable with the entire certification corpus green | plan Task 18 Step 4 ("Every control must assert a specific refusal path"), spec §28, owner's §9 no-vacuous-tests mandate |

### 2.3 `SUBSTANTIATED-OBSERVATION` (real, non-load-bearing or escalated as design questions)

| ID | Finding | Root status |
| --- | --- | --- |
| **B-6** | `determine_relations([{"start":0,"end":1},{"start":0,"end":1}])` → **`KeyError: 'assertion_id'`** (`src/gate3/relations.py:197-198`) | Reproduced. This is the `B44`/`B45` totality class the spec §8 declares closed, but `determine_relations` currently has **no production caller**, so no authority escape follows today. |
| **B-7** | Public protocol APIs are **not total**: `assert_evidence_digest` raises `ValueError` on a NaN field; `canonical_json({1:'a','b':2})` raises `TypeError`; `traverse_origins` propagates a raising resolver (`RuntimeError`) | Reproduced 3/3. Spec §8 / §5.4.4 require total refusal with a reason. `qc.py` catches some of these, so no false green was reachable through the QC path. |
| **B-5** | `manifest_identity_errors` accepts a manifest that self-lists its `attempt_id` as the candidate revision (`src/gate3/receipt.py`) | Reproduced. This is the residual **already disclosed** by the Task-20 lane and ruled R-P12: closing it needs a distinct revision-identity field, i.e. a **frozen `run_manifest.json` shape change** that this epoch is not authorized to make. |
| **B-3 / A-Q14** | Mapping admission accepts a declared `digest == sha256(mapping_id)` while it differs from the recomputed evidence digest (`src/gate3/mapping.py:264-295`); A and B reproduce a cross-space `DUPLICATE` licensed on that form, and B additionally shows it can hide post-digest tampering of `params` | Reproduced. Root **already flagged this exact divergence** in ruling R-P18 and in the freeze's NOT_OBSERVED section: spec §11.1 says the artifact's existing `digest` **is** its `evidence_digest` ("one digest, not two"), while frozen production (`render_adapter.py`) sets `MappingArtifact.digest` to the rendered-output byte digest. §11.2/§11.3 hold in substance, but **A and B independently judge the identity-address form a weakening of §11.1** and the fixture layer uses it as "honest". Escalated. |
| **A-B3** | Historical records lacking `evidence_digest` keep full binding/QC authority (`refinement.py:353-364`, `qc.py:81-83`); only `assert_evidence_digest` refuses absence, and no authority path calls it | Reproduced as an observation. Spec §24.2 requires fail-closed migration for records lacking the new binding; whether the pre-existing `is_binding_eligible` (a Gen-2 surface) counts as a "new binding surface" is a **spec-interpretation question** for the adjudicator. Interacts with the already-substantiated O-5 absence gap (B-2). |
| **B-2** | Deleting `evidence_digest` from an otherwise-complete MATCHED record still reaches `PASS` — absence short-circuits O-5 | Reproduced as an observation; same root as A-B3. |

### 2.4 `NOT-SUBSTANTIATED`

None. Every blocker reported by A, B and C that the root attempted was reproduced. The root found no
certifier claim to be speculative or unsupported, and therefore had nothing to discard under §38.

## 3. Controls that held (must not be "fixed" during any remediation)

Root-confirmed as genuinely closed and independently confirmed by the certifiers:

* **T8 in both binding domains** — omission, requirement-masking and contradicted-reorder-fact
  variants are refused in **`source_pts` and `source_frame`** alike; the change is presence-only and
  does not import retained enumeration into `source_pts`. (`GEN2-BLK-2` genuinely closed.)
* **Origin traversal** — cycles, self-cycles and depth-overflow are refused.
* **ADJ-1 for refinements** — one `refinement_id`, three different evidences → three distinct
  `evidence_digest`s; only the honest one binds. Digest self-reference is structurally excluded.
* **Mapping/FR-12** — bare scalar mappings, wrong domain pairs, forged 64-hex digests and recomputed
  `unverified` statuses are all refused; `validate_hop` recomputation is genuinely load-bearing
  (`GEN2-BLK-3` closed for the reachable path).
* **Export authority** — bare principal strings, prefixes, `SYNTHETIC_HUMAN` and fixture scope all
  yield `export_plan_structurally_valid == True` with `export_eligible == False`, gated on the §20.4
  capability boundary and not hard-coded.
* **Run evidence** — collection evidence-digest mismatch, missing/duplicate/wrong-attempt module
  records and the manifest inventory recompute are all refused (`B23`/`MAJOR-A2` closed).
* **Receipt CLI** — reaches `m3_would_be_claimable: true` on the runner's own manifest (P16), and
  refuses a mutated, truncated or fabricated-off-inventory collection.
* **Static-checker registry edits** — independently probed by the root **and** Certifier C: an
  unsanctioned schema property, a committed out-of-scope path, and sibling/near-miss
  `docs/agent-runs` prefixes all still **fail**; only this epoch's own run directory passes. No check
  was weakened.
* **Canonical contract** — blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` unchanged; `T1`–`T11` and the five evidence classes unmodified; no challenger namespace; the stale
  selected-candidate branch was not the base.

## 4. §39 STOP determination

The **decisive** blocker (`A-B1` = `B-1`) is a substantiated, independently reproduced,
load-bearing authority escape in the **same authority/provenance class** (`GEN2-BLK-1`, caller-authored
MATCHED authority) that the approved architecture was explicitly created to close. It is
**not** a clearly local unrelated defect, and it is **not** patchable without an architectural
decision: the binding spec forbids reading the resolved origin from the record, while the approved
plan specifies exactly that, and neither document states where a MATCHED consumer must otherwise
obtain its origin resolver.

Therefore, per owner §39:

> **STOP.** Do not patch automatically. Do not begin another remediation generation.

The root has **not** modified any production file, test, or schema after certification. The
implementation branch remains at the frozen candidate plus docs-only certification evidence.

## 5. Escalation package for architectural adjudication

1. **A-B1/B-1 (primary).** Decide where a MATCHED consumer obtains its origin resolver, given
   spec §7.1's "never read from the record" rule and plan Task 8's record-supplied resolver. This is
   a plan/spec conflict on an authority rule and must be resolved by the architecture authority.
2. **A-B4.** Decide whether §16.2's recomputation obligation is discharged by a declared-vs-declared
   comparison; if not, specify the consumer-side recomputation source.
3. **A-B2.** Decide whether an attestation observation's `observed_evidence_ref` must equal the
   consumed item's recomputed identity (§12.1 G), and where that comparison belongs.
4. **B-3/A-Q14.** Adjudicate spec §11.1's "one digest, not two" against the frozen
   `MappingArtifact.digest` semantics, and rule whether the `sha256(mapping_id)` identity-address form
   may be an admitted authority form.
5. **A-B3 / B-2.** Rule whether the pre-existing `is_binding_eligible` is a "new binding surface" for
   §24.2 migration purposes, i.e. whether absence of `evidence_digest` must refuse binding.
6. **B-4.** Rule whether receipt success must cross-check `returncode` against the declared `outcome`.
7. **C-B1.** Rule on the remediation of the over-determined `§28` negatives (test-side, in scope).
8. **B-6 / B-7.** Decide whether totality (`spec §8`) is an obligation on every public protocol API
   and on `determine_relations` even where no production caller exists.
9. **B-5.** Decide whether a distinct revision-identity field may be added to the frozen
   `run_manifest.json` shape.

## 6. What is preserved

* Frozen candidate `d36765212ecb34e0aa7565998b47969a2253d67e` and its static freeze artifact.
* All three sealed certifier memos, hash-verified, at
  `docs/agent-runs/run-20260915-gate3-authority-protocol-v1/certification/`.
* The run ledger with all 26 root rulings (`R-P1`…`R-P26`) and the full task/commit matrix.
* This adjudication.

No RT-01–RT-04 was run. No protected/provider/production/Gate/maturity authority was exercised.
