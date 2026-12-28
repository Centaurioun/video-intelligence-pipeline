"""Connection-scoped SQLite metadata, manifest loading, and file-identity helpers."""
from __future__ import annotations

import json
import os
import sqlite3
import stat
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.storage import (
    GenerationPaths,
    connect_db,
    load_manifest,
    validate_manifest_compatibility,
)

if TYPE_CHECKING:
    from persistent_local_index.search import (
        LocatedSampleMeta,
        LocatedSearchHit,
        SampleMeta,
        SearchHit,
    )

FileIdentity = tuple[int, int, int, int]


def _search_mod():
    import persistent_local_index.search as search_mod

    return search_mod


@dataclass(frozen=True)
class SessionDbContext:
    """Pinned read-only SQLite connection and generation geometry."""

    conn: sqlite3.Connection
    generation: GenerationPaths
    committed_rows: int
    immutable: bool = False


@dataclass(frozen=True)
class PinnedFileIdentities:
    """Pinned file identities for staleness detection."""

    manifest: FileIdentity | None
    database: FileIdentity | None
    database_wal: FileIdentity | None
    vectors: FileIdentity | None


def _execute_in_readonly_tx(
    conn: sqlite3.Connection, immutable: bool, callback: Callable[[], Any]
) -> Any:
    in_tx = False
    try:
        if not immutable:
            conn.execute("BEGIN")
            in_tx = True
        return callback()
    finally:
        if in_tx:
            _rollback_quietly(conn)


def _rollback_quietly(conn: sqlite3.Connection) -> None:
    try:
        conn.execute("ROLLBACK")
    except sqlite3.Error:
        pass


def _fetch_sample_metadata_from_conn(
    ctx: SessionDbContext,
    row_ids: Sequence[int],
) -> dict[int, SampleMeta]:
    wanted = sorted(
        {int(row_id) for row_id in row_ids if 0 <= int(row_id) < ctx.committed_rows}
    )
    if not wanted:
        return {}
    search_mod = _search_mod()

    def _read_rows() -> list[sqlite3.Row]:
        rows: list[sqlite3.Row] = []
        for offset in range(0, len(wanted), 500):
            batch = wanted[offset : offset + 500]
            placeholders = ",".join("?" * len(batch))
            rows.extend(
                ctx.conn.execute(
                    search_mod._ROW_METADATA_SQL.format(placeholders=placeholders),
                    (ctx.committed_rows, *batch),
                ).fetchall()
            )
        return rows

    rows = _execute_in_readonly_tx(ctx.conn, ctx.immutable, _read_rows)
    return {
        int(row["row_id"]): search_mod._sample_meta_from_row(ctx.generation, row)
        for row in rows
    }


def _valid_located_row_ids(row_ids: Sequence[int], committed_rows: int) -> list[int]:
    if type(committed_rows) is not int or committed_rows < 0:
        raise ValueError(f"INVALID_COMMITTED_ROWS:{committed_rows}")
    return sorted(
        {
            int(row_id)
            for row_id in row_ids
            if type(row_id) is int and 0 <= row_id < committed_rows
        }
    )


def _fetch_located_sample_metadata_from_conn(
    ctx: SessionDbContext,
    row_ids: Sequence[int],
) -> dict[int, LocatedSampleMeta]:
    wanted = _valid_located_row_ids(row_ids, ctx.committed_rows)
    if not wanted:
        return {}
    search_mod = _search_mod()

    def _read_located() -> dict[int, LocatedSampleMeta]:
        rows = search_mod._read_located_rows(ctx.conn, wanted, ctx.committed_rows)
        locations_by_sha = search_mod._locations_by_digest(ctx.conn, rows)
        return {
            int(row["row_id"]): search_mod._located_sample_meta_from_row(
                ctx.generation, row, ctx.committed_rows, locations_by_sha
            )
            for row in rows
        }

    return _execute_in_readonly_tx(ctx.conn, ctx.immutable, _read_located)


def _load_active_row_mask_from_conn(
    conn: sqlite3.Connection, committed_rows: int
) -> np.ndarray:
    mask = np.zeros(committed_rows, dtype=bool)
    if committed_rows == 0:
        return mask
    rows = conn.execute(
        "SELECT row_id FROM samples WHERE row_id < ? AND active=1",
        (committed_rows,),
    ).fetchall()
    if rows:
        mask[np.fromiter((int(row[0]) for row in rows), dtype=np.int64, count=len(rows))] = True
    return mask


def _validate_regular_single_link_stat(
    info: os.stat_result, path: Path, code: str
) -> os.stat_result:
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"INDEX_NOT_REGULAR:{code}:{path}")
    if info.st_nlink != 1:
        raise ValueError(f"INDEX_HARDLINK_REFUSED:{code}:{path}")
    return info


def _stat_optional_regular_single_link(path: Path, code: str) -> os.stat_result | None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc
    return _validate_regular_single_link_stat(info, path, code)


def _stat_unguarded(path: Path, *, required: bool, code: str) -> os.stat_result | None:
    try:
        return path.stat()
    except FileNotFoundError as exc:
        if required:
            raise ValueError(f"INDEX_FILE_MISSING:{code}:{path}") from exc
        return None
    except OSError as exc:
        raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc


def _capture_file_identity(
    path: Path, *, guarded: bool, required: bool, code: str
) -> FileIdentity | None:
    if guarded:
        if required:
            info = _search_mod()._assert_regular_single_link(path, code)
        else:
            info = _stat_optional_regular_single_link(path, code)
    else:
        info = _stat_unguarded(path, required=required, code=code)
    if info is None:
        return None
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


def _close_quietly(resource: Any) -> None:
    if resource is None:
        return
    try:
        resource.close()
    except Exception:
        pass


def _is_valid_regular_single_link(info: os.stat_result) -> bool:
    return (
        not stat.S_ISLNK(info.st_mode)
        and stat.S_ISREG(info.st_mode)
        and info.st_nlink == 1
    )


def _load_manifest_standard(
    index_root: Path, live_spec: GenerationSpec, generation: GenerationPaths
) -> tuple[dict[str, Any], FileIdentity | None]:
    if not generation.manifest.is_file():
        _search_mod()._raise_if_sibling_space_conflicts(index_root, live_spec)
        raise ValueError(f"MANIFEST_MISSING:{generation.manifest}")
    manifest = load_manifest(generation.manifest)
    manifest_id = _capture_file_identity(
        generation.manifest, guarded=False, required=True, code="MANIFEST"
    )
    validate_manifest_compatibility(manifest, live_spec)
    return manifest, manifest_id


def _load_manifest_located(
    index_root: Path, live_spec: GenerationSpec, generation: GenerationPaths
) -> tuple[dict[str, Any], FileIdentity | None]:
    search_mod = _search_mod()
    try:
        info = generation.manifest.lstat()
    except FileNotFoundError as exc:
        search_mod._raise_if_sibling_space_conflicts_guarded(index_root, live_spec)
        raise ValueError(f"MANIFEST_MISSING:{generation.manifest}") from exc
    if not _is_valid_regular_single_link(info):
        raise ValueError(f"INDEX_LINK_REFUSED:MANIFEST:{generation.manifest}")
    with search_mod._open_readonly_binary_nofollow(generation.manifest, "MANIFEST") as fh:
        manifest = json.loads(fh.read().decode("utf-8"))
    manifest_id = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
    validate_manifest_compatibility(manifest, live_spec)
    return manifest, manifest_id


def _open_readonly_db(
    generation: GenerationPaths, *, located: bool, immutable: bool
) -> sqlite3.Connection:
    if located:
        return _search_mod()._connect_db_ro_guarded(generation, immutable=immutable)
    conn = connect_db(generation, readonly=True, immutable=immutable)
    conn.execute("PRAGMA query_only=ON")
    return conn


def _open_readonly_vectors(generation: GenerationPaths, *, located: bool):
    if located:
        return _search_mod()._open_readonly_binary_nofollow(generation.vectors, "VECTORS")
    return generation.vectors.open("rb")


def _file_identity_checks(
    generation: GenerationPaths,
    identities: PinnedFileIdentities,
    *,
    vectors_required: bool,
) -> tuple[tuple[Any, ...], ...]:
    return (
        (generation.manifest, True, "MANIFEST", identities.manifest, "MANIFEST_CHANGED"),
        (generation.database, True, "DATABASE", identities.database, "DATABASE_CHANGED"),
        (
            Path(f"{generation.database}-wal"),
            False,
            "DATABASE_WAL",
            identities.database_wal,
            "DATABASE_WAL_CHANGED",
        ),
        (
            generation.vectors,
            vectors_required,
            "VECTORS",
            identities.vectors,
            "VECTORS_CHANGED",
        ),
    )


def _build_located_hit(query_text: str, hit: Any) -> LocatedSearchHit:
    return _search_mod().LocatedSearchHit(
        query=query_text,
        rank=hit.rank,
        score=hit.score,
        row_id=hit.row_id,
        source_path=hit.source_path,
        registered_locations=hit.registered_locations,
        source_sha256=hit.source_sha256,
        pts=hit.pts,
        timebase_num=hit.timebase_num,
        timebase_den=hit.timebase_den,
        timestamp_human=hit.timestamp_human,
        thumbnail_path=hit.thumbnail_path,
        thumbnail_status=hit.thumbnail_status,
        stream_index=hit.stream_index,
    )


def _build_standard_hit(query_text: str, hit: Any) -> SearchHit:
    return _search_mod().SearchHit(
        query=query_text,
        rank=hit.rank,
        score=hit.score,
        row_id=hit.row_id,
        source_path=hit.source_path,
        source_sha256=hit.source_sha256,
        pts=hit.pts,
        timebase_num=hit.timebase_num,
        timebase_den=hit.timebase_den,
        timestamp_human=hit.timestamp_human,
        thumbnail_path=hit.thumbnail_path,
        thumbnail_status=hit.thumbnail_status,
        stream_index=hit.stream_index,
    )
