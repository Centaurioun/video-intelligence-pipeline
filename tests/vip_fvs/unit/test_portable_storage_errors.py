"""Unit tests for structured, redacted stderr errors in portable storage entrypoints."""
import errno
import hashlib
import io
import json
import os
import plistlib
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import vip_runtime.runtime_release as runtime_release

from vip_fvs import portable_catalog as catalog
from vip_fvs import portable_settings as settings
from vip_fvs import portable_snapshot as ps


def _invoke_main(workspace, payload, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    with pytest.raises(SystemExit) as exc_info:
        settings.main(workspace)
    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    parsed = json.loads(captured.err)
    assert set(parsed.keys()) == {"error_code"}
    assert parsed["error_code"] in settings.ALLOWED_ERROR_CODES
    return parsed["error_code"], captured.err


def _sealed_snapshot(root, key, library_id, *, sequence=1):
    root.mkdir(parents=True, exist_ok=True)
    (root / "payload").write_bytes(f"seq-{sequence}".encode("ascii"))
    ps.seal(root, key, library_id, ["payload"], sequence=sequence)
    return root


def _run_storage_start(script_path, env=None):
    return subprocess.run(
        [sys.executable, "-I", "-B", str(script_path)],
        input="{}",
        text=True,
        capture_output=True,
        env=env,
        timeout=15,
    )


def _stage_start_workspace(tmp_path, *, mismatch_hash=False, wrong_interpreter=False):
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir(parents=True)
    script = storage_dir / "start.py"
    repo_script = Path(__file__).resolve().parents[3] / "scripts/vip_storage_start.py"
    script.write_text(repo_script.read_text())

    release_dir = tmp_path / "runtime/releases/rel-1"
    launchers = release_dir / "launchers/vip_runtime"
    launchers.mkdir(parents=True)
    manifest_bytes = b'{"release":"rel-1"}\n'
    (release_dir / "release-manifest.json").write_bytes(manifest_bytes)
    digest = hashlib.sha256(manifest_bytes).hexdigest()
    if mismatch_hash:
        digest = "0" * 64
    (storage_dir / "release.json").write_text(json.dumps({"directory": "rel-1", "sha256": digest}))

    python_path = "/nonexistent/other/python" if wrong_interpreter else sys.executable
    (launchers / "runtime_release.py").write_text(
        "from pathlib import Path\n"
        "from types import SimpleNamespace\n"
        "def resolve_release(workspace, release):\n"
        f"    return SimpleNamespace(python_executable=Path({python_path!r}), application_path=workspace)\n"
    )
    return script


@pytest.mark.parametrize(
    ("mismatch_hash", "wrong_interpreter", "expected_code"),
    [
        (True, False, "STORAGE_RELEASE_MISMATCH"),
        (False, True, "STORAGE_INTERPRETER_MISMATCH"),
    ],
)
def test_storage_start_emits_structured_startup_errors(
    tmp_path, mismatch_hash, wrong_interpreter, expected_code
):
    script = _stage_start_workspace(
        tmp_path, mismatch_hash=mismatch_hash, wrong_interpreter=wrong_interpreter
    )
    result = _run_storage_start(script)
    assert result.returncode == 1
    assert result.stdout == ""
    parsed = json.loads(result.stderr)
    assert parsed == {"error_code": expected_code}
    assert str(tmp_path) not in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize("bad_public", ["not-valid-hex!", "deadbeef", "abc"])
def test_import_invalid_hex_public_key_emits_error_code(tmp_path, monkeypatch, capsys, bad_public):
    payload = {
        "action": "import",
        "source": str(tmp_path / "missing"),
        "public": bad_public,
        "name": "Demo",
    }
    code, raw_stderr = _invoke_main(tmp_path, payload, monkeypatch, capsys)
    assert code == "INVALID_PUBLIC_KEY"
    assert bad_public not in raw_stderr
    assert str(tmp_path) not in raw_stderr


def test_import_wrong_publisher_and_invalid_name(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(ps, "validate_reader", lambda root, library: {})
    owner_key = ps.new_key(tmp_path / "owner.key")
    other_key = ps.new_key(tmp_path / "other.key")
    source = _sealed_snapshot(tmp_path / "snap", owner_key, "lib_" + "a" * 32)

    bad_name_payload = {
        "action": "import",
        "source": str(source),
        "public": owner_key.public_key().public_bytes_raw().hex(),
        "name": "   ",
    }
    code, raw_stderr = _invoke_main(tmp_path, bad_name_payload, monkeypatch, capsys)
    assert code == "INVALID_NAME"
    assert str(source) not in raw_stderr

    wrong_pub_payload = {
        "action": "import",
        "source": str(source),
        "public": other_key.public_key().public_bytes_raw().hex(),
        "name": "Valid Name",
    }
    code, raw_stderr = _invoke_main(tmp_path, wrong_pub_payload, monkeypatch, capsys)
    assert code == "WRONG_PUBLISHER"
    assert str(source) not in raw_stderr


def test_import_rollback_or_fork_emits_error_code(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(ps, "validate_reader", lambda root, library: {})
    key = ps.new_key(tmp_path / "publisher.key")
    pub_hex = key.public_key().public_bytes_raw().hex()
    library_id = "lib_" + "b" * 32
    newer = _sealed_snapshot(tmp_path / "snap-2", key, library_id, sequence=2)
    older = _sealed_snapshot(tmp_path / "snap-1", key, library_id, sequence=1)

    settings.request(
        tmp_path,
        {"action": "import", "source": str(newer), "public": pub_hex, "name": "Demo"},
    )
    code, raw_stderr = _invoke_main(
        tmp_path,
        {"action": "import", "source": str(older), "public": pub_hex, "name": "Demo"},
        monkeypatch,
        capsys,
    )
    assert code == "ROLLBACK_OR_FORK"
    assert str(older) not in raw_stderr


def test_export_existing_destination_emits_destination_exists(tmp_path, monkeypatch, capsys):
    existing_dest = tmp_path / "already-exists"
    existing_dest.mkdir()
    monkeypatch.setattr(
        settings,
        "request",
        lambda workspace, args: (_ for _ in ()).throw(FileExistsError(existing_dest)),
    )
    code, raw_stderr = _invoke_main(
        tmp_path,
        {"action": "export", "destination": str(existing_dest)},
        monkeypatch,
        capsys,
    )
    assert code == "DESTINATION_EXISTS"
    assert str(existing_dest) not in raw_stderr


def test_preview_stale_generation_and_no_preview(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(catalog, "open_reader", lambda workspace, key: tmp_path)
    binding = {"occurrence_id": "occ-1", "source_revision_id": "rev-1"}
    window = {"window_fingerprint": "wf-1", "occurrence_bindings": [binding]}
    manifest = SimpleNamespace(sha256="gen-current")
    identity = SimpleNamespace(expected_coverage=[window])
    monkeypatch.setattr(catalog, "inspect", lambda root: (manifest, identity, None))
    monkeypatch.setattr(ps, "read", lambda root, name: b'{"library":"lib_1"}')
    monkeypatch.setattr(ps, "preview_entries", lambda *args: iter(()))

    stale_args = {
        "action": "preview",
        "library_id": "lib_1",
        "generation": "gen-old",
        "occurrence_id": "occ-1",
        "source_revision_id": "rev-1",
        "window_fingerprint": "wf-1",
    }
    code, _ = _invoke_main(tmp_path, stale_args, monkeypatch, capsys)
    assert code == "STALE_LIBRARY_GENERATION"

    missing_preview_args = dict(stale_args, generation="gen-current")
    code, _ = _invoke_main(tmp_path, missing_preview_args, monkeypatch, capsys)
    assert code == "NO_PREVIEW"


def _stage_automatic_workspace(
    tmp_path, monkeypatch, *, mismatch_hash=False, wrong_interpreter=False
):
    fake_home = tmp_path / "home"
    fake_home.mkdir(exist_ok=True)
    monkeypatch.setenv("HOME", str(fake_home))
    workspace = tmp_path / "workspace"
    base = workspace / "backups/lib_demo"
    base.mkdir(parents=True, exist_ok=True)
    state = workspace / "personal"
    state.mkdir(parents=True, exist_ok=True)
    rel = workspace / "runtime/releases/rel-1"
    app_path = rel / "application"
    (rel / "launchers").mkdir(parents=True, exist_ok=True)
    (app_path / "src").mkdir(parents=True, exist_ok=True)
    (app_path / "experiments").mkdir(parents=True, exist_ok=True)
    manifest = b'{"release":"rel-1"}\n'
    (rel / "release-manifest.json").write_bytes(manifest)
    digest = "0" * 64 if mismatch_hash else hashlib.sha256(manifest).hexdigest()
    (workspace / "storage").mkdir(parents=True, exist_ok=True)
    (workspace / "storage/release.json").write_text(
        json.dumps({"directory": "rel-1", "sha256": digest})
    )
    python_path = Path("/nonexistent/other/python") if wrong_interpreter else Path(sys.executable)
    server = SimpleNamespace(python_executable=python_path, application_path=app_path)
    monkeypatch.setattr(runtime_release, "resolve_release", lambda ws, r: server)
    return workspace, base, state, fake_home, server


@pytest.mark.parametrize(
    "launchctl_exc",
    [
        subprocess.CalledProcessError(1, ["/bin/launchctl", "bootstrap"]),
        subprocess.TimeoutExpired(["/bin/launchctl", "bootstrap"], 20),
    ],
)
def test_launchctl_failure_emits_launch_agent_failed_and_cleans_plist(
    tmp_path, monkeypatch, capsys, launchctl_exc
):
    workspace, base, state, fake_home, _ = _stage_automatic_workspace(tmp_path, monkeypatch)
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: (_ for _ in ()).throw(launchctl_exc))
    monkeypatch.setattr(
        settings,
        "request",
        lambda ws, args: settings._automatic(base, state, True, workspace=workspace),
    )

    code, raw_stderr = _invoke_main(workspace, {"action": "automatic"}, monkeypatch, capsys)
    assert code == "LAUNCH_AGENT_FAILED"
    assert str(fake_home) not in raw_stderr
    assert not settings._agent(base).exists()


@pytest.mark.parametrize(
    "case",
    [
        (True, False, "STORAGE_RELEASE_MISMATCH"),
        (False, True, "STORAGE_INTERPRETER_MISMATCH"),
    ],
)
def test_automatic_rejects_unverified_release_or_interpreter(
    tmp_path, monkeypatch, capsys, case
):
    mismatch_hash, wrong_interpreter, expected_code = case
    workspace, base, state, _, _ = _stage_automatic_workspace(
        tmp_path, monkeypatch, mismatch_hash=mismatch_hash, wrong_interpreter=wrong_interpreter
    )
    monkeypatch.setattr(
        settings,
        "request",
        lambda ws, args: settings._automatic(base, state, True, workspace=workspace),
    )
    code, raw_stderr = _invoke_main(workspace, {"action": "automatic"}, monkeypatch, capsys)
    assert code == expected_code
    assert str(tmp_path) not in raw_stderr
    assert not settings._agent(base).exists()


def test_automatic_writes_pinned_0600_plist_and_disables_cleanly(tmp_path, monkeypatch):
    workspace, base, state, _, server = _stage_automatic_workspace(tmp_path, monkeypatch)
    calls: list[list[str]] = []
    monkeypatch.setattr(subprocess, "run", lambda argv, **kw: calls.append(argv))

    settings._automatic(base, state, True, workspace=workspace)
    agent_path = settings._agent(base)
    assert agent_path.stat().st_mode & 0o777 == 0o600
    plist = plistlib.loads(agent_path.read_bytes())
    assert plist["WorkingDirectory"] == str(server.application_path)
    assert plist["ProgramArguments"][:5] == [sys.executable, "-I", "-B", "-u", "-c"]
    assert "PYTHONPATH" not in plist["EnvironmentVariables"]
    assert calls == [["/bin/launchctl", "bootstrap", f"gui/{os.getuid()}", str(agent_path)]]

    settings._automatic(base, state, False, workspace=workspace)
    assert not agent_path.exists()
    assert calls[-1] == ["/bin/launchctl", "bootout", f"gui/{os.getuid()}", str(agent_path)]


def _symlink_agent(agent_path, tmp_path):
    target = tmp_path / "other.plist"
    target.write_bytes(agent_path.read_bytes())
    agent_path.unlink()
    agent_path.symlink_to(target)


def _fake_wrong_owner(agent_path, monkeypatch):
    agent_inode = agent_path.stat().st_ino
    real_fstat = os.fstat

    def patched_fstat(fd):
        info = real_fstat(fd)
        if info.st_ino == agent_inode:
            return SimpleNamespace(st_mode=info.st_mode, st_uid=os.getuid() + 1)
        return info

    monkeypatch.setattr(os, "fstat", patched_fstat)


def _mutate_plist_field(agent_path, key, updater):
    config = plistlib.loads(agent_path.read_bytes())
    config[key] = updater(config[key])
    agent_path.write_bytes(plistlib.dumps(config))


def _tamper_agent(agent_path, tamper_kind, monkeypatch, tmp_path):
    actions = {
        "symlink": lambda: _symlink_agent(agent_path, tmp_path),
        "group_readable": lambda: agent_path.chmod(0o640),
        "world_readable": lambda: agent_path.chmod(0o604),
        "wrong_owner": lambda: _fake_wrong_owner(agent_path, monkeypatch),
        "label": lambda: _mutate_plist_field(agent_path, "Label", lambda _: "local.vip.backup.x"),
        "program_arguments": lambda: _mutate_plist_field(
            agent_path, "ProgramArguments", lambda args: [*args, "--extra"]
        ),
        "environment_variables": lambda: _mutate_plist_field(
            agent_path, "EnvironmentVariables", lambda env: {**env, "PYTHONPATH": "/evil"}
        ),
    }
    actions[tamper_kind]()


@pytest.mark.parametrize(
    "tamper_kind",
    [
        "symlink",
        "group_readable",
        "world_readable",
        "wrong_owner",
        "label",
        "program_arguments",
        "environment_variables",
    ],
)
def test_automatic_rejects_tampered_or_unsafe_existing_plist(
    tmp_path, monkeypatch, capsys, tamper_kind
):
    workspace, base, state, _, _ = _stage_automatic_workspace(tmp_path, monkeypatch)
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: None)
    settings._automatic(base, state, True, workspace=workspace)
    agent_path = settings._agent(base)
    _tamper_agent(agent_path, tamper_kind, monkeypatch, tmp_path)

    monkeypatch.setattr(
        settings,
        "request",
        lambda ws, args: settings._automatic(base, state, False, workspace=workspace),
    )
    code, raw_stderr = _invoke_main(workspace, {"action": "automatic"}, monkeypatch, capsys)
    assert code == "INVALID_AGENT"
    assert str(tmp_path) not in raw_stderr


@pytest.mark.parametrize(
    "case",
    [
        (ValueError("WRONG_PUBLISHER"), "WRONG_PUBLISHER"),
        (ValueError("UNORDERED_EXPORT"), "UNORDERED_EXPORT"),
        (ValueError("DAMAGED_BACKUP_OBJECT"), "DAMAGED_BACKUP_OBJECT"),
        (PermissionError("/Users/alice/secret/publisher.key"), "PERMISSION_DENIED"),
        (OSError(errno.ENOSPC, "No space left on device", "/Users/alice/vault"), "DISK_FULL"),
        (RuntimeError("secret=/Users/alice/publisher.key key=deadbeef"), "STORAGE_UNAVAILABLE"),
    ],
)
def test_redaction_never_leaks_paths_keys_env_or_tracebacks(tmp_path, monkeypatch, capsys, case):
    exc, expected_code = case
    monkeypatch.setattr(settings, "request", lambda workspace, args: (_ for _ in ()).throw(exc))
    code, raw_stderr = _invoke_main(tmp_path, {"action": "status"}, monkeypatch, capsys)
    assert code == expected_code
    for forbidden in ("/Users/alice", "publisher.key", "deadbeef", "Traceback"):
        assert forbidden not in raw_stderr


def test_launch_agent_cannot_pollute_the_json_channels(tmp_path, monkeypatch):
    def validate_channels(argv, **kwargs):
        for stream in ("stdin", "stdout", "stderr"):
            assert kwargs.get(stream) == subprocess.DEVNULL
        assert kwargs["check"] is True
        assert kwargs["timeout"] == 20

    monkeypatch.setattr(subprocess, "run", validate_channels)
    settings._run_launchctl("bootstrap", "generated", tmp_path / "generated.plist")


def test_main_writes_only_json_payload_to_stdout_on_success(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(settings, "request", lambda workspace, args: {"ok": True})
    monkeypatch.setattr(sys, "stdin", io.StringIO('{"action":"status"}'))
    settings.main(tmp_path)
    captured = capsys.readouterr()
    assert json.loads(captured.out) == {"ok": True}
    assert captured.err == ""
