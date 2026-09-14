# Lane R04-fr04-mapping-authority

## 1. Lane identity

- **Run id:** `run-20260914-gate3-selected-implementation-v1`
- **Lane id:** `R04-fr04-mapping-authority`
- **Kind:** RED (tests only)
- **FR:** FR-04 (BLOCKER) — T10 mapping authority
- **Exact base SHA:** `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` (`git rev-parse HEAD` verified at lane start, clean tree)
- **Branch:** `red/R04-fr04-mapping-authority`
- **Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R04-fr04-mapping-authority`
- **Head SHA after lane commit:** reported in the chat/root handoff — the exact tip SHA cannot be
  embedded in the memo that the same commit contains without becoming self-invalidating. Substantive
  content commit (RED module + memo): `e1ccd05cd4afefc44a396c231e1e5e195ed06ae5`, followed by memo-only
  backfill commit(s).
- **Environment:** `python3` 3.14.7 darwin/arm64; `PYTHONPATH=src python3 -m unittest`. No nested delegation, no network, no protected media.

## 2. Scope and question answered

Author the FR-04 RED module proving that T10 mapping status is not computed from exact-rational
transform eligibility and measured sampled round-trip evidence, and that a caller-declared
`residual=0` (or a caller-declared `exactness` token) can manufacture `exact`. Scope was exactly two
files: `tests/gate3/test_fr04_mapping_authority.py` (created) and this memo. I did **not** touch
production code, the root-reserved `tests/gate3/test_mapping.py`, or
`schemas/gate3/mapping_artifact.json` (FR-10-owned, root ruling R-03.2); schema/interface needs are
raised in §9 instead. I did not weaken, skip, or xfail anything, and I did not edit any existing test.

## 3. Authority read

Read in the required order:

1. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` — binding
   standing rules, environment, RED acceptance criteria, §6 memo format (all sections read).
2. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/L02-mapping-t10-authority.md`
   — completed discovery; §6 RED designs and observed failure text (all sections read; its RED-1/2/3/4
   designs and its retained positive controls were used directly).
3. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` — §2 frozen invariants T1–T11, §3
   evidence classes, §4 FR-04, §6 dependency constraints, §8 test discipline (whole file read).
4. `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md` — §T10 only
   (lines ~311–326), per the lane packet.
5. `tests/gate3/AGENTS.md` (subtree instructions) and `src/gate3/mapping.py` (the code under test).

**Binding acceptance sentence, VERBATIM** — `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:72-76` at
`1ef3d1c81d42cb9a1600b5b77bac6c758be12331`:

> ### FR-04 — T10 mapping authority
> **Severity:** BLOCKER
> **Affected:** `mapping.py`, mapping schema/tests, later render tests.
> **Required result:** exact/quantized/unverified status is computed from exact-rational transform eligibility and actual sampled round-trip evidence, not caller-declared residuals.
> **Acceptance:** forged zero residual cannot manufacture `exact`.

**Frozen invariants, VERBATIM** — same file at the same SHA:

> - T4 exact rational arithmetic, display round-half-even only;
> - T10 sampled round-trip exactness/quantization rule;
> - T11 exact-rational integer timeline ticks;

**T10, VERBATIM** — `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md` §T10 at
the same SHA:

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

## 4. Observed facts

All commands run at base SHA `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` from the lane worktree.

- `src/gate3/mapping.py:23` — the whole classifier is `if m.residual==0: return "exact"` after an
  `is None`/empty-sample check. `method`/`params` are never read; no PTS enumeration is consulted and
  no round trip is performed.
- `src/gate3/mapping.py:19` — `to_record()` emits `"exactness": self.exactness or validate_hop(self)`,
  so a caller-declared `exactness` token bypasses even the residual check.
- `src/gate3/mapping.py:20` — `may_support_binding()` is
  `not self.reconstruction and self.residual is not None and bool(self.validated_sample)`; it ignores
  `validate_hop` entirely, so an unbounded residual is binding-eligible.
- `src/gate3/mapping.py:15` — `validated_sample` elements are only type-checked as `int`; they are never
  cross-checked against `params` or any enumerated PTS table.
- `python3 - <<...` probe (in-lane, no scratch left in the repo): `piecewise params={} residual=0
  validated_sample=(0,1)` → `to_record()["exactness"] == 'exact'`; `residual=999999` →
  `'quantized'` with `may_support_binding() is True`; `exactness="exact"` → `'exact'`.
- Pre-existing suite **without** this module: `PYTHONPATH=src python3 -m unittest discover -s tests/gate3
  -p 'test_*.py'` → `Ran 79 tests in 0.074s` / `OK (skipped=1)`.
- With this module: `Ran 88 tests in 0.071s` / `FAILED (failures=5, skipped=1)`; every `FAIL:` line
  belongs to `test_fr04_mapping_authority.Fr04MappingAuthorityRed` (5/5), so the rest of the suite is
  unaffected.
- `schemas/gate3/mapping_artifact.json`: no `params` property (and `"additionalProperties": false`,
  line 3); no `exactness` property; no residual-bound/tolerance field. `required` lists `residual`
  only. (Read-only observation; the file was not modified.)

## 5. Analysis

1. **OBSERVED — eligibility is never evaluated (FR-04 gap G1).** A `piecewise` hop with `params={}`
   has no transform, yet `residual=0` yields `exact`. Purely declaration-driven.
2. **OBSERVED — measured round trip is never performed (G2).** Even with a well-formed exact-rational
   affine transform, the status is decided by the declared integer; no sampled tick is ever mapped or
   inverse-mapped, so there is no evidence surface for "measured zero residual".
3. **OBSERVED — the binding gate is looser than T10 (G4).** `may_support_binding()` returns `True` for
   any non-`None` residual, so a hop whose residual cannot be bounded is binding-eligible; T10 bars a
   binding only for `unverified` hops. INFERENCE (labelled): today's `quantized` is used as a catch-all
   for "any nonzero residual", which conflates "bounded" with "unbounded".
4. **OBSERVED — the status token is caller-declarable (G6).** `mapping.py:19` lets
   `exactness="exact"` override the computation, a second independent forging path from the same root
   defect ("required result … not caller-declared").
5. **INFERENCE (labelled) — the enumerable input the fix needs does not exist yet.** T10 requires
   validation "against the enumerated PTS", but `validate_hop(m)` receives only the artifact. The RED
   module therefore asserts on the artifact's own public projection (`to_record()["exactness"]`,
   `may_support_binding()`), which take no arguments, and deliberately does **not** call
   `validate_hop(m)` — so the GREEN lane may add/change the classifier's enumerated-PTS input without
   rewriting these tests. The input data model the assertions assume is stated in §6 and §9.

## 6. Deliverable detail

**New module (only writable code path):** `tests/gate3/test_fr04_mapping_authority.py`
(class `Fr04MappingAuthorityRed`, 9 tests; no existing test edited).

**Command:** `cd <worktree> && PYTHONPATH=src python3 -m unittest tests.gate3.test_fr04_mapping_authority -v`

**Observed (base SHA):** `Ran 9 tests in 0.001s` → `FAILED (failures=5)`; 4 positives `ok`.

### RED designs and observed failures (all fail for the intended authority-derived reason)

**RED-1 — `test_forged_zero_residual_on_transformless_piecewise_cannot_be_exact`** (covers packet
item 1). Setup: `method="piecewise"`, `params={}`, `validated_sample=(0,1)`, `residual=0`.
Assertion: `to_record()["exactness"] != "exact"`. Observed:

```
AssertionError: 'exact' == 'exact' : forged zero residual on a transformless piecewise hop manufactured `exact`
```

**RED-2 — `test_affine_identity_zero_residual_on_nonuniform_pts_cannot_be_exact`** (packet item 2).
Setup: `method="affine"`, `params={"offset":0,"scale_num":1,"scale_den":1}`, source PTS
`validated_sample=(0,1000,1250)`, `residual=0`. The true presentation ordinals are `(0,1,2)`, so the
identity affine's predicted frame indices `(0,1000,1250)` give a nonzero measured residual; the
declared zero is forged. Assertion: `!= "exact"`. Observed:

```
AssertionError: 'exact' == 'exact' : affine identity over the non-uniform enumeration (0,1000,1250) was classified `exact` from the declared zero residual
```

**RED-3 — `test_exact_rational_affine_with_nonzero_measured_roundtrip_cannot_be_exact`** (bonus, the
"AND measured zero residual" clause of T10; the affine scale `1/2` is exact-rational/eligible but
cannot hit the true ordinals `(0,1,2)` with zero residual in either direction of the rational scale).
Assertion: `!= "exact"`. Observed:

```
AssertionError: 'exact' == 'exact' : declared zero residual manufactured `exact` on an affine hop whose measured sampled round trip is non-zero
```

**RED-4 — `test_unbounded_nonzero_residual_is_unverified_and_cannot_bind`** (packet item 3). Setup:
`method="piecewise"`, `params={}` (no transform ⇒ no residual can be bounded),
`validated_sample=(0,1)`, `residual=999999`. Assertions: status `!= "exact"`, status `== "unverified"`
(T10), `may_support_binding() is False`. Observed (first failing assertion = the T10 token):

```
AssertionError: 'quantized' != 'unverified'
- quantized
+ unverified
 : a hop whose residual cannot be bounded must be `unverified`
```

**RED-5 — `test_caller_declared_exactness_token_cannot_override_computed_status`** (packet item 4).
Setup: the RED-1 forged hop plus `exactness="exact"`. Assertion:
`to_record()["exactness"] != "exact"`. The construction is tolerant: if a GREEN implementation instead
removes/rejects the caller-declared field (`TypeError`/`ValueError` at construction), the same forged
hop **without** the token is asserted instead, so the test is non-vacuous in both branches. Observed:

```
AssertionError: 'exact' == 'exact' : caller-declared `exactness="exact"` overrode the computed status
```

### ALREADY_PASSES (positive controls; explicitly NOT counted as RED)

- `test_exact_rational_identity_over_uniform_enumeration_is_exact` — identity
  `{"offset":0,"scale_num":1,"scale_den":1}` over `(0,1,2)`, `residual=0` → `exact` **and**
  `may_support_binding()` True.
- `test_bounded_nonzero_residual_is_quantized_with_explicit_bound` — affine scale `1/2` over
  `(0,1,2)`, `residual=2` → `quantized`, bound `2` preserved in `to_record()`, binding-eligible
  (T10 bars a binding only for `unverified`).
- `test_absent_residual_is_unverified_and_not_binding` — `residual=None` → `unverified`, not
  binding-eligible.
- `test_reconstruction_artifact_is_not_binding_eligible` — `reconstruction=True`, otherwise exact →
  status `exact` but `may_support_binding()` False.

These four pass at base (they are guard rails for the GREEN lane's refactor, per the lane packet
item 5) and must stay green after the fix.

### Surface asserted

`MappingArtifact.to_record()["exactness"]` and `MappingArtifact.may_support_binding()` only — both
no-argument public methods, so the computed status must be derivable from the artifact itself.
`gate3.mapping.validate_hop` is intentionally not called (see §5.5); the module docstring states this.
Assertions are token-agnostic (`!= "exact"`) except where T10 fixes the token (`unverified` for an
unbounded residual, `quantized` for a bounded nonzero one).

## 7. Owned paths actually changed

- `tests/gate3/test_fr04_mapping_authority.py` (created)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R04-fr04-mapping-authority.md`
  (this memo)

Both are within the two assigned writable paths. No production, schema, root-reserved test, or other
lane file was touched. Scratch output kept in `/tmp` (`/tmp/r04_red.out`, `/tmp/r04_discover.out`); no
scratch file in the repo.

## 8. Candidate-B mapping

**Not in scope / none.** Contract §5 lists no Candidate-B contribution for FR-04 and the
reconciliation FR-04 entry states "Candidate B contribution: none"; no TEST_ONLY B material applies.

## 9. Risks / NOT_OBSERVED

- **FR-04 GREEN interface items (must be honoured by the fix; the tests are written against them).**
  1. Status must be computed from the artifact alone: keep `to_record()` and `may_support_binding()`
     no-argument. `validate_hop(m)`'s signature is free.
  2. `params` must be the transform evidence: `identity`/`affine` carry
     `{"offset": int, "scale_num": int, "scale_den": int}` (exact-rational; empty/omitted defaults to
     the identity); `piecewise`/`frame_list` need an explicit enumerated transform; `params={}` on a
     `piecewise`/`frame_list` hop defines no transform and must not be `exact`.
  3. `validated_sample` is the sampled enumerated source-PTS tick sequence with presentation ordinal =
     position; eligibility/round trip must be measured against that enumeration, not against the
     declared residual.
  4. A declared residual int with no evaluable transform does not establish a bound ⇒ `unverified` and
     not binding-eligible (RED-4). Conversely a `quantized` hop with an explicit finite bound remains
     binding-eligible (positive control) — T10 bars a binding only for `unverified`. If the root rules
     that bounded `quantized` hops must also be barred from binding, these RED tests must be revised by
     the root, not silently loosened.
  5. Caller-declared `exactness` must not override the computation; validating, deriving-only, or
     removing the field are all acceptable (RED-5 tolerates the constructor rejecting it).
- **Cross-lane conflict to rule on.** Root-reserved `tests/gate3/test_mapping.py:5` asserts
  `to_record()["exactness"] == "exact"` for `identity` with `params={}`, `validated_sample=(0,1)`,
  `residual=0`. This RED module is consistent with that only if an empty `identity`/`affine` params
  mapping defaults to the identity transform (interface item 2). If GREEN instead treats empty
  `identity` params as ineligible, that existing root-reserved test will fail and the root must rule
  (this lane may not edit it). `tests/gate3/test_mapping.py:5` also encodes the defect for the
  `residual==0 ⇒ exact` path.
- **FR-10 schema items (raised, not edited).** `schemas/gate3/mapping_artifact.json` has no `params`
  property under `"additionalProperties": false`, `params` is absent from `to_record()`, and there is
  no residual-bound/tolerance field. FR-04 GREEN cannot persist the transform or a bound, nor can
  FR-15 reverse-map, until FR-10 aligns the schema. Contract §6 already orders "FR-10 must reflect
  repaired record shapes from FR-03/04/…".
- **NOT_OBSERVED — residual units.** The authority does not fix whether a residual is in source PTS
  ticks or frame indices. The tests only compare the status token and the round-tripped bound value, so
  either unit convention satisfies them, provided the convention is applied consistently and the
  `quantized` bound is explicit.
- **NOT_OBSERVED — the post-fix evaluator name/shape.** Not observed anywhere in the authority read;
  §6/§9 state the data model the assertions assume.
- No network, provider, protected-archive, or real-media execution occurred; all evidence is
  synthetic/local on the exact base SHA.

## 10. Handoff

- **Status:** RED lane complete; committed (RED module + this memo) on
  `red/R04-fr04-mapping-authority`; base `1ef3d1c…`, head reported in the chat handoff (content commit `e1ccd05…`).
- **Verdict:** FR-04 RED **PROVEN FAILING for the intended authority-derived reason** — 5 RED failures,
  0 errors, 4 positive controls ALREADY_PASSES; pre-existing suite unaffected (79 → 88 tests, the only
  new failures are this module's 5).
- **Blockers:** none for this lane. FR-04 GREEN needs (a) the interface in §9 items 1–5, (b) an FR-10
  ruling on `params`/bound representation in `mapping_artifact.json`, and (c) a root ruling on the
  `tests/gate3/test_mapping.py:5` empty-identity-params expectation.
- **Recommended next action:** integrate this module unchanged, then run the FR-04 GREEN lane against
  it (contract §6 ordering: after FR-01/FR-02, before FR-12/FR-15 mapping use).
