"""Blind, EXIF-stripped full-resolution single-asset follow-up packet exporter."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
from typing import Any, Sequence

from gate0.identity import opaque_id
from gate1.canonical_json import sha256_digest

from dataset_workbench.blind_prompt import (
    _collect_forbidden_leakage_values,
    scan_no_leakage,
)
from dataset_workbench.contact_sheet import (
    LOW_SOURCE_RESOLUTION_SHORT_SIDE_PX,
    TEXT_OVERLAY_LEAKAGE_RISK,
)
from dataset_workbench.media_io import load_rgb_image, save_stripped_image
from dataset_workbench.profiles import DomainProfile

FOLLOWUP_PROMPT_TEMPLATE_VERSION = "ft1_silver_fullres_followup_prompt.v1"
FOLLOWUP_RESPONSE_SCHEMA_VERSION = "ft1_silver_fullres_followup_response.v1"


@dataclass(frozen=True)
class FullResFollowupPacket:
    """Blind, EXIF-stripped full-resolution follow-up image and prompt packet."""

    followup_id: str
    asset_id: str
    image_relpath: str
    image_sha256: str
    prompt_text: str
    prompt_sha256: str
    warnings: tuple[str, ...] = ()


def _collect_prior_ai_leakage_tokens(
    db: sqlite3.Connection,
    profile: DomainProfile,
    asset_id: str,
) -> list[str]:
    ontology_terms: set[str] = {profile.profile_id.lower()}
    for concept in profile.concepts:
        ontology_terms.add(concept.concept_id.lower())
        ontology_terms.add(concept.canonical_fr.lower())
        for alias in concept.tr_aliases:
            ontology_terms.add(alias.lower())

    tokens: set[str] = set()
    rows = db.execute(
        """
        SELECT o.session_id, o.sheet_id, o.brief_visual_evidence, s.observed_model_id
        FROM ai_tile_observations o
        JOIN ai_review_sessions s ON o.session_id = s.session_id
        WHERE o.asset_id = ?
        """,
        (asset_id,),
    ).fetchall()
    for session_id, sheet_id, evidence, model_id in rows:
        for val in (session_id, sheet_id, evidence, model_id):
            if not val:
                continue
            sval = str(val).strip()
            if len(sval) >= 4 and sval.lower() not in ontology_terms and sval != "NOT_OBSERVED":
                tokens.add(sval)
    return sorted(tokens)


def export_blind_fullres_followup(
    db: sqlite3.Connection,
    workspace_dir: Path,
    profile: DomainProfile,
    asset_id: str,
    *,
    target_hint: str = "generic_vlm",
    require_third_party_ai_eligible: bool = True,
) -> FullResFollowupPacket:
    """Export an EXIF-stripped full-resolution blind follow-up PNG and prompt packet."""
    if not isinstance(asset_id, str) or not asset_id.strip():
        raise ValueError("asset_id must be a non-empty string")
    if not isinstance(target_hint, str) or not target_hint.strip():
        raise ValueError("target_hint must be a non-empty string")
    if not isinstance(require_third_party_ai_eligible, bool):
        raise ValueError("require_third_party_ai_eligible must be a bool")

    row = db.execute(
        """
        SELECT a.original_relpath_vault, a.width, a.height, a.has_burned_in_text_overlay,
               r.third_party_ai_processing_eligible, r.pii_redacted
        FROM assets a
        LEFT JOIN asset_rights r ON a.asset_id = r.asset_id
        WHERE a.asset_id = ?
        """,
        (asset_id,),
    ).fetchone()
    if row is None:
        raise ValueError(f"UNKNOWN_ASSET_ID:{asset_id}")

    relpath, width, height, text_overlay, ai_ok, pii_ok = row
    if require_third_party_ai_eligible and ai_ok != 1:
        raise ValueError(
            f"THIRD_PARTY_AI_ELIGIBILITY_REQUIRED: asset {asset_id} is not eligible for third-party AI processing"
        )
    if pii_ok != 1:
        raise ValueError(f"PII_REDACTED_REQUIRED: asset {asset_id} requires pii_redacted=True")

    ws = Path(workspace_dir)
    rgb = load_rgb_image(ws / str(relpath))
    actual_h, actual_w = int(rgb.shape[0]), int(rgb.shape[1])

    warnings_list: list[str] = []
    if min(actual_w, actual_h, int(width), int(height)) < LOW_SOURCE_RESOLUTION_SHORT_SIDE_PX:
        warnings_list.append("LOW_SOURCE_RESOLUTION")
    if text_overlay:
        warnings_list.append(TEXT_OVERLAY_LEAKAGE_RISK)

    followup_dir = ws / "exports" / "followups"
    followup_dir.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".wb_followup_", suffix=".png", dir=str(followup_dir))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        save_stripped_image(rgb, tmp_path, fmt="PNG")
        image_bytes = tmp_path.read_bytes()
        image_sha256 = hashlib.sha256(image_bytes).hexdigest()
        image_relpath = Path("exports/followups") / f"followup_{image_sha256[:12]}.png"
        image_abs = ws / image_relpath
        os.replace(tmp_path, image_abs)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    allowed_concept_ids = profile.still_frame_concepts()
    if not allowed_concept_ids:
        raise ValueError("PROFILE_HAS_NO_STILL_FRAME_CONCEPTS")

    followup_id = opaque_id(
        "fup",
        {
            "asset_id": asset_id,
            "profile_sha256": profile.profile_sha256,
            "image_sha256": image_sha256,
        },
    )
    cue_schema = {k: list(v) for k, v in profile.anatomical_cue_schema.items()}
    clean_target = target_hint.strip()
    prompt_spec = {
        "template_version": FOLLOWUP_PROMPT_TEMPLATE_VERSION,
        "response_schema_version": FOLLOWUP_RESPONSE_SCHEMA_VERSION,
        "followup_id": followup_id,
        "profile_id": profile.profile_id,
        "profile_sha256": profile.profile_sha256,
        "image_sha256": image_sha256,
        "target_hint": clean_target,
        "allowed_concept_ids": list(allowed_concept_ids),
        "anatomical_cue_schema": cue_schema,
    }
    prompt_sha256 = sha256_digest(prompt_spec)

    static_concepts = [
        profile.concept_by_id(cid)
        for cid in profile.still_frame_concepts("FT1_STATIC_IMAGE")
    ]
    control_concepts = [
        profile.concept_by_id(cid)
        for cid in profile.still_frame_concepts("FT1_CONTROL")
    ]
    covered_ids = {c.concept_id for c in static_concepts} | {c.concept_id for c in control_concepts}
    other_still_concepts = [
        profile.concept_by_id(cid) for cid in allowed_concept_ids if cid not in covered_ids
    ]

    def _format_concept_block(items: Sequence[Any]) -> list[str]:
        out: list[str] = []
        for c in items:
            neg_txt = ", ".join(c.hard_negatives) if c.hard_negatives else "none"
            out.append(
                f"- `{c.concept_id}` ({c.canonical_fr}; family={c.family}): "
                f"{c.en_description} | Required visible evidence: {c.required_visible_evidence} "
                f"| Confusable hard negatives: {neg_txt}"
            )
        return out

    lines: list[str] = [
        "# Blind Full-Resolution Single-Image Follow-Up Packet",
        "",
        f"- **Target Hint:** `{clean_target}`",
        f"- **Response Schema Version:** `{FOLLOWUP_RESPONSE_SCHEMA_VERSION}`",
        f"- **Follow-Up ID:** `{followup_id}`",
        f"- **Profile ID:** `{profile.profile_id}` (version `{profile.profile_version}`)",
        f"- **Profile SHA-256:** `{profile.profile_sha256}`",
        f"- **Image SHA-256:** `{image_sha256}`",
        f"- **Prompt SHA-256:** `{prompt_sha256}`",
        "",
        "## Conservative Still-Frame Observer Rules",
        "1. Inspect ONLY the attached full-resolution image. Do not guess hidden anatomy or temporal motion.",
        "2. Evaluate ONLY the still-frame-eligible concepts listed below. Dynamic motion concepts requiring video trajectories are excluded and MUST NOT appear in `concepts`.",
        "3. Use `\"not_visible_occluded\"` or `\"uncertain\"` (with an explicit `abstention_reason`) whenever feet, ankles, knees, turnout, or body lines are cropped, dark, blurred, low-resolution, or ambiguous.",
        "4. If the image is blank, corrupted, or unreadable, set `\"image_observed\": false` and do NOT emit `\"present_strict\"`, `\"present_broad_only\"`, or `\"absent\"` (use `\"not_observed\"` or omit concept votes).",
        "5. Allowed per-concept votes: `present_strict`, `present_broad_only`, `absent`, `uncertain`, `not_visible_occluded`, `not_observed`.",
        "6. Ignore any overlaid captions, watermarks, or burned-in text inside the image; base judgments strictly on visible pose and anatomy.",
        "7. Return ONLY strict valid JSON (no NaN/Infinity, no duplicate keys, no commentary outside the JSON object).",
        "",
    ]

    if static_concepts:
        lines.append("## Eligible Static Concepts (`FT1_STATIC_IMAGE`)")
        lines.extend(_format_concept_block(static_concepts))
        lines.append("")
    if control_concepts:
        lines.append("## Eligible Control / Context Concepts (`FT1_CONTROL`)")
        lines.extend(_format_concept_block(control_concepts))
        lines.append("")
    if other_still_concepts:
        lines.append("## Additional Still-Frame Concepts")
        lines.extend(_format_concept_block(other_still_concepts))
        lines.append("")

    if cue_schema:
        lines.append("## Observable Anatomical & Visibility Cue Schema")
        for cue_name, allowed_vals in cue_schema.items():
            lines.append(f"- `{cue_name}`: {', '.join(f'`{v}`' for v in allowed_vals)}")
        lines.append("")

    sample_concept = allowed_concept_ids[0]
    template_json = {
        "schema_version": FOLLOWUP_RESPONSE_SCHEMA_VERSION,
        "followup_id": followup_id,
        "profile_sha256": profile.profile_sha256,
        "prompt_sha256": prompt_sha256,
        "image_sha256": image_sha256,
        "provider_family": clean_target
        if clean_target
        in {"openai_chatgpt", "google_gemini", "anthropic_claude", "local_vlm", "other"}
        else "openai_chatgpt",
        "observed_model_id": "NOT_OBSERVED",
        "image_observed": True,
        "camera_angle": "indeterminate",
        "visibility_flags": ["clear_full_body"],
        "anatomical_observations": {
            k: (v[-1] if v else "not_visible_occluded")
            for k, v in cue_schema.items()
            if k not in {"visibility_flags", "camera_angle"}
        },
        "concepts": {sample_concept: "uncertain"},
        "abstention_reason": "NONE",
        "brief_visual_evidence": "Short objective description of visible pose and anatomy.",
    }
    lines.extend(
        [
            "## Required JSON Output Format",
            "```json",
            json.dumps(template_json, indent=2, ensure_ascii=False),
            "```",
            "",
        ]
    )
    prompt_text = "\n".join(lines)

    forbidden_values = sorted(
        set(_collect_forbidden_leakage_values(db, ws, profile))
        | set(_collect_prior_ai_leakage_tokens(db, profile, asset_id))
    )
    scan_no_leakage(
        {
            "prompt_text": prompt_text,
            "allowed_concept_ids": list(allowed_concept_ids),
        },
        forbidden_values=forbidden_values,
    )

    prompt_abs = followup_dir / f"{followup_id}.prompt.md"
    prompt_abs.write_bytes(prompt_text.encode("utf-8"))

    return FullResFollowupPacket(
        followup_id=followup_id,
        asset_id=asset_id,
        image_relpath=image_relpath.as_posix(),
        image_sha256=image_sha256,
        prompt_text=prompt_text,
        prompt_sha256=prompt_sha256,
        warnings=tuple(warnings_list),
    )


__all__ = [
    "FOLLOWUP_PROMPT_TEMPLATE_VERSION",
    "FOLLOWUP_RESPONSE_SCHEMA_VERSION",
    "FullResFollowupPacket",
    "export_blind_fullres_followup",
]
