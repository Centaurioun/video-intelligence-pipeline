"""Adversarial write-boundary tests for the Task 5 observation surface (Task 5).

Two independent boundaries are checked:

1. the runtime observation surface exposes no Root-C mutation callable; and
2. the final changed-path allowlist rejects any Root-C or shared path.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from gate2 import rootc_observe

#: Root-C writer surface that must never be reachable from the observer.
FORBIDDEN_SURFACE_NAMES = (
    "reconcile_vector_tail",
    "open_or_create_generation",
    "append_source_segment",
    "write_manifest",
    "WriterLock",
    "_write_manifest_mirror_from_paths",
    "index_source",
    "_write_json",
)

#: The only paths a Task 5 lane may create or change.
ALLOWED_WRITE_PREFIXES = (
    "src/gate2/rootc_observe.py",
    "tests/gate2/rootc_fixtures.py",
    "tests/gate2/conftest.py",
    "tests/gate2/integration/test_rootc_observe.py",
    "tests/gate2/adversarial/test_write_boundary.py",
)


def _write_attempt_paths() -> list[str]:
    return [
        "experiments/persistent_local_index/storage.py",
        "experiments/persistent_local_index/search.py",
        "experiments/persistent_local_index/indexer.py",
        "src/vip_fvs/coordinator.py",
        "src/gate2/contracts.py",
        "tests/vip_fvs/integration/test_multisource_operational_path.py",
    ]


def test_runtime_observation_surface_has_no_rootc_mutation_callables():
    surface = rootc_observe.observation_surface()

    # positive control: the enumeration is real and names the reader surface
    assert "observe_generation" in surface
    assert "observe_multisource_result" in surface
    assert "reject_write_attempt" in surface
    assert len(surface) >= 6

    leaked = sorted(name for name in FORBIDDEN_SURFACE_NAMES if name in surface)
    assert leaked == [], f"observer exposes Root-C writer callables: {leaked}"

    import gate2.rootc_observe as module

    for name in FORBIDDEN_SURFACE_NAMES:
        assert not hasattr(module, name), f"module attribute leaks writer: {name}"

    # the module's actual code (imports/attributes/calls) never reaches a writer
    tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
    referenced: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            referenced.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            referenced.add(node.module or "")
            referenced.update(alias.name for alias in node.names)
        elif isinstance(node, ast.Attribute):
            referenced.add(node.attr)
        elif isinstance(node, ast.Name):
            referenced.add(node.id)
    leaked_code = sorted(
        name for name in FORBIDDEN_SURFACE_NAMES if name in referenced
    )
    assert leaked_code == [], f"observer code references Root-C writer: {leaked_code}"

    # no genuine observation function is reachable from here (read-only lane)
    assert not (Path.cwd() / "index").exists()


def test_write_boundary_allowlist_rejects_rootc_and_shared_paths():
    assert rootc_observe.reject_write_attempt(ALLOWED_WRITE_PREFIXES) is None

    # positive control: a lane that only added its own file is accepted
    assert rootc_observe.reject_write_attempt(
        ("src/gate2/rootc_observe.py",)
    ) is None

    for attempt in _write_attempt_paths():
        with pytest.raises(PermissionError, match="WRITE_BOUNDARY_VIOLATION"):
            rootc_observe.reject_write_attempt((attempt,))

    with pytest.raises(PermissionError, match="WRITE_BOUNDARY_VIOLATION"):
        rootc_observe.reject_write_attempt(
            ("src/gate2/rootc_observe.py", "src/vip_fvs/coordinator.py")
        )

    with pytest.raises(ValueError, match="NO_CHANGED_PATHS"):
        rootc_observe.reject_write_attempt(())
