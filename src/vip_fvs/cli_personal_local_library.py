"""Trusted local composition for the Personal Local multi-source library.

The CLI is deliberately an adapter: it verifies the published snapshot, shows
its exact source membership, and consumes an existing stable authorization.
It does not create source rights, consent, or authorization records.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Sequence

from gate0.canonical_json import canonical_bytes

from .personal_local_library_artifacts import (
    publish_library_snapshot, read_library_snapshot, verify_library_member,
)
from .personal_local_library_search import PersonalLocalLibrarySearchExecutor
from .personal_local_library_session import (
    PersonalLocalLibrarySearchSessionAuthorization,
    initialize_new_authorized_library_session,
    open_existing_authorized_library_session,
)
from .personal_local_library_snapshot import PersonalLocalLibraryPreparationBounds


def _read_regular_file(path: Path, *, max_bytes: int) -> bytes:
    if not path.is_absolute() or ".." in path.parts or not path.name:
        raise ValueError("PERSONAL_LOCAL_CLI_RECORD_PATH_INVALID")
    from .personal_local_video import _open_personal_local_directory, _read_regular_file_at
    parent_fd = _open_personal_local_directory(path.parent, create=False)
    try:
        return _read_regular_file_at(parent_fd, path.name, max_bytes=max_bytes)
    finally:
        os.close(parent_fd)


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("PERSONAL_LOCAL_CLI_DUPLICATE_JSON_KEY")
        value[key] = item
    return value


def _bounds(args: argparse.Namespace) -> PersonalLocalLibraryPreparationBounds:
    return PersonalLocalLibraryPreparationBounds(
        max_members=args.max_members,
        max_manifest_bytes=args.max_manifest_bytes,
        max_member_artifact_bytes=args.max_member_artifact_bytes,
        max_total_artifact_bytes=args.max_total_artifact_bytes,
        max_window_rows=args.max_window_rows,
        max_result_candidates=args.max_result_candidates,
        max_vector_bytes=args.max_vector_bytes,
    )


def _read_snapshot(args: argparse.Namespace):
    return read_library_snapshot(
        state_root=args.state_root,
        expected_snapshot_sha256=args.snapshot_sha256,
        preparation_bounds=_bounds(args),
    )


def _preview(snapshot, state_root: Path) -> dict[str, object]:
    root_info = state_root.stat()
    retention: list[dict[str, object]] = []
    for member in snapshot.members:
        item = member.to_dict()
        startup = item["startup_config"]
        finished = datetime.fromisoformat(item["finished_at"].replace("Z", "+00:00"))
        expires = finished + timedelta(days=startup["retention_policy"]["expires_after_days"])
        retention.append({
            "attempt_id": item["attempt_id"],
            "occurrence_id": item["occurrence_id"],
            "source_revision_id": item["source_revision_id"],
            "source_sha256": item["source_sha256"],
            "video_generation_id": item["video_generation_id"],
            "video_revision_id": item["video_revision_id"],
            "retention_expires_at": expires.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        })
    return {
        "snapshot_sha256": snapshot.sha256,
        "members": [member.to_dict() for member in snapshot.members],
        "compatibility_sha256": snapshot.compatibility.sha256,
        "state_root_path": str(state_root),
        "state_root_device": root_info.st_dev,
        "state_root_inode": root_info.st_ino,
        "direct_modality_identity_path": "",
        "direct_modality_identity_sha256": "",
        "display_members": retention,
    }


def _emit(value: object, output: object | None = None) -> None:
    if output is None:
        output = sys.stdout
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")), file=output)


def _public_preview(snapshot, preview: dict[str, object]) -> dict[str, object]:
    return {
        "snapshot_sha256": snapshot.sha256,
        "compatibility_sha256": snapshot.compatibility.sha256,
        "display_members": preview["display_members"],
    }


def _positive(name: str):
    def parse(value: str) -> int:
        try:
            number = int(value)
        except ValueError as exc:
            raise argparse.ArgumentTypeError(f"{name} must be an integer") from exc
        if number <= 0:
            raise argparse.ArgumentTypeError(f"{name} must be positive")
        return number
    return parse


def _add_snapshot_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--state-root", type=Path, required=True)
    parser.add_argument("--snapshot-sha256", required=True)
    parser.add_argument("--max-members", type=_positive("max-members"), default=16)
    parser.add_argument("--max-manifest-bytes", type=_positive("max-manifest-bytes"), default=1_048_576)
    parser.add_argument("--max-member-artifact-bytes", type=_positive("max-member-artifact-bytes"), default=2_147_483_648)
    parser.add_argument("--max-total-artifact-bytes", type=_positive("max-total-artifact-bytes"), default=8_589_934_592)
    parser.add_argument("--max-window-rows", type=_positive("max-window-rows"), default=1_000_000)
    parser.add_argument("--max-result-candidates", type=_positive("max-result-candidates"), default=1_000_000)
    parser.add_argument("--max-vector-bytes", type=_positive("max-vector-bytes"), default=4_294_967_296)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m vip_fvs.cli_personal_local_library")
    sub = parser.add_subparsers(dest="command", required=True)
    publish = sub.add_parser("publish", help="verify member records and publish a write-once snapshot")
    publish.add_argument("--state-root", type=Path, required=True)
    publish.add_argument("--members-manifest", type=Path, required=True)
    publish.add_argument("--max-members", type=_positive("max-members"), default=16)
    publish.add_argument("--max-manifest-bytes", type=_positive("max-manifest-bytes"), default=1_048_576)
    publish.add_argument("--max-member-artifact-bytes", type=_positive("max-member-artifact-bytes"), default=2_147_483_648)
    publish.add_argument("--max-total-artifact-bytes", type=_positive("max-total-artifact-bytes"), default=8_589_934_592)
    publish.add_argument("--max-window-rows", type=_positive("max-window-rows"), default=1_000_000)
    publish.add_argument("--max-result-candidates", type=_positive("max-result-candidates"), default=1_000_000)
    publish.add_argument("--max-vector-bytes", type=_positive("max-vector-bytes"), default=4_294_967_296)
    inspect = sub.add_parser("inspect", help="verify and display an immutable library snapshot")
    _add_snapshot_arguments(inspect)
    preview = sub.add_parser("preview", help="verify exact membership before authorization consumption")
    _add_snapshot_arguments(preview)
    batch_consent = sub.add_parser("batch-consent", help="confirm one immutable Personal Local batch proposal")
    batch_consent.add_argument("--proposal-record", type=Path, required=True)
    batch_consent.add_argument("--proposal-sha256", required=True)
    batch_consent.add_argument("--output", type=Path, required=True)
    batch_run = sub.add_parser("batch-run", help="execute or continue a pinned Personal Local batch")
    batch_run.add_argument("--proposal-sha256", help="legacy capability probe only")
    batch_run.add_argument("--grant-record", type=Path)
    batch_run.add_argument("--grant-sha256")
    batch_run.add_argument("--members-manifest", type=Path)
    batch_run.add_argument("--members-sha256")
    batch_run.add_argument("--max-members", type=_positive("max-members"), default=16)
    batch_run.add_argument("--max-manifest-bytes", type=_positive("max-manifest-bytes"), default=1_048_576)
    batch_run.add_argument("--max-member-artifact-bytes", type=_positive("max-member-artifact-bytes"), default=2_147_483_648)
    batch_run.add_argument("--max-total-artifact-bytes", type=_positive("max-total-artifact-bytes"), default=8_589_934_592)
    batch_run.add_argument("--max-window-rows", type=_positive("max-window-rows"), default=1_000_000)
    batch_run.add_argument("--max-result-candidates", type=_positive("max-result-candidates"), default=1_000_000)
    batch_run.add_argument("--max-vector-bytes", type=_positive("max-vector-bytes"), default=4_294_967_296)
    query = sub.add_parser("query", help="consume an existing authorization and search the shared core")
    _add_snapshot_arguments(query)
    query.add_argument("--authorization-record", type=Path, required=True)
    query.add_argument("--authorization-sha256", required=True)
    query.add_argument("--query", required=True)
    query.add_argument("--top-k", type=_positive("top-k"), default=10)
    query.add_argument("--initialize", action="store_true", help="consume a new stable authorization once")
    query.add_argument("--model-root", type=Path, required=True)
    query.add_argument("--direct-modality-identity", type=Path, required=True)
    query.add_argument("--processor-digest", required=True)
    query.add_argument("--model-revision", required=True)
    query.add_argument("--weights-sha256", required=True)
    return parser


def _batch_run_capability_refusal(proposal_sha256: str) -> int:
    """Fail closed until batch consent binding and producer events/recovery are supported."""
    if len(proposal_sha256) != 64 or any(char not in "0123456789abcdef" for char in proposal_sha256):
        _emit({
            "command": "batch-run", "status": "REFUSED",
            "error_code": "PERSONAL_LOCAL_BATCH_PROPOSAL_DIGEST_INVALID",
            "action": "Create a valid frozen proposal before checking batch capabilities.",
        })
        return 2
    _emit({
        "command": "batch-run", "status": "REFUSED",
        "proposal_sha256": proposal_sha256,
        "error_code": "PERSONAL_LOCAL_BATCH_CAPABILITY_UNAVAILABLE",
        "missing_capabilities": [
            "BATCH_CONSENT_TO_ATTEMPT_BINDING", "OBSERVED_PRODUCER_PROGRESS_EVENTS",
            "VERIFIED_PRODUCER_RESUME",
        ],
        "action": (
            "No build was started. Use the existing single-preview/single-attempt Personal Local flow "
            "for one source, or obtain an approved batch consent and producer lifecycle contract."
        ),
    })
    return 2


def _batch_consent(args: argparse.Namespace) -> int:
    from datetime import datetime, timezone
    from uuid import uuid4

    from .personal_local_video import PersonalLocalBatchGrant

    proposal_raw = _read_regular_file(args.proposal_record, max_bytes=1_048_576)
    if hashlib.sha256(proposal_raw).hexdigest() != args.proposal_sha256:
        raise ValueError("PERSONAL_LOCAL_BATCH_PROPOSAL_DIGEST_MISMATCH")
    proposal = json.loads(proposal_raw.decode("utf-8"), object_pairs_hook=_unique_object)
    fields = {"schema_id", "profile_sha256", "limits_sha256", "members"}
    if (type(proposal) is not dict or set(proposal) != fields
            or proposal["schema_id"] != "vip.personal-local.batch-proposal.v1"
            or type(proposal["members"]) is not list or not proposal["members"]):
        raise ValueError("PERSONAL_LOCAL_BATCH_PROPOSAL_INVALID")
    display = {
        "proposal_sha256": args.proposal_sha256,
        "profile_sha256": proposal["profile_sha256"], "limits_sha256": proposal["limits_sha256"],
        "members": proposal["members"],
        "continuation": "Reuse verified successful members; restart an interrupted member only under a distinct grant-bound attempt ID.",
    }
    _emit({"command": "batch-consent", "status": "AWAITING_ONE_TIME_CONFIRMATION", **display})
    try:
        accepted = input("Approve this exact Personal Local batch once? [y/N] ").strip().lower()
    except EOFError:
        accepted = ""
    if accepted not in {"y", "yes"}:
        _emit({"command": "batch-consent", "status": "CANCELLED", "proposal_sha256": args.proposal_sha256})
        return 0
    payload = {
        "schema_id": PersonalLocalBatchGrant.SCHEMA_ID, "grant_id": str(uuid4()),
        "proposal_sha256": args.proposal_sha256,
        "profile_sha256": proposal["profile_sha256"], "limits_sha256": proposal["limits_sha256"],
        "accepted_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "active_session_id": str(uuid4()), "accepted": True, "members": proposal["members"],
    }
    raw = canonical_bytes(payload)
    grant = PersonalLocalBatchGrant.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    output = args.output
    if not output.is_absolute() or ".." in output.parts:
        raise ValueError("PERSONAL_LOCAL_BATCH_GRANT_PATH_INVALID")
    output.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(grant.to_canonical_bytes())
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(fd)
    _emit({"command": "batch-consent", "status": "CONSENT_RECORDED",
           "proposal_sha256": args.proposal_sha256, "grant_sha256": grant.sha256,
           "member_count": len(grant.members)})
    return 0


def _batch_run(args: argparse.Namespace) -> int:
    from .ordinary_v2_build import load_ordinary_v2_prepared_workload
    from .personal_local_video import PersonalLocalBatchGrant, PersonalLocalStartupConfig, PersonalLocalWorkloadPreview
    from .local_semantic import DirectModalityEG2Identity

    if not all((args.grant_record, args.grant_sha256, args.members_manifest, args.members_sha256)):
        if args.proposal_sha256:
            return _batch_run_capability_refusal(args.proposal_sha256)
        raise ValueError("PERSONAL_LOCAL_BATCH_GRANT_AND_MEMBER_MANIFEST_REQUIRED")
    grant_raw = _read_regular_file(args.grant_record, max_bytes=1_048_576)
    grant = PersonalLocalBatchGrant.from_canonical_bytes(grant_raw, expected_sha256=args.grant_sha256)
    manifest_raw = _read_regular_file(args.members_manifest, max_bytes=args.max_manifest_bytes)
    if hashlib.sha256(manifest_raw).hexdigest() != args.members_sha256:
        raise ValueError("PERSONAL_LOCAL_BATCH_MEMBERS_DIGEST_MISMATCH")
    manifest = json.loads(manifest_raw.decode("utf-8"), object_pairs_hook=_unique_object)
    if (type(manifest) is not dict
            or set(manifest) != {"schema_id", "members"}
            or manifest["schema_id"] != "vip.personal-local.batch-members.v1"
            or type(manifest["members"]) is not list
            or len(manifest["members"]) != len(grant.members)):
        raise ValueError("PERSONAL_LOCAL_BATCH_MEMBERS_INVALID")
    members = []
    member_fields = {
        "startup_record", "startup_sha256", "preview_record", "preview_sha256",
        "workload_record", "workload_sha256", "pts_timebase_sha256",
        "direct_modality_identity_record", "direct_modality_identity_sha256", "artifact_root",
    }
    for item in manifest["members"]:
        if type(item) is not dict or set(item) != member_fields:
            raise ValueError("PERSONAL_LOCAL_BATCH_MEMBER_INPUT_INVALID")
        startup_raw = _read_regular_file(Path(item["startup_record"]), max_bytes=args.max_manifest_bytes)
        preview_raw = _read_regular_file(Path(item["preview_record"]), max_bytes=args.max_manifest_bytes)
        workload_raw = _read_regular_file(Path(item["workload_record"]), max_bytes=args.max_member_artifact_bytes)
        identity_raw = _read_regular_file(Path(item["direct_modality_identity_record"]), max_bytes=1_048_576)
        if (hashlib.sha256(startup_raw).hexdigest() != item["startup_sha256"]
                or hashlib.sha256(preview_raw).hexdigest() != item["preview_sha256"]
                or hashlib.sha256(workload_raw).hexdigest() != item["workload_sha256"]
                or hashlib.sha256(identity_raw).hexdigest() != item["direct_modality_identity_sha256"]
                or canonical_bytes(json.loads(identity_raw.decode("utf-8"))) != identity_raw):
            raise ValueError("PERSONAL_LOCAL_BATCH_MEMBER_RECORD_DIGEST_MISMATCH")
        startup = PersonalLocalStartupConfig.from_canonical_bytes(
            startup_raw, expected_sha256=item["startup_sha256"],
        )
        preview = PersonalLocalWorkloadPreview.from_canonical_bytes(
            preview_raw, expected_sha256=item["preview_sha256"],
        )
        workload = load_ordinary_v2_prepared_workload(
            workload_raw, expected_workload_sha256=item["workload_sha256"],
            expected_pts_timebase_evidence_sha256=item["pts_timebase_sha256"],
        )
        identity = DirectModalityEG2Identity(**json.loads(identity_raw.decode("utf-8")))
        members.append({
            "startup": startup, "startup_sha256": item["startup_sha256"],
            "preview": preview, "preview_sha256": item["preview_sha256"],
            "workload": workload, "pts_timebase_sha256": item["pts_timebase_sha256"],
            "direct_modality_identity": identity, "artifact_root": item["artifact_root"],
        })
    reopened = run_personal_local_batch(
        grant=grant, expected_grant_sha256=args.grant_sha256, members=tuple(members),
        preparation_bounds=_bounds(args), on_event=lambda event: _emit({"command": "batch-run", **event}),
    )
    _emit({"command": "batch-run", "status": "PUBLISHED_AND_REOPENED",
           "snapshot_sha256": reopened.sha256, "member_count": len(reopened.members)})
    return 0


def run_personal_local_batch(
    *, grant, expected_grant_sha256: str, members: Sequence[dict[str, object]],
    preparation_bounds: PersonalLocalLibraryPreparationBounds,
    on_event=None, _synthetic_test_runtime=None,
):
    """Continue one pinned batch through the existing Personal Local producer.

    The function accepts already prepared, digest-pinned producer inputs. It
    never asks for consent itself: the immutable batch grant is the consent
    boundary. A successful member is independently revalidated and reused;
    an interrupted member advances to its next distinct grant-authorized
    attempt. Partial batches are never published.
    """
    from datetime import datetime, timezone

    from .ordinary_v2_build import prepare_personal_local_video_inputs
    from .personal_local_video import (
        PersonalLocalAttemptRecord, PersonalLocalBatchGrant, PersonalLocalCompletionReceipt,
        PersonalLocalConsentRecord, PersonalLocalStartupConfig, PersonalLocalWorkloadPreview,
        _attempt_directory, _open_personal_local_directory, _read_regular_file_at,
        get_personal_local_attempt_state, run_personal_local_video_workflow,
    )

    if type(grant) is not PersonalLocalBatchGrant:
        raise ValueError("PERSONAL_LOCAL_BATCH_GRANT_INVALID")
    grant.validate_independently(expected_sha256=expected_grant_sha256)
    if (type(members) is not tuple or not members or len(members) != len(grant.members)
            or type(preparation_bounds) is not PersonalLocalLibraryPreparationBounds
            or on_event is not None and not callable(on_event)):
        raise ValueError("PERSONAL_LOCAL_BATCH_INPUTS_INVALID")

    preflight_profiles = []
    preflight_limits = []
    preflight_identities = []
    preflight_output_root: Path | None = None
    required = {
        "startup", "startup_sha256", "preview", "preview_sha256", "workload",
        "pts_timebase_sha256", "direct_modality_identity", "artifact_root",
    }
    for index, row in enumerate(members):
        if type(row) is not dict or set(row) != required:
            raise ValueError("PERSONAL_LOCAL_BATCH_MEMBER_INPUT_INVALID")
        startup, preview = row["startup"], row["preview"]
        if (type(startup) is not PersonalLocalStartupConfig
                or type(preview) is not PersonalLocalWorkloadPreview):
            raise ValueError("PERSONAL_LOCAL_BATCH_MEMBER_RECORD_INVALID")
        startup.validate_independently(expected_sha256=row["startup_sha256"])
        preview.validate_independently(expected_sha256=row["preview_sha256"])
        from .personal_local_video import require_personal_local_startup_matches_preview
        require_personal_local_startup_matches_preview(
            startup, preview, expected_startup_sha256=row["startup_sha256"],
            expected_preview_sha256=row["preview_sha256"],
        )
        bound = grant.members[index]
        if (bound["source_identity"] != preview.source_identity
                or bound["source_revision_id"] != preview.source_revision_id
                or bound["source_sha256"] != preview.source_sha256
                or bound["preview_sha256"] != preview.sha256):
            raise ValueError("PERSONAL_LOCAL_BATCH_ORDER_OR_SCOPE_MISMATCH")
        if startup.output_root != preview.output_root:
            raise ValueError("PERSONAL_LOCAL_BATCH_OUTPUT_ROOT_MISMATCH")
        if preflight_output_root is None:
            preflight_output_root = Path(startup.output_root)
        elif Path(startup.output_root) != preflight_output_root:
            raise ValueError("PERSONAL_LOCAL_BATCH_OUTPUT_ROOT_MISMATCH")
        spec, windows = prepare_personal_local_video_inputs(
            row["workload"], expected_workload_sha256=preview.workload_manifest_sha256,
            expected_pts_timebase_evidence_sha256=row["pts_timebase_sha256"],
            artifact_root=Path(row["artifact_root"]),
        )
        from dataclasses import replace
        from persistent_local_index.video_persistence import build_video_identity
        from .ordinary_v2_output_evidence import require_personal_local_preview_identity
        modality = preview.technical_commitments["modality_profile"]
        identity = build_video_identity(replace(
            spec, qualification_mode="PERSONAL_LOCAL",
            runtime_identity=modality["video_fingerprint"],
        ))
        require_personal_local_preview_identity(preview, identity, windows)
        preflight_identities.append(identity)
        preflight_profiles.append(dict(preview.technical_commitments["modality_profile"]))
        preflight_limits.append({
            "output_root": startup.output_root,
            "resource_ceilings": dict(startup.resource_ceilings),
            "max_wall_clock_seconds": startup.max_wall_clock_seconds,
            "encoding_budget": preview.encoding_budget,
            "retention_policy": dict(startup.retention_policy),
        })
    if len({hashlib.sha256(canonical_bytes(value)).hexdigest() for value in preflight_profiles}) != 1:
        raise ValueError("PERSONAL_LOCAL_BATCH_PROFILE_MISMATCH")
    if (hashlib.sha256(canonical_bytes(preflight_profiles[0])).hexdigest() != grant.profile_sha256
            or hashlib.sha256(canonical_bytes(preflight_limits)).hexdigest() != grant.limits_sha256):
        raise ValueError("PERSONAL_LOCAL_BATCH_PROFILE_OR_LIMITS_GRANT_MISMATCH")
    proposal = {
        "schema_id": "vip.personal-local.batch-proposal.v1",
        "profile_sha256": grant.profile_sha256,
        "limits_sha256": grant.limits_sha256,
        "members": [dict(member) for member in grant.members],
    }
    if hashlib.sha256(canonical_bytes(proposal)).hexdigest() != grant.proposal_sha256:
        raise ValueError("PERSONAL_LOCAL_BATCH_PROPOSAL_DIGEST_MISMATCH")

    accepted_members = []
    compatibility = None
    state_root: Path | None = None
    for index, row in enumerate(members):
        required = {
            "startup", "startup_sha256", "preview", "preview_sha256", "workload",
            "pts_timebase_sha256", "direct_modality_identity", "artifact_root",
        }
        if type(row) is not dict or set(row) != required:
            raise ValueError("PERSONAL_LOCAL_BATCH_MEMBER_INPUT_INVALID")
        startup, preview = row["startup"], row["preview"]
        if (type(startup) is not PersonalLocalStartupConfig
                or type(preview) is not PersonalLocalWorkloadPreview):
            raise ValueError("PERSONAL_LOCAL_BATCH_MEMBER_RECORD_INVALID")
        startup.validate_independently(expected_sha256=row["startup_sha256"])
        preview.validate_independently(expected_sha256=row["preview_sha256"])
        bound = next((member for member in grant.members
                      if member["source_identity"] == preview.source_identity
                      and member["source_revision_id"] == preview.source_revision_id
                      and member["source_sha256"] == preview.source_sha256
                      and member["preview_sha256"] == preview.sha256), None)
        if bound is None:
            raise ValueError("PERSONAL_LOCAL_BATCH_SCOPE_MISMATCH")
        if dict(bound) != dict(grant.members[index]):
            raise ValueError("PERSONAL_LOCAL_BATCH_ORDER_MISMATCH")
        if state_root is None:
            state_root = Path(startup.output_root)
        elif Path(startup.output_root) != state_root:
            raise ValueError("PERSONAL_LOCAL_BATCH_OUTPUT_ROOT_MISMATCH")

        identity = preflight_identities[index]
        if startup.output_root != preview.output_root:
            raise ValueError("PERSONAL_LOCAL_BATCH_OUTPUT_ROOT_MISMATCH")

        selected = None
        verified_reuse = None
        consumed_encodings = 0
        for attempt_id in bound["attempt_ids"]:
            consent = grant.derive_member_consent(
                preview=preview, attempt_id=attempt_id, authorized_at=grant.accepted_at,
            )
            attempt_dir = _attempt_directory(startup, attempt_id)
            if not attempt_dir.exists():
                selected = attempt_id
                break
            fd = _open_personal_local_directory(attempt_dir, create=False)
            try:
                reservation_raw = _read_regular_file_at(fd, "reservation.json")
            finally:
                import os
                os.close(fd)
            reservation = PersonalLocalAttemptRecord.from_canonical_bytes(
                reservation_raw, expected_sha256=hashlib.sha256(reservation_raw).hexdigest(),
            )
            if (reservation.consent_sha256 != consent.sha256
                    or reservation.preview_sha256 != preview.sha256):
                raise ValueError("PERSONAL_LOCAL_BATCH_ATTEMPT_GRANT_MISMATCH")
            state = get_personal_local_attempt_state(
                startup=startup, attempt_id=attempt_id,
                expected_startup_sha256=row["startup_sha256"],
                expected_attempt_sha256=reservation.sha256,
            )
            if state == "RESERVED":
                raise ValueError("PERSONAL_LOCAL_BATCH_ATTEMPT_STATE_UNRESOLVED")
            if state == "SUCCEEDED":
                fd = _open_personal_local_directory(attempt_dir, create=False)
                try:
                    completion_raw = _read_regular_file_at(fd, "completion.json")
                finally:
                    import os
                    os.close(fd)
                completion = PersonalLocalCompletionReceipt.from_canonical_bytes(
                    completion_raw, expected_sha256=hashlib.sha256(completion_raw).hexdigest(),
                )
                consumed_encodings += (completion.execution_accounting["build_encoding_attempts"]
                                       + completion.execution_accounting["query_encoding_attempts"])
                if consumed_encodings > preview.encoding_budget:
                    raise ValueError("PERSONAL_LOCAL_BATCH_ENCODING_BUDGET_EXCEEDED")
                member, found_compatibility = verify_library_member(
                    state_root=state_root, generation_id=identity.video_generation_id,
                    revision_id=identity.video_revision_id,
                    startup_raw=startup.to_canonical_bytes(), expected_startup_sha256=startup.sha256,
                    completion_raw=completion_raw, expected_completion_sha256=completion.sha256,
                    attempt_id=attempt_id, expected_reservation_sha256=reservation.sha256,
                    preparation_bounds=preparation_bounds,
                )
                if compatibility is not None and compatibility != found_compatibility:
                    raise ValueError("LIBRARY_MEMBER_COMPATIBILITY_MISMATCH")
                compatibility = found_compatibility
                verified_reuse = member
                if on_event is not None:
                    on_event({"event": "MEMBER_REUSED", "source_identity": preview.source_identity,
                              "source_revision_id": preview.source_revision_id,
                              "attempt_id": attempt_id, "phase": "BATCH"})
                break
            if state in {"FAILED", "INTERRUPTED"}:
                fd = _open_personal_local_directory(attempt_dir, create=False)
                try:
                    failure_raw = _read_regular_file_at(fd, "failure.json")
                finally:
                    import os
                    os.close(fd)
                failure = json.loads(failure_raw.decode("utf-8"), object_pairs_hook=_unique_object)
                if (type(failure) is not dict or set(failure) != {
                        "schema_id", "attempt_id", "reservation_sha256", "failure_phase",
                        "failure_code", "execution_accounting"}
                        or canonical_bytes(failure) != failure_raw
                        or failure["schema_id"] != "vip.personal-local.failure.v1"
                        or failure["attempt_id"] != attempt_id
                        or failure["reservation_sha256"] != reservation.sha256
                        or (failure["failure_phase"], failure["failure_code"]) not in {
                            ("PRODUCER", state),
                            ("PUBLIC_RESULT_PROJECTION", "PUBLIC_RESULT_PROJECTION_REJECTED"),
                        }):
                    raise ValueError("PERSONAL_LOCAL_BATCH_FAILURE_EVIDENCE_INVALID")
                accounting = failure["execution_accounting"]
                accounting_fields = {
                    "physical_constructor_entries", "build_encoding_attempts", "build_encoding_successes",
                    "query_encoding_attempts", "query_encoding_successes", "persisted_window_count",
                    "elapsed_wall_clock_ms",
                }
                if (type(accounting) is not dict or set(accounting) != accounting_fields
                        or any(type(value) is not int or value < 0 for value in accounting.values())
                        or accounting["build_encoding_successes"] > accounting["build_encoding_attempts"]
                        or accounting["query_encoding_successes"] > accounting["query_encoding_attempts"]):
                    raise ValueError("PERSONAL_LOCAL_BATCH_FAILURE_ACCOUNTING_INVALID")
                consumed_encodings += accounting["build_encoding_attempts"] + accounting["query_encoding_attempts"]
                if consumed_encodings > preview.encoding_budget:
                    raise ValueError("PERSONAL_LOCAL_BATCH_ENCODING_BUDGET_EXCEEDED")

        if verified_reuse is not None:
            accepted_members.append(verified_reuse)
            continue
        if selected is None:
            raise ValueError("PERSONAL_LOCAL_BATCH_ATTEMPT_LIMIT_EXHAUSTED")
        required_remaining = len(preflight_identities[len(accepted_members)].expected_coverage) + 1
        if consumed_encodings + required_remaining > preview.encoding_budget:
            raise ValueError("PERSONAL_LOCAL_BATCH_ENCODING_BUDGET_EXCEEDED")

        consent = grant.derive_member_consent(
            preview=preview, attempt_id=selected, authorized_at=grant.accepted_at,
        )
        created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        producer_event = None
        if on_event is not None:
            def producer_event(event, *, expected_source=preview.source_identity,
                               expected_revision=preview.source_revision_id,
                               expected_attempt=selected):
                if (event.get("source_identity") != expected_source
                        or event.get("source_revision_id") != expected_revision
                        or event.get("attempt_id") != expected_attempt):
                    raise ValueError("PERSONAL_LOCAL_BATCH_PRODUCER_EVENT_BINDING_MISMATCH")
                on_event(event)

        _result, completion = run_personal_local_video_workflow(
            workload=row["workload"], artifact_root=Path(row["artifact_root"]), startup=startup,
            preview=preview, consent=consent, attempt_id=selected, created_at=created_at,
            direct_modality_identity=row["direct_modality_identity"],
            expected_workload_sha256=preview.workload_manifest_sha256,
            expected_pts_timebase_evidence_sha256=row["pts_timebase_sha256"],
            expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
            expected_consent_sha256=consent.sha256, on_event=producer_event,
            _synthetic_test_runtime=_synthetic_test_runtime,
        )
        attempt_dir = _attempt_directory(startup, selected)
        fd = _open_personal_local_directory(attempt_dir, create=False)
        try:
            reservation_raw = _read_regular_file_at(fd, "reservation.json")
            completion_raw = _read_regular_file_at(fd, "completion.json")
        finally:
            import os
            os.close(fd)
        reservation = PersonalLocalAttemptRecord.from_canonical_bytes(
            reservation_raw, expected_sha256=hashlib.sha256(reservation_raw).hexdigest(),
        )
        if completion.sha256 != hashlib.sha256(completion_raw).hexdigest():
            raise ValueError("PERSONAL_LOCAL_BATCH_COMPLETION_READBACK_MISMATCH")
        member, found_compatibility = verify_library_member(
            state_root=state_root, generation_id=identity.video_generation_id,
            revision_id=identity.video_revision_id,
            startup_raw=startup.to_canonical_bytes(), expected_startup_sha256=startup.sha256,
            completion_raw=completion_raw, expected_completion_sha256=completion.sha256,
            attempt_id=selected, expected_reservation_sha256=reservation.sha256,
            preparation_bounds=preparation_bounds,
        )
        if compatibility is not None and compatibility != found_compatibility:
            raise ValueError("LIBRARY_MEMBER_COMPATIBILITY_MISMATCH")
        compatibility = found_compatibility
        accepted_members.append(member)

    if state_root is None or compatibility is None or len(accepted_members) != len(grant.members):
        raise ValueError("PERSONAL_LOCAL_BATCH_INCOMPLETE")
    snapshot = publish_library_snapshot(
        state_root=state_root, members=tuple(accepted_members), compatibility=compatibility,
        preparation_bounds=preparation_bounds,
    )
    reopened = read_library_snapshot(
        state_root=state_root, expected_snapshot_sha256=snapshot.sha256,
        preparation_bounds=preparation_bounds,
    )
    return reopened


def _publish(args: argparse.Namespace) -> int:
    manifest_raw = _read_regular_file(args.members_manifest, max_bytes=args.max_manifest_bytes)
    manifest = json.loads(manifest_raw.decode("utf-8"), object_pairs_hook=_unique_object)
    if (type(manifest) is not dict or set(manifest) != {"schema_id", "members"}
            or manifest["schema_id"] != "vip.personal-local.library-member-inputs.v1"
            or type(manifest["members"]) is not list or not manifest["members"]
            or len(manifest["members"]) > args.max_members):
        raise ValueError("LIBRARY_MEMBER_INPUTS_INVALID")
    bounds = _bounds(args)
    members = []
    compatibility = None
    fields = {
        "generation_id", "revision_id", "startup_record", "startup_sha256",
        "completion_record", "completion_sha256", "attempt_id", "reservation_sha256",
    }
    for entry in manifest["members"]:
        if type(entry) is not dict or set(entry) != fields:
            raise ValueError("LIBRARY_MEMBER_INPUTS_INVALID")
        member, found_compatibility = verify_library_member(
            state_root=args.state_root,
            generation_id=entry["generation_id"], revision_id=entry["revision_id"],
            startup_raw=_read_regular_file(Path(entry["startup_record"]), max_bytes=args.max_manifest_bytes),
            expected_startup_sha256=entry["startup_sha256"],
            completion_raw=_read_regular_file(Path(entry["completion_record"]), max_bytes=args.max_manifest_bytes),
            expected_completion_sha256=entry["completion_sha256"],
            attempt_id=entry["attempt_id"], expected_reservation_sha256=entry["reservation_sha256"],
            preparation_bounds=bounds,
        )
        if compatibility is not None and found_compatibility != compatibility:
            raise ValueError("LIBRARY_MEMBER_COMPATIBILITY_MISMATCH")
        compatibility = found_compatibility
        members.append(member)
    snapshot = publish_library_snapshot(
        state_root=args.state_root, members=tuple(members), compatibility=compatibility,
        preparation_bounds=bounds,
    )
    _emit({"snapshot_sha256": snapshot.sha256, "member_count": len(snapshot.members)})
    return 0


def _run_query(args: argparse.Namespace, snapshot, preview: dict[str, object]) -> int:
    raw = _read_regular_file(args.authorization_record, max_bytes=1_048_576)
    digest = hashlib.sha256(raw).hexdigest()
    if digest != args.authorization_sha256:
        raise ValueError("LIBRARY_AUTHORIZATION_DIGEST_MISMATCH")
    authorization = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        raw, expected_sha256=digest,
    )
    value = authorization.to_dict()
    identity_raw = _read_regular_file(args.direct_modality_identity, max_bytes=1_048_576)
    identity_digest = hashlib.sha256(identity_raw).hexdigest()
    if (value["snapshot_sha256"] != snapshot.sha256
            or value["members"] != preview["members"]
            or value["compatibility_sha256"] != snapshot.compatibility.sha256
            or value["state_root_path"] != str(args.state_root)
            or value["state_root_device"] != preview["state_root_device"]
            or value["state_root_inode"] != preview["state_root_inode"]
            or value["direct_modality_identity_path"] != str(args.direct_modality_identity)
            or value["direct_modality_identity_sha256"] != identity_digest):
        raise ValueError("LIBRARY_AUTHORIZATION_PREVIEW_MISMATCH")
    trusted_preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    if args.initialize:
        session = initialize_new_authorized_library_session(
            trusted_local_preview=trusted_preview, stable_authorization_record=raw,
            expected_authorization_sha256=digest,
        )
    else:
        session = open_existing_authorized_library_session(
            stable_authorization_record=raw, expected_authorization_sha256=digest,
        )
    try:
        from .local_semantic import DirectModalityEG2Identity
        identity_value = json.loads(identity_raw.decode("utf-8"), object_pairs_hook=_unique_object)
        if type(identity_value) is not dict:
            raise ValueError("EG2_DIRECT_MODALITY_IDENTITY_REQUIRED")
        identity = DirectModalityEG2Identity(**identity_value)
        if canonical_bytes(identity.canonical_record()) != identity_raw:
            raise ValueError("EG2_DIRECT_MODALITY_IDENTITY_NONCANONICAL")
        request = {
            "model_root": args.model_root,
            "model_revision": args.model_revision,
            "weights_sha256": args.weights_sha256,
            "processor_digest": args.processor_digest,
            "direct_modality_identity": identity,
        }
        executor = PersonalLocalLibrarySearchExecutor(
            state_root=args.state_root, loader_request=request,
        )
        result = session.execute_authorized_query(args.query, top_k=args.top_k, executor=executor)
        _emit({
            "query_id": result.query_id, "snapshot_sha256": result.snapshot_sha256,
            "query_sha256": result.query_sha256,
            "compatibility_sha256": result.compatibility_sha256,
            "hits": [
                {"rank": hit.rank, "score": hit.score, "generation_id": hit.generation_id,
                 "revision_id": hit.revision_id, "row_id": hit.row_id,
                 "expected_ordinal": hit.expected_ordinal,
                 "window_fingerprint": hit.window_fingerprint,
                 "occurrence_id": hit.occurrence_id, "source_revision_id": hit.source_revision_id,
                 "source_sha256": hit.source_sha256, "stream_index": hit.stream_index,
                 "start_pts": hit.start_pts, "end_pts_exclusive": hit.end_pts_exclusive,
                 "timebase_num": hit.timebase_num, "timebase_den": hit.timebase_den,
                 "processor_receipt": dict(hit.processor_receipt), "policy": dict(hit.policy),
                 "evidence_class": hit.evidence_class, "binding_eligible": hit.binding_eligible}
                for hit in result.hits
            ],
        })
        return 0
    finally:
        session.close()


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "batch-consent":
            return _batch_consent(args)
        if args.command == "batch-run":
            return _batch_run(args)
        if args.command == "publish":
            return _publish(args)
        snapshot = _read_snapshot(args)
        preview = _preview(snapshot, args.state_root)
        if args.command == "inspect":
            _emit(_public_preview(snapshot, preview))
            return 0
        if args.command == "preview":
            _emit(_public_preview(snapshot, preview))
            return 0
        return _run_query(args, snapshot, preview)
    except (OSError, ValueError, TypeError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover - module entrypoint
    raise SystemExit(main())
