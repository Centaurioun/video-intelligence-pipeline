# Run Evidence Recorder Contract v1

The recorder is local infrastructure. Each run uses a new run ID and attempt ID and has a local full evidence directory separate from its source checkout. This bounded implementation validates synthetic fixtures only; it does not authorize or execute any real-media experiment.

## PRE-RUN

`RunEvidenceRecorder.prepare(run_root, preregistration)` requires the supported schema version; run/attempt IDs; declared scope and permissions; source identity plus source SHA/revision/stream/timebase provenance; model ID/revision/weight digest; environment and configuration identity; expected artifact roles; safe output root; canonical `.venv` interpreter; target worktree Git SHA/dirty state; and import module origins. It fails before any child work on missing or mismatched identity, source checkout, interpreter, module origin, unsafe output root, or unsupported schema. It creates the new run directory and records expected artifact roles with pending status only; it does not require hashes for future outputs.

## IN-RUN

`record_event` appends JSONL records with a strict sequence, event ID, UTC timestamp and monotonic elapsed nanoseconds. Entries form a SHA-256 chain; duplicate IDs, out-of-order sequences and incomplete or preregistration-mismatched source PTS fields are rejected. Event fields retain stage, stdout/stderr references, timings, warning/error codes, exit state, retry links, source alias, stream index, integer PTS and rational timebase as provided. Resource figures are recorded only when explicit event values exist; otherwise POST-RUN remains `NOT_OBSERVED`.

## POST-RUN

`finalize` verifies the preregistration bytes are unchanged, hashes files that actually exist, reconciles every expected file in every declared role against observed files, lists extra files and missing roles, and writes a receipt. `COMPLETE` additionally requires at least one append-only event, a started stage, and exactly one successful terminal (`completed`) event for every started stage. Missing events, an unterminated stage, a terminal without a start, failed/interrupted status, nonzero exit, missing/extra artifact, or altered event/preregistration chain yields `INCOMPLETE`; the receipt records `execution_state` and the reason codes. A successful receipt never upgrades missing measurements to inferred values. The receipt records only actual artifact hashes; no expected output hash is required before execution.

## Publication states

`LOCAL_ONLY` may become `READY_FOR_REVIEW` only with a reviewed allowlist digest. `PUBLISHED` requires a pushed signed commit, verified signature, same exact readback commit SHA and exact file readback. Missing/mismatched evidence becomes `BLOCKED` or remains unpublished. This repository contains only synthetic transition tests and a manual checklist; no remote publication is performed here.

## Worktree provenance

All test and tool invocations use `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`. The recorder compares `sys.executable` to that canonical environment while independently checking `git rev-parse HEAD`, dirty state and module origins against the declared target worktree. A module imported from another checkout fails closed.

Split manifests use random opaque item, component and relation IDs. The partition remains seed-deterministic; identifiers change per materialization. Relationship proof edges in the manifest allow a validator to check that every included relation component remains within one split. The separate source/query crosswalk is returned only by the local builder helper and must remain in `LOCAL_FULL_EVIDENCE`.

A finalized receipt is terminal: the recorder refuses later events, a second finalization, and replacement of preregistration/receipt control files. Split closure validates the relationship proof provided to the builder; the truth/completeness of that input remains caller responsibility and must be backed by the restricted local crosswalk/evidence.
