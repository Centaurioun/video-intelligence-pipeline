"""Capture Codex session lifecycle observations in the H0-pinned local registry."""

from __future__ import annotations

import json
import os
from pathlib import Path
import selectors
import subprocess
import sys
import time
from datetime import datetime, timezone
from typing import Any, Callable, Sequence

from .local_registry import Registry, open_registry, resolve_registry_path

ORIGIN_URLS = {
    "https://github.com/Centaurioun/video-intelligence-pipeline.git",
    "git@github.com:Centaurioun/video-intelligence-pipeline.git",
}
HOOK_PIN_NAME = "codex-hook-config.json"
HOOK_DEADLINE_SECONDS = 2.4
APP_SERVER_REQUEST_SECONDS = 0.25
GIT_TIMEOUT_SECONDS = 0.2
SQLITE_TIMEOUT_SECONDS = 0.15
DATABASE_RESERVE_SECONDS = 0.6


def _remaining(deadline: float, reserve: float = 0.0) -> float:
    remaining = deadline - time.monotonic() - reserve
    if remaining <= 0:
        raise TimeoutError("Codex registry hook deadline elapsed")
    return remaining


def _git(cwd: Path, *args: str, deadline: float) -> str:
    return subprocess.check_output(
        ["git", "-C", str(cwd), *args], text=True, stderr=subprocess.DEVNULL,
        timeout=min(GIT_TIMEOUT_SECONDS, _remaining(deadline, DATABASE_RESERVE_SECONDS)),
    ).strip()


def _read_app_server_thread(session_id: str, deadline: float) -> dict[str, Any] | None:
    process = subprocess.Popen(
        ["codex", "app-server", "--stdio"], stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0,
    )
    selector = selectors.DefaultSelector()
    assert process.stdin is not None and process.stdout is not None
    selector.register(process.stdout, selectors.EVENT_READ)
    buffer = bytearray()
    next_id = 1

    def request(method: str, params: dict[str, Any], response_id: int) -> dict[str, Any]:
        process.stdin.write((json.dumps({"id": response_id, "method": method, "params": params}) + "\n").encode())
        process.stdin.flush()
        request_deadline = min(
            deadline - DATABASE_RESERVE_SECONDS,
            time.monotonic() + APP_SERVER_REQUEST_SECONDS,
        )
        while time.monotonic() < request_deadline:
            ready = selector.select(max(0, request_deadline - time.monotonic()))
            if not ready:
                break
            chunk = os.read(process.stdout.fileno(), 4096)
            if not chunk:
                break
            buffer.extend(chunk)
            while b"\n" in buffer:
                line, _, rest = buffer.partition(b"\n")
                buffer[:] = rest
                try:
                    message = json.loads(line)
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
                if message.get("id") == response_id:
                    if "error" in message:
                        raise RuntimeError("Codex app-server rejected the read")
                    return message.get("result", {})
        raise TimeoutError("Codex app-server read timed out")

    try:
        initialized = request("initialize", {
            "clientInfo": {"name": "vip-local-registry", "title": "VIP local registry", "version": "1.0"},
            "capabilities": {"experimentalApi": True},
        }, next_id)
        if not initialized:
            return None
        next_id += 1
        process.stdin.write(b'{"method":"initialized","params":{}}\n')
        process.stdin.flush()
        result = request("thread/read", {"threadId": session_id}, next_id)
        thread = result.get("thread") if isinstance(result, dict) else None
        if not isinstance(thread, dict) or thread.get("id") != session_id:
            return None
        return thread
    finally:
        selector.close()
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=min(0.1, max(0.0, deadline - time.monotonic())))
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def _load_pin(common_dir: Path, current_origin: str) -> Path:
    local_dir = common_dir / "vip-local"
    if local_dir.is_symlink():
        raise ValueError("H0 registry directory may not be a symlink")
    pin_path = local_dir / HOOK_PIN_NAME
    if pin_path.is_symlink() or not pin_path.is_file():
        raise ValueError("H0 registry pin is missing")
    pin = json.loads(pin_path.read_text(encoding="utf-8"))
    if not isinstance(pin, dict):
        raise ValueError("H0 registry pin is invalid")
    pinned_common = Path(pin.get("git_common_dir", "")).resolve(strict=True)
    if pinned_common != common_dir or pin.get("origin_url") != current_origin:
        raise ValueError("H0 registry pin does not match this repository")
    if current_origin not in ORIGIN_URLS:
        raise ValueError("repository origin is not approved")
    registry_path = resolve_registry_path(common_dir, Path(pin.get("registry_path", "")))
    if registry_path.is_symlink() or not registry_path.is_file():
        raise ValueError("pinned H0 registry is unavailable")
    if not Registry.existing_binding_matches(registry_path, common_dir, current_origin):
        raise ValueError("pinned H0 registry binding does not match")
    return registry_path


def handle_event(
    event_name: str,
    payload: dict[str, Any],
    *,
    observed_utc: str | None = None,
    thread_reader: Callable[..., dict[str, Any] | None] = _read_app_server_thread,
) -> None:
    """Record only native session identity and observed Git metadata."""
    deadline = time.monotonic() + HOOK_DEADLINE_SECONDS
    if event_name not in {"SessionStart", "SessionEnd", "SubagentStart", "SubagentStop"} or not isinstance(payload, dict):
        raise ValueError("unsupported Codex hook event")
    session_id = payload.get("session_id")
    cwd = payload.get("cwd")
    if not isinstance(session_id, str) or not session_id.strip() or not isinstance(cwd, str) or not Path(cwd).is_absolute():
        raise ValueError("Codex hook identity or cwd is unavailable")
    observed_at = observed_utc or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    repo_values = _git(Path(cwd), "rev-parse", "--show-toplevel", "--path-format=absolute", "--git-common-dir", "HEAD", deadline=deadline).splitlines()
    if len(repo_values) != 3:
        raise ValueError("Git worktree metadata is incomplete")
    worktree_path, common_dir, head = Path(repo_values[0]).resolve(strict=True), Path(repo_values[1]).resolve(strict=True), repo_values[2]
    origin = _git(worktree_path, "remote", "get-url", "origin", deadline=deadline)
    registry_path = _load_pin(common_dir, origin)
    db_timeout = min(SQLITE_TIMEOUT_SECONDS, _remaining(deadline, reserve=0.4))
    registry = open_registry(registry_path, timeout_seconds=db_timeout)
    if not registry.bind_existing_repository(common_dir, origin):
        raise ValueError("H0 registry repository binding is unavailable")

    if event_name.startswith("Subagent"):
        agent_id, agent_type = payload.get("agent_id"), payload.get("agent_type")
        if payload.get("hook_event_name") != event_name:
            raise ValueError("Codex hook event identity does not match payload")
        if not isinstance(agent_id, str) or not agent_id.strip() or not isinstance(agent_type, str) or not agent_type.strip():
            raise ValueError("Codex subagent identity is unavailable")
        registry.record(registry._observation_event(
            "SUBAGENT_LIFECYCLE_OBSERVED", "subagent", agent_id, observed_at,
            {"parent_session_id": session_id, "agent_id": agent_id, "agent_type": agent_type,
             "hook_event_name": event_name, "observed_source": f"codex_hook.{event_name}"},
        ))
        if event_name == "SubagentStart":
            branch_name = _git(worktree_path, "branch", "--show-current", deadline=deadline)
            registry.observe_git_worktree(
                worktree_path, common_dir, f"refs/heads/{branch_name}" if branch_name else None,
                head, f"codex_hook.{event_name}", observed_at,
            )
        return

    with registry._connect() as db:
        existing = db.execute(
            "SELECT actual_title FROM threads WHERE native_thread_id=?", (session_id,),
        ).fetchone()
    title = existing["actual_title"] if existing else None
    if existing is None or title is None:
        try:
            native = thread_reader(session_id, deadline) if thread_reader is _read_app_server_thread else thread_reader(session_id)
            if isinstance(native, dict) and native.get("id") == session_id:
                candidate = native.get("name")
                if isinstance(candidate, str):
                    title = candidate
        except (OSError, RuntimeError, TimeoutError, subprocess.SubprocessError):
            pass

    source = f"codex_hook.{event_name}"
    if existing is None or title is not None:
        registry.bind_native_thread(session_id, session_id, title, "codex", source, observed_utc=observed_at)
    if event_name == "SessionStart":
        branch_name = _git(worktree_path, "branch", "--show-current", deadline=deadline)
        worktree_id = registry.observe_git_worktree(
            worktree_path, common_dir, f"refs/heads/{branch_name}" if branch_name else None,
            head, source, observed_at,
        )
        registry.associate_thread_worktree(session_id, worktree_id, source, observed_at)
    registry.observe_thread_activity(
        session_id, "active" if event_name == "SessionStart" else "idle", source,
        observed_utc=observed_at,
    )


def main(argv: Sequence[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    event_name = args[0] if args else ""
    try:
        payload = json.load(sys.stdin)
        handle_event(event_name, payload)
    except Exception as exc:
        print(f"VIP local registry hook skipped {event_name or 'unknown'} ({type(exc).__name__})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
