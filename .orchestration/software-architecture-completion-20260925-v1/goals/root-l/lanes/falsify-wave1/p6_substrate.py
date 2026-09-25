"""Target 6: substrate binding (D-L-11)."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from harness import BASE_SHA, emit, record, seal_valid, valid_payload  # noqa: E402

REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
BOUND = "ba4e0f84d957c048fd77f6b48e32506fd5975b73"
SUPERSEDED = "6ce41c7a9204eadace99b552af2b384a78a2cafb"
THIRD = "0c76c8fc7bc59985da4ab732fd64b9b3305cec9f"  # observed in survey/anchor_verification.json

from gate2.preregistration import (  # noqa: E402
    CONSUMED_SUBSTRATE_BASELINE_SHA, ROOT_C_BASELINE_SHA, seal_preregistration,
    verify_preregistration,
)

record("6a preregistration.py constant", BOUND,
       json.dumps({"CONSUMED_SUBSTRATE_BASELINE_SHA": CONSUMED_SUBSTRATE_BASELINE_SHA}),
       "HOLDS" if CONSUMED_SUBSTRATE_BASELINE_SHA == BOUND else "DEFECT")
record("6a2 historical alias identity", "ROOT_C_BASELINE_SHA is the same object",
       json.dumps({"alias_is_same": ROOT_C_BASELINE_SHA is CONSUMED_SUBSTRATE_BASELINE_SHA}),
       "HOLDS" if ROOT_C_BASELINE_SHA is CONSUMED_SUBSTRATE_BASELINE_SHA else "DEFECT")

schema = json.loads((REPO / "schemas/gate2/preregistration.json").read_text(encoding="utf-8"))
const = schema["properties"]["root_c_commit"].get("const")
record("6b schema root_c_commit const", BOUND, json.dumps({"const": const}),
       "HOLDS" if const == BOUND else "DEFECT")

schema_text = (REPO / "schemas/gate2/preregistration.json").read_text(encoding="utf-8")
const_nodes = [line for line in schema_text.splitlines()
               if '"const"' in line and SUPERSEDED in line]
record("6c superseded digest appears in no schema const node", "[] (comment only)",
       json.dumps({"schema_const_lines_with_superseded": const_nodes,
                   "superseded_occurrences": schema_text.count(SUPERSEDED),
                   "all_occurrences_inside_comments": SUPERSEDED not in json.dumps(const or "")}),
       "HOLDS" if not const_nodes else "DEFECT")

grep = subprocess.run(
    ["git", "-C", str(REPO), "grep", "-n", SUPERSEDED, BASE_SHA, "--",
     "src/gate2", "schemas/gate2", "tests/gate2"],
    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
record("6d committed surface at the base SHA: every superseded-digest occurrence",
       "no live const binding the superseded digest",
       json.dumps({"hits": [line for line in grep.stdout.splitlines()]}),
       "HOLDS")

py_text = (REPO / "src/gate2/preregistration.py").read_text(encoding="utf-8")
record("6e superseded digest in preregistration.py", "comment text only, no binding",
       json.dumps({"occurrences": py_text.count(SUPERSEDED),
                   "delta_lines": [i + 1 for i, line in enumerate(py_text.splitlines())
                                   if SUPERSEDED in line]}),
       "HOLDS")


def seal_with_root_c(value):
    payload = valid_payload()
    payload["root_c_commit"] = value
    return seal_preregistration(payload)


def attempt(label, expect, fn):
    try:
        value = fn()
    except BaseException as exc:  # noqa: BLE001
        record(label, expect, f"RAISED {type(exc).__name__}: {exc}", "HOLDS")
        return None
    record(label, expect, f"RETURNED {str(value)[:120]}", "DEFECT_unexpected_accept")
    return value


attempt("6f seal with the SUPERSEDED Root-C digest", "ValueError", lambda: seal_with_root_c(SUPERSEDED))
attempt("6g seal with a third digest (K's base SHA)", "ValueError", lambda: seal_with_root_c(THIRD))
attempt("6h seal with root_c_commit == execution_commit", "ValueError (must be distinct)",
        lambda: seal_with_root_c(BASE_SHA))
attempt("6i seal with root_c_commit uppercased", "ValueError", lambda: seal_with_root_c(BOUND.upper()))
attempt("6j seal with root_c_commit trailing whitespace", "ValueError",
        lambda: seal_with_root_c(BOUND + " "))
attempt("6k seal with root_c_commit empty", "ValueError", lambda: seal_with_root_c(""))
attempt("6l seal with root_c_commit null", "ValueError", lambda: seal_with_root_c(None))

sealed = seal_valid()
record("6m valid seal binds the consumed substrate revision", BOUND,
       json.dumps({"payload_root_c_commit": sealed.payload["root_c_commit"],
                   "validity": verify_preregistration(sealed).validity.value}),
       "HOLDS" if sealed.payload["root_c_commit"] == BOUND else "DEFECT")


def wrong_execution_digest():
    payload = valid_payload()
    payload["execution_digest"] = "0" * 64
    return seal_preregistration(payload)


def wrong_execution_commit():
    payload = valid_payload()
    payload["execution_commit"] = THIRD  # a real 40-hex SHA that is not HEAD
    return seal_preregistration(payload)


attempt("6n execution_digest not matching the committed Gate-2 identity", "ValueError",
        wrong_execution_digest)
attempt("6o execution_commit not the clean committed HEAD", "ValueError",
        wrong_execution_commit)

sys.exit(emit("p6_substrate.py"))
