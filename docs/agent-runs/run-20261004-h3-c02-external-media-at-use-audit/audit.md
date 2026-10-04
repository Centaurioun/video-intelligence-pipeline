# H3-C02 external-media at-use consumer audit

**Task:** `H3-C02-EXTERNAL-MEDIA-AT-USE-CONSUMER-AUDIT`\
**Audit base:** `86db9937312135cdc9c6eed760814d60368077c5`\
**Status:** `C02_AT_USE_CONSUMER_AUDIT_READY`\
**Scope:** read-only source audit and design evidence. No source or test files changed; no media or provider tools were invoked.

## Authority and method

The audit used `docs/architecture/LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1.md` as the normative rule and the C02 successor `h3-c02-core-v1.0.2`. The contract registry identifies the normative Git blob fingerprint as `8dcbaaff709457652c9bc46ccf627f3854ae4f66`; `git hash-object` reproduced it. The core Markdown raw SHA-256 is `13f0a14c07dc2cfc631ac65f55af22bc365f5ab3fcdefa5c5ac02b5c7c3ca247`. Both authority references match the requested values.

The contract treats a locator row as an observation at `T_obs`. Later use must check the expected digest. A `MEASURED` byte claim requires the bytes actually consumed to remain bound to the verified digest through a private verified snapshot or a suitable stable handle. A digest check before or after a subprocess that reopens a mutable path does not establish which bytes the subprocess consumed.

The current C02 core plans `src/vip_fvs/multi_source_index.py` and delegates single-source indexing to the H3-B04 `SemanticIndexEngine`; it expressly allows C02 changes to `experiments/persistent_local_index/indexer.py` and the integration/unit tests. On this audit base, `multi_source_index.py` and `src/vip_fvs/semantic_index.py` are absent. The B04 seam is specified in its frozen core but no live C02 caller is present. The `index_one_source` path is therefore classified as the one C02-targeted consumer requiring repair before the planned C02 route can claim digest-bound measurement.

## Consumer dispositions

| Consumer | C02 reachability | Digest/use binding finding | Classification |
|---|---|---|---|
| `experiments/persistent_local_index/indexer.py:index_one_source` | Planned C02 engine route through H3-B04 | Hashes the caller path at `indexer.py:149`; then ffprobe/ffmpeg reopen that path at `media.py:86-90,141-145` via `indexer.py:174-175`. No expected-digest parameter, snapshot, or stable handle at the engine boundary. | `REPAIR_REQUIRED` |
| `src/vip_fvs/real_source_probe.py:probe_real_source` | No C02 caller found | Pre/post/republication hashes surround ffprobe reopening the path; no expected-digest argument or snapshot. | `NOT_REACHED_FROM_C02` |
| `src/vip_fvs/refinement_adapter.py:refine_retrieval_candidate` | Existing service/coordinator callers only | Hashes path and optionally compares hit digest, then Gate-3 parser reopens path; hashes again after. No snapshot; hit digest may be absent. | `NOT_REACHED_FROM_C02` |
| `src/vip_fvs/local_preview.py:LocalPreviewAdapter.render_preview` | No C02 caller found | Authorization digest is checked before ffprobe and ffmpeg, both of which reopen the source path; source is checked after render. No snapshot/stable handle. | `NOT_REACHED_FROM_C02` |
| `src/vip_fvs/real_preview_verifier.py:verify_preview` | CLI verifier path only; no C02 caller found | Checks source against artifact/authorization digest and may probe the path; probing and later hash are separate opens. No shared snapshot with producer. | `NOT_REACHED_FROM_C02` |
| `src/vip_fvs/real_source_service.py:prepare_real_source` | CLI/service workflow; no C02 caller found | Service validates source identity and checks around retrieval, but probe and refinement reopen the path independently. No shared snapshot/handle across operations. | `NOT_REACHED_FROM_C02` |
| `src/vip_fvs/coordinator.py:run_vertical_slice` | No C02 caller found | Synthetic branch materializes an inventory-chain source-native fixture; real branch delegates to configured services. It is not a manifest-index ingress or an at-use byte binder. | `NOT_REACHED_FROM_C02` |
| `src/gate3/container.py:parse_iso_bmff_timing` / `verified_measurement_artifact` | No C02 caller found | Parser reads once and hashes the same in-memory bytes it parses, but has no expected-digest parameter. Artifact resolution first hashes a named path, then reopens/re-measures it and compares the digest. No retained snapshot. | `NOT_REACHED_FROM_C02` |
| `src/gate3/refinement.py:refine` / `is_binding_eligible` | Gate-3 refinement only; no C02 caller found | Requires `source_content_digest`; parser measures and hashes the same `read_bytes()` buffer, then checks the digest. Eligibility remeasures named bytes. No retained snapshot for a later consumer. | `NOT_REACHED_FROM_C02` |
| `src/gate3/discriminating.py` | Synthetic diagnostic only; no C02 caller found | Each parse hashes the bytes it parses, but report construction and its separate discriminating parse can reopen the path. No expected digest/snapshot at API boundary. | `NOT_REACHED_FROM_C02` |
| `src/gate3/qc.py` | Gate-3 technical QC only; no C02 caller found | Re-measures named attestation input and compares evidence identity to digests; it does not retain bytes or bind a later tool open. | `NOT_REACHED_FROM_C02` |
| `src/gate3/functional_prototype.py` | Generated synthetic prototype only; no C02 caller found | Hashes generated source before measurement, then ffprobe/ffmpeg reopen the path; final immutability hash is post-use. No private snapshot/stable handle. | `NOT_REACHED_FROM_C02` |
| `src/gate3/verify.py:build_verifier_attestation_from_re_derivation` | Gate-3 verifier only; no C02 caller found | `_re_derive` parses/hashes one read, then line 122 independently hashes the path for `named_input_digest`; no snapshot. The two digests can refer to different opens. | `NOT_REACHED_FROM_C02` |

Detailed caller, digest, evidence-class, `MEASURED`-authority, focused-test, and minimum-write-path fields are in `consumer-map.json`.

## Findings

### C02-reached repair requirement

`index_one_source` computes `source_sha256` from the source path. If the digest already exists it may associate the path without probing; otherwise it probes the same path and decodes it in a later subprocess. Neither the hash nor the result is passed as an expected digest to those media operations. The resulting PTS, samples, and vectors can therefore describe bytes different from the `source_sha256` used for C02 identity/reuse. Hashing the locator again after ffmpeg would only detect some changes; it would not identify the bytes already consumed.

Minimum future write path within the C02 surface: implement the C02 multi-source adapter so each manifest-bound entry is copied to an operation-private snapshot and the snapshot digest is checked against the manifest digest; call the H3-B04 engine with that snapshot. Update `experiments/persistent_local_index/indexer.py` so the expected digest remains explicit at its consumer boundary and its probe/sample operations use only the verified snapshot. Add the narrow C02 integration test and indexer regression listed in the map. The snapshot must remain the only path supplied to ffprobe/ffmpeg; a path precheck/postcheck alone is insufficient. The H3-B04 adapter file is absent on this audit base and must be confirmed at its dependency head before implementation planning is finalized.

### Independently callable but not reached from C02

The VIP-FVS probe, refinement, preview, verification, service, and coordinator entry points have existing non-C02 callers. Their respective records can contain `MEASURED` claims or source-digest attribution, but those checks do not create a shared byte binding across independent path opens. Gate-3’s parser/refinement path is stronger for a single operation: it parses and hashes one in-memory read, and refinement compares that digest with `source_content_digest`. It does not preserve a snapshot for future consumers. Gate-3 verifier separately re-hashes its named path after re-derivation; `AGREE` is computed from the re-derived observation, while `named_input_digest` may describe the later open. The functional prototype’s post-run unchanged check also does not prove subprocess input identity.

These are recorded as `NOT_REACHED_FROM_C02`, rather than as C02 repair requirements: repository call-site searches found no route from the frozen C02 core to those entry points. If a later manifest-bound flow wires one of them to C02 locators, that flow must separately pass the expected digest and bind the actual consumption to verified bytes; earlier C02 authorization cannot stand in for at-use binding.

## Focused test design

For the required C02 repair, the test must change or replace the external locator after manifest validation/snapshot creation and before the engine opens its input, then prove the engine’s probe/decode receives the snapshot whose bytes hash to the manifest digest. A second mutation of the original locator after snapshot verification must not affect the tool input. Also test digest mismatch/unreadable locators fail closed before indexing, and verify no C02 result claims `MEASURED` source authority if the engine cannot bind consumption to the expected digest. Proposed entry points: `tests/vip_fvs/integration/test_multi_source_indexing.py` and `experiments/persistent_local_index/tests/test_indexer.py`.

The map lists separate mutation-at-open test oracles for the currently disconnected consumers. Those are future tests only; none were run or added in this read-only audit.

## Summary counts

- `SAFE_CURRENTLY`: 0
- `SAFE_FOR_NON_BINDING_ONLY`: 0 as C02-reachable consumers
- `REPAIR_REQUIRED`: 1
- `NOT_REACHED_FROM_C02`: 12
- `NOT_OBSERVED`: 0 implementation consumers; the planned `multi_source_index.py` and B04 seam are absent from this candidate and recorded as not yet observed in the map.
- C02-reached TOCTOU finding: 1 (`index_one_source` hash then subprocess path reopen).
- Other documented check/open TOCTOU gaps: VIP-FVS probe, refinement, preview, preview verification, service sequencing; Gate-3 artifact resolver, discriminating helper sequencing, verifier double-open, and synthetic prototype subprocesses.
- Unsupported C02 `MEASURED` authority finding: one direct indexer path can measure different bytes from those named by its pre-use digest; no snapshot binds them.

## Out of scope / non-claims

This audit did not execute real or synthetic media, invoke ffprobe/ffmpeg, alter code/tests/contracts/Atlas/core, or test races dynamically. Findings are source-level and line-referenced. No behavior change or implementation is authorized by this audit.
