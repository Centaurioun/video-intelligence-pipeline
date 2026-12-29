"""Dedicated bounded P1.3 EmbeddingGemma 2 qualification harness.

Orchestrates preflight artifact verification, controlled single model load,
per-operation resource enforcement, text/image/video inference, provisional
point and video persistence/retrieval, and incompatible-identity refusal.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import time

from ._eg2_qualification_artifacts import (
    _build_and_verify_direct_modality_profiles,
    _build_live_candidate_record,
    _compute_tokenizer_inventory_sha256,
    _read_direct_modality_prompt_and_config,
    _validate_precall_profiles_and_window,
    _verify_direct_modality_model_artifacts,
    _verify_v2_runtime_and_packages,
    prepare_direct_modality_index_identities,
)
from ._eg2_qualification_persistence import (
    _accounted_text_embed,
    _exercise_provisional_persistence_and_retrieval,
    _persist_and_query_point_index,
    _persist_and_query_video_index,
    _persist_query_vector,
    _resolve_video_spec_and_identity,
)
from ._eg2_qualification_probes import (
    _build_incompatible_video_runtime,
    _observe_refusal_probe,
    _probe_video_compatibility,
    _run_historical_p13_probe,
    _run_negative_refusal_probes,
    _v2_negative_probe_predicates,
)
from ._eg2_qualification_release import (
    _b12_argument_tuple,
    _git_rev_parse,
    _load_and_validate_execution_release,
    _load_trusted_b12_qualification_binding,
    _r221_execution_log_paths,
    _require_regular_single_link,
    _validate_b12_attempt_and_authority,
    _validate_b12_mode_arguments,
    _validate_candidate_bound_b12_harness,
    _validate_execution_release_binding_match,
    _validate_execution_release_payload,
    _validate_restricted_offline_env,
    _verify_candidate_git_identity,
    _verify_candidate_source_implementation_digests,
    _verify_execution_release_command,
    _verify_observed_argv_matches_command,
    _write_preflight_result,
)
from ._eg2_qualification_runner import (
    _encode_partial_stream,
    _record_watchdog_timeout,
    _resolve_image_bytes,
    _run_preflight_embeddings,
    _terminate_timed_out_process,
    _validate_direct_modality_precall,
    _validate_watchdog_timeout,
    _verify_loaded_profile_binding,
    _wall_clock_itimer,
    _write_qualification_failure_receipt,
    run_bounded_eg2_qualification,
    run_with_process_watchdog,
)
from ._eg2_qualification_types import (
    EG2ArtifactInventoryItem,
    _DIRECT_MODALITY_QUERY,
    _EG2_GIT_TIMEOUT_SECONDS,
    _EXECUTION_RELEASE_KEYS,
    _HEX_DIGITS,
    _PersistenceContext,
    _REQUIRED_V2_NEGATIVE_PROBES,
    _SyntheticMediaFixture,
    _TOKENIZER_FILENAMES,
    _V2_ALLOWED_CAMPAIGNS,
    _VALID_EXECUTION_MODES,
    _VerifiedModelArtifacts,
    _VerifiedRuntimeEnv,
    _VideoStageState,
    _build_synthetic_qualification_media,
    _canonical_json_sha256,
    _is_hex_sha256,
    _png_bytes,
    _vector_commitment,
)
from .eg2_runtime import EG2ResourceLimits


def _load_and_verify_candidate_release(
    args: object,
) -> tuple[Path, tuple[object, dict[str, object], dict[str, object]], tuple[str, str, dict[str, str]]]:
    _validate_restricted_offline_env()
    _validate_b12_mode_arguments(args)
    repo = Path(__file__).resolve().parents[2]
    binding, release, record = _load_and_validate_execution_release(args)
    observed_commit = _verify_candidate_git_identity(repo, release, record)
    observed_tree = str(record["source_tree"])
    source_digests = _verify_candidate_source_implementation_digests(
        repo, record["source_implementation_digests"],
    )
    return repo, (binding, release, record), (observed_commit, observed_tree, source_digests)


def _prepare_direct_modality_attempt_context(
    repo: Path,
    model_root: Path,
    release_state: tuple[object, dict[str, object], dict[str, object]],
    observed_git: tuple[str, str, dict[str, str]],
) -> tuple[object, object, tuple[str, str], _SyntheticMediaFixture, tuple[object, ...], dict[str, object]]:
    from .eg2_candidate_identity import validate_qualification_candidate

    binding, release, record = release_state
    source_digests = observed_git[2]
    runtime_env = _verify_v2_runtime_and_packages(repo, record)
    artifacts = _verify_direct_modality_model_artifacts(model_root, record)
    identity, point_profile, video_profile = _build_and_verify_direct_modality_profiles(
        artifacts, runtime_env, source_digests, record,
    )
    media = _build_synthetic_qualification_media(
        "r215-f",
        video_profile.window_construction_id,
        video_profile.sampling_policy_id,
        video_profile.sampling_policy_version,
    )
    prepared = prepare_direct_modality_index_identities(
        point_profile=point_profile,
        video_profile=video_profile,
        window=media.window,
        video_revision_id=record["video_revision_id"],
    )
    live = _build_live_candidate_record(
        record,
        observed_git,
        (runtime_env, artifacts),
        (point_profile, video_profile, prepared, media),
    )
    validate_qualification_candidate(
        binding, expected_digest=release["binding_sha256"], expected_values=live,
    )
    _verify_execution_release_command(release, record)
    profile_fingerprints = (point_profile.profile_fingerprint, video_profile.profile_fingerprint)
    return artifacts, identity, profile_fingerprints, media, prepared, live


def _direct_modality_qualification_kwargs(
    context: tuple[object, object, tuple[str, str], _SyntheticMediaFixture, tuple[object, ...], dict[str, object]],
    release: dict[str, object],
    observers: tuple[list[dict[str, object]], list[dict[str, object]]],
    started_work_root: tuple[float, Path],
) -> dict[str, object]:
    from .eg2_model_loader import sample_local_mps_resources

    artifacts, _identity, _profile_fps, media, prepared, live = context
    point_spec, _video_spec, video_identity = prepared
    processor_obs, model_entry_obs = observers
    started, work_root = started_work_root
    return {
        "artifact_verifier": lambda: artifacts.artifact_inventory,
        "queries": (_DIRECT_MODALITY_QUERY,),
        "images": (media.image,),
        "image_bytes": media.image_bytes,
        "windows": (media.window,),
        "processor_observer": lambda: processor_obs,
        "resource_sampler": lambda: sample_local_mps_resources(started, work_root),
        "limits": EG2ResourceLimits(),
        "expected_point_generation_id": point_spec.generation_id,
        "expected_video_revision_id": video_identity.video_revision_id,
        "expected_binding_digest": release["binding_sha256"],
        "expected_binding_values": live,
        "precomputed_index_identities": prepared,
        "model_entry_observations": model_entry_obs,
    }


def _write_direct_modality_receipt(work_root: Path, receipt: dict[str, object]) -> int:
    output = work_root / "eg2_direct_modality_qualification_receipt.json"
    output.write_text(json.dumps(receipt, indent=2, sort_keys=True), encoding="utf-8")
    print(str(output))
    return 0


def _run_direct_modality_attempt(args: object) -> int:
    """Validate a mode-bound R223 release before either preflight or execution."""
    from .eg2_candidate_identity import b12_synthetic_qualification_loader_scope
    from .eg2_model_loader import PINNED_EG2_MODEL_REVISION, load_controlled_local_eg2_runtime

    repo, release_state, observed_git = _load_and_verify_candidate_release(args)
    binding, release, record = release_state
    if args.execution_mode == "actual-qualification":
        b12_binding = _load_trusted_b12_qualification_binding(
            args.b12_qualification_binding, args.expected_b12_binding_sha256,
        )
        _validate_candidate_bound_b12_harness(b12_binding, observed_git[2]["observer"])
        _validate_b12_attempt_and_authority(args, b12_binding, record)
    else:
        b12_binding = None

    model_root = Path(args.model_root)
    context = _prepare_direct_modality_attempt_context(repo, model_root, release_state, observed_git)
    if args.execution_mode == "preflight-only":
        # Reached only after every trusted identity, source, artifact, profile,
        # fixture and command check; precedes model load and work-root creation.
        return _write_preflight_result(binding, record, observed_git)

    artifacts, identity, profile_fingerprints, _media, _prepared, _live = context
    processor_obs: list[dict[str, object]] = []
    model_entry_obs: list[dict[str, object]] = []
    started = time.monotonic()

    def load():
        return load_controlled_local_eg2_runtime(
            model_root=model_root,
            model_revision=PINNED_EG2_MODEL_REVISION,
            weights_sha256=artifacts.weights_sha,
            processor_digest=artifacts.processor_sha,
            processor_observations_out=processor_obs,
            verified_model_bundle=artifacts.verified_bundle,
            artifact_inventory_sha256=artifacts.inventory_sha,
            representation_version="direct-modality-v2",
            direct_modality_identity=identity,
            expected_profile_fingerprints=profile_fingerprints,
            b12_qualification_binding=b12_binding,
            model_entry_observations_out=model_entry_obs,
        )

    work_root = Path(args.work_root)
    qual_kwargs = _direct_modality_qualification_kwargs(
        context, release, (processor_obs, model_entry_obs), (started, work_root),
    )
    with b12_synthetic_qualification_loader_scope(
        binding=b12_binding,
        authority_binding_path=args.b12_authority_binding,
        expected_trusted_binding_sha256=args.expected_b12_authority_sha256,
    ):
        receipt = run_bounded_eg2_qualification(
            campaign_id=binding.campaign_id,
            work_root=work_root,
            loader=load,
            precall_binding=binding,
            **qual_kwargs,
        )
    return _write_direct_modality_receipt(work_root, receipt)


def _build_cli_parser():
    import argparse

    parser = argparse.ArgumentParser(description="Bounded EmbeddingGemma 2 Qualification")
    parser.add_argument("--model-root", required=True)
    parser.add_argument("--work-root", required=True)
    parser.add_argument("--campaign-id", default="vip07-p13-eg2-campaign-1")
    parser.add_argument("--timeout-seconds", type=float, default=60.0)
    parser.add_argument("--supervised-child", action="store_true")
    parser.add_argument("--representation-version", choices=("p13-v1", "direct-modality-v2"), default="p13-v1")
    parser.add_argument("--precall-binding")
    parser.add_argument("--expected-binding-sha256")
    parser.add_argument("--execution-release")
    parser.add_argument("--execution-mode", choices=("preflight-only", "actual-qualification"))
    parser.add_argument("--b12-qualification-binding")
    parser.add_argument("--expected-b12-binding-sha256")
    parser.add_argument("--b12-authority-binding")
    parser.add_argument("--expected-b12-authority-sha256")
    return parser


def _replay_completed_output(completed: subprocess.CompletedProcess[str]) -> int:
    if completed.stdout:
        print(completed.stdout, end="")
    if completed.stderr:
        print(completed.stderr, end="", file=sys.stderr)
    return int(completed.returncode)


def _build_direct_modality_child_command(args: object) -> list[str]:
    command = [
        sys.executable, "-m", "vip_fvs.eg2_qualification",
        "--representation-version", "direct-modality-v2",
        "--model-root", args.model_root,
        "--work-root", args.work_root,
        "--campaign-id", args.campaign_id,
        "--timeout-seconds", "60",
        "--precall-binding", args.precall_binding,
        "--expected-binding-sha256", args.expected_binding_sha256,
        "--execution-release", args.execution_release,
        "--execution-mode", args.execution_mode,
    ]
    for option, value in (
        ("--b12-qualification-binding", args.b12_qualification_binding),
        ("--expected-b12-binding-sha256", args.expected_b12_binding_sha256),
        ("--b12-authority-binding", args.b12_authority_binding),
        ("--expected-b12-authority-sha256", args.expected_b12_authority_sha256),
    ):
        if value is not None:
            command.extend([option, value])
    return [*command, "--supervised-child"]


def _write_direct_modality_execution_logs(
    args: object,
    completed: subprocess.CompletedProcess[str],
) -> None:
    log_root = Path(args.work_root).parent
    log_root.mkdir(parents=True, exist_ok=True)
    log_paths = _r221_execution_log_paths(
        log_root, args.expected_binding_sha256, op06=args.campaign_id == "vip-op06-b12",
    )
    for log_path, content in zip(log_paths, (completed.stdout, completed.stderr), strict=True):
        if log_path.exists() or log_path.is_symlink():
            raise ValueError("R221_EXECUTION_LOG_ALREADY_EXISTS")
        log_path.write_text(content, encoding="utf-8")


def _run_direct_modality_cli(args: object, work_root: Path) -> int:
    required_v2_args = (args.precall_binding, args.expected_binding_sha256, args.execution_release)
    if not all(required_v2_args) or args.execution_mode not in _VALID_EXECUTION_MODES:
        raise ValueError("R221_MODE_BOUND_PRECALL_ARGUMENTS_REQUIRED")
    if args.timeout_seconds != 60.0 or args.campaign_id not in _V2_ALLOWED_CAMPAIGNS:
        raise ValueError("R221_EXECUTION_CAMPAIGN_OR_TIMEOUT_MISMATCH")
    _validate_b12_mode_arguments(args)
    if args.supervised_child:
        return _run_direct_modality_attempt(args)

    env = {
        **os.environ,
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    completed = run_with_process_watchdog(
        _build_direct_modality_child_command(args),
        timeout_seconds=60.0,
        work_root=work_root,
        campaign_id=args.campaign_id,
        env=env,
    )
    _write_direct_modality_execution_logs(args, completed)
    return _replay_completed_output(completed)


def _run_p13_v1_cli(args: object, work_root: Path) -> int:
    from .eg2_model_loader import (
        VerifiedEG2ModelBundle,
        load_controlled_local_eg2_runtime,
        sample_local_mps_resources,
        verify_eg2_model_bundle,
    )

    if not args.supervised_child:
        cmd = [
            sys.executable, "-m", "vip_fvs.eg2_qualification",
            "--supervised-child",
            "--model-root", args.model_root,
            "--work-root", args.work_root,
            "--campaign-id", args.campaign_id,
            "--timeout-seconds", str(args.timeout_seconds),
        ]
        completed = run_with_process_watchdog(
            cmd,
            timeout_seconds=float(args.timeout_seconds),
            work_root=work_root,
            campaign_id=args.campaign_id,
        )
        return _replay_completed_output(completed)

    start_t = time.monotonic()
    processor_obs: list[dict[str, object]] = []
    media = _build_synthetic_qualification_media(
        "f", "real-eg2-window-v1", "real-eg2-sampling-v1", 1,
    )
    bundle_box: list[VerifiedEG2ModelBundle] = []

    def _verify():
        verified_bundle = verify_eg2_model_bundle(args.model_root)
        bundle_box.append(verified_bundle)
        return verified_bundle.inventory_records()

    def _load():
        verified_bundle = bundle_box[0]
        return load_controlled_local_eg2_runtime(
            model_root=args.model_root,
            model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
            weights_sha256="197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79",
            processor_digest="168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c",
            processor_observations_out=processor_obs,
            verified_model_bundle=verified_bundle,
            artifact_inventory_sha256=verified_bundle.artifact_inventory_sha256,
        )

    receipt = run_bounded_eg2_qualification(
        campaign_id=args.campaign_id,
        work_root=work_root,
        artifact_verifier=_verify,
        loader=_load,
        queries=("arabesque", "pirouette"),
        images=(media.image,),
        image_bytes=media.image_bytes,
        windows=(media.window,),
        processor_observer=lambda: processor_obs,
        resource_sampler=lambda: sample_local_mps_resources(start_t, work_root),
        limits=EG2ResourceLimits(),
    )
    out_path = work_root / "eg2_qualification_receipt.json"
    out_path.write_text(json.dumps(receipt, indent=2, sort_keys=True), encoding="utf-8")
    print(str(out_path))
    return 0


def _main() -> int:
    args = _build_cli_parser().parse_args()
    if args.representation_version != "direct-modality-v2" and any(_b12_argument_tuple(args)):
        raise ValueError("R221_B12_QUALIFICATION_REQUIRES_DIRECT_MODALITY_V2")

    work_root = Path(args.work_root)
    if work_root.exists():
        raise ValueError("EG2_WORK_ROOT_ALREADY_EXISTS")

    if args.representation_version == "direct-modality-v2":
        return _run_direct_modality_cli(args, work_root)
    return _run_p13_v1_cli(args, work_root)


if __name__ == "__main__":
    raise SystemExit(_main())
