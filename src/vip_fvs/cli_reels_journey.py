"""Cohesive generated-only Reels rough-cut operator journey & restart recovery (W6 / M6).

Links deterministic generated-only multi-source fixtures, Gate-0 occurrence-attributed
``MultiSourceManifest`` (``v1.1``), synthetic semantic indexing & retrieval, cross-source
candidate quality, Gate-3 source-native ``MeasuredClipWithHandles`` temporal refinement,
5-variant nonbinding ``ReelsProposalSet`` assembly, two-tier ``EditableTimelineInterchange``
& OTIO JSON round-trip verification, non-production ``EditPlanRevision(plan_scope="SYNTHETIC_FIXTURE")``,
and digest-pinned stage-checkpoint restart/replay recovery.
"""
from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
import errno
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
from typing import Any

from gate0.policy import PolicyDecision
from gate3.container import parse_iso_bmff_timing_bytes
from gate3.fixturegen import build_mp4, sample_deltas_from_pts
from gate3.refinement import is_binding_eligible
import numpy as np
from persistent_local_index import model_space, storage
from vip_fvs.candidate_quality import (
    CandidateQualityConfig,
    diversify_candidates,
)
from vip_fvs.cli_multi_source import _synthetic_admission
from vip_fvs.corpus_admission import CorpusAdmissionError
from vip_fvs.local_semantic import fake_runtime
from vip_fvs.multi_source_index import index_multi_source_manifest
from vip_fvs.multi_source_retrieval import (
    MultiSourceRetrievalCandidate,
    retrieve_multi_source,
)
from vip_fvs.reels_contracts import (
    MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    MeasuredClipWithHandles,
    ReelsContractError,
    ReelsProposalSet,
    canonical_json_bytes_for,
    canonical_json_digest,
    load_canonical_json_bytes,
)
from vip_fvs.reels_proposal import (
    ReelsProposalRefusal,
    bridge_variant_to_synthetic_edit_plan,
    build_reels_proposal_set,
    build_synthetic_human_decisions_for_variant,
    load_reels_proposal_set,
    save_reels_proposal_set,
)
from vip_fvs.semantic_index import LocatedSearchHit
from vip_fvs.source_adapter import (
    MultiSourceManifest,
    build_multi_source_manifest,
    inventory_source,
    load_multi_source_manifest,
    save_multi_source_manifest,
)
from vip_fvs.synthetic_recipe import (
    SYNTHETIC_RECIPE_SCHEMA,
    SyntheticRecipeRefusal,
    load_synthetic_recipe,
)
from vip_fvs.temporal_handles import TemporalHandleRefusal, refine_clip_with_handles
from vip_fvs.timeline_interchange import (
    TimelineInterchangeRefusal,
    build_editable_timeline_interchange,
    load_editable_timeline_interchange,
    load_otio_timeline_json,
    save_editable_timeline_interchange,
    save_otio_timeline_json,
)


JOURNEY_JOURNAL_SCHEMA = "vip_fvs.reels_journey_journal.v1"
JOURNEY_RECEIPT_SCHEMA = "vip_fvs.reels_journey_receipt.v1"
JOURNEY_PROVENANCE_SCHEMA = "vip_fvs.generated_reels_journey_fixture.v1"

JOURNEY_STAGES: tuple[str, ...] = (
    "FIXTURE_AND_MANIFEST",
    "INDEX_AND_RETRIEVE",
    "TEMPORAL_REFINEMENT",
    "PROPOSAL_GENERATION",
    "INTERCHANGE_AND_QC_DIAGNOSTICS",
    "JOURNEY_RECEIPT",
)

JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED = "JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED"
JOURNEY_INPUT_PIN_MISMATCH = "JOURNEY_INPUT_PIN_MISMATCH"
JOURNEY_SOURCE_MUTATED_OR_MISSING = "JOURNEY_SOURCE_MUTATED_OR_MISSING"
JOURNEY_UNATTESTED_SOURCE_REFUSED = "JOURNEY_UNATTESTED_SOURCE_REFUSED"
JOURNEY_PATH_UNSAFE = "JOURNEY_PATH_UNSAFE"
JOURNEY_STAGE_INVALID = "JOURNEY_STAGE_INVALID"

_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_DARWIN_SYSTEM_SYMLINK_ROOTS = ("var", "tmp", "etc")
_POLICY_TIMESTAMP = "2026-11-22T00:00:00Z"


class ReelsJourneyRefusal(ReelsContractError):
    """Fail-closed refusal during the generated-only Reels rough-cut operator journey."""

    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        self.reason = code
        message = code if not detail else f"{code}: {detail}"
        super().__init__(message)


@dataclass(frozen=True)
class _SyntheticOccurrenceSpec:
    name: str
    occurrence_id: str
    revision_id: str
    content_id: str
    fixture_id: str
    media_timescale: int
    pts_ticks: tuple[int, ...]
    tail_duration_ticks: int
    sample_ordinals: tuple[int, ...]
    core_post_frames: int
    head_handle_frames: int
    tail_handle_frames: int


_DEFAULT_OCCURRENCE_SPECS: tuple[_SyntheticOccurrenceSpec, ...] = (
    _SyntheticOccurrenceSpec(
        name="dance_cfr_primary",
        occurrence_id="occ_journey_dance_01",
        revision_id="rev_journey_dance_01",
        content_id="cnt_journey_dance_shared",
        fixture_id="journey_cfr_25_shared",
        media_timescale=25,
        pts_ticks=tuple(i * 25 for i in range(16)),
        tail_duration_ticks=25,
        sample_ordinals=(1, 7),
        core_post_frames=5,
        head_handle_frames=1,
        tail_handle_frames=2,
    ),
    _SyntheticOccurrenceSpec(
        name="dance_cfr_duplicate_copy",
        occurrence_id="occ_journey_dance_02_copy",
        revision_id="rev_journey_dance_02_copy",
        content_id="cnt_journey_dance_shared",
        fixture_id="journey_cfr_25_shared",
        media_timescale=25,
        pts_ticks=tuple(i * 25 for i in range(16)),
        tail_duration_ticks=25,
        sample_ordinals=(1, 7),
        core_post_frames=6,
        head_handle_frames=1,
        tail_handle_frames=2,
    ),
    _SyntheticOccurrenceSpec(
        name="rehearsal_vfr_nonuniform",
        occurrence_id="occ_journey_rehearsal_vfr_03",
        revision_id="rev_journey_rehearsal_vfr_03",
        content_id="cnt_journey_rehearsal_vfr_03",
        fixture_id="journey_vfr_1000_nonuniform",
        media_timescale=1000,
        pts_ticks=(
            0, 900, 1850, 2750, 3700, 4600, 5550, 6500,
            7400, 8350, 9300, 10200, 11150, 12100, 13000, 13950,
        ),
        tail_duration_ticks=950,
        sample_ordinals=(1, 8),
        core_post_frames=6,
        head_handle_frames=1,
        tail_handle_frames=2,
    ),
    _SyntheticOccurrenceSpec(
        name="stage_ntsc_30000_1001",
        occurrence_id="occ_journey_stage_ntsc_04",
        revision_id="rev_journey_stage_ntsc_04",
        content_id="cnt_journey_stage_ntsc_04",
        fixture_id="journey_ntsc_30000_1001",
        media_timescale=30000,
        pts_ticks=tuple(i * 30030 for i in range(14)),
        tail_duration_ticks=30030,
        sample_ordinals=(1, 6),
        core_post_frames=5,
        head_handle_frames=1,
        tail_handle_frames=2,
    ),
)


def _is_darwin_system_root_alias(top_name: str) -> bool:
    if sys.platform != "darwin" or top_name not in _DARWIN_SYSTEM_SYMLINK_ROOTS:
        return False
    alias_path = Path(os.sep, top_name)
    try:
        info = alias_path.lstat()
    except OSError:
        return False
    if not stat.S_ISLNK(info.st_mode):
        return False
    try:
        target = os.readlink(alias_path)
    except OSError:
        return False
    return target in (f"private/{top_name}", f"/private/{top_name}")


def _strip_darwin_system_alias(path: Path) -> Path:
    parts = path.parts
    if (
        sys.platform == "darwin"
        and len(parts) >= 2
        and parts[0] == os.sep
        and _is_darwin_system_root_alias(parts[1])
    ):
        return Path(os.sep, "private", *parts[1:])
    return path


def _check_ancestors_no_symlink(path: Path) -> None:
    parts = path.parts
    if len(parts) <= 1:
        return
    start_idx = 1
    cur = Path(os.sep)
    if (
        sys.platform == "darwin"
        and len(parts) >= 3
        and parts[1] == "private"
        and parts[2] in _DARWIN_SYSTEM_SYMLINK_ROOTS
    ):
        cur = Path(os.sep, "private", parts[2])
        start_idx = 3
    for comp in parts[start_idx:]:
        cur = cur / comp
        try:
            info = os.lstat(cur)
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, f"cannot stat {cur}: {exc.strerror}") from exc
        if stat.S_ISLNK(info.st_mode):
            raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, f"symlink component refused: {cur}")


def _validate_and_prepare_output_root(output_root: str | Path, *, resume: bool) -> Path:
    if not isinstance(output_root, (str, Path)):
        raise TypeError("output_root must be str or Path")
    raw_text = os.fspath(output_root)
    if not isinstance(raw_text, str) or not raw_text.strip() or "\x00" in raw_text:
        raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, "output_root must be non-empty without NUL")
    raw_path = Path(raw_text)
    if not raw_path.is_absolute() or any(part == ".." for part in raw_path.parts):
        raise ReelsJourneyRefusal(
            JOURNEY_PATH_UNSAFE, f"output_root must be an absolute normalized path: {raw_text!r}"
        )
    root = _strip_darwin_system_alias(raw_path)
    _check_ancestors_no_symlink(root)

    try:
        info = os.lstat(root)
    except FileNotFoundError:
        info = None
    except OSError as exc:
        raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, str(exc)) from exc

    if info is not None:
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, f"output_root is not a regular directory: {root}")
        has_contents = any(root.iterdir())
        if has_contents and not resume:
            raise ReelsJourneyRefusal(
                JOURNEY_PATH_UNSAFE,
                f"output_root {root} already exists and is non-empty while resume=False",
            )
    else:
        if resume:
            raise ReelsJourneyRefusal(
                JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED,
                f"cannot resume from non-existent output_root: {root}",
            )
        root.mkdir(parents=True, mode=0o700, exist_ok=False)
    _check_ancestors_no_symlink(root)
    return root


def _write_bytes_nofollow(path: Path, payload: bytes, *, allowed_root: Path) -> str:
    canonical_target = _strip_darwin_system_alias(path)
    if not canonical_target.is_relative_to(allowed_root):
        raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, f"{path} escapes {allowed_root}")
    canonical_target.parent.mkdir(parents=True, exist_ok=True)
    _check_ancestors_no_symlink(canonical_target.parent)

    try:
        linfo = os.lstat(canonical_target)
    except FileNotFoundError:
        linfo = None
    if linfo is not None:
        if stat.S_ISLNK(linfo.st_mode) or not stat.S_ISREG(linfo.st_mode) or linfo.st_nlink != 1:
            raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, f"unsafe target file: {canonical_target}")

    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _O_NOFOLLOW | _O_CLOEXEC
    try:
        fd = os.open(str(canonical_target), flags, 0o600)
    except OSError as exc:
        raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, f"cannot open {canonical_target}: {exc.strerror}") from exc
    try:
        finfo = os.fstat(fd)
        if not stat.S_ISREG(finfo.st_mode) or finfo.st_nlink != 1:
            raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, f"unsafe file descriptor: {canonical_target}")
        view = memoryview(payload)
        written = 0
        while written < len(payload):
            n = os.write(fd, view[written:])
            if n <= 0:
                raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, f"short write to {canonical_target}")
            written += n
        os.fsync(fd)
    finally:
        os.close(fd)
    return hashlib.sha256(payload).hexdigest()


def _read_bytes_nofollow(
    path: Path,
    *,
    allowed_root: Path,
    missing_or_corrupt_code: str = JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED,
) -> tuple[bytes, str]:
    canonical_target = _strip_darwin_system_alias(path)
    if not canonical_target.is_relative_to(allowed_root):
        raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, f"{path} escapes {allowed_root}")
    _check_ancestors_no_symlink(canonical_target.parent)
    try:
        linfo = os.lstat(canonical_target)
    except FileNotFoundError as exc:
        raise ReelsJourneyRefusal(missing_or_corrupt_code, f"missing file: {canonical_target}") from exc
    except OSError as exc:
        raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, str(exc)) from exc
    if stat.S_ISLNK(linfo.st_mode):
        raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, f"symlink refused: {canonical_target}")
    if not stat.S_ISREG(linfo.st_mode) or linfo.st_nlink != 1:
        raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, f"non-regular or hardlinked file: {canonical_target}")

    flags = os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC
    try:
        fd = os.open(str(canonical_target), flags)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)):
            raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, f"symlink refused on open: {canonical_target}") from exc
        raise ReelsJourneyRefusal(missing_or_corrupt_code, str(exc)) from exc
    try:
        finfo = os.fstat(fd)
        if (finfo.st_dev, finfo.st_ino) != (linfo.st_dev, linfo.st_ino) or finfo.st_nlink != 1:
            raise ReelsJourneyRefusal(JOURNEY_PATH_UNSAFE, f"file identity mutated: {canonical_target}")
        chunks: list[bytes] = []
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
    finally:
        os.close(fd)
    data = b"".join(chunks)
    return data, hashlib.sha256(data).hexdigest()


def _write_canonical_json_nofollow(path: Path, record: Any, *, allowed_root: Path) -> str:
    payload = canonical_json_bytes_for(record) + b"\n"
    return _write_bytes_nofollow(path, payload, allowed_root=allowed_root)


def _read_canonical_json_nofollow(
    path: Path,
    *,
    allowed_root: Path,
    expected_sha256: str | None = None,
) -> tuple[Any, str]:
    raw, actual_sha = _read_bytes_nofollow(path, allowed_root=allowed_root)
    if expected_sha256 is not None and actual_sha != expected_sha256:
        raise ReelsJourneyRefusal(
            JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED,
            f"digest mismatch for {path.name}: expected {expected_sha256}, got {actual_sha}",
        )
    try:
        parsed = load_canonical_json_bytes(raw)
    except (TypeError, ValueError) as exc:
        raise ReelsJourneyRefusal(
            JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED, f"invalid JSON in {path.name}: {exc}"
        ) from exc
    return parsed, actual_sha


class _SyntheticContainerSemanticIndexEngine:
    """Deterministic local SQLite/vector index engine sampling directly from Gate-3 synthetic ISO-BMFF timing."""

    def __init__(self, sample_ordinals_by_locator: Mapping[str, Sequence[int]]) -> None:
        self._ordinals = {str(k): tuple(int(x) for x in v) for k, v in sample_ordinals_by_locator.items()}

    def build_generation_spec(self, space: model_space.SemanticSpace) -> model_space.GenerationSpec:
        return model_space.build_generation_spec(space)

    def index_source(
        self,
        input_path: Path,
        index_root: Path,
        spec: model_space.GenerationSpec,
        image_embedder: Any,
    ) -> Any:
        from persistent_local_index import search as pli_search
        from persistent_local_index.indexer import SourceIndexResult

        locator = str(input_path)
        raw_bytes = input_path.read_bytes()
        source_sha256 = hashlib.sha256(raw_bytes).hexdigest()
        measured = parse_iso_bmff_timing_bytes(raw_bytes, selected_stream_index=0)
        tb_den = int(measured["media_timescale"])
        pts_ticks = tuple(int(x) for x in measured["pts_ticks"])
        ordinals = self._ordinals.get(locator, (0,))

        paths = storage.open_or_create_generation(Path(index_root), spec)
        dim = int(spec.space.embedding_dim)
        row_width = dim * 4
        stat_info = input_path.stat()

        with storage.WriterLock(paths.lock):
            conn = storage.connect_db(paths)
            try:
                existing = conn.execute(
                    "SELECT state, row_start, row_end FROM source_objects WHERE source_sha256=?",
                    (source_sha256,),
                ).fetchone()
                if existing is not None and existing["state"] == "COMPLETE":
                    loc_row = conn.execute(
                        "SELECT 1 FROM source_locations WHERE path=? AND source_sha256=?",
                        (locator, source_sha256),
                    ).fetchone()
                    disposition = "SKIPPED_UNCHANGED" if loc_row is not None else "REUSED_DUPLICATE"
                    with conn:
                        conn.execute(
                            "INSERT OR REPLACE INTO source_locations "
                            "(path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at) "
                            "VALUES (?, ?, ?, ?, ?)",
                            (locator, source_sha256, stat_info.st_size, stat_info.st_mtime_ns, _POLICY_TIMESTAMP),
                        )
                    return SourceIndexResult(
                        locator,
                        source_sha256,
                        disposition,
                        int(existing["row_start"]),
                        int(existing["row_end"]),
                        None,
                    )

                cur_count, cur_bytes = storage.read_committed_counts(conn)
                row_start = int(cur_count)
                selected_pts = [pts_ticks[idx] for idx in ordinals if 0 <= idx < len(pts_ticks)]
                if not selected_pts:
                    selected_pts = [pts_ticks[0]]
                row_end = row_start + len(selected_pts)

                fake_frame_paths = [
                    Path(f"{source_sha256[:16]}_pts_{pts}.png") for pts in selected_pts
                ]
                vectors = np.asarray(image_embedder(fake_frame_paths), dtype="<f4")
                if vectors.shape != (len(selected_pts), dim):
                    raise ValueError("SYNTHETIC_EMBEDDER_SHAPE_MISMATCH")

                with paths.vectors.open("ab") as vec_stream:
                    vec_stream.write(vectors.tobytes())
                    vec_stream.flush()
                    os.fsync(vec_stream.fileno())

                with conn:
                    conn.execute(
                        "INSERT OR REPLACE INTO source_objects "
                        "(source_sha256, size_bytes, stream_index, codec, width, height, "
                        "timebase_num, timebase_den, duration_seconds, source_revision, state, row_start, row_end, active) "
                        "VALUES (?, ?, 0, 'synt', 64, 48, 1, ?, ?, NULL, 'COMPLETE', ?, ?, 1)",
                        (
                            source_sha256,
                            stat_info.st_size,
                            tb_den,
                            float(measured["duration_ts"]) / float(tb_den),
                            row_start,
                            row_end,
                        ),
                    )
                    conn.execute(
                        "INSERT OR REPLACE INTO source_locations "
                        "(path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (locator, source_sha256, stat_info.st_size, stat_info.st_mtime_ns, _POLICY_TIMESTAMP),
                    )
                    for offset, pts in enumerate(selected_pts):
                        row_id = row_start + offset
                        pts_time = float(pts) / float(tb_den)
                        ts_human = f"00:00:{pts_time:06.3f}"
                        conn.execute(
                            "INSERT INTO samples "
                            "(row_id, source_sha256, stream_index, pts, timebase_num, timebase_den, "
                            "pts_time, timestamp_human, thumbnail_relpath, active) "
                            "VALUES (?, ?, 0, ?, 1, ?, ?, ?, '', 1)",
                            (row_id, source_sha256, pts, tb_den, pts_time, ts_human),
                        )
                    conn.execute(
                        "UPDATE generation_state SET committed_row_count=?, committed_vector_bytes=? WHERE generation_id=?",
                        (row_end, cur_bytes + len(selected_pts) * row_width, spec.generation_id),
                    )

                manifest_doc = model_space.load_manifest(paths.manifest)
                manifest_doc["committed_rows"] = row_end
                paths.manifest.write_bytes(
                    json.dumps(manifest_doc, sort_keys=True, separators=(",", ":")).encode("utf-8")
                )
                return SourceIndexResult(locator, source_sha256, "INDEXED", row_start, row_end, None)
            finally:
                conn.close()

    def query(
        self,
        index_root: Path,
        spec: model_space.GenerationSpec,
        texts: Sequence[str],
        text_embedder: Any,
        *,
        top_k: int,
    ) -> dict[str, tuple[Any, ...]]:
        from persistent_local_index import search as pli_search

        return pli_search.query_generation(Path(index_root), spec, texts, text_embedder, top_k=top_k)

    def query_multi_locations(
        self,
        index_root: Path,
        spec: model_space.GenerationSpec,
        texts: Sequence[str],
        text_embedder: Any,
        *,
        top_k: int,
        expected_attestation_sha256: str | None = None,
    ) -> dict[str, tuple[LocatedSearchHit, ...]]:
        from persistent_local_index import search as pli_search

        return pli_search.query_generation_with_locations(
            Path(index_root),
            spec,
            texts,
            text_embedder,
            top_k=top_k,
            expected_attestation_sha256=expected_attestation_sha256,
        )


def _build_recipe_descriptor(spec: _SyntheticOccurrenceSpec) -> dict[str, Any]:
    duration_ticks = spec.pts_ticks[-1] + spec.tail_duration_ticks
    recipe = {
        "schema_version": SYNTHETIC_RECIPE_SCHEMA,
        "fixture_id": spec.fixture_id,
        "source_kind": "synthetic",
        "stream": {
            "index": 0,
            "type": "video",
            "time_base": {"num": 1, "den": spec.media_timescale},
            "media_timescale": spec.media_timescale,
            "origin_pts_ticks": spec.pts_ticks[0],
        },
        "pts_ticks": list(spec.pts_ticks),
        "tail_duration_ticks": spec.tail_duration_ticks,
        "duration_ticks": duration_ticks,
        "frames": [
            {
                "frame_id": f"{spec.fixture_id}_f{ordinal}",
                "presentation_ordinal": ordinal,
                "pts_ticks": pts,
            }
            for ordinal, pts in enumerate(spec.pts_ticks)
        ],
    }
    canonical = json.dumps(recipe, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return {
        "recipe": recipe,
        "content_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
    }


def _verify_sources_unchanged(root: Path, provenance_doc: Mapping[str, Any]) -> None:
    occurrences = provenance_doc.get("occurrences")
    if not isinstance(occurrences, list) or len(occurrences) < 3:
        raise ReelsJourneyRefusal(
            JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED, "invalid occurrences in generated_fixture_provenance.json"
        )
    for item in occurrences:
        if not isinstance(item, Mapping):
            raise ReelsJourneyRefusal(JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED, "invalid occurrence entry")
        locator = Path(str(item.get("locator", "")))
        expected_sha = str(item.get("source_sha256", ""))
        recipe_path = Path(str(item.get("recipe_path", "")))
        expected_recipe_sha = str(item.get("recipe_sha256", ""))
        fixture_id = str(item.get("fixture_id", ""))

        _raw_src, actual_sha = _read_bytes_nofollow(
            locator,
            allowed_root=root,
            missing_or_corrupt_code=JOURNEY_SOURCE_MUTATED_OR_MISSING,
        )
        if actual_sha != expected_sha:
            raise ReelsJourneyRefusal(
                JOURNEY_SOURCE_MUTATED_OR_MISSING,
                f"source bytes mutated for {locator.name}: expected {expected_sha}, got {actual_sha}",
            )
        raw_recipe, actual_recipe_sha = _read_bytes_nofollow(
            recipe_path,
            allowed_root=root,
            missing_or_corrupt_code=JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED,
        )
        if actual_recipe_sha != expected_recipe_sha:
            raise ReelsJourneyRefusal(
                JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED,
                f"synthetic recipe tampered for {recipe_path.name}",
            )
        try:
            load_synthetic_recipe(raw_recipe, scenario=fixture_id)
        except SyntheticRecipeRefusal as exc:
            raise ReelsJourneyRefusal(JOURNEY_UNATTESTED_SOURCE_REFUSED, str(exc)) from exc


def _load_or_init_journal(
    journal_path: Path,
    *,
    root: Path,
    resume: bool,
    input_pins: Mapping[str, Any],
) -> dict[str, Any]:
    if resume and journal_path.exists():
        doc, _ = _read_canonical_json_nofollow(journal_path, allowed_root=root)
        if (
            not isinstance(doc, Mapping)
            or doc.get("schema_version") != JOURNEY_JOURNAL_SCHEMA
            or not isinstance(doc.get("input_pins"), Mapping)
            or not isinstance(doc.get("stages"), Mapping)
            or not isinstance(doc.get("completed_stages"), list)
        ):
            raise ReelsJourneyRefusal(
                JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED, "corrupt or incompatible journey_journal.json"
            )
        if dict(doc["input_pins"]) != dict(input_pins):
            raise ReelsJourneyRefusal(
                JOURNEY_INPUT_PIN_MISMATCH,
                f"resume input pins {dict(input_pins)} do not match journal {dict(doc['input_pins'])}",
            )
        return {
            "schema_version": JOURNEY_JOURNAL_SCHEMA,
            "input_pins": dict(doc["input_pins"]),
            "manifest_digest": doc.get("manifest_digest"),
            "completed_stages": list(doc["completed_stages"]),
            "stages": {k: dict(v) for k, v in doc["stages"].items() if isinstance(v, Mapping)},
        }
    if resume and not journal_path.exists():
        raise ReelsJourneyRefusal(
            JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED, "resume=True requested but journey_journal.json is missing"
        )
    return {
        "schema_version": JOURNEY_JOURNAL_SCHEMA,
        "input_pins": dict(input_pins),
        "manifest_digest": None,
        "completed_stages": [],
        "stages": {
            stage: {"status": "PENDING", "artifact_digests": {}}
            for stage in JOURNEY_STAGES
        },
    }


def _persist_journal(journal_path: Path, journal: Mapping[str, Any], *, root: Path) -> str:
    return _write_canonical_json_nofollow(journal_path, journal, allowed_root=root)


def _verify_stage_artifacts(
    stage_name: str,
    journal: Mapping[str, Any],
    *,
    root: Path,
) -> bool:
    stages_map = journal.get("stages", {})
    stage_info = stages_map.get(stage_name)
    if not isinstance(stage_info, Mapping) or stage_info.get("status") != "COMPLETED":
        return False
    if stage_name not in journal.get("completed_stages", ()):
        return False
    digests = stage_info.get("artifact_digests")
    if not isinstance(digests, Mapping) or not digests:
        raise ReelsJourneyRefusal(
            JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED,
            f"completed stage {stage_name} has empty artifact_digests in journal",
        )
    for rel_path, expected_sha in digests.items():
        if not isinstance(rel_path, str) or not isinstance(expected_sha, str):
            raise ReelsJourneyRefusal(JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED, "invalid digest entry in journal")
        target = root / rel_path
        is_media = rel_path.startswith("media/")
        missing_code = JOURNEY_SOURCE_MUTATED_OR_MISSING if is_media else JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED
        _raw, actual_sha = _read_bytes_nofollow(
            target, allowed_root=root, missing_or_corrupt_code=missing_code
        )
        if actual_sha != expected_sha:
            raise ReelsJourneyRefusal(
                missing_code,
                f"artifact {rel_path} digest mismatch: expected {expected_sha}, got {actual_sha}",
            )
    return True


def _mark_stage_completed(
    journal: dict[str, Any],
    journal_path: Path,
    stage_name: str,
    artifact_digests: Mapping[str, str],
    *,
    root: Path,
) -> str:
    journal["stages"][stage_name] = {
        "status": "COMPLETED",
        "artifact_digests": dict(sorted(artifact_digests.items())),
    }
    if stage_name not in journal["completed_stages"]:
        journal["completed_stages"].append(stage_name)
    return _persist_journal(journal_path, journal, root=root)


def _parse_window_string(text: str) -> Fraction:
    stripped = text.strip()
    if not stripped:
        raise ReelsJourneyRefusal(
            JOURNEY_INPUT_PIN_MISMATCH,
            "near_duplicate_window_seconds must be a non-negative rational value",
        )
    try:
        return Fraction(stripped)
    except (ValueError, ZeroDivisionError) as exc:
        raise ReelsJourneyRefusal(
            JOURNEY_INPUT_PIN_MISMATCH,
            f"near_duplicate_window_seconds is invalid: {text!r}",
        ) from exc


def _coerce_window_tuple(value: tuple[Any, Any]) -> Fraction:
    num, den = value
    if type(num) is not int or type(den) is not int or den <= 0:
        raise ReelsJourneyRefusal(
            JOURNEY_INPUT_PIN_MISMATCH,
            "near_duplicate_window_seconds tuple must be (int, positive int)",
        )
    return Fraction(num, den)


def _coerce_window_number(value: int | float) -> Fraction:
    if isinstance(value, int):
        return Fraction(value, 1)
    if not math.isfinite(value):
        raise ReelsJourneyRefusal(
            JOURNEY_INPUT_PIN_MISMATCH,
            "near_duplicate_window_seconds must be finite",
        )
    return Fraction(str(value))


def _coerce_window_fraction(
    value: Fraction | tuple[int, int] | str | int | float,
) -> Fraction:
    if isinstance(value, bool):
        raise ReelsJourneyRefusal(
            JOURNEY_INPUT_PIN_MISMATCH,
            "near_duplicate_window_seconds must not be bool",
        )
    if isinstance(value, Fraction):
        return value
    if isinstance(value, tuple) and len(value) == 2:
        return _coerce_window_tuple(value)
    if isinstance(value, (int, float)):
        return _coerce_window_number(value)
    if isinstance(value, str):
        return _parse_window_string(value)
    raise ReelsJourneyRefusal(
        JOURNEY_INPUT_PIN_MISMATCH,
        "near_duplicate_window_seconds must be Fraction, (num, den), int, float, or str",
    )


def _resolve_near_duplicate_window_seconds(
    value: Fraction | tuple[int, int] | str | int | float | None,
) -> Fraction:
    resolved = (
        Fraction(str(model_space.SAMPLING_INTERVAL_SECONDS))
        if value is None
        else _coerce_window_fraction(value)
    )
    if resolved < 0:
        raise ReelsJourneyRefusal(
            JOURNEY_INPUT_PIN_MISMATCH,
            "near_duplicate_window_seconds must be non-negative",
        )
    return resolved


def run_generated_reels_journey(
    output_root: str | Path,
    *,
    query: str = "ballet rehearsal spin performance",
    seed: int = 42,
    target_duration_seconds: int = 30,
    requested_variant_count: int = 5,
    near_duplicate_window_seconds: Fraction | tuple[int, int] | str | int | float | None = None,
    resume: bool = False,
    stop_after_stage: str | None = None,
    external_sources: Sequence[str | Path] | None = None,
) -> dict[str, Any]:
    """Execute or resume the cohesive generated-only 6-stage Reels rough-cut operator journey."""
    if external_sources:
        raise ReelsJourneyRefusal(
            JOURNEY_UNATTESTED_SOURCE_REFUSED,
            "arbitrary external source video files are refused; journey is generated/synthetic-only",
        )
    if not isinstance(query, str) or not query.strip():
        raise ReelsJourneyRefusal(JOURNEY_INPUT_PIN_MISMATCH, "query must be a non-empty string")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ReelsJourneyRefusal(JOURNEY_INPUT_PIN_MISMATCH, "seed must be an exact integer")
    if isinstance(target_duration_seconds, bool) or not isinstance(target_duration_seconds, int) or target_duration_seconds <= 0:
        raise ReelsJourneyRefusal(
            JOURNEY_INPUT_PIN_MISMATCH, "target_duration_seconds must be a positive integer"
        )
    if isinstance(requested_variant_count, bool) or not isinstance(requested_variant_count, int) or requested_variant_count < 1:
        raise ReelsJourneyRefusal(
            JOURNEY_INPUT_PIN_MISMATCH, "requested_variant_count must be a positive integer"
        )
    if stop_after_stage is not None and stop_after_stage not in JOURNEY_STAGES:
        raise ReelsJourneyRefusal(
            JOURNEY_STAGE_INVALID, f"stop_after_stage must be one of {JOURNEY_STAGES}"
        )

    resolved_near_dup_window = _resolve_near_duplicate_window_seconds(
        near_duplicate_window_seconds
    )

    root = _validate_and_prepare_output_root(output_root, resume=resume)
    journal_path = root / "journey_journal.json"
    input_pins = {
        "query": query.strip(),
        "seed": seed,
        "target_duration_seconds": target_duration_seconds,
        "requested_variant_count": requested_variant_count,
        "near_duplicate_window_seconds": {
            "numerator": resolved_near_dup_window.numerator,
            "denominator": resolved_near_dup_window.denominator,
        },
        "synthetic_only": True,
    }
    journal = _load_or_init_journal(
        journal_path,
        root=root,
        resume=resume,
        input_pins=input_pins,
    )

    specs = _DEFAULT_OCCURRENCE_SPECS
    spec_by_occ = {s.occurrence_id: s for s in specs}

    # -----------------------------------------------------------------------
    # Stage 1: FIXTURE_AND_MANIFEST
    # -----------------------------------------------------------------------
    provenance_path = root / "generated_fixture_provenance.json"
    manifest_path = root / "manifest.json"

    if resume and _verify_stage_artifacts("FIXTURE_AND_MANIFEST", journal, root=root):
        provenance_doc, _ = _read_canonical_json_nofollow(provenance_path, allowed_root=root)
        _verify_sources_unchanged(root, provenance_doc)
        try:
            manifest = load_multi_source_manifest(manifest_path, allowed_root=root)
        except ValueError as exc:
            raise ReelsJourneyRefusal(JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED, str(exc)) from exc
        if manifest.manifest_digest != journal.get("manifest_digest"):
            raise ReelsJourneyRefusal(
                JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED, "manifest_digest mismatch against journal"
            )
    else:
        media_dir = root / "media"
        recipes_dir = root / "recipes"
        inv_root = root / "inventory"
        media_dir.mkdir(parents=True, exist_ok=True)
        recipes_dir.mkdir(parents=True, exist_ok=True)
        inv_root.mkdir(parents=True, exist_ok=True)

        occ_provenance_rows: list[dict[str, Any]] = []
        bindings = []
        stage1_digests: dict[str, str] = {}

        for spec in specs:
            deltas = sample_deltas_from_pts(spec.pts_ticks, spec.tail_duration_ticks)
            mp4_bytes = build_mp4(
                media_timescale=spec.media_timescale,
                sample_deltas=deltas,
            )
            mp4_path = media_dir / f"{spec.name}.mp4"
            mp4_sha = _write_bytes_nofollow(mp4_path, mp4_bytes, allowed_root=root)
            stage1_digests[mp4_path.relative_to(root).as_posix()] = mp4_sha

            recipe_envelope = _build_recipe_descriptor(spec)
            recipe_path = recipes_dir / f"{spec.name}.recipe.json"
            recipe_sha = _write_canonical_json_nofollow(recipe_path, recipe_envelope, allowed_root=root)
            stage1_digests[recipe_path.relative_to(root).as_posix()] = recipe_sha

            # Validate synthetic recipe descriptor via synthetic_recipe.load_synthetic_recipe
            load_synthetic_recipe(
                (canonical_json_bytes_for(recipe_envelope) + b"\n"),
                scenario=spec.fixture_id,
            )

            policy = PolicyDecision(
                policy_decision_id=f"pol_{spec.revision_id}",
                revision_scope=(spec.revision_id,),
                purpose="DISCOVER",
                sensitivity_consent="SYNTHETIC",
                allowed_artifact_types=("source_manifest", "discovery_authorization"),
                provider_model_boundary="local_only",
                retention_class="SOURCE_REFERENCE",
                expires_at="2099-01-01T00:00:00Z",
                revocation_ref=None,
                egress_manifest_digest="a" * 64,
                decision="ALLOW",
                effective_at_use=True,
            )
            binding = inventory_source(
                mp4_path,
                inv_root / spec.revision_id,
                policy,
                occurrence_id=spec.occurrence_id,
                revision_id=spec.revision_id,
                content_id=spec.content_id,
                selected_stream_index=0,
                now=_POLICY_TIMESTAMP,
            )
            bindings.append(binding)
            occ_provenance_rows.append(
                {
                    "name": spec.name,
                    "occurrence_id": spec.occurrence_id,
                    "revision_id": spec.revision_id,
                    "content_id": spec.content_id,
                    "fixture_id": spec.fixture_id,
                    "locator": str(mp4_path),
                    "source_sha256": mp4_sha,
                    "media_timescale": spec.media_timescale,
                    "recipe_path": str(recipe_path),
                    "recipe_sha256": recipe_sha,
                }
            )

        manifest = build_multi_source_manifest(
            tuple(bindings), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
        )
        save_multi_source_manifest(manifest, manifest_path, allowed_root=root)
        _, manifest_file_sha = _read_bytes_nofollow(manifest_path, allowed_root=root)
        stage1_digests["manifest.json"] = manifest_file_sha

        provenance_doc = {
            "schema_version": JOURNEY_PROVENANCE_SCHEMA,
            "authority": "SYNTHETIC_ONLY",
            "generator": "gate3.fixturegen.build_mp4",
            "manifest_digest": manifest.manifest_digest,
            "occurrences": occ_provenance_rows,
        }
        prov_sha = _write_canonical_json_nofollow(provenance_path, provenance_doc, allowed_root=root)
        stage1_digests["generated_fixture_provenance.json"] = prov_sha

        journal["manifest_digest"] = manifest.manifest_digest
        _mark_stage_completed(journal, journal_path, "FIXTURE_AND_MANIFEST", stage1_digests, root=root)

    if stop_after_stage == "FIXTURE_AND_MANIFEST":
        return {
            "status": "PARTIAL_STOPPED",
            "stopped_after_stage": "FIXTURE_AND_MANIFEST",
            "manifest_digest": manifest.manifest_digest,
            "synthetic_only": True,
            "export_eligible": False,
        }

    # Always verify source byte immutability before proceeding past Stage 1
    _verify_sources_unchanged(root, provenance_doc)

    # -----------------------------------------------------------------------
    # Stage 2: INDEX_AND_RETRIEVE
    # -----------------------------------------------------------------------
    retrieval_path = root / "retrieval_candidates.json"
    quality_path = root / "candidate_quality_report.json"

    if resume and _verify_stage_artifacts("INDEX_AND_RETRIEVE", journal, root=root):
        ret_doc, _ = _read_canonical_json_nofollow(retrieval_path, allowed_root=root)
        candidates = tuple(
            MultiSourceRetrievalCandidate(**item) for item in ret_doc["candidates"]
        )
        generation_id = str(ret_doc["generation_id"])
        space_id = str(ret_doc["space_id"])
    else:
        admission_dir = root / "synthetic_admission"
        admission_dir.mkdir(parents=True, exist_ok=True)
        attestations: list[dict[str, Any]] = []
        authorizations: list[dict[str, Any]] = []
        for entry in manifest.entries:
            attest_file, bind_file = _synthetic_admission(entry, admission_dir)
            attest_doc, _ = _read_canonical_json_nofollow(attest_file, allowed_root=root)
            bind_doc, _ = _read_canonical_json_nofollow(bind_file, allowed_root=root)
            attestations.append(attest_doc)
            authorizations.append(bind_doc["authorization"])

        ordinals_by_locator = {
            str(root / "media" / f"{spec.name}.mp4"): spec.sample_ordinals
            for spec in specs
        }
        engine = _SyntheticContainerSemanticIndexEngine(ordinals_by_locator)
        rt = fake_runtime()
        index_root = root / "index"

        try:
            index_res = index_multi_source_manifest(
                manifest,
                index_root=index_root,
                engine=engine,
                semantic_space=rt.semantic_space,
                image_embedder=rt.image_embedder,
                authorize_source=lambda _e: True,
                synthetic_attestations=tuple(attestations),
                synthetic_authorizations=tuple(authorizations),
            )
            failed_entries = [r for r in index_res.results if r.error is not None]
            if failed_entries:
                raise ReelsJourneyRefusal(
                    JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED,
                    f"index_multi_source_manifest entry failed: {failed_entries[0].error}",
                )
            ret_res = retrieve_multi_source(
                index_root,
                manifest,
                query.strip(),
                runtime=rt,
                semantic_space=rt.semantic_space,
                engine=engine,
                top_k=50,
                allow_verified_multi_occurrence_attribution=True,
            )
        except (CorpusAdmissionError, ValueError) as exc:
            raise ReelsJourneyRefusal(JOURNEY_UNATTESTED_SOURCE_REFUSED, str(exc)) from exc

        candidates = ret_res.candidates
        generation_id = ret_res.generation_id
        space_id = ret_res.space_id

        quality_cfg = CandidateQualityConfig(
            max_per_occurrence=4,
            near_duplicate_window_seconds=resolved_near_dup_window,
            max_cluster_span_seconds=resolved_near_dup_window,
            prefer_cross_source_diversity=True,
            require_verified_stream=True,
        )
        quality_report = diversify_candidates(
            candidates,
            manifest=manifest,
            runtime=rt,
            config=quality_cfg,
            query=query.strip(),
        )

        ret_record = {
            "schema_version": "vip_fvs.reels_journey_retrieval.v1",
            "manifest_digest": manifest.manifest_digest,
            "generation_id": generation_id,
            "space_id": space_id,
            "indexed_count": len(index_res.results),
            "candidates": [asdict(c) for c in candidates],
        }
        ret_sha = _write_canonical_json_nofollow(retrieval_path, ret_record, allowed_root=root)

        qual_record = {
            **quality_report.to_record(),
            "explicit_duplicate_group_count": len(quality_report.duplicate_groups),
        }
        qual_sha = _write_canonical_json_nofollow(quality_path, qual_record, allowed_root=root)

        _mark_stage_completed(
            journal,
            journal_path,
            "INDEX_AND_RETRIEVE",
            {
                "retrieval_candidates.json": ret_sha,
                "candidate_quality_report.json": qual_sha,
            },
            root=root,
        )

    if stop_after_stage == "INDEX_AND_RETRIEVE":
        return {
            "status": "PARTIAL_STOPPED",
            "stopped_after_stage": "INDEX_AND_RETRIEVE",
            "manifest_digest": manifest.manifest_digest,
            "generation_id": generation_id,
            "synthetic_only": True,
            "export_eligible": False,
        }

    # -----------------------------------------------------------------------
    # Stage 3: TEMPORAL_REFINEMENT
    # -----------------------------------------------------------------------
    clips_path = root / "measured_clips.json"

    if resume and _verify_stage_artifacts("TEMPORAL_REFINEMENT", journal, root=root):
        clips_doc, _ = _read_canonical_json_nofollow(clips_path, allowed_root=root)
        try:
            measured_clips = tuple(
                MeasuredClipWithHandles.from_record(item) for item in clips_doc["clips"]
            )
            clip_scores = {str(k): float(v) for k, v in clips_doc["clip_scores"].items()}
        except (KeyError, TypeError, ValueError, ReelsContractError) as exc:
            raise ReelsJourneyRefusal(JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED, str(exc)) from exc
    else:
        refined_list: list[MeasuredClipWithHandles] = []
        clip_scores: dict[str, float] = {}
        for idx, cand in enumerate(candidates):
            occ_id = cand.occurrence_id or ""
            spec = spec_by_occ.get(occ_id, specs[0])
            clip_id = f"clip_{occ_id}_r{cand.row_id}_pts{cand.source_sample_pts}"
            try:
                clip = refine_clip_with_handles(
                    cand,
                    manifest_digest=manifest.manifest_digest,
                    inventory_digest=cand.inventory_digest,
                    core_pre_frames=0,
                    core_post_frames=spec.core_post_frames,
                    head_handle_frames=spec.head_handle_frames,
                    tail_handle_frames=spec.tail_handle_frames,
                    expected_timebase=(cand.source_timebase_num, cand.source_timebase_den),
                    out_of_bounds_policy="CLIP_TO_BOUNDARY",
                    require_verified_occurrence=True,
                    source_root=root / "media",
                    clip_id=clip_id,
                    attempt_id=f"journey_attempt_{idx:02d}",
                )
            except TemporalHandleRefusal as exc:
                raise ReelsJourneyRefusal(exc.code, str(exc)) from exc
            if not is_binding_eligible(clip.core_refinement_dict()) or not is_binding_eligible(
                clip.handle_refinement_dict()
            ):
                raise ReelsJourneyRefusal(
                    JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED,
                    f"refined clip {clip_id} failed Gate-3 is_binding_eligible",
                )
            refined_list.append(clip)
            clip_scores[clip_id] = float(cand.score)

        measured_clips = tuple(refined_list)
        clips_record = {
            "schema_version": "vip_fvs.reels_journey_measured_clips.v1",
            "manifest_digest": manifest.manifest_digest,
            "clip_scores": clip_scores,
            "clips": [c.to_record() for c in measured_clips],
        }
        clips_sha = _write_canonical_json_nofollow(clips_path, clips_record, allowed_root=root)
        _mark_stage_completed(
            journal,
            journal_path,
            "TEMPORAL_REFINEMENT",
            {"measured_clips.json": clips_sha},
            root=root,
        )

    if stop_after_stage == "TEMPORAL_REFINEMENT":
        return {
            "status": "PARTIAL_STOPPED",
            "stopped_after_stage": "TEMPORAL_REFINEMENT",
            "manifest_digest": manifest.manifest_digest,
            "measured_clip_count": len(measured_clips),
            "synthetic_only": True,
            "export_eligible": False,
        }

    # -----------------------------------------------------------------------
    # Stage 4: PROPOSAL_GENERATION
    # -----------------------------------------------------------------------
    proposal_path = root / "proposal_set.json"

    if resume and _verify_stage_artifacts("PROPOSAL_GENERATION", journal, root=root):
        try:
            proposal_set = load_reels_proposal_set(proposal_path, allowed_root=root)
        except ReelsProposalRefusal as exc:
            raise ReelsJourneyRefusal(JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED, str(exc)) from exc
    else:
        try:
            proposal_set = build_reels_proposal_set(
                measured_clips,
                query=query.strip(),
                seed=seed,
                requested_variant_count=requested_variant_count,
                target_duration_seconds=target_duration_seconds,
                min_distinct_occurrences=2,
                clip_scores=clip_scores,
                retrieval_candidates=candidates,
                fail_on_insufficient_diversity=True,
            )
            save_reels_proposal_set(proposal_set, proposal_path, allowed_root=root)
        except ReelsProposalRefusal as exc:
            raise ReelsJourneyRefusal(exc.code, str(exc)) from exc

        _, pset_file_sha = _read_bytes_nofollow(proposal_path, allowed_root=root)
        _mark_stage_completed(
            journal,
            journal_path,
            "PROPOSAL_GENERATION",
            {"proposal_set.json": pset_file_sha},
            root=root,
        )

    if stop_after_stage == "PROPOSAL_GENERATION":
        return {
            "status": "PARTIAL_STOPPED",
            "stopped_after_stage": "PROPOSAL_GENERATION",
            "manifest_digest": manifest.manifest_digest,
            "proposal_set_digest": proposal_set.proposal_set_digest,
            "synthetic_only": True,
            "export_eligible": False,
        }

    # -----------------------------------------------------------------------
    # Stage 5: INTERCHANGE_AND_QC_DIAGNOSTICS
    # -----------------------------------------------------------------------
    interchange_dir = root / "interchange"
    interchange_digests: dict[str, str] = {}
    otio_digests: dict[str, str] = {}
    synthetic_plan_digests: dict[str, str] = {}

    if resume and _verify_stage_artifacts("INTERCHANGE_AND_QC_DIAGNOSTICS", journal, root=root):
        for var in proposal_set.variants:
            ichg_file = interchange_dir / f"interchange_{var.variant_id}.json"
            otio_file = interchange_dir / f"otio_{var.variant_id}.otio.json"
            plan_file = interchange_dir / f"synthetic_edit_plan_{var.variant_id}.json"
            try:
                loaded_ichg = load_editable_timeline_interchange(ichg_file, allowed_root=root)
                loaded_otio = load_otio_timeline_json(
                    otio_file,
                    allowed_root=root,
                    expected_digest=loaded_ichg.interchange_digest,
                )
            except TimelineInterchangeRefusal as exc:
                raise ReelsJourneyRefusal(JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED, str(exc)) from exc
            plan_doc, plan_sha = _read_canonical_json_nofollow(plan_file, allowed_root=root)
            if (
                plan_doc.get("plan_scope") != "SYNTHETIC_FIXTURE"
                or plan_doc.get("export_eligible") is not False
                or plan_doc.get("real_authority_eligible") is not False
            ):
                raise ReelsJourneyRefusal(
                    JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED,
                    f"invalid synthetic edit plan record in {plan_file.name}",
                )
            _, otio_sha = _read_bytes_nofollow(otio_file, allowed_root=root)
            interchange_digests[var.variant_id] = loaded_otio.interchange_digest
            otio_digests[var.variant_id] = otio_sha
            synthetic_plan_digests[var.variant_id] = plan_sha
    else:
        interchange_dir.mkdir(parents=True, exist_ok=True)
        stage5_digests: dict[str, str] = {}

        for var in proposal_set.variants:
            decisions = build_synthetic_human_decisions_for_variant(
                var,
                plan_revision=1,
                principal_ref="fixture:journey_synthetic_editor",
            )
            edit_plan = bridge_variant_to_synthetic_edit_plan(
                var,
                measured_clips=measured_clips,
                decisions=decisions,
                plan_id=f"plan_{var.variant_id}",
                plan_revision=1,
            )
            plan_record = {
                "schema_version": "vip_fvs.reels_journey_synthetic_edit_plan.v1",
                "plan_id": edit_plan.plan_id,
                "plan_revision": edit_plan.plan_revision,
                "plan_scope": edit_plan.plan_scope,
                "variant_id": var.variant_id,
                "variant_digest": var.variant_digest,
                "proposal_set_digest": proposal_set.proposal_set_digest,
                "placement_count": len(edit_plan.placements),
                "decision_ids": sorted(edit_plan.pinned_decisions.keys()),
                "export_eligible": edit_plan.export_eligible,
                "real_authority_eligible": edit_plan.real_authority_eligible,
                "external_nle_import": "NOT_OBSERVED",
                "human_gold_accepted": False,
            }
            plan_file = interchange_dir / f"synthetic_edit_plan_{var.variant_id}.json"
            plan_sha = _write_canonical_json_nofollow(plan_file, plan_record, allowed_root=root)
            stage5_digests[plan_file.relative_to(root).as_posix()] = plan_sha
            synthetic_plan_digests[var.variant_id] = plan_sha

            try:
                ichg = build_editable_timeline_interchange(
                    var,
                    proposal_set_digest=proposal_set.proposal_set_digest,
                    synthetic_plan_digest=plan_sha,
                    strict_float64=True,
                    verify_with_otio_library=True,
                )
                ichg_file = interchange_dir / f"interchange_{var.variant_id}.json"
                otio_file = interchange_dir / f"otio_{var.variant_id}.otio.json"
                save_editable_timeline_interchange(ichg, ichg_file, allowed_root=root)
                save_otio_timeline_json(ichg, otio_file, allowed_root=root, strict_float64=True)

                # Verify OTIO readback round-trip
                roundtripped = load_otio_timeline_json(
                    otio_file,
                    allowed_root=root,
                    expected_digest=ichg.interchange_digest,
                    require_exact_float64=True,
                )
            except TimelineInterchangeRefusal as exc:
                raise ReelsJourneyRefusal(exc.code, str(exc)) from exc

            if roundtripped.interchange_digest != ichg.interchange_digest:
                raise ReelsJourneyRefusal(
                    JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED, "OTIO round-trip digest mismatch"
                )
            _, ichg_file_sha = _read_bytes_nofollow(ichg_file, allowed_root=root)
            _, otio_file_sha = _read_bytes_nofollow(otio_file, allowed_root=root)
            stage5_digests[ichg_file.relative_to(root).as_posix()] = ichg_file_sha
            stage5_digests[otio_file.relative_to(root).as_posix()] = otio_file_sha

            interchange_digests[var.variant_id] = ichg.interchange_digest
            otio_digests[var.variant_id] = otio_file_sha

        _mark_stage_completed(
            journal,
            journal_path,
            "INTERCHANGE_AND_QC_DIAGNOSTICS",
            stage5_digests,
            root=root,
        )

    if stop_after_stage == "INTERCHANGE_AND_QC_DIAGNOSTICS":
        return {
            "status": "PARTIAL_STOPPED",
            "stopped_after_stage": "INTERCHANGE_AND_QC_DIAGNOSTICS",
            "manifest_digest": manifest.manifest_digest,
            "proposal_set_digest": proposal_set.proposal_set_digest,
            "interchange_digests": interchange_digests,
            "synthetic_only": True,
            "export_eligible": False,
        }

    # -----------------------------------------------------------------------
    # Stage 6: JOURNEY_RECEIPT
    # -----------------------------------------------------------------------
    _verify_sources_unchanged(root, provenance_doc)
    receipt_path = root / "journey_receipt.json"

    if resume and _verify_stage_artifacts("JOURNEY_RECEIPT", journal, root=root):
        existing_receipt, _ = _read_canonical_json_nofollow(receipt_path, allowed_root=root)
        return dict(existing_receipt)

    receipt_body = {
        "schema_version": JOURNEY_RECEIPT_SCHEMA,
        "status": "COMPLETED",
        "query": query.strip(),
        "seed": seed,
        "target_duration_seconds": target_duration_seconds,
        "requested_variant_count": requested_variant_count,
        "variant_count": len(proposal_set.variants),
        "manifest_schema_version": manifest.schema_version,
        "manifest_digest": manifest.manifest_digest,
        "generation_id": generation_id,
        "space_id": space_id,
        "measured_clip_count": len(measured_clips),
        "proposal_set_id": proposal_set.proposal_set_id,
        "proposal_set_digest": proposal_set.proposal_set_digest,
        "variant_ids": [v.variant_id for v in proposal_set.variants],
        "interchange_digests": interchange_digests,
        "otio_digests": otio_digests,
        "synthetic_edit_plan_digests": synthetic_plan_digests,
        "completed_stages": list(JOURNEY_STAGES),
        "source_bytes_unchanged": True,
        "synthetic_only": True,
        "export_eligible": False,
        "real_authority_eligible": False,
        "human_gold_accepted": False,
        "external_nle_import": "NOT_OBSERVED",
    }
    receipt_digest = canonical_json_digest(receipt_body)
    receipt = {**receipt_body, "receipt_digest": receipt_digest}
    receipt_file_sha = _write_canonical_json_nofollow(receipt_path, receipt, allowed_root=root)
    _mark_stage_completed(
        journal,
        journal_path,
        "JOURNEY_RECEIPT",
        {"journey_receipt.json": receipt_file_sha},
        root=root,
    )
    return receipt


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run or resume the generated-only multi-source Reels rough-cut operator journey",
    )
    parser.add_argument("--output-root", required=True, help="Absolute output directory for journey artifacts")
    parser.add_argument(
        "--query",
        default="ballet rehearsal spin performance",
        help="Natural-language query for the synthetic multi-source run",
    )
    parser.add_argument("--seed", type=int, default=42, help="Deterministic integer seed")
    parser.add_argument(
        "--target-duration-seconds",
        type=int,
        default=30,
        help="Nonbinding target Reel duration in seconds",
    )
    parser.add_argument(
        "--requested-variant-count",
        type=int,
        default=5,
        help="Number of materially distinct proposal variants to generate",
    )
    parser.add_argument(
        "--near-duplicate-window-seconds",
        default=None,
        help=(
            "Optional non-negative rational/decimal temporal near-duplicate window in seconds "
            f"(defaults to model_space.SAMPLING_INTERVAL_SECONDS={model_space.SAMPLING_INTERVAL_SECONDS})"
        ),
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume or verify an existing journey from journey_journal.json",
    )
    parser.add_argument(
        "--stop-after-stage",
        choices=JOURNEY_STAGES,
        default=None,
        help="Optional stage checkpoint at which to stop for restart/recovery testing",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        result = run_generated_reels_journey(
            output_root=args.output_root,
            query=args.query,
            seed=args.seed,
            target_duration_seconds=args.target_duration_seconds,
            requested_variant_count=args.requested_variant_count,
            near_duplicate_window_seconds=args.near_duplicate_window_seconds,
            resume=bool(args.resume),
            stop_after_stage=args.stop_after_stage,
        )
    except ReelsJourneyRefusal as exc:
        print(
            json.dumps(
                {"status": "REFUSED", "error": exc.code, "detail": str(exc)},
                sort_keys=True,
                separators=(",", ":"),
            )
        )
        return 1
    except Exception as exc:  # noqa: BLE001
        code = str(exc)
        if re.fullmatch(r"[A-Z][A-Z0-9_:-]{0,119}", code) is None:
            code = "JOURNEY_EXECUTION_FAILED"
        print(
            json.dumps(
                {"status": "REFUSED", "error": code, "detail": str(exc)},
                sort_keys=True,
                separators=(",", ":"),
            )
        )
        return 1
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


__all__ = [
    "JOURNEY_ARTIFACT_CORRUPT_OR_TAMPERED",
    "JOURNEY_INPUT_PIN_MISMATCH",
    "JOURNEY_JOURNAL_SCHEMA",
    "JOURNEY_PATH_UNSAFE",
    "JOURNEY_PROVENANCE_SCHEMA",
    "JOURNEY_RECEIPT_SCHEMA",
    "JOURNEY_SOURCE_MUTATED_OR_MISSING",
    "JOURNEY_STAGES",
    "JOURNEY_STAGE_INVALID",
    "JOURNEY_UNATTESTED_SOURCE_REFUSED",
    "ReelsJourneyRefusal",
    "main",
    "run_generated_reels_journey",
]


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
