# L02 — FR-04 T10 Mapping Authority (READ-ONLY DISCOVERY)

## 1 Lane identity

- **Run:** `run-20260914-gate3-selected-implementation-v1`
- **Lane:** `L02-mapping-t10-authority`
- **Branch:** `disc/L02-mapping-t10-authority`
- **Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/L02-mapping-t10-authority`
- **Exact base SHA:** `ce4208037ea50c04984562f5e91af4e64a9f2ae2` (`git rev-parse HEAD` verified at lane start)
- **Scope:** FR-04 (BLOCKER, T10 mapping authority) — discovery only.
- **Write mode:** memo only; no production/test/schema edits; probe kept in `/tmp`.
- **Environment:** `python3` 3.14.7. `pytest` is NOT installed in this lane; tests run via `unittest`.

## 2 Scope/question

How is `exact`/`quantized`/`unverified` computed today? Is it derived from an exact-rational
transform-eligibility check **plus actual sampled round-trip evidence**, or from caller-declared
residual values? Can a caller forge `residual=0` to manufacture `exact`? What transform forms are
required, and what makes a mapping ineligible?

## 3 Authority read (verbatim)

**T10 — Mapping-hop validation (FROZEN)** — `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md:312-325`:

> **FROZEN.** Every hop is validated by **sampled round-trip against the enumerated PTS** with a declared
> residual:
>
> - a hop is **`exact`** only when the transform is exact-rational **and** the validated sample residual is
>   zero;
> - otherwise it is **`quantized`** with an explicit residual bound;
> - if the residual cannot be bounded, the hop is **`unverified`** and cannot support a binding or a
>   technical `PASS`.
>
> **Trusting a transcode configuration (e.g. a "copy timestamps" flag) is not sufficient** and is
> `rejected` as validation.

Frozen invariant T10 in `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:30`: "T10 sampled round-trip
exactness/quantization rule". Frozen T4 (line 24): "exact rational arithmetic, display round-half-even
only". Frozen T11 (line 31): "exact-rational integer timeline ticks".

**FR-04 — T10 mapping authority** — `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:72-76`:

> **Affected:** `mapping.py`, mapping schema/tests, later render tests.
> **Required result:** exact/quantized/unverified status is computed from exact-rational transform eligibility and actual sampled round-trip evidence, not caller-declared residuals.
> **Acceptance:** forged zero residual cannot manufacture `exact`.

**Final reconciliation FR-04** — `reference/FINAL_RECONCILIATION.79b8b526.md:217-227`:

> - **Root defect:** zero caller-provided residual/sample can manufacture `exact` without proving an exact-rational transform and actual sampled round trip.
> - **Remedy:** compute validation from the transform and enumerated PTS; `exact` requires exact-rational eligibility **and** measured zero residual; bounded nonzero residual is `quantized`; unbounded is `unverified` and inadmissible for binding/PASS.
> - **Acceptance test:** forged zero residual on non-exact/piecewise transform cannot become exact; exact rational identity/affine sample can.
> - **Dependency:** FR-01/FR-02 for source coordinates.

**Master audit A-MAJ-1** — `reference/MASTER_AUDIT_A.79b8b526.md:105-107`:

> Approved T10 permits `exact` only when **the transform is exact-rational and the sampled round-trip residual is zero**. Candidate `validate_hop()` returns `exact` whenever `residual == 0` and a sample exists, regardless of whether the method is `identity`, `affine`, `frame_list`, or `piecewise`.

**Transform-form authority** — `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md:1537-1580` (Task 12) fixes the intended param shape: identity/affine carry
`params={"offset": int, "scale_num": int, "scale_den": int}`; `piecewise` carries
`params={"segments": [...]}` and is the **default** form; `mapping_form` treats identity/affine as the
degenerate `affine` form (`mapping.py:18`). FR-04's remedy therefore requires `identity`,
exact-rational integer `affine`, and `frame_list`/`piecewise` support, with `exact` reserved for
exact-rational eligibility **with** measured zero residual.

## 4 Observed current behavior (facts)

`src/gate3/mapping.py` is 24 lines and contains **no transform evaluation and no PTS sampling**.
It imports only `dataclasses`; it never imports `gate3.pts`, `gate3.rational`, or `Fraction`.

Exact code, `src/gate3/mapping.py:17-24`:

```python
    @property
    def mapping_form(self): return "affine" if self.method in ("identity","affine") else "piecewise_segments"
    def to_record(self): return {...,"exactness":self.exactness or validate_hop(self),...}
    def may_support_binding(self): return not self.reconstruction and self.residual is not None and bool(self.validated_sample)
def validate_hop(m):
    if m.residual is None or not m.validated_sample: return "unverified"
    if m.residual==0: return "exact"
    return "quantized"
```

Findings:

1. **`exact` is purely `residual == 0` and a non-empty `validated_sample`** (`mapping.py:23`). The
   `method`/`params` transform is never inspected and no round trip is ever performed. Status is
   **100% caller-declared**, exactly the FR-04 root defect.
2. **`validated_sample` is never cross-checked against `params` or any PTS table.**
   `__post_init__` (`mapping.py:15`) only asserts each sample element is a non-bool `int`.
3. **`may_support_binding()` is looser than T10** (`mapping.py:20`): it returns `True` for any non-`None`
   residual, including an unbounded one that `validate_hop` calls `quantized`. T10's "`unverified` …
   cannot support a binding" and "`quantized` with an explicit residual bound" have no binding gate.
4. **A caller can also self-declare the status token** (`mapping.py:8,19`): `to_record` uses
   `self.exactness or validate_hop(self)`, so `exactness="exact"` bypasses even the residual check;
   `__post_init__:14` only checks vocabulary membership.
5. **No consumer exists.** `validate_hop`/`exactness`/`may_support_binding` have no matches in
   `placement.py`, `plan.py`, `qc.py`, or `receipt.py`; `mapping.py` is imported only by
   `tests/gate3/test_mapping.py`. `render_adapter.render_synthetic` treats `mapping_artifact_ref` as an
   opaque string (`render_adapter.py:3-6`) and never resolves it.
6. **The transform is not even persisted.** `params` is a dataclass field (`mapping.py:8`) but is absent
   from `to_record()` (`mapping.py:19`) and from `required` in `schemas/gate3/mapping_artifact.json:74-88`;
   the schema also sets `"additionalProperties": false` (line 3) and has no `params` property, so a
   persisted transform is currently unrepresentable. There is no residual/tolerance field in
   `refinement.json`, `presentation_manifest.json`, or `verifier_attestation.json`; `residual` exists only
   in `mapping_artifact.json:58,86`.
7. **The current test encodes the defect**: `tests/gate3/test_mapping.py:5` builds an `identity` artifact
   with `residual=0` and asserts `exact`, and no test forges a residual on an ineligible transform.

**Exact commands run (base SHA):**

- `cd <worktree> && PYTHONPATH=src python3 -m unittest tests.gate3.test_mapping -v` → `Ran 2 tests … OK`
- `cd <worktree> && PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -t .` → `Ran 79 tests … OK (skipped=1)`
- `cd <worktree> && PYTHONPATH=src python3 /tmp/l02_probe_fr04.py` (throwaway, see §6)

**Probe observed output** (`/tmp/l02_probe_fr04.py`, exit 0):

```
P1 piecewise params={} residual=0        -> validate_hop='exact'; to_record exactness='exact'
P2 frame_list residual=0                 -> validate_hop='exact'; may_support_binding=True
P3 residual=999999                       -> validate_hop='quantized'; may_support_binding=True
P4 residual=None                         -> validate_hop='unverified'; may_support_binding=False
P5 params={'scale': 'not-a-number'}      -> __post_init__ accepted; validate_hop='exact'
P6 caller-declared exactness='exact'      -> accepted; to_record exactness='exact'
FORGERY_REPRODUCED = True
```

Separate `exactness` probe (base SHA): `no override -> exact`; `override=exact -> exact`.

**Forgery is PROVEN, not hypothesized:** a `piecewise` artifact with empty `params`, a garbage
`frame_list`, meaningless `params` (`{"scale": "not-a-number"}`), and a declared `residual=0` all yield
`validate_hop(...) == "exact"` and `may_support_binding() is True`.

## 5 Gap analysis

| # | T10 / FR-04 requirement | Observed at base | Gap |
| --- | --- | --- | --- |
| G1 | `exact` requires exact-rational transform eligibility | never checked | **BLOCKER**: eligibility ignored |
| G2 | `exact` requires **measured** zero residual from sampled round trip | residual taken verbatim from caller | **BLOCKER**: forged `residual=0` manufactures `exact` |
| G3 | `quantized` requires an explicit residual **bound** | `quantized` for any `residual != 0`; no bound field/validation | MAJOR: unbounded residual reads as bounded |
| G4 | `unverified` cannot support a binding | `may_support_binding()` ignores `validate_hop` entirely | **BLOCKER**: `quantized`/unbounded hops bind |
| G5 | Trusting declared config is `rejected` as validation | params are not even persisted/emitted | MAJOR: artifact cannot be independently re-validated; FR-15 cannot reverse-map from it |
| G6 | caller cannot self-declare the status token | `exactness="exact"` dataclass override accepted | MAJOR: second forging path independent of residual |

Downstream consequence: nothing enforces T10 today, so FR-12 ("overlap/duplicate relations require …
validated mapping") and FR-15 ("honest synthetic chain satisfies T10") have no authority to consume.
FR-15 currently cannot pass on the pre-fix SHA because `render_synthetic` never resolves
`mapping_artifact_ref` and `test_render_roundtrip.py` stops at "file exists + not production eligible".

## 6 RED test design (FR-04)

**Destination file:** `tests/gate3/test_mapping.py` (append to existing `class T(unittest.TestCase)`).
**Probe:** `/tmp/l02_red_fr04.py` (throwaway; never added to the repo).
**Command:** `cd <worktree> && PYTHONPATH=src python3 /tmp/l02_red_fr04.py`

The design asserts only the **frozen public contract** (`validate_hop`, `may_support_binding`,
`to_record()["exactness"]`), so RED fails on the semantic assertion rather than on a not-yet-existing
helper method. Exact-rational sampling in the probe is a throwaway `Fraction` oracle; the post-fix
production code owns the real evaluator.

**RED-1 (BLOCKER, fails today) — forged zero residual on non-exact transform**

- **Function:** `test_forged_zero_residual_on_inexact_transform_cannot_be_exact`
- **Inputs:** `PtsTable(TimeBase(1,1000), (0,1000,1250,2000,3000))`;
  `MappingArtifact("m","mapping_artifact","d",("p",),"RETAIN","AVAILABLE","source_pts_to_frame",
  "piecewise",{"segments":[[0,0],[1000,1]]},(0,1500),0,"att")`.
- **Oracle fact:** forward(1500) = 1 + (1500-1000)/1000 = 2 exactly; enumerated inverse = 2×1000 = 2000
  ticks; **true residual = 500 ticks ≠ 0**, so the declared `residual=0` is a forgery.
- **Assertion:** `assertNotEqual(validate_hop(m), "exact", ...)` and
  `assertNotEqual(m.to_record()["exactness"], "exact", ...)`.
- **Pre-fix failure mode:** `validate_hop` returns `"exact"` because `residual == 0`.

**RED-2 (BLOCKER, fails today) — eligible affine form, zero residual claimed on non-uniform PTS**

- **Function:** `test_affine_zero_residual_on_nonuniform_pts_cannot_be_exact`
- **Inputs:** `MappingArtifact(..., method="affine", params={"scale_num":1,"scale_den":1,"offset":0}, validated_sample=(0,1000,1250), residual=0, ...)`.
- **Reason:** sample ticks `(0,1000,1250)` are not an arithmetic progression, so no integer-slope affine
  transform maps all three to distinct frame indices with zero residual.
- **Assertion:** `validate_hop(m) != "exact"`.
- **Pre-fix failure mode:** returns `"exact"` (`residual==0` short-circuit; form never evaluated).

**RED-3 (BLOCKER, fails today) — unbounded residual must not be binding-eligible**

- **Function:** `test_unbounded_residual_is_unverified_and_not_binding`
- **Inputs:** `_mk(method="piecewise", params={}, validated_sample=(0,1), residual=999999)`.
- **Assertion:** `validate_hop(m) == "unverified"`; `assertFalse(m.may_support_binding())`.
- **Pre-fix failure mode:** `'quantized' != 'unverified'` (and `may_support_binding()` is `True`).

**RED-4 (BLOCKER, fails today) — caller-declared `exactness` token**

- **Function:** `test_caller_declared_exactness_token_cannot_override_computation`
- **Inputs:** the RED-1 forged artifact plus `exactness="exact"`.
- **Assertion:** `assertNotEqual(m.to_record()["exactness"], "exact")`.
- **Observed today:** `to_record()["exactness"] == "exact"` both with and without the override token
  (verified command in §4), so this assertion fails today. Same physical defect as RED-1 via a second,
  independent forging path (`mapping.py:8,19`); deduplicate if the fix makes `exactness` derived-only.

**Retained GREEN-today coverage (exact-rational + bounded nonzero; NOT RED)**

These pass on the pre-fix SHA because the current code returns the coincidentally-correct token, but they
are required coverage for FR-04's "exact rational identity/affine sample can" and "bounded nonzero
residual" clauses and must stay green after the fix.

- `test_exact_rational_identity_is_exact`: identity + `params={"scale_num":1,"scale_den":1,"offset":0}`,
  sample `(0,1,2)`, `residual=0` → `exact`.
- `test_exact_rational_affine_on_uniform_pts_is_exact`: affine scale `1/1`, offset `0`, uniform PTS,
  `residual=0` → `exact`.
- `test_bounded_nonzero_residual_is_quantized`: piecewise, sample `(0,1)`, `residual=1` → `quantized`,
  with `to_record()["residual"] == 1` (explicit bound survives projection).
- `test_absent_residual_is_unverified`: `residual=None` → `unverified`, `may_support_binding()` `False`.

### OBSERVED pre-fix failure text

`Ran 7 tests … FAILED (failures=3)`; the three pre-fix failures:

```
FAIL: test_affine_zero_residual_on_nonuniform_pts_cannot_be_exact
  AssertionError: 'exact' == 'exact' : declared zero residual manufactured `exact`
FAIL: test_forged_zero_residual_on_inexact_transform_cannot_be_exact
  AssertionError: 'exact' == 'exact' : forged zero residual manufactured `exact`
FAIL: test_unbounded_residual_is_unverified_and_not_binding
  AssertionError: 'quantized' != 'unverified'
- quantized
+ unverified
```

All three fail for the intended authority-derived reason (caller declaration accepted as authority), not
a missing import, typo, or `AttributeError`. RED-4 was verified separately in §4.

## 7 Write-collision file list

**FR-04 exclusive-intent paths (must be owned by exactly one writer):**

- `src/gate3/mapping.py` — FR-04 primary.
- `tests/gate3/test_mapping.py` — FR-04 primary.
- `schemas/gate3/mapping_artifact.json` — **cross-FR collision with FR-10.**

**Cross-FR overlap:**

- **FR-15 also touches `mapping.py`** (`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:140`): it owns
  `render_adapter.py`, `placement.py`, `qc.py`, `receipt.py`, `test_render_roundtrip.py`,
  `test_m3_end_to_end.py` and requires the forward+reverse mapping round trip. FR-15 must consume the
  FR-04 authority and must not create a second mapping classification path. Contract §6 fixes the order:
  **FR-04 precedes FR-12 and FR-15 mapping use.**
- **FR-10 touches `schemas/gate3/*.json`** including `mapping_artifact.json`
  (`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:110`), and contract §6 says "FR-10 must reflect repaired
  record shapes from FR-03/04/06/08/11/14." If the FR-04 fix persists `params`/a residual-bound field,
  the schema edit must be coordinated with FR-10; `additionalProperties: false` (line 3) currently makes
  `params` unrepresentable.
- FR-01/FR-02 supply the source-coordinate identity and enumerated-PTS/presentation-ordinal substrate
  that FR-04's sampled round trip depends on (contract §6: FR-02 precedes FR-04).
- FR-12 consumes "validated mapping" for typed Match comparability (contract line 122-124).
- No other current file reads `validate_hop`/`exactness`/`may_support_binding`, so FR-04's blast radius
  inside `src/` is `mapping.py` alone today.

## 8 Candidate-B observations

**None.** Contract §5 lists no Candidate-B contribution for FR-04, and the reconciliation FR-04 entry
states `**Candidate B contribution:** none`. B's `validate_hop`-equivalent is not adopted. No
TEST_ONLY B material applies to this lane.

## 9 Risks / NOT_OBSERVED

- **The post-fix evaluator interface is not yet designed.** FR-04's remedy requires validation "from the
  transform and enumerated PTS", but `validate_hop(m)` currently receives only the artifact — no PTS
  table and no enumerated sample. The fix must decide where enumerated PTS enters (new method/param,
  or a stored sample-with-ticks field), and that decision constrains FR-15's reverse resolution and
  FR-10's schema shape. **NOT_OBSERVED**: the intended post-fix signature.
- **`exactness` dataclass override** (`mapping.py:8,19`) is a second forging path independent of
  `residual`. Whether the fix removes the field or validates it is an open design decision.
  **NOT_OBSERVED**: authority disposition for the override.
- **Residual units/semantics are undefined.** The design says "explicit residual bound" but does not fix
  whether residual is in frame indices or source ticks. RED-1/2 use ticks; the fix must pick one and
  document it. **NOT_OBSERVED**: frozen residual unit.
- **`quantized` has no bound field** in `mapping_artifact.json`; a bare `integer residual` is not a
  "bound" and cannot express "cannot be bounded".
- **No consumer integration exists**, so a GREEN `validate_hop` alone does not make FR-15/T10 binding
  admissible; `placement.py` validates only that `mapping_artifact_ref` is non-empty (`placement.py:8`).
- Protected archive, providers, and real media were not executed; all evidence is synthetic/local on the
  exact base SHA. No production/test/schema file was modified; `pytest` is unavailable in this lane, so
  `unittest` was used (79/79 green at base, 1 skipped).

## 10 Handoff

- **Status:** discovery complete; FR-04 confirmed `STATIC_REPAIR_REQUIRED` with a proven forgery and
  three empirically RED tests.
- **Proposed RED packet owner:** FR-04 implementation lane — append the §6 tests to
  `tests/gate3/test_mapping.py`, then implement transform-derived sampled round-trip classification in
  `src/gate3/mapping.py`; coordinate the `mapping_artifact.json` shape with the FR-10 lane.
- **Ordering:** after FR-01/FR-02 source-coordinate repair; before FR-12 and FR-15.
- **Dependency for FR-15:** FR-15 must consume FR-04's classification and must not duplicate it, and
  `render_synthetic` still needs real `mapping_artifact_ref` resolution plus a reverse mapping.
- **Probe retained (not committed):** `/tmp/l02_probe_fr04.py`, `/tmp/l02_red_fr04.py`,
  `/tmp/l02_probe_fr04.out`, `/tmp/l02_red_fr04.out`.
- **Verdict:** FR-04 BLOCKER CONFIRMED — caller-declared `residual=0` (and caller-declared `exactness`)
  manufactures `exact` with no transform eligibility check and no sampled round trip; unbounded residual
  remains binding-eligible.
