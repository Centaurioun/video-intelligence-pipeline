# Digest and Canonicalization Contract

**Information state:** `FROZEN_DECISION` (contract structure) + `INFERRED_DESIGN` (reference implementation) +
`REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`
**Authority parent:** `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md`
**Repair basis:** `docs/agent-runs/run-20261020-root-d-gate1-prep-repair/BQ_DISPOSITION_REGISTER.json`
(`BQ-06`, `BQ-07`, `BQ-13`, `BQ-16`)

## Purpose

Freeze one reproducible digest construction so every equality check in `B09`, `B10`, `B11`, `B15` and `B16` is
verifiable by a third party. This document does not authorize execution.

## Evidence status of the algorithm choice

The **structure** (domain separation, canonical JSON, projection rules, fail-closed unknown-domain rejection) is a
`FROZEN_DECISION` of this repair.

The **algorithm and version identifiers** (`sha256`, `vip-c14n-v1`) are `PROVISIONAL_DESIGN` —
`OWNER_DECISION_PENDING` (register decision `BQ-07/DG1`). No accepted contract currently fixes a digest algorithm.
The future validation event is the Owner's adoption of the repair candidate and, at the latest, the `B16`
pre-execution freeze. Until then:

- every receipt records `digest_algorithm` and `canonicalization_version`;
- a change to either identifier invalidates every digest and requires a new benchmark version;
- no freeze may claim `FROZEN_AND_READY_FOR_AUTHORIZED_EXECUTION` while this value is pending.

## Algorithm

`digest_algorithm = "sha256"` (provisional). Output is lowercase 64-character hexadecimal.

## Domain separation

Preimage:

```text
b"vip-siglip-three-way/v1\x00" + domain_utf8 + b"\x00" + canonical_payload_bytes
```

Domain strings are closed; an unknown domain MUST fail closed (`UNKNOWN_DIGEST_DOMAIN`).

| Domain | Used for |
| --- | --- |
| `corpus-manifest` | `corpus_manifest_digest` |
| `sample-plan` | `sample_plan_digest` (logical `B17` table) |
| `artifact:sample-plan` | `sample_plan_artifact_digest` (committed artifact projection) |
| `query-set` | `query_set_digest` |
| `judgment-set` | `judgment_set_digest` (frozen effective final-grade table) |
| `join:judgment` | `judgment_join_digest` |
| `identity:sample-table` | `sample_identity_table_digest` |
| `manifest:frame-extraction` | `frame_extraction_manifest_digest` |
| `policy:sampling` | `sampling_policy_digest` |
| `policy:selected-stream` | `selected_stream_policy_digest` |
| `protocol:execution` | `benchmark_protocol_digest` |
| `protocol:relevance` | `relevance_protocol_digest` |
| `protocol:metrics` | `metrics_protocol_digest` |
| `protocol:performance` | `performance_protocol_digest` |
| `rules:winner` | `winner_rules_digest` |
| `schema:result` | `result_schema_digest` |
| `manifest:run` | `run_manifest_digest` and `run_manifest_template_digest` |
| `receipt:freeze` | pre-execution freeze receipt digest |
| `receipt:runtime` | per-arm runtime receipt digest |
| `receipt:envelope` | equal-envelope receipt digest |
| `output:metrics` | metrics output digest |
| `output:performance` | performance output digest |

The two sample-plan digests are **distinct** and both are required downstream:
`sample_plan_digest` identifies the logical frozen sample-plan table; `sample_plan_artifact_digest` identifies the
committed artifact projection (for example the CSV or its canonical JSON projection) actually frozen under `B17`.

## Canonical JSON payload

- UTF-8, no BOM; invalid UTF-8 is rejected.
- Object keys are strings, sorted ascending by Unicode code point; duplicate keys are rejected.
- Separators are `,` and `:` with no whitespace; arrays preserve order (order-significant).
- Permitted scalars: `true`, `false`, `null`, JSON integers, and JSON strings.
- **Floats are forbidden in digested inputs.** Decimal values (bands, ratios, milliseconds, rates) are encoded as
  strings matching `^-?[0-9]+\.[0-9]{6}$` with an explicit sign and no exponent. `NaN` and `Infinity` are rejected.
  Floating-point numbers may appear only in non-digested metric outputs.
- Maximum nesting depth is 64.
- A number that is not an integer in the digested structure MUST be represented as a fixed-scale decimal string.

## Projections

Digests are computed over projections, never over raw file bytes with ambiguous formatting.

- **Markdown protocol documents** (`B07`, `B08`, `B09`, `B13`): CRLF is normalized to LF, trailing spaces and tabs
  are stripped from every line, and exactly one trailing newline is kept.
- **CSV artifacts** (`B04`, `B06`, `B17`, `B17a`): rows are projected as arrays ordered by the frozen header order;
  blank cells become `null`; the file's frozen header order is part of the digest. The frozen sort key per artifact is:
  `B04` by `query_id`; `B06` by `(query_id, judgment_id)`; `B17` by `(pseudonymous_source_id, sample_ordinal)`;
  `B17a` by `(pseudonymous_source_id, selected_stream, sample_id)` — `B17a` has no `sample_ordinal`, so it must not
  borrow B17's key.
- **YAML artifacts** (`B02`, `B11`, and freeze receipts): the committed `*.canon.json` projection is the digested
  artifact; a YAML loader may produce that projection, but verification is performed over the projection bytes.

## Fail-closed rules

1. Unknown domain, unknown canonicalization version, or unknown digest algorithm → reject.
2. Any float in a digested payload → reject.
3. Non-string object key, duplicate key, invalid UTF-8, or depth > 64 → reject.
4. A digest that cannot be recomputed from retained artifacts → `EXACT_REBUILD_UNAVAILABLE`.
5. A receipt that omits `digest_algorithm` or `canonicalization_version` → reject.
6. Digest equality across arms is required, but equality does not itself establish benchmark validity.

## Reference implementation

A stdlib-only reference prototype (`hashlib` + `json`) was executed during the repair run; it passes
order-independence, domain-separation, float-rejection, non-string-key, fixed-decimal, Markdown-projection and
CSV-projection self-tests. The verification scripts are committed beside the repair ledger at
`docs/agent-runs/run-20261020-root-d-gate1-prep-repair/attachments/validation/`. They are evidence tools, not
product source.
