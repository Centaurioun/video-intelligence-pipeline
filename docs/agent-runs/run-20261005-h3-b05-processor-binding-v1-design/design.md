# H3-B05 Processor Binding Digest v1 — Design Proposal

**Task:** `H3-B05-PROCESSOR-BINDING-DIGEST-V1-DESIGN`
**Status:** `DESIGN_READY_FOR_OWNER_REVIEW`
**Authority:** proposal only; no contract adoption or implementation
**T1 gate disposition:** `PROCESSOR_GATE_STATUS=STILL_VERIFIED`
**Candidate identity disposition:** `CANDIDATE_IDENTITY_PROCESSOR_BINDING=INCOMPLETE`

## Intent and boundaries

Define a closed, deterministic `h3-b05-processor-binding.v1` payload for a `processor_binding_digest` that names candidate-affecting processor, tokenizer, runtime call behavior, and implementation. This proposed digest is intended as a distinct input to the separately proposed candidate identity. It does not amend candidate-admission.v2, approve the candidate-identity draft, admit candidate 224, or alter the already verified T1 PROCESSOR_BINDING gate.

Two existing projections remain unchanged:

- `processor_digest`: the existing name-and-content projection of exactly six files: `config.json`, `preprocessor_config.json`, `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, and `spiece.model`.
- `image_preprocessing_digest`: SHA-256 of the exact `preprocessor_config.json` bytes.

The new payload repeats those values as cross-check references, not as a redefinition. A verifier must independently check them against the existing projections. The digest adds call semantics and code/runtime implementation identities that those asset-byte hashes do not bind.

## Evidence basis and Gen3 interpretation

The reconciliation at `docs/agent-runs/run-20261005-h3-b05-processor-binding-identity-reconciliation/reconciliation.md` preserves both findings: T1 remains `STILL_VERIFIED`; future candidate identity remains incomplete. Frozen Gen3 evidence is on `origin/codex/h3-b05-224-processor-binding-certification-gen3-20261005` at certification anchor `e58dc66c70e878f43bda18c3e6ab70b964d28a0d`, under `docs/agent-runs/run-20261005-h3-b05-224-processor-binding-clean-certification-gen3/`.

Gen3 observed model `google/siglip-base-patch16-224`, immutable revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, configured `SiglipProcessor`, `SiglipImageProcessor`, and `SiglipTokenizer`, with runtime image processor `SiglipImageProcessorPil`. It recorded text and image call arguments, local-only loading (`local_files_only=true`, `trust_remote_code=false`), code identities for the harness and normalization function, package/runtime versions, and output smoke evidence. A distinct complete implementation digest for processor/tokenizer implementation is not present. The proposed schema therefore contains required implementation identities but cannot be populated completely from the recorded Gen3 fields alone.

The applicable local implementation seams include `src/gate0/adapters/siglip_local.py` and `experiments/persistent_local_index/{embedding.py,model_space.py}`. Gen3's frozen config records the exact harness and normalization code identities. These files identify relevant code paths; their current working-tree bytes must not be substituted for the immutable Gen3 code evidence.

## Proposed payload membership

The machine-readable closed field set and types are in `schema.proposal.json`. Key decisions:

1. Bind model identity and immutable revision as context for processor/tokenizer configuration; bind the model's configured processor class and the observed runtime processor, image processor, and tokenizer classes separately. A configured class is not a substitute for the class actually instantiated.
2. Bind tokenizer backend identity and the complete effective call contract: padding, truncation, max length, special-token behavior, tensor return type, and all explicitly passed or behavior-relevant omitted/default/config-derived arguments. Include tokenizer implementation digest.
3. Bind image processor behavior completely: resize, size, resample, square behavior, crop enablement and crop size, rescale and factor, normalization and mean/std, RGB conversion, padding, input/output data formats, grouping behavior, and tensor return type. Include image processor implementation digest.
4. Bind model feature-call names and processor-to-model tensor interface. This distinguishes `get_text_features` and `get_image_features` pathways and their input keys.
5. Bind exact repository-side processor adapter, preprocessing, and post-processor normalization code identities. Each identity is a content digest of the exact source artifact(s) that implement the named behavior, with stable logical component IDs; paths, commit labels, and Git object IDs are evidence metadata and excluded from payload identity.
6. Bind candidate-affecting third-party implementation digests for Transformers processor/tokenizer/image processing modules, Tokenizers, SentencePiece, Pillow transforms, and Torch tensor conversion used at this seam. Hash the exact loaded implementation artifact bytes (closed file sets per component), not installation paths. The mandatory processor/tokenizer implementation digest missing from Gen3 is consequently a future evidence requirement.
7. Bind narrow runtime compatibility identifiers described below, but do not hash the full host or environment report.

Where APIs have implicit behavior, the payload must materialize the effective value or an explicit stable enum stating `NOT_APPLICABLE`; omission is never an implicit default. Reject `null` unless the schema defines it as the canonical representation of an inapplicable optional argument (for example `crop_size` while cropping is disabled). Unknown properties and duplicate JSON keys are rejected.

## Runtime and version scope policy

The payload binds code digests for behavior-bearing implementation, plus only narrow compatibility values: Python major/minor; Transformers major/minor; and major/minor compatibility identifiers for Pillow, Tokenizers, SentencePiece, and Torch. The exact patch versions and full runtime report remain evidence. A changed patch version alone does not rename the candidate when all relevant implementation digests and the narrow compatibility tuple remain equal. If a patch changes relevant loaded implementation bytes, the implementation digest changes and so does identity.

The semver-line policy is a proposal, not a claim that all patch releases are behavior-equivalent. Maintain an explicit exception/compatibility registry in future implementation evidence; if a package does not expose a reliable implementation digest for the invoked behavior, that package's exact version becomes identity-bearing until digest coverage exists. No blanket exclusion of runtime drift is allowed. Python runtime implementation identity should be covered by major/minor plus implementation name; platform, architecture, executable path, OS patch, environment name, and machine identity are supporting evidence only unless a demonstrated candidate-affecting native-kernel difference requires a future versioned field.

Gen3 reports Python 3.14.7, Transformers 5.17.0, Torch 2.14.0, Pillow 12.3.0, Tokenizers 0.23.2, SentencePiece 0.2.2, and torchvision absent. These exact values are evidence and must not automatically be copied as universal policy pins.

## SemanticSpace, output contract, and cross-checks

`embedding_dim`, output `dtype`, and final normalization algorithm/settings belong in `SemanticSpace` (or its already-governed semantic contract), because they describe the represented vector space and are already existing SemanticSpace fields. This proposal does not duplicate them into the processor-binding digest. Raw tensor interface details needed to understand preprocessing outputs, such as `return_tensors="pt"`, `pixel_values`/`input_ids`, and expected rank/layout, belong in the binding. Actual output shapes, dtype observations, finiteness, nonzero status, numerical normalization tolerance, and repeatability values are candidate-specific smoke evidence and must be cross-checked outside identity. The normalization implementation code digest is included because a code change can alter final vectors even when declared SemanticSpace fields remain unchanged.

## Digest projection (proposed)

Validate the exact closed payload and cross-check existing asset digests first. Serialize the payload with existing repository `persistent_local_index.model_space.canonical_json` behavior: recursively sorted keys, compact separators, UTF-8, and no non-finite JSON numbers. Proposed digest bytes:

`ASCII("h3-b05:processor-binding:v1") || 0x00 || canonical_payload_utf8`

The result is lowercase hexadecimal SHA-256. The literal NUL byte is a separator, not printable backslash-zero text. This formula remains **PROPOSED** until owner approval and must not be used to compute the real 224 digest under this task. No synthetic golden vector is included.

## Alternatives considered

| Alternative | Assessment |
|---|---|
| A. Hash every environment detail and complete exact versions | Rejected: host, OS patch, executable path, environment labels, and unrelated package versions churn identity without proving processor behavior changed. Full exact patch pins are brittle when loaded implementation bytes are independently bound. Retain these as evidence. |
| B. Hash only explicit invocation/preprocessing contract | Rejected: identical kwargs can execute different code after processor library or adapter changes. It misses actual class dispatch and behavior drift. |
| C. Explicit contract + behavior-bearing code identities + narrow runtime compatibility | Preferred: binds effective semantics and executable implementation while limiting irrelevant environment churn. Requires complete implementation-digest capture and clear component closure. |
| D. Reuse `processor_digest` | Rejected: verified code defines it as six processor/tokenizer asset-file names and content hashes; it contains no invocation kwargs, runtime classes, adapter/preprocessing code, or library/runtime implementation. It cannot establish the requested behavior identity. |

## Absent components and deterministic representation

Every schema member is required. Represent a genuinely absent optional component with a typed discriminated object such as `{ "state": "ABSENT", "implementation_digest": "NOT_APPLICABLE" }`; represent a present component with `state=PRESENT`, stable component ID, and a digest. Do not use an omitted member, empty string, or ambiguous null. For torchvision, encode explicit absence and no torchvision-mediated operation in the component inventory; if present and used, bind its identity. For unused optional APIs, use `NOT_APPLICABLE` and a reason enum from the schema vocabulary. Evidence references explaining absence stay outside the digest.

## Gen3 sufficiency without model rerun

Most behavioral settings and code identities are recorded by Gen3 and could be proposed from frozen records without rerunning inference. However, the current record does not contain a complete digest of the actual processor/tokenizer implementation code or a fully closed implementation file set for all behavior-affecting libraries. Current evidence may still be insufficient to derive that identity retrospectively unless immutable package artifacts or exact installed source bytes are preserved and verifiably tied to the Gen3 execution. Therefore current 224 cannot yet be certified against this proposed payload without new evidence; whether new evidence can be gathered without rerunning a model depends on immutable source/package artifacts being available and authenticated. The payload contract itself requires owner approval first.

## Reconsideration triggers

Reopen this proposal if: a materially different SigLIP call path is selected; the six-file processor projection changes; code digest coverage cannot close over dynamically dispatched/native behavior; a dependency's package-version line is not a reliable compatibility boundary; different hardware/native kernels are shown to alter candidate semantics relevant to identity; processor or tokenizer classes/config shape differ; a call argument is found to be semantically inert or a missing default is behavior-affecting; an approved SemanticSpace contract duplicates or omits a field here; or an approved Manifest-v2 runtime binding makes this digest redundant or mandates another split. Any such change requires a versioned contract review, not a silent v1 interpretation change.

## Problems and owner disposition

- `P-H3-B05-CANDIDATE-IDENTITY-PROCESSOR-RUNTIME-OMISSION`: open until an approved closed binding and evidence for implementation identity exist.
- `P-H3-B05-PROCESSOR-BINDING-VERSION-SCOPE`: owner must accept or replace the narrow major/minor plus implementation-digest policy.
- `P-H3-B05-PROCESSOR-BINDING-IMPLEMENTATION-CLOSURE`: future evidence must establish exact code artifact boundaries for dynamically dispatched Python and native implementation paths.
- `P-H3-B05-CANDIDATE-IDENTITY-CONSTRUCTION-UNSPECIFIED`: remains open; this proposal does not resolve composite candidate identity or authorize its computation.

No model was run, no candidate-224 binding hash was computed, no code was changed, and no contract was adopted. See `owner-decision-checklist.md` for required decisions. No implementation plan is supplied.
