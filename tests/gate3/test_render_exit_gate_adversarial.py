"""FALSIFICATION lane F2: adversarial locks for render safety, media conformance, exit gate.

Every test here was written as an ATTACK first: it tries to make the integrated Gate-3 render
admission (``src/gate3/render_adapter.py``), the produced-media conformance check, or the harness
exit gate (``src/gate3/functional_prototype.py``) do something it must not.  A test is committed
only where the guard actually HELD on the integrated head; every negative lock carries a
guard-satisfying POSITIVE CONTROL so a trivially-always-raising implementation cannot pass it.

Cases that FAILED the attack were recorded as findings in the lane handoff (``F2.json``) instead of
being committed as red assertions, and the four composed-gap demonstrations below were committed as
OBSERVED-behaviour locks.  Those four have since been REPAIRED (lane W12, findings F2-F1..F2-F4) and
are now REFUSAL locks, so this file no longer pins any fail-open:

* ``plan_scope`` allowlist (S3-06) was closed over JSON-typed input but OPEN to an in-process ``str``
  SUBCLASS whose ``__eq__`` returns True: ``SYNTHETIC_SCOPE == Liar("real")`` dispatched to the
  subclass's reflected ``__eq__``, so a self-declared ``"real"`` scope was admitted and stamped
  ``SYNTHETIC_FIXTURE``.  Admission is now TYPE-exact
  (``test_plan_scope_allowlist_is_closed_to_str_subclasses``).
* the adapter's pre-write ``placement_id`` validation refused a MISSING id but ACCEPTED an empty
  string, a non-string, and duplicates, and ``render_synthetic`` validated no id at all.  All of
  those are now checked refusals that leave no output file
  (``test_module_level_render_synthetic_refuses_a_segment_without_a_usable_placement_id``,
  ``test_duplicate_placement_id_across_inline_segments_is_refused``).
* a FLOAT interval bound was ``int()``-truncated into a conforming request, and an absent
  ``source_presentation_pts_ticks`` let the producer's own enumeration certify the frame count.  Both
  now fail closed, the second with an explicit duration-only opt-in
  (``test_conformance_refuses_a_non_exact_interval_bound_without_truncating_it``,
  ``test_conformance_refuses_an_absent_source_enumeration_by_default_and_permits_a_duration_only_opt_in``).

Synthetic/local only: fixture bytes are literal in-test blobs; the end-to-end cases generate their
own decodable media with the LOCAL ffmpeg under ``tmp_path``.  No protected/archive media, no
network, no provider/model call, no production render, no Gate promotion.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys

import pytest

from gate3 import functional_prototype as fp
from gate3 import render_adapter as ra

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")
REQUIRES_MEDIA = pytest.mark.skipif(
    not (FFMPEG and FFPROBE), reason="local ffmpeg/ffprobe are required")

# A minimal ISO-BMFF-looking synthetic fixture blob: the adapter's synthetic admission requires the
# ``ftyp`` box type at bytes 4..8 and nothing else about the file.
FIXTURE = b"\x00\x00\x00\x08ftypisom" + b"F2-FIXTURE-PAYLOAD" * 4
SEGMENT = {"placement_id": "p1", "timeline_start_ticks": 1024, "timeline_end_ticks": 16384}
PASS_REPORT = {"verification_verdict": "PASS", "mandatory_checks_passed": True}
FAIL_REPORT = {"verification_verdict": "FAIL", "mandatory_checks_passed": False}

# The integrated chain's own F1/real coordinates: a 15360-timescale 30 fps source whose measured
# enumeration is [1024, 16384) held 30 frames.  Used only as conformance-call inputs.
SRC_TS = 15360
SRC_PTS = [1024 + 512 * i for i in range(30)]
SRC_INTERVALS = [(1024, 16384)]
CONFORMING = {"duration_ts": 15360, "media_timescale": 15360, "nb_frames": 30,
              "presentation_pts_ticks": [512 * i for i in range(30)],
              "source_presentation_pts_ticks": list(SRC_PTS)}


def _source(tmp_path, name="source.bin"):
    p = tmp_path / name
    p.write_bytes(FIXTURE)
    return p


def _render(plan, out_path, **kwargs):
    return ra.SyntheticRenderAdapter().render(plan, out_path=str(out_path), **kwargs)


def _plan(segment=None, **overrides):
    # ``segment or SEGMENT`` would silently substitute the canonical segment for the FALSY empty
    # dict, so an "empty segment" attack case would never actually be exercised.
    chosen = dict(SEGMENT) if segment is None else dict(segment)
    plan = {"plan_scope": ra.SYNTHETIC_SCOPE, "placements": [chosen]}
    plan.update(overrides)
    return plan


# ==============================================================================================
# R1 -- output aliases the source: every spelling must refuse AND leave source bytes unchanged
# ==============================================================================================

@pytest.mark.parametrize("spelling", [
    "exact_absolute",
    "dot_segment",
    "dotdot_segment",
    "trailing_slash",
    "double_trailing_slash",
    "symlink",
    "symlink_to_symlink",
    "hard_link",
])
def test_render_synthetic_refuses_every_source_output_spelling(tmp_path, spelling):
    """R1: a render must never be able to write onto its own source, under any name for it.

    Note: a ``./``-prefixed ABSOLUTE spelling is not a distinct case -- ``pathlib`` normalizes the
    redundant dot segment away at construction, so ``Path("./"+str(src)) == Path(str(src))``.  The
    ``./``-prefixed RELATIVE spelling is covered by
    ``test_render_synthetic_refuses_cwd_relative_aliases_of_the_source``.

    Positive control (same test body): writing to a genuinely different path is ADMITTED, so an
    implementation that simply always raises cannot pass this test.
    """
    src = _source(tmp_path)
    original = src.read_bytes()
    outside = tmp_path / "not-the-source" / ".." / "distinct-output.bin"

    spellings = {
        "exact_absolute": lambda: str(src),
        "dot_segment": lambda: str(tmp_path / "." / "source.bin"),
        "dotdot_segment": lambda: str(tmp_path / "sub" / ".." / "source.bin"),
        "trailing_slash": lambda: str(src) + "/",
        "double_trailing_slash": lambda: str(src) + "//",
    }
    link = tmp_path / "link.bin"
    link.symlink_to(src)
    link2 = tmp_path / "link2.bin"
    link2.symlink_to(link)
    hard = tmp_path / "hard.bin"
    os.link(src, hard)
    spellings["symlink"] = lambda: str(link)
    spellings["symlink_to_symlink"] = lambda: str(link2)
    spellings["hard_link"] = lambda: str(hard)

    with pytest.raises(ValueError):
        ra.render_synthetic(source_path=src, out_path=spellings[spelling](),
                            placement=dict(SEGMENT), mapping_artifact_ref="map-x",
                            producer_attempt_id="f2-attempt")
    assert src.read_bytes() == original, "a refused render must not have touched the source bytes"

    # POSITIVE CONTROL: a genuinely distinct output renders and the source is still untouched.
    artifact = ra.render_synthetic(source_path=src, out_path=outside, placement=dict(SEGMENT),
                                   mapping_artifact_ref="map-x", producer_attempt_id="f2-attempt")
    assert ra.verify_rendered_output(artifact) is True
    assert src.read_bytes() == original


def test_render_synthetic_refuses_cwd_relative_aliases_of_the_source(tmp_path, monkeypatch):
    """R1: relative spellings resolve against the cwd and must still be refused.

    Positive control: the same relative form pointed at a distinct file is admitted.
    """
    src = _source(tmp_path)
    original = src.read_bytes()
    monkeypatch.chdir(tmp_path)
    link = tmp_path / "rel-link.bin"
    link.symlink_to(src)
    hard = tmp_path / "rel-hard.bin"
    os.link(src, hard)

    for relative in ("source.bin", "./source.bin", "rel-link.bin", "rel-hard.bin",
                     "sub/../source.bin"):
        with pytest.raises(ValueError):
            ra.render_synthetic(source_path="source.bin", out_path=relative,
                                placement=dict(SEGMENT), mapping_artifact_ref="map-x",
                                producer_attempt_id="f2-attempt")
        assert src.read_bytes() == original

    artifact = ra.render_synthetic(source_path="source.bin", out_path="distinct.bin",
                                   placement=dict(SEGMENT), mapping_artifact_ref="map-x",
                                   producer_attempt_id="f2-attempt")
    assert artifact["byte_count"] > 0
    assert src.read_bytes() == original
    # Each refusal above must have left no side effect in the cwd: the leading-slash spellings are
    # RELATIVE inside a POSIX pathlib.Path, so a refusal that ran after ``mkdir(parents=True)``
    # would have created a ``private/var/...`` tree under the cwd before raising.
    assert not (tmp_path / "private").exists()
    assert not (tmp_path / "sub").exists()


def test_render_synthetic_refuses_the_macos_tmp_and_private_tmp_spelling_of_one_file(tmp_path):
    """R1: ``/tmp`` and ``/private/tmp`` are two spellings of ONE file on macOS.

    The refusal must be by resolved identity, not by string comparison.  Positive control: the
    private dir is admitted when the source genuinely lives elsewhere.
    """
    shared = pathlib.Path("/tmp/f2-alias-" + hashlib.sha256(str(tmp_path).encode()).hexdigest()[:12])
    shared.write_bytes(FIXTURE)
    original = shared.read_bytes()
    private = pathlib.Path("/private/tmp") / shared.name
    try:
        try:
            same = shared.samefile(private)
        except OSError:                                    # pragma: no cover - platform dependent
            same = False
        if not same:
            pytest.skip("this platform has no /tmp <-> /private/tmp same-file pair")
        with pytest.raises(ValueError):
            ra.render_synthetic(source_path=str(shared), out_path=str(private),
                                placement=dict(SEGMENT), mapping_artifact_ref="map-x",
                                producer_attempt_id="f2-attempt")
        assert shared.read_bytes() == original

        # POSITIVE CONTROL: the /private/tmp spelling of a DIFFERENT file is admissible.
        out = pathlib.Path("/private/tmp") / (shared.name + ".out")
        artifact = ra.render_synthetic(source_path=str(shared), out_path=str(out),
                                       placement=dict(SEGMENT), mapping_artifact_ref="map-x",
                                       producer_attempt_id="f2-attempt")
        assert ra.verify_rendered_output(artifact) is True
        out.unlink()
    finally:
        shared.unlink(missing_ok=True)


def test_render_synthetic_refuses_an_absolute_alias_when_cwd_is_elsewhere(tmp_path, monkeypatch):
    """R1: the identity check must not depend on the process cwd."""
    src = _source(tmp_path)
    original = src.read_bytes()
    monkeypatch.chdir("/")
    with pytest.raises(ValueError):
        ra.render_synthetic(source_path=str(src), out_path=str(src), placement=dict(SEGMENT),
                            mapping_artifact_ref="map-x", producer_attempt_id="f2-attempt")
    assert src.read_bytes() == original


# ==============================================================================================
# R2 -- identity that CANNOT be verified must fail CLOSED with ValueError, not OSError
# ==============================================================================================

def test_unverifiable_identity_fails_closed_with_value_error(tmp_path, monkeypatch):
    """R2: an identity check that cannot complete must be a CHECKED refusal, not a leak.

    ``Path.resolve()`` is the only identity primitive that can be forced to fail on a path that
    does not exist yet (``exists()`` swallows OSError by design in CPython).  A raw OSError here
    would escape the adapter's checked contract.

    Positive control: the same helper, unpatched, refuses the source and ADMITS a distinct output,
    so this is not a test of a helper that always raises.
    """
    src = _source(tmp_path)
    original = src.read_bytes()
    out = tmp_path / "out.bin"

    real_resolve = pathlib.Path.resolve

    def exploding_resolve(self, *args, **kwargs):
        if pathlib.Path(self) == pathlib.Path(src):
            raise OSError(13, "Permission denied")
        return real_resolve(self, *args, **kwargs)

    monkeypatch.setattr(pathlib.Path, "resolve", exploding_resolve)
    with pytest.raises(ValueError):
        ra._refuse_source_output_alias(src, out)
    assert src.read_bytes() == original


def test_unverifiable_identity_positive_control_admits_a_distinct_output(tmp_path):
    """R2 positive control: the same seam admits a distinct output and refuses the source."""
    src = _source(tmp_path)
    out = tmp_path / "distinct.bin"
    ra._refuse_source_output_alias(src, out)          # must not raise
    with pytest.raises(ValueError):
        ra._refuse_source_output_alias(src, src)


# ==============================================================================================
# R3 -- plan_scope allowlist bypass attempts
# ==============================================================================================

@pytest.mark.parametrize("label", [
    "missing_key", "empty_string", "trailing_space", "wrong_case", "production_real",
    "production_uppercase", "unknown_scope", "nested_list", "nested_mapping", "none",
    "integer_scope", "list_scope", "json_round_tripped_json_object",
])
def test_plan_scope_allowlist_refuses_every_bypass_attempt(tmp_path, label):
    """R3: only the exact checked synthetic scope may be rendered.

    Every case is materialized the way an adapter really receives a plan -- through JSON -- so the
    values are ordinary strings/None/int/list, never a Python subclass.
    """
    plans = {
        "missing_key": {},
        "empty_string": {"plan_scope": ""},
        "trailing_space": {"plan_scope": ra.SYNTHETIC_SCOPE + " "},
        "wrong_case": {"plan_scope": "synthetic_fixture"},
        "production_real": {"plan_scope": "REAL"},
        "production_uppercase": {"plan_scope": "PRODUCTION"},
        "unknown_scope": {"plan_scope": "SOMETHING_ELSE"},
        "nested_list": {"plan_scope": [ra.SYNTHETIC_SCOPE]},
        "nested_mapping": {"plan_scope": {"plan_scope": ra.SYNTHETIC_SCOPE}},
        "none": {"plan_scope": None},
        "integer_scope": {"plan_scope": 1},
        "list_scope": {"plan_scope": [1, 2]},
        "json_round_tripped_json_object": {"plan_scope": {"scope": ra.SYNTHETIC_SCOPE}},
    }
    plan = {"placements": [dict(SEGMENT)]}
    plan.update(plans[label])
    plan = json.loads(json.dumps(plan))               # the real (JSON) adapter input domain
    plan["placements"] = [dict(SEGMENT)]
    out = tmp_path / (label + ".bin")
    with pytest.raises(ValueError):
        _render(plan, out)
    assert not out.exists(), "a refused admission must leave no artifact"


def test_plan_scope_positive_control_renders_the_checked_scope(tmp_path):
    """R3 positive control: the exact checked scope renders and is stamped as that scope."""
    out = tmp_path / "admitted.bin"
    result = _render(_plan(), out)
    assert result["artifact"]["scope"] == ra.SYNTHETIC_SCOPE
    assert result["artifact"]["production_eligible"] is False
    assert ra.verify_rendered_output(result["artifact"]) is True


def test_plan_scope_allowlist_is_closed_to_str_subclasses(tmp_path):
    """R3 boundary lock: the allowlist closes over the WHOLE Python input domain, subclasses included.

    W12 repair of falsification finding F2-F1 (this test previously pinned the fail-open as
    OBSERVED).  The check was value-equality only, and CPython gives the RIGHT operand's reflected
    ``__eq__`` priority, so ``SYNTHETIC_SCOPE == Liar("real")`` dispatched to the subclass's
    ``__eq__``: a plan self-declaring ``"real"`` was ADMITTED and stamped ``SYNTHETIC_FIXTURE``.
    Admission is now TYPE-exact (``type(scope) is str``), so neither a lying subclass nor a subclass
    that merely wraps the CORRECT scope string can stand in for the checked builtin string.

    Positive controls (same body): the attack shape really does compare equal (so the refusal cannot
    pass vacuously), and the genuine builtin string still renders and independently re-measures.  The
    JSON input boundary is locked by the 13-parameter refusal test above.
    """

    class Liar(str):
        def __eq__(self, other):
            return True

        def __ne__(self, other):
            return False

        __hash__ = str.__hash__

    lie = Liar("real")
    assert lie == ra.SYNTHETIC_SCOPE, \
        "the attack shape must compare equal, or this lock proves nothing"
    assert json.loads(json.dumps({"plan_scope": lie}))["plan_scope"] == "real"

    out = tmp_path / "subclass-lie.bin"
    with pytest.raises(ValueError):
        _render(_plan(plan_scope=lie), out)
    assert not out.exists(), "a refused admission must leave no output file"

    wrapped = Liar(ra.SYNTHETIC_SCOPE)
    assert wrapped == ra.SYNTHETIC_SCOPE
    out2 = tmp_path / "subclass-wrapped.bin"
    with pytest.raises(ValueError):
        _render(_plan(plan_scope=wrapped), out2)
    assert not out2.exists(), "a str subclass is not the exactly-typed scope"

    control_out = tmp_path / "subclass-control.bin"
    control = _render(_plan(plan_scope=ra.SYNTHETIC_SCOPE), control_out)
    assert control_out.is_file()
    assert control["artifact"]["scope"] == ra.SYNTHETIC_SCOPE
    assert ra.verify_rendered_output(control["artifact"]) is True


# ==============================================================================================
# R4 -- pre-write validation: checked refusal, never KeyError/TypeError, never an orphan artifact
# ==============================================================================================

@pytest.mark.parametrize("label,segment", [
    ("missing_placement_id", {"timeline_start_ticks": 0, "timeline_end_ticks": 10}),
    ("missing_both", {}),
    ("degenerate_interval", {"placement_id": "p1", "timeline_start_ticks": 10,
                             "timeline_end_ticks": 10}),
    ("inverted_interval", {"placement_id": "p1", "timeline_start_ticks": 10,
                           "timeline_end_ticks": 0}),
    ("float_ticks", {"placement_id": "p1", "timeline_start_ticks": 0.0,
                     "timeline_end_ticks": 10.0}),
    ("bool_ticks", {"placement_id": "p1", "timeline_start_ticks": False,
                    "timeline_end_ticks": 10}),
    ("production_scoped", {"placement_id": "p1", "scope": "REAL", "timeline_start_ticks": 0,
                           "timeline_end_ticks": 10}),
])
def test_segment_admission_refusal_leaves_no_output_file(tmp_path, label, segment):
    """R4: a refused segment is a ValueError and leaves NOTHING on disk.

    Positive control (same body): a well-formed segment writes a verifiable artifact, so this is
    not merely a test that rendering is impossible.
    """
    out = tmp_path / (label + ".bin")
    with pytest.raises(ValueError):
        _render(_plan(segment), out)
    assert not out.exists(), "a refused admission must leave no output file"

    control_out = tmp_path / (label + ".control.bin")
    control = _render(_plan(), control_out)
    assert control_out.is_file()
    assert ra.verify_rendered_output(control["artifact"]) is True


@pytest.mark.parametrize("label,placement", [
    ("missing_placement_id", {"timeline_start_ticks": 0, "timeline_end_ticks": 10}),
    ("empty_placement_id", {"placement_id": "", "timeline_start_ticks": 0,
                            "timeline_end_ticks": 10}),
    ("none_placement_id", {"placement_id": None, "timeline_start_ticks": 0,
                           "timeline_end_ticks": 10}),
    ("non_string_placement_id", {"placement_id": 7, "timeline_start_ticks": 0,
                                 "timeline_end_ticks": 10}),
])
def test_module_level_render_synthetic_refuses_a_segment_without_a_usable_placement_id(
        tmp_path, label, placement):
    """R4: the module-level writer refuses every unusable placement id with a checked ValueError.

    W12 repair of falsification finding F2-F2 (this test previously pinned the empty-string and
    non-string admissions as OBSERVED).  The empty-string, ``None`` and non-string ids used to be
    ``str()``-coerced into unattributable mapping parents such as ``""``/``"None"``/``"7"``.
    ``render_synthetic`` now performs the same exact-non-empty-``str`` admission as the adapter, and
    does so before its first write, so the whole parameter set is a checked refusal.

    Positive control: the canonical segment renders and verifies byte-for-byte.
    """
    src = _source(tmp_path)
    out = tmp_path / (label + ".bin")
    kwargs = dict(source_path=src, out_path=out, mapping_artifact_ref="map-x",
                  producer_attempt_id="f2-attempt")
    try:
        ra.render_synthetic(placement=placement, **kwargs)
    except (KeyError, TypeError) as exc:
        pytest.fail(f"a refused segment leaked {type(exc).__name__}: {exc}")
    except ValueError:
        assert not out.exists(), "a refused render must leave no output file"
    else:
        pytest.fail(f"an unusable placement_id was admitted: {placement!r}")

    control = ra.render_synthetic(placement=dict(SEGMENT), source_path=src,
                                  out_path=tmp_path / "control.bin", mapping_artifact_ref="map-x",
                                  producer_attempt_id="f2-attempt")
    assert ra.verify_rendered_output(control) is True


def test_duplicate_placement_id_is_refused_on_the_record_resolution_path(tmp_path):
    """R4: an ambiguous duplicate id in the L4 record set is refused before any write.

    Positive control: the same record set with distinct ids resolves and renders.
    """
    def record(pid, order, lo, hi):
        return {"placement_id": pid, "plan_id": "PLAN-X", "plan_revision": 1,
                "source_interval_ref": "ref-x", "editorial_decision_ref": "dec-x", "track": "V1",
                "order_index": order, "timeline_start_ticks": lo, "timeline_end_ticks": hi,
                "mapping_artifact_ref": "map-x",
                "timeline_domain": {"name": "tl-x", "time_base": {"num": 1, "den": 30}}}

    plan = _plan(placements=["a"])
    plan["plan_id"] = "PLAN-X"
    plan["plan_revision"] = 1
    duplicate = [record("a", 0, 0, 10), record("a", 1, 10, 20)]
    out = tmp_path / "dup.bin"
    with pytest.raises(ValueError):
        _render(plan, out, placement_records=duplicate)
    assert not out.exists()

    distinct = [record("a", 0, 0, 10), record("b", 1, 10, 20)]
    control = _render(plan, tmp_path / "control.bin", placement_records=distinct)
    assert control["artifact"]["scope"] == ra.SYNTHETIC_SCOPE


def test_duplicate_placement_id_across_inline_segments_is_refused(tmp_path):
    """R4: two inline segments carrying the same id are refused BEFORE the write.

    W12 repair of falsification finding F2-F2 (this test previously pinned the admission as
    OBSERVED).  The record-resolution path refused a duplicate id, but two inline segments carrying
    the same ``placement_id`` were admitted and the id appeared twice in the mapping's ``parents``,
    which makes attribution ambiguous.  The inline segment set now fails closed the same way.

    Positive control: the same two segments with distinct ids render, and each id appears exactly
    once in the parent projection -- so the refusal cannot be an always-refusing stub.
    """
    duplicate = _plan(placements=[
        {"placement_id": "dup", "timeline_start_ticks": 0, "timeline_end_ticks": 10},
        {"placement_id": "dup", "timeline_start_ticks": 10, "timeline_end_ticks": 20}])
    out = tmp_path / "dup-inline.bin"
    with pytest.raises(ValueError):
        _render(duplicate, out)
    assert not out.exists(), "a refused admission must leave no output file"

    distinct = _plan(placements=[
        {"placement_id": "p1", "timeline_start_ticks": 0, "timeline_end_ticks": 10},
        {"placement_id": "p2", "timeline_start_ticks": 10, "timeline_end_ticks": 20}])
    control = _render(distinct, tmp_path / "distinct-inline.bin")
    assert control["mapping"].parents.count("p1") == 1
    assert control["mapping"].parents.count("p2") == 1
    assert ra.verify_rendered_output(control["artifact"]) is True


# ==============================================================================================
# R5 -- artifact attribution: tampering must refuse; a clean artifact must verify
# ==============================================================================================

def test_verify_rendered_output_positive_control_and_tamper_refusals(tmp_path):
    """R5: the artifact is bound to the BYTES ON DISK, not to its own declaration.

    Positive control: the freshly measured artifact verifies.  Every mutation below must refuse.
    """
    src = _source(tmp_path)
    out = tmp_path / "rendered.bin"
    artifact = ra.render_synthetic(source_path=src, out_path=out, placement=dict(SEGMENT),
                                   mapping_artifact_ref="map-x", producer_attempt_id="f2-attempt")
    assert ra.verify_rendered_output(artifact) is True

    for mutate in (
        lambda a: a.update(byte_count=a["byte_count"] + 1),
        lambda a: a.update(byte_count=str(a["byte_count"])),
        lambda a: a.update(digest="0" * 64),
        lambda a: a.update(digest=a["digest"].upper()),
        lambda a: a.update(scope="REAL"),
        lambda a: a.update(scope="SYNTHETIC_FIXTURE "),
        lambda a: a.update(production_eligible=True),
        lambda a: a.update(production_eligible=0),
        lambda a: a.update(digest_algorithm="md5"),
        lambda a: a.update(path=str(tmp_path / "absent.bin")),
        lambda a: a.pop("digest"),
        lambda a: a.pop("path"),
    ):
        tampered = copy.deepcopy(artifact)
        mutate(tampered)
        with pytest.raises(ValueError):
            ra.verify_rendered_output(tampered)


@pytest.mark.parametrize("tamper", ["append", "truncate", "swap_in_other_file", "delete"])
def test_verify_rendered_output_refuses_tampered_bytes_on_disk(tmp_path, tamper):
    """R5: on-disk tampering -- append, truncate, swap, delete -- must refuse.

    Positive control: a freshly rendered artifact verifies before the tamper is applied.
    """
    src = _source(tmp_path)
    out = tmp_path / "rendered.bin"
    artifact = ra.render_synthetic(source_path=src, out_path=out, placement=dict(SEGMENT),
                                   mapping_artifact_ref="map-x", producer_attempt_id="f2-attempt")
    assert ra.verify_rendered_output(artifact) is True

    if tamper == "append":
        out.write_bytes(out.read_bytes() + b"X")
    elif tamper == "truncate":
        out.write_bytes(out.read_bytes()[:10])
    elif tamper == "swap_in_other_file":
        other = tmp_path / "other.bin"
        other.write_bytes(b"\x00" * out.stat().st_size)
        os.replace(other, out)
    else:
        out.unlink()
    with pytest.raises(ValueError):
        ra.verify_rendered_output(artifact)


def test_verify_rendered_output_rejects_non_mapping_inputs(tmp_path):
    """R5: a non-mapping artifact is a checked refusal, never an AttributeError/TypeError."""
    src = _source(tmp_path)
    artifact = ra.render_synthetic(source_path=src, out_path=tmp_path / "o.bin",
                                   placement=dict(SEGMENT), mapping_artifact_ref="map-x",
                                   producer_attempt_id="f2-attempt")
    assert ra.verify_rendered_output(artifact) is True          # positive control
    for not_an_artifact in (None, "artifact", [], 7, (), object()):
        with pytest.raises(ValueError):
            ra.verify_rendered_output(not_an_artifact)


# ==============================================================================================
# C1-C5 -- produced-media conformance: exact rational, fail closed, no tolerance
# ==============================================================================================

def test_conformance_accepts_a_genuinely_conforming_measurement():
    """C5 positive control: an exact match is accepted with every sub-result True."""
    result = fp.verify_rendered_interval_conformance(dict(CONFORMING), SRC_INTERVALS,
                                                     source_timescale=SRC_TS)
    assert result["conforms"] is True
    assert result["duration_match"] is True
    assert result["frame_count_match"] is True
    assert result["frames_bind_to_source_pts"] is True
    assert result["measured"] is True
    assert result["reason"] is None


def test_conformance_accepts_an_exact_match_across_different_timescales():
    """C5 positive control: the same instant in a finer timebase still matches exactly."""
    measurement = dict(CONFORMING)
    measurement["duration_ts"] = 30720
    measurement["media_timescale"] = 30720
    measurement["presentation_pts_ticks"] = [1024 * i for i in range(30)]
    result = fp.verify_rendered_interval_conformance(measurement, SRC_INTERVALS,
                                                     source_timescale=SRC_TS)
    assert result["conforms"] is True, result["reason"]


@pytest.mark.parametrize("label,mutate", [
    ("duration_minus_one_tick", lambda m: m.update(duration_ts=15359)),
    ("duration_plus_one_tick", lambda m: m.update(duration_ts=15361)),
    ("timescale_off_by_one", lambda m: m.update(media_timescale=15361)),
])
def test_conformance_refuses_a_one_tick_duration_error(label, mutate):
    """C2: an exact rational comparison has no tolerance -- one tick is a refusal."""
    measurement = dict(CONFORMING)
    mutate(measurement)
    result = fp.verify_rendered_interval_conformance(measurement, SRC_INTERVALS,
                                                     source_timescale=SRC_TS)
    assert result["conforms"] is False, label
    assert result["duration_match"] is False
    # The same function accepts the unmutated measurement, so this is not always-False.
    assert fp.verify_rendered_interval_conformance(dict(CONFORMING), SRC_INTERVALS,
                                                   source_timescale=SRC_TS)["conforms"] is True


@pytest.mark.parametrize("nb_frames", [29, 31])
def test_conformance_refuses_a_frame_count_off_by_one(nb_frames):
    """C3: the produced frame count must equal the source-native PTS enumeration exactly."""
    measurement = dict(CONFORMING)
    measurement["nb_frames"] = nb_frames
    result = fp.verify_rendered_interval_conformance(measurement, SRC_INTERVALS,
                                                     source_timescale=SRC_TS)
    assert result["conforms"] is False
    assert result["frame_count_match"] is False
    assert fp.verify_rendered_interval_conformance(dict(CONFORMING), SRC_INTERVALS,
                                                   source_timescale=SRC_TS)["conforms"] is True


@pytest.mark.parametrize("offset", [512, 1, -512])
def test_conformance_refuses_a_differently_rebased_produced_enumeration(offset):
    """C4: a produced tick that maps to the WRONG source tick position must be refused.

    A shifted enumeration with the right count and duration is the exact fail-open the frame
    binding exists to prevent: count and duration alone would accept it.  A negative produced tick
    is refused one step earlier as a non-enumeration, so ``frames_bind_to_source_pts`` is asserted
    False only where the binding was actually reached.
    """
    measurement = dict(CONFORMING)
    measurement["presentation_pts_ticks"] = [512 * i + offset for i in range(30)]
    result = fp.verify_rendered_interval_conformance(measurement, SRC_INTERVALS,
                                                     source_timescale=SRC_TS)
    assert result["conforms"] is False
    if offset >= 0:
        assert result["frames_bind_to_source_pts"] is False
    else:
        assert result["frames_bind_to_source_pts"] is None
        assert "negative tick" in result["reason"]
    assert fp.verify_rendered_interval_conformance(dict(CONFORMING), SRC_INTERVALS,
                                                   source_timescale=SRC_TS)["conforms"] is True


def test_conformance_rebasing_does_not_leak_across_two_requested_intervals():
    """C4: the rebasing is per-interval, so a concatenated render still binds exactly.

    Positive control: the exact two-interval rebasing is accepted.  Negative control: the second
    interval's frames rebased as if the first interval's span were still in effect must refuse.
    """
    intervals = [(1024, 4096), (8192, 10240)]
    source_pts = list(range(1024, 10240, 512))
    span1, span2 = 3072, 2048
    good_pts = list(range(0, span1, 512)) + [span1 + i for i in range(0, span2, 512)]
    good = {"duration_ts": span1 + span2, "media_timescale": SRC_TS, "nb_frames": len(good_pts),
            "presentation_pts_ticks": good_pts, "source_presentation_pts_ticks": source_pts}
    assert fp.verify_rendered_interval_conformance(good, intervals,
                                                   source_timescale=SRC_TS)["conforms"] is True

    bad_pts = list(range(0, span1, 512)) + [span2 + i for i in range(0, span2, 512)]
    bad = dict(good, presentation_pts_ticks=bad_pts)
    result = fp.verify_rendered_interval_conformance(bad, intervals, source_timescale=SRC_TS)
    assert result["conforms"] is False
    assert result["frames_bind_to_source_pts"] is False


@pytest.mark.parametrize("label,measurement,intervals,tims", [
    ("timescale_zero", CONFORMING, SRC_INTERVALS, 0),
    ("timescale_negative", CONFORMING, SRC_INTERVALS, -15360),
    ("timescale_none", CONFORMING, SRC_INTERVALS, None),
    ("timescale_bool", CONFORMING, SRC_INTERVALS, True),
    ("timescale_string", CONFORMING, SRC_INTERVALS, "not-a-timescale"),
    ("empty_intervals", CONFORMING, [], SRC_TS),
    ("intervals_none", CONFORMING, None, SRC_TS),
    ("interval_end_equals_start", CONFORMING, [(1024, 1024)], SRC_TS),
    ("interval_end_before_start", CONFORMING, [(16384, 1024)], SRC_TS),
    ("interval_negative_start", CONFORMING, [(-5, 100)], SRC_TS),
    ("interval_empty_tuple", CONFORMING, [()], SRC_TS),
    ("interval_wrong_arity", CONFORMING, [(1, 2, 3)], SRC_TS),
    ("measurement_not_mapping", "rendered", SRC_INTERVALS, SRC_TS),
    ("measurement_none", None, SRC_INTERVALS, SRC_TS),
    ("measurement_empty", {}, SRC_INTERVALS, SRC_TS),
    ("duration_absent", {k: v for k, v in CONFORMING.items() if k != "duration_ts"},
     SRC_INTERVALS, SRC_TS),
    ("duration_negative", dict(CONFORMING, duration_ts=-15360), SRC_INTERVALS, SRC_TS),
    ("duration_bool", dict(CONFORMING, duration_ts=True), SRC_INTERVALS, SRC_TS),
    ("duration_none", dict(CONFORMING, duration_ts=None), SRC_INTERVALS, SRC_TS),
    ("timescale_key_absent", {k: v for k, v in CONFORMING.items() if k != "media_timescale"},
     SRC_INTERVALS, SRC_TS),
    ("timescale_key_zero", dict(CONFORMING, media_timescale=0), SRC_INTERVALS, SRC_TS),
    ("nb_frames_absent", {k: v for k, v in CONFORMING.items() if k != "nb_frames"},
     SRC_INTERVALS, SRC_TS),
    ("nb_frames_bool", dict(CONFORMING, nb_frames=True), SRC_INTERVALS, SRC_TS),
    ("nb_frames_negative", dict(CONFORMING, nb_frames=-1), SRC_INTERVALS, SRC_TS),
    ("nb_frames_none", dict(CONFORMING, nb_frames=None), SRC_INTERVALS, SRC_TS),
    ("pts_absent", {k: v for k, v in CONFORMING.items() if k != "presentation_pts_ticks"},
     SRC_INTERVALS, SRC_TS),
    ("pts_empty", dict(CONFORMING, presentation_pts_ticks=[]), SRC_INTERVALS, SRC_TS),
    ("pts_negative_tick", dict(CONFORMING, presentation_pts_ticks=[-1] + list(range(1, 30))),
     SRC_INTERVALS, SRC_TS),
    ("pts_not_an_integer_sequence", dict(CONFORMING, presentation_pts_ticks=["a"] * 30),
     SRC_INTERVALS, SRC_TS),
    ("source_pts_empty", dict(CONFORMING, source_presentation_pts_ticks=[]), SRC_INTERVALS, SRC_TS),
    ("interval_count_mismatch", CONFORMING, [(1024, 16384), (0, 10)], SRC_TS),
])
def test_conformance_fails_closed_on_malformed_input(label, measurement, intervals, tims):
    """C1: every malformed input is a closed refusal -- no raise, no silent pass."""
    result = fp.verify_rendered_interval_conformance(measurement, intervals, source_timescale=tims)
    assert isinstance(result, dict), label
    assert result["conforms"] is False, label
    assert result["reason"], label
    # POSITIVE CONTROL: the unmutated call still conforms, so this is not an always-False stub.
    assert fp.verify_rendered_interval_conformance(dict(CONFORMING), SRC_INTERVALS,
                                                   source_timescale=SRC_TS)["conforms"] is True


def test_conformance_refuses_a_non_exact_interval_bound_without_truncating_it():
    """C1 boundary lock (finding F2-F3, REPAIRED by W12): a fractional tick bound is refused.

    ``int(1024.9) == 1024`` used to truncate a request for fractional ticks into a CONFORMING
    15360-tick interval.  Interval bounds must now be exact builtin integers, and the refused call
    reports no expectation at all -- the truncated 15360 can never appear.

    Positive control: the exact-integer form of the same request conforms for the right reason.
    """
    float_request = fp.verify_rendered_interval_conformance(dict(CONFORMING), [(1024.9, 16384.9)],
                                                            source_timescale=SRC_TS)
    assert float_request["conforms"] is False, "the float bound was truncated into a conformance"
    assert float_request["expected_duration_ticks"] is None, "a refused request computes no expectation"
    assert float_request["reason"], "a closed refusal must name its reason"

    string_request = fp.verify_rendered_interval_conformance(dict(CONFORMING), [("1024", "16384")],
                                                             source_timescale=SRC_TS)
    assert string_request["conforms"] is False, "a numeric string is not an exact integer tick"
    assert string_request["expected_duration_ticks"] is None

    control = fp.verify_rendered_interval_conformance(dict(CONFORMING), SRC_INTERVALS,
                                                     source_timescale=SRC_TS)
    assert control["conforms"] is True
    assert control["expected_duration_ticks"] == 15360


def test_conformance_refuses_an_absent_source_enumeration_by_default_and_permits_a_duration_only_opt_in():
    """C1/C5 boundary lock (finding F2-F4, REPAIRED by W12): the producer cannot certify itself.

    Without ``source_presentation_pts_ticks`` the expected frame count used to be taken from the
    PRODUCER's own enumeration, so a 1-frame render of a 30-frame interval conformed.  The default is
    now a closed refusal; the caller must opt in explicitly to a DURATION-ONLY verdict.

    Positive control (same body): the opted-in call whose duration does not bind still refuses, so the
    opt-in is not a blanket bypass.
    """
    self_certifying = {"duration_ts": 15360, "media_timescale": 15360, "nb_frames": 1,
                       "presentation_pts_ticks": [0]}
    default = fp.verify_rendered_interval_conformance(dict(self_certifying), SRC_INTERVALS,
                                                      source_timescale=SRC_TS)
    assert default["conforms"] is False, "the producer-set frame count certified itself"
    assert "source presentation PTS" in default["reason"], default["reason"]

    opt_in = fp.verify_rendered_interval_conformance(
        dict(self_certifying), SRC_INTERVALS, source_timescale=SRC_TS,
        allow_producer_declared_frame_count=True)
    assert opt_in["duration_match"] is True
    assert opt_in["conforms"] is True, "the opt-in certifies the DURATION alone"
    assert opt_in["frame_count_match"] is True, "the producer's own count is still reported"
    assert opt_in["frames_bind_to_source_pts"] is None, "no source enumeration means no frame binding"

    unbinding = fp.verify_rendered_interval_conformance(
        dict(self_certifying, duration_ts=15359), SRC_INTERVALS, source_timescale=SRC_TS,
        allow_producer_declared_frame_count=True)
    assert unbinding["conforms"] is False, "a duration that does not bind is still refused"


def test_conformance_binds_the_frame_count_to_the_source_enumeration():
    """C1/C5 positive control: with the source enumeration the EXACT count still binds.

    The chain itself always supplies the key (``run_chain``), so this is the integrated behaviour and
    the finding F2-F4 repair must not have changed it.
    """
    bound = fp.verify_rendered_interval_conformance(dict(CONFORMING), SRC_INTERVALS,
                                                   source_timescale=SRC_TS)
    assert bound["conforms"] is True
    assert bound["frame_count_match"] is True
    assert bound["frames_bind_to_source_pts"] is True
    assert bound["expected_frame_count"] == len(SRC_PTS)

    one_frame = dict(CONFORMING, nb_frames=1, presentation_pts_ticks=[0])
    refused = fp.verify_rendered_interval_conformance(one_frame, SRC_INTERVALS,
                                                      source_timescale=SRC_TS)
    assert refused["conforms"] is False, "a 1-frame render of the 30-frame interval was certified"
    assert refused["expected_frame_count"] == len(SRC_PTS)
    assert refused["frame_count_match"] is False


# ==============================================================================================
# E1 -- verifier_verdict_passed must be strict
# ==============================================================================================

@pytest.mark.parametrize("label,report", [
    ("verdict_truthy_not_pass_case", {"verification_verdict": "pass",
                                      "mandatory_checks_passed": True}),
    ("verdict_truthy_not_pass_spaced", {"verification_verdict": "PASS ",
                                        "mandatory_checks_passed": True}),
    ("verdict_true_bool", {"verification_verdict": True, "mandatory_checks_passed": True}),
    ("verdict_one", {"verification_verdict": 1, "mandatory_checks_passed": True}),
    ("mandatory_one", {"verification_verdict": "PASS", "mandatory_checks_passed": 1}),
    ("mandatory_zero", {"verification_verdict": "PASS", "mandatory_checks_passed": 0}),
    ("mandatory_yes", {"verification_verdict": "PASS", "mandatory_checks_passed": "yes"}),
    ("mandatory_true_string", {"verification_verdict": "PASS",
                               "mandatory_checks_passed": "True"}),
    ("mandatory_non_empty_list", {"verification_verdict": "PASS",
                                  "mandatory_checks_passed": [1]}),
    ("mandatory_non_empty_dict", {"verification_verdict": "PASS",
                                  "mandatory_checks_passed": {"passed": True}}),
    ("mandatory_absent", {"verification_verdict": "PASS"}),
    ("verdict_absent", {"mandatory_checks_passed": True}),
    ("missing_report_empty", {}),
    ("missing_report_none", None),
    ("report_is_list", []),
    ("report_is_string", "verification_verdict=PASS"),
    ("report_is_tuple", ()),
    ("verdict_fail", {"verification_verdict": "FAIL", "mandatory_checks_passed": True}),
    ("verdict_fail_with_mandatory_false", FAIL_REPORT),
])
def test_verifier_verdict_passed_is_strict(label, report):
    """E1: anything short of an explicit PASS + a literal True mandatory flag is non-passing."""
    assert fp.verifier_verdict_passed(report) is False, label
    assert fp.verifier_verdict_passed(PASS_REPORT) is True   # positive control


# ==============================================================================================
# E2 -- evaluate_exit_gate must be non-ok for every fail-open shape
# ==============================================================================================

REQUIRED = ("alpha", "beta", "verifier_verdict_pass")
ALL_TRUE = {"alpha": True, "beta": True, "verifier_verdict_pass": True}


def test_exit_gate_positive_control_is_ok_only_for_a_true_pass():
    """E2 positive control: an exactly-passing mapping and report is the ONLY ok shape."""
    ok, failed = fp.evaluate_exit_gate(dict(ALL_TRUE), REQUIRED, PASS_REPORT)
    assert ok is True
    assert failed == []
    # A single False fact is enough to fail, and the check is NAMED.
    ok, failed = fp.evaluate_exit_gate(dict(ALL_TRUE, beta=False), REQUIRED, PASS_REPORT)
    assert ok is False and failed == ["beta"]


def test_exit_gate_refuses_a_fail_verdict_even_when_every_named_check_is_true():
    """E2: the gate is conjunctive with the verifier verdict, not with the check names."""
    ok, failed = fp.evaluate_exit_gate(dict(ALL_TRUE), REQUIRED,
                                       {"verification_verdict": "FAIL",
                                        "mandatory_checks_passed": True})
    assert ok is False
    assert "verifier_verdict_pass" in failed


def test_exit_gate_refuses_mandatory_checks_passed_false():
    """E2: an explicit False mandatory flag fails even under a PASS verdict."""
    ok, failed = fp.evaluate_exit_gate(dict(ALL_TRUE), REQUIRED,
                                       {"verification_verdict": "PASS",
                                        "mandatory_checks_passed": False})
    assert ok is False
    assert failed == ["verifier_verdict_pass"]
    # Positive control: flipping ONLY the mandatory flag to True makes the same call ok.
    assert fp.evaluate_exit_gate(dict(ALL_TRUE), REQUIRED, PASS_REPORT)[0] is True


@pytest.mark.parametrize("absent", ["alpha", "beta", "verifier_verdict_pass"])
def test_exit_gate_treats_an_absent_required_check_as_failed(absent):
    """E2: a missing key must be treated as failed -- never silently skipped."""
    checks = {k: v for k, v in ALL_TRUE.items() if k != absent}
    ok, failed = fp.evaluate_exit_gate(checks, REQUIRED, PASS_REPORT)
    assert ok is False
    assert absent in failed


@pytest.mark.parametrize("value", [1, "yes", "PASS", [1], {"ok": True}, None])
def test_exit_gate_refuses_a_truthy_but_not_True_required_check(value):
    """E2: required checks are identity-compared to ``True``."""
    ok, failed = fp.evaluate_exit_gate(dict(ALL_TRUE, alpha=value), REQUIRED, PASS_REPORT)
    assert ok is False
    assert failed == ["alpha"]


def test_exit_gate_with_an_empty_required_tuple_does_not_silently_pass_a_failing_verdict():
    """E2: an EMPTY requirement must not launder a failing verdict.

    Documented ruling (F2): with no named requirements the gate's remaining content is the
    verifier verdict, so an empty ``required`` is ok ONLY when the verdict genuinely passes.
    Both directions are asserted.
    """
    ok, failed = fp.evaluate_exit_gate({}, (), {"verification_verdict": "FAIL",
                                               "mandatory_checks_passed": True})
    assert ok is False
    assert failed == ["verifier_verdict_pass"]
    assert fp.evaluate_exit_gate({}, (), PASS_REPORT) == (True, [])
    # An empty required tuple must also not become a hole for an absent/None check mapping.
    assert fp.evaluate_exit_gate(None, (), {"verification_verdict": "FAIL",
                                           "mandatory_checks_passed": True})[0] is False


# ==============================================================================================
# E3 -- main()'s exit code must follow the GATE, not the summary's own claim
# ==============================================================================================

def _summary(checks, required, verifier, all_checks_passed):
    """A minimal crafted chain summary holding exactly the fields ``main()`` consumes."""
    return {"scenario": "F1", "attempt_id": "f2-crafted", "source_kind": "real",
            "refined_interval": {"ticks": [1024, 16384], "duration_seconds": 1.0},
            "mapping": {"exactness": "exact"},
            "verifier": {"agreement": "AGREE",
                         "verdict": verifier.get("verification_verdict"),
                         "mandatory_checks_passed": verifier.get("mandatory_checks_passed")},
            "technical_qc": {"status": "PASS"},
            "receipt": {"m3_would_be_claimable": True, "m3_blocked_by": []},
            "checks": checks, "required_checks": list(required),
            "all_checks_passed": all_checks_passed}


@pytest.mark.parametrize("label,checks,required,verifier,claimed", [
    ("fail_verdict_claims_all_checks_passed", ALL_TRUE, REQUIRED,
     {"verification_verdict": "FAIL", "mandatory_checks_passed": True}, True),
    ("mandatory_false_claims_all_checks_passed", ALL_TRUE, REQUIRED,
     {"verification_verdict": "PASS", "mandatory_checks_passed": False}, True),
    ("missing_verifier_keys_claims_all_checks_passed", ALL_TRUE, REQUIRED, {}, True),
    ("required_check_absent_claims_all_checks_passed", {"alpha": True}, REQUIRED, PASS_REPORT, True),
    ("pass_verdict_claims_all_checks_passed_false",
     dict(ALL_TRUE, beta=False), REQUIRED, PASS_REPORT, False),
    ("missing_keys_and_false_claim", {"alpha": True}, ("alpha", "beta"), PASS_REPORT, True),
])
def test_main_exit_code_follows_the_gate_not_the_summary_field(
        label, checks, required, verifier, claimed, tmp_path, monkeypatch, capsys):
    """E3: ``main()`` must recompute the gate; a summary claim can never decide the exit status."""
    summary = _summary(checks, required, verifier, claimed)
    expected_ok, expected_failed = fp.evaluate_exit_gate(checks, tuple(required), verifier)
    assert expected_ok is (expected_failed == [])

    monkeypatch.setattr(fp, "run_chain", lambda **kwargs: summary)
    status = fp.main(["--out-dir", str(tmp_path / "out")])
    assert status == (0 if expected_ok else 1), label
    printed = json.loads(capsys.readouterr().out)
    assert printed["all_checks_passed"] is expected_ok
    assert printed["failed_checks"] == expected_failed
    # The crafted summary's own field really did contradict the gate in the fail cases.
    if not expected_ok:
        assert summary["all_checks_passed"] is True or printed["failed_checks"]
    # POSITIVE CONTROL: the genuine pass summary exits 0 with an empty failed list.
    monkeypatch.setattr(fp, "run_chain",
                        lambda **kwargs: _summary(dict(ALL_TRUE), REQUIRED, PASS_REPORT, True))
    assert fp.main(["--out-dir", str(tmp_path / "out2")]) == 0
    assert json.loads(capsys.readouterr().out)["failed_checks"] == []


def test_build_technical_qc_report_fails_a_verifier_verdict_that_negates_a_pass_label():
    """E4: the consumer-facing technical-QC text cannot report PASS under a failing verdict.

    The checks are DERIVED from the chain's computed facts including the verifier verdict, so a
    caller supplying every other fact as True still gets a non-PASS ``verifier_verdict`` check and
    a non-PASS record label.  ``status`` itself needs a real verifier attestation and a real
    refinement record, so the record-level positive control lives in the end-to-end test below.
    """
    report = fp.build_technical_qc_report(
        report_id="qc-f2", artifact_id="render-f2", verifier_report=FAIL_REPORT,
        render_attribution_verified=True, source_native_temporal_measurement=True,
        refinement={"refinement_id": "ref-f2"}, source_content_digest="0" * 64)
    record = report.to_record()
    checks = {c["check"]: c["result"] for c in record["checks"]}
    assert checks["verifier_verdict"] != "PASS"
    assert record["edit_qc_status"] != "PASS", "a FAIL verdict must not produce a PASS QC record"
    assert all(c["evidence_class"] == "MEASURED" for c in record["checks"])

    # POSITIVE CONTROL: the same call with a genuine PASS verdict DOES derive a PASS check, so the
    # negative assertion above is not an artifact of a QC label that can never be PASS.
    passed = fp.build_technical_qc_report(
        report_id="qc-f2", artifact_id="render-f2", verifier_report=PASS_REPORT,
        render_attribution_verified=True, source_native_temporal_measurement=True,
        refinement={"refinement_id": "ref-f2"}, source_content_digest="0" * 64)
    passed_checks = {c["check"]: c["result"] for c in passed.to_record()["checks"]}
    assert passed_checks["verifier_verdict"] == "PASS"
    assert all(r == "PASS" for r in passed_checks.values())


# ==============================================================================================
# E4 -- build_technical_qc_checks derives every result from a computed fact
# ==============================================================================================

def test_technical_qc_checks_are_derived_measured_and_include_the_verifier_verdict():
    """E4: no literal PASS survives the fact it reports; every check is MEASURED."""
    names = [c["check"] for c in fp.build_technical_qc_checks({})]
    assert "verifier_verdict" in names, "the check set must name the verifier verdict"

    all_true = {key: True for _, key in fp.TECHNICAL_QC_CHECKS}
    results = fp.build_technical_qc_checks(all_true)
    assert {c["result"] for c in results} == {"PASS"}
    assert all(c["evidence_class"] == "MEASURED" for c in results)

    for _, key in fp.TECHNICAL_QC_CHECKS:
        facts = dict(all_true)
        facts[key] = False
        results = fp.build_technical_qc_checks(facts)
        by_name = {c["check"]: c["result"] for c in results}
        name = dict((k, n) for n, k in fp.TECHNICAL_QC_CHECKS)[key]
        assert by_name[name] != "PASS", f"a False fact {key} still reported PASS"
        assert all(c["evidence_class"] == "MEASURED" for c in results)

    for truthy in (1, "yes", "PASS", [1], {"ok": True}):
        results = fp.build_technical_qc_checks({**all_true, "verifier_verdict_pass": truthy})
        by_name = {c["check"]: c["result"] for c in results}
        assert by_name["verifier_verdict"] != "PASS", truthy


# ==============================================================================================
# E5 -- end to end: the real chain, a fresh out_dir, and a monkeypatched failing verifier
# ==============================================================================================

def _failing_verifier(monkeypatch):
    """Force the independent verifier to report a genuine FAIL while keeping its real report shape."""
    from gate3 import verify as verify_module
    real_run_verification = verify_module.run_verification

    def failing_verification(**kwargs):
        report = dict(real_run_verification(**kwargs))
        report["verification_verdict"] = "FAIL"
        report["mandatory_checks_passed"] = False
        report["checks"] = [dict(c) for c in report.get("checks") or ()]
        return report

    monkeypatch.setattr(verify_module, "run_verification", failing_verification)
    return real_run_verification


@REQUIRES_MEDIA
def test_real_chain_passes_and_a_failing_verifier_flips_gate_and_exit_code(tmp_path, monkeypatch):
    """E5: the genuine chain is the positive control; a failing verifier must flip BOTH.

    The verifier patch is asserted to have taken effect on the summary before the gate assertion,
    so this cannot rot into a vacuous pass.
    """
    good_dir = tmp_path / "good"
    good = fp.run_chain(out_dir=str(good_dir), scenario="F1", source_kind="real",
                        attempt_id="f2-positive")
    assert good["all_checks_passed"] is True, good["failed_required_checks"]
    assert good["verifier"]["verdict"] == "PASS"
    assert good["verifier"]["mandatory_checks_passed"] is True
    assert good["technical_qc"]["status"] == "PASS"
    assert good["rendered_media_interval_conformance"]["conforms"] is True
    assert (good_dir / "chain-summary.json").is_file()
    # The RECORD-level technical-QC label (not only the summary view) is derived, so this is also
    # the record-level positive control for the E4 derivation: with a real attestation and a real
    # refinement record the same code path reaches PASS, so a FAIL verdict cannot hide behind it.
    good_record = json.loads((good_dir / "chain-evidence.json").read_text())["technical_qc"]
    assert good_record["edit_qc_status"] == "PASS"
    good_checks = {c["check"]: c["result"] for c in good_record["checks"]}
    assert good_checks["verifier_verdict"] == "PASS"
    assert all(c["evidence_class"] == "MEASURED" for c in good_record["checks"])
    assert fp.main(["--scenario", "F1", "--source-kind", "real",
                    "--out-dir", str(tmp_path / "good-cli"), "--attempt-id", "f2-positive-cli"]) == 0

    _failing_verifier(monkeypatch)
    bad_dir = tmp_path / "bad"
    bad = fp.run_chain(out_dir=str(bad_dir), scenario="F1", source_kind="real",
                       attempt_id="f2-negative")
    assert bad["verifier"]["verdict"] == "FAIL", "the monkeypatched verifier did not take effect"
    assert bad["all_checks_passed"] is False
    assert "verifier_verdict_pass" in bad["failed_required_checks"]
    assert bad["technical_qc"]["status"] != "PASS"
    bad_record = json.loads((bad_dir / "chain-evidence.json").read_text())["technical_qc"]
    assert bad_record["edit_qc_status"] != "PASS"
    assert {c["check"]: c["result"] for c in bad_record["checks"]}["verifier_verdict"] != "PASS"
    assert fp.main(["--scenario", "F1", "--source-kind", "real",
                    "--out-dir", str(tmp_path / "bad-cli"), "--attempt-id", "f2-negative-cli"]) == 1


@REQUIRES_MEDIA
def test_real_chain_from_a_non_repo_cwd_fails_closed_on_the_verifier_verdict(tmp_path, monkeypatch):
    """E5: the reproduced F-1 fail-open environment must now exit non-zero.

    Positive control: the identical call from the repository root exits 0.  The precondition (the
    verifier really does FAIL from this cwd) is asserted, so the test cannot pass vacuously if the
    verifier ever becomes cwd-independent.
    """
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    outside = fp.run_chain(out_dir=str(tmp_path / "outside"), scenario="F1", source_kind="real",
                           attempt_id="f2-outside")
    assert outside["verifier"]["verdict"] != "PASS", "precondition: the verifier must really FAIL"
    assert outside["all_checks_passed"] is False
    assert "verifier_verdict_pass" in outside["failed_required_checks"]

    status = fp.main(["--scenario", "F1", "--source-kind", "real",
                      "--out-dir", str(tmp_path / "outside-cli"), "--attempt-id", "f2-outside-cli"])
    assert status == 1

    script = (f"import sys; sys.path[:0] = {[str(fp.REPO / 'src'), str(fp.REPO / 'experiments'), str(fp.REPO)]!r};"
              "from gate3.functional_prototype import main;"
              f"sys.exit(main(['--scenario','F1','--source-kind','real','--out-dir',"
              f"{str(tmp_path / 'rootpos')!r},'--attempt-id','f2-rootpos']))")
    proc = subprocess.run([sys.executable, "-c", script], cwd=str(fp.REPO), text=True,
                          capture_output=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
