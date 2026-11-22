"""Offline simulated 5+5 AI panel evaluation infrastructure (M5).

Implements blind neutral-ID evaluation packets, strict 12-field response
validation, family-aware diagnostics with honest missingness, seeded random
consensus audit, and a 5-tier human review queue without external AI calls,
network access, or human-gold promotion.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import random
import re
import stat
import sys
from typing import Any

from gate0.canonical_json import canonical_bytes
from gate0.identity import digest_bytes, digest_json, opaque_id, validate_opaque_id

SCHEMA_VERSION_PACKET = "vip_fvs.ai_panel_packet.v1"
SCHEMA_VERSION_REPORT = "vip.ai_panel_review.v1"

PROVIDER_FAMILIES: tuple[str, str] = ("chatgpt", "gemini")
SESSIONS_PER_FAMILY = 5
EXPECTED_TOTAL_SESSIONS = 10

VALID_GRADES: tuple[str, ...] = (
    "STRICT",
    "BROAD_ONLY",
    "IRRELEVANT",
    "UNCERTAIN",
    "UNJUDGED",
    "NOT_ASSESSED",
)
ASSESSED_GRADES: tuple[str, ...] = ("STRICT", "BROAD_ONLY", "IRRELEVANT", "UNCERTAIN")
SUBSTANTIVE_GRADES = ASSESSED_GRADES
RELEVANCE_GRADES: tuple[str, ...] = ("STRICT", "BROAD_ONLY", "IRRELEVANT")
NON_ASSESSED_GRADES: tuple[str, ...] = ("UNJUDGED", "NOT_ASSESSED")
ORDINAL_RELEVANCE: dict[str, int] = {"IRRELEVANT": 0, "BROAD_ONLY": 1, "STRICT": 2}

VALID_BASES: tuple[str, ...] = ("VISUALLY_OBSERVED", "EDITORIAL_INFERENCE", "NOT_OBSERVED")
ASSESSED_BASES: tuple[str, ...] = ("VISUALLY_OBSERVED", "EDITORIAL_INFERENCE")

REQUIRED_CONTENT_FIELDS: frozenset[str] = frozenset(
    {
        "eval_id",
        "run_id",
        "provider_family",
        "model_id_if_observed",
        "candidate_id",
        "intent_id",
        "grade",
        "basis",
        "rationale",
        "uncertainty",
        "image_observed",
    }
)
REQUIRED_RESPONSE_FIELDS: frozenset[str] = REQUIRED_CONTENT_FIELDS | {"response_hash"}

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

TIER_LABELS: dict[int, str] = {
    1: "OPPOSED_FAMILY_CONSENSUS",
    2: "WITHIN_FAMILY_INSTABILITY_OR_ADJACENT_SPLIT",
    3: "INSUFFICIENT_VISUAL_OR_SEMANTIC_UNCERTAINTY",
    4: "HIGH_EDITORIAL_IMPACT",
    5: "RANDOM_CONSENSUS_AUDIT",
}

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$", re.ASCII)


class PanelValidationError(ValueError):
    """Fail-closed validation error carrying a stable diagnostic error code."""

    def __init__(self, message: str, *, code: str, details: Mapping[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.details = dict(details or {})


def _require_non_empty_str(value: Any, field: str, *, allow_newlines: bool = False) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PanelValidationError(f"{field} must be a non-empty string", code="INVALID_FIELD_TYPE")
    _check_control_chars(value, field, allow_newlines=allow_newlines)
    return value


def _check_control_chars(value: str, field: str, *, allow_newlines: bool = True) -> None:
    if "\x00" in value:
        raise PanelValidationError(f"NUL byte rejected in {field}", code="CONTROL_CHAR_INJECTION")
    allowed = {"\n", "\t"} if allow_newlines else set()
    for ch in value:
        code = ord(ch)
        if 0xD800 <= code <= 0xDFFF:
            raise PanelValidationError(f"Lone UTF-16 surrogate rejected in {field}", code="INVALID_UTF8")
        if code < 32 and ch not in allowed:
            raise PanelValidationError(f"Control character rejected in {field}", code="CONTROL_CHAR_INJECTION")


def _require_opaque_id(value: Any, field: str) -> str:
    text = _require_non_empty_str(value, field)
    try:
        validate_opaque_id(text)
    except ValueError as exc:
        raise PanelValidationError(f"malformed opaque identifier in {field}: {text}", code="INVALID_FIELD_TYPE") from exc
    return text


def _require_strict_int(value: Any, field: str, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise PanelValidationError(f"{field} must be an integer (not bool)", code="INVALID_FIELD_TYPE")
    if minimum is not None and value < minimum:
        raise PanelValidationError(f"{field} must be >= {minimum}", code="INVALID_VALUE_RANGE")
    return value


def _require_sha256(value: Any, field: str) -> str:
    if not isinstance(value, str) or _SHA256_RE.fullmatch(value) is None:
        raise PanelValidationError(f"{field} must be lowercase 64-char hex SHA-256", code="INVALID_DIGEST")
    return value


def _is_darwin_system_symlink(cur: Path) -> bool:
    if sys.platform != "darwin":
        return False
    if cur not in (Path("/var"), Path("/tmp"), Path("/etc")):
        return False
    try:
        return os.path.realpath(cur) == f"/private{cur}"
    except OSError:
        return False


def _normalize_darwin_system_prefix(abs_path: Path) -> Path:
    if sys.platform != "darwin" or len(abs_path.parts) < 2:
        return abs_path
    top = Path("/") / abs_path.parts[1]
    if _is_darwin_system_symlink(top):
        return Path("/private" + str(abs_path))
    return abs_path


def _reject_symlink_dirs(abs_dir: Path) -> None:
    anchor = abs_dir.anchor or "/"
    cur = Path(anchor)
    for part in abs_dir.parts[1:]:
        cur = cur / part
        try:
            st = os.lstat(cur)
        except FileNotFoundError as exc:
            raise PanelValidationError(f"missing parent directory: {cur}", code="MISSING_FILE") from exc
        except OSError as exc:
            raise PanelValidationError(f"cannot stat parent directory: {cur}", code="UNSAFE_PATH") from exc
        if stat.S_ISLNK(st.st_mode):
            if _is_darwin_system_symlink(cur):
                continue
            raise PanelValidationError(f"symlinked parent directory rejected at {cur}", code="UNSAFE_SYMLINK")
        if not stat.S_ISDIR(st.st_mode):
            raise PanelValidationError(f"non-directory parent rejected at {cur}", code="UNSAFE_PATH")


def assert_safe_contained_path(
    path: Path | str,
    root: Path | str,
    *,
    must_exist: bool = True,
    allow_dir: bool = False,
) -> Path:
    """Enforce path containment inside root and reject symlinks/hardlinks/.. traversal."""
    raw_path = Path(path)
    if ".." in raw_path.parts:
        raise PanelValidationError(f"path traversal '..' rejected: {raw_path}", code="PATH_CONTAINMENT_VIOLATION")
    root_path = Path(root)
    try:
        root_stat = os.lstat(root_path)
    except OSError as exc:
        raise PanelValidationError(f"root directory unreadable: {root_path}", code="UNSAFE_PATH") from exc
    if stat.S_ISLNK(root_stat.st_mode) or not stat.S_ISDIR(root_stat.st_mode):
        raise PanelValidationError(f"root must be a real non-symlink directory: {root_path}", code="UNSAFE_SYMLINK")
    root_abs = Path(os.path.abspath(root_path))
    _reject_symlink_dirs(root_abs.parent)
    root_resolved = root_path.resolve(strict=True)
    candidate = raw_path if raw_path.is_absolute() else (root_resolved / raw_path)
    candidate_norm = _normalize_darwin_system_prefix(Path(os.path.abspath(candidate)))
    if not candidate_norm.is_relative_to(root_resolved):
        raise PanelValidationError(f"path escapes root: {raw_path}", code="PATH_CONTAINMENT_VIOLATION")

    rel = candidate_norm.relative_to(root_resolved)
    cur = root_resolved
    for part in rel.parts:
        cur = cur / part
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            if must_exist:
                raise PanelValidationError(f"missing required path: {cur}", code="MISSING_FILE")
            break
        except OSError as exc:
            raise PanelValidationError(f"cannot stat path component: {cur}", code="UNSAFE_PATH") from exc
        if stat.S_ISLNK(st.st_mode):
            raise PanelValidationError(f"symlink rejected at {cur}", code="UNSAFE_SYMLINK")

    if must_exist:
        st = os.lstat(candidate_norm)
        if stat.S_ISLNK(st.st_mode):
            raise PanelValidationError(f"symlink rejected at {candidate_norm}", code="UNSAFE_SYMLINK")
        if allow_dir:
            if not stat.S_ISDIR(st.st_mode):
                raise PanelValidationError(f"expected directory at {candidate_norm}", code="UNSAFE_PATH")
        else:
            if not stat.S_ISREG(st.st_mode):
                raise PanelValidationError(f"expected regular file at {candidate_norm}", code="UNSAFE_PATH")
            if st.st_nlink != 1:
                raise PanelValidationError(f"hardlink rejected (st_nlink={st.st_nlink}): {candidate_norm}", code="UNSAFE_HARDLINK")
    return candidate_norm


def read_immutable_bytes(path: Path | str, *, root: Path | str | None = None) -> tuple[bytes, str]:
    """Read raw regular file without following symlinks or permitting hardlinks."""
    if root is not None:
        target = assert_safe_contained_path(path, root, must_exist=True, allow_dir=False)
    else:
        target = Path(path)
        if ".." in target.parts:
            raise PanelValidationError("path traversal '..' rejected", code="PATH_CONTAINMENT_VIOLATION")
        target_abs = Path(os.path.abspath(target))
        _reject_symlink_dirs(target_abs.parent)
        try:
            st = os.lstat(target)
        except OSError as exc:
            raise PanelValidationError(f"cannot stat file: {target}", code="MISSING_FILE") from exc
        if stat.S_ISLNK(st.st_mode):
            raise PanelValidationError(f"symlink rejected: {target}", code="UNSAFE_SYMLINK")
        if not stat.S_ISREG(st.st_mode):
            raise PanelValidationError(f"non-regular file rejected: {target}", code="UNSAFE_PATH")
        if st.st_nlink != 1:
            raise PanelValidationError(f"hardlink rejected (st_nlink={st.st_nlink}): {target}", code="UNSAFE_HARDLINK")

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(target, flags)
    except OSError as exc:
        raise PanelValidationError(f"failed safe open on {target}: {exc}", code="UNSAFE_SYMLINK") from exc
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise PanelValidationError(f"non-regular file rejected: {target}", code="UNSAFE_PATH")
        if st.st_nlink != 1:
            raise PanelValidationError(f"hardlink rejected (st_nlink={st.st_nlink}): {target}", code="UNSAFE_HARDLINK")
        chunks: list[bytes] = []
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
        data = b"".join(chunks)
    finally:
        os.close(fd)
    return data, digest_bytes(data)


def write_immutable_bytes(path: Path | str, data: bytes, *, root: Path | str) -> str:
    """Write new raw file using O_CREAT|O_EXCL|O_NOFOLLOW inside root; never overwrite."""
    if not isinstance(data, bytes):
        raise PanelValidationError("immutable write requires bytes", code="INVALID_FIELD_TYPE")
    target = assert_safe_contained_path(path, root, must_exist=False, allow_dir=False)
    root_resolved = Path(root).resolve(strict=True)
    rel_parent = target.parent.relative_to(root_resolved)
    cur = root_resolved
    for part in rel_parent.parts:
        cur = cur / part
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            os.mkdir(cur, 0o755)
        else:
            if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
                raise PanelValidationError(f"unsafe parent directory {cur}", code="UNSAFE_SYMLINK")

    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(target, flags, 0o644)
    except FileExistsError as exc:
        raise PanelValidationError(f"immutable raw file already exists: {target}", code="RAW_FILE_EXISTS") from exc
    except OSError as exc:
        raise PanelValidationError(f"failed immutable write on {target}: {exc}", code="UNSAFE_PATH") from exc
    try:
        view = memoryview(data)
        written = 0
        while written < len(view):
            written += os.write(fd, view[written:])
    finally:
        os.close(fd)
    return digest_bytes(data)


def strict_json_loads(raw: bytes | str, *, label: str = "json") -> Any:
    """Strictly parse UTF-8 JSON rejecting duplicate keys, NaN/Inf, surrogates, and NUL bytes."""
    if isinstance(raw, bytes):
        try:
            text = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise PanelValidationError(f"{label} is not valid UTF-8", code="INVALID_UTF8") from exc
    elif isinstance(raw, str):
        for ch in raw:
            if 0xD800 <= ord(ch) <= 0xDFFF:
                raise PanelValidationError(f"lone UTF-16 surrogate rejected in {label}", code="INVALID_UTF8")
        text = raw
    else:
        raise PanelValidationError(f"{label} must be bytes or str", code="INVALID_FIELD_TYPE")

    if "\x00" in text:
        raise PanelValidationError(f"NUL byte rejected in {label}", code="CONTROL_CHAR_INJECTION")

    def _reject_dup_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for key, val in pairs:
            if key in obj:
                raise PanelValidationError(
                    f"duplicate JSON key '{key}' in {label}",
                    code="DUPLICATE_JSON_KEY",
                )
            _check_control_chars(key, f"{label}.key", allow_newlines=False)
            obj[key] = val
        return obj

    def _reject_non_finite(token: str) -> Any:
        raise PanelValidationError(
            f"non-finite JSON constant '{token}' rejected in {label}",
            code="NON_FINITE_JSON",
        )

    def _reject_non_finite_float(token: str) -> float:
        val = float(token)
        if not math.isfinite(val):
            raise PanelValidationError(
                f"non-finite JSON float '{token}' rejected in {label}",
                code="NON_FINITE_JSON",
            )
        return val

    def _reject_surrogates(node: Any) -> None:
        if isinstance(node, str):
            for ch in node:
                if 0xD800 <= ord(ch) <= 0xDFFF:
                    raise PanelValidationError(
                        f"lone UTF-16 surrogate rejected in {label}",
                        code="INVALID_UTF8",
                    )
        elif isinstance(node, Mapping):
            for k, v in node.items():
                _reject_surrogates(k)
                _reject_surrogates(v)
        elif isinstance(node, (list, tuple)):
            for item in node:
                _reject_surrogates(item)

    try:
        parsed = json.loads(
            text,
            object_pairs_hook=_reject_dup_keys,
            parse_constant=_reject_non_finite,
            parse_float=_reject_non_finite_float,
        )
    except PanelValidationError:
        raise
    except json.JSONDecodeError as exc:
        raise PanelValidationError(f"invalid JSON in {label}: {exc}", code="INVALID_JSON") from exc
    _reject_surrogates(parsed)
    return parsed


def _scan_no_leakage(
    obj: Any,
    *,
    forbidden_values: Sequence[str] = (),
    path: str = "$",
) -> None:
    if isinstance(obj, Mapping):
        for key, val in obj.items():
            if not isinstance(key, str):
                raise PanelValidationError(f"non-string key at {path}", code="INVALID_FIELD_TYPE")
            _check_control_chars(key, f"{path}.key", allow_newlines=False)
            if key.lower() in FORBIDDEN_LEAKAGE_KEYS:
                raise PanelValidationError(
                    f"forbidden leakage key '{key}' at {path}",
                    code="LEAKAGE_DETECTED",
                )
            _scan_no_leakage(val, forbidden_values=forbidden_values, path=f"{path}.{key}")
    elif isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            _scan_no_leakage(item, forbidden_values=forbidden_values, path=f"{path}[{idx}]")
    elif isinstance(obj, str):
        _check_control_chars(obj, path, allow_newlines=True)
        lowered = obj.lower()
        for token in PROHIBITED_CLAIM_TOKENS:
            if token in obj:
                raise PanelValidationError(
                    f"prohibited claim token '{token}' at {path}",
                    code="PROHIBITED_CLAIM",
                )
        for token_ci in _CASE_INSENSITIVE_PROHIBITED_TOKENS:
            if token_ci in lowered:
                raise PanelValidationError(
                    f"prohibited claim token '{token_ci}' at {path}",
                    code="PROHIBITED_CLAIM",
                )
        for leak_tok in FORBIDDEN_LEAKAGE_STRING_TOKENS:
            if leak_tok in lowered:
                raise PanelValidationError(
                    f"forbidden leakage token '{leak_tok}' in string at {path}",
                    code="LEAKAGE_DETECTED",
                )
        skip_short = (
            path.startswith("$.response_schema")
            or path == "$.manifest.schema_version"
            or path.endswith("_digest")
            or path.endswith(".image_sha256")
        )
        for secret in forbidden_values:
            if not secret:
                continue
            if len(secret) >= 4:
                if secret in obj:
                    raise PanelValidationError(
                        f"restricted bridge value leaked at {path}",
                        code="LEAKAGE_DETECTED",
                    )
            elif len(secret) >= 2 and not skip_short:
                if re.search(rf"(?<![A-Za-z0-9]){re.escape(secret)}(?![A-Za-z0-9])", obj):
                    raise PanelValidationError(
                        f"restricted bridge value leaked at {path}",
                        code="LEAKAGE_DETECTED",
                    )
    elif isinstance(obj, float) and not math.isfinite(obj):
        raise PanelValidationError(f"non-finite float at {path}", code="NON_FINITE_JSON")


def make_neutral_candidate_id(seed_material: Any) -> str:
    """Create a neutral opaque candidate_id independent of rank or source path."""
    return opaque_id("cand", seed_material)


@dataclass(frozen=True)
class CandidateBridgeEntry:
    candidate_id: str
    frame_id: str
    source_id: str
    source_revision_sha256: str
    occurrence_id: str
    selected_stream_index: int | None
    integer_pts: int
    timebase_num: int
    timebase_den: int
    thumbnail_provenance: str
    source_locator: str = ""
    retrieval_rank: int | None = None
    retrieval_score: float | None = None


@dataclass(frozen=True)
class RestrictedCandidateBridge:
    eval_id: str
    synthetic_fixture_id: str
    entries: tuple[CandidateBridgeEntry, ...]
    bridge_digest: str


@dataclass(frozen=True)
class PacketImageDescriptor:
    candidate_id: str
    image_id: str
    image_sha256: str
    width: int
    height: int
    readable: bool


@dataclass(frozen=True)
class IntentSpec:
    intent_id: str
    label: str
    criteria: str
    status: str = "UNSEEN"


@dataclass(frozen=True)
class SessionRunSpec:
    run_id: str
    provider_family: str
    session_index: int


@dataclass(frozen=True)
class BlindEvalPacket:
    schema_version: str
    eval_id: str
    synthetic_fixture_id: str
    rubric_version: str
    presentation_seed: str
    instructions_text: str
    candidates: tuple[PacketImageDescriptor, ...]
    intents: tuple[IntentSpec, ...]
    sessions: tuple[SessionRunSpec, ...]
    presentation_permutations: dict[str, tuple[str, ...]]
    response_schema: dict[str, Any]
    intents_digest: str
    rubric_digest: str
    instructions_digest: str
    schema_digest: str
    manifest_digest: str
    packet_digest: str
    bridge_digest: str
    synthetic_only: bool = True
    human_gold_accepted: bool = False
    gold_accepted: bool = False

    @property
    def candidate_ids(self) -> tuple[str, ...]:
        return tuple(c.candidate_id for c in self.candidates)

    @property
    def intent_ids(self) -> tuple[str, ...]:
        return tuple(i.intent_id for i in self.intents)

    @property
    def session_map(self) -> dict[str, SessionRunSpec]:
        return {s.run_id: s for s in self.sessions}


def default_response_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "required": sorted(REQUIRED_RESPONSE_FIELDS),
        "properties": {
            "eval_id": {"type": "string", "minLength": 1},
            "run_id": {"type": "string", "minLength": 1},
            "provider_family": {"type": "string", "enum": list(PROVIDER_FAMILIES)},
            "model_id_if_observed": {"type": ["string", "null"]},
            "candidate_id": {"type": "string", "minLength": 1},
            "intent_id": {"type": "string", "minLength": 1},
            "grade": {"type": "string", "enum": list(VALID_GRADES)},
            "basis": {"type": "string", "enum": list(VALID_BASES)},
            "rationale": {"type": "string"},
            "uncertainty": {"type": ["string", "number"]},
            "image_observed": {"type": "boolean"},
            "response_hash": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
        },
    }


def _packet_digest_payloads(
    *,
    eval_id: str,
    synthetic_fixture_id: str,
    rubric_version: str,
    presentation_seed: str,
    instructions_text: str,
    candidates: tuple[PacketImageDescriptor, ...],
    intents: tuple[IntentSpec, ...],
    sessions: tuple[SessionRunSpec, ...],
    presentation_permutations: Mapping[str, Sequence[str]],
    response_schema: Mapping[str, Any],
    bridge_digest: str,
) -> dict[str, Any]:
    intents_payload = [
        {"intent_id": i.intent_id, "label": i.label, "criteria": i.criteria, "status": i.status}
        for i in intents
    ]
    rubric_payload = {
        "rubric_version": rubric_version,
        "valid_grades": list(VALID_GRADES),
        "valid_bases": list(VALID_BASES),
    }
    intents_digest = digest_json(intents_payload)
    rubric_digest = digest_json(rubric_payload)
    instructions_digest = digest_bytes(instructions_text.encode("utf-8"))
    schema_digest = digest_json(dict(response_schema))
    manifest_payload = {
        "schema_version": SCHEMA_VERSION_PACKET,
        "eval_id": eval_id,
        "synthetic_fixture_id": synthetic_fixture_id,
        "rubric_version": rubric_version,
        "presentation_seed": presentation_seed,
        "candidates": [
            {
                "candidate_id": c.candidate_id,
                "image_id": c.image_id,
                "image_sha256": c.image_sha256,
                "width": c.width,
                "height": c.height,
                "readable": c.readable,
            }
            for c in candidates
        ],
        "sessions": [
            {
                "run_id": s.run_id,
                "provider_family": s.provider_family,
                "session_index": s.session_index,
            }
            for s in sessions
        ],
        "presentation_permutations": {k: list(v) for k, v in sorted(presentation_permutations.items())},
        "intents_digest": intents_digest,
        "rubric_digest": rubric_digest,
        "instructions_digest": instructions_digest,
        "schema_digest": schema_digest,
        "bridge_digest": bridge_digest,
        "synthetic_only": True,
        "human_gold_accepted": False,
        "gold_accepted": False,
    }
    manifest_digest = digest_json(manifest_payload)
    packet_digest = digest_json(
        {
            "manifest_digest": manifest_digest,
            "intents_digest": intents_digest,
            "rubric_digest": rubric_digest,
            "instructions_digest": instructions_digest,
            "schema_digest": schema_digest,
            "bridge_digest": bridge_digest,
        }
    )
    return {
        "intents_payload": intents_payload,
        "manifest_payload": manifest_payload,
        "intents_digest": intents_digest,
        "rubric_digest": rubric_digest,
        "instructions_digest": instructions_digest,
        "schema_digest": schema_digest,
        "manifest_digest": manifest_digest,
        "packet_digest": packet_digest,
    }


def build_blind_eval_packet(
    *,
    eval_id: str,
    synthetic_fixture_id: str,
    candidates: Sequence[Mapping[str, Any]],
    intents: Sequence[Mapping[str, Any]],
    rubric_version: str = "rubric.5plus5.v1",
    presentation_seed: str = "seed-0",
    instructions_text: str = (
        "Evaluate each candidate image strictly on visual evidence against the stated intent. "
        "Do not infer rank, score, or external metadata. Mark unreadable images NOT_ASSESSED."
    ),
    run_ids_by_family: Mapping[str, Sequence[str]] | None = None,
) -> tuple[BlindEvalPacket, RestrictedCandidateBridge]:
    """Build a digest-pinned blind evaluation packet and separate restricted source bridge."""
    _require_opaque_id(eval_id, "eval_id")
    _require_non_empty_str(synthetic_fixture_id, "synthetic_fixture_id")
    if not synthetic_fixture_id.startswith("synthetic-fixture-"):
        raise PanelValidationError(
            "synthetic_fixture_id must start with 'synthetic-fixture-'",
            code="INVALID_FIXTURE_ID",
        )
    _require_non_empty_str(rubric_version, "rubric_version")
    _require_non_empty_str(presentation_seed, "presentation_seed")
    _require_non_empty_str(instructions_text, "instructions_text", allow_newlines=True)

    if not candidates:
        raise PanelValidationError("at least one candidate is required", code="EMPTY_CANDIDATES")
    if not intents:
        raise PanelValidationError("at least one intent is required", code="EMPTY_INTENTS")

    bridge_entries: list[CandidateBridgeEntry] = []
    descriptors: list[PacketImageDescriptor] = []
    seen_cids: set[str] = set()
    forbidden_secrets: list[str] = []

    for idx, row in enumerate(candidates):
        if not isinstance(row, Mapping):
            raise PanelValidationError("candidate entry must be a mapping", code="INVALID_FIELD_TYPE")
        frame_id = _require_non_empty_str(row.get("frame_id"), "frame_id")
        source_id = _require_non_empty_str(row.get("source_id"), "source_id")
        rev_sha = _require_sha256(row.get("source_revision_sha256"), "source_revision_sha256")
        occ_id = _require_non_empty_str(row.get("occurrence_id"), "occurrence_id")
        stream_idx = row.get("selected_stream_index")
        if stream_idx is not None:
            stream_idx = _require_strict_int(stream_idx, "selected_stream_index", minimum=0)
        pts = _require_strict_int(row.get("integer_pts"), "integer_pts", minimum=0)
        tb_num = _require_strict_int(row.get("timebase_num"), "timebase_num", minimum=1)
        tb_den = _require_strict_int(row.get("timebase_den"), "timebase_den", minimum=1)
        thumb_prov = _require_non_empty_str(row.get("thumbnail_provenance"), "thumbnail_provenance")
        source_locator = str(row.get("source_locator", ""))
        rank = row.get("retrieval_rank")
        if rank is not None:
            rank = _require_strict_int(rank, "retrieval_rank", minimum=1)
        score = row.get("retrieval_score")
        if score is not None:
            if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
                raise PanelValidationError("retrieval_score must be finite number", code="INVALID_FIELD_TYPE")
            score = float(score)

        cid = row.get("candidate_id")
        if cid is None:
            cid = make_neutral_candidate_id(
                {
                    "eval_id": eval_id,
                    "idx": idx,
                    "occurrence_id": occ_id,
                    "integer_pts": pts,
                    "image_sha256": row.get("image_sha256"),
                }
            )
        else:
            _require_opaque_id(cid, "candidate_id")
        if cid in seen_cids:
            raise PanelValidationError(f"duplicate candidate_id: {cid}", code="DUPLICATE_CANDIDATE_ID")
        seen_cids.add(cid)

        image_id = _require_non_empty_str(row.get("image_id"), "image_id")
        image_sha = _require_sha256(row.get("image_sha256"), "image_sha256")
        width = _require_strict_int(row.get("width"), "width", minimum=1)
        height = _require_strict_int(row.get("height"), "height", minimum=1)
        readable = row.get("readable", True)
        if not isinstance(readable, bool):
            raise PanelValidationError("readable must be strict bool", code="INVALID_FIELD_TYPE")
        if row.get("upscaled_fake") is True:
            raise PanelValidationError("upscaled_fake images are prohibited", code="UNVERIFIED_UPSCALED_IMAGE")

        bridge_entries.append(
            CandidateBridgeEntry(
                candidate_id=cid,
                frame_id=frame_id,
                source_id=source_id,
                source_revision_sha256=rev_sha,
                occurrence_id=occ_id,
                selected_stream_index=stream_idx,
                integer_pts=pts,
                timebase_num=tb_num,
                timebase_den=tb_den,
                thumbnail_provenance=thumb_prov,
                source_locator=source_locator,
                retrieval_rank=rank,
                retrieval_score=score,
            )
        )
        descriptors.append(
            PacketImageDescriptor(
                candidate_id=cid,
                image_id=image_id,
                image_sha256=image_sha,
                width=width,
                height=height,
                readable=readable,
            )
        )
        for val in (frame_id, source_id, occ_id, rev_sha, source_locator, Path(source_locator).name if source_locator else ""):
            if val and len(val) >= 2:
                forbidden_secrets.append(val)

    intent_specs: list[IntentSpec] = []
    seen_iids: set[str] = set()
    for row in intents:
        if not isinstance(row, Mapping):
            raise PanelValidationError("intent entry must be a mapping", code="INVALID_FIELD_TYPE")
        iid = _require_non_empty_str(row.get("intent_id"), "intent_id")
        if iid in seen_iids:
            raise PanelValidationError(f"duplicate intent_id: {iid}", code="DUPLICATE_INTENT_ID")
        seen_iids.add(iid)
        label = _require_non_empty_str(row.get("label"), "intent.label")
        criteria = _require_non_empty_str(row.get("criteria"), "intent.criteria", allow_newlines=True)
        status = _require_non_empty_str(row.get("status", "UNSEEN"), "intent.status")
        if "query_text" in row and row["query_text"]:
            forbidden_secrets.append(str(row["query_text"]))
        intent_specs.append(IntentSpec(intent_id=iid, label=label, criteria=criteria, status=status))

    sessions: list[SessionRunSpec] = []
    seen_rids: set[str] = set()
    for family in PROVIDER_FAMILIES:
        if run_ids_by_family is not None:
            rids = list(run_ids_by_family.get(family, ()))
        else:
            rids = [f"{family}_run_{i}" for i in range(1, SESSIONS_PER_FAMILY + 1)]
        if len(rids) != SESSIONS_PER_FAMILY:
            raise PanelValidationError(
                f"family '{family}' must declare exactly {SESSIONS_PER_FAMILY} runs",
                code="INVALID_SESSION_COUNT",
            )
        for idx, rid in enumerate(rids, 1):
            _require_non_empty_str(rid, "run_id")
            if rid in seen_rids:
                raise PanelValidationError(f"duplicate run_id: {rid}", code="DUPLICATE_RUN_ID")
            seen_rids.add(rid)
            sessions.append(SessionRunSpec(run_id=rid, provider_family=family, session_index=idx))

    sorted_cids = [d.candidate_id for d in descriptors]
    permutations: dict[str, tuple[str, ...]] = {}
    for session in sessions:
        seed_hex = digest_json(
            {
                "eval_id": eval_id,
                "run_id": session.run_id,
                "presentation_seed": presentation_seed,
            }
        )
        order = list(sorted_cids)
        random.Random(seed_hex).shuffle(order)
        permutations[session.run_id] = tuple(order)

    bridge_payload = [
        {
            "candidate_id": e.candidate_id,
            "frame_id": e.frame_id,
            "source_id": e.source_id,
            "source_revision_sha256": e.source_revision_sha256,
            "occurrence_id": e.occurrence_id,
            "selected_stream_index": e.selected_stream_index,
            "integer_pts": e.integer_pts,
            "timebase_num": e.timebase_num,
            "timebase_den": e.timebase_den,
            "thumbnail_provenance": e.thumbnail_provenance,
            "source_locator": e.source_locator,
            "retrieval_rank": e.retrieval_rank,
            "retrieval_score": e.retrieval_score,
        }
        for e in bridge_entries
    ]
    bridge_digest = digest_json({"eval_id": eval_id, "entries": bridge_payload})
    bridge = RestrictedCandidateBridge(
        eval_id=eval_id,
        synthetic_fixture_id=synthetic_fixture_id,
        entries=tuple(bridge_entries),
        bridge_digest=bridge_digest,
    )

    resp_schema = default_response_schema()
    digests = _packet_digest_payloads(
        eval_id=eval_id,
        synthetic_fixture_id=synthetic_fixture_id,
        rubric_version=rubric_version,
        presentation_seed=presentation_seed,
        instructions_text=instructions_text,
        candidates=tuple(descriptors),
        intents=tuple(intent_specs),
        sessions=tuple(sessions),
        presentation_permutations=permutations,
        response_schema=resp_schema,
        bridge_digest=bridge_digest,
    )
    _scan_no_leakage(
        {
            "manifest": digests["manifest_payload"],
            "intents": digests["intents_payload"],
            "instructions": instructions_text,
            "response_schema": resp_schema,
        },
        forbidden_values=forbidden_secrets,
    )

    packet = BlindEvalPacket(
        schema_version=SCHEMA_VERSION_PACKET,
        eval_id=eval_id,
        synthetic_fixture_id=synthetic_fixture_id,
        rubric_version=rubric_version,
        presentation_seed=presentation_seed,
        instructions_text=instructions_text,
        candidates=tuple(descriptors),
        intents=tuple(intent_specs),
        sessions=tuple(sessions),
        presentation_permutations=permutations,
        response_schema=resp_schema,
        intents_digest=digests["intents_digest"],
        rubric_digest=digests["rubric_digest"],
        instructions_digest=digests["instructions_digest"],
        schema_digest=digests["schema_digest"],
        manifest_digest=digests["manifest_digest"],
        packet_digest=digests["packet_digest"],
        bridge_digest=bridge_digest,
    )
    return validate_blind_eval_packet(packet, forbidden_values=forbidden_secrets), bridge


def validate_blind_eval_packet(
    packet: BlindEvalPacket,
    *,
    forbidden_values: Sequence[str] = (),
) -> BlindEvalPacket:
    """Fail-closed validation of blind packet digests, 5+5 sessions, permutations, and no-leakage."""
    if not isinstance(packet, BlindEvalPacket):
        raise PanelValidationError("expected BlindEvalPacket", code="INVALID_FIELD_TYPE")
    if packet.schema_version != SCHEMA_VERSION_PACKET:
        raise PanelValidationError("unexpected packet schema_version", code="SCHEMA_DRIFT")
    if packet.human_gold_accepted or packet.gold_accepted or not packet.synthetic_only:
        raise PanelValidationError("prohibited gold flag on blind packet", code="PROHIBITED_CLAIM")

    if not packet.synthetic_fixture_id.startswith("synthetic-fixture-"):
        raise PanelValidationError(
            "synthetic_fixture_id must start with 'synthetic-fixture-'",
            code="INVALID_FIXTURE_ID",
        )
    _require_opaque_id(packet.eval_id, "eval_id")
    _require_non_empty_str(packet.synthetic_fixture_id, "synthetic_fixture_id")
    _require_non_empty_str(packet.rubric_version, "rubric_version")
    _require_non_empty_str(packet.presentation_seed, "presentation_seed")
    _require_non_empty_str(packet.instructions_text, "instructions_text", allow_newlines=True)
    if not packet.intents:
        raise PanelValidationError("at least one intent is required", code="EMPTY_INTENTS")
    seen_iids: set[str] = set()
    for intent in packet.intents:
        iid = _require_non_empty_str(intent.intent_id, "intent_id")
        if iid in seen_iids:
            raise PanelValidationError(f"duplicate intent_id: {iid}", code="DUPLICATE_INTENT_ID")
        seen_iids.add(iid)
        _require_non_empty_str(intent.label, "intent.label")
        _require_non_empty_str(intent.criteria, "intent.criteria", allow_newlines=True)
        _require_non_empty_str(intent.status, "intent.status")
    _require_sha256(packet.bridge_digest, "bridge_digest")
    for cand in packet.candidates:
        _require_non_empty_str(cand.candidate_id, "candidate_id")
        _require_non_empty_str(cand.image_id, "image_id")
        _require_sha256(cand.image_sha256, "image_sha256")
        _require_strict_int(cand.width, "width", minimum=1)
        _require_strict_int(cand.height, "height", minimum=1)
        if not isinstance(cand.readable, bool):
            raise PanelValidationError("readable must be strict bool", code="INVALID_FIELD_TYPE")
    for sess in packet.sessions:
        _require_non_empty_str(sess.run_id, "run_id")

    fam_counts = Counter(s.provider_family for s in packet.sessions)
    if (
        len(packet.sessions) != EXPECTED_TOTAL_SESSIONS
        or len({s.run_id for s in packet.sessions}) != EXPECTED_TOTAL_SESSIONS
        or fam_counts.get("chatgpt", 0) != SESSIONS_PER_FAMILY
        or fam_counts.get("gemini", 0) != SESSIONS_PER_FAMILY
    ):
        raise PanelValidationError("packet must declare exactly 5 chatgpt + 5 gemini unique runs", code="INVALID_SESSION_COUNT")

    expected_cids = set(packet.candidate_ids)
    if len(expected_cids) != len(packet.candidates) or not expected_cids:
        raise PanelValidationError("candidate_ids must be non-empty and unique", code="DUPLICATE_CANDIDATE_ID")
    if set(packet.presentation_permutations.keys()) != {s.run_id for s in packet.sessions}:
        raise PanelValidationError("presentation_permutations keys must match declared runs", code="FREEZE_DIGEST_MISMATCH")
    for rid, order in packet.presentation_permutations.items():
        if len(order) != len(expected_cids) or set(order) != expected_cids:
            raise PanelValidationError(f"permutation for {rid} is not a strict bijection", code="INVALID_PERMUTATION")

    digests = _packet_digest_payloads(
        eval_id=packet.eval_id,
        synthetic_fixture_id=packet.synthetic_fixture_id,
        rubric_version=packet.rubric_version,
        presentation_seed=packet.presentation_seed,
        instructions_text=packet.instructions_text,
        candidates=packet.candidates,
        intents=packet.intents,
        sessions=packet.sessions,
        presentation_permutations=packet.presentation_permutations,
        response_schema=packet.response_schema,
        bridge_digest=packet.bridge_digest,
    )
    for field in (
        "intents_digest",
        "rubric_digest",
        "instructions_digest",
        "schema_digest",
        "manifest_digest",
        "packet_digest",
    ):
        if getattr(packet, field) != digests[field]:
            raise PanelValidationError(f"{field} mismatch", code="FREEZE_DIGEST_MISMATCH")

    _scan_no_leakage(
        {
            "manifest": digests["manifest_payload"],
            "intents": digests["intents_payload"],
            "instructions": packet.instructions_text,
            "response_schema": packet.response_schema,
        },
        forbidden_values=forbidden_values,
    )
    return packet


def serialize_blind_packet_to_dir(packet: BlindEvalPacket, out_dir: Path | str, *, root: Path | str) -> dict[str, str]:
    """Write blind packet files immutably inside root without bridge fields."""
    validate_blind_eval_packet(packet)
    digests = _packet_digest_payloads(
        eval_id=packet.eval_id,
        synthetic_fixture_id=packet.synthetic_fixture_id,
        rubric_version=packet.rubric_version,
        presentation_seed=packet.presentation_seed,
        instructions_text=packet.instructions_text,
        candidates=packet.candidates,
        intents=packet.intents,
        sessions=packet.sessions,
        presentation_permutations=packet.presentation_permutations,
        response_schema=packet.response_schema,
        bridge_digest=packet.bridge_digest,
    )
    base = Path(out_dir)
    written: dict[str, str] = {}
    files = {
        "manifest.json": canonical_bytes(digests["manifest_payload"]) + b"\n",
        "intents.json": canonical_bytes(digests["intents_payload"]) + b"\n",
        "instructions.md": packet.instructions_text.encode("utf-8"),
        "response.schema.json": canonical_bytes(packet.response_schema) + b"\n",
        "images/descriptors.json": canonical_bytes(digests["manifest_payload"]["candidates"]) + b"\n",
    }
    for rel, raw_bytes in files.items():
        written[rel] = write_immutable_bytes(base / rel, raw_bytes, root=root)
    return written


def serialize_bridge_to_file(bridge: RestrictedCandidateBridge, out_path: Path | str, *, root: Path | str) -> str:
    """Write separate access-controlled bridge immutably inside root."""
    payload = {
        "eval_id": bridge.eval_id,
        "synthetic_fixture_id": bridge.synthetic_fixture_id,
        "bridge_digest": bridge.bridge_digest,
        "entries": [
            {
                "candidate_id": e.candidate_id,
                "frame_id": e.frame_id,
                "source_id": e.source_id,
                "source_revision_sha256": e.source_revision_sha256,
                "occurrence_id": e.occurrence_id,
                "selected_stream_index": e.selected_stream_index,
                "integer_pts": e.integer_pts,
                "timebase_num": e.timebase_num,
                "timebase_den": e.timebase_den,
                "thumbnail_provenance": e.thumbnail_provenance,
                "source_locator": e.source_locator,
                "retrieval_rank": e.retrieval_rank,
                "retrieval_score": e.retrieval_score,
            }
            for e in bridge.entries
        ],
    }
    return write_immutable_bytes(out_path, canonical_bytes(payload) + b"\n", root=root)


def compute_record_response_hash(record: Mapping[str, Any]) -> str:
    """Compute canonical SHA-256 over the 11 content fields of a panel response."""
    if not isinstance(record, Mapping):
        raise PanelValidationError("record must be a mapping", code="INVALID_FIELD_TYPE")
    missing = REQUIRED_CONTENT_FIELDS - set(record.keys())
    if missing:
        raise PanelValidationError(
            f"missing content fields for response_hash: {sorted(missing)}",
            code="SCHEMA_DRIFT",
        )
    content = {field: record[field] for field in REQUIRED_CONTENT_FIELDS}
    return digest_json(content)


@dataclass(frozen=True)
class PanelResponseRecord:
    eval_id: str
    run_id: str
    provider_family: str
    model_id_if_observed: str | None
    candidate_id: str
    intent_id: str
    grade: str
    basis: str
    rationale: str
    uncertainty: str | float
    image_observed: bool
    response_hash: str
    raw_bytes_sha256: str | None = None
    is_missing_placeholder: bool = False


@dataclass(frozen=True)
class ValidatedPanelImport:
    eval_id: str
    packet_digest: str
    panel_status: str
    records: tuple[PanelResponseRecord, ...]
    missing_cells: tuple[tuple[str, str, str], ...]
    model_ids_by_family: dict[str, tuple[str, ...]]
    model_drift_detected: bool
    model_drift_families: tuple[str, ...]
    raw_bytes_sha256s: tuple[str, ...]


def _extract_raw_records(
    raw_inputs: Sequence[bytes | str | Path | os.PathLike[str] | Mapping[str, Any]],
    *,
    root: Path | str | None,
) -> tuple[list[tuple[Mapping[str, Any], str | None]], tuple[str, ...], list[tuple[Path, str]]]:
    extracted: list[tuple[Mapping[str, Any], str | None]] = []
    raw_shas: list[str] = []
    watched_paths: list[tuple[Path, str]] = []

    def _parse_text_payload(raw_bytes: bytes, sha: str) -> list[Mapping[str, Any]]:
        try:
            parsed = strict_json_loads(raw_bytes, label="panel_response")
        except PanelValidationError as exc:
            if exc.code != "INVALID_JSON":
                raise
            text = raw_bytes.decode("utf-8", errors="strict")
            lines = [ln for ln in text.splitlines() if ln.strip()]
            if len(lines) <= 1:
                raise
            items: list[Mapping[str, Any]] = []
            for ln in lines:
                row = strict_json_loads(ln, label="panel_response_jsonl")
                if not isinstance(row, Mapping):
                    raise PanelValidationError("JSONL line must be a JSON object", code="INVALID_FIELD_TYPE")
                items.append(row)
            return items
        if isinstance(parsed, Mapping):
            return [parsed]
        if isinstance(parsed, list):
            if not all(isinstance(x, Mapping) for x in parsed):
                raise PanelValidationError("response array elements must be JSON objects", code="INVALID_FIELD_TYPE")
            return parsed
        raise PanelValidationError("response payload must be JSON object or array", code="INVALID_FIELD_TYPE")

    for item in raw_inputs:
        if isinstance(item, (Path, os.PathLike)):
            p = Path(item)
            raw_bytes, sha = read_immutable_bytes(p, root=root)
            raw_shas.append(sha)
            watched_paths.append((p, sha))
            for row in _parse_text_payload(raw_bytes, sha):
                extracted.append((row, sha))
        elif isinstance(item, bytes):
            sha = digest_bytes(item)
            raw_shas.append(sha)
            for row in _parse_text_payload(item, sha):
                extracted.append((row, sha))
        elif isinstance(item, str):
            try:
                raw_bytes = item.encode("utf-8", errors="strict")
            except UnicodeEncodeError as exc:
                raise PanelValidationError("response string is not valid UTF-8", code="INVALID_UTF8") from exc
            sha = digest_bytes(raw_bytes)
            raw_shas.append(sha)
            for row in _parse_text_payload(raw_bytes, sha):
                extracted.append((row, sha))
        elif isinstance(item, Mapping):
            _scan_no_leakage(item)
            extracted.append((item, None))
        else:
            raise PanelValidationError("unsupported response input item type", code="INVALID_FIELD_TYPE")
    return extracted, tuple(raw_shas), watched_paths


def import_panel_responses(
    packet: BlindEvalPacket,
    raw_inputs: Sequence[bytes | str | Path | os.PathLike[str] | Mapping[str, Any]],
    *,
    allow_partial_coverage: bool = False,
    root: Path | str | None = None,
    forbidden_leakage_values: Sequence[str] = (),
) -> ValidatedPanelImport:
    """Strictly validate and import 5+5 simulated AI panel responses (fail closed)."""
    validate_blind_eval_packet(packet)
    if not isinstance(allow_partial_coverage, bool):
        raise PanelValidationError("allow_partial_coverage must be bool", code="INVALID_FIELD_TYPE")

    extracted, raw_shas, watched_paths = _extract_raw_records(raw_inputs, root=root)
    session_map = packet.session_map
    cand_readable = {c.candidate_id: c.readable for c in packet.candidates}
    candidate_set = set(cand_readable.keys())
    intent_set = set(packet.intent_ids)

    seen_cells: set[tuple[str, str, str]] = set()
    records: list[PanelResponseRecord] = []
    models_by_family: dict[str, set[str]] = {fam: set() for fam in PROVIDER_FAMILIES}

    for rec, raw_sha in extracted:
        keys = set(rec.keys())
        if keys != REQUIRED_RESPONSE_FIELDS:
            missing_f = sorted(REQUIRED_RESPONSE_FIELDS - keys)
            extra_f = sorted(keys - REQUIRED_RESPONSE_FIELDS)
            raise PanelValidationError(
                f"schema drift in response record (missing={missing_f}, extra={extra_f})",
                code="SCHEMA_DRIFT",
                details={"missing": missing_f, "extra": extra_f},
            )
        for field_name, val in rec.items():
            if isinstance(val, (dict, list, tuple, set)):
                raise PanelValidationError(
                    f"nested payload rejected in scalar field '{field_name}'",
                    code="NESTED_PAYLOAD_INJECTION",
                )

        eval_id = _require_non_empty_str(rec["eval_id"], "eval_id")
        if eval_id != packet.eval_id:
            raise PanelValidationError("eval_id mismatch against frozen packet", code="EVAL_ID_MISMATCH")

        run_id = _require_non_empty_str(rec["run_id"], "run_id")
        if run_id not in session_map:
            raise PanelValidationError(f"undeclared run_id '{run_id}'", code="UNDECLARED_RUN_ID")

        family = _require_non_empty_str(rec["provider_family"], "provider_family")
        if family not in PROVIDER_FAMILIES:
            raise PanelValidationError(f"invalid provider_family '{family}'", code="INVALID_PROVIDER_FAMILY")
        if family != session_map[run_id].provider_family:
            raise PanelValidationError(
                f"provider_family mismatch for run_id '{run_id}'",
                code="PROVIDER_FAMILY_MISMATCH",
            )

        model_id = rec["model_id_if_observed"]
        if model_id is not None:
            model_id = _require_non_empty_str(model_id, "model_id_if_observed")
            if model_id != "NOT_OBSERVED":
                models_by_family[family].add(model_id)

        candidate_id = _require_non_empty_str(rec["candidate_id"], "candidate_id")
        if candidate_id not in candidate_set:
            raise PanelValidationError(f"undeclared candidate_id '{candidate_id}'", code="UNDECLARED_CANDIDATE_ID")

        intent_id = _require_non_empty_str(rec["intent_id"], "intent_id")
        if intent_id not in intent_set:
            raise PanelValidationError(f"undeclared intent_id '{intent_id}'", code="UNDECLARED_INTENT_ID")

        grade = _require_non_empty_str(rec["grade"], "grade")
        if grade not in VALID_GRADES:
            raise PanelValidationError(f"invalid grade '{grade}'", code="INVALID_GRADE")

        basis = _require_non_empty_str(rec["basis"], "basis")
        if basis not in VALID_BASES:
            raise PanelValidationError(f"invalid basis '{basis}'", code="INVALID_BASIS")

        image_observed = rec["image_observed"]
        if not isinstance(image_observed, bool):
            raise PanelValidationError("image_observed must be strict bool", code="INVALID_FIELD_TYPE")

        if not cand_readable[candidate_id] and (image_observed or grade not in NON_ASSESSED_GRADES):
            raise PanelValidationError(
                f"unreadable packet candidate '{candidate_id}' cannot be observed or graded '{grade}'",
                code="UNREADABLE_IMAGE_GRADED",
            )
        if not image_observed and grade in RELEVANCE_GRADES:
            raise PanelValidationError(
                f"grade '{grade}' forbidden when image_observed=False",
                code="UNOBSERVED_IMAGE_GRADED",
            )
        if image_observed and grade == "NOT_ASSESSED":
            raise PanelValidationError(
                "grade 'NOT_ASSESSED' forbidden when image_observed=True",
                code="IMAGE_OBSERVED_NOT_ASSESSED",
            )
        if grade in NON_ASSESSED_GRADES and basis != "NOT_OBSERVED":
            raise PanelValidationError(
                f"grade '{grade}' requires basis='NOT_OBSERVED'",
                code="INVALID_BASIS_FOR_GRADE",
            )
        if grade in RELEVANCE_GRADES and (not image_observed or basis not in ASSESSED_BASES):
            raise PanelValidationError(
                f"grade '{grade}' requires image_observed=True and visual/editorial basis",
                code="INVALID_BASIS_FOR_GRADE",
            )
        if grade == "UNCERTAIN":
            if image_observed and basis not in ASSESSED_BASES:
                raise PanelValidationError("UNCERTAIN with image_observed=True requires assessed basis", code="INVALID_BASIS_FOR_GRADE")
            if not image_observed and basis != "NOT_OBSERVED":
                raise PanelValidationError("UNCERTAIN with image_observed=False requires basis='NOT_OBSERVED'", code="INVALID_BASIS_FOR_GRADE")

        rationale = rec["rationale"]
        if not isinstance(rationale, str):
            raise PanelValidationError("rationale must be str", code="INVALID_FIELD_TYPE")
        _check_control_chars(rationale, "rationale", allow_newlines=True)
        if grade in ASSESSED_GRADES and not rationale.strip():
            raise PanelValidationError("rationale must be non-empty for assessed grades", code="EMPTY_RATIONALE")

        uncertainty = rec["uncertainty"]
        if isinstance(uncertainty, bool):
            raise PanelValidationError("uncertainty cannot be bool", code="INVALID_FIELD_TYPE")
        if isinstance(uncertainty, str):
            _check_control_chars(uncertainty, "uncertainty", allow_newlines=True)
            if grade == "UNCERTAIN" and not uncertainty.strip():
                raise PanelValidationError("uncertainty must be non-empty when grade='UNCERTAIN'", code="EMPTY_UNCERTAINTY")
        elif isinstance(uncertainty, (int, float)):
            if not math.isfinite(uncertainty) or uncertainty < 0.0 or uncertainty > 1.0:
                raise PanelValidationError("numeric uncertainty must be finite in [0.0, 1.0]", code="INVALID_VALUE_RANGE")
            uncertainty = float(uncertainty)
            if grade == "UNCERTAIN":
                raise PanelValidationError("UNCERTAIN requires explicit string uncertainty explanation", code="EMPTY_UNCERTAINTY")
        else:
            raise PanelValidationError("uncertainty must be str or finite float in [0.0, 1.0]", code="INVALID_FIELD_TYPE")

        _scan_no_leakage(
            {
                "model_id_if_observed": model_id or "",
                "rationale": rationale,
                "uncertainty": uncertainty,
            },
            forbidden_values=forbidden_leakage_values,
        )

        resp_hash = _require_sha256(rec["response_hash"], "response_hash")
        expected_hash = compute_record_response_hash(rec)
        if resp_hash != expected_hash:
            raise PanelValidationError(
                f"response_hash mismatch for ({run_id}, {candidate_id}, {intent_id})",
                code="RESPONSE_HASH_MISMATCH",
            )

        cell_key = (run_id, candidate_id, intent_id)
        if cell_key in seen_cells:
            raise PanelValidationError(f"duplicate cell {cell_key}", code="DUPLICATE_RESPONSE_CELL")
        seen_cells.add(cell_key)

        records.append(
            PanelResponseRecord(
                eval_id=eval_id,
                run_id=run_id,
                provider_family=family,
                model_id_if_observed=model_id,
                candidate_id=candidate_id,
                intent_id=intent_id,
                grade=grade,
                basis=basis,
                rationale=rationale,
                uncertainty=uncertainty,
                image_observed=image_observed,
                response_hash=resp_hash,
                raw_bytes_sha256=raw_sha,
                is_missing_placeholder=False,
            )
        )

    expected_grid = [
        (s.run_id, cid, iid)
        for s in packet.sessions
        for cid in sorted(packet.candidate_ids)
        for iid in sorted(packet.intent_ids)
    ]
    missing_cells = tuple(key for key in expected_grid if key not in seen_cells)
    if missing_cells and not allow_partial_coverage:
        raise PanelValidationError(
            f"incomplete panel coverage: {len(missing_cells)} missing cells",
            code="INCOMPLETE_PANEL_COVERAGE",
            details={"missing_count": len(missing_cells)},
        )

    if missing_cells:
        for run_id, cid, iid in missing_cells:
            fam = session_map[run_id].provider_family
            placeholder = {
                "eval_id": packet.eval_id,
                "run_id": run_id,
                "provider_family": fam,
                "model_id_if_observed": None,
                "candidate_id": cid,
                "intent_id": iid,
                "grade": "UNJUDGED",
                "basis": "NOT_OBSERVED",
                "rationale": "",
                "uncertainty": "MISSING_CELL_PARTIAL_COVERAGE",
                "image_observed": False,
            }
            records.append(
                PanelResponseRecord(
                    **placeholder,
                    response_hash=compute_record_response_hash(placeholder),
                    raw_bytes_sha256=None,
                    is_missing_placeholder=True,
                )
            )
        panel_status = "PARTIAL_COVERAGE"
    else:
        panel_status = "COMPLETE"

    for p, expected_sha in watched_paths:
        _, post_sha = read_immutable_bytes(p, root=root)
        if post_sha != expected_sha:
            raise PanelValidationError(f"raw file mutated during import: {p}", code="RAW_FILE_MUTATED")

    drift_families = tuple(sorted(fam for fam, mods in models_by_family.items() if len(mods) > 1))
    return ValidatedPanelImport(
        eval_id=packet.eval_id,
        packet_digest=packet.packet_digest,
        panel_status=panel_status,
        records=tuple(records),
        missing_cells=missing_cells,
        model_ids_by_family={fam: tuple(sorted(mods)) for fam, mods in models_by_family.items()},
        model_drift_detected=bool(drift_families),
        model_drift_families=drift_families,
        raw_bytes_sha256s=raw_shas,
    )


@dataclass(frozen=True)
class FamilyCellSummary:
    provider_family: str
    expected_count: int
    grade_counts: dict[str, int]
    assessed_count: int
    not_assessed_count: int
    unjudged_count: int
    missing_count: int
    coverage_rate: float
    modal_grades: tuple[str, ...]
    modal_grade: str | None
    is_modal_tie: bool
    modal_count: int
    modal_share: float | None
    modal_share_expected: float
    entropy_bits: float | None
    normalized_entropy: float | None
    pairwise_agreement: float | None


@dataclass(frozen=True)
class CellDiagnostic:
    candidate_id: str
    intent_id: str
    status: str
    family_summaries: dict[str, FamilyCellSummary]
    combined_grade_counts: dict[str, int]
    combined_assessed_count: int
    combined_not_assessed_count: int
    combined_unjudged_count: int
    combined_missing_count: int
    tvd: float | None
    jsd_bits: float | None
    ordinal_gap: int | None
    disagreement_severity: str
    provisional_only: bool
    human_gold_accepted: bool


@dataclass(frozen=True)
class AuditSampleSummary:
    audit_seed: int | str
    audit_rate: float
    min_audit_sample: int
    eligible_count: int
    sampled_count: int
    audit_sample_keys: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class HumanReviewQueueItem:
    candidate_id: str
    intent_id: str
    tier: int
    tier_label: str
    queue_reasons: tuple[str, ...]
    cell_status: str
    disagreement_severity: str
    severity_score: float
    human_review_state: str = "HUMAN_PENDING"


@dataclass(frozen=True)
class PanelDiagnosticReport:
    schema_version: str
    eval_id: str
    packet_digest: str
    panel_status: str
    closeout_state: str
    model_ids_by_family: dict[str, tuple[str, ...]]
    model_drift_detected: bool
    model_drift_families: tuple[str, ...]
    cells: tuple[CellDiagnostic, ...]
    audit_summary: AuditSampleSummary
    human_review_queue: tuple[HumanReviewQueueItem, ...]
    synthetic_only: bool = True
    human_gold_accepted: bool = False
    gold_accepted: bool = False
    provisional_only: bool = True
    independent_experts_claimed: bool = False
    dependent_repeated_sessions_notice: bool = True


def _entropy_and_agreement(counts: Mapping[str, int], assessed_count: int) -> tuple[float | None, float | None, float | None]:
    if assessed_count == 0:
        return None, None, None
    entropy = 0.0
    for grade in ASSESSED_GRADES:
        c = counts[grade]
        if c > 0:
            p = c / assessed_count
            entropy -= p * math.log2(p)
    if abs(entropy) < 1e-12:
        entropy = 0.0
    norm_entropy = entropy / 2.0
    if assessed_count < 2:
        agreement = None
    else:
        agreement = sum(counts[g] * (counts[g] - 1) for g in ASSESSED_GRADES) / (assessed_count * (assessed_count - 1))
    return entropy, norm_entropy, agreement


def _tvd_and_jsd(counts_a: Mapping[str, int], n_a: int, counts_b: Mapping[str, int], n_b: int) -> tuple[float | None, float | None]:
    if n_a == 0 or n_b == 0:
        return None, None
    tvd = 0.0
    jsd = 0.0
    for g in ASSESSED_GRADES:
        pa = counts_a[g] / n_a
        pb = counts_b[g] / n_b
        tvd += abs(pa - pb)
        m = 0.5 * (pa + pb)
        if pa > 0.0:
            jsd += 0.5 * pa * math.log2(pa / m)
        if pb > 0.0:
            jsd += 0.5 * pb * math.log2(pb / m)
    tvd *= 0.5
    if abs(jsd) < 1e-12:
        jsd = 0.0
    return tvd, jsd


def _summarize_family(family: str, rows: Sequence[PanelResponseRecord]) -> FamilyCellSummary:
    counts = {g: 0 for g in VALID_GRADES}
    missing_count = 0
    for r in rows:
        counts[r.grade] += 1
        if r.is_missing_placeholder:
            missing_count += 1
    assessed = sum(counts[g] for g in ASSESSED_GRADES)
    not_assessed = counts["NOT_ASSESSED"]
    unjudged = counts["UNJUDGED"]
    if assessed == 0:
        modal_grades: tuple[str, ...] = ()
        modal_grade = None
        is_tie = False
        modal_count = 0
        modal_share = None
    else:
        max_c = max(counts[g] for g in ASSESSED_GRADES)
        modal_grades = tuple(sorted(g for g in ASSESSED_GRADES if counts[g] == max_c))
        is_tie = len(modal_grades) > 1
        modal_grade = None if is_tie else modal_grades[0]
        modal_count = max_c
        modal_share = modal_count / assessed
    entropy, norm_entropy, agreement = _entropy_and_agreement(counts, assessed)
    return FamilyCellSummary(
        provider_family=family,
        expected_count=SESSIONS_PER_FAMILY,
        grade_counts=counts,
        assessed_count=assessed,
        not_assessed_count=not_assessed,
        unjudged_count=unjudged,
        missing_count=missing_count,
        coverage_rate=assessed / SESSIONS_PER_FAMILY,
        modal_grades=modal_grades,
        modal_grade=modal_grade,
        is_modal_tie=is_tie,
        modal_count=modal_count,
        modal_share=modal_share,
        modal_share_expected=modal_count / SESSIONS_PER_FAMILY,
        entropy_bits=entropy,
        normalized_entropy=norm_entropy,
        pairwise_agreement=agreement,
    )


def evaluate_panel_diagnostics(
    panel_import: ValidatedPanelImport,
    packet: BlindEvalPacket,
    *,
    consensus_min_per_family: int = 4,
    instability_entropy_threshold: float = 0.85,
    audit_rate: float = 0.2,
    min_audit_sample: int = 1,
    audit_seed: int | str = 0,
    high_editorial_impact_candidates: Iterable[str] = (),
    high_editorial_impact_cells: Iterable[tuple[str, str]] = (),
) -> PanelDiagnosticReport:
    """Compute family-aware diagnostics, provisional consensus, seeded audit, and 5-tier queue."""
    validate_blind_eval_packet(packet)
    if panel_import.eval_id != packet.eval_id or panel_import.packet_digest != packet.packet_digest:
        raise PanelValidationError("panel_import does not match packet", code="FREEZE_DIGEST_MISMATCH")
    consensus_min = _require_strict_int(consensus_min_per_family, "consensus_min_per_family", minimum=1)
    if consensus_min > SESSIONS_PER_FAMILY:
        raise PanelValidationError("consensus_min_per_family cannot exceed 5", code="INVALID_VALUE_RANGE")
    if isinstance(audit_rate, bool) or not isinstance(audit_rate, (int, float)) or not math.isfinite(audit_rate):
        raise PanelValidationError("audit_rate must be finite float", code="INVALID_FIELD_TYPE")
    if audit_rate < 0.0 or audit_rate > 1.0:
        raise PanelValidationError("audit_rate must be in [0.0, 1.0]", code="INVALID_VALUE_RANGE")
    min_audit = _require_strict_int(min_audit_sample, "min_audit_sample", minimum=0)
    if isinstance(instability_entropy_threshold, bool) or not isinstance(instability_entropy_threshold, (int, float)) or not math.isfinite(instability_entropy_threshold):
        raise PanelValidationError("instability_entropy_threshold must be finite float", code="INVALID_FIELD_TYPE")

    by_cell_family: dict[tuple[str, str, str], list[PanelResponseRecord]] = {}
    for rec in panel_import.records:
        by_cell_family.setdefault((rec.candidate_id, rec.intent_id, rec.provider_family), []).append(rec)

    impact_cands = set(high_editorial_impact_candidates)
    impact_cells = set(high_editorial_impact_cells)

    cells: list[CellDiagnostic] = []
    for cid in sorted(packet.candidate_ids):
        for iid in sorted(packet.intent_ids):
            fam_summaries = {
                fam: _summarize_family(fam, by_cell_family.get((cid, iid, fam), ()))
                for fam in PROVIDER_FAMILIES
            }
            cg, gm = fam_summaries["chatgpt"], fam_summaries["gemini"]
            combined_counts = {
                g: cg.grade_counts[g] + gm.grade_counts[g] for g in VALID_GRADES
            }
            comb_assessed = cg.assessed_count + gm.assessed_count
            comb_not_assessed = cg.not_assessed_count + gm.not_assessed_count
            comb_unjudged = cg.unjudged_count + gm.unjudged_count
            comb_missing = cg.missing_count + gm.missing_count
            non_assessed_total = comb_not_assessed + comb_unjudged + comb_missing

            tvd, jsd = _tvd_and_jsd(cg.grade_counts, cg.assessed_count, gm.grade_counts, gm.assessed_count)
            if cg.assessed_count == 0 or gm.assessed_count == 0:
                ordinal_gap = None
                severity = "INCOMPLETE_COVERAGE"
            elif cg.modal_grade in ORDINAL_RELEVANCE and gm.modal_grade in ORDINAL_RELEVANCE:
                ordinal_gap = abs(ORDINAL_RELEVANCE[cg.modal_grade] - ORDINAL_RELEVANCE[gm.modal_grade])
                if ordinal_gap == 2:
                    severity = "OPPOSED_EXTREME"
                elif ordinal_gap == 1:
                    severity = "ADJACENT_RELEVANCE_GAP"
                else:
                    severity = "NONE"
            else:
                ordinal_gap = None
                severity = "UNCERTAIN_OR_TIED"

            within_unstable = (
                cg.is_modal_tie
                or gm.is_modal_tie
                or (cg.assessed_count > 0 and cg.modal_count * SESSIONS_PER_FAMILY < consensus_min * cg.assessed_count)
                or (gm.assessed_count > 0 and gm.modal_count * SESSIONS_PER_FAMILY < consensus_min * gm.assessed_count)
                or (cg.entropy_bits is not None and cg.entropy_bits > instability_entropy_threshold)
                or (gm.entropy_bits is not None and gm.entropy_bits > instability_entropy_threshold)
                or cg.modal_grade == "UNCERTAIN"
                or gm.modal_grade == "UNCERTAIN"
            )

            if comb_assessed == 0:
                status = "NOT_ASSESSED" if comb_not_assessed >= comb_unjudged else "UNJUDGED"
            elif severity in ("OPPOSED_EXTREME", "ADJACENT_RELEVANCE_GAP") or within_unstable:
                status = "NEEDS_ADJUDICATION"
            elif non_assessed_total > 0 or panel_import.model_drift_detected or combined_counts["UNCERTAIN"] > 0:
                status = "REVIEW_REQUIRED"
            elif (
                non_assessed_total == 0
                and cg.modal_grade in RELEVANCE_GRADES
                and cg.modal_grade == gm.modal_grade
                and cg.modal_count >= consensus_min
                and gm.modal_count >= consensus_min
            ):
                status = "AI_CONSENSUS_PROVISIONAL"
            else:
                status = "REVIEW_REQUIRED"

            cells.append(
                CellDiagnostic(
                    candidate_id=cid,
                    intent_id=iid,
                    status=status,
                    family_summaries=fam_summaries,
                    combined_grade_counts=combined_counts,
                    combined_assessed_count=comb_assessed,
                    combined_not_assessed_count=comb_not_assessed,
                    combined_unjudged_count=comb_unjudged,
                    combined_missing_count=comb_missing,
                    tvd=tvd,
                    jsd_bits=jsd,
                    ordinal_gap=ordinal_gap,
                    disagreement_severity=severity,
                    provisional_only=True,
                    human_gold_accepted=False,
                )
            )

    eligible_audit = sorted(
        (c.candidate_id, c.intent_id)
        for c in cells
        if c.status == "AI_CONSENSUS_PROVISIONAL"
    )
    if eligible_audit and audit_rate > 0.0:
        sample_k = min(len(eligible_audit), max(min_audit, math.ceil(len(eligible_audit) * float(audit_rate))))
        audit_keys = tuple(sorted(random.Random(audit_seed).sample(eligible_audit, sample_k)))
    else:
        audit_keys = ()
    audit_set = set(audit_keys)

    audit_summary = AuditSampleSummary(
        audit_seed=audit_seed,
        audit_rate=float(audit_rate),
        min_audit_sample=min_audit,
        eligible_count=len(eligible_audit),
        sampled_count=len(audit_keys),
        audit_sample_keys=audit_keys,
    )

    queue: list[HumanReviewQueueItem] = []
    for cell in cells:
        key = (cell.candidate_id, cell.intent_id)
        tiers_and_reasons: list[tuple[int, str]] = []
        if cell.disagreement_severity == "OPPOSED_EXTREME":
            tiers_and_reasons.append((1, "OPPOSED_FAMILY_CONSENSUS"))
        if cell.status == "NEEDS_ADJUDICATION" and cell.disagreement_severity != "OPPOSED_EXTREME":
            tiers_and_reasons.append((2, "WITHIN_FAMILY_INSTABILITY_OR_ADJACENT_SPLIT"))
        if (
            cell.status in ("NOT_ASSESSED", "UNJUDGED", "REVIEW_REQUIRED")
            or (cell.combined_not_assessed_count + cell.combined_unjudged_count + cell.combined_missing_count) > 0
            or cell.combined_grade_counts["UNCERTAIN"] > 0
            or panel_import.model_drift_detected
        ):
            tiers_and_reasons.append((3, "INSUFFICIENT_VISUAL_OR_SEMANTIC_UNCERTAINTY"))
        if cell.candidate_id in impact_cands or key in impact_cells:
            tiers_and_reasons.append((4, "HIGH_EDITORIAL_IMPACT"))
        if key in audit_set:
            tiers_and_reasons.append((5, "RANDOM_CONSENSUS_AUDIT"))

        if not tiers_and_reasons:
            continue
        best_tier = min(t for t, _ in tiers_and_reasons)
        reasons = tuple(r for _, r in sorted(tiers_and_reasons, key=lambda pair: (pair[0], pair[1])))
        cg, gm = cell.family_summaries["chatgpt"], cell.family_summaries["gemini"]
        max_ent = max(cg.entropy_bits or 0.0, gm.entropy_bits or 0.0)
        severity_score = round((cell.tvd or 0.0) + max_ent + (cell.ordinal_gap or 0), 6)
        queue.append(
            HumanReviewQueueItem(
                candidate_id=cell.candidate_id,
                intent_id=cell.intent_id,
                tier=best_tier,
                tier_label=TIER_LABELS[best_tier],
                queue_reasons=reasons,
                cell_status=cell.status,
                disagreement_severity=cell.disagreement_severity,
                severity_score=severity_score,
                human_review_state="HUMAN_PENDING",
            )
        )

    queue.sort(key=lambda item: (item.tier, -item.severity_score, item.candidate_id, item.intent_id))
    has_missingness = panel_import.panel_status == "PARTIAL_COVERAGE" or any(
        (c.combined_not_assessed_count + c.combined_unjudged_count + c.combined_missing_count) > 0
        for c in cells
    )
    closeout_state = "CLOSED_PARTIAL_DIAGNOSTIC" if has_missingness else "CLOSED_DIAGNOSTIC"

    return PanelDiagnosticReport(
        schema_version=SCHEMA_VERSION_REPORT,
        eval_id=packet.eval_id,
        packet_digest=packet.packet_digest,
        panel_status=panel_import.panel_status,
        closeout_state=closeout_state,
        model_ids_by_family=panel_import.model_ids_by_family,
        model_drift_detected=panel_import.model_drift_detected,
        model_drift_families=panel_import.model_drift_families,
        cells=tuple(cells),
        audit_summary=audit_summary,
        human_review_queue=tuple(queue),
    )


def build_human_review_blind_queue(
    report: PanelDiagnosticReport,
    packet: BlindEvalPacket,
) -> tuple[dict[str, Any], ...]:
    """Project human review queue without leaking AI votes, grades, rationales, or ranks."""
    validate_blind_eval_packet(packet)
    if report.eval_id != packet.eval_id or report.packet_digest != packet.packet_digest:
        raise PanelValidationError("report does not match frozen packet", code="FREEZE_DIGEST_MISMATCH")
    cand_map = {c.candidate_id: c for c in packet.candidates}
    intent_map = {i.intent_id: i for i in packet.intents}
    projected: list[dict[str, Any]] = []
    for item in report.human_review_queue:
        cand = cand_map[item.candidate_id]
        intent = intent_map[item.intent_id]
        projected.append(
            {
                "candidate_id": item.candidate_id,
                "intent_id": item.intent_id,
                "intent_label": intent.label,
                "intent_criteria": intent.criteria,
                "image_id": cand.image_id,
                "image_sha256": cand.image_sha256,
                "width": cand.width,
                "height": cand.height,
                "readable": cand.readable,
                "tier": item.tier,
                "tier_label": item.tier_label,
                "queue_reasons": list(item.queue_reasons),
                "human_review_state": item.human_review_state,
            }
        )
    return tuple(projected)


def report_to_dict(report: PanelDiagnosticReport) -> dict[str, Any]:
    """Convert diagnostic report to canonical JSON-safe dictionary with prohibited-claim check."""
    payload = {
        "schema_version": report.schema_version,
        "eval_id": report.eval_id,
        "packet_digest": report.packet_digest,
        "panel_status": report.panel_status,
        "closeout_state": report.closeout_state,
        "synthetic_only": report.synthetic_only,
        "human_gold_accepted": report.human_gold_accepted,
        "gold_accepted": report.gold_accepted,
        "provisional_only": report.provisional_only,
        "independent_experts_claimed": report.independent_experts_claimed,
        "dependent_repeated_sessions_notice": report.dependent_repeated_sessions_notice,
        "model_ids_by_family": {k: list(v) for k, v in report.model_ids_by_family.items()},
        "model_drift_detected": report.model_drift_detected,
        "model_drift_families": list(report.model_drift_families),
        "audit_summary": {
            "audit_seed": report.audit_summary.audit_seed,
            "audit_rate": report.audit_summary.audit_rate,
            "min_audit_sample": report.audit_summary.min_audit_sample,
            "eligible_count": report.audit_summary.eligible_count,
            "sampled_count": report.audit_summary.sampled_count,
            "audit_sample_keys": [list(k) for k in report.audit_summary.audit_sample_keys],
        },
        "human_review_queue": [
            {
                "candidate_id": item.candidate_id,
                "intent_id": item.intent_id,
                "tier": item.tier,
                "tier_label": item.tier_label,
                "queue_reasons": list(item.queue_reasons),
                "cell_status": item.cell_status,
                "disagreement_severity": item.disagreement_severity,
                "severity_score": item.severity_score,
                "human_review_state": item.human_review_state,
            }
            for item in report.human_review_queue
        ],
        "cells": [
            {
                "candidate_id": c.candidate_id,
                "intent_id": c.intent_id,
                "status": c.status,
                "combined_grade_counts": dict(c.combined_grade_counts),
                "combined_assessed_count": c.combined_assessed_count,
                "combined_not_assessed_count": c.combined_not_assessed_count,
                "combined_unjudged_count": c.combined_unjudged_count,
                "combined_missing_count": c.combined_missing_count,
                "tvd": c.tvd,
                "jsd_bits": c.jsd_bits,
                "ordinal_gap": c.ordinal_gap,
                "disagreement_severity": c.disagreement_severity,
                "provisional_only": c.provisional_only,
                "human_gold_accepted": c.human_gold_accepted,
                "family_summaries": {
                    fam: {
                        "expected_count": fs.expected_count,
                        "grade_counts": dict(fs.grade_counts),
                        "assessed_count": fs.assessed_count,
                        "not_assessed_count": fs.not_assessed_count,
                        "unjudged_count": fs.unjudged_count,
                        "missing_count": fs.missing_count,
                        "coverage_rate": fs.coverage_rate,
                        "modal_grades": list(fs.modal_grades),
                        "modal_grade": fs.modal_grade,
                        "is_modal_tie": fs.is_modal_tie,
                        "modal_count": fs.modal_count,
                        "modal_share": fs.modal_share,
                        "modal_share_expected": fs.modal_share_expected,
                        "entropy_bits": fs.entropy_bits,
                        "normalized_entropy": fs.normalized_entropy,
                        "pairwise_agreement": fs.pairwise_agreement,
                    }
                    for fam, fs in c.family_summaries.items()
                },
            }
            for c in report.cells
        ],
    }
    serialized = canonical_bytes(payload).decode("utf-8")
    serialized_lower = serialized.lower()
    for token in PROHIBITED_CLAIM_TOKENS:
        if token in serialized:
            raise PanelValidationError(f"prohibited claim token '{token}' in report", code="PROHIBITED_CLAIM")
    for token_ci in _CASE_INSENSITIVE_PROHIBITED_TOKENS:
        if token_ci in serialized_lower:
            raise PanelValidationError(f"prohibited claim token '{token_ci}' in report", code="PROHIBITED_CLAIM")
    return payload
