#!/usr/bin/env bash
# Gate-2 verifier.  Read-only: it runs the Gate-2 suite and the derived checks,
# and mutates nothing outside temporary directories.
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$REPO_ROOT"
failures=0

pass() { echo "PASS  $1"; }
fail() { echo "FAIL  $1"; failures=$((failures + 1)); }

echo "== Gate-2 test suite =="
if PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/gate2 -t . >/dev/null 2>&1; then
  pass "gate2 suite"
else
  fail "gate2 suite"
fi

echo "== Frozen shared contract (content digest) =="
contract_sha="$(python3 -c "import hashlib,sys;print(hashlib.sha256(open('docs/architecture/CANONICAL_CONTRACTS.md','rb').read()).hexdigest())")"
if [[ "$contract_sha" == "87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa" ]]; then
  pass "shared contract content digest unchanged"
else
  fail "shared contract content digest changed: $contract_sha"
fi

echo "== Gate-0 surface unchanged =="
surface_sha="$(PYTHONPATH=src python3 -c "import pathlib;from gate2.evidence import gate0_surface_digest;print(gate0_surface_digest(pathlib.Path('.')))")"
if [[ "$surface_sha" == "a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af" ]]; then
  pass "Gate-0 surface aggregate digest unchanged"
else
  fail "Gate-0 surface aggregate digest changed: $surface_sha"
fi

echo "== Mechanism-dependency scan (M2-6) =="
if grep -Eiq 'redis|kafka|qdrant|lance|sqlite|celery|rabbit|zmq|etcd|zookeeper|nats|diskcache|joblib' requirements/gate0.lock requirements/gate2.lock; then
  fail "a mechanism dependency appears in a Gate lock file"
else
  pass "no mechanism dependency in any Gate lock file"
fi

echo "== Gate-2 whole-scope egress and media scan (M2-7) =="
if PYTHONPATH=src python3 -c "
import pathlib, sys
from gate2.evidence import (scan_egress_surface, scan_media_surface,
                            egress_attestation_matches_scope)
root = pathlib.Path('.')
ok = (scan_egress_surface(root) and scan_media_surface(root)
      and egress_attestation_matches_scope(root))
sys.exit(0 if ok else 1)
"; then
  pass "no network or media access surface in the Gate-2 artifact scope, and the scope attestation matches"
else
  fail "a network or media access surface, or a stale egress attestation, exists in the Gate-2 artifact scope"
fi

echo "== Forbidden-claim scan (M3-8) =="
if grep -Eiqr 'service level|production target|availability target|\bp99\b|\bp95\b|production sla' config/gate2 schemas/gate2 docs/gates/gate2/receipts/m2-scaffolded-receipt.md docs/gates/gate2/receipts/m3-synthetic-ready-receipt.md; then
  fail "a forbidden production claim appears in a Gate-2 protocol/report artifact"
else
  pass "no forbidden production claim in Gate-2 protocol/report artifacts"
fi

echo "== M2/M3 maturity from derived evidence =="
maturity="$(PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m gate2.cli maturity 2>/dev/null | python3 -c "import json,sys;print(json.load(sys.stdin)['maturity'])" 2>/dev/null)"
if [[ "$maturity" == "M3_SYNTHETIC_READY" ]]; then
  pass "derived maturity is M3_SYNTHETIC_READY"
else
  fail "derived maturity is ${maturity:-<none>}, expected M3_SYNTHETIC_READY"
fi

if [[ $failures -gt 0 ]]; then
  echo "Gate-2 verification failed with $failures failure(s)." >&2
  exit 1
fi
echo "Gate-2 verification complete"
