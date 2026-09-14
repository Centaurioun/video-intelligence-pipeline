# Root Ruling R-06 — FR-04 mapping semantics, the legacy `test_mapping.py` contradiction, and A.8

**Owner:** Gate-3 root controller (Root Epoch 1)
**Status:** BINDING on W1 (FR-10 front), W5 (FR-04), W9 (FR-12), W13 (FR-15) and the root.

## R-06.a — The apparent contradiction is resolvable and nothing may be weakened

R04's RED requires that `params={}` with `method="piecewise"` must **not** be `exact`.
The root-reserved legacy test `tests/gate3/test_mapping.py:5` asserts `exactness == "exact"` for
`method="identity"` with `params={}` and `residual=0`.

These are **not** in conflict once `params` has defined semantics, because they describe different
methods. Both must end up green:

| `method` | `params` | required status | rationale |
| --- | --- | --- | --- |
| `identity` | `{}` | **`exact`** if the sampled round-trip over the enumerated sequence is consistent | empty params **defaults to the identity transform** for identity/affine — the legacy test's expectation is correct |
| `affine` | `{}` | identity default, then evaluated exactly as above | same |
| `affine` | `{offset, scale_num, scale_den}` | `exact` only if the exact-rational transform is eligible **and** measured residual is 0; else `quantized`/`unverified` | T10 |
| `piecewise` / `frame_list` | `{}` or any non-enumerable transform | **`unverified`**, not binding | no evaluable transform exists, so no sampled round-trip can be measured |

**Ruling:** `tests/gate3/test_mapping.py` is **not** edited and **not** weakened. FR-04's GREEN must
implement the table above. R04's RED case "`params={}` on `piecewise` → `exact`" is repaired by the
piecewise row; the legacy identity row stays green by the identity default. The root will verify both
in the same run at W5 acceptance and will reject any GREEN that satisfies one by breaking the other.

## R-06.b — Status derivation rules (authority-derived, for W5 GREEN)

1. **Caller-declared `exactness` is non-authoritative.** It may be rejected by the constructor,
   ignored, or recomputed — but it must never be able to set the computed status. R04's RED asserts
   only the observable outcome, so any of those three dispositions is acceptable.
2. **`exact`** requires exact-rational transform eligibility derived from `method` + `params`
   **and** a measured zero residual over the sampled enumerated round-trip. Neither alone suffices.
3. **`residual` with no evaluable transform ⇒ `unverified`, never `quantized`.** A declared
   `residual=999999` on a `piecewise`/`frame_list` artifact with no enumerated transform is not
   evidence of anything.
4. **`quantized` with a bounded residual remains binding-eligible.** T10 bars only `unverified`
   from binding; a bounded non-zero residual is admissible quantized evidence.
5. **`residual=None` ⇒ `unverified`**, and `reconstruction=True` is never binding-eligible. Both
   already hold today and must stay green.
6. `validated_sample` is the sampled enumerated source-PTS ticks with ordinal = position.

## R-06.c — Appendix A.8 already carries FR-04's schema fields: W1 fixes it, FR-04 adds nothing

R04 reported that `schemas/gate3/mapping_artifact.json` has no `params` property under
`additionalProperties: false`, so the transform cannot be persisted. The root read Appendix A.8
(implementation plan lines 7995-8024) and confirms the frozen body **already declares**:

- `params` (line 8014), `exactness` (8017), `mapping_form` (8013), `method` (8012), `hop` (8011);
- `digest_algorithm` (8006), `parent_artifact_digest` (8019);
- `from_domain` / `to_domain` over the canonical `time_domain` vocabulary (8020-8021);
- `parents` with **`minItems: 1`** (8007) — the exact keyword `schema_subset.py` cannot yet enforce.

**Rulings:**

1. **W1 (FR-10 front) resolves FR-04's schema blocker** by restoring Appendix A.8 verbatim. FR-04
   adds **no** schema field. Since A.8 declares `residual` as `integer|null` with no bound field,
   **the tolerance bound lives inside `params`** (which A.8 leaves as an open object) — that is the
   authorized location, and W5 must not invent a new top-level property.
2. `MappingArtifact.to_record()` currently **omits** `params`; including it is part of W5's GREEN
   (it is `src/gate3/mapping.py`, FR-04-owned).
3. `minItems` enforcement is part of W1's `schema_subset.py` work and is asserted by FR-10's RED.
4. **FR-12 gains its coordinate-space proof from A.8.** `from_domain`/`to_domain` are the
   attributable coordinate-space metadata FR-12 needs: two numerically equal intervals may only
   become a `MATCHED` relation when they share a coordinate space or are connected by a validated
   mapping whose `from_domain`/`to_domain` bridge them. W9's GREEN should consume that surface rather
   than inventing a new proof field, and W9's RED already asserts the observable `relation` outcome.
5. **W13 (FR-15) declares any additional mapping delta to W5** rather than editing `mapping.py`
   concurrently (R-05 serializes W5 → W13).

## R-06.d — Non-claims

This ruling adds no authority. Every rule above is derived from the contract's FR-04/FR-12/FR-15
acceptance clauses, frozen invariants T4/T10/T11, and the frozen Appendix A.8 body. No T1–T11
semantics change, and no canonical contract is touched.

---

## R-06.d — SOLVED: what the measured round-trip actually is (root-derived)

Three attempts (W5, W5b, W5c-pre) failed to derive this, so the root solved it from the RED module and
records it here. R-06.b.2 said "measured zero residual" without saying what is measured. The RED's
decisive constraint is the **pair**:

- `affine` + identity params + **non-uniform** `validated_sample` + `residual=0` ⇒ **NOT `exact`**
  (`test_affine_identity_zero_residual_on_nonuniform_pts_cannot_be_exact`)
- `identity` + identity params + **uniform** `validated_sample` + `residual=0` ⇒ **`exact`**
  (`test_exact_rational_identity_over_uniform_enumeration_is_exact`)

So status depends on how the *measured enumeration* relates to the *declared transform*. The sample is
a sequence of source ticks; the measured residual is the **lattice-consistency deviation** of
successive sample deltas from the affine scale:

    measured = Σ |d_i · scale_den − scale_num|      over consecutive deltas d_i

Identity (`sn=sd=1`) over `(0,1,2)` → deltas 1,1 → **0** (exact ✓).
Identity over `(0,1000,1250)` → `999+249` ≠ 0 (not exact ✓).
Scale `1/2` over `(0,1,2)` → `|1·2−1|×2 = 2` ≠ 0 (not exact ✓).

Status rules:
1. no evaluable transform (`piecewise`/`frame_list` with `params={}` or incomplete) ⇒ **`unverified`**,
   regardless of `residual` — hence `residual=999999` there is `unverified`, **not** `quantized`.
2. empty `validated_sample`, or `residual is None` ⇒ **`unverified`**.
3. measured == 0 **and** declared == 0 ⇒ **`exact`**.
4. otherwise, declared `residual is not None` and `|declared| >= |measured|` ⇒ **`quantized`**.
5. otherwise (measured ≠ 0 but the declared bound does not admit it, e.g. scale `1/2` with
   `residual=0`) ⇒ **`unverified`**.
6. `may_support_binding()` ⇒ `not reconstruction and status in ("exact","quantized")`.

Exact integer / `Fraction` arithmetic only — no floats. `to_record()` must include `params`.
Caller-declared `exactness` never decides the status.

This is the specification handed to W5c. It is the reason two prior delegations produced nothing: the
missing piece was not the table but *what is measured*, and the pair of positive/negative controls is
the only place the RED states it.
