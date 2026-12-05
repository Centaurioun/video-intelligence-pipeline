"""Ontology-grounded blind-review prompt generator with zero-leakage scanning."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import re
import sqlite3
from typing import Any

from gate1.canonical_json import sha256_digest

from dataset_workbench.profiles import DomainProfile

PROMPT_TEMPLATE_VERSION = "ft1_silver_blind_prompt.v1"
RESPONSE_SCHEMA_VERSION = "ft1_silver_panel_response.v1"

ALLOWED_TILE_CONCEPT_VOTES: tuple[str, ...] = (
    "present_strict",
    "present_broad_only",
    "absent",
    "uncertain",
    "not_visible_occluded",
    "not_observed",
)

FORBIDDEN_LEAKAGE_KEYS: frozenset[str] = frozenset(
    {
        "rank",
        "retrieval_rank",
        "score",
        "retrieval_score",
        "similarity",
        "source_path",
        "source_locator",
        "filename",
        "original_filename",
        "original_relpath_source",
        "original_relpath_vault",
        "query_text",
        "gold_label",
        "human_label",
        "other_run_grades",
        "other_run_votes",
        "pts",
        "integer_pts",
        "timebase",
        "timebase_num",
        "timebase_den",
        "occurrence_id",
        "source_id",
        "source_revision_sha256",
        "frame_id",
        "asset_id",
        "group_id",
        "performer_group_id",
    }
)
FORBIDDEN_LEAKAGE_STRING_TOKENS: tuple[str, ...] = (
    "retrieval_rank",
    "retrieval_score",
    "gold_label",
    "human_gold_label",
    "other_run_votes",
    "other_run_grades",
    "source_revision_sha256",
)
PROHIBITED_CLAIM_TOKENS: tuple[str, ...] = (
    "HUMAN_GOLD_ACCEPTED",
    "accuracy_probability",
    "overall AI accuracy",
    "human review complete",
    "10 independent experts",
)
_CASE_INSENSITIVE_PROHIBITED_TOKENS: tuple[str, ...] = (
    "accuracy_probability",
    "overall ai accuracy",
    "human review complete",
    "10 independent experts",
)


class PromptLeakageError(ValueError):
    """Raised when a blind prompt fails zero-leakage or control-char validation."""

    def __init__(self, message: str, *, code: str = "LEAKAGE_DETECTED") -> None:
        super().__init__(f"{code}: {message}")
        self.code = code


@dataclass(frozen=True)
class BlindPromptPacket:
    """Digest-pinned blind VLM prompt packet associated with a contact sheet."""

    sheet_id: str
    profile_id: str
    profile_sha256: str
    sheet_sha256: str
    prompt_sha256: str
    target_hint: str
    slot_ids: tuple[str, ...]
    allowed_concept_ids: tuple[str, ...]
    prompt_text: str
    prompt_relpath: str


def check_control_chars(value: str, field: str, *, allow_newlines: bool = True) -> None:
    if "\x00" in value:
        raise PromptLeakageError(f"NUL byte rejected in {field}", code="CONTROL_CHAR_INJECTION")
    allowed = {"\n", "\t"} if allow_newlines else set()
    for ch in value:
        code = ord(ch)
        if 0xD800 <= code <= 0xDFFF:
            raise PromptLeakageError(f"Lone UTF-16 surrogate rejected in {field}", code="INVALID_UTF8")
        if code < 32 and ch not in allowed:
            raise PromptLeakageError(f"Control character rejected in {field}", code="CONTROL_CHAR_INJECTION")


def scan_no_leakage(
    obj: Any,
    *,
    forbidden_values: Sequence[str] = (),
    path: str = "$",
) -> None:
    """Adapted zero-leakage scanner checking keys, prohibited claims, and restricted source tokens."""
    if isinstance(obj, Mapping):
        for key, val in obj.items():
            if not isinstance(key, str):
                raise PromptLeakageError(f"non-string key at {path}", code="INVALID_FIELD_TYPE")
            check_control_chars(key, f"{path}.key", allow_newlines=False)
            if key.lower() in FORBIDDEN_LEAKAGE_KEYS:
                raise PromptLeakageError(f"forbidden leakage key '{key}' at {path}", code="LEAKAGE_DETECTED")
            scan_no_leakage(val, forbidden_values=forbidden_values, path=f"{path}.{key}")
    elif isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            scan_no_leakage(item, forbidden_values=forbidden_values, path=f"{path}[{idx}]")
    elif isinstance(obj, str):
        check_control_chars(obj, path, allow_newlines=True)
        lowered = obj.lower()
        for token in PROHIBITED_CLAIM_TOKENS:
            if token in obj:
                raise PromptLeakageError(f"prohibited claim token '{token}' at {path}", code="PROHIBITED_CLAIM")
        for token_ci in _CASE_INSENSITIVE_PROHIBITED_TOKENS:
            if token_ci in lowered:
                raise PromptLeakageError(f"prohibited claim token '{token_ci}' at {path}", code="PROHIBITED_CLAIM")
        for leak_tok in FORBIDDEN_LEAKAGE_STRING_TOKENS:
            if leak_tok in lowered:
                raise PromptLeakageError(
                    f"forbidden leakage token '{leak_tok}' in string at {path}",
                    code="LEAKAGE_DETECTED",
                )
        for secret in forbidden_values:
            if not secret:
                continue
            if len(secret) >= 4:
                if secret in obj or secret.lower() in lowered:
                    raise PromptLeakageError(
                        f"restricted source value '{secret}' leaked at {path}",
                        code="LEAKAGE_DETECTED",
                    )
            elif len(secret) >= 2:
                if re.search(rf"(?<![A-Za-z0-9]){re.escape(secret)}(?![A-Za-z0-9])", obj):
                    raise PromptLeakageError(
                        f"restricted short source token '{secret}' leaked at {path}",
                        code="LEAKAGE_DETECTED",
                    )
    elif isinstance(obj, float) and not math.isfinite(obj):
        raise PromptLeakageError(f"non-finite float at {path}", code="NON_FINITE_JSON")


def _collect_forbidden_leakage_values(
    db: sqlite3.Connection,
    workspace_dir: Path,
    profile: DomainProfile,
) -> list[str]:
    ontology_terms: set[str] = {profile.profile_id.lower()}
    for concept in profile.concepts:
        ontology_terms.add(concept.concept_id.lower())
        ontology_terms.add(concept.canonical_fr.lower())
        for alias in concept.tr_aliases:
            ontology_terms.add(alias.lower())

    forbidden: set[str] = set()
    ws_str = str(workspace_dir)
    if len(ws_str) >= 4:
        forbidden.add(ws_str)
    if len(workspace_dir.name) >= 4 and workspace_dir.name.lower() not in ontology_terms:
        forbidden.add(workspace_dir.name)

    rows = db.execute(
        """
        SELECT asset_id, original_sha256, canonical_pixel_sha256,
               original_relpath_vault, original_filename, source_domain,
               source_id, source_revision_sha256, group_id, performer_group_id,
               session_id, metadata_json
        FROM assets
        """
    ).fetchall()
    for row in rows:
        (
            asset_id,
            orig_sha,
            pix_sha,
            rel_vault,
            orig_fname,
            source_domain,
            source_id,
            rev_sha,
            group_id,
            perf_group_id,
            sess_id,
            meta_json,
        ) = row
        for val in (
            asset_id,
            orig_sha,
            pix_sha,
            rel_vault,
            orig_fname,
            source_id,
            rev_sha,
            group_id,
            perf_group_id,
            sess_id,
        ):
            if val:
                forbidden.add(str(val))
        if source_domain and str(source_domain).lower() not in ontology_terms:
            forbidden.add(str(source_domain))
        if orig_fname:
            stem = Path(str(orig_fname)).stem
            if len(stem) >= 4 and stem.lower() not in ontology_terms:
                forbidden.add(stem)
        if meta_json:
            try:
                meta = json.loads(meta_json)
            except Exception:
                meta = {}
            if isinstance(meta, Mapping):
                rel_src = meta.get("original_relpath_source")
                if isinstance(rel_src, str) and len(rel_src) >= 4:
                    forbidden.add(rel_src)
                    parent_name = Path(rel_src).parent.name
                    if len(parent_name) >= 4 and parent_name.lower() not in ontology_terms:
                        forbidden.add(parent_name)
                for key in ("source_locator", "source_url", "folder"):
                    val = meta.get(key)
                    if isinstance(val, str) and len(val) >= 4:
                        forbidden.add(val)

    return sorted(forbidden)


def render_blind_prompt(
    db: sqlite3.Connection,
    workspace_dir: Path,
    profile: DomainProfile,
    sheet_id: str,
    *,
    target_hint: str = "generic_vlm",
) -> BlindPromptPacket:
    """Render an ontology-grounded, zero-leakage blind prompt pinned to sheet & profile digests."""
    if not isinstance(sheet_id, str) or not sheet_id.strip():
        raise ValueError("sheet_id must be a non-empty string")
    if not isinstance(target_hint, str) or not target_hint.strip():
        raise ValueError("target_hint must be a non-empty string")

    ws = Path(workspace_dir)
    sheet_row = db.execute(
        """
        SELECT sheet_id, profile_id, profile_sha256, grid_size, image_relpath, sheet_sha256
        FROM contact_sheets
        WHERE sheet_id = ?
        """,
        (sheet_id,),
    ).fetchone()
    if sheet_row is None:
        raise ValueError(f"UNKNOWN_SHEET_ID:{sheet_id}")

    _, db_profile_id, db_profile_sha, grid_size, image_relpath, sheet_sha256 = sheet_row
    if db_profile_sha != profile.profile_sha256:
        raise ValueError(
            f"PROFILE_SHA256_MISMATCH: sheet expects {db_profile_sha}, got {profile.profile_sha256}"
        )

    tile_rows = db.execute(
        """
        SELECT t.slot_id, t.tile_index, t.asset_id, t.low_source_resolution,
               r.third_party_ai_processing_eligible, r.pii_redacted
        FROM contact_sheet_tiles t
        LEFT JOIN asset_rights r ON t.asset_id = r.asset_id
        WHERE t.sheet_id = ?
        ORDER BY t.tile_index ASC
        """,
        (sheet_id,),
    ).fetchall()
    if not tile_rows:
        raise ValueError(f"EMPTY_CONTACT_SHEET_TILES:{sheet_id}")

    slot_ids: list[str] = []
    tile_lines: list[str] = []
    for slot_id, _, asset_id, low_res, ai_ok, pii_ok in tile_rows:
        if ai_ok != 1:
            raise ValueError(f"THIRD_PARTY_AI_ELIGIBILITY_REQUIRED:{asset_id}")
        if pii_ok != 1:
            raise ValueError(f"PII_REDACTED_REQUIRED:{asset_id}")
        slot_ids.append(str(slot_id))
        note = " [LOW_SOURCE_RESOLUTION]" if low_res else ""
        tile_lines.append(f"- `{slot_id}`{note}")

    allowed_concept_ids = profile.still_frame_concepts()
    if not allowed_concept_ids:
        raise ValueError("PROFILE_HAS_NO_STILL_FRAME_CONCEPTS")

    cue_schema = {k: list(v) for k, v in profile.anatomical_cue_schema.items()}
    prompt_spec = {
        "template_version": PROMPT_TEMPLATE_VERSION,
        "response_schema_version": RESPONSE_SCHEMA_VERSION,
        "sheet_id": sheet_id,
        "profile_id": str(db_profile_id),
        "profile_sha256": profile.profile_sha256,
        "sheet_sha256": str(sheet_sha256),
        "grid_size": int(grid_size),
        "target_hint": target_hint.strip(),
        "slot_ids": slot_ids,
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
    # Also handle any custom profile concept whose still_frame_sufficient=True and scope isn't FT1_STATIC_IMAGE/FT1_CONTROL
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
        "# Blind Still-Frame Visual Annotation Packet",
        "",
        f"- **Target Hint:** `{target_hint.strip()}`",
        f"- **Response Schema Version:** `{RESPONSE_SCHEMA_VERSION}`",
        f"- **Sheet ID:** `{sheet_id}`",
        f"- **Profile ID:** `{profile.profile_id}` (version `{profile.profile_version}`)",
        f"- **Profile SHA-256:** `{profile.profile_sha256}`",
        f"- **Sheet SHA-256:** `{sheet_sha256}`",
        f"- **Prompt SHA-256:** `{prompt_sha256}`",
        "",
        "## Conservative Still-Frame Observer Rules",
        "1. Inspect ONLY the attached contact sheet image tile by tile (`T01` .. `T"
        + f"{len(slot_ids):02d}"
        + "`). Do not guess hidden anatomy or temporal motion.",
        "2. Evaluate ONLY the still-frame-eligible concepts listed below. Dynamic motion concepts requiring video trajectories are excluded and MUST NOT appear in `concepts`.",
        "3. Use `\"not_visible_occluded\"` or `\"uncertain\"` (with an explicit `abstention_reason`) whenever feet, ankles, knees, turnout, or body lines are cropped, dark, blurred, low-resolution, or ambiguous.",
        "4. If a tile is blank, corrupted, or unreadable, set `\"image_observed\": false` and do NOT emit `\"present_strict\"`, `\"present_broad_only\"`, or `\"absent\"` (use `\"not_observed\"` or omit concept votes).",
        "5. Allowed per-concept votes: `present_strict`, `present_broad_only`, `absent`, `uncertain`, `not_visible_occluded`, `not_observed`.",
        "6. Return ONLY strict valid JSON (no NaN/Infinity, no duplicate keys, no commentary outside the JSON object).",
        "",
        "## Tile Slots on Attached Sheet",
        *tile_lines,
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

    sample_slot = slot_ids[0]
    sample_concept = allowed_concept_ids[0]
    template_json = {
        "schema_version": RESPONSE_SCHEMA_VERSION,
        "sheet_id": sheet_id,
        "profile_sha256": profile.profile_sha256,
        "prompt_sha256": prompt_sha256,
        "provider_family": target_hint.strip()
        if target_hint.strip()
        in {"openai_chatgpt", "google_gemini", "anthropic_claude", "local_vlm", "other"}
        else "openai_chatgpt",
        "observed_model_id": "NOT_OBSERVED",
        "tiles": [
            {
                "slot_id": sample_slot,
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
        ],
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

    forbidden_values = _collect_forbidden_leakage_values(db, ws, profile)
    scan_no_leakage(
        {
            "prompt_text": prompt_text,
            "slot_ids": slot_ids,
            "allowed_concept_ids": list(allowed_concept_ids),
        },
        forbidden_values=forbidden_values,
    )

    prompt_relpath = Path("exports/prompts") / f"{sheet_id}.prompt.md"
    prompt_abs = ws / prompt_relpath
    prompt_abs.parent.mkdir(parents=True, exist_ok=True)
    prompt_abs.write_bytes(prompt_text.encode("utf-8"))

    with db:
        db.execute(
            "UPDATE contact_sheets SET prompt_sha256 = ? WHERE sheet_id = ?",
            (prompt_sha256, sheet_id),
        )

    return BlindPromptPacket(
        sheet_id=sheet_id,
        profile_id=str(db_profile_id),
        profile_sha256=profile.profile_sha256,
        sheet_sha256=str(sheet_sha256),
        prompt_sha256=prompt_sha256,
        target_hint=target_hint.strip(),
        slot_ids=tuple(slot_ids),
        allowed_concept_ids=allowed_concept_ids,
        prompt_text=prompt_text,
        prompt_relpath=prompt_relpath.as_posix(),
    )


__all__ = [
    "ALLOWED_TILE_CONCEPT_VOTES",
    "BlindPromptPacket",
    "FORBIDDEN_LEAKAGE_KEYS",
    "FORBIDDEN_LEAKAGE_STRING_TOKENS",
    "PROHIBITED_CLAIM_TOKENS",
    "PROMPT_TEMPLATE_VERSION",
    "PromptLeakageError",
    "RESPONSE_SCHEMA_VERSION",
    "check_control_chars",
    "render_blind_prompt",
    "scan_no_leakage",
]
