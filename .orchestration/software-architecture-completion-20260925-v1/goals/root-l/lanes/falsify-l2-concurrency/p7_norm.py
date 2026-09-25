"""T9: text collision / normalization form for generation ids.

Records WHICH layer refuses each collision attempt (L2-R6 lexical validation in
``GenerationSpec.__post_init__`` vs ``_assert_confined_generation_root`` vs an
actual filesystem alias).

    PYTHONPATH=src:experiments .venv/bin/python p7_norm.py
"""
from __future__ import annotations

import json
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    make_space,
    make_spec_with_id,
    run_one,
)

ROOT = Path("/tmp/falsify-l2-concurrency")

NFC = "caf\u00e9-generation"
NFD = unicodedata.normalize("NFD", NFC)

ATTEMPTS = [
    ("path-separator-slash", "a/b"),
    ("path-separator-backslash", "a\\b"),
    ("dot", "."),
    ("dotdot", ".."),
    ("absolute-posix", "/abs/gen"),
    ("absolute-win", "C:\\gen"),
    ("empty", ""),
    ("nul-byte", "a\x00b"),
    ("dot-slash-prefix", "./gen"),
    ("trailing-slash", "gen/"),
    ("multi-component", "sub/child"),
    ("dotdot-embedded", "a/../b"),
    ("space-name", " "),
    ("newline", "a\nb"),
]


def try_spec(gid: str) -> dict:
    try:
        spec = make_spec_with_id(gid, space=make_space())
    except Exception as exc:  # noqa: BLE001
        return {
            "layer": "GenerationSpec.__post_init__ (L2-R6 lexical)",
            "refused": True,
            "error_type": type(exc).__name__,
            "error_message": str(exc),
            "spec_created": False,
        }
    return {
        "layer": "none",
        "refused": False,
        "spec_created": True,
        "generation_id": spec.generation_id,
    }


def try_open(root: Path, gid: str) -> dict:
    """Duck-typed spec: bypass __post_init__ by patching after construction."""
    spec = make_spec_with_id("placeholder-id", space=make_space())
    object.__setattr__(spec, "generation_id", gid)
    try:
        r = run_one(root, spec, tag=f"p7-open-{abs(hash(gid)) % 10**6}")
    except Exception as exc:  # noqa: BLE001  (unsendable/-unsafe ids)
        return {
            "open_ok": False,
            "error_type": "HARNESS_SEND_FAILURE",
            "error_message": repr(exc),
            "frames": None,
            "harness_limitation": True,
        }
    if not r.get("result"):
        return {
            "open_ok": False,
            "error_type": "NO_RESULT",
            "error_message": (r.get("stderr") or "").strip()[-300:],
            "frames": None,
        }
    return {
        "open_ok": bool(r["result"].get("ok")),
        "error_type": r["result"].get("error_type"),
        "error_message": r["result"].get("error_message"),
        "frames": r["result"].get("frames"),
    }


def direct_assertion_probe() -> list:
    """Call _assert_confined_generation_root DIRECTLY (the layer independent of
    GenerationSpec validation) with an escaping/multi-component join."""
    from persistent_local_index import storage

    root = Path(tempfile.mkdtemp(prefix="p7-assert-", dir=str(ROOT)))
    gens = root / "generations"
    gens.mkdir(parents=True, exist_ok=True)
    out = []
    for label, joined in [
        ("multi-component", gens / "sub" / "child"),
        ("dotdot", gens / ".." / "outside"),
        ("absolute-outside", Path("/tmp/outside-gen")),
        ("plain-relative", Path("relative-gen")),
        ("dot", gens / "."),
        ("trailing-slash-eq", gens / "gen"),
    ]:
        rec = {"label": label, "joined": str(joined)}
        try:
            storage._assert_confined_generation_root(gens, joined)
            rec["refused"] = False
        except Exception as exc:  # noqa: BLE001
            rec["refused"] = True
            rec["error_type"] = type(exc).__name__
            rec["error_message"] = str(exc)
        out.append(rec)
        print("direct-assert", label, "->", rec.get("refused"), rec.get("error_message"))
    return out


def newline_and_space_fs_behaviour() -> list:
    """Whitespace-only ids pass L2-R6; record what the filesystem actually does."""
    out = []
    for label, gid in [("space", " "), ("newline", "a\nb"), ("tab", "a\tb")]:
        root = Path(tempfile.mkdtemp(prefix=f"p7-ws-{label}-", dir=str(ROOT)))
        rec = {"label": label, "gid_repr": repr(gid)}
        rec.update(try_open(root, gid))
        if (root / "generations").is_dir():
            rec["raw_entries"] = sorted(
                repr(p.name) for p in (root / "generations").iterdir()
            )
        out.append(rec)
        print("ws", label, "->", rec.get("open_ok"), rec.get("error_message"),
              rec.get("raw_entries"))
    return out


def main() -> int:
    evidence: dict = {"probe": "p7_norm", "lexical": [], "duck_open": [], "fs_alias": {},
                      "direct_assertion": direct_assertion_probe(),
                      "whitespace_ids": newline_and_space_fs_behaviour()}
    # 1) lexical layer for each colliding / escaping form
    for label, gid in ATTEMPTS:
        rec = {"label": label, "generation_id_repr": repr(gid)}
        rec.update(try_spec(gid))
        evidence["lexical"].append(rec)
        print("lexical", label, "->", rec["refused"], rec.get("error_message"))

    # 2) unicode / case aliasing that L2-R6 CANNOT see
    aliases = [
        ("NFC-vs-NFD", NFC, NFD),
        ("fullwidth-vs-ascii", "\uff41\uff42\uff43", "abc"),
        ("case-upper-vs-lower", "GEN-ID", "gen-id"),
        ("trailing-space", "gen-id", "gen-id "),
        ("greek-homoglyph", "gen-\u03b1", "gen-a"),
    ]
    for round_index in (1, 2):
        for label, left, right in aliases:
            root = Path(
                tempfile.mkdtemp(prefix=f"p7-alias-{label}-r{round_index}-", dir=str(ROOT))
            )
            a = try_open(root, left)
            b = try_open(root, right)
            dirs = sorted(p.name for p in (root / "generations").iterdir()) if (
                root / "generations"
            ).is_dir() else []
            evidence["fs_alias"].setdefault(label, []).append(
                {
                    "round": round_index,
                    "left": left,
                    "right": right,
                    "left_ok": a["open_ok"],
                    "right_ok": b["open_ok"],
                    "left_err": a["error_message"],
                    "right_err": b["error_message"],
                    "filesystem_dirs": dirs,
                    "n_dirs": len(dirs),
                    "aliased_on_fs": len(dirs) == 1,
                }
            )
            print(
                f"alias r{round_index} {label}: L_ok={a['open_ok']} R_ok={b['open_ok']} "
                f"n_dirs={len(dirs)} dirs={dirs}"
            )

    # 3) duck-typed open (validation bypassed) for the escaping forms
    for label, gid in ATTEMPTS:
        root = Path(tempfile.mkdtemp(prefix=f"p7-duck-{label}-", dir=str(ROOT)))
        rec = {"label": label, "generation_id_repr": repr(gid)}
        rec.update(try_open(root, gid))
        rec["tree"] = sorted(
            str(p.relative_to(root)) for p in root.rglob("*")
        ) if root.exists() else []
        evidence["duck_open"].append(rec)
        print("duck", label, "->", rec["open_ok"], rec.get("error_message"))
    out = ROOT / "p7_norm.evidence.json"
    out.write_text(json.dumps(evidence, indent=1))
    print(json.dumps({"evidence": str(out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
