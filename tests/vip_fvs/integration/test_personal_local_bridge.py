import json
import hashlib
from types import SimpleNamespace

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

    integration_dir = Path(__file__).resolve().parent
    unit_dir = integration_dir.parent / "unit"
    sys.path.insert(0, str(unit_dir))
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

