# Lane A4 — pilot authorization validation

## Identity and preflight

- Run: `run-20260921-local-semantic-real-pilot`
- Lane: `A4-authorization`
- Effective model/reasoning: `gpt-5.6-luna` / `medium` (Luna Medium)
- repository_root: `/Users/yusuf/Repos/video-intelligence-pipeline`
- worktree_path: `/private/tmp/vip-A4-authorization`
- branch: `agent/run-20260921-local-semantic-real-pilot/A4-authorization`
- base_sha: `c74a5206bb234b4168a4058d081a7d7bc6d827cf`
- head_sha (starting): `c74a5206bb234b4168a4058d081a7d7bc6d827cf`
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/A4-authorization.md`

The preflight is valid: the lane is isolated from canonical `main`, the worktree
is the assigned temporary lane, and the observed starting SHA equals the supplied
base SHA.

## Scope and files inspected

Inspected the tracked authorization implementation and exact owner artifact:

- `src/vip_fvs/pilot_authorization.py`
- `docs/authorizations/2026-09-21-kolaj-1-uzun-local-semantic-pilot.json`
- `src/vip_fvs/cli.py` (to confirm the model contract fields passed at the authorization boundary)
- `src/vip_fvs/coordinator.py` (to confirm authorization precedes runtime construction)

No source decode, model construction, model-session opening, embedding, index
mutation, or provider/network call was performed.

## Validation evidence

The exact JSON object was loaded with the tracked `load_pilot_authorization`
implementation and then checked with `require_pilot_authorization` against a
model-contract object carrying the authorization's root, revision, and weights
digest. The check completed with `AUTHORIZATION_VALID`.

Validated contract values:

- Source: `/Users/yusuf/Movies/kolaj-1-uzun.mp4`
- Source SHA-256: `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`
- Model root: `/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- Model revision: `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- Weights SHA-256: `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`
- Runtime root: `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv`
- Index root: `/Users/yusuf/.local/share/video-intelligence-pipeline/pilots/2026-09-21-kolaj-1-uzun/index`
- Output root: `/Users/yusuf/.local/share/video-intelligence-pipeline/pilots/2026-09-21-kolaj-1-uzun/output`
- Allowed stages: `decode`, `thumbnail`, `embed`, `index`, `query`, `refine`, `report`

Filesystem checks showed the source is a regular file, the model root and
runtime root exist, and the index/output roots are currently absent. Their
absence is expected before a pilot run; the authorization validator requires
path identity, not pre-created output directories. The independently computed
source digest matched the authorized digest. The independently checked model
weights file digest matched the authorized weights digest.

## Commands/checks

1. Loaded the module directly with Python 3.14 (avoiding package-wide imports so
   validation did not require or initialize the embedding runtime).
2. Called `load_pilot_authorization(...)` followed by
   `require_pilot_authorization(...)` with matching source/model/index/output
   values.
3. Ran `shasum -a 256 /Users/yusuf/Movies/kolaj-1-uzun.mp4`; observed the exact
   authorized source digest.
4. Ran a file-level SHA-256 check over the authorized model root; observed the
   exact authorized `model.safetensors` digest.
5. Inspected JSON key set and absolute-path/regular-file/directory predicates.

The package-level pytest path was not run because this lane environment does not
have the optional `persistent_local_index` package on `PYTHONPATH`; the direct
authorization module validation exercised the requested boundary without loading
that dependency or any model.

## Findings and disposition

- **PASS:** Exact ten-field schema is accepted; no extra or missing fields.
- **PASS:** Source path, source digest, model root, revision, weights digest,
  index root, and output root all match the owner artifact and the supplied
  contract.
- **PASS:** Required stages (`decode`, `embed`, `index`) are present and the
  stage list is duplicate-free.
- **PASS:** Validation hashes source bytes before any processing boundary and
  performs no decode or model load.
- **NOT_OBSERVED (expected pre-run state):** Index and output directories do not
  yet exist. This does not invalidate authorization; no pilot execution was
  authorized or attempted in this lane.

## Verdict

`PASS — owner authorization is internally valid and exactly binds the observed
local source/model contract plus the requested index/output roots; no processing
was executed.`

