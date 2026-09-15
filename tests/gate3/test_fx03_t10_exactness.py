"""FX-3 regressions — T10 `exact` may not be manufactured by a declared zero residual.

Authority (binding, quoted from the frozen contract/design at base SHA
`8a224acdbbfc0665104b3b916e20697a162206fd`):

- `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:74-76` (FR-04):
  required result — "exact/quantized/unverified status is computed from exact-rational
  transform eligibility and actual sampled round-trip evidence, not caller-declared
  residuals"; acceptance — "forged zero residual cannot manufacture `exact`".
- `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md:310-323` (T10, FROZEN):
  "a hop is **`exact`** only when the transform is exact-rational **and** the validated sample
  residual is zero", otherwise `quantized` with an explicit residual bound, otherwise
  `unverified` and non-binding.
- `tests/gate3/test_fr04_mapping_authority.py:32-45` (read-only): `validated_sample` is the
  sampled enumerated source-PTS tick sequence; "the true source-frame of the i-th sampled tick
  is its presentation ordinal `i`"; `exact` requires "a measured round-trip residual of zero".
- `tests/gate3/test_fr15_full_chain.py:601-618,370-372` (read-only): identity over the
  non-unit-strided but uniform enumeration `(0, 10)`/`(0, 50)` on `timeline_to_rendered` must be
  `exact` (that hop's enumerated sample is timeline ticks and identity is definitionally the
  round trip there).

The defect these regressions freeze: `mapping.py`'s round-28 measured residual was
`integrality deviation + non-uniformity of the sample deltas`, which is zero for *any* uniformly
spaced sample under *any* integral affine scale. A caller-declared `residual=0` therefore
manufactured `exact` (and binding eligibility) for `2/1` over `(0,1,2)` and `1/2` over `(0,2,4)`
— see `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/certification-round-1/lane-b-probes/probe3_t10.py`.
These regressions fail on the base SHA for that authority-derived reason.
"""

import unittest

from gate3.mapping import (
    HOP_SOURCE_PTS_TO_FRAME,
    HOP_TIMELINE_TO_RENDERED,
    MappingArtifact,
)

SRC = HOP_SOURCE_PTS_TO_FRAME
RENDERED = HOP_TIMELINE_TO_RENDERED
_IDENTITY = {"offset": 0, "scale_num": 1, "scale_den": 1}


def _mk(
    *,
    method="affine",
    params=None,
    validated_sample=(0, 1, 2),
    residual=0,
    reconstruction=False,
    hop=SRC,
):
    """Build a synthetic mapping artifact with complete provenance."""
    return MappingArtifact(
        mapping_id="m-fx03",
        artifact_type="mapping_artifact",
        digest="d" * 64,
        parents=("ref-source",),
        retention="RETAIN",
        availability="AVAILABLE",
        hop=hop,
        method=method,
        params=dict(_IDENTITY if params is None else params),
        validated_sample=tuple(validated_sample),
        residual=residual,
        producer_attempt_id="att-fx03",
        reconstruction=reconstruction,
    )


def _status(m):
    return m.to_record()["exactness"]


# Shapes whose declared residual is 0 while the sampled round trip of the declared transform
# over the enumerated sample is measurably non-zero. Every one of these is classified `exact`
# (and `may_support_binding()` is True) on the base SHA.
_PERMISSIVE_SHAPES = (
    (
        "scale 2/1 over the unit-spaced source enumeration (0,1,2)",
        {"offset": 0, "scale_num": 2, "scale_den": 1},
        (0, 1, 2),
        SRC,
    ),
    (
        "scale 1/2 over the even-spaced source enumeration (0,2,4)",
        {"offset": 0, "scale_num": 1, "scale_den": 2},
        (0, 2, 4),
        SRC,
    ),
    (
        "scale 3/1 over the unit-spaced source enumeration (0,1,2)",
        {"offset": 0, "scale_num": 3, "scale_den": 1},
        (0, 1, 2),
        SRC,
    ),
    (
        "scale 2/1 over the even-spaced source enumeration (0,2,4)",
        {"offset": 0, "scale_num": 2, "scale_den": 1},
        (0, 2, 4),
        SRC,
    ),
    (
        "scale 5/1 over the unit-spaced source enumeration (0,1,2)",
        {"offset": 0, "scale_num": 5, "scale_den": 1},
        (0, 1, 2),
        SRC,
    ),
    (
        "scale 1/2 over the 4-spaced source enumeration (0,4,8)",
        {"offset": 0, "scale_num": 1, "scale_den": 2},
        (0, 4, 8),
        SRC,
    ),
    (
        "scale 1/3 over the 3-spaced source enumeration (0,3,6)",
        {"offset": 0, "scale_num": 1, "scale_den": 3},
        (0, 3, 6),
        SRC,
    ),
    (
        "unit scale with a non-zero offset over (0,1,2)",
        {"offset": 1, "scale_num": 1, "scale_den": 1},
        (0, 1, 2),
        SRC,
    ),
)


class Fx03T10ExactnessRegressions(unittest.TestCase):
    """RED: declared-zero residual cannot manufacture `exact` over a non-zero round trip."""

    # ------------------------------------------------------- RED (fail on the base SHA)

    def test_scale_two_over_unit_sample_cannot_be_exact(self):
        """`2/1` over `(0,1,2)`: T predicts frames (0,2,4) for ordinals (0,1,2)."""
        m = _mk(
            method="affine",
            params={"offset": 0, "scale_num": 2, "scale_den": 1},
            validated_sample=(0, 1, 2),
            residual=0,
        )
        self.assertNotEqual(
            _status(m),
            "exact",
            "declared zero residual manufactured `exact` for a 2/1 affine scale whose sampled "
            "round trip over (0,1,2) is non-zero",
        )
        self.assertEqual(_status(m), "unverified")
        self.assertFalse(m.may_support_binding())

    def test_half_scale_over_even_sample_cannot_be_exact(self):
        """`1/2` over `(0,2,4)`: a non-integral scale is not exact-rational eligible."""
        m = _mk(
            method="affine",
            params={"offset": 0, "scale_num": 1, "scale_den": 2},
            validated_sample=(0, 2, 4),
            residual=0,
        )
        self.assertNotEqual(
            _status(m),
            "exact",
            "declared zero residual manufactured `exact` for a 1/2 affine scale that is not "
            "exact-rational eligible over an integer enumeration",
        )
        self.assertEqual(_status(m), "unverified")
        self.assertFalse(m.may_support_binding())

    def test_any_declared_zero_residual_over_a_nonzero_roundtrip_cannot_be_exact(self):
        """Generalized: every permissive shape must be `unverified` and non-binding."""
        for label, params, sample, hop in _PERMISSIVE_SHAPES:
            with self.subTest(shape=label):
                m = _mk(
                    method="affine",
                    params=params,
                    validated_sample=sample,
                    residual=0,
                    hop=hop,
                )
                self.assertNotEqual(
                    _status(m),
                    "exact",
                    "declared zero residual manufactured `exact` for: " + label,
                )
                self.assertEqual(
                    _status(m),
                    "unverified",
                    "an unbounded non-zero sampled round trip must be `unverified` for: " + label,
                )
                self.assertFalse(
                    m.may_support_binding(),
                    "an `unverified` hop must not be binding-eligible for: " + label,
                )

    def test_bounded_nonzero_residual_for_a_nonintegral_scale_stays_quantized(self):
        """A declared bound that admits the measured round trip is `quantized`, not `unverified`."""
        m = _mk(
            method="affine",
            params={"offset": 0, "scale_num": 1, "scale_den": 2},
            validated_sample=(0, 1, 2),
            residual=2,
        )
        self.assertEqual(_status(m), "quantized")
        self.assertTrue(m.may_support_binding())

    # ----------------------------------------------- positive controls (already green at base)

    def test_identity_over_unit_source_enumeration_is_exact(self):
        """FR-04 positive control: an exact-rational identity over (0,1,2) is `exact`."""
        m = _mk(method="identity", params={}, validated_sample=(0, 1, 2), residual=0)
        self.assertEqual(_status(m), "exact")
        self.assertTrue(m.may_support_binding())

    def test_fr15_a5_control_identity_over_nonunit_uniform_sample_is_exact(self):
        """FR-15 a5 (read-only control): identity over (0,10) on timeline_to_rendered is `exact`."""
        m = _mk(
            method="identity",
            params={},
            validated_sample=(0, 10),
            residual=0,
            hop=RENDERED,
        )
        self.assertEqual(_status(m), "exact")
        self.assertTrue(m.may_support_binding())

    def test_fr15_chain_control_identity_over_placement_ticks_is_exact(self):
        """FR-15 chain (read-only control): identity over (0,50) on timeline_to_rendered is `exact`."""
        m = _mk(
            method="identity",
            params={},
            validated_sample=(0, 50),
            residual=0,
            hop=RENDERED,
        )
        self.assertEqual(_status(m), "exact")
        self.assertTrue(m.may_support_binding())

    def test_fr15_a5_affine_default_over_nonunit_sample_with_bound_is_quantized(self):
        """FR-15 a5 (read-only control): affine identity over (0,10) with bound 3 is `quantized`."""
        m = _mk(
            method="affine",
            params={},
            validated_sample=(0, 10),
            residual=3,
            hop=RENDERED,
        )
        self.assertEqual(_status(m), "quantized")
        self.assertTrue(m.may_support_binding())

    def test_fr04_negatives_remain_non_exact(self):
        """FR-04's own negatives stay non-exact under the corrected round trip."""
        nonuniform = _mk(
            method="affine",
            params=_IDENTITY,
            validated_sample=(0, 1000, 1250),
            residual=0,
        )
        self.assertNotEqual(_status(nonuniform), "exact")
        half = _mk(
            method="affine",
            params={"offset": 0, "scale_num": 1, "scale_den": 2},
            validated_sample=(0, 1, 2),
            residual=0,
        )
        self.assertNotEqual(_status(half), "exact")

    def test_transformless_and_absent_residual_remain_unverified(self):
        """T10: no evaluable transform, or no residual, is `unverified` and non-binding."""
        transformless = _mk(method="piecewise", params={}, validated_sample=(0, 1), residual=0)
        self.assertEqual(_status(transformless), "unverified")
        self.assertFalse(transformless.may_support_binding())
        absent = _mk(method="identity", params={}, validated_sample=(0, 1), residual=None)
        self.assertEqual(_status(absent), "unverified")
        self.assertFalse(absent.may_support_binding())
        empty = _mk(method="identity", params={}, validated_sample=(), residual=0)
        self.assertEqual(_status(empty), "unverified")

    def test_reconstruction_never_binds(self):
        """T10: a reconstruction hop is never binding-eligible."""
        m = _mk(
            method="identity",
            params={},
            validated_sample=(0, 1, 2),
            residual=0,
            reconstruction=True,
        )
        self.assertFalse(m.may_support_binding())


if __name__ == "__main__":
    unittest.main()
