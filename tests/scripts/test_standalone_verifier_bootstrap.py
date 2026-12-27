"""Clean-environment and provenance regression tests for standalone verifier bootstrap.

Verifies that standalone CLI verifiers under ``scripts/``:
- execute without ``PYTHONPATH`` set from both repository root and external CWDs;
- promote required repository paths to the front of ``sys.path`` even when they
  already appear lower in ``sys.path`` behind competing directories;
- preserve ``scripts/`` before ``src/`` for Remaining Work Atlas sibling imports
  and ``src/`` at index 0 for Gate-0 D-2 imports;
- defeat controlled shadow modules for ``gate0``, ``remaining_work_contracts``,
  and ``remaining_work_authority`` and import repository-local implementations;
- are idempotent across repeated bootstrap execution without duplicating paths,
  drifting precedence, or reordering unrelated ``sys.path`` entries; and
- explicitly refuse already-loaded conflicting modules in ``sys.modules``
  without globally purging ``sys.modules``.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import types
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = (REPO_ROOT / "scripts").resolve()
SRC_DIR = (REPO_ROOT / "src").resolve()
SUBPROCESS_TIMEOUT_S = 30

STANDALONE_VERIFIERS = (
    pytest.param(
        SCRIPTS_DIR / "verify_gate0_d2_inputs.py",
        ("usage: verify_gate0_d2_inputs.py", "--package", "D-2"),
        id="verify_gate0_d2_inputs",
    ),
    pytest.param(
        SCRIPTS_DIR / "verify-remaining-work-atlas.py",
        (
            "usage: verify-remaining-work-atlas.py",
            "Verify Remaining Work Atlas",
            "--atlas",
        ),
        id="verify-remaining-work-atlas",
    ),
)

VERIFIER_PRECEDENCE = (
    pytest.param(
        SCRIPTS_DIR / "verify_gate0_d2_inputs.py",
        (str(SRC_DIR),),
        id="verify_gate0_d2_inputs",
    ),
    pytest.param(
        SCRIPTS_DIR / "verify-remaining-work-atlas.py",
        (str(SCRIPTS_DIR), str(SRC_DIR)),
        id="verify-remaining-work-atlas",
    ),
)


def _clean_env(*, pythonpath: str | None = None) -> dict[str, str]:
    env = dict(os.environ)
    if pythonpath is None:
        env.pop("PYTHONPATH", None)
    else:
        env["PYTHONPATH"] = pythonpath
    return env


def _load_verifier_module(script_path: Path, module_name: str) -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(module_name, script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_shadow_fixtures(shadow_dir: Path) -> None:
    # src/gate0 is a PEP 420 namespace package (no __init__.py); mirror that layout
    # so sys.path precedence determines which gate0 submodules win.
    gate0_dir = shadow_dir / "gate0"
    gate0_dir.mkdir(parents=True, exist_ok=True)
    (gate0_dir / "d2_intake.py").write_text(
        'raise RuntimeError("shadow gate0.d2_intake must never be imported")\n',
        encoding="utf-8",
    )
    (gate0_dir / "canonical_json.py").write_text(
        'raise RuntimeError("shadow gate0.canonical_json must never be imported")\n',
        encoding="utf-8",
    )
    (shadow_dir / "remaining_work_contracts.py").write_text(
        'raise RuntimeError("shadow remaining_work_contracts must never be imported")\n',
        encoding="utf-8",
    )
    (shadow_dir / "remaining_work_authority.py").write_text(
        'raise RuntimeError("shadow remaining_work_authority must never be imported")\n',
        encoding="utf-8",
    )


@pytest.mark.parametrize(("script_path", "expected_snippets"), STANDALONE_VERIFIERS)
def test_standalone_verifier_help_without_pythonpath_from_repo_root(
    script_path: Path,
    expected_snippets: tuple[str, ...],
) -> None:
    proc = subprocess.run(
        [sys.executable, str(script_path), "--help"],
        cwd=REPO_ROOT,
        env=_clean_env(),
        capture_output=True,
        text=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_S,
    )

    assert proc.returncode == 0, (
        f"Expected exit 0 for {script_path.name} --help without PYTHONPATH; "
        f"got {proc.returncode}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    )
    assert "ModuleNotFoundError" not in proc.stderr
    for snippet in expected_snippets:
        assert snippet in proc.stdout


@pytest.mark.parametrize(("script_path", "expected_snippets"), STANDALONE_VERIFIERS)
def test_standalone_verifier_help_without_pythonpath_from_outside_repo(
    script_path: Path,
    expected_snippets: tuple[str, ...],
    tmp_path: Path,
) -> None:
    proc = subprocess.run(
        [sys.executable, str(script_path), "--help"],
        cwd=tmp_path,
        env=_clean_env(),
        capture_output=True,
        text=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_S,
    )

    assert proc.returncode == 0, (
        f"Expected exit 0 for {script_path.name} --help from {tmp_path}; "
        f"got {proc.returncode}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    )
    assert "ModuleNotFoundError" not in proc.stderr
    for snippet in expected_snippets:
        assert snippet in proc.stdout


@pytest.mark.parametrize(("script_path", "expected_prefix"), VERIFIER_PRECEDENCE)
def test_standalone_verifier_promotes_lower_repo_paths_and_is_idempotent(
    script_path: Path,
    expected_prefix: tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    unrelated_front = str(tmp_path / "unrelated_front")
    unrelated_mid = str(tmp_path / "unrelated_mid")
    unrelated_tail = str(tmp_path / "unrelated_tail")

    # Place expected repo paths LOWER in sys.path (and in reversed order for atlas)
    # sandwiched between unrelated entries.
    baseline_unrelated = [
        unrelated_front,
        unrelated_mid,
        *[p for p in sys.path if p not in expected_prefix],
        unrelated_tail,
    ]
    initial_path = [
        unrelated_front,
        unrelated_mid,
        *reversed(expected_prefix),
        *[p for p in sys.path if p not in expected_prefix],
        unrelated_tail,
    ]
    monkeypatch.setattr(sys, "path", list(initial_path))

    for attempt in range(2):
        module_name = f"_test_bootstrap_promote_{script_path.stem.replace('-', '_')}_{attempt}"
        _load_verifier_module(script_path, module_name)

        assert sys.path[: len(expected_prefix)] == list(expected_prefix), (
            f"Attempt {attempt}: expected sys.path prefix {list(expected_prefix)!r}, "
            f"got {sys.path[: len(expected_prefix)]!r}"
        )
        for entry in expected_prefix:
            assert sys.path.count(entry) == 1, (
                f"Attempt {attempt}: expected {entry!r} exactly once in sys.path, "
                f"found {sys.path.count(entry)}"
            )
        assert sys.path[len(expected_prefix) :] == baseline_unrelated, (
            f"Attempt {attempt}: unrelated sys.path entries or relative ordering drifted"
        )


def test_verify_gate0_d2_inputs_defeats_shadow_gate0_and_verifies_provenance(
    tmp_path: Path,
) -> None:
    shadow_dir = tmp_path / "shadow"
    _write_shadow_fixtures(shadow_dir)

    # Put shadow_dir ahead of SRC_DIR in PYTHONPATH so SRC_DIR is already present lower in sys.path.
    pythonpath = os.pathsep.join([str(shadow_dir), str(SRC_DIR)])
    script_path = SCRIPTS_DIR / "verify_gate0_d2_inputs.py"

    help_proc = subprocess.run(
        [sys.executable, str(script_path), "--help"],
        cwd=tmp_path,
        env=_clean_env(pythonpath=pythonpath),
        capture_output=True,
        text=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_S,
    )
    assert help_proc.returncode == 0, (
        f"Expected exit 0 with shadowed PYTHONPATH; got {help_proc.returncode}\n"
        f"stdout:\n{help_proc.stdout}\nstderr:\n{help_proc.stderr}"
    )

    probe_code = (
        "import importlib.util, json, sys\n"
        "from pathlib import Path\n"
        f"script = Path({str(script_path)!r})\n"
        "spec = importlib.util.spec_from_file_location('_probe_d2', script)\n"
        "mod = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(mod)\n"
        "print(json.dumps({\n"
        "  'sys_path_0': sys.path[0],\n"
        "  'gate0_paths': [str(Path(p).resolve()) for p in sys.modules['gate0'].__path__],\n"
        "  'd2_intake': str(Path(sys.modules['gate0.d2_intake'].__file__).resolve()),\n"
        "}))\n"
    )
    probe_proc = subprocess.run(
        [sys.executable, "-c", probe_code],
        cwd=tmp_path,
        env=_clean_env(pythonpath=pythonpath),
        capture_output=True,
        text=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_S,
    )
    assert probe_proc.returncode == 0, (
        f"Probe failed under shadowed PYTHONPATH:\nstdout:\n{probe_proc.stdout}\nstderr:\n{probe_proc.stderr}"
    )
    payload = json.loads(probe_proc.stdout)
    assert payload["sys_path_0"] == str(SRC_DIR)
    assert payload["gate0_paths"]
    assert Path(payload["gate0_paths"][0]).is_relative_to(SRC_DIR)
    assert Path(payload["d2_intake"]).is_relative_to(SRC_DIR)


def test_verify_remaining_work_atlas_defeats_shadow_modules_and_verifies_provenance(
    tmp_path: Path,
) -> None:
    shadow_dir = tmp_path / "shadow"
    _write_shadow_fixtures(shadow_dir)

    # Put shadow_dir ahead of both SCRIPTS_DIR and SRC_DIR in PYTHONPATH.
    pythonpath = os.pathsep.join([str(shadow_dir), str(SRC_DIR), str(SCRIPTS_DIR)])
    script_path = SCRIPTS_DIR / "verify-remaining-work-atlas.py"

    help_proc = subprocess.run(
        [sys.executable, str(script_path), "--help"],
        cwd=tmp_path,
        env=_clean_env(pythonpath=pythonpath),
        capture_output=True,
        text=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_S,
    )
    assert help_proc.returncode == 0, (
        f"Expected exit 0 with shadowed PYTHONPATH; got {help_proc.returncode}\n"
        f"stdout:\n{help_proc.stdout}\nstderr:\n{help_proc.stderr}"
    )

    probe_code = (
        "import importlib.util, json, sys\n"
        "from pathlib import Path\n"
        f"script = Path({str(script_path)!r})\n"
        "spec = importlib.util.spec_from_file_location('_probe_atlas', script)\n"
        "mod = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(mod)\n"
        "print(json.dumps({\n"
        "  'sys_path_prefix': sys.path[:2],\n"
        "  'contracts': str(Path(sys.modules['remaining_work_contracts'].__file__).resolve()),\n"
        "  'authority': str(Path(sys.modules['remaining_work_authority'].__file__).resolve()),\n"
        "  'gate0_paths': [str(Path(p).resolve()) for p in sys.modules['gate0'].__path__],\n"
        "  'canonical_json': str(Path(sys.modules['gate0.canonical_json'].__file__).resolve()),\n"
        "}))\n"
    )
    probe_proc = subprocess.run(
        [sys.executable, "-c", probe_code],
        cwd=tmp_path,
        env=_clean_env(pythonpath=pythonpath),
        capture_output=True,
        text=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_S,
    )
    assert probe_proc.returncode == 0, (
        f"Probe failed under shadowed PYTHONPATH:\nstdout:\n{probe_proc.stdout}\nstderr:\n{probe_proc.stderr}"
    )
    payload = json.loads(probe_proc.stdout)
    assert payload["sys_path_prefix"] == [str(SCRIPTS_DIR), str(SRC_DIR)]
    assert Path(payload["contracts"]).is_relative_to(SCRIPTS_DIR)
    assert Path(payload["authority"]).is_relative_to(SCRIPTS_DIR)
    assert payload["gate0_paths"]
    assert Path(payload["gate0_paths"][0]).is_relative_to(SRC_DIR)
    assert Path(payload["canonical_json"]).is_relative_to(SRC_DIR)


@pytest.mark.parametrize(
    ("script_path", "conflicting_module_name", "fake_file_rel"),
    (
        pytest.param(
            SCRIPTS_DIR / "verify_gate0_d2_inputs.py",
            "gate0",
            "shadow/gate0/__init__.py",
            id="d2_preloaded_shadow_gate0",
        ),
        pytest.param(
            SCRIPTS_DIR / "verify_gate0_d2_inputs.py",
            "gate0.d2_intake",
            "shadow/gate0/d2_intake.py",
            id="d2_preloaded_shadow_d2_intake",
        ),
        pytest.param(
            SCRIPTS_DIR / "verify_gate0_d2_inputs.py",
            "gate0.d2_intake",
            None,
            id="d2_preloaded_no_file_d2_intake",
        ),
        pytest.param(
            SCRIPTS_DIR / "verify-remaining-work-atlas.py",
            "remaining_work_contracts",
            "shadow/remaining_work_contracts.py",
            id="atlas_preloaded_shadow_contracts",
        ),
        pytest.param(
            SCRIPTS_DIR / "verify-remaining-work-atlas.py",
            "remaining_work_authority",
            "shadow/remaining_work_authority.py",
            id="atlas_preloaded_shadow_authority",
        ),
        pytest.param(
            SCRIPTS_DIR / "verify-remaining-work-atlas.py",
            "gate0",
            "shadow/gate0/__init__.py",
            id="atlas_preloaded_shadow_gate0",
        ),
    ),
)
def test_preloaded_conflicting_module_is_explicitly_refused_without_purging_sys_modules(
    script_path: Path,
    conflicting_module_name: str,
    fake_file_rel: str | None,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_mod = types.ModuleType(conflicting_module_name)
    if fake_file_rel is not None:
        fake_path = tmp_path / fake_file_rel
        fake_path.parent.mkdir(parents=True, exist_ok=True)
        fake_path.write_text("# inert shadow placeholder\n", encoding="utf-8")
        fake_mod.__file__ = str(fake_path)

    # Populate stub symbols so that without a provenance check, `from <mod> import ...`
    # would silently accept the conflicting preloaded module.
    if conflicting_module_name == "remaining_work_contracts":
        for attr in (
            "LEDGER_CONTRACT_ID",
            "LEDGER_B01_COMMIT",
            "LEDGER_B02_COMMIT",
            "LEDGER_SNAPSHOT_PATH",
            "LEDGER_V1_BLOB",
            "authorized_self_transition",
            "ledger_authorizes_historical_input",
            "ledger_authorizes_historical_output",
            "owner_adopted_planned_contract_only",
            "produced_blob_mismatches",
            "validate_transition_ledger",
        ):
            setattr(fake_mod, attr, object())
    elif conflicting_module_name == "remaining_work_authority":
        setattr(fake_mod, "validate_implementation_authority", object())

    unrelated_sentinel_name = "_test_bootstrap_unrelated_sentinel"
    unrelated_sentinel = types.ModuleType(unrelated_sentinel_name)

    monkeypatch.setitem(sys.modules, conflicting_module_name, fake_mod)
    monkeypatch.setitem(sys.modules, unrelated_sentinel_name, unrelated_sentinel)

    with pytest.raises(ImportError) as exc_info:
        _load_verifier_module(
            script_path,
            f"_test_conflict_{script_path.stem.replace('-', '_')}",
        )

    message = str(exc_info.value)
    assert conflicting_module_name in message
    assert "repository-local" in message
    # Must refuse without globally purging sys.modules.
    assert sys.modules.get(unrelated_sentinel_name) is unrelated_sentinel
    assert sys.modules.get(conflicting_module_name) is fake_mod

