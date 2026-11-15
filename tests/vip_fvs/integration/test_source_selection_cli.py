from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest


def test_source_select_parser_keeps_repeated_literal_pairs_in_order():
    from vip_fvs.cli import _parser

    root = "/missing/shared-root"
    args = _parser().parse_args([
        "source-select",
        "--source", root, "a.mp4",
        "--source", root, "nested/b.mp4",
        "--source", "/missing/other-root", "c.mp4",
        "--output", "/tmp/proposal.json",
    ])
    assert args.command == "source-select"
    assert args.source == [[root, "a.mp4"], [root, "nested/b.mp4"], ["/missing/other-root", "c.mp4"]]


def test_source_select_skips_admission_preflight_and_never_inspects_sources(
    monkeypatch, capsys, tmp_path, guard_selected_source_io,
):
    import vip_fvs.cli as cli

    sources = (("/missing/shared-root", "a.mp4"), ("/missing/shared-root", "nested/b.mp4"))
    output = tmp_path / "proposals" / "proposal.json"
    guard_selected_source_io(monkeypatch, sources)

    def forbidden_preflight(_args):
        pytest.fail("source-select must not load synthetic or source admission evidence")

    monkeypatch.setattr(cli, "_load_cli_synthetic_preflight", forbidden_preflight)
    assert cli.main([
        "source-select", "--source", *sources[0], "--source", *sources[1],
        "--output", str(output),
    ]) == 0

    output_text = capsys.readouterr().out
    result = json.loads(output_text)
    assert result["status"] == "UNVERIFIED_SELECTION_PROPOSAL"
    assert result["entry_count"] == 2
    assert result["next_step"] == "AUTHENTICATED_DISCOVER_AUTHORITY_REQUIRED"
    assert "/missing/shared-root" not in output_text
    assert json.loads(output.read_text())["entries"][0]["root"] == sources[0][0]


def test_source_select_invalid_input_does_not_publish_output(capsys, tmp_path):
    from vip_fvs.cli import main

    output = tmp_path / "proposal.json"
    assert main([
        "source-select", "--source", "/missing/root", "../escape.mp4",
        "--output", str(output),
    ]) != 0
    result = json.loads(capsys.readouterr().out)
    assert result["command"] == "source-select"
    assert not output.exists()


def test_source_select_works_in_a_fresh_process_with_missing_source_names(tmp_path):
    repo_root = Path(__file__).resolve().parents[3]
    output = tmp_path / "proposal.json"
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join((str(repo_root / "src"), str(repo_root / "experiments")))
    result = subprocess.run(
        [
            sys.executable, "-m", "vip_fvs.cli", "source-select",
            "--source", "/not/present/one", "a.mp4",
            "--source", "/not/present/one", "b.mp4",
            "--output", str(output),
        ],
        cwd=repo_root,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(result.stdout)["entry_count"] == 2
    assert json.loads(output.read_text())["status"] == "UNVERIFIED_SELECTION_PROPOSAL"
