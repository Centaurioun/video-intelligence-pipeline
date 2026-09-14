"""RED tests for FR-04 — T10 mapping authority (BLOCKER).

Authority (quoted verbatim in the lane memo, base SHA 1ef3d1c81d42cb9a1600b5b77bac6c758be12331):

- `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:72-76` (FR-04):
  required result — "exact/quantized/unverified status is computed from exact-rational
  transform eligibility and actual sampled round-trip evidence, not caller-declared
  residuals"; acceptance — "forged zero residual cannot manufacture `exact`".
- `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md` §T10 (FROZEN):
  a hop is `exact` only when the transform is exact-rational AND the validated sample
  residual is zero; otherwise `quantized` with an explicit residual bound; if the residual
  cannot be bounded the hop is `unverified` and cannot support a binding or a technical
  `PASS`. Trusting a declared transcode configuration is `rejected` as validation.
- Frozen invariants T4 (exact rational arithmetic) and T10 (sampled round-trip
  exactness/quantization) in the same contract §2.

SURFACE ASSERTED (deliberately public and signature-stable, so the GREEN lane may freely
re-plumb where enumerated-PTS evidence enters):

- `MappingArtifact.to_record()["exactness"]` — the artifact's own computed status token
  (no extra argument can be supplied to `to_record()`, so the status must be derivable
  from the artifact itself);
- `MappingArtifact.may_support_binding()` — binding eligibility.

`gate3.mapping.validate_hop` is NOT called directly here on purpose: FR-04's remedy may
add the enumerated-PTS/enumeration input to the classifier, and these tests must remain
valid across that re-plumbing. Where the module-level classifier is retained unchanged it
must agree with the projection asserted below.

DATA MODEL ASSUMED BY THESE TESTS (raised as an FR-04 GREEN interface item in the memo;
`schemas/gate3/mapping_artifact.json` is FR-10-owned and is NOT edited by this lane):

- `validated_sample` is the sampled, enumerated source-PTS tick sequence for the hop
  (`source_pts_to_frame`); the true source-frame of the i-th sampled tick is its
  presentation ordinal `i`.
- `identity`/`affine` `params` carry `{"offset": int, "scale_num": int, "scale_den": int}`
  (exact-rational; `scale_num=scale_den=1`, `offset=0` is the identity). An omitted/empty
  mapping of those keys defaults to the identity.
- `piecewise`/`frame_list` `params` carry an explicit enumerated transform
  (`{"segments": [...]}`); `params={}` defines NO transform and therefore cannot support
  any exactness claim.
- A declared `residual` is a caller claim, never evidence: `exact` requires an
  exact-rational-eligible transform over the sampled enumeration AND a measured
  round-trip residual of zero. If no transform evidence exists the residual cannot be
  bounded and the hop is `unverified` (T10) and inadmissible for binding.

Every assertion below is token-precise only where T10 fixes the token; elsewhere the
assertion is deliberately token-agnostic (`!= "exact"`).
"""

import unittest

from gate3.mapping import HOP_SOURCE_PTS_TO_FRAME, MappingArtifact

HOP = HOP_SOURCE_PTS_TO_FRAME
_IDENTITY_PARAMS = {"offset": 0, "scale_num": 1, "scale_den": 1}


def _mk(
    *,
    method="identity",
    params=None,
    validated_sample=(0, 1, 2),
    residual=0,
    reconstruction=False,
    hop=HOP,
    exactness=None,
):
    """Build a synthetic mapping artifact with complete provenance."""
    return MappingArtifact(
        mapping_id="m-fr04",
        artifact_type="mapping_artifact",
        digest="d" * 64,
        parents=("ref-source",),
        retention="RETAIN",
        availability="AVAILABLE",
        hop=hop,
        method=method,
        params=dict(_IDENTITY_PARAMS if params is None else params),
        validated_sample=tuple(validated_sample),
        residual=residual,
        producer_attempt_id="att-fr04",
        reconstruction=reconstruction,
        exactness=exactness,
    )


def _status(m):
    """Authority-derived exactness status via the artifact's public projection."""
    return m.to_record()["exactness"]


class Fr04MappingAuthorityRed(unittest.TestCase):
    """T10: status is computed from exact-rational eligibility + measured round trip."""

    # ---------------------------------------------------------------- RED (fails at base)

    def test_forged_zero_residual_on_transformless_piecewise_cannot_be_exact(self):
        """FR-04 acceptance: forged zero residual cannot manufacture `exact`.

        A `piecewise` hop with empty `params` declares no transform at all, so no
        exact-rational eligibility can hold; a caller-declared `residual=0` is a
        forgery and must not yield `exact`.
        """
        m = _mk(method="piecewise", params={}, validated_sample=(0, 1), residual=0)
        self.assertNotEqual(
            _status(m),
            "exact",
            "forged zero residual on a transformless piecewise hop manufactured `exact`",
        )

    def test_affine_identity_zero_residual_on_nonuniform_pts_cannot_be_exact(self):
        """Exact-rational eligibility alone must reject a non-uniform enumeration.

        With source PTS `(0, 1000, 1250)` the true presentation ordinals are `(0, 1, 2)`;
        an affine identity predicts frame indices `(0, 1000, 1250)`, so the measured
        round-trip residual is non-zero and the declared `residual=0` is forged.
        """
        m = _mk(
            method="affine",
            params=_IDENTITY_PARAMS,
            validated_sample=(0, 1000, 1250),
            residual=0,
        )
        self.assertNotEqual(
            _status(m),
            "exact",
            "affine identity over the non-uniform enumeration (0,1000,1250) was "
            "classified `exact` from the declared zero residual",
        )

    def test_exact_rational_affine_with_nonzero_measured_roundtrip_cannot_be_exact(self):
        """`exact` requires eligibility AND measured zero residual (T10, both clauses).

        An affine scale of 1/2 is exact-rational (eligible), but over the sampled
        enumeration `(0, 1, 2)` it cannot land on the true ordinals `(0, 1, 2)` with zero
        residual under any direction of the rational scale, so the declared `residual=0`
        cannot be honoured as `exact`.
        """
        m = _mk(
            method="affine",
            params={"offset": 0, "scale_num": 1, "scale_den": 2},
            validated_sample=(0, 1, 2),
            residual=0,
        )
        self.assertNotEqual(
            _status(m),
            "exact",
            "declared zero residual manufactured `exact` on an affine hop whose measured "
            "sampled round trip is non-zero",
        )

    def test_unbounded_nonzero_residual_is_unverified_and_cannot_bind(self):
        """T10: if the residual cannot be bounded the hop is `unverified` and cannot bind.

        With no transform evidence the declared `residual=999999` cannot be bounded;
        an unbounded hop must not be binding-eligible.
        """
        m = _mk(method="piecewise", params={}, validated_sample=(0, 1), residual=999999)
        self.assertNotEqual(
            _status(m),
            "exact",
            "an unbounded nonzero residual was admitted as `exact`",
        )
        self.assertEqual(
            _status(m),
            "unverified",
            "a hop whose residual cannot be bounded must be `unverified`",
        )
        self.assertFalse(
            m.may_support_binding(),
            "an `unverified` hop must not be binding-eligible",
        )

    def test_caller_declared_exactness_token_cannot_override_computed_status(self):
        """FR-04: status is computed, never caller-declared.

        A caller-supplied `exactness="exact"` on the forged transformless hop must not
        override the computed status. If the GREEN implementation instead removes (or
        rejects) the caller-declared field entirely, the same forged hop without the
        declaration must still not be `exact` — the assertion is non-vacuous either way.
        """
        try:
            m = _mk(
                method="piecewise",
                params={},
                validated_sample=(0, 1),
                residual=0,
                exactness="exact",
            )
        except (TypeError, ValueError):
            m = _mk(method="piecewise", params={}, validated_sample=(0, 1), residual=0)
        self.assertNotEqual(
            _status(m),
            "exact",
            "caller-declared `exactness=\"exact\"` overrode the computed status",
        )

    # ------------------------------------------- positive controls (must stay green)

    def test_exact_rational_identity_over_uniform_enumeration_is_exact(self):
        """Positive control: a genuine exact-rational identity is `exact` and may bind."""
        m = _mk(
            method="identity",
            params=_IDENTITY_PARAMS,
            validated_sample=(0, 1, 2),
            residual=0,
        )
        self.assertEqual(_status(m), "exact")
        self.assertTrue(m.may_support_binding())

    def test_bounded_nonzero_residual_is_quantized_with_explicit_bound(self):
        """Positive control: bounded nonzero residual is `quantized` (T10), bound preserved.

        T10 bars a binding only for `unverified` hops; a `quantized` hop carrying an
        explicit finite residual bound stays binding-eligible.
        """
        m = _mk(
            method="affine",
            params={"offset": 0, "scale_num": 1, "scale_den": 2},
            validated_sample=(0, 1, 2),
            residual=2,
        )
        self.assertEqual(
            _status(m),
            "quantized",
            "a bounded nonzero residual must be `quantized`, not `exact`/`unverified`",
        )
        self.assertIsInstance(m.to_record()["residual"], int)
        self.assertEqual(m.to_record()["residual"], 2, "explicit residual bound not preserved")
        self.assertTrue(
            m.may_support_binding(),
            "a `quantized` hop with an explicit finite bound must remain binding-eligible",
        )

    def test_absent_residual_is_unverified_and_not_binding(self):
        """Positive control: no residual evidence at all cannot bind (T10)."""
        m = _mk(method="identity", params=_IDENTITY_PARAMS, validated_sample=(0, 1), residual=None)
        self.assertEqual(_status(m), "unverified")
        self.assertFalse(m.may_support_binding())

    def test_reconstruction_artifact_is_not_binding_eligible(self):
        """Positive control: a reconstruction artifact never supports a binding."""
        m = _mk(
            method="identity",
            params=_IDENTITY_PARAMS,
            validated_sample=(0, 1, 2),
            residual=0,
            reconstruction=True,
        )
        self.assertEqual(_status(m), "exact")
        self.assertFalse(m.may_support_binding())


if __name__ == "__main__":
    unittest.main()
