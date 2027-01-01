"""Generated, model-free checks of opt-in library search across MCP boundaries."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from test_mcp_refusal_codes_and_schemas import _call_server_tool

from vip_fvs import mcp_server, terminology_catalog
from vip_fvs._personal_mcp_errors import PersonalMcpDomainError
from vip_fvs.personal_library_management import LibraryManagement
from vip_fvs.personal_library_publication import MissingSearchPublication
from vip_fvs.personal_mcp_search import McpSessionScope, mcp_search

_A, _B, _DENIED = ("lib_" + letter * 32 for letter in "abc")
_QUERY = "  plie  "
_ONE = {"library_id": _A}
_ALL = {}


@pytest.fixture
def run_search(tmp_path):
    items = {key: SimpleNamespace(library_id=key) for key in (_A, _B, _DENIED)}
    registry = SimpleNamespace(libraries=items.values, get=items.__getitem__)
    service = LibraryManagement(registry, None, tmp_path, [], client=object())
    scope = McpSessionScope(frozenset({_A, _B}), "term-test")

    def run(callback, **args):
        return mcp_search(service, scope, callback, args)

    return run


def _assistance(query):
    variants = [{"text": query, "role": "original"}]
    if query == _QUERY:
        variants.append({"text": "plié", "role": "canonical_fr"})
    return {
        "mode": "LOCAL_TERMS" if len(variants) > 1 else "DIRECT",
        "catalog_version": terminology_catalog.CATALOG_VERSION,
        "variants": variants,
    }


def _generated_search(index, key, jobs, client, query, *, top_k, mode="MOMENT",
                      offset=0, _prefix=0, expand_terms=False):
    scores = (0.9, 0.6) if key == _A else (0.8, 0.7)
    hits = [
        dict(rank=i, score=score, occurrence_id=f"occ-{i}", source_revision_id="rev",
             stream_index=0, start_pts=90 * i, end_pts_exclusive=90 * (i + 1),
             timebase_num=1, timebase_den=90, evidence_class="MATCHED",
             binding_eligible=True, window_fingerprint=f"win-{i}", relative_path="private")
        for i, score in enumerate(scores, 1)
    ]
    result = dict(library_id=key, generation="gen", compatibility_sha256="compatible",
                  coverage="COMPLETE", total=2, hits=hits[offset:offset + top_k + _prefix])
    if expand_terms:
        result["query_assistance"] = _assistance(query)
    return result


def test_only_library_search_advertises_optional_expansion():
    schemas = {tool.name: tool.inputSchema for tool in mcp_server._TOOLS}
    supported = {name for name, schema in schemas.items() if "expand_terms" in schema["properties"]}
    assert supported == {"library_search"}
    schema = schemas["library_search"]
    option = schema["properties"]["expand_terms"]
    assert option["type"] == "boolean" and option["default"] is False
    assert "expand_terms" not in schema["required"]
    for flag in (True, False):
        assert mcp_server._valid_arguments("library_search", dict(query=_QUERY, expand_terms=flag))


@pytest.mark.parametrize("scope", [_ONE, _ALL])
@pytest.mark.parametrize("option", [
    {"expand_terms": bad} for bad in (None, 0, 1, "true", [], {})
] + [{"expand_terms": True, "variants": ["untrusted"]}])
def test_transport_and_handler_reject_unknown_or_non_boolean_options(run_search, scope, option):
    args = dict(scope, query=_QUERY, **option)
    assert not mcp_server._valid_arguments("library_search", args)
    with pytest.raises(ValueError, match="^BRIDGE_ARGUMENTS_INVALID$"):
        run_search(lambda *_a, **_kw: pytest.fail("unexpected retrieval"), **args)


@pytest.mark.parametrize("scope", [_ONE, _ALL])
def test_omitted_and_explicit_false_keep_legacy_callback_and_page(run_search, scope):
    def legacy(index, key, jobs, client, query, *, top_k, mode="MOMENT", _prefix=0):
        return _generated_search(index, key, jobs, client, query, top_k=top_k, mode=mode, _prefix=_prefix)

    args = dict(scope, query=_QUERY, top_k=1)
    direct = run_search(legacy, **args)
    assert direct["next_cursor"] and "query_assistance" not in direct
    assert run_search(legacy, **args, expand_terms=False) == direct


def test_explicit_false_preserves_legacy_mcp_handler_signature():
    def legacy(*, query):
        return {"status": "OK", "hits": [], "total": 0}

    server = mcp_server._make_server({"library_search": legacy})
    result = _call_server_tool(server, "library_search", dict(query=_QUERY, expand_terms=False))
    assert not result.is_error
    assert json.loads(result.content[0].text) == {"status": "OK", "hits": [], "total": 0}


@pytest.mark.parametrize("scope", [_ONE, _ALL])
@pytest.mark.parametrize("compact", [False, True])
@pytest.mark.parametrize("query", [_QUERY, "a dancer near the doorway"])
def test_assisted_mcp_preserves_authorized_scope_and_provenance(run_search, scope, compact, query):
    calls = []

    def search(index, key, jobs, client, text, **opts):
        calls.append((key, text, opts["mode"], opts["expand_terms"]))
        return _generated_search(index, key, jobs, client, text, **opts)

    server = mcp_server._make_server({"library_search": lambda **args: run_search(search, **args)})
    args = dict(scope, query=query, expand_terms=True, mode="VIDEO", compact=compact)
    result = _call_server_tool(server, "library_search", args)
    assert not result.is_error
    page = json.loads(result.content[0].text)
    keys = [_A] if scope else [_A, _B]
    assert calls == [(key, query, "VIDEO", True) for key in keys]
    assert page["query_assistance"] == _assistance(query)
    assert page["hits"][0]["start_pts"] == 90 and "private" not in str(page)
    assert page["total"] == 2 * len(keys)


@pytest.mark.parametrize("scope", [_ONE, _ALL])
def test_cursor_binds_opt_in_and_only_assisted_cursors_bind_catalog_version(run_search, scope, monkeypatch):
    args = dict(scope, query="unchanged query", top_k=1)
    first = run_search(_generated_search, **args)
    assisted = run_search(_generated_search, **args, expand_terms=True)
    direct_cursor, assisted_cursor = first["next_cursor"], assisted["next_cursor"]
    second = run_search(_generated_search, **args, cursor=assisted_cursor, expand_terms=True)
    assert second["hits"][0]["rank"] == 2
    assert second["query_assistance"] == assisted["query_assistance"]
    for cursor, flag in ((direct_cursor, True), (assisted_cursor, False)):
        with pytest.raises(ValueError, match="^LIBRARY_CURSOR_MISMATCH$"):
            run_search(_generated_search, **args, cursor=cursor, expand_terms=flag)

    monkeypatch.setattr(terminology_catalog, "CATALOG_VERSION", "new-version")
    with pytest.raises(ValueError, match="^LIBRARY_CURSOR_MISMATCH$"):
        run_search(_generated_search, **args, cursor=assisted_cursor, expand_terms=True)
    assert run_search(_generated_search, **args, cursor=direct_cursor, expand_terms=False)["hits"][0]["rank"] == 2


@pytest.mark.parametrize("fault", ["different", "missing", "none"])
def test_all_libraries_refuses_inconsistent_or_absent_assistance(run_search, fault):
    def search(index, key, *args, **options):
        result = _generated_search(index, key, *args, **options)
        if fault == "none" or (fault == "missing" and key == _B):
            result.pop("query_assistance", None)
        elif key == _B:
            result["query_assistance"]["variants"][1]["text"] = "different"
        return result

    with pytest.raises(PersonalMcpDomainError, match="^LIBRARY_INDEX_VERIFICATION_FAILED$"):
        run_search(search, query=_QUERY, expand_terms=True)


def test_partial_publication_coverage_keeps_assistance_but_client_failure_aborts(run_search):
    def search(index, key, *args, **options):
        if key == _B:
            raise failure
        return _generated_search(index, key, *args, **options)

    failure = MissingSearchPublication()
    partial = run_search(search, query=_QUERY, expand_terms=True)
    assert partial["unavailable"] == {_B: "LIBRARY_NOT_INDEXED"}
    assert partial["coverage"] == "PARTIAL" and partial["query_assistance"] == _assistance(_QUERY)
    failure = RuntimeError("client failed")
    with pytest.raises(RuntimeError, match="client failed"):
        run_search(search, query=_QUERY, expand_terms=True)


def test_single_library_cannot_drop_requested_provenance(run_search):
    def direct(*args, **options):
        options.pop("expand_terms")
        return _generated_search(*args, **options)

    with pytest.raises(PersonalMcpDomainError, match="^LIBRARY_INDEX_VERIFICATION_FAILED$"):
        run_search(direct, library_id=_A, query=_QUERY, expand_terms=True)


def test_mcp_counts_assistance_in_response_budget(run_search):
    handlers = {"library_search": lambda **args: run_search(_generated_search, **args)}
    direct = _call_server_tool(mcp_server._make_server(handlers), "library_search", dict(query=_QUERY))
    cap = mcp_server._serialized_envelope_bytes(direct.content)
    server = mcp_server._make_server(handlers, max_serialized_response_bytes=cap)
    assert not _call_server_tool(server, "library_search", dict(query=_QUERY)).is_error
    result = _call_server_tool(server, "library_search", dict(query=_QUERY, expand_terms=True))
    assert result.is_error
    assert json.loads(result.content[0].text) == {
        "status": "ERROR", "error_code": "MCP_RESPONSE_BUDGET_EXCEEDED",
    }
