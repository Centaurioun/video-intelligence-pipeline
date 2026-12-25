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
