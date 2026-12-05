"""Hardened loopback HTTP visual workbench server (127.0.0.1 only)."""
from __future__ import annotations

from collections import deque
from contextlib import closing
from dataclasses import asdict
from datetime import datetime, timezone
import hmac
import html
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import secrets
import sqlite3
import stat
import threading
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from dataset_workbench.blind_prompt import render_blind_prompt
from dataset_workbench.contact_sheet import (
    build_contact_sheet,
    build_session_permuted_sheets,
)
from dataset_workbench.dedup import cluster_duplicates
from dataset_workbench.export_eg2 import (
    export_silver_bundle,
    load_workspace_profile,
    serialize_domain_profile,
)
from dataset_workbench.followup import export_blind_fullres_followup
from dataset_workbench.gallery import (
    VALID_RIGHTS_FILTER_KEYS,
    rebuild_fts_index,
    search_gallery,
)
from dataset_workbench.profiles import DomainProfile, load_domain_profile
from dataset_workbench.review_ingest import ReviewValidationError, import_review_response
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.vault import ingest_folder, update_asset_rights

MAX_JSON_BODY_BYTES = 10 * 1024 * 1024  # 10 MiB
MAX_REQUEST_LOG_ENTRIES = 2000
CSP_POLICY = "default-src 'self'; script-src 'self'; img-src 'self'"

_INTENSITY_SESSIONS: dict[str, tuple[str, ...]] = {
    "1+1": ("chatgpt_s1", "gemini_s1"),
    "3+3": (
        "chatgpt_s1",
        "chatgpt_s2",
        "chatgpt_s3",
        "gemini_s1",
        "gemini_s2",
        "gemini_s3",
    ),
    "5+5": (
        "chatgpt_s1",
        "chatgpt_s2",
        "chatgpt_s3",
        "chatgpt_s4",
        "chatgpt_s5",
        "gemini_s1",
        "gemini_s2",
        "gemini_s3",
        "gemini_s4",
        "gemini_s5",
    ),
}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_profile(db: sqlite3.Connection) -> DomainProfile:
    try:
        return load_workspace_profile(db)
    except ValueError:
        profile = load_domain_profile("ballet_v2")
        with db:
            db.execute(
                """
                INSERT INTO domain_profiles (
                    profile_id, profile_version, profile_sha256, profile_json, created_at
                ) VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(profile_id) DO NOTHING
                """,
                (
                    profile.profile_id,
                    profile.profile_version,
                    profile.profile_sha256,
                    serialize_domain_profile(profile),
                    _utc_now_iso(),
                ),
            )
        return profile


def _read_contained_nofollow(root_dir: Path, rel_parts: tuple[str, ...]) -> bytes:
    if not rel_parts:
        raise FileNotFoundError("EMPTY_MEDIA_PATH")
    for part in rel_parts:
        if not part or part in {".", ".."} or "/" in part or "\\" in part or "\x00" in part:
            raise PermissionError("INVALID_PATH_COMPONENT")

    cur = root_dir.resolve()
    for part in rel_parts:
        cur = cur / part
        try:
            st = os.lstat(cur)
        except FileNotFoundError as exc:
            raise FileNotFoundError(str(cur)) from exc
        if stat.S_ISLNK(st.st_mode):
            raise PermissionError(f"SYMLINK_REJECTED:{part}")

    if not cur.resolve().is_relative_to(root_dir.resolve()):
        raise PermissionError("PATH_ESCAPE_REJECTED")

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(cur, flags)
    except FileNotFoundError as exc:
        raise FileNotFoundError(str(cur)) from exc
    except OSError as exc:
        raise PermissionError(f"OPEN_REJECTED:{exc}") from exc
    try:
        st_fd = os.fstat(fd)
        if not stat.S_ISREG(st_fd.st_mode):
            raise PermissionError("NOT_A_REGULAR_FILE")
        with os.fdopen(fd, "rb") as handle:
            fd = -1
            return handle.read()
    finally:
        if fd >= 0:
            os.close(fd)


def _parse_optional_bool(raw: str | None) -> bool | None:
    if raw is None or raw == "":
        return None
    val = raw.strip().lower()
    if val in {"true", "1", "yes"}:
        return True
    if val in {"false", "0", "no"}:
        return False
    raise ValueError(f"INVALID_BOOL_QUERY_PARAM:{raw!r}")


def _collect_dedup_clusters(db: sqlite3.Connection) -> dict[str, Any]:
    rows = db.execute(
        """
        SELECT asset_id, original_filename, thumb_relpath, group_id,
               performer_group_id, dup_cluster_id, phash_hex, dhash_hex
        FROM assets
        ORDER BY asset_id ASC
        """
    ).fetchall()
    by_cluster: dict[str, list[dict[str, Any]]] = {}
    unclustered = 0
    for (
        asset_id,
        orig_fname,
        thumb_rel,
        group_id,
        perf_group_id,
        dup_cid,
        phash_hex,
        dhash_hex,
    ) in rows:
        key = str(dup_cid) if dup_cid else f"unclustered_{asset_id}"
        if not dup_cid:
            unclustered += 1
        by_cluster.setdefault(key, []).append(
            {
                "asset_id": str(asset_id),
                "original_filename": str(orig_fname),
                "media_thumb_url": f"/media/thumbs/{Path(str(thumb_rel)).name}" if thumb_rel else None,
                "group_id": str(group_id),
                "performer_group_id": str(perf_group_id),
                "phash_hex": str(phash_hex) if phash_hex else None,
                "dhash_hex": str(dhash_hex) if dhash_hex else None,
            }
        )

    clusters = [
        {
            "dup_cluster_id": cid,
            "member_count": len(members),
            "is_duplicate_cluster": len(members) > 1,
            "asset_ids": [m["asset_id"] for m in members],
            "members": members,
        }
        for cid, members in by_cluster.items()
    ]
    clusters.sort(key=lambda c: (-c["member_count"], c["dup_cluster_id"]))
    duplicate_clusters = sum(1 for c in clusters if c["is_duplicate_cluster"])
    redundant_assets = sum(c["member_count"] - 1 for c in clusters if c["is_duplicate_cluster"])
    return {
        "total_assets": len(rows),
        "unique_clusters": len(clusters),
        "duplicate_clusters": duplicate_clusters,
        "redundant_assets": redundant_assets,
        "unclustered_assets": unclustered,
        "clusters": clusters,
    }


def _sheet_to_dict(sheet: Any) -> dict[str, Any]:
    return {
        "sheet_id": sheet.sheet_id,
        "profile_id": sheet.profile_id,
        "profile_sha256": sheet.profile_sha256,
        "grid_size": sheet.grid_size,
        "presentation_seed": sheet.presentation_seed,
        "session_variant_id": getattr(sheet, "session_variant_id", None),
        "image_relpath": sheet.image_relpath,
        "media_sheet_url": f"/media/sheets/{Path(sheet.image_relpath).name}",
        "sheet_sha256": sheet.sheet_sha256,
        "warnings": list(getattr(sheet, "warnings", ())),
        "tiles": [asdict(t) for t in sheet.tiles],
    }


class WorkbenchHTTPServer(ThreadingHTTPServer):
    """Thread-per-request loopback HTTP server with serialized SQLite writes."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, workspace_dir: Path, *, host: str = "127.0.0.1", port: int = 0) -> None:
        if host != "127.0.0.1":
            raise ValueError(f"LOOPBACK_HOST_ONLY: expected '127.0.0.1', got {host!r}")
        self.workspace_dir = Path(workspace_dir).resolve()
        self.static_dir = (Path(__file__).resolve().parent / "static").resolve()
        self.session_token = secrets.token_urlsafe(32)
        self.write_lock = threading.Lock()
        self._log_lock = threading.Lock()
        self._request_log: deque[dict[str, Any]] = deque(maxlen=MAX_REQUEST_LOG_ENTRIES)
        with closing(open_workspace_db(self.workspace_dir)):
            pass
        super().__init__((host, int(port)), WorkbenchRequestHandler)
        self.bound_port = int(self.server_address[1])

    def record_request(self, method: str, path: str, status: int) -> None:
        with self._log_lock:
            self._request_log.append(
                {
                    "method": method,
                    "path": path,
                    "status": int(status),
                    "timestamp": _utc_now_iso(),
                }
            )

    @property
    def request_log(self) -> list[dict[str, Any]]:
        with self._log_lock:
            return list(self._request_log)


class WorkbenchRequestHandler(BaseHTTPRequestHandler):
    """Security-hardened HTTP handler for the Dataset Workbench UI and APIs."""

    server: WorkbenchHTTPServer

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def log_request(self, code: int | str = "-", size: int | str = "-") -> None:
        try:
            status = int(code)
        except (TypeError, ValueError):
            status = 0
        raw_path = getattr(self, "path", "") or ""
        clean_path = urlparse(raw_path).path
        self.server.record_request(getattr(self, "command", "") or "", clean_path, status)

    def _send_security_headers(self, *, csp: str | None = None) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        if csp:
            self.send_header("Content-Security-Policy", csp)

    def _send_json(self, status: int, payload: Any) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self._send_security_headers()
        self.end_headers()
        self.wfile.write(raw)

    def _send_bytes(
        self,
        status: int,
        data: bytes,
        *,
        content_type: str,
        csp: str | None = None,
        set_cookie: str | None = None,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        if set_cookie:
            self.send_header("Set-Cookie", set_cookie)
        self._send_security_headers(csp=csp)
        self.end_headers()
        self.wfile.write(data)

    def _send_empty(self, status: int) -> None:
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self._send_security_headers()
        self.end_headers()

    def _validate_host_and_origin(self) -> bool:
        expected_host = f"127.0.0.1:{self.server.bound_port}"
        host_hdr = self.headers.get("Host", "")
        if host_hdr != expected_host:
            self._send_json(403, {"error": "FORBIDDEN_HOST"})
            return False

        origin_hdr = self.headers.get("Origin")
        if origin_hdr is not None and origin_hdr != f"http://{expected_host}":
            self._send_json(403, {"error": "FORBIDDEN_ORIGIN"})
            return False

        fetch_site = self.headers.get("Sec-Fetch-Site")
        if fetch_site is not None and fetch_site not in {"same-origin", "none"}:
            self._send_json(403, {"error": "FORBIDDEN_FETCH_SITE"})
            return False

        return True

    def _require_api_token(self) -> bool:
        supplied = self.headers.get("X-Workbench-Token", "")
        if not supplied or not hmac.compare_digest(supplied, self.server.session_token):
            self._send_json(403, {"error": "INVALID_WORKBENCH_TOKEN"})
            return False
        return True

    def _require_media_cookie(self) -> bool:
        cookie_hdr = self.headers.get("Cookie", "")
        if not cookie_hdr:
            self._send_json(403, {"error": "MISSING_MEDIA_COOKIE"})
            return False
        jar = SimpleCookie()
        try:
            jar.load(cookie_hdr)
        except Exception:
            self._send_json(403, {"error": "INVALID_MEDIA_COOKIE"})
            return False
        morsel = jar.get("wb_session")
        if morsel is None or not hmac.compare_digest(morsel.value, self.server.session_token):
            self._send_json(403, {"error": "INVALID_MEDIA_COOKIE"})
            return False
        return True

    def _read_json_body(self) -> dict[str, Any] | None:
        raw_len = self.headers.get("Content-Length")
        if raw_len is None:
            self._send_json(411, {"error": "CONTENT_LENGTH_REQUIRED"})
            return None
        try:
            length = int(raw_len)
        except ValueError:
            self._send_json(400, {"error": "INVALID_CONTENT_LENGTH"})
            return None
        if length < 0:
            self._send_json(400, {"error": "INVALID_CONTENT_LENGTH"})
            return None
        if length > MAX_JSON_BODY_BYTES:
            self._send_json(413, {"error": "PAYLOAD_TOO_LARGE"})
            return None
        raw_bytes = self.rfile.read(length)
        if len(raw_bytes) > MAX_JSON_BODY_BYTES:
            self._send_json(413, {"error": "PAYLOAD_TOO_LARGE"})
            return None
        if not raw_bytes:
            return {}
        try:
            parsed = json.loads(raw_bytes.decode("utf-8"))
        except Exception as exc:
            self._send_json(400, {"error": f"INVALID_JSON:{exc}"})
            return None
        if not isinstance(parsed, dict):
            self._send_json(400, {"error": "JSON_OBJECT_REQUIRED"})
            return None
        return parsed

    def do_OPTIONS(self) -> None:
        if not self._validate_host_and_origin():
            return
        self._send_json(405, {"error": "METHOD_NOT_ALLOWED"})

    def do_GET(self) -> None:
        if not self._validate_host_and_origin():
            return
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            self._handle_index()
            return
        if path == "/favicon.ico":
            self._send_empty(204)
            return
        if path.startswith("/static/"):
            self._handle_static(path[len("/static/") :])
            return
        if path.startswith("/media/"):
            if not self._require_media_cookie():
                return
            self._handle_media(path[len("/media/") :])
            return
        if path.startswith("/api/"):
            if not self._require_api_token():
                return
            self._handle_api_get(path, parse_qs(parsed.query))
            return

        self._send_json(404, {"error": "NOT_FOUND"})

    def do_POST(self) -> None:
        if not self._validate_host_and_origin():
            return
        parsed = urlparse(self.path)
        path = parsed.path
        if not path.startswith("/api/"):
            self._send_json(404, {"error": "NOT_FOUND"})
            return
        if not self._require_api_token():
            return
        body = self._read_json_body()
        if body is None:
            return
        self._handle_api_post(path, body)

    def do_PATCH(self) -> None:
        if not self._validate_host_and_origin():
            return
        parsed = urlparse(self.path)
        path = parsed.path
        if not path.startswith("/api/"):
            self._send_json(404, {"error": "NOT_FOUND"})
            return
        if not self._require_api_token():
            return
        if path != "/api/rights":
            self._send_json(405, {"error": "METHOD_NOT_ALLOWED"})
            return
        body = self._read_json_body()
        if body is None:
            return
        self._handle_api_post(path, body)

    def do_PUT(self) -> None:
        if not self._validate_host_and_origin():
            return
        if urlparse(self.path).path.startswith("/api/") and not self._require_api_token():
            return
        self._send_json(405, {"error": "METHOD_NOT_ALLOWED"})

    def do_DELETE(self) -> None:
        if not self._validate_host_and_origin():
            return
        if urlparse(self.path).path.startswith("/api/") and not self._require_api_token():
            return
        self._send_json(405, {"error": "METHOD_NOT_ALLOWED"})

    def _handle_index(self) -> None:
        index_bytes = _read_contained_nofollow(self.server.static_dir, ("index.html",))
        raw_html = index_bytes.decode("utf-8")
        meta_tag = f'<meta name="workbench-token" content="{html.escape(self.server.session_token, quote=True)}">'
        if "</head>" in raw_html:
            rendered = raw_html.replace("</head>", f"  {meta_tag}\n</head>", 1)
        else:
            rendered = meta_tag + "\n" + raw_html
        self._send_bytes(
            200,
            rendered.encode("utf-8"),
            content_type="text/html; charset=utf-8",
            csp=CSP_POLICY,
            set_cookie=f"wb_session={self.server.session_token}; HttpOnly; SameSite=Strict; Path=/media/",
        )

    def _handle_static(self, rel_raw: str) -> None:
        rel_clean = unquote(rel_raw)
        if "\\" in rel_clean or "\x00" in rel_clean or ".." in rel_clean.split("/"):
            self._send_json(403, {"error": "FORBIDDEN_STATIC_PATH"})
            return
        if rel_clean not in {"styles.css", "app.js"}:
            self._send_json(404, {"error": "STATIC_NOT_FOUND"})
            return
        try:
            data = _read_contained_nofollow(self.server.static_dir, (rel_clean,))
        except FileNotFoundError:
            self._send_json(404, {"error": "STATIC_NOT_FOUND"})
            return
        except PermissionError as exc:
            self._send_json(403, {"error": str(exc)})
            return
        ctype = (
            "text/css; charset=utf-8"
            if rel_clean.endswith(".css")
            else "application/javascript; charset=utf-8"
        )
        self._send_bytes(200, data, content_type=ctype)

    def _handle_media(self, rel_raw: str) -> None:
        decoded = unquote(rel_raw)
        if "\\" in decoded or "\x00" in decoded or ".." in decoded.split("/"):
            self._send_json(403, {"error": "FORBIDDEN_MEDIA_PATH"})
            return
        parts = tuple(p for p in decoded.split("/") if p != "")
        if len(parts) != 2:
            self._send_json(403, {"error": "FORBIDDEN_MEDIA_PATH"})
            return
        bucket, filename = parts
        ws = self.server.workspace_dir
        if bucket in {"thumbs", "sheets"}:
            subdir = ws / "cache" / bucket
        elif bucket == "followups":
            if not filename.lower().endswith(".png"):
                self._send_json(403, {"error": "FORBIDDEN_MEDIA_PATH"})
                return
            subdir = ws / "exports" / "followups"
        elif bucket == "originals":
            subdir = ws / "vault" / "originals"
        else:
            self._send_json(403, {"error": "FORBIDDEN_MEDIA_PATH"})
            return

        try:
            data = _read_contained_nofollow(subdir, (filename,))
        except FileNotFoundError:
            self._send_json(404, {"error": "MEDIA_NOT_FOUND"})
            return
        except PermissionError as exc:
            self._send_json(403, {"error": str(exc)})
            return
        mime, _ = mimetypes.guess_type(filename)
        self._send_bytes(200, data, content_type=mime or "application/octet-stream")

    def _query_gallery_payload(
        self,
        db: sqlite3.Connection,
        query: dict[str, list[str]],
    ) -> dict[str, Any]:
        profile = _ensure_profile(db)
        q = (query.get("q", [""])[0] or "").strip()
        consensus_status = (query.get("consensus_status", [""])[0] or "").strip() or None
        dup_cluster_id = (query.get("dup_cluster_id", [""])[0] or "").strip() or None
        split = (query.get("split", [""])[0] or "").strip() or None

        limit_raw = (query.get("limit", ["100"])[0] or "100").strip()
        offset_raw = (query.get("offset", ["0"])[0] or "0").strip()
        try:
            limit = max(1, min(500, int(limit_raw)))
            offset = max(0, int(offset_raw))
        except ValueError as exc:
            raise ValueError(f"INVALID_PAGINATION:{exc}") from exc

        rights_filter: dict[str, bool] = {}
        for rkey in sorted(VALID_RIGHTS_FILTER_KEYS):
            raw_val = query.get(rkey, [None])[0]
            parsed_bool = _parse_optional_bool(raw_val)
            if parsed_bool is not None:
                rights_filter[rkey] = parsed_bool

        page = search_gallery(
            db,
            profile,
            query=q,
            consensus_status=consensus_status,
            rights_filter=rights_filter or None,
            dup_cluster_id=dup_cluster_id,
            split=split,
            limit=limit,
            offset=offset,
        )

        # Fetch vault relpath & lineage metadata for local inspector (read-only)
        extra_by_id: dict[str, tuple[str, str, str, str, int]] = {}
        if page.items:
            placeholders = ",".join("?" for _ in page.items)
            extra_rows = db.execute(
                f"""
                SELECT asset_id, original_relpath_vault, source_id, group_id,
                       performer_group_id, has_burned_in_text_overlay
                FROM assets
                WHERE asset_id IN ({placeholders})
                """,
                tuple(item.asset_id for item in page.items),
            ).fetchall()
            for aid, rel_vault, src_id, grp_id, pgrp_id, overlay in extra_rows:
                extra_by_id[str(aid)] = (
                    str(rel_vault),
                    str(src_id),
                    str(grp_id),
                    str(pgrp_id),
                    int(overlay or 0),
                )

        serialized_items: list[dict[str, Any]] = []
        for item in page.items:
            rel_vault, src_id, grp_id, pgrp_id, overlay = extra_by_id.get(
                item.asset_id, ("", "", "", "", 0)
            )
            serialized_items.append(
                {
                    "asset_id": item.asset_id,
                    "original_filename": item.original_filename,
                    "thumb_relpath": item.thumb_relpath,
                    "media_thumb_url": (
                        f"/media/thumbs/{Path(item.thumb_relpath).name}"
                        if item.thumb_relpath
                        else None
                    ),
                    "media_fullres_url": (
                        f"/media/originals/{Path(rel_vault).name}" if rel_vault else None
                    ),
                    "width": item.width,
                    "height": item.height,
                    "source_domain": item.source_domain,
                    "source_id": src_id,
                    "group_id": grp_id,
                    "performer_group_id": pgrp_id,
                    "dup_cluster_id": item.dup_cluster_id,
                    "split_name": item.split_name,
                    "consensus_status": item.consensus_status,
                    "tagged_concepts": list(item.tagged_concepts),
                    "has_burned_in_text_overlay": bool(overlay),
                    "bm25_score": item.bm25_score,
                    "rights": dict(item.rights),
                }
            )

        return {
            "items": serialized_items,
            "assets": serialized_items,
            "total_count": page.total_count,
            "limit": page.limit,
            "offset": page.offset,
            "query": page.query,
            "normalized_query": page.normalized_query,
            "ambiguous_term_warnings": list(page.ambiguous_term_warnings),
            "profile_id": profile.profile_id,
            "profile_version": profile.profile_version,
        }

    def _handle_api_get(self, path: str, query: dict[str, list[str]]) -> None:
        ws = self.server.workspace_dir
        try:
            with closing(open_workspace_db(ws)) as db:
                if path == "/api/health":
                    profile = _ensure_profile(db)
                    self._send_json(
                        200,
                        {
                            "status": "ok",
                            "workspace": str(ws),
                            "profile_id": profile.profile_id,
                            "profile_version": profile.profile_version,
                        },
                    )
                    return

                if path in {"/api/assets", "/api/gallery"}:
                    payload = self._query_gallery_payload(db, query)
                    self._send_json(200, payload)
                    return

                if path == "/api/dedup":
                    self._send_json(200, _collect_dedup_clusters(db))
                    return

                if path == "/api/sheets":
                    sheet_rows = db.execute(
                        """
                        SELECT sheet_id, profile_id, profile_sha256, grid_size,
                               presentation_seed, session_variant_id, image_relpath,
                               sheet_sha256, prompt_sha256, created_at
                        FROM contact_sheets
                        ORDER BY created_at DESC, rowid DESC
                        """
                    ).fetchall()
                    sheets = []
                    for srow in sheet_rows:
                        sid = str(srow[0])
                        tiles = db.execute(
                            """
                            SELECT slot_id, tile_index, asset_id, low_source_resolution
                            FROM contact_sheet_tiles
                            WHERE sheet_id = ?
                            ORDER BY tile_index ASC
                            """,
                            (sid,),
                        ).fetchall()
                        sheets.append(
                            {
                                "sheet_id": sid,
                                "profile_id": str(srow[1]),
                                "profile_sha256": str(srow[2]),
                                "grid_size": int(srow[3]),
                                "presentation_seed": srow[4],
                                "session_variant_id": srow[5],
                                "image_relpath": str(srow[6]),
                                "media_sheet_url": f"/media/sheets/{Path(str(srow[6])).name}",
                                "sheet_sha256": str(srow[7]),
                                "prompt_sha256": srow[8],
                                "created_at": str(srow[9]),
                                "tiles": [
                                    {
                                        "slot_id": str(t[0]),
                                        "tile_index": int(t[1]),
                                        "asset_id": str(t[2]),
                                        "low_source_resolution": bool(t[3]),
                                    }
                                    for t in tiles
                                ],
                            }
                        )
                    self._send_json(200, {"sheets": sheets})
                    return

                if path == "/api/prompts":
                    sheet_filter = (query.get("sheet_id", [""])[0] or "").strip()
                    if sheet_filter:
                        rows = db.execute(
                            """
                            SELECT sheet_id, profile_id, profile_sha256, sheet_sha256, prompt_sha256
                            FROM contact_sheets
                            WHERE sheet_id = ? AND prompt_sha256 IS NOT NULL
                            """,
                            (sheet_filter,),
                        ).fetchall()
                    else:
                        rows = db.execute(
                            """
                            SELECT sheet_id, profile_id, profile_sha256, sheet_sha256, prompt_sha256
                            FROM contact_sheets
                            WHERE prompt_sha256 IS NOT NULL
                            ORDER BY created_at DESC, rowid DESC
                            """
                        ).fetchall()
                    prompts = []
                    prompts_root = ws / "exports" / "prompts"
                    for sid, pid, psha, ssha, pr_sha in rows:
                        fname = f"{sid}.prompt.md"
                        prompt_text = ""
                        try:
                            prompt_text = _read_contained_nofollow(prompts_root, (fname,)).decode(
                                "utf-8"
                            )
                        except (FileNotFoundError, PermissionError):
                            prompt_text = ""
                        prompts.append(
                            {
                                "sheet_id": str(sid),
                                "profile_id": str(pid),
                                "profile_sha256": str(psha),
                                "sheet_sha256": str(ssha),
                                "prompt_sha256": str(pr_sha),
                                "prompt_text": prompt_text,
                            }
                        )
                    self._send_json(200, {"prompts": prompts})
                    return

                if path == "/api/reviews":
                    session_filter = (query.get("session_id", [""])[0] or "").strip()
                    sess_rows = db.execute(
                        """
                        SELECT s.session_id, s.sheet_id, s.provider_family, s.observed_model_id,
                               s.import_status, s.is_ai_silver, s.raw_response_sha256, s.created_at,
                               COUNT(o.observation_id) AS tile_count,
                               SUM(CASE WHEN o.status = 'COMMITTED' THEN 1 ELSE 0 END) AS committed_count,
                               SUM(CASE WHEN o.status = 'UNJUDGED' THEN 1 ELSE 0 END) AS unjudged_count
                        FROM ai_review_sessions s
                        LEFT JOIN ai_tile_observations o ON s.session_id = o.session_id
                        GROUP BY s.session_id
                        ORDER BY s.created_at DESC, s.rowid DESC
                        """
                    ).fetchall()
                    sessions = [
                        {
                            "session_id": str(r[0]),
                            "sheet_id": str(r[1]),
                            "provider_family": str(r[2]),
                            "observed_model_id": str(r[3]),
                            "import_status": str(r[4]),
                            "is_ai_silver": bool(r[5]),
                            "raw_response_sha256": str(r[6]),
                            "created_at": str(r[7]),
                            "tile_count": int(r[8]),
                            "committed_count": int(r[9] or 0),
                            "unjudged_count": int(r[10] or 0),
                        }
                        for r in sess_rows
                    ]
                    observations: list[dict[str, Any]] = []
                    if session_filter:
                        obs_rows = db.execute(
                            """
                            SELECT slot_id, asset_id, status, image_observed, camera_angle,
                                   concepts_json, abstention_reason, brief_visual_evidence
                            FROM ai_tile_observations
                            WHERE session_id = ?
                            ORDER BY slot_id ASC
                            """,
                            (session_filter,),
                        ).fetchall()
                        for o in obs_rows:
                            observations.append(
                                {
                                    "slot_id": str(o[0]),
                                    "asset_id": str(o[1]),
                                    "status": str(o[2]),
                                    "image_observed": bool(o[3]),
                                    "camera_angle": o[4],
                                    "concepts": json.loads(str(o[5])),
                                    "abstention_reason": str(o[6]),
                                    "brief_visual_evidence": str(o[7] or ""),
                                }
                            )
                    self._send_json(200, {"sessions": sessions, "observations": observations})
                    return

                if path == "/api/followup":
                    followup_dir = ws / "exports" / "followups"
                    packets: list[dict[str, Any]] = []
                    if followup_dir.exists() and followup_dir.is_dir():
                        for prompt_file in sorted(
                            followup_dir.glob("fup_*.prompt.md"),
                            key=lambda p: p.stat().st_mtime,
                            reverse=True,
                        ):
                            try:
                                text = _read_contained_nofollow(
                                    followup_dir, (prompt_file.name,)
                                ).decode("utf-8")
                            except (FileNotFoundError, PermissionError):
                                continue
                            fup_id = prompt_file.name[: -len(".prompt.md")]
                            img_sha = ""
                            prompt_sha = ""
                            for line in text.splitlines():
                                if line.startswith("- **Image SHA-256:** `"):
                                    img_sha = line.split("`")[1]
                                elif line.startswith("- **Prompt SHA-256:** `"):
                                    prompt_sha = line.split("`")[1]
                            img_name = f"followup_{img_sha[:12]}.png" if img_sha else ""
                            media_url = (
                                f"/media/followups/{img_name}"
                                if img_name and (followup_dir / img_name).exists()
                                else None
                            )
                            packets.append(
                                {
                                    "followup_id": fup_id,
                                    "image_sha256": img_sha,
                                    "prompt_sha256": prompt_sha,
                                    "media_followup_url": media_url,
                                    "prompt_text": text,
                                }
                            )
                    self._send_json(200, {"followups": packets})
                    return

                if path == "/api/export-preview":
                    m_rows = db.execute(
                        """
                        SELECT bundle_id, bundle_relpath, dataset_digest, split_digest,
                               human_gold_accepted, synthetic_only, validation_valid, created_at
                        FROM dataset_manifests
                        ORDER BY created_at DESC, rowid DESC
                        """
                    ).fetchall()
                    manifests = [
                        {
                            "bundle_id": str(r[0]),
                            "bundle_path": str(r[1]),
                            "dataset_digest": str(r[2]),
                            "split_digest": str(r[3]),
                            "human_gold_accepted": bool(r[4]),
                            "synthetic_only": bool(r[5]),
                            "validation_valid": bool(r[6]),
                            "created_at": str(r[7]),
                        }
                        for r in m_rows
                    ]
                    self._send_json(200, {"manifests": manifests})
                    return
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
            return

        self._send_json(404, {"error": "API_NOT_FOUND"})

    def _handle_api_post(self, path: str, body: dict[str, Any]) -> None:
        ws = self.server.workspace_dir
        try:
            with self.server.write_lock:
                with closing(open_workspace_db(ws)) as db:
                    if path == "/api/import":
                        profile = _ensure_profile(db)
                        folder = Path(str(body.get("folder", "")))
                        source_domain = str(body.get("source_domain", "manual_local"))
                        report = ingest_folder(db, ws, folder, default_source_domain=source_domain)
                        rebuild_fts_index(db, profile)
                        self._send_json(200, asdict(report))
                        return

                    if path == "/api/dedup":
                        profile = _ensure_profile(db)
                        phash_threshold = int(body.get("phash_threshold", 8))
                        dhash_threshold = int(body.get("dhash_threshold", 10))
                        summary = cluster_duplicates(
                            db,
                            phash_threshold=phash_threshold,
                            dhash_threshold=dhash_threshold,
                            workspace_dir=ws,
                        )
                        rebuild_fts_index(db, profile)
                        cluster_info = _collect_dedup_clusters(db)
                        self._send_json(
                            200,
                            {
                                "total_assets": summary.total_assets,
                                "unique_clusters": summary.unique_clusters,
                                "duplicate_clusters": summary.duplicate_clusters,
                                "redundant_assets": summary.redundant_assets,
                                "exact_byte_edges": summary.exact_byte_edges,
                                "canonical_pixel_edges": summary.canonical_pixel_edges,
                                "perceptual_edges": summary.perceptual_edges,
                                "clusters": cluster_info["clusters"],
                            },
                        )
                        return

                    if path == "/api/rights":
                        if body.get("all"):
                            asset_ids = [
                                str(r[0])
                                for r in db.execute(
                                    "SELECT asset_id FROM assets ORDER BY asset_id"
                                ).fetchall()
                            ]
                        else:
                            raw_ids = body.get("asset_ids")
                            if isinstance(raw_ids, list):
                                asset_ids = [str(x) for x in raw_ids]
                            elif body.get("asset_id"):
                                asset_ids = [str(body["asset_id"])]
                            else:
                                raise ValueError("ASSET_IDS_REQUIRED")
                        updated = []
                        for aid in asset_ids:
                            rec = update_asset_rights(
                                db,
                                aid,
                                catalogue_eligible=bool(body.get("catalogue_eligible", True)),
                                eval_eligible=bool(body.get("eval_eligible", False)),
                                third_party_ai_processing_eligible=bool(
                                    body.get("third_party_ai_processing_eligible", False)
                                ),
                                training_eligible=bool(body.get("training_eligible", False)),
                                minors_excluded=bool(body.get("minors_excluded", False)),
                                license_or_grant_ref=str(body.get("license_or_grant_ref", "")),
                                derived_artifact_cleared=bool(
                                    body.get("derived_artifact_cleared", False)
                                ),
                                retention_deletion_ref=body.get("retention_deletion_ref"),
                                pii_redacted=bool(body.get("pii_redacted", True)),
                            )
                            updated.append(asdict(rec))
                        self._send_json(
                            200,
                            {
                                "updated_count": len(asset_ids),
                                "asset_ids": asset_ids,
                                "rights": updated,
                            },
                        )
                        return

                    if path == "/api/sheets":
                        profile = _ensure_profile(db)
                        asset_ids_raw = body.get("asset_ids")
                        asset_ids = [str(x) for x in asset_ids_raw] if asset_ids_raw else None
                        grid_size = int(body.get("grid_size", 6))
                        seed = body.get("presentation_seed")
                        clean_seed = str(seed) if seed is not None and str(seed).strip() else None
                        cell_size = int(body.get("cell_size", 640))
                        mode = str(body.get("mode", "quick")).strip().lower()
                        intensity = str(body.get("intensity", "1+1")).strip().lower()

                        if mode not in {"quick", "permuted"}:
                            raise ValueError(f"INVALID_SHEET_MODE:{mode!r}")

                        if mode == "permuted":
                            if asset_ids is None:
                                rows = db.execute(
                                    """
                                    SELECT a.asset_id
                                    FROM assets a
                                    JOIN asset_rights r ON a.asset_id = r.asset_id
                                    WHERE r.third_party_ai_processing_eligible = 1 AND r.pii_redacted = 1
                                    ORDER BY a.asset_id
                                    LIMIT ?
                                    """,
                                    (grid_size,),
                                ).fetchall()
                                batch_ids = [str(r[0]) for r in rows]
                                if not batch_ids:
                                    total_assets = int(
                                        db.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
                                    )
                                    if total_assets > 0:
                                        raise ValueError(
                                            "THIRD_PARTY_AI_ELIGIBILITY_REQUIRED: no assets with third_party_ai_processing_eligible=True"
                                        )
                                    raise ValueError("NO_ASSETS_FOR_CONTACT_SHEET")
                            else:
                                batch_ids = asset_ids

                            raw_sessions = body.get("session_ids")
                            if isinstance(raw_sessions, list) and raw_sessions:
                                session_ids = [str(s) for s in raw_sessions]
                            elif intensity in _INTENSITY_SESSIONS:
                                session_ids = list(_INTENSITY_SESSIONS[intensity])
                            else:
                                count = int(body.get("session_count", 2))
                                if count < 1 or count > 20:
                                    raise ValueError(f"INVALID_SESSION_COUNT:{count}")
                                session_ids = [f"session_{i}" for i in range(1, count + 1)]

                            sheets = build_session_permuted_sheets(
                                db,
                                ws,
                                profile,
                                batch_asset_ids=batch_ids,
                                grid_size=grid_size,  # type: ignore[arg-type]
                                session_ids=session_ids,
                                cell_size=cell_size,
                                presentation_seed=clean_seed,
                            )
                            primary = _sheet_to_dict(sheets[0])
                            primary["mode"] = "permuted"
                            primary["intensity"] = intensity
                            primary["sheets"] = [_sheet_to_dict(s) for s in sheets]
                            self._send_json(200, primary)
                            return

                        sheet = build_contact_sheet(
                            db,
                            ws,
                            profile,
                            asset_ids=asset_ids,
                            grid_size=grid_size,  # type: ignore[arg-type]
                            presentation_seed=clean_seed,
                            cell_size=cell_size,
                        )
                        payload = _sheet_to_dict(sheet)
                        payload["mode"] = "quick"
                        payload["intensity"] = intensity
                        payload["sheets"] = [_sheet_to_dict(sheet)]
                        self._send_json(200, payload)
                        return

                    if path == "/api/prompts":
                        profile = _ensure_profile(db)
                        sheet_id = str(body.get("sheet_id", ""))
                        target_hint = str(body.get("target_hint", "generic_vlm"))
                        pkt = render_blind_prompt(
                            db, ws, profile, sheet_id, target_hint=target_hint
                        )
                        self._send_json(
                            200,
                            {
                                "sheet_id": pkt.sheet_id,
                                "profile_id": pkt.profile_id,
                                "profile_sha256": pkt.profile_sha256,
                                "sheet_sha256": pkt.sheet_sha256,
                                "prompt_sha256": pkt.prompt_sha256,
                                "target_hint": pkt.target_hint,
                                "slot_ids": list(pkt.slot_ids),
                                "allowed_concept_ids": list(pkt.allowed_concept_ids),
                                "prompt_text": pkt.prompt_text,
                                "prompt_relpath": pkt.prompt_relpath,
                            },
                        )
                        return

                    if path == "/api/reviews":
                        profile = _ensure_profile(db)
                        res = import_review_response(
                            db,
                            ws,
                            profile,
                            sheet_id=str(body.get("sheet_id", "")),
                            provider_family=str(body.get("provider_family", "")),
                            raw_text=str(body.get("raw_text", "")),
                            observed_model_id=str(body.get("observed_model_id", "NOT_OBSERVED")),
                            allow_partial_recovery=bool(body.get("allow_partial_recovery", False)),
                        )
                        rebuild_fts_index(db, profile)
                        tile_rows = db.execute(
                            """
                            SELECT slot_id, asset_id, status, image_observed, concepts_json,
                                   abstention_reason, brief_visual_evidence
                            FROM ai_tile_observations
                            WHERE session_id = ?
                            ORDER BY slot_id ASC
                            """,
                            (res.session_id,),
                        ).fetchall()
                        tile_breakdown = [
                            {
                                "slot_id": str(r[0]),
                                "asset_id": str(r[1]),
                                "status": str(r[2]),
                                "image_observed": bool(r[3]),
                                "concepts": json.loads(str(r[4])),
                                "abstention_reason": str(r[5]),
                                "brief_visual_evidence": str(r[6] or ""),
                            }
                            for r in tile_rows
                        ]
                        self._send_json(
                            200,
                            {
                                "session_id": res.session_id,
                                "sheet_id": res.sheet_id,
                                "provider_family": res.provider_family,
                                "observed_model_id": res.observed_model_id,
                                "import_status": res.import_status,
                                "committed_tiles": list(res.committed_tiles),
                                "rejected_tiles": list(res.rejected_tiles),
                                "errors": list(res.errors),
                                "raw_response_relpath": res.raw_response_relpath,
                                "raw_response_sha256": res.raw_response_sha256,
                                "tile_breakdown": tile_breakdown,
                            },
                        )
                        return

                    if path == "/api/followup":
                        profile = _ensure_profile(db)
                        asset_id = str(body.get("asset_id", ""))
                        target_hint = str(body.get("target_hint", "generic_vlm"))
                        require_ai = bool(body.get("require_third_party_ai_eligible", True))
                        pkt = export_blind_fullres_followup(
                            db,
                            ws,
                            profile,
                            asset_id,
                            target_hint=target_hint,
                            require_third_party_ai_eligible=require_ai,
                        )
                        self._send_json(
                            200,
                            {
                                "followup_id": pkt.followup_id,
                                "asset_id": pkt.asset_id,
                                "image_relpath": pkt.image_relpath,
                                "media_followup_url": f"/media/followups/{Path(pkt.image_relpath).name}",
                                "image_sha256": pkt.image_sha256,
                                "prompt_text": pkt.prompt_text,
                                "prompt_sha256": pkt.prompt_sha256,
                                "warnings": list(pkt.warnings),
                            },
                        )
                        return

                    if path == "/api/export-preview":
                        profile = _ensure_profile(db)
                        bundle_id = str(body.get("bundle_id", "ft1-silver-preview-v1"))
                        split_mode = str(body.get("split_mode", "eval_only"))
                        synthetic_only = bool(body.get("synthetic_only", False))
                        preview = export_silver_bundle(
                            db,
                            ws,
                            profile,
                            bundle_id=bundle_id,
                            split_mode=split_mode,  # type: ignore[arg-type]
                            synthetic_only=synthetic_only,
                        )
                        self._send_json(
                            200,
                            {
                                "bundle_id": preview.bundle_id,
                                "bundle_path": preview.bundle_path,
                                "validation_valid": preview.validation_valid,
                                "human_gold_accepted": preview.human_gold_accepted,
                                "dataset_digest": preview.dataset_digest,
                                "split_digest": preview.split_digest,
                                "split_counts": dict(preview.split_counts),
                                "errors": list(preview.errors),
                            },
                        )
                        return
        except ReviewValidationError as exc:
            self._send_json(400, {"error": str(exc), "code": exc.code, "details": exc.details})
            return
        except FileNotFoundError as exc:
            self._send_json(404, {"error": str(exc)})
            return
        except (ValueError, NotADirectoryError) as exc:
            self._send_json(400, {"error": str(exc)})
            return

        self._send_json(404, {"error": "API_NOT_FOUND"})


def create_workbench_server(
    workspace_dir: Path,
    *,
    host: str = "127.0.0.1",
    port: int = 0,
) -> WorkbenchHTTPServer:
    """Create a hardened loopback-only WorkbenchHTTPServer bound to 127.0.0.1."""
    return WorkbenchHTTPServer(workspace_dir, host=host, port=port)


__all__ = [
    "CSP_POLICY",
    "MAX_JSON_BODY_BYTES",
    "WorkbenchHTTPServer",
    "WorkbenchRequestHandler",
    "create_workbench_server",
]
