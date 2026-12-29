"""Verify the filter passed from query-multi to each discovery path."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from vip_fvs import cli, discovery_service, source_adapter, trusted_discovery_context


@pytest.mark.parametrize("expand", [False, True])
@pytest.mark.parametrize("stream", [None, 0, 1])
def test_stream_filter_survives_dispatch(tmp_path, monkeypatch, expand, stream):
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}")
    args = SimpleNamespace(
        command="query-multi", manifest=manifest, index_root=tmp_path,
        response_version="discovery-v1", expand_terminology=expand,
        codec=None, min_width=None, max_width=None, min_height=None, max_height=None,
        stream_index=stream, top_k=3, per_query_top_k=3,
    )
    monkeypatch.setattr(source_adapter, "load_multi_source_manifest", Mock())
    monkeypatch.setattr(trusted_discovery_context, "build_trusted_discovery_context", Mock())
    search = Mock()
    search.return_value.candidates = ()
    monkeypatch.setattr(discovery_service, "discover", search)
    monkeypatch.setattr(cli, "_multi_query_discovery", search)
    cli._query_multi_product(args, Mock(), SimpleNamespace(text="ballet barre"), Mock())
    call = search.call_args
    selected = call.kwargs["metadata_filter"] if expand else call.args[0].metadata_filter
    if stream is None:
        assert selected is None
    else:
        assert selected is not None and selected.stream_index == stream
