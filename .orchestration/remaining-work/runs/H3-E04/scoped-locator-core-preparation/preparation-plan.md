# H3-E04 v1.0.1 Frozen-Core Preparation Plan

**Goal:** Prepare a forward-only frozen-core successor that preserves v1.0.0 and makes the scoped locator's consumed-byte authority explicit.

**Architecture:** Copy the complete v1.0.0 Markdown contract into a versioned directory, change only its version and add the scoped contract/source-consumption rule plus adversarial oracle. Regenerate matching frozen-core metadata from the exact Markdown digest. Record collision, dependency, and verification evidence under the task run directory.

**Tech Stack:** Markdown, JSON, SHA-256, repository schema/verifier scripts.

**Spec:** User task `H3-E04-SCOPED-LOCATOR-SUCCESSOR-CORE-PREPARATION`; historical core `.orchestration/remaining-work/prompts/H3-E04/core.md`; scoped locator contract Git blob `8dcbaaff709457652c9bc46ccf627f3854ae4f66`.

## Global Constraints

- Preserve `.orchestration/remaining-work/prompts/H3-E04/core.md` byte-identically.
- Create only `.orchestration/remaining-work/prompts/H3-E04/v1.0.1/core.md`, `core.json`, and evidence beneath `.orchestration/remaining-work/runs/H3-E04/scoped-locator-core-preparation/`.
- Preserve all existing E04 requirements and current product gaps as implementation obligations.
- Do not set an H3-E03 dependency head; it remains HARD_BUILD and unresolved.
- No product implementation, Atlas/controller/overlay edits, FFmpeg/ffprobe execution, or candidate generation.

## Review Focus

- A locator path hash must not be presented as proof of actual bytes consumed by ffprobe/ffmpeg.
- Snapshot language must not overclaim filesystem atomicity or claim a descriptor prevents in-place mutation.
- The scoped contract must be included with exact fingerprint.
- Existing E04 requirements and known product gaps must not be dropped or relabeled as new deltas.
- H3-E03 must remain unresolved, with no fabricated head.

## Tasks

1. Verify source core digest, version/path collision status, accepted audit SHA, and scoped contract blob. Record collision evidence.
2. Create the successor Markdown and JSON metadata; retain all existing content and add only the authorized delta.
3. Validate Markdown/JSON digest equality, JSON schema shape, required contract strings, unchanged v1.0.0, and absence of unauthorized path changes.
4. Request an independent adversarial review of the exact candidate and record its findings.
5. Commit the authorized files, fetch before push, non-force push the named branch, then verify local/remote equality and canonical-main observation.
