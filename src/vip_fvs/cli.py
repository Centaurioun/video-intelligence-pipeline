"""Command-line entry point for the local functional vertical slice."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from .human_decision import load_human_decision
from .real_plan import build_real_edit_plan, save_real_plan
from .real_receipt import (build_decision_receipt, build_preparation_receipt,
                           load_real_receipt, save_real_receipt)
from .real_source_service import RealSourceRequest, prepare_real_source
from .review_bundle import load_review_bundle


def _canonical_digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                   ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _load_preview_authorization(path: Path, *, output_root: Path):
    """Load the exact, digest-bound preview authorization envelope."""
    from .local_preview import PreviewAuthorization
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("preview authorization must be an object")
    # Accept either the sealed record itself or a deliberately explicit wrapper.
    record = raw.get("authorization", raw)
    if not isinstance(record, dict):
        raise ValueError("preview authorization record is missing")
    record = dict(record)
    record["output_root"] = Path(record.get("output_root", output_root))
    return PreviewAuthorization(**record)


def _verify_preview_artifact(artifact: Any, *, source: Path, attempt_id: str) -> dict[str, Any]:
    """Independently re-read bytes and reconcile the adapter's envelope."""
    source_bytes = source.read_bytes()
    output_bytes = artifact.output_path.read_bytes()
    checks = {
        "source_digest": hashlib.sha256(source_bytes).hexdigest() == artifact.source_sha256_after == artifact.source_sha256_before,
        "source_bytes": len(source_bytes) == artifact.source_byte_count_after == artifact.source_byte_count_before,
        "output_digest": hashlib.sha256(output_bytes).hexdigest() == artifact.output_sha256,
        "output_bytes": len(output_bytes) == artifact.output_bytes and len(output_bytes) > 0,
        "attempt_bound": bool(attempt_id.strip()),
        "non_production": artifact.production_eligible is False and artifact.export_eligible is False,
    }
    return {"status": "PASS" if all(checks.values()) else "FAIL", "checks": checks,
            "output_sha256": artifact.output_sha256, "output_bytes": len(output_bytes)}


def _save_preview_receipt(record: dict[str, Any], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    if path.exists():
        if path.read_text(encoding="utf-8").rstrip("\n") != data:
            raise ValueError("sealed preview receipt differs")
        return path
    path.write_text(data + "\n", encoding="utf-8")
    return path


def _preview_real(args: Any) -> dict[str, Any]:
    """Run the explicitly authorized local REAL preview chain."""
    from .local_preview import LocalPreviewAdapter
    from .real_plan import load_real_plan

    plan_path = Path(args.plan).resolve()
    source = Path(args.source).resolve()
    output_root = Path(args.output_root).resolve()
    artifacts = load_real_plan(plan_path)
    authorization = _load_preview_authorization(Path(args.authorization).resolve(), output_root=output_root)
    if authorization.output_root != output_root:
        raise ValueError("preview authorization output root mismatch")
    artifact = LocalPreviewAdapter().render_preview(
        artifacts, authorization=authorization, source_path=source,
        output_root=output_root, ffprobe_executable=Path(args.ffprobe_executable).resolve(),
        ffmpeg_executable=Path(args.ffmpeg_executable).resolve(),
    )
    verifier = _verify_preview_artifact(artifact, source=source, attempt_id=args.attempt_id)
    qc_checks = {
        "verifier_pass": verifier["status"] == "PASS",
        "source_preserved": artifact.source_sha256_before == artifact.source_sha256_after,
        "bounded_output": 0 < artifact.output_bytes <= authorization.max_output_bytes,
        "mapping_state_explicit": artifact.mapping_state == "NOT_OBSERVED",
    }
    qc = {"status": "PASS" if all(qc_checks.values()) else "FAIL", "checks": qc_checks}
    status = "PASS" if verifier["status"] == "PASS" and qc["status"] == "PASS" else "FAIL"
    receipt = {
        "schema": "vip_fvs.real_preview_receipt.v1",
        "scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW", "status": status,
        "run_id": args.run_id, "attempt_id": args.attempt_id,
        "source": {"path": str(source), "revision_id": artifact.source_revision_id,
                    "sha256": artifact.source_sha256_after, "byte_count": artifact.source_byte_count_after},
        "plan": {"path": str(plan_path), "digest": artifact.plan_digest},
        "placement_digest": artifact.placement_digest, "mapping_digest": artifact.mapping_digest,
        "authorization_digest": artifact.authorization_digest,
        "preview": {"path": str(artifact.output_path), "sha256": artifact.output_sha256,
                    "byte_count": artifact.output_bytes, "start_pts": artifact.source_start_pts,
                    "end_pts": artifact.source_end_pts, "mapping_state": artifact.mapping_state},
        "verifier": verifier, "technical_qc": qc,
        "production_eligible": False, "export_eligible": False,
        "network_allowed": False, "synthetic": False,
        "NOT_OBSERVED": ["visual observation", "audio observation", "production render correctness",
                          "editorial suitability", "rendered-output source-frame mapping"],
    }
    receipt["receipt_digest"] = _canonical_digest(receipt)
    receipt_path = _save_preview_receipt(receipt, Path(args.receipt_path).resolve()
                                         if args.receipt_path else output_root / "preview-receipt.json")
    return {"scope": receipt["scope"], "status": status, "receipt_path": str(receipt_path),
            "receipt_digest": receipt["receipt_digest"], "preview_path": str(artifact.output_path),
            "verifier_status": verifier["status"], "technical_qc_status": qc["status"]}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vip-fvs")
    subparsers = parser.add_subparsers(dest="command", required=True)
    run = subparsers.add_parser("run", help="run one local/synthetic slice")
    run.add_argument("--source", required=True, help="local source path")
    run.add_argument("--query", required=True, help="natural-language query")
    run.add_argument("--index-root", required=True, help="local index root")
    run.add_argument("--fake-embedder", action="store_true", help="use deterministic test embeddings")
    run.add_argument("--scenario", default="cfr_4s_shape")
    run.add_argument("--run-dir", default=None)
    run.add_argument("--pilot-authorization", default=None,
                     help="exact owner authorization artifact (required for real mode)")
    run.add_argument("--model-root", default=None)
    run.add_argument("--model-identity", default=None)
    run.add_argument("--model-revision", default=None)
    run.add_argument("--weights-sha256", default=None)
    run.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    prepare = subparsers.add_parser("prepare-real", help="prepare one explicitly local REAL source")
    prepare.add_argument("--source", required=True)
    prepare.add_argument("--query", required=True)
    prepare.add_argument("--index-root", required=True)
    prepare.add_argument("--output-root", required=True)
    prepare.add_argument("--run-dir", required=True)
    prepare.add_argument("--source-revision-id", required=True)
    prepare.add_argument("--attempt-id", required=True)
    prepare.add_argument("--pilot-authorization", required=True)
    prepare.add_argument("--model-root", required=True)
    prepare.add_argument("--model-identity", required=True)
    prepare.add_argument("--model-revision", required=True)
    prepare.add_argument("--weights-sha256", required=True)
    prepare.add_argument("--probe-executable", required=True)
    prepare.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    resume = subparsers.add_parser("resume-real", help="resume a sealed REAL editorial decision")
    resume.add_argument("--bundle", required=True)
    resume.add_argument("--decision", required=True)
    resume.add_argument("--output-root", required=True)
    resume.add_argument("--run-id", required=True)
    resume.add_argument("--attempt-id", required=True)
    resume.add_argument("--plan-id", default=None)
    resume.add_argument("--plan-revision", type=int, default=1)
    preview = subparsers.add_parser("preview-real", help="materialize one authorized local REAL preview")
    preview.add_argument("--plan", required=True, help="sealed REAL plan JSON")
    preview.add_argument("--authorization", required=True, help="exact preview authorization JSON")
    preview.add_argument("--source", required=True, help="local source path")
    preview.add_argument("--output-root", required=True, help="authorized preview output root")
    preview.add_argument("--ffprobe-executable", "--ffprobe", required=True)
    preview.add_argument("--ffmpeg-executable", "--ffmpeg", required=True)
    preview.add_argument("--run-id", required=True)
    preview.add_argument("--attempt-id", required=True)
    preview.add_argument("--receipt-path", default=None)
    return parser


def _real_runtime(args: Any) -> Any:
    """Open the already-authorized local runtime; never a fake fallback."""
    from persistent_local_index.embedding import embed_images, embed_texts, load_session
    from persistent_local_index.local_model import LocalModelSpec, open_local_model
    from persistent_local_index.model_space import (EMBEDDING_DIM, EMBEDDING_DTYPE,
        TEXT_PREPROCESSING_CONTRACT, SemanticSpace, digest_image_preprocessing_assets,
        digest_processor_assets)
    root = Path(args.model_root).resolve()
    processor_digest = digest_processor_assets(root)
    spec = LocalModelSpec(root, args.weights_sha256, processor_digest, args.model_revision, device=args.device)
    handle = open_local_model(spec, loader=lambda checked_root, checked_device: load_session(checked_root, args.weights_sha256, device=checked_device))
    space = SemanticSpace(args.model_identity, args.model_revision, args.weights_sha256,
                          processor_digest, digest_image_preprocessing_assets(root),
                          TEXT_PREPROCESSING_CONTRACT, EMBEDDING_DIM, EMBEDDING_DTYPE, "l2")
    from .local_semantic import checked_runtime
    return checked_runtime(image_embedder=lambda paths: embed_images(handle.runtime, paths),
                           text_embedder=lambda texts: embed_texts(handle.runtime, texts),
                           semantic_space=space, runtime_identity=args.model_identity)


def _prepare_real(args: Any) -> dict[str, Any]:
    runtime = _real_runtime(args)
    request = RealSourceRequest(source_path=Path(args.source), query=args.query,
        authorization={"discovery_policy_ref": args.pilot_authorization,
                       "refinement_policy_ref": args.pilot_authorization},
        runtime=runtime, index_root=Path(args.index_root), output_root=Path(args.output_root),
        run_dir=Path(args.run_dir), source_revision_id=args.source_revision_id,
        attempt_id=args.attempt_id, probe_executable=Path(args.probe_executable))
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


def main(argv: Sequence[str] | None = None) -> int:
    """Parse ``argv``, run the slice, and emit exactly one JSON summary."""

    args = _parser().parse_args(argv)
    try:
        if args.command == "prepare-real":
            result = _prepare_real(args)
            print(json.dumps(result, sort_keys=True, separators=(",", ":")))
            return 0
        if args.command == "resume-real":
            result = _resume_real(args)
            print(json.dumps(result, sort_keys=True, separators=(",", ":")))
            return 0
        if args.command == "preview-real":
            result = _preview_real(args)
            print(json.dumps(result, sort_keys=True, separators=(",", ":")))
            return 0 if result.get("status") == "PASS" else 1
        if args.command != "run":  # pragma: no cover - argparse enforces this
            return 2
        from .coordinator import run_vertical_slice
        local_config = None
        authorization = args.pilot_authorization
        if not args.fake_embedder:
            required = {
                "--pilot-authorization": authorization,
                "--model-root": args.model_root,
                "--model-identity": args.model_identity,
                "--model-revision": args.model_revision,
                "--weights-sha256": args.weights_sha256,
            }
            missing = [name for name, value in required.items() if not value]
            if missing:
                raise ValueError("REAL_MODE_EXPLICIT_INPUTS_REQUIRED:" + ",".join(missing))
            # Keep model opening lazy: coordinator authorization is the first
            # real-mode gate.  The factory then crosses the validated local
            # model boundary and immediately revalidates after opening.
            def runtime_factory():
                from persistent_local_index.embedding import embed_images, embed_texts, load_session
                from persistent_local_index.local_model import LocalModelSpec, open_local_model
                from persistent_local_index.model_space import SemanticSpace, TEXT_PREPROCESSING_CONTRACT, EMBEDDING_DIM, EMBEDDING_DTYPE, digest_processor_assets, digest_image_preprocessing_assets
                root = Path(args.model_root).resolve()
                processor_digest = digest_processor_assets(root)
                spec = LocalModelSpec(root, args.weights_sha256, processor_digest, args.model_revision, device=args.device)
                handle = open_local_model(spec, loader=lambda checked_root, checked_device: load_session(checked_root, args.weights_sha256, device=checked_device))
                session = handle.runtime
                space = SemanticSpace(args.model_identity, args.model_revision, args.weights_sha256,
                                      processor_digest, digest_image_preprocessing_assets(root),
                                      TEXT_PREPROCESSING_CONTRACT, EMBEDDING_DIM, EMBEDDING_DTYPE, "l2")
                from .local_semantic import checked_runtime
                return checked_runtime(image_embedder=lambda paths: embed_images(session, paths),
                                       text_embedder=lambda texts: embed_texts(session, texts),
                                       semantic_space=space, runtime_identity=args.model_identity)
            model_contract = SimpleNamespace(model_root=Path(args.model_root).resolve(), model_revision=args.model_revision, weights_sha256=args.weights_sha256)
            local_config = SimpleNamespace(runtime_factory=runtime_factory, model_contract=model_contract)
        result: dict[str, Any] = run_vertical_slice(
            args.source,
            args.query,
            args.index_root,
            fake_embedder=args.fake_embedder,
            scenario=args.scenario,
            run_dir=args.run_dir,
            local_semantic_config=local_config,
            pilot_authorization=authorization,
        )
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        print(json.dumps({"all_checks_passed": False, "error": str(exc)}, sort_keys=True))
        return 1
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0 if result.get("all_checks_passed") is True else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())


__all__ = ["main"]
