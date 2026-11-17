import json
from pathlib import Path

import pytest

from scripts.vip_controller.local_registry import open_registry
from scripts.vip_controller.registry_cli import main


def test_inventory_is_read_only_and_never_removes_registered_paths(tmp_path: Path, capsys) -> None:
    path = tmp_path / "registry.sqlite3"
    registry = open_registry(path)
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    candidate = tmp_path / "worker"
    candidate.mkdir()
    registry.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                           "b" * 40, False, repo_id="repo-1")

    assert main(["inventory"], registry=registry) == 0

    assert json.loads(capsys.readouterr().out)[0]["status"] == "PRESENT"
    assert candidate.exists()


def test_remove_requires_an_approved_plan(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")

    with pytest.raises(SystemExit):
        main(["remove"], registry=registry)
