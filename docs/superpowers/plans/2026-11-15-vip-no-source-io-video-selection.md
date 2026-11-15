# VIP No-Source-I/O Video Selection Implementation Plan

> **For agentic workers:** Implement natively in the current isolated worktree; use TDD for each behavior. Steps use checkbox syntax for tracking.

**Goal:** Create and inspect a bounded deterministic source-selection proposal without source filesystem I/O.

**Architecture:** Add a pure `vip_fvs.source_selection` API for ordered per-entry root/relative-pair validation, canonical proposal identity, atomic output, and strict reload. Add one `source-select` CLI command with repeatable `--source ROOT RELATIVE` pairs that dispatches before synthetic admission preflight; repeated roots use the same pair logic. Keep indexing and manifest contracts unchanged.

**Tech Stack:** Python standard library, existing `gate0.canonical_json.canonical_bytes`, pytest.

**Spec:** `docs/superpowers/specs/2026-11-15-vip-no-source-io-video-selection-design.md`

## Global Constraints

- Never stat, resolve, enumerate, hash, open, probe, decode, or follow a selected source.
- Preserve every per-entry root and relative-locator string and selection order exactly; allow a root to recur across entries.
- Emit proposal-only IDs and `UNVERIFIED_SELECTION_PROPOSAL`; do not create authorization, inventory, or source identity claims.
- Cap entries at 128; root and each relative locator at 4,096 UTF-8 bytes; canonical artifact at 1 MiB.
- Require an explicit output destination and refuse lexical collisions/existing destination without inspecting source paths.
- Preserve existing synthetic-only `index-multi`, query, and SigLIP model-space contracts.

## Review Focus

- CLI admission preflight must not run for `source-select`; test it with a sentinel that fails if called.
- Source I/O guards must include metadata, path resolution, directory enumeration, open, and byte reads.
- Duplicate locator pairs must be refused without reordering or deduplication.
- Atomic exclusive publication must not read/overwrite an existing output, follow symlinked output ancestors, accept a replaceable shared output parent, or leave a partial destination.
- A proposal file must fail existing multi-source manifest validation and never carry authenticated identity fields.

---

### Task 1: Pure proposal model and persistence

**Files:**
- Create: `src/vip_fvs/source_selection.py`
- Create: `tests/vip_fvs/unit/test_source_selection.py`

**Interfaces:**
- `build_selection_proposal(sources: Sequence[tuple[str, str]]) -> SelectionProposal`
- `save_selection_proposal(proposal: SelectionProposal, destination: str | Path) -> None`
- `load_selection_proposal(source: str | Path) -> SelectionProposal`
- Proposal JSON includes ordered entries, each with its own exact `root` and `relative_locator`, ordinal-namespaced proposal IDs, status, authority boundary, digest, and schema version.

- [x] **Step 1: Write failing tests** for deterministic three-pair identity/order, repeated shared-root acceptance, exact duplicate-pair refusal, malformed/absolute/traversal/scheme locators, bounds, source/output lexical collision, and source-I/O guards. Add save/load canonical round-trip and tamper/duplicate-key refusal cases.
- [x] **Step 2: Run the new tests** and confirm failures are due to the missing API or violated behavior.
- [x] **Step 3: Implement the pure module** using string-only lexical validation; use `canonical_bytes`; atomically publish with a private same-directory temp file and exclusive link, never reading an existing destination.
- [x] **Step 4: Re-run the module tests**; require all pass and verify temp cleanup on write failures, including symlinked and replaceable output-parent refusals.
- [ ] **Step 5: Commit the model/persistence change.**

### Task 2: Operator CLI

**Files:**
- Modify: `src/vip_fvs/cli.py` (`_parser()` registration and `main()` early dispatch/error mapping)
- Create: `tests/vip_fvs/integration/test_source_selection_cli.py`
- Reuse: `src/vip_fvs/source_selection.py`

**Interfaces:**
- `python -m vip_fvs.cli source-select --source ROOT RELATIVE --source ROOT RELATIVE --output PROPOSAL`
- Output JSON reports proposal status, digest, count, and next required authority stage; it does not echo source locators.

- [x] **Step 1: Write failing CLI tests** for argument order, output artifact inspection, nonexistent sources, status summary, and proof `_load_cli_synthetic_preflight()` is never called.
- [x] **Step 2: Run those tests** and confirm the command is not registered/dispatch-safe yet.
- [x] **Step 3: Add the parser and early dispatch** before synthetic preflight; map errors to stable safe CLI codes.
- [x] **Step 4: Run CLI tests** including a fresh `python -m vip_fvs.cli` process with generated string locators only.
- [ ] **Step 5: Commit the CLI change.**

### Task 3: Integration and final verification

**Files:**
- Modify only if a verified regression requires it; otherwise no additional source files.
- Reuse existing product tests under `tests/vip_fvs/integration/` and `tests/vip_fvs/adversarial/`.

- [x] **Step 1: Add a refusal test** showing a saved proposal is rejected by `load_multi_source_manifest()` and is not a `MultiSourceManifest`.
- [x] **Step 2: Run focused proposal, CLI, existing multi-video, product-index/query, and SigLIP1/SigLIP2 compatibility tests.**
- [ ] **Step 3: Run applicable broader suites, workspace verifier, local secret check, `trail check`, CodeScene, and GitHub CI on the exact candidate SHA.**
- [ ] **Step 4: Obtain independent review** focused on no-source-I/O, lexical identity, output safety, and authority separation; resolve valid findings with tests.
- [ ] **Step 5: Push normally and open one PR targeting `main`; verify exact remote SHA and leave it unmerged.**
