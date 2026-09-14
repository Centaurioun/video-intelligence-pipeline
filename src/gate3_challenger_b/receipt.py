"""Receipt-side binding checks for persisted measurement and verifier evidence."""
from __future__ import annotations


def _named_input_digests(values) -> set[str]:
    out: set[str] = set()
    for value in values or []:
        if isinstance(value, str):
            out.add(value)
        elif isinstance(value, dict):
            for key in ("sha256", "source_bytes_sha256", "digest"):
                if isinstance(value.get(key), str):
                    out.add(value[key])
    return out


def bind_receipt_evidence(*, verifier_report: dict, measurement: dict,
                          subject_ref: str, source_digest: str) -> tuple[bool, list[str]]:
    """Fail closed unless verifier, byte digest, subject and stream identity all bind."""
    errors: list[str] = []
    if verifier_report.get("mandatory_checks_passed") is not True:
        errors.append("VERIFIER_MANDATORY_CHECKS_NOT_PASS")
    verifier_entry = verifier_report.get("verifier_entry_point_id")
    producer_entries = verifier_report.get("producing_entry_point_ids")
    if (not isinstance(verifier_entry, str) or not verifier_entry
            or not isinstance(producer_entries, list)
            or any(not isinstance(v, str) or not v for v in producer_entries)):
        errors.append("VERIFIER_ENTRY_POINT_BINDING_MALFORMED")
    elif verifier_entry in producer_entries:
        errors.append("VERIFIER_ENTRY_POINT_NOT_DISTINCT")
    att = verifier_report.get("attestation")
    if not isinstance(att, dict):
        return False, errors + ["VERIFIER_ATTESTATION_MISSING"]
    if att.get("agreement") != "AGREE":
        errors.append("VERIFIER_AGREEMENT_NOT_AGREE")
    if att.get("independent_of_producer") is not True:
        errors.append("VERIFIER_NOT_INDEPENDENT")
    if subject_ref not in (att.get("subject_assertion_refs") or []):
        errors.append("SUBJECT_NOT_ATTESTED")
    measured_digest = measurement.get("source_bytes_sha256")
    if measured_digest != source_digest:
        errors.append("MEASUREMENT_DIGEST_MISMATCH")
    if source_digest not in _named_input_digests(att.get("named_inputs")):
        errors.append("SOURCE_DIGEST_NOT_NAMED_BY_ATTESTATION")
    matching = [o for o in (att.get("observations") or [])
                if isinstance(o, dict) and o.get("refinement_id") == subject_ref]
    if not matching:
        errors.append("SUBJECT_OBSERVATION_MISSING")
    else:
        for obs in matching:
            if obs.get("measured_source_digest") != measured_digest:
                errors.append("ATTESTATION_DIGEST_DISAGREES_WITH_MEASUREMENT")
            if obs.get("measured_stream_index") != measurement.get("stream_index"):
                errors.append("MEASUREMENT_STREAM_INDEX_DISAGREES_WITH_ATTESTATION")
    return not errors, errors
