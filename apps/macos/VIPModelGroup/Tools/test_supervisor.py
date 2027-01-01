import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_TOOLS_DIR = Path(__file__).resolve().parent
_SUPERVISOR_PATH = _TOOLS_DIR / "supervisor.py"
_SPEC = importlib.util.spec_from_file_location("vip_supervisor_under_test", _SUPERVISOR_PATH)
assert _SPEC is not None and _SPEC.loader is not None
supervisor = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(supervisor)
supervise = supervisor.supervise


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _stage_supervisor_env(
    root: Path,
    pin_dir: Path,
    *,
    runtime_source: str,
    launch_source: str,
    extra_launchers: dict[str, bytes] | None = None,
    release_name: str = "rel-001",
    current_target: Path | None = None,
) -> tuple[Path, Path]:
    releases = root / "runtime" / "releases"
    releases.mkdir(parents=True, exist_ok=True)
    release = releases / release_name
    release.mkdir(mode=0o700, parents=True, exist_ok=True)
    release.chmod(0o700)
    vip_runtime_dir = release / "launchers" / "vip_runtime"
    vip_runtime_dir.mkdir(parents=True, exist_ok=True)
    (release / "launchers").chmod(0o700)
    vip_runtime_dir.chmod(0o700)

    files_map: dict[str, bytes] = {
        "launchers/vip_runtime/__init__.py": b"",
        "launchers/vip_runtime/runtime_release.py": runtime_source.encode("utf-8"),
        "launchers/vip_runtime/launch.py": launch_source.encode("utf-8"),
    }
    if extra_launchers:
        files_map.update(extra_launchers)

    manifest_files: dict[str, str] = {}
    for rel, content in files_map.items():
        target = release / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        target.chmod(0o600)
        manifest_files[rel] = _sha256_bytes(content)

    manifest_bytes = json.dumps({"release_id": release_name, "files": manifest_files}).encode("utf-8")
    manifest_path = release / "release-manifest.json"
    manifest_path.write_bytes(manifest_bytes)
    manifest_path.chmod(0o600)

    current = root / "runtime" / "current"
    if current.exists() or current.is_symlink():
        current.unlink()
    target_dir = release if current_target is None else current_target
    current.symlink_to(target_dir, target_is_directory=True)

    pin_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    pin_dir.chmod(0o700)
    pin_path = pin_dir / "owner.sha256"
    pin_path.write_text(_sha256_bytes(manifest_bytes) + "\n", encoding="utf-8")
    pin_path.chmod(0o600)
    return release, pin_path


class SupervisorTests(unittest.TestCase):
    def setUp(self):
        self._saved_path = list(sys.path)
        self._saved_modules = {
            k: v for k, v in sys.modules.items() if k == "vip_runtime" or k.startswith("vip_runtime.")
        }

    def tearDown(self):
        sys.path[:] = self._saved_path
        for key in [k for k in sys.modules if k == "vip_runtime" or k.startswith("vip_runtime.")]:
            sys.modules.pop(key, None)
        sys.modules.update(self._saved_modules)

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

    def test_verified_importlib_loader_preserves_relative_import_file_and_sys_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            root = base / "VIP-Discovery"
            pin_dir = base / "pin"
            runtime_src = (
                "MARKER = 'verified-runtime'\n"
                "def resolve_release(ws, rel):\n"
                "    return (ws, rel)\n"
            )
            launch_src = (
                "from pathlib import Path\n"
                "from .runtime_release import MARKER, resolve_release\n"
                "def derived_release():\n"
                "    return Path(__file__).resolve(strict=True).parents[2]\n"
                "def _is_kernel_sandboxed():\n"
                "    return False\n"
                "def verify_delivery(ws, rel, owner):\n"
                "    return (MARKER, ws, rel, owner)\n"
            )
            release, _ = _stage_supervisor_env(
                root, pin_dir, runtime_source=runtime_src, launch_source=launch_src
            )
            path_before = list(sys.path)
            installed, runtime_mod, launch_mod = supervisor._load_verified_owner_release(root, pin_dir)
            self.assertEqual(sys.path, path_before)
            self.assertNotIn(str(release / "launchers"), sys.path)
            self.assertEqual(installed, release)
            self.assertEqual(runtime_mod.__name__, "vip_runtime.runtime_release")
            self.assertEqual(runtime_mod.__package__, "vip_runtime")
            self.assertEqual(Path(runtime_mod.__file__), release / "launchers/vip_runtime/runtime_release.py")
            self.assertEqual(launch_mod.__name__, "vip_runtime.launch")
            self.assertEqual(launch_mod.__package__, "vip_runtime")
            self.assertEqual(Path(launch_mod.__file__), release / "launchers/vip_runtime/launch.py")
            self.assertEqual(launch_mod.MARKER, "verified-runtime")
            self.assertEqual(launch_mod.derived_release(), release)

    def test_shadow_module_and_tampered_launcher_fail_closed_before_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            root = base / "VIP-Discovery"
            pin_dir = base / "pin"
            sentinel = base / "executed.marker"
            runtime_src = f"from pathlib import Path\nPath({str(sentinel)!r}).write_text('ran')\n"
            launch_src = "from .runtime_release import *\n"
            release, _ = _stage_supervisor_env(
                root, pin_dir, runtime_source=runtime_src, launch_source=launch_src
            )
            # Placing an unlisted shadow module launchers/json.py must fail closed before execution.
            shadow = release / "launchers" / "json.py"
            shadow.write_text("raise AssertionError('shadow imported')\n", encoding="utf-8")
            shadow.chmod(0o600)
            with self.assertRaises(RuntimeError):
                supervisor._load_verified_owner_release(root, pin_dir)
            self.assertFalse(sentinel.exists())
            shadow.unlink()

            # Tampering with launchers/vip_runtime/runtime_release.py fails closed before execution.
            target = release / "launchers/vip_runtime/runtime_release.py"
            target.write_text(runtime_src + "# tampered\n", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                supervisor._load_verified_owner_release(root, pin_dir)
            self.assertFalse(sentinel.exists())

    def test_rejects_current_outside_releases_and_non_private_pin_or_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            root = base / "VIP-Discovery"
            pin_dir = base / "pin"
            escaped = root / "runtime" / "escaped"
            escaped.mkdir(mode=0o700, parents=True)
            release, pin_path = _stage_supervisor_env(
                root,
                pin_dir,
                runtime_source="VALUE = 1\n",
                launch_source="from .runtime_release import VALUE\n",
                current_target=escaped,
            )
            # Copy manifest into escaped dir to confirm parent check fails even with matching hash.
            shutil.copy2(release / "release-manifest.json", escaped / "release-manifest.json")
            (escaped / "release-manifest.json").chmod(0o600)
            with self.assertRaisesRegex(RuntimeError, "outside managed store"):
                supervisor._load_verified_owner_release(root, pin_dir)

            # Restore valid current symlink, then test group-readable owner.sha256 and symlinked pin.
            current = root / "runtime" / "current"
            current.unlink()
            current.symlink_to(release, target_is_directory=True)

            pin_path.chmod(0o644)
            with self.assertRaises(RuntimeError):
                supervisor._load_verified_owner_release(root, pin_dir)
            pin_path.chmod(0o600)

            real_pin = base / "real_owner.sha256"
            real_pin.write_bytes(pin_path.read_bytes())
            real_pin.chmod(0o600)
            pin_path.unlink()
            pin_path.symlink_to(real_pin)
            with self.assertRaises(RuntimeError):
                supervisor._load_verified_owner_release(root, pin_dir)

    def test_rejects_symlink_group_writable_and_hardlinked_launchers(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            root = base / "VIP-Discovery"
            pin_dir = base / "pin"
            release, _ = _stage_supervisor_env(
                root,
                pin_dir,
                runtime_source="VALUE = 1\n",
                launch_source="from .runtime_release import VALUE\n",
            )
            runtime_file = release / "launchers/vip_runtime/runtime_release.py"

            # Group-writable launcher file must fail.
            runtime_file.chmod(0o664)
            with self.assertRaises(RuntimeError):
                supervisor._load_verified_owner_release(root, pin_dir)
            runtime_file.chmod(0o600)

            # Hard-linked launcher file (st_nlink > 1) must fail.
            hardlink = base / "runtime_hardlink.py"
            os.link(runtime_file, hardlink)
            try:
                with self.assertRaises(RuntimeError):
                    supervisor._load_verified_owner_release(root, pin_dir)
            finally:
                hardlink.unlink()

            # Symlink inside launchers/ must fail.
            symlink_path = release / "launchers" / "link.py"
            symlink_path.symlink_to(runtime_file)
            with self.assertRaises(RuntimeError):
                supervisor._load_verified_owner_release(root, pin_dir)

    def test_executes_verified_descriptor_bytes_not_post_hash_disk_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            root = base / "VIP-Discovery"
            pin_dir = base / "pin"
            release, _ = _stage_supervisor_env(
                root,
                pin_dir,
                runtime_source="TOKEN = 'verified-bytes'\n",
                launch_source="from .runtime_release import TOKEN\n",
            )
            manifest = json.loads((release / "release-manifest.json").read_text(encoding="utf-8"))
            verified = supervisor._verify_launchers_tree(release, manifest)
            # Mutate the file on disk after descriptor verification to simulate TOCTOU swap.
            (release / "launchers/vip_runtime/runtime_release.py").write_text(
                "TOKEN = 'mutated-on-disk'\n", encoding="utf-8"
            )
            runtime_mod, launch_mod = supervisor._load_verified_launcher_modules(release, verified)
            self.assertEqual(runtime_mod.TOKEN, "verified-bytes")
            self.assertEqual(launch_mod.TOKEN, "verified-bytes")

    def test_isolated_subprocess_execution_fails_closed_without_sys_path_bootstrap(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            fake_home = base / "home"
            root = fake_home / "VIP-Discovery"
            pin_dir = base / "installed"
            pin_dir.mkdir(mode=0o700, parents=True)
            copied_supervisor = pin_dir / "supervisor.py"
            shutil.copy2(_SUPERVISOR_PATH, copied_supervisor)
            _stage_supervisor_env(
                root,
                pin_dir,
                runtime_source="def resolve_release(ws, rel):\n    raise AssertionError('should not run')\n",
                launch_source="def _is_kernel_sandboxed():\n    return False\n",
            )
            proc = subprocess.run(
                [sys.executable, "-I", "-B", str(copied_supervisor)],
                check=False,
                env={"HOME": str(fake_home), "PATH": os.environ.get("PATH", "/usr/bin:/bin")},
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("Offline sandbox required", proc.stderr)

