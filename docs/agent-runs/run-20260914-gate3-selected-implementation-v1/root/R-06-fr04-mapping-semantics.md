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

## R-06.e — Non-claims (superseded in part by the corrected R-06.d above)

This ruling adds no authority. Every rule above is derived from the contract's FR-04/FR-12/FR-15
acceptance clauses, frozen invariants T4/T10/T11, and the frozen Appendix A.8 body. No T1–T11
semantics change, and no canonical contract is touched.

---

## R-06.d — CORRECTED (FX-3): what the measured round-trip is

**Amended at base `8a224ac` under the owner's FX-3 remediation authorization (lane R2-t10-fx3).**

The earlier R-06.d text defined the measured residual as the lattice-consistency deviation
`Σ |d_i · scale_den − scale_num|` over consecutive sample deltas. That formula scores the FR-15 a5
control `identity` over `(0,10)` as `9`, and the round-28 code replaced it with
`integrality deviation + non-uniformity of the sample deltas`, which is zero for **every** uniformly
spaced enumeration under **any** integral affine scale. Either way a caller-declared `residual=0`
manufactured `exact` for shapes T10 forbids:

- `affine` `2/1` over `(0,1,2)` + `residual=0` ⇒ `exact`, `may_support_binding() True`;
- `affine` `1/2` over `(0,2,4)` + `residual=0` ⇒ `exact`, `may_support_binding() True`.

Reproduced by `certification-round-1/lane-b-probes/probe3_t10.py` (both `FALSE_GREEN: true` on the
frozen code). R-06.d, `mapping.py` and `test_fr15_full_chain.py:601-618` were mutually inconsistent.
This amendment reconciles all three **without editing any read-only test and without weakening any
assertion**; the two read-only controls named in the FX-3 statement are simultaneously satisfied.

**Superseded text (base `8a224ac`, quoted for the record):**

    measured = Σ |d_i · scale_den − scale_num|      over consecutive deltas d_i

together with the round-28 shipped form `integrality = Σ |(x·sn) mod sd|` plus `Σ |d_i − d_0|`.

**Frozen semantics (T10 sampled round-trip; exact integer / `Fraction` arithmetic only, no floats):**

1. Empty or absent affine `params` is the identity transform (unchanged; see R-06.a).
2. `source_pts_to_frame`: the enumerated sample is the source-PTS tick sequence and the true
   source-frame of the i-th sampled tick is its presentation ordinal `i` (FR-02/T4, restated in
   `tests/gate3/test_fr04_mapping_authority.py`). Measured `= Σ_i | offset + scale·sample_i − i |`.
   Identity over `(0,1,2)` → `0`; identity over `(0,1000,1250)` → `999+1248`; `2/1` over `(0,1,2)`
   → `1+2`; `1/2` over `(0,1,2)` → `1/2 + 1`.
3. Every other hop: the enumeration is already a lattice in the transform's own domain, so measured
   `= Σ_i |(sample_i·sn) mod sd| + Σ_i |d_i − d_0|`. That is zero for identity over **any** uniformly
   spaced enumeration, which is exactly what FR-15 a5's `(0,10)` and the render chain's placement
   ticks `(0,50)` require; the same control with `residual=3` is `quantized`.
4. Exact-rational **eligibility** (T10's first clause): an affine transform is eligible for `exact`
   only when its scale is an integer (`scale_den` divides `scale_num`), so every integer enumerated
   tick maps to an integer target tick. A non-integral scale stays **evaluable and boundable** — `1/2`
   over `(0,1,2)` with `residual=2` is `quantized` — but it can never be `exact` over an integer
   enumeration, even when that particular enumeration happens to land on integers (`1/2` over
   `(0,2,4)` is `unverified`, not `exact`). `piecewise`/`frame_list` segment pairs are integers and
   remain eligible.

Status rules (T10):
1. no evaluable transform (`piecewise`/`frame_list` with `params={}` or incomplete) ⇒ **`unverified`**,
   regardless of `residual` — hence `residual=999999` there is `unverified`, **not** `quantized`.
2. empty `validated_sample`, or `residual is None`, or a sample too short to measure ⇒ **`unverified`**.
3. measured == 0 **and** declared == 0 **and** the transform is eligible ⇒ **`exact`**.
4. measured == 0 **and** declared == 0 **but** the transform is ineligible ⇒ **`unverified`**: there is
   no admissible non-zero residual to quantize, and a zero bound must not launder ineligibility into
   binding eligibility.
5. otherwise, declared `residual is not None` and `|declared| >= |measured|` ⇒ **`quantized`**.
6. otherwise (measured ≠ 0 but the declared bound does not admit it, e.g. scale `1/2` with
   `residual=0`) ⇒ **`unverified`**.
7. `may_support_binding()` ⇒ `not reconstruction and status in ("exact","quantized")`.

Caller-declared `exactness` never decides the status. `to_record()` must include `params`.

**Reconciliation evidence (OBSERVED, base `8a224ac` + lane R2-t10-fx3):**
`tests/gate3/test_fr15_full_chain.py:601-618` (`identity`, `(0,10)`, `timeline_to_rendered`,
`residual=0`) ⇒ `exact`, and its `residual=3` control ⇒ `quantized`;
`tests/gate3/test_fr04_mapping_authority.py`'s identity positive control ⇒ `exact` and both negatives
⇒ not `exact`; `probe3_t10.py` shapes A/B ⇒ `unverified` with `may_support_binding() False`. The new
regression module `tests/gate3/test_fx03_t10_exactness.py` observes 10 failures on the frozen code and
is fully green afterwards. No read-only test or assertion was changed.
