"""Task 4 — mode-sensitive executed-source identity and safe-path hardening.

Revision-9 plan, Task 4 Step 1.

The executed-source identity records *which bytes actually ran*: the closed
module scope for the mode, each module's path and content digest, the repository
revision and dirty state, the interpreter identity and import path, and the
pinned third-party lock.  The network-only scope must exclude every Stage-A-only
module, and a CWD-shadowed ``gate0`` package must never be able to substitute a
governed module.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from gate0.feasibility.macos_stage_b_source_identity import (
    GOVERNED_MODULE_NAMESPACE,
    SANDBOX_KNOWN_MODULES,
    SANDBOX_STAGE_A_MODULES,
    compute_source_identity,
    identity_problems,
    required_scope,
    source_identity_digest,
)

REPO = Path(__file__).resolve().parents[3]


def test_governed_namespace_policy_is_explicit():
    assert GOVERNED_MODULE_NAMESPACE == "gate0."
    assert "gate0.feasibility.macos_stage_b_worker" in SANDBOX_KNOWN_MODULES


def test_network_only_scope_excludes_stage_a_modules():
    net = required_scope("STAGE_B_NETWORK_EVIDENCE_ONLY")
    full = required_scope("STAGE_A_AND_STAGE_B")
    assert not (net & SANDBOX_STAGE_A_MODULES)
    assert SANDBOX_STAGE_A_MODULES <= full


def test_identity_records_every_required_binding():
    ident = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    for key in ("source_schema", "module_scope_id", "repo_root", "modules", "unexpected_modules",
                "source_digest", "git_commit_sha", "git_dirty_in_scope",
                "python_implementation", "python_version", "python_executable", "sys_path",
                "pythonpath_entries", "pycache_present", "third_party_in_scope", "third_party_lock"):
        assert key in ident, key
    assert ident["source_digest"].startswith("sha256:")


def test_digest_is_stable_and_content_sensitive():
    a = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    b = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    assert source_identity_digest(a) == source_identity_digest(b)
    t = json.loads(json.dumps(a)); t["modules"][0]["sha256"] = "0" * 64
    assert source_identity_digest(t) != source_identity_digest(a)


def test_identity_problems_flags_divergence():
    a = compute_source_identity(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    b = json.loads(json.dumps(a)); b["modules"] = b["modules"][:-1]
    assert "MODULE_SET_DIVERGENCE" in identity_problems(a, expected=b)


def test_network_only_worker_path_does_not_load_stage_a():
    code = ("import json,sys;"
            "from gate0.feasibility.macos_stage_b_worker import MAIN_IMPORT_PROBE;"
            "MAIN_IMPORT_PROBE();"
            "print(json.dumps(sorted(m for m in sys.modules if m.startswith('gate0.'))))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO,
                         env={**os.environ, "PYTHONPATH": "src"}).stdout
    assert "gate0.feasibility.macos_stage_a" not in json.loads(out)


def test_cwd_shadowing_cannot_substitute_a_governed_module(tmp_path):
    (tmp_path / "gate0").mkdir()
    (tmp_path / "gate0" / "__init__.py").write_text("raise SystemExit('SHADOWED')\n")
    proc = subprocess.run([sys.executable, "-P", "-c", "import gate0.feasibility.macos_stage_b_network"],
                          cwd=tmp_path, capture_output=True, text=True,
                          env={**os.environ, "PYTHONPATH": str(REPO / "src"), "PYTHONSAFEPATH": "1"})
    assert "SHADOWED" not in proc.stdout + proc.stderr
