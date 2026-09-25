"""Lane falsify-l2r6b pytest plugin: capture the EXACT CWD path delta.

Requested by the root: ``test_fl2d1_index_inputs_prelock_join_creates_no_artifact``
snapshots the whole repository CWD as a SET OF PATHS.  This plugin wraps whichever
snapshot helper the node uses, records every snapshot for the target node id, and
dumps before/after/delta to /tmp/falsify-l2r6b/cwd_snapshots.json at session end.

Load with:  -p cwd_delta_plugin     (PYTHONPATH must include /tmp/falsify-l2r6b)

Optional induced-interference proof: set FAKE_CHURN=1 and the wrapper creates one
new file under this lane's own directory (an authorized write location that is
inside the repository CWD) after the "before" snapshot, so the failure mechanism
can be demonstrated deterministically.  Organic runs leave it unset.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

OUT = Path("/tmp/falsify-l2r6b/cwd_snapshots.json")
LANE = Path(
    "/Users/yusuf/Repos/video-intelligence-pipeline/.orchestration/"
    "software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2r6b"
)
TARGET = "fl2d1_index_inputs_prelock_join_creates_no_artifact"
RECORDS: list[dict] = []
CURRENT: dict[str, str] = {}


def _module():
    for name in ("test_indexer", "tests.test_indexer",
                 "persistent_local_index.tests.test_indexer"):
        mod = sys.modules.get(name)
        if mod is not None and hasattr(mod, "_fl2d1_snapshot"):
            return mod
    return None


def pytest_runtest_setup(item):
    CURRENT["nodeid"] = item.nodeid


def pytest_collection_modifyitems(session, config, items):
    mod = _module()
    if mod is None:
        return
    cwd = str(Path.cwd())

    def wrap(name: str, is_cwd_helper: bool):
        original = getattr(mod, name, None)
        if original is None:
            return

        def wrapper(root, *a, **kw):
            node = CURRENT.get("nodeid", "")
            result = original(root, *a, **kw)
            is_cwd = str(root) == cwd
            if TARGET in node and (is_cwd or is_cwd_helper):
                index = sum(
                    1 for r in RECORDS
                    if r["nodeid"] == node and r["is_cwd"]
                )
                RECORDS.append({
                    "nodeid": node,
                    "helper_used": name,
                    "root": str(root),
                    "is_cwd": is_cwd,
                    "index": index,
                    "t": time.time(),
                    "paths": sorted(result),
                })
                if index == 0 and os.environ.get("FAKE_CHURN") == "1":
                    churn = (LANE / "probes" /
                             f".induced_churn_{os.getpid()}_{int(time.time() * 1000)}")
                    churn.parent.mkdir(parents=True, exist_ok=True)
                    churn.write_text("induced concurrent-writer path\n", encoding="utf-8")
                    RECORDS[-1]["induced_churn_path"] = str(churn)
            return result

        setattr(mod, name, wrapper)

    if hasattr(mod, "_fl2d1_cwd_snapshot"):
        wrap("_fl2d1_cwd_snapshot", True)
    wrap("_fl2d1_snapshot", False)


def pytest_sessionfinish(session, exitstatus):
    by_node: dict[str, list[dict]] = {}
    for record in RECORDS:
        by_node.setdefault(record["nodeid"], []).append(record)
    deltas = {}
    for node, records in by_node.items():
        if len(records) < 2:
            deltas[node] = {"error": "fewer than two CWD snapshots captured",
                            "n": len(records)}
            continue
        before, after = set(records[0]["paths"]), set(records[-1]["paths"])
        deltas[node] = {
            "before_n": len(before),
            "after_n": len(after),
            "added_paths": sorted(after - before),
            "removed_paths": sorted(before - after),
            "induction": records[0].get("induced_churn_path"),
        }
    OUT.write_text(json.dumps(
        {"exitstatus": exitstatus, "deltas": deltas, "raw_record_count": len(RECORDS)},
        indent=1), encoding="utf-8")
