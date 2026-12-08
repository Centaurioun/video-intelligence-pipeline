# P4 R147 Independent Review

**Goal:** `VIP07-SUCCESSOR-20261208-R147`
**Lane:** `VIP07-P4-R147-REVIEW`
**Candidate:** `c83d64df758f2e282f296fbed31ef772ac4b9bcd`
**Tree:** `c6ef84472d3292db6265045dad6fd474015f9f33`
**Base:** `efc95e2f608eaf43fa55fdd27becffb712214ecd`
**Disposition:** `NEEDS_REVISION` — one scope finding; review is not acceptance.

## Finding

**R147-REV-01 — Medium: detached projection is wired through a helper used outside VideoBuildSpec identity construction.**

`_exact_object` now calls `_detached_json_object`, but `_exact_object` is also called by `append_video_window` for caller-supplied occurrence bindings (`video_persistence.py:856`). This makes the new recursive detachment/validation behavior apply to that append-time input path too, where the requested boundary was the validated `VideoBuildSpec` identity path. In particular, mapping implementations that previously failed when passed through canonical JSON serialization can now be accepted there. The changed behavior is observable beyond identity construction and is not covered by the new compatibility tests.

Keep the detached projection local to identity validation (or use a separate identity-only normalization helper) and preserve append-time acceptance behavior. Add a focused regression for append-time bindings if needed. No evidence indicates that existing authority comparison is bypassed: `append_video_window` still compares normalized bindings with the authorized expected bindings before writing.

## Matrix review

- **Mutable spec identity and bytes:** focused compatibility test confirms mutable and recursively immutable fixtures yield equal identities, equal expected-coverage digest, and byte-identical canonical expected-coverage serialization.
- **Nested immutable bindings:** accepted via `MappingProxyType`; test checks the original frozen input remains unchanged.
- **Invalid keys, unsupported values, non-finite values:** explicit new cases reject a non-string object key, `bytes`, and `NaN`. Existing `_require_i64` uses exact `int` type checks (therefore rejects `bool`); existing persistence test covers boolean rejection for SQLite integer validation. I found no coercion of scalar values in the detached projection.
- **Inventory and temporal authority:** explicit new tests retain `EXPECTED_OCCURRENCE_AUTHORIZATION_MISMATCH` and `TEMPORAL_BINDING_MISMATCH` refusals.
- **Serializer/schema/API scope:** canonical JSON serializer and schemas are unchanged. The helper wiring has the append-time scope expansion described above; no other global serializer change was found.

## Verification

- Focused compatibility plus independent golden identity check: **6 passed**.
- Feature-worktree verifier at candidate HEAD: **passed**, with optional external reference-pack source/map integrity skipped / not observed because external source checkouts are unavailable. Development source authorization reports `DISABLED_BY_OWNER`.
- `git diff --check` from exact base: **passed**.
- Changed-range high-confidence secret pattern scan: **no matches**.
- No source/test edits made by the reviewer. No composed R145+R147, media, provider, model, archive, production, or Gate verification performed.
