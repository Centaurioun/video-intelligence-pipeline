"""CLI parser and dispatch contracts specific to multi-source indexing."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest


def test_index_multi_cli_accepts_persisted_manifest_and_synthetic_profile() -> None:
    from vip_fvs.cli import _parser

    args = _parser().parse_args([
        "index-multi", "--manifest", "sources.json", "--index-root", "index",
        "--fake-embedder", "--model-profile-json", "profile.json",
    ])
    assert args.command == "index-multi"
    assert args.manifest == "sources.json"
    assert args.index_root == "index"
    assert args.fake_embedder is True
    assert args.model_profile_json == "profile.json"


def test_index_multi_cli_dispatches_only_through_synthetic_preflight(
    monkeypatch, capsys, tmp_path: Path,
) -> None:
    import vip_fvs.cli as cli

    calls = []
    runtime = SimpleNamespace(fake=True)
    monkeypatch.setattr(cli, "_load_cli_synthetic_preflight", lambda _args: (object(), ()))
    monkeypatch.setattr(cli, "_product_runtime", lambda _args, *, index_operation: (runtime, None))
    monkeypatch.setattr(cli, "_index_multi_product", lambda *args: (
        calls.append(args) or {
            "generation_id": "g", "space_id": "s", "indexed": 3,
            "skipped": 0, "reused": 0, "failed": 0,
        }
    ))

    assert cli.main([
        "index-multi", "--manifest", str(tmp_path / "sources.json"),
        "--index-root", str(tmp_path / "index"), "--fake-embedder",
        "--synthetic-attestation", "attest.json", "--synthetic-binding", "binding.json",
    ]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["indexed"] == 3
    assert calls and calls[0][0].manifest == str(tmp_path / "sources.json")
    assert calls[0][1] is runtime


def test_index_multi_cli_refuses_without_synthetic_preflight_before_runtime(
    monkeypatch, capsys, tmp_path: Path,
) -> None:
    import vip_fvs.cli as cli

    def unexpected_runtime(*args, **kwargs):
        pytest.fail("index-multi must reject missing synthetic admission before runtime construction")

    monkeypatch.setattr(cli, "_product_runtime", unexpected_runtime)
    code = cli.main([
        "index-multi", "--manifest", str(tmp_path / "sources.json"),
        "--index-root", str(tmp_path / "index"), "--fake-embedder",
    ])
    assert code != 0
    assert json.loads(capsys.readouterr().out)["command"] == "index-multi"
