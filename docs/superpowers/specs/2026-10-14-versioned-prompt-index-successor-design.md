# Versioned Remaining-Work Prompt Index Successor Design

## Status

Owner-authorized bounded implementation; independent design and candidate review required before publication. This design does not authorize task grants, task dispatch, or product/runtime work.

## Root cause

The current controller state already names a `prompt_index_ref`, but Remaining-Work launch preflight ignores it and reads `prompts/index.json` directly. That historical index binds E03 and E04 to older core bytes. The current E03 Atlas/core identity is `h3-e03-core-v1.0.1` (`9e71fa6ec1532eb1eb289f61f3421556d82c042cb7b0fab73702c378faabea6a`). The current E04 v1.0.1 core metadata claims version 1.0.1 while its Markdown heading says 1.0.0.

## Bounded resolution

1. Preserve `prompts/index.json` and all existing E03/E04 core files unchanged.
2. Add `prompts/index-successor-20261014-001.json`, retaining the v1 entry schema and all historical rows while aligning E03 with its current v1.0.1 bytes and E04 with a new v1.0.2 successor.
3. Create E04 v1.0.2 under a new versioned directory. Its only Markdown content change is the heading version correction; metadata records version `h3-e04-core-v1.0.2` and the exact new SHA-256. No product behavior, deliverable, authority, or write domain changes.
4. Point current controller state and the E04 Atlas prompt identity at the successor. Mark E04 `DIRTY_BY_CONTRACT_DELTA`, retaining its older candidate as history and preventing silent acceptance transfer. Keep E03's existing VERIFIED state because its current core bytes are unchanged and the successor index now matches them.
5. Make preflight load the configured index only after validating a normalized repository-relative JSON path under the prompt library, rejecting traversal, absolute paths, missing paths, symlinks, non-index repository paths, and untracked refs. Its existing exact core digest checks reject stale or mismatched index content.
6. Update the controller entrypoint and tests to read the configured reference. Preserve historical launch packs and their embedded snapshots.

## Failure handling and invariants

- Missing, malformed, escaping, or symlinked index references fail closed as `BLOCKED`.
- A valid path containing stale or mismatched core identities fails as `DIRTY_BY_CONTRACT_DELTA` through the existing digest predicate.
- The original index, old E04 core, prior Atlas candidate identity, reviews, and receipts remain unchanged.
- No B04 or A03 source path changes, no grants or leases are issued, and no task becomes READY through this change.

## Review and verification predicates

- Independent reviewer checks the exact base and staged tree, path scope, immutable historical artifacts, and fail-closed behavior.
- Both complete test modules pass; prompt-metadata verification passes; focused historical launch-pack validation confirms saved evidence remains immutable.
- Publication is non-force and only after a fetch confirms the destination branch is absent or fast-forwardable, workspace verification and secret audit pass, and fetch-back proves the published SHA/tree.

## Current synchronization constraint

Canonical main was fetched from GitHub at `1ae60a9b7f0860910b40780016b55ae4372ea874`. Local `main` is four commits behind and must remain untouched under the owner boundary. The isolated candidate is based on `d65f45623620754913ea6e9d8b14a4960a42df55`; there is no synchronized-main claim.
