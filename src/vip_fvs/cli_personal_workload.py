"""Prepare, preview and run a personal video workload with explicit consent."""

from __future__ import annotations

import hashlib
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _write_record(output: Path, record: Any) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(record.to_canonical_bytes())
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(fd)


def _handle_personal_local_prepare_authorization(args: Any) -> int:
    from .personal_local_video import PersonalLocalConsentRecord, PersonalLocalWorkloadPreview

    preview = PersonalLocalWorkloadPreview.from_canonical_bytes(
        Path(args.preview).read_bytes(), expected_sha256=args.preview_sha256,
    )
    authorization = PersonalLocalConsentRecord.create_delegated(
        authorization_id=str(uuid.uuid4()), authorization_reference=args.authorization_reference,
        preview_sha256=preview.sha256, attempt_id=args.attempt_id,
        authorized_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    )
    _write_record(Path(args.output), authorization)
    print(json.dumps({"command": args.command, "status": "DELEGATED_AUTHORIZATION_PREPARED",
                      "authorization_id": authorization.authorization_id,
                      "authorization_reference": authorization.authorization_reference,
                      "authorization_sha256": authorization.sha256,
                      "preview_sha256": authorization.preview_sha256,
                      "attempt_id": authorization.attempt_id}, sort_keys=True, separators=(",", ":")))
    return 0


def _handle_personal_local_preview(args: Any) -> int:
    from .ordinary_v2_build import load_ordinary_v2_prepared_workload
    from .personal_local_video import (
        PersonalLocalStartupConfig, preview_personal_local_video_workload,
    )

    workload_raw = Path(args.workload).read_bytes()
    workload = load_ordinary_v2_prepared_workload(
        workload_raw, expected_workload_sha256=args.workload_sha256,
        expected_pts_timebase_evidence_sha256=args.pts_timebase_sha256,
    )
    startup_raw = Path(args.startup).read_bytes()
    startup = PersonalLocalStartupConfig.from_canonical_bytes(
        startup_raw, expected_sha256=args.startup_sha256,
    )
    preview = preview_personal_local_video_workload(
        workload=workload, artifact_root=Path(args.artifact_root), startup=startup,
        expected_workload_sha256=args.workload_sha256,
        expected_pts_timebase_evidence_sha256=args.pts_timebase_sha256,
        query=args.query, top_k=args.top_k, preview_id=args.preview_id,
        expected_startup_sha256=args.startup_sha256,
    )
    _write_record(Path(args.output), preview)
    print(json.dumps({
        "command": args.command, "status": "PREVIEW_READY", "preview_sha256": preview.sha256,
        "preview": json.loads(preview.to_canonical_bytes()),
    }, sort_keys=True, separators=(",", ":")))
    return 0


def _load_workload(args: Any):
    from .local_semantic import DirectModalityEG2Identity
    from .ordinary_v2_build import load_ordinary_v2_prepared_workload
    from .personal_local_video import (
        PersonalLocalStartupConfig, PersonalLocalWorkloadPreview,
        preview_personal_local_video_workload,
    )
    from gate0.canonical_json import canonical_bytes

    workload_raw = Path(args.workload).read_bytes()
    startup_raw = Path(args.startup).read_bytes()
    preview_raw = Path(args.preview).read_bytes()
    identity_raw = Path(args.direct_modality_identity).read_bytes()
    startup = PersonalLocalStartupConfig.from_canonical_bytes(
        startup_raw, expected_sha256=args.startup_sha256,
    )
    preview = PersonalLocalWorkloadPreview.from_canonical_bytes(
        preview_raw, expected_sha256=args.preview_sha256,
    )
    workload = load_ordinary_v2_prepared_workload(
        workload_raw, expected_workload_sha256=preview.workload_manifest_sha256,
        expected_pts_timebase_evidence_sha256=args.pts_timebase_sha256,
    )
    current_preview = preview_personal_local_video_workload(
        workload=workload, artifact_root=Path(args.artifact_root), startup=startup,
        expected_workload_sha256=preview.workload_manifest_sha256,
        expected_pts_timebase_evidence_sha256=args.pts_timebase_sha256,
        query=preview.query, top_k=preview.top_k, preview_id=preview.preview_id,
        expected_startup_sha256=args.startup_sha256,
    )
    if current_preview.sha256 != preview.sha256:
        raise ValueError("PERSONAL_LOCAL_PREVIEW_STALE_OR_MISMATCHED")
    identity_mapping = json.loads(identity_raw.decode("utf-8"))
    if canonical_bytes(identity_mapping) != identity_raw:
        raise ValueError("PERSONAL_LOCAL_DIRECT_MODALITY_IDENTITY_NONCANONICAL")
    identity = DirectModalityEG2Identity(**identity_mapping)
    return workload, startup, preview, identity


def _ask_for_confirmation(args: Any, preview: Any) -> bool:
    print(json.dumps({
        "command": args.command, "status": "AWAITING_ONE_TIME_CONFIRMATION",
        "source_identity": preview.source_identity,
        "source_revision_id": preview.source_revision_id, "source_sha256": preview.source_sha256,
        "workload_manifest_sha256": preview.workload_manifest_sha256,
        "operations": list(preview.operations), "query": preview.query, "top_k": preview.top_k,
        "destination": preview.output_root, "model_identity": preview.model_identity,
        "processor_identity": preview.processor_identity, "runtime_identity": preview.runtime_identity,
        "resource_ceilings": dict(preview.resource_ceilings),
        "retention_policy": dict(preview.retention_policy),
    }, sort_keys=True, separators=(",", ":")))
    try:
        accepted = input("Confirm this Personal Local BUILD + query workflow? [y/N] ").strip().lower()
    except EOFError:
        accepted = ""
    if accepted not in {"y", "yes"}:
        print(json.dumps({"command": args.command, "status": "CANCELLED",
                          "constructor_entries": 0}, sort_keys=True, separators=(",", ":")))
        return False
    return True


def _delegated_consent(args: Any, preview: Any):
    from .personal_local_video import PersonalLocalConsentRecord

    consent = PersonalLocalConsentRecord.from_canonical_bytes(
        Path(args.delegated_authorization_record).read_bytes(), expected_sha256=args.delegated_authorization_sha256,
    )
    consent.require_preview(preview)
    attempt_id = args.attempt_id
    if not attempt_id:
        raise ValueError("PERSONAL_LOCAL_DELEGATED_AUTHORIZATION_ATTEMPT_REQUIRED")
    consent.require_attempt(attempt_id)
    created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    authorization_mode = "DELEGATED_OWNER_AUTHORIZED"
    print(json.dumps({"command": args.command, "status": "DELEGATED_AUTHORIZATION_RECORDED",
                      "authorization_mode": authorization_mode,
                      "authorization_reference": consent.authorization_reference,
                      "authorization_id": consent.authorization_id,
                      "preview_sha256": preview.sha256}, sort_keys=True, separators=(",", ":")))
    return consent, created_at, authorization_mode


def _confirm_workload(args: Any, preview: Any):
    from .personal_local_video import PersonalLocalConsentRecord
    from gate0.canonical_json import canonical_bytes

    delegated_record = args.delegated_authorization_record
    delegated_digest = args.delegated_authorization_sha256
    if bool(delegated_record) != bool(delegated_digest):
        raise ValueError("PERSONAL_LOCAL_DELEGATED_AUTHORIZATION_PIN_REQUIRED")
    if delegated_record:
        return _delegated_consent(args, preview)
    if not _ask_for_confirmation(args, preview):
        return None
    created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    consent_payload = {
        "schema_id": PersonalLocalConsentRecord.SCHEMA_ID,
        "consent_id": str(uuid.uuid4()), "preview_sha256": preview.sha256,
        "accepted_at": created_at, "active_session_id": str(uuid.uuid4()), "accepted": True,
    }
    consent_raw = canonical_bytes(consent_payload)
    consent = PersonalLocalConsentRecord.from_canonical_bytes(
        consent_raw, expected_sha256=hashlib.sha256(consent_raw).hexdigest(),
    )
    authorization_mode = "INTERACTIVE_OWNER_CONFIRMED"
    return consent, created_at, authorization_mode


def _handle_personal_local_run(args: Any) -> int:
    from .personal_local_video import PersonalLocalConsentRecord, run_personal_local_video_workflow

    workload, startup, preview, identity = _load_workload(args)
    approval = _confirm_workload(args, preview)
    if approval is None:
        return 0
    consent, created_at, authorization_mode = approval
    attempt_id = args.attempt_id or str(uuid.uuid4())
    result, completion = run_personal_local_video_workflow(
        workload=workload, artifact_root=Path(args.artifact_root), startup=startup,
        preview=preview, consent=consent, attempt_id=attempt_id, created_at=created_at,
        direct_modality_identity=identity,
        expected_workload_sha256=preview.workload_manifest_sha256,
        expected_pts_timebase_evidence_sha256=args.pts_timebase_sha256,
        expected_startup_sha256=args.startup_sha256, expected_preview_sha256=args.preview_sha256,
        expected_consent_sha256=consent.sha256,
    )
    from .video_serving import project_personal_local_video_window_search_result

    projected_result = project_personal_local_video_window_search_result(result)
    print(json.dumps({"command": args.command, "status": "SUCCEEDED",
                      "authorization_mode": authorization_mode,
                      "authorization_reference": (consent.authorization_reference
                                                   if consent.schema_id == PersonalLocalConsentRecord.DELEGATED_SCHEMA_ID
                                                   else None),
                      "generation_id": result.generation_id, "hit_count": len(result.hits),
                      "completion_sha256": completion.sha256,
                      "attempt_id": completion.attempt_id,
                      "result_status": projected_result["status"],
                      "hits": projected_result["hits"]}, sort_keys=True, separators=(",", ":")))
    return 0
