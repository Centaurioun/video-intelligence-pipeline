# H3-B05 224 Four-Gate Identity-Binding Preflight

**TASK:** `H3-B05-224-FOUR-GATE-IDENTITY-BINDING-PREFLIGHT`
**STATUS:** `PREFLIGHT_COMPLETE`
**TYPE:** Read-only preparatory; no product/contract edits, model execution, or external lookup.
**Prepared branch:** `preflight/h3-b05-224-four-gate-identity-binding-20261005`
**Prepared branch base:** `9f95b25f93cf6e5011b966209d882bc0fb2e60e6` (synchronized `origin/main`).

## Gate identity map

The binding unit must be a canonical, purpose-bound composite candidate identity, not `(model_identity, revision)`. T4 should compute its SHA-256 only after all required candidate components are available and their source records are frozen. The canonical object must include at least: model identity; immutable revision; raw model weight digest; closed weight-set digest; processor asset-set digest; image preprocessing digest; semantic-space digest; exact manifest digest; source/release-set digests; and purpose `LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION`. Use a versioned canonical serialization and domain separation. Record the algorithm/version and the exact canonical bytes or a reproducible recipe. Gate outcome records and owner dispositions must carry this same resulting `candidate_identity_sha256`.

| Binding field | PROCESSOR_BINDING | MANIFEST_V2 | SOURCE_TRUST | LICENSE_USE | Classification / value |
|---|---|---|---|---|---|
| `model_identity` | `google/siglip-base-patch16-224` | same candidate identity required; F2 parser candidate alone does not attest 224 | schema const is `google/siglip-base-patch16-224` | record says `google/siglip-base-patch16-224` | `OBSERVED_CURRENT` in supplied processor receipt and candidate-specific trust/license interfaces; do not use alone |
| `revision` | `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` | must match processor; F2 verification itself is parser code F2 `a90f…`, not the model revision | schema const is this revision | record says this revision | `OBSERVED_CURRENT` as a declared candidate binding; current platform state is not implied |
| `candidate_identity_sha256` | Not included as a composite identity in the cited processor receipt | F2 commit/tree hashes identify code candidate, not the composite 224 model candidate | schema permits identity digest, but pending record requires null / `NOT_OBSERVED` | field is explicitly null / `NOT_OBSERVED` | `NOT_OBSERVED` for four-gate composite |
| weights/raw digest | `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8` | helper/vector support exists; no F2-bound 224 manifest raw digest established by the F2 receipt | historical artifact digest supported; candidate-bound current digest pending | historical digest cited; model artifact coverage unresolved | processor value `OBSERVED_CURRENT` for its certification run; trust/license values `HISTORICAL_ONLY`; a frozen aggregate input still needs exact re-binding |
| weight-set digest | No closed-set digest in processor receipt | digest helper/vector/interface available; exact 224 value not in F2 receipt | closed file-list digest slot exists; record is pending | no candidate weight-set digest | `INTERFACE_AVAILABLE_BUT_VALUE_PENDING` |
| processor digest | `4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980` | digest helper/vector exists; exact 224 manifest value not verified by F2 receipt | candidate-bound digest slot exists but null/pending | processor/tokenizer evidence is historical and current coverage unresolved | processor value `OBSERVED_CURRENT`; other gate binding `HISTORICAL_ONLY` or `INTERFACE_AVAILABLE_BUT_VALUE_PENDING` |
| preprocessing digest | `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a` | exact 224 manifest value pending | digest slot is candidate-bound only when evidence complete | asset coverage unresolved | processor value `OBSERVED_CURRENT`; trust/license candidate-bound value `NOT_OBSERVED` |
| semantic-space digest | candidate `space_id`: `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a` | F2 receipt reports `2252832543452e1f8d4dd996bce7696be77b4a88f58a693fa68975eacc0966ce` as a semantic-space regression vector; this is not shown to be the 224 candidate `space_id` | candidate semantic digest slot exists but pending | no value in license disposition | candidate value `OBSERVED_CURRENT` in 224 candidate register; F2 value `HISTORICAL_ONLY` as a separate test vector; never substitute one for the other |
| manifest digest | Not bound in processor certification receipt | F2 is parser implementation candidate SHA `a90f9d6b16d170c7f6a2f4c3f7ad01f14afe6673`, tree `d54183779b9ee63cce193193408a2b8ec53b52fc`; this is not the exact 224 manifest digest | no exact manifest digest in pending trust evidence | no exact manifest digest in license disposition | `INTERFACE_AVAILABLE_BUT_VALUE_PENDING` for exact frozen 224 manifest bytes |
| source/release digests | Not in processor receipt | digest helper/vector verification reported, but exact 224 source/release set digests are not in F2 receipt | historical source evidence only; candidate-bound values pending | historical sources cited, exact current coverage unresolved | `INTERFACE_AVAILABLE_BUT_VALUE_PENDING`; source/release set must be frozen and hashed |
| trust owner disposition candidate hash | Processor gate result does not carry owner disposition | F2 does not carry trust disposition | schema candidate hash is null while `PENDING_CANDIDATE_EVIDENCE`; owner identity/approval/current-byte verification also pending | n/a | `INTERFACE_AVAILABLE_BUT_VALUE_PENDING`; no candidate-specific trust PASS |
| license owner disposition candidate hash | Processor gate result does not carry owner disposition | F2 does not carry license disposition | n/a | `candidate_identity_sha256: null`; owner disposition `PENDING`, no owner ID/time | `INTERFACE_AVAILABLE_BUT_VALUE_PENDING`; no candidate-specific license PASS |
| purpose binding | Processor certification is local synthetic and prohibits protected media/download | F2 is manifest code verification, not an admission-purpose decision | schema fixes `LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION`; permissions remain false | record fixes the same purpose | `OBSERVED_CURRENT` as interface-level scope; owner approvals remain pending |

### Evidence anchors

- Processor: branch `codex/h3-b05-224-processor-binding-certification-gen3`, head `e58dc66c70e878f43bda18c3e6ab70b964d28a0d`; receipt and frozen config under `docs/agent-runs/run-20261005-h3-b05-224-processor-binding-clean-certification-gen3/`.
- Manifest interface: F2 `a90f9d6b16d170c7f6a2f4c3f7ad01f14afe6673`, verified by `e1840fc983be6097552b9048a972f37c676d9d32`; receipt reports exact parser/code candidate and test vectors, not a frozen 224 model manifest digest.
- Trust interface candidate: `ba5578bfdec75939efa328a8790aaa2a03d7c6a2`; it supplies a strict schema with pending candidate identity and current evidence semantics, not a verified 224 trust disposition.
- License interface candidate: `37c424da5a87426bec463bbc99b6922f70323849`; the record binds model/revision/purpose but leaves candidate hash and owner disposition pending.

## Currently observed bindings

- Processor certification reports `PASS` for one offline certification run using the exact model/revision, raw weights digest, processor digest, preprocessing digest, and the candidate `space_id` listed above. This is processor-gate evidence only; it does not create the missing composite candidate hash or attest the exact manifest/source-release set.
- MANIFEST_V2 F2 verification is `VERIFIED_PASS` for parser/code candidate F2 and its specified vectors. F2's separate commit, tree, product blob, and test outcomes are observed code-candidate bindings. They are not model candidate identity components by themselves.
- Trust schema and license record expose candidate-hash fields, exact model/revision fields, and purpose binding. Their current state is deliberately pending.
- Owner policy requires only local synthetic benchmark candidate admission; it does not imply download, protected-media, production, deployment, redistribution, global license clearance, cryptographic publisher signature, or final 224 admission.

## Not observed bindings

- A computed, versioned composite `candidate_identity_sha256` over all identity-relevant bytes and purpose.
- The exact closed model/processor weight-file set and its digest, including a clear rule for whether tokenizer/runtime assets are part of that set or are represented by distinct typed component-set digests.
- A candidate-bound exact 224 manifest digest and a single manifest freeze tying manifest, raw digest, set digest, processor assets, preprocessing and semantic-space declaration together.
- Exact 224 source/release-set digest values and their canonical membership/ordering rules.
- Current candidate-specific trust root with owner identity, authority evidence, timestamp, composite candidate hash, current byte verification, and owner approval. The available schema explicitly disallows these claims while pending.
- Current candidate-specific license disposition with owner identity/authority/time, candidate hash, sufficient component coverage, known-restriction resolution, and applicable notice requirement/fulfillment status.
- A four-gate result bundle where all four result records reference the same composite identity hash and same purpose.

## Cross-gate equality rules

1. Define one versioned canonical identity payload containing every required immutable identity component and `purpose`; hash the canonical bytes with SHA-256 and a fixed domain/version prefix. Reject missing, null, malformed, unknown, or duplicate components before hashing. Never synthesize the composite hash from model identity and revision alone.
2. Every gate input/result, trust root, license disposition, manifest record and final aggregate must carry the same `candidate_identity_sha256`, identity algorithm/version, and purpose. Recompute from frozen inputs where possible and require exact equality; equality of component subsets is insufficient.
3. Compare every primitive identity component exactly, including raw digest, closed-set digest, processor-set digest, preprocessing digest, semantic-space digest, manifest digest, and source/release digests. A component's appearance in historical material proves historical evidence only unless a current candidate-bound record says otherwise.
4. Gate result commits/heads and code digests are provenance for the verifier or result producer. They do not substitute for model release, manifest, source-set, or owner-disposition digests.
5. Treat trust and license owner dispositions as identity-bearing inputs: each must refer to the exact composite candidate hash plus exact purpose and have a completed admissible status. A new candidate hash requires new immutable successor dispositions; do not carry prior approvals forward.
6. Aggregate PASS requires exactly one result for each of `PROCESSOR_BINDING`, `MANIFEST_V2`, `SOURCE_TRUST`, `LICENSE_USE`; all independently PASS; all current and well-formed; identical composite hash/purpose; no unresolved/refusal state; and final candidate freeze/result digests that match the consumed records.

## Aggregate fail-closed cases

| Case | Required disposition |
|---|---|
| Same model/revision but different `candidate_identity_sha256` | Refuse aggregate; mark identity mismatch. Never collapse to model/revision equality. |
| Same raw weight digest but different processor assets/digest | Refuse aggregate; processor-set mismatch means different candidate identity even if weights match. |
| Same SemanticSpace but different release set | Refuse aggregate; release/source set is part of frozen candidate identity and provenance. |
| Trust candidate hash differs, is null, or is absent | `SOURCE_TRUST` cannot PASS; aggregate refuses. |
| License candidate hash differs, is null, or is absent | `LICENSE_USE` cannot PASS; aggregate refuses. |
| Owner disposition is pending, mismatched in hash/purpose, lacks owner authority evidence, or is superseded/revoked | Corresponding trust/license gate cannot PASS; aggregate refuses. |
| Manifest digest differs between manifest result and frozen candidate/other gates | `MANIFEST_V2` cannot PASS; aggregate refuses, even if schema/parser implementation F2 is verified. |
| One required field absent, unrecognized version, duplicate gate result, unresolved evidence, or digest is merely historical | Mark affected gate non-PASS; aggregate cannot PASS. |

## Remaining admission blockers

1. Freeze exact membership and calculate raw artifact, weight-set, processor-set, source/release-set and 224 manifest digests from retained/current permitted evidence; preserve each digest's time scope.
2. Define and document the canonical serialization/domain version for the composite candidate identity and compute its hash only from the fully frozen component set.
3. Create candidate-specific trust/license successor records tied to that exact hash/purpose, with owner authority evidence and required supporting evidence. Existing records are pending and cannot be upgraded in place.
4. Produce four independent final gate results that each bind the same hash, purpose and component digest map; clarify that F2 code-candidate verification is distinct from the exact 224 manifest-v2 candidate result.
5. Freeze the exact aggregate input records and ensure no component or owner disposition changes after gate PASS; any change produces a new candidate identity and rerun of all four gates.

## Problems

- `P-H3-B05-224-IDENTITY-COMPOSITE-NOT-OBSERVED` — no composite identity hash spans all required candidate components.
- `P-H3-B05-224-MANIFEST-AND-RELEASE-BINDINGS-PENDING` — F2 verifies manifest-v2 parser code, while exact 224 manifest/source/release set digests remain unbound in the cited receipt.
- `P-H3-B05-224-TRUST-OWNER-DISPOSITION-PENDING` — schema candidate is available; candidate-bound owner trust approval/current-byte evidence is not.
- `P-H3-B05-224-LICENSE-OWNER-DISPOSITION-PENDING` — interface record is available; candidate-bound owner disposition, coverage/restriction and notice resolution are not.

## Durable handoff

Handoff target: T4 admission aggregator design/implementation owner. Consume this map as preparatory analysis only. T4 must retain its own exact input commit/tree/blob and artifact digest evidence; it must not promote any status from this report. The evidence commits above are separate histories; do not infer one integrated frozen candidate from their independent PASS labels.

**PUSH_STATUS:** non-force push succeeded for the report-only branch; final post-update equality is recorded in the chat handoff. The repository workspace verifier's sole failure was its fixed `local branch is main` assertion; secret scan passed.
**NEXT_ACTION:** T4 should specify the canonical composite identity payload/serialization and required digest record shape before implementing comparisons; candidate-admission remains blocked until the blockers above are resolved.
