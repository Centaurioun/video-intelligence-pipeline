"""Offline generated-media POINT-to-preview operator path."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

from . import cli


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


def _prepare(args: argparse.Namespace) -> dict[str, Any]:
    from gate3.authority import RECORD_KIND_REFINEMENT, evidence_digest
    from .coordinator import query_local_index
    from .refinement_adapter import refine_retrieval_candidate
    from .review_bundle import ReviewBundle, save_review_bundle
    from .semantic_index import PersistentLocalSemanticIndexEngine

    interval = _read(args.interval)
    if not isinstance(interval, dict) or set(interval) != {"start_pts", "end_pts"}:
        raise ValueError("SOURCE_PTS_INTERVAL_REQUIRED")
    start, end = interval["start_pts"], interval["end_pts"]
    if any(isinstance(value, bool) or not isinstance(value, int) for value in (start, end)) or end <= start:
        raise ValueError("SOURCE_PTS_INTERVAL_INVALID")
    named_source = Path(args.source).expanduser().absolute()
    if named_source.is_symlink():
        raise ValueError("FIXTURE_SOURCE_SYMLINK_REFUSED")
    source = named_source.resolve(strict=True)
    index_root = Path(args.index_root).resolve(strict=True)
    output = Path(args.output).resolve()
    if source == output or source.is_relative_to(output):
        raise ValueError("FIXTURE_SOURCE_OUTPUT_OVERLAP")
    ffprobe = Path(args.ffprobe).resolve(strict=True)
    cli._fixture_provenance(source, Path(args.provenance))
    profile = cli._fake_profile_runtime(args.model_profile_json) if args.model_profile_json else None
    runtime = profile or cli._fake_runtime()
    space = runtime.semantic_space
    retrieval = query_local_index(index_root, args.query, runtime=runtime, semantic_space=space,
                                  engine=PersistentLocalSemanticIndexEngine(), top_k=1)
    if len(retrieval["hits"]) != 1:
        raise ValueError("FIXTURE_POINT_REQUIRED")
    hit = retrieval["hits"][0]
    source_digest = _sha(source.read_bytes())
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
            "index_digest": _sha(str(index_root).encode()), "input_digest": source_digest},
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


def _preview(args: argparse.Namespace) -> dict[str, Any]:
    from .editorial_plan import editorial_decision, build_fixture_plan_from_review_bundle
    from .local_preview import LocalPreviewAdapter, PreviewAuthorization, tool_configuration_digest
    from .real_plan import save_real_plan
    from .real_preview_qc import TechnicalQC
    from .real_preview_receipt import build_fixture_preview_receipt, save_fixture_preview_receipt
    from .real_preview_verifier import verify_preview

    if not args.decision:
        raise ValueError("FIXTURE_DECISION_REQUIRED")
    bundle = _read(args.bundle)
    decision_record = _read(args.decision)
    if not isinstance(decision_record, dict) or set(decision_record) != {"decision_id", "principal_kind", "principal_ref", "refinement_id", "plan_revision", "decision_class", "rationale", "fixture_scope"}:
        raise ValueError("FIXTURE_DECISION_INVALID")
    decision = editorial_decision(**decision_record)
    bundle_path, output = Path(args.bundle).resolve(strict=True), Path(args.output_root).resolve()
    source = Path(bundle["payload"]["refinement"]["request_identity"]["request"]["source_locator"]).resolve(strict=True)
    if source == output or source.is_relative_to(output):
        raise ValueError("FIXTURE_SOURCE_OUTPUT_OVERLAP")
    ffprobe, ffmpeg = Path(args.ffprobe).resolve(strict=True), Path(args.ffmpeg).resolve(strict=True)
    from .editorial_plan import build_fixture_plan_from_review_bundle
    artifacts = build_fixture_plan_from_review_bundle(bundle_path, fixture_provenance_path=args.provenance,
        decision=decision, plan_id=args.plan_id, plan_revision=args.plan_revision)
    output.mkdir(parents=True, exist_ok=False)
    plan_path = save_real_plan(artifacts, output / "plan.json")
    probe_id, ffmpeg_id = {"sha256": _sha(ffprobe.read_bytes())}, {"sha256": _sha(ffmpeg.read_bytes())}
    refinement = artifacts.plan.pinned_refinements[decision.decided_on_refinement]
    auth = PreviewAuthorization(authorization_id=f"fixture-auth:{args.run_id}", policy_identity="local-fixture-preview",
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
    verifier_path, qc_path = output / "verifier.json", output / "technical-qc.json"
    verifier_path.write_bytes(_canonical(verification.to_record()) + b"\n")
    qc_path.write_bytes(_canonical(qc.to_record()) + b"\n")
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
    for name in ("source", "provenance", "index-root", "source-revision-id", "query", "interval", "output", "run-id", "attempt-id", "ffprobe"):
        prepare.add_argument("--" + name, required=True)
    prepare.add_argument("--model-profile-json")
    preview = commands.add_parser("preview", help="make a fixture preview using a caller-supplied decision JSON")
    for name in ("bundle", "provenance", "output-root", "ffprobe", "ffmpeg", "run-id", "attempt-id"):
        preview.add_argument("--" + name, required=True)
    preview.add_argument("--decision")
    preview.add_argument("--plan-id", default="fixture-plan")
    preview.add_argument("--plan-revision", type=int, default=1)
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
