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


def _canonical_json(payload: object) -> str:
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )


INVENTORY_SHA = hashlib.sha256(_canonical_json(INVENTORY).encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _deny(label: str):
    def _blocked(*args: object, **kwargs: object) -> object:
        raise AssertionError(f"Unexpected call: {label}({args!r}, {kwargs!r})")

    return _blocked


def _pop_added_env(before_env: dict[str, str]) -> None:
    for key in list(os.environ):
        if key not in before_env:
            os.environ.pop(key, None)


def _restore_changed_env(before_env: dict[str, str]) -> None:
    for key, val in before_env.items():
        if os.environ.get(key) != val:
            os.environ[key] = val


def _restore_saved_module(name: str, previous: ModuleType | None) -> None:
    if previous is None:
        sys.modules.pop(name, None)
    else:
        sys.modules[name] = previous


def _restore_modules(
    saved: dict[str, ModuleType | None], loaded: list[str]
) -> None:
    for name in loaded:
        sys.modules.pop(name, None)
    for name, previous in saved.items():
        _restore_saved_module(name, previous)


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


def _install_stub_modules(
    stubs: dict[str, ModuleType],
) -> dict[str, ModuleType | None]:
    saved = {name: sys.modules.get(name) for name in stubs}
    for name, mod in stubs.items():
        sys.modules[name] = mod
    return saved


@dataclass
class IsolationHarness:
    base: Path
    home: Path
    dummy_python: Path
    tools: dict[str, str]
    monkeypatch: pytest.MonkeyPatch
    stubs: dict[str, ModuleType]
    events: list[tuple[str, object]] = field(default_factory=list)
    loaded_names: list[str] = field(default_factory=list)

    def load_script(self, rel_path: str, mod_name: str) -> ModuleType:
        spec = importlib.util.spec_from_file_location(mod_name, REPO_ROOT / rel_path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        self.loaded_names.append(mod_name)
        spec.loader.exec_module(module)
        return module

    def load_storage_start(
        self, workspace: Path, release_dir: str, sha256: str
    ) -> ModuleType:
        storage = workspace / "storage"
        storage.mkdir(parents=True, exist_ok=True)
        start_py = storage / "start.py"
        shutil.copyfile(REPO_ROOT / "scripts/vip_storage_start.py", start_py)
        pin = {"directory": release_dir, "sha256": sha256}
        (storage / "release.json").write_text(json.dumps(pin), encoding="utf-8")
        spec = importlib.util.spec_from_file_location("vip_storage_start_iso", start_py)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        self.loaded_names.append("vip_storage_start_iso")
        spec.loader.exec_module(module)
        return module


@pytest.fixture
def harness(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    base = tmp_path.resolve()
    home = base / "home"
    home.mkdir()
    dummy_python = base / "dummy-python"
    dummy_python.write_bytes(b"inert-python-interpreter\n")
    dummy_python.chmod(0o600)
    tools = _make_inert_tools(base)

    saved_path, saved_argv = list(sys.path), list(sys.argv)
    saved_umask = os.umask(0o022)
    os.umask(saved_umask)
    before_env = dict(os.environ)

    stubs = _build_stub_modules()
    saved_modules = _install_stub_modules(stubs)
    _deny_host_boundaries(monkeypatch)
    monkeypatch.setattr(sys, "executable", str(dummy_python))
    os.environ["HOME"] = str(home)
    for key in OFFLINE_ENV_KEYS:
        os.environ.pop(key, None)

    iso = IsolationHarness(
        base=base,
        home=home,
        dummy_python=dummy_python,
        tools=tools,
        monkeypatch=monkeypatch,
        stubs=stubs,
    )
    try:
        yield iso
    finally:
        sys.path[:] = saved_path
        sys.argv[:] = saved_argv
        os.umask(saved_umask)
        _restore_modules(saved_modules, iso.loaded_names)
        _pop_added_env(before_env)
        _restore_changed_env(before_env)


def _patch_apple_host(harness: IsolationHarness) -> None:
    harness.monkeypatch.setattr(platform, "system", lambda: "Darwin")
    harness.monkeypatch.setattr(platform, "machine", lambda: "arm64")
    harness.monkeypatch.setattr(sys, "version_info", (3, 13, 2, "final", 0))


def _patch_git_spy(harness: IsolationHarness, head_sha: str, porcelain: str) -> None:
    responses = {
        ("git", "rev-parse", "HEAD"): head_sha + "\n",
        ("git", "status", "--porcelain", "--untracked-files=normal"): porcelain,
        ("git", "rev-parse", "HEAD^{tree}"): TREE + "\n",
    }

    def fake_check_output(cmd: list[str], **kwargs: object) -> str:
        harness.events.append(("git", (list(cmd), kwargs.get("cwd"))))
        key = tuple(cmd)
        assert key in responses, f"Unexpected git command: {cmd!r}"
        return responses[key]

    harness.monkeypatch.setattr(subprocess, "check_output", fake_check_output)


def _record_event(
    harness: IsolationHarness, name: str, payload: object, result: object = None
) -> object:
    harness.events.append((name, payload))
    return result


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
        harness.monkeypatch.setattr(
            shutil,
            "which",
            lambda name: _record_event(harness, "which", name, tools.get(name)),
        )


def _make_fake_build(harness: IsolationHarness):
    def fake_build(repo: Path, commit: str, tree: str, stage: Path) -> None:
        harness.events.append(("build_release", (repo, commit, tree, stage)))
        stage.mkdir(parents=True, exist_ok=True)
        (stage / "release-manifest.json").write_bytes(MANIFEST_BYTES)

    return fake_build


def _make_fake_activate(harness: IsolationHarness):
    def fake_activate(root: Path, stage: Path, *, python_executable: Path) -> Path:
        harness.events.append(("activate_release", (root, stage, python_executable)))
        release = root / "runtime/releases/rel-001"
        stage.rename(release)
        return release

    return fake_activate


def _make_install_runner(
    harness: IsolationHarness, probe_result: SimpleNamespace, allow_app_build: bool
):
    def fake_run(cmd: list[str], **kwargs: object) -> SimpleNamespace:
        harness.events.append(("subprocess.run", (list(cmd), kwargs)))
        if cmd[0] == "/bin/sh":
            assert allow_app_build, "build_app.sh must not run after probe failure"
            out_dir = Path(cmd[cmd.index("--out") + 1])
            (out_dir / "VIPDesktop.app").mkdir()
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        return probe_result

    return fake_run


def _patch_install_spies(
    harness: IsolationHarness,
    probe_result: SimpleNamespace,
    *,
    allow_app_build: bool = True,
) -> None:
    _patch_git_spy(harness, COMMIT, "")
    build_mod = harness.stubs["vip_runtime.build_release"]
    rt_rel = harness.stubs["vip_runtime.runtime_release"]
    launch_mod = harness.stubs["vip_runtime.launch"]
    harness.monkeypatch.setattr(build_mod, "build_release", _make_fake_build(harness))
    harness.monkeypatch.setattr(
        rt_rel, "activate_release", _make_fake_activate(harness)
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
        subprocess, "run", _make_install_runner(harness, probe_result, allow_app_build)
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
    assert stat.S_IMODE((workspace / "vip-mcp.sh").stat().st_mode) == 0o700
    assert stat.S_IMODE((workspace / "personal").stat().st_mode) == 0o700
    assert (workspace / "VIP Discovery.app").is_dir()


# --- scripts/vip_setup_mac.py: preflight() ---


def test_preflight_happy_path_and_ordered_spies(harness: IsolationHarness) -> None:
    setup = harness.load_script("scripts/vip_setup_mac.py", "vip_setup_mac_iso")
    _patch_preflight_spies(harness, tools=harness.tools)
    model_dir = harness.base / "model"
    model_dir.mkdir()
    harness.monkeypatch.setattr(
        subprocess,
        "run",
        lambda cmd, **kw: _record_event(
            harness, "subprocess.run", (list(cmd), kw), SimpleNamespace(returncode=0)
        ),
    )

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
    assert all(name != "subprocess.run" for name, _ in harness.events)


# --- scripts/vip_setup_mac.py: main() & install() ---


def test_setup_main_defaults_without_install_flag(
    harness: IsolationHarness, capsys: pytest.CaptureFixture[str]
) -> None:
    setup = harness.load_script("scripts/vip_setup_mac.py", "vip_setup_mac_iso")
    model_dir = harness.base / "model"
    model_dir.mkdir()
    _patch_preflight_spies(harness, tools=harness.tools)
    harness.monkeypatch.setattr(
        subprocess,
        "run",
        lambda cmd, **kw: _record_event(
            harness, "probe", list(cmd), SimpleNamespace(returncode=0)
        ),
    )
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
        harness, SimpleNamespace(returncode=0, stdout='{"readers": []}', stderr="")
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
        harness, SimpleNamespace(returncode=0, stdout='{"readers": []}', stderr="")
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
    assert sentinel.read_bytes() == b"untouched-sentinel"
    assert not (real_dir / "config").exists()


@pytest.mark.parametrize(
    "probe_spec",
    [
        (1, "", "probe boom", "Storage probe failed: probe boom"),
        (0, '{"readers": ["unexpected"]}', "bad", "Storage probe failed: bad"),
    ],
)
def test_install_rejects_nonzero_and_unexpected_reader_probe(
    harness: IsolationHarness, probe_spec: tuple[int, str, str, str]
) -> None:
    setup = harness.load_script("scripts/vip_setup_mac.py", "vip_setup_mac_iso")
    workspace = harness.base / "workspace"
    returncode, stdout, stderr, expected_msg = probe_spec
    probe_fail = SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)
    _patch_install_spies(harness, probe_fail, allow_app_build=False)
    args = SimpleNamespace(
        workspace=workspace, commit=COMMIT, model=harness.base / "model",
        visual=False, collections=False,
    )

    with pytest.raises(SystemExit, match=expected_msg):
        setup.install(args, harness.tools, MODEL_REV)

    assert [name for name, _ in harness.events].count("subprocess.run") == 1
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
        assert key not in os.environ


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
        observed["env"] = {key: os.environ.get(key) for key in OFFLINE_ENV_KEYS}
        observed["sys_path_head"] = list(sys.path[:2])

    harness.monkeypatch.setattr(
        harness.stubs["vip_runtime.runtime_release"], "resolve_release", fake_resolve
    )
    harness.monkeypatch.setattr(
        harness.stubs["vip_fvs.portable_settings"], "main", fake_storage_main
    )

    mod.main()

    assert observed["launcher_on_path"] is True
    assert observed["env"] == {
        "VIP_WORKSPACE": str(workspace),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
    }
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
    key.write_bytes(b"k" * 32)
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
