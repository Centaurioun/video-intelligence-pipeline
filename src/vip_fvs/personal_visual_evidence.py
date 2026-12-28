"""Personal-library visual evidence inspection backed by PersonalPreviewService."""
from __future__ import annotations

import base64
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import hashlib
import json
from typing import Any

from .media_presentation_contracts import MediaScope
from .personal_library_registry import LibraryId
from .visual_rag_contracts import (
    BudgetAccountant,
    DisclosureScope,
    PERSONAL_MCP_MAX_FRAME_RAW_BYTES,
    ServerDisclosureContext,
    VisualRagBudget,
    personal_mcp_visual_budget,
)

_ALLOWED_PROFILES = frozenset({"CARD", "SELECTED"})
_HEX_CHARS = frozenset("0123456789abcdef")
_PUBLIC_PERMISSION_CODES = frozenset({"DISCLOSURE_NOT_AUTHORIZED"})
_PUBLIC_VALUE_CODES = frozenset({
    "CANDIDATE_IDENTITY_UNVERIFIED",
    "VISUAL_RAG_BUDGET_EXCEEDED",
    "LIBRARY_OFFLINE",
    "STALE_PREVIEW_GENERATION",
    "PREVIEW_WINDOW_NOT_FOUND",
    "PREVIEW_SOURCE_UNAVAILABLE",
    "MEDIA_RENDITION_UNAVAILABLE",
})
_PUBLIC_ERROR_CODES: dict[type[Exception], frozenset[str]] = {
    PermissionError: _PUBLIC_PERMISSION_CODES,
    ValueError: _PUBLIC_VALUE_CODES,
}


@dataclass(frozen=True)
class PersonalWindowCandidate:
    """Validated personal-library window candidate for inspect_visual_evidence."""

    library_id: str
    generation_id: str
    occurrence_id: str
    window_fingerprint: str
    profile: str = "CARD"

    @property
    def selection_id(self) -> str:
        return f"personal:{self.library_id}:{self.generation_id}:{self.occurrence_id}:{self.window_fingerprint}"


@dataclass(frozen=True)
class PersonalVisualEvidenceContext:
    """Trusted server-side context for personal MCP visual evidence inspection."""

    preview_service: Any
    disclosure: ServerDisclosureContext
    budget: VisualRagBudget | None = None


def _require_sha256_str(value: object) -> str:
    if type(value) is not str or len(value) != 64:
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
    if not set(value).issubset(_HEX_CHARS):
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
    return value


def _is_valid_text_token(value: str) -> bool:
    if not value.strip():
        return False
    if len(value) > 256:
        return False
    return "\x00" not in value


def _require_nonempty_str(value: object) -> str:
    if type(value) is not str or not _is_valid_text_token(value):
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
    return value


def _require_library_id(value: object) -> str:
    lib_id = _require_nonempty_str(value)
    try:
        LibraryId(lib_id)
    except ValueError as exc:
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED") from exc
    return lib_id


def _require_profile(value: object) -> str:
    if type(value) is not str or value not in _ALLOWED_PROFILES:
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
    return value


def _parse_single_candidate(item: object) -> PersonalWindowCandidate:
    if not isinstance(item, Mapping) or item.get("candidate_type") != "PERSONAL_WINDOW":
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
    return PersonalWindowCandidate(
        library_id=_require_library_id(item.get("library_id")),
        generation_id=_require_sha256_str(item.get("generation_id")),
        occurrence_id=_require_nonempty_str(item.get("occurrence_id")),
        window_fingerprint=_require_sha256_str(item.get("window_fingerprint")),
        profile=_require_profile(item.get("profile", "CARD")),
    )


def parse_personal_window_candidates(
    raw_candidates: Sequence[Mapping[str, Any]],
) -> tuple[PersonalWindowCandidate, ...]:
    """Parse and validate PERSONAL_WINDOW candidate descriptors."""
    if not isinstance(raw_candidates, (list, tuple)) or not raw_candidates:
        raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
    return tuple(_parse_single_candidate(item) for item in raw_candidates)


def _select_profile_sample(manifest_res: Mapping[str, Any], profile: str) -> Mapping[str, Any] | None:
    for sample in manifest_res.get("samples", ()):
        if isinstance(sample, Mapping) and sample.get("profile") == profile:
            return sample
    return None


def _unavailable_artifact() -> dict[str, Any]:
    return {
        "artifact_id": None,
        "evidence_scope": "PERSONAL_LIBRARY_PREVIEW_DERIVATIVE",
        "availability": "UNAVAILABLE",
        "evidence_class": None,
        "observation_status": "NOT_OBSERVED",
        "timing_basis": "SOURCE_NATIVE_PTS",
        "frame_count": 0,
        "abstention_reasons": ["PERSONAL_PREVIEW_UNAVAILABLE"],
    }


def _base_preview_artifact(sample: Mapping[str, Any], commitment: str) -> dict[str, Any]:
    return {
        "artifact_id": sample["derivative_id"],
        "manifest_commitment_sha256": commitment,
        "evidence_scope": "PERSONAL_LIBRARY_PREVIEW_DERIVATIVE",
        "observation_status": "NOT_OBSERVED",
        "timing_basis": "SOURCE_NATIVE_PTS",
        "frame_count": 1,
        "sample_pts": int(sample["pts"]),
        "timebase_num": int(sample["timebase_num"]),
        "timebase_den": int(sample["timebase_den"]),
        "profile": sample["profile"],
        "mime_type": sample["mime"],
        "width": int(sample["width"]),
        "height": int(sample["height"]),
    }


def _metadata_only_artifact(sample: Mapping[str, Any], commitment: str) -> dict[str, Any]:
    return {
        **_base_preview_artifact(sample, commitment),
        "availability": "METADATA_ONLY",
        "evidence_class": None,
        "expected_artifact_sha256": sample["artifact_sha256"],
    }


def _decode_preview_b64(img_res: Mapping[str, Any]) -> tuple[bytes, str]:
    b64 = img_res.get("image_bytes_base64")
    if type(b64) is not str or not b64:
        raise ValueError("MEDIA_RENDITION_UNAVAILABLE")
    raw = base64.b64decode(b64, validate=True)
    if not (0 < len(raw) <= PERSONAL_MCP_MAX_FRAME_RAW_BYTES):
        raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
    return raw, b64


def _decode_and_verify_preview(
    img_res: Mapping[str, Any],
    expected_sha: str,
    accountant: BudgetAccountant,
) -> tuple[bytes, str]:
    raw, b64 = _decode_preview_b64(img_res)
    if hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ValueError("MEDIA_RENDITION_UNAVAILABLE")
    accountant.reserve_artifact_bytes(len(raw))
    accountant.verified_frames += 1
    accountant.delivered_frames += 1
    return raw, b64


def _available_artifact(
    sample: Mapping[str, Any],
    commitment: str,
    byte_size: int,
    image_ref: str,
) -> dict[str, Any]:
    return {
        **_base_preview_artifact(sample, commitment),
        "availability": "AVAILABLE",
        "evidence_class": "MEASURED",
        "artifact_sha256": sample["artifact_sha256"],
        "byte_size": byte_size,
        "image_ref": image_ref,
    }


def _build_bundle_item(
    cand: PersonalWindowCandidate,
    artifacts: list[dict[str, Any]],
    abstention_reasons: list[str],
) -> dict[str, Any]:
    return {
        "candidate_id": cand.window_fingerprint,
        "candidate_type": "PERSONAL_WINDOW",
        "candidate_existence": {
            "evidence_class": "MEASURED",
            "index_admitted": True,
            "generation_id": cand.generation_id,
        },
        "source_attribution": {
            "library_id": cand.library_id,
            "generation_id": cand.generation_id,
            "occurrence_id": cand.occurrence_id,
            "window_fingerprint": cand.window_fingerprint,
            "coordinate_domain": "SOURCE_PTS",
        },
        "visual_artifacts": artifacts,
        "grounding_constraints": {
            "can_claim_retrieval_match": False,
            "can_claim_visual_content_without_inspection": False,
            "can_claim_interval_continuity": False,
            "can_claim_audio_event": False,
            "can_claim_exact_edit_boundary": False,
            "audio_evidence_status": "NOT_OBSERVED",
            "visual_inspection_status": "NOT_OBSERVED",
            "abstention_reasons": sorted(set(abstention_reasons)),
        },
    }


def _build_budget_dict(active_budget: VisualRagBudget, accountant: BudgetAccountant) -> dict[str, int]:
    return {
        "max_candidates": active_budget.max_candidates,
        "max_frames_per_candidate": active_budget.max_frames_per_candidate,
        "max_total_frames": active_budget.max_total_frames,
        "max_total_raw_bytes": active_budget.max_total_raw_bytes,
        "max_total_base64_bytes": active_budget.max_total_base64_bytes,
        "max_metadata_bytes": active_budget.max_metadata_bytes,
        "max_serialized_response_bytes": active_budget.max_serialized_response_bytes,
        "observed_candidates": accountant.observed_candidates,
        "declared_frames": accountant.declared_frames,
        "verified_frames": accountant.verified_frames,
        "delivered_frames": accountant.delivered_frames,
        "observed_raw_bytes": accountant.observed_raw_bytes,
        "observed_base64_bytes": accountant.observed_base64_bytes,
        "observed_metadata_bytes": 0,
    }


def _serialized_bundle_len(bundle: dict[str, Any]) -> int:
    return len(json.dumps(bundle, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def _finalize_bundle_metadata(
    bundle: dict[str, Any],
    active_budget: VisualRagBudget,
    accountant: BudgetAccountant,
) -> dict[str, Any]:
    for _ in range(3):
        bundle["budget"]["observed_metadata_bytes"] = _serialized_bundle_len(bundle)
    meta_len = _serialized_bundle_len(bundle)
    over_meta = meta_len > active_budget.max_metadata_bytes
    over_total = meta_len + accountant.observed_base64_bytes > active_budget.max_serialized_response_bytes
    if over_meta or over_total:
        raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
    return bundle


@dataclass
class _InspectionRun:
    context: PersonalVisualEvidenceContext
    accountant: BudgetAccountant
    images_out: list[dict[str, object]]
    include_images: bool


def _inspect_single_candidate(
    cand: PersonalWindowCandidate,
    run: _InspectionRun,
) -> dict[str, Any]:
    scope = MediaScope.from_dict({"kind": "RETAINED_WINDOW", "selection_id": cand.selection_id})
    manifest_res = run.context.preview_service.personal_manifest(scope, limit=8, offset=0)
    sample = _select_profile_sample(manifest_res, cand.profile)
    if sample is None or sample.get("media_state") != "READY":
        return _build_bundle_item(cand, [_unavailable_artifact()], ["PERSONAL_PREVIEW_UNAVAILABLE"])
    run.accountant.reserve_frames(candidate_frames=1)
    commitment = str(manifest_res["manifest_commitment_sha256"])
    if not run.include_images:
        return _build_bundle_item(cand, [_metadata_only_artifact(sample, commitment)], [])
    img_res = run.context.preview_service.personal_image(scope, str(sample["derivative_id"]))
    raw, b64 = _decode_and_verify_preview(img_res, str(sample["artifact_sha256"]), run.accountant)
    image_ref = f"image_content[{len(run.images_out)}]"
    run.images_out.append({
        "image_ref": image_ref,
        "artifact_sha256": str(sample["artifact_sha256"]),
        "mime_type": str(sample["mime"]),
        "data_base64": b64,
    })
    artifact = _available_artifact(sample, commitment, len(raw), image_ref)
    return _build_bundle_item(cand, [artifact], [])


def inspect_personal_visual_evidence(
    candidates: Sequence[Mapping[str, Any]],
    context: PersonalVisualEvidenceContext,
    *,
    include_images: bool = False,
    request_source_context_preview: str | None = None,
) -> dict[str, object]:
    """Inspect bounded personal-library preview derivatives under PERSONAL_AUTHORIZED_MCP."""
    if request_source_context_preview is not None:
        raise PermissionError("DISCLOSURE_NOT_AUTHORIZED")
    context.disclosure.require_metadata_allowed()
    active_budget = personal_mcp_visual_budget(context.budget)
    accountant = BudgetAccountant(active_budget)
    parsed = parse_personal_window_candidates(candidates)
    accountant.reserve_candidates(len(parsed))
    for cand in parsed:
        context.disclosure.require_personal_image_disclosure(library_id=cand.library_id)

    images_out: list[dict[str, object]] = []
    run = _InspectionRun(
        context=context,
        accountant=accountant,
        images_out=images_out,
        include_images=bool(include_images),
    )
    items = [_inspect_single_candidate(cand, run) for cand in parsed]

    bundle = {
        "schema_id": "vip07.visual-rag-evidence-bundle.v1",
        "status": "OK",
        "disclosure_scope": DisclosureScope.PERSONAL_AUTHORIZED_MCP.value,
        "budget": _build_budget_dict(active_budget, accountant),
        "items": items,
    }
    _finalize_bundle_metadata(bundle, active_budget, accountant)
    return {"status": "OK", "bundle": bundle, "images": images_out}


def _extract_error_code(exc: Exception) -> str:
    if len(exc.args) == 1 and type(exc.args[0]) is str:
        return exc.args[0]
    return ""


def _project_personal_visual_error(exc: Exception) -> dict[str, object]:
    code = _extract_error_code(exc)
    allowed_codes = _PUBLIC_ERROR_CODES.get(type(exc), frozenset())
    if code in allowed_codes:
        return {"status": "ERROR", "error_code": code}
    return {"status": "ERROR", "error_code": "DISCOVERY_FAILED"}


def build_personal_visual_evidence_handler(
    state,
    client,
    allowed,
    *,
    allow_visual_evidence: bool = False,
):
    """Build the personal MCP surface inspect_visual_evidence handler."""

    def invoke(
        *,
        candidates: Sequence[Mapping[str, Any]],
        include_images: bool = False,
        request_source_context_preview: str | None = None,
    ) -> dict[str, object]:
        from .personal_delivery import DeliveryService
        from .personal_library_jobs import JobStore
        from .personal_library_registry import PersonalLibraryRegistry
        from .personal_preview_adapter import PersonalPreviewService

        db = PersonalLibraryRegistry(state / "registry")
        store = JobStore(state / "jobs")
        try:
            view = DeliveryService(state, db, store, client, allowed=allowed, desktop=False)
            ids = frozenset(item.library_id for item in db.libraries() if view.restore(item))
            disclosure = ServerDisclosureContext(
                scope=DisclosureScope.PERSONAL_AUTHORIZED_MCP,
                authorized_personal_mcp=bool(allow_visual_evidence),
                authorized_library_ids=ids,
            )
            context = PersonalVisualEvidenceContext(
                preview_service=PersonalPreviewService(state, service=view),
                disclosure=disclosure,
            )
            return inspect_personal_visual_evidence(
                candidates,
                context,
                include_images=include_images,
                request_source_context_preview=request_source_context_preview,
            )
        except Exception as exc:
            return _project_personal_visual_error(exc)
        finally:
            store.close()
            db.close()

    return invoke
