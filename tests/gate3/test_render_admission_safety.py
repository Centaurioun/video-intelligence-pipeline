"""Gate-3 synthetic render ADMISSION tightening (S3-06) and pre-write validation (S3-04).

Two verified defects in ``SyntheticRenderAdapter.render`` are closed here:

S3-06 FAIL-OPEN: the synthetic-scope boundary was a NAME-MATCH denylist
(``plan.get("plan_scope") not in ("REAL","PRODUCTION")``), so a plan whose ``plan_scope`` key was
MISSING, lowercase (``"real"``), or an unknown token (``"REAL_ARCHIVE"``) was admitted and then
stamped ``scope="SYNTHETIC_FIXTURE"``. The typed producer ``EditPlanRevision`` already allowlists
``("REAL","SYNTHETIC_FIXTURE")``, so the render consumer must be at least as strict: admission is an
ALLOWLIST requiring exactly the checked ``SYNTHETIC_SCOPE``.

S3-04 SIDE EFFECT BEFORE VALIDATION: the output bytes were written BEFORE ``seg["placement_id"]``
was projected for the ``MappingArtifact.parents`` tuple, so an inline segment lacking
``placement_id`` wrote an unattributed artifact and then raised a raw ``KeyError``. Every check that
can fail -- including that projection -- must run before the first filesystem write, and the refusal
must be the canonical ``ValueError``.

Synthetic only: every fixture is a minimal in-tmp-path ISO-BMFF byte string and the only segment shape
is the module's own checked dict-segment form. No real, protected, or archive media is touched.
"""
import hashlib
import pathlib

import pytest

from gate3 import render_adapter

FIXTURE_BYTES = b"\x00\x00\x00\x08ftypisom"


def _source(tmp_path):
    """A distinct on-disk source; only used by the alias regression test (never written by a render)."""
    source = tmp_path / "source.bin"
    source.write_bytes(FIXTURE_BYTES)
    return source


def _placement(placement_id="PL-1"):
    """The checked inline dict-segment form, matching the module's own ``_checked_placement`` shape."""
    segment = {"timeline_start_ticks": 0, "timeline_end_ticks": 100}
    if placement_id is not None:
        segment["placement_id"] = placement_id
    return segment


_MISSING = object()      # sentinel: build the plan record with NO ``plan_scope`` key at all


def _plan(plan_scope=render_adapter.SYNTHETIC_SCOPE, segment=None):
    plan = {"plan_id": "plan-1", "placements": [segment or _placement()]}
    if plan_scope is not _MISSING:
        plan["plan_scope"] = plan_scope
    return plan


def _render(plan, out_path, **kwargs):
    return render_adapter.SyntheticRenderAdapter().render(plan, out_path=str(out_path), **kwargs)


def _assert_no_artifact(out_path):
    """A refused admission must leave NO artifact behind -- the write is a side effect, not a probe."""
    assert not pathlib.Path(out_path).exists(), f"refused render left an artifact at {out_path}"


# --- S3-06: admission is an allowlist over the checked synthetic scope -------------------------


def test_missing_plan_scope_is_refused_before_any_write(tmp_path):
    out = tmp_path / "out" / "rendered.bin"

    with pytest.raises(ValueError):
        _render(_plan(plan_scope=_MISSING), out)

    _assert_no_artifact(out)


def test_lowercase_real_plan_scope_is_refused_before_any_write(tmp_path):
    out = tmp_path / "out" / "rendered.bin"

    with pytest.raises(ValueError):
        _render(_plan(plan_scope="real"), out)

    _assert_no_artifact(out)


def test_unknown_plan_scope_is_refused_before_any_write(tmp_path):
    out = tmp_path / "out" / "rendered.bin"

    with pytest.raises(ValueError):
        _render(_plan(plan_scope="REAL_ARCHIVE"), out)

    _assert_no_artifact(out)


def test_checked_synthetic_scope_still_renders(tmp_path):
    """Positive control: the allowlisted scope renders, and the artifact is attributable."""
    out = tmp_path / "out" / "rendered.bin"

    rendered = _render(_plan(), out)

    artifact = rendered["artifact"]
    assert rendered["scope"] == render_adapter.SYNTHETIC_SCOPE
    assert artifact["artifact_id"] == rendered["artifact_id"]
    assert artifact["scope"] == render_adapter.SYNTHETIC_SCOPE
    assert len(rendered["segments"]) == 1
    assert rendered["segments"][0]["placement_id"] == "PL-1"
    written = pathlib.Path(rendered["path"]).read_bytes()
    assert written.startswith(b"G3RENDER\0")
    assert artifact["digest"] == hashlib.sha256(written).hexdigest()
    assert render_adapter.verify_rendered_output(artifact) is True


# --- S3-04: every failing check runs before the first write ------------------------------------


def test_segment_without_placement_id_is_refused_before_any_write(tmp_path):
    """A missing ``placement_id`` must be a checked refusal, NOT a KeyError after the write."""
    out = tmp_path / "out" / "nested" / "rendered.bin"

    with pytest.raises(ValueError):
        _render(_plan(segment=_placement(placement_id=None)), out)

    _assert_no_artifact(out)


# --- regression: the integrated alias guard still holds ----------------------------------------


def test_source_path_output_alias_is_still_refused(tmp_path):
    source = _source(tmp_path)
    before = hashlib.sha256(source.read_bytes()).hexdigest()

    with pytest.raises(ValueError):
        _render(_plan(), source, source_path=source)

    assert hashlib.sha256(source.read_bytes()).hexdigest() == before
