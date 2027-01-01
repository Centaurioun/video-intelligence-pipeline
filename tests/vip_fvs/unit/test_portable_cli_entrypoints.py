from __future__ import annotations

import io
import json
import os
import sys
from pathlib import Path

import pytest

from vip_fvs import (
    portable_backup,
    portable_collections,
    portable_exchange,
    portable_previews,
    portable_reader,
    portable_settings,
    portable_store,
)
from vip_fvs import (
    portable_snapshot as ps,
)


@pytest.fixture(autouse=True)
def _restore_umask():
    saved_umask = os.umask(0o022)
    os.umask(saved_umask)
    try:
        yield
    finally:
        os.umask(saved_umask)


@pytest.fixture()
def keypair(tmp_path: Path):
    key_path = tmp_path / "publisher.key"
    private = ps.new_key(key_path)
    public_hex = private.public_key().public_bytes_raw().hex()
    return key_path, private, public_hex


def _run_cli(monkeypatch, capsys, module, argv: list[str]) -> str:
    monkeypatch.setattr(sys, "argv", [module.__name__, *argv])
    module.main()
    return capsys.readouterr().out.strip()


def test_portable_reader_managed_subcommands(monkeypatch, tmp_path, capsys, keypair):
    key_path, private, pub_hex = keypair
    reader = tmp_path / "reader"
    calls: list[tuple] = []

    def fake_pair(base, pub, lib):
        calls.append(("pair", base, pub.public_bytes_raw(), lib))

    def fake_checkpoint(base, state, key):
        calls.append(("checkpoint", base, state, key.public_key().public_bytes_raw()))
        return tmp_path / "snap-1"

    monkeypatch.setattr(portable_store, "pair", fake_pair)
    monkeypatch.setattr(portable_store, "checkpoint", fake_checkpoint)
    monkeypatch.setattr(portable_store, "activate", lambda b, s: tmp_path / "active")
    monkeypatch.setattr(portable_store, "recoverable", lambda b: ["d1", "d2"])
    monkeypatch.setattr(portable_store, "restore", lambda b, d: tmp_path / d)

    out = _run_cli(
        monkeypatch,
        capsys,
        portable_reader,
        ["pair", "--reader", str(reader), "--public", pub_hex, "--library", "home"],
    )
    assert json.loads(out) == {"paired": "home"}
    assert calls[0] == ("pair", reader, private.public_key().public_bytes_raw(), "home")

    ckpt_argv = [
        "checkpoint", "--reader", str(reader), "--state", str(tmp_path / "state"),
        "--key", str(key_path),
    ]
    assert json.loads(
        _run_cli(monkeypatch, capsys, portable_reader, ckpt_argv)
    ) == str(tmp_path / "snap-1")

    act_argv = [
        "activate", "--reader", str(reader), "--snapshot", str(tmp_path / "snap-1"),
    ]
    assert json.loads(
        _run_cli(monkeypatch, capsys, portable_reader, act_argv)
    ) == str(tmp_path / "active")

    vers_argv = ["versions", "--reader", str(reader)]
    assert json.loads(
        _run_cli(monkeypatch, capsys, portable_reader, vers_argv)
    ) == ["d1", "d2"]

    rest_argv = ["restore", "--reader", str(reader), "--digest", "abc123"]
    assert json.loads(
        _run_cli(monkeypatch, capsys, portable_reader, rest_argv)
    ) == str(tmp_path / "abc123")


def test_portable_reader_query_single_and_multi(monkeypatch, tmp_path, capsys, keypair):
    _, private, _ = keypair
    r1, r2, sock = tmp_path / "r1", tmp_path / "r2", tmp_path / "owner.sock"
    monkeypatch.setattr(
        portable_store, "current", lambda b: (b / "cur", private.public_key())
    )
    monkeypatch.setattr(
        portable_reader,
        "search",
        lambda *a: {"root": str(a[0]), "query": a[2], "mode": a[4], "limit": a[5]},
    )
    monkeypatch.setattr(
        portable_reader,
        "query_all",
        lambda *a: {
            "readers": [str(r) for r in a[0]],
            "query": a[1],
            "mode": a[3],
            "limit": a[4],
        },
    )

    single_argv = [
        "query", "--reader", str(r1), "--socket", str(sock),
        "--query", "sunset", "--mode", "VIDEO", "--limit", "5",
    ]
    assert json.loads(_run_cli(monkeypatch, capsys, portable_reader, single_argv)) == {
        "root": str(r1 / "cur"), "query": "sunset", "mode": "VIDEO", "limit": 5,
    }

    multi_argv = [
        "query", "--reader", str(r1), "--reader", str(r2),
        "--socket", str(sock), "--query", "beach",
    ]
    assert json.loads(_run_cli(monkeypatch, capsys, portable_reader, multi_argv)) == {
        "readers": [str(r1), str(r2)], "query": "beach", "mode": "MOMENT", "limit": 10,
    }


def test_portable_reader_snapshot_keygen_export_import(
    monkeypatch, tmp_path, capsys, keypair
):
    key_path, _, pub_hex = keypair
    generated = tmp_path / "new.key"
    out = _run_cli(
        monkeypatch, capsys, portable_reader, ["keygen", "--key", str(generated)]
    )
    assert len(bytes.fromhex(out)) == 32
    assert generated.is_file()

    export_calls: list[dict] = []

    def fake_export(*args, **kwargs):
        export_calls.append({"args": args, "kwargs": kwargs})
        return 4

    monkeypatch.setattr(ps, "export_snapshot", fake_export)
    monkeypatch.setattr(ps, "import_snapshot", lambda s, d, p, lib: {"imported": lib})

    exp_argv = [
        "export", "--key", str(key_path), "--snapshot", str(tmp_path / "snap"),
        "--library", "home", "--state", str(tmp_path / "state"),
        "--sequence", "3", "--no-previews",
    ]
    assert json.loads(_run_cli(monkeypatch, capsys, portable_reader, exp_argv)) == {
        "previews": 4
    }
    assert export_calls[0]["kwargs"] == {"previews": False, "sequence": 3}

    imp_argv = [
        "import", "--public", pub_hex, "--snapshot", str(tmp_path / "snap"),
        "--library", "home", "--destination", str(tmp_path / "dst"),
    ]
    assert json.loads(_run_cli(monkeypatch, capsys, portable_reader, imp_argv)) == {
        "imported": "home"
    }


def test_portable_reader_snapshot_backup_history_search(
    monkeypatch, tmp_path, capsys, keypair
):
    _, _, pub_hex = keypair
    monkeypatch.setattr(ps, "backup", lambda s, st, p, lib: tmp_path / "bkp-1")
    monkeypatch.setattr(ps, "history", lambda st, p, lib: [tmp_path / "h1"])
    monkeypatch.setattr(
        portable_reader, "search", lambda *a: {"library": a[0].name, "hits": []}
    )
    monkeypatch.setattr(
        portable_reader,
        "combine",
        lambda groups, lim: {"combined": [g["library"] for g in groups], "limit": lim},
    )

    bkp_argv = [
        "backup", "--public", pub_hex, "--snapshot", str(tmp_path / "snap"),
        "--store", str(tmp_path / "store"), "--library", "home",
    ]
    assert json.loads(
        _run_cli(monkeypatch, capsys, portable_reader, bkp_argv)
    ) == str(tmp_path / "bkp-1")

    hist_argv = [
        "history", "--public", pub_hex, "--store", str(tmp_path / "store"),
        "--library", "home",
    ]
    assert json.loads(
        _run_cli(monkeypatch, capsys, portable_reader, hist_argv)
    ) == [str(tmp_path / "h1")]

    s1_argv = [
        "search", "--public", pub_hex, "--snapshot", str(tmp_path / "s1"),
        "--socket", str(tmp_path / "sock"), "--query", "cat",
    ]
    assert json.loads(_run_cli(monkeypatch, capsys, portable_reader, s1_argv)) == {
        "library": "s1", "hits": []
    }

    multi_argv = [*s1_argv, "--snapshot", str(tmp_path / "s2"), "--limit", "3"]
    assert json.loads(_run_cli(monkeypatch, capsys, portable_reader, multi_argv)) == {
        "combined": ["s1", "s2"], "limit": 3
    }


def test_portable_backup_cli_init_save_status_extract(
    monkeypatch, tmp_path, capsys, keypair
):
    key_path, _, pub_hex = keypair
    vault = tmp_path / "vault"
    monkeypatch.setattr(portable_backup, "save", lambda base, state, key: 7)
    monkeypatch.setattr(
        portable_backup,
        "status",
        lambda base, pub: {"versions": [7], "objects": 2, "payload_bytes": 128},
    )
    monkeypatch.setattr(
        portable_backup,
        "extract",
        lambda base, pub, seq, dst: {"library": "home", "sequence": seq},
    )

    init_argv = [
        "--vault", str(vault), "init", "--public", pub_hex, "--library", "home",
    ]
    _run_cli(monkeypatch, capsys, portable_backup, init_argv)
    assert (vault / "vault").is_file()

    save_argv = [
        "--vault", str(vault), "save", "--key", str(key_path),
        "--state", str(tmp_path / "state"),
    ]
    assert _run_cli(monkeypatch, capsys, portable_backup, save_argv) == "7"

    status_argv = ["--vault", str(vault), "status", "--public", pub_hex]
    assert json.loads(_run_cli(monkeypatch, capsys, portable_backup, status_argv)) == {
        "versions": [7], "objects": 2, "payload_bytes": 128
    }

    ext_argv = [
        "--vault", str(vault), "extract", "--public", pub_hex,
        "--sequence", "7", "--destination", str(tmp_path / "out"),
    ]
    assert json.loads(_run_cli(monkeypatch, capsys, portable_backup, ext_argv)) == {
        "library": "home", "sequence": 7
    }


def test_portable_backup_cli_watch_happy_path(monkeypatch, tmp_path, capsys, keypair):
    key_path, private, _ = keypair
    vault = tmp_path / "vault"
    portable_backup.create(vault, "home", private.public_key())
    recorded: dict[str, object] = {}

    monkeypatch.setattr(portable_backup, "_ticks", lambda secs: [secs])
    monkeypatch.setattr(
        portable_backup,
        "watch",
        lambda *a: recorded.update(base=a[0], state=a[1], library=a[3], ticks=a[4]),
    )

    watch_argv = [
        "--vault", str(vault), "watch", "--key", str(key_path),
        "--state", str(tmp_path / "state"), "--interval", "15",
    ]
    _run_cli(monkeypatch, capsys, portable_backup, watch_argv)
    assert recorded == {
        "base": vault, "state": tmp_path / "state", "library": "home", "ticks": [15],
    }


@pytest.mark.parametrize("bad_interval", ["0", "-5"])
def test_portable_backup_watch_rejects_non_positive_interval(
    monkeypatch, tmp_path, keypair, bad_interval
):
    key_path, _, _ = keypair
    argv = [
        "portable_backup", "--vault", str(tmp_path / "vault"), "watch",
        "--key", str(key_path), "--state", str(tmp_path / "state"),
        "--interval", bad_interval,
    ]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as exc:
        portable_backup.main()
    assert exc.value.code == 2


def test_portable_previews_cli(monkeypatch, tmp_path, capsys, keypair):
    _, private, pub_hex = keypair
    seen: dict[str, object] = {}

    def fake_render(*args):
        seen.update(
            snap=args[0], pub=args[1].public_bytes_raw(), occ=args[2],
            stream=args[3], dst=args[4], limit=args[5],
        )
        return 12

    monkeypatch.setattr(portable_previews, "render", fake_render)
    argv = [
        "--snapshot", str(tmp_path / "snap"), "--public", pub_hex,
        "--occurrence", "occ-1", "--stream", "0",
        "--destination", str(tmp_path / "cards"), "--limit", "14",
    ]
    assert _run_cli(monkeypatch, capsys, portable_previews, argv) == "12"
    assert seen == {
        "snap": tmp_path / "snap",
        "pub": private.public_key().public_bytes_raw(),
        "occ": "occ-1",
        "stream": 0,
        "dst": tmp_path / "cards",
        "limit": 14,
    }


def test_portable_exchange_cli(monkeypatch, tmp_path, capsys, keypair):
    _, private, pub_hex = keypair
    published: list[tuple] = []

    def fake_publish(backups, lib, outbox):
        published.append((backups, lib, outbox))
        return outbox / f"{lib}.zip"

    monkeypatch.setattr(portable_exchange, "publish_latest", fake_publish)
    pub_argv = [
        "publish", str(tmp_path / "backups"), str(tmp_path / "outbox"), "libA", "libB",
    ]
    out = _run_cli(monkeypatch, capsys, portable_exchange, pub_argv)
    assert out.splitlines() == [
        str(tmp_path / "outbox/libA.zip"), str(tmp_path / "outbox/libB.zip"),
    ]
    assert len(published) == 2

    monkeypatch.setattr(
        portable_exchange,
        "unpack",
        lambda archive, key, dst: {
            "archive": str(archive),
            "dst": str(dst),
            "key_ok": key.public_bytes_raw() == private.public_key().public_bytes_raw(),
        },
    )
    recv_argv = [
        "receive", str(tmp_path / "pkg.zip"), str(tmp_path / "dest"),
        "--public", pub_hex,
    ]
    assert json.loads(_run_cli(monkeypatch, capsys, portable_exchange, recv_argv)) == {
        "archive": str(tmp_path / "pkg.zip"),
        "dst": str(tmp_path / "dest"),
        "key_ok": True,
    }


def test_portable_collections_cli(monkeypatch, tmp_path, capsys, keypair):
    _, private, pub_hex = keypair
    workspace = tmp_path / "ws"
    backups = workspace / "backups"
    backups.mkdir(parents=True)
    ps.new_key(backups / "publisher.key")

    monkeypatch.setattr(
        portable_collections,
        "repair",
        lambda state, file, *, apply: {"state": str(state), "apply": apply},
    )
    monkeypatch.setattr(
        portable_collections, "export_file", lambda s, k, dst: {"exported": str(dst)}
    )
    monkeypatch.setattr(
        portable_collections,
        "import_file",
        lambda ws, pub, src: {
            "imported": str(src),
            "key_ok": pub.public_bytes_raw() == private.public_key().public_bytes_raw(),
        },
    )

    state_str = str(workspace.absolute() / "personal")
    bkp = str(tmp_path / "bkp.sqlite3")
    col = str(tmp_path / "collections.bin")

    ws_str = str(workspace)
    assert json.loads(
        _run_cli(monkeypatch, capsys, portable_collections, [ws_str, "check", bkp])
    ) == {"state": state_str, "apply": False}
    assert json.loads(
        _run_cli(monkeypatch, capsys, portable_collections, [ws_str, "repair", bkp])
    ) == {"state": state_str, "apply": True}
    assert json.loads(
        _run_cli(monkeypatch, capsys, portable_collections, [ws_str, "export", col])
    ) == {"exported": col}
    assert json.loads(
        _run_cli(
            monkeypatch,
            capsys,
            portable_collections,
            [ws_str, "import", col, "--public", pub_hex],
        )
    ) == {"imported": col, "key_ok": True}


def test_portable_settings_main_json_and_nan_rejection(monkeypatch, tmp_path, capsys):
    captured: list[tuple] = []

    def fake_request(ws, payload):
        captured.append((ws, payload))
        return {"ok": True, "action": payload["action"]}

    monkeypatch.setattr(portable_settings, "request", fake_request)
    monkeypatch.setattr(sys, "stdin", io.StringIO('{"action": "status"}'))
    portable_settings.main(tmp_path)

    assert captured == [(tmp_path, {"action": "status"})]
    assert json.loads(capsys.readouterr().out) == {"ok": True, "action": "status"}

    monkeypatch.setattr(
        portable_settings, "request", lambda ws, payload: {"score": float("nan")}
    )
    monkeypatch.setattr(sys, "stdin", io.StringIO('{"action": "status"}'))
    with pytest.raises(ValueError, match="JSON compliant"):
        portable_settings.main(tmp_path)
