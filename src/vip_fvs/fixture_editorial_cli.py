"""Offline generated-media POINT-to-preview operator path."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from typing import Any

from . import cli
from ._preview_auth_io import seal_preview_evidence_pair


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _digest(value: Any) -> str:
    return _sha(_canonical(value))


def _read(path: str | Path) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"JSON_INPUT_INVALID:{path}") from exc


def _workspace(path: str | Path) -> Path:
    root = Path(path).expanduser().absolute()
    if root.is_symlink() or not root.is_dir():
        raise ValueError("FIXTURE_WORKSPACE_INVALID")
    return root.resolve(strict=True)


def _contained_regular(root: Path, relative: str, *, directory: bool = False) -> Path:
    path = root / relative
    current = root
    for part in Path(relative).parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("FIXTURE_PATH_SYMLINK_REFUSED")
    if directory:
        if not path.is_dir():
            raise ValueError("FIXTURE_DIRECTORY_REQUIRED:" + relative)
    else:
        try:
            metadata = path.lstat()
        except OSError as exc:
            raise ValueError("FIXTURE_FILE_REQUIRED:" + relative) from exc
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError("FIXTURE_REGULAR_FILE_REQUIRED:" + relative)
        if metadata.st_nlink != 1:
            raise ValueError("FIXTURE_PATH_LINK_COUNT_INVALID:" + relative)
    return path


def _fixture_recipe_digest(source: Path, ffmpeg: Path) -> str:
    """Regenerate the fixed three-frame testsrc recipe and compare exact bytes."""
    if source.stat().st_size > 32 * 1024 * 1024:
        raise ValueError("FIXTURE_SOURCE_SIZE_LIMIT")
    with tempfile.TemporaryDirectory(prefix="vip-fvs-fixture-recipe-") as temporary:
        expected = Path(temporary) / "generated.mp4"
        try:
            subprocess.run([str(ffmpeg), "-v", "error", "-y", "-f", "lavfi", "-i",
                "testsrc=size=160x90:rate=25", "-frames:v", "3", "-c:v", "mpeg4", "-g", "3",
                "-pix_fmt", "yuv420p", "-video_track_timescale", "1000", str(expected)],
                shell=False, check=True, capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValueError("FIXTURE_RECIPE_GENERATION_FAILED") from exc
        actual_bytes, expected_bytes = source.read_bytes(), expected.read_bytes()
        if actual_bytes != expected_bytes:
            raise ValueError("FIXTURE_RECIPE_MISMATCH")
        return _sha(actual_bytes)


def _index_manifest(index_root: Path, generation_id: str, engine: Any, space: Any) -> tuple[Path, bytes]:
    from persistent_local_index.model_space import load_manifest, validate_manifest_compatibility

    expected_spec = engine.build_generation_spec(space)
    if generation_id != expected_spec.generation_id:
        raise ValueError("FIXTURE_INDEX_GENERATION_MISMATCH")
    generation = index_root / "generations" / generation_id
    manifest_path = _contained_regular(index_root, f"generations/{generation_id}/manifest.json")
    if generation.is_symlink():
        raise ValueError("FIXTURE_PATH_SYMLINK_REFUSED")
    raw = manifest_path.read_bytes()
    validate_manifest_compatibility(load_manifest(manifest_path), expected_spec)
    return manifest_path, raw


def _prepare(args: argparse.Namespace) -> dict[str, Any]:
    from gate3.authority import RECORD_KIND_REFINEMENT, evidence_digest
    from .coordinator import query_local_index
    from .refinement_adapter import refine_retrieval_candidate
    from .review_bundle import ReviewBundle, save_review_bundle
    from .semantic_index import PersistentLocalSemanticIndexEngine

    workspace = _workspace(args.workspace)
    interval = _read(_contained_regular(workspace, "interval.json"))
    if not isinstance(interval, dict) or set(interval) != {"start_pts", "end_pts"}:
        raise ValueError("SOURCE_PTS_INTERVAL_REQUIRED")
    start, end = interval["start_pts"], interval["end_pts"]
    if any(isinstance(value, bool) or not isinstance(value, int) for value in (start, end)) or end <= start:
        raise ValueError("SOURCE_PTS_INTERVAL_INVALID")
    source = _contained_regular(workspace, "source/generated.mp4")
    provenance_path = _contained_regular(workspace, "source/provenance.json")
    index_root = _contained_regular(workspace, "index", directory=True)
    output = workspace / "prepared"
    if source == output or source.is_relative_to(output):
        raise ValueError("FIXTURE_SOURCE_OUTPUT_OVERLAP")
    ffprobe, ffmpeg = Path(args.ffprobe).resolve(strict=True), Path(args.ffmpeg).resolve(strict=True)
    source_digest = _fixture_recipe_digest(source, ffmpeg)
    cli._fixture_provenance(source, provenance_path)
    profile_path = _contained_regular(workspace, "profile.json") if (workspace / "profile.json").exists() else None
    profile = cli._fake_profile_runtime(str(profile_path)) if profile_path else None
    runtime = profile or cli._fake_runtime()
    space = runtime.semantic_space
    engine = PersistentLocalSemanticIndexEngine()
    expected_spec = engine.build_generation_spec(space)
    manifest_path, manifest_before = _index_manifest(index_root, expected_spec.generation_id, engine, space)
    retrieval = query_local_index(index_root, args.query, runtime=runtime, semantic_space=space,
                                  engine=engine, top_k=1)
    _, manifest_after = _index_manifest(index_root, expected_spec.generation_id, engine, space)
    if manifest_before != manifest_after:
        raise ValueError("FIXTURE_INDEX_CHANGED_DURING_QUERY")
    if len(retrieval["hits"]) != 1:
        raise ValueError("FIXTURE_POINT_REQUIRED")
    hit = retrieval["hits"][0]
    if hit.get("source_sha256") != source_digest:
        raise ValueError("FIXTURE_POINT_SOURCE_MISMATCH")
    if hit.get("location_kind", "POINT") != "POINT":
        raise ValueError("FIXTURE_POINT_REQUIRED")
    if hit.get("stream_index") is None or hit.get("pts") is None:
        raise ValueError("FIXTURE_POINT_PROVENANCE_REQUIRED")

    revision = args.source_revision_id
    refined = refine_retrieval_candidate(
        hit, source_path=source, source_revision_id=revision, requested_pts=(start, end),
        stream_index=hit["stream_index"], selected_stream_index=hit["stream_index"],
        attempt_id=args.attempt_id,
    )
    refinement = dict(refined.measured_refinement)
    if not refined.binding_eligible or refinement.get("evidence_class") != "MEASURED":
        raise ValueError("FIXTURE_REFINEMENT_NOT_MEASURED")

    output.mkdir(parents=True, exist_ok=False)
    probe_payload = cli._fixture_source_probe(source, ffprobe)
    probe_bytes = _canonical(probe_payload) + b"\n"
    probe_path = output / "source-probe.json"
    probe_path.write_bytes(probe_bytes)
    timebase = dict(refinement["time_base"])
    refinement.update({
        "source_probe_artifact_ref": str(probe_path), "source_probe_digest": _sha(probe_bytes),
        "source_pts_interval": {"start": start, "end": end, "time_domain": "source_pts", "endpoint_semantics": "half_open"},
        "timebase": timebase, "selected_stream_index": hit["stream_index"],
        "evidence_artifact_ref": str(output / "refinement.json"),
    })
    refinement["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, refinement)
    refinement_path = output / "refinement.json"
    refinement_path.write_bytes(_canonical(refinement) + b"\n")

    query_digest = _sha(args.query.encode())
    candidate_id = f"candidate:{retrieval['generation_id']}:{hit['row_id']}"
    candidate_digest = _digest({"source_sha256": source_digest, "row_id": hit["row_id"], "pts": hit["pts"],
        "timebase_num": hit["timebase_num"], "timebase_den": hit["timebase_den"],
        "stream_index": hit["stream_index"], "query_digest": query_digest})
    model = space.model_identity
    payload = {
        "bundle_id": f"fixture-bundle:{args.attempt_id}", "run_id": args.run_id,
        "created_at": "2026-11-18T00:00:00Z", "review_status": "AWAITING_EDITORIAL_DECISION",
        "source": {"source_revision_id": revision, "source_sha256": source_digest,
            "source_byte_count": source.stat().st_size, "selected_stream_index": hit["stream_index"],
            "timebase": timebase, "probe_artifact_ref": str(probe_path), "probe_digest": _sha(probe_bytes)},
        "authorization": {"discovery_policy_ref": "synthetic-fixture", "refinement_policy_ref": "synthetic-fixture",
            "policy_digest": _digest({"policy": "synthetic-fixture"}), "scope_digest": _digest({"source": source_digest})},
        "query": {"query_id": f"query:{args.run_id}", "text": args.query, "digest": query_digest},
        "generation": {"attempt_id": args.attempt_id, "generation_id": retrieval["generation_id"],
            "semantic_space_id": retrieval["space_id"], "model_identity": model,
            "model_revision": space.frozen_revision, "weights_digest": space.weights_sha256,
            "processor_digest": space.processor_digest, "index_ref": str(index_root),
            "index_digest": _sha(manifest_before), "input_digest": source_digest},
        "candidate": {"candidate_id": candidate_id, "rank": hit["rank"], "score": hit["score"],
            "evidence_class": "MATCHED", "binding_eligible": False, "assertion_digest": candidate_digest,
            "semantic_interval": None},
        "candidate_provenance": {"schema_id": "vip_fvs.candidate_provenance.point.v1", "location_kind": "POINT",
            "location": {"domain": "source_pts", "pts": hit["pts"], "timebase": {"numerator": timebase["num"], "denominator": timebase["den"]}},
            "candidate_assertion_ref": candidate_id, "candidate_digest": candidate_digest,
            "source_revision_id": revision, "source_sha256": source_digest, "stream_index": hit["stream_index"],
            "query_digest": query_digest, "generation_id": retrieval["generation_id"], "model_id": model,
            "index_generation_id": str(index_root), "evidence_class": "MATCHED", "binding_eligible": False},
        "refinement": {"refinement_id": refinement["refinement_id"], "status": "MEASURED",
            "source_revision_id": revision, "selected_stream_index": hit["stream_index"],
            "source_pts_interval": {"start": start, "end": end, "time_domain": "source_pts", "endpoint_semantics": "half_open"},
            "timebase": timebase, "attempt_id": refinement["attempt_id"], "evidence_artifact_ref": str(refinement_path),
            "evidence_digest": refinement["evidence_digest"], "evidence_class": "MEASURED"},
        "presentation": {"display_only": True, "start_seconds": 0.0, "end_seconds": 1.0},
        "dependency_digest": "0" * 64, "decision": None,
    }
    bundle = ReviewBundle.create(payload, run_id=args.run_id, bundle_id=payload["bundle_id"], created_at=payload["created_at"])
    path = save_review_bundle(bundle, output / "review-bundle.json")
    from .review_bundle import load_review_bundle
    reopened = load_review_bundle(path)
    return {"bundle_path": str(path), "record_digest": reopened.record_digest,
            "point_pts": hit["pts"], "requested_pts": [start, end], "generation_id": retrieval["generation_id"],
            "binding_eligible": False, "evidence_class": "MATCHED"}


@dataclass(frozen=True)
class _FixturePreviewInputs:
    source: Path
    source_digest: str
    refinement_path: Path
    probe_path: Path
    index_root: Path


def _require_all_equal(pairs: tuple[tuple[Any, Any], ...], error_code: str) -> None:
    for actual, expected in pairs:
        if actual != expected:
            raise ValueError(error_code)


def _validate_fixture_bundle_locators(
    payload: dict[str, Any],
    inputs: _FixturePreviewInputs,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    source_record = payload.get("source")
    refinement_record = payload.get("refinement")
    generation = payload.get("generation")
    if not all(isinstance(item, dict) for item in (source_record, refinement_record, generation)):
        raise ValueError("FIXTURE_LOCATOR_MISMATCH")
    request_identity = refinement_record.get("request_identity")
    request = request_identity.get("request") if isinstance(request_identity, dict) else None
    if not isinstance(request, dict):
        raise ValueError("FIXTURE_LOCATOR_MISMATCH")
    _require_all_equal(
        (
            (request.get("source_locator"), str(inputs.source.resolve(strict=True))),
            (source_record.get("source_sha256"), inputs.source_digest),
            (refinement_record.get("evidence_artifact_ref"), str(inputs.refinement_path)),
            (source_record.get("probe_artifact_ref"), str(inputs.probe_path)),
            (generation.get("index_ref"), str(inputs.index_root)),
        ),
        "FIXTURE_LOCATOR_MISMATCH",
    )
    return source_record, refinement_record, generation


def _validate_fixture_refinement_artifact(
    refinement_artifact: Any,
    payload: dict[str, Any],
    inputs: _FixturePreviewInputs,
    probe_digest: str,
) -> None:
    source_record = payload["source"]
    refinement_record = payload["refinement"]
    interval = refinement_record.get("source_pts_interval")
    if not isinstance(interval, dict) or not isinstance(refinement_artifact, dict):
        raise ValueError("FIXTURE_REFINEMENT_LOCATOR_OR_SOURCE_MISMATCH")
    _require_all_equal(
        (
            (refinement_artifact.get("source_probe_artifact_ref"), str(inputs.probe_path)),
            (refinement_artifact.get("source_probe_digest"), probe_digest),
            (refinement_artifact.get("source_content_digest"), inputs.source_digest),
            (refinement_artifact.get("source_revision_id"), source_record.get("source_revision_id")),
            (refinement_artifact.get("refinement_id"), refinement_record.get("refinement_id")),
            (refinement_artifact.get("start_ticks"), interval.get("start")),
            (refinement_artifact.get("end_ticks"), interval.get("end")),
            (refinement_artifact.get("time_base"), refinement_record.get("timebase")),
        ),
        "FIXTURE_REFINEMENT_LOCATOR_OR_SOURCE_MISMATCH",
    )


def _preview(args: argparse.Namespace) -> dict[str, Any]:
    from .editorial_plan import editorial_decision, build_fixture_plan_from_review_bundle
    from .local_preview import LocalPreviewAdapter, PreviewAuthorization, tool_configuration_digest
    from .real_plan import save_real_plan
    from .real_preview_qc import TechnicalQC
    from .real_preview_receipt import build_fixture_preview_receipt, save_fixture_preview_receipt
    from .real_preview_verifier import verify_preview
    from .semantic_index import PersistentLocalSemanticIndexEngine

    workspace = _workspace(args.workspace)
    source = _contained_regular(workspace, "source/generated.mp4")
    provenance_path = _contained_regular(workspace, "source/provenance.json")
    bundle_path = _contained_regular(workspace, "prepared/review-bundle.json")
    refinement_path = _contained_regular(workspace, "prepared/refinement.json")
    probe_path = _contained_regular(workspace, "prepared/source-probe.json")
    index_root = _contained_regular(workspace, "index", directory=True)
    if not (workspace / "decision.json").exists():
        raise ValueError("FIXTURE_DECISION_REQUIRED")
    decision_path = _contained_regular(workspace, "decision.json")
    ffprobe, ffmpeg = Path(args.ffprobe).resolve(strict=True), Path(args.ffmpeg).resolve(strict=True)
    source_digest = _fixture_recipe_digest(source, ffmpeg)
    cli._fixture_provenance(source, provenance_path)
    bundle = _read(bundle_path)
    if not isinstance(bundle, dict) or bundle.get("record_schema_version") != "vip_fvs.review_bundle.v4":
        raise ValueError("FIXTURE_BUNDLE_V4_REQUIRED")
    payload = bundle.get("payload")
    if not isinstance(payload, dict):
        raise ValueError("FIXTURE_BUNDLE_INVALID")
    inputs = _FixturePreviewInputs(
        source=source,
        source_digest=source_digest,
        refinement_path=refinement_path,
        probe_path=probe_path,
        index_root=index_root,
    )
    source_record, _, generation = _validate_fixture_bundle_locators(payload, inputs)
    probe_digest = _sha(probe_path.read_bytes())
    if probe_digest != source_record.get("probe_digest"):
        raise ValueError("FIXTURE_PROBE_DIGEST_MISMATCH")
    _validate_fixture_refinement_artifact(_read(refinement_path), payload, inputs, probe_digest)
    profile_path = workspace / "profile.json"
    profile = cli._fake_profile_runtime(str(_contained_regular(workspace, "profile.json"))) if profile_path.exists() else None
    runtime = profile or cli._fake_runtime()
    engine = PersistentLocalSemanticIndexEngine()
    _, manifest_bytes = _index_manifest(index_root, generation.get("generation_id", ""), engine, runtime.semantic_space)
    if _sha(manifest_bytes) != generation.get("index_digest"):
        raise ValueError("FIXTURE_INDEX_FINGERPRINT_MISMATCH")
    decision_record = _read(decision_path)
    if not isinstance(decision_record, dict) or set(decision_record) != {"decision_id", "principal_kind", "principal_ref", "refinement_id", "plan_revision", "decision_class", "rationale", "fixture_scope"}:
        raise ValueError("FIXTURE_DECISION_INVALID")
    decision = editorial_decision(**decision_record)
    output = workspace / "preview"
    if output.exists():
        raise ValueError("FIXTURE_OUTPUT_EXISTS")
    artifacts = build_fixture_plan_from_review_bundle(bundle_path, fixture_provenance_path=provenance_path,
        decision=decision, plan_id=args.plan_id, plan_revision=args.plan_revision)
    output.mkdir(parents=True, exist_ok=False)
    plan_path = save_real_plan(artifacts, output / "plan.json")
    probe_id, ffmpeg_id = {"sha256": _sha(ffprobe.read_bytes())}, {"sha256": _sha(ffmpeg.read_bytes())}
    refinement = artifacts.plan.pinned_refinements[decision.decided_on_refinement]
    auth = PreviewAuthorization.create(authorization_id=f"fixture-auth:{args.run_id}", policy_identity="local-fixture-preview",
        scope="NON_PRODUCTION_PREVIEW", plan_digest=artifacts.plan_digest,
        source_revision_id=refinement["source_revision_id"], source_sha256=refinement["source_content_digest"],
        placement_digest=_digest(artifacts.placement.to_record()), mapping_digest=artifacts.mapping_digest,
        output_root=output, ffprobe_tool_digest=probe_id["sha256"], ffmpeg_tool_digest=ffmpeg_id["sha256"],
        tool_config_digest=tool_configuration_digest(probe_id, ffmpeg_id), expires_at="2099-01-01T00:00:00Z")
    preview = LocalPreviewAdapter().render_preview(artifacts, authorization=auth, source_path=source,
        output_root=output, ffprobe_executable=ffprobe, ffmpeg_executable=ffmpeg, producer_attempt_id=f"{args.attempt_id}:producer")
    verification = verify_preview(preview, source_path=source, attempt_id=args.attempt_id,
        plan_artifacts=artifacts, authorization=auth, strict_artifact_digests=True,
        probe_runner=subprocess.run, source_probe_runner=subprocess.run)
    qc = TechnicalQC.evaluate(verification, attempt_id=args.attempt_id)
    verifier_path, qc_path = seal_preview_evidence_pair(
        verification.to_record(), qc.to_record(), output_root=output,
    )
    receipt = build_fixture_preview_receipt(plan_artifacts=artifacts, authorization=auth, preview=preview,
        verifier=verification.to_record(), technical_qc=qc.to_record(), run_id=args.run_id,
        attempt_id=args.attempt_id, plan_ref=str(plan_path), verifier_ref=str(verifier_path), technical_qc_ref=str(qc_path))
    receipt_path = save_fixture_preview_receipt(receipt, output / "preview-receipt.json", authorized_output_root=output)
    return {"status": "PASS" if verification.status == qc.status == "PASS" else "FAIL",
        "receipt_path": str(receipt_path), "receipt_digest": receipt.record_digest,
        "export_eligible": False, "production_eligible": False}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare", help="query an existing generated fixture index and seal a v4 POINT bundle")
    for name in ("workspace", "source-revision-id", "query", "run-id", "attempt-id", "ffprobe", "ffmpeg"):
        prepare.add_argument("--" + name, required=True)
    preview = commands.add_parser("preview", help="make a fixture preview using a caller-supplied decision JSON")
    for name in ("workspace", "ffprobe", "ffmpeg", "run-id", "attempt-id"):
        preview.add_argument("--" + name, required=True)
    preview.set_defaults(plan_id="fixture-plan", plan_revision=1)
    args = parser.parse_args(argv)
    try:
        result = _prepare(args) if args.command == "prepare" else _preview(args)
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
