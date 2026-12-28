"""Command-line entry point for the local functional vertical slice."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from .human_decision import load_human_decision
from ._cli_error_contract import StructuredRefusalError, format_cli_error_envelope
from ._query_v2_contract import (
    build_query_result_v2,
    normalize_local_hit_to_candidate,
    preview_cli_status,
)
from .corpus_admission import (AdmissionBinding, CorpusAdmissionError,
                               SyntheticPreflightContext, require_synthetic_preflight)
from .cli_admission import load_cli_synthetic_preflight as _load_cli_synthetic_preflight_impl
from .cli_multi_source import index_multi_product as _index_multi_product
from .real_plan import build_fixture_plan_artifacts, build_real_edit_plan, save_real_plan
from .real_receipt import (build_decision_receipt, build_preparation_receipt,
                           load_real_receipt, save_real_receipt)
from .real_source_service import RealSourceRequest, prepare_real_source
from .cli_inputs import (
    _cli_metadata_filter, _load_preview_authorization, _validate_cli_dir_nofollow,
    _validate_cli_input_file_nofollow, eg2_startup, load_image_startup,
    load_visual_candidates, single_preview_binding, use_discovery,
)
from .cli_results import (
    _align_local_hit_metadata, _discovery_response, _emit_personal_hits, _emit_product_result,
    _parse_product_cli_error as _parse_product_cli_error, encode_visual_response,
    emit_command_error, run_reference_command,
)
from .cli_personal_workload import (
    _handle_personal_local_prepare_authorization, _handle_personal_local_preview, _handle_personal_local_run,
)
from .cli_parser import _parser, validate_point_profile, validate_video_profile
from .review_bundle import load_review_bundle


def _load_cli_synthetic_preflight(args: Any):
    return _load_cli_synthetic_preflight_impl(
        args, load_preview_authorization=_load_preview_authorization,
    )


def _cli_preview_status(receipt_status: str) -> str:
    """Map sealed preview receipt status to CLI summary status without coercing BLOCKED."""
    if receipt_status == "SUCCEEDED":
        return "PASS"
    if receipt_status == "BLOCKED":
        return "BLOCKED"
    return "FAIL"


def _check_preview_binding(binding: AdmissionBinding, authorization, source: Path, output_root: Path) -> None:
    if not isinstance(binding.authorization, Mapping):
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    identity = (binding.revision_id, binding.source_sha256, binding.locator)
    if identity != (authorization.source_revision_id, authorization.source_sha256, str(source)):
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    expected = {
        "source_revision_id": binding.revision_id,
        "source_sha256": binding.source_sha256,
        "output_root": str(output_root),
    }
    for field, value in expected.items():
        if binding.authorization.get(field, value) != value:
            raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")


def _check_preview_preflight(synthetic_preflight, admission_bindings, authorization, artifacts, source, output_root) -> None:
    binding = single_preview_binding(synthetic_preflight, admission_bindings)
    try:
        preview_authorization_digest = authorization.compute_digest()
    except (AttributeError, TypeError, ValueError) as exc:
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID") from exc
    if authorization.record_digest != preview_authorization_digest:
        raise CorpusAdmissionError("CORPUS_SEPARATION_ATTESTATION_DIGEST_MISMATCH")
    require_synthetic_preflight(
        synthetic_preflight, bindings=admission_bindings,
        operation="local_preview.render_preview", output_root=output_root,
        plan_digest=artifacts.plan.digest,
        preview_authorization_digest=preview_authorization_digest,
    )
    _check_preview_binding(binding, authorization, source, output_root)


def _preview_real(
    args: Any, *, synthetic_preflight: SyntheticPreflightContext | None = None,
    admission_bindings: Sequence[AdmissionBinding] | None = None,
) -> dict[str, Any]:
    """Run the explicitly authorized local REAL preview chain."""
    from ._preview_auth_io import seal_preview_evidence_pair
    from .local_preview import LocalPreviewAdapter
    from .real_plan import load_real_plan
    from .real_preview_qc import TechnicalQC
    from .real_preview_receipt import build_real_preview_receipt, save_real_preview_receipt
    from .real_preview_verifier import verify_preview

    plan_path = Path(args.plan).resolve()
    source = Path(args.source).resolve()
    output_root = Path(args.output_root).resolve()
    artifacts = load_real_plan(plan_path)
    # A non-REAL plan must never reach the REAL renderer/verifier/QC: that would
    # materialize MEASURED-looking REAL preview evidence for non-real editorial authority.
    if artifacts.plan.plan_scope != "REAL":
        raise ValueError("PLAN_SCOPE_MISMATCH: preview-real requires a REAL plan; got "
                         f"{artifacts.plan.plan_scope}")
    authorization = _load_preview_authorization(Path(args.authorization), output_root=output_root)
    if authorization.output_root != output_root:
        raise ValueError("preview authorization output root mismatch")
    if synthetic_preflight is not None or admission_bindings is not None:
        _check_preview_preflight(synthetic_preflight, admission_bindings, authorization, artifacts, source, output_root)
    preview_kwargs = {
        "authorization": authorization, "source_path": source, "output_root": output_root,
        "ffprobe_executable": Path(args.ffprobe_executable).resolve(),
        "ffmpeg_executable": Path(args.ffmpeg_executable).resolve(),
        "producer_attempt_id": f"{args.attempt_id}:producer",
    }
    if synthetic_preflight is None:
        artifact = LocalPreviewAdapter().render_preview(artifacts, **preview_kwargs)
    else:
        artifact = LocalPreviewAdapter().render_preview(
            artifacts, **preview_kwargs, synthetic_opt_in=True,
            synthetic_preflight=synthetic_preflight,
            synthetic_binding=(admission_bindings[0]
                               if admission_bindings and len(admission_bindings) == 1 else None),
        )
    verification = verify_preview(
        artifact, source_path=source, attempt_id=args.attempt_id,
        plan_artifacts=artifacts, authorization=authorization,
        probe_runner=subprocess.run,
        source_probe_runner=subprocess.run,
        strict_artifact_digests=True,
    )
    verifier = verification.to_record()
    qc_report = TechnicalQC.evaluate(verification)
    qc = qc_report.to_record()
    verifier_path, qc_path = seal_preview_evidence_pair(verifier, qc, output_root=output_root)
    receipt = build_real_preview_receipt(plan_artifacts=artifacts, authorization=authorization,
                                         preview=artifact, verifier=verifier, technical_qc=qc,
                                         run_id=args.run_id, attempt_id=args.attempt_id,
                                         plan_ref=str(plan_path), verifier_ref=str(verifier_path),
                                         technical_qc_ref=str(qc_path))
    receipt_path = save_real_preview_receipt(receipt, Path(args.receipt_path).resolve()
                                             if args.receipt_path else output_root / "preview-receipt.json",
                                             authorized_output_root=output_root)
    status = preview_cli_status(receipt.record["status"], verification.status, qc_report.status)
    return {"scope": receipt.record["scope"], "status": status, "receipt_path": str(receipt_path),
            "receipt_digest": receipt.record_digest, "preview_path": str(artifact.output_path),
            "verifier_status": verification.status, "technical_qc_status": qc_report.status}


_FIXTURE_SEALED_ARTIFACTS = ("plan.json", "authorization.json", "refinement.json",
                             "verifier.json", "technical-qc.json", "preview-receipt.json")
_FIXTURE_REAL_MODE_FLAGS = ("pilot_authorization", "model_root", "model_identity",
                            "model_revision", "weights_sha256", "source_snapshot_root",
                            "max_source_bytes", "max_store_bytes", "device")


def _canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _canonical_sha256(value: Any) -> str:
    return hashlib.sha256(_canonical_json_bytes(value)).hexdigest()


def _write_fixture_json(path: Path, value: Any) -> None:
    """Publish one canonical JSON artifact without overwriting an existing one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        handle = path.open("x", encoding="utf-8")
    except FileExistsError as exc:
        raise ValueError(f"OUTPUT_EXISTS: {path}") from exc
    with handle:
        handle.write(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                ensure_ascii=False, allow_nan=False) + "\n")


def _json_ready(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (list, tuple)):
        return [_json_ready(item) for item in value]
    if isinstance(value, Mapping):
        return {str(key): _json_ready(item) for key, item in value.items()}
    if hasattr(value, "__dataclass_fields__"):
        return {name: _json_ready(getattr(value, name)) for name in value.__dataclass_fields__}
    return value


def _fixture_grant_source(source: Path, grant: Any) -> None:
    """Bind explicit synthetic grant bytes to the generated source before probing."""
    try:
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        size = source.stat().st_size
    except OSError as exc:
        raise ValueError("FIXTURE_PROVENANCE_REQUIRED") from exc
    if digest != grant.source_sha256 or size != grant.source_byte_count:
        raise ValueError("SYNTHETIC_FIXTURE_GRANT_SOURCE_MISMATCH")


def _fixture_provenance(source: Path, provenance: Path) -> None:
    """Preserve the existing generated-media provenance contract for fixture preview."""
    try:
        raw = provenance.read_bytes()
        payload = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, TypeError) as exc:
        raise ValueError("FIXTURE_PROVENANCE_REQUIRED: generated-media provenance sidecar "
                         "is missing, unreadable or not JSON") from exc
    if not isinstance(payload, dict) or set(payload) != {"source_kind", "sha256", "generator"}:
        raise ValueError("FIXTURE_PROVENANCE_REQUIRED: provenance sidecar shape is invalid")
    kind = payload["source_kind"]
    recorded_sha = payload["sha256"]
    generator = payload["generator"]
    if (not isinstance(kind, str) or not isinstance(recorded_sha, str)
            or not isinstance(generator, str) or not generator.strip()):
        raise ValueError("FIXTURE_PROVENANCE_REQUIRED: provenance sidecar values are invalid")
    canonical = _canonical_json_bytes(payload)
    if raw not in (canonical, canonical + b"\n"):
        raise ValueError("FIXTURE_PROVENANCE_REQUIRED: provenance sidecar must be canonical JSON")
    if kind != "synthetic":
        raise ValueError("FIXTURE_PROVENANCE_MISMATCH: provenance source_kind must be synthetic")
    if recorded_sha != hashlib.sha256(source.read_bytes()).hexdigest():
        raise ValueError("FIXTURE_PROVENANCE_MISMATCH: provenance sha256 does not match the source bytes")


def _probe_synthetic_analysis_source(args: Any, source: Path, *, source_locator: str) -> Any:
    """Measure only an explicitly generated synthetic source with FFprobe."""
    from .real_source_probe import probe_real_source

    return probe_real_source(
        source,
        executable=Path(args.ffprobe_executable).resolve(),
        selected_stream_index=args.selected_stream_index,
        source_revision_id=args.source_revision_id,
        policy_identity="vip-fvs-analyze-local-synthetic-v1",
        run_dir=Path(args.output_root).resolve() / ".probe",
        source_locator=source_locator,
    )


def _run_core_analysis(args: Any, runtime: Any, probe_binding: Any, grant: Any, snapshot: Any) -> Any:
    from .core_analysis import CoreAnalysisRequest, analyze_local_video
    from .semantic_index import PersistentLocalSemanticIndexEngine

    return analyze_local_video(CoreAnalysisRequest(
        source_path=Path(args.source).expanduser().absolute(), query=args.query,
        index_root=Path(args.index_root), output_root=Path(args.output_root),
        report_path=Path(args.report_path), attempt_id=args.attempt_id,
        source_revision_id=args.source_revision_id, runtime=runtime,
        semantic_space=runtime.semantic_space, engine=PersistentLocalSemanticIndexEngine(),
        selected_stream_index=args.selected_stream_index, top_k=args.top_k,
        real_mode=False, probe_binding=probe_binding,
        fixture_grant=grant, fixture_grant_path=Path(args.provenance) if args.provenance else None,
        source_snapshot=snapshot,
    ))


def _probe_real_analysis_source(
    args: Any,
    source: Path,
    *,
    source_locator: str,
    selected_stream_index: int | None = None,
) -> Any:
    """Measure an authorized real source with FFprobe."""
    from .real_source_probe import probe_real_source

    resolved_stream = args.selected_stream_index if selected_stream_index is None else selected_stream_index
    return probe_real_source(
        source,
        executable=Path(args.ffprobe_executable).resolve(),
        selected_stream_index=resolved_stream,
        source_revision_id=args.source_revision_id,
        policy_identity="vip-fvs-analyze-local-real-v1",
        run_dir=Path(args.output_root).resolve() / ".probe",
        source_locator=source_locator,
    )


def _run_real_core_analysis(
    args: Any,
    runtime: Any,
    probe_binding: Any,
    auth: Any,
    snapshot: Any,
    *,
    selected_stream_index: int | None = None,
) -> Any:
    from .core_analysis import CoreAnalysisRequest, analyze_local_video
    from .semantic_index import PersistentLocalSemanticIndexEngine

    resolved_stream = args.selected_stream_index if selected_stream_index is None else selected_stream_index
    return analyze_local_video(CoreAnalysisRequest(
        source_path=Path(args.source).expanduser().absolute(),
        query=args.query,
        index_root=Path(args.index_root),
        output_root=Path(args.output_root),
        report_path=Path(args.report_path),
        attempt_id=args.attempt_id,
        source_revision_id=args.source_revision_id,
        runtime=runtime,
        semantic_space=runtime.semantic_space,
        engine=PersistentLocalSemanticIndexEngine(),
        selected_stream_index=resolved_stream,
        top_k=args.top_k,
        real_mode=True,
        probe_binding=probe_binding,
        fixture_grant=None,
        fixture_grant_path=None,
        source_snapshot=snapshot,
        authorization=auth,
        authorization_path=Path(args.authorization) if args.authorization else None,
        model_root=Path(args.model_root) if args.model_root else None,
    ))


def _write_fixture_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        handle = path.open("xb")
    except FileExistsError as exc:
        raise ValueError(f"OUTPUT_EXISTS: {path}") from exc
    with handle:
        handle.write(data)


def _fixture_source_probe(source: Path, ffprobe: Path) -> dict[str, Any]:
    """Measure the generated source frames/packets with the real ffprobe binary."""
    argv = [str(ffprobe), "-v", "error", "-of", "json", "-show_streams",
            "-show_format", "-show_frames", str(source)]
    completed = subprocess.run(argv, shell=False, capture_output=True, timeout=60.0)
    if completed.returncode != 0:
        raise ValueError("FIXTURE_SOURCE_PROBE_FAILED: ffprobe exited "
                         f"{completed.returncode}: {completed.stderr.decode('utf-8', 'replace')[:200]}")
    try:
        payload = json.loads(completed.stdout.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise ValueError("FIXTURE_SOURCE_PROBE_FAILED: ffprobe output is not JSON") from exc
    if not isinstance(payload, dict) or not payload.get("frames"):
        raise ValueError("FIXTURE_SOURCE_PROBE_FAILED: ffprobe reported no measured frames")
    return payload


def _fixture_measured_pts(probe_json: Mapping[str, Any], stream_index: int) -> list[int]:
    pts: set[int] = set()
    for frame in probe_json.get("frames", []) or []:
        if not isinstance(frame, Mapping):
            continue
        try:
            if int(frame.get("stream_index", -1)) != stream_index:
                continue
        except (TypeError, ValueError):
            continue
        for key in ("best_effort_timestamp", "pts", "pkt_pts"):
            try:
                pts.add(int(frame.get(key)))
            except (TypeError, ValueError):
                continue
    return sorted(pts)


def _preview_fixture(args: Any) -> dict[str, Any]:
    """Run the generated-synthetic fixture preview chain end to end.

    Every artifact this command emits is non-production: the editorial decision is a
    fixture-scoped SYNTHETIC_HUMAN acceptance, the plan scope is SYNTHETIC_FIXTURE, and
    no human editorial authority, visual/audio observation or production render
    capability is claimed.
    """
    from gate3.authority import RECORD_KIND_REFINEMENT, evidence_digest as refinement_evidence_digest
    from gate3.pts import PtsTable
    from gate3.rational import TimeBase
    from gate3.refinement import refine

    from .editorial_plan import editorial_decision
    from .local_preview import LocalPreviewAdapter, PreviewAuthorization, tool_configuration_digest
    from .real_preview_qc import TechnicalQC
    from .real_preview_receipt import build_fixture_preview_receipt, save_fixture_preview_receipt
    from .real_preview_verifier import verify_preview
    from .real_source_probe import assert_source_unchanged, probe_real_source

    source = Path(args.source).resolve()
    output_root = Path(args.output_root).resolve()
    ffprobe = Path(args.ffprobe_executable).resolve()
    ffmpeg = Path(args.ffmpeg_executable).resolve()

    ambiguous = [name for name in _FIXTURE_REAL_MODE_FLAGS if getattr(args, name, None) is not None]
    if getattr(args, "fake_embedder", False):
        ambiguous.append("fake_embedder")
    if ambiguous:
        raise ValueError("FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS: " + ",".join(sorted(ambiguous)))
    if not source.is_file():
        raise ValueError("FIXTURE_SOURCE_REQUIRED: local generated source file is required")
    try:
        source.relative_to(output_root)
    except ValueError:
        pass
    else:
        raise ValueError("PATH_ESCAPE: fixture source must live outside the output root")
    for name in _FIXTURE_SEALED_ARTIFACTS:
        if (output_root / name).exists():
            raise ValueError(f"OUTPUT_EXISTS: fixture output root already contains {name}")
    _fixture_provenance(source, Path(args.provenance))

    source_sha256 = hashlib.sha256(source.read_bytes()).hexdigest()
    revision_id = f"fixture-source:{source_sha256[:16]}"
    binding = probe_real_source(source, executable=ffprobe, source_revision_id=revision_id,
                                policy_identity="local-fixture-preview", run_dir=output_root)
    probe_payload = _fixture_source_probe(source, ffprobe)
    probe_bytes = _canonical_json_bytes(probe_payload) + b"\n"
    probe_path = output_root / "source-probe.json"
    _write_fixture_bytes(probe_path, probe_bytes)
    probe_digest = hashlib.sha256(probe_bytes).hexdigest()
    pts = _fixture_measured_pts(probe_payload, binding.selected_stream_index)
    if len(pts) < 2:
        raise ValueError("FIXTURE_INSUFFICIENT_MEASURED_PTS: at least two measured source PTS are required")
    start_pts, end_pts = pts[0], pts[1]

    refinement_attempt_id = f"{args.attempt_id}:refinement"
    request_payload: dict[str, Any] = {
        "request_id": f"fixture-request:{args.run_id}",
        "candidate_assertion_ref": f"fixture-assertion:{source_sha256[:16]}",
        "source_revision_id": revision_id,
        "source_locator": str(source),
        "expected_source_sha256": source_sha256,
        "selected_stream_index": binding.selected_stream_index,
        "requested_start_pts": start_pts,
        "requested_end_pts": end_pts,
        "producer_attempt_id": refinement_attempt_id,
        "idempotency_key": f"fixture-idempotency:{args.run_id}",
        "expected_timebase": None,
    }
    request_identity = {
        "request_id": request_payload["request_id"],
        "candidate_assertion_ref": request_payload["candidate_assertion_ref"],
        "producer_attempt_id": refinement_attempt_id,
        "idempotency_key": request_payload["idempotency_key"],
        "request_digest": _canonical_sha256(request_payload),
        "request": request_payload,
    }
    refinement = refine(
        PtsTable(TimeBase(binding.timebase_num, binding.timebase_den), pts),
        (start_pts, end_pts),
        attempt_id=refinement_attempt_id,
        tool_identity={"name": "vip_fvs.preview_fixture", "version": "v1"},
        time_domain="source_pts",
        precision="source-pts",
        source_revision_id=revision_id,
        source_content_digest=source_sha256,
        stream_index=binding.selected_stream_index,
        container_path=str(source),
        request_identity=request_identity,
    )
    if refinement.get("blocked"):
        raise ValueError(f"FIXTURE_REFINEMENT_REFUSED: {refinement['blocked']}")

    evidence_path = (output_root / "refinement.json").resolve()
    refinement["source_pts_interval"] = {"start": start_pts, "end": end_pts,
                                         "time_domain": "source_pts",
                                         "endpoint_semantics": "half_open"}
    refinement["timebase"] = {"num": binding.timebase_num, "den": binding.timebase_den}
    refinement["selected_stream_index"] = binding.selected_stream_index
    refinement["evidence_artifact_ref"] = str(evidence_path)
    refinement["source_probe_artifact_ref"] = str(probe_path)
    refinement["source_probe_digest"] = probe_digest
    refinement["evidence_digest"] = refinement_evidence_digest(RECORD_KIND_REFINEMENT, refinement)
    _write_fixture_json(evidence_path, refinement)

    plan_id = f"fixture-{source_sha256[:16]}"
    decision = editorial_decision(
        decision_id=f"fixture-decision:{args.attempt_id}",
        principal_kind="SYNTHETIC_HUMAN",
        principal_ref=f"fixture:synthetic-human:{source_sha256[:16]}",
        refinement_id=refinement["refinement_id"],
        plan_revision=1,
        decision_class="ACCEPT",
        rationale="Generated synthetic fixture preview acceptance; no human editorial authority is claimed.",
        fixture_scope="SYNTHETIC_FIXTURE",
    )
    artifacts = build_fixture_plan_artifacts(plan_id=plan_id, plan_revision=1,
                                             decision=decision, refinement=refinement)
    plan_path = output_root / "plan.json"
    save_real_plan(artifacts, plan_path)

    probe_id = {"sha256": hashlib.sha256(ffprobe.read_bytes()).hexdigest()}
    ffmpeg_id = {"sha256": hashlib.sha256(ffmpeg.read_bytes()).hexdigest()}
    authorization = PreviewAuthorization.create(
        authorization_id=f"fixture-authorization:{args.run_id}",
        policy_identity="local-fixture-preview",
        scope="NON_PRODUCTION_PREVIEW",
        plan_digest=artifacts.plan_digest,
        source_revision_id=refinement["source_revision_id"],
        source_sha256=source_sha256,
        placement_digest=_canonical_sha256(artifacts.placement.to_record()),
        mapping_digest=artifacts.mapping_digest,
        output_root=output_root,
        ffprobe_tool_digest=probe_id["sha256"],
        ffmpeg_tool_digest=ffmpeg_id["sha256"],
        tool_config_digest=tool_configuration_digest(probe_id, ffmpeg_id),
        expires_at="2099-01-01T00:00:00Z",
    )
    authorization_path = output_root / "authorization.json"
    _write_fixture_json(authorization_path, {"authorization": _json_ready(authorization)})

    preview = LocalPreviewAdapter().render_preview(
        artifacts, authorization=authorization, source_path=source,
        output_root=output_root, ffprobe_executable=ffprobe, ffmpeg_executable=ffmpeg,
        producer_attempt_id=f"{args.attempt_id}:producer",
    )
    verification = verify_preview(
        preview, source_path=source, attempt_id=args.attempt_id,
        plan_artifacts=artifacts, authorization=authorization,
        probe_runner=subprocess.run, source_probe_runner=subprocess.run,
        strict_artifact_digests=True,
    )
    verifier = verification.to_record()
    qc_report = TechnicalQC.evaluate(verification, attempt_id=args.attempt_id)
    technical_qc = qc_report.to_record()
    verifier_path = output_root / "verifier.json"
    technical_qc_path = output_root / "technical-qc.json"
    _write_fixture_json(verifier_path, verifier)
    _write_fixture_json(technical_qc_path, technical_qc)
    receipt = build_fixture_preview_receipt(
        plan_artifacts=artifacts, authorization=authorization, preview=preview,
        verifier=verifier, technical_qc=technical_qc, run_id=args.run_id,
        attempt_id=args.attempt_id, plan_ref=str(plan_path),
        verifier_ref=str(verifier_path), technical_qc_ref=str(technical_qc_path),
    )
    receipt_path = save_fixture_preview_receipt(
        receipt, Path(args.receipt_path).resolve() if args.receipt_path
        else output_root / "preview-receipt.json", authorized_output_root=output_root)
    assert_source_unchanged(binding)
    status = preview_cli_status(receipt.record["status"], verification.status, qc_report.status)
    return {"scope": receipt.record["scope"], "status": status,
            "plan_path": str(plan_path), "authorization_path": str(authorization_path),
            "refinement_path": str(evidence_path), "preview_path": str(preview.output_path),
            "verifier_path": str(verifier_path), "technical_qc_path": str(technical_qc_path),
            "receipt_path": str(receipt_path), "receipt_digest": receipt.record_digest,
            "verifier_status": verification.status,
            "technical_qc_status": qc_report.status,
            "plan_scope": artifacts.plan.plan_scope,
            "principal_kind": decision.principal_kind,
            "fixture_scope": decision.fixture_scope,
            "production_eligible": False, "export_eligible": False}


def _handle_personal_local_search_prepare_authorization(args: Any) -> int:
    from .personal_local_search import prepare_personal_local_search_authorization

    authorization = prepare_personal_local_search_authorization(
        authorization_mode="DELEGATED_OWNER_AUTHORIZED",
        authorization_reference=args.authorization_reference,
        authorization_id=args.authorization_id, query_attempt_id=args.query_attempt_id,
        generation_id=args.generation_id, revision_id=args.revision_id, attempt_id=args.attempt_id,
        startup_sha256=args.startup_sha256, reservation_sha256=args.reservation_sha256,
        build_evidence_sha256=args.completion_sha256,
        artifact_inventory_sha256=args.artifact_inventory_sha256,
        runtime_identity=args.runtime_identity, model_identity=args.model_identity,
        query=args.query, top_k=args.top_k, max_wall_clock_seconds=args.max_wall_clock_seconds,
        max_rss_bytes=args.max_rss_bytes, max_mps_driver_bytes=args.max_mps_driver_bytes,
        max_temp_bytes=args.max_temp_bytes, expires_at=args.expires_at,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(authorization._raw)
            stream.flush()
            os.fsync(fd)
    finally:
        os.close(fd)
    print(json.dumps({
        "command": args.command, "status": "DELEGATED_QUERY_AUTHORIZATION_PREPARED",
        "authorization_id": authorization.authorization_id,
        "authorization_reference": authorization.authorization_reference,
        "query_attempt_id": authorization.query_attempt_id,
        "authorization_sha256": authorization.sha256,
    }, sort_keys=True, separators=(",", ":")))
    return 0


def _load_personal_local_search_runtime(
    *, startup: Any, authorization: Any, construction_gate: Any,
    direct_modality_identity_path: str,
) -> Any:
    from .eg2_model_loader import _build_direct_modality_eg2_profiles, load_controlled_local_eg2_runtime
    from .local_semantic import DirectModalityEG2Identity
    from gate0.canonical_json import canonical_bytes

    identity_raw = Path(direct_modality_identity_path).read_bytes()
    identity_value = json.loads(identity_raw.decode("utf-8"))
    if canonical_bytes(identity_value) != identity_raw:
        raise ValueError("PERSONAL_LOCAL_SEARCH_MODEL_IDENTITY_NONCANONICAL")
    identity = DirectModalityEG2Identity(**identity_value)
    profiles = _build_direct_modality_eg2_profiles(identity)
    tech = startup.technical_commitments
    modality = tech["modality_profile"]
    if ((profiles[1].profile_fingerprint, identity.model_identity)
            != (authorization.runtime_identity, authorization.model_identity)
            or tuple(profile.profile_fingerprint for profile in profiles)
            != (modality["point_fingerprint"], modality["video_fingerprint"])):
        raise ValueError("PERSONAL_LOCAL_SEARCH_MODEL_PROFILE_MISMATCH")
    processor_observations: list[dict[str, object]] = []
    entry_observations: list[dict[str, object]] = []
    _, video_runtime = load_controlled_local_eg2_runtime(
        model_root=startup.model_root, model_revision=tech["model"]["revision"],
        weights_sha256=tech["model"]["weights_sha256"],
        processor_digest=tech["processor"]["artifact_inventory_sha256"],
        artifact_inventory_sha256=tech["model"]["artifact_inventory_sha256"],
        representation_version="direct-modality-v2", direct_modality_identity=identity,
        expected_profile_fingerprints=(modality["point_fingerprint"], modality["video_fingerprint"]),
        personal_local_search_gate=construction_gate,
        processor_observations_out=processor_observations,
        model_entry_observations_out=entry_observations,
    )
    return video_runtime


def _sample_personal_local_search_resources(preparation: Any, query_temp_root: Path) -> Any:
    from .eg2_model_loader import sample_local_mps_resources
    return sample_local_mps_resources(preparation.started_monotonic, query_temp_root)


def _handle_personal_local_persistent_search(args: Any) -> int:
    from persistent_local_index.video_persistence import video_revision_paths
    from .personal_local_search import (
        PersonalLocalSearchAuthorization, execute_prepared_personal_local_search,
        prepare_persistent_personal_local_search,
    )
    from .personal_local_video import PersonalLocalStartupConfig, _attempt_directory

    for path, code in ((Path(args.startup), "PERSONAL_LOCAL_STARTUP"),
                       (Path(args.completion), "PERSONAL_LOCAL_COMPLETION"),
                       (Path(args.authorization), "PERSONAL_LOCAL_SEARCH_AUTHORIZATION"),
                       (Path(args.direct_modality_identity), "PERSONAL_LOCAL_MODEL_IDENTITY")):
        _validate_cli_input_file_nofollow(path, code)
    authorization_raw = Path(args.authorization).read_bytes()
    authorization = PersonalLocalSearchAuthorization.from_canonical_bytes(
        authorization_raw, expected_sha256=args.authorization_sha256,
    )
    startup_raw = Path(args.startup).read_bytes()
    startup = PersonalLocalStartupConfig.from_canonical_bytes(startup_raw, expected_sha256=args.startup_sha256)
    completion_raw = Path(args.completion).read_bytes()
    attempt_root = _attempt_directory(startup, authorization.attempt_id)
    paths = video_revision_paths(attempt_root, authorization.generation_id, authorization.revision_id)
    preparation = prepare_persistent_personal_local_search(
        paths=paths, authorization=authorization, completion_raw=completion_raw,
        expected_completion_sha256=args.completion_sha256, startup_raw=startup_raw,
        expected_startup_sha256=args.startup_sha256, query=args.query,
    )
    query_temp = tempfile.TemporaryDirectory(prefix="vip-personal-local-search-")
    try:
        query_temp_root = Path(query_temp.name)
        resource_sampler = lambda: _sample_personal_local_search_resources(preparation, query_temp_root)
        preparation.construction_gate.configure_execution_budget(
            started_monotonic=preparation.started_monotonic, resource_sampler=resource_sampler,
        )
        runtime = _load_personal_local_search_runtime(
            startup=startup, authorization=authorization,
            construction_gate=preparation.construction_gate,
            direct_modality_identity_path=args.direct_modality_identity,
        )
        result, evidence = execute_prepared_personal_local_search(
            preparation, runtime, resource_sampler=resource_sampler,
        )
    finally:
        query_temp.cleanup()
    return _emit_personal_hits(args, result, evidence)


def _reference_envelope(args: Any, modality: Any) -> Any:
    from .query_modality import CoarseReferenceInterval, QueryEnvelope, ReferenceQuery

    if args.query is not None:
        raise ValueError("REFERENCE_QUERY_CANNOT_INCLUDE_TEXT")
    interval = None
    start, end = args.interval_start_seconds, args.interval_end_seconds
    if (start is None) != (end is None):
        raise ValueError("COARSE_REFERENCE_INTERVAL_REQUIRES_BOTH_ENDPOINTS")
    if start is not None:
        interval = CoarseReferenceInterval(start_seconds=start, end_seconds=end)
    reference = ReferenceQuery(
        reference_id=args.reference_id,
        provenance_ref=args.provenance_ref,
        source_revision_ref=args.source_revision_ref,
        interval=interval,
    )
    return QueryEnvelope.from_reference(modality, reference)


def _query_envelope(args: Any) -> Any:
    """Parse query arguments into a typed envelope before opening any runtime."""
    from .query_modality import QueryEnvelope, QueryModality

    modality_by_cli = {
        "text": QueryModality.TEXT,
        "image-reference": QueryModality.IMAGE_REFERENCE,
        "video-reference": QueryModality.VIDEO_REFERENCE,
    }
    modality = modality_by_cli[args.modality]
    if modality is QueryModality.TEXT:
        if any((args.reference_id, args.provenance_ref, args.source_revision_ref,
                args.interval_start_seconds is not None, args.interval_end_seconds is not None)):
            raise ValueError("TEXT_QUERY_CANNOT_INCLUDE_REFERENCE_FIELDS")
        envelope = QueryEnvelope.from_text(args.query or "")
    else:
        envelope = _reference_envelope(args, modality)
    if not envelope.executable:
        raise ValueError(f"QUERY_MODALITY_NOT_EXECUTABLE:{envelope.modality.value}")
    return envelope


def _fake_runtime() -> Any:
    """Construct the explicitly selected deterministic synthetic runtime."""
    from .local_semantic import fake_runtime
    return fake_runtime()


def _fake_profile_runtime(profile_path: str) -> Any:
    """Load a closed profile descriptor and build its model-free fake seam."""
    from persistent_local_index.embedding import build_fake_profile_runtime
    from persistent_local_index.model_profile import ModelProfile
    from .source_adapter import _read_regular_file_bytes

    profile_file = Path(profile_path)
    _validate_cli_input_file_nofollow(profile_file, "MODEL_PROFILE")
    try:
        raw = _read_regular_file_bytes(profile_file, code_prefix="MODEL_PROFILE")
        payload = json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        if str(exc).startswith("MODEL_PROFILE_"):
            raise
        raise ValueError("MODEL_PROFILE_JSON_UNREADABLE") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError("MODEL_PROFILE_JSON_UNREADABLE") from exc
    if not isinstance(payload, dict):
        raise ValueError("MODEL_PROFILE_JSON_NOT_OBJECT")
    assets = payload.get("processor_asset_digests")
    if not isinstance(assets, list):
        raise ValueError("MODEL_PROFILE_ASSETS_INVALID")
    try:
        profile = ModelProfile(
            **{**payload, "processor_asset_digests": tuple(tuple(item) for item in assets)}
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("MODEL_PROFILE_JSON_INVALID") from exc
    return build_fake_profile_runtime(profile)


def _load_product_authorization(path: str | Path | None) -> Any:
    if not path:
        return None
    from .pilot_authorization import PilotAuthorizationError
    from .coordinator import load_index_local_authorization
    try:
        return load_index_local_authorization(Path(path))
    except (OSError, ValueError, PilotAuthorizationError) as exc:
        raise ValueError(f"INDEX_LOCAL_AUTHORIZATION_INVALID:{exc}") from exc


def _apply_authorized_model_defaults(args: Any, authorization: Any) -> None:
    for field in ("model_root", "model_identity", "model_revision", "weights_sha256"):
        if not getattr(args, field, None) and getattr(authorization, field, None):
            value = getattr(authorization, field)
            setattr(args, field, str(value) if field == "model_root" else value)
    if not getattr(args, "output_root", None) and getattr(authorization, "output_root", None):
        args.output_root = str(authorization.output_root)


def _require_product_model_inputs(args: Any, *, index_operation: bool) -> Any:
    required = {
        "--model-root": args.model_root,
        "--model-identity": args.model_identity,
        "--model-revision": args.model_revision,
        "--weights-sha256": args.weights_sha256,
    }
    if index_operation:
        required.update({
            "--pilot-authorization": getattr(args, "pilot_authorization", None),
            "--output-root": getattr(args, "output_root", None),
        })
    missing = [name for name, value in required.items() if not value]
    if missing:
        raise StructuredRefusalError(
            "REAL_MODE_EXPLICIT_INPUTS_REQUIRED",
            details={"missing_flags": missing},
            message="REAL_MODE_EXPLICIT_INPUTS_REQUIRED:" + ",".join(missing),
        )
    return SimpleNamespace(
        model_root=Path(args.model_root).resolve(),
        model_revision=args.model_revision,
        weights_sha256=args.weights_sha256,
    )


def _capture_authorized_source_snapshot(args: Any, authorization: Any) -> None:
    from .source_snapshot import SourceSnapshotStore

    values = {
        "--source-snapshot-root": getattr(args, "source_snapshot_root", None),
        "--max-source-bytes": getattr(args, "max_source_bytes", None),
        "--max-store-bytes": getattr(args, "max_store_bytes", None),
    }
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise StructuredRefusalError(
            "REAL_MODE_EXPLICIT_INPUTS_REQUIRED",
            details={"missing_flags": missing},
            message="REAL_MODE_EXPLICIT_INPUTS_REQUIRED:" + ",".join(missing),
        )
    store = SourceSnapshotStore(
        Path(args.source_snapshot_root), max_source_bytes=args.max_source_bytes,
        max_store_bytes=args.max_store_bytes,
    )
    source = Path(args.source).expanduser().absolute()
    snapshot = store.find_verified_snapshot(
        source, expected_sha256=authorization.source_sha256,
        authorization_id=str(authorization.authorization_id),
        source_revision_id=authorization.source_revision_id,
    )
    if snapshot is None:
        snapshot = store.capture(
            source, expected_sha256=authorization.source_sha256,
            authorization_id=str(authorization.authorization_id),
            source_revision_id=authorization.source_revision_id,
        )
    args._preverified_source_snapshot = snapshot


def _validate_index_product_authorization(
    args: Any, authorization: Any, model_contract: Any
) -> None:
    from .pilot_authorization import PilotAuthorizationError
    from .coordinator import require_index_local_authorization
    try:
        require_index_local_authorization(
            authorization, source_path=Path(args.source), model_contract=model_contract,
            index_root=Path(args.index_root), output_root=Path(args.output_root),
        )
        _capture_authorized_source_snapshot(args, authorization)
    except StructuredRefusalError:
        raise
    except (OSError, ValueError, PilotAuthorizationError) as exc:
        raise ValueError(f"INDEX_LOCAL_AUTHORIZATION_INVALID:{exc}") from exc


def _validate_query_product_authorization(
    args: Any, authorization: Any, model_contract: Any
) -> None:
    from .pilot_authorization import PilotAuthorizationError, _same_path, require_snapshot_lifecycle
    try:
        require_snapshot_lifecycle(authorization, required_stages={"query"})
        if getattr(args, "index_root", None) and not _same_path(authorization.index_root, Path(args.index_root)):
            raise ValueError("PILOT_AUTHORIZATION_INDEX_ROOT_MISMATCH")
        if args.output_root and not _same_path(authorization.output_root, Path(args.output_root)):
            raise ValueError("PILOT_AUTHORIZATION_OUTPUT_ROOT_MISMATCH")
        if not _same_path(authorization.model_root, model_contract.model_root):
            raise ValueError("PILOT_AUTHORIZATION_MODEL_ROOT_MISMATCH")
        if model_contract.model_revision != authorization.model_revision:
            raise ValueError("PILOT_AUTHORIZATION_MODEL_REVISION_MISMATCH")
        if model_contract.weights_sha256 != authorization.weights_sha256:
            raise ValueError("PILOT_AUTHORIZATION_WEIGHTS_DIGEST_MISMATCH")
    except (OSError, ValueError, PilotAuthorizationError) as exc:
        raise ValueError(f"INDEX_LOCAL_AUTHORIZATION_INVALID:{exc}") from exc


def _validate_product_runtime_identity(args: Any, runtime: Any) -> None:
    if runtime.fake:
        raise ValueError("REAL_RUNTIME_MUST_NOT_BE_FAKE")
    space = runtime.semantic_space
    identity = (space.model_identity, space.frozen_revision, space.weights_sha256)
    if identity != (args.model_identity, args.model_revision, args.weights_sha256):
        raise ValueError("LOCAL_RUNTIME_IDENTITY_MISMATCH")


def _image_reference_runtime(args: Any) -> Any:
    if (getattr(args, "model_profile_json", None) is not None
            or any(getattr(args, name, None) is not None for name in (
                "model_root", "model_identity", "model_revision", "weights_sha256",
                "pilot_authorization", "output_root", "real_eg2_model_root",
                "real_eg2_receipt_json", "expected_real_eg2_receipt_sha256",
                "real_eg2_precall_binding_json", "expected_real_eg2_precall_binding_sha256",
            ))):
        raise ValueError("IMAGE_REFERENCE_SYNTHETIC_STARTUP_INPUTS_AMBIGUOUS")
    from .trusted_discovery_context import resolve_synthetic_image_reference_runtime
    return resolve_synthetic_image_reference_runtime(), None


def _video_query_runtime(args: Any) -> Any:
    from .local_semantic import (
        SyntheticEG2Profile,
        resolve_synthetic_eg2_runtime,
    )
    from .retrieval_adapter import fake_text_embedder
    from .trusted_discovery_context import resolve_process_local_real_eg2_bundle

    profile_name = getattr(args, "runtime_profile", None)
    direct = profile_name == "vip07-real-eg2-video-direct-modality-v2"
    real_eg2_cfg = eg2_startup(args, "direct-modality-v2" if direct else "p13-v1")
    validate_video_profile(args, profile_name, real_eg2_cfg)
    if real_eg2_cfg is not None:
        bundle = resolve_process_local_real_eg2_bundle(real_eg2_cfg)
        return bundle.video_runtime, None

    def query_only_video_encoder(_windows):
        raise ValueError("VIDEO_QUERY_PROFILE_IS_READ_ONLY")

    profile = SyntheticEG2Profile(
        profile_id="vip07-query-video-synthetic-v1",
        model_identity="vip07-query-video-model-synthetic-v1",
        processor_identity="vip07-query-video-processor-synthetic-v1",
        encoder_contract_id="vip07-query-video-encoder-contract-v1",
        preprocessing_id="vip07-query-video-preprocessing-v1",
        dimension=768,
        normalization_tolerance=1e-6,
        runtime_identity="vip07-query-video-runtime-v1",
    )
    return resolve_synthetic_eg2_runtime(
        profile=profile, text_encoder=fake_text_embedder,
        video_encoder=query_only_video_encoder,
    ), None


def _authorized_product_runtime(args: Any, authorization_path, *, index_operation: bool) -> Any:
    authorization = _load_product_authorization(authorization_path)
    if authorization is not None:
        _apply_authorized_model_defaults(args, authorization)
    model_contract = _require_product_model_inputs(args, index_operation=index_operation)
    if authorization is not None:
        if index_operation:
            _validate_index_product_authorization(args, authorization, model_contract)
        else:
            _validate_query_product_authorization(args, authorization, model_contract)
    runtime = _real_runtime(args)
    _validate_product_runtime_identity(args, runtime)
    return runtime, authorization


def _product_runtime(args: Any, *, index_operation: bool) -> Any:
    """Resolve an explicit fake runtime or a fully specified local one."""
    if getattr(args, "image_reference_mode", False):
        return _image_reference_runtime(args)
    if getattr(args, "command", None) == "query-video":
        return _video_query_runtime(args)
    authorization_path = getattr(args, "pilot_authorization", None)
    profile_path = getattr(args, "model_profile_json", None)
    from .trusted_discovery_context import resolve_process_local_real_eg2_bundle
    real_eg2_cfg = eg2_startup(args, getattr(args, "real_eg2_representation_version", "p13-v1"))
    validate_point_profile(args, profile_path, real_eg2_cfg)
    if real_eg2_cfg is not None:
        bundle = resolve_process_local_real_eg2_bundle(real_eg2_cfg)
        return (bundle.point_runtime if getattr(args, "hybrid", False) else bundle.point_local_runtime()), None
    if args.fake_embedder:
        runtime = _fake_profile_runtime(profile_path) if profile_path else _fake_runtime()
        if not runtime.fake:
            raise ValueError("EXPLICIT_FAKE_RUNTIME_REQUIRED")
        return runtime, None

    return _authorized_product_runtime(args, authorization_path, index_operation=index_operation)


def _build_real_model_spec_and_space(args: Any) -> tuple[Any, Any]:
    """Construct LocalModelSpec and SemanticSpace from on-disk processor assets."""
    from persistent_local_index.local_model import LocalModelSpec
    from persistent_local_index.model_space import (
        EMBEDDING_DIM,
        EMBEDDING_DTYPE,
        SIGLIP2_BASE_PROCESSOR_ASSETS,
        TEXT_PREPROCESSING_CONTRACT,
        SemanticSpace,
        digest_image_preprocessing_assets,
    )
    from persistent_local_index.siglip2_native import AUTHENTIC_TEXT_CONTRACT
    from ._prepare_real_helpers import digest_real_processor_assets, is_real_siglip2_args

    root = Path(args.model_root).resolve(strict=False)
    if not root.is_dir():
        raise ValueError("MODEL_ROOT_NOT_FOUND")

    is_siglip2 = is_real_siglip2_args(args, root)
    processor_assets = SIGLIP2_BASE_PROCESSOR_ASSETS if is_siglip2 else None
    processor_digest = digest_real_processor_assets(root, processor_assets)
    spec = LocalModelSpec(
        root,
        args.weights_sha256,
        processor_digest,
        args.model_revision,
        device=args.device,
        processor_assets=processor_assets,
    )
    text_contract = AUTHENTIC_TEXT_CONTRACT if is_siglip2 else TEXT_PREPROCESSING_CONTRACT
    space = SemanticSpace(
        args.model_identity,
        args.model_revision,
        args.weights_sha256,
        processor_digest,
        digest_image_preprocessing_assets(root),
        text_contract,
        EMBEDDING_DIM,
        EMBEDDING_DTYPE,
        "l2",
    )
    return spec, space


def _validate_real_model_space(args: Any) -> tuple[Any, Any]:
    """Validate on-disk model weights, processor assets, and revision before load."""
    from persistent_local_index.local_model import validate_local_model

    spec, space = _build_real_model_spec_and_space(args)
    validate_local_model(spec)
    return spec, space


def _real_runtime(args: Any, *, verified_model: tuple[Any, Any] | None = None) -> Any:
    """Open the already-authorized local runtime; never a fake fallback."""
    from persistent_local_index.embedding import embed_images, embed_texts, load_session
    from persistent_local_index.local_model import open_local_model

    spec, space = (
        verified_model if verified_model is not None else _build_real_model_spec_and_space(args)
    )
    handle = open_local_model(
        spec,
        loader=lambda checked_root, checked_device: load_session(
            checked_root, args.weights_sha256, device=checked_device
        ),
    )
    from .local_semantic import checked_runtime
    return checked_runtime(
        image_embedder=lambda paths: embed_images(handle.runtime, paths),
        text_embedder=lambda texts: embed_texts(handle.runtime, texts),
        semantic_space=space,
        runtime_identity=args.model_identity,
    )


def _prepare_real(
    args: Any, *, synthetic_preflight: SyntheticPreflightContext | None = None,
    admission_bindings: Sequence[AdmissionBinding] | None = None,
) -> dict[str, Any]:
    from ._prepare_real_helpers import (
        build_prepare_real_request,
        capture_or_load_prepare_snapshot,
        guard_prepare_real_preflight,
        load_and_check_prepare_authorization,
        require_prepare_semantic_space_authorization,
    )

    guard_prepare_real_preflight(args, synthetic_preflight, admission_bindings)
    owner_authorization = load_and_check_prepare_authorization(args)
    preverified_snapshot = capture_or_load_prepare_snapshot(args, owner_authorization)
    verified_spec, semantic_space = _validate_real_model_space(args)
    require_prepare_semantic_space_authorization(args, owner_authorization, semantic_space)
    runtime = _real_runtime(args, verified_model=(verified_spec, semantic_space))
    if runtime.semantic_space != semantic_space:
        raise SystemExit("PREPARE_RUNTIME_SEMANTIC_SPACE_INVALID:SEMANTIC_SPACE_RUNTIME_MISMATCH")
    request = build_prepare_real_request(
        args, owner_authorization, runtime, preverified_snapshot
    )
    result = prepare_real_source(request)
    receipt = build_preparation_receipt(result, run_id=args.attempt_id, attempt_id=args.attempt_id)
    receipt_path = save_real_receipt(receipt, Path(args.output_root) / "real-receipt.json")
    return {"mode": "real", "status": receipt.record["status"],
            "bundle_path": str(result.bundle_path), "receipt_path": str(receipt_path),
            "receipt_digest": receipt.record_digest}


def _resume_real(args: Any) -> dict[str, Any]:
    bundle_path, decision_path = Path(args.bundle), Path(args.decision)
    bundle = load_review_bundle(bundle_path)
    decision = load_human_decision(decision_path, bundle_path=bundle_path)
    root = Path(args.output_root); root.mkdir(parents=True, exist_ok=True)
    plan = None; plan_path = None
    if decision.payload["decision_class"] == "ACCEPT":
        plan_id = args.plan_id or f"plan:{args.attempt_id}"
        plan = build_real_edit_plan(bundle, decision, plan_id=plan_id, plan_revision=args.plan_revision)
        plan_path = save_real_plan(plan, root / "real-plan.json")
    receipt = build_decision_receipt(bundle=bundle, decision=decision, run_id=args.run_id,
                                     attempt_id=args.attempt_id, bundle_path=bundle_path,
                                     decision_path=decision_path, plan=plan, plan_path=plan_path)
    receipt_path = save_real_receipt(receipt, root / "real-receipt.json")
    return {"mode": "real", "status": receipt.record["status"],
            "receipt_path": str(receipt_path), "receipt_digest": receipt.record_digest,
            "plan_path": str(plan_path) if plan_path else None}


def _validate_analyze_local_mode(args: Any) -> bool:
    """Validate fake vs real mode flags for ``analyze-local`` and return ``True`` for real mode."""
    from .core_analysis import CoreAnalysisRefusal

    real_flags_present = any(getattr(args, name, None) is not None for name in (
        "authorization", "model_root", "model_identity", "model_revision",
        "weights_sha256", "source_snapshot_root", "max_source_bytes", "max_store_bytes",
    )) or (getattr(args, "device", "cpu") != "cpu")
    if args.fake_embedder and any((args.real_mode, real_flags_present)):
        raise CoreAnalysisRefusal("FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS")
    if args.real_mode and args.provenance is not None:
        raise CoreAnalysisRefusal("FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS")
    if not args.fake_embedder and not args.real_mode:
        raise CoreAnalysisRefusal("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    return bool(args.real_mode)


def _validate_real_analyze_local_request(args: Any) -> tuple[Path, Path, Path, Path]:
    """Validate required REAL-mode CLI arguments and preflight filesystem paths."""
    from .core_analysis import CoreAnalysisRefusal, _preflight_report_target

    required_real = (
        args.authorization, args.model_root, args.model_identity, args.model_revision,
        args.weights_sha256, args.source_snapshot_root, args.max_source_bytes, args.max_store_bytes,
    )
    if any(value is None for value in required_real):
        raise CoreAnalysisRefusal("QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED")
    if type(args.top_k) is not int or args.top_k <= 0:
        raise CoreAnalysisRefusal("INVALID_TOP_K")
    if not isinstance(args.query, str) or not args.query.strip():
        raise CoreAnalysisRefusal("QUERY_REQUIRED")
    for identity in (args.attempt_id, args.source_revision_id):
        if not isinstance(identity, str) or not identity.strip():
            raise CoreAnalysisRefusal("SOURCE_REVISION_OR_ATTEMPT_REQUIRED")

    source = Path(args.source).expanduser().absolute()
    if source.is_symlink():
        raise CoreAnalysisRefusal("LOCAL_SOURCE_SYMLINK_REFUSED")
    _preflight_report_target(args.report_path, args.output_root)
    output_root = Path(args.output_root).expanduser().resolve(strict=True)
    model_root = Path(args.model_root).expanduser().resolve(strict=False)
    index_root = Path(args.index_root).expanduser().resolve(strict=False)
    return source, output_root, model_root, index_root


def _authorize_and_capture_real_source(
    args: Any,
    source: Path,
    model_root: Path,
    index_root: Path,
    output_root: Path,
) -> tuple[Any, Any, Any, Any, Any, int | None]:
    """Execute Gates 1-3 for REAL ``analyze-local`` before loading the model."""
    from dataclasses import replace
    from persistent_local_index.model_space import semantic_space_id
    from .core_analysis import CoreAnalysisRefusal, _query_digest
    from .pilot_authorization import PilotAuthorization, PilotAuthorizationError, load_pilot_authorization
    from .query_analysis_authorization import (
        QueryAnalysisPreflightScope,
        QueryAnalysisScope,
        preflight_query_analysis_authorization,
        require_query_analysis_authorization,
    )
    from .source_snapshot import SourceSnapshotStore

    # Gate 1 (Access Class 1): load authorization and verify request/envelope
    # scope before reading local model assets, creating snapshot storage,
    # opening source video bytes, probing with FFprobe, or loading a model.
    try:
        auth = load_pilot_authorization(Path(args.authorization))
    except (OSError, ValueError, PilotAuthorizationError) as exc:
        raise CoreAnalysisRefusal(str(exc)) from exc
    if not isinstance(auth, PilotAuthorization):
        raise CoreAnalysisRefusal("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")

    selected_stream_index = (
        args.selected_stream_index
        if args.selected_stream_index is not None
        else auth.selected_stream_index
    )
    query_digest = _query_digest(args.query)
    preflight_scope = QueryAnalysisPreflightScope(
        source_path=source,
        source_revision_id=args.source_revision_id,
        query_digest=query_digest,
        model_root=model_root,
        model_identity=args.model_identity,
        model_revision=args.model_revision,
        weights_sha256=args.weights_sha256,
        index_root=index_root,
        output_root=output_root,
        selected_stream_index=selected_stream_index,
    )
    try:
        preflight_query_analysis_authorization(auth, preflight_scope)
    except PilotAuthorizationError as exc:
        raise CoreAnalysisRefusal(str(exc)) from exc

    # Gate 2 (Access Class 2): independently validate on-disk model assets
    # and derive SemanticSpace before reading source video bytes or
    # loading the model into memory.
    try:
        verified_spec, verified_space = _validate_real_model_space(args)
    except (OSError, ValueError) as exc:
        raise CoreAnalysisRefusal(str(exc)) from exc

    model_verified_scope = QueryAnalysisScope(
        source_path=source,
        source_revision_id=args.source_revision_id,
        source_sha256=auth.source_sha256,
        query_digest=query_digest,
        model_root=model_root,
        model_identity=verified_space.model_identity,
        model_revision=verified_space.frozen_revision,
        weights_sha256=verified_space.weights_sha256,
        semantic_space_id=semantic_space_id(verified_space),
        index_root=index_root,
        output_root=output_root,
        selected_stream_index=selected_stream_index,
    )
    try:
        require_query_analysis_authorization(auth, model_verified_scope)
    except PilotAuthorizationError as exc:
        raise CoreAnalysisRefusal(str(exc)) from exc

    # Gate 3 (Access Class 3): capture verified source bytes into immutable
    # snapshot storage and run FFprobe binding before loading the model.
    try:
        snapshot_store = SourceSnapshotStore(
            Path(args.source_snapshot_root).expanduser().resolve(strict=False),
            max_source_bytes=args.max_source_bytes,
            max_store_bytes=args.max_store_bytes,
        )
        snapshot = snapshot_store.capture(
            source,
            expected_sha256=auth.source_sha256,
            authorization_id=str(auth.authorization_id),
            source_revision_id=auth.source_revision_id,
        )
        require_query_analysis_authorization(
            auth, replace(model_verified_scope, source_sha256=snapshot.sha256),
        )
    except Exception as exc:
        raise CoreAnalysisRefusal(str(exc)) from exc

    probe_binding = _probe_real_analysis_source(
        args,
        snapshot.snapshot_path,
        source_locator=str(source),
        selected_stream_index=selected_stream_index,
    )
    return auth, verified_spec, verified_space, snapshot, probe_binding, selected_stream_index


def _handle_real_analyze_local(args: Any) -> int:
    """Execute REAL-mode ``analyze-local`` through Gates 1-4 and emit one JSON line."""
    from .core_analysis import CoreAnalysisRefusal

    source, output_root, model_root, index_root = _validate_real_analyze_local_request(args)
    auth, verified_spec, verified_space, snapshot, probe_binding, selected_stream_index = (
        _authorize_and_capture_real_source(args, source, model_root, index_root, output_root)
    )

    # Gate 4 (Access Class 4): open model session with before/after TOCTOU
    # validation and execute core indexing, retrieval, and publication.
    runtime = _real_runtime(args, verified_model=(verified_spec, verified_space))
    if runtime.fake:
        raise CoreAnalysisRefusal("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    if runtime.semantic_space != verified_space:
        raise CoreAnalysisRefusal("SEMANTIC_SPACE_RUNTIME_MISMATCH")
    outcome = _run_real_core_analysis(
        args,
        runtime,
        probe_binding,
        auth,
        snapshot,
        selected_stream_index=selected_stream_index,
    )
    summary = dict(outcome.summary)
    summary.update({
        "command": "analyze-local",
        "runtime_mode": "REAL",
        "report_path": str(outcome.report_path),
    })
    print(json.dumps(summary, sort_keys=True, separators=(",", ":")))
    return 0 if summary.get("stage_status") == "SUCCEEDED" else 1


def _handle_synthetic_analyze_local(args: Any) -> int:
    """Execute SYNTHETIC-mode ``analyze-local`` and emit one JSON line."""
    from persistent_local_index.model_space import semantic_space_id
    from .core_analysis import CoreAnalysisRefusal, _preflight_report_target
    from .query_analysis_authorization import (
        load_synthetic_fixture_grant,
        require_synthetic_fixture_grant,
    )
    from .source_snapshot import SourceSnapshotStore

    source = Path(args.source).expanduser().absolute()
    if source.is_symlink():
        raise CoreAnalysisRefusal("LOCAL_SOURCE_SYMLINK_REFUSED")
    _preflight_report_target(args.report_path, args.output_root)
    output_root = Path(args.output_root).expanduser().resolve(strict=True)

    if args.provenance is None:
        raise CoreAnalysisRefusal("SYNTHETIC_FIXTURE_GRANT_REQUIRED")
    runtime = _fake_runtime()
    grant = load_synthetic_fixture_grant(Path(args.provenance))
    query_digest = hashlib.sha256(
        json.dumps(args.query.strip(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    grant_scope = {
        "occurrence_id": grant.occurrence_id, "authorization_id": grant.authorization_id,
        "source_locator": str(source), "source_revision_id": args.source_revision_id,
        "source_sha256": grant.source_sha256, "source_byte_count": grant.source_byte_count,
        "selected_stream_index": args.selected_stream_index,
        "timebase_num": grant.timebase_num, "timebase_den": grant.timebase_den,
        "query_digest": query_digest,
        "model_identity": runtime.semantic_space.model_identity,
        "model_revision": runtime.semantic_space.frozen_revision,
        "weights_sha256": runtime.semantic_space.weights_sha256,
        "semantic_space_id": semantic_space_id(runtime.semantic_space),
        "output_root": str(output_root), "operation": "analyze-local",
    }
    require_synthetic_fixture_grant(grant, grant_scope)
    _fixture_grant_source(source, grant)
    snapshot_store = SourceSnapshotStore(
        output_root / ".core02-snapshots",
        max_source_bytes=max(1, grant.source_byte_count),
        max_store_bytes=max(64 * 1024 * 1024, grant.source_byte_count + 16384),
    )
    snapshot = snapshot_store.capture(
        source, expected_sha256=grant.source_sha256,
        authorization_id=grant.authorization_id, source_revision_id=grant.source_revision_id,
    )
    probe_binding = _probe_synthetic_analysis_source(
        args, snapshot.snapshot_path, source_locator=grant.source_locator,
    )
    outcome = _run_core_analysis(args, runtime, probe_binding, grant, snapshot)
    summary = dict(outcome.summary)
    summary.update({
        "command": "analyze-local",
        "runtime_mode": "SYNTHETIC",
        "report_path": str(outcome.report_path),
    })
    print(json.dumps(summary, sort_keys=True, separators=(",", ":")))
    return 0 if summary.get("stage_status") == "SUCCEEDED" else 1


def _handle_analyze_local(args: Any) -> int:
    """Dispatch ``analyze-local`` to REAL or SYNTHETIC execution."""
    if _validate_analyze_local_mode(args):
        return _handle_real_analyze_local(args)
    return _handle_synthetic_analyze_local(args)


def _handle_preparation_command(args: Any, synthetic_preflight: Any, admission_bindings: Any) -> int:
    if args.command == "analyze-local":
        return _handle_analyze_local(args)
    preflight = (
        {"synthetic_preflight": synthetic_preflight, "admission_bindings": admission_bindings}
        if synthetic_preflight is not None else {}
    )
    handlers = {
        "prepare-real": lambda: _prepare_real(args, **preflight),
        "resume-real": lambda: _resume_real(args),
        "preview-real": lambda: _preview_real(args, **preflight),
        "preview-fixture": lambda: _preview_fixture(args),
    }
    result = handlers[args.command]()
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    if args.command in {"preview-real", "preview-fixture"}:
        return 0 if result.get("status") == "PASS" else 1
    return 0


def _require_index_command_admission(args: Any, preflight: Any, bindings: Any) -> None:
    if preflight is None or args.fake_embedder:
        return
    if (bindings is None or len(bindings) != 1
            or bindings[0].locator != str(Path(args.source).expanduser().absolute())):
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    require_synthetic_preflight(
        preflight, bindings=bindings, operation="index-local",
        output_root=Path(args.output_root) if args.output_root else Path(args.index_root),
    )
    raise CorpusAdmissionError("CORPUS_SEPARATION_REAL_ADMISSION_FORBIDDEN")


def _index_local_product(args: Any, runtime: Any, owner_authorization: Any, engine: Any,
                         synthetic_preflight: Any, admission_bindings: Any) -> Mapping[str, Any]:
    from . import coordinator

    kwargs: dict[str, Any] = {
        "runtime": runtime, "semantic_space": runtime.semantic_space, "engine": engine,
    }
    if owner_authorization is not None:
        kwargs.update(
            pilot_authorization=owner_authorization,
            model_contract=SimpleNamespace(
                model_root=Path(args.model_root).resolve(),
                model_revision=args.model_revision,
                weights_sha256=args.weights_sha256,
            ),
            output_root=Path(args.output_root),
            source_snapshot_root=Path(args.source_snapshot_root),
            max_source_bytes=args.max_source_bytes,
            max_store_bytes=args.max_store_bytes,
            preverified_snapshot=getattr(args, "_preverified_source_snapshot", None),
        )
    if synthetic_preflight is None:
        return coordinator.index_local_source(Path(args.source), Path(args.index_root), **kwargs)
    return coordinator.index_local_source(
        Path(args.source), Path(args.index_root), synthetic_preflight=synthetic_preflight,
        admission_bindings=admission_bindings, **kwargs,
    )


def _query_local_product(args: Any, runtime: Any, envelope: Any, engine: Any) -> Mapping[str, Any]:
    from . import coordinator

    result = coordinator.query_local_index(
        Path(args.index_root), envelope.text, runtime=runtime,
        semantic_space=runtime.semantic_space, engine=engine, top_k=args.top_k,
    )
    generation_id = result["generation_id"]
    space_id = result["space_id"]
    candidates = [
        normalize_local_hit_to_candidate(hit, generation_id=generation_id, space_id=space_id)
        for hit in result["hits"]
    ]
    return build_query_result_v2("query-local", result, runtime, candidates)


from .public_projection import json_safe_value as _json_safe_value


def _query_video_product(args: Any, runtime: Any) -> Mapping[str, Any]:
    index_root = Path(args.index_root)
    _validate_cli_dir_nofollow(index_root, "INDEX_ROOT")
    from .video_serving import search_admitted_video

    return search_admitted_video(
        index_root=index_root,
        generation_id=args.generation_id,
        revision_id=args.revision_id,
        admission_receipt_sha256=args.admission_receipt_sha256,
        runtime=runtime,
        query=args.query,
        top_k=args.top_k,
    )


def _dispatch_discovery(args, envelope, context, active_filter):
    from .discovery_service import DiscoveryRequest, discover

    if args.command == "similar-multi":
        if getattr(args, "expand_terminology", False) or getattr(args, "hybrid", False):
            return {"operation": "similar-multi", "status": "ERROR",
                    "error_code": "INVALID_QUERY_MODE_COMBINATION", "candidates": []}
        return _similar_multi_discovery(args, envelope.text, context=context)
    hybrid = getattr(args, "hybrid", False)
    expand = getattr(args, "expand_terminology", False)
    if not hybrid and not expand:
        request = DiscoveryRequest(envelope.text, args.top_k, active_filter)
        return _discovery_response(discover(request, context=context))
    operation = "query-point-hybrid" if hybrid else "terminology-search"
    if envelope.text is None:
        return {"operation": operation, "status": "ERROR",
                "error_code": "TEXT_QUERY_REQUIRED", "candidates": []}
    options = dict(context=context, top_k=args.top_k, per_query_top_k=args.per_query_top_k,
                   metadata_filter=active_filter)
    if hybrid:
        from .hybrid_product_serving import search_admitted_points_hybrid
        return search_admitted_points_hybrid(query=envelope.text, **options)
    return _multi_query_discovery(envelope.text, **options)


def _query_multi_product(args: Any, runtime: Any, envelope: Any, engine: Any) -> Mapping[str, Any]:
    from .multi_source_retrieval import retrieve_multi_source
    from .source_adapter import load_multi_source_manifest

    manifest_path = Path(args.manifest)
    index_root = Path(args.index_root)
    _validate_cli_input_file_nofollow(manifest_path, "MANIFEST")
    _validate_cli_dir_nofollow(index_root, "INDEX_ROOT")
    if getattr(args, "model_profile_json", None):
        _validate_cli_input_file_nofollow(Path(args.model_profile_json), "MODEL_PROFILE")
    source_manifests = tuple(Path(p) for p in (getattr(args, "source_manifest_json", ()) or ()))
    for sm_path in source_manifests:
        _validate_cli_input_file_nofollow(sm_path, "SOURCE_MANIFEST")

    manifest = load_multi_source_manifest(manifest_path)
    if use_discovery(args):
        from .trusted_discovery_context import build_trusted_discovery_context
        from .local_semantic import CheckedRealEG2Runtime, semantic_space_for_real_eg2_profile
        runtime_space = (
            semantic_space_for_real_eg2_profile(runtime.profile)
            if type(runtime) is CheckedRealEG2Runtime
            else runtime.semantic_space
        )
        context = build_trusted_discovery_context(
            index_root=index_root,
            manifest=manifest,
            runtime=runtime,
            semantic_space=runtime_space,
            engine=engine,
            allow_verified_multi_occurrence_attribution=bool(
                getattr(args, "attribute_verified_occurrences", False)
            ),
            source_manifest_paths=source_manifests,
            hybrid_config_path=getattr(args, "hybrid_config_json", None),
        )
        active_filter = _cli_metadata_filter(args)
        return _dispatch_discovery(args, envelope, context, active_filter)
    from dataclasses import asdict
    query_texts = [envelope.text] if isinstance(envelope.text, str) else list(envelope.text)
    result = asdict(retrieve_multi_source(
        index_root, manifest, envelope.text,
        runtime=runtime, semantic_space=runtime.semantic_space,
        engine=engine, top_k=args.top_k,
        allow_verified_multi_occurrence_attribution=bool(
            getattr(args, "attribute_verified_occurrences", False)
        ),
        source_manifest_paths=source_manifests,
    ))
    result["query_count"] = len(query_texts)
    return build_query_result_v2("query-multi", result, runtime, result["candidates"])


def _similar_multi_discovery(args: Any, query: str, *, context: Any,
                             discover_candidates: Any = None,
                             similarity: Any = None) -> Mapping[str, Any]:
    from .discovery_service import (DiscoveryRequest, SimilarityMode,
        SimilarityRequest, discover, discover_similar)
    discover_candidates = discover_candidates or discover
    similarity = similarity or discover_similar
    seeds = discover_candidates(DiscoveryRequest(query, args.seed_top_k), context=context)
    if seeds.status != "OK":
        return {"operation":"similar-multi", "status":"ERROR",
                "error_code":"SIMILARITY_SEED_DISCOVERY_FAILED",
                "seed_discovery_status":seeds.status, "seed_discovery_score":None, "candidates":[]}
    if type(args.seed_rank) is not int or not 1 <= args.seed_rank <= len(seeds.candidates):
        return {"operation":"similar-multi", "status":"ERROR",
                "error_code":"SIMILARITY_SEED_SELECTION_FAILED",
                "seed_discovery_status":seeds.status, "seed_discovery_score":None, "candidates":[]}
    seed = seeds.candidates[args.seed_rank - 1]
    result = similarity(SimilarityRequest(seed.candidate_ref,
        SimilarityMode(args.mode.upper()), args.top_k), context=context)
    return {"operation":"similar-multi", "status":result.status, "error_code":result.error_code,
            "seed_candidate_ref":seed.candidate_ref, "seed_rank":seed.rank,
            "seed_discovery_score":seed.score, "similarity_mode":result.similarity_mode,
            "similarity_description":getattr(result, "similarity_description", None),
            "similarity_candidates":[{"rank":c.rank,"score":c.score,"candidate_ref":c.candidate_ref,
               "source_revision_ref":c.source_revision_ref,"source_occurrence_ref":c.source_occurrence_ref,
               "source_sample_pts":c.source_sample_pts,"source_timebase_num":c.source_timebase_num,
               "source_timebase_den":c.source_timebase_den} for c in result.candidates]}


def _multi_query_discovery(query: str, *, top_k: int, per_query_top_k: int,
                           context: Any, metadata_filter: Any = None,
                           search: Any = None) -> Mapping[str, Any]:
    from .multi_query import discover_with_terminology
    result = (search or discover_with_terminology)(
        query, context=context, top_k=top_k, per_query_top_k=per_query_top_k,
        metadata_filter=metadata_filter,
    )
    retrieval = result.retrieval
    return {
        "operation": "terminology-search",
        "status": retrieval.status,
        "error_code": retrieval.error_code,
        "metadata_filter_state": retrieval.metadata_filter_state,
        "metadata_unknown_rows": retrieval.metadata_unknown_rows,
        "original_query": result.original_query,
        "terminology": {
            "lookup_key": result.terminology.lookup_key,
            "canonical_terms": list(result.terminology.canonical_terms),
            "status": result.terminology.status.value,
        },
        "queries": list(retrieval.queries),
        "candidate_references": "NOT_RESOLVABLE_AFTER_COMMAND",
        "candidates": [
            {
                "fused_rank": fused.rank,
                "fused_score": fused.fused_score,
                "query_scores": [
                    {"query": score.query, "rank": score.rank, "raw_score": score.raw_score}
                    for score in fused.query_scores
                ],
                "candidate": {
                    "generation_ref": fused.candidate.generation_ref,
                    "semantic_space_ref": fused.candidate.semantic_space_ref,
                    "source_revision_ref": fused.candidate.source_revision_ref,
                    "source_occurrence_ref": fused.candidate.source_occurrence_ref,
                    "query": fused.candidate.query,
                    "rank": fused.candidate.rank,
                    "score": fused.candidate.score,
                    "candidate_type": fused.candidate.candidate_type,
                    "interval_availability": getattr(fused.candidate, "interval_availability", "UNAVAILABLE"),
                    "interval_start_pts": getattr(fused.candidate, "interval_start_pts", None),
                    "interval_end_pts_exclusive": getattr(fused.candidate, "interval_end_pts_exclusive", None),
                    "interval_timebase_num": getattr(fused.candidate, "interval_timebase_num", None),
                    "interval_timebase_den": getattr(fused.candidate, "interval_timebase_den", None),
                    "interval_provenance": getattr(fused.candidate, "interval_provenance", None),
                    "evidence_class": fused.candidate.evidence_class,
                    "source_sample_pts": fused.candidate.source_sample_pts,
                    "source_timebase_num": fused.candidate.source_timebase_num,
                    "source_timebase_den": fused.candidate.source_timebase_den,
                    "selected_stream_index": fused.candidate.selected_stream_index,
                    "stream_attribution_state": fused.candidate.stream_attribution_state,
                    "occurrence_identity_state": fused.candidate.occurrence_identity_state,
                    "source_availability": fused.candidate.source_availability,
                    "preview_availability": fused.candidate.preview_availability,
                },
            }
            for fused in retrieval.candidates
        ],
    }


def _prepare_product_command(
    args: Any, synthetic_preflight: Any, admission_bindings: Any,
) -> tuple[Any, bool]:
    if args.command == "index-local":
        _require_index_command_admission(args, synthetic_preflight, admission_bindings)
        return None, True
    if args.command == "index-multi":
        if not args.fake_embedder or synthetic_preflight is None:
            raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
        return None, True
    if args.command == "query-video":
        from .query_modality import QueryEnvelope
        return QueryEnvelope.from_text(args.query), False
    return _query_envelope(args), False


def _handle_product_command(args: Any, synthetic_preflight: Any, admission_bindings: Any) -> int:
    # Validate query semantics before runtime construction or index access.
    envelope, is_index = _prepare_product_command(args, synthetic_preflight, admission_bindings)
    from .semantic_index import PersistentLocalSemanticIndexEngine
    runtime, owner_authorization = _product_runtime(args, index_operation=is_index)
    engine = PersistentLocalSemanticIndexEngine()
    handlers = {
        "index-local": lambda: _index_local_product(
            args, runtime, owner_authorization, engine, synthetic_preflight, admission_bindings
        ),
        "index-multi": lambda: _index_multi_product(args, runtime, engine),
        "query-local": lambda: _query_local_product(args, runtime, envelope, engine),
        "query-video": lambda: _query_video_product(args, runtime),
        "query-multi": lambda: _query_multi_product(args, runtime, envelope, engine),
        "similar-multi": lambda: _query_multi_product(args, runtime, envelope, engine),
    }
    return _emit_product_result(handlers[args.command](), runtime, is_index=is_index)


def _handle_search_by_image_command(args: Any) -> int:
    """Run the read-only image-reference command through trusted startup wiring."""
    from .mcp_tools import build_product_handlers
    from .semantic_index import PersistentLocalSemanticIndexEngine
    from .source_adapter import load_multi_source_manifest
    inputs = load_image_startup()
    startup_args = SimpleNamespace(
        image_reference_mode=True,
        fake_embedder=True,
        model_profile_json=None,
    )
    runtime, _ = _product_runtime(startup_args, index_operation=False)
    from .trusted_discovery_context import (
        synthetic_image_reference_generation_spec,
        synthetic_image_reference_semantic_space,
    )
    generation_spec = synthetic_image_reference_generation_spec(runtime)
    semantic_space = synthetic_image_reference_semantic_space(runtime)
    engine = PersistentLocalSemanticIndexEngine()
    manifest = load_multi_source_manifest(inputs.manifest)
    handlers = build_product_handlers(
        image_reference_config=inputs.reference_config,
        session_history={},
        index_root=inputs.index_root,
        manifest=manifest,
        runtime=runtime,
        semantic_space=semantic_space,
        engine=engine,
        expected_attestation_sha256=inputs.attestation,
        hybrid_config_path=inputs.hybrid_config,
        active_generation_spec=generation_spec,
    )
    handler = handlers.get("search_by_image")
    if handler is None:
        raise ValueError("IMAGE_REFERENCE_DISABLED")
    result = handler(reference_id=args.reference_id, top_k=args.top_k)
    return _emit_product_result(result, runtime, is_index=False)


def _load_cli_video_reference_context():
    """Load an immutable context using a separately supplied registry commitment."""
    config_path = os.environ.get("VIP_FVS_VIDEO_REFERENCE_CONFIG_JSON")
    expected_commitment = os.environ.get("VIP_FVS_VIDEO_REFERENCE_EXPECTED_REGISTRY_SHA256")
    # If the independent commitment is missing, stay disabled without opening
    # the configured registry or any reference media.
    if not config_path or not expected_commitment:
        return None
    from .video_reference_context import (
        SyntheticVideoReferenceBootstrapAuthority,
        load_synthetic_video_reference_context,
    )

    authority = SyntheticVideoReferenceBootstrapAuthority(expected_commitment)
    return load_synthetic_video_reference_context(
        config_path,
        authority=authority,
        synthetic_video_encoder=_trusted_cli_video_reference_encoder,
    )


def _trusted_cli_video_reference_encoder(windows: Sequence[Any]):
    """Encode only synthetic fixture windows through the checked startup binding.

    This deterministic vector is deliberately static Python code. It is never
    selected by a CLI argument, environment variable, request field, or config
    value; the context loader still validates its output against the synthetic
    runtime profile before P3 can use it.
    """
    import numpy as np
    from .eg2_runtime import (
        ProcessorReceipt,
        VideoEmbeddingBatch,
        ordered_video_window_fingerprint,
    )

    submitted = tuple(windows)
    receipts = tuple(
        ProcessorReceipt(
            window_fingerprint=ordered_video_window_fingerprint(window),
            frame_ids=tuple(frame.frame_id for frame in window.frames),
            decoded_input_sha256s=tuple(
                frame.decoded_input_sha256 for frame in window.frames
            ),
            retained_frame_count=len(window.frames),
            output_frame_ids=tuple(frame.frame_id for frame in window.frames),
            evidence_scope="preflight",
            processor_tensor_sha256=None,
            model_consumed_tensor_sha256=None,
        )
        for window in submitted
    )
    vectors = np.tile(
        np.asarray([[1.0, 0.0]], dtype=np.float32), (len(submitted), 1),
    )
    return VideoEmbeddingBatch(vectors=vectors, receipts=receipts)


def _handle_search_by_video_command(args: Any) -> int:
    """Dispatch the stateless CLI route through P3 when enabled."""
    context = _load_cli_video_reference_context()
    if context is None:
        print(json.dumps({
            "command": "search-by-video",
            "status": "UNAVAILABLE",
            "error_code": "VIDEO_REFERENCE_DISABLED",
        }, sort_keys=True, separators=(",", ":")))
        return 1
    from .video_serving import search_by_video_reference

    result = dict(search_by_video_reference(context, args.reference_id, args.top_k))
    # CLI invocations have no shared history store, so prior-match provenance
    # cannot be asserted or restored across invocations.
    result["retrieval_provenance"] = "NOT_OBSERVED"
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0 if result.get("status") in {"OK", "NO_MATCH"} else 1


def _validate_run_inputs(args: Any) -> str | None:
    authorization = args.pilot_authorization
    if args.fake_embedder:
        supplied = (
            authorization, args.model_root, args.model_identity, args.model_revision,
            args.weights_sha256, args.source_snapshot_root, args.max_source_bytes,
            args.max_store_bytes,
        )
        if any(value is not None for value in supplied) or args.device != "cpu":
            raise StructuredRefusalError("FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS")
        return authorization
    required = {
        "--pilot-authorization": authorization,
        "--model-root": args.model_root,
        "--model-identity": args.model_identity,
        "--model-revision": args.model_revision,
        "--weights-sha256": args.weights_sha256,
        "--source-snapshot-root": args.source_snapshot_root,
        "--max-source-bytes": args.max_source_bytes,
        "--max-store-bytes": args.max_store_bytes,
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        raise StructuredRefusalError(
            "REAL_MODE_EXPLICIT_INPUTS_REQUIRED",
            details={"missing_flags": missing},
            message="REAL_MODE_EXPLICIT_INPUTS_REQUIRED:" + ",".join(missing),
        )
    return authorization


def _run_local_model_identity(
    args: Any, root: Path
) -> tuple[tuple[str, ...] | None, str, str]:
    from persistent_local_index.model_space import (
        SIGLIP2_BASE_PROCESSOR_ASSETS,
        TEXT_PREPROCESSING_CONTRACT,
        digest_processor_assets,
    )
    from persistent_local_index.siglip2_native import (
        AUTHENTIC_TEXT_CONTRACT,
        PINNED_SIGLIP2_BASE_WEIGHTS_SHA256,
    )

    is_siglip2 = (
        args.model_identity == "google/siglip2-base-patch16-224"
        or args.weights_sha256 == PINNED_SIGLIP2_BASE_WEIGHTS_SHA256
        or (root / "tokenizer.model").is_file()
    )
    processor_assets = SIGLIP2_BASE_PROCESSOR_ASSETS if is_siglip2 else None
    processor_digest = (
        digest_processor_assets(root, asset_names=processor_assets)
        if processor_assets is not None else digest_processor_assets(root)
    )
    text_contract = AUTHENTIC_TEXT_CONTRACT if is_siglip2 else TEXT_PREPROCESSING_CONTRACT
    return processor_assets, processor_digest, text_contract


def _open_run_local_runtime(args: Any) -> Any:
    from persistent_local_index.embedding import embed_images, embed_texts, load_session
    from persistent_local_index.local_model import LocalModelSpec, open_local_model
    from persistent_local_index.model_space import (
        EMBEDDING_DIM, EMBEDDING_DTYPE, SemanticSpace,
        digest_image_preprocessing_assets,
    )
    from .local_semantic import checked_runtime

    root = Path(args.model_root).resolve()
    processor_assets, processor_digest, text_contract = _run_local_model_identity(args, root)
    spec = LocalModelSpec(
        root, args.weights_sha256, processor_digest, args.model_revision,
        device=args.device, processor_assets=processor_assets,
    )
    handle = open_local_model(
        spec,
        loader=lambda checked_root, checked_device: load_session(
            checked_root, args.weights_sha256, device=checked_device
        ),
    )
    space = SemanticSpace(
        args.model_identity, args.model_revision, args.weights_sha256,
        processor_digest, digest_image_preprocessing_assets(root), text_contract,
        EMBEDDING_DIM, EMBEDDING_DTYPE, "l2",
    )
    return checked_runtime(
        image_embedder=lambda paths: embed_images(handle.runtime, paths),
        text_embedder=lambda texts: embed_texts(handle.runtime, texts),
        semantic_space=space, runtime_identity=args.model_identity,
    )


def _run_local_config(args: Any) -> Any:
    if args.fake_embedder:
        return None
    model_contract = SimpleNamespace(
        model_root=Path(args.model_root).resolve(),
        model_revision=args.model_revision,
        weights_sha256=args.weights_sha256,
    )
    return SimpleNamespace(
        runtime_factory=lambda: _open_run_local_runtime(args),
        model_contract=model_contract,
    )


def _run_vertical_slice_command(args: Any, synthetic_preflight: Any, admission_bindings: Any) -> dict[str, Any]:
    from .coordinator import run_vertical_slice

    authorization = _validate_run_inputs(args)
    local_config = _run_local_config(args)
    preflight_kwargs = ({"synthetic_preflight": synthetic_preflight,
                         "admission_bindings": admission_bindings}
                        if synthetic_preflight is not None else {})
    result: dict[str, Any] = run_vertical_slice(
        args.source,
        args.query,
        args.index_root,
        fake_embedder=args.fake_embedder,
        scenario=args.scenario,
        run_dir=args.run_dir,
        local_semantic_config=local_config,
        pilot_authorization=authorization,
        source_snapshot_root=args.source_snapshot_root,
        max_source_bytes=args.max_source_bytes,
        max_store_bytes=args.max_store_bytes,
        **preflight_kwargs,
    )
    return result


def _handle_source_select_command(args: Any) -> int:
    from .source_selection import build_selection_proposal, save_selection_proposal

    try:
        proposal = build_selection_proposal(args.source)
        save_selection_proposal(proposal, args.output)
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        print(json.dumps({
            "command": args.command,
            "error_code": "SOURCE_SELECTION_FAILED",
            "error_type": type(exc).__name__,
            "error": str(exc),
        }, sort_keys=True))
        return 1
    print(json.dumps({
        "command": args.command,
        "status": "UNVERIFIED_SELECTION_PROPOSAL",
        "proposal_id": proposal.proposal_id,
        "proposal_digest": proposal.proposal_digest,
        "entry_count": len(proposal.entries),
        "next_step": "AUTHENTICATED_DISCOVER_AUTHORITY_REQUIRED",
    }, sort_keys=True, separators=(",", ":")))
    return 0


def _handle_inspect_visual_evidence_command(args: Any) -> int:
    from .visual_rag_contracts import VisualEvidenceRequest
    from .visual_rag_evidence import inspect_visual_evidence, load_server_visual_rag_context

    try:
        ctx = load_server_visual_rag_context(args.visual_rag_config_json)
        cands = load_visual_candidates(args)
        bundle, image_bytes = inspect_visual_evidence(
            VisualEvidenceRequest(
                candidates=cands,
                include_images=bool(args.include_images),
                request_source_context_preview=args.request_source_context_preview,
            ),
            index_context=ctx.index_context,
            artifact_root=ctx.artifact_root,
            binding_manifest=ctx.binding_manifests,
            disclosure=ctx.disclosure,
            budget=ctx.budget,
        )
        encoded = encode_visual_response(args.command, bundle, image_bytes, ctx.budget)
        sys.stdout.write(encoded.decode("utf-8") + "\n")
        return 0
    except (OSError, PermissionError, TypeError, ValueError, RuntimeError) as exc:
        msg = str(exc).partition(":")[0]
        safe_code = msg if re.fullmatch(r"[A-Z][A-Z0-9_:-]{0,119}", msg) else "VISUAL_EVIDENCE_FAILED"
        print(
            json.dumps(
                {
                    "command": args.command,
                    "status": "ERROR",
                    "error_code": safe_code,
                    "error_type": type(exc).__name__,
                },
                sort_keys=True,
                separators=(",", ":"),
            )
        )
        return 1


def _personal_commands():
    workflow = (_handle_personal_local_run, "PERSONAL_LOCAL_WORKFLOW_FAILED")
    return {
        "personal-local-prepare-authorization": (
            _handle_personal_local_prepare_authorization, "PERSONAL_LOCAL_AUTHORIZATION_PREPARATION_FAILED",
        ),
        "personal-local-preview": (
            _handle_personal_local_preview, "PERSONAL_LOCAL_PREVIEW_FAILED",
        ),
        "personal-local-run": workflow,
        "personal-local-query": workflow,
        "personal-local-search": (
            _handle_personal_local_persistent_search, "PERSONAL_LOCAL_SEARCH_FAILED",
        ),
        "personal-local-search-prepare-authorization": (
            _handle_personal_local_search_prepare_authorization, "PERSONAL_LOCAL_SEARCH_AUTHORIZATION_PREPARATION_FAILED",
        ),
    }


def _run_personal_command(args: Any, handler, fallback: str) -> int:
    try:
        return handler(args)
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        code = str(exc).partition(":")[0]
        safe_code = code if re.fullmatch(r"[A-Z][A-Z0-9_:-]{0,119}", code) else fallback
        print(json.dumps({"command": args.command, "status": "ERROR", "error_code": safe_code},
                         sort_keys=True, separators=(",", ":")))
        return 1


def _query_video_v2(args: Any) -> int:
    from .local_v2_session import open_local_v2_from_transport_args
    session = None
    try:
        session = open_local_v2_from_transport_args(args)
        if session is None:
            raise ValueError("LOCAL_V2_OPERATOR_SELECTION_REQUIRED")
        result = dict(session.search(args.query, top_k=args.top_k))
        print(json.dumps(result, sort_keys=True, separators=(",", ":")))
        return 0 if result.get("status") in {"OK", "NO_MATCH"} else 1
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        code = str(exc).partition(":")[0]
        safe_code = code if re.fullmatch(r"[A-Z][A-Z0-9_:-]{0,119}", code) else "LOCAL_V2_SEARCH_FAILED"
        print(json.dumps({"command": args.command, "status": "ERROR", "error_code": safe_code},
                         sort_keys=True, separators=(",", ":")))
        return 1
    finally:
        if session is not None:
            session.close()


def main(argv: Sequence[str] | None = None) -> int:
    """Parse ``argv``, dispatch one command, and emit its JSON summary."""

    args = _parser().parse_args(argv)
    personal = _personal_commands().get(args.command)
    if personal is not None:
        return _run_personal_command(args, *personal)
    direct = {
        "query-video-v2": _query_video_v2,
        "source-select": _handle_source_select_command,
        "inspect-visual-evidence": _handle_inspect_visual_evidence_command,
    }
    if args.command in direct:
        return direct[args.command](args)
    references = {
        "search-by-image": (_handle_search_by_image_command, "IMAGE_REFERENCE_FAILED"),
        "search-by-video": (_handle_search_by_video_command, "VIDEO_REFERENCE_FAILED"),
    }
    if args.command in references:
        return run_reference_command(args, *references[args.command])
    try:
        synthetic_preflight, admission_bindings = _load_cli_synthetic_preflight(args)
        if args.command in {"analyze-local", "prepare-real", "resume-real", "preview-real", "preview-fixture"}:
            return _handle_preparation_command(args, synthetic_preflight, admission_bindings)
        if args.command in {"index-local", "index-multi", "query-local", "query-multi", "similar-multi", "query-video"}:
            return _handle_product_command(args, synthetic_preflight, admission_bindings)
        if args.command != "run":  # pragma: no cover - argparse enforces this
            return 2
        result = _run_vertical_slice_command(args, synthetic_preflight, admission_bindings)
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        return emit_command_error(args, exc)
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0 if result.get("all_checks_passed") is True else 1

if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())


__all__ = ["StructuredRefusalError", "main"]
