"""Technical QC for independently verified REAL previews."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .real_preview_verifier import PreviewVerification


@dataclass(frozen=True)
class TechnicalQCReport:
    status: str
    verification_artifact_id: str
    reason_codes: tuple[str, ...]
    checks: tuple[dict[str, Any], ...]
    production_eligible: bool = False
    export_eligible: bool = False

    def to_record(self) -> dict[str, Any]:
        return {"status": self.status, "verification_artifact_id": self.verification_artifact_id,
                "reason_codes": list(self.reason_codes), "checks": list(self.checks),
                "production_eligible": False, "export_eligible": False,
                "NOT_OBSERVED": ["visual editorial suitability", "production render correctness",
                                  "audio observation", "provider/cloud inference"]}


class TechnicalQC:
    @staticmethod
    def evaluate(verification: PreviewVerification, *, measured_output_streams: int | None = None) -> TechnicalQCReport:
        """Judge one independent verification.

        The verifier's own ``measured_output_streams`` is the ONLY authority for
        the output-stream identity.  ``measured_output_streams`` here is a
        redundant caller CONFIRMATION, kept for signature compatibility: it can
        never substitute for, supply, or widen the independent measurement.
        Any disagreement with the verifier's observation -- and any attempt to
        supply a measurement the verifier did not observe -- BLOCKs.
        """
        if not isinstance(verification, PreviewVerification):
            raise ValueError("VERIFICATION_REQUIRED")
        reasons: list[str] = []
        if verification.status != "PASS":
            reasons.append("VERIFIER_NOT_PASS")
        if verification.independent_of_producer is not True:
            reasons.append("VERIFIER_NOT_INDEPENDENT")
        if verification.production_eligible or verification.export_eligible:
            reasons.append("INVALID_SCOPE")
        observed_streams = verification.measured_output_streams
        if observed_streams != 1:
            reasons.append("OUTPUT_STREAM_NOT_OBSERVED")
        if measured_output_streams is not None and measured_output_streams != observed_streams:
            reasons.append("OUTPUT_STREAM_MEASUREMENT_CONTRADICTION")
        if verification.measured_output_timebase is None or verification.measured_output_duration_ticks is None:
            reasons.append("OUTPUT_TIMING_NOT_OBSERVED")
        elif (verification.expected_output_duration_ticks is not None
              and verification.measured_output_duration_ticks != verification.expected_output_duration_ticks):
            reasons.append("OUTPUT_TIMING_CONTRADICTION")
        status = "PASS" if not reasons else "BLOCKED"
        checks = tuple({"check": name, "result": "PASS" if not reasons else "BLOCKED"}
                       for name in ("independent_verification", "output_stream_identity", "output_timing", "nonproduction_scope"))
        return TechnicalQCReport(status, verification.artifact_id, tuple(reasons), checks)


evaluate_technical_qc = TechnicalQC.evaluate

__all__ = ["TechnicalQC", "TechnicalQCReport", "evaluate_technical_qc"]
