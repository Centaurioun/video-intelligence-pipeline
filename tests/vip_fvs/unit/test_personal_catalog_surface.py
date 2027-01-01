"""Exercise the actual desktop surface wiring with synthetic private state."""
import json
from pathlib import Path

import pytest

from vip_fvs import bridge, personal_delivery, personal_model_client


@pytest.fixture
def surface(tmp_path, monkeypatch):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    folder = tmp_path / "generated"
    folder.mkdir()
    class Client:
        def __init__(self, *_a, **_kw):
            pass
        def _exchange(self, *_a, **_kw):
            return True
        def close(self):
            pass
    monkeypatch.setattr(personal_model_client, "PersonalModelExecutionClient", Client)
    monkeypatch.setattr(personal_delivery, "ensure_owner", lambda *_a, **_kw: None)
    def run(server):
        def call(operation, **arguments):
            return json.loads(server.handle_line(json.dumps({
                "protocol_version": 1, "request_id": "test", "operation": operation,
                "arguments": arguments,
            }).encode()))
        yield call
    def invoke(server):
        callback(next(run(server)))
    callback = lambda _call: None
    def execute(fn):
        nonlocal callback
        callback = fn
        monkeypatch.setattr(bridge, "run_stdio", invoke)
        personal_delivery.run_surface("desktop", state, config=None, allowed=folder)
    return execute, state, folder


def test_pc01_pc02_real_surface_catalog_summary_and_empty(surface):
    execute, _state, folder = surface
    def check(call):
        created = call("library_create", path=str(folder))
        assert created["status"] == "OK"
        status = call("media_status")
        assert status["status"] == "OK"
        summary = status["result"]
        assert summary["declared_count"] == 0
        assert summary["scope"] == {
            "basis": "CURRENT_MANIFEST", "declared_entry_count": 0,
            "archive_coverage_state": "NOT_OBSERVED",
        }
        assert summary["operation_eligibility"]["media_catalog"] == "AVAILABLE"
        catalog = call("media_catalog", filter={}, limit=50, offset=0)
        assert catalog["status"] == "OK"
        assert catalog["result"]["items"] == []
        assert catalog["result"]["declared_count"] == 0
    execute(check)


def test_pc05_unsupported_scope_is_structured(surface):
    execute, _state, _folder = surface
    def check(call):
        response = call("media_manifest", scope={"kind": "RETAINED_WINDOW", "selection_id": "invalid"})
        assert response["status"] in ("ERROR", "UNAVAILABLE")
        assert response.get("error_code")
    execute(check)


def test_pc04_offline_is_not_reported_as_empty(surface):
    execute, _state, folder = surface
    def check(call):
        created = call("library_create", path=str(folder))
        key = created["result"]["library_id"]
        folder.rename(folder.with_name("offline"))
        assert call("library_status", library_id=key)["result"]["availability"] == "OFFLINE"
        status = call("media_status")
        assert status["status"] != "OK"
        assert status["result"]["error_code"] == "LIBRARY_OFFLINE"
        catalog = call("media_catalog", filter={}, limit=50, offset=0)
        assert catalog["status"] != "OK"
        assert catalog["error_code"] == "LIBRARY_OFFLINE"
    execute(check)


def test_pc05_filter_validation_is_structured(surface):
    execute, _state, _folder = surface
    def check(call):
        result = call("media_catalog", filter={"unexpected": True}, limit=50, offset=0)
        assert result["status"] == "ERROR"
        assert result["error_code"] == "MEDIA_CATALOG_FILTER_INVALID"
    execute(check)


def test_relink_cannot_change_out_of_scope_library(surface):
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    execute, state, allowed = surface
    other = allowed.with_name("other")
    other.mkdir()
    def check(call):
        registry = PersonalLibraryRegistry(state / "registry")
        try:
            foreign = registry.create("foreign", str(other))
            before = registry.get(foreign.library_id)
            response = call("library_relink", library_id=foreign.library_id, path=str(allowed))
            assert response["status"] == "ERROR"
            assert response["error_code"] == "LIBRARY_SCOPE_DENIED"
            assert registry.get(foreign.library_id) == before
            assert not (state / foreign.library_id).exists()
        finally:
            registry.close()
    execute(check)


def test_restore_does_not_touch_foreign_root_or_binding(surface, monkeypatch):
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    execute, state, allowed = surface
    foreign_root = allowed.with_name("foreign")
    foreign_root.mkdir()
    registry = PersonalLibraryRegistry(state / "registry")
    try:
        foreign = registry.create("foreign", str(foreign_root))
    finally:
        registry.close()
    info = foreign_root.stat()
    binding = state / foreign.library_id
    binding.write_text(json.dumps([str(foreign_root), info.st_dev, info.st_ino]))
    touched = []
    original_lstat, original_read_text = Path.lstat, Path.read_text

    def guarded_lstat(path, *args, **kwargs):
        if path == foreign_root:
            touched.append("root")
        return original_lstat(path, *args, **kwargs)

    def guarded_read_text(path, *args, **kwargs):
        if path == binding:
            touched.append("binding")
        return original_read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "lstat", guarded_lstat)
    monkeypatch.setattr(Path, "read_text", guarded_read_text)
    def check(call):
        assert call("library_status", library_id=foreign.library_id)["error_code"] == "LIBRARY_SCOPE_DENIED"
        assert touched == []
    execute(check)


@pytest.mark.parametrize("operation,extra", [
    ("library_status", {"unexpected": True}),
    ("library_relink", {}),
    ("library_relink", {"path": 42, "unexpected": True}),
    ("library_catalog", {"limit": 1, "offset": 0, "extra": 1}),
])
def test_cs01_invalid_scoped_arguments_precede_registry_lookup(surface, monkeypatch, operation, extra):
    from vip_fvs.personal_library_registry import LibraryId, PersonalLibraryRegistry
    execute, _state, _allowed = surface
    def forbidden(*_args, **_kwargs):
        pytest.fail("invalid arguments reached registry lookup")
    monkeypatch.setattr(PersonalLibraryRegistry, "get", forbidden)
    def check(call):
        result = call(operation, library_id=LibraryId.new().value, **extra)
        assert result["error_code"] == "BRIDGE_ARGUMENTS_INVALID"
    execute(check)


def test_cs03_cs04_unknown_and_foreign_are_indistinguishable(surface):
    from vip_fvs.personal_library_registry import LibraryId, PersonalLibraryRegistry
    execute, state, allowed = surface
    foreign = allowed.with_name("foreign-cs")
    foreign.mkdir()
    registry = PersonalLibraryRegistry(state / "registry")
    try:
        other = registry.create("foreign", str(foreign)).library_id
    finally:
        registry.close()
    def check(call):
        own = call("library_create", path=str(allowed))["result"]["library_id"]
        assert call("library_status", library_id=own)["result"]["availability"] == "AVAILABLE"
        for operation, args in (("library_status", {}), ("library_relink", {"path": str(allowed)})):
            for key in (other, LibraryId.new().value):
                response = call(operation, library_id=key, **args)
                assert response["error_code"] == "LIBRARY_SCOPE_DENIED"
    execute(check)


def test_cs05_cs06_foreign_path_denied_before_filesystem(surface, monkeypatch):
    execute, _state, allowed = surface
    foreign = allowed.with_name("foreign-cs")
    foreign.mkdir()
    original = Path.resolve
    def guarded(path, *args, **kwargs):
        if path == foreign:
            pytest.fail("foreign path resolved before scope denial")
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, "resolve", guarded)
    def check(call):
        response = call("library_create", path=str(foreign))
        assert response["error_code"] == "LIBRARY_SCOPE_DENIED"
    execute(check)


def test_cs07_missing_binding_reports_offline(surface):
    execute, state, allowed = surface
    def check(call):
        key = call("library_create", path=str(allowed))["result"]["library_id"]
        (state / key).unlink()
        assert call("library_status", library_id=key)["result"]["availability"] == "OFFLINE"
        assert call("media_status")["result"]["error_code"] == "LIBRARY_OFFLINE"
    execute(check)


@pytest.mark.parametrize("kind", ["float", "symlink", "hardlink"])
def test_cs07_binding_must_be_canonical_regular_file(surface, kind):
    import os
    execute, state, allowed = surface
    def check(call):
        key = call("library_create", path=str(allowed))["result"]["library_id"]
        binding = state / key
        if kind == "float":
            values = json.loads(binding.read_text())
            values[1] = float(values[1])
            binding.write_text(json.dumps(values))
        else:
            other = state / "binding-copy"
            binding.rename(other)
            if kind == "symlink":
                binding.symlink_to(other)
            else:
                os.link(other, binding)
        assert call("library_status", library_id=key)["result"]["availability"] == "OFFLINE"
        assert call("media_status")["result"]["error_code"] == "LIBRARY_OFFLINE"
    execute(check)


def test_cs08_unscoped_unknown_retains_not_found(tmp_path):
    from vip_fvs.personal_delivery import DeliveryService
    from vip_fvs.personal_library_registry import LibraryId, PersonalLibraryRegistry

    registry = PersonalLibraryRegistry(tmp_path / "registry")
    try:
        service = DeliveryService(tmp_path, registry, None, None, allowed=None)
        with pytest.raises(KeyError, match="LIBRARY_NOT_FOUND"):
            service.desktop("library_status", {"library_id": LibraryId.new().value})
    finally:
        registry.close()


def test_cs01_playback_shape_validated_before_lookup(surface, monkeypatch):
    from vip_fvs.personal_library_registry import LibraryId, PersonalLibraryRegistry
    execute, _state, _allowed = surface
    def forbidden(*_args, **_kwargs):
        pytest.fail("malformed playback reached registry lookup")
    monkeypatch.setattr(PersonalLibraryRegistry, "get", forbidden)
    def check(call):
        result = call("library_playback", library_id=LibraryId.new().value)
        assert result["error_code"] == "BRIDGE_ARGUMENTS_INVALID"
    execute(check)


@pytest.mark.parametrize("operation,values,code", [
    ("library_catalog", {"limit": True}, "BRIDGE_ARGUMENTS_INVALID"),
    ("library_catalog", {"offset": -1}, "BRIDGE_ARGUMENTS_INVALID"),
    ("library_catalog", {"occurrence_id": ""}, "BRIDGE_ARGUMENTS_INVALID"),
    ("library_catalog", {"occurrence_id": 7}, "BRIDGE_ARGUMENTS_INVALID"),
    ("library_catalog", {"source_revision_id": "rev-1"}, "BRIDGE_ARGUMENTS_INVALID"),
    ("library_catalog", {"occurrence_id": "occ-1", "source_revision_id": "   "}, "BRIDGE_ARGUMENTS_INVALID"),
    ("library_samples", {"generation": "g", "occurrence_id": "o", "source_revision_id": "r", "limit": 33}, "BRIDGE_ARGUMENTS_INVALID"),
    ("library_samples", {"generation": "", "occurrence_id": "o", "source_revision_id": "r"}, "BRIDGE_ARGUMENTS_INVALID"),
    ("library_search", {"query": "", "top_k": 1}, "LIBRARY_QUERY_INVALID"),
    ("library_search", {"query": "x" * 1025}, "LIBRARY_QUERY_TOO_LONG"),
    ("library_search", {"query": "x", "top_k": False}, "LIBRARY_QUERY_INVALID"),
    ("library_playback", {"generation": "g", "occurrence_id": 5, "window_fingerprint": "w"}, "BRIDGE_ARGUMENTS_INVALID"),
    ("library_cancel", {"job_id": []}, "BRIDGE_ARGUMENTS_INVALID"),
])
def test_cs01_malformed_values_precede_scoped_lookup(surface, monkeypatch, operation, values, code):
    from vip_fvs.personal_library_registry import LibraryId, PersonalLibraryRegistry
    execute, _state, _allowed = surface
    def forbidden(*_args, **_kwargs):
        pytest.fail("malformed values reached registry lookup")
    monkeypatch.setattr(PersonalLibraryRegistry, "get", forbidden)
    def check(call):
        response = call(operation, library_id=LibraryId.new().value, **values)
        assert response["error_code"] == code
    execute(check)


@pytest.mark.parametrize("filters,limit,offset,code", [
    ({"bad": True}, 50, 0, "MEDIA_CATALOG_FILTER_INVALID"),
    ({}, True, 0, "MEDIA_CATALOG_PAGE_INVALID"),
    ({}, 50, -1, "MEDIA_CATALOG_PAGE_INVALID"),
])
def test_cs01_media_catalog_validation_precedes_context(surface, monkeypatch, filters, limit, offset, code):
    execute, _state, _allowed = surface
    def forbidden(*_args, **_kwargs):
        pytest.fail("invalid catalog request touched context")
    monkeypatch.setattr(personal_delivery.PersonalCollectionWorkspace, "_catalog_context", forbidden)
    def check(call):
        assert call("media_catalog", filter=filters, limit=limit, offset=offset)["error_code"] == code
    execute(check)


def test_d11_personal_surface_unindexed_vs_offline_and_library_catalog_paging(
    surface, monkeypatch,
):
    from types import SimpleNamespace
    import vip_fvs.personal_library_management as mgmt_mod

    execute, _state, folder = surface
    # Put >50 synthetic files on disk? No, mock completed_generation_with_inventory for >50-row paging
    entries = tuple(
        SimpleNamespace(
            occurrence_id=f"occ-{i:03}",
            source_revision_id=f"rev-{i:03}",
            relative_path=f"clip-{i:03}.mp4",
            sha256=f"{i + 1:064x}",
        )
        for i in range(65)
    )
    fake_manifest = SimpleNamespace(
        sha256="a" * 64,
        coverage_state="COMPLETE",
        included_occurrence_ids=tuple(e.occurrence_id for e in entries),
        excluded_occurrences=(),
    )
    fake_identity = SimpleNamespace(expected_coverage=())
    fake_snapshot = SimpleNamespace(entries=entries)

    def check(call):
        lib_id = call("library_create", path=str(folder))["result"]["library_id"]
        # 1. Unindexed (unpublished) library: availability=AVAILABLE, coverage=UNPUBLISHED, items=[]
        st_unindexed = call("library_status", library_id=lib_id)["result"]
        assert st_unindexed["availability"] == "AVAILABLE"
        assert st_unindexed["coverage"] == "UNPUBLISHED"
        assert call("library_catalog", library_id=lib_id, limit=50, offset=0)["result"]["items"] == []

        # 2. >50-row paging in library_catalog
        monkeypatch.setattr(
            mgmt_mod, "completed_generation_with_inventory",
            lambda *_a: (fake_manifest, fake_identity, fake_snapshot),
        )
        p1 = call("library_catalog", library_id=lib_id, limit=50, offset=0)["result"]
        p2 = call("library_catalog", library_id=lib_id, limit=50, offset=50)["result"]
        assert p1["total"] == 65 and len(p1["items"]) == 50 and p1["offset"] == 0
        assert p2["total"] == 65 and len(p2["items"]) == 15 and p2["offset"] == 50

        # 3. Targeted occurrence_id (+ optional source_revision_id) lookup beyond index 50
        targeted = call(
            "library_catalog",
            library_id=lib_id,
            occurrence_id="occ-062",
            source_revision_id="rev-062",
            limit=1,
            offset=0,
        )["result"]
        assert targeted["total"] == 1
        assert targeted["generation"] == fake_manifest.sha256
        assert [item["occurrence_id"] for item in targeted["items"]] == ["occ-062"]

        absent = call(
            "library_catalog",
            library_id=lib_id,
            occurrence_id="occ-999",
            limit=1,
            offset=0,
        )["result"]
        assert absent["total"] == 0
        assert absent["items"] == []
    execute(check)
