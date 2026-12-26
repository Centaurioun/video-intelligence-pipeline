"""Unit tests for personal collection MATCHED provenance and legacy read reconciliation."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs.bridge import BridgeServer
from vip_fvs.collections import CollectionStore, WindowReferenceCandidate
from vip_fvs.media_presentation_contracts import HitKey
from vip_fvs.personal_delivery import (
    DeliveryWindowReferenceVerifier,
    PersonalCollectionWorkspace,
)
from vip_fvs.personal_preview_adapter import PersonalPreviewService
from vip_fvs.personal_search_receipts import _SearchHitReceiptStore


def _bridge_call(server: BridgeServer, operation: str, arguments: dict) -> dict:
    payload = json.dumps(
        {
            "protocol_version": 1,
            "request_id": f"req_{uuid.uuid4().hex[:12]}",
            "operation": operation,
            "arguments": arguments,
        }
    ).encode("utf-8")
    return json.loads(server.handle_line(payload).decode("utf-8"))


class _StubRegistry:
    def __init__(self, library_id: str, root_path: Path) -> None:
        self._library_id = library_id
        self._root_path = str(root_path)

    def get(self, key: str):
        if key != self._library_id:
            raise KeyError(key)
        return SimpleNamespace(library_id=self._library_id, root_path=self._root_path)

    def libraries(self):
        return [SimpleNamespace(library_id=self._library_id, root_path=self._root_path)]


def _stub_generation_fixtures() -> dict:
    library_id = "lib_" + "c" * 32
    generation_sha = "d" * 64
    source_sha = "e" * 64
    window_fp = "f" * 64
    occurrence_id = "occ_personal_001"
    source_revision_id = "rev_personal_001"
    window = {
        "window_fingerprint": window_fp,
        "expected_ordinal": 0,
        "stream_index": 0,
        "start_pts": 1000,
        "end_pts_exclusive": 2000,
        "timebase_num": 1,
        "timebase_den": 1000,
        "occurrence_bindings": [
            {"occurrence_id": occurrence_id, "source_revision_id": source_revision_id}
        ],
    }
    manifest = SimpleNamespace(sha256=generation_sha, included_occurrence_ids=(occurrence_id,))
    identity = SimpleNamespace(
        video_generation_id="1" * 64,
        video_revision_id="2" * 64,
        expected_coverage=[window],
    )
    entry = SimpleNamespace(
        occurrence_id=occurrence_id,
        source_revision_id=source_revision_id,
        sha256=source_sha,
        relative_path="clip.mp4",
    )
    return {
        "library_id": library_id,
        "generation": generation_sha,
        "source_sha": source_sha,
        "window_fp": window_fp,
        "occurrence_id": occurrence_id,
        "source_revision_id": source_revision_id,
        "window": window,
        "manifest": manifest,
        "identity": identity,
        "snapshot": SimpleNamespace(entries=(entry,)),
    }


def _stage_stub_search_receipt(fx: dict, query: str, compatibility_sha256: str) -> tuple[_SearchHitReceiptStore, str]:
    receipts = _SearchHitReceiptStore()
    query_sha = hashlib.sha256(query.encode("utf-8")).hexdigest()
    window = fx["window"]
    staged_hit = {
        "occurrence_id": fx["occurrence_id"],
        "source_revision_id": fx["source_revision_id"],
        "window_fingerprint": fx["window_fp"],
        "start_pts": window["start_pts"],
        "end_pts_exclusive": window["end_pts_exclusive"],
        "timebase_num": window["timebase_num"],
        "timebase_den": window["timebase_den"],
        "rank": 1,
        "score": 0.875,
    }
    receipts.stage_search_result(
        query,
        {
            "library_id": fx["library_id"],
            "generation": fx["generation"],
            "query_id": f"q-{query_sha[:16]}",
            "query_sha256": query_sha,
            "generation_id": fx["identity"].video_generation_id,
            "compatibility_sha256": compatibility_sha256,
            "hits": [staged_hit],
        },
    )
    return receipts, staged_hit["search_receipt"]


def _build_stub_personal_collection_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    """Build CollectionStore + verifier + workspace + BridgeServer without ffmpeg."""
    fx = _stub_generation_fixtures()
    library_id = fx["library_id"]
    window = fx["window"]
    compat_sha = "3" * 64
    receipts, search_receipt = _stage_stub_search_receipt(fx, "sunset over water", compat_sha)
    fake_service = SimpleNamespace(
        registry=_StubRegistry(library_id, tmp_path),
        index=tmp_path / "index",
        jobs=SimpleNamespace(),
        state=tmp_path,
        allowed=None,
        restore=lambda _item: True,
        resolve_search_receipt=receipts.resolve_receipt,
        operations=frozenset(),
    )
    monkeypatch.setattr(
        "vip_fvs.personal_library_publication.completed_generation",
        lambda _index, _lib_id, _jobs: (fx["manifest"], fx["identity"]),
    )
    monkeypatch.setattr(
        "vip_fvs.personal_library_publication.completed_generation_with_inventory",
        lambda _index, _lib_id, _jobs: (fx["manifest"], fx["identity"], fx["snapshot"]),
    )
    monkeypatch.setattr(
        "vip_fvs.personal_library_publication.compatibility_digest",
        lambda _identity: compat_sha,
    )
    monkeypatch.setattr("vip_fvs.personal_production.validate_identity", lambda _identity: None)

    db_path = tmp_path / "collections.sqlite"
    verifier = DeliveryWindowReferenceVerifier(fake_service)
    store = CollectionStore(db_path, window_reference_verifier=verifier)
    workspace = PersonalCollectionWorkspace(store, fake_service, verifier)
    server = BridgeServer(
        object(),
        library_management=fake_service,
        personal_workspace=workspace,
        personal_preview_service=PersonalPreviewService(tmp_path),
    )
    base_hit = {
        "library_id": library_id, "generation": fx["generation"],
        "occurrence_id": fx["occurrence_id"], "window_fingerprint": fx["window_fp"],
        "score": 0.875, "start_pts": window["start_pts"],
        "end_pts_exclusive": window["end_pts_exclusive"],
        "timebase_num": window["timebase_num"], "timebase_den": window["timebase_den"],
        "query": "sunset over water",
        "search_receipt": search_receipt,
    }
    return {
        **fx, "server": server, "workspace": workspace, "verifier": verifier,
        "store": store, "db_path": db_path, "base_hit": base_hit,
    }


def _make_hit_key(env: dict, query_id: str, query: str, *, row_id: int = 0) -> HitKey:
    return HitKey(
        query_id=query_id,
        query_sha256=hashlib.sha256(query.encode("utf-8")).hexdigest(),
        snapshot_sha256=env["generation"],
        compatibility_sha256="1" * 64,
        generation_id=env["generation"],
        revision_id="2" * 64,
        row_id=row_id,
        expected_ordinal=row_id,
        window_fingerprint=env["window_fp"],
        occurrence_id=env["occurrence_id"],
        source_revision_id=env["source_revision_id"],
        source_sha256=env["source_sha"],
        stream_index=0,
        start_pts=1000,
        end_pts_exclusive=2000,
        timebase_num=1,
        timebase_den=1000,
    )


def _insert_legacy_window_reference(
    conn: sqlite3.Connection, col_id: str, hit_key: HitKey, row: dict
) -> None:
    conn.execute(
        "INSERT INTO window_references "
        "(selection_id, collection_id, hit_key_json, original_query, original_rank, score, evidence_class, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            row["selection_id"],
            col_id,
            json.dumps(hit_key.to_dict(), sort_keys=True, separators=(",", ":")),
            row["query"],
            row["rank"],
            row["score"],
            "VISUALLY_OBSERVED",
            row["created_at"],
        ),
    )


@pytest.mark.parametrize(
    "label,extra",
    [
        ("omitted_defaults_to_matched", {}),
        ("explicit_matched", {"evidence_class": "MATCHED"}),
    ],
)
def test_personal_collection_add_window_preserves_matched_provenance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, label: str, extra: dict
) -> None:
    """Personal collection saves persist MATCHED provenance and never inflate to VISUALLY_OBSERVED."""
    env = _build_stub_personal_collection_env(tmp_path, monkeypatch)
    server = env["server"]
    try:
        col = _bridge_call(server, "collection_create", {"title": f"matched-{label}"})
        assert col["status"] == "OK"
        col_id = col["result"]["collection"]["collection_id"]

        hit = {**env["base_hit"], **extra}
        added = _bridge_call(server, "collection_add_window", {"collection_id": col_id, "hit": hit})
        assert added["status"] == "OK", added
        assert added["result"]["reference"]["evidence_class"] == "MATCHED"

        listed = _bridge_call(
            server, "collection_list_references", {"collection_id": col_id, "limit": 20, "offset": 0}
        )
        assert listed["status"] == "OK", listed
        assert len(listed["result"]["references"]) == 1
        assert listed["result"]["references"][0]["evidence_class"] == "MATCHED"

        with sqlite3.connect(env["db_path"]) as conn:
            rows = conn.execute(
                "SELECT evidence_class FROM window_references WHERE collection_id = ?",
                (col_id,),
            ).fetchall()
        assert rows == [("MATCHED",)]
    finally:
        server.close()


@pytest.mark.parametrize(
    "bad_evidence_class",
    [
        "VISUALLY_OBSERVED",
        "MEASURED",
        "AUDIO_OBSERVED",
        "EDITORIAL_INFERENCE",
        "matched",
        "",
        None,
        123,
        True,
        ["MATCHED"],
    ],
)
def test_personal_collection_add_window_rejects_inflated_or_invalid_evidence_class(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad_evidence_class: object
) -> None:
    """Personal collection_add_window must reject non-string or non-MATCHED evidence_class values."""
    env = _build_stub_personal_collection_env(tmp_path, monkeypatch)
    server = env["server"]
    try:
        col = _bridge_call(server, "collection_create", {"title": "reject-invalid-ec"})
        assert col["status"] == "OK"
        col_id = col["result"]["collection"]["collection_id"]

        hit = {**env["base_hit"], "evidence_class": bad_evidence_class}
        resp = _bridge_call(server, "collection_add_window", {"collection_id": col_id, "hit": hit})
        assert resp["status"] == "ERROR", resp
        error_code = resp.get("error_code") or (resp.get("result") or {}).get("error_code")
        assert error_code == "COLLECTION_WINDOW_REFERENCE_INVALID"
    finally:
        server.close()


def test_delivery_window_reference_verifier_enforces_matched_evidence_class(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DeliveryWindowReferenceVerifier.verify accepts MATCHED and rejects non-MATCHED personal candidates."""
    env = _build_stub_personal_collection_env(tmp_path, monkeypatch)
    verifier = env["verifier"]
    workspace = env["workspace"]
    try:
        col = workspace.store.create("verifier-guard")
        query = "sunset over water"
        hit_key = _make_hit_key(env, f"personal:{env['library_id']}", query)
        matched_candidate = WindowReferenceCandidate(
            hit_key=hit_key,
            original_query=query,
            original_rank=1,
            score=0.9,
            evidence_class="MATCHED",
        )
        verified = verifier.verify(matched_candidate)
        assert verified.evidence_class == "MATCHED"

        for bad_class in ("VISUALLY_OBSERVED", "MEASURED", "AUDIO_OBSERVED", None, 42):
            bad_candidate = WindowReferenceCandidate(
                hit_key=hit_key,
                original_query=query,
                original_rank=1,
                score=0.9,
                evidence_class=bad_class,  # type: ignore[arg-type]
            )
            with pytest.raises(ValueError, match="COLLECTION_WINDOW_REFERENCE_INVALID"):
                verifier.verify(bad_candidate)
            with pytest.raises(ValueError, match="COLLECTION_WINDOW_REFERENCE_INVALID"):
                workspace.add_window_reference(col.collection_id, bad_candidate)
    finally:
        env["server"].close()


def test_personal_collection_legacy_visually_observed_row_projects_matched_without_mutating_sqlite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Pre-fix personal VISUALLY_OBSERVED rows project as MATCHED on read without mutating SQLite or schema v2."""
    env = _build_stub_personal_collection_env(tmp_path, monkeypatch)
    server = env["server"]
    try:
        col = _bridge_call(server, "collection_create", {"title": "legacy-reconcile"})
        assert col["status"] == "OK"
        col_id = col["result"]["collection"]["collection_id"]

        personal_sel_id = str(uuid.uuid4())
        non_personal_sel_id = str(uuid.uuid4())
        personal_key = _make_hit_key(env, f"personal:{env['library_id']}", "pre-fix personal search", row_id=0)
        non_personal_key = _make_hit_key(env, "q-nonpersonal-1", "non-personal visual observation", row_id=1)

        with sqlite3.connect(env["db_path"]) as conn:
            _insert_legacy_window_reference(
                conn,
                col_id,
                personal_key,
                {
                    "selection_id": personal_sel_id,
                    "query": "pre-fix personal search",
                    "rank": 1,
                    "score": 0.92,
                    "created_at": "2026-12-01T00:00:00.000000+00:00",
                },
            )
            _insert_legacy_window_reference(
                conn,
                col_id,
                non_personal_key,
                {
                    "selection_id": non_personal_sel_id,
                    "query": "non-personal visual observation",
                    "rank": 2,
                    "score": 0.81,
                    "created_at": "2026-12-01T00:00:01.000000+00:00",
                },
            )
            conn.commit()

        listed = _bridge_call(
            server, "collection_list_references", {"collection_id": col_id, "limit": 20, "offset": 0}
        )
        assert listed["status"] == "OK", listed
        by_id = {r["selection_id"]: r for r in listed["result"]["references"]}
        assert by_id[personal_sel_id]["evidence_class"] == "MATCHED"
        assert by_id[non_personal_sel_id]["evidence_class"] == "VISUALLY_OBSERVED"

        with sqlite3.connect(env["db_path"]) as conn:
            stored = dict(
                conn.execute(
                    "SELECT selection_id, evidence_class FROM window_references WHERE collection_id = ?",
                    (col_id,),
                ).fetchall()
            )
            user_version = conn.execute("PRAGMA user_version").fetchone()[0]
        assert stored == {
            personal_sel_id: "VISUALLY_OBSERVED",
            non_personal_sel_id: "VISUALLY_OBSERVED",
        }
        assert user_version == 2
    finally:
        server.close()
