"""Negative refusal probes and v2 compatibility predicates for EG2 qualification."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace

from ._eg2_qualification_types import (
    _PersistenceContext,
    _REQUIRED_V2_NEGATIVE_PROBES,
    _VideoStageState,
)


def _observe_refusal_probe(
    *, name: str, boundary: str, expected_codes: Sequence[str], operation: Callable[[], object],
) -> dict[str, object]:
    """Record accepted, refused and unexpected-error outcomes without masking them."""
    try:
        operation()
    except Exception as exc:
        code = str(exc).split(":", 1)[0] or type(exc).__name__
        matched = code in expected_codes
        return {
            "boundary": boundary,
            "expected_refusal_codes": list(expected_codes),
            "actual_outcome": "REFUSED" if matched else "UNEXPECTED_ERROR",
            "actual_refusal_code": code,
            "exception_type": type(exc).__name__,
        }
    return {
        "boundary": boundary,
        "expected_refusal_codes": list(expected_codes),
        "actual_outcome": "ACCEPTED_UNEXPECTEDLY",
        "actual_refusal_code": None,
    }


def _v2_negative_probe_predicates(probe_results: object) -> dict[str, bool]:
    """Return one fail-closed named predicate per required v2 refusal probe."""
    results = probe_results if isinstance(probe_results, dict) else {}
    predicates = {"required_v2_negative_probe_set_complete": set(results) == set(_REQUIRED_V2_NEGATIVE_PROBES)}
    for probe_id, contract in _REQUIRED_V2_NEGATIVE_PROBES.items():
        result = results.get(probe_id)
        predicates[f"negative_probe:{probe_id}"] = (
            isinstance(result, dict)
            and result.get("boundary") == contract["boundary"]
            and result.get("actual_outcome") == "REFUSED"
            and result.get("actual_refusal_code") in contract["expected_refusal_codes"]
        )
    return predicates


def _probe_video_compatibility(
    probe_name: str,
    state: _VideoStageState,
    runtime: object,
    query: str,
    *,
    generation_id_override: str | None = None,
) -> dict[str, object]:
    from .video_retrieval import rank_provisional_real_eg2_video_windows

    gen_id = generation_id_override or state.vid_identity.video_generation_id
    return _observe_refusal_probe(
        name=probe_name,
        boundary="video_retrieval_compatibility",
        expected_codes=_REQUIRED_V2_NEGATIVE_PROBES[probe_name]["expected_refusal_codes"],
        operation=lambda: rank_provisional_real_eg2_video_windows(
            state.vid_paths,
            gen_id,
            state.vid_identity.video_revision_id,
            state.prov_trust,
            runtime,
            query,
            top_k=1,
            query_vector=state.vid_query_vec,
            allow_test_double_for_model_free_harness=True,
        ),
    )


def _build_incompatible_video_runtime(video_runtime: object) -> object:
    vid_profile = video_runtime.profile
    if vid_profile.representation_identity is not None:
        current_sha = vid_profile.representation_identity.encoder_implementation_sha256
        wrong_identity = replace(
            vid_profile.representation_identity,
            encoder_implementation_sha256="0" * 64 if current_sha != "0" * 64 else "1" * 64,
        )
        wrong_profile = replace(vid_profile, representation_identity=wrong_identity)
    else:
        wrong_profile = replace(
            vid_profile,
            encoder_contract_id=vid_profile.encoder_contract_id + ":incompatible",
        )
    return replace(video_runtime, profile=wrong_profile)


def _run_historical_p13_probe(
    vid_profile: object,
    state: _VideoStageState,
    query: str,
) -> dict[str, object]:
    from .eg2_model_loader import _build_real_eg2_profiles
    from .local_semantic import resolve_real_eg2_runtime

    _, historical_video_profile = _build_real_eg2_profiles(
        model_revision=vid_profile.model_revision,
        weights_sha256=vid_profile.weights_sha256,
        processor_digest=vid_profile.processor_digest,
        artifact_inventory_sha256=vid_profile.artifact_inventory_sha256,
    )
    probe_encoder_calls: list[str] = []

    def _tripwire_text(_texts):
        probe_encoder_calls.append("text")
        raise AssertionError("R224_HISTORICAL_PROFILE_PROBE_MUST_NOT_ENCODE")

    def _tripwire_video(_windows):
        probe_encoder_calls.append("video")
        raise AssertionError("R224_HISTORICAL_PROFILE_PROBE_MUST_NOT_ENCODE")

    historical_video_runtime = resolve_real_eg2_runtime(
        profile=historical_video_profile,
        text_encoder=_tripwire_text,
        video_encoder=_tripwire_video,
    )
    # Probe-only: the deliberately nonqualifying runtime has tripwire encoders
    # and receives the already computed vector.
    result = _probe_video_compatibility(
        "historical_p13_profile_against_v2_generation",
        state,
        historical_video_runtime,
        query,
    )
    if probe_encoder_calls:
        result["actual_outcome"] = "UNEXPECTED_ERROR"
        result["actual_refusal_code"] = "ENCODER_TRIPWIRE_FIRED"
    return result


def _run_normal_admission_refusal_probe(state: _VideoStageState) -> dict[str, object]:
    from persistent_local_index.video_persistence import (
        AdmissionTrustExpectation,
        read_admitted_video_revision,
    )

    return _observe_refusal_probe(
        name="provisional_generation_against_normal_admission",
        boundary="normal_video_admission",
        expected_codes=_REQUIRED_V2_NEGATIVE_PROBES["provisional_generation_against_normal_admission"]["expected_refusal_codes"],
        operation=lambda: read_admitted_video_revision(
            state.vid_paths,
            AdmissionTrustExpectation(
                state.vid_identity.video_generation_id,
                state.vid_identity.video_revision_id,
                state.prov_digest,
            ),
        ),
    )


def _run_negative_refusal_probes(ctx: _PersistenceContext, state: _VideoStageState) -> None:
    vid_profile = ctx.video_runtime.profile
    versioned = vid_profile.representation_identity is not None
    probe_results: dict[str, dict[str, object]] = {}

    constructor_probe = _observe_refusal_probe(
        name="invalid_outer_profile_id",
        boundary="profile_constructor",
        expected_codes=_REQUIRED_V2_NEGATIVE_PROBES["invalid_outer_profile_id"]["expected_refusal_codes"],
        operation=lambda: replace(vid_profile, profile_id="wrong-profile-id"),
    )
    wrong_rt = _build_incompatible_video_runtime(ctx.video_runtime)
    probe_results["valid_alternative_video_profile"] = _probe_video_compatibility(
        "valid_alternative_video_profile", state, wrong_rt, ctx.query,
    )
    normal_admission_probe = _run_normal_admission_refusal_probe(state)
    if versioned:
        probe_results["invalid_outer_profile_id"] = constructor_probe
        probe_results["point_runtime_against_video_generation"] = _probe_video_compatibility(
            "point_runtime_against_video_generation", state, ctx.point_runtime, ctx.query,
        )
        probe_results["correct_profile_against_wrong_generation"] = _probe_video_compatibility(
            "correct_profile_against_wrong_generation",
            state,
            ctx.video_runtime,
            ctx.query,
            generation_id_override="0" * 64,
        )
        probe_results["historical_p13_profile_against_v2_generation"] = _run_historical_p13_probe(
            vid_profile, state, ctx.query,
        )
        probe_results["provisional_generation_against_normal_admission"] = normal_admission_probe

    ctx.retrieval_ev.update({
        "incompatible_synthetic_read_refused": normal_admission_probe["actual_outcome"] == "REFUSED",
        "incompatible_synthetic_read_outcome": normal_admission_probe["actual_refusal_code"],
        "incompatible_profile_read_refused": probe_results["valid_alternative_video_profile"]["actual_outcome"] == "REFUSED",
        "incompatible_profile_read_outcome": probe_results["valid_alternative_video_profile"]["actual_refusal_code"],
        "negative_probe_results": probe_results,
        "video_admission_receipt_sha256": state.prov_digest,
    })
    ctx.evidence_accumulator.setdefault("completed_stages", {})["negative_probes"] = True
