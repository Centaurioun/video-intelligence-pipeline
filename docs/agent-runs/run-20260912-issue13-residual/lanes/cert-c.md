# Issue 13 certification lane CERT-C

- **Run/lane:** `run-20260912-issue13-residual / cert-c`
- **Branch:** `agent/run-20260912-issue13-residual/cert-c`
- **Certification base:** `808794d549c28cb08e8cd1b127dd45bf97ce1f9c`
- **Scope:** policy/security, no-egress, source preservation, and forbidden-side-effect review.
- **Disposition:** `PASS` for this lane; no in-scope implementation blocker found.

## Evidence

1. `python3 scripts/verify-gate0.py --deny-network --no-provider --secrets --redaction --prohibited-artifacts --synthetic-only` passed all six requested checks.
2. `python3 scripts/verify-gate0.py --config --digests --schemas --artifact-count 13` passed config/digest loading, schemas, and exact artifact count.
3. A direct `EgressGuard` probe produced `DENY/BLOCKED`, `transmitted_bytes=0`, and `payload=None` for a credential-bearing destination; destination redaction behavior is retained.
4. `observe_sandbox()` with unavailable bwrap/interpreter returned `(None, SANDBOX_ATTESTATION)`, confirming unavailable host capability remains fail-closed rather than falling back.
5. `python3 -m compileall -q src/gate0` passed.
6. Static provider scan found no provider/network call surface outside the intentional sentinel URL literals in `launcher_attestation.py`; the verifier's `--no-provider` check also passed.
7. Forbidden runtime artifact directories `models/`, `vectors/`, `indexes/`, and `runtime_artifacts/` are absent.
8. `git diff --name-status 808794d549c28cb08e8cd1b127dd45bf97ce1f9c -- src external reference-pack prototypes` produced no changes. No third-party source or source media was modified in the certification cone. `git ls-files` found no tracked credential environment file.
9. The launcher contract is literal and deny-by-default: `/usr/bin/bwrap`, `--die-with-parent`, `--unshare-net`, `--clearenv`, read-only repository/input mounts, output-only writable mount, and sentinel propagation are all present and checked by the verifier.
10. Inventory publication is staged/atomic and preserves source custody metadata; failure rollback is scoped to derived output artifacts. No source deletion or automatic source demotion path was found.

## Verification limitations / NOT_OBSERVED

- `pytest` and `python3 -m pytest` are unavailable on this host (`No module named pytest`); the full test count is therefore not freshly measured in this lane.
- `./scripts/verify-workspace.sh` is not green in this isolated branch because it requires canonical `main`, the local reference-pack check reports 132 absent external checkout files, and the ignored prototype `.env.local` is absent. These are environment/repository-state observations outside CERT-C implementation scope, not security findings.
- Actual Linux `/usr/bin/bwrap` + `/usr/bin/python3.11` child execution remains `NOT_OBSERVED`; fail-closed behavior was directly observed for missing binaries.

