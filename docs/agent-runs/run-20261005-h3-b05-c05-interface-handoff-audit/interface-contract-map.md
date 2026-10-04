# H3-B05 → H3-C05 Query Interface Handoff Audit

**Task:** `H3-B05-C05-QUERY-INTERFACE-HANDOFF-AUDIT`\
**Mode:** read-only contract audit; no B05/C05 implementation\
**Status:** `STATUS=B05_C05_INTERFACE_HANDOFF_READY`\
**Base:** `4b00d687042961729fe8f8360a0fb52c35875dd0` on `codex/h3-b05-model-selection-dossier-20261005`\
**Output branch:** `codex/h3-b05-c05-interface-handoff-audit-20261005`

## Authority and evidence boundary

- B05 authority is the supplied and repository-present frozen core `h3-b05-core-v1.0.1`, SHA-256 `2e7f7cd2562118169875aa11563b1026f96deee5e30f73d871de501f4a890a63`.
- C05 authority is the task-supplied declaration `h3-c05-core-v1.0.3`, SHA-256 `d9444931fe54abda8827b1a7b470d70d38ce214a5217fba46af28dc53ef3f511`. The prior prebuild audit commit `2478576969bff8330a0afe20dd95fae298bdeed3` records that the exact v1.0.3 bytes were absent from its inspected snapshots and that the repository packet then found was v1.0.1. The declared digest is therefore treated as user authority here, not as locally revalidated bytes.
- C05 prebuild audit evidence is read from commit `2478576969bff8330a0afe20dd95fae298bdeed3`, particularly its `interface-map.json`, `audit.md`, and `independent-review.md`. That audit itself says C04/B05 were not accepted/verified at its base.
- This is a frozen-core contract mapping, not a B05 candidate review or B05 `VERIFIED` disposition. An exact accepted B05 candidate handoff/head was not supplied as this audit's input. Exact candidate-level behavior remains `NOT_OBSERVED` until that candidate and its implementation are inspected.

## Contract mapping

| C05 needs from B05 | Frozen B05 core guarantee | Status for C05 consumption |
|---|---|---|
| Distinct indexing and query entry points named `index_local_source(...)` and `query_local_index(...)` | B05 must add both operations and keep indexing separate from querying. | **GUARANTEED at operation-name/role level.** No callable signature or result type is frozen. C05 query must use only the query operation. |
| B04 `SemanticIndexEngine` seam and explicit checked runtime/semantic-space inputs | Both B05 operations consume the B04 seam and explicit checked runtime/semantic-space inputs. | **GUARANTEED at boundary level.** Concrete objects, argument positions, validation rules, and runtime identity representation are not specified. |
| Existing generation and semantic-space identity | B05 summary must carry generation/space identity; query is against an existing generation. | **GUARANTEED semantically in the summary.** Exact output keys/types, generation selection input, identity provenance, and equality/stability rules are not frozen by core. |
| Read-only `query_local_index(...)`, with no source path and no index/decode/embed work | Core states query is read-only on an existing generation, requires no source path, and does not index/decode/embed. | **GUARANTEED behaviorally.** Exact failure modes, filesystem boundary, and all side-effect sentinels still need candidate verification. |
| Compact deterministic machine-readable query summary with counts, hits, and provenance sufficient for later H1-C composition | Core explicitly requires compact deterministic JSON summaries and these broad content categories. | **GUARANTEED only at this broad level.** JSON schema, serialization details, rank ordering, and exact provenance fields are not frozen. |
| Ordered hit representation | Core says “hits”; it does not explicitly require hit ordering or define deterministic tie handling. | **NOT_OBSERVED.** C05 requires ordered hits; verify the candidate's order and tie behavior. |
| Query text, rank, score, row/sample identity | Core's broad “hits” requirement does not enumerate these fields. | **NOT_OBSERVED.** Do not infer exact names or types. |
| Exact source locator and `source_sha256` on each hit | Core does not enumerate locator or digest fields. | **NOT_OBSERVED.** C05 needs the exact locator string and digest together for unique manifest occurrence binding. |
| Revision/provenance suitable for occurrence binding | Core requires provenance generally, but does not promise revision IDs or per-hit source occurrence provenance. | **NOT_OBSERVED.** C05's manifest revision/content projection needs the accepted manifest plus candidate hit fields; generic provenance is insufficient evidence of these specific fields. |
| PTS, timebase, timestamp, thumbnail state | Not enumerated in B05 core. | **NOT_OBSERVED.** C05 prebuild audit treats these as optional retrieval metadata when present, never synthesized. |
| Refuse missing or stale generation without creating/repairing it | “Existing generation” and “read-only” constrain the successful query path; core does not state missing/stale error behavior or define staleness. | **NOT_OBSERVED as a refusal contract.** C05 requires fail-closed refusal with no persistent mutation; define stale conditions against the accepted B05/B04 candidate contract, not a guessed schema. |
| Refuse semantic-space mismatch | Core requires checked semantic-space inputs, but does not spell out mismatch detection or refusal behavior. | **NOT_OBSERVED as an explicit oracle.** C05 must verify fail-closed mismatch handling and no mutation. |
| `query-local` CLI exists and needs no source path | B05 adds `query-local`; core also says the query operation needs no source path. | **GUARANTEED at command/behavior level.** Flags, parser shape, dispatch callable, and exact JSON output are not frozen. |
| `index_local_source(...)` index-only behavior | B05 must separate index and query; core says index-local performs indexing only, not editorial/refinement/render/QC. | **GUARANTEED at behavioral boundary.** Concrete index output is not a C05 query prerequisite. |

## C05 integration boundary

C05 may consume only an accepted, exact B05 candidate handoff. It must obtain the actual `query_local_index(...)` signature, types, CLI dispatch seam, and summary contract from that candidate. This map intentionally does not invent parameters, keyword names, wrapper classes, or a new adapter signature.

For a C05 hit to bind, the B05 candidate must expose (directly or through its documented result contract) the exact locator string and `source_sha256` together, plus stable ordered hit values and query/generation/space identity. C05 then matches exactly one persisted-manifest occurrence on `(exact locator, source_sha256)` under the pinned manifest digest and projects that entry's revision/content identity. C05 cannot depend on `index_local_source(...)`, a source path, source authorization, or B05 indexing output while querying.

The C05 prebuild audit independently requires the query path to refuse absent/corrupt/stale generation state, mismatch, foreign or ambiguous locator/digest binding, without index creation, tail repair, manifest writes, media reads, source traversal, decode, or embedding. The B05 core directly guarantees only the broad read-only existing-generation boundary; the detailed refusal and field-level oracles are candidate acceptance checks recorded in `compatibility-matrix.json`.

## Disposition

`STATUS=B05_C05_INTERFACE_HANDOFF_READY` means the cross-core contract map and future compatibility matrix are ready for use after a candidate exists. It does **not** mean B05 is implemented, accepted, or `VERIFIED`, and it does not clear C05's independent C04 hard dependency or the prior audit's exact C05 input reconciliation note.
