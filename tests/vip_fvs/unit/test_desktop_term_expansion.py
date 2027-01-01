"""Generated desktop requests. No model, media or persisted library."""
import hashlib
import json
from contextlib import closing
from io import BytesIO

import pytest

from vip_fvs import personal_library_management as managed
from vip_fvs import personal_model_client, personal_production, portable_settings
from vip_fvs.bridge import BridgeServer

_LIBRARY = "lib_" + "a" * 32
_QUERY = "  atitüd "
_HIT = {"occurrence_id": "occ_1", "source_revision_id": "rev_1", "window_fingerprint": "b" * 64,
        "stream_index": 0, "start_pts": 21, "end_pts_exclusive": 54, "timebase_num": 1, "timebase_den": 24}
_ASSISTANCE = {
    "mode": "LOCAL_TERMS",
    "catalog_version": "generated-v1",
    "variants": [
        {"text": _QUERY, "role": "original"},
        {"text": "attitude", "role": "canonical_fr"},
    ],
}


def _result(key, text, *, top_k, include_relative_path, expand_terms=False):
    assert include_relative_path is True
    digest = hashlib.sha256(text.encode()).hexdigest()
    result = dict(library_id=key, generation="a" * 64, query_sha256=digest,
                  query_id="q-" + digest[:16], hits=[_HIT], total=1)
    if expand_terms:
        result["query_assistance"] = _ASSISTANCE
    return result


def _check_reply(result, enabled):
    digest = hashlib.sha256(_QUERY.encode()).hexdigest()
    assert result["status"] == "OK"
    assert result["library_id"] == _LIBRARY
    assert result["query_sha256"] == digest
    assert result["query_id"] == "q-" + digest[:16]
    assert result["hits"] == [_HIT]
    if enabled:
        assert result["query_assistance"] == _ASSISTANCE
    else:
        assert "query_assistance" not in result


def _managed_request(service, **options):
    request = dict(protocol_version=1, request_id="generated", operation="library_search",
                   arguments=dict(library_id=_LIBRARY, query=_QUERY, top_k=3, **options))
    with closing(BridgeServer(object(), library_management=service)) as bridge:
        return json.loads(bridge.handle_line(json.dumps(request).encode()))


@pytest.fixture
def service(tmp_path):
    return managed.LibraryManagement({_LIBRARY: object()}, object(), tmp_path, (), client=object())


_CASES = [({}, {}), ({"expand_terms": False}, {}), ({"expand_terms": True}, {"expand_terms": True})]


@pytest.mark.parametrize("options,forwarded", _CASES)
def test_managed_search_keeps_original_query_and_only_opts_in_on_true(service, monkeypatch, options, forwarded):
    def search(index, key, jobs, client, query, **kwargs):
        assert (index, jobs, client) == (service.index, service.jobs, service.client)
        assert kwargs == dict(top_k=3, include_relative_path=True, **forwarded)
        return _result(key, query, **kwargs)

    monkeypatch.setattr(managed, "search", search)
    reply = _managed_request(service, **options)
    assert reply["status"] == "OK"
    _check_reply(reply["result"], bool(forwarded))


@pytest.fixture
def reader(tmp_path, monkeypatch):
    client = BytesIO()
    monkeypatch.setattr(personal_model_client, "PersonalModelExecutionClient", lambda *a, **kw: client)
    monkeypatch.setattr(personal_production, "production_release", object)
    monkeypatch.setattr(portable_settings.catalog, "open_reader", lambda workspace, key: tmp_path)
    return client


@pytest.mark.parametrize("options,forwarded", _CASES)
def test_portable_search_keeps_original_query_and_only_opts_in_on_true(
    tmp_path, reader, monkeypatch, options, forwarded,
):
    def search(root, key, client, query, **kwargs):
        assert root == tmp_path and client is reader
        assert kwargs == dict(top_k=10, include_relative_path=True, **forwarded)
        return _result(key, query, **kwargs)

    monkeypatch.setattr(portable_settings.catalog, "search", search)
    request = dict(action="search", library_id=_LIBRARY, query=_QUERY, **options)
    _check_reply(portable_settings.request(tmp_path, request), bool(forwarded))
    assert reader.closed


@pytest.mark.parametrize("bad", [None, "true", "false", 0, 1, 0.0, [], {}])
def test_invalid_flags_refused_before_retrieval_or_reader_access(tmp_path, service, monkeypatch, bad):
    monkeypatch.setattr(managed, "search", lambda *a, **kw: pytest.fail("unexpected search"))
    monkeypatch.setattr(portable_settings.catalog, "open_reader", lambda *a: pytest.fail("unexpected reader"))
    assert _managed_request(service, expand_terms=bad)["error_code"] == "BRIDGE_ARGUMENTS_INVALID"
    with pytest.raises(ValueError, match="BRIDGE_ARGUMENTS_INVALID"):
        portable_settings.request(tmp_path, dict(action="search", library_id=_LIBRARY, query=_QUERY, expand_terms=bad))


def test_option_not_valid_for_other_desktop_actions(service, tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="BRIDGE_ARGUMENTS_INVALID"):
        service.desktop("library_list", {"expand_terms": True})
    monkeypatch.setattr(portable_settings.catalog, "open_reader", lambda *a: pytest.fail("unexpected reader"))
    with pytest.raises(ValueError, match="BRIDGE_ARGUMENTS_INVALID"):
        portable_settings.request(tmp_path, dict(action="samples", library_id=_LIBRARY, expand_terms=False))


@pytest.mark.parametrize("damage,code", [
    ("missing", "LIBRARY_NOT_INDEXED"),
    ("dangling", "LIBRARY_GENERATION_INVALID"),
    ("invalid", "LIBRARY_INDEX_VERIFICATION_FAILED"),
])
def test_assisted_desktop_reports_typed_publication_errors(service, monkeypatch, damage, code):
    from vip_fvs.personal_library_publication import MissingSearchPublication, PublicationVerificationError

    if damage == "dangling":
        directory = service.index / _LIBRARY
        directory.mkdir()
        (directory / "current").write_text("a" * 64)
    failure = PublicationVerificationError("inner detail") if damage == "invalid" else MissingSearchPublication()

    def damaged(*args, **kwargs):
        raise failure

    monkeypatch.setattr(managed, "search", damaged)
    response = _managed_request(service, expand_terms=True)
    assert response["status"] == "ERROR"
    assert response["error_code"] == code
    assert "inner detail" not in json.dumps(response)
    with pytest.raises(type(failure)) as direct:
        service.desktop("library_search", dict(library_id=_LIBRARY, query=_QUERY))
    assert direct.value is failure


def test_assisted_failure_never_retries_direct(tmp_path, service, reader, monkeypatch):
    def failing_search(*args, **kwargs):
        assert kwargs["expand_terms"] is True
        raise ValueError("QUERY_VECTOR_INVALID")

    monkeypatch.setattr(managed, "search", failing_search)
    monkeypatch.setattr(portable_settings.catalog, "search", failing_search)
    assert _managed_request(service, expand_terms=True)["error_code"] == "QUERY_VECTOR_INVALID"
    with pytest.raises(ValueError, match="QUERY_VECTOR_INVALID"):
        portable_settings.request(tmp_path, dict(action="search", library_id=_LIBRARY, query=_QUERY, expand_terms=True))
    assert reader.closed


def test_assisted_portable_search_rechecks_reader_after_retrieval(tmp_path, reader, monkeypatch):
    roots = iter((tmp_path, tmp_path / "changed"))
    monkeypatch.setattr(portable_settings.catalog, "open_reader", lambda *a: next(roots))

    def search(root, key, client, query, **kwargs):
        assert kwargs["expand_terms"] is True
        return _result(key, query, **kwargs)

    monkeypatch.setattr(portable_settings.catalog, "search", search)
    with pytest.raises(ValueError, match="STALE_LIBRARY_GENERATION"):
        portable_settings.request(tmp_path, dict(action="search", library_id=_LIBRARY, query=_QUERY, expand_terms=True))
    assert reader.closed
