"""Command-line entry point for the local functional vertical slice."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from .human_decision import load_human_decision
from .real_plan import build_real_edit_plan, save_real_plan
from .real_receipt import (build_decision_receipt, build_preparation_receipt,
                           load_real_receipt, save_real_receipt)
from .real_source_service import RealSourceRequest, prepare_real_source
from .review_bundle import load_review_bundle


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


def _preview_real(args: Any) -> dict[str, Any]:
    """Run the explicitly authorized local REAL preview chain."""
    from .local_preview import LocalPreviewAdapter
    from .real_plan import load_real_plan
    from .real_preview_qc import TechnicalQC
    from .real_preview_receipt import build_real_preview_receipt, save_real_preview_receipt
    from .real_preview_verifier import verify_preview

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
        producer_attempt_id=f"{args.attempt_id}:producer",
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
    verifier_path = output_root / "verifier.json"
    qc_path = output_root / "technical-qc.json"
    verifier_path.write_text(json.dumps(verifier, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    qc_path.write_text(json.dumps(qc, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    receipt = build_real_preview_receipt(plan_artifacts=artifacts, authorization=authorization,
                                         preview=artifact, verifier=verifier, technical_qc=qc,
                                         run_id=args.run_id, attempt_id=args.attempt_id,
                                         plan_ref=str(plan_path), verifier_ref=str(verifier_path),
                                         technical_qc_ref=str(qc_path))
    receipt_path = save_real_preview_receipt(receipt, Path(args.receipt_path).resolve()
                                             if args.receipt_path else output_root / "preview-receipt.json",
                                             authorized_output_root=output_root)
    status = "PASS" if receipt.record["status"] == "SUCCEEDED" else "FAIL"
    return {"scope": receipt.record["scope"], "status": status, "receipt_path": str(receipt_path),
            "receipt_digest": receipt.record_digest, "preview_path": str(artifact.output_path),
            "verifier_status": verification.status, "technical_qc_status": qc_report.status}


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
    for name in ("index-local", "query-local"):
        local = subparsers.add_parser(name, help=f"{name.replace('-', ' ')} in the local semantic index")
        local.add_argument("--index-root", required=True, help="local semantic index root")
        local.add_argument("--fake-embedder", action="store_true", help="use deterministic test embeddings")
        local.add_argument("--model-root", default=None)
        local.add_argument("--model-identity", default=None)
        local.add_argument("--model-revision", default=None)
        local.add_argument("--weights-sha256", default=None)
        local.add_argument("--device", default="cpu", choices=["cpu", "mps"])
        local.add_argument("--pilot-authorization", default=None,
                           help="owner authorization artifact when required by source policy")
        if name == "index-local":
            local.add_argument("--source", required=True, help="local source path")
            local.add_argument("--source-revision-id", default=None)
        else:
            local.add_argument("--query", required=True, help="natural-language query")
            local.add_argument("--top-k", type=int, default=10)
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
    prepare.add_argument("--selected-stream-index", type=int, default=None)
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
    preview.add_argument("--authorization", "--preview-authorization", required=True, help="exact preview authorization JSON")
    preview.add_argument("--source", required=True, help="local source path")
    preview.add_argument("--output-root", required=True, help="authorized preview output root")
    preview.add_argument("--ffprobe-executable", "--ffprobe", required=True)
    preview.add_argument("--ffmpeg-executable", "--ffmpeg", required=True)
    preview.add_argument("--run-id", required=True)
    preview.add_argument("--attempt-id", required=True)
    preview.add_argument("--receipt-path", default=None)
    return parser


def _local_command_runtime(args: Any) -> Any:
    if args.fake_embedder:
        from .local_semantic import fake_runtime
        return fake_runtime()
    required = {
        "--model-root": args.model_root,
        "--model-identity": args.model_identity,
        "--model-revision": args.model_revision,
        "--weights-sha256": args.weights_sha256,
    }
    missing = [flag for flag, value in required.items() if not value]
    if missing:
        raise ValueError("REAL_MODE_EXPLICIT_INPUTS_REQUIRED:" + ",".join(missing))
    if not args.pilot_authorization:
        raise ValueError("REAL_MEDIA_AUTHORIZATION_REQUIRED")

    if args.command == "index-local":
        from .pilot_authorization import load_pilot_authorization, require_pilot_authorization
        authorization = load_pilot_authorization(Path(args.pilot_authorization))
        model_contract = SimpleNamespace(
            model_root=Path(args.model_root).resolve(),
            model_revision=args.model_revision,
            weights_sha256=args.weights_sha256,
        )
        require_pilot_authorization(
            authorization,
            source_path=Path(args.source),
            model_contract=model_contract,
            index_root=Path(args.index_root),
            output_root=Path(args.index_root),
        )
        runtime = _real_runtime(args)
        from persistent_local_index.model_space import semantic_space_id
        if (authorization.model_identity is not None
                and authorization.model_identity != runtime.semantic_space.model_identity):
            raise ValueError("PILOT_AUTHORIZATION_MODEL_IDENTITY_MISMATCH")
        if (authorization.semantic_space_id is not None
                and authorization.semantic_space_id != semantic_space_id(runtime.semantic_space)):
            raise ValueError("PILOT_AUTHORIZATION_SEMANTIC_SPACE_ID_MISMATCH")
        return runtime

    if args.command == "query-local":
        authorization = _load_query_authorization(args)
        runtime = _real_runtime(args)
        from persistent_local_index.model_space import semantic_space_id
        if authorization["semantic_space_id"] != semantic_space_id(runtime.semantic_space):
            raise ValueError("QUERY_AUTHORIZATION_SEMANTIC_SPACE_ID_MISMATCH")
        return runtime
    raise ValueError("LOCAL_COMMAND_REQUIRED")


def _load_query_authorization(args: Any) -> dict[str, Any]:
    """Validate a scoped local query authorization without touching its source path."""
    path = Path(args.pilot_authorization)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("QUERY_AUTHORIZATION_UNREADABLE") from exc
    if not isinstance(raw, dict):
        raise ValueError("QUERY_AUTHORIZATION_SCHEMA_INVALID")
    supplied_digest = raw.get("record_digest")
    body = dict(raw)
    body.pop("record_digest", None)
    expected_digest = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    if supplied_digest != expected_digest:
        raise ValueError("QUERY_AUTHORIZATION_RECORD_DIGEST_MISMATCH")
    authorized_top_k = raw.get("top_k")
    if type(authorized_top_k) is not int or authorized_top_k <= 0:
        raise ValueError("QUERY_AUTHORIZATION_TOP_K_INVALID")
    if type(args.top_k) is not int or args.top_k <= 0 or authorized_top_k != args.top_k:
        raise ValueError("QUERY_AUTHORIZATION_TOP_K_MISMATCH")
    if raw.get("local_only") is not True or raw.get("revoked") is True:
        raise ValueError("QUERY_AUTHORIZATION_NOT_ACTIVE_LOCAL")
    try:
        expires = datetime.fromisoformat(str(raw.get("expires_at")).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError("QUERY_AUTHORIZATION_EXPIRY_INVALID") from exc
    if expires.tzinfo is None or expires <= datetime.now(timezone.utc):
        raise ValueError("QUERY_AUTHORIZATION_EXPIRED_OR_INVALID")

    def matches_path(field: str, value: str | Path) -> bool:
        supplied = raw.get(field)
        return isinstance(supplied, str) and Path(supplied).resolve(strict=False) == Path(value).resolve(strict=False)

    if not matches_path("index_root", args.index_root):
        raise ValueError("QUERY_AUTHORIZATION_INDEX_ROOT_MISMATCH")
    if not matches_path("model_root", args.model_root):
        raise ValueError("QUERY_AUTHORIZATION_MODEL_ROOT_MISMATCH")
    for field, value in (("model_identity", args.model_identity),
                         ("model_revision", args.model_revision),
                         ("weights_sha256", args.weights_sha256)):
        if raw.get(field) != value:
            raise ValueError(f"QUERY_AUTHORIZATION_{field.upper()}_MISMATCH")
    query_digest = hashlib.sha256(
        json.dumps(args.query, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    if raw.get("query_digest") != query_digest:
        raise ValueError("QUERY_AUTHORIZATION_QUERY_MISMATCH")
    expected_index_digest = hashlib.sha256(
        json.dumps(str(Path(args.index_root).resolve()), sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    if raw.get("index_digest") != expected_index_digest:
        raise ValueError("QUERY_AUTHORIZATION_INDEX_DIGEST_MISMATCH")
    stages = raw.get("allowed_stages")
    if not isinstance(stages, list) or not {"embed", "retrieve"}.issubset(stages):
        raise ValueError("QUERY_AUTHORIZATION_OPERATION_SCOPE_MISMATCH")
    for field in ("query_digest", "semantic_space_id", "index_digest", "policy_digest", "scope_digest"):
        value = raw.get(field)
        if not isinstance(value, str) or len(value) != 64 or any(char not in "0123456789abcdef" for char in value):
            raise ValueError(f"QUERY_AUTHORIZATION_{field.upper()}_INVALID")
    return raw


def _index_local(args: Any) -> dict[str, Any]:
    runtime = _local_command_runtime(args)
    from .coordinator import index_local_source
    return dict(index_local_source(
        Path(args.source), Path(args.index_root), runtime=runtime,
        invocation_ref=getattr(args, "invocation_ref", None) or "vip-fvs:index-local",
    ))


def _query_local(args: Any) -> dict[str, Any]:
    runtime = _local_command_runtime(args)
    from .coordinator import query_local_index
    return dict(query_local_index(
        args.query, Path(args.index_root), runtime=runtime,
        top_k=args.top_k,
        invocation_ref=getattr(args, "invocation_ref", None) or "vip-fvs:query-local",
    ))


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
    from .pilot_authorization import (PilotAuthorizationError, load_pilot_authorization,
                                      require_prepare_authorization)
    authorization_path = Path(args.pilot_authorization)
    try:
        owner_authorization = load_pilot_authorization(authorization_path)
    except (OSError, ValueError, PilotAuthorizationError) as exc:
        raise SystemExit(f"PREPARE_AUTHORIZATION_INVALID:{exc}") from exc
    try:
        require_prepare_authorization(owner_authorization, source_path=Path(args.source),
            source_revision_id=args.source_revision_id, query=args.query,
            model_root=Path(args.model_root), model_identity=args.model_identity,
            model_revision=args.model_revision, weights_sha256=args.weights_sha256,
            index_root=Path(args.index_root), output_root=Path(args.output_root),
            selected_stream_index=getattr(args, "selected_stream_index", None))
    except PilotAuthorizationError as exc:
        raise SystemExit(str(exc)) from exc
    runtime = _real_runtime(args)
    semantic_space = runtime.semantic_space
    from persistent_local_index.model_space import semantic_space_id
    try:
        require_prepare_authorization(owner_authorization, source_path=Path(args.source),
            source_revision_id=args.source_revision_id, query=args.query,
            model_root=Path(args.model_root), model_identity=str(semantic_space.model_identity),
            model_revision=str(semantic_space.frozen_revision),
            weights_sha256=str(semantic_space.weights_sha256), index_root=Path(args.index_root),
            output_root=Path(args.output_root), selected_stream_index=getattr(args, "selected_stream_index", None),
            semantic_space_id=semantic_space_id(semantic_space))
    except PilotAuthorizationError as exc:
        raise SystemExit(f"PREPARE_RUNTIME_SEMANTIC_SPACE_INVALID:{exc}") from exc
    authorization = {
        "authorization_id": owner_authorization.authorization_id,
        "source_path": str(owner_authorization.source_path.resolve()),
        "discovery_policy_ref": str(owner_authorization.authorization_id),
        "refinement_policy_ref": str(owner_authorization.authorization_id),
        "policy_digest": owner_authorization.policy_digest,
        "scope_digest": owner_authorization.scope_digest,
        "source_revision_id": owner_authorization.source_revision_id,
        "source_sha256": owner_authorization.source_sha256,
        "query_digest": owner_authorization.query_digest,
        "model_identity": owner_authorization.model_identity,
        "model_revision": owner_authorization.model_revision,
        "weights_sha256": owner_authorization.weights_sha256,
        "semantic_space_id": owner_authorization.semantic_space_id,
        "index_root": str(owner_authorization.index_root.resolve()),
        "output_root": str(owner_authorization.output_root.resolve()),
        "index_digest": owner_authorization.index_digest,
        "allowed_stages": list(owner_authorization.allowed_stages),
        "local_only": owner_authorization.local_only,
        "expires_at": owner_authorization.expires_at,
        "revoked": owner_authorization.revoked,
        "selected_stream_index": owner_authorization.selected_stream_index,
    }
    request = RealSourceRequest(source_path=Path(args.source), query=args.query,
        authorization=authorization,
        runtime=runtime, index_root=Path(args.index_root), output_root=Path(args.output_root),
        run_dir=Path(args.run_dir), source_revision_id=owner_authorization.source_revision_id,
        selected_stream_index=getattr(args, "selected_stream_index", None) if getattr(args, "selected_stream_index", None) is not None else owner_authorization.selected_stream_index,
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
        if args.command in {"index-local", "query-local"}:
            result = _index_local(args) if args.command == "index-local" else _query_local(args)
            print(json.dumps(result, sort_keys=True, separators=(",", ":")))
            return 0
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
