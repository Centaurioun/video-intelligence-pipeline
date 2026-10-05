# B05 protected model release manifest v1 compatibility rules

**Status:** design-only compatibility contract for a future manifest v2. No schema, verifier, runtime, controller, receipt, or v1 artifact is changed by this note.

## Reader and dispatch rules

1. Dispatch strictly on the literal `schema_version`. A v1 reader accepts only `protected-model-release-manifest.v1`; a v2 reader accepts only the exact v2 identifier when that version is implemented and enabled. Unknown, missing, malformed, or ambiguous versions fail closed.
2. Existing v1 manifests, receipts, and historical records remain byte-for-byte unchanged and continue to be interpreted only by the v1 schema and its already-defined rules. V2 rollout does not rewrite, normalize, backfill, rename, or reserialize them.
3. V2-capable software retains an explicit v1 validation path. It must not route v1 input through v2 defaults, coerce fields, infer absent metadata, or upgrade successful v1 verification into a v2 admission claim.
4. A v1 artifact is not a v2 artifact. Any future v2 admission requires a separately authored v2 manifest, exact authority for the v2 identity and algorithm, fresh verification of bytes under v2 rules, and a separately recorded result.
5. There is no in-place migration. If a separately authorized conversion is later designed, it writes a distinct new artifact, preserves the original v1 artifact and digest, records source-to-output lineage and conversion tool/version/configuration, and does not claim that conversion alone proves v2 admission.

## weights_sha256 compatibility

The v1 schema describes its proposed aggregate as canonical JSON over sorted `weight_shards` tuples `{relative_path, byte_size, sha256}` and explicitly says existing code does not define a multi-shard aggregation algorithm. V2 must version and name its own algorithm unambiguously. A v2 implementation must never:

- reinterpret a historical v1 `weights_sha256` as the v2 aggregate;
- split, concatenate, rehash, or otherwise derive a shard set from the old aggregate;
- assume a one-file legacy digest equals a one-entry v2 aggregate;
- silently replace `weights_sha256` when parsing, loading, verifying, copying, or emitting a receipt;
- accept a v1 aggregate merely because the string matches an expected v2 value.

For legacy evidence that records only a `weights_sha256`, preserve the exact string and label its algorithm/version as historical or unspecified unless original primary evidence establishes the rule. It may remain usable for the v1 reader's existing compatibility contract, but it does not establish v2 shard identity. V2 verifier evidence must include the v2 algorithm identifier/version, the exact ordered per-file tuples, and independently recomputed aggregate from verified bytes.

## Semantic identity and observable outcomes

A v1 `space_id`, processor digest, image-preprocessing digest, publication record, or receipt keeps its original meaning and source. V2 must not backfill missing fields from current code, infer them from the model name, or certify them from a historical pilot. Separate v1 and v2 outputs and status labels so downstream readers can distinguish `V1_VALIDATED` from a new v2 admission outcome. A successful v1 read grants no additional model-selection, acquisition, execution, network, or protected-host authority.

## Compatibility acceptance oracles for later implementation

- Golden v1 files parse and validate using the unchanged v1 schema/rules, with byte digests before and after proving no rewrite.
- Unknown schema versions refuse without fallback or mutation.
- A v1-only `weights_sha256` remains exactly the same string through parse/inspect/report; it is never presented as v2-computed.
- V1 records missing v2-only information remain readable as v1 and cannot enter v2 admission.
- A separately authored valid v2 manifest can be verified only with its explicit v2 algorithm, authority binding, and fresh byte evidence.
- No reader, migration, release, or controller path modifies an existing v1 manifest, receipt, or protected release in place.
