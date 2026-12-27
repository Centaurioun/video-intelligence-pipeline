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
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = (REPO_ROOT / "scripts").resolve()
SRC_DIR = (REPO_ROOT / "src").resolve()
SUBPROCESS_TIMEOUT_S = 30


@dataclass(frozen=True)
class _ConflictCase:
    script_path: Path
    module_name: str
    fake_file_rel: str | None


_CONFLICT_STUB_ATTRS: dict[str, tuple[str, ...]] = {
    "remaining_work_contracts": (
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
    ),
    "remaining_work_authority": ("validate_implementation_authority",),
}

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

CONFLICT_CASES = (
    pytest.param(
        _ConflictCase(
            SCRIPTS_DIR / "verify_gate0_d2_inputs.py",
            "gate0",
            "shadow/gate0/__init__.py",
        ),
        id="d2_preloaded_shadow_gate0",
    ),
    pytest.param(
        _ConflictCase(
            SCRIPTS_DIR / "verify_gate0_d2_inputs.py",
            "gate0.d2_intake",
            "shadow/gate0/d2_intake.py",
        ),
        id="d2_preloaded_shadow_d2_intake",
    ),
    pytest.param(
        _ConflictCase(
            SCRIPTS_DIR / "verify_gate0_d2_inputs.py",
            "gate0.d2_intake",
            None,
        ),
        id="d2_preloaded_no_file_d2_intake",
    ),
    pytest.param(
        _ConflictCase(
            SCRIPTS_DIR / "verify-remaining-work-atlas.py",
            "remaining_work_contracts",
            "shadow/remaining_work_contracts.py",
        ),
        id="atlas_preloaded_shadow_contracts",
    ),
    pytest.param(
        _ConflictCase(
            SCRIPTS_DIR / "verify-remaining-work-atlas.py",
            "remaining_work_authority",
            "shadow/remaining_work_authority.py",
        ),
        id="atlas_preloaded_shadow_authority",
    ),
    pytest.param(
        _ConflictCase(
            SCRIPTS_DIR / "verify-remaining-work-atlas.py",
            "gate0",
            "shadow/gate0/__init__.py",
        ),
        id="atlas_preloaded_shadow_gate0",
    ),
)


def _clean_env(*, pythonpath: str | None = None) -> dict[str, str]:
    env = dict(os.environ)
    if pythonpath is None:
        env.pop("PYTHONPATH", None)
    else:
        env["PYTHONPATH"] = pythonpath
    return env


def _run_python(
    args: list[str],
    cwd: Path,
    pythonpath: str | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        cwd=cwd,
        env=_clean_env(pythonpath=pythonpath),
        capture_output=True,
        text=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_S,
    )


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
    fixtures = (
        (gate0_dir / "d2_intake.py", "gate0.d2_intake"),
        (gate0_dir / "canonical_json.py", "gate0.canonical_json"),
        (shadow_dir / "remaining_work_contracts.py", "remaining_work_contracts"),
        (shadow_dir / "remaining_work_authority.py", "remaining_work_authority"),
    )
    for target, label in fixtures:
        target.write_text(
            f'raise RuntimeError("shadow {label} must never be imported")\n',
            encoding="utf-8",
        )


def _assert_help_succeeds(
    script_path: Path,
    cwd: Path,
    expected_snippets: tuple[str, ...],
) -> None:
    proc = _run_python([str(script_path), "--help"], cwd=cwd)
    assert proc.returncode == 0, (
        f"Expected exit 0 for {script_path.name} --help from {cwd}; "
        f"got {proc.returncode}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    )
    assert "ModuleNotFoundError" not in proc.stderr
    for snippet in expected_snippets:
        assert snippet in proc.stdout


def _run_shadowed_provenance_probe(
    script_path: Path,
    tmp_path: Path,
    repo_dirs: tuple[Path, ...],
    probed_modules: tuple[str, ...],
) -> dict[str, object]:
    shadow_dir = tmp_path / "shadow"
    _write_shadow_fixtures(shadow_dir)
    pythonpath = os.pathsep.join([str(shadow_dir), *(str(d) for d in repo_dirs)])

    help_proc = _run_python(
        [str(script_path), "--help"],
        cwd=tmp_path,
        pythonpath=pythonpath,
    )
    assert help_proc.returncode == 0, (
        f"Expected exit 0 with shadowed PYTHONPATH; got {help_proc.returncode}\n"
        f"stdout:\n{help_proc.stdout}\nstderr:\n{help_proc.stderr}"
    )

    probe_code = (
        "import importlib.util, json, sys\n"
        "from pathlib import Path\n"
        f"script = Path({str(script_path)!r})\n"
        f"names = {list(probed_modules)!r}\n"
        "spec = importlib.util.spec_from_file_location('_probe_mod', script)\n"
        "mod = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(mod)\n"
        "origins = {}\n"
        "for name in names:\n"
        "    loaded = sys.modules[name]\n"
        "    mod_file = getattr(loaded, '__file__', None)\n"
        "    origins[name] = (\n"
        "        str(Path(mod_file).resolve()) if mod_file\n"
        "        else [str(Path(p).resolve()) for p in getattr(loaded, '__path__', ())]\n"
        "    )\n"
        "print(json.dumps({'sys_path': sys.path[:2], 'origins': origins}))\n"
    )
    probe_proc = _run_python(["-c", probe_code], cwd=tmp_path, pythonpath=pythonpath)
    assert probe_proc.returncode == 0, (
        f"Probe failed under shadowed PYTHONPATH:\n"
        f"stdout:\n{probe_proc.stdout}\nstderr:\n{probe_proc.stderr}"
    )
    return json.loads(probe_proc.stdout)


def _build_conflicting_module(
    case: _ConflictCase,
    tmp_path: Path,
) -> types.ModuleType:
    fake_mod = types.ModuleType(case.module_name)
    if case.fake_file_rel is not None:
        fake_path = tmp_path / case.fake_file_rel
        fake_path.parent.mkdir(parents=True, exist_ok=True)
        fake_path.write_text("# inert shadow placeholder\n", encoding="utf-8")
        fake_mod.__file__ = str(fake_path)

    # Populate stub symbols so that without a provenance check, `from <mod> import ...`
    # would silently accept the conflicting preloaded module.
    for attr in _CONFLICT_STUB_ATTRS.get(case.module_name, ()):
        setattr(fake_mod, attr, object())
    return fake_mod


@pytest.mark.parametrize(("script_path", "expected_snippets"), STANDALONE_VERIFIERS)
def test_standalone_verifier_help_without_pythonpath_from_repo_root(
    script_path: Path,
    expected_snippets: tuple[str, ...],
) -> None:
    _assert_help_succeeds(script_path, REPO_ROOT, expected_snippets)


@pytest.mark.parametrize(("script_path", "expected_snippets"), STANDALONE_VERIFIERS)
def test_standalone_verifier_help_without_pythonpath_from_outside_repo(
    script_path: Path,
    expected_snippets: tuple[str, ...],
    tmp_path: Path,
) -> None:
    _assert_help_succeeds(script_path, tmp_path, expected_snippets)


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
    remaining = [p for p in sys.path if p not in expected_prefix]
    baseline_unrelated = [unrelated_front, unrelated_mid, *remaining, unrelated_tail]
    initial_path = [
        unrelated_front,
        unrelated_mid,
        *reversed(expected_prefix),
        *remaining,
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
        assert [sys.path.count(entry) for entry in expected_prefix] == [1] * len(expected_prefix)
        assert sys.path[len(expected_prefix) :] == baseline_unrelated, (
            f"Attempt {attempt}: unrelated sys.path entries or relative ordering drifted"
        )


def test_verify_gate0_d2_inputs_defeats_shadow_gate0_and_verifies_provenance(
    tmp_path: Path,
) -> None:
    payload = _run_shadowed_provenance_probe(
        SCRIPTS_DIR / "verify_gate0_d2_inputs.py",
        tmp_path,
        (SRC_DIR,),
        ("gate0", "gate0.d2_intake"),
    )
    origins = payload["origins"]
    assert payload["sys_path"][0] == str(SRC_DIR)
    assert origins["gate0"]
    assert Path(origins["gate0"][0]).is_relative_to(SRC_DIR)
    assert Path(origins["gate0.d2_intake"]).is_relative_to(SRC_DIR)


def test_verify_remaining_work_atlas_defeats_shadow_modules_and_verifies_provenance(
    tmp_path: Path,
) -> None:
    payload = _run_shadowed_provenance_probe(
        SCRIPTS_DIR / "verify-remaining-work-atlas.py",
        tmp_path,
        (SRC_DIR, SCRIPTS_DIR),
        (
            "remaining_work_contracts",
            "remaining_work_authority",
            "gate0",
            "gate0.canonical_json",
        ),
    )
    origins = payload["origins"]
    assert payload["sys_path"] == [str(SCRIPTS_DIR), str(SRC_DIR)]
    assert Path(origins["remaining_work_contracts"]).is_relative_to(SCRIPTS_DIR)
    assert Path(origins["remaining_work_authority"]).is_relative_to(SCRIPTS_DIR)
    assert origins["gate0"]
    assert Path(origins["gate0"][0]).is_relative_to(SRC_DIR)
    assert Path(origins["gate0.canonical_json"]).is_relative_to(SRC_DIR)


@pytest.mark.parametrize("case", CONFLICT_CASES)
def test_preloaded_conflicting_module_is_explicitly_refused_without_purging_sys_modules(
    case: _ConflictCase,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_mod = _build_conflicting_module(case, tmp_path)
    unrelated_sentinel_name = "_test_bootstrap_unrelated_sentinel"
    unrelated_sentinel = types.ModuleType(unrelated_sentinel_name)

    monkeypatch.setitem(sys.modules, case.module_name, fake_mod)
    monkeypatch.setitem(sys.modules, unrelated_sentinel_name, unrelated_sentinel)

    with pytest.raises(ImportError) as exc_info:
        _load_verifier_module(
            case.script_path,
            f"_test_conflict_{case.script_path.stem.replace('-', '_')}",
        )

    message = str(exc_info.value)
    assert case.module_name in message
    assert "repository-local" in message
    # Must refuse without globally purging sys.modules.
    assert sys.modules.get(unrelated_sentinel_name) is unrelated_sentinel
    assert sys.modules.get(case.module_name) is fake_mod

