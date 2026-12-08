"""Focused CLI contracts for the stateless video-reference route."""

from __future__ import annotations

import json

import pytest


def test_search_by_video_is_discoverable_while_disabled(capsys):
    from vip_fvs import cli

    with pytest.raises(SystemExit) as help_exit:
        cli.main(["--help"])
    assert help_exit.value.code == 0
    assert "search-by-video" in capsys.readouterr().out

    with pytest.raises(SystemExit) as command_help:
        cli.main(["search-by-video", "--help"])
    assert command_help.value.code == 0
    help_text = capsys.readouterr().out
    assert "--reference-id" in help_text
    assert "--top-k" in help_text
    assert "--config" not in help_text


def test_disabled_search_by_video_returns_before_context_or_service(monkeypatch, capsys):
    from vip_fvs import cli

    monkeypatch.delenv("VIP_FVS_VIDEO_REFERENCE_CONFIG_JSON", raising=False)
    monkeypatch.delenv("VIP_FVS_VIDEO_REFERENCE_EXPECTED_REGISTRY_SHA256", raising=False)
    monkeypatch.setattr(
        "vip_fvs.video_serving.search_by_video_reference",
        lambda *_a, **_kw: pytest.fail("disabled route reached P3 service"),
    )

    result = cli.main(["search-by-video", "--reference-id", "opaque-ref"])

    assert result == 1
    assert json.loads(capsys.readouterr().out) == {
        "command": "search-by-video",
        "status": "UNAVAILABLE",
        "error_code": "VIDEO_REFERENCE_DISABLED",
    }


def test_enabled_search_by_video_delegates_and_reports_stateless_provenance(
    monkeypatch, capsys,
):
    from vip_fvs import cli

    context = object()
    calls = []
    monkeypatch.setattr(cli, "_load_cli_video_reference_context", lambda: context, raising=False)
    monkeypatch.setattr(
        "vip_fvs.video_serving.search_by_video_reference",
        lambda actual_context, reference_id, top_k: calls.append(
            (actual_context, reference_id, top_k)
        ) or {"operation": "search-by-video", "status": "OK", "hits": []},
    )

    result = cli.main([
        "search-by-video", "--reference-id", "opaque-ref", "--top-k", "3",
    ])

    assert result == 0
    payload = json.loads(capsys.readouterr().out)
    assert calls == [(context, "opaque-ref", 3)]
    assert payload["operation"] == "search-by-video"
    assert payload["retrieval_provenance"] == "NOT_OBSERVED"
    assert "MATCHED" not in json.dumps(payload)


def test_search_by_video_top_k_is_bounded():
    from vip_fvs import cli

    with pytest.raises(SystemExit) as exc:
        cli._parser().parse_args([
            "search-by-video", "--reference-id", "opaque-ref", "--top-k", "101",
        ])
    assert exc.value.code == 2


def test_query_video_parser_contract_is_unchanged():
    from vip_fvs import cli

    args = cli._parser().parse_args([
        "query-video", "--query", "a movement", "--index-root", "/index",
        "--generation-id", "gen", "--revision-id", "rev",
        "--admission-receipt-sha256", "a" * 64,
        "--runtime-profile", "vip07-query-video-synthetic-v1",
    ])
    assert args.command == "query-video"
    assert args.query == "a movement"
    assert args.index_root == "/index"
    assert args.generation_id == "gen"
    assert args.revision_id == "rev"
    assert args.admission_receipt_sha256 == "a" * 64
    assert args.runtime_profile == "vip07-query-video-synthetic-v1"
    assert args.top_k == 10
