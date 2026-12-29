"""Model artifact, runtime package, profile, and index-identity verification for EG2."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

from ._eg2_qualification_types import (
    _DIRECT_MODALITY_QUERY,
    _SyntheticMediaFixture,
    _TOKENIZER_FILENAMES,
    _VerifiedModelArtifacts,
    _VerifiedRuntimeEnv,
    _canonical_json_sha256,
)
from .eg2_runtime import (
    OrderedVideoWindow,
    ordered_video_window_fingerprint,
)


def _validate_precall_profiles_and_window(
    point_profile: object,
    video_profile: object,
    window: OrderedVideoWindow,
) -> None:
    from .local_semantic import RealEG2Profile

    point_ok = type(point_profile) is RealEG2Profile and point_profile.representation_kind == "POINT"
    video_ok = type(video_profile) is RealEG2Profile and video_profile.representation_kind == "VIDEO_WINDOW"
    if not (point_ok and video_ok and isinstance(window, OrderedVideoWindow)):
        raise ValueError("EG2_PRECALL_PROFILE_OR_WINDOW_INVALID")


def _build_direct_modality_video_spec(
    video_profile: object,
    window: OrderedVideoWindow,
    video_revision_id: str,
) -> object:
    from persistent_local_index.video_persistence import (
        VideoBuildSpec,
        temporal_binding_sha256,
    )

    frame_fp = ordered_video_window_fingerprint(window)
    temporal_binding = temporal_binding_sha256(
        window_fingerprint=frame_fp,
        occurrence_id="occ-p13",
        source_revision_id="rev-p13",
        source_sha256=window.source_sha256,
        authorization_ref="p13-qual",
        stream_index=window.stream_index,
        start_pts=window.start_pts,
        end_pts_exclusive=window.end_pts_exclusive,
        timebase_num=window.timebase_num,
        timebase_den=window.timebase_den,
    )
    return VideoBuildSpec(
        runtime_identity=video_profile.profile_fingerprint,
        space={
            "schema_id": "vip07.video-space.v1",
            "representation_kind": "VIDEO_WINDOW",
            "model_identity": video_profile.model_identity,
            "processor_identity": video_profile.processor_identity,
            "encoder_contract_id": video_profile.encoder_contract_id,
            "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
            "dimension": video_profile.dimension,
            "dtype": video_profile.dtype,
            "normalization_tolerance": video_profile.normalization_tolerance,
        },
        policy={
            "schema_id": "vip07.video-policy.v1",
            "window_construction_id": video_profile.window_construction_id,
            "sampling_policy_id": video_profile.sampling_policy_id,
            "sampling_policy_version": video_profile.sampling_policy_version,
            "preprocessing_id": video_profile.preprocessing_id,
            "stream_selection_policy_id": video_profile.stream_selection_policy_id,
            "source_time_policy_id": video_profile.source_time_policy_id,
        },
        declared_inventory=[{
            "inventory_ordinal": 0,
            "occurrence_id": "occ-p13",
            "source_revision_id": "rev-p13",
            "source_sha256": window.source_sha256,
            "authorization_ref": "p13-qual",
        }],
        expected_coverage=[{
            "expected_ordinal": 0,
            "window_fingerprint": frame_fp,
            "source_sha256": window.source_sha256,
            "stream_index": window.stream_index,
            "start_pts": window.start_pts,
            "end_pts_exclusive": window.end_pts_exclusive,
            "timebase_num": window.timebase_num,
            "timebase_den": window.timebase_den,
            "construction_id": video_profile.window_construction_id,
            "sampling_policy_id": video_profile.sampling_policy_id,
            "sampling_policy_version": video_profile.sampling_policy_version,
            "occurrence_bindings": [{
                "occurrence_id": "occ-p13",
                "source_revision_id": "rev-p13",
                "authorization_ref": "p13-qual",
                "temporal_binding_sha256": temporal_binding,
            }],
        }],
        qualification_mode="REAL_EG2",
        revision_id=video_revision_id,
    )


def prepare_direct_modality_index_identities(
    *, point_profile: object, video_profile: object, window: OrderedVideoWindow,
    video_revision_id: str,
) -> tuple[object, object, object]:
    """Derive exact POINT and VIDEO_WINDOW identities before model invocation."""
    from persistent_local_index.model_space import build_generation_spec
    from persistent_local_index.video_persistence import build_video_identity
    from .local_semantic import semantic_space_for_real_eg2_profile

    _validate_precall_profiles_and_window(point_profile, video_profile, window)
    point_spec = build_generation_spec(semantic_space_for_real_eg2_profile(point_profile))
    spec = _build_direct_modality_video_spec(video_profile, window, video_revision_id)
    return point_spec, spec, build_video_identity(spec)


def _collect_v2_package_set_sha256() -> str:
    import importlib.metadata

    dist: dict[str, str] = {}
    for package in importlib.metadata.distributions():
        name = package.metadata.get("Name")
        if name:
            dist[name.lower().replace("_", "-")] = package.version
    if len(dist) != 49:
        raise ValueError("EG2_V2_PACKAGE_COUNT_MISMATCH")
    return _canonical_json_sha256(dist)


def _verify_v2_runtime_and_packages(repo: Path, record: Mapping[str, object]) -> _VerifiedRuntimeEnv:
    import platform

    runtime_cfg = json.loads((repo / "config/runtime/eg2-mps-py313-darwin-arm64-v2.json").read_text())
    runtime = runtime_cfg["runtime"]
    registry = json.loads(Path("/Users/yusuf/VIP-Workspace/runtime/registry/resources.json").read_text())
    registry_entry = registry.get("resources", {}).get("eg2_runtime_v2")
    lock_sha = hashlib.sha256((repo / runtime["lock_path"]).read_bytes()).hexdigest()
    runtime_checks = (
        runtime["lock_sha256"] == record["runtime_lock_sha256"],
        runtime["id"] == record["runtime_identity"],
        runtime_cfg["model"]["canonical_inventory_sha256"] == record["model_inventory_sha256"],
        lock_sha == runtime["lock_sha256"],
        isinstance(registry_entry, dict),
    )
    if not all(runtime_checks):
        raise ValueError("EG2_V2_RUNTIME_IDENTITY_MISMATCH")

    registry_checks = (
        registry_entry.get("lock_sha256") == runtime["lock_sha256"],
        registry_entry.get("path") == record["environment_prefix"],
        registry_entry.get("python") == record["lexical_interpreter"],
        registry_entry.get("logical_id") == Path(record["environment_prefix"]).name,
        registry_entry.get("status") == "ENV_READY_MODEL_FREE",
    )
    if not all(registry_checks):
        raise ValueError("EG2_V2_RUNTIME_IDENTITY_MISMATCH")

    package_sha = _collect_v2_package_set_sha256()
    interpreter = Path(sys.executable).absolute()
    interpreter_sha = hashlib.sha256(interpreter.read_bytes()).hexdigest()
    prefix = str(Path(sys.prefix).resolve())
    observed_platform = f"{platform.system().lower()}-{platform.machine().lower()}"
    observed_env = {
        "lexical_interpreter": str(interpreter),
        "lexical_interpreter_sha256": interpreter_sha,
        "environment_prefix": prefix,
        "python_version": sys.version.split()[0],
        "platform": observed_platform,
        "device": "mps",
        "weight_dtype": "bfloat16",
        "package_set_sha256": package_sha,
    }
    if any(record[key] != value for key, value in observed_env.items()):
        raise ValueError("EG2_V2_EXECUTION_RUNTIME_MISMATCH")
    return _VerifiedRuntimeEnv(
        runtime=runtime,
        package_sha=package_sha,
        interpreter=interpreter,
        interpreter_sha=interpreter_sha,
        prefix=prefix,
        observed_platform=observed_platform,
    )


def _read_direct_modality_prompt_and_config(model_root: Path) -> tuple[str, str]:
    prompts = json.loads((model_root / "config_sentence_transformers.json").read_text()).get("prompts", {})
    prompt_text = prompts.get("Retrieval-query")
    if not isinstance(prompt_text, str) or not prompt_text:
        raise ValueError("EG2_DIRECT_MODALITY_PROMPT_MISMATCH")
    sentence_cfg = json.loads((model_root / "sentence_bert_config.json").read_text())
    modality = sentence_cfg.get("modality_config")
    if not isinstance(modality, dict) or "message" not in modality:
        raise ValueError("EG2_DIRECT_MODALITY_CONFIG_INVALID")
    effective_config = {key: value for key, value in modality.items() if key != "message"}
    return prompt_text, _canonical_json_sha256(effective_config)


def _compute_tokenizer_inventory_sha256(model_root: Path) -> str:
    tokenizer_entries = [
        {
            "path": path.relative_to(model_root).as_posix(),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        for path in sorted(model_root.rglob("*"))
        if path.is_file() and not path.is_symlink() and path.name in _TOKENIZER_FILENAMES
    ]
    return _canonical_json_sha256(tokenizer_entries)


def _verify_direct_modality_model_artifacts(
    model_root: Path,
    record: Mapping[str, object],
) -> _VerifiedModelArtifacts:
    from .eg2_model_loader import verify_eg2_model_bundle

    if model_root.is_symlink() or str(model_root.resolve()) != record["model_root"]:
        raise ValueError("EG2_MODEL_ROOT_BINDING_MISMATCH")
    verified_bundle = verify_eg2_model_bundle(model_root)
    artifact_inventory = verified_bundle.inventory_records()
    inventory_sha = verified_bundle.artifact_inventory_sha256
    if inventory_sha != record["model_inventory_sha256"] or len(artifact_inventory) != 12:
        raise ValueError("EG2_MODEL_INVENTORY_BINDING_MISMATCH")
    prompt_text, effective_sha = _read_direct_modality_prompt_and_config(model_root)
    tokenizer_sha = _compute_tokenizer_inventory_sha256(model_root)
    observed_by_path = {item["path"]: item["observed_sha256"] for item in artifact_inventory}
    return _VerifiedModelArtifacts(
        artifact_inventory=artifact_inventory,
        inventory_sha=inventory_sha,
        prompt_text=prompt_text,
        effective_sha=effective_sha,
        tokenizer_sha=tokenizer_sha,
        weights_sha=observed_by_path["model.safetensors"],
        processor_sha=observed_by_path["processor_config.json"],
        verified_bundle=verified_bundle,
    )


def _build_and_verify_direct_modality_profiles(
    artifacts: _VerifiedModelArtifacts,
    runtime_env: _VerifiedRuntimeEnv,
    source_digests: Mapping[str, str],
    record: Mapping[str, object],
) -> tuple[object, object, object]:
    from .eg2_model_loader import (
        PINNED_EG2_MODEL_REVISION,
        _build_direct_modality_eg2_profiles,
    )
    from .local_semantic import DirectModalityEG2Identity

    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2",
        representation_version=2,
        model_revision=PINNED_EG2_MODEL_REVISION,
        model_inventory_sha256=artifacts.inventory_sha,
        weights_sha256=artifacts.weights_sha,
        processor_identity="EmbeddingGemma2Processor",
        processor_digest=artifacts.processor_sha,
        tokenizer_inventory_sha256=artifacts.tokenizer_sha,
        effective_modality_config_sha256=artifacts.effective_sha,
        runtime_lock_sha256=runtime_env.runtime["lock_sha256"],
        runtime_identity=runtime_env.runtime["id"],
        package_set_sha256=runtime_env.package_sha,
        lexical_interpreter_sha256=runtime_env.interpreter_sha,
        encoder_contract_id="vip07-real-eg2-point-direct-modality-contract-v2",
        encoder_implementation_sha256=source_digests["model_loader"],
        prompt_name="Retrieval-query",
        prompt_task="search result",
        prompt_text=artifacts.prompt_text,
        route_contract_id="vip07-eg2-direct-modality-route-v2",
        preprocessing_policy_id="vip07-real-eg2-point-direct-modality-preprocessing-v2",
        capability_kind="POINT",
    )
    point_profile, video_profile = _build_direct_modality_eg2_profiles(identity)
    if (
        record["point_profile_fingerprint"] != point_profile.profile_fingerprint
        or record["video_profile_fingerprint"] != video_profile.profile_fingerprint
    ):
        raise ValueError("EG2_PRECALL_PROFILE_FINGERPRINT_MISMATCH")
    return identity, point_profile, video_profile


def _build_live_candidate_record(
    record: Mapping[str, object],
    observed_git: tuple[str, str, Mapping[str, str]],
    env_and_artifacts: tuple[_VerifiedRuntimeEnv, _VerifiedModelArtifacts],
    identities_and_media: tuple[object, object, tuple[object, object, object], _SyntheticMediaFixture],
) -> dict[str, object]:
    from persistent_local_index.model_space import canonical_json as model_canonical_json
    from .eg2_model_loader import PINNED_EG2_MODEL_REVISION

    observed_commit, observed_tree, source_digests = observed_git
    runtime_env, artifacts = env_and_artifacts
    point_profile, video_profile, prepared, media = identities_and_media
    point_spec, _video_spec, video_identity = prepared
    point_config_sha = hashlib.sha256(model_canonical_json(asdict(point_spec)).encode()).hexdigest()
    video_config_sha = hashlib.sha256(model_canonical_json(video_identity.manifest).encode()).hexdigest()
    fixture_inventory = {
        "image_sha256": hashlib.sha256(media.image_bytes).hexdigest(),
        "ordered_frame_sha256s": media.frame_digests,
        "video_source_sha256": media.video_source_sha,
        "query_sha256": hashlib.sha256(_DIRECT_MODALITY_QUERY.encode()).hexdigest(),
    }
    fixture_sha = _canonical_json_sha256(fixture_inventory)
    return {
        **record,
        "source_commit": observed_commit,
        "source_tree": observed_tree,
        "source_implementation_digests": source_digests,
        "model_revision": PINNED_EG2_MODEL_REVISION,
        "model_inventory_sha256": artifacts.inventory_sha,
        "weights_sha256": artifacts.weights_sha,
        "processor_digest": artifacts.processor_sha,
        "tokenizer_inventory_sha256": artifacts.tokenizer_sha,
        "runtime_lock_sha256": runtime_env.runtime["lock_sha256"],
        "package_set_sha256": runtime_env.package_sha,
        "lexical_interpreter": str(runtime_env.interpreter),
        "lexical_interpreter_sha256": runtime_env.interpreter_sha,
        "runtime_identity": runtime_env.runtime["id"],
        "environment_prefix": runtime_env.prefix,
        "python_version": sys.version.split()[0],
        "platform": runtime_env.observed_platform,
        "device": "mps",
        "weight_dtype": "bfloat16",
        "effective_modality_config_sha256": artifacts.effective_sha,
        "point_profile_fingerprint": point_profile.profile_fingerprint,
        "video_profile_fingerprint": video_profile.profile_fingerprint,
        "point_space_id": point_spec.space_id,
        "point_generation_id": point_spec.generation_id,
        "point_config_sha256": point_config_sha,
        "video_space_id": video_identity.video_space_id,
        "video_generation_id": video_identity.video_generation_id,
        "video_config_sha256": video_config_sha,
        "fixture_inventory_sha256": fixture_sha,
        "expected_coverage_sha256": video_identity.expected_coverage_sha256,
    }
