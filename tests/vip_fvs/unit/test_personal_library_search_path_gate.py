"""Unit tests for fail-closed relative_path gating in personal library search."""
from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np
import pytest

from vip_fvs import personal_library_publication as pub
from vip_fvs.bridge import BridgeServer
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_management import LibraryManagement
from vip_fvs.personal_library_registry import PersonalLibraryRegistry


class _ScopePolicy:
    """Explicit scope double carrying allow_relative_path policy."""

    def __init__(self, allowed_ids, allow_relative_path):
        self._ids = frozenset(allowed_ids)
        self.allow_relative_path = allow_relative_path

    def __contains__(self, item) -> bool:
        return item in self._ids


def _fixture_manifest_and_identity():
    manifest = SimpleNamespace(
        sha256="c" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
    )
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="gen-path-1",
        video_revision_id="rev-path-1",
        video_space_id="space-path-1",
        video_policy_id="policy-path-1",
        runtime_identity="rt-path-1",
        declared_inventory=(
            {
                "occurrence_id": "occ-1",
                "source_revision_id": "srev-1",
                "relative_path": "private/family/clip-a.mp4",
                "source_sha256": "1" * 64,
            },
            {
                "occurrence_id": "occ-2",
                "source_revision_id": "srev-2",
                "relative_path": "private/family/clip-b.mp4",
                "source_sha256": "2" * 64,
            },
        ),
        expected_coverage=(
            {
                "window_fingerprint": "wf-1",
                "expected_ordinal": 0,
                "stream_index": 0,
                "start_pts": 0,
                "end_pts_exclusive": 90,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": (
                    {"occurrence_id": "occ-1", "source_revision_id": "srev-1"},
                ),
            },
            {
                "window_fingerprint": "wf-2",
                "expected_ordinal": 1,
                "stream_index": 0,
                "start_pts": 90,
                "end_pts_exclusive": 180,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": (
                    {"occurrence_id": "occ-2", "source_revision_id": "srev-2"},
                ),
            },
        ),
    )
    return manifest, identity


def _stub_publication(monkeypatch):
    manifest, identity = _fixture_manifest_and_identity()
    matrix = np.array([[1.0, 0.0], [0.6, 0.8]], dtype="<f4")
    matrix.setflags(write=False)
    monkeypatch.setattr(
        pub, "_completed_generation_for_caller", lambda *_a: (manifest, identity, "c" * 64)
    )
    monkeypatch.setattr(pub, "_matrix", lambda *_a, **_kw: matrix)


def _stub_client():
    return SimpleNamespace(embed_texts=lambda texts, timeout=10: [[1.0, 0.0]])


@pytest.fixture
def personal_service(tmp_path, monkeypatch):
    _stub_publication(monkeypatch)
    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folder = tmp_path / "generated"
    folder.mkdir()
    service = LibraryManagement(
        registry, jobs, tmp_path / "index", (folder,), client=_stub_client()
    )
    lib_id = service.desktop("library_create", {"path": str(folder)})["library_id"]
    try:
        yield service, lib_id
    finally:
        registry.close()
        jobs.close()


def test_publication_search_omits_relative_path_by_default(tmp_path, monkeypatch):
    _stub_publication(monkeypatch)
    client = _stub_client()

    moment_res = pub.search(tmp_path, "lib-1", None, client, "dance", top_k=2)
    video_res = pub.search(tmp_path, "lib-1", None, client, "dance", top_k=2, mode="VIDEO")

    assert len(moment_res["hits"]) == 2
    assert len(video_res["hits"]) == 2
    assert all("relative_path" not in hit for hit in moment_res["hits"])
    assert all("relative_path" not in hit for hit in video_res["hits"])


def test_publication_search_emits_relative_path_when_explicitly_requested(tmp_path, monkeypatch):
    _stub_publication(monkeypatch)
    client = _stub_client()

    res = pub.search(
        tmp_path, "lib-1", None, client, "dance", top_k=2, include_relative_path=True
    )

    assert [hit["relative_path"] for hit in res["hits"]] == [
        "private/family/clip-a.mp4",
        "private/family/clip-b.mp4",
    ]


@pytest.mark.parametrize("bad_value", [1, 0, "true", None, []])
def test_publication_search_rejects_non_bool_include_relative_path(tmp_path, bad_value):
    with pytest.raises(ValueError, match="LIBRARY_QUERY_INVALID"):
        pub.search(
            tmp_path, "lib-1", None, _stub_client(), "dance", top_k=2,
            include_relative_path=bad_value,
        )


def test_desktop_bridge_receives_relative_path_while_mcp_omits_it(personal_service):
    service, lib_id = personal_service
    bridge = BridgeServer(object(), library_management=service)
    try:
        request = {
            "protocol_version": 1,
            "request_id": "req-1",
            "operation": "library_search",
            "arguments": {"library_id": lib_id, "query": "dance", "top_k": 2},
        }
        desktop_payload = json.loads(bridge.handle_line(json.dumps(request).encode() + b"\n"))
    finally:
        bridge.close()

    assert desktop_payload["status"] == "OK"
    assert [hit["relative_path"] for hit in desktop_payload["result"]["hits"]] == [
        "private/family/clip-a.mp4",
        "private/family/clip-b.mp4",
    ]

    mcp_handler = service.mcp_handlers(frozenset({lib_id}))["library_search"]
    mcp_default = mcp_handler(library_id=lib_id, query="dance", top_k=2)
    mcp_compact = mcp_handler(library_id=lib_id, query="dance", top_k=2, compact=True)

    assert mcp_default["status"] == "OK"
    assert mcp_compact["status"] == "OK"
    assert all("relative_path" not in hit for hit in mcp_default["hits"])
    assert all("relative_path" not in hit for hit in mcp_compact["hits"])


def test_dispatch_scope_policy_gates_relative_path_strictly(personal_service):
    service, lib_id = personal_service
    args = {"library_id": lib_id, "query": "dance", "top_k": 2}

    allowed = service._dispatch("library_search", args, _ScopePolicy({lib_id}, True))
    denied = service._dispatch("library_search", args, _ScopePolicy({lib_id}, False))
    truthy_non_bool = service._dispatch("library_search", args, _ScopePolicy({lib_id}, "yes"))
    plain_set = service._dispatch("library_search", args, frozenset({lib_id}))

    assert [hit["relative_path"] for hit in allowed["hits"]] == [
        "private/family/clip-a.mp4",
        "private/family/clip-b.mp4",
    ]
    assert all("relative_path" not in hit for hit in denied["hits"])
    assert all("relative_path" not in hit for hit in truthy_non_bool["hits"])
    assert all("relative_path" not in hit for hit in plain_set["hits"])
