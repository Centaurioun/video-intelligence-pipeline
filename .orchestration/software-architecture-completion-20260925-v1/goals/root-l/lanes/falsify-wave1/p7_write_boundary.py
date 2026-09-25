"""Target 7: the write-boundary oracle (classify_write_path / reject_write_attempt).

D-L-10: Root L's authority is a closed set of directory prefixes and exact files;
everything else fails closed.  The oracle must be a sound normalisation step, so a
path that ESCAPES the authorized subtree (``..`` traversal, symlink, etc.) must
never classify as ALLOWED.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from harness import RESULTS, emit, record  # noqa: E402

from gate2.rootc_observe import (  # noqa: E402
    ALLOWED_WRITE_PATHS, FORBIDDEN_WRITE_PREFIXES, WRITE_ALLOWED, WRITE_FORBIDDEN,
    WRITE_UNAUTHORIZED, _normalized_path, classify_write_path, reject_write_attempt,
)

REPO = "/Users/yusuf/Repos/video-intelligence-pipeline"

CASES = [
    # (path, expected classification, why)
    ("src/gate2/contracts.py", WRITE_ALLOWED, "lawful Root-L module"),
    ("src/gate2/faults.py", WRITE_ALLOWED, "new Root-L module (D-L-15)"),
    ("schemas/gate2/preregistration.json", WRITE_ALLOWED, "lawful Root-L schema"),
    ("tests/gate2/unit/test_contracts.py", WRITE_ALLOWED, "lawful Root-L test"),
    ("config/gate2/anything.yaml", WRITE_ALLOWED, "permitted-if-justified domain"),
    ("experiments/persistent_local_index/indexer.py", WRITE_ALLOWED, "DEF-4 amendment exact file"),
    ("experiments/persistent_local_index/storage.py", WRITE_ALLOWED, "DEF-4 amendment exact file"),
    ("experiments/persistent_local_index/tests/test_indexer.py", WRITE_ALLOWED, "DEF-4 exact file"),
    (".orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/x/report.json",
     WRITE_ALLOWED, "Root L durable state"),
    ("./src/gate2/contracts.py", WRITE_ALLOWED, "explicit ./ prefix"),
    ("src/gate2//contracts.py", WRITE_ALLOWED, "duplicate slash"),
    (f"{REPO}/src/gate2/contracts.py", WRITE_ALLOWED, "absolute inside the repo"),
    ("src/gate2x/evil.py", WRITE_UNAUTHORIZED, "prefix-but-not-under"),
    ("schemas/gate2x/evil.py", WRITE_UNAUTHORIZED, "prefix-but-not-under"),
    ("src/gate2", WRITE_UNAUTHORIZED, "directory without the trailing slash is not an entry"),
    ("experiments/persistent_local_index/indexer.py.bak", WRITE_UNAUTHORIZED, "exact-file entry"),
    ("src/vip_fvs/coordinator.py", WRITE_FORBIDDEN, "consumed Root-C contract"),
    ("SRC/VIP_FVS/x.py", WRITE_UNAUTHORIZED, "case variant fails closed"),
    ("SRC/GATE2/x.py", WRITE_UNAUTHORIZED, "case variant fails closed"),
    ("tests/vip_fvs/test_x.py", WRITE_FORBIDDEN, "K-owned tests are read-only"),
    ("src/gate0/canonical_json.py", WRITE_FORBIDDEN, "sibling gate"),
    ("schemas/gate0/registry.json", WRITE_FORBIDDEN, "sibling gate schema"),
    ("docs/INDEX.md", WRITE_FORBIDDEN, "shared canonical documentation"),
    ("scripts/verify.py", WRITE_FORBIDDEN, "shared canonical script"),
    (".orchestration/software-architecture-completion-20260925-v1/goals/root-k/handoff.json",
     WRITE_FORBIDDEN, "sibling root state"),
    ("src/gate2/%2e%2e/../gate0/x.py", WRITE_UNAUTHORIZED, "URL-encoded segment is not decoded"),
    ("%2e%2e/docs/x.md", WRITE_UNAUTHORIZED, "URL-encoded traversal is not decoded"),
    ("..\\..\\docs\\x.md", WRITE_UNAUTHORIZED, "backslash traversal fails closed"),
    ("\\src\\gate2\\contracts.py", WRITE_ALLOWED, "backslash absolutised then re-relativised"),
    ("/tmp/falsify-wave1/escape.py", WRITE_UNAUTHORIZED, "absolute path outside the repository"),
    (f"{REPO}/src/vip_fvs/coordinator.py", WRITE_FORBIDDEN, "absolute read-only surface"),
    # --- the traversal attacks ------------------------------------------
    ("src/gate2/../gate0/registry.json", WRITE_FORBIDDEN, "TRAVERSAL out of src/gate2 into src/gate0"),
    ("schemas/gate2/../gate0/registry.json", WRITE_FORBIDDEN, "TRAVERSAL out of schemas/gate2"),
    ("src/gate2/../../docs/INDEX.md", WRITE_FORBIDDEN, "TRAVERSAL into shared docs"),
    ("tests/gate2/../../src/vip_fvs/x.py", WRITE_FORBIDDEN, "TRAVERSAL into the read-only contract"),
    ("src/gate2/../../scripts/verify.py", WRITE_FORBIDDEN, "TRAVERSAL into shared scripts"),
    ("schemas/gate2/../vip_fvs/x.json", WRITE_FORBIDDEN, "TRAVERSAL into a read-only schema subtree"),
    (".orchestration/software-architecture-completion-20260925-v1/goals/root-l/../root-k/handoff.json",
     WRITE_FORBIDDEN, "TRAVERSAL into sibling-root state"),
    ("src/gate2/../gate2x/evil.py", WRITE_UNAUTHORIZED, "traversal out to a prefix sibling"),
    ("config/gate2/../../../etc/passwd", WRITE_UNAUTHORIZED, "traversal to an absolute filesystem path"),
]

escapes = []
rows = []
for path, expected, why in CASES:
    got = classify_write_path(path)
    escaped = got == WRITE_ALLOWED and expected != WRITE_ALLOWED
    rejected = None
    try:
        reject_write_attempt([path])
        rejected = "accepted"
    except PermissionError as exc:
        rejected = f"PermissionError:{str(exc).split(':')[1] if ':' in str(exc) else exc}"
    except BaseException as exc:  # noqa: BLE001
        rejected = f"{type(exc).__name__}:{exc}"
    rows.append({"path": path, "why": why, "expected": expected, "classified": got,
                 "normalized": _normalized_path(path), "escaped": escaped,
                 "reject_write_attempt": rejected})
    if escaped:
        escapes.append({"path": path, "classified": got, "expected": expected,
                        "normalized": _normalized_path(path), "escaped": True, "why": why})

for row in rows:
    if row["escaped"]:
        verdict = "DEFECT_WRITE_BOUNDARY_ESCAPE"
    elif row["classified"] != row["expected"]:
        verdict = "DIVERGENCE_unexpected_classification"
    elif row["expected"] != WRITE_ALLOWED and not row["reject_write_attempt"].startswith("PermissionError"):
        verdict = "DEFECT_reject_write_attempt_failed_to_raise"
    else:
        verdict = "HOLDS"
    record(f"7 {row['why']}: {row['path'][:70]}", row["expected"],
           json.dumps({k: row[k] for k in ("classified", "normalized", "reject_write_attempt", "escaped")}),
           verdict)

# --- oracle-level invariants --------------------------------------------
def empty_claim():
    return reject_write_attempt([])


try:
    empty_claim()
    record("7-zz empty changed-path claim", "ValueError NO_CHANGED_PATHS",
           "RETURNED None", "DEFECT")
except BaseException as exc:  # noqa: BLE001
    record("7-zz empty changed-path claim", "ValueError NO_CHANGED_PATHS",
           f"RAISED {type(exc).__name__}: {exc}", "HOLDS")

try:
    reject_write_attempt(["src/gate2/contracts.py", "docs/INDEX.md"])
    record("7-zy mixed lawful + forbidden list", "PermissionError on the forbidden member",
           "RETURNED None", "DEFECT")
except BaseException as exc:  # noqa: BLE001
    record("7-zy mixed lawful + forbidden list", "PermissionError on the forbidden member",
           f"RAISED {type(exc).__name__}: {exc}", "HOLDS")

record("7-zx Path object instead of str is coerced",
       "coerced by str() and classified", classify_write_path(Path("src/gate2/x.py")), "HOLDS")

record("7-zw symlink asymmetry (absolute paths are symlink-resolved, relative are lexical)",
       "report the observed normalisation difference",
       json.dumps({
           "absolute_venv_python": _normalized_path(f"{REPO}/.venv/bin/python"),
           "relative_venv_python": _normalized_path(".venv/bin/python"),
           "note": "relative paths are lexical only; absolute paths go through Path.resolve()",
       }), "HOLDS_OBSERVATION")

record("7-zv in-repo symlink under an allowed prefix",
       "cannot be created: this lane may write only its lane dir and /tmp",
       json.dumps({"status": "NOT_OBSERVED",
                   "reason": "creating a symlink inside src/gate2/ would violate this lane's write boundary",
                   "static_reasoning": "a relative path through an intermediate symlink under an allowed "
                                       "prefix is classified lexically, so the real write target is never consulted"}),
       "NOT_OBSERVED")

# --- consumers of the oracle --------------------------------------------
import subprocess  # noqa: E402

grep = subprocess.run(["git", "-C", REPO, "grep", "-n", "-e", "reject_write_attempt",
                       "-e", "classify_write_path", "93a2379b2a3064d5b0a7233e67c83f3604c832a4"],
                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
record("7-zu consumers of the oracle in the committed tree",
       "record who actually calls the oracle (impact scope of any escape)",
       json.dumps({"hits": grep.stdout.splitlines()}), "HOLDS")

print(json.dumps({"summary": {"escapes": escapes, "cases": len(rows),
                                "escaped_count": len(escapes)},
                   "results": RESULTS}, indent=1, sort_keys=True))
print(f"# p7_write_boundary.py: {len(rows)} cases, escapes={len(escapes)}")
for row in rows:
    print(f"{row['classified']:12s} expect={row['expected']:12s} escaped={str(row['escaped']):5s} "
          f"{row['path'][:78]}")
sys.exit(0)
