# Lane: implementation-contract

## Run/lane tuple

- run_id: `run-20260913-gate0-prereq-preflight`
- lane_id: `implementation-contract`
- base_sha: `5ff21c8b68ce8af3e181656d3df77c24795e6e3d`
- task: review-only, non-media verification of Gate-0 CLI/config/schema/verifier/sandbox/network-deny/source-PTS/decoder paths and exact v1.1.1 evaluate/repeat CLI contracts
- effective_model: `gpt-5.6-luna`
- reasoning_effort: `medium`
- write_mode: memo-only; no production/runtime changes
- read_scope: repository docs, configuration, schemas, verifier/launcher/source-PTS/decoder implementation and synthetic fixtures only
- prohibited_scope: protected/archive media, corpus discovery, network/provider calls, downloads/installs, inference, scored or repeat experiment execution

## Evidence

Inspection was limited to tracked repository documents, configuration, schemas,
source contracts, tests, and synthetic/golden metadata. No protected/archive
path was opened or searched; no network, install, model load, inference, or
experiment command was run.

### Contract and implementation surface

- `docs/INDEX.md` directs the v1.1 spec, v1.1.1 erratum, normalization review,
  and frozen experiment contract as the governing reading order.
- `docs/implementation-spec-v1.1.1-erratum.md` provides the exact T08
  evaluation command:

  `python -m gate0.cli evaluate --run <run-dir> --config config/gate0/default.json --input-root <input-root> --output-root <output-root> --run-id <id> --review-input <path>`

  It requires one local regular `--review-input` under the configured
  authorized root; malformed/extra/invalid structural options are exit 30 and
  a policy denial after structural validation is exit 20.
- The same erratum provides the exact repeat command:

  `python -m gate0.cli repeat --run <reported-run-dir> --config config/gate0/default.json --input-root <input-root> --output-root <output-root> --run-id <id> --mode frozen-index|full-pipeline --predecessor-run-id <id> --frozen-input-digest <64-hex-digest>`

  `--mode`, `--predecessor-run-id`, and `--frozen-input-digest` are required
  once; reviewer/stage/label/gold/output-file options are forbidden. Illegal
  predecessor/mode/run/digest bindings are exit 20; missing/extra/malformed
  options are exit 40; a valid same-terminal digest returns the prior
  comparison without a duplicate attempt.
- The frozen contract requires fixed four-second half-open windows, 2 FPS
  target offsets (`0.0, 0.5, 1.0, ...`), first decoded presentation frame at
  or after each target, source-native PTS/time-base evidence, and explicit
  duplicate/missing coverage. It forbids FPS-derived frame selection.

### What is present and safely verifiable

- `config/gate0/default.json` is present and loadable. It binds local-only
  operation, `/usr/bin/python3.11` / Python `3.11.9`, `requirements/gate0.lock`,
  `ffmpeg`, `ffprobe`, BLAS thread count 1, the 13-artifact policy, and
  sandbox flags `clearenv=true`, `net_unshared=true`, and
  `child_network_sentinel=true`. Model identity is explicitly
  `NOT_OBSERVED`, dimension is `0`, and processor/egress/sandbox digests are
  zero placeholders.
- `requirements/gate0.lock` contains only `pytest==8.3.3` and has a trailing
  LF. No lock satisfaction was claimed from this inspection.
- `schemas/gate0/registry.json` and the 13 schema files are present. The
  executable structural verifier checks exact artifact count and schema file
  presence.
- `src/gate0/config.py`, `src/gate0/contracts/types.py`,
  `src/gate0/contracts/validator.py`, `src/gate0/canonical_json.py`, and
  `src/gate0/identity.py` provide config, identity, canonicalization, and
  cross-artifact contract scaffolding. The validator includes the v1.1.1
  discovery-policy single-FK/cardinality checks and operation-purpose mapping.
- Safe commands run from this lane:
  - `python3 scripts/verify-gate0.py --schemas` → `schemas=PASS` (exit 0).
  - `python3 scripts/verify-gate0.py --artifact-count 13` →
    `artifact_count=13` (exit 0).
  - `python3 scripts/verify-gate0.py --config --digests` → exit 0,
    `config_digest=13c8dd57782fe0587861842d6f3dd85c131d2a12f99bec2ff745e7e2ecec1de6`,
    `dependency_lock_digest=bfe36fb15e17f245e9cd8f133e25d6939546c63d0ded7d11868b26bbd3c2e9ec`,
    `python_version=3.11.9`, and `runtime_feasibility=NOT_OBSERVED`.
  - `git diff --check` → exit 0.

### Missing or unobservable implementation paths

The following expected paths do not exist at this base SHA:

`scripts/gate0-run.sh`, `src/gate0/cli.py`, `src/gate0/stages/`,
`src/gate0/policy.py`, `src/gate0/inventory.py`, `src/gate0/sampling.py`,
`src/gate0/decoder.py`, `src/gate0/sandbox.py`, and
`docs/gate0/implementation-receipt.md`.

Therefore the following are not executable/observed and cannot be promoted
from contract text or config placeholders:

- Gate-0 CLI presence and evaluate/repeat dispatch: **BLOCKED_PREREQUISITE**.
- Deterministic T00–T11 stage wiring: **BLOCKED_PREREQUISITE**.
- Actual bwrap launcher, child Python boundary, read-only/output-only mount
  policy, clear environment, network-deny behavior, or child-network sentinel:
  **BLOCKED_PREREQUISITE** (configuration flags are only `MATCHED` contract
  evidence, not host enforcement).
- Source-native ffprobe/decode/PTS/time-base path: **BLOCKED_PREREQUISITE**;
  only the frozen contract/config names `ffprobe` and `ffmpeg` and schema
  fields exist. No source media was probed.
- Verifier wiring beyond structural config/schema/artifact-count checks:
  **NOT_OBSERVED**. `scripts/verify-gate0.py` identifies itself as a minimal
  T00 bootstrap and its `--foreign-keys` option reports only
  `foreign_keys=PASS (structural gate)`; it does not validate a real artifact
  set.
- The repository unit suite could not be run because the already-present
  interpreter selected `pytest` module resolution at
  `/opt/homebrew/opt/python@3.14/bin/python3.14` and reported
  `No module named pytest` (exit 1). No installation was attempted.

### Exact lane conclusion

This lane finds a **contract/config/schema scaffold with no Gate-0 runtime
implementation or executable launcher at the reviewed SHA**. The v1.1.1
evaluate/repeat strings are authoritative documentation only; invoking them
would be an unauthorized/nonexistent runtime action during this preflight.
The missing implementation paths are a genuine prerequisite blocker for any
future activation, independent of the separate host, model, corpus, policy,
reviewer, and resource prerequisites. No authority-bearing plan or Goal was
modified by this lane.

## Handoff

- status: `REVIEW_ONLY_FINDINGS_RECORDED`
- branch/worktree: isolated lane at base `5ff21c8b68ce8af3e181656d3df77c24795e6e3d`
- changed path: this memo only
- verdict: `BLOCKED_PREREQUISITE` for executable CLI/stage/PTS/sandbox paths;
  schema/config structural checks are locally `READY` for synthetic claim only
- blockers: runtime implementation and launcher paths absent; pytest dependency
  unavailable to current existing interpreter; no runtime or real-host evidence
- prohibited actions: none performed
