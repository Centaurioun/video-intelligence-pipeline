# P4 R147 build-spec compatibility receipt

**Goal:** `VIP07-SUCCESSOR-20261208-R147`
**Lane:** `VIP07-P4-P3-BUILD-SPEC-COMPAT-R147`
**Status:** `READY_FOR_R147_IMMUTABLE_BUILD_SPEC_COMPATIBILITY_ADJUDICATION`

## Candidate and ownership

- Base: `efc95e2f608eaf43fa55fdd27becffb712214ecd` (tree `9deef5232716f65c7722e27e9b15a40ff3059a1b`).
- Branch: `codex/vip07-p4-r147-build-spec-compat-20261208` in `/Users/yusuf/.codex/worktrees/31a9/video-intelligence-pipeline`.
- Controller reported the exact-base binding and base-signature verification before this write turn.
- Exclusive changed paths: `experiments/persistent_local_index/video_persistence.py`, `tests/vip_fvs/unit/test_video_build_spec_compatibility.py`, and this receipt.
- No public API, schema, global canonical JSON serializer, persistence schema, scorer, admission semantics, or R145-owned path changed.

## Change

`_exact_object` now validates build-spec content and creates a detached recursive projection using built-in dictionaries and arrays before canonical serialization. Mapping proxies and nested immutable occurrence bindings are accepted without changing their authority objects. Scalars are retained without coercion; the existing exact field checks, semantic validation, and canonical encoding remain in place.

## Verification

- TDD RED: the focused immutable-spec test failed at `_exact_object` because `json.dumps` rejected a nested `mappingproxy` with `CANONICAL_JSON_VALUE_INVALID`.
- Environment recovery: the shell had no `pytest` command and system Python had no pytest module. Reused the read-only project environment at `/Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv` (pytest 8.3.3, Python 3.13.18); no install or network activity. The initial environment-only failures were not counted as behavioral RED.
- GREEN: `PYTHONPATH=src:experiments:scripts /Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv/bin/pytest -q tests/vip_fvs/unit/test_video_build_spec_compatibility.py` — 5 passed.
- Identity compatibility: `PYTHONPATH=src:experiments:scripts /Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv/bin/pytest -q experiments/persistent_local_index/tests/test_video_persistence.py::test_synthetic_identity_and_manifest_match_independent_golden_digests` — 1 passed; frozen golden identity digests unchanged.
- Static: `git diff --check` and `PYTHONPATH=src:experiments:scripts /Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv/bin/python -m py_compile experiments/persistent_local_index/video_persistence.py tests/vip_fvs/unit/test_video_build_spec_compatibility.py` — passed.
- Workspace verifier: `scripts/verify-workspace.sh --feature-worktree --expected-head efc95e2f608eaf43fa55fdd27becffb712214ecd` — passed; one optional external reference-pack source/map integrity check was `SKIPPED / NOT_OBSERVED` because external source checkouts are unavailable in this isolated worktree. The verifier reports development source-authorization enforcement as `DISABLED_BY_OWNER`.
- Changed-range high-confidence secret scan from the exact base — no matches; the workspace verifier's staged-file secret scan also passed.
- Signed checkpoint and remote synchronization results are recorded in the terminal handoff after completion.

## Required cases covered

- Mutable and recursively immutable specs produce equal identities/digests and byte-identical canonical expected-coverage bytes.
- Nested immutable occurrence bindings are accepted, and the original immutable spec remains unchanged.
- Invalid JSON object keys, unsupported value types, and non-finite numbers are rejected.
- Altered inventory authority and altered temporal binding remain refused.

## Deferred verification boundary

The R145 loader/composed test paths were not edited. R145+R147 composed end-to-end verification remains reserved for a separate isolated verification branch after independent candidate adjudications, as directed. No media, provider, model, archive, production, or Gate work was performed.
