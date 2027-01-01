from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import platform
import plistlib
import shutil
import socket
import stat
import subprocess
import sys
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
COMMIT = "a" * 40
TREE = "b" * 40
MANIFEST_BYTES = json.dumps({"release": "rel-001"}).encode("utf-8")
MANIFEST_SHA = hashlib.sha256(MANIFEST_BYTES).hexdigest()
INVENTORY = {"model": "eg2", "files": ["weights.bin"]}
MODEL_REV = "rev-test-1"
OFFLINE_ENV_KEYS = ("VIP_WORKSPACE", "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")
SCRIPT_ALIASES = ("vip_setup_mac_iso", "vip_storage_start_iso", "vip_backup_agent_iso")


def _canonical_json(payload: object) -> str:
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )


INVENTORY_SHA = hashlib.sha256(_canonical_json(INVENTORY).encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _deny(label: str):
    def _blocked(*_args: object, **_kwargs: object) -> object:
        raise AssertionError(f"Unexpected call: {label}")

    return _blocked


@contextmanager
def _isolated_environment(home: Path) -> Iterator[None]:
    # A script can add keys that were absent on entry. Track those explicitly.
    saved = {key: os.environ.get(key) for key in ("HOME", *OFFLINE_ENV_KEYS)}
    try:
        os.environ["HOME"] = str(home)
        for key in OFFLINE_ENV_KEYS:
            os.environ.pop(key, None)
        yield
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _make_stub(name: str, attrs: dict[str, object]) -> ModuleType:
    mod = ModuleType(name)
    for key, val in attrs.items():
        setattr(mod, key, val)
    return mod


def _build_stub_modules() -> dict[str, ModuleType]:
    pinned = {"model_inventory_sha256": INVENTORY_SHA, "model_revision": MODEL_REV}
    build_rel = _make_stub(
        "vip_runtime.build_release", {"build_release": _deny("build_release")}
    )
    rt_rel = _make_stub(
        "vip_runtime.runtime_release",
        {
            k: _deny(f"runtime_release.{k}")
            for k in (
                "_locked_dependencies",
                "_validate_python",
                "activate_release",
                "resolve_current",
                "resolve_release",
            )
        },
    )
    launch = _make_stub("vip_runtime.launch", {"verify_delivery": _deny("verify")})
    loader = _make_stub(
        "vip_fvs.eg2_model_loader",
        {"verify_eg2_artifact_inventory": _deny("verify_eg2_artifact_inventory")},
    )
    identity = _make_stub("vip_fvs.eg2_candidate_identity", {"_PINNED_MODEL": pinned})
    settings = _make_stub("vip_fvs.portable_settings", {"main": _deny("settings.main")})
    mspace = _make_stub(
        "persistent_local_index.model_space", {"canonical_json": _canonical_json}
    )
    return {
        "vip_runtime": _make_stub(
            "vip_runtime",
            {"build_release": build_rel, "runtime_release": rt_rel, "launch": launch},
        ),
        "vip_runtime.build_release": build_rel,
        "vip_runtime.runtime_release": rt_rel,
        "vip_runtime.launch": launch,
        "vip_fvs": _make_stub(
            "vip_fvs",
            {
                "eg2_model_loader": loader,
                "eg2_candidate_identity": identity,
                "portable_settings": settings,
            },
        ),
        "vip_fvs.eg2_model_loader": loader,
        "vip_fvs.eg2_candidate_identity": identity,
        "vip_fvs.portable_settings": settings,
        "persistent_local_index": _make_stub(
            "persistent_local_index", {"model_space": mspace}
        ),
        "persistent_local_index.model_space": mspace,
    }


def _make_inert_tools(base: Path) -> dict[str, str]:
    tools_dir = base / "tools"
    tools_dir.mkdir(parents=True, exist_ok=True)
    tools: dict[str, str] = {}
    for name in ("ffmpeg", "ffprobe", "xcrun", "codesign"):
        tool = tools_dir / name
        tool.write_bytes(f"inert-{name}-fixture\n".encode("utf-8"))
        tool.chmod(0o600)
        tools[name] = str(tool.resolve(strict=True))
    return tools


def _deny_host_boundaries(monkeypatch: pytest.MonkeyPatch) -> None:
    for attr in ("run", "Popen", "check_output", "check_call", "call"):
        monkeypatch.setattr(subprocess, attr, _deny(f"subprocess.{attr}"))
    for attr in ("system", "popen"):
        monkeypatch.setattr(os, attr, _deny(f"os.{attr}"))
    monkeypatch.setattr(socket, "socket", _deny("socket.socket"))
    monkeypatch.setattr(socket, "create_connection", _deny("socket.create_connection"))
    monkeypatch.setattr(urllib.request, "urlopen", _deny("urllib.request.urlopen"))
    monkeypatch.setattr(shutil, "which", _deny("shutil.which"))
    monkeypatch.setattr(platform, "system", _deny("platform.system"))
    monkeypatch.setattr(platform, "machine", _deny("platform.machine"))


def _private_umask(mode: int) -> int:
    # Both scripts request 077 and discard the return value. Never touch the
    # real process mask, even briefly to read it.
    if mode != 0o077:
        raise AssertionError("Unexpected umask request")
    return 0o077


@dataclass
class IsolationHarness:
    base: Path
    home: Path
    dummy_python: Path
    tools: dict[str, str]
    monkeypatch: pytest.MonkeyPatch
    stubs: dict[str, ModuleType]
    events: list[tuple[str, object]] = field(default_factory=list)
    launcher_modes: list[tuple[Path, int]] = field(default_factory=list)

    def _load(self, path: Path, mod_name: str) -> ModuleType:
        if mod_name not in SCRIPT_ALIASES:
            raise AssertionError("Unexpected script alias")
        spec = importlib.util.spec_from_file_location(mod_name, path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        self.monkeypatch.setitem(sys.modules, mod_name, module)
        spec.loader.exec_module(module)
        return module

    def load_script(self, rel_path: str, mod_name: str) -> ModuleType:
        return self._load(REPO_ROOT / rel_path, mod_name)

    def load_storage_start(
        self, workspace: Path, release_dir: str, sha256: str
    ) -> ModuleType:
        storage = workspace / "storage"
        storage.mkdir(parents=True, exist_ok=True)
        start_py = storage / "start.py"
        shutil.copyfile(REPO_ROOT / "scripts/vip_storage_start.py", start_py)
        pin = {"directory": release_dir, "sha256": sha256}
        (storage / "release.json").write_text(json.dumps(pin), encoding="utf-8")
        return self._load(start_py, "vip_storage_start_iso")


@contextmanager
def _isolated_harness(tmp_path: Path) -> Iterator[IsolationHarness]:
    base = tmp_path.resolve()
    home = base / "home"
    home.mkdir()
    dummy_python = base / "dummy-python"
    dummy_python.write_bytes(b"inert-python-interpreter\n")
    dummy_python.chmod(0o600)
    tools = _make_inert_tools(base)

    stubs = _build_stub_modules()
    with _isolated_environment(home), pytest.MonkeyPatch.context() as patch:
        # Keep the original lists untouched, even if a script rebinds either.
        patch.setattr(sys, "path", sys.path.copy())
        patch.setattr(sys, "argv", ["synthetic-provisioning"])
        patch.setattr(sys, "executable", str(dummy_python))
        patch.setattr(sys, "dont_write_bytecode", True)
        patch.setattr(os, "umask", _private_umask)
        # Each undo is registered before its assignment, including absent
        # entries and preexisting None values. Reserve aliases before setup.
        for name, stub in stubs.items():
            patch.setitem(sys.modules, name, stub)
        for alias in SCRIPT_ALIASES:
            patch.setitem(sys.modules, alias, None)
        _deny_host_boundaries(patch)
        iso = IsolationHarness(base, home, dummy_python, tools, patch, stubs)

        def record_launcher_mode(path: Path, mode: int) -> None:
            if path.parent.parent != base or path.name != "vip-mcp.sh":
                raise AssertionError("Unexpected chmod request")
            # Record the requested mode without making a script executable.
            iso.launcher_modes.append((path, mode))

        patch.setattr(Path, "chmod", record_launcher_mode)
        yield iso


@pytest.fixture
def harness(tmp_path: Path) -> Iterator[IsolationHarness]:
    with _isolated_harness(tmp_path) as isolated:
        yield isolated


def _patch_apple_host(harness: IsolationHarness) -> None:
    harness.monkeypatch.setattr(platform, "system", lambda: "Darwin")
    harness.monkeypatch.setattr(platform, "machine", lambda: "arm64")
    harness.monkeypatch.setattr(sys, "version_info", (3, 13, 2, "final", 0))


def _seed_module_bindings(
    monkeypatch: pytest.MonkeyPatch, missing: object
) -> dict[str, object]:
    aliases = ("vip_setup_mac_iso", "vip_storage_start_iso", "vip_backup_agent_iso")
    saved = {}
    for group in (_build_stub_modules(), aliases):
        for index, name in enumerate(group):
            original = (ModuleType(name), None, missing)[index % 3]
            saved[name] = original
            if original is missing:
                monkeypatch.setitem(sys.modules, name, None)
                monkeypatch.delitem(sys.modules, name)
            else:
                monkeypatch.setitem(sys.modules, name, original)
    return saved


@pytest.mark.parametrize("exit_at", ["normal", "body_error", "setup_error"])
def test_harness_restores_only_owned_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, exit_at: str
) -> None:
    # No scripts are loaded here. Seed absent, empty, and populated bindings.
    before = {
        "HOME": str(tmp_path / "prior-home"),
        "VIP_WORKSPACE": str(tmp_path / "prior-workspace"),
        "HF_HUB_OFFLINE": "",
    }
    for key, value in before.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "seed")
    monkeypatch.delenv("TRANSFORMERS_OFFLINE")
    monkeypatch.setenv("VIP_TEST_UNRELATED", "before")
    monkeypatch.setitem(sys.modules, "vip_test_unrelated", None)
    monkeypatch.delenv("VIP_TEST_ADDED", raising=False)
    monkeypatch.delitem(sys.modules, "vip_test_added", raising=False)
    unrelated = ModuleType("vip_test_unrelated")
    missing = object()
    saved = _seed_module_bindings(monkeypatch, missing)

    monkeypatch.setattr(sys, "path", sys.path.copy())
    monkeypatch.setattr(sys, "argv", ["synthetic-argv"])
    path_ref, argv_ref = sys.path, sys.argv
    path_before, argv_before = path_ref[:], argv_ref[:]
    executable, run, which = sys.executable, subprocess.run, shutil.which
    mask_calls = []
    monkeypatch.setattr(os, "umask", lambda mode: mask_calls.append(mode) or 0o777)
    mask_function = os.umask

    def perturb_state() -> None:
        assert os.getenv("HOME") == str(tmp_path.resolve() / "home")
        assert all(os.getenv(key) is None for key in OFFLINE_ENV_KEYS)
        assert sys.executable != executable
        assert subprocess.run is not run and shutil.which is not which
        for name, original in saved.items():
            if name not in SCRIPT_ALIASES:
                assert sys.modules[name] is not original
            sys.modules[name] = ModuleType(name)
        os.environ.update(
            VIP_WORKSPACE=str(tmp_path / "changed"),
            HF_HUB_OFFLINE="1",
            TRANSFORMERS_OFFLINE="1",
            VIP_TEST_UNRELATED="after",
        )
        sys.modules["vip_test_unrelated"] = unrelated
        monkeypatch.setenv("VIP_TEST_ADDED", "new")
        monkeypatch.setitem(sys.modules, "vip_test_added", unrelated)
        sys.path.append(str(tmp_path / "added"))
        sys.argv.append("added")
        sys.path, sys.argv = [], []
        os.umask(0o077)

    if exit_at == "setup_error":
        install_guards = _deny_host_boundaries

        def fail_during_setup(patch: pytest.MonkeyPatch) -> None:
            install_guards(patch)
            perturb_state()
            raise RuntimeError("synthetic setup failure")

        monkeypatch.setattr(
            sys.modules[__name__], "_deny_host_boundaries", fail_during_setup
        )

    expected = (
        nullcontext() if exit_at == "normal"
        else pytest.raises(RuntimeError, match="synthetic .* failure")
    )
    with expected:
        with _isolated_harness(tmp_path):
            assert exit_at != "setup_error"
            perturb_state()
            if exit_at == "body_error":
                raise RuntimeError("synthetic body failure")

    assert sys.path is path_ref and sys.path == path_before
    assert sys.argv is argv_ref and sys.argv == argv_before
    assert sys.executable is executable
    assert os.umask is mask_function and mask_calls == []
    assert subprocess.run is run and shutil.which is which
    assert all(sys.modules.get(name, missing) is old for name, old in saved.items())
    assert all(os.getenv(key) == value for key, value in before.items())
    assert os.getenv("TRANSFORMERS_OFFLINE") is None
    assert os.getenv("VIP_TEST_UNRELATED") == "after"
    assert sys.modules["vip_test_unrelated"] is unrelated
    assert os.getenv("VIP_TEST_ADDED") == "new"
    assert sys.modules["vip_test_added"] is unrelated


def test_deny_does_not_disclose_arguments() -> None:
    with pytest.raises(AssertionError) as failure:
        _deny("synthetic")("positional-sentinel", env={"key": "keyword-sentinel"})
    assert str(failure.value) == "Unexpected call: synthetic"


def test_harness_spies_reject_unexpected_environment_without_recording(
    harness: IsolationHarness,
) -> None:
    _patch_git_spy(harness, COMMIT, "")
    workspace = harness.base / "workspace"
    runner = _make_install_runner(harness, workspace, SimpleNamespace(returncode=0), False)
    for spy, command, options in (
        (
            subprocess.check_output, ["git", "rev-parse", "HEAD"],
            dict(cwd=REPO_ROOT, text=True, timeout=30),
        ),
        (
            runner, [harness.tools["ffmpeg"], "-version"],
            dict(check=True, timeout=30, stdout=subprocess.DEVNULL),
        ),
        (
            runner, [str(harness.dummy_python), "-I", "-B", str(workspace / "storage/start.py")],
            dict(input='{"action":"status"}', capture_output=True, text=True, timeout=60),
        ),
    ):
        with pytest.raises(AssertionError) as failure:
            spy(command, env={"synthetic": "private-sentinel"}, **options)
        assert "private-sentinel" not in str(failure.value)
        assert harness.events == []


def _patch_git_spy(harness: IsolationHarness, head_sha: str, porcelain: str) -> None:
    responses = {
        ("git", "rev-parse", "HEAD"): head_sha + "\n",
        ("git", "status", "--porcelain", "--untracked-files=normal"): porcelain,
        ("git", "rev-parse", "HEAD^{tree}"): TREE + "\n",
    }

    def fake_check_output(cmd: list[str], **kwargs: object) -> str:
        key = tuple(cmd)
        if key not in responses or kwargs != dict(cwd=REPO_ROOT, text=True, timeout=30):
            raise AssertionError("Unexpected git invocation")
        harness.events.append(("git", (list(key), REPO_ROOT)))
        return responses[key]

    harness.monkeypatch.setattr(subprocess, "check_output", fake_check_output)


def _record_event(
    harness: IsolationHarness, name: str, payload: object, result: object = None
) -> object:
    harness.events.append((name, payload))
    return result


def _record_tool_probe(
    harness: IsolationHarness, cmd: list[str], kwargs: dict[str, object]
) -> SimpleNamespace:
    allowed = (
        [harness.tools["ffmpeg"], "-version"],
        [harness.tools["ffprobe"], "-version"],
        [harness.tools["xcrun"], "swift", "--version"],
    )
    options = dict(check=True, timeout=30, stdout=subprocess.DEVNULL)
    if cmd not in allowed or kwargs != options:
        raise AssertionError("Unexpected tool probe")
    harness.events.append(("subprocess.run", (list(cmd), options)))
    return SimpleNamespace(returncode=0)


def _patch_preflight_spies(
    harness: IsolationHarness,
    *,
    inventory: dict[str, object] | None = None,
    tools: dict[str, str] | None = None,
) -> None:
    _patch_apple_host(harness)
    _patch_git_spy(harness, COMMIT, "")
    rt_rel = harness.stubs["vip_runtime.runtime_release"]
    loader = harness.stubs["vip_fvs.eg2_model_loader"]
    inv = INVENTORY if inventory is None else inventory
    harness.monkeypatch.setattr(
        rt_rel,
        "_locked_dependencies",
        lambda repo: _record_event(harness, "locked_deps", repo, ["dep-lock"]),
    )
    harness.monkeypatch.setattr(
        rt_rel,
        "_validate_python",
        lambda exe, _env, deps: _record_event(harness, "validate_python", (exe, deps)),
    )
    harness.monkeypatch.setattr(
        loader,
        "verify_eg2_artifact_inventory",
        lambda model: _record_event(harness, "verify_inventory", model, inv),
    )
    if tools is not None:
        def lookup(name: str) -> object:
            if name not in harness.tools:
                raise AssertionError("Unexpected tool lookup")
            return _record_event(harness, "which", name, tools.get(name))

        harness.monkeypatch.setattr(shutil, "which", lookup)
        harness.monkeypatch.setattr(
            subprocess, "run", lambda cmd, **kw: _record_tool_probe(harness, cmd, kw)
        )


def _make_fake_build(harness: IsolationHarness, workspace: Path):
    def fake_build(repo: Path, commit: str, tree: str, stage: Path) -> None:
        if stage != workspace / "runtime/releases/.stage":
            raise AssertionError("Unexpected staging directory")
        harness.events.append(("build_release", (repo, commit, tree, stage)))
        stage.mkdir(parents=True, exist_ok=True)
        (stage / "release-manifest.json").write_bytes(MANIFEST_BYTES)

    return fake_build


def _make_fake_activate(harness: IsolationHarness, workspace: Path):
    def fake_activate(root: Path, stage: Path, *, python_executable: Path) -> Path:
        if root != workspace or stage != workspace / "runtime/releases/.stage":
            raise AssertionError("Unexpected activation directory")
        harness.events.append(("activate_release", (root, stage, python_executable)))
        release = root / "runtime/releases/rel-001"
        stage.rename(release)
        return release

    return fake_activate


def _make_install_runner(
    harness: IsolationHarness,
    workspace: Path,
    probe_result: SimpleNamespace,
    allow_app_build: bool,
):
    def fake_run(cmd: list[str], **kwargs: object) -> SimpleNamespace:
        if cmd and cmd[0] in harness.tools.values():
            return _record_tool_probe(harness, cmd, kwargs)
        probe = [str(harness.dummy_python), "-I", "-B", str(workspace / "storage/start.py")]
        if cmd == probe:
            options = dict(input='{"action":"status"}', capture_output=True, text=True, timeout=60)
            if kwargs != options:
                raise AssertionError("Unexpected storage probe options")
            harness.events.append(("subprocess.run", (probe, options)))
            return probe_result
        if not allow_app_build or len(cmd) != 10 or cmd[0] != "/bin/sh":
            raise AssertionError("Unexpected install command")
        out_dir = Path(cmd[7])
        if out_dir.parent != workspace or out_dir.name in ("", "..") or out_dir.is_symlink():
            raise AssertionError("Unexpected build output directory")
        build = [
            "/bin/sh", str(REPO_ROOT / "apps/macos/VIPDesktop/build_app.sh"),
            "--workspace", str(workspace), "--scratch-path", str(out_dir / "swift"),
            "--out", str(out_dir), "--no-bundle-helpers", "--no-entitlements",
        ]
        if cmd != build or kwargs != dict(check=True, timeout=900):
            raise AssertionError("Unexpected build arguments")
        harness.events.append(("subprocess.run", (build, None)))
        (out_dir / "VIPDesktop.app").mkdir()
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    return fake_run


def _patch_install_spies(
    harness: IsolationHarness,
    workspace: Path,
    probe_result: SimpleNamespace,
    *,
    allow_app_build: bool = True,
) -> None:
    _patch_git_spy(harness, COMMIT, "")
    build_mod = harness.stubs["vip_runtime.build_release"]
    rt_rel = harness.stubs["vip_runtime.runtime_release"]
    launch_mod = harness.stubs["vip_runtime.launch"]
    harness.monkeypatch.setattr(
        build_mod, "build_release", _make_fake_build(harness, workspace)
    )
    harness.monkeypatch.setattr(
        rt_rel, "activate_release", _make_fake_activate(harness, workspace)
    )
    harness.monkeypatch.setattr(
        rt_rel,
        "resolve_current",
        lambda root: _record_event(
            harness, "resolve_current", root, root / "runtime/current"
        ),
    )
    harness.monkeypatch.setattr(
        launch_mod,
        "verify_delivery",
        lambda root, rel, cur: _record_event(
            harness, "verify_delivery", (root, rel, cur)
        ),
    )
    harness.monkeypatch.setattr(
        subprocess, "run", _make_install_runner(harness, workspace, probe_result, allow_app_build)
    )


def _assert_install_pins_and_modes(
    harness: IsolationHarness, workspace: Path, visual: bool, collections: bool
) -> None:
    runtime_cfg = json.loads((workspace / "config/runtime.json").read_text())
    assert runtime_cfg["python_executable"] == str(harness.dummy_python)
    assert runtime_cfg["authority"] == "PERSONAL_LOCAL"
    assert runtime_cfg["allowed_root"] is None
    assert runtime_cfg["allow_mcp_frame_disclosure"] is visual
    assert runtime_cfg["delivery_pins"] == {
        "python": _sha256_file(harness.dummy_python),
        "ffmpeg": _sha256_file(Path(harness.tools["ffmpeg"])),
        "ffprobe": _sha256_file(Path(harness.tools["ffprobe"])),
        "manifest": MANIFEST_SHA,
    }
    assert json.loads((workspace / "config/management.json").read_text()) == {
        "collection_read": collections,
        "session_capabilities": {"allow_collection_read": collections},
    }
    assert (workspace / "config/python-executable").read_text() == (
        f"{harness.dummy_python}\n"
    )
    assert json.loads((workspace / "storage/release.json").read_text()) == {
        "directory": "rel-001",
        "sha256": MANIFEST_SHA,
    }
    assert (workspace / "storage/start.py").read_bytes() == (
        REPO_ROOT / "scripts/vip_storage_start.py"
    ).read_bytes()
    assert stat.S_IMODE(workspace.stat().st_mode) == 0o700
    launcher = workspace / "vip-mcp.sh"
    assert harness.launcher_modes == [(launcher, 0o700)]
    assert stat.S_IMODE(launcher.stat().st_mode) & 0o111 == 0
    assert stat.S_IMODE((workspace / "personal").stat().st_mode) == 0o700
    assert (workspace / "VIP Discovery.app").is_dir()


# --- scripts/vip_setup_mac.py: preflight() ---


def test_preflight_happy_path_and_ordered_spies(harness: IsolationHarness) -> None:
    setup = harness.load_script("scripts/vip_setup_mac.py", "vip_setup_mac_iso")
    _patch_preflight_spies(harness, tools=harness.tools)
    model_dir = harness.base / "model"
    model_dir.mkdir()

    got_tools, revision = setup.preflight(model_dir, COMMIT)

    assert got_tools == harness.tools
    assert revision == MODEL_REV
    assert [name for name, _ in harness.events] == [
        "git", "git", "locked_deps", "validate_python", "verify_inventory",
        "which", "which", "which", "which",
        "subprocess.run", "subprocess.run", "subprocess.run",
    ]
    probe_cmds = [p[0] for n, p in harness.events if n == "subprocess.run"]
    assert probe_cmds == [
        [harness.tools["ffmpeg"], "-version"],
        [harness.tools["ffprobe"], "-version"],
        [harness.tools["xcrun"], "swift", "--version"],
    ]


@pytest.mark.parametrize(
    ("target_name", "attr", "value"),
    [
        ("platform", "system", lambda: "Linux"),
        ("platform", "machine", lambda: "x86_64"),
        ("sys", "version_info", (3, 12, 0, "final", 0)),
    ],
)
def test_preflight_early_refusal_wrong_platform(
    harness: IsolationHarness, target_name: str, attr: str, value: object
) -> None:
    setup = harness.load_script("scripts/vip_setup_mac.py", "vip_setup_mac_iso")
    _patch_apple_host(harness)
    harness.monkeypatch.setattr(sys if target_name == "sys" else platform, attr, value)

    with pytest.raises(SystemExit, match="arm64 Python 3.13"):
        setup.preflight(harness.base / "model", COMMIT)
    assert harness.events == []


@pytest.mark.parametrize(
    ("head_sha", "porcelain", "expected_git_calls"),
    [("c" * 40, "", 1), (COMMIT, " M scripts/vip_setup_mac.py\n", 2)],
)
def test_preflight_early_refusal_commit_and_dirty_tree(
    harness: IsolationHarness, head_sha: str, porcelain: str, expected_git_calls: int
) -> None:
    setup = harness.load_script("scripts/vip_setup_mac.py", "vip_setup_mac_iso")
    _patch_apple_host(harness)
    _patch_git_spy(harness, head_sha, porcelain)

    with pytest.raises(SystemExit, match="clean checkout"):
        setup.preflight(harness.base / "model", COMMIT)
    assert len(harness.events) == expected_git_calls
    assert all(name == "git" for name, _ in harness.events)


def test_preflight_early_refusal_unverified_inventory(
    harness: IsolationHarness,
) -> None:
    setup = harness.load_script("scripts/vip_setup_mac.py", "vip_setup_mac_iso")
    _patch_preflight_spies(harness, inventory={"tampered": "0" * 64})

    with pytest.raises(SystemExit, match="UNVERIFIED_EG2_INVENTORY"):
        setup.preflight(harness.base / "model", COMMIT)
    assert [n for n, _ in harness.events] == [
        "git", "git", "locked_deps", "validate_python", "verify_inventory"
    ]


@pytest.mark.parametrize("missing_tool", ["ffmpeg", "ffprobe", "xcrun", "codesign"])
def test_preflight_early_refusal_missing_tool(
    harness: IsolationHarness, missing_tool: str
) -> None:
    setup = harness.load_script("scripts/vip_setup_mac.py", "vip_setup_mac_iso")
    partial = {k: v for k, v in harness.tools.items() if k != missing_tool}
    _patch_preflight_spies(harness, tools=partial)

    with pytest.raises(SystemExit, match=f"Missing {missing_tool}"):
        setup.preflight(harness.base / "model", COMMIT)
    lookup_order = ["ffmpeg", "ffprobe", "xcrun", "codesign"]
    expected = lookup_order[:lookup_order.index(missing_tool) + 1]
    assert [name for name, _ in harness.events[:5]] == [
        "git", "git", "locked_deps", "validate_python", "verify_inventory",
    ]
    assert harness.events[5:] == [("which", name) for name in expected]


# --- scripts/vip_setup_mac.py: main() & install() ---


def test_setup_main_defaults_without_install_flag(
    harness: IsolationHarness, capsys: pytest.CaptureFixture[str]
) -> None:
    setup = harness.load_script("scripts/vip_setup_mac.py", "vip_setup_mac_iso")
    model_dir = harness.base / "model"
    model_dir.mkdir()
    _patch_preflight_spies(harness, tools=harness.tools)
    sys.argv[:] = ["vip_setup_mac.py", "--commit", COMMIT, "--model", str(model_dir)]

    setup.main()

    assert capsys.readouterr().out.strip() == f"Preflight verified {MODEL_REV}"
    assert not (harness.home / "VIP-Discovery").exists()


def test_setup_main_install_defaults_opt_ins_off(
    harness: IsolationHarness, capsys: pytest.CaptureFixture[str]
) -> None:
    setup = harness.load_script("scripts/vip_setup_mac.py", "vip_setup_mac_iso")
    model_dir = harness.base / "model"
    model_dir.mkdir()
    workspace = harness.base / "cli-workspace"
    _patch_preflight_spies(harness, tools=harness.tools)
    _patch_install_spies(
        harness, workspace, SimpleNamespace(returncode=0, stdout='{"readers": []}', stderr="")
    )
    sys.argv[:] = [
        "vip_setup_mac.py", "--commit", COMMIT, "--model", str(model_dir),
        "--workspace", str(workspace), "--install",
    ]

    setup.main()

    lines = capsys.readouterr().out.strip().splitlines()
    assert lines[0] == f"Preflight verified {MODEL_REV}"
    assert json.loads(lines[1])["workspace"] == str(workspace)
    _assert_install_pins_and_modes(harness, workspace, False, False)


@pytest.mark.parametrize(
    ("visual", "collections"),
    [(False, False), (True, False), (False, True), (True, True)],
)
def test_install_independent_opt_ins_pins_modes_and_order(
    harness: IsolationHarness,
    capsys: pytest.CaptureFixture[str],
    visual: bool,
    collections: bool,
) -> None:
    setup = harness.load_script("scripts/vip_setup_mac.py", "vip_setup_mac_iso")
    workspace, model_dir = harness.base / "workspace", harness.base / "model"
    model_dir.mkdir()
    _patch_install_spies(
        harness, workspace, SimpleNamespace(returncode=0, stdout='{"readers": []}', stderr="")
    )
    args = SimpleNamespace(
        workspace=workspace, commit=COMMIT, model=model_dir,
        visual=visual, collections=collections,
    )

    setup.install(args, harness.tools, MODEL_REV)

    _assert_install_pins_and_modes(harness, workspace, visual, collections)
    assert json.loads(capsys.readouterr().out) == {
        "workspace": str(workspace),
        "release": "rel-001",
        "mcp": str(workspace / "vip-mcp.sh"),
        "desktop": str(workspace / "VIP Discovery.app"),
    }
    assert [name for name, _ in harness.events] == [
        "git", "build_release", "activate_release", "resolve_current",
        "verify_delivery", "subprocess.run", "subprocess.run",
    ]
    probe_cmd, probe_kw = harness.events[5][1]
    assert probe_cmd == [
        str(harness.dummy_python), "-I", "-B", str(workspace / "storage/start.py")
    ]
    assert probe_kw["input"] == '{"action":"status"}'


@pytest.mark.parametrize(
    "case", ["existing", "symlink_target", "symlink_parent", "symlink_grandparent"]
)
def test_install_early_refusal_existing_and_symlink_ancestors(
    harness: IsolationHarness, case: str
) -> None:
    setup = harness.load_script("scripts/vip_setup_mac.py", "vip_setup_mac_iso")
    real_dir = harness.base / "real"
    real_dir.mkdir()
    sentinel = real_dir / "sentinel.txt"
    sentinel.write_bytes(b"untouched-sentinel")
    link = harness.base / "link"
    link.symlink_to(real_dir, target_is_directory=True)

    def destination_state(path: Path) -> tuple[int, ...]:
        info = path.lstat()
        return (
            info.st_dev, info.st_ino, info.st_mode, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns,
        )

    before = {path: destination_state(path) for path in (link, real_dir, sentinel)}
    candidates = {
        "existing": real_dir,
        "symlink_target": link,
        "symlink_parent": link / "child",
        "symlink_grandparent": link / "nested/child",
    }
    args = SimpleNamespace(
        workspace=candidates[case], commit=COMMIT, model=harness.base / "model",
        visual=False, collections=False,
    )

    with pytest.raises(SystemExit, match="without symlinks"):
        setup.install(args, harness.tools, MODEL_REV)

    assert harness.events == []
    assert link.is_symlink() and link.readlink() == real_dir
    assert real_dir.is_dir() and not real_dir.is_symlink()
    assert list(real_dir.iterdir()) == [sentinel]
    assert sentinel.is_file() and not sentinel.is_symlink()
    assert sentinel.read_bytes() == b"untouched-sentinel"
    assert {path: destination_state(path) for path in before} == before


@pytest.mark.parametrize(
    ("returncode", "stdout"),
    [
        (1, '{"readers": []}'),
        (0, '{"readers": ["unexpected"]}'),
    ],
)
def test_install_rejects_nonzero_and_unexpected_reader_probe(
    harness: IsolationHarness, returncode: int, stdout: str
) -> None:
    setup = harness.load_script("scripts/vip_setup_mac.py", "vip_setup_mac_iso")
    workspace = harness.base / "workspace"
    probe_fail = SimpleNamespace(returncode=returncode, stdout=stdout, stderr="")
    _patch_install_spies(harness, workspace, probe_fail, allow_app_build=False)
    args = SimpleNamespace(
        workspace=workspace, commit=COMMIT, model=harness.base / "model",
        visual=False, collections=False,
    )

    with pytest.raises(SystemExit, match="^Storage probe failed: $"):
        setup.install(args, harness.tools, MODEL_REV)

    assert [name for name, _ in harness.events] == [
        "git", "build_release", "activate_release", "resolve_current",
        "verify_delivery", "subprocess.run",
    ]
    assert harness.events[-1][1][0] == [
        str(harness.dummy_python), "-I", "-B", str(workspace / "storage/start.py")
    ]
    assert not (workspace / "VIP Discovery.app").exists()


# --- scripts/vip_storage_start.py: main() ---


def test_storage_start_rejects_valid_digest_path_traversal(
    harness: IsolationHarness,
) -> None:
    workspace = harness.base / "ws-traversal"
    (workspace / "runtime/releases").mkdir(parents=True)
    escaped = workspace / "runtime/escaped"
    escaped.mkdir()
    escaped_manifest = b'{"release": "escaped"}'
    (escaped / "release-manifest.json").write_bytes(escaped_manifest)
    valid_sha = hashlib.sha256(escaped_manifest).hexdigest()
    mod = harness.load_storage_start(workspace, "../escaped", valid_sha)

    with pytest.raises(RuntimeError, match="STORAGE_RELEASE_MISMATCH"):
        mod.main()
    assert harness.events == []


def test_storage_start_rejects_bad_manifest_digest(harness: IsolationHarness) -> None:
    workspace = harness.base / "ws-digest"
    rel = workspace / "runtime/releases/rel-1"
    rel.mkdir(parents=True)
    (rel / "release-manifest.json").write_bytes(MANIFEST_BYTES)
    mod = harness.load_storage_start(workspace, "rel-1", "0" * 64)

    with pytest.raises(RuntimeError, match="STORAGE_RELEASE_MISMATCH"):
        mod.main()
    assert harness.events == []


def test_storage_start_rejects_interpreter_mismatch(harness: IsolationHarness) -> None:
    workspace = harness.base / "ws-interp"
    rel = workspace / "runtime/releases/rel-1"
    (rel / "launchers").mkdir(parents=True)
    (rel / "release-manifest.json").write_bytes(MANIFEST_BYTES)
    mod = harness.load_storage_start(workspace, "rel-1", MANIFEST_SHA)
    server = SimpleNamespace(
        python_executable=harness.base / "other-python",
        application_path=rel / "application",
    )
    rt_rel = harness.stubs["vip_runtime.runtime_release"]
    harness.monkeypatch.setattr(
        rt_rel,
        "resolve_release",
        lambda ws, r: _record_event(harness, "resolve_release", (ws, r), server),
    )

    with pytest.raises(RuntimeError, match="STORAGE_INTERPRETER_MISMATCH"):
        mod.main()

    assert harness.events == [("resolve_release", (workspace, rel))]
    for key in OFFLINE_ENV_KEYS:
        assert os.getenv(key) is None


def test_storage_start_forces_offline_env_and_dispatches_settings(
    harness: IsolationHarness,
) -> None:
    workspace = harness.base / "ws-ok"
    rel = workspace / "runtime/releases/rel-1"
    (rel / "launchers").mkdir(parents=True)
    (rel / "release-manifest.json").write_bytes(MANIFEST_BYTES)
    mod = harness.load_storage_start(workspace, "rel-1", MANIFEST_SHA)
    app_path = rel / "application"
    server = SimpleNamespace(
        python_executable=harness.dummy_python, application_path=app_path
    )
    observed: dict[str, object] = {}

    def fake_resolve(ws: Path, release_path: Path) -> SimpleNamespace:
        harness.events.append(("resolve_release", (ws, release_path)))
        observed["launcher_on_path"] = sys.path[0] == str(rel / "launchers")
        return server

    def fake_storage_main(ws: Path) -> None:
        harness.events.append(("portable_settings.main", ws))
        observed["workspace_forced"] = os.environ.get("VIP_WORKSPACE") == str(workspace)
        observed["hub_offline"] = os.environ.get("HF_HUB_OFFLINE") == "1"
        observed["transformers_offline"] = os.environ.get("TRANSFORMERS_OFFLINE") == "1"
        observed["sys_path_head"] = list(sys.path[:2])

    harness.monkeypatch.setattr(
        harness.stubs["vip_runtime.runtime_release"], "resolve_release", fake_resolve
    )
    harness.monkeypatch.setattr(
        harness.stubs["vip_fvs.portable_settings"], "main", fake_storage_main
    )

    other_workspace = harness.base / "other-workspace"
    other_workspace.mkdir()
    os.environ.update(
        VIP_WORKSPACE=str(other_workspace), HF_HUB_OFFLINE="0", TRANSFORMERS_OFFLINE="0"
    )
    mod.main()

    assert observed["launcher_on_path"] is True
    assert observed["workspace_forced"] is True
    assert observed["hub_offline"] is True
    assert observed["transformers_offline"] is True
    assert observed["sys_path_head"] == [
        str(app_path / "src"), str(app_path / "experiments")
    ]
    assert harness.events == [
        ("resolve_release", (workspace, rel)),
        ("portable_settings.main", workspace),
    ]


# --- scripts/vip_backup_agent.py: main() ---


def _make_backup_inputs(base: Path) -> dict[str, Path]:
    vault = base / "vault_dir"
    vault.mkdir()
    (vault / "vault").write_bytes(b"inert-vault-marker")
    state = base / "state"
    state.mkdir()
    key = base / "publisher.key"
    key.write_bytes(b"inert-non-key-marker")
    return {
        "vault": vault,
        "state": state,
        "key": key,
        "output": base / "local.vip.backup.home.plist",
    }


def _backup_argv(paths: dict[str, Path]) -> list[str]:
    return [
        "vip_backup_agent.py",
        "--vault", str(paths["vault"]), "--state", str(paths["state"]),
        "--key", str(paths["key"]), "--output", str(paths["output"]),
    ]


def test_backup_agent_creates_inert_launch_agent_plist(
    harness: IsolationHarness,
) -> None:
    agent = harness.load_script("scripts/vip_backup_agent.py", "vip_backup_agent_iso")
    paths = _make_backup_inputs(harness.base)
    sys.argv[:] = _backup_argv(paths)

    agent.main()

    plist = plistlib.loads(paths["output"].read_bytes())
    assert plist["Label"] == "local.vip.backup.home"
    assert plist["RunAtLoad"] is True
    assert plist["KeepAlive"] is True
    assert plist["ThrottleInterval"] == 60
    assert plist["ProcessType"] == "Background"
    assert plist["Umask"] == 0o077
    assert plist["WorkingDirectory"] == str(REPO_ROOT)
    assert plist["ProgramArguments"] == [
        str(harness.dummy_python), "-B", "-s", "-u", "-m", "vip_fvs.portable_backup",
        "--vault", str(paths["vault"].absolute()), "watch",
        "--state", str(paths["state"].absolute()),
        "--key", str(paths["key"].absolute()),
    ]
    assert plist["EnvironmentVariables"]["PYTHONPATH"] == ":".join(
        str(REPO_ROOT / folder) for folder in ("src", "experiments", "scripts")
    )
    assert harness.events == []


@pytest.mark.parametrize(
    "bad_name", ["wrong.prefix.home.plist", "local.vip.backup.home.xml"]
)
def test_backup_agent_rejects_invalid_plist_name(
    harness: IsolationHarness, capsys: pytest.CaptureFixture[str], bad_name: str
) -> None:
    agent = harness.load_script("scripts/vip_backup_agent.py", "vip_backup_agent_iso")
    paths = _make_backup_inputs(harness.base)
    paths["output"] = harness.base / bad_name
    sys.argv[:] = _backup_argv(paths)

    with pytest.raises(SystemExit) as exc:
        agent.main()

    assert exc.value.code == 2
    assert "local.vip.backup.<library>.plist" in capsys.readouterr().err
    assert not paths["output"].exists()
    assert harness.events == []


@pytest.mark.parametrize("missing", ["vault", "state", "key"])
def test_backup_agent_rejects_missing_inputs(
    harness: IsolationHarness, capsys: pytest.CaptureFixture[str], missing: str
) -> None:
    agent = harness.load_script("scripts/vip_backup_agent.py", "vip_backup_agent_iso")
    paths = _make_backup_inputs(harness.base)
    removers = {
        "vault": lambda: (paths["vault"] / "vault").unlink(),
        "state": paths["state"].rmdir,
        "key": paths["key"].unlink,
    }
    removers[missing]()
    sys.argv[:] = _backup_argv(paths)

    with pytest.raises(SystemExit) as exc:
        agent.main()

    assert exc.value.code == 2
    assert "Missing vault, state or signing key" in capsys.readouterr().err
    assert not paths["output"].exists()
    assert harness.events == []


def test_backup_agent_refuses_collision_without_modifying_sentinel(
    harness: IsolationHarness,
) -> None:
    agent = harness.load_script("scripts/vip_backup_agent.py", "vip_backup_agent_iso")
    paths = _make_backup_inputs(harness.base)
    paths["output"].write_bytes(b"existing-plist-sentinel")
    sys.argv[:] = _backup_argv(paths)

    with pytest.raises(FileExistsError):
        agent.main()

    assert paths["output"].read_bytes() == b"existing-plist-sentinel"
    assert harness.events == []
