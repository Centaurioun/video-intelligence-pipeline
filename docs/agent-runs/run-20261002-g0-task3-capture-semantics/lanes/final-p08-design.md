# FINAL-P08-DESIGN — byte-identical replacement boundary matrix

- Run/lane: `run-20261002-g0-task3-capture-semantics` / `FINAL-P08-DESIGN`
- Mode: `READ_ONLY` design/review; repository mutation: **NO** (memo only)
- Preflight tuple: repo root `/Users/yusuf/.codex/worktrees/g0-task3-final-p08-design-20261002/video-intelligence-pipeline`; exact worktree same; branch `agent/run-20261002-g0-task3-capture-semantics/final-p08-design`; base/head `bc9fe4b88e90b9a02b31aaf1b7919673352a8965`; write mode `REVIEW_ONLY`; sole allowed write path `docs/agent-runs/run-20261002-g0-task3-capture-semantics/lanes/final-p08-design.md`. All tuple fields matched before inspection.
- Candidate inspected: `820fbd8714d78859831a87a7ea930dd87c38fce5`.

## Finding

The candidate has `test_capture_byte_identical_replacement_refuses` over the nine required objects at capture entry, with same-type copied replacements. It also has a two-phase namespace test for detach-only changes, but that test does not install a copied replacement. Thus the behaviors exist separately; the missing efficacy coverage is the cross-product of byte-identical replacement × both timing boundaries. The implementation appears to perform the expected origin binding checks (`_validate_origin_graph` checks each retained descriptor identity and each current parent-relative binding), so this is a regression/efficacy extension absent evidence of a product gap.

Relevant lifecycle: `capture_signed_image_projection_source` calls boundary `_begin_capture`, obtains its retained session, enters its operation lock, validates graph, reads executable / plist / resources using retained file descriptors, validates graph, extracts fields, validates graph again, then calls `_publish_capture` and releases the origin graph. No sleep or scheduler timing is needed.

## Deterministic test design

Extend the existing P08 parametrization to 18 cases: `phase ∈ {before_read, before_publish}` × `edge ∈ {build, generation, application, Contents, MacOS, _CodeSignature, executable, info_plist, code_resources}`. Keep the existing synthetic registered-bundle fixture. Define `edge_paths` from the fixture’s root and registered generation/application context, as the current helper does.

For each case, retain the original path object by renaming it to a sibling such as `<name>.task3-origin`, then install a recursive/file copy at the original path using `copytree(..., copy_function=copy2)` for directories and `copy2` for files. Preserve the original descriptors already acquired at registration; do not re-register, reopen, or reacquire them. Directory copies include their descendants, so replacing `Contents`, `MacOS`, or `_CodeSignature` also gives the namespace a byte-identical copied subtree. In the `generation` row specifically, assert the replacement is an ordinary directory (`lstat`/`S_ISDIR`, not symlink) before capture; this is the generation-2 ordinary-directory replacement case. The `build` row likewise uses an ordinary directory.

- `before_read`: monkeypatch the projection module’s boundary `_begin_capture` with a wrapper that first calls the original `_begin_capture(application)`, then installs the copy at the selected edge, and returns the same binding. This deterministically replaces the name after obtaining the registered session but before capture’s first `_validate_origin_graph` and before any physical-input read.
- `before_publish`: monkeypatch boundary `_publish_capture` with a wrapper that installs the copy immediately before delegating to the original `_publish_capture(binding, fields)`. This hook is reached after all three physical inputs have been read and parsed and after the last pre-publication graph validation, but before publication is accepted. The held originals remain open throughout.

The test should snapshot the role and full origin descriptor sets before triggering capture. To establish that replacement did not merely make the original descriptors unavailable, after the hook and before the expected refusal, assert `fstat(fd)` succeeds for every retained descriptor and matches its recorded `(device, inode, file type)` identity; for each of the three physical-file descriptors, additionally use `pread(fd, 1, 0)` and compare to the original retained object’s first byte (or assert expected nonempty byte) without changing its file offset. The test hook can perform these checks immediately after namespace replacement; it must not mask capture’s own reads.

## Required terminal assertions

For all 18 rows:

1. Capture raises `EvidenceDagError` and the exact registered binding reaches `REFUSED`.
2. Replacement object still exists at the original namespace path and has the expected type; for regular files (and copied trees if desired) verify equality to the saved original by a deterministic recursive relative-path/type/bytes comparison or a digest manifest prepared before replacement. Do not rely on mtime equality alone.
3. The original descriptor checks above succeeded while the copied replacement was installed, proving retained origins were still available/readable.
4. Every acquired origin FD is in `closed_origin_fds`, and `fstat` on each after terminal handling raises `OSError` (or use the fixture’s equivalent closure trace). No capture result is published.
5. For `before_read`, assert the physical read trace is empty. For `before_publish`, assert all physical reads, if traced, used only the registered physical descriptors and that capture refused after the copy hook ran.
6. No sleeps, polling, threads, or filesystem race assumptions occur.

## Why this isolates descriptor-origin identity

A same-type copied object with identical bytes at the same path preserves availability, type, and content; copying metadata may also preserve timestamps. The original descriptor remains live and readable, while the path now names a different inode. Consequently the failure cannot be attributed to missing files, symlink/type rejection, changed bytes, path mismatch, or a descriptor that was merely detached/closed. The test specifically requires refusal when the current namespace binding no longer names the registration-origin object. Running at both boundaries proves this invariant before source reads and again at the final publication boundary, including the generation directory replacement using an ordinary copied directory.

## Scope disposition

Design only. No product/test changes made. Candidate `verification.json` and `refusal-red-green.json` report current P08 as nine GREEN regression cases and P12 detach-only coverage at two phases; they do not report the combined 18-case matrix. Recommend implementing this as an additive regression test under the already-authorized P08 test path if the owner’s active implementation lane asks for the design to be applied. Do not infer a product defect from the coverage gap alone.
