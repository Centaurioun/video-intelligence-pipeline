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


@pytest.mark.parametrize(
    ("mode", "expected_code"),
    [
        ("mismatch_hash", "STORAGE_RELEASE_MISMATCH"),
        ("escaped_release", "STORAGE_RELEASE_MISMATCH"),
        ("wrong_interpreter", "STORAGE_INTERPRETER_MISMATCH"),
    ],
)
def test_backup_start_refuses_before_importing_vip_fvs(tmp_path, mode, expected_code):
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir(parents=True)
    script = storage_dir / "backup_start.py"
    repo_script = Path(__file__).resolve().parents[3] / "scripts/vip_backup_start.py"
    script.write_text(repo_script.read_text(encoding="utf-8"), encoding="utf-8")
    script.chmod(0o600)

    releases_dir = tmp_path / "runtime/releases"
    releases_dir.mkdir(parents=True)
    manifest_bytes = b'{"release":"rel-1"}\n'
    digest = hashlib.sha256(manifest_bytes).hexdigest()
    sentinel = tmp_path / "vip_fvs_imported"

    if mode == "escaped_release":
        rel_dir = tmp_path / "runtime/escaped"
        pin_dir = "../escaped"
    else:
        rel_dir = releases_dir / "rel-1"
        pin_dir = "rel-1"

    launchers = rel_dir / "launchers/vip_runtime"
    launchers.mkdir(parents=True)
    (rel_dir / "release-manifest.json").write_bytes(manifest_bytes)
    poison_pkg = rel_dir / "application/src/vip_fvs"
    poison_pkg.mkdir(parents=True)
    (poison_pkg / "__init__.py").write_text(
        f"from pathlib import Path\nPath({str(sentinel)!r}).write_text('imported')\n",
        encoding="utf-8",
    )

    python_path = "/nonexistent/other/python" if mode == "wrong_interpreter" else sys.executable
    (launchers / "runtime_release.py").write_text(
        "from pathlib import Path\n"
        "from types import SimpleNamespace\n"
        "def resolve_release(workspace, release):\n"
        f"    return SimpleNamespace(python_executable=Path({python_path!r}), "
        "application_path=release / 'application')\n",
        encoding="utf-8",
    )
    if mode == "mismatch_hash":
        digest = "0" * 64
    (storage_dir / "release.json").write_text(
        json.dumps({"directory": pin_dir, "sha256": digest}), encoding="utf-8"
    )

    result = subprocess.run(
        [sys.executable, "-I", "-B", "-u", str(script), "--vault", str(tmp_path), "watch"],
        check=False,
        text=True,
        capture_output=True,
        timeout=15,
    )
    assert result.returncode == 1
    assert result.stdout == ""
    assert json.loads(result.stderr) == {"error_code": expected_code}
    assert not sentinel.exists()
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


def _stage_backup_launcher(workspace: Path) -> Path:
    launcher = workspace / "storage/backup_start.py"
    launcher.parent.mkdir(parents=True, exist_ok=True)
    launcher.write_text("# verified launcher\n", encoding="utf-8")
    launcher.chmod(0o600)
    return launcher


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
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    _stage_backup_launcher(tmp_path)
    base = tmp_path / "backups/lib_demo"
    base.mkdir(parents=True)
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: (_ for _ in ()).throw(launchctl_exc))
    monkeypatch.setattr(
        settings,
        "request",
        lambda workspace, args: settings._automatic(base, tmp_path / "personal", True),
    )

    code, raw_stderr = _invoke_main(tmp_path, {"action": "automatic"}, monkeypatch, capsys)
    assert code == "LAUNCH_AGENT_FAILED"
    assert str(fake_home) not in raw_stderr
    assert not settings._agent(base).exists()


def test_automatic_missing_launcher_fails_closed_without_pythonpath(
    tmp_path, monkeypatch, capsys
):
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    base = tmp_path / "backups/lib_demo"
    base.mkdir(parents=True)
    monkeypatch.setattr(
        settings,
        "request",
        lambda workspace, args: settings._automatic(base, tmp_path / "personal", True),
    )
    code, raw_stderr = _invoke_main(tmp_path, {"action": "automatic"}, monkeypatch, capsys)
    assert code == "BACKUP_LAUNCHER_UNAVAILABLE"
    assert str(tmp_path) not in raw_stderr
    assert not settings._agent(base).exists()


def test_automatic_installs_hardened_plist_and_boots_out_cleanly(tmp_path, monkeypatch):
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    launcher = _stage_backup_launcher(tmp_path)
    base = tmp_path / "backups/lib_demo"
    base.mkdir(parents=True)
    state = tmp_path / "personal"
    calls: list[list[str]] = []

    def fake_run(argv, **kwargs):
        calls.append(argv)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    saved_umask = os.umask(0o022)
    try:
        settings._automatic(base, state, True)
    finally:
        os.umask(saved_umask)

    agent_path = settings._agent(base)
    assert agent_path.stat().st_mode & 0o777 == 0o600
    plist = plistlib.loads(agent_path.read_bytes())
    assert plist["Label"] == f"local.vip.backup.{base.name}"
    assert plist["WorkingDirectory"] == str(tmp_path)
    assert plist["ProgramArguments"] == [
        sys.executable,
        "-I",
        "-B",
        "-u",
        str(launcher),
        "--vault",
        str(base),
        "watch",
        "--state",
        str(state),
        "--key",
        str(base.parent / "publisher.key"),
    ]
    assert plist["EnvironmentVariables"] == {}
    assert "PYTHONPATH" not in plist["EnvironmentVariables"]
    assert calls == [["/bin/launchctl", "bootstrap", f"gui/{os.getuid()}", str(agent_path)]]

    settings._automatic(base, state, False)
    assert not agent_path.exists()
    assert calls[-1] == ["/bin/launchctl", "bootout", f"gui/{os.getuid()}", str(agent_path)]


@pytest.mark.parametrize(
    "tamper",
    [
        "symlink",
        "world_readable",
        "wrong_owner",
        "wrong_label",
        "modified_args",
        "pythonpath",
        "extra_env",
    ],
)
def test_automatic_rejects_invalid_existing_plists(tmp_path, monkeypatch, tamper):
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    _stage_backup_launcher(tmp_path)
    base = tmp_path / "backups/lib_demo"
    base.mkdir(parents=True)
    state = tmp_path / "personal"
    agent_path = settings._agent(base)
    agent_path.parent.mkdir(parents=True, exist_ok=True)
    config = settings._expected_agent_config(tmp_path, base, state, agent_path.stem)

    if tamper == "symlink":
        target = tmp_path / "target.plist"
        target.write_bytes(plistlib.dumps(config))
        target.chmod(0o600)
        agent_path.symlink_to(target)
    else:
        if tamper == "wrong_label":
            config["Label"] = "local.vip.backup.other"
        elif tamper == "modified_args":
            config["ProgramArguments"] = [*config["ProgramArguments"], "--extra"]
        elif tamper == "pythonpath":
            config["EnvironmentVariables"] = {"PYTHONPATH": "/tmp/evil"}
        elif tamper == "extra_env":
            config["EnvironmentVariables"] = {"UNEXPECTED": "1"}
        agent_path.write_bytes(plistlib.dumps(config))
        agent_path.chmod(0o644 if tamper == "world_readable" else 0o600)
        if tamper == "wrong_owner":
            real_fstat = os.fstat

            def fake_fstat(fd):
                st = real_fstat(fd)
                return SimpleNamespace(st_mode=st.st_mode, st_uid=os.getuid() + 1)

            monkeypatch.setattr(os, "fstat", fake_fstat)

    with pytest.raises(ValueError, match="INVALID_AGENT"):
        settings._automatic(base, state, False)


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
