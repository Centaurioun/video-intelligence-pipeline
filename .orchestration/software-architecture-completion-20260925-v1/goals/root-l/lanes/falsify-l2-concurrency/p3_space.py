"""T3: INCOMPATIBLE SEMANTIC SPACES / sampling policies must not both publish.

Scenarios, each attempted SEQUENTIALLY (deterministic) and as a synchronized
fresh-process RACE:
  S1  different semantic space, different generation_id
  S2  SAME space_id, different sampling policy (different generation_id)

    PYTHONPATH=src:experiments .venv/bin/python p3_space.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    identity_report,
    make_space,
    make_spec_with_id,
    run_one,
    run_race,
)

ROOT = Path("/tmp/falsify-l2-concurrency")


def pair_space() -> tuple:
    """Two specs whose SEMANTIC SPACE differs (weights_sha256)."""
    s1 = make_spec_with_id("space-1")  # default space
    space2 = make_space(weights_sha256="b" * 64)
    s2 = make_spec_with_id("space-2", space=space2)
    return s1, s2


def pair_policy() -> tuple:
    """Two specs with the SAME space_id but a different sampling interval."""
    space = make_space()
    s1 = make_spec_with_id("policy-1", space=space, sampling_interval_seconds=4.5)
    s2 = make_spec_with_id("policy-2", space=space, sampling_interval_seconds=9.0)
    return s1, s2


def sequential(tag: str, round_index: int, maker) -> dict:
    root = Path(tempfile.mkdtemp(prefix=f"{tag}-r{round_index}-", dir=str(ROOT)))
    s1, s2 = maker()
    first = run_one(root, s1, tag=f"{tag}-first")
    report_after_first = identity_report(root)
    second = run_one(root, s2, tag=f"{tag}-second")
    report_after_second = identity_report(root)

    first_ok = bool(first["result"].get("ok"))
    second_ok = bool(second["result"].get("ok"))
    published_after = [
        d for d, e in report_after_second["generations"].items() if e.get("manifest")
    ]
    second_dir = root / "generations" / s2.generation_id
    return {
        "scenario": tag,
        "root": str(root),
        "first": {
            "id": s1.generation_id,
            "ok": first_ok,
            "error": first["result"].get("error_message"),
        },
        "second": {
            "id": s2.generation_id,
            "ok": second_ok,
            "error_type": second["result"].get("error_type"),
            "error_message": second["result"].get("error_message"),
        },
        "published_manifests_after_second": published_after,
        "n_published": len(published_after),
        "second_id_dir_exists": second_dir.exists(),
        "second_id_manifest": (second_dir / "manifest.json").exists(),
        "second_id_db": (second_dir / "index.sqlite").exists(),
        "second_id_vectors": (second_dir / "vectors.f32").exists(),
        "second_id_state_row": any(
            (s2.generation_id in (row or []))
            for e in report_after_second["generations"].values()
            for row in (e.get("generation_state") or [])
        ),
        "first_preserved": report_after_first["generations"].get(s1.generation_id)
        == report_after_second["generations"].get(s1.generation_id),
    }


def raced(tag: str, round_index: int, maker) -> dict:
    root = Path(tempfile.mkdtemp(prefix=f"{tag}race-r{round_index}-", dir=str(ROOT)))
    gens = root / "generations"
    gens.mkdir(parents=True, exist_ok=True)
    s1, s2 = maker()
    for s in (s1, s2):
        (gens / s.generation_id).mkdir(parents=True, exist_ok=True)
    run = run_race(root, [s1, s2], mode="open", tag=f"{tag}race")
    report = identity_report(root)
    published = [
        d for d, e in report["generations"].items() if e.get("manifest") is not None
    ]
    losers = [s for s in (s1, s2) if s.generation_id not in published]
    return {
        "scenario": f"{tag}-race",
        "root": str(root),
        "succeeded": run["succeeded"],
        "refused": run["refused"],
        "timeouts": run["timeouts"],
        "n_published": len(published),
        "published": published,
        "loser_artifacts": {
            s.generation_id: {
                "dir": (root / "generations" / s.generation_id).exists(),
                "manifest": (root / "generations" / s.generation_id / "manifest.json").exists(),
                "db": (root / "generations" / s.generation_id / "index.sqlite").exists(),
                "vectors": (root / "generations" / s.generation_id / "vectors.f32").exists(),
                "thumbs": (root / "generations" / s.generation_id / "thumbs").exists(),
                "staging": (root / "generations" / s.generation_id / "staging").exists(),
            }
            for s in losers
        },
        "exactly_one_published": len(published) == 1,
    }


def main() -> int:
    evidence = {"probe": "p3_space", "rounds": []}
    ok = True
    for round_index in (1, 2):
        record = {
            "round": round_index,
            "space_seq": sequential("space", round_index, pair_space),
            "space_race": raced("space", round_index, pair_space),
            "policy_seq": sequential("policy", round_index, pair_policy),
            "policy_race": raced("policy", round_index, pair_policy),
        }
        evidence["rounds"].append(record)
        ss, sr = record["space_seq"], record["space_race"]
        ps, pr = record["policy_seq"], record["policy_race"]
        print(
            f"round {round_index}: space_seq first_ok={ss['first']['ok']} "
            f"second_ok={ss['second']['ok']} err={ss['second']['error_message']!r} "
            f"n_pub={ss['n_published']} second_dir={ss['second_id_dir_exists']}"
        )
        print(
            f"           space_race n_pub={sr['n_published']} "
            f"loser_artifacts={json.dumps(sr['loser_artifacts'])}"
        )
        print(
            f"           policy_seq second_ok={ps['second']['ok']} "
            f"err={ps['second']['error_message']!r} n_pub={ps['n_published']} "
            f"second_dir={ps['second_id_dir_exists']}"
        )
        print(
            f"           policy_race n_pub={pr['n_published']} "
            f"loser_artifacts={json.dumps(pr['loser_artifacts'])}"
        )
        for key in ("space_seq", "policy_seq"):
            r = record[key]
            if r["second"]["ok"] and r["n_published"] != 1:
                ok = False
            if r["second_id_manifest"] or r["second_id_db"] or r["second_id_state_row"]:
                ok = False
        for key in ("space_race", "policy_race"):
            if not record[key]["exactly_one_published"]:
                ok = False
            for arts in record[key]["loser_artifacts"].values():
                # writer.lock is created by the CALLER's WriterLock before this
                # layer runs (pre-existing documented behaviour) -> not scored.
                if any(v for k, v in arts.items() if k != "dir"):
                    ok = False
    evidence["all_ok"] = ok
    out = ROOT / "p3_space.evidence.json"
    out.write_text(json.dumps(evidence, indent=1))
    print(json.dumps({"all_ok": ok, "evidence": str(out)}))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
