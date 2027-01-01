"""Generated, sealed publications and deterministic text callbacks only."""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
import sqlite3
from types import SimpleNamespace

import pytest

from gate0.canonical_json import canonical_bytes
from persistent_local_index.video_persistence import canonical_json_bytes
from test_personal_query_vector_lru import (
    _close_service,
    _CountingTextClient,
    _make_delivery_service,
    _publish_synthetic_library,
)
from vip_fvs import personal_library_publication as publication
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
from vip_fvs.personal_delivery import _invoke_personal_mcp_operation


@pytest.fixture
def libraries(tmp_path):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    ids = sorted(
        _publish_synthetic_library(state, tmp_path / name, f"{name}.mp4", [1.0, 0.0])[0]
        for name in ("one", "two")
    )
    service = _make_delivery_service(state, _CountingTextClient())
    try:
        yield service, ids
    finally:
        _close_service(service)


def test_targeted_search_rechecks_persisted_binding_after_embedding(libraries):
    service, (key, _) = libraries

    def revoke(texts, *, timeout):
        (service.state / key).unlink()
        return [[1.0, 0.0]]

    result = _invoke_personal_mcp_operation(
        service.state, SimpleNamespace(embed_texts=revoke), None, "library_search",
        {"library_id": key, "query": "dance"},
        session_policy=PersonalMcpSessionPolicy("generated", allowed_library_ids=frozenset({key})),
    )
    assert result == {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED", "hits": []}


def _assert_partial(service, good, damaged):
    result = service.mcp_handlers([good, damaged])["library_search"](query="dance")
    assert result["status"] == "OK"
    assert result["coverage"] == "PARTIAL"
    assert result["unavailable"] == {damaged: "LIBRARY_INDEX_VERIFICATION_FAILED"}
    assert set(result["generations"]) == {good}
    assert result["total"] == 1
    assert [hit["library_id"] for hit in result["hits"]] == [good]
    assert str(service.state) not in str(result)


@pytest.mark.parametrize("fault", ["record", "schema", "derivation", "vectors", "seal_receipt", "database"])
def test_all_videos_keeps_verified_sibling_when_publication_is_malformed(libraries, fault):
    service, (good, damaged) = libraries
    directory = service.index / damaged
    pointer = directory / "current"
    record = json.loads((directory / pointer.read_text()).read_bytes())
    if fault in ("vectors", "seal_receipt", "database"):
        artifact = next(item for item in record["manifest"]["artifacts"] if item["kind"] == fault)
        (service.index / artifact["relative_path"]).write_bytes(b"damaged")
    else:
        field = {"schema": "schema_id", "derivation": "source_revision_derivation_id"}
        raw = b"{" if fault == "record" else canonical_bytes(record | {field[fault]: "unknown"})
        # A matching digest forces the reader past the checksum and into record validation.
        token = hashlib.sha256(raw).hexdigest()
        (directory / token).write_bytes(raw)
        pointer.write_text(token)
    _assert_partial(service, good, damaged)


def _refresh_publication_record(service, directory, record):
    """Make the outer checksums match so the reader must verify the video seal."""
    for artifact in record["manifest"]["artifacts"]:
        payload = (service.index / artifact["relative_path"]).read_bytes()
        artifact.update(byte_count=len(payload), sha256=hashlib.sha256(payload).hexdigest())
    record["manifest_sha256"] = hashlib.sha256(canonical_bytes(record["manifest"])).hexdigest()
    raw = canonical_bytes(record)
    token = hashlib.sha256(raw).hexdigest()
    (directory / token).write_bytes(raw)
    (directory / "current").write_text(token)


@pytest.mark.parametrize("kind", ["database", "manifest"])
@pytest.mark.parametrize("targeted", [False, True])
@pytest.mark.parametrize("record_state", ["unchanged", "refreshed", "missing_digest"])
def test_search_refuses_changed_artifact_before_reconstructing_identity(libraries, kind, targeted, record_state):
    service, (good, damaged) = libraries
    directory = service.index / damaged
    pointer = directory / "current"
    record = json.loads((directory / pointer.read_text()).read_bytes())
    artifact = next(a for a in record["manifest"]["artifacts"] if a["kind"] == kind)
    path = service.index / artifact["relative_path"]
    if kind == "database":
        with closing(sqlite3.connect(path)) as db:
            db.execute("DROP TABLE video_source_inventory")
            db.commit()
    else:
        manifest = json.loads(path.read_bytes())
        del manifest["space"]
        path.write_bytes(canonical_json_bytes(manifest))

    if record_state == "missing_digest":
        receipt = next(a for a in record["manifest"]["artifacts"] if a["kind"] == "seal_receipt")
        seal_path = service.index / receipt["relative_path"]
        seal = json.loads(seal_path.read_bytes())
        del seal["sqlite_file_sha256" if kind == "database" else "immutable_manifest_sha256"]
        seal_path.write_bytes(canonical_json_bytes(seal))

    if record_state != "unchanged":
        _refresh_publication_record(service, directory, record)

    if targeted:
        result = service.mcp_handlers([damaged])["library_search"](library_id=damaged, query="dance")
        assert result == {"status": "ERROR", "error_code": "LIBRARY_INDEX_VERIFICATION_FAILED", "hits": []}
    else:
        _assert_partial(service, good, damaged)


@pytest.mark.parametrize("payload", [b"null", b"[{}]", b"bad-digest"])
def test_seal_must_be_an_object_before_reading_fields(libraries, payload):
    service, (good, damaged) = libraries
    directory = service.index / damaged
    record = json.loads((directory / (directory / "current").read_text()).read_bytes())
    seal = next(a for a in record["manifest"]["artifacts"] if a["kind"] == "seal_receipt")
    path = service.index / seal["relative_path"]
    if payload == b"bad-digest":
        payload = canonical_bytes(json.loads(path.read_bytes()) | {"sqlite_file_sha256": "invalid"})
    path.write_bytes(payload)
    _refresh_publication_record(service, directory, record)
    _assert_partial(service, good, damaged)
    result = service.mcp_handlers([damaged])["library_search"](library_id=damaged, query="dance")
    assert result == {"status": "ERROR", "error_code": "LIBRARY_INDEX_VERIFICATION_FAILED", "hits": []}


@pytest.mark.parametrize("operation", ["library_list", "library_status", "library_filmstrip"])
def test_late_withdrawal_suppresses_metadata_and_preview(libraries, operation, monkeypatch):
    from vip_fvs import portable_mcp
    from vip_fvs._personal_delivery_mcp import McpDispatchContext, dispatch_personal_mcp_view
    from vip_fvs.personal_frame_evidence import FrameDisclosurePolicy
    service, ids = libraries
    key = ids[0]
    args = {} if operation == "library_list" else {"library_id": key}
    policy = PersonalMcpSessionPolicy("live", allow_all_registered=True, allow_frame_bytes=True)
    def revoke(**kw):
        (service.state / key).unlink()
        return {"status": "OK", "name": "private"}
    if operation == "library_filmstrip":
        args["generation"] = "a" * 64
        monkeypatch.setattr(portable_mcp, "overview", lambda *a, **kw: {"status": "OK", "bytes": "private"})
        def final_generation(*_):
            revoke()
            return (SimpleNamespace(sha256=args["generation"]),)
        monkeypatch.setattr(portable_mcp, "completed_generation", final_generation)
    else:
        monkeypatch.setattr(service, "mcp_handlers", lambda *a, **kw: {operation: revoke})
    ctx = McpDispatchContext(operation, args, policy, FrameDisclosurePolicy(allow_frame_disclosure=True), None)
    with pytest.raises(ValueError, match="^LIBRARY_SCOPE_DENIED$"):
        dispatch_personal_mcp_view(service, ids, ctx)


def test_all_videos_isolates_disk_error_while_reading_verified_matrix(libraries, monkeypatch):
    service, (good, damaged) = libraries
    read_matrix = publication._matrix

    def failing_read(index, manifest, identity, **kwargs):
        if manifest.library_id == damaged:
            raise OSError("disk read failed")
        return read_matrix(index, manifest, identity, **kwargs)

    monkeypatch.setattr(publication, "_matrix", failing_read)
    _assert_partial(service, good, damaged)


@pytest.mark.parametrize("failure", [
    ValueError("UNEXPECTED_FAILURE"), KeyError("unexpected field"), sqlite3.OperationalError("unexpected query"),
])
def test_all_videos_propagates_unknown_reader_error(libraries, monkeypatch, failure):
    service, ids = libraries

    def fail(*args, **kwargs):
        raise failure

    monkeypatch.setattr(publication, "_matrix", fail)
    with pytest.raises(type(failure)) as caught:
        service.mcp_handlers(ids)["library_search"](query="dance")
    assert caught.value is failure


@pytest.mark.parametrize("failure", [
    OSError("embedding unavailable"), FileNotFoundError("missing client socket"),
    ValueError("GENERATION_DIGEST_INVALID"), ValueError("GENERATION_RECORD_INVALID"),
])
def test_all_videos_propagates_embedding_failure_after_healthy_result(libraries, failure):
    service, ids = libraries
    attempts = iter(([[1.0, 0.0]], failure))

    def embed(texts, *, timeout):
        result = next(attempts)
        if isinstance(result, Exception):
            raise result
        return result

    service.client = SimpleNamespace(embed_texts=embed)
    with pytest.raises(type(failure)) as caught:
        service.mcp_handlers(ids)["library_search"](query="dance")
    assert caught.value is failure
