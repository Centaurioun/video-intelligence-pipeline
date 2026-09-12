# Curated Architecture Reference Pack

This committed directory is the default evidence surface for architecture
review. It contains only selected files and notes that preserve relevant
implementation facts from the full checkouts in ignored `external/`.

Each source pack contains:

- `NOTES.md` — identity, exact revision, purpose, data flow, interfaces,
  preliminary reuse classification, limitations, omissions, and open questions.
- `source/` — verbatim selected source files arranged under their original
  source-relative paths.

Where a source has no observed reuse/copy license or is strongly copyleft,
`selection-manifest.json` instead records an immutable source-path map and its
per-file rationale while the raw source remains only in ignored `external/`.
That boundary preserves review traceability without silently redistributing
unlicensed or license-sensitive code.

`manifest.yaml` is the provenance index. The pack is evidence, not a vendored
dependency or an endorsement of the source's architecture, API version, or
license compatibility.
