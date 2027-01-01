"""Unit tests for structured, redacted stderr errors in portable storage entrypoints."""
import errno
import hashlib
import io
import json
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
    storage_dir.mkdir(mode=0o700, parents=True)
    storage_dir.chmod(0o700)
    script = storage_dir / "start.py"
    repo_script = Path(__file__).resolve().parents[3] / "scripts/vip_storage_start.py"
    script.write_text(repo_script.read_text())

    release_dir = tmp_path / "runtime/releases/rel-1"
    launchers = release_dir / "launchers/vip_runtime"
    launchers.mkdir(parents=True)
    release_dir.chmod(0o700)
    (release_dir / "launchers").chmod(0o700)
    launchers.chmod(0o700)

    python_path = "/nonexistent/other/python" if wrong_interpreter else sys.executable
    runtime_release_bytes = (
        "from pathlib import Path\n"
        "from types import SimpleNamespace\n"
        "def resolve_release(workspace, release):\n"
        f"    return SimpleNamespace(python_executable=Path({python_path!r}), application_path=workspace)\n"
    ).encode()
    runtime_release_path = launchers / "runtime_release.py"
    runtime_release_path.write_bytes(runtime_release_bytes)
    runtime_release_path.chmod(0o600)

    manifest_bytes = (
        json.dumps(
            {
                "release": "rel-1",
                "files": {
                    "launchers/vip_runtime/runtime_release.py": hashlib.sha256(
                        runtime_release_bytes
                    ).hexdigest()
                },
            }
        )
        + "\n"
    ).encode("utf-8")
    manifest_path = release_dir / "release-manifest.json"
    manifest_path.write_bytes(manifest_bytes)
    manifest_path.chmod(0o600)
    digest = hashlib.sha256(manifest_bytes).hexdigest()
    if mismatch_hash:
        digest = "0" * 64
    pin_path = storage_dir / "release.json"
    pin_path.write_text(json.dumps({"directory": "rel-1", "sha256": digest}))
    pin_path.chmod(0o600)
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
