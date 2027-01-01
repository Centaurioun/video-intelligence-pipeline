"""Generated, sealed publications and deterministic text callbacks only."""
from __future__ import annotations

import hashlib
import json
from types import SimpleNamespace

import pytest

from gate0.canonical_json import canonical_bytes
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


def test_all_videos_isolates_disk_error_while_reading_verified_matrix(libraries, monkeypatch):
    service, (good, damaged) = libraries
    read_matrix = publication._matrix

    def failing_read(index, manifest, identity, **kwargs):
        if manifest.library_id == damaged:
            raise OSError("disk read failed")
        return read_matrix(index, manifest, identity, **kwargs)

    monkeypatch.setattr(publication, "_matrix", failing_read)
    _assert_partial(service, good, damaged)


def test_all_videos_propagates_unknown_reader_error(libraries, monkeypatch):
    service, ids = libraries

    def fail(*args, **kwargs):
        raise ValueError("UNEXPECTED_FAILURE")

    monkeypatch.setattr(publication, "_matrix", fail)
    with pytest.raises(ValueError, match="^UNEXPECTED_FAILURE$"):
        service.mcp_handlers(ids)["library_search"](query="dance")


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
