# VIP No-Source-I/O Video Selection Design

**Status:** bounded implementation design for the Owner-requested synthetic-only selection milestone. This design grants no source-use permission.

## Goal and boundary

Let an operator record a bounded ordered list of literal local video locators in a deterministic `UNVERIFIED_SELECTION_PROPOSAL` without inspecting those sources. The proposal is a planning artifact only; it is not a `SourceBinding`, Gate-0 inventory, authorization, or `MultiSourceManifest`.

Proposal creation must not stat, test, resolve, enumerate, hash, open, probe, decode, or follow symlinks for any selected source. It may create and atomically publish the explicitly named output artifact. Any later discovery requires separately authenticated `DISCOVER` authority; this milestone does not implement or infer it.

## Approaches

1. **New pure proposal API plus `vip-fvs source-select` (selected).** A small `source_selection.py` owns lexical validation, canonical identity, atomic saving, and strict loading. The CLI bypasses synthetic admission preflight before handling this command. This keeps selection separate from provenance-backed indexing and is directly operator-usable.
2. **Extend `index-multi` to accept selected paths.** Rejected: that command consumes validated manifests and admission evidence; path selection would mix non-authoritative intent with inventory/processing and risk source I/O.
3. **Python API only.** Rejected: it would leave operators without the requested supported command and produce repeated caller-specific serialization.

## Interface and artifact

V1 accepts an ordered list of entries, each with its own absolute literal POSIX root and relative-locator string. The CLI shape is `source-select --source ROOT RELATIVE --source ROOT RELATIVE --output PROPOSAL`. Repeating the same root is supported and uses the same entry validation and identity path as any other pair; there is no separate shared-root implementation. The artifact stores each literal pair with an explicit ordinal. Exact duplicate pairs are rejected, never silently deduplicated. An entry is a proposal occurrence only; its ID is namespaced `proposal_occurrence_id` and derived from proposal digest plus ordinal. No authenticated occurrence, revision, or content ID is emitted.

The strict versioned JSON contains `UNVERIFIED_SELECTION_PROPOSAL`, `authority: NONE`, `source_observation: NOT_OBSERVED`, the next-discovery status, a deterministic proposal ID and SHA-256 digest, and ordered entries. The digest covers the schema/status/ordered literal root-relative pairs and no-authority markers; derived IDs are recomputed when loading. `gate0.canonical_json.canonical_bytes` provides canonical UTF-8 JSON. Loading rejects duplicate object keys, schema/field drift, noncanonical bytes, or a digest/ID mismatch.

Lexical validation preserves accepted strings exactly and performs no filesystem operation. Require a bounded non-empty list (maximum 128), a specific absolute local root for every entry, and normalized relative POSIX locators; reject NUL/control bytes, URI/drive forms, absolute relative-locators, empty/dot/dot-dot components, backslashes, and exact duplicate root/relative pairs. Symlink components are not followed and remain `NOT_OBSERVED`; existence, target identity, rights, and content remain unclaimed. Each root or locator is limited to 4,096 UTF-8 bytes; serialized proposal size is limited to 1 MiB.

The explicit output path and every proposed root must be lexically disjoint. Output parents are traversed one component at a time through directory descriptors with no-follow flags; symlinked ancestors are refused, so output setup cannot follow a lexical alias into a selected root. Missing output directories are created with mode `0700`; the final parent must be owned by the current user or root and must not be group/world-writable unless sticky-protected. Publication uses a private temporary file and an atomic exclusive link; an existing destination is refused without reading it. No path resolution or same-file check is performed on a proposed source. Loading reads only the explicitly named proposal artifact.

## CLI integration

Register `source-select` in `src/vip_fvs/cli.py`. Dispatch it before `_load_cli_synthetic_preflight()` so it cannot load admission artifacts or bind source paths. The command writes the proposal and emits a compact JSON summary without echoing source locators. The saved JSON is directly inspectable and states that authenticated discovery authority is required before inventory.

## Acceptance checks

- Three source pairs produce stable canonical bytes, digest, proposal ID, ordered proposal occurrence IDs, and exact literal root/relative fields; repeated shared roots remain valid.
- Instrument `Path.stat`, `exists`, `is_file`, `resolve`, `open`, `glob`, and source reads to fail on every selected source; API and CLI proposal creation still succeed for nonexistent source names.
- Reject duplicate pairs, malformed/absolute/traversal locators, out-of-bound lists/strings, output/source lexical collisions, and invalid output without source I/O or a partial proposal.
- Verify output is restrictive and published atomically without overwriting; strict loading detects tampering and duplicate keys.
- Verify a proposal is rejected by the existing multi-source manifest loader and cannot satisfy its `MultiSourceManifest` type boundary.
- Re-run the existing synthetic multi-video, SigLIP1/SigLIP2, and CLI suites unchanged.

## Non-goals and risks

No directory scan, source existence check, symlink resolution, digest, Gate-0 record, authority artifact, model operation, real-source indexing, or trust-root adoption is included. Lexical validation cannot determine whether a locator names an existing file, a symlink target, or an authorized source. A later separately authorized authority/inventory stage must revalidate locators under its own policy before any source access.
