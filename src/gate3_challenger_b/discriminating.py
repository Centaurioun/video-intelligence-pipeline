"""B2 discriminating-VFR report construction and independent verification."""
from __future__ import annotations

from bisect import bisect_right
from fractions import Fraction
from pathlib import Path

from .measurement import classify_vfr, measure_iso_bmff_timing

EXPECTED_CONTROL_VFR = "false"
EXPECTED_FIXTURE_VFR = "true"
REQUIRED_CHECKS = ("control_is_cfr", "fixture_is_vfr", "fixture_is_discriminating")


def _naive_vs_lookup_discriminates(measurement: dict, nominal_fps: Fraction = Fraction(25, 1)):
    """Prove at least one measured instant defeats seconds×nominal-FPS frame inference."""
    pts = tuple(measurement["pts_ticks"])
    timescale = measurement["media_timescale"]
    if len(pts) < 2 or timescale <= 0:
        return False, {"reason": "INSUFFICIENT_MEASURED_PTS"}
    probes: set[int] = set(pts)
    for a, b in zip(pts, pts[1:]):
        if b > a:
            probes.add((a + b) // 2)
    for probe in sorted(probes):
        naive = (probe * nominal_fps.numerator) // (timescale * nominal_fps.denominator)
        correct = bisect_right(pts, probe) - 1
        if correct >= 0 and naive != correct:
            return True, {
                "probe_tick": probe,
                "nominal_fps": {"numerator": nominal_fps.numerator, "denominator": nominal_fps.denominator},
                "naive_ordinal": naive,
                "correct_ordinal": correct,
                "frame_count": len(pts),
            }
    return False, {"reason": "NO_DEFEATING_PROBE_FOUND", "frame_count": len(pts)}


def _classification_record(path: str | Path) -> tuple[dict, dict]:
    m = measure_iso_bmff_timing(path)
    c = classify_vfr(m)
    return m, {
        "source_bytes_sha256": m["source_bytes_sha256"],
        "stream_index": m["stream_index"],
        "vfr": c["vfr"],
        "reference_period_ticks": c["reference_period_ticks"],
        "classification_basis": c["basis"],
    }


def build_discriminating_report(control_path: str | Path, fixture_path: str | Path) -> dict:
    mc, control = _classification_record(control_path)
    mf, fixture = _classification_record(fixture_path)
    disc_ok, detail = _naive_vs_lookup_discriminates(mf)
    return {
        "control": control,
        "fixture": fixture,
        "checks": {
            "control_is_cfr": {"result": "PASS" if control["vfr"] == EXPECTED_CONTROL_VFR else "FAIL"},
            "fixture_is_vfr": {"result": "PASS" if fixture["vfr"] == EXPECTED_FIXTURE_VFR else "FAIL"},
            "fixture_is_discriminating": {"result": "PASS" if disc_ok else "FAIL", "detail": detail},
        },
    }


def verify_discriminating_report(report: dict, control_path: str | Path | None,
                                 fixture_path: str | Path | None):
    """Re-measure both named paths; caller-authored report values are never decisive."""
    if not control_path or not fixture_path:
        return False, ["DISCRIMINATING_MEASUREMENT_PATHS_REQUIRED"], {}
    errors: list[str] = []
    try:
        mc, measured_control = _classification_record(control_path)
        mf, measured_fixture = _classification_record(fixture_path)
    except (OSError, ValueError) as exc:
        return False, [f"DISCRIMINATING_MEASUREMENT_UNMEASURABLE: {exc}"], {}
    if measured_control["vfr"] != EXPECTED_CONTROL_VFR:
        errors.append("MEASURED_CONTROL_IS_NOT_CFR")
    if measured_fixture["vfr"] != EXPECTED_FIXTURE_VFR:
        errors.append("MEASURED_FIXTURE_IS_NOT_VFR")
    reported_control = report.get("control") or {}
    reported_fixture = report.get("fixture") or {}
    if reported_control.get("vfr") != measured_control["vfr"]:
        errors.append("REPORTED_CONTROL_VFR_CONTRADICTS_MEASUREMENT")
    if reported_fixture.get("vfr") != measured_fixture["vfr"]:
        errors.append("REPORTED_FIXTURE_VFR_CONTRADICTS_MEASUREMENT")
    if reported_control.get("source_bytes_sha256") != measured_control["source_bytes_sha256"]:
        errors.append("CONTROL_EVIDENCE_DIGEST_DISAGREES_WITH_MEASURED_BYTES")
    if reported_fixture.get("source_bytes_sha256") != measured_fixture["source_bytes_sha256"]:
        errors.append("FIXTURE_EVIDENCE_DIGEST_DISAGREES_WITH_MEASURED_BYTES")
    disc_ok, detail = _naive_vs_lookup_discriminates(mf)
    if not disc_ok:
        errors.append("MEASURED_FIXTURE_IS_NOT_DISCRIMINATING")
    checks = report.get("checks") or {}
    if ((checks.get("fixture_is_discriminating") or {}).get("result") != "PASS"):
        errors.append("REPORTED_FIXTURE_DISCRIMINATOR_NOT_PASS")
    for check_name in REQUIRED_CHECKS:
        if check_name not in checks:
            errors.append(f"MISSING_REQUIRED_CHECK: {check_name}")
        elif not isinstance(checks.get(check_name), dict) or checks[check_name].get("result") != "PASS":
            errors.append(f"REPORTED_REQUIRED_CHECK_NOT_PASS: {check_name}")
    remeasured = {
        "control": measured_control,
        "fixture": measured_fixture,
        "fixture_discriminator": {"result": "PASS" if disc_ok else "FAIL", "detail": detail},
    }
    return not errors, errors, remeasured
