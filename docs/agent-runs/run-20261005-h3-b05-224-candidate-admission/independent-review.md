# Independent Review — H3-B05 224 Candidate Admission Reconciliation

**Review lane:** `H3-B05-224-CANDIDATE-ADMISSION-REVIEW-20261005`
**Model:** GPT-6 Luna Medium
**Base SHA:** `5da7bf0da2f456b5a42b36339cccb1b47db63f71`
**Final reviewed HEAD:** `a7b87361e11b0cc2949ef9fd1206aeb4127ff751`
**Write mode:** Review only; no files modified by reviewer.

## Verdict

**PASS — no material error changes `B05_224_BENCHMARK_CANDIDATE_NOT_ADMITTED`.** The reviewer inspected the exact committed packet, cited protocol/schema/smoke evidence, and current local artifact bytes. The detached review path was unavailable inside the reviewer runtime, so the committed packet was read by exact Git object while the reviewer separately inspected the read-only artifact source path.

## Adversarial checks

- Historical pilot: explicitly context only; not used as a benchmark result.
- Model identity/revision and weights: match the frozen identity and the current local `model.safetensors` size/hash.
- Runtime file set: exactly seven required runtime inputs are recorded; the two additional regular files are explicitly classified as non-runtime evidence. No symlink, path escape, hardlink alias, or extra filename was observed.
- Processor digests and semantic space: processor asset hashes and aggregate processor digest match; image preprocessing digest and `space_id` match the smoke record. The final packet separately identifies the raw semantic-space weight SHA and schema-v1 canonical aggregate weight digest (`f8b7696f…e88a97`) without substituting one for the other.
- Schema blocker: supported. `protected-model-release-manifest.v1` has exact path-set equality and only weight/processor roles, so it cannot faithfully represent the nine-file source while keeping README/license as evidence-only files.
- Source trust: `SOURCE_TRUST_UNRESOLVED` is supported. Historical Hugging Face acquisition and hashes support revision provenance and byte integrity; the reviewed evidence has no publisher signature or independent publisher-controlled binding for the exact revision/artifacts.
- License/use: `LICENSE_USE_UNRESOLVED` is supported. The model card declares Apache-2.0 but says Hugging Face authored it; the exact Big Vision Apache-2.0 text was reconciled at 11,356 bytes and matching SHA, while grant coverage for the precise weights/tokenizer files and WebLI terms remain unestablished.
- Processor binding: incomplete as recorded. The smoke does not bind the exact preprocessing code digest or complete processor call arguments (including truncation/image overrides/return-tensors arguments).
- BOS/EOS warning: retained and not suppressed; disposition is limited to the retrieval output contract demonstrated by the smoke.
- Existing-byte authority: limited to the exact already-present identity and digests; it grants no absent-byte acquisition, download, network, protected-media, deployment, protected release, or Gate-promotion authority.
- Model selection/admission: candidate remains not admitted; no scoring, model selection, deployment, or protected release is authorized.

The final field-completeness and weight-digest distinction additions were reviewed at the updated HEAD and confirmed accurate. No material review findings remain.
