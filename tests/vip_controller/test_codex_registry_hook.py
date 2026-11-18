from __future__ import annotations

import json
import io
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pytest

from scripts.vip_controller.local_registry import Registry, open_registry


ORIGIN = "https://github.com/Centaurioun/video-intelligence-pipeline.git"
OBSERVED_UTC = "2026-11-17T10:20:00Z"


def test_repo_hook_configuration_wires_session_and_subagent_events() -> None:
    config_path = Path(__file__).parents[2] / ".codex" / "hooks.json"
    assert config_path.is_file()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    assert set(config["hooks"]) == {"SessionStart", "SessionEnd", "SubagentStart", "SubagentStop"}
    for event_name in config["hooks"]:
        handler = config["hooks"][event_name][0]["hooks"][0]
        assert handler["type"] == "command"
        assert handler["async"] is False
        assert handler["timeoutSec"] == 3
        assert "git rev-parse --show-toplevel" in handler["command"]
        assert f"codex_registry_hook {event_name}'" in handler["command"]


def test_repo_hook_command_imports_from_nested_repository_directory() -> None:
    config_path = Path(__file__).parents[2] / ".codex" / "hooks.json"
    command = json.loads(config_path.read_text(encoding="utf-8"))["hooks"]["SessionStart"][0]["hooks"][0]["command"]
    root = config_path.parents[1]
    result = subprocess.run(
        command, shell=True, cwd=root / "tests", input="{}", text=True,
        capture_output=True, check=False,
    )

    assert result.returncode == 0
    assert "ModuleNotFoundError" not in result.stderr
    assert "ValueError" in result.stderr


def test_registry_lock_contention_fails_within_hook_budget(tmp_path: Path) -> None:
    root, registry_path = _repository(tmp_path)
    lock = sqlite3.connect(registry_path, isolation_level=None)
    lock.execute("BEGIN EXCLUSIVE")
    started = time.monotonic()
    try:
        with pytest.raises((TimeoutError, sqlite3.OperationalError)):
            _handle_event("SessionStart", _payload(root), thread_reader=_read_thread)
    finally:
        lock.rollback()
        lock.close()

    assert time.monotonic() - started < 1.5


def _handle_event(*args: object, **kwargs: object) -> None:
    from scripts.vip_controller.codex_registry_hook import handle_event

    handle_event(*args, **kwargs)


def _repository(tmp_path: Path, *, pinned: bool = True, database: bool = True) -> tuple[Path, Path]:
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "remote", "add", "origin", ORIGIN], check=True)
    (root / "README.md").write_text("synthetic", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "README.md"], check=True)
    subprocess.run([
        "git", "-C", str(root), "-c", "user.name=Registry Test", "-c",
        "user.email=registry-test@example.invalid", "commit", "-qm", "initial",
    ], check=True)
    common = Path(subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "--path-format=absolute", "--git-common-dir"],
        text=True,
    ).strip())
    registry_path = common / "vip-local" / "registry.sqlite3"
    if database:
        registry = open_registry(registry_path)
        registry.bind_repository("repo-1", common, ORIGIN, root)
    if pinned:
        pin_path = common / "vip-local" / "codex-hook-config.json"
        pin_path.write_text(json.dumps({
            "git_common_dir": str(common),
            "origin_url": ORIGIN,
            "registry_path": str(registry_path),
        }), encoding="utf-8")
    return root, registry_path


def _read_thread(session_id: str) -> dict[str, str | None]:
    return {"id": session_id, "name": "Local lifecycle test", "cwd": None}


def _payload(root: Path) -> dict[str, object]:
    return {
        "session_id": "native-thread-1",
        "cwd": str(root),
        "source": "startup",
        "transcript_path": "SECRET_TRANSCRIPT_PATH",
        "prompt": "SECRET_PROMPT_TEXT",
    }


def _rows(registry_path: Path) -> tuple[list[tuple[object, ...]], tuple[object, ...], tuple[object, ...]]:
    with sqlite3.connect(registry_path) as db:
        events = db.execute("SELECT event_type, details_json FROM events ORDER BY event_type").fetchall()
        thread = db.execute(
            "SELECT native_thread_id, actual_title, activity_state, archive_state, worktree_id "
            "FROM threads WHERE native_thread_id='native-thread-1'"
        ).fetchone()
        worktree = db.execute(
            "SELECT worktree_id, absolute_canonical_path, branch_ref, head_sha, status, disposable_registered "
            "FROM worktrees"
        ).fetchone()
    return events, thread, worktree


def test_session_start_registers_thread_title_and_full_git_worktree(tmp_path: Path) -> None:
    root, registry_path = _repository(tmp_path)

    _handle_event("SessionStart", _payload(root), observed_utc=OBSERVED_UTC, thread_reader=_read_thread)

    events, thread, worktree = _rows(registry_path)
    assert thread == ("native-thread-1", "Local lifecycle test", "active", "UNKNOWN", worktree[0])
    assert worktree[1] == str(root.resolve())
    assert worktree[2] in {"refs/heads/master", "refs/heads/main"}
    assert len(worktree[3]) == 40
    assert worktree[4:] == ("PRESENT", 0)
    assert any(event_type == "THREAD_ACTIVITY_OBSERVED" for event_type, _ in events)
    assert all("SECRET_PROMPT_TEXT" not in details and "transcript_path" not in details
               for _, details in events)


def test_session_start_resume_is_idempotent_and_null_title_stays_null(tmp_path: Path) -> None:
    root, registry_path = _repository(tmp_path)
    no_title = lambda session_id: {"id": session_id, "name": None, "cwd": str(root)}

    _handle_event("SessionStart", _payload(root), observed_utc=OBSERVED_UTC, thread_reader=no_title)
    before = len(_rows(registry_path)[0])
    _handle_event("SessionStart", _payload(root), observed_utc=OBSERVED_UTC, thread_reader=no_title)

    events, thread, _ = _rows(registry_path)
    assert len(events) == before
    assert thread[1] is None
    assert thread[2] == "active"


def test_session_end_records_idle_without_archiving_or_removing_worktree(tmp_path: Path) -> None:
    root, registry_path = _repository(tmp_path)
    _handle_event("SessionStart", _payload(root), observed_utc=OBSERVED_UTC, thread_reader=_read_thread)
    end_payload = {"session_id": "native-thread-1", "cwd": str(root), "reason": "other"}
    def unexpected_title_read(session_id: str) -> dict[str, str | None]:
        raise AssertionError("existing title should not be re-read")

    _handle_event("SessionEnd", end_payload, observed_utc="2026-11-17T10:21:00Z", thread_reader=unexpected_title_read)

    _, thread, worktree = _rows(registry_path)
    assert thread[2:4] == ("idle", "UNKNOWN")
    assert worktree[4:] == ("PRESENT", 0)
    assert root.exists()


@pytest.mark.parametrize("event_name", ["SubagentStart", "SubagentStop"])
def test_subagent_events_record_parent_and_agent_identity_without_creating_thread(
    tmp_path: Path, event_name: str,
) -> None:
    root, registry_path = _repository(tmp_path)
    payload = {
        "session_id": "parent-native-session",
        "cwd": str(root),
        "hook_event_name": event_name,
        "agent_id": "agent-7",
        "agent_type": "explorer",
        "transcript_path": "SECRET_TRANSCRIPT_PATH",
    }

    _handle_event(event_name, payload, observed_utc=OBSERVED_UTC)
    before = _rows(registry_path)
    _handle_event(event_name, payload, observed_utc=OBSERVED_UTC)
    events, thread, worktree = _rows(registry_path)

    assert thread is None
    if event_name == "SubagentStart":
        assert worktree is not None
        assert worktree[1] == str(root.resolve())
        assert worktree[4:] == ("PRESENT", 0)
    else:
        assert worktree is None
    subagent_events = [(kind, json.loads(details)) for kind, details in events
                       if kind == "SUBAGENT_LIFECYCLE_OBSERVED"]
    assert len(subagent_events) == 1
    details = subagent_events[0][1]
    assert details == {
        "agent_id": "agent-7",
        "agent_type": "explorer",
        "hook_event_name": event_name,
        "parent_session_id": "parent-native-session",
        "observed_source": f"codex_hook.{event_name}",
    }
    assert len(events) == len(before[0])
    assert all("SECRET_TRANSCRIPT_PATH" not in details_json for _, details_json in events)
    with sqlite3.connect(registry_path) as db:
        observed_utc = db.execute(
            "SELECT observed_utc FROM events WHERE event_type='SUBAGENT_LIFECYCLE_OBSERVED'"
        ).fetchone()[0]
    assert observed_utc == OBSERVED_UTC


def test_subagent_event_rejects_payload_event_mismatch(tmp_path: Path) -> None:
    root, registry_path = _repository(tmp_path)
    payload = {
        "session_id": "parent-native-session", "cwd": str(root),
        "hook_event_name": "SubagentStop", "agent_id": "agent-7", "agent_type": "explorer",
    }
    before = len(_rows(registry_path)[0])

    with pytest.raises(ValueError, match="event identity"):
        _handle_event("SubagentStart", payload, observed_utc=OBSERVED_UTC)

    assert len(_rows(registry_path)[0]) == before


@pytest.mark.parametrize("pinned", [False, True])
def test_wrong_repo_or_missing_pin_fails_before_registry_write(tmp_path: Path, pinned: bool) -> None:
    root, registry_path = _repository(tmp_path, pinned=pinned)
    if pinned:
        subprocess.run(["git", "-C", str(root), "remote", "set-url", "origin", "https://example.invalid/wrong.git"], check=True)
    before = len(_rows(registry_path)[0])

    with pytest.raises(ValueError):
        _handle_event("SessionStart", _payload(root), observed_utc=OBSERVED_UTC, thread_reader=_read_thread)

    assert len(_rows(registry_path)[0]) == before


def test_mismatched_registry_pin_fails_before_registry_write(tmp_path: Path) -> None:
    root, registry_path = _repository(tmp_path)
    common = registry_path.parent.parent
    pin_path = common / "vip-local" / "codex-hook-config.json"
    pin = json.loads(pin_path.read_text(encoding="utf-8"))
    pin["registry_path"] = str(tmp_path / "other.sqlite3")
    pin_path.write_text(json.dumps(pin), encoding="utf-8")
    before = len(_rows(registry_path)[0])

    with pytest.raises(ValueError):
        _handle_event("SessionStart", _payload(root), observed_utc=OBSERVED_UTC, thread_reader=_read_thread)

    assert len(_rows(registry_path)[0]) == before


def test_missing_pin_does_not_create_a_registry(tmp_path: Path) -> None:
    root, registry_path = _repository(tmp_path, pinned=False, database=False)

    with pytest.raises(ValueError, match="pin is missing"):
        _handle_event("SessionStart", _payload(root), observed_utc=OBSERVED_UTC, thread_reader=_read_thread)

    assert not registry_path.exists()


def test_hook_cli_failure_is_sanitized_and_does_not_block_session(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    import scripts.vip_controller.codex_registry_hook as hook

    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"session_id": "SECRET_SESSION_ID", "cwd": "SECRET_CWD"})))
    monkeypatch.setattr(hook, "handle_event", lambda *args: (_ for _ in ()).throw(ValueError("private details")))

    assert hook.main(["SessionStart"]) == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "ValueError" in captured.err
    assert "private details" not in captured.err
    assert "SECRET_SESSION_ID" not in captured.err
