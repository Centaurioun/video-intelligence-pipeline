import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

_INTEGRATION_DIR = Path(__file__).resolve().parent
_UNIT_DIR = _INTEGRATION_DIR.parent / "unit"
for _dir in (_INTEGRATION_DIR, _UNIT_DIR):
    if str(_dir) not in sys.path:
        sys.path.insert(0, str(_dir))

from vip_fvs.bridge import BridgeServer


def test_aggregate_library_search_uses_shared_executor_and_closes_session(tmp_path):
    from gate0.canonical_json import canonical_bytes
    from test_personal_local_library_session import _authorization
    from vip_fvs.bridge import BridgeServer
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchHit, PersonalLocalLibrarySearchResult,
    )
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchSession, PersonalLocalLibrarySearchSessionAuthorization,
    )
    from vip_fvs.eg2_runtime import (
        OrderedVideoFrame, OrderedVideoWindow, ordered_video_window_fingerprint,
    )

    state_root = tmp_path / "state"
    state_root.mkdir()
    identity_path = tmp_path / "identity.json"
    identity_path.write_bytes(b"fixture")
    auth_value = _authorization(_root=state_root, _direct_path=identity_path, query_budget=4, constructor_budget=4)
    raw = canonical_bytes(auth_value)
    auth = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    session = PersonalLocalLibrarySearchSession(
        authorization=auth, directory=tmp_path / "sessions" / "library", initialize=True,
    )
    window_fingerprint = ordered_video_window_fingerprint(OrderedVideoWindow(
        source_sha256="a" * 64, stream_index=0, start_pts=45, end_pts_exclusive=90,
        timebase_num=1, timebase_den=30, construction_id="fixture-construction-v1",
        sampling_policy_id="fixture-policy", sampling_policy_version=1,
        frames=(OrderedVideoFrame("frame-1", 45, "b" * 64, None),),
    ))

    class Executor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            lease.construction_gate.record_constructor_completion()
            lease.record_outcome("COMPLETED", constructor_entries=1,
                query_encoding_attempts=1, query_encoding_successes=1)
            return PersonalLocalLibrarySearchResult(
                query_id=lease.query_id, snapshot_sha256=lease.snapshot_sha256,
                query_sha256=hashlib.sha256(lease.query.encode()).hexdigest(),
                compatibility_sha256=auth_value["compatibility_sha256"],
                hits=(PersonalLocalLibrarySearchHit(
                    rank=1, score=.75, generation_id="generation-a", revision_id="revision-a",
                    row_id=1, expected_ordinal=0, window_fingerprint=window_fingerprint,
                    occurrence_id="occurrence-a", source_revision_id="source-revision-a",
                    source_sha256="a" * 64, stream_index=0, start_pts=45,
                    end_pts_exclusive=90, timebase_num=1, timebase_den=30,
                    processor_receipt={"processor_id": "synthetic-processor"},
                    policy={"sampling_policy_id": "fixture-policy"},
                ),),
            )

    server = BridgeServer(object(), personal_local_library_search_session=session,
                          personal_local_library_search_executor=Executor())
    request = json.dumps({"protocol_version": 1, "request_id": "aggregate-1",
        "operation": "search_personal_local_library",
        "arguments": {"query": "find it", "top_k": 1}}).encode()
    response = json.loads(server.handle_line(request))
    assert response["status"] == "OK"
    result = response["result"]
    assert set(result) == {"query_id", "snapshot_sha256", "query_sha256", "compatibility_sha256", "hits"}
    assert response["status"] == "OK"
    assert "status" not in result and "operation" not in result
    assert result["query_id"] and result["snapshot_sha256"] == auth_value["snapshot_sha256"]
    hit = result["hits"][0]
    assert hit["occurrence_id"] == "occurrence-a"
    assert hit["source_revision_id"] == "source-revision-a"
    assert (hit["start_pts"], hit["end_pts_exclusive"], hit["timebase_num"], hit["timebase_den"]) == (45, 90, 1, 30)
    assert hit["expected_ordinal"] == 0 and hit["window_fingerprint"] == window_fingerprint
    from vip_fvs.media_presentation_contracts import HitKey
    HitKey.from_dict({**{key: result[key] for key in (
        "query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256",
    )}, **{key: hit[key] for key in HitKey.FIELDS - {
        "query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256",
    }}})
    assert hit["processor_receipt"] == {"processor_id": "synthetic-processor"}
    assert hit["policy"] == {"sampling_policy_id": "fixture-policy"}
    assert hit["evidence_class"] == "MATCHED" and hit["binding_eligible"] is False
    payload = json.dumps(result, allow_nan=False)
    assert json.loads(payload)["hits"][0] == hit
    assert "source_path" not in payload and str(tmp_path) not in payload
    assert "search_personal_local_library" in server.operations
    assert "media_accept_snapshot" in server.operations
    assert "media_manifest" not in server.operations
    acknowledgement = json.loads(server.handle_line(json.dumps({
        "protocol_version": 1, "request_id": "aggregate-ack",
        "operation": "media_accept_snapshot",
        "arguments": {key: result[key] for key in (
            "query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256",
        )},
    }).encode()))
    assert acknowledgement["status"] == "OK"
    assert acknowledgement["result"] == {
        "status": "OK", "query_id": result["query_id"], "accepted_hit_count": 1,
    }
    server.close()
    assert session._closed


def test_bridge_close_closes_all_owned_sessions_after_workspace_failure():
    closed = []

    class Resource:
        def __init__(self, name, *, error=None):
            self.name = name
            self.error = error

        def close(self):
            closed.append(self.name)
            if self.error is not None:
                raise self.error

    workspace_error = RuntimeError("workspace close failed")
    server = BridgeServer(
        object(),
        local_v2_session=Resource("local_v2"),
        personal_local_session=Resource("personal_local"),
        personal_local_library_search_session=Resource("library_search"),
    )
    server._workspace = Resource("workspace", error=workspace_error)

    try:
        server.close()
    except RuntimeError as error:
        assert error is workspace_error
    else:
        raise AssertionError("workspace shutdown failure must remain visible")

    assert closed == ["workspace", "local_v2", "personal_local", "library_search"]


def test_personal_local_bridge_keeps_session_refusal_and_no_match_states():
    class AcceptedSession:
        def __init__(self):
            self.calls = []

        def search(self, query, *, top_k):
            self.calls.append((query, top_k))
            if query == "refused":
                raise ValueError("SESSION_QUERY_BUDGET_EXHAUSTED")
            return SimpleNamespace(query=query, hits=()), SimpleNamespace(
                query_attempt_id="attempt-2", generation_id="generation-2",
                revision_id="revision-2", hit_count=0,
            )

    session = AcceptedSession()
    server = BridgeServer(object(), personal_local_session=session)
    def send(request_id, query):
        return json.loads(server.handle_line(json.dumps({
            "protocol_version": 1, "request_id": request_id,
            "operation": "search_personal_local", "arguments": {"query": query},
        }).encode()))

    no_match = send("personal-2", "nothing")
    refused = send("personal-3", "refused")
    assert no_match["status"] == "NO_MATCH"
    assert no_match["result"]["hits"] == []
    assert no_match["result"]["evidence"]["hit_count"] == 0
    assert refused["status"] == "ERROR"
    assert refused["result"]["error_code"] == "SESSION_QUERY_BUDGET_EXHAUSTED"
    assert refused["result"]["hits"] == []
    assert session.calls == [("nothing", 10), ("refused", 10)]


def test_desktop_bridge_generated_discovery_preview_and_selection_lifecycle(tmp_path, monkeypatch):
    """Exercise one generated catalog/search/inspect/save/reopen/seek-ready journey."""
    import base64
    import io
    import sys
    from pathlib import Path

    from PIL import Image

    from gate0.canonical_json import canonical_bytes
    from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory
    from gate0.policy import PolicyDecision
    from vip_fvs.cli import _fake_runtime
    from vip_fvs.collections import VerifiedWindowReference
    from vip_fvs.discovery_service import DiscoveryExecutionContext
    from vip_fvs.preview_catalog import preview_configuration
    from vip_fvs.source_playback_policy import SourcePlaybackAuthorization
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchHit, PersonalLocalLibrarySearchResult,
    )
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchSession, PersonalLocalLibrarySearchSessionAuthorization,
    )
    from vip_fvs.source_adapter import load_multi_source_manifest

    from test_media_presentation import _fixture as media_fixture
    from test_personal_local_library_session import _authorization
    from test_desktop_shared_retrieval import _build_desktop_fixtures

    fx = _build_desktop_fixtures(tmp_path / "workspace")
    runtime = _fake_runtime()
    manifest = load_multi_source_manifest(fx["manifest_path"])
    cache_root = tmp_path / "preview-cache"
    cache_root.mkdir()
    source = manifest.entries[0]
    occurrence_id = "occ-ballet-1"
    discovery_authorization = PolicyDecision(
        "policy-ballet-1", (source.revision_id,), "DISCOVER", "SYNTHETIC",
        ("source_manifest", "discovery_authorization"), "LOCAL_ONLY", "LOCAL",
        "2030-01-01T00:00:00Z", None, "e" * 64, "ALLOW", True,
    )
    inventory = build_inventory(
        (SourceOccurrence(occurrence_id, source.revision_id, source.content_id, source.source_path),),
        {source.revision_id: ProbeEvidence(
            {"streams": [{"index": source.selected_stream_index, "codec_type": "video"}]},
            (1, 1000),
        )},
        discovery_authorization,
        now="2026-12-01T00:00:00Z",
    )
    assert inventory.inventory_digest == source.inventory_digest, (
        inventory.inventory_digest, source.inventory_digest,
    )
    image_buffer = io.BytesIO()
    Image.new("RGB", (32, 24), (30, 90, 140)).save(image_buffer, format="JPEG")
    image_bytes = image_buffer.getvalue()
    preview_ref = "synthetic-preview-1"
    (cache_root / preview_ref).write_bytes(image_bytes)
    preview_row = {
        "source_revision_id": source.revision_id,
        "configuration": preview_configuration("CONTACT_SHEET", source.selected_stream_index),
        "preview_ref": preview_ref,
        "preview_kind": "CONTACT_SHEET",
        "stream_index": source.selected_stream_index,
        "requested_sample_offsets_seconds": [0, 1, 2, 3, 4, 5],
        "artifact_sha256": hashlib.sha256(image_bytes).hexdigest(),
    }
    preview_body = {"entries": [preview_row]}
    catalog_bytes = canonical_bytes({
        **preview_body,
        "catalog_sha256": hashlib.sha256(canonical_bytes(preview_body)).hexdigest(),
    })
    (cache_root / "catalog.json").write_bytes(catalog_bytes)
    playback_authorization = SourcePlaybackAuthorization(
        "playback-policy-ballet", (source.revision_id,), "SOURCE_PLAYBACK", "SYNTHETIC",
        ("source_media",), "LOCAL_ONLY", "SOURCE_REFERENCE", "2030-01-01T00:00:00Z",
        None, "f" * 64, "ALLOW", True,
    )
    playback_authorized = {"enabled": False}
    context = DiscoveryExecutionContext(
        index_root=fx["index_root"], manifest=manifest, runtime=runtime,
        semantic_space=runtime.semantic_space, engine=PersistentLocalSemanticIndexEngine(),
        allow_verified_multi_occurrence_attribution=True,
        inventory_payloads=(inventory,),
        preview_cache_root=cache_root,
        source_playback_policy_resolver=lambda revision_id: (
            playback_authorization
            if playback_authorized["enabled"] and revision_id == source.revision_id else None
        ),
        source_playback_egress_manifest_digest="f" * 64,
    )

    state_root = tmp_path / "library-state"
    state_root.mkdir()
    identity_path = tmp_path / "identity.json"
    identity_path.write_bytes(b"generated identity fixture")
    auth_value = _authorization(_root=state_root, _direct_path=identity_path, query_budget=4, constructor_budget=4)
    raw_auth = canonical_bytes(auth_value)
    auth = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        raw_auth, expected_sha256=hashlib.sha256(raw_auth).hexdigest(),
    )
    search_session = PersonalLocalLibrarySearchSession(
        authorization=auth, directory=tmp_path / "library-session", initialize=True,
    )

    class Executor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            lease.construction_gate.record_constructor_completion()
            lease.record_outcome("COMPLETED", constructor_entries=1,
                query_encoding_attempts=1, query_encoding_successes=1)
            return PersonalLocalLibrarySearchResult(
                query_id=lease.query_id, snapshot_sha256=lease.snapshot_sha256,
                query_sha256=hashlib.sha256(lease.query.encode()).hexdigest(),
                compatibility_sha256=auth_value["compatibility_sha256"],
                hits=(PersonalLocalLibrarySearchHit(
                    rank=1, score=.75, generation_id="generation-a", revision_id="revision-a",
                    row_id=1, expected_ordinal=0, window_fingerprint="a" * 64,
                    occurrence_id=occurrence_id, source_revision_id=source.revision_id,
                    source_sha256=source.source_sha256, stream_index=source.selected_stream_index,
                    start_pts=1001, end_pts_exclusive=2003, timebase_num=1001, timebase_den=30000,
                    processor_receipt={"processor_id": "synthetic-processor"},
                    policy={"sampling_policy_id": "fixture-policy"},
                ),),
            )

    class WindowVerifier:
        def verify(self, candidate):
            return VerifiedWindowReference(
                candidate.hit_key, candidate.original_query, candidate.original_rank,
                candidate.score, candidate.evidence_class,
            )

    service, *_ = media_fixture(tmp_path / "media-presentation")
    collections_path = fx["collections_db"]
    server = BridgeServer(
        context, collections_path=collections_path,
        personal_local_library_search_session=search_session,
        personal_local_library_search_executor=Executor(),
    )

    def exchange(request_id, operation, arguments):
        return json.loads(server.handle_line(json.dumps({
            "protocol_version": 1, "request_id": request_id,
            "operation": operation, "arguments": arguments,
        }, separators=(",", ":")).encode()))

    try:
        catalog = exchange("catalog", "media_catalog", {
            "filter": {}, "limit": 10, "offset": 0,
        })
        assert catalog["status"] == "OK"
        assert catalog["result"]["declared_count"] == 1
        assert catalog["result"]["items"][0]["index_state"] == "INDEXED"
        assert catalog["result"]["items"][0]["presence_state"] == "PRESENT"

        collection = exchange("collection", "collection_create", {"title": "Synthetic discovery"})
        collection_id = collection["result"]["collection"]["collection_id"]
        point_search = exchange("point-search", "search", {"query": "arabesque", "top_k": 3})
        assert point_search["status"] == "OK" and point_search["result"]["candidates"]
        point_candidate = point_search["result"]["candidates"][0]
        playback = exchange("playback-refused", "source_playback", {
            "candidate_ref": point_candidate["candidate_ref"],
        })
        assert playback["status"] == "UNAVAILABLE"
        assert playback["result"]["error_code"] == "SOURCE_PLAYBACK_UNAVAILABLE"
        assert playback["result"]["source_locator"] is None
        point_saved = exchange("point-save", "collection_add_candidate", {
            "collection_id": collection_id, "candidate_ref": point_candidate["candidate_ref"],
        })
        assert point_saved["status"] == "OK", point_saved
        point = point_saved["result"]["selection"]
        assert (point["occurrence_id"], point["revision_id"], point["stream_index"],
                point["pts"], point["timebase_num"], point["timebase_den"]) == (
            occurrence_id, source.revision_id, source.selected_stream_index,
            point_candidate["source_sample_pts"], point_candidate["source_timebase_num"],
            point_candidate["source_timebase_den"],
        )
        unauthorized_seek = exchange("point-seek-denied", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": point["selection_id"],
        })
        assert unauthorized_seek["status"] == "UNAVAILABLE"
        assert unauthorized_seek["result"]["error_code"] == "SOURCE_SEEK_UNAVAILABLE"
        playback_authorized["enabled"] = True
        seek_point = exchange("point-seek", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": point["selection_id"],
        })
        assert seek_point["status"] == "OK", seek_point
        assert seek_point["result"]["seek_request"] == {
            "selection_kind": "POINT", "occurrence_id": occurrence_id,
            "source_revision_id": source.revision_id, "source_sha256": source.source_sha256,
            "stream_index": source.selected_stream_index, "target_pts": point["pts"],
            "timebase_num": point["timebase_num"], "timebase_den": point["timebase_den"],
        }
        assert str(source.source_path) not in json.dumps(seek_point)

        preview = exchange("preview", "cached_preview", {
            "candidate_ref": point_candidate["candidate_ref"], "preview_kind": "CONTACT_SHEET",
        })
        assert preview["status"] == "OK"
        assert preview["result"]["availability"] == "AVAILABLE"
        assert base64.b64decode(preview["result"]["preview_bytes_base64"]) == image_bytes
        assert preview["result"]["timing_basis"] == "REQUESTED_OFFSETS_NOT_NATIVE_PTS"

        searched = exchange("window-search", "search_personal_local_library", {
            "query": "synthetic ballet search", "top_k": 1,
        })
        assert searched["status"] == "OK" and len(searched["result"]["hits"]) == 1
        result, hit = searched["result"], searched["result"]["hits"][0]
        hit_identity = {name: result[name] for name in (
            "query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256")}
        hit_identity.update({name: hit[name] for name in (
            "generation_id", "revision_id", "row_id", "expected_ordinal", "window_fingerprint",
            "occurrence_id", "source_revision_id", "source_sha256", "stream_index", "start_pts",
            "end_pts_exclusive", "timebase_num", "timebase_den")})
        from vip_fvs.media_presentation_contracts import HitKey
        HitKey.from_dict(hit_identity)
        assert server._accepted_media_hits._staged
        ack = exchange("ack", "media_accept_snapshot", {name: result[name] for name in (
            "query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256")})
        assert ack["status"] == "OK" and ack["result"]["accepted_hit_count"] == 1, ack
        window_saved = exchange("window-save", "collection_add_window", {
            "collection_id": collection_id, "hit": hit_identity,
        })
        assert window_saved["status"] == "OK"
        window = window_saved["result"]["reference"]
        assert (window["hit_key"]["start_pts"], window["hit_key"]["end_pts_exclusive"],
                window["hit_key"]["timebase_num"], window["hit_key"]["timebase_den"]) == (
            1001, 2003, 1001, 30000,
        )
        seek_window = exchange("window-seek", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": window["selection_id"],
        })
        assert seek_window["status"] == "OK", seek_window
        assert seek_window["result"]["seek_request"] == {
            "selection_kind": "WINDOW", "occurrence_id": occurrence_id,
            "source_revision_id": source.revision_id, "source_sha256": source.source_sha256,
            "stream_index": source.selected_stream_index, "target_pts": 1001,
            "end_pts_exclusive": 2003, "timebase_num": 1001, "timebase_den": 30000,
        }
        assert str(source.source_path) not in json.dumps(seek_window)

        server.close()
        server = BridgeServer(
            context, collections_path=collections_path,
            media_presentation_service=service,
            window_reference_verifier=WindowVerifier(),
        )
        reopened = exchange("reopen", "collection_detail", {"collection_id": collection_id})
        assert reopened["status"] == "OK"
        saved_point = next(row for row in reopened["result"]["selections"]
                           if row["selection_id"] == point["selection_id"])
        saved_window = exchange("window-list", "collection_list_references", {
            "collection_id": collection_id, "limit": 50, "offset": 0,
        })["result"]["references"]
        assert saved_point["current_identity_state"] == "MATCHED"
        assert saved_point["source_availability"] == "AVAILABLE"
        assert exchange("seek-after-reopen", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": point["selection_id"],
        })["status"] == "OK"
        assert saved_window == [window]

        from dataclasses import replace
        workspace = server._workspace
        original_list_selections = workspace.collections.list_selections
        monkeypatch.setattr(workspace.collections, "list_selections", lambda cid, *, limit=50, offset=0: [
            replace(row, timebase_num=0) if row.selection_id == point["selection_id"] else row
            for row in original_list_selections(cid, limit=limit, offset=offset)
        ])
        invalid_time = exchange("seek-invalid-timebase", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": point["selection_id"],
        })
        assert invalid_time["status"] == "UNAVAILABLE"
        assert invalid_time["result"]["source_locator"] is None
        monkeypatch.setattr(workspace.collections, "list_selections", lambda cid, *, limit=50, offset=0: [
            replace(row, timebase_num=2, timebase_den=60) if row.selection_id == point["selection_id"] else row
            for row in original_list_selections(cid, limit=limit, offset=offset)
        ])
        non_reduced_point = exchange("seek-non-reduced-point-timebase", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": point["selection_id"],
        })
        assert non_reduced_point["status"] == "UNAVAILABLE"
        assert non_reduced_point["result"]["error_code"] == "SOURCE_SEEK_UNAVAILABLE"
        assert non_reduced_point["result"]["source_locator"] is None
        monkeypatch.setattr(workspace.collections, "list_selections", lambda cid, *, limit=50, offset=0: [
            replace(row, pts=-4, timebase_num=1, timebase_den=30) if row.selection_id == point["selection_id"] else row
            for row in original_list_selections(cid, limit=limit, offset=offset)
        ])
        neg_pts_point = exchange("seek-negative-pts-point", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": point["selection_id"],
        })
        assert neg_pts_point["status"] == "OK"
        assert neg_pts_point["result"]["seek_request"]["target_pts"] == -4
        assert neg_pts_point["result"]["seek_request"]["timebase_num"] == 1
        assert neg_pts_point["result"]["seek_request"]["timebase_den"] == 30
        monkeypatch.setattr(workspace.collections, "list_selections", original_list_selections)

        original_manifest = workspace.context.manifest
        duplicate_entry = original_manifest.entries[0]
        ambiguous_entries = tuple(sorted((
            duplicate_entry,
            replace(duplicate_entry, revision_id="other-revision",
                    source_path=duplicate_entry.source_path.with_name("other-source.mp4")),
        ), key=lambda entry: (entry.revision_id.encode(), str(entry.source_path).encode())))
        workspace.context = replace(
            workspace.context,
            manifest=replace(original_manifest, entries=ambiguous_entries),
        )
        original_occurrence_id = workspace._occurrence_id
        monkeypatch.setattr(workspace, "_occurrence_id", lambda _entry: occurrence_id)
        ambiguous = exchange("seek-ambiguous-occurrence", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": point["selection_id"],
        })
        assert ambiguous["status"] == "UNAVAILABLE"
        workspace.context = replace(
            workspace.context,
            manifest=replace(original_manifest, entries=(replace(duplicate_entry, revision_id="changed-revision"),)),
        )
        changed_identity = exchange("seek-changed-revision", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": point["selection_id"],
        })
        assert changed_identity["status"] == "UNAVAILABLE"
        monkeypatch.setattr(workspace, "_occurrence_id", original_occurrence_id)
        workspace.context = replace(workspace.context, manifest=original_manifest)

        original_source_bytes = source.source_path.read_bytes()
        source.source_path.write_bytes(original_source_bytes + b"changed-after-save")
        changed_bytes_seek = exchange("seek-changed-bytes", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": point["selection_id"],
        })
        assert changed_bytes_seek["status"] == "UNAVAILABLE"
        source.source_path.write_bytes(original_source_bytes)

        source.source_path.rename(source.source_path.with_suffix(".offline"))
        offline = exchange("offline-catalog", "media_catalog", {
            "filter": {"presence": "MISSING"}, "limit": 10, "offset": 0,
        })
        assert offline["status"] == "OK" and offline["result"]["filtered_count"] == 1
        still_saved = exchange("offline-detail", "collection_detail", {"collection_id": collection_id})
        assert still_saved["status"] == "OK"
        assert len(still_saved["result"]["selections"]) == 1
        assert still_saved["result"]["selections"][0]["source_availability"] == "UNAVAILABLE"
        denied_seek = exchange("seek-offline", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": point["selection_id"],
        })
        assert denied_seek["status"] == "UNAVAILABLE"
        assert denied_seek["result"]["error_code"] == "SOURCE_SEEK_UNAVAILABLE"
        assert denied_seek["result"]["source_locator"] is None
        removed = exchange("remove-point", "collection_remove_selection", {
            "collection_id": collection_id, "selection_id": point["selection_id"],
        })
        assert removed["status"] == "OK"
        removed_seek = exchange("seek-removed", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": point["selection_id"],
        })
        assert removed_seek["status"] == "UNAVAILABLE"
        still_cached = exchange("offline-preview", "cached_preview", {
            "candidate_ref": point_candidate["candidate_ref"], "preview_kind": "CONTACT_SHEET",
        })
        assert still_cached["status"] == "OK"
        assert still_cached["result"]["availability"] == "AVAILABLE"
        assert len(exchange("offline-window-list", "collection_list_references", {
            "collection_id": collection_id, "limit": 50, "offset": 0,
        })["result"]["references"]) == 1
    finally:
        server.close()
        search_session.close()


def test_aggregate_library_search_returns_structured_error_codes_without_leaking_exceptions(tmp_path):
    from gate0.canonical_json import canonical_bytes
    from test_personal_local_library_session import _authorization
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchDenied,
        PersonalLocalLibrarySearchSession,
        PersonalLocalLibrarySearchSessionAuthorization,
    )

    state_root = tmp_path / "state"
    state_root.mkdir()
    identity_path = tmp_path / "identity.json"
    identity_path.write_bytes(b"fixture")
    auth_value = _authorization(_root=state_root, _direct_path=identity_path, query_budget=4, constructor_budget=4)
    raw = canonical_bytes(auth_value)
    auth = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    session = PersonalLocalLibrarySearchSession(
        authorization=auth, directory=tmp_path / "sessions" / "library", initialize=True,
    )

    class FailingExecutor:
        def __init__(self):
            self.exc = ModuleNotFoundError("No module named 'sentence_transformers'")

        def execute(self, _lease):
            raise self.exc

    executor = FailingExecutor()
    server = BridgeServer(
        object(),
        personal_local_library_search_session=session,
        personal_local_library_search_executor=executor,
    )

    def send(request_id, query="find it"):
        return json.loads(server.handle_line(json.dumps({
            "protocol_version": 1,
            "request_id": request_id,
            "operation": "search_personal_local_library",
            "arguments": {"query": query, "top_k": 1},
        }).encode()))

    try:
        mod_err = send("err-mod")
        assert mod_err["status"] == "ERROR"
        assert mod_err["result"] == {
            "status": "ERROR",
            "error_code": "PERSONAL_LOCAL_LIBRARY_SEARCH_FAILED",
            "hits": [],
        }
        assert "ModuleNotFoundError" not in json.dumps(mod_err)

        executor.exc = RuntimeError("/private/secret/path")
        rt_err = send("err-rt")
        assert rt_err["status"] == "ERROR"
        assert rt_err["result"] == {
            "status": "ERROR",
            "error_code": "PERSONAL_LOCAL_LIBRARY_SEARCH_FAILED",
            "hits": [],
        }
        assert "/private/secret/path" not in json.dumps(rt_err)

        executor.exc = ValueError("freeform lowercase details")
        val_err = send("err-val")
        assert val_err["status"] == "ERROR"
        assert val_err["result"] == {
            "status": "ERROR",
            "error_code": "PERSONAL_LOCAL_LIBRARY_SEARCH_FAILED",
            "hits": [],
        }

        executor.exc = PersonalLocalLibrarySearchDenied("LIBRARY_RESOURCE_LIMIT_EXCEEDED:rss=999")
        structured_err = send("err-structured")
        assert structured_err["status"] == "ERROR"
        assert structured_err["result"] == {
            "status": "ERROR",
            "error_code": "LIBRARY_RESOURCE_LIMIT_EXCEEDED",
            "hits": [],
        }
    finally:
        server.close()


def test_bridge_subprocess_fake_embedder_library_search_accept_save_and_seek_allow_deny(monkeypatch, tmp_path):
    import os
    import subprocess
    import sys
    from dataclasses import replace
    from pathlib import Path

    import numpy as np

    from gate0.canonical_json import canonical_bytes
    from gate0.identity import opaque_id
    from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory
    from gate0.policy import PolicyDecision
    from persistent_local_index.video_persistence import VideoBuildSpec
    from tests.vip_fvs.unit.test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from tests.vip_fvs.integration.test_personal_local_library_search import _bounds, _make_member
    from tests.vip_fvs.unit.test_personal_local_library_session import _authorization
    from vip_fvs.media_presentation_contracts import HitKey
    from vip_fvs.personal_local_library_artifacts import publish_library_snapshot
    from vip_fvs.personal_local_library_search import (
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session
    from vip_fvs.source_adapter import (
        MultiSourceManifest,
        SourceManifestEntry,
        _canonical_manifest_bytes,
        _manifest_body,
    )

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    profile = profiles[1]
    source_path = tmp_path / "ballet-sample.mp4"
    source_bytes = b"synthetic-ballet-sample-bytes"
    source_path.write_bytes(source_bytes)
    source_sha256 = hashlib.sha256(source_bytes).hexdigest()

    original_fixture = VideoBuildSpec.synthetic_fixture

    def custom_fixture(*, window_start_pts=0):
        spec = original_fixture(window_start_pts=window_start_pts)
        return replace(
            spec,
            declared_inventory=tuple(dict(row, source_sha256=source_sha256) for row in spec.declared_inventory),
            expected_coverage=tuple(dict(row, source_sha256=source_sha256) for row in spec.expected_coverage),
        )

    import test_personal_local_video as video_contracts
    base_preview = video_contracts._preview_payload()
    monkeypatch.setattr(video_contracts, "_preview_payload", lambda: {
        **base_preview,
        "resource_ceilings": {
            **base_preview["resource_ceilings"],
            "max_rss_bytes": 2 * 1024 * 1024 * 1024,
            "max_mps_driver_bytes": 2 * 1024 * 1024 * 1024,
            "max_temp_bytes": 64 * 1024 * 1024,
        },
        "retention_policy": {
            **base_preview["retention_policy"],
            "expires_after_days": 3650,
        },
    })

    vector = np.zeros(profile.dimension, dtype=np.float32)
    vector[0] = 1.0
    occurrence_id = "occurrence-bridge-a"
    member, compatibility, _startup, _completion, _terminal = _make_member(
        monkeypatch, tmp_path, attempt_id="bridge-member-a", occurrence_id=occurrence_id,
        profile=profile, vector=vector,
        window_timing={
            "start_pts": 1001, "end_pts_exclusive": 2003,
            "timebase_num": 1001, "timebase_den": 30000,
        },
        original_fixture=custom_fixture,
    )
    library_root = tmp_path / "output"
    snapshot = publish_library_snapshot(
        state_root=library_root, members=(member,), compatibility=compatibility,
        preparation_bounds=_bounds(),
    )
    direct_path = tmp_path / "direct-modality.json"
    direct_path.write_bytes(canonical_bytes(identity.canonical_record()))
    direct_sha = hashlib.sha256(direct_path.read_bytes()).hexdigest()
    auth_value = _authorization(
        _root=library_root,
        _direct_path=direct_path,
        query_budget=2,
        constructor_budget=2,
    )
    auth_value.update({
        "members": [member.to_dict()],
        "snapshot_sha256": snapshot.sha256,
        "compatibility_sha256": compatibility.sha256,
        "runtime_identity": identity.runtime_identity,
        "expires_at": "2030-01-10T12:02:00Z",
        "direct_modality_identity_sha256": direct_sha,
        "query_implementation_sha256": current_personal_local_library_search_implementation_sha256(),
        "library_implementation_sha256": current_personal_local_library_implementation_sha256(),
        "max_vector_bytes": 20_000,
        "max_artifact_bytes": 4_000_000,
        "max_member_artifact_bytes": 2_000_000,
        "max_window_rows": 10,
        "max_result_candidates": 10,
        "max_top_k": 5,
        "max_rss_bytes": 2 * 1024 * 1024 * 1024,
        "max_mps_driver_bytes": 2 * 1024 * 1024 * 1024,
        "max_temp_bytes": 64 * 1024 * 1024,
    })
    auth_raw = canonical_bytes(auth_value)
    auth_sha = hashlib.sha256(auth_raw).hexdigest()
    auth_path = tmp_path / "library-auth.json"
    auth_path.write_bytes(auth_raw)
    preview = {name: auth_value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    init_session = initialize_new_authorized_library_session(
        trusted_local_preview=preview,
        stable_authorization_record=auth_raw,
        expected_authorization_sha256=auth_sha,
    )
    init_session.close()

    # Desktop bridge manifest, source manifest, playback policy, and collections DB
    desktop_root = tmp_path / "desktop"
    desktop_root.mkdir()
    index_root = desktop_root / "indexes"
    index_root.mkdir()
    collections_db = index_root / "collections.sqlite3"
    collections_db.touch()

    discovery_auth = PolicyDecision(
        "policy-bridge-1", (member.source_revision_id,), "DISCOVER", "SYNTHETIC",
        ("source_manifest", "discovery_authorization"), "LOCAL_ONLY", "LOCAL",
        "2030-01-01T00:00:00Z", None, "e" * 64, "ALLOW", True,
    )
    inventory = build_inventory(
        (SourceOccurrence(occurrence_id, member.source_revision_id, "content-bridge-1", source_path),),
        {member.source_revision_id: ProbeEvidence({"streams": [{"index": 0, "codec_type": "video"}]}, (1, 1000))},
        discovery_auth,
        now="2026-12-01T00:00:00Z",
    )
    sm_doc = {"records": list(inventory.source_records), "revision_ids": [member.source_revision_id]}
    sm_bytes = _canonical_manifest_bytes(sm_doc)
    sm_digest = hashlib.sha256(sm_bytes).hexdigest()
    sm_path = desktop_root / "source_manifest.json"
    sm_path.write_bytes(sm_bytes)
    sm_artifact_id = opaque_id("artifact", {"type": "source_manifest.json", "digest": sm_digest})

    entry = SourceManifestEntry(
        member.source_revision_id, "content-bridge-1", source_path, source_sha256, 0,
        "unique_probe", inventory.inventory_digest, discovery_auth.policy_decision_id,
        "PRESERVED", sm_artifact_id, sm_digest, occurrence_id, "VERIFIED",
    )
    manifest_body = _manifest_body((entry,))
    manifest_body["manifest_digest"] = hashlib.sha256(_canonical_manifest_bytes(manifest_body)).hexdigest()
    manifest_path = desktop_root / "manifest.json"
    manifest_path.write_bytes(_canonical_manifest_bytes(manifest_body))

    egress_digest = "f" * 64
    policy_path = desktop_root / "playback_policy.json"

    def write_policy(decision: str) -> None:
        policy_path.write_text(json.dumps({
            "expected_egress_manifest_digest": egress_digest,
            "decisions": [{
                "policy_decision_id": f"playback-{decision.lower()}",
                "revision_scope": [member.source_revision_id],
                "purpose": "SOURCE_PLAYBACK",
                "sensitivity_consent": "SYNTHETIC",
                "allowed_artifact_types": ["source_media"],
                "provider_model_boundary": "LOCAL_ONLY",
                "retention_class": "SOURCE_REFERENCE",
                "expires_at": "2030-01-01T00:00:00Z",
                "revocation_ref": None,
                "egress_manifest_digest": egress_digest,
                "decision": decision,
                "effective_at_use": True,
            }],
        }), encoding="utf-8")

    write_policy("ALLOW")

    repo_root = Path(__file__).resolve().parents[3]
    env = dict(
        os.environ,
        PYTHONPATH=f"{repo_root / 'src'}:{repo_root / 'experiments'}",
        PYTHONDONTWRITEBYTECODE="1",
    )
    proc = subprocess.Popen(
        [
            sys.executable, "-m", "vip_fvs.bridge",
            "--manifest", str(manifest_path),
            "--source-manifest-json", str(sm_path),
            "--attribute-verified-occurrences",
            "--source-playback-policy", str(policy_path),
            "--index-root", str(index_root),
            "--collections-db", str(collections_db),
            "--fake-embedder",
            "--personal-local-library-search-authorization-record", str(auth_path),
            "--expected-personal-local-library-search-authorization-sha256", auth_sha,
            "--personal-local-library-model-root", str(model_root),
            "--personal-local-library-model-revision", identity.model_revision,
            "--personal-local-library-weights-sha256", identity.weights_sha256,
            "--personal-local-library-processor-digest", identity.processor_digest,
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        cwd=repo_root,
    )
    assert proc.stdin is not None and proc.stdout is not None

    def rpc(request_id: str, operation: str, arguments: dict):
        proc.stdin.write(json.dumps({
            "protocol_version": 1,
            "request_id": request_id,
            "operation": operation,
            "arguments": arguments,
        }, separators=(",", ":")) + "\n")
        proc.stdin.flush()
        line = proc.stdout.readline()
        assert line, f"bridge exited early: stderr={proc.stderr.read() if proc.stderr else ''}"
        return json.loads(line)

    try:
        searched = rpc("lib-1", "search_personal_local_library", {"query": "find the leap", "top_k": 1})
        assert searched["status"] == "OK", searched
        result = searched["result"]
        assert set(result) == {"query_id", "snapshot_sha256", "query_sha256", "compatibility_sha256", "hits"}
        assert len(result["hits"]) == 1
        hit = result["hits"][0]

        ack = rpc("ack-1", "media_accept_snapshot", {
            key: result[key] for key in ("query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256")
        })
        assert ack["status"] == "OK", ack
        assert ack["result"] == {"status": "OK", "query_id": result["query_id"], "accepted_hit_count": 1}

        created = rpc("col-1", "collection_create", {"title": "Subprocess saved"})
        assert created["status"] == "OK", created
        collection_id = created["result"]["collection"]["collection_id"]

        hit_identity = {key: result[key] for key in (
            "query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256"
        )}
        hit_identity.update({key: hit[key] for key in HitKey.FIELDS - set(hit_identity)})
        saved = rpc("win-1", "collection_add_window", {"collection_id": collection_id, "hit": hit_identity})
        assert saved["status"] == "OK", saved
        selection_id = saved["result"]["reference"]["selection_id"]

        allowed = rpc("seek-allow", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": selection_id,
        })
        assert allowed["status"] == "OK", allowed
        assert allowed["result"]["seek_request"] == {
            "selection_kind": "WINDOW",
            "occurrence_id": occurrence_id,
            "source_revision_id": member.source_revision_id,
            "source_sha256": source_sha256,
            "stream_index": 0,
            "target_pts": 1001,
            "end_pts_exclusive": 2003,
            "timebase_num": 1001,
            "timebase_den": 30000,
        }

        write_policy("DENY")
        denied = rpc("seek-deny", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": selection_id,
        })
        assert denied["status"] == "UNAVAILABLE", denied
        assert denied["result"] == {
            "status": "UNAVAILABLE",
            "error_code": "SOURCE_SEEK_UNAVAILABLE",
            "source_locator": None,
        }
        proc.stdin.close()
        assert proc.wait(timeout=15) == 0
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)


def test_bridge_cli_accepts_allowed_inventory_root_directory_and_refuses_symlink(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    from test_desktop_shared_retrieval import _build_desktop_fixtures

    fixtures = _build_desktop_fixtures(tmp_path / "workspace")
    inventory_root = fixtures["source_manifest_path"].parent
    symlink_root = tmp_path / "symlink_inventory_root"
    symlink_root.symlink_to(inventory_root, target_is_directory=True)

    repo_root = Path(__file__).resolve().parents[3]
    env = dict(
        os.environ,
        PYTHONPATH=f"{repo_root / 'src'}:{repo_root / 'experiments'}",
        PYTHONDONTWRITEBYTECODE="1",
    )
    base_cmd = [
        sys.executable, "-m", "vip_fvs.bridge",
        "--manifest", str(fixtures["manifest_path"]),
        "--source-manifest-json", str(fixtures["source_manifest_path"]),
        "--attribute-verified-occurrences",
        "--index-root", str(fixtures["index_root"]),
        "--collections-db", str(fixtures["collections_db"]),
        "--fake-embedder",
    ]
    request_line = json.dumps({
        "protocol_version": 1,
        "request_id": "inv-1",
        "operation": "media_catalog",
        "arguments": {"filter": {}, "limit": 10, "offset": 0},
    }, separators=(",", ":")) + "\n"

    valid = subprocess.run(
        [*base_cmd, "--allowed-inventory-root", str(inventory_root)],
        input=request_line,
        capture_output=True,
        text=True,
        env=env,
        cwd=repo_root,
        timeout=15,
    )
    assert valid.returncode == 0, valid.stderr
    assert valid.stderr == ""
    response = json.loads(valid.stdout.strip())
    assert response["status"] == "OK"
    assert response["result"]["declared_count"] == 1

    symlinked = subprocess.run(
        [*base_cmd, "--allowed-inventory-root", str(symlink_root)],
        input=request_line,
        capture_output=True,
        text=True,
        env=env,
        cwd=repo_root,
        timeout=15,
    )
    assert symlinked.returncode == 2
    assert symlinked.stderr.strip() == "BRIDGE_STARTUP_FAILED:INVENTORY_ROOT_SYMLINK_REFUSED"


def test_d12_d13_d21_bridge_refusals_window_matrix_hybrid_and_differential(tmp_path, monkeypatch):
    """Verify D12 preview refusals + offline cached view, D13 WINDOW negative matrix,
    search_hybrid candidate_ref lifecycle, and D21 Workspace vs Personal Local differential."""
    import base64
    import io
    from dataclasses import replace
    from PIL import Image

    from gate0.canonical_json import canonical_bytes
    from test_desktop_shared_retrieval import _build_desktop_fixtures
    from test_media_presentation import _fixture as media_fixture
    from test_personal_local_library_session import _authorization
    from vip_fvs.cli import _fake_runtime
    from vip_fvs.collections import VerifiedWindowReference
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchHit,
        PersonalLocalLibrarySearchResult,
    )
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchSession,
        PersonalLocalLibrarySearchSessionAuthorization,
    )
    from vip_fvs.preview_catalog import preview_configuration
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    from vip_fvs.source_adapter import load_multi_source_manifest
    from vip_fvs.source_playback_policy import SourcePlaybackAuthorization
    from vip_fvs.trusted_discovery_context import build_trusted_discovery_context

    fx = _build_desktop_fixtures(tmp_path / "workspace")
    runtime = _fake_runtime()
    manifest = load_multi_source_manifest(fx["manifest_path"])
    source = manifest.entries[0]
    occurrence_id = "occ-ballet-1"
    cache_root = tmp_path / "preview-cache"
    cache_root.mkdir()

    buf = io.BytesIO()
    Image.new("RGB", (24, 18), (40, 120, 200)).save(buf, format="JPEG")
    valid_preview_bytes = buf.getvalue()
    preview_ref = "valid-contact-sheet"
    (cache_root / preview_ref).write_bytes(valid_preview_bytes)
    preview_row = {
        "source_revision_id": source.revision_id,
        "configuration": preview_configuration("CONTACT_SHEET", source.selected_stream_index),
        "preview_ref": preview_ref,
        "preview_kind": "CONTACT_SHEET",
        "stream_index": source.selected_stream_index,
        "requested_sample_offsets_seconds": [0, 1, 2, 3, 4, 5],
        "artifact_sha256": hashlib.sha256(valid_preview_bytes).hexdigest(),
    }
    preview_body = {"entries": [preview_row]}
    (cache_root / "catalog.json").write_bytes(canonical_bytes({
        **preview_body,
        "catalog_sha256": hashlib.sha256(canonical_bytes(preview_body)).hexdigest(),
    }))

    playback_auth = SourcePlaybackAuthorization(
        "playback-policy-d21", (source.revision_id,), "SOURCE_PLAYBACK", "SYNTHETIC",
        ("source_media",), "LOCAL_ONLY", "SOURCE_REFERENCE", "2030-01-01T00:00:00Z",
        None, "f" * 64, "ALLOW", True,
    )
    policy_enabled = {"allow": True}
    context = build_trusted_discovery_context(
        index_root=fx["index_root"],
        manifest=manifest,
        runtime=runtime,
        semantic_space=runtime.semantic_space,
        engine=PersistentLocalSemanticIndexEngine(),
        allow_verified_multi_occurrence_attribution=True,
        source_manifest_paths=(fx["source_manifest_path"],),
        preview_cache_root=cache_root,
        source_playback_policy_resolver=lambda rev: (
            playback_auth if policy_enabled["allow"] and rev == source.revision_id else None
        ),
        source_playback_egress_manifest_digest="f" * 64,
        hybrid_config_path=fx["hybrid_cfg_path"],
    )

    # Personal Local test-fixture sessions (reopen-only fixture, zero auth record issuance)
    state_root = tmp_path / "lib-state"
    state_root.mkdir()
    identity_path = tmp_path / "identity.json"
    identity_path.write_bytes(b"generated identity fixture")
    auth_value = _authorization(_root=state_root, _direct_path=identity_path, query_budget=4, constructor_budget=4)
    raw_auth = canonical_bytes(auth_value)
    auth = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        raw_auth, expected_sha256=hashlib.sha256(raw_auth).hexdigest(),
    )
    lib_session = PersonalLocalLibrarySearchSession(
        authorization=auth, directory=tmp_path / "lib-session", initialize=True,
    )

    class LibExecutor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            lease.construction_gate.record_constructor_completion()
            lease.record_outcome("COMPLETED", constructor_entries=1,
                                 query_encoding_attempts=1, query_encoding_successes=1)
            return PersonalLocalLibrarySearchResult(
                query_id=lease.query_id, snapshot_sha256=lease.snapshot_sha256,
                query_sha256=hashlib.sha256(lease.query.encode()).hexdigest(),
                compatibility_sha256=auth_value["compatibility_sha256"],
                hits=(PersonalLocalLibrarySearchHit(
                    rank=1, score=0.88, generation_id="generation-a", revision_id="revision-a",
                    row_id=0, expected_ordinal=0, window_fingerprint="a" * 64,
                    occurrence_id=occurrence_id, source_revision_id=source.revision_id,
                    source_sha256=source.source_sha256, stream_index=source.selected_stream_index,
                    start_pts=0, end_pts_exclusive=1000, timebase_num=1, timebase_den=1000,
                    processor_receipt={"processor_id": "synthetic-processor"},
                    policy={"sampling_policy_id": "fixture-policy"},
                ),),
            )

    class PersonalSessionStub:
        def close(self):
            pass

        def search(self, query, *, top_k):
            return SimpleNamespace(
                query=query,
                hits=(SimpleNamespace(
                    rank=1, score=0.77, generation_id="gen-pl", revision_id="rev-pl",
                    video_space_id="space-pl", vector_row_id=0, expected_ordinal=0,
                    window_fingerprint="b" * 64, source_sha256=source.source_sha256,
                    stream_index=0, start_pts=0, end_pts_exclusive=1000,
                    timebase_num=1, timebase_den=1000,
                    occurrence_bindings=(SimpleNamespace(
                        occurrence_id=occurrence_id, source_revision_id=source.revision_id,
                    ),),
                    evidence_class="MATCHED", binding_eligible=False,
                ),),
            ), SimpleNamespace(
                query_attempt_id="attempt-pl", generation_id="gen-pl",
                revision_id="rev-pl", hit_count=1,
            )

    class WindowVerifier:
        def verify(self, candidate):
            return VerifiedWindowReference(
                candidate.hit_key, candidate.original_query, candidate.original_rank,
                candidate.score, candidate.evidence_class,
            )

    media_svc, *_ = media_fixture(tmp_path / "media-pres")

    def rpc(srv, req_id, op, args=None):
        return json.loads(srv.handle_line(json.dumps({
            "protocol_version": 1,
            "request_id": req_id,
            "operation": op,
            "arguments": {} if args is None else args,
        }, separators=(",", ":")).encode()))

    # A. Workspace-only Bridge vs Personal-fixture Bridge differential (D21)
    ws_only_srv = BridgeServer(context, collections_path=fx["collections_db"])
    try:
        assert rpc(ws_only_srv, "pl-unavail", "search_personal_local", {"query": "arabesque"})["result"]["error_code"] == "PERSONAL_LOCAL_SESSION_UNAVAILABLE"
        assert rpc(ws_only_srv, "pl-lib-unavail", "search_personal_local_library", {"query": "arabesque"})["result"]["error_code"] == "PERSONAL_LOCAL_LIBRARY_SESSION_UNAVAILABLE"

        # search_hybrid returns candidate_ref (with binding_eligible=False) and works across detail/preview/playback/save/similarity!
        hyb = rpc(ws_only_srv, "hyb-1", "search_hybrid", {"query": "arabesque", "top_k": 5, "per_query_top_k": 2})
        assert hyb["status"] == "OK"
        hyb_cands = hyb["result"]["candidates"]
        assert len(hyb_cands) >= 2
        assert all(isinstance(c["candidate_ref"], str) and c["candidate_ref"] for c in hyb_cands)
        assert all(c["binding_eligible"] is False for c in hyb_cands)
        # Verify both hybrid and lexical-only candidates support inspection/playback/preview/save/similarity
        lex_only = next(c for c in hyb_cands if not c["has_dense_evidence"] and c["has_lexical_evidence"])
        hyb_hit = next(c for c in hyb_cands if c["has_dense_evidence"])
        for tag, cand in (("hyb", hyb_hit), ("lex", lex_only)):
            ref = cand["candidate_ref"]
            assert rpc(ws_only_srv, f"det-{tag}", "candidate_detail", {"candidate_ref": ref})["status"] == "OK"
            pb = rpc(ws_only_srv, f"pb-{tag}", "source_playback", {"candidate_ref": ref})
            assert pb["status"] == "OK" and pb["result"]["availability"] == "AVAILABLE"
            pv = rpc(ws_only_srv, f"pv-{tag}", "cached_preview", {"candidate_ref": ref, "preview_kind": "CONTACT_SHEET"})
            assert pv["status"] == "OK" and base64.b64decode(pv["result"]["preview_bytes_base64"]) == valid_preview_bytes
            sim = rpc(ws_only_srv, f"sim-{tag}", "similarity", {"candidate_ref": ref, "mode": "moment", "top_k": 2})
            assert sim["status"] in ("OK", "NO_MATCH") and sim["result"]["error_code"] is None
            assert sim["result"]["index_availability"] == "AVAILABLE"

        col_id = rpc(ws_only_srv, "col-c", "collection_create", {"title": "Hybrid + Window"})["result"]["collection"]["collection_id"]
        saved_hyb = rpc(ws_only_srv, "save-hyb", "collection_add_candidate", {
            "collection_id": col_id, "candidate_ref": hyb_hit["candidate_ref"],
        })
        assert saved_hyb["status"] == "OK"

        # D21 incompatible / forged candidate_ref and missing authority refusals
        for op, args, expected_status, expected_err in (
            ("candidate_detail", {"candidate_ref": "forged-ref"}, "ERROR", "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"),
            ("source_playback", {"candidate_ref": "forged-ref"}, "ERROR", "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"),
            ("cached_preview", {"candidate_ref": "forged-ref", "preview_kind": "CONTACT_SHEET"}, "UNAVAILABLE", "CACHED_PREVIEW_UNAVAILABLE"),
            ("similarity", {"candidate_ref": "forged-ref", "mode": "moment", "top_k": 2}, "ERROR", "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"),
            ("collection_add_candidate", {"collection_id": col_id, "candidate_ref": "forged-ref"}, "ERROR", "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"),
        ):
            r = rpc(ws_only_srv, f"bad-ref-{op}", op, args)
            assert r["status"] == expected_status
            err = r.get("error_code") or (r.get("result") or {}).get("error_code")
            assert err == expected_err

        # D21 incompatible index binding (STALE / INCOMPATIBLE)
        stale_ws = ws_only_srv._workspace
        stale_ws._index_binding = lambda: {"manifest_digest": "0" * 64, "generation_id": "g", "space_id": "s"}
        assert rpc(ws_only_srv, "stale-lib", "library", {"limit": 10, "offset": 0})["result"]["sources"][0]["index_evidence_state"] == "STALE"
        assert rpc(ws_only_srv, "stale-mgr", "index_manager")["result"]["index_evidence_state"] == "NOT_VERIFIED"
        stale_ws._index_binding = lambda: {"manifest_digest": manifest.manifest_digest, "generation_id": "wrong-gen", "space_id": "wrong-space"}
        assert rpc(ws_only_srv, "inc-lib", "library", {"limit": 10, "offset": 0})["result"]["sources"][0]["index_evidence_state"] == "INCOMPATIBLE"

        # D21 missing playback authority refusal
        policy_enabled["allow"] = False
        assert rpc(ws_only_srv, "no-auth-pb", "source_playback", {"candidate_ref": hyb_hit["candidate_ref"]})["status"] == "UNAVAILABLE"
        assert rpc(ws_only_srv, "no-auth-id-pb", "source_identity_playback", {"occurrence_id": occurrence_id})["status"] == "UNAVAILABLE"
        policy_enabled["allow"] = True

        # D12 missing preview kind + corrupt preview refusal + offline source with cached preview still viewable
        assert rpc(ws_only_srv, "miss-pv", "cached_preview", {
            "candidate_ref": hyb_hit["candidate_ref"], "preview_kind": "FILMSTRIP",
        })["result"]["error_code"] == "CACHED_PREVIEW_UNAVAILABLE"
        assert rpc(ws_only_srv, "miss-pv-id", "cached_preview_identity", {
            "occurrence_id": occurrence_id, "preview_kind": "FILMSTRIP",
        })["result"]["error_code"] == "CACHED_PREVIEW_UNAVAILABLE"

        (cache_root / preview_ref).write_bytes(b"corrupted-jpeg")
        assert rpc(ws_only_srv, "bad-pv", "cached_preview", {
            "candidate_ref": hyb_hit["candidate_ref"], "preview_kind": "CONTACT_SHEET",
        })["result"]["error_code"] == "CACHED_PREVIEW_UNAVAILABLE"
        assert rpc(ws_only_srv, "bad-pv-id", "cached_preview_identity", {
            "occurrence_id": occurrence_id, "preview_kind": "CONTACT_SHEET",
        })["result"]["error_code"] == "CACHED_PREVIEW_UNAVAILABLE"
        assert rpc(ws_only_srv, "bad-pv-lib", "library", {"limit": 10, "offset": 0})["result"]["sources"][0]["preview_availability"] == "UNAVAILABLE"
        (cache_root / preview_ref).write_bytes(valid_preview_bytes)

        # Offline / deleted source: playback refused, cached preview still viewable!
        orig_bytes = source.source_path.read_bytes()
        offline_path = source.source_path.with_suffix(".offline")
        source.source_path.rename(offline_path)
        assert rpc(ws_only_srv, "off-pb", "source_playback", {"candidate_ref": hyb_hit["candidate_ref"]})["result"]["error_code"] == "SOURCE_PLAYBACK_UNAVAILABLE"
        assert rpc(ws_only_srv, "off-id-pb", "source_identity_playback", {"occurrence_id": occurrence_id})["result"]["error_code"] == "SOURCE_PLAYBACK_UNAVAILABLE"
        still_pv = rpc(ws_only_srv, "off-pv", "cached_preview", {"candidate_ref": hyb_hit["candidate_ref"], "preview_kind": "CONTACT_SHEET"})
        still_pv_id = rpc(ws_only_srv, "off-pv-id", "cached_preview_identity", {"occurrence_id": occurrence_id, "preview_kind": "CONTACT_SHEET"})
        assert still_pv["status"] == "OK" and base64.b64decode(still_pv["result"]["preview_bytes_base64"]) == valid_preview_bytes
        assert still_pv_id["status"] == "OK" and base64.b64decode(still_pv_id["result"]["preview_bytes_base64"]) == valid_preview_bytes
        offline_path.rename(source.source_path)
        assert source.source_path.read_bytes() == orig_bytes
    finally:
        ws_only_srv.close()

    # B. Personal-fixture Bridge differential + D13 WINDOW lifecycle & negative validity matrix
    pl_srv = BridgeServer(
        context,
        collections_path=fx["collections_db"],
        personal_local_session=PersonalSessionStub(),
        personal_local_library_search_session=lib_session,
        personal_local_library_search_executor=LibExecutor(),
        media_presentation_service=media_svc,
        window_reference_verifier=WindowVerifier(),
    )
    try:
        pl_res = rpc(pl_srv, "pl-search", "search_personal_local", {"query": "arabesque", "top_k": 1})
        assert pl_res["status"] == "OK"
        assert "candidate_ref" not in pl_res["result"]["hits"][0]
        assert pl_res["result"]["hits"][0]["playback_state"] == "NOT_REQUESTED"

        lib_res = rpc(pl_srv, "lib-search", "search_personal_local_library", {"query": "arabesque", "top_k": 1})["result"]
        hit = lib_res["hits"][0]
        hit_identity = {k: lib_res[k] for k in ("query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256")}
        hit_identity.update({k: hit[k] for k in (
            "generation_id", "revision_id", "row_id", "expected_ordinal", "window_fingerprint",
            "occurrence_id", "source_revision_id", "source_sha256", "stream_index", "start_pts",
            "end_pts_exclusive", "timebase_num", "timebase_den",
        )})
        col2 = rpc(pl_srv, "col2", "collection_create", {"title": "Window Lifecycle"})["result"]["collection"]["collection_id"]
        # Unacknowledged hit must fail closed
        assert rpc(pl_srv, "unack-save", "collection_add_window", {"collection_id": col2, "hit": hit_identity})["result"]["error_code"] == "COLLECTION_WINDOW_HIT_UNACKNOWLEDGED"
        assert rpc(pl_srv, "ack-ok", "media_accept_snapshot", {k: lib_res[k] for k in ("query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256")})["status"] == "OK"
        win_saved = rpc(pl_srv, "win-save", "collection_add_window", {"collection_id": col2, "hit": hit_identity})
        assert win_saved["status"] == "OK"
        win_sel_id = win_saved["result"]["reference"]["selection_id"]
    finally:
        pl_srv.close()

    # Reopen across restart and test D13 negative validity matrix + removal
    reopened = BridgeServer(context, collections_path=fx["collections_db"])
    try:
        assert len(rpc(reopened, "list-w", "collection_list_references", {"collection_id": col2})["result"]["references"]) == 1
        assert rpc(reopened, "seek-ok", "collection_seek_request", {"collection_id": col2, "selection_id": win_sel_id})["status"] == "OK"

        ws = reopened._workspace
        orig_manifest = ws.context.manifest
        # 1. Swapped revision rejection
        ws.context = replace(ws.context, manifest=replace(orig_manifest, entries=(replace(source, revision_id="swapped-rev"),)))
        assert rpc(reopened, "seek-swap", "collection_seek_request", {"collection_id": col2, "selection_id": win_sel_id})["result"]["error_code"] == "SOURCE_SEEK_UNAVAILABLE"

        # 2. Ambiguous occurrence & conflicting stream rejection
        dup_occ_entries = tuple(sorted((
            replace(source, occurrence_id=occurrence_id, occurrence_identity_state="VERIFIED"),
            replace(
                source,
                revision_id="other-rev",
                selected_stream_index=1,
                source_path=source.source_path.with_name("other.mp4"),
                occurrence_id=occurrence_id,
                occurrence_identity_state="VERIFIED",
            ),
        ), key=lambda e: (e.revision_id.encode("utf-8"), str(e.source_path).encode("utf-8"))))
        ws.context = replace(ws.context, manifest=replace(orig_manifest, entries=dup_occ_entries))
        assert rpc(reopened, "seek-ambig-occ", "collection_seek_request", {"collection_id": col2, "selection_id": win_sel_id})["result"]["error_code"] == "SOURCE_SEEK_UNAVAILABLE"

        dup_rev_entries = (
            source,
            replace(source, selected_stream_index=1, source_path=source.source_path.with_name("other-stream.mp4")),
        )
        ws.context = replace(
            ws.context,
            manifest=SimpleNamespace(
                entries=dup_rev_entries,
                manifest_digest=orig_manifest.manifest_digest,
                schema_version=orig_manifest.schema_version,
            ),
        )
        assert rpc(reopened, "seek-ambig-stream", "collection_seek_request", {"collection_id": col2, "selection_id": win_sel_id})["result"]["error_code"] == "SOURCE_SEEK_UNAVAILABLE"
        ws.context = replace(ws.context, manifest=orig_manifest)

        # 3. Unavailable original (tampered bytes) rejection
        orig = source.source_path.read_bytes()
        source.source_path.write_bytes(orig + b"tamper")
        assert rpc(reopened, "seek-tamper", "collection_seek_request", {"collection_id": col2, "selection_id": win_sel_id})["result"]["error_code"] == "SOURCE_SEEK_UNAVAILABLE"
        source.source_path.write_bytes(orig)

        # 3b. Non-reduced window timebase rejection + negative PTS preservation
        orig_list_windows = ws.collections.list_window_references
        monkeypatch.setattr(ws.collections, "list_window_references", lambda cid, *, limit=50, offset=0: [
            replace(row, hit_key=replace(row.hit_key, timebase_num=2, timebase_den=60))
            if row.selection_id == win_sel_id else row
            for row in orig_list_windows(cid, limit=limit, offset=offset)
        ])
        non_reduced_win = rpc(reopened, "seek-non-reduced-win", "collection_seek_request", {"collection_id": col2, "selection_id": win_sel_id})
        assert non_reduced_win["status"] == "UNAVAILABLE"
        assert non_reduced_win["result"]["error_code"] == "SOURCE_SEEK_UNAVAILABLE"

        monkeypatch.setattr(ws.collections, "list_window_references", lambda cid, *, limit=50, offset=0: [
            replace(row, hit_key=replace(row.hit_key, start_pts=-4, end_pts_exclusive=10, timebase_num=1, timebase_den=30))
            if row.selection_id == win_sel_id else row
            for row in orig_list_windows(cid, limit=limit, offset=offset)
        ])
        neg_win = rpc(reopened, "seek-neg-win", "collection_seek_request", {"collection_id": col2, "selection_id": win_sel_id})
        assert neg_win["status"] == "OK"
        assert neg_win["result"]["seek_request"]["target_pts"] == -4
        assert neg_win["result"]["seek_request"]["end_pts_exclusive"] == 10
        assert neg_win["result"]["seek_request"]["timebase_num"] == 1
        assert neg_win["result"]["seek_request"]["timebase_den"] == 30
        monkeypatch.setattr(ws.collections, "list_window_references", orig_list_windows)

        # 4. Remove window -> list empty -> seek refused
        assert rpc(reopened, "win-rm", "collection_remove_window", {"collection_id": col2, "selection_id": win_sel_id})["status"] == "OK"
        assert rpc(reopened, "list-empty", "collection_list_references", {"collection_id": col2})["result"]["references"] == []
        assert rpc(reopened, "seek-gone", "collection_seek_request", {"collection_id": col2, "selection_id": win_sel_id})["result"]["error_code"] == "SOURCE_SEEK_UNAVAILABLE"
    finally:
        reopened.close()
        lib_session.close()


def test_d21_ordinary_bridge_cli_startup_composition_and_reopen_only_personal_local(tmp_path):
    """Verify ordinary Workspace Bridge CLI startup composition without Personal Local auth issuance."""
    import os
    import subprocess
    import sys

    from test_desktop_shared_retrieval import _build_desktop_fixtures

    fx = _build_desktop_fixtures(tmp_path / "workspace")
    inventory_root = fx["source_manifest_path"].parent
    repo_root = Path(__file__).resolve().parents[3]
    env = dict(
        os.environ,
        PYTHONPATH=f"{repo_root / 'src'}:{repo_root / 'experiments'}",
        PYTHONDONTWRITEBYTECODE="1",
    )

    def run_requests(extra_args, requests):
        stdin_text = "".join(
            json.dumps({"protocol_version": 1, "request_id": req_id, "operation": op, "arguments": args}, separators=(",", ":")) + "\n"
            for req_id, op, args in requests
        )
        proc = subprocess.run(
            [
                sys.executable, "-m", "vip_fvs.bridge",
                "--manifest", str(fx["manifest_path"]),
                "--source-manifest-json", str(fx["source_manifest_path"]),
                "--attribute-verified-occurrences",
                "--allowed-inventory-root", str(inventory_root),
                "--index-root", str(fx["index_root"]),
                "--collections-db", str(fx["collections_db"]),
                "--fake-embedder",
                *extra_args,
            ],
            input=stdin_text,
            capture_output=True,
            text=True,
            env=env,
            cwd=repo_root,
            timeout=15,
        )
        return proc

    before_files = sorted(str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*"))

    # 1. Ordinary minimal Workspace startup (no Personal Local flags, no hybrid config, no playback policy)
    base_res = run_requests([], [
        ("mgr", "index_manager", {}),
        ("lib", "library", {"limit": 10, "offset": 0}),
        ("srch", "search", {"query": "arabesque", "top_k": 2}),
        ("hyb", "search_hybrid", {"query": "arabesque", "top_k": 2}),
        ("pl", "search_personal_local", {"query": "arabesque"}),
        ("pl-lib", "search_personal_local_library", {"query": "arabesque"}),
        ("pb-id", "source_identity_playback", {"occurrence_id": "occ-ballet-1"}),
    ])
    assert base_res.returncode == 0, base_res.stderr
    assert base_res.stderr == ""
    lines = [json.loads(line) for line in base_res.stdout.splitlines() if line.strip()]
    by_id = {item["request_id"]: item for item in lines}
    assert by_id["mgr"]["status"] == "OK"
    assert by_id["mgr"]["result"]["capabilities"] == {"dense": True, "hybrid": False, "video": False}
    assert by_id["lib"]["status"] == "OK" and by_id["lib"]["result"]["sources"][0]["occurrence_id"] == "occ-ballet-1"
    assert by_id["srch"]["status"] == "OK" and len(by_id["srch"]["result"]["candidates"]) >= 1
    assert by_id["hyb"]["result"]["error_code"] == "HYBRID_SEARCH_UNCONFIGURED"
    assert by_id["pl"]["result"]["error_code"] == "PERSONAL_LOCAL_SESSION_UNAVAILABLE"
    assert by_id["pl-lib"]["result"]["error_code"] == "PERSONAL_LOCAL_LIBRARY_SESSION_UNAVAILABLE"
    assert by_id["pb-id"]["result"]["error_code"] == "SOURCE_PLAYBACK_UNAVAILABLE"

    # 2. Ordinary hybrid-configured Workspace startup (still zero Personal Local flags/auth)
    hyb_res = run_requests(["--hybrid-config-json", str(fx["hybrid_cfg_path"])], [
        ("mgr", "index_manager", {}),
        ("hyb", "search_hybrid", {"query": "arabesque", "top_k": 2, "per_query_top_k": 2}),
        ("pl-lib", "search_personal_local_library", {"query": "arabesque"}),
    ])
    assert hyb_res.returncode == 0, hyb_res.stderr
    hyb_by_id = {json.loads(line)["request_id"]: json.loads(line) for line in hyb_res.stdout.splitlines() if line.strip()}
    assert hyb_by_id["mgr"]["result"]["capabilities"] == {"dense": True, "hybrid": True, "video": False}
    assert hyb_by_id["hyb"]["status"] == "OK" and len(hyb_by_id["hyb"]["result"]["candidates"]) >= 2
    assert hyb_by_id["pl-lib"]["result"]["error_code"] == "PERSONAL_LOCAL_LIBRARY_SESSION_UNAVAILABLE"

    # 3. Incomplete / missing Personal Local startup record must fail closed without issuing auth
    missing_auth_path = tmp_path / "missing-library-auth.json"
    refused = run_requests([
        "--personal-local-library-search-authorization-record", str(missing_auth_path),
        "--expected-personal-local-library-search-authorization-sha256", "0" * 64,
        "--personal-local-library-model-root", str(tmp_path),
        "--personal-local-library-model-revision", "rev-1",
        "--personal-local-library-weights-sha256", "1" * 64,
        "--personal-local-library-processor-digest", "2" * 64,
    ], [])
    assert refused.returncode == 2
    assert refused.stderr.strip() == "BRIDGE_STARTUP_FAILED:PERSONAL_LOCAL_LIBRARY_AUTHORIZATION_FILE_UNAVAILABLE"
    assert not missing_auth_path.exists()

    after_files = sorted(str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*"))
    created_files = set(after_files) - set(before_files)
    assert created_files <= {str(fx["collections_db"].relative_to(tmp_path))}
    assert not any("auth" in p.lower() or "session" in p.lower() for p in after_files)


def test_actual_pilot_search_and_registry_staging_characterization(tmp_path, monkeypatch):
    class PilotSession:
        def __init__(self):
            self.closed = False
        def close(self):
            self.closed = True

    def rpc(srv, req_id, op, args):
        return json.loads(srv.handle_line(json.dumps({
            "protocol_version": 1,
            "request_id": req_id,
            "operation": op,
            "arguments": args,
        }, separators=(",", ":")).encode()))

    # Unconfigured omits operation from server.operations -> BRIDGE_OPERATION_UNSUPPORTED
    unconfigured = BridgeServer(object())
    try:
        assert "search_actual_pilot_video" not in unconfigured.operations
        resp = rpc(unconfigured, "ap-unavail", "search_actual_pilot_video", {"query": "ballet"})
        assert resp["status"] == "ERROR"
        assert resp["error_code"] == "BRIDGE_OPERATION_UNSUPPORTED"
    finally:
        unconfigured.close()

    session = PilotSession()
    srv = BridgeServer(object(), actual_pilot_retrieval_session=session)
    try:
        assert "search_actual_pilot_video" in srv.operations
        assert "media_accept_snapshot" in srv.operations

        query = "ballet turn"
        query_sha = hashlib.sha256(query.encode("utf-8")).hexdigest()
        snapshot_sha = "1" * 64
        compat_sha = "2" * 64

        monkeypatch.setattr(
            "vip_fvs.actual_pilot_search_transport.execute_actual_pilot_video_search",
            lambda _s, *, query, top_k=10: {
                "status": "OK",
                "runtime_mode": "REAL_EG2",
                "generation_id": "gen-ap",
                "revision_id": "rev-ap",
                "profile_fingerprint": compat_sha,
                "authority_receipt": {
                    "authority_id": "auth-ap-1",
                    "query_sha256": query_sha,
                    "admission_receipt_sha256": snapshot_sha,
                },
                "hits": [{
                    "rank": 1,
                    "score": 0.91,
                    "evidence_class": "MATCHED",
                    "window_fingerprint": "3" * 64,
                    "source_sha256": "4" * 64,
                    "stream_index": 0,
                    "start_pts": 10,
                    "end_pts_exclusive": 40,
                    "timebase_num": 1,
                    "timebase_den": 30,
                    "occurrence_bindings": [{
                        "occurrence_id": "occ-ap-1",
                        "source_revision_id": "src-rev-ap-1",
                        "authorization_ref": "auth-ref-1",
                        "temporal_binding_sha256": "5" * 64,
                    }],
                }],
            },
        )
        ok = rpc(srv, "ap-ok", "search_actual_pilot_video", {"query": query, "top_k": 3})
        assert ok["status"] == "OK"
        assert ok["result"]["media_accept_snapshot"] == {
            "query_id": "auth-ap-1",
            "query_sha256": query_sha,
            "snapshot_sha256": snapshot_sha,
            "compatibility_sha256": compat_sha,
        }
        ack = rpc(srv, "ap-ack", "media_accept_snapshot", ok["result"]["media_accept_snapshot"])
        assert ack["status"] == "OK"
        assert ack["result"] == {"status": "OK", "query_id": "auth-ap-1", "accepted_hit_count": 1}

        # Structured ValueError vs freeform ValueError vs unexpected Exception
        monkeypatch.setattr(
            "vip_fvs.actual_pilot_search_transport.execute_actual_pilot_video_search",
            lambda *_a, **_kw: (_ for _ in ()).throw(ValueError("PILOT_BUDGET_EXCEEDED:limit")),
        )
        err1 = rpc(srv, "ap-err1", "search_actual_pilot_video", {"query": query})
        assert err1["result"] == {"status": "ERROR", "error_code": "PILOT_BUDGET_EXCEEDED", "hits": []}

        monkeypatch.setattr(
            "vip_fvs.actual_pilot_search_transport.execute_actual_pilot_video_search",
            lambda *_a, **_kw: (_ for _ in ()).throw(ValueError("lowercase failure")),
        )
        err2 = rpc(srv, "ap-err2", "search_actual_pilot_video", {"query": query})
        assert err2["result"] == {"status": "ERROR", "error_code": "ACTUAL_PILOT_RETRIEVAL_FAILED", "hits": []}

        monkeypatch.setattr(
            "vip_fvs.actual_pilot_search_transport.execute_actual_pilot_video_search",
            lambda *_a, **_kw: (_ for _ in ()).throw(RuntimeError("boom")),
        )
        err3 = rpc(srv, "ap-err3", "search_actual_pilot_video", {"query": query})
        assert err3["result"] == {"status": "ERROR", "error_code": "ACTUAL_PILOT_RETRIEVAL_FAILED", "hits": []}
    finally:
        srv.close()
    assert session.closed is True


def test_search_by_video_commit_and_discard_on_encode_overflow_characterization():
    from vip_fvs.bridge import MAX_LINE_BYTES

    events = []

    class VideoSearchStub:
        def __init__(self, payload):
            self.payload = payload

        def __call__(self, *, reference_id, top_k):
            return self.payload

        def commit_session_history(self):
            events.append("commit")

        def discard_session_history(self):
            events.append("discard")

    server = BridgeServer(object())
    try:
        server._search_by_video = VideoSearchStub({"status": "OK", "hits": []})
        ok = json.loads(server.handle_line(json.dumps({
            "protocol_version": 1, "request_id": "v-ok",
            "operation": "search_by_video", "arguments": {"reference_id": "ref-1"},
        }).encode()))
        assert ok["status"] == "OK"
        assert events == ["commit"]

        events.clear()
        server._search_by_video = VideoSearchStub({"status": "OK", "hits": ["x" * MAX_LINE_BYTES]})
        overflow = json.loads(server.handle_line(json.dumps({
            "protocol_version": 1, "request_id": "v-big",
            "operation": "search_by_video", "arguments": {"reference_id": "ref-1"},
        }).encode()))
        assert overflow["status"] == "ERROR"
        assert overflow["error_code"] == "BRIDGE_RESPONSE_TOO_LARGE"
        assert events == ["discard"]
    finally:
        server.close()


def test_bridge_startup_validation_characterization(tmp_path):
    import argparse
    from test_desktop_shared_retrieval import _build_desktop_fixtures
    from vip_fvs.bridge import _build_server, main

    fx = _build_desktop_fixtures(tmp_path / "workspace")
    # Missing --collections-db via _build_server
    try:
        _build_server(argparse.Namespace(collections_db=None))
    except ValueError as exc:
        assert str(exc) == "COLLECTION_STORE_REQUIRED"
    else:
        raise AssertionError("expected COLLECTION_STORE_REQUIRED")

    # Outside index root
    outside_db = tmp_path / "outside.sqlite3"
    outside_db.touch()
    rc = main([
        "--manifest", str(fx["manifest_path"]),
        "--index-root", str(fx["index_root"]),
        "--collections-db", str(outside_db),
        "--fake-embedder",
    ])
    assert rc == 2

    # Missing runtime mode (--fake-embedder omitted and no real-eg2)
    rc_no_mode = main([
        "--manifest", str(fx["manifest_path"]),
        "--index-root", str(fx["index_root"]),
        "--collections-db", str(fx["collections_db"]),
    ])
    assert rc_no_mode == 2

    # Incomplete media presentation flags
    rc_media_flags = main([
        "--manifest", str(fx["manifest_path"]),
        "--index-root", str(fx["index_root"]),
        "--collections-db", str(fx["collections_db"]),
        "--fake-embedder",
        "--media-presentation-config", str(fx["manifest_path"]),
    ])
    assert rc_media_flags == 2
