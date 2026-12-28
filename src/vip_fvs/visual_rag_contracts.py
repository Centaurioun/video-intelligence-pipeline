"""Typed candidate identity, native-PTS frame binding, disclosure, and budget contracts for WP-NT-3."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
from typing import Any, Callable

_SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")
_UUID4_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\Z")
_ALLOWED_COORDINATE_DOMAINS = frozenset({"SOURCE_PTS", "SYNTHETIC_PTS", "synthetic-pts-v1"})
_SYNTHETIC_COORDINATE_DOMAINS = frozenset({"SYNTHETIC_PTS", "synthetic-pts-v1"})


def _require_sha256(value: object, code: str) -> str:
    if type(value) is not str or not _SHA256_RE.fullmatch(value):
        raise ValueError(code)
    return value


def _require_nonempty_str(value: object, code: str, *, max_len: int = 256) -> str:
    if type(value) is not str or not value.strip() or len(value) > max_len or "\x00" in value:
        raise ValueError(code)
    return value


def _require_safe_relative_path(value: object, code: str) -> str:
    text = _require_nonempty_str(value, code, max_len=512)
    if text.startswith("/") or "\\" in text:
        raise ValueError(code)
    posix = PurePosixPath(text)
    if posix.is_absolute() or any(part in ("", ".", "..") for part in posix.parts):
        raise ValueError(code)
    return text


def canonical_manifest_digest(body: Mapping[str, Any]) -> str:
    """Compute SHA-256 of canonical JSON manifest body."""
    encoded = json.dumps(
        body,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class RationalTimebase:
    """Rational timebase numerator/denominator (C61-01)."""

    num: int
    den: int

    def __post_init__(self) -> None:
        if type(self.num) is not int or self.num <= 0 or type(self.den) is not int or self.den <= 0:
            raise ValueError("VISUAL_EVIDENCE_TIMEBASE_INVALID")


@dataclass(frozen=True)
class PointCandidateIdentity:
    """Authoritative POINT candidate lookup identity with native timebase (C61-01, A60-02)."""

    generation_id: str
    semantic_space_id: str
    point_key: str
    source_revision_id: str
    source_sha256: str
    occurrence_id: str
    selected_stream_index: int
    source_sample_pts: int
    timebase: RationalTimebase
    coordinate_domain: str = "SYNTHETIC_PTS"

    def __post_init__(self) -> None:
        _require_sha256(self.generation_id, "CANDIDATE_IDENTITY_UNVERIFIED")
        _require_sha256(self.semantic_space_id, "CANDIDATE_IDENTITY_UNVERIFIED")
        _require_nonempty_str(self.point_key, "CANDIDATE_IDENTITY_UNVERIFIED")
        _require_nonempty_str(self.source_revision_id, "CANDIDATE_IDENTITY_UNVERIFIED")
        _require_sha256(self.source_sha256, "CANDIDATE_IDENTITY_UNVERIFIED")
        _require_nonempty_str(self.occurrence_id, "CANDIDATE_IDENTITY_UNVERIFIED")
        if type(self.selected_stream_index) is not int or self.selected_stream_index < 0:
            raise ValueError("VISUAL_EVIDENCE_STREAM_MISMATCH")
        if type(self.source_sample_pts) is not int or self.source_sample_pts < 0:
            raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
        if not isinstance(self.timebase, RationalTimebase):
            raise ValueError("VISUAL_EVIDENCE_TIMEBASE_INVALID")
        if self.coordinate_domain not in _ALLOWED_COORDINATE_DOMAINS:
            raise ValueError("VISUAL_EVIDENCE_COORDINATE_DOMAIN_MISMATCH")


@dataclass(frozen=True)
class VideoWindowCandidateIdentity:
    """Authoritative VIDEO_WINDOW candidate lookup identity with native timebase (C61-01, A60-02)."""

    generation_id: str
    revision_id: str
    video_space_id: str
    profile_fingerprint: str
    window_fingerprint: str
    source_sha256: str
    selected_stream_index: int
    start_pts: int
    end_pts_exclusive: int
    timebase: RationalTimebase
    occurrence_id: str
    coordinate_domain: str = "SYNTHETIC_PTS"

    def __post_init__(self) -> None:
        _require_sha256(self.generation_id, "CANDIDATE_IDENTITY_UNVERIFIED")
        if type(self.revision_id) is not str or not _UUID4_RE.fullmatch(self.revision_id):
            raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
        _require_sha256(self.video_space_id, "CANDIDATE_IDENTITY_UNVERIFIED")
        _require_sha256(self.profile_fingerprint, "CANDIDATE_IDENTITY_UNVERIFIED")
        _require_sha256(self.window_fingerprint, "CANDIDATE_IDENTITY_UNVERIFIED")
        _require_sha256(self.source_sha256, "CANDIDATE_IDENTITY_UNVERIFIED")
        _require_nonempty_str(self.occurrence_id, "CANDIDATE_IDENTITY_UNVERIFIED")
        if type(self.selected_stream_index) is not int or self.selected_stream_index < 0:
            raise ValueError("VISUAL_EVIDENCE_STREAM_MISMATCH")
        if (
            type(self.start_pts) is not int
            or type(self.end_pts_exclusive) is not int
            or self.start_pts < 0
            or self.end_pts_exclusive <= self.start_pts
        ):
            raise ValueError("CANDIDATE_IDENTITY_UNVERIFIED")
        if not isinstance(self.timebase, RationalTimebase):
            raise ValueError("VISUAL_EVIDENCE_TIMEBASE_INVALID")
        if self.coordinate_domain not in _ALLOWED_COORDINATE_DOMAINS:
            raise ValueError("VISUAL_EVIDENCE_COORDINATE_DOMAIN_MISMATCH")


@dataclass(frozen=True)
class NativePtsFrameBinding:
    """Single native-PTS frame artifact commitment (A60-01, C61-02)."""

    binding_id: str
    source_revision_id: str
    source_sha256: str
    stream_index: int
    sample_pts: int
    timebase: RationalTimebase
    coordinate_domain: str
    artifact_sha256: str
    relative_path: str
    mime_type: str
    width: int
    height: int
    configuration_digest: str

    def __post_init__(self) -> None:
        _require_nonempty_str(self.binding_id, "VISUAL_EVIDENCE_BINDING_INVALID")
        _require_nonempty_str(self.source_revision_id, "VISUAL_EVIDENCE_BINDING_INVALID")
        _require_sha256(self.source_sha256, "VISUAL_EVIDENCE_DIGEST_MISMATCH")
        if type(self.stream_index) is not int or self.stream_index < 0:
            raise ValueError("VISUAL_EVIDENCE_STREAM_MISMATCH")
        if type(self.sample_pts) is not int or self.sample_pts < 0:
            raise ValueError("VISUAL_EVIDENCE_BINDING_INVALID")
        if not isinstance(self.timebase, RationalTimebase):
            raise ValueError("VISUAL_EVIDENCE_TIMEBASE_INVALID")
        if self.coordinate_domain not in _ALLOWED_COORDINATE_DOMAINS:
            raise ValueError("VISUAL_EVIDENCE_COORDINATE_DOMAIN_MISMATCH")
        _require_sha256(self.artifact_sha256, "VISUAL_EVIDENCE_DIGEST_MISMATCH")
        _require_safe_relative_path(self.relative_path, "VISUAL_EVIDENCE_PATH_INVALID")
        _require_nonempty_str(self.mime_type, "VISUAL_EVIDENCE_BINDING_INVALID")
        if type(self.width) is not int or self.width <= 0 or type(self.height) is not int or self.height <= 0:
            raise ValueError("VISUAL_EVIDENCE_BINDING_INVALID")
        _require_sha256(self.configuration_digest, "VISUAL_EVIDENCE_BINDING_INVALID")


@dataclass(frozen=True)
class NativePtsFrameBindingManifest:
    """Digest-committed synthetic native-PTS frame binding manifest (C61-02)."""

    schema_id: str
    generation_id: str
    source_revision_id: str
    source_sha256: str
    coordinate_domain: str
    bindings: tuple[NativePtsFrameBinding, ...]
    manifest_sha256: str


def build_signed_binding_manifest_payload(body: Mapping[str, Any]) -> tuple[dict[str, Any], str]:
    """Attach canonical manifest_sha256 commitment to a binding manifest body."""
    clean_body = {k: v for k, v in body.items() if k != "manifest_sha256"}
    digest = canonical_manifest_digest(clean_body)
    out = dict(clean_body)
    out["manifest_sha256"] = digest
    return out, digest


def read_regular_file_bounded_nofollow(
    path: Path,
    *,
    allowed_root: Path,
    max_bytes: int,
    pre_read_validator: Callable[[int], Any] | None = None,
) -> tuple[bytes, int]:
    """Open path under allowed_root with O_NOFOLLOW on every segment (F62-04)."""
    if "\x00" in str(path) or "\x00" in str(allowed_root):
        raise ValueError("VISUAL_EVIDENCE_PATH_INVALID")
    if Path(allowed_root).is_symlink():
        raise ValueError("VISUAL_EVIDENCE_SYMLINK_REFUSED")
    root_resolved = Path(allowed_root).resolve(strict=True)

    # Compute relative path lexically without resolving intermediate symlinks under allowed_root.
    raw_path = Path(path)
    if raw_path.is_symlink():
        raise ValueError("VISUAL_EVIDENCE_SYMLINK_REFUSED")
    try:
        rel = raw_path.relative_to(Path(allowed_root))
    except ValueError:
        try:
            rel = raw_path.relative_to(root_resolved)
        except ValueError as exc:
            raise ValueError("VISUAL_EVIDENCE_PATH_OUTSIDE_ROOT") from exc
    if not rel.parts or any(part in ("", ".", "..") for part in rel.parts):
        raise ValueError("VISUAL_EVIDENCE_PATH_INVALID")

    flags_dir = os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_NOFOLLOW", 0)
    flags_file = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    dir_fd = os.open(root_resolved, flags_dir)
    try:
        for segment in rel.parts[:-1]:
            try:
                next_fd = os.open(segment, flags_dir, dir_fd=dir_fd)
            except OSError as exc:
                if getattr(exc, "errno", None) in (62, 40, 20) or "symbolic links" in str(exc):
                    raise ValueError("VISUAL_EVIDENCE_SYMLINK_REFUSED") from exc
                raise
            os.close(dir_fd)
            dir_fd = next_fd
        try:
            file_fd = os.open(rel.parts[-1], flags_file, dir_fd=dir_fd)
        except OSError as exc:
            if getattr(exc, "errno", None) in (62, 40) or "symbolic links" in str(exc):
                raise ValueError("VISUAL_EVIDENCE_SYMLINK_REFUSED") from exc
            raise
    finally:
        os.close(dir_fd)

    try:
        st = os.fstat(file_fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError("VISUAL_EVIDENCE_PATH_INVALID")
        if st.st_size > max_bytes:
            raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
        if pre_read_validator is not None:
            pre_read_validator(int(st.st_size))
        data = os.read(file_fd, max_bytes + 1)
        if len(data) > max_bytes or len(data) != st.st_size:
            raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
        return data, int(st.st_size)
    finally:
        os.close(file_fd)


def load_trusted_native_frame_binding_manifest(
    manifest_path: Path,
    *,
    allowed_root: Path,
    expected_manifest_sha256: str,
    max_manifest_bytes: int = 128 * 1024,
) -> NativePtsFrameBindingManifest:
    """Load and cryptographically verify a native-PTS frame binding manifest (C61-02)."""
    expected = _require_sha256(expected_manifest_sha256, "VISUAL_EVIDENCE_MANIFEST_DIGEST_MISMATCH")
    raw_bytes, _ = read_regular_file_bounded_nofollow(
        Path(manifest_path),
        allowed_root=Path(allowed_root),
        max_bytes=max_manifest_bytes,
    )
    doc = json.loads(raw_bytes.decode("utf-8"))
    if not isinstance(doc, Mapping) or doc.get("schema_id") != "vip07.native-pts-frame-binding-manifest.v1":
        raise ValueError("VISUAL_EVIDENCE_MANIFEST_INVALID")
    recorded_sha = _require_sha256(doc.get("manifest_sha256"), "VISUAL_EVIDENCE_MANIFEST_DIGEST_MISMATCH")
    body = {k: v for k, v in doc.items() if k != "manifest_sha256"}
    computed_sha = canonical_manifest_digest(body)
    if computed_sha != recorded_sha or computed_sha != expected:
        raise ValueError("VISUAL_EVIDENCE_MANIFEST_DIGEST_MISMATCH")

    gen_id = _require_sha256(doc.get("generation_id"), "VISUAL_EVIDENCE_MANIFEST_INVALID")
    rev_id = _require_nonempty_str(doc.get("source_revision_id"), "VISUAL_EVIDENCE_MANIFEST_INVALID")
    src_sha = _require_sha256(doc.get("source_sha256"), "VISUAL_EVIDENCE_DIGEST_MISMATCH")
    coord = str(doc.get("coordinate_domain", ""))
    if coord not in _ALLOWED_COORDINATE_DOMAINS:
        raise ValueError("VISUAL_EVIDENCE_COORDINATE_DOMAIN_MISMATCH")

    bindings: list[NativePtsFrameBinding] = []
    for item in doc.get("bindings", ()):
        b = NativePtsFrameBinding(
            binding_id=item["binding_id"],
            source_revision_id=item["source_revision_id"],
            source_sha256=item["source_sha256"],
            stream_index=item["stream_index"],
            sample_pts=item["sample_pts"],
            timebase=RationalTimebase(item["timebase_num"], item["timebase_den"]),
            coordinate_domain=item["coordinate_domain"],
            artifact_sha256=item["artifact_sha256"],
            relative_path=item["relative_path"],
            mime_type=item["mime_type"],
            width=item["width"],
            height=item["height"],
            configuration_digest=item["configuration_digest"],
        )
        if b.source_revision_id != rev_id or b.source_sha256 != src_sha or b.coordinate_domain != coord:
            raise ValueError("VISUAL_EVIDENCE_MANIFEST_INVALID")
        bindings.append(b)

    return NativePtsFrameBindingManifest(
        schema_id=str(doc["schema_id"]),
        generation_id=gen_id,
        source_revision_id=rev_id,
        source_sha256=src_sha,
        coordinate_domain=coord,
        bindings=tuple(bindings),
        manifest_sha256=computed_sha,
    )


def verify_temporal_attribution(
    candidate: PointCandidateIdentity | VideoWindowCandidateIdentity,
    binding: NativePtsFrameBinding,
    *,
    expected_source_revision_id: str | None = None,
) -> None:
    """Verify source, revision, stream, coordinate domain, rational timebase, and PTS/window containment (C61-01, F62-02)."""
    if binding.source_sha256 != candidate.source_sha256:
        raise ValueError("VISUAL_EVIDENCE_DIGEST_MISMATCH")
    if expected_source_revision_id is not None and binding.source_revision_id != expected_source_revision_id:
        raise ValueError("VISUAL_EVIDENCE_SOURCE_REVISION_MISMATCH")
    if isinstance(candidate, PointCandidateIdentity) and binding.source_revision_id != candidate.source_revision_id:
        raise ValueError("VISUAL_EVIDENCE_SOURCE_REVISION_MISMATCH")
    if binding.stream_index != candidate.selected_stream_index:
        raise ValueError("VISUAL_EVIDENCE_STREAM_MISMATCH")
    if binding.coordinate_domain != candidate.coordinate_domain:
        raise ValueError("VISUAL_EVIDENCE_COORDINATE_DOMAIN_MISMATCH")
    if binding.timebase != candidate.timebase:
        raise ValueError("VISUAL_EVIDENCE_TIMEBASE_MISMATCH")
    if isinstance(candidate, PointCandidateIdentity):
        if binding.sample_pts != candidate.source_sample_pts:
            raise ValueError("VISUAL_EVIDENCE_POINT_PTS_MISMATCH")
    elif isinstance(candidate, VideoWindowCandidateIdentity):
        if not (candidate.start_pts <= binding.sample_pts < candidate.end_pts_exclusive):
            raise ValueError("VISUAL_EVIDENCE_OUT_OF_WINDOW")
    else:
        raise TypeError("CANDIDATE_IDENTITY_UNVERIFIED")


class DisclosureScope(str, Enum):
    """Server-side disclosure authorization scopes (A60-04, C61-04, F62-03)."""

    METADATA_ONLY = "METADATA_ONLY"
    SYNTHETIC_LOCAL_TEST_CLIENT = "SYNTHETIC_LOCAL_TEST_CLIENT"
    PERSONAL_AUTHORIZED_MCP = "PERSONAL_AUTHORIZED_MCP"
    PROTECTED_ARCHIVE = "PROTECTED_ARCHIVE"
    EXTERNAL_CLOUD_AI = "EXTERNAL_CLOUD_AI"


@dataclass(frozen=True)
class ServerDisclosureContext:
    """Trusted server-side disclosure context bound to authorized scope (F62-03)."""

    scope: DisclosureScope = DisclosureScope.METADATA_ONLY
    authorized_synthetic_only: bool = False
    authorized_generation_ids: frozenset[str] = field(default_factory=frozenset)
    authorized_artifact_root: Path | None = None
    authorized_personal_mcp: bool = False
    authorized_library_ids: frozenset[str] = field(default_factory=frozenset)

    @property
    def allows_image_bytes(self) -> bool:
        return (
            self.scope == DisclosureScope.SYNTHETIC_LOCAL_TEST_CLIENT
            and self.authorized_synthetic_only is True
            and bool(self.authorized_generation_ids)
            and self.authorized_artifact_root is not None
        )

    @property
    def allows_personal_image_bytes(self) -> bool:
        return (
            self.scope == DisclosureScope.PERSONAL_AUTHORIZED_MCP
            and self.authorized_personal_mcp is True
            and self.authorized_synthetic_only is False
            and bool(self.authorized_library_ids)
        )

    def require_metadata_allowed(self) -> None:
        if self.scope in (DisclosureScope.PROTECTED_ARCHIVE, DisclosureScope.EXTERNAL_CLOUD_AI):
            raise PermissionError("DISCLOSURE_NOT_AUTHORIZED")

    def require_synthetic_image_disclosure(
        self,
        *,
        generation_id: str,
        coordinate_domain: str,
        artifact_root: Path | None,
    ) -> None:
        if not self.allows_image_bytes:
            raise PermissionError("DISCLOSURE_NOT_AUTHORIZED")
        if coordinate_domain not in _SYNTHETIC_COORDINATE_DOMAINS:
            raise PermissionError("DISCLOSURE_NOT_AUTHORIZED")
        if generation_id not in self.authorized_generation_ids:
            raise PermissionError("DISCLOSURE_NOT_AUTHORIZED")
        if artifact_root is None or self.authorized_artifact_root is None:
            raise PermissionError("DISCLOSURE_NOT_AUTHORIZED")
        if Path(artifact_root).resolve(strict=False) != Path(self.authorized_artifact_root).resolve(strict=False):
            raise PermissionError("DISCLOSURE_NOT_AUTHORIZED")

    def require_personal_image_disclosure(self, *, library_id: str) -> None:
        if not self.allows_personal_image_bytes:
            raise PermissionError("DISCLOSURE_NOT_AUTHORIZED")
        if type(library_id) is not str or library_id not in self.authorized_library_ids:
            raise PermissionError("DISCLOSURE_NOT_AUTHORIZED")


def base64_encoded_size(raw_bytes: int) -> int:
    """Exact base64 byte length for raw_bytes."""
    if raw_bytes < 0:
        raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
    return ((raw_bytes + 2) // 3) * 4


_HARD_MAX_CANDIDATES = 4
_HARD_MAX_FRAMES_PER_CANDIDATE = 4
_HARD_MAX_TOTAL_FRAMES = 16
_HARD_MAX_TOTAL_RAW_BYTES = 2 * 1024 * 1024
_HARD_MAX_TOTAL_BASE64_BYTES = 3 * 1024 * 1024
_HARD_MAX_METADATA_BYTES = 128 * 1024
_HARD_MAX_SERIALIZED_RESPONSE_BYTES = 4 * 1024 * 1024

PERSONAL_MCP_MAX_CANDIDATES = 4
PERSONAL_MCP_MAX_FRAMES_PER_CANDIDATE = 2
PERSONAL_MCP_MAX_TOTAL_FRAMES = 4
PERSONAL_MCP_MAX_FRAME_RAW_BYTES = 40_960
PERSONAL_MCP_MAX_TOTAL_RAW_BYTES = 4 * PERSONAL_MCP_MAX_FRAME_RAW_BYTES
PERSONAL_MCP_MAX_TOTAL_BASE64_BYTES = 220_000
PERSONAL_MCP_MAX_METADATA_BYTES = 64 * 1024
PERSONAL_MCP_MAX_SERIALIZED_RESPONSE_BYTES = 288 * 1024


@dataclass(frozen=True)
class VisualRagBudget:
    """Deterministic transport and frame ceilings enforced as hard upper bounds (F62-05)."""

    max_candidates: int = _HARD_MAX_CANDIDATES
    max_frames_per_candidate: int = _HARD_MAX_FRAMES_PER_CANDIDATE
    max_total_frames: int = _HARD_MAX_TOTAL_FRAMES
    max_total_raw_bytes: int = _HARD_MAX_TOTAL_RAW_BYTES
    max_total_base64_bytes: int = _HARD_MAX_TOTAL_BASE64_BYTES
    max_metadata_bytes: int = _HARD_MAX_METADATA_BYTES
    max_serialized_response_bytes: int = _HARD_MAX_SERIALIZED_RESPONSE_BYTES

    def __post_init__(self) -> None:
        checks = (
            (self.max_candidates, _HARD_MAX_CANDIDATES),
            (self.max_frames_per_candidate, _HARD_MAX_FRAMES_PER_CANDIDATE),
            (self.max_total_frames, _HARD_MAX_TOTAL_FRAMES),
            (self.max_total_raw_bytes, _HARD_MAX_TOTAL_RAW_BYTES),
            (self.max_total_base64_bytes, _HARD_MAX_TOTAL_BASE64_BYTES),
            (self.max_metadata_bytes, _HARD_MAX_METADATA_BYTES),
            (self.max_serialized_response_bytes, _HARD_MAX_SERIALIZED_RESPONSE_BYTES),
        )
        for val, limit in checks:
            if type(val) is not int or val <= 0 or val > limit:
                raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")


def personal_mcp_visual_budget(budget: VisualRagBudget | None = None) -> VisualRagBudget:
    """Return a Personal MCP VisualRagBudget enforcing strict personal caps."""
    default = VisualRagBudget(
        max_candidates=PERSONAL_MCP_MAX_CANDIDATES,
        max_frames_per_candidate=PERSONAL_MCP_MAX_FRAMES_PER_CANDIDATE,
        max_total_frames=PERSONAL_MCP_MAX_TOTAL_FRAMES,
        max_total_raw_bytes=PERSONAL_MCP_MAX_TOTAL_RAW_BYTES,
        max_total_base64_bytes=PERSONAL_MCP_MAX_TOTAL_BASE64_BYTES,
        max_metadata_bytes=PERSONAL_MCP_MAX_METADATA_BYTES,
        max_serialized_response_bytes=PERSONAL_MCP_MAX_SERIALIZED_RESPONSE_BYTES,
    )
    if budget is None:
        return default
    if not isinstance(budget, VisualRagBudget):
        raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
    caps = (
        (budget.max_candidates, PERSONAL_MCP_MAX_CANDIDATES),
        (budget.max_frames_per_candidate, PERSONAL_MCP_MAX_FRAMES_PER_CANDIDATE),
        (budget.max_total_frames, PERSONAL_MCP_MAX_TOTAL_FRAMES),
        (budget.max_total_raw_bytes, PERSONAL_MCP_MAX_TOTAL_RAW_BYTES),
        (budget.max_total_base64_bytes, PERSONAL_MCP_MAX_TOTAL_BASE64_BYTES),
        (budget.max_metadata_bytes, PERSONAL_MCP_MAX_METADATA_BYTES),
        (budget.max_serialized_response_bytes, PERSONAL_MCP_MAX_SERIALIZED_RESPONSE_BYTES),
    )
    if any(val > limit for val, limit in caps):
        raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
    return budget


@dataclass
class BudgetAccountant:
    """Fail-closed per-request budget tracker distinguishing declared/verified/delivered frames (F62-05)."""

    budget: VisualRagBudget = field(default_factory=VisualRagBudget)
    observed_candidates: int = 0
    declared_frames: int = 0
    verified_frames: int = 0
    delivered_frames: int = 0
    observed_raw_bytes: int = 0
    observed_base64_bytes: int = 0

    def reserve_candidates(self, count: int) -> None:
        if count <= 0 or count > self.budget.max_candidates:
            raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
        self.observed_candidates = count

    def reserve_frames(self, *, candidate_frames: int) -> None:
        if candidate_frames < 0 or candidate_frames > self.budget.max_frames_per_candidate:
            raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
        if self.declared_frames + candidate_frames > self.budget.max_total_frames:
            raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
        self.declared_frames += candidate_frames

    def check_pre_read_bytes(self, raw_bytes: int) -> int:
        b64 = base64_encoded_size(raw_bytes)
        if self.observed_raw_bytes + raw_bytes > self.budget.max_total_raw_bytes:
            raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
        if self.observed_base64_bytes + b64 > self.budget.max_total_base64_bytes:
            raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
        return b64

    def remaining_raw_allowance(self) -> int:
        rem_raw = self.budget.max_total_raw_bytes - self.observed_raw_bytes
        rem_b64 = self.budget.max_total_base64_bytes - self.observed_base64_bytes
        return max(0, min(rem_raw, (rem_b64 // 4) * 3))

    def reserve_artifact_bytes(self, raw_bytes: int) -> int:
        b64 = self.check_pre_read_bytes(raw_bytes)
        self.observed_raw_bytes += raw_bytes
        self.observed_base64_bytes += b64
        return b64


@dataclass(frozen=True)
class TrustedIndexContext:
    """Authoritative persisted synthetic index context for canonical verification (F63-01..F63-03)."""

    point_index_root: Path | None = None
    point_generation_spec: Any | None = None
    point_manifest: Any | None = None
    point_metadata_snapshot: Any | None = None
    expected_point_snapshot_sha256: str | None = None
    point_source_manifest_paths: tuple[Path, ...] = ()
    allowed_inventory_root: Path | None = None
    expected_attestation_sha256: str | None = None
    expected_synthetic_qualification: str | None = None
    video_index_root: Path | None = None
    video_generation_id: str | None = None
    video_revision_id: str | None = None
    video_admission_receipt_sha256: str | None = None
    video_expected_mode: str = "SYNTHETIC"
    trusted_coordinate_domain: str = "SYNTHETIC_PTS"
    point_runtime_identity: str | None = None


@dataclass(frozen=True)
class ResolvedCandidate:
    """Authoritatively verified candidate returned only by TrustedIndexContext lookup (F62-01..F63-03)."""

    identity: PointCandidateIdentity | VideoWindowCandidateIdentity
    authoritative_source_revision_id: str
    authoritative_occurrence_id: str
    trusted_coordinate_domain: str
    index_admitted: bool = True
    authoritative_runtime_identity: str | None = None


@dataclass(frozen=True)
class LoadedServerVisualRagContext:
    """Server-owned visual RAG trust context loaded strictly from startup config (I64-01)."""

    index_context: TrustedIndexContext
    disclosure: ServerDisclosureContext
    artifact_root: Path | None
    binding_manifests: tuple[NativePtsFrameBindingManifest, ...]
    budget: VisualRagBudget | None = None


@dataclass(frozen=True)
class VisualEvidenceRequest:
    """Read-only visual evidence inspection request."""

    candidates: tuple[PointCandidateIdentity | VideoWindowCandidateIdentity, ...]
    include_images: bool = False
    request_source_context_preview: str | None = None
    client_supplied_rank: int | None = None
    client_supplied_score: float | None = None
