# R240 Operational Composition Contract

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Task:** `VIP07-R240-OPERATIONAL-COMPOSITION-CLOSURE`
**Base:** `b2aabfe4ac7fb0d5de5637a31fec0880181238a5`
**Tree:** `4f36de962963f8a575efc931eae2adb77ec6a169`
**Disposition:** R240 bounded closure authorized; actual execution held.

## Scope and invariants

This contract closes the frozen-loader and encoder-to-persistence composition gaps with model-free, synthetic, explicitly nonqualifying evidence. The unchanged loader is invoked only through its test-only constructor and Torch seams. No model weights are loaded; no inference, real/protected media access, provider call, download, operational trust activation, actual-pilot admission, or Gate promotion is permitted. The frozen encoder, qualification and ordinary admission files remain byte-identical. No dependency or public production CLI changes are permitted.

The R239 signed commitments retain their existing canonical definitions and names. R240 does not reinterpret or replace them. Operational resource ceilings are separate from historical `_REQUIRED_LIMITS`: exactly the six R239 fields, each a positive exact `int` (booleans rejected), with `max_model_loads == 1`. Historical bindings continue requiring the historical fixed map.

## Identity reconciliation contract

The following identities have different meaning and must not share a digest field:

| Identity | Meaning and canonical source |
|---|---|
| `runtime_representation_identity_sha256` | Existing R239 domain-separated authorization over the frozen model/runtime/representation projection. |
| `source_window_authorization_sha256` | Existing R239 domain-separated authorization over source, corpus, authorization refs and frozen ordered workload digest. |
| `observed_index_representation_sha256` | SHA-256 of canonical JSON for the persisted index identity projection: generation runtime identity, space, and policy. |
| `observed_inventory_coverage_sha256` | SHA-256 of canonical JSON for authenticated persisted declared inventory and expected coverage. |
| `execution_output_evidence_sha256` | Domain-separated SHA-256 over canonical JSON containing observed index representation digest, observed inventory/coverage digest, sealed revision identity, and authenticated window/vector/receipt row commitments. |

Canonical JSON uses the existing persistence `canonical_json_bytes` rules (sorted keys, compact separators, ASCII escaping, finite JSON values only). The execution/output domain is `b"VIP07:EG2-EXECUTION-OUTPUT-EVIDENCE:v1\\x00"`. These observed identities are computed by one shared reconciliation implementation used by validation and persistence; they are not aliases for R239 authorization digests. Reconciliation requires the authorized operation/source/workload identities and observed index/coverage identities to be supplied as separate named values. A mismatch refuses. Test fixtures can exercise only the nonqualifying branch; no test-only proof can mint actual output admission.

## Loader composition contract

The fixed test harness internally supplies both frozen loader seams: one deterministic fake SentenceTransformer constructor and a minimal Torch module sufficient for frozen profile/runtime setup. Callers cannot provide either seam, a loader callback, or a model object. The operational-release context and one-shot reservation flow enter through the actual `load_controlled_local_eg2_runtime()` call. Success returns two different `CheckedRealEG2Runtime` wrappers sharing the single fake model, each explicitly test-double/nonqualifying. Invalid authority, stale status, mismatched execution identity, or exhausted ceilings refuses before constructor invocation and before reservation consumption where the authorization contract requires.

The current binding, execution command/configuration, BUILD envelope, workload, attempt, reservation and evidence namespace are bound and reconciled before construction. The reserved evidence directory must match the signed namespace. Fake execution is a software-contract test only; it establishes no physical MPS enforcement or operational right.

## Encoder and persistence composition

A deterministic fake VIDEO_WINDOW is encoded by the returned video runtime wrapper. Its output and processor receipt flow to the existing ordered-window build, append, seal, authenticate and rank paths. Tests must not directly inject a completed vector in place of the wrapper call. If current safety checks reject test-double output, retain that refusal and verify the shared interface under an explicitly nonqualifying fixture without relaxing the guard.

## Trust bootstrap packet

The packet proposes a narrow first-pilot trust anchor with independently verifiable provenance and approval, pinned issuer fingerprint, validity/revocation semantics, exact operation/source scope, local custody and supervised-process verification. It does not create keys, enroll an issuer, establish production trust, or authorize source-specific access. Key possession, repository signatures and general delegation are not source rights.

## Acceptance and verification

Acceptance requires: frozen loader exercised with fixed internal test seams; one fake construction and two wrappers; invalid-authority zero-constructor evidence; deterministic VIDEO_WINDOW encode-to-persist path or preserved refusal with nonqualifying common-interface evidence; distinct authorization and observed-output identities; adversarial reconciliation refusal; separated ceiling contracts and limit refusals; exact supervised binding/reservation/namespace checks; no test-only actual admission; preserved R228–R233 integration regressions; fresh independent exact integrated-candidate review; and trust-bootstrap proposal without activation.

Run the broader R233 affected suite together with the new R240 regressions. Verification is not operational qualification. Preserve the previously published R234 documents; the missing separate R234 implementation report/receipt is a documentary deviation and must be stated in the R240 report.
