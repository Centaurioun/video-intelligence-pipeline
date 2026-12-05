"""Hardened loopback HTTP visual workbench server (127.0.0.1 only)."""
from __future__ import annotations

from collections import defaultdict, deque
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

from eg2_research.contracts import SplitLeakageError

from dataset_workbench.blind_prompt import render_blind_prompt
from dataset_workbench.consensus import (
    compute_panel_consensus,
    consensus_config_for_preset,
    report_to_dict,
)
from dataset_workbench.contact_sheet import (
    build_contact_sheet,
    build_session_permuted_sheets,
)
from dataset_workbench.curation import generate_mnrl_candidates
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
from dataset_workbench.media_io import load_rgb_image
from dataset_workbench.mediapipe_adapter import run_optional_geometry_advisory
from dataset_workbench.profiles import DomainProfile, load_domain_profile
from dataset_workbench.queue import (
    build_followup_and_audit_queue,
    record_human_adjudication,
)
from dataset_workbench.review_ingest import ReviewValidationError, import_review_response
from dataset_workbench.rules_engine import evaluate_anatomical_rules
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.splitting import SplitAssignment, compute_source_aware_split
from dataset_workbench.stats import compute_workbench_stats, stats_to_dict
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


def _parse_strict_bool(body: dict[str, Any], key: str, default: bool) -> bool:
    if key not in body:
        return default
    val = body[key]
    if not isinstance(val, bool):
        raise ValueError(f"INVALID_BOOL_FIELD:{key}: expected bool, got {type(val).__name__}")
    return val


def _parse_strict_int(val: Any, field_name: str) -> int:
    if isinstance(val, bool) or not isinstance(val, (int, str)):
        raise ValueError(f"INVALID_INT_FIELD:{field_name}")
    if isinstance(val, str):
        stripped = val.strip()
        if not stripped:
            raise ValueError(f"INVALID_INT_FIELD:{field_name}")
        try:
            return int(stripped)
        except ValueError as exc:
            raise ValueError(f"INVALID_INT_FIELD:{field_name}") from exc
    return int(val)


def _parse_strict_float(val: Any, field_name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"INVALID_FLOAT_FIELD:{field_name}")
    return float(val)


def _parse_required_str(body: dict[str, Any], key: str, *, allow_empty: bool = False) -> str:
    if key not in body:
        raise ValueError(f"INVALID_STRING_FIELD:{key}")
    val = body[key]
    if not isinstance(val, str):
        raise ValueError(f"INVALID_STRING_FIELD:{key}")
    if not allow_empty and not val.strip():
        raise ValueError(f"INVALID_STRING_FIELD:{key}")
    return val


def _parse_optional_str(
    body: dict[str, Any],
    key: str,
    default: str | None = None,
    *,
    allow_none: bool = False,
) -> str | None:
    if key not in body:
        return default
    val = body[key]
    if val is None:
        if allow_none:
            return None
        raise ValueError(f"INVALID_STRING_FIELD:{key}")
    if not isinstance(val, str):
        raise ValueError(f"INVALID_STRING_FIELD:{key}")
    return val


def _parse_optional_str_list(body: dict[str, Any], key: str) -> list[str] | None:
    if key not in body or body[key] is None:
        return None
    raw = body[key]
    if not isinstance(raw, list) or not all(isinstance(x, str) and x.strip() for x in raw):
        raise ValueError(f"INVALID_STRING_LIST_FIELD:{key}")
    return list(raw)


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


def _json_safe_server(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _json_safe_server(v) for k, v in value.items()}
    if hasattr(value, "items") and not isinstance(value, (str, bytes)):
        return {str(k): _json_safe_server(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe_server(v) for v in value]
    if hasattr(value, "__dataclass_fields__"):
        return _json_safe_server(asdict(value))
    return value


def _load_latest_split_assignment(db: sqlite3.Connection) -> SplitAssignment | None:
    row = db.execute(
        """
        SELECT split_version, split_digest
        FROM dataset_splits
        ORDER BY created_at DESC, rowid DESC
        LIMIT 1
        """
    ).fetchone()
    if row is None:
        return None
    split_version, split_digest = str(row[0]), str(row[1])
    rows = db.execute(
        """
        SELECT asset_id, split_name, component_id, dup_cluster_id
        FROM dataset_splits
        WHERE split_version = ?
        ORDER BY asset_id ASC
        """,
        (split_version,),
    ).fetchall()
    split_map: dict[str, str] = {}
    comp_map: dict[str, str] = {}
    dup_map: dict[str, str] = {}
    for aid, sname, cid, dcid in rows:
        aid_s = str(aid)
        split_map[aid_s] = str(sname)
        comp_map[aid_s] = str(cid)
        if dcid:
            dup_map[aid_s] = str(dcid)
    return SplitAssignment(
        split_version=split_version,
        split_by_sample_id=split_map,
        component_by_sample_id=comp_map,
        dup_cluster_by_sample_id=dup_map,
        split_digest=split_digest,
    )


def _build_queue_payload(
    db: sqlite3.Connection,
    profile: DomainProfile,
    *,
    audit_seed: str,
    panel_profile: str,
) -> dict[str, Any]:
    cfg = consensus_config_for_preset(panel_profile)
    consensus_rep = compute_panel_consensus(db, profile, config=cfg)
    q_rep = build_followup_and_audit_queue(
        db,
        profile,
        audit_seed=audit_seed,
        config=cfg,
        consensus_report=consensus_rep,
    )

    asset_meta: dict[str, dict[str, Any]] = {}
    for aid, rel_vault, thumb_rel, fname, w, h in db.execute(
        """
        SELECT asset_id, original_relpath_vault, thumb_relpath,
               original_filename, width, height
        FROM assets
        """
    ).fetchall():
        asset_meta[str(aid)] = {
            "media_fullres_url": f"/media/originals/{Path(str(rel_vault)).name}" if rel_vault else None,
            "media_thumb_url": f"/media/thumbs/{Path(str(thumb_rel)).name}" if thumb_rel else None,
            "original_filename": str(fname),
            "width": int(w),
            "height": int(h),
        }

    rules_map: dict[tuple[str, str], dict[str, Any]] = {}
    for aid, cid, outcome, checks_j, flags_j in db.execute(
        """
        SELECT asset_id, concept_id, rule_outcome, triggered_checks_json, advisory_flags_json
        FROM rule_evaluations
        """
    ).fetchall():
        rules_map[(str(aid), str(cid))] = {
            "rule_outcome": str(outcome),
            "triggered_checks": json.loads(str(checks_j or "[]")),
            "advisory_flags": json.loads(str(flags_j or "[]")),
        }

    mp_map: dict[str, dict[str, Any]] = {}
    for aid, status, flags_j, lower_vis, knees_j in db.execute(
        """
        SELECT asset_id, detection_status, advisory_flags_json,
               lower_body_visibility, knee_angles_json
        FROM mediapipe_advisory
        ORDER BY created_at ASC, rowid ASC
        """
    ).fetchall():
        mp_map[str(aid)] = {
            "detection_status": str(status),
            "advisory_flags": json.loads(str(flags_j or "[]")),
            "lower_body_visibility": lower_vis,
            "knee_angles_deg": json.loads(str(knees_j or "{}")),
        }

    adj_map: dict[tuple[str, str], dict[str, Any]] = {}
    for adj_id, aid, cid, rel_state, q_origin, rev_id, blind_mode, notes, created_at in db.execute(
        """
        SELECT adjudication_id, asset_id, concept_id, relevance_state,
               queue_origin, reviewer_id, blind_mode, notes, created_at
        FROM human_adjudications
        ORDER BY created_at ASC, rowid ASC
        """
    ).fetchall():
        adj_map[(str(aid), str(cid))] = {
            "adjudication_id": str(adj_id),
            "relevance_state": str(rel_state),
            "queue_origin": str(q_origin),
            "reviewer_id": str(rev_id),
            "blind_mode": bool(blind_mode),
            "notes": notes,
            "created_at": str(created_at),
        }

    cell_map = {(c.asset_id, c.concept_id): c for c in consensus_rep.cells}
    enriched_items: list[dict[str, Any]] = []
    for item in q_rep.items:
        key = (item.asset_id, item.concept_id)
        meta = asset_meta.get(item.asset_id, {})
        cell = cell_map.get(key)
        ai_votes: dict[str, Any] = {}
        if cell is not None:
            for fam, fs in cell.family_summaries.items():
                ai_votes[fam] = {
                    "modal_relevance": fs.modal_relevance,
                    "modal_vote": fs.modal_vote,
                    "modal_share": fs.modal_share,
                    "valid_count": fs.valid_count,
                    "total_sessions": fs.total_sessions,
                    "observed_model_ids": list(fs.observed_model_ids),
                    "relevance_counts": dict(fs.relevance_counts),
                }
        enriched_items.append(
            {
                "asset_id": item.asset_id,
                "concept_id": item.concept_id,
                "tier": item.tier,
                "tier_label": item.tier_label,
                "queue_reasons": list(item.queue_reasons),
                "consensus_status": item.consensus_status,
                "consensus_relevance": item.consensus_relevance,
                "severity_score": item.severity_score,
                "human_review_state": item.human_review_state,
                "advisory_flags": list(item.advisory_flags),
                "media_thumb_url": meta.get("media_thumb_url"),
                "media_fullres_url": meta.get("media_fullres_url"),
                "original_filename": meta.get("original_filename", ""),
                "width": meta.get("width", 0),
                "height": meta.get("height", 0),
                "rule_evaluation": rules_map.get(key),
                "mediapipe_advisory": mp_map.get(item.asset_id),
                "ai_votes": ai_votes,
                "human_adjudication": adj_map.get(key),
            }
        )

    return {
        "items": enriched_items,
        "audit_sample_ids": list(q_rep.audit_sample_ids),
        "audit_sample_keys": [list(k) for k in q_rep.audit_sample_keys],
        "unanimous_error_rate": q_rep.unanimous_error_rate,
        "wilson_ci_95": list(q_rep.wilson_ci_95) if q_rep.wilson_ci_95 is not None else None,
        "recalibration_required": q_rep.recalibration_required,
        "recalibration_concepts": list(q_rep.recalibration_concepts),
        "concept_audit_metrics": _json_safe_server(q_rep.concept_audit_metrics),
        "audit_summary": _json_safe_server(q_rep.audit_summary),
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
    request_queue_size = 64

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
                    sess_cols = {
                        str(r[1])
                        for r in db.execute("PRAGMA table_info(ai_review_sessions)").fetchall()
                    }
                    has_followup_col = "followup_id" in sess_cols
                    followup_select = "s.followup_id" if has_followup_col else "NULL AS followup_id"
                    sess_rows = db.execute(
                        f"""
                        SELECT s.session_id, s.sheet_id, {followup_select},
                               s.provider_family, s.observed_model_id,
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
                    sessions = []
                    for r in sess_rows:
                        sheet_val = str(r[1]) if r[1] is not None else None
                        followup_val = str(r[2]) if r[2] is not None else None
                        sessions.append(
                            {
                                "session_id": str(r[0]),
                                "sheet_id": sheet_val,
                                "followup_id": followup_val,
                                "target_id": sheet_val if sheet_val is not None else followup_val,
                                "provider_family": str(r[3]),
                                "observed_model_id": str(r[4]),
                                "import_status": str(r[5]),
                                "is_ai_silver": bool(r[6]),
                                "raw_response_sha256": str(r[7]),
                                "created_at": str(r[8]),
                                "tile_count": int(r[9]),
                                "committed_count": int(r[10] or 0),
                                "unjudged_count": int(r[11] or 0),
                            }
                        )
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
                    seen_fup_ids: set[str] = set()
                    has_fup_table = db.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='followup_packets'"
                    ).fetchone()
                    if has_fup_table is not None:
                        fup_rows = db.execute(
                            """
                            SELECT followup_id, asset_id, profile_id, profile_sha256,
                                   image_relpath, image_sha256, prompt_relpath, prompt_sha256,
                                   target_hint, created_at
                            FROM followup_packets
                            ORDER BY created_at DESC, rowid DESC
                            """
                        ).fetchall()
                        for r in fup_rows:
                            fup_id = str(r[0])
                            seen_fup_ids.add(fup_id)
                            img_rel = str(r[4] or "")
                            prompt_rel = str(r[6] or "")
                            prompt_text = ""
                            if prompt_rel:
                                try:
                                    prompt_text = _read_contained_nofollow(
                                        ws, tuple(Path(prompt_rel).parts)
                                    ).decode("utf-8")
                                except (FileNotFoundError, PermissionError):
                                    prompt_text = ""
                            img_name = Path(img_rel).name if img_rel else ""
                            media_url = (
                                f"/media/followups/{img_name}"
                                if img_name and (followup_dir / img_name).exists()
                                else None
                            )
                            packets.append(
                                {
                                    "followup_id": fup_id,
                                    "asset_id": str(r[1]),
                                    "profile_id": str(r[2]),
                                    "profile_sha256": str(r[3]),
                                    "image_relpath": img_rel,
                                    "image_sha256": str(r[5]),
                                    "prompt_relpath": prompt_rel,
                                    "prompt_sha256": str(r[7]),
                                    "target_hint": str(r[8]),
                                    "created_at": str(r[9]),
                                    "media_followup_url": media_url,
                                    "prompt_text": prompt_text,
                                }
                            )
                    if followup_dir.exists() and followup_dir.is_dir():
                        for prompt_file in sorted(
                            followup_dir.glob("fup_*.prompt.md"),
                            key=lambda p: p.stat().st_mtime,
                            reverse=True,
                        ):
                            fup_id = prompt_file.name[: -len(".prompt.md")]
                            if fup_id in seen_fup_ids:
                                continue
                            try:
                                text = _read_contained_nofollow(
                                    followup_dir, (prompt_file.name,)
                                ).decode("utf-8")
                            except (FileNotFoundError, PermissionError):
                                continue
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

                if path == "/api/consensus":
                    profile = _ensure_profile(db)
                    panel_profile = (query.get("panel_profile", ["adaptive_1x1_starter"])[0] or "adaptive_1x1_starter").strip()
                    cfg = consensus_config_for_preset(panel_profile)
                    rep = compute_panel_consensus(db, profile, config=cfg)
                    self._send_json(200, report_to_dict(rep))
                    return

                if path == "/api/rules":
                    asset_filter = (query.get("asset_id", [""])[0] or "").strip() or None
                    if asset_filter:
                        r_rows = db.execute(
                            """
                            SELECT evaluation_id, asset_id, concept_id, rule_outcome,
                                   triggered_checks_json, advisory_flags_json, created_at
                            FROM rule_evaluations
                            WHERE asset_id = ?
                            ORDER BY asset_id ASC, concept_id ASC
                            """,
                            (asset_filter,),
                        ).fetchall()
                        mp_rows = db.execute(
                            """
                            SELECT advisory_id, asset_id, detection_status, advisory_flags_json,
                                   lower_body_visibility, knee_angles_json, created_at
                            FROM mediapipe_advisory
                            WHERE asset_id = ?
                            ORDER BY created_at DESC, rowid DESC
                            """,
                            (asset_filter,),
                        ).fetchall()
                    else:
                        r_rows = db.execute(
                            """
                            SELECT evaluation_id, asset_id, concept_id, rule_outcome,
                                   triggered_checks_json, advisory_flags_json, created_at
                            FROM rule_evaluations
                            ORDER BY asset_id ASC, concept_id ASC
                            """
                        ).fetchall()
                        mp_rows = db.execute(
                            """
                            SELECT advisory_id, asset_id, detection_status, advisory_flags_json,
                                   lower_body_visibility, knee_angles_json, created_at
                            FROM mediapipe_advisory
                            ORDER BY asset_id ASC
                            """
                        ).fetchall()
                    self._send_json(
                        200,
                        {
                            "rule_evaluations": [
                                {
                                    "evaluation_id": str(r[0]),
                                    "asset_id": str(r[1]),
                                    "concept_id": str(r[2]),
                                    "rule_outcome": str(r[3]),
                                    "triggered_checks": json.loads(str(r[4] or "[]")),
                                    "advisory_flags": json.loads(str(r[5] or "[]")),
                                    "created_at": str(r[6]),
                                }
                                for r in r_rows
                            ],
                            "mediapipe_advisories": [
                                {
                                    "advisory_id": str(m[0]),
                                    "asset_id": str(m[1]),
                                    "detection_status": str(m[2]),
                                    "advisory_flags": json.loads(str(m[3] or "[]")),
                                    "lower_body_visibility": m[4],
                                    "knee_angles_deg": json.loads(str(m[5] or "{}")),
                                    "created_at": str(m[6]),
                                }
                                for m in mp_rows
                            ],
                        },
                    )
                    return

                if path == "/api/queue":
                    profile = _ensure_profile(db)
                    audit_seed = (query.get("audit_seed", ["audit_v1"])[0] or "audit_v1").strip()
                    panel_profile = (query.get("panel_profile", ["adaptive_1x1_starter"])[0] or "adaptive_1x1_starter").strip()
                    self._send_json(
                        200,
                        _build_queue_payload(
                            db,
                            profile,
                            audit_seed=audit_seed,
                            panel_profile=panel_profile,
                        ),
                    )
                    return

                if path == "/api/adjudicate":
                    rows = db.execute(
                        """
                        SELECT adjudication_id, asset_id, concept_id, relevance_state,
                               queue_origin, reviewer_id, blind_mode, notes, created_at
                        FROM human_adjudications
                        ORDER BY created_at DESC, rowid DESC
                        """
                    ).fetchall()
                    self._send_json(
                        200,
                        {
                            "adjudications": [
                                {
                                    "adjudication_id": str(r[0]),
                                    "asset_id": str(r[1]),
                                    "concept_id": str(r[2]),
                                    "relevance_state": str(r[3]),
                                    "queue_origin": str(r[4]),
                                    "reviewer_id": str(r[5]),
                                    "blind_mode": bool(r[6]),
                                    "notes": r[7],
                                    "created_at": str(r[8]),
                                }
                                for r in rows
                            ]
                        },
                    )
                    return

                if path == "/api/split":
                    assign = _load_latest_split_assignment(db)
                    if assign is None:
                        self._send_json(
                            200,
                            {
                                "split_version": None,
                                "split_digest": None,
                                "split_counts": {"train": 0, "val": 0, "test": 0},
                                "component_count": 0,
                                "leakage_verified": False,
                                "split_by_sample_id": {},
                            },
                        )
                        return
                    split_counts = {
                        name: sum(1 for v in assign.split_by_sample_id.values() if v == name)
                        for name in ("train", "val", "test")
                    }
                    self._send_json(
                        200,
                        {
                            "split_version": assign.split_version,
                            "split_digest": assign.split_digest,
                            "split_counts": split_counts,
                            "component_count": len(set(assign.component_by_sample_id.values())),
                            "leakage_verified": True,
                            "split_by_sample_id": dict(assign.split_by_sample_id),
                        },
                    )
                    return

                if path == "/api/curation":
                    profile = _ensure_profile(db)
                    batch_size = _parse_strict_int(
                        query.get("mnrl_batch_size", ["4"])[0] or "4", "mnrl_batch_size"
                    )
                    panel_profile = (query.get("panel_profile", ["adaptive_1x1_starter"])[0] or "adaptive_1x1_starter").strip()
                    audit_seed = (query.get("audit_seed", ["audit_v1"])[0] or "audit_v1").strip()
                    cfg = consensus_config_for_preset(panel_profile)
                    assign = _load_latest_split_assignment(db)
                    if assign is None:
                        self._send_json(
                            200,
                            {
                                "triplet_count": 0,
                                "positive_count": 0,
                                "easy_negative_count": 0,
                                "hard_negative_count": 0,
                                "recalibration_halted": False,
                                "halted_concepts": [],
                                "unanimous_audit_error_rate": None,
                                "packed_batch_counts": {},
                                "triplets": [],
                                "packed_batches": {},
                                "notice": "Run split (three_split) first to mine MNRL triplets.",
                            },
                        )
                        return
                    plan = generate_mnrl_candidates(
                        db,
                        profile,
                        assign,
                        mnrl_batch_size=batch_size,
                        consensus_config=cfg,
                        audit_seed=audit_seed,
                    )
                    self._send_json(
                        200,
                        {
                            "split_version": assign.split_version,
                            "mnrl_batch_size": batch_size,
                            "audit_seed": audit_seed,
                            "recalibration_halted": plan.recalibration_halted,
                            "halted_concepts": list(plan.halted_concepts),
                            "unanimous_audit_error_rate": plan.unanimous_audit_error_rate,
                            "triplet_count": len(plan.triplets),
                            "positive_count": plan.positive_count,
                            "easy_negative_count": plan.easy_negative_count,
                            "hard_negative_count": plan.hard_negative_count,
                            "packed_batch_counts": {
                                str(bs): len(batches)
                                for bs, batches in sorted(plan.packed_batches.items())
                            },
                            "triplets": [asdict(t) for t in plan.triplets],
                            "packed_batches": {
                                str(bs): [[asdict(t) for t in batch] for batch in batches]
                                for bs, batches in sorted(plan.packed_batches.items())
                            },
                        },
                    )
                    return

                if path == "/api/stats":
                    profile = _ensure_profile(db)
                    panel_profile = (query.get("panel_profile", ["adaptive_1x1_starter"])[0] or "adaptive_1x1_starter").strip()
                    audit_seed = (query.get("audit_seed", ["stats_audit_v1"])[0] or "stats_audit_v1").strip()
                    cfg = consensus_config_for_preset(panel_profile)
                    assign = _load_latest_split_assignment(db)
                    st = compute_workbench_stats(
                        db,
                        profile,
                        split_assignment=assign,
                        consensus_config=cfg,
                        audit_seed=audit_seed,
                    )
                    self._send_json(200, stats_to_dict(st))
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
                    manifests = []
                    for r in m_rows:
                        bid = str(r[0])
                        sidecars_map: dict[str, str] = {}
                        manifest_file = ws / "exports" / "eg2_bundles" / bid / "manifest.json"
                        manifest_rel = None
                        if manifest_file.is_file():
                            manifest_rel = f"exports/eg2_bundles/{bid}/manifest.json"
                            try:
                                mdoc = json.loads(manifest_file.read_text(encoding="utf-8"))
                                for sc_name, sc_info in mdoc.get("sidecars", {}).items():
                                    if isinstance(sc_info, dict) and "relpath" in sc_info:
                                        sidecars_map[str(sc_name)] = str(sc_info["relpath"])
                            except Exception:
                                pass
                        manifests.append(
                            {
                                "bundle_id": bid,
                                "bundle_path": str(r[1]),
                                "manifest_path": manifest_rel,
                                "sidecars": sidecars_map,
                                "dataset_digest": str(r[2]),
                                "split_digest": str(r[3]),
                                "human_gold_accepted": bool(r[4]),
                                "synthetic_only": bool(r[5]),
                                "validation_valid": bool(r[6]),
                                "created_at": str(r[7]),
                            }
                        )
                    self._send_json(200, {"manifests": manifests})
                    return
        except (ValueError, TypeError) as exc:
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
                        folder_raw = body.get("folder")
                        if not isinstance(folder_raw, str) or not folder_raw.strip():
                            raise ValueError("FOLDER_PATH_REQUIRED")
                        folder = Path(folder_raw.strip())
                        source_domain = _parse_optional_str(body, "source_domain", "manual_local")
                        assert source_domain is not None
                        report = ingest_folder(db, ws, folder, default_source_domain=source_domain)
                        rebuild_fts_index(db, profile)
                        self._send_json(200, asdict(report))
                        return

                    if path == "/api/dedup":
                        profile = _ensure_profile(db)
                        phash_threshold = _parse_strict_int(
                            body.get("phash_threshold", 8), "phash_threshold"
                        )
                        dhash_threshold = _parse_strict_int(
                            body.get("dhash_threshold", 10), "dhash_threshold"
                        )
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
                        use_all = (
                            _parse_strict_bool(body, "all", False)
                            if body.get("all") is not None
                            else False
                        )
                        if use_all:
                            asset_ids = [
                                str(r[0])
                                for r in db.execute(
                                    "SELECT asset_id FROM assets ORDER BY asset_id"
                                ).fetchall()
                            ]
                        else:
                            raw_ids = _parse_optional_str_list(body, "asset_ids")
                            if raw_ids is not None:
                                asset_ids = raw_ids
                            elif body.get("asset_id") is not None:
                                asset_ids = [_parse_required_str(body, "asset_id")]
                            else:
                                raise ValueError("ASSET_IDS_REQUIRED")
                        cat_ok = _parse_strict_bool(body, "catalogue_eligible", True)
                        eval_ok = _parse_strict_bool(body, "eval_eligible", False)
                        ai_ok = _parse_strict_bool(body, "third_party_ai_processing_eligible", False)
                        train_ok = _parse_strict_bool(body, "training_eligible", False)
                        minors_ok = _parse_strict_bool(body, "minors_excluded", False)
                        derived_ok = _parse_strict_bool(body, "derived_artifact_cleared", False)
                        pii_ok = _parse_strict_bool(body, "pii_redacted", True)
                        license_ref = _parse_optional_str(body, "license_or_grant_ref", "")
                        assert license_ref is not None
                        retention_ref = _parse_optional_str(
                            body, "retention_deletion_ref", None, allow_none=True
                        )
                        updated = []
                        for aid in asset_ids:
                            rec = update_asset_rights(
                                db,
                                aid,
                                catalogue_eligible=cat_ok,
                                eval_eligible=eval_ok,
                                third_party_ai_processing_eligible=ai_ok,
                                training_eligible=train_ok,
                                minors_excluded=minors_ok,
                                license_or_grant_ref=license_ref,
                                derived_artifact_cleared=derived_ok,
                                retention_deletion_ref=retention_ref,
                                pii_redacted=pii_ok,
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
                        asset_ids = _parse_optional_str_list(body, "asset_ids") or None
                        grid_size = _parse_strict_int(body.get("grid_size", 6), "grid_size")
                        seed = _parse_optional_str(body, "presentation_seed", None, allow_none=True)
                        clean_seed = seed.strip() if seed is not None and seed.strip() else None
                        cell_size = _parse_strict_int(body.get("cell_size", 640), "cell_size")
                        offset = _parse_strict_int(body.get("offset", 0), "offset")
                        if offset < 0:
                            raise ValueError(f"INVALID_OFFSET:{offset}")
                        mode = (_parse_optional_str(body, "mode", "quick") or "").strip().lower()
                        intensity = (
                            (_parse_optional_str(body, "intensity", "1+1") or "").strip().lower()
                        )

                        if mode not in {"quick", "permuted"}:
                            raise ValueError(f"INVALID_SHEET_MODE:{mode!r}")

                        selected_batch_ids = asset_ids
                        if selected_batch_ids is None and (mode == "permuted" or offset > 0):
                            rows = db.execute(
                                """
                                SELECT a.asset_id
                                FROM assets a
                                JOIN asset_rights r ON a.asset_id = r.asset_id
                                WHERE r.third_party_ai_processing_eligible = 1 AND r.pii_redacted = 1
                                ORDER BY a.asset_id
                                LIMIT ? OFFSET ?
                                """,
                                (grid_size, offset),
                            ).fetchall()
                            selected_batch_ids = [str(r[0]) for r in rows]
                            if not selected_batch_ids:
                                total_assets = int(
                                    db.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
                                )
                                if total_assets > 0:
                                    eligible_count = int(
                                        db.execute(
                                            """
                                            SELECT COUNT(*)
                                            FROM assets a
                                            JOIN asset_rights r ON a.asset_id = r.asset_id
                                            WHERE r.third_party_ai_processing_eligible = 1 AND r.pii_redacted = 1
                                            """
                                        ).fetchone()[0]
                                    )
                                    if eligible_count == 0:
                                        raise ValueError(
                                            "THIRD_PARTY_AI_ELIGIBILITY_REQUIRED: no assets with third_party_ai_processing_eligible=True"
                                        )
                                    raise ValueError("NO_ASSETS_AT_OFFSET")
                                raise ValueError("NO_ASSETS_FOR_CONTACT_SHEET")

                        if mode == "permuted":
                            assert selected_batch_ids is not None
                            raw_sessions = _parse_optional_str_list(body, "session_ids")
                            if raw_sessions:
                                session_ids = raw_sessions
                            elif intensity in _INTENSITY_SESSIONS:
                                session_ids = list(_INTENSITY_SESSIONS[intensity])
                            else:
                                count = _parse_strict_int(
                                    body.get("session_count", 2), "session_count"
                                )
                                if count < 1 or count > 20:
                                    raise ValueError(f"INVALID_SESSION_COUNT:{count}")
                                session_ids = [f"session_{i}" for i in range(1, count + 1)]

                            sheets = build_session_permuted_sheets(
                                db,
                                ws,
                                profile,
                                batch_asset_ids=selected_batch_ids,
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
                            asset_ids=selected_batch_ids,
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
                        sheet_id = _parse_optional_str(body, "sheet_id", "")
                        target_hint = _parse_optional_str(body, "target_hint", "generic_vlm")
                        assert sheet_id is not None and target_hint is not None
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

                    if path == "/api/followup-review" or (
                        path == "/api/reviews"
                        and body.get("followup_id")
                        and not body.get("sheet_id")
                    ):
                        from dataset_workbench import review_ingest

                        profile = _ensure_profile(db)
                        followup_id = _parse_optional_str(body, "followup_id", "")
                        provider_family = _parse_optional_str(body, "provider_family", "")
                        raw_text = _parse_optional_str(body, "raw_text", "")
                        observed_model_id = _parse_optional_str(
                            body, "observed_model_id", "NOT_OBSERVED"
                        )
                        execution_mode = _parse_optional_str(
                            body, "execution_mode", "MANUAL_WEB_UI_FOLLOWUP_IMPORT"
                        )
                        assert (
                            followup_id is not None
                            and provider_family is not None
                            and raw_text is not None
                            and observed_model_id is not None
                            and execution_mode is not None
                        )
                        res = review_ingest.import_followup_review_response(
                            db,
                            ws,
                            profile,
                            followup_id=followup_id,
                            provider_family=provider_family,
                            raw_text=raw_text,
                            observed_model_id=observed_model_id,
                            execution_mode=execution_mode,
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
                                "followup_id": getattr(res, "followup_id", followup_id),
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

                    if path == "/api/reviews":
                        profile = _ensure_profile(db)
                        allow_partial = _parse_strict_bool(body, "allow_partial_recovery", False)
                        sheet_id = _parse_optional_str(body, "sheet_id", "")
                        provider_family = _parse_optional_str(body, "provider_family", "")
                        raw_text = _parse_optional_str(body, "raw_text", "")
                        observed_model_id = _parse_optional_str(
                            body, "observed_model_id", "NOT_OBSERVED"
                        )
                        assert (
                            sheet_id is not None
                            and provider_family is not None
                            and raw_text is not None
                            and observed_model_id is not None
                        )
                        res = import_review_response(
                            db,
                            ws,
                            profile,
                            sheet_id=sheet_id,
                            provider_family=provider_family,
                            raw_text=raw_text,
                            observed_model_id=observed_model_id,
                            allow_partial_recovery=allow_partial,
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
                        asset_id = _parse_optional_str(body, "asset_id", "")
                        target_hint = _parse_optional_str(body, "target_hint", "generic_vlm")
                        assert asset_id is not None and target_hint is not None
                        require_ai = _parse_strict_bool(
                            body, "require_third_party_ai_eligible", True
                        )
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
                                "profile_id": profile.profile_id,
                                "profile_sha256": profile.profile_sha256,
                                "image_relpath": pkt.image_relpath,
                                "media_followup_url": f"/media/followups/{Path(pkt.image_relpath).name}",
                                "image_sha256": pkt.image_sha256,
                                "prompt_text": pkt.prompt_text,
                                "prompt_sha256": pkt.prompt_sha256,
                                "warnings": list(pkt.warnings),
                            },
                        )
                        return

                    if path == "/api/consensus":
                        profile = _ensure_profile(db)
                        panel_profile = (
                            _parse_optional_str(body, "panel_profile", "adaptive_1x1_starter") or ""
                        ).strip()
                        overrides: dict[str, Any] = {}
                        if "modal_share_threshold" in body:
                            overrides["modal_share_threshold"] = _parse_strict_float(
                                body["modal_share_threshold"], "modal_share_threshold"
                            )
                        if "escalation_entropy_threshold" in body:
                            overrides["escalation_entropy_threshold"] = _parse_strict_float(
                                body["escalation_entropy_threshold"], "escalation_entropy_threshold"
                            )
                        if "audit_rate" in body:
                            overrides["audit_rate"] = _parse_strict_float(
                                body["audit_rate"], "audit_rate"
                            )
                        cfg = consensus_config_for_preset(panel_profile, **overrides)
                        asset_ids_raw = _parse_optional_str_list(body, "asset_ids")
                        concept_ids_raw = _parse_optional_str_list(body, "concept_ids")
                        rep = compute_panel_consensus(
                            db,
                            profile,
                            config=cfg,
                            asset_ids=asset_ids_raw or None,
                            concept_ids=concept_ids_raw or None,
                        )
                        self._send_json(200, report_to_dict(rep))
                        return

                    if path == "/api/rules":
                        profile = _ensure_profile(db)
                        run_mp = _parse_strict_bool(body, "run_mediapipe", False)
                        raw_mp_path = _parse_optional_str(
                            body, "mediapipe_model_path", None, allow_none=True
                        )
                        mp_path = Path(raw_mp_path) if raw_mp_path and raw_mp_path.strip() else None
                        asset_ids_raw = _parse_optional_str_list(body, "asset_ids")
                        if asset_ids_raw:
                            placeholders = ",".join("?" for _ in asset_ids_raw)
                            target_rows = db.execute(
                                f"SELECT asset_id, original_relpath_vault FROM assets WHERE asset_id IN ({placeholders}) ORDER BY asset_id ASC",
                                tuple(asset_ids_raw),
                            ).fetchall()
                        else:
                            target_rows = db.execute(
                                "SELECT asset_id, original_relpath_vault FROM assets ORDER BY asset_id ASC"
                            ).fetchall()

                        all_evals: list[dict[str, Any]] = []
                        mp_results: list[dict[str, Any]] = []
                        for aid_raw, rel_vault in target_rows:
                            aid = str(aid_raw)
                            mp_res = None
                            if run_mp:
                                rgb = load_rgb_image(ws / str(rel_vault))
                                mp_res = run_optional_geometry_advisory(
                                    rgb,
                                    asset_id=aid,
                                    model_path=mp_path,
                                    db=db,
                                )
                                mp_results.append(
                                    {
                                        "asset_id": mp_res.asset_id,
                                        "detection_status": mp_res.pose_observation.detection_status,
                                        "advisory_flags": list(mp_res.advisory_flags),
                                        "lower_body_visibility": mp_res.lower_body_visibility,
                                        "knee_angles_deg": dict(mp_res.knee_angles_deg),
                                    }
                                )
                            evals = evaluate_anatomical_rules(
                                db, profile, aid, mediapipe_advisory=mp_res
                            )
                            for ev in evals:
                                all_evals.append(asdict(ev))
                        rebuild_fts_index(db, profile)
                        self._send_json(
                            200,
                            {
                                "evaluated_assets": len(target_rows),
                                "mediapipe_enabled": run_mp,
                                "rule_evaluations": all_evals,
                                "mediapipe_advisories": mp_results,
                            },
                        )
                        return

                    if path == "/api/queue":
                        profile = _ensure_profile(db)
                        audit_seed = (
                            _parse_optional_str(body, "audit_seed", "audit_v1") or ""
                        ).strip() or "audit_v1"
                        panel_profile = (
                            _parse_optional_str(body, "panel_profile", "adaptive_1x1_starter") or ""
                        ).strip()
                        self._send_json(
                            200,
                            _build_queue_payload(
                                db,
                                profile,
                                audit_seed=audit_seed,
                                panel_profile=panel_profile,
                            ),
                        )
                        return

                    if path == "/api/adjudicate":
                        profile = _ensure_profile(db)
                        notes_raw = _parse_optional_str(body, "notes", None, allow_none=True)
                        blind_mode = _parse_strict_bool(body, "blind_mode", True)
                        asset_id = _parse_optional_str(body, "asset_id", "")
                        concept_id = _parse_optional_str(body, "concept_id", "")
                        relevance_state = _parse_optional_str(body, "relevance_state", "")
                        queue_origin = _parse_optional_str(body, "queue_origin", "MANUAL_REVIEW")
                        reviewer_id = _parse_optional_str(body, "reviewer_id", "owner_local")
                        assert (
                            asset_id is not None
                            and concept_id is not None
                            and relevance_state is not None
                            and queue_origin is not None
                            and reviewer_id is not None
                        )
                        rec = record_human_adjudication(
                            db,
                            asset_id=asset_id,
                            concept_id=concept_id,
                            relevance_state=relevance_state,
                            queue_origin=queue_origin,
                            reviewer_id=reviewer_id,
                            blind_mode=blind_mode,
                            notes=notes_raw,
                            profile=profile,
                        )
                        rebuild_fts_index(db, profile)
                        self._send_json(200, asdict(rec))
                        return

                    if path == "/api/split":
                        profile = _ensure_profile(db)
                        split_mode = (_parse_optional_str(body, "split_mode", "eval_only") or "").strip()
                        seed = (_parse_optional_str(body, "seed", "split_v1") or "").strip() or "split_v1"
                        eligible_only = _parse_strict_bool(body, "eligible_only", True)
                        assign = compute_source_aware_split(
                            db,
                            split_mode=split_mode,  # type: ignore[arg-type]
                            seed=seed,
                            eligible_only=eligible_only,
                        )
                        rebuild_fts_index(db, profile)
                        split_counts = {
                            name: sum(1 for v in assign.split_by_sample_id.values() if v == name)
                            for name in ("train", "val", "test")
                        }
                        self._send_json(
                            200,
                            {
                                "split_version": assign.split_version,
                                "split_digest": assign.split_digest,
                                "split_mode": split_mode,
                                "split_counts": split_counts,
                                "component_count": len(set(assign.component_by_sample_id.values())),
                                "leakage_verified": True,
                                "split_by_sample_id": dict(assign.split_by_sample_id),
                                "component_by_sample_id": dict(assign.component_by_sample_id),
                                "dup_cluster_by_sample_id": dict(assign.dup_cluster_by_sample_id),
                            },
                        )
                        return

                    if path == "/api/curation":
                        profile = _ensure_profile(db)
                        mnrl_batch_size = _parse_strict_int(
                            body.get("mnrl_batch_size", 4), "mnrl_batch_size"
                        )
                        split_mode = (_parse_optional_str(body, "split_mode", "three_split") or "").strip()
                        seed = (_parse_optional_str(body, "seed", "split_v1") or "").strip() or "split_v1"
                        audit_seed = (
                            _parse_optional_str(body, "audit_seed", "audit_v1") or ""
                        ).strip() or "audit_v1"
                        panel_profile = (
                            _parse_optional_str(body, "panel_profile", "adaptive_1x1_starter") or ""
                        ).strip()
                        require_training_rights = _parse_strict_bool(
                            body, "require_training_rights", False
                        )
                        cfg = consensus_config_for_preset(panel_profile)
                        assign = compute_source_aware_split(
                            db,
                            split_mode=split_mode,  # type: ignore[arg-type]
                            seed=seed,
                            eligible_only=True,
                        )
                        plan = generate_mnrl_candidates(
                            db,
                            profile,
                            assign,
                            mnrl_batch_size=mnrl_batch_size,
                            consensus_config=cfg,
                            require_training_rights=require_training_rights,
                            audit_seed=audit_seed,
                        )
                        self._send_json(
                            200,
                            {
                                "split_version": assign.split_version,
                                "split_digest": assign.split_digest,
                                "mnrl_batch_size": mnrl_batch_size,
                                "audit_seed": audit_seed,
                                "recalibration_halted": plan.recalibration_halted,
                                "halted_concepts": list(plan.halted_concepts),
                                "unanimous_audit_error_rate": plan.unanimous_audit_error_rate,
                                "triplet_count": len(plan.triplets),
                                "positive_count": plan.positive_count,
                                "easy_negative_count": plan.easy_negative_count,
                                "hard_negative_count": plan.hard_negative_count,
                                "packed_batch_counts": {
                                    str(bs): len(batches)
                                    for bs, batches in sorted(plan.packed_batches.items())
                                },
                                "triplets": [asdict(t) for t in plan.triplets],
                                "packed_batches": {
                                    str(bs): [[asdict(t) for t in batch] for batch in batches]
                                    for bs, batches in sorted(plan.packed_batches.items())
                                },
                            },
                        )
                        return

                    if path == "/api/stats":
                        profile = _ensure_profile(db)
                        panel_profile = (
                            _parse_optional_str(body, "panel_profile", "adaptive_1x1_starter") or ""
                        ).strip()
                        audit_seed = (
                            _parse_optional_str(body, "audit_seed", "stats_audit_v1") or ""
                        ).strip() or "stats_audit_v1"
                        cfg = consensus_config_for_preset(panel_profile)
                        assign = _load_latest_split_assignment(db)
                        st = compute_workbench_stats(
                            db,
                            profile,
                            split_assignment=assign,
                            consensus_config=cfg,
                            audit_seed=audit_seed,
                        )
                        self._send_json(200, stats_to_dict(st))
                        return

                    if path == "/api/export-preview":
                        profile = _ensure_profile(db)
                        bundle_id = _parse_optional_str(body, "bundle_id", "ft1-silver-preview-v1")
                        split_mode = _parse_optional_str(body, "split_mode", "eval_only")
                        synthetic_only = _parse_strict_bool(body, "synthetic_only", False)
                        split_seed = _parse_optional_str(body, "split_seed", "split_v1")
                        mnrl_batch_size = _parse_strict_int(
                            body.get("mnrl_batch_size", 4), "mnrl_batch_size"
                        )
                        audit_seed = _parse_optional_str(body, "audit_seed", "audit_v1")
                        require_training_rights = _parse_strict_bool(
                            body, "require_training_rights", False
                        )
                        panel_profile = (
                            _parse_optional_str(body, "panel_profile", "adaptive_1x1_starter") or ""
                        ).strip()
                        assert (
                            bundle_id is not None
                            and split_mode is not None
                            and split_seed is not None
                            and audit_seed is not None
                        )
                        cfg = consensus_config_for_preset(panel_profile)
                        preview = export_silver_bundle(
                            db,
                            ws,
                            profile,
                            bundle_id=bundle_id,
                            split_mode=split_mode,  # type: ignore[arg-type]
                            synthetic_only=synthetic_only,
                            split_seed=split_seed,
                            mnrl_batch_size=mnrl_batch_size,
                            consensus_config=cfg,
                            audit_seed=audit_seed,
                            require_training_rights=require_training_rights,
                        )
                        self._send_json(
                            200,
                            {
                                "bundle_id": preview.bundle_id,
                                "bundle_path": preview.bundle_path,
                                "bundle_dir": preview.bundle_dir,
                                "manifest_path": preview.manifest_path,
                                "sidecars": dict(preview.sidecars),
                                "triplet_count": preview.triplet_count,
                                "mnrl_batch_sizes": list(preview.mnrl_batch_sizes),
                                "recalibration_halted": preview.recalibration_halted,
                                "halted_concepts": list(preview.halted_concepts),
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
        except (SplitLeakageError, ValueError, TypeError, NotADirectoryError) as exc:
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
