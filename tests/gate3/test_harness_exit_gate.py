"""Gate-3 harness exit gate must CONSUME the independent verifier's verdict.

Closes recorded limitation ``F-1`` (``docs/audits/2026-09-15-gate3-functional-prototype-completion-
reconciliation.md`` §6).  ``src/gate3/functional_prototype.py`` required only
``verifier_completed`` (any non-empty check list) and ``verifier_agreement_agree`` (the
attestation's own ``agreement``, which ``src/gate3/verify.py`` derives from re-derivation alone).
Nothing consumed the verifier REPORT's verdict, so a documented, reproduced fail-open existed:
from a non-repo-root cwd the verifier FAILs (its canonical-contract blob self-check and its
``src/gate3`` source scan both resolve RELATIVE to the process cwd) while the harness returned
``all_checks_passed = True`` and ``main()`` exited ``0``.

The fix is consumption, not concealment: ``src/gate3/verify.py`` is read-only here and its
cwd sensitivity is deliberately NOT repaired.  The harness requires ``verifier_verdict_pass`` and
routes BOTH ``all_checks_passed`` and ``main()``'s exit status through one pure
``evaluate_exit_gate`` helper, so the exit status can never disagree with the verdict.

Also locks reported limitation ``F-3``: the technical-QC check ``result`` values were literal
``"PASS"`` strings although the underlying facts were computed.  Every technical-QC result is now
DERIVED from a computed fact (still ``evidence_class="MEASURED"``).

Synthetic/local only: the single end-to-end case generates its own decodable media with the local
``ffmpeg`` in ``tmp_path``.  No protected/archival media, no network, no provider, no model.
"""
from __future__ import annotations

import json
import shutil

import pytest

from gate3 import functional_prototype as fp

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")

REQUIRES_MEDIA = pytest.mark.skipif(
    not (FFMPEG and FFPROBE), reason="local ffmpeg/ffprobe are required for the end-to-end case")

PASS_REPORT = {"verification_verdict": "PASS", "mandatory_checks_passed": True}
FAIL_REPORT = {"verification_verdict": "FAIL", "mandatory_checks_passed": False}


# --------------------------------------------------------------------------------------
# 1. The verdict is a required check for EVERY scenario.
# --------------------------------------------------------------------------------------

def test_base_checks_require_the_verifier_verdict():
    assert "verifier_verdict_pass" in fp.BASE_CHECKS, (
        "every scenario must require the verifier report verdict, not only that the verifier "
        "produced some checks and agreed with itself")

    for scenario, kind in (("F1", "real"), ("F1", "recipe"), ("F2", "recipe"),
                           ("F3", "real"), ("F3", "recipe")):
        required = fp.required_checks(scenario=scenario, source_kind=kind, placement_count=1)
        assert "verifier_verdict_pass" in required, (scenario, kind)


# --------------------------------------------------------------------------------------
# 2. The pure exit-gate helper.
# --------------------------------------------------------------------------------------

def test_exit_gate_accepts_a_pass_verdict_with_every_required_check_true():
    checks = {"a": True, "b": True, "verifier_verdict_pass": True}

    ok, failed = fp.evaluate_exit_gate(checks, ("a", "b", "verifier_verdict_pass"), PASS_REPORT)

    assert ok is True
    assert list(failed) == []


def test_exit_gate_refuses_a_fail_verdict_even_when_every_named_check_is_true():
    """The verdict is consumed from the REPORT; a self-declared check may not ride over it."""
    checks = {"a": True, "b": True, "verifier_verdict_pass": True}

    ok, failed = fp.evaluate_exit_gate(checks, ("a", "b", "verifier_verdict_pass"), FAIL_REPORT)

    assert ok is False
    assert "verifier_verdict_pass" in failed, (
        "a FAIL verifier verdict must be NAMED in the failed required checks")


@pytest.mark.parametrize("report", [
    {"verification_verdict": "FAIL", "mandatory_checks_passed": True},
    {"verification_verdict": "PASS", "mandatory_checks_passed": False},
    {"verification_verdict": "PASS", "mandatory_checks_passed": None},
    # `is not True`: a truthy string is not the verifier's declaration.
    {"verification_verdict": "PASS", "mandatory_checks_passed": "true"},
    {"mandatory_checks_passed": True},
    {"verification_verdict": "PASS"},
    {},
    None,
])
def test_exit_gate_refuses_anything_short_of_a_pass_verdict_with_mandatory_pass(report):
    checks = {"a": True, "verifier_verdict_pass": True}

    ok, failed = fp.evaluate_exit_gate(checks, ("a",), report)

    assert ok is False, f"a non-PASS verifier report was accepted as an exit-gate pass: {report!r}"
    assert "verifier_verdict_pass" in failed


def test_exit_gate_names_a_false_required_check():
    checks = {"a": True, "b": False, "verifier_verdict_pass": True}

    ok, failed = fp.evaluate_exit_gate(checks, ("a", "b", "verifier_verdict_pass"), PASS_REPORT)

    assert ok is False
    assert list(failed) == ["b"]


def test_exit_gate_treats_an_absent_required_check_as_failed():
    ok, failed = fp.evaluate_exit_gate({}, ("missing",), PASS_REPORT)

    assert ok is False
    assert list(failed) == ["missing"]


# --------------------------------------------------------------------------------------
# 3. main()'s exit status is derived from the same gate.
# --------------------------------------------------------------------------------------

def _summary(*, verdict, mandatory, all_checks_passed=True, required=(("a", True), ("b", True))):
    """A chain-summary shape carrying only what ``main()`` consumes."""
    checks = {name: value for name, value in required}
    checks.setdefault("verifier_verdict_pass", verdict == "PASS" and mandatory is True)
    return {
        "run_id": "run-w7", "attempt_id": "w7-main", "scenario": "F1", "source_kind": "real",
        "refined_interval": {"ticks": [0, 1], "duration_seconds": 0.1},
        "mapping": {"exactness": "exact"},
        "verifier": {"agreement": "AGREE", "verdict": verdict,
                     "mandatory_checks_passed": mandatory},
        "technical_qc": {"status": "PASS", "report_id": "qc-w7"},
        "receipt": {"m3_would_be_claimable": False, "m3_blocked_by": ["receipt"]},
        "checks": checks,
        "required_checks": list(checks),
        "all_checks_passed": all_checks_passed,
    }


def test_main_exits_nonzero_when_the_verifier_verdict_is_fail(monkeypatch, tmp_path, capsys):
    summary = _summary(verdict="FAIL", mandatory=False, all_checks_passed=True)
    calls = []

    def fake_run_chain(**kwargs):
        calls.append(kwargs)
        return summary

    monkeypatch.setattr(fp, "run_chain", fake_run_chain)

    code = fp.main(["--out-dir", str(tmp_path / "out"), "--scenario", "F1",
                    "--source-kind", "real"])

    assert calls, "main() must go through run_chain()"
    assert code != 0, ("main() exited 0 while its own verifier report said FAIL, even though the "
                       "summary claimed all_checks_passed")
    printed = json.loads(capsys.readouterr().out)
    assert "verifier_verdict_pass" in printed["failed_checks"]


def test_main_exits_zero_on_a_genuine_pass(monkeypatch, tmp_path):
    """Positive control: the same path still exits 0 for a PASS verdict with all checks true."""
    monkeypatch.setattr(fp, "run_chain",
                        lambda **kwargs: _summary(verdict="PASS", mandatory=True))

    code = fp.main(["--out-dir", str(tmp_path / "out"), "--scenario", "F1",
                    "--source-kind", "real"])

    assert code == 0


# --------------------------------------------------------------------------------------
# 4. Derived technical-QC results (limitation F-3).
# --------------------------------------------------------------------------------------

QC_FACT_TO_CHECK = {
    "render_attribution_verified": "rendered_output_attribution",
    "source_native_temporal_measurement": "source_native_temporal_measurement",
    "verifier_verdict_pass": "verifier_verdict",
}


def _qc_facts(**overrides):
    facts = {key: True for key in QC_FACT_TO_CHECK}
    facts.update(overrides)
    return facts


def test_technical_qc_derives_every_result_from_a_computed_fact():
    all_true = fp.build_technical_qc_checks(_qc_facts())

    assert all(entry["evidence_class"] == "MEASURED" for entry in all_true), \
        "technical QC must stay MEASURED"
    assert all(entry["result"] == "PASS" for entry in all_true)

    for key, check_name in QC_FACT_TO_CHECK.items():
        derived = {entry["check"]: entry["result"]
                   for entry in fp.build_technical_qc_checks(_qc_facts(**{key: False}))}
        assert derived[check_name] != "PASS", (
            f"{check_name} is a literal PASS and does not follow its computed fact {key}")
        assert set(derived) == set(QC_FACT_TO_CHECK.values()), "the QC check set must be stable"


def test_technical_qc_names_the_unverified_render_attribution(monkeypatch, tmp_path):
    summaryless = fp.build_technical_qc_report(
        report_id="qc-w7", artifact_id="artifact-w7", verifier_report=PASS_REPORT,
        render_attribution_verified=False, source_native_temporal_measurement=True,
        refinement={"refinement_id": "ref-1"}, source_content_digest="c" * 64)

    results = {entry["check"]: entry["result"] for entry in summaryless.checks}

    assert results["rendered_output_attribution"] != "PASS", (
        "a False render-attribution fact must not be reported as a QC PASS")
    assert summaryless.status != "PASS"


def test_technical_qc_status_is_not_pass_when_the_verifier_verdict_is_fail(monkeypatch):
    """The QC report consumes the verifier REPORT verdict through the harness's own path.

    ``gate3.qc.QCReport.status`` derived PASS from the attestation plus per-item admission and
    never saw the report verdict, so a FAIL verifier report could still yield ``qc.status ==
    "PASS"``.  The derivation is exercised through the harness's QC-construction helper; the
    verifier itself is monkeypatched so no chain is run.
    """
    import gate3.verify as verify

    def fake_run_verification(**kwargs):
        return {"verification_verdict": "FAIL", "mandatory_checks_passed": False,
                "mandatory_check_failures": ["canonical_contract_blob_unchanged: FAIL"],
                "checks": [{"check": "canonical_contract_blob_unchanged", "result": "FAIL"}],
                "attestation": {"agreement": "DISAGREE", "independent_of_producer": False}}

    monkeypatch.setattr(verify, "run_verification", fake_run_verification)

    report = fake_run_verification()

    qc = fp.build_technical_qc_report(
        report_id="qc-w7", artifact_id="artifact-w7", verifier_report=report,
        render_attribution_verified=True, source_native_temporal_measurement=True,
        refinement={"refinement_id": "ref-1"}, source_content_digest="c" * 64)

    results = {entry["check"]: entry["result"] for entry in qc.checks}

    assert results["verifier_verdict"] != "PASS"
    assert qc.status != "PASS", "a FAIL verifier report produced a technical-QC PASS"


# --------------------------------------------------------------------------------------
# 5. End-to-end closure: the exact reproduction, from a NON-repo-root cwd.
# --------------------------------------------------------------------------------------

@REQUIRES_MEDIA
def test_non_repo_root_chain_run_no_longer_exits_the_gate_open(tmp_path, monkeypatch):
    """The reproduced fail-open, now closed.

    ``src/gate3/verify.py`` resolves both its canonical-contract blob self-check and its
    ``src/gate3`` source scan RELATIVE to the process cwd, so this invocation genuinely FAILs
    verification.  The harness must therefore refuse to report ``all_checks_passed`` and must name
    the verifier verdict among the failed required checks.  A FRESH ``out_dir`` is used because the
    chain now refuses to overwrite a source in a reused one.
    """
    outside = tmp_path / "not-the-repo-root"
    outside.mkdir()
    monkeypatch.chdir(outside)

    summary = fp.run_chain(out_dir=str(tmp_path / "chain"), scenario="F1", source_kind="real",
                           attempt_id="w7-nonroot")

    assert summary["verifier"]["verdict"] == "FAIL", (
        "the reproduction precondition (a genuinely FAILing verifier from a non-repo-root cwd) "
        "no longer holds: " + json.dumps(summary["verifier"], default=str))
    failed = summary.get("failed_required_checks")
    if failed is None:
        failed = [name for name in summary["required_checks"]
                  if not summary["checks"].get(name)]
    assert "verifier_verdict_pass" in failed, (
        "the FAIL verifier verdict is not named in the failed required checks: "
        + json.dumps(failed, default=str))
    assert summary["all_checks_passed"] is False, (
        "the harness still exits the gate open: all_checks_passed is True while its own verifier "
        "verdict is FAIL")
    assert summary["technical_qc"]["status"] != "PASS", \
        "consumer-facing technical QC still says PASS under a FAIL verifier verdict"
