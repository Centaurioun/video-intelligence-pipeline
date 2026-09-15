"""Lane B probe: can the verifier's mandatory 'no other-gate imports' self-check be made
to report PASS while Gate-3 really does import another gate's implementation?

Runs against the materialised tree. Creates files under src/gate3/sub/ (a subpackage the guard
does not scan), observes the check, then removes them again.
"""
from __future__ import annotations

import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path("/tmp/certB/tree")
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from gate3.gate_guard import find_forbidden_gate_imports, gate_source_files
from gate3.verify import _check_gate_ownership, run_verification

OUT: dict = {}

OUT["baseline_offenders"] = find_forbidden_gate_imports(gate_source_files())
OUT["files_scanned"] = [p.name for p in gate_source_files()][:5] + ["..."]

sub = ROOT / "src" / "gate3" / "sub"
sub.mkdir(exist_ok=True)
(sub / "__init__.py").write_text("")
evil = sub / "evil.py"
evil.write_text("import gate1\n")           # a REAL import of another gate's implementation
leaky = ROOT / "src" / "gate3" / "leaky.py"
leaky.write_text("from gate3.sub import evil\n")

try:
    OUT["after_insert_offenders_from_globs"] = find_forbidden_gate_imports(gate_source_files())
    OUT["after_insert_offenders_if_evil_scanned"] = find_forbidden_gate_imports([evil])
    OUT["verifier_gate_ownership_check"] = _check_gate_ownership()
    rep = run_verification(evidence_dir=str(ROOT / "ev-bypass"))
    OUT["verifier_report_check_results"] = {c["check"]: c.get("result") for c in rep["checks"]}
    OUT["verifier_mandatory_passed"] = rep["mandatory_checks_passed"]
finally:
    shutil.rmtree(sub, ignore_errors=True)
    leaky.unlink(missing_ok=True)

# CWD sensitivity: with no src/gate3 under the CWD the scan is empty and reports PASS.
import os
os.chdir("/tmp/certB")
OUT["cwd"] = os.getcwd()
OUT["empty_scan_offenders"] = find_forbidden_gate_imports(gate_source_files())
OUT["empty_scan_gate_ownership_check"] = _check_gate_ownership()

print(json.dumps(OUT, indent=2, sort_keys=True))
pathlib.Path("/tmp/certB/bypass-out.json").write_text(json.dumps(OUT, indent=2, sort_keys=True))
