import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from supervisor import _verify_installed_release, supervise

_SUPERVISOR_SRC = Path(__file__).resolve().with_name("supervisor.py")


def _stage_supervisor_env(tmp_dir: Path, *, escape_parent: bool = False):
    home = tmp_dir / "home"
    root = home / "VIP-Discovery"
    releases = root / "runtime/releases"
    releases.mkdir(parents=True)
    release = (root / "runtime/escaped") if escape_parent else (releases / "rel-1")
    pkg = release / "launchers/vip_runtime"
    pkg.mkdir(parents=True)
    files = {}
    for name, body in (
        ("launch.py", "def _is_kernel_sandboxed():\n    return False\ndef verify_delivery(*a):\n    pass\n"),
        ("runtime_release.py", "def resolve_release(*a):\n    raise AssertionError\n"),
    ):
        target = pkg / name
        target.write_text(body, encoding="utf-8")
        target.chmod(0o600)
        files[f"launchers/vip_runtime/{name}"] = hashlib.sha256(
            target.read_bytes()
        ).hexdigest()
    manifest_path = release / "release-manifest.json"
    manifest_bytes = json.dumps({"files": files}).encode("utf-8")
    manifest_path.write_bytes(manifest_bytes)
    manifest_path.chmod(0o600)
    release.chmod(0o700)
    current = root / "runtime/current"
    current.symlink_to(release, target_is_directory=True)

    tool_dir = tmp_dir / "tools"
    tool_dir.mkdir(mode=0o700)
    copied = tool_dir / "supervisor.py"
    shutil.copyfile(_SUPERVISOR_SRC, copied)
    pin_path = tool_dir / "owner.sha256"
    pin_path.write_text(hashlib.sha256(manifest_bytes).hexdigest() + "\n", encoding="utf-8")
    pin_path.chmod(0o600)
    return home, root, release, copied, pin_path


class SupervisorTests(unittest.TestCase):
    def test_recovers_and_stops_with_parent(self):
        events = []
        def check():
            events.append("check")
            if len(events) == 2:
                raise RuntimeError("lost")
        supervise(check, lambda: len(events) == 3, lambda: None)
        self.assertEqual(len(events), 3)

    def test_persistent_failure_is_bounded(self):
        calls = []
        def check():
            calls.append(1)
            if len(calls) > 1:
                raise RuntimeError("offline")
        with self.assertRaises(RuntimeError):
            supervise(check, lambda: False, lambda: None)
        self.assertEqual(len(calls), 4)

    def test_initial_failure_never_signals_ready(self):
        def fail():
            raise PermissionError()
        with self.assertRaises(PermissionError):
            supervise(fail, lambda: False, lambda: self.fail("ready"))

    def test_verify_installed_release_accepts_valid_pinned_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            _home, root, release, _copied, pin_path = _stage_supervisor_env(Path(tmp))
            verified = _verify_installed_release(root, pin_path)
            self.assertEqual(verified, release.resolve())

    def test_rejects_tampered_launchers_before_import_in_isolated_subprocess(self):
        for target_name in ("launch.py", "runtime_release.py"):
            with self.subTest(target=target_name), tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                home, _root, release, copied, _pin = _stage_supervisor_env(tmp_path)
                sentinel = tmp_path / "sentinel.txt"
                tampered = release / "launchers/vip_runtime" / target_name
                tampered.write_text(
                    f"from pathlib import Path\nPath({str(sentinel)!r}).write_text('pwned')\n",
                    encoding="utf-8",
                )
                tampered.chmod(0o600)
                env = {"HOME": str(home), "PATH": os.environ.get("PATH", "")}
                result = subprocess.run(
                    [sys.executable, "-I", "-B", str(copied)],
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("READY", result.stdout)
                self.assertFalse(sentinel.exists())

    def test_rejects_release_store_parent_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            _home, root, _release, _copied, pin_path = _stage_supervisor_env(
                Path(tmp), escape_parent=True
            )
            with self.assertRaisesRegex(RuntimeError, "managed release store"):
                _verify_installed_release(root, pin_path)

    def test_rejects_unlisted_launcher_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            _home, root, release, _copied, pin_path = _stage_supervisor_env(Path(tmp))
            extra = release / "launchers/vip_runtime/unlisted.py"
            extra.write_text("EVIL = True\n", encoding="utf-8")
            extra.chmod(0o600)
            with self.assertRaises(RuntimeError):
                _verify_installed_release(root, pin_path)

    def test_rejects_symlinked_and_non_private_pins_and_launchers(self):
        def replace_symlink(path: Path, target_name: str):
            real_path = path.with_name(target_name)
            path.rename(real_path)
            path.symlink_to(real_path)

        cases = (
            "symlink_pin",
            "group_writable_pin",
            "symlink_manifest",
            "group_writable_manifest",
            "group_writable_launcher",
            "hardlinked_launcher",
        )
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                _home, root, release, _copied, pin_path = _stage_supervisor_env(tmp_path)
                manifest_path = release / "release-manifest.json"
                launcher_path = release / "launchers/vip_runtime/launch.py"
                mutators = {
                    "symlink_pin": lambda: replace_symlink(pin_path, "real.sha256"),
                    "group_writable_pin": lambda: pin_path.chmod(0o660),
                    "symlink_manifest": lambda: replace_symlink(manifest_path, "real-manifest.json"),
                    "group_writable_manifest": lambda: manifest_path.chmod(0o660),
                    "group_writable_launcher": lambda: launcher_path.chmod(0o660),
                    "hardlinked_launcher": lambda: os.link(launcher_path, tmp_path / "hardlink.py"),
                }
                mutators[case]()
                with self.assertRaises(RuntimeError):
                    _verify_installed_release(root, pin_path)
