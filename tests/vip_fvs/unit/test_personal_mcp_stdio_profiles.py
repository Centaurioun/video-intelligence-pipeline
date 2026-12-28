"""Unit tests for Personal MCP strict stdio client profiles and disclosure policy."""
from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs import personal_delivery, personal_library_management
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import LibraryId, PersonalLibraryRegistry
from vip_fvs.personal_mcp_profile import (
    PROFILE_CLOUD_OPAQUE,
    PROFILE_LOCAL_TRUSTED,
    PersonalMcpClientProfile,
    apply_disclosure_policy,
    build_client_profile,
    parse_personal_delivery_argv,
    require_startup_authorization,
)


def _seed_registered_library(state: Path, root: Path, name: str) -> str:
    root.mkdir(parents=True, exist_ok=True)
    registry = PersonalLibraryRegistry(state / "registry")
    try:
        item = registry.create(name, str(root))
        stat_info = root.lstat()
        binding = [str(root), stat_info.st_dev, stat_info.st_ino]
        (state / item.library_id).write_text(json.dumps(binding), encoding="utf-8")
        return item.library_id
    finally:
        registry.close()


def _init_personal_state(tmp_path: Path) -> tuple[Path, str, str]:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    jobs = JobStore(state / "jobs")
    jobs.close()
    lib_a = _seed_registered_library(state, tmp_path / "lib_a", "Library A")
    lib_b = _seed_registered_library(state, tmp_path / "lib_b", "Library B")
    return state, lib_a, lib_b


def test_parse_argv_refuses_default_cloud_opaque_without_allowlist() -> None:
    with pytest.raises(ValueError, match="LIBRARY_UNAUTHORIZED"):
        parse_personal_delivery_argv(["mcp"])
    with pytest.raises(ValueError, match="LIBRARY_UNAUTHORIZED"):
        parse_personal_delivery_argv(["mcp", "--client-profile", PROFILE_CLOUD_OPAQUE])


def test_parse_argv_binds_cloud_opaque_with_allow_library() -> None:
    lib_id = LibraryId.new().value
    mode, profile = parse_personal_delivery_argv([
        "mcp",
        "--client-profile",
        PROFILE_CLOUD_OPAQUE,
        "--allow-library",
        lib_id,
    ])
    assert mode == "mcp"
    assert profile == PersonalMcpClientProfile(
        name=PROFILE_CLOUD_OPAQUE,
        allowed_libraries=frozenset({lib_id}),
    )


def test_parse_argv_accepts_local_trusted_and_equals_syntax() -> None:
    lib_id = LibraryId.new().value
    mode, local_all = parse_personal_delivery_argv([
        "mcp",
        f"--client-profile={PROFILE_LOCAL_TRUSTED}",
    ])
    assert mode == "mcp"
    assert local_all == PersonalMcpClientProfile(name=PROFILE_LOCAL_TRUSTED)

    _, scoped = parse_personal_delivery_argv(["mcp", f"--allow-library={lib_id}"])
    assert scoped == PersonalMcpClientProfile(
        name=PROFILE_CLOUD_OPAQUE,
        allowed_libraries=frozenset({lib_id}),
    )


def test_parse_argv_rejects_invalid_profile_and_non_mcp_flags() -> None:
    with pytest.raises(ValueError, match="MCP_CLIENT_PROFILE_INVALID"):
        parse_personal_delivery_argv(["mcp", "--client-profile", "unknown-tier"])
    with pytest.raises(ValueError, match="INVALID_PRODUCTION_SURFACE"):
        parse_personal_delivery_argv(["desktop", "--client-profile", PROFILE_LOCAL_TRUSTED])
    with pytest.raises(ValueError, match="INVALID_PRODUCTION_SURFACE"):
        parse_personal_delivery_argv(["mcp", "--allow-library"])
    with pytest.raises(ValueError, match="IDENTITY_INVALID"):
        build_client_profile(PROFILE_CLOUD_OPAQUE, ["not-a-library-id"])


def test_startup_surfaces_fail_closed_without_allowlist(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    with pytest.raises(ValueError, match="LIBRARY_UNAUTHORIZED"):
        personal_delivery.run_surface("mcp", state, None, None)
    with pytest.raises(ValueError, match="LIBRARY_UNAUTHORIZED"):
        personal_delivery._run_personal_mcp_surface(state, None, None, SimpleNamespace())
    with pytest.raises(ValueError, match="LIBRARY_UNAUTHORIZED"):
        require_startup_authorization(PersonalMcpClientProfile())


def test_invoke_operation_fails_closed_by_default_even_with_registered_libraries(
    tmp_path: Path,
) -> None:
    state, lib_a, lib_b = _init_personal_state(tmp_path)

    listed = personal_delivery._invoke_personal_mcp_operation(
        state, None, None, "library_list", {},
    )
    assert listed == {"status": "OK", "libraries": []}

    status_a = personal_delivery._invoke_personal_mcp_operation(
        state, None, None, "library_status", {"library_id": lib_a},
    )
    assert status_a == {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED"}

    search_b = personal_delivery._invoke_personal_mcp_operation(
        state, None, None, "library_search", {"library_id": lib_b, "query": "sunset"},
    )
    assert search_b == {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED", "hits": []}


def test_invoke_operation_enforces_cloud_opaque_allowlist_and_redacts_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state, lib_a, lib_b = _init_personal_state(tmp_path)
    profile = build_client_profile(PROFILE_CLOUD_OPAQUE, [lib_a])

    listed = personal_delivery._invoke_personal_mcp_operation(
        state, None, None, "library_list", {}, client_profile=profile,
    )
    assert listed == {"status": "OK", "libraries": [{"library_id": lib_a, "name": "Library A"}]}

    denied = personal_delivery._invoke_personal_mcp_operation(
        state, None, None, "library_status", {"library_id": lib_b}, client_profile=profile,
    )
    assert denied == {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED"}

    fake_hit = {
        "rank": 1,
        "occurrence_id": "occ-1",
        "source_revision_id": "rev-1",
        "relative_path": "private/secret_clip.mp4",
        "window_fingerprint": "w" * 64,
        "score": 0.91,
    }
    monkeypatch.setattr(
        personal_library_management,
        "search",
        lambda *_a, **_kw: {"generation": "g" * 64, "hits": [dict(fake_hit)]},
    )
    res = personal_delivery._invoke_personal_mcp_operation(
        state,
        object(),
        None,
        "library_search",
        {"library_id": lib_a, "query": "sunset", "compact": False},
        client_profile=profile,
    )
    assert res["status"] == "OK"
    assert len(res["hits"]) == 1
    assert "relative_path" not in res["hits"][0]
    assert res["hits"][0]["occurrence_id"] == "occ-1"


def test_invoke_operation_local_trusted_authorizes_all_and_preserves_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state, lib_a, lib_b = _init_personal_state(tmp_path)
    profile = build_client_profile(PROFILE_LOCAL_TRUSTED)

    listed = personal_delivery._invoke_personal_mcp_operation(
        state, None, None, "library_list", {}, client_profile=profile,
    )
    listed_ids = {item["library_id"] for item in listed["libraries"]}
    assert listed_ids == {lib_a, lib_b}

    fake_hit = {"rank": 1, "occurrence_id": "occ-1", "relative_path": "clips/a.mp4"}
    monkeypatch.setattr(
        personal_library_management,
        "search",
        lambda *_a, **_kw: {"generation": "g" * 64, "hits": [dict(fake_hit)]},
    )
    res = personal_delivery._invoke_personal_mcp_operation(
        state,
        object(),
        None,
        "library_search",
        {"library_id": lib_a, "query": "sunset", "compact": False},
        client_profile=profile,
    )
    assert res["hits"][0]["relative_path"] == "clips/a.mp4"


def test_apply_disclosure_policy_leaves_non_search_payloads_unchanged() -> None:
    profile = build_client_profile(PROFILE_CLOUD_OPAQUE, [LibraryId.new().value])
    status_payload = {"status": "OK", "library_id": "lib", "availability": "AVAILABLE"}
    assert apply_disclosure_policy("library_status", status_payload, profile) == status_payload
    assert os.path.sep not in str(status_payload)
