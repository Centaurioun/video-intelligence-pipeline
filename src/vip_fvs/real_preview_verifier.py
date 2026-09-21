"""Independent, fail-closed verification for one local REAL preview.

This module intentionally does not import Gate-3 verifier/QC or execute tools.
It re-reads the bytes and reconciles the typed ``PreviewArtifact`` produced by
``LocalPreviewAdapter``.  The caller supplies the attempt identity because the
adapter is deliberately a media-only seam; orchestration binds this result to
its sealed authorization/receipt envelope.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
from typing import Any, Sequence

from .local_preview import PreviewArtifact


def _sha256(path: Path) -> tuple[int, str]:
    try:
        payload = path.read_bytes()
    except OSError as exc:
        raise ValueError(f"LOCAL_ARTIFACT_UNREADABLE: {path}") from exc
    return len(payload), hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True)
class PreviewVerification:
    status: str
    attempt_id: str
    source_sha256: str
    output_sha256: str
    source_byte_count: int
    output_byte_count: int
    artifact_id: str
    checks: tuple[dict[str, Any], ...]
    reason_codes: tuple[str, ...] = ()
    independent_of_producer: bool = True
    production_eligible: bool = False
    export_eligible: bool = False

    def to_record(self) -> dict[str, Any]:
        return {
            "status": self.status, "attempt_id": self.attempt_id,
            "source_sha256": self.source_sha256, "output_sha256": self.output_sha256,
            "source_byte_count": self.source_byte_count, "output_byte_count": self.output_byte_count,
            "artifact_id": self.artifact_id, "checks": list(self.checks),
            "reason_codes": list(self.reason_codes), "independent_of_producer": self.independent_of_producer,
            "production_eligible": self.production_eligible, "export_eligible": self.export_eligible,
        }


def verify_preview(artifact: PreviewArtifact, *, source_path: str | Path,
                   attempt_id: str, expected_plan_digest: str | None = None,
                   expected_placement_digest: str | None = None,
                   expected_mapping_digest: str | None = None,
                   expected_authorization_digest: str | None = None,
                   expected_stream_index: int | None = None,
                   expected_timebase: tuple[int, int] | None = None,
                   measured_source_pts: Sequence[int] | None = None) -> PreviewVerification:
    """Re-read and verify one preview; raise a stable refusal on any mismatch."""
    if not isinstance(artifact, PreviewArtifact):
        raise ValueError("ARTIFACT_TYPE_INVALID")
    if not isinstance(attempt_id, str) or not attempt_id.strip():
        raise ValueError("ATTEMPT_REQUIRED")
    if artifact.producer_attempt_id and artifact.producer_attempt_id == attempt_id:
        raise ValueError("ATTEMPT_MISMATCH")
    for name, expected, actual in (
        ("PLAN_DIGEST_MISMATCH", expected_plan_digest, artifact.plan_digest),
        ("PLACEMENT_DIGEST_MISMATCH", expected_placement_digest, artifact.placement_digest),
        ("MAPPING_DIGEST_MISMATCH", expected_mapping_digest, artifact.mapping_digest),
        ("AUTHORIZATION_DIGEST_MISMATCH", expected_authorization_digest, artifact.authorization_digest),
    ):
        if expected is not None and expected != actual:
            raise ValueError(name)
    if expected_stream_index is not None and artifact.selected_stream_index != expected_stream_index:
        raise ValueError("STREAM_MISMATCH")
    if expected_timebase is not None and (artifact.source_timebase_num, artifact.source_timebase_den) != expected_timebase:
        raise ValueError("TIMEBASE_MISMATCH")
    if measured_source_pts is not None:
        pts = set(measured_source_pts)
        if artifact.source_start_pts not in pts or (artifact.source_end_pts - 1) not in pts:
            raise ValueError("PTS_NOT_MEASURED")
    source = Path(source_path)
    output = artifact.output_path
    if source.resolve() == output.resolve():
        raise ValueError("SOURCE_OUTPUT_COLLISION")
    source_size, source_digest = _sha256(source)
    output_size, output_digest = _sha256(output)
    if source_digest != artifact.source_sha256_before or source_digest != artifact.source_sha256_after:
        raise ValueError("SOURCE_DIGEST_MISMATCH")
    if source_size != artifact.source_byte_count_before or source_size != artifact.source_byte_count_after:
        raise ValueError("SOURCE_BYTE_COUNT_MISMATCH")
    if output_digest != artifact.output_sha256:
        raise ValueError("OUTPUT_DIGEST_MISMATCH")
    if output_size != artifact.output_bytes or output_size <= 0:
        raise ValueError("OUTPUT_BYTE_COUNT_MISMATCH")
    if artifact.production_eligible or artifact.export_eligible:
        raise ValueError("INVALID_SCOPE")
    if artifact.source_end_pts <= artifact.source_start_pts:
        raise ValueError("INVALID_TIMING_DOMAIN")
    if artifact.mapping_state not in {"MEASURED", "NOT_OBSERVED"}:
        raise ValueError("MAPPING_STATE_INVALID")
    import json
    identity = hashlib.sha256(json.dumps({"attempt_id": attempt_id, "output": output_digest,
                                          "source": source_digest, "plan": artifact.plan_digest},
                                         sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    checks = ({"check": "source_digest", "result": "PASS"},
              {"check": "output_digest", "result": "PASS"},
              {"check": "source_output_distinct", "result": "PASS"},
              {"check": "nonproduction_scope", "result": "PASS"})
    return PreviewVerification("PASS", attempt_id, source_digest, output_digest, source_size,
                               output_size, identity, checks)


verify_real_preview = verify_preview

__all__ = ["PreviewVerification", "verify_preview", "verify_real_preview"]
