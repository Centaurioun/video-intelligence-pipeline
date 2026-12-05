"""Strict fail-closed & partial-recovery AI JSON review importer for blind contact sheets."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
from typing import Any

from gate0.identity import opaque_id

from dataset_workbench.blind_prompt import (
    ALLOWED_TILE_CONCEPT_VOTES,
    PromptLeakageError,
    RESPONSE_SCHEMA_VERSION,
    check_control_chars,
    scan_no_leakage,
)
from dataset_workbench.profiles import DomainProfile

FOLLOWUP_RESPONSE_SCHEMA_VERSION = "ft1_silver_fullres_followup_response.v1"

VALID_PROVIDER_FAMILIES: frozenset[str] = frozenset(
    {"openai_chatgpt", "google_gemini", "anthropic_claude", "local_vlm", "other"}
)
_UNOBSERVED_FORBIDDEN_VOTES: frozenset[str] = frozenset(
    {"present_strict", "present_broad_only", "absent"}
)
_FENCE_BLOCK_RE = re.compile(
    r"```(?:json)?\s*\r?\n(.*?)\r?\n?```",
    re.DOTALL | re.IGNORECASE,
)


class ReviewValidationError(ValueError):
    """Fail-closed AI response validation error carrying a stable diagnostic code."""

    def __init__(
        self,
        message: str,
        *,
        code: str,
        details: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.details = dict(details or {})


@dataclass(frozen=True)
class ReviewImportResult:
    """Outcome of importing and validating an AI panel response."""

    session_id: str
    sheet_id: str
    provider_family: str
    observed_model_id: str
    import_status: str
    committed_tiles: tuple[str, ...]
    rejected_tiles: tuple[str, ...]
    errors: tuple[str, ...]
    raw_response_relpath: str
    raw_response_sha256: str
    followup_id: str | None = None


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _to_utf8_bytes(raw_text: str | bytes) -> tuple[bytes, str]:
    if isinstance(raw_text, bytes):
        try:
            text = raw_text.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise ReviewValidationError("raw_text is not valid UTF-8", code="INVALID_UTF8") from exc
        raw_bytes = raw_text
    elif isinstance(raw_text, str):
        for ch in raw_text:
            if 0xD800 <= ord(ch) <= 0xDFFF:
                raise ReviewValidationError("lone UTF-16 surrogate rejected", code="INVALID_UTF8")
        try:
            raw_bytes = raw_text.encode("utf-8", errors="strict")
        except UnicodeEncodeError as exc:
            raise ReviewValidationError("raw_text cannot be encoded as UTF-8", code="INVALID_UTF8") from exc
        text = raw_text
    else:
        raise ReviewValidationError("raw_text must be str or bytes", code="INVALID_FIELD_TYPE")

    if "\x00" in text:
        raise ReviewValidationError("NUL byte rejected in raw_text", code="CONTROL_CHAR_INJECTION")
    return raw_bytes, text


def _persist_raw_append_only(
    workspace_dir: Path,
    *,
    sheet_id: str,
    provider_family: str,
    raw_bytes: bytes,
) -> tuple[str, Path, str]:
    raw_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    raw_dir = workspace_dir / "reviews" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    attempt = 0
    while True:
        session_id = opaque_id(
            "rev",
            {
                "sheet_id": sheet_id,
                "provider_family": provider_family,
                "raw_sha256": raw_sha256,
                "attempt": attempt,
            },
        )
        relpath = Path("reviews/raw") / f"{session_id}.raw.txt"
        dest_abs = workspace_dir / relpath
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(dest_abs, flags, 0o600)
            break
        except FileExistsError:
            attempt += 1
            continue

    try:
        view = memoryview(raw_bytes)
        written = 0
        while written < len(view):
            written += os.write(fd, view[written:])
        os.fsync(fd)
    except Exception:
        os.close(fd)
        dest_abs.unlink(missing_ok=True)
        raise
    os.close(fd)
    os.chmod(dest_abs, 0o444)
    return session_id, relpath, raw_sha256


def _strip_markdown_fences(text: str) -> str:
    stripped = text.lstrip("\ufeff").strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if len(lines) >= 2 and lines[0].lstrip().startswith("```") and lines[-1].strip() == "```":
            return "\n".join(lines[1:-1]).strip()
    matches = _FENCE_BLOCK_RE.findall(stripped)
    if len(matches) == 1:
        return matches[0].strip()
    return stripped


def _strict_json_loads(text: str) -> Any:
    if "\x00" in text:
        raise ReviewValidationError("NUL byte rejected in JSON", code="CONTROL_CHAR_INJECTION")

    def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for key, val in pairs:
            if key in obj:
                raise ReviewValidationError(
                    f"duplicate JSON key '{key}'",
                    code="DUPLICATE_JSON_KEY",
                )
            try:
                check_control_chars(key, "json.key", allow_newlines=False)
            except PromptLeakageError as exc:
                raise ReviewValidationError(str(exc), code=exc.code) from exc
            obj[key] = val
        return obj

    def _reject_non_finite(token: str) -> Any:
        raise ReviewValidationError(
            f"non-finite JSON constant '{token}' rejected",
            code="NON_FINITE_JSON",
        )

    def _reject_non_finite_float(token: str) -> float:
        val = float(token)
        if not math.isfinite(val):
            raise ReviewValidationError(
                f"non-finite JSON float '{token}' rejected",
                code="NON_FINITE_JSON",
            )
        return val

    def _check_node(node: Any) -> None:
        if isinstance(node, str):
            try:
                check_control_chars(node, "json.value", allow_newlines=True)
            except PromptLeakageError as exc:
                raise ReviewValidationError(str(exc), code=exc.code) from exc
        elif isinstance(node, Mapping):
            for k, v in node.items():
                _check_node(k)
                _check_node(v)
        elif isinstance(node, list):
            for item in node:
                _check_node(item)

    try:
        parsed = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_non_finite,
            parse_float=_reject_non_finite_float,
        )
    except ReviewValidationError:
        raise
    except json.JSONDecodeError as exc:
        raise ReviewValidationError(f"invalid JSON: {exc}", code="INVALID_JSON") from exc

    _check_node(parsed)
    return parsed


def _validate_tile_payload(
    tile: Any,
    *,
    slot_to_asset: Mapping[str, str],
    seen_slots: set[str],
    allowed_concepts: set[str],
    dynamic_concepts: set[str],
) -> tuple[str, dict[str, Any]]:
    if not isinstance(tile, Mapping):
        raise ReviewValidationError("tile entry must be a JSON object", code="INVALID_TILE_OBJECT")

    slot_id = tile.get("slot_id")
    if not isinstance(slot_id, str) or not slot_id.strip():
        raise ReviewValidationError("tile.slot_id must be a non-empty string", code="INVALID_SLOT_ID")
    slot_id = slot_id.strip()

    if slot_id not in slot_to_asset:
        raise ReviewValidationError(
            f"slot_id '{slot_id}' does not exist on sheet",
            code="HALLUCINATED_SLOT_ID",
        )
    if slot_id in seen_slots:
        raise ReviewValidationError(
            f"duplicate slot_id '{slot_id}' in tiles",
            code="DUPLICATE_SLOT_ID",
        )

    image_observed = tile.get("image_observed")
    if not isinstance(image_observed, bool):
        raise ReviewValidationError(
            f"{slot_id}.image_observed must be a strict bool",
            code="INVALID_FIELD_TYPE",
        )

    camera_angle = tile.get("camera_angle")
    if camera_angle is not None and not isinstance(camera_angle, str):
        raise ReviewValidationError(
            f"{slot_id}.camera_angle must be str or null",
            code="INVALID_FIELD_TYPE",
        )

    visibility_flags_raw = tile.get("visibility_flags", [])
    if not isinstance(visibility_flags_raw, list) or not all(
        isinstance(x, str) and x.strip() for x in visibility_flags_raw
    ):
        raise ReviewValidationError(
            f"{slot_id}.visibility_flags must be a list of non-empty strings",
            code="INVALID_FIELD_TYPE",
        )
    visibility_flags = [str(x) for x in visibility_flags_raw]

    anatomical_obs = tile.get("anatomical_observations", {})
    if not isinstance(anatomical_obs, Mapping):
        raise ReviewValidationError(
            f"{slot_id}.anatomical_observations must be a JSON object",
            code="INVALID_FIELD_TYPE",
        )
    for k, v in anatomical_obs.items():
        if not isinstance(k, str) or not isinstance(v, (str, bool, int, float)):
            raise ReviewValidationError(
                f"{slot_id}.anatomical_observations contains invalid entry for {k!r}",
                code="INVALID_FIELD_TYPE",
            )

    concepts_raw = tile.get("concepts")
    if not isinstance(concepts_raw, Mapping):
        raise ReviewValidationError(
            f"{slot_id}.concepts must be a JSON object",
            code="INVALID_FIELD_TYPE",
        )

    clean_concepts: dict[str, str] = {}
    for cid, vote in concepts_raw.items():
        if not isinstance(cid, str) or not cid:
            raise ReviewValidationError(
                f"{slot_id}.concepts key must be a non-empty string",
                code="INVALID_FIELD_TYPE",
            )
        if cid in dynamic_concepts:
            raise ReviewValidationError(
                f"{slot_id} assigns FT2 dynamic concept '{cid}' in still-frame review",
                code="DYNAMIC_CONCEPT_FORBIDDEN",
            )
        if cid not in allowed_concepts:
            raise ReviewValidationError(
                f"{slot_id} references unknown still-frame concept '{cid}'",
                code="UNKNOWN_CONCEPT_ID",
            )
        if not isinstance(vote, str) or vote not in ALLOWED_TILE_CONCEPT_VOTES:
            raise ReviewValidationError(
                f"{slot_id}.concepts[{cid!r}] has invalid vote {vote!r}",
                code="INVALID_CONCEPT_VOTE",
            )
        if not image_observed and vote in _UNOBSERVED_FORBIDDEN_VOTES:
            raise ReviewValidationError(
                f"{slot_id}.concepts[{cid!r}]={vote!r} forbidden when image_observed=False",
                code="UNOBSERVED_IMAGE_VOTE_FORBIDDEN",
            )
        clean_concepts[cid] = vote

    if not image_observed and "clear_full_body" in visibility_flags:
        raise ReviewValidationError(
            f"{slot_id} cannot report clear_full_body when image_observed=False",
            code="SCHEMA_VISIBILITY_CONTRADICTION",
        )

    abstention_reason = tile.get("abstention_reason", "NONE")
    if not isinstance(abstention_reason, str) or not abstention_reason.strip():
        raise ReviewValidationError(
            f"{slot_id}.abstention_reason must be a non-empty string",
            code="INVALID_FIELD_TYPE",
        )
    brief_evidence = tile.get("brief_visual_evidence", "")
    if not isinstance(brief_evidence, str):
        raise ReviewValidationError(
            f"{slot_id}.brief_visual_evidence must be a string",
            code="INVALID_FIELD_TYPE",
        )

    try:
        scan_no_leakage(dict(tile))
    except PromptLeakageError as exc:
        raise ReviewValidationError(str(exc), code=exc.code) from exc

    normalized = {
        "slot_id": slot_id,
        "asset_id": slot_to_asset[slot_id],
        "image_observed": image_observed,
        "camera_angle": camera_angle,
        "visibility_flags": visibility_flags,
        "anatomical_observations": dict(anatomical_obs),
        "concepts": clean_concepts,
        "abstention_reason": abstention_reason,
        "brief_visual_evidence": brief_evidence,
        "raw_tile": dict(tile),
    }
    return slot_id, normalized


def import_review_response(
    db: sqlite3.Connection,
    workspace_dir: Path,
    profile: DomainProfile,
    *,
    sheet_id: str,
    provider_family: str,
    raw_text: str | bytes,
    observed_model_id: str = "NOT_OBSERVED",
    allow_partial_recovery: bool = False,
    execution_mode: str = "MANUAL_WEB_UI_EXPORT_IMPORT",
) -> ReviewImportResult:
    """Validate and persist an AI contact-sheet JSON response (fail-closed or partial recovery)."""
    if not isinstance(sheet_id, str) or not sheet_id.strip():
        raise ReviewValidationError("sheet_id must be a non-empty string", code="INVALID_FIELD_TYPE")
    if not isinstance(provider_family, str) or provider_family not in VALID_PROVIDER_FAMILIES:
        raise ReviewValidationError(
            f"invalid provider_family {provider_family!r}",
            code="INVALID_PROVIDER_FAMILY",
        )
    if not isinstance(observed_model_id, str) or not observed_model_id.strip():
        raise ReviewValidationError(
            "observed_model_id must be a non-empty string",
            code="INVALID_FIELD_TYPE",
        )
    if not isinstance(allow_partial_recovery, bool):
        raise ReviewValidationError(
            "allow_partial_recovery must be bool",
            code="INVALID_FIELD_TYPE",
        )
    if not isinstance(execution_mode, str) or not execution_mode.strip():
        raise ReviewValidationError(
            "execution_mode must be a non-empty string",
            code="INVALID_FIELD_TYPE",
        )

    sheet_row = db.execute(
        """
        SELECT profile_sha256, sheet_sha256, prompt_sha256
        FROM contact_sheets
        WHERE sheet_id = ?
        """,
        (sheet_id,),
    ).fetchone()
    if sheet_row is None:
        raise ReviewValidationError(f"unknown sheet_id '{sheet_id}'", code="UNKNOWN_SHEET_ID")
    db_profile_sha, db_sheet_sha, db_prompt_sha = sheet_row

    tile_rows = db.execute(
        """
        SELECT slot_id, asset_id
        FROM contact_sheet_tiles
        WHERE sheet_id = ?
        ORDER BY tile_index ASC
        """,
        (sheet_id,),
    ).fetchall()
    if not tile_rows:
        raise ReviewValidationError(f"contact sheet '{sheet_id}' has no tiles", code="EMPTY_CONTACT_SHEET")
    slot_to_asset: dict[str, str] = {str(s): str(a) for s, a in tile_rows}

    ws = Path(workspace_dir)
    raw_bytes, decoded_text = _to_utf8_bytes(raw_text)

    cleaned_json_text = _strip_markdown_fences(decoded_text)
    payload = _strict_json_loads(cleaned_json_text)
    if not isinstance(payload, dict):
        raise ReviewValidationError("top-level JSON payload must be an object", code="INVALID_TOP_LEVEL_TYPE")

    schema_ver = payload.get("schema_version")
    if schema_ver != RESPONSE_SCHEMA_VERSION:
        raise ReviewValidationError(
            f"expected schema_version={RESPONSE_SCHEMA_VERSION!r}, got {schema_ver!r}",
            code="SCHEMA_VERSION_MISMATCH",
        )

    payload_sheet_id = payload.get("sheet_id")
    if payload_sheet_id != sheet_id:
        raise ReviewValidationError(
            f"payload sheet_id {payload_sheet_id!r} != {sheet_id!r}",
            code="SHEET_ID_MISMATCH",
        )

    payload_profile_sha = payload.get("profile_sha256")
    if payload_profile_sha != profile.profile_sha256 or payload_profile_sha != db_profile_sha:
        raise ReviewValidationError(
            f"profile_sha256 mismatch: got {payload_profile_sha!r}, expected {profile.profile_sha256!r}",
            code="PROFILE_SHA256_MISMATCH",
        )

    payload_prompt_sha = payload.get("prompt_sha256")
    if db_prompt_sha is not None and payload_prompt_sha != db_prompt_sha:
        raise ReviewValidationError(
            f"prompt_sha256 mismatch: got {payload_prompt_sha!r}, expected {db_prompt_sha!r}",
            code="PROMPT_SHA256_MISMATCH",
        )

    payload_family = payload.get("provider_family")
    if payload_family is not None and payload_family != provider_family:
        raise ReviewValidationError(
            f"provider_family mismatch: payload {payload_family!r} != {provider_family!r}",
            code="PROVIDER_FAMILY_MISMATCH",
        )

    resolved_model_id = observed_model_id.strip()
    payload_model_id = payload.get("observed_model_id")
    if payload_model_id is not None:
        if not isinstance(payload_model_id, str) or not payload_model_id.strip():
            raise ReviewValidationError("observed_model_id must be a non-empty string", code="INVALID_FIELD_TYPE")
        payload_model_clean = payload_model_id.strip()
        if resolved_model_id == "NOT_OBSERVED":
            resolved_model_id = payload_model_clean
        elif payload_model_clean != "NOT_OBSERVED" and payload_model_clean != resolved_model_id:
            raise ReviewValidationError(
                f"observed_model_id mismatch: {payload_model_clean!r} != {resolved_model_id!r}",
                code="MODEL_ID_MISMATCH",
            )

    tiles_raw = payload.get("tiles")
    if not isinstance(tiles_raw, list):
        raise ReviewValidationError("tiles must be a JSON array", code="INVALID_TILES_FIELD")

    allowed_concepts = set(profile.still_frame_concepts())
    dynamic_concepts = {
        c.concept_id for c in profile.concepts if c.concept_id not in allowed_concepts
    }

    seen_slots: set[str] = set()
    valid_tiles_by_slot: dict[str, dict[str, Any]] = {}
    rejected_slots_list: list[str] = []
    errors: list[str] = []

    for idx, raw_tile in enumerate(tiles_raw):
        raw_slot = raw_tile.get("slot_id") if isinstance(raw_tile, Mapping) else None
        try:
            slot_id, clean_tile = _validate_tile_payload(
                raw_tile,
                slot_to_asset=slot_to_asset,
                seen_slots=seen_slots,
                allowed_concepts=allowed_concepts,
                dynamic_concepts=dynamic_concepts,
            )
        except ReviewValidationError as exc:
            if not allow_partial_recovery:
                raise
            errors.append(str(exc))
            if isinstance(raw_slot, str) and raw_slot.strip():
                s_clean = raw_slot.strip()
                if exc.code == "DUPLICATE_SLOT_ID":
                    valid_tiles_by_slot.pop(s_clean, None)
                if s_clean not in rejected_slots_list:
                    rejected_slots_list.append(s_clean)
                if s_clean in slot_to_asset and s_clean not in seen_slots:
                    seen_slots.add(s_clean)
            else:
                rejected_slots_list.append(f"INDEX_{idx}")
            continue

        seen_slots.add(slot_id)
        valid_tiles_by_slot[slot_id] = clean_tile

    missing_slots = [s for s in slot_to_asset if s not in valid_tiles_by_slot]
    if missing_slots and not allow_partial_recovery:
        raise ReviewValidationError(
            f"missing sheet slots: {missing_slots}",
            code="INCOMPLETE_SHEET_COVERAGE",
            details={"missing_slots": missing_slots},
        )

    if allow_partial_recovery and not valid_tiles_by_slot:
        raise ReviewValidationError(
            "no valid tiles could be recovered from response",
            code="NO_VALID_TILES_TO_RECOVER",
            details={"errors": errors},
        )

    for s in missing_slots:
        if s not in rejected_slots_list:
            rejected_slots_list.append(s)

    import_status = (
        "PARTIAL_RECOVERED"
        if (rejected_slots_list or errors)
        else "COMMITTED"
    )
    created_at = _utc_now_iso()
    effective_prompt_sha = str(db_prompt_sha or payload_prompt_sha or "")

    session_id, raw_relpath, raw_sha256 = _persist_raw_append_only(
        ws,
        sheet_id=sheet_id,
        provider_family=provider_family,
        raw_bytes=raw_bytes,
    )
    raw_abs = ws / raw_relpath

    committed_slots: list[str] = []
    try:
        with db:
            db.execute(
                """
                INSERT INTO ai_review_sessions (
                    session_id, sheet_id, followup_id, provider_family, observed_model_id,
                    profile_sha256, prompt_sha256, sheet_sha256,
                    raw_response_relpath, raw_response_sha256, execution_mode,
                    import_status, is_ai_silver, created_at
                ) VALUES (?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    session_id,
                    sheet_id,
                    provider_family,
                    resolved_model_id,
                    profile.profile_sha256,
                    effective_prompt_sha,
                    str(db_sheet_sha),
                    raw_relpath.as_posix(),
                    raw_sha256,
                    execution_mode,
                    import_status,
                    created_at,
                ),
            )

            for slot_id, asset_id in slot_to_asset.items():
                obs_id = opaque_id("obs", {"session_id": session_id, "slot_id": slot_id})
                if slot_id in valid_tiles_by_slot:
                    tile = valid_tiles_by_slot[slot_id]
                    db.execute(
                        """
                        INSERT INTO ai_tile_observations (
                            observation_id, session_id, sheet_id, slot_id, asset_id,
                            image_observed, camera_angle, visibility_flags_json,
                            anatomical_observations_json, concepts_json,
                            abstention_reason, brief_visual_evidence, status,
                            raw_tile_json, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'COMMITTED', ?, ?)
                        """,
                        (
                            obs_id,
                            session_id,
                            sheet_id,
                            slot_id,
                            asset_id,
                            int(tile["image_observed"]),
                            tile["camera_angle"],
                            json.dumps(tile["visibility_flags"], sort_keys=True),
                            json.dumps(tile["anatomical_observations"], sort_keys=True),
                            json.dumps(tile["concepts"], sort_keys=True),
                            tile["abstention_reason"],
                            tile["brief_visual_evidence"],
                            json.dumps(tile["raw_tile"], sort_keys=True),
                            created_at,
                        ),
                    )
                    committed_slots.append(slot_id)
                else:
                    db.execute(
                        """
                        INSERT INTO ai_tile_observations (
                            observation_id, session_id, sheet_id, slot_id, asset_id,
                            image_observed, camera_angle, visibility_flags_json,
                            anatomical_observations_json, concepts_json,
                            abstention_reason, brief_visual_evidence, status,
                            raw_tile_json, created_at
                        ) VALUES (?, ?, ?, ?, ?, 0, NULL, '[]', '{}', '{}', 'UNJUDGED', '', 'UNJUDGED', '{}', ?)
                        """,
                        (
                            obs_id,
                            session_id,
                            sheet_id,
                            slot_id,
                            asset_id,
                            created_at,
                        ),
                    )
    except Exception:
        raw_abs.unlink(missing_ok=True)
        raise

    return ReviewImportResult(
        session_id=session_id,
        sheet_id=sheet_id,
        provider_family=provider_family,
        observed_model_id=resolved_model_id,
        import_status=import_status,
        committed_tiles=tuple(committed_slots),
        rejected_tiles=tuple(rejected_slots_list),
        errors=tuple(errors),
        raw_response_relpath=raw_relpath.as_posix(),
        raw_response_sha256=raw_sha256,
        followup_id=None,
    )


def import_followup_review_response(
    db: sqlite3.Connection,
    workspace_dir: Path,
    profile: DomainProfile,
    *,
    followup_id: str,
    provider_family: str,
    raw_text: str | bytes,
    observed_model_id: str = "NOT_OBSERVED",
    execution_mode: str = "MANUAL_WEB_UI_FOLLOWUP_IMPORT",
) -> ReviewImportResult:
    """Validate and persist a full-resolution single-image AI follow-up JSON response."""
    if not isinstance(followup_id, str) or not followup_id.strip():
        raise ReviewValidationError("followup_id must be a non-empty string", code="INVALID_FIELD_TYPE")
    if not isinstance(provider_family, str) or provider_family not in VALID_PROVIDER_FAMILIES:
        raise ReviewValidationError(
            f"invalid provider_family {provider_family!r}",
            code="INVALID_PROVIDER_FAMILY",
        )
    if not isinstance(observed_model_id, str) or not observed_model_id.strip():
        raise ReviewValidationError(
            "observed_model_id must be a non-empty string",
            code="INVALID_FIELD_TYPE",
        )
    if not isinstance(execution_mode, str) or not execution_mode.strip():
        raise ReviewValidationError(
            "execution_mode must be a non-empty string",
            code="INVALID_FIELD_TYPE",
        )

    fup_row = db.execute(
        """
        SELECT asset_id, profile_sha256, image_sha256, prompt_sha256
        FROM followup_packets
        WHERE followup_id = ?
        """,
        (followup_id,),
    ).fetchone()
    if fup_row is None:
        raise ReviewValidationError(
            f"unknown followup_id '{followup_id}'",
            code="UNKNOWN_FOLLOWUP_ID",
        )
    db_asset_id, db_profile_sha, db_image_sha, db_prompt_sha = fup_row

    ws = Path(workspace_dir)
    raw_bytes, decoded_text = _to_utf8_bytes(raw_text)
    cleaned_json_text = _strip_markdown_fences(decoded_text)
    payload = _strict_json_loads(cleaned_json_text)
    if not isinstance(payload, dict):
        raise ReviewValidationError("top-level JSON payload must be an object", code="INVALID_TOP_LEVEL_TYPE")

    schema_ver = payload.get("schema_version")
    if schema_ver != FOLLOWUP_RESPONSE_SCHEMA_VERSION:
        raise ReviewValidationError(
            f"expected schema_version={FOLLOWUP_RESPONSE_SCHEMA_VERSION!r}, got {schema_ver!r}",
            code="SCHEMA_VERSION_MISMATCH",
        )

    payload_fup_id = payload.get("followup_id")
    if payload_fup_id != followup_id:
        raise ReviewValidationError(
            f"payload followup_id {payload_fup_id!r} != {followup_id!r}",
            code="FOLLOWUP_ID_MISMATCH",
        )

    payload_profile_sha = payload.get("profile_sha256")
    if payload_profile_sha != profile.profile_sha256 or payload_profile_sha != db_profile_sha:
        raise ReviewValidationError(
            f"profile_sha256 mismatch: got {payload_profile_sha!r}, expected {profile.profile_sha256!r}",
            code="PROFILE_SHA256_MISMATCH",
        )

    payload_prompt_sha = payload.get("prompt_sha256")
    if payload_prompt_sha != db_prompt_sha:
        raise ReviewValidationError(
            f"prompt_sha256 mismatch: got {payload_prompt_sha!r}, expected {db_prompt_sha!r}",
            code="PROMPT_SHA256_MISMATCH",
        )

    payload_image_sha = payload.get("image_sha256")
    if payload_image_sha != db_image_sha:
        raise ReviewValidationError(
            f"image_sha256 mismatch: got {payload_image_sha!r}, expected {db_image_sha!r}",
            code="IMAGE_SHA256_MISMATCH",
        )

    payload_family = payload.get("provider_family")
    if payload_family is not None and payload_family != provider_family:
        raise ReviewValidationError(
            f"provider_family mismatch: payload {payload_family!r} != {provider_family!r}",
            code="PROVIDER_FAMILY_MISMATCH",
        )

    resolved_model_id = observed_model_id.strip()
    payload_model_id = payload.get("observed_model_id")
    if payload_model_id is not None:
        if not isinstance(payload_model_id, str) or not payload_model_id.strip():
            raise ReviewValidationError("observed_model_id must be a non-empty string", code="INVALID_FIELD_TYPE")
        payload_model_clean = payload_model_id.strip()
        if resolved_model_id == "NOT_OBSERVED":
            resolved_model_id = payload_model_clean
        elif payload_model_clean != "NOT_OBSERVED" and payload_model_clean != resolved_model_id:
            raise ReviewValidationError(
                f"observed_model_id mismatch: {payload_model_clean!r} != {resolved_model_id!r}",
                code="MODEL_ID_MISMATCH",
            )

    allowed_concepts = set(profile.still_frame_concepts())
    dynamic_concepts = {
        c.concept_id for c in profile.concepts if c.concept_id not in allowed_concepts
    }
    tile_payload = dict(payload)
    if "slot_id" not in tile_payload:
        tile_payload["slot_id"] = "FULLRES"

    slot_to_asset = {"FULLRES": str(db_asset_id)}
    slot_id, clean_tile = _validate_tile_payload(
        tile_payload,
        slot_to_asset=slot_to_asset,
        seen_slots=set(),
        allowed_concepts=allowed_concepts,
        dynamic_concepts=dynamic_concepts,
    )

    created_at = _utc_now_iso()
    session_id, raw_relpath, raw_sha256 = _persist_raw_append_only(
        ws,
        sheet_id=followup_id,
        provider_family=provider_family,
        raw_bytes=raw_bytes,
    )
    raw_abs = ws / raw_relpath

    try:
        with db:
            db.execute(
                """
                INSERT INTO ai_review_sessions (
                    session_id, sheet_id, followup_id, provider_family, observed_model_id,
                    profile_sha256, prompt_sha256, sheet_sha256,
                    raw_response_relpath, raw_response_sha256, execution_mode,
                    import_status, is_ai_silver, created_at
                ) VALUES (?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'COMMITTED', 1, ?)
                """,
                (
                    session_id,
                    followup_id,
                    provider_family,
                    resolved_model_id,
                    profile.profile_sha256,
                    str(db_prompt_sha),
                    str(db_image_sha),
                    raw_relpath.as_posix(),
                    raw_sha256,
                    execution_mode,
                    created_at,
                ),
            )
            obs_id = opaque_id("obs", {"session_id": session_id, "slot_id": slot_id})
            db.execute(
                """
                INSERT INTO ai_tile_observations (
                    observation_id, session_id, sheet_id, slot_id, asset_id,
                    image_observed, camera_angle, visibility_flags_json,
                    anatomical_observations_json, concepts_json,
                    abstention_reason, brief_visual_evidence, status,
                    raw_tile_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'COMMITTED', ?, ?)
                """,
                (
                    obs_id,
                    session_id,
                    followup_id,
                    slot_id,
                    str(db_asset_id),
                    int(clean_tile["image_observed"]),
                    clean_tile["camera_angle"],
                    json.dumps(clean_tile["visibility_flags"], sort_keys=True),
                    json.dumps(clean_tile["anatomical_observations"], sort_keys=True),
                    json.dumps(clean_tile["concepts"], sort_keys=True),
                    clean_tile["abstention_reason"],
                    clean_tile["brief_visual_evidence"],
                    json.dumps(clean_tile["raw_tile"], sort_keys=True),
                    created_at,
                ),
            )
    except Exception:
        raw_abs.unlink(missing_ok=True)
        raise

    return ReviewImportResult(
        session_id=session_id,
        sheet_id=followup_id,
        provider_family=provider_family,
        observed_model_id=resolved_model_id,
        import_status="COMMITTED",
        committed_tiles=(slot_id,),
        rejected_tiles=(),
        errors=(),
        raw_response_relpath=raw_relpath.as_posix(),
        raw_response_sha256=raw_sha256,
        followup_id=followup_id,
    )


__all__ = [
    "FOLLOWUP_RESPONSE_SCHEMA_VERSION",
    "ReviewImportResult",
    "ReviewValidationError",
    "VALID_PROVIDER_FAMILIES",
    "import_followup_review_response",
    "import_review_response",
]
