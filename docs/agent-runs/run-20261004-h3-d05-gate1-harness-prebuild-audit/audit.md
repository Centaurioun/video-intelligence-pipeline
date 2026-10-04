# H3-D05 Gate-1 Synthetic Harness Prebuild Audit

**Task:** H3-D05-GATE1-SYNTHETIC-HARNESS-PREBUILD-AUDIT
**Status:** D05_PREBUILD_ORACLES_READY
**Mode:** Read-only contract/interface audit. No harness or benchmark was executed.

## Scope and authority

This audit prepares an integration-oracle matrix for the frozen H3-D05 core `h3-d05-core-v1.0.0` (SHA-256 `8b987d04c8588e81c052b07106a0fcb26abbe01a4deaf3b037fe886ada09cd00`). The digest was recomputed from `.orchestration/remaining-work/prompts/H3-D05/core.md`. The comparison is against the exact D03 and D04 candidate refs supplied for this task, plus the current frozen D01/D02/D05 prompt contracts in the synchronized repository baseline.

No real Gate-1 benchmark, real corpus, model, provider, network request, media decode, ffmpeg operation, Gate promotion, or winner selection was performed. These are prebuild oracles only; this artifact is not an implementation or execution receipt.

## Candidate bindings and interface findings

| Surface | Binding | Observed interface / disposition |
|---|---|---|
| Canonical main baseline | `origin/main` = `0f5b2c22965870578a4f57bd5fdcf84569c07a89` | Local `main` equaled `origin/main` at start. The audit branch was based on this SHA. |
| D01 contracts | D01 dependency named in D03 terminal evidence: `8e5690ab2b28251d4db3e4782c7fcf4173ba4ab6`; included in D03 candidate ancestry | Closed dataclasses for `ComparisonContract`, `CapabilityDescriptor`, `PolicyDecision`, `BenchmarkEnvelope`, `EmbeddingPayload`, `EmbeddingRecord`, `RankedCandidate`, `Judgment`, and `BenchmarkReport`. `validate_comparison` enforces two arms, exactly one material changed axis, pinned controls, disjoint source partitions, policy allow/current status, payload/label firewall, compatible declared spaces, and synthetic backend `NOT_OBSERVED`. |
| D03 | User-supplied verified candidate `40f468214d2c939ab11ead5d9c9d142bd63b2cca`; terminal record binds implementation candidate `11723b7805b93851ae06ae04eaca7cc06a758a80` | `rank_arm(query, candidates)` is arm-local, label-free, compatible-space exact ranking, stable by UTF-8 candidate ID on ties, and emits FAILED/OMITTED rows without score/rank. `evaluate_comparison(contract, rankings_by_arm, judgments, failures, *, query_ids, protocol_validity, synthetic_fault)` is post-production and reports validity separately from synthetic outcome. The D03 terminal evidence records 53 focused tests passing and notes the earlier absent-from-both-arms denominator defect was fixed at `11723b78`. |
| D04 | User-supplied verified candidate `568095a1ad3caad120abeacbdd8cf0492f1f9b35` | Canonical ten-artifact closure; closed registry/schemas; frozen protocol digest covers comparison, ordered descriptors/policies, source partitions, candidate-production input declarations, tie/retry/resource controls, and synthetic fault. `derived_run_id` is `syn-` plus 16 hex chars of that digest. Verifier independently recomputes rankings and report, enforces synthetic receipts and refuses REAL mode. Envelope-owned fields remain out of payloads. |
| D02 future seam | No D02 implementation candidate bound; `src/vip_fvs/query_modality.py` is absent from `origin/main` | Frozen D02 core defines TEXT, IMAGE_REFERENCE, and VIDEO_REFERENCE envelopes, but declares reference modalities as a seam, not executable support. H3-D05 fixtures may carry modality declarations only if they cannot execute or fallback through an unsupported image/video path. Hard dependency requires launch-time D02 candidate reconciliation before harness implementation/execution. |

D03 and D04 candidates are execution-branch artifacts and are not ancestors of `origin/main`; this audit reads their exact Git objects as user-authorized verified dependency candidates and does not integrate them into canonical main.

### Interface-sensitive cautions

1. `rank_arm` ties are deterministic ordering, not evidence of superiority. The tie oracle must assert equal primary values / zero delta and a neutral synthetic conclusion, with no winner/provider/production recommendation field.
2. `evaluate_comparison` derives its query universe from the frozen query IDs. Keep absent-from-both-arm queries in that universe; do not infer the denominator from observed ranking rows.
3. D04's verifier accepts a ten-file synthetic closure and checks `synthetic_receipt.json` for zero provider calls/network bytes, no protected media/model change, no winner, and no Gate promotion. Those are report assertions; side-effect sentinels below must independently establish the harness process stayed within the generated-only boundary.
4. D04 `identity_digest_map` currently declares only `wall_time_ms` in `VOLATILE_FIELDS`, while its frozen-identity documentation describes broader exclusion of execution path/time/PID/resource observations. For this generated-only pair, make attempt IDs and synthetic ledger timestamps fixed fixture values and compare scientific identity fields/digests. Do not claim that the existing helper proves general timestamp/PID normalization. Track broader normalization as a D04 integration question before using it for future runtime observations.
5. D04 schemas do not expose a D02 modality execution field in this closure. If H3-D05 needs one, it must be a closed, versioned declaration with `DECLARED` vs `EXECUTABLE` state, and IMAGE_REFERENCE/VIDEO_REFERENCE execution must remain unavailable absent a separately verified local capability.

## Generated valid-case oracles

Exact cases and expected disposition are machine-readable in `case-matrix.json`.

- **One-axis positive:** two generated fake capability descriptors differ on exactly the declared changed axis; all pinned controls match; sources are disjoint; policies allow; ranking inputs contain no labels. Independent rank and report recomputation succeeds. A positive synthetic delta is only a harness arithmetic oracle.
- **Tie / no fabricated superiority:** equal-score candidates use D03's deterministic tie key; identical arm metrics produce zero delta. The report remains synthetic and neutral; no `WINNER`, provider, selected model, promotion, or recommendation claim is emitted.
- **Partial coverage:** missing generated vector(s) remain visible as FAILED or OMITTED with null rank/score and reconciled coverage counts. The frozen query universe remains complete. Without a configured complete-coverage requirement, the result can still be valid; the omission is never silently dropped.
- **Quality failure:** valid protocol with synthetic scores below the declared threshold yields valid negative synthetic quality evidence, not `INVALID_PROTOCOL`.
- **Resource failure:** valid protocol with a declared generated resource fault is classified `RESOURCE_OPERABILITY`, with affected generated record refs. No machine resource measurement is fabricated.
- **Deterministic rebuild:** generate twice into distinct empty temporary roots from identical frozen generated inputs/configuration. Verify each closure independently, then compare the frozen protocol digest, derived logical run ID, normalized identity-digest map, rank order, metrics, coverage, failure class, and neutral conclusion. Fixed fixture attempt IDs / ledger timestamps prevent generated metadata from masquerading as wall-clock observations.

For every valid case, rankings are materialized before the evaluation-only judgments are made available to the evaluator. A test oracle must be independent of production helpers and cannot feed judgments/expected ranks back into candidate production.

## Invalid-case oracles

Each mutation starts from a known-good generated fixture, changes one forbidden property, then expects fail-closed protocol/verifier rejection and no outcome claim. Keep isolated mutations so each case proves one rejection boundary.

- Multiple descriptor axes vary while only one `changed_axis` is declared.
- A pinned control differs between arms or is absent.
- A source identity appears in both development and evaluation partitions.
- A judgment/gold/relevance value or label-bearing declaration is added to candidate-production inputs.
- A candidate representation uses a space incompatible with its arm descriptor/query; equal dimension alone is insufficient.
- A policy decision is denied, expired, revoked, or unresolved for an arm.
- A synthetic descriptor/envelope/manifest/receipt claims observed backend, runtime, provider response, or measured resource evidence rather than `NOT_OBSERVED`.
- A covered frozen contract/control is mutated after identity freeze without recomputing identity; verifier rejects digest/reference inconsistency. A fully recomputed mutated contract is a *new generated protocol identity*, never an edit to the frozen original.

Invalid protocol reports must have `validity=INVALID_PROTOCOL`, `primary_value=null`, no arm outcome claim, and no synthetic superiority/winner label. Artifact digests alone are not sufficient: D04's verifier must independently recompute ranking/report fields for otherwise well-formed closures.

## No-side-effect sentinels

Use deterministic test instrumentation with a fail-fast sentinel and invocation counter; all counters must remain zero. The valid run receipt's zero fields are supplementary, not the only proof.

| Boundary | Sentinel / observable assertion |
|---|---|
| Provider / network / credentials | Inject only deterministic fake capability runners. Patch provider-client construction and common transport entrypoints (`socket.connect/create_connection`, HTTP client send/request methods, urllib opener) to raise `ForbiddenSideEffect`. Add a credential-read guard for credential-looking environment keys (`*_API_KEY`, `*_TOKEN`, `*_SECRET`, `*_CREDENTIAL*`, `*_AUTH*`), `os.getenv`/environment mapping access, keyring/cloud credential-provider lookup, and known credential-file paths (`.env*`, cloud CLI credential files); assert zero attempts and no credential values enter artifacts/logs. |
| Model download | Patch model/hub/checkpoint download and cache-population entrypoints to raise; assert zero calls and unchanged model-cache inventory. No model packages/weights are loaded. |
| Protected media | Fixtures are generated in-memory or under an isolated temporary fixture root with explicit allowlist. File-open audit rejects protected/archive roots; assert zero protected-media opens. |
| ffmpeg | Intercept subprocess creation and executable dispatch; reject `ffmpeg`/`ffprobe` argv and assert zero process launches. The test must not run the actual executable. |
| Source mutation | Snapshot hashes and file metadata for generated source fixtures before and after; assert identical bytes and no writes/renames/deletes. Input fixture objects are exposed read-only to fake arms. |

Also assert the harness does not import/call retrieval adapters or model/provider packages. Keep the sentinel audit bounded to the generated harness process; it is not a claim about unrelated processes or the host.

## Determinism comparison model

1. Freeze one canonical comparison contract, ordered descriptors/policies, disjoint synthetic source partitions, ranking-input declarations, tie/retry/resource controls, and generated-fault setting.
2. Require D04 `frozen_protocol_digest` and derived `syn-<16 hex>` logical run ID to match between runs.
3. Compare identity-relevant artifact projections after the explicitly declared generated normalization. Include the contract/descriptors/policies, synthetic inputs, embedding payloads, rankings, synthetic judgments, report, failure class, and coverage. Ignore only declared execution observations; compare their required `NOT_OBSERVED`/zero boundary separately.
4. Use fixed generated `attempt_id` and deterministic `failure_ledger.occurred_at` fixture content for byte-stable closure comparison. Record raw file SHA-256 values as an additional diagnostic. If volatile observations are varied in a dedicated normalization oracle later, only compare normalized identity digests and prove the raw digests differ as expected.
5. Independently verify both runs before comparing them. Equality of unverified digests is not acceptance.

This establishes deterministic generated protocol behavior only. It does not establish cross-machine numeric parity, backend determinism, real-model reproducibility, benchmark validity on real sources, performance, quality, or a winner.

## Current audit disposition

**Prebuild oracles ready; execution remains gated.** The D03/D04 shapes support the requested generated-case matrix. Before a future harness run, reconcile exact D02 implementation candidate and re-check the D03/D04 candidates against the launch base. Resolve or explicitly bound D04's volatile identity-field normalization before relying on `identity_digest_map` for non-fixed run metadata. No real Gate-1 execution or winner claim is authorized by this audit.
