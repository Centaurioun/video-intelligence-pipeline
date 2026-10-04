# H3-E05 Scoped Locator Successor Core v1.0.1 Preparation Plan

> **For agentic workers:** This plan prepares a frozen contract only. It does not authorize H3-E05 product implementation.

**Goal:** Prepare immutable successor prompt core `h3-e05-core-v1.0.1` that adds the scoped locator source-observation contract and a same-digest-byte verifier invariant while preserving the v1.0.0 contract.

**Architecture:** Copy the accepted v1.0.0 contract into a new version directory and apply only the requested scoped addition to its Markdown and JSON mirror. Keep Atlas, controller state, overlays, product code, and tests unchanged; validate the new metadata and exact core digest, then obtain an independent read-only review.

**Tech Stack:** Markdown, JSON, repository prompt-packet JSON Schema, SHA-256, Git.

**Spec:** `.orchestration/remaining-work/prompts/H3-E05/core.md` and accepted audit `docs/agent-runs/run-20261004-h3-e05-qc-receipt-prebuild-audit/audit.md`.

## Global Constraints

- Preserve `h3-e05-core-v1.0.0` byte-for-byte at SHA-256 `ab7bedbb7b5803a0e51692d8bb0040100a73ecb18395e832de361c52a7ec2d29`.
- New version: `h3-e05-core-v1.0.1`; add consumed contract `locator_source_observation_semantics_v1` with fingerprint `8dcbaaff709457652c9bc46ccf627f3854ae4f66`.
- The verifier hashes and probes the same protected/private snapshot or equivalent mutation-protected byte source; separate opens of a mutable external locator do not establish technical `MEASURED` authority.
- Preserve technical QC `MEASURED`, human `ACCEPT` as `EDITORIAL_INFERENCE`, visual/audio `NOT_OBSERVED` unless separately observed, same-attempt verifier/QC binding, exact digest bindings, non-production flags, canonical idempotence, and sealed replacement refusal.
- Do not change product implementation, Atlas, controller, launch overlay, or invent an E04 candidate; controller adoption remains gated on E04 build-green.
- Push only the named execution branch with a non-force fast-forward push after verification and a fresh fetch.

## Review Focus

- Locator mutation between producer receipt and verifier probe must fail closed unless exact digest-bound bytes are consumed.
- A hash-before-probe sequence on an external mutable path must never be described as same-byte proof.
- A stable descriptor without protection against in-place mutation is insufficient.
- Technical `PASS` must not imply editorial, visual, or audio suitability.
- The metadata and Markdown must agree on the single added consumed contract and adversarial oracle without changing other core semantics.

## File Structure

- `.orchestration/remaining-work/prompts/H3-E05/v1.0.1/core.md` — immutable human-readable successor core.
- `.orchestration/remaining-work/prompts/H3-E05/v1.0.1/core.json` — machine-readable mirror and digest binding.

## Tasks

### Task 1: Create the successor contract

**Files:** Create the two v1.0.1 core files above. Do not edit the v1.0.0 files.

- [ ] Copy v1.0.0 as the forward-only starting point.
- [ ] Set version to `h3-e05-core-v1.0.1` and add exactly the scoped locator contract fingerprint.
- [ ] Add the verifier invariant requiring digest and probe observations to consume the same protected/private byte source.
- [ ] Add the external-locator mutation oracle and fail-closed acceptance criterion.
- [ ] Keep every existing requirement and prohibition intact.

### Task 2: Validate the frozen core

**Files:** Read the new v1.0.1 files, prompt-packet schema, and v1.0.0 source files.

- [ ] Validate `core.json` against `schemas/orchestration/remaining-work-prompt-packet.schema.json`'s `prompt_core` definition.
- [ ] Compare all v1.0.0 semantics and confirm the only contract delta is the one scoped addition.
- [ ] Verify the Markdown/JSON mirror and SHA-256 references.
- [ ] Verify v1.0.0 immutability and run `git diff --check`.

### Task 3: Review and publish the preparation

**Files:** Final task receipt in the Codex handoff; no Atlas/controller state mutation.

- [ ] Request an independent read-only review against the exact base and candidate SHAs.
- [ ] Resolve any material review finding, then repeat the relevant verification.
- [ ] Fetch origin, confirm the named branch remains fast-forward pushable, commit only authorized preparation artifacts, push without force, and fetch/compare the resulting branch head.
- [ ] Return the `E05_SUCCESSOR_CORE_PREPARED` receipt; controller adoption remains the next action only after E04 is build-green.
