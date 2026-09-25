"""F3 falsification locks: preview RECEIPT lineage, VERIFIER source binding, QC authority.

Adversarial attack lane over the integrated non-production preview chain.  Every
test here LOCKS a guard that currently holds on the integrated head, or records a
finding in the lane handoff (``F3.json``) when no test could be locked green.

Scope under attack:

* RECEIPT (W9, ``vip_fvs.real_preview_receipt``): the persisted lineage identity
  block (``lifecycle.refinement_id`` / ``refinement_evidence_digest`` /
  ``plan_revision`` and ``preview.producer_attempt_id``) must be inside the
  record-digest preimage, must be re-checked against the plan artifacts, and must
  fail closed with DISTINCT named errors for absent, malformed and contradictory
  values.  ``production_eligible`` / ``export_eligible`` must stay hard False and
  the ``_FORBIDDEN`` vocabulary scan must not be bypassable by nesting.
* VERIFIER (W6b, ``vip_fvs.real_preview_verifier``): source-byte identity is
  MEASURED, never declared; an unmeasurable source never passes; the re-derived
  PTS interval and the independently probed source stream/timebase are the only
  authority for a PASS.
* QC (W6b, ``vip_fvs.real_preview_qc``): a caller-supplied stream count can only
  CONFIRM the verifier's own measurement.

Every fixture is locally generated synthetic bytes, an in-memory dataclass, or a
synthetic executable stand-in under ``tmp_path``.  No protected/archive media, no
provider/model call, no production render.  A generated-media PASS proves
technical behavior only and is never visual or audio editorial observation.

Each negative lock carries a guard-satisfying POSITIVE CONTROL in the same test
(the untouched case must still succeed) so the negative assertion cannot pass
vacuously.
"""
from __future__ import annotations

import hashlib
import importlib
import inspect
import json
import re
import subprocess
from dataclasses import replace
from dis import get_instructions
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs import real_preview_receipt as receipt_module
from vip_fvs.real_preview_qc import TechnicalQC
from vip_fvs.real_preview_receipt import (RealPreviewReceipt, load_real_preview_receipt,
                                          receipt_digest, save_real_preview_receipt)
from vip_fvs.real_preview_verifier import verify_preview

from tests.vip_fvs.adversarial.test_preview_qc_verifier_binding import (
    _PTS_TICKS,
    _SEALED_INTERVAL,
    _SEALED_STREAM,
    _SEALED_TIMEBASE,
    _SOURCE_BYTES,
    _evidence_with_identity,
    _evidence_without_identity,
    _sealed_case,
    _source_probe_runner,
    _source_probe_stdout,
)

# The W9 receipt-lineage fixture helpers live in the unit module that produced
# them.  They are imported rather than duplicated so this lane locks the SAME
# chain shape the builder actually persists (default pytest importmode=prepend
# plus PYTHONPATH=. makes ``tests.*`` importable).
_receipt_unit = importlib.import_module("tests.vip_fvs.unit.test_real_preview_receipt")
_sealed_lineage_receipt = _receipt_unit._sealed_lineage_receipt

# The four persisted lineage identity pointers under attack.
IDENTITY_POINTERS = (
    ("lifecycle", "refinement_id", "refinement-forged"),
    ("lifecycle", "refinement_evidence_digest", "b" * 64),
    ("lifecycle", "plan_revision", 7),
    ("preview", "producer_attempt_id", "attempt-forged:producer"),
)
# The three of those four that the persisted lineage re-check actually compares
# against the supplied plan artifacts (``preview.producer_attempt_id`` is bound
# by the digest only -- recorded as a finding, see F3-F02).
PLAN_CROSS_CHECKED_POINTERS = IDENTITY_POINTERS[:3]


def _recompute_preview_digest(record: dict) -> str:
    """Independently rebuild the ``preview_digest`` preimage from the record.

    This mirrors ``build_real_preview_receipt``'s formula exactly (canonical JSON:
    sorted keys, compact separators, UTF-8).  Reproducing the stored value from
    the persisted fields alone proves the preimage; mutating any identity field
    inside it then proves membership.
    """
    preimage = {
        "output_sha256": record["preview"]["output_sha256"],
        "output_bytes": record["preview"]["output_byte_count"],
        "plan_digest": record["lifecycle"]["plan_digest"],
        "refinement_id": record["lifecycle"]["refinement_id"],
        "refinement_evidence_digest": record["lifecycle"]["refinement_evidence_digest"],
        "plan_revision": record["lifecycle"]["plan_revision"],
        "producer_attempt_id": record["preview"]["producer_attempt_id"],
    }
    return hashlib.sha256(
        json.dumps(preimage, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                   allow_nan=False).encode("utf-8")).hexdigest()


def _pointer(pointer: tuple[str, str, object]) -> str:
    return f"{pointer[0]}.{pointer[1]}"


def _mutate(record: dict, pointer: tuple[str, str, object]) -> dict:
    container, field, replacement = pointer
    mutated = {**record, container: {**record[container], field: replacement}}
    assert mutated[container][field] == replacement, "mutation fixture must apply"
    return mutated


# ---------------------------------------------------------------------------
# V: verifier source-byte binding (W6b)
#
# ``_sealed_case`` returns (artifact, plan, auth, evidence_path) for a synthetic
# source whose bytes hash to ``auth.source_sha256``.  ``_verify_kwargs`` supplies
# the sealed authority so the sealed-authority branch (the CLI production path)
# is the one under attack.
# ---------------------------------------------------------------------------

def _verify_kwargs(plan, auth, evidence_path, **overrides):
    kwargs = {"plan_artifacts": plan, "authorization": auth,
              "source_evidence_path": evidence_path,
              "source_probe_runner": _source_probe_runner}
    kwargs.update(overrides)
    return kwargs


def _runner(stdout: bytes):
    """A synthetic subprocess runner returning ``stdout`` with returncode 0."""

    def run(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 0, stdout, b"")

    return run


def _source_stdout(stream: int, timebase: str) -> bytes:
    return json.dumps({"streams": [{"index": stream, "codec_type": "video",
                                   "time_base": timebase}]}).encode()


def _output_stdout(timebase: str, duration_ts: int) -> bytes:
    return json.dumps({"streams": [{"index": 0, "codec_type": "video",
                                    "time_base": timebase, "duration_ts": duration_ts}]}).encode()


def _sealed_source(artifact: Path) -> Path:
    return artifact.output_path.with_name("generated-source.mp4")


def _set_evidence(plan, evidence_path: Path, payload: dict) -> None:
    """Rewrite the pinned evidence artifact and re-pin its digest.

    A forged evidence file must carry a matching pinned digest, otherwise the
    refusal would come from the digest binding rather than the check under test.
    """
    raw = (json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n").encode()
    evidence_path.write_bytes(raw)
    refinement = plan.plan.pinned_refinements["ref-1"]
    refinement.pop("source_probe_artifact_ref", None)
    refinement.pop("source_probe_digest", None)
    refinement["evidence_digest"] = hashlib.sha256(raw).hexdigest()


def _sealed_verification(tmp_path: Path):
    """Return (PASS verification with a measured output probe, source path)."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    verification = verify_preview(
        artifact, source_path=source, attempt_id="attempt-1",
        probe_runner=_runner(_output_stdout("1/1000", _SEALED_INTERVAL[1] - _SEALED_INTERVAL[0])),
        **_verify_kwargs(plan, auth, evidence_path))
    return verification, source


def test_v0_positive_control_sealed_source_verifies_pass(tmp_path: Path):
    """POSITIVE CONTROL: the untouched sealed chain verifies PASS."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    verification = verify_preview(artifact, source_path=_sealed_source(artifact),
                                  attempt_id="attempt-1",
                                  **_verify_kwargs(plan, auth, evidence_path))
    assert verification.status == "PASS"
    assert verification.independent_of_producer is True
    assert verification.production_eligible is False and verification.export_eligible is False
    # With no output probe the verifier observed no output stream: that is a
    # NOT_OBSERVED condition, never a pass-shaped measurement.
    assert verification.measured_output_streams is None
    assert verification.expected_output_duration_ticks == _SEALED_INTERVAL[1] - _SEALED_INTERVAL[0]


def test_v1_source_symlink_to_different_bytes_is_refused(tmp_path: Path):
    """V1: the verifier measures the NAMED bytes, so a symlink to other bytes fails."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    other = tmp_path / "other-source-bytes.bin"
    other.write_bytes(b"synthetic-source-bytes-substituted")
    link = tmp_path / "generated-source-link.mp4"
    link.symlink_to(other)

    # POSITIVE CONTROL: the real source still verifies.
    assert verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                          **_verify_kwargs(plan, auth, evidence_path)).status == "PASS"
    with pytest.raises(ValueError, match="SOURCE_BYTES_IDENTITY_MISMATCH"):
        verify_preview(artifact, source_path=link, attempt_id="attempt-1",
                       **_verify_kwargs(plan, auth, evidence_path))


def test_v1_source_bytes_changing_between_record_and_verification_is_refused(tmp_path: Path):
    """V1 (TOCTOU): a source rewritten after the receipt was written is refused."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    # POSITIVE CONTROL recorded before the race.
    assert verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                          **_verify_kwargs(plan, auth, evidence_path)).status == "PASS"
    # The receipt/authorization pinned the ORIGINAL bytes; swap them out in place.
    source.write_bytes(b"tampered-after-authorization")
    with pytest.raises(ValueError, match="SOURCE_BYTES_IDENTITY_MISMATCH"):
        verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                       **_verify_kwargs(plan, auth, evidence_path))


def test_v2_source_and_producer_agreeing_on_tampered_bytes_is_still_refused(tmp_path: Path):
    """V2: the measured binding is bytes-vs-AUTHORIZATION, not bytes-vs-artifact.

    The producer artifact and its pinned evidence artifact are made fully
    self-consistent with a SOURCE whose bytes no longer match the authorization's
    pinned ``source_sha256``.  A verifier that compared the source against the
    producer's own declaration would pass here; the sealed authorization refuses.
    """
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    tampered = b"self-consistent-tampered-source"
    source.write_bytes(tampered)
    digest = hashlib.sha256(tampered).hexdigest()
    auth.source_sha256 = digest  # make the measured-vs-auth check pass deliberately
    consistent = replace(artifact, source_sha256_before=digest, source_sha256_after=digest,
                         source_byte_count_before=len(tampered), source_byte_count_after=len(tampered))
    # PROOF OF WHICH CHECK BITES: with the authorization re-pointed at the tampered
    # bytes the same setup PASSES, so the refusal below is not an incidental stop.
    _set_evidence(plan, evidence_path, {**_evidence_without_identity(), "source_bytes_sha256": digest})
    assert verify_preview(consistent, source_path=source, attempt_id="attempt-1",
                          **_verify_kwargs(plan, auth, evidence_path)).status == "PASS"

    # ATTACK: restore the authorization's pinned identity while the artifact and
    # the evidence both still declare the tampered bytes.
    auth.source_sha256 = hashlib.sha256(_SOURCE_BYTES).hexdigest()
    with pytest.raises(ValueError, match="SOURCE_BYTES_IDENTITY_MISMATCH"):
        verify_preview(consistent, source_path=source, attempt_id="attempt-1",
                       **_verify_kwargs(plan, auth, evidence_path))


def test_v2_absent_source_is_not_measurable_not_a_pass(tmp_path: Path):
    """V2: an unreadable/absent named source is a named refusal, never a PASS."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    # POSITIVE CONTROL: the measurable source passes.
    assert verify_preview(artifact, source_path=_sealed_source(artifact), attempt_id="attempt-1",
                          **_verify_kwargs(plan, auth, evidence_path)).status == "PASS"
    with pytest.raises(ValueError, match="SOURCE_BYTES_IDENTITY_NOT_MEASURABLE"):
        verify_preview(artifact, source_path=tmp_path / "absent-source.mp4",
                       attempt_id="attempt-1", **_verify_kwargs(plan, auth, evidence_path))


def test_v3_evidence_declared_source_digest_contradiction_is_refused(tmp_path: Path):
    """V3a: a declared ``source_bytes_sha256`` that disagrees is refused."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    # POSITIVE CONTROL: the variant that AGREES with the measured bytes is refused
    # nowhere -- it is a redundant confirmation.
    _set_evidence(plan, evidence_path, _evidence_with_identity(hashlib.sha256(_SOURCE_BYTES).hexdigest()))
    assert verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                          **_verify_kwargs(plan, auth, evidence_path)).status == "PASS"
    _set_evidence(plan, evidence_path, _evidence_with_identity("0" * 64))
    with pytest.raises(ValueError, match="SOURCE_DIGEST_MISMATCH"):
        verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                       **_verify_kwargs(plan, auth, evidence_path))


def test_v3_evidence_omitting_source_digest_still_verifies(tmp_path: Path):
    """V3b: the production shape (evidence omits the digest) still verifies."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    _set_evidence(plan, evidence_path, _evidence_without_identity())
    assert "source_bytes_sha256" not in json.loads(evidence_path.read_text())
    verification = verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                                  **_verify_kwargs(plan, auth, evidence_path))
    assert verification.status == "PASS"
    # ... and the binding was NOT skipped: the tampered source is still refused.
    source.write_bytes(b"tampered-source")
    with pytest.raises(ValueError, match="SOURCE_BYTES_IDENTITY_MISMATCH"):
        verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                       **_verify_kwargs(plan, auth, evidence_path))


def test_v3_evidence_omitting_stream_index_is_refused_by_pts_binding(tmp_path: Path):
    """V3c: dropping ``stream_index`` does not silently skip the stream binding."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    _set_evidence(plan, evidence_path, {"pts_ticks": list(_PTS_TICKS)})
    with pytest.raises(ValueError, match="SOURCE_PTS_EVIDENCE_INVALID"):
        verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                       **_verify_kwargs(plan, auth, evidence_path))
    # POSITIVE CONTROL: the canonical evidence carrying the stream index passes.
    _set_evidence(plan, evidence_path, _evidence_without_identity())
    assert verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                          **_verify_kwargs(plan, auth, evidence_path)).status == "PASS"


def test_v3_evidence_omitting_media_timescale_skips_that_cross_check(tmp_path: Path):
    """V3c (FINDING F3-F05): an omitted ``media_timescale`` is not re-required."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    payload = {key: value for key, value in _evidence_without_identity().items()
               if key != "media_timescale"}
    _set_evidence(plan, evidence_path, payload)
    assert "media_timescale" not in json.loads(evidence_path.read_text())
    # Locked as observed behaviour: the omission is tolerated.  The timebase is
    # still bound independently by the sealed refinement and the source probe.
    assert verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                          **_verify_kwargs(plan, auth, evidence_path)).status == "PASS"
    # POSITIVE CONTROL for the sibling check: a PRESENT but wrong timescale is refused.
    _set_evidence(plan, evidence_path, {**_evidence_without_identity(), "media_timescale": 90000})
    with pytest.raises(ValueError, match="TIMEBASE_MISMATCH"):
        verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                       **_verify_kwargs(plan, auth, evidence_path))


def test_v4_strict_artifact_digests_is_present_dead_and_non_relaxing(tmp_path: Path):
    """V4: the compatibility switch stays in the signature and changes nothing."""
    parameter = inspect.signature(verify_preview).parameters.get("strict_artifact_digests")
    assert parameter is not None, "read-only CLI caller passes strict_artifact_digests=True"
    assert parameter.default is True
    assert parameter.kind is inspect.Parameter.KEYWORD_ONLY

    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    # POSITIVE CONTROL: both values still ACCEPT the valid sealed chain.
    for value in (True, False):
        verification = verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                                      strict_artifact_digests=value,
                                      **_verify_kwargs(plan, auth, evidence_path))
        assert verification.status == "PASS"
    # ... and both values still REFUSE the identical broken chain, with the same
    # reason code: no value of the switch can relax a check.
    observed = []
    for value in (True, False):
        with pytest.raises(ValueError) as excinfo:
            verify_preview(artifact, source_path=tmp_path / "absent-source.mp4",
                           attempt_id="attempt-1", strict_artifact_digests=value,
                           **_verify_kwargs(plan, auth, evidence_path))
        observed.append(str(excinfo.value))
    assert observed[0] == observed[1]
    assert "SOURCE_BYTES_IDENTITY_NOT_MEASURABLE" in observed[0]

    # FINDING F3-F06 (recorded, not fixed here): the switch is read nowhere in
    # the executable body, so it is semantically dead.  Proved from the compiled
    # bytecode: an unread parameter is never loaded.
    loaded = [instruction.argval for instruction in get_instructions(verify_preview)
              if instruction.opname in {"LOAD_FAST", "LOAD_DEREF", "LOAD_NAME", "LOAD_GLOBAL"}]
    assert "strict_artifact_digests" not in loaded


def _evidence_class_values(value: object) -> list[str]:
    """Collect every ``evidence_class`` VALUE anywhere in a nested record."""
    if isinstance(value, dict):
        found = [v for k, v in value.items() if k == "evidence_class" and isinstance(v, str)]
        for item in value.values():
            found.extend(_evidence_class_values(item))
        return found
    if isinstance(value, list):
        found = []
        for item in value:
            found.extend(_evidence_class_values(item))
        return found
    return []


def test_v5_evidence_class_discipline_on_the_real_record(tmp_path: Path):
    """V5: no observed class is introduced and NOT_OBSERVED is never a class."""
    verification, _ = _sealed_verification(tmp_path)
    record = verification.to_record()
    assert record["status"] == "PASS"
    assert _evidence_class_values(record) == []

    qc_record = TechnicalQC.evaluate(verification).to_record()
    assert qc_record["status"] == "PASS"
    assert _evidence_class_values(qc_record) == []
    # NOT_OBSERVED appears as an availability LIST (those four inspections were
    # not performed), never as an evidence CLASS value; the unperformed
    # inspections are named descriptively rather than claiming the class.
    assert qc_record["NOT_OBSERVED"]
    assert all(isinstance(item, str) and item for item in qc_record["NOT_OBSERVED"])
    assert not {"VISUALLY_OBSERVED", "AUDIO_OBSERVED"}.intersection(qc_record["NOT_OBSERVED"])

    # Neither module can emit an evidence CLASS other than MEASURED.
    for module in (receipt_module, importlib.import_module("vip_fvs.real_preview_qc"),
                   importlib.import_module("vip_fvs.real_preview_verifier")):
        source = Path(inspect.getsourcefile(module)).read_text()
        for assignment in re.findall(r'evidence_class"?\s*[:=]\s*"?([A-Z_]+)', source):
            assert assignment == "MEASURED", f"{module.__name__} introduces class {assignment}"
    receipt, root, _, _ = _sealed_lineage_receipt(tmp_path)
    assert receipt["verifier"]["evidence_class"] == "MEASURED"
    assert receipt["technical_qc"]["evidence_class"] == "MEASURED"
    assert _evidence_class_values(receipt) == ["MEASURED", "MEASURED"]


def test_v5_forged_record_cannot_upgrade_an_evidence_class(tmp_path: Path):
    """V5: a hand-forged observed class in an attestation is refused."""
    record, root, _, _ = _sealed_lineage_receipt(tmp_path)
    # POSITIVE CONTROL: the untouched MEASURED record is accepted.
    assert RealPreviewReceipt.create(record, authorized_output_root=root).record["verifier"]["evidence_class"] == "MEASURED"
    for pointer in ("verifier", "technical_qc"):
        for forged_class in ("VISUALLY_OBSERVED", "AUDIO_OBSERVED", "NOT_OBSERVED"):
            mutated = {**record, pointer: {**record[pointer], "evidence_class": forged_class}}
            with pytest.raises(ValueError, match="must be MEASURED evidence"):
                RealPreviewReceipt.create(mutated, authorized_output_root=root)


def test_v6_non_adjacent_interval_end_is_refused(tmp_path: Path):
    """V6: a PTS interval whose end is not the next measured tick is refused."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    refinement = plan.plan.pinned_refinements["ref-1"]
    # POSITIVE CONTROL: a genuine adjacent interval (137 -> 191) verifies.
    refinement["source_pts_interval"].update(start=137, end=191)
    plan.mapping.source_start_pts, plan.mapping.source_end_pts = 137, 191
    adjacent = replace(artifact, source_start_pts=137, source_end_pts=191)
    assert verify_preview(adjacent, source_path=source, attempt_id="attempt-1",
                          **_verify_kwargs(plan, auth, evidence_path)).status == "PASS"
    # ATTACK: the sealed interval spans 100 -> 191, skipping the measured 137, so
    # the end is not the FIRST strictly greater measured tick after the start.
    refinement["source_pts_interval"].update(start=100, end=191)
    plan.mapping.source_start_pts, plan.mapping.source_end_pts = 100, 191
    skipped = replace(artifact, source_start_pts=100, source_end_pts=191)
    with pytest.raises(ValueError, match="PTS_NOT_MEASURED"):
        verify_preview(skipped, source_path=source, attempt_id="attempt-1",
                       **_verify_kwargs(plan, auth, evidence_path))


def test_v6_interval_start_that_is_not_a_measured_tick_is_refused(tmp_path: Path):
    """V6: an interval start that was never observed is refused."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    refinement = plan.plan.pinned_refinements["ref-1"]
    # POSITIVE CONTROL: start 100 is a measured presentation tick.
    assert verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                          **_verify_kwargs(plan, auth, evidence_path)).status == "PASS"
    refinement["source_pts_interval"].update(start=105, end=137)
    plan.mapping.source_start_pts, plan.mapping.source_end_pts = 105, 137
    with pytest.raises(ValueError, match="PTS_NOT_MEASURED"):
        verify_preview(replace(artifact, source_start_pts=105), source_path=source,
                       attempt_id="attempt-1", **_verify_kwargs(plan, auth, evidence_path))


def test_v6_terminal_interval_without_a_following_tick_is_refused(tmp_path: Path):
    """V6: a terminal interval is not accepted as a measured presentation span."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    refinement = plan.plan.pinned_refinements["ref-1"]
    # POSITIVE CONTROL: 137 is measured and 191 is the next measured tick.
    assert verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                          **_verify_kwargs(plan, auth, evidence_path)).status == "PASS"
    # ATTACK: start at the LAST measured tick (191) with no strictly greater tick.
    refinement["source_pts_interval"].update(start=191, end=250)
    plan.mapping.source_start_pts, plan.mapping.source_end_pts = 191, 250
    with pytest.raises(ValueError, match="STREAM_TAIL_NOT_SUPPORTED"):
        verify_preview(replace(artifact, source_start_pts=191, source_end_pts=250),
                       source_path=source, attempt_id="attempt-1",
                       **_verify_kwargs(plan, auth, evidence_path))


def test_v6_independently_probed_source_stream_must_match(tmp_path: Path):
    """V6: the source probe's measured stream is the authority, not the artifact."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    # POSITIVE CONTROL: the probe reports the sealed stream.
    assert verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                          **_verify_kwargs(plan, auth, evidence_path)).status == "PASS"
    # ATTACK: the probe reports no stream matching the sealed refinement.  The
    # refusal is the named ambiguity code, not a pass and not a generic error.
    with pytest.raises(ValueError, match="SOURCE_STREAM_AMBIGUOUS"):
        verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                       **_verify_kwargs(plan, auth, evidence_path,
                                        source_probe_runner=_runner(_source_stdout(0, "1/1000"))))
    # ATTACK 2: the probe DOES report the sealed stream index but from a different
    # stream set, so the mismatch surfaces as a stream mismatch.  The output probe
    # (argv carries the preview path) must still succeed so this isn't a false stop.
    def argv_runner(argv, **kwargs):
        joined = " ".join(str(part) for part in argv)
        if "generated-preview.mp4" in joined:
            stdout = _output_stdout(f"{_SEALED_TIMEBASE[0]}/{_SEALED_TIMEBASE[1]}",
                                   _SEALED_INTERVAL[1] - _SEALED_INTERVAL[0])
        else:
            stdout = _source_stdout(_SEALED_STREAM, "1/90000")
        return subprocess.CompletedProcess(argv, 0, stdout, b"")

    with pytest.raises(ValueError, match="TIMEBASE_MISMATCH"):
        verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                       **_verify_kwargs(plan, auth, evidence_path, source_probe_runner=argv_runner))
    assert argv_runner(["ffprobe", str(artifact.output_path)]).returncode == 0  # control runner is live


def test_v6_independently_probed_source_timebase_must_match(tmp_path: Path):
    """V6: the source probe's measured timebase is the authority."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    assert verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                          **_verify_kwargs(plan, auth, evidence_path)).status == "PASS"
    with pytest.raises(ValueError, match="TIMEBASE_MISMATCH"):
        verify_preview(artifact, source_path=source, attempt_id="attempt-1",
                       **_verify_kwargs(plan, auth, evidence_path,
                                        source_probe_runner=_runner(_source_stdout(_SEALED_STREAM, "1/90000"))))


def test_v6_producer_claimed_stream_contradicting_the_probe_is_refused(tmp_path: Path):
    """V6: a producer-claimed stream that disagrees with the probe is refused."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    # POSITIVE CONTROL: the producer claim agrees with the probe.
    agreeing = replace(artifact, selected_stream_index=_SEALED_STREAM)
    assert verify_preview(agreeing, source_path=source, attempt_id="attempt-1",
                          **_verify_kwargs(plan, auth, evidence_path)).status == "PASS"
    with pytest.raises(ValueError, match="PRODUCER_STREAM_MISMATCH"):
        verify_preview(replace(artifact, selected_stream_index=1), source_path=source,
                       attempt_id="attempt-1", **_verify_kwargs(plan, auth, evidence_path))


# ---------------------------------------------------------------------------
# Q: technical QC authority (W6b)
# ---------------------------------------------------------------------------

def test_q1_caller_measurement_can_only_confirm_the_verifier_observation(tmp_path: Path):
    """Q1: disagreement BLOCKs, agreement is a no-op, and the verifier is authority."""
    observed, _ = _sealed_verification(tmp_path)
    assert observed.measured_output_streams == 1
    # The verifier observed NOTHING (no output probe ran): a NOT_OBSERVED state.
    observation_absent = replace(observed, measured_output_streams=None,
                                 measured_output_timebase=None,
                                 measured_output_duration_ticks=None)
    # POSITIVE CONTROL: agreement -> unchanged PASS with no reason codes.
    agreeing = TechnicalQC.evaluate(observed, measured_output_streams=1)
    assert agreeing.status == "PASS" and agreeing.reason_codes == ()
    assert TechnicalQC.evaluate(observed, measured_output_streams=None).status == "PASS"

    contradictory = TechnicalQC.evaluate(observed, measured_output_streams=2)
    assert contradictory.status == "BLOCKED"
    assert "OUTPUT_STREAM_MEASUREMENT_CONTRADICTION" in contradictory.reason_codes

    # A value supplied when the verifier observed NONE is blocked twice over and
    # can never manufacture the measurement.
    supplied = TechnicalQC.evaluate(observation_absent, measured_output_streams=1)
    assert supplied.status == "BLOCKED"
    assert "OUTPUT_STREAM_NOT_OBSERVED" in supplied.reason_codes
    assert "OUTPUT_STREAM_MEASUREMENT_CONTRADICTION" in supplied.reason_codes


def test_q1_caller_measurement_never_overrides_a_real_verifier_measurement(tmp_path: Path):
    """Q1: QC consumes the verifier's own measured count through the real seam."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path)
    source = _sealed_source(artifact)
    expected = _SEALED_INTERVAL[1] - _SEALED_INTERVAL[0]
    measured = verify_preview(
        artifact, source_path=source, attempt_id="attempt-1",
        probe_runner=_runner(_output_stdout(f"{_SEALED_TIMEBASE[0]}/{_SEALED_TIMEBASE[1]}", expected)),
        **_verify_kwargs(plan, auth, evidence_path))
    assert measured.measured_output_streams == 1
    assert TechnicalQC.evaluate(measured).status == "PASS"
    blocked = TechnicalQC.evaluate(measured, measured_output_streams=3)
    assert blocked.status == "BLOCKED"
    assert "OUTPUT_STREAM_MEASUREMENT_CONTRADICTION" in blocked.reason_codes


@pytest.mark.parametrize("mutation, reason", [
    ({"status": "FAILED"}, "VERIFIER_NOT_PASS"),
    ({"independent_of_producer": False}, "VERIFIER_NOT_INDEPENDENT"),
    ({"production_eligible": True}, "INVALID_SCOPE"),
    ({"export_eligible": True}, "INVALID_SCOPE"),
    ({"measured_output_timebase": None}, "OUTPUT_TIMING_NOT_OBSERVED"),
    ({"measured_output_duration_ticks": None}, "OUTPUT_TIMING_NOT_OBSERVED"),
    ({"measured_output_duration_ticks": 99}, "OUTPUT_TIMING_CONTRADICTION"),
])
def test_q2_each_verifier_defect_blocks_with_a_distinct_reason(tmp_path: Path, mutation, reason):
    """Q2: every non-PASS/authority/timing defect BLOCKs with its own code."""
    verification, _ = _sealed_verification(tmp_path)
    assert TechnicalQC.evaluate(verification).status == "PASS"  # positive control
    report = TechnicalQC.evaluate(replace(verification, **mutation))
    assert report.status == "BLOCKED"
    assert reason in report.reason_codes
    assert report.production_eligible is False and report.export_eligible is False


# ---------------------------------------------------------------------------
# P: receipt lineage identity (W9)
# ---------------------------------------------------------------------------

def test_p1_lineage_identity_forgery_changes_the_record_digest(tmp_path: Path):
    """P1: mutating EACH persisted lineage identity changes the sealed digest."""
    record, root, _, _ = _sealed_lineage_receipt(tmp_path)
    baseline = RealPreviewReceipt.create(record, authorized_output_root=root).record_digest
    for pointer in IDENTITY_POINTERS:
        mutated = _mutate(record, pointer)
        changed = RealPreviewReceipt.create(mutated, authorized_output_root=root).record_digest
        assert changed != baseline, f"{_pointer(pointer)} is outside the record-digest preimage"


def test_p1_persisted_lineage_cannot_be_forged_past_the_plan_cross_check(tmp_path: Path):
    """P1: a forged lineage identity is refused when the plan is supplied."""
    record, root, _, chain = _sealed_lineage_receipt(tmp_path)
    # POSITIVE CONTROL: the untouched record against the SAME plan artifacts.
    assert RealPreviewReceipt.create(record, authorized_output_root=root,
                                     plan_artifacts=chain["artifacts"]).record["status"] == "SUCCEEDED"
    for pointer in PLAN_CROSS_CHECKED_POINTERS:
        with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_MISMATCH"):
            RealPreviewReceipt.create(_mutate(record, pointer), authorized_output_root=root,
                                      plan_artifacts=chain["artifacts"])


def test_p1_forged_refinement_id_is_refused_on_load(tmp_path: Path):
    """P1: the load seam re-applies the lineage cross-check."""
    record, root, _, chain = _sealed_lineage_receipt(tmp_path)
    receipt = RealPreviewReceipt.create(record, authorized_output_root=root,
                                        plan_artifacts=chain["artifacts"])
    path = save_real_preview_receipt(receipt, tmp_path / "receipt.json", authorized_output_root=root)
    assert load_real_preview_receipt(path, authorized_output_root=root,
                                     plan_artifacts=chain["artifacts"]).record_digest == receipt.record_digest
    for pointer in PLAN_CROSS_CHECKED_POINTERS:
        forged = _mutate(record, pointer)
        forged["record_digest"] = RealPreviewReceipt.create(forged, authorized_output_root=root).record_digest
        path.write_text(json.dumps(forged, ensure_ascii=False, sort_keys=True,
                                   separators=(",", ":")) + "\n")
        with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_MISMATCH"):
            load_real_preview_receipt(path, authorized_output_root=root,
                                      plan_artifacts=chain["artifacts"])
    # POSITIVE CONTROL: the genuine sealed file still loads afterwards.
    path.write_text(json.dumps(receipt.to_record(), ensure_ascii=False, sort_keys=True,
                               separators=(",", ":")) + "\n")
    assert load_real_preview_receipt(path, authorized_output_root=root).record_digest == receipt.record_digest


def test_p2_each_identity_field_is_inside_the_preview_digest_preimage(tmp_path: Path):
    """P2: the preview digest preimage is reconstructible from persisted fields."""
    record, _, _, _ = _sealed_lineage_receipt(tmp_path)
    recomputed = _recompute_preview_digest(record)
    assert recomputed == record["preview"]["preview_digest"], (
        "preview_digest must be the canonical digest of the persisted lineage preimage")
    # Membership: flipping any of the four fields inside the preimage changes it.
    for container, field, replacement in IDENTITY_POINTERS:
        mutated = {**record, container: {**record[container], field: replacement}}
        assert _recompute_preview_digest(mutated) != recomputed, (
            f"{container}.{field} is outside the preview_digest preimage")


@pytest.mark.parametrize("container, field, replacement", IDENTITY_POINTERS)
def test_p2_identity_pointer_is_named_and_mutable(tmp_path: Path, container, field, replacement):
    """P2: each attack pointer actually applies to a builder-produced record."""
    record, root, _, _ = _sealed_lineage_receipt(tmp_path)
    mutated = _mutate(record, (container, field, replacement))
    assert mutated[container][field] == replacement
    assert receipt_digest({**record, "record_digest": "0" * 64}) != receipt_digest(
        {**mutated, "record_digest": "0" * 64})
    RealPreviewReceipt.create(mutated, authorized_output_root=root)  # shape-only acceptance


@pytest.mark.parametrize("pointer, expected_error", [
    (("lifecycle", "refinement_id", None), "PREVIEW_LINEAGE_IDENTITY_REQUIRED:refinement_id"),
    (("lifecycle", "refinement_evidence_digest", None), "PREVIEW_LINEAGE_IDENTITY_REQUIRED:refinement_evidence_digest"),
    (("preview", "producer_attempt_id", None), "PREVIEW_LINEAGE_IDENTITY_REQUIRED:producer_attempt_id"),
    (("lifecycle", "refinement_id", ""), "PREVIEW_LINEAGE_IDENTITY_MALFORMED:refinement_id"),
    (("lifecycle", "refinement_id", 17), "PREVIEW_LINEAGE_IDENTITY_MALFORMED:refinement_id"),
    (("lifecycle", "refinement_evidence_digest", ""), "PREVIEW_LINEAGE_IDENTITY_MALFORMED:refinement_evidence_digest"),
    (("lifecycle", "refinement_evidence_digest", "not-a-64-hex-digest"), "PREVIEW_LINEAGE_IDENTITY_MALFORMED:refinement_evidence_digest"),
    (("lifecycle", "refinement_evidence_digest", "z" * 64), "PREVIEW_LINEAGE_IDENTITY_MALFORMED:refinement_evidence_digest"),
    (("preview", "producer_attempt_id", ""), "PREVIEW_LINEAGE_IDENTITY_MALFORMED:producer_attempt_id"),
    (("preview", "producer_attempt_id", 3.5), "PREVIEW_LINEAGE_IDENTITY_MALFORMED:producer_attempt_id"),
])
def test_p3_absent_and_malformed_identity_get_distinct_named_errors(tmp_path: Path, pointer, expected_error):
    """P3: absent != malformed != mismatch, each with its own named error."""
    record, root, _, _ = _sealed_lineage_receipt(tmp_path)
    # POSITIVE CONTROL: the untouched record is accepted.
    RealPreviewReceipt.create(record, authorized_output_root=root)
    with pytest.raises(ValueError) as excinfo:
        RealPreviewReceipt.create(_mutate(record, pointer), authorized_output_root=root)
    assert str(excinfo.value) == expected_error


@pytest.mark.parametrize("revision, expected", [
    # A PRUNED key is REQUIRED; a present-but-invalid value (including None) is
    # MALFORMED -- the same absent/malformed split the string identity fields use.
    (None, "PREVIEW_LINEAGE_IDENTITY_MALFORMED:plan_revision"),
    (True, "PREVIEW_LINEAGE_IDENTITY_MALFORMED:plan_revision"),
    (False, "PREVIEW_LINEAGE_IDENTITY_MALFORMED:plan_revision"),
    (-1, "PREVIEW_LINEAGE_IDENTITY_MALFORMED:plan_revision"),
    (0, "PREVIEW_LINEAGE_IDENTITY_MALFORMED:plan_revision"),
    (1.0, "PREVIEW_LINEAGE_IDENTITY_MALFORMED:plan_revision"),
    (1.5, "PREVIEW_LINEAGE_IDENTITY_MALFORMED:plan_revision"),
    ("1", "PREVIEW_LINEAGE_IDENTITY_MALFORMED:plan_revision"),
])
def test_p3_plan_revision_type_and_sign_matrix(tmp_path: Path, revision, expected):
    """P3: a bool/float/negative/str revision is malformed, never coerced."""
    record, root, _, _ = _sealed_lineage_receipt(tmp_path)
    RealPreviewReceipt.create(record, authorized_output_root=root)  # positive control
    with pytest.raises(ValueError) as excinfo:
        RealPreviewReceipt.create(_mutate(record, ("lifecycle", "plan_revision", revision)),
                                  authorized_output_root=root)
    assert str(excinfo.value) == expected


@pytest.mark.parametrize("pointer", ["lifecycle.refinement_id", "lifecycle.refinement_evidence_digest",
                                     "lifecycle.plan_revision", "preview.producer_attempt_id"])
def test_p3_absent_identity_is_refused_even_before_shape_checks(tmp_path: Path, pointer: str):
    """P3: a DROPPED identity key reports the lineage error, not a generic one."""
    record, root, _, _ = _sealed_lineage_receipt(tmp_path)
    container, field = pointer.split(".")
    pruned = {**record, container: {k: v for k, v in record[container].items() if k != field}}
    with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_REQUIRED"):
        RealPreviewReceipt.create(pruned, authorized_output_root=root)


def test_p4_schema_and_runtime_field_sets_agree_exactly(tmp_path: Path):
    """P4: builder-produced record vs checked-in schema vs module runtime sets."""
    from gate3.schema_subset import validate

    schema = json.loads(Path("schemas/vip_fvs/real_preview_receipt.v1.json").read_text())
    record, root, _, _ = _sealed_lineage_receipt(tmp_path)
    receipt = RealPreviewReceipt.create(record, authorized_output_root=root)
    sealed = receipt.to_record()
    assert validate(sealed, schema) == []

    # Every declared container is exactly the runtime container.
    assert set(sealed) == set(schema["required"])
    assert set(sealed) - {"record_digest"} == set(receipt_module._FIELDS)

    declared = {
        "source": (schema["properties"]["source"], receipt_module._SOURCE_FIELDS),
        "lifecycle": (schema["$defs"]["digested_refs"], receipt_module._LIFECYCLE_FIELDS),
        "authorization": (schema["properties"]["authorization"], receipt_module._AUTHORIZATION_FIELDS),
        "preview": (schema["properties"]["preview"], receipt_module._PREVIEW_FIELDS),
        "verifier": (schema["$defs"]["attestation"], receipt_module._ATTESTATION_FIELDS),
        "technical_qc": (schema["$defs"]["attestation"], receipt_module._ATTESTATION_FIELDS),
        "tooling": (schema["properties"]["tooling"], receipt_module._TOOLING_FIELDS),
        "source.timebase": (schema["$defs"]["timebase"], {"num", "den"}),
    }
    for name, (subschema, runtime) in declared.items():
        container = name.split(".")[0]
        assert set(subschema["required"]) == runtime, f"{name}: schema required != runtime field set"
        assert set(subschema["properties"]) == runtime, f"{name}: schema properties != runtime field set"
        observed = sealed[container] if "." not in name else sealed["source"]["timebase"]
        assert set(observed) == runtime, f"{name}: emitted keys != runtime field set"

    # The identity fields are declared where the runtime enforces them.
    lineage = schema["$defs"]["digested_refs"]
    assert set(receipt_module._LINEAGE_FIELDS) <= set(lineage["required"])
    assert "producer_attempt_id" in schema["properties"]["preview"]["required"]
    assert lineage["properties"]["plan_revision"]["type"] == "integer"
    assert lineage["properties"]["plan_revision"]["minimum"] == 1


def test_p5_plan_artifacts_none_leaves_identity_unverified_by_design(tmp_path: Path):
    """P5: documents and locks exactly what ``plan_artifacts=None`` does NOT check."""
    record, root, _, chain = _sealed_lineage_receipt(tmp_path)
    # POSITIVE CONTROL: with the plan supplied, the forgery is refused.
    for pointer in PLAN_CROSS_CHECKED_POINTERS:
        with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_MISMATCH"):
            RealPreviewReceipt.create(_mutate(record, pointer), authorized_output_root=root,
                                      plan_artifacts=chain["artifacts"])
    # LOCKED (FINDING F3-F01): with plan_artifacts=None the forged lineage is
    # accepted.  Nothing in create()/load() re-resolves the lifecycle refs.
    for pointer in IDENTITY_POINTERS:
        forged = _mutate(record, pointer)
        accepted = RealPreviewReceipt.create(forged, authorized_output_root=root)
        assert accepted.record["lifecycle"]["refinement_id"] == forged["lifecycle"]["refinement_id"]
        assert accepted.record["preview"]["producer_attempt_id"] == forged["preview"]["producer_attempt_id"]
    # The plan-independent structural checks still hold on that path.
    with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_REQUIRED"):
        RealPreviewReceipt.create({**record, "lifecycle": {k: v for k, v in record["lifecycle"].items()
                                                           if k != "refinement_id"}},
                                  authorized_output_root=root)
    with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_MALFORMED:refinement_id"):
        RealPreviewReceipt.create(_mutate(record, ("lifecycle", "refinement_id", "")),
                                  authorized_output_root=root)


def test_p5_forged_producer_attempt_is_not_plan_cross_checked(tmp_path: Path):
    """P5 (FINDING F3-F02): the 4th identity field is digest-bound but not re-checked."""
    record, root, _, chain = _sealed_lineage_receipt(tmp_path)
    # The other three are refused with the plan supplied.
    for pointer in PLAN_CROSS_CHECKED_POINTERS:
        with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_MISMATCH"):
            RealPreviewReceipt.create(_mutate(record, pointer), authorized_output_root=root,
                                      plan_artifacts=chain["artifacts"])
    forged = _mutate(record, ("preview", "producer_attempt_id", "attempt-forged:producer"))
    with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_MISMATCH"):
        RealPreviewReceipt.create(_mutate(record, PLAN_CROSS_CHECKED_POINTERS[0]),
                                  authorized_output_root=root, plan_artifacts=chain["artifacts"])
    # LOCKED: this one is accepted even WITH the plan artifacts AND with the digest re-sealed.
    accepted = RealPreviewReceipt.create(forged, authorized_output_root=root,
                                         plan_artifacts=chain["artifacts"])
    assert accepted.record["preview"]["producer_attempt_id"] == "attempt-forged:producer"
    # It is still inside the digest preimage, so the forgery is detectable.
    assert accepted.record_digest != RealPreviewReceipt.create(
        record, authorized_output_root=root).record_digest
    assert chain["artifacts"].plan.pinned_refinements  # plan artifacts carry no attempt identity


def test_p5_create_cannot_overwrite_the_plan_it_is_checked_against(tmp_path: Path):
    """P5: the plan artifacts are the authority; the record is never repaired from them."""
    record, root, _, chain = _sealed_lineage_receipt(tmp_path)
    orphaned = SimpleNamespace(
        plan=SimpleNamespace(plan_revision=1, pinned_refinements={}),
        mapping=SimpleNamespace(source_refinement_id="refinement-unknown"),
    )
    with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_REQUIRED:refinement_id"):
        RealPreviewReceipt.create(record, authorized_output_root=root, plan_artifacts=orphaned)
    # A plan that cannot name its refinement cannot be silently replaced by the record's.
    assert chain["artifacts"].mapping.source_refinement_id == record["lifecycle"]["refinement_id"]


@pytest.mark.parametrize("field", ["production_eligible", "export_eligible"])
def test_p6_no_record_shape_can_flip_the_authority_flags(tmp_path: Path, field: str):
    """P6: production/export eligibility stay hard False at every level."""
    record, root, _, _ = _sealed_lineage_receipt(tmp_path)
    assert RealPreviewReceipt.create(record, authorized_output_root=root).record[field] is False
    for mutated in (
        {**record, field: True},
        {**record, "preview": {**record["preview"], field: True}},
        {**record, "authorization": {**record["authorization"], field: True}},
        {**record, "verifier": {**record["verifier"], field: True}},
        {**record, "tooling": {**record["tooling"], field: True}},
    ):
        with pytest.raises(ValueError) as excinfo:
            RealPreviewReceipt.create(mutated, authorized_output_root=root)
        assert "production/export authority" in str(excinfo.value) or "fields mismatch" in str(excinfo.value)


def test_p6_authority_refusal_is_not_status_conditional(tmp_path: Path):
    """P6: the flag refusal precedes and is independent of the SUCCEEDED path."""
    source = Path(inspect.getsourcefile(receipt_module)).read_text()
    guard = source.index("cannot grant production/export authority")
    success = source.index("SUCCEEDED preview receipt requires verifier and technical QC PASS")
    assert guard < success, "the authority refusal must not be reachable only after SUCCEEDED checks"
    assert "preview receipt cannot grant production/export authority" in source
    schema = json.loads(Path("schemas/vip_fvs/real_preview_receipt.v1.json").read_text())
    assert schema["properties"]["production_eligible"] == {"const": False}
    assert schema["properties"]["export_eligible"] == {"const": False}


def test_p6_forbidden_vocabulary_scan_catches_nesting_and_is_declared_closed(tmp_path: Path):
    """P6: the _FORBIDDEN scan is not bypassable by nesting or casing."""
    schema = json.loads(Path("schemas/vip_fvs/real_preview_receipt.v1.json").read_text())
    for container in ("lifecycle", "preview"):
        declared = set(schema["$defs"]["digested_refs"]["properties"] if container == "lifecycle"
                       else schema["properties"]["preview"]["properties"])
        assert declared.isdisjoint(receipt_module._FORBIDDEN)
    for name, runtime in (("lifecycle", receipt_module._LIFECYCLE_FIELDS),
                          ("preview", receipt_module._PREVIEW_FIELDS)):
        assert runtime.isdisjoint(receipt_module._FORBIDDEN), f"{name} runtime set admits a forbidden key"

    record, root, _, _ = _sealed_lineage_receipt(tmp_path)
    assert RealPreviewReceipt.create(record, authorized_output_root=root)  # positive control
    # Nested key: the scan walks into containers and lists.
    with pytest.raises(ValueError, match="non-preview claim"):
        RealPreviewReceipt.create({**record, "NOT_OBSERVED": [{"visual_claim": "PASS"}]},
                                  authorized_output_root=root)
    with pytest.raises(ValueError, match="non-preview claim"):
        RealPreviewReceipt.create({**record, "NOT_OBSERVED": [{"nested": {"gate3": "x"}}]},
                                  authorized_output_root=root)
    # A forbidden key injected at a declared container is still refused (closed shape).
    for forbidden in sorted(receipt_module._FORBIDDEN):
        with pytest.raises(ValueError):
            RealPreviewReceipt.create({**record, "preview": {**record["preview"], forbidden: "PASS"}},
                                      authorized_output_root=root)
    # Casing is not a bypass of the scan: a case variant is refused as an unknown
    # field by the closed container shape.
    with pytest.raises(ValueError):
        RealPreviewReceipt.create({**record, "preview": {**record["preview"], "Gate3": "PASS"}},
                                  authorized_output_root=root)
    # The scan itself is unconditional (runs for every status, after the shape checks).
    source = Path(inspect.getsourcefile(receipt_module)).read_text()
    create_body = source.split("def create(", 1)[1]
    assert "_scan(value)" in create_body
    assert create_body.index("_scan(value)") > create_body.index("real preview receipt fields mismatch")


def test_p6_not_observed_payload_is_only_list_shape_checked(tmp_path: Path):
    """P6 (FINDING F3-F04): ``NOT_OBSERVED`` items are not constrained to strings.

    Locked as OBSERVED behaviour, not as correct behaviour.  The runtime accepts
    an arbitrary mapping inside ``NOT_OBSERVED`` (including one whose keys are
    case-variants such as ``SYNTHETIC`` that the exact-case ``_FORBIDDEN`` scan
    cannot see), while the checked-in schema requires an array of non-empty
    strings.  The divergence is asserted, so this test fails loudly if either
    side moves.
    """
    from gate3.schema_subset import validate

    schema = json.loads(Path("schemas/vip_fvs/real_preview_receipt.v1.json").read_text())
    record, root, _, _ = _sealed_lineage_receipt(tmp_path)
    # Positive control: the genuine string list is accepted by BOTH.
    control = RealPreviewReceipt.create(record, authorized_output_root=root)
    assert validate(control.to_record(), schema) == []

    payload = {"SYNTHETIC": "x"}
    asserted = RealPreviewReceipt.create({**record, "NOT_OBSERVED": [payload]},
                                        authorized_output_root=root)
    assert asserted.record["NOT_OBSERVED"] == [payload], "runtime accepts a mapping item (finding)"
    # ... and the declared schema rejects exactly the record the runtime accepted.
    sealed = asserted.to_record()
    errors = validate(sealed, schema)
    assert errors, "the schema is expected to reject a non-string NOT_OBSERVED item"
    assert any("NOT_OBSERVED" in error for error in errors)
