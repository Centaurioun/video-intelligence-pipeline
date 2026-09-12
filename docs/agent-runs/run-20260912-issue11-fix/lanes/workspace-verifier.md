# Issue 11 verifier allowlist lane

## Run envelope

- run_id: `run-20260912-issue11-fix`
- lane_id: `workspace-verifier`
- branch: `agent/run-20260912-issue11-fix/workspace-verifier`
- base_sha: `5ea9b255ac278b3dc98b30efb4b50448bf2298bd`
- model/reasoning: `gpt-5.6-luna` / `medium`
- mode: `CANDIDATE_WRITE`
- exclusive paths: `scripts/verify-workspace.sh`, this memo

## Finding and fix

The historical source check rejected every file below `src/` except a file
named `README.md`. Issue #11 authorizes the local/synthetic Gate-0
implementation, whose production-code boundary is `src/gate0/`. The check was
updated to allow only `src/README.md` and the `src/gate0/` subtree, while
retaining a fail-closed rejection for any other `src` path. The failure message
now identifies the first unexpected path.

## Verification evidence

- `bash -n scripts/verify-workspace.sh` — PASS.
- `bash scripts/verify-workspace.sh` — source allowlist PASS and tracked-file
  secret scan PASS. The full command still exits nonzero for three unrelated
  lane/environment conditions: non-main branch, reference-pack source/map
  integrity, and absent prototype `.env.local`; these are pre-existing and
  outside this lane's exclusive paths.
- Isolated positive/negative harness using the same `find` predicates — PASS:
  `src/README.md` plus `src/gate0/allowed.py` accepted; `src/other/rejected.py`
  rejected.
- Explicit tracked-file high-confidence secret scan — PASS (no matches).
- `git diff --check` — PASS.

## Scope boundary

No source, test, fixture, schema, configuration, or external files were
changed. The untracked `.venv-gate0` pre-existed and was not modified.

## Disposition

Main-agent verification remains pending. Expected verdict after integration:
`INTEGRATED` if the canonical verifier and final checks accept this bounded
allowlist change.
