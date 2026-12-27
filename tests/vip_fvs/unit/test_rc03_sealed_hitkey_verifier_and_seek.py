"""Model-free unit regressions for RC03 sealed HitKey verification and seek coordinate checks."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

if str(Path(__file__).parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).parent))

from test_rc03_staged_search_receipt_provenance import (
    _build_env,
    _close_env,
    _make_generation,
)

from vip_fvs import personal_delivery as pd
from vip_fvs import personal_library_publication as pub
from vip_fvs.collections import WindowReferenceCandidate
from vip_fvs.media_presentation_contracts import HitKey
from vip_fvs.personal_delivery import DeliveryWindowReferenceVerifier


def _valid_candidate_from_env(
    env: dict, *, library_id: str | None = None, query: str = "sunset"
) -> tuple[HitKey, WindowReferenceCandidate]:
    lid = library_id or env["lib_a"]
    manifest, identity, snapshot = env["active"][lid]
    window = identity.expected_coverage[0]
    binding = window["occurrence_bindings"][0]
    entry = snapshot.entries[0]
    q_sha = hashlib.sha256(query.encode("utf-8")).hexdigest()
    hk = HitKey(
        query_id=f"q-{q_sha[:16]}",
        query_sha256=q_sha,
        snapshot_sha256=manifest.sha256,
        compatibility_sha256=pub.compatibility_digest(identity),
        generation_id=identity.video_generation_id,
        revision_id=identity.video_revision_id,
        row_id=0,
        expected_ordinal=int(window.get("expected_ordinal", 0)),
        window_fingerprint=window["window_fingerprint"],
        occurrence_id=binding["occurrence_id"],
        source_revision_id=binding["source_revision_id"],
        source_sha256=entry.sha256,
        stream_index=int(window["stream_index"]),
        start_pts=int(window["start_pts"]),
        end_pts_exclusive=int(window["end_pts_exclusive"]),
        timebase_num=int(window["timebase_num"]),
        timebase_den=int(window["timebase_den"]),
    )
    cand = WindowReferenceCandidate(
        hit_key=hk,
        original_query=query,
        original_rank=1,
        score=0.9,
        evidence_class="MATCHED",
    )
    return hk, cand


def _tamper_stored_hitkey_json(db_path: Path, selection_id: str, mutation: tuple[str, int]) -> None:
    field_name, mutated_value = mutation
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT hit_key_json FROM window_references WHERE selection_id = ?", (selection_id,)
        ).fetchone()
        assert row is not None
        payload = json.loads(row[0])
        payload[field_name] = mutated_value
        conn.execute(
            "UPDATE window_references SET hit_key_json = ? WHERE selection_id = ?",
            (json.dumps(payload, separators=(",", ":")), selection_id),
        )
        conn.commit()


_SEALED_FIELD_MUTATIONS: list[tuple[str, object, str]] = [
    ("snapshot_sha256", "9" * 64, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
    ("compatibility_sha256", "9" * 64, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
    ("generation_id", "gen_tampered", "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
    ("revision_id", "rev_tampered", "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
    ("row_id", 1, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
    ("expected_ordinal", 99, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
    ("source_revision_id", "srev_tampered", "SOURCE_REVISION_DRIFT"),
    ("source_sha256", "8" * 64, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
    ("stream_index", 1, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
    ("start_pts", 123, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
    ("end_pts_exclusive", 9999, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
    ("timebase_num", 2, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
    ("timebase_den", 2997, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
]


@pytest.mark.parametrize("case", _SEALED_FIELD_MUTATIONS, ids=[c[0] for c in _SEALED_FIELD_MUTATIONS])
def test_delivery_window_reference_verifier_rejects_every_tampered_sealed_hitkey_field(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    case: tuple[str, object, str],
) -> None:
    """DeliveryWindowReferenceVerifier must reject any mismatch across all sealed HitKey fields."""
    field_name, mutated_value, expected_match = case
    env = _build_env(tmp_path, monkeypatch)
    try:
        verifier = DeliveryWindowReferenceVerifier(env["service"])
        hk, valid_cand = _valid_candidate_from_env(env)
        assert verifier.verify(valid_cand).hit_key == hk

        tampered_hk = replace(hk, query_id=f"personal:{env['lib_a']}", **{field_name: mutated_value})
        tampered_cand = WindowReferenceCandidate(
            hit_key=tampered_hk,
            original_query=valid_cand.original_query,
            original_rank=valid_cand.original_rank,
            score=valid_cand.score,
            evidence_class="MATCHED",
        )
        with pytest.raises(ValueError, match=expected_match):
            verifier.verify(tampered_cand)
    finally:
        _close_env(env)


def test_delivery_window_reference_verifier_rejects_non_hitkey_and_missing_snapshot_entry(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DeliveryWindowReferenceVerifier must require exact HitKey type and fail closed if inventory entry is missing."""
    class _HitKeySubclass(HitKey):
        pass

    env = _build_env(tmp_path, monkeypatch)
    try:
        verifier = DeliveryWindowReferenceVerifier(env["service"])
        hk, valid_cand = _valid_candidate_from_env(env)

        for bad_hit_key in (hk.to_dict(), _HitKeySubclass(**hk.to_dict())):
            bad_cand = WindowReferenceCandidate(
                hit_key=bad_hit_key,  # type: ignore[arg-type]
                original_query=valid_cand.original_query,
                original_rank=1,
                score=0.9,
                evidence_class="MATCHED",
            )
            with pytest.raises(ValueError, match="INVALID_HIT_KEY"):
                verifier.verify(bad_cand)

        manifest, identity, _snapshot = env["active"][env["lib_a"]]
        env["active"][env["lib_a"]] = (manifest, identity, SimpleNamespace(entries=()))
        with pytest.raises(ValueError, match="WINDOW_REFERENCE_NOT_FOUND"):
            verifier.verify(valid_cand)
    finally:
        _close_env(env)


_SEEK_COORDINATE_MUTATIONS: list[tuple[str, int]] = [
    ("stream_index", 1),
    ("start_pts", 450),
    ("end_pts_exclusive", 12345),
    ("timebase_num", 2),
    ("timebase_den", 2997),
]


@pytest.mark.parametrize("mutation", _SEEK_COORDINATE_MUTATIONS, ids=[m[0] for m in _SEEK_COORDINATE_MUTATIONS])
def test_collection_seek_request_rejects_tampered_sqlite_hitkey_coordinates_before_playback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mutation: tuple[str, int],
) -> None:
    """collection_seek_request must reject tampered stream/PTS/timebase in SQLite before touching disk."""
    from vip_fvs import _personal_playback_auth as auth_mod

    env = _build_env(tmp_path, monkeypatch)
    try:
        workspace = env["server"]._personal_workspace
        col = workspace.store.create("Seek Tamper")
        _hk, valid_cand = _valid_candidate_from_env(env)
        sel_id = workspace.add_window_reference(col.collection_id, valid_cand)["reference"]["selection_id"]

        resolve_calls: list[tuple] = []
        verify_calls: list[tuple] = []
        monkeypatch.setattr(pd, "resolve_playback", lambda *args, **kwargs: resolve_calls.append(args))
        monkeypatch.setattr(auth_mod, "_verify_pinned_source_metadata", lambda *args, **kwargs: verify_calls.append(args))

        ok = workspace.collection_seek_request(col.collection_id, sel_id)
        assert ok["status"] == "OK", ok
        assert ok["resolution_state"] == "AUTHORIZED_AT_RESOLUTION_TIME"
        assert len(verify_calls) == 1
        assert resolve_calls == []

        _tamper_stored_hitkey_json(env["state"] / "collections.sqlite3", sel_id, mutation)
        verify_calls.clear()
        resolve_calls.clear()
        denied = workspace.collection_seek_request(col.collection_id, sel_id)
        assert denied == {
            "status": "UNAVAILABLE",
            "error_code": "SOURCE_SEEK_UNAVAILABLE",
            "source_locator": None,
        }
        assert verify_calls == []
        assert resolve_calls == []
    finally:
        _close_env(env)


def test_collection_seek_request_survives_cross_generation_reindex(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """collection_seek_request remains AUTHORIZED_AT_RESOLUTION_TIME after library reindex with same source and timing."""
    from vip_fvs import _personal_playback_auth as auth_mod

    env = _build_env(tmp_path, monkeypatch)
    try:
        workspace = env["server"]._personal_workspace
        col = workspace.store.create("Cross Gen Seek")
        _hk, valid_cand = _valid_candidate_from_env(env)
        sel_id = workspace.add_window_reference(col.collection_id, valid_cand)["reference"]["selection_id"]

        env["active"][env["lib_a"]] = _make_generation(manifest_sha="7" * 64, generation_id="8" * 64)
        b_manifest, b_identity, b_snapshot = env["active"][env["lib_b"]]
        env["active"][env["lib_b"]] = (
            b_manifest,
            SimpleNamespace(**{**b_identity.__dict__, "expected_coverage": ()}),
            b_snapshot,
        )
        monkeypatch.setattr(pd, "resolve_playback", lambda *args, **kwargs: None)
        monkeypatch.setattr(auth_mod, "_verify_pinned_source_metadata", lambda *args, **kwargs: None)

        res = workspace.collection_seek_request(col.collection_id, sel_id)
        assert res["status"] == "OK", res
        assert res["resolution_state"] == "AUTHORIZED_AT_RESOLUTION_TIME"
        _manifest, identity, snapshot = env["active"][env["lib_a"]]
        window = identity.expected_coverage[0]
        binding = window["occurrence_bindings"][0]
        entry = snapshot.entries[0]
        assert res["seek_request"] == {
            "selection_kind": "WINDOW",
            "occurrence_id": binding["occurrence_id"],
            "source_revision_id": binding["source_revision_id"],
            "source_sha256": entry.sha256,
            "stream_index": int(window["stream_index"]),
            "target_pts": int(window["start_pts"]),
            "end_pts_exclusive": int(window["end_pts_exclusive"]),
            "timebase_num": int(window["timebase_num"]),
            "timebase_den": int(window["timebase_den"]),
        }
    finally:
        _close_env(env)
