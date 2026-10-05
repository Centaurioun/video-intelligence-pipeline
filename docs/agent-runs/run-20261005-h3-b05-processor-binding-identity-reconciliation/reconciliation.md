# H3-B05-224 Processor Binding / Candidate Identity Reconciliation

**Task:** `H3-B05-224-PROCESSOR-BINDING-IDENTITY-SUFFICIENCY-RECONCILIATION`
**Type:** `READ_ONLY_DIAGNOSTIC`
**Evidence anchor:** `e58dc66c70e878f43bda18c3e6ab70b964d28a0d` (`codex/h3-b05-224-processor-binding-certification-gen3-20261005`)
**Status:** `COMPLETE_NO_PRODUCT_OR_CONTRACT_CHANGES`

## Independent outcomes

- `PROCESSOR_GATE_STATUS=STILL_VERIFIED`. The approved benchmark spec §3.1 requires processor/tokenizer identity and revision, processor and image-preprocessing digests, token limit and image dimensions, resize/crop/rescale/normalization settings, invocation arguments, preprocessing-code digest, runtime/library versions, and exact-artifact output smoke. Gen3 records these at the exact candidate/runtime tested, including call/load arguments and code identity. The older candidate register and pre-Gen3 closure still say incomplete, but those are earlier snapshots; they do not erase the later Gen3 evidence. This outcome is limited to the PROCESSOR_BINDING evidence gate and does not admit the candidate.
- `CANDIDATE_IDENTITY_PROCESSOR_BINDING=INCOMPLETE`. There is no approved closed candidate-identity processor-binding schema/digest contract or populated `processor_binding_digest`. The independent architecture review's recommendation is future contract advice, not adopted authority. Although Gen3 supplies the observable settings needed to populate most of such a payload, the Manifest-v2 `runtime_processor_tokenizer_implementation` identity/digest is not evidenced as a complete field, and the future contract has not decided whether library/runtime identity is in this digest or a separate mandatory runtime binding.

T1's candidate pool remains empty and the historical 224 candidate remains `NOT_ADMITTED` for separate manifest, trust, license/use, authority, and identity-construction reasons. This reconciliation changes none of those dispositions.

## Field matrix

`FUTURE_IDENTITY_REQUIRED?` means required in the complete processor/runtime binding proposed by the independent review, not that the exact serialization or digest is approved. `GEN3_OBSERVED?` is evidence presence in the frozen Gen3 config/receipt/harness records; it does not assert current-byte revalidation outside that run.

| Field | T1_PROCESSOR_BINDING_REQUIRED? | GEN3_OBSERVED? | FUTURE_IDENTITY_REQUIRED? | CURRENT_VALUE | EVIDENCE_REF | DISPOSITION |
|---|---|---|---|---|---|---|
| Model identity | Yes | Yes | Yes | `google/siglip-base-patch16-224` | Gen3 `frozen-config.json#/model`; `execution-record.json#/model` | Satisfied for T1 |
| Revision | Yes | Yes | Yes | `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` | Gen3 frozen config and execution record | Satisfied for T1 |
| Weights | Yes (exact candidate/output smoke) | Yes | Yes | SHA-256 `2c63cb7d…c2af8` | Gen3 frozen config and execution record | Satisfied for T1; historical to this run |
| Processor asset digest | Yes | Yes | Yes | `4806b21b…ea7980`; six named required processor files individually hashed | Gen3 frozen config `processor_assets` | Satisfied for T1 |
| Image-preprocessing digest | Yes | Yes | Yes | `d11ccb80…3b14a` | Gen3 frozen config and execution record | Satisfied for T1 |
| Processor / configured image processor / runtime image processor classes | Yes | Yes | Yes | `SiglipProcessor` / `SiglipImageProcessor` / `SiglipImageProcessorPil` | Gen3 frozen config; execution record `processor` | Satisfied; configured/runtime distinction retained |
| Tokenizer class/config | Yes | Yes | Yes | `SiglipTokenizer`; local config observed, `model_max_length=64`, right padding; SentencePiece backend | Gen3 frozen config and execution record `processor.tokenizer_config` | Satisfied for T1 |
| Text max length / padding / truncation | Yes | Yes | Yes | `64` / `max_length` / `true`; `padding_side=right` | Gen3 frozen config `text`; execution record `processor.text_kwargs` | Satisfied for T1 |
| Image size / resize | Yes | Yes | Yes | `224×224`; resize enabled; resample `3` | Gen3 frozen config `image.explicit_kwargs`; execution record | Satisfied for T1 |
| Rescale / normalize / mean / std | Yes | Yes | Yes | `1/255`; enabled; mean/std `[0.5,0.5,0.5]` | Gen3 frozen config and execution record | Satisfied for T1 |
| Crop behavior | Yes | Yes | Yes | Center crop disabled; `crop_size=null` | Gen3 frozen config `image.explicit_kwargs`; defaults-vs-explicit | Satisfied for T1 |
| RGB conversion | Yes | Yes | Yes | Input RGB; `do_convert_rgb=true` | Gen3 frozen config and execution record | Satisfied for T1 |
| Text/image call kwargs and defaults | Yes | Yes | Yes | Full explicit kwargs recorded; omitted/default/config-derived dispositions recorded | Gen3 `exact-call-contract.json`, `frozen-config.json`, `defaults-vs-explicit.json`, execution record | Satisfied for T1; call-specific input itself is a synthetic smoke input |
| Processor load `local_files_only` / `trust_remote_code` | Yes | Yes | Yes | `true` / `false` | Gen3 frozen config `processor_load`; execution record `load_kwargs` | Satisfied for T1 |
| Preprocessing implementation/code digest | Yes | Yes | Yes | Harness blob `3a8dd61a…`; SHA-256 `904dd9ae…`; normalization code blob `d7981ba7…`, SHA-256 `eae41af8…` | Gen3 frozen config `code_identity`; exact harness path | Satisfied for T1's preprocessing-code identity requirement |
| Runtime/library versions | Yes | Yes | Yes | Python 3.14.7; Transformers 5.17.0; torch 2.14.0; Pillow 12.3.0; NumPy 2.5.3; tokenizers 0.23.2; SentencePiece 0.2.2; macOS 26.6.2 arm64; torchvision absent | Gen3 frozen config `runtime`; execution record `runtime` | Satisfied for T1; future binding location/scope still requires approval |
| Runtime processor/tokenizer implementation identity/digest | No separate T1 digest requirement found; T1 calls for versions and preprocessing-code digest | Partially | Yes, per independent review's proposed Manifest-v2 runtime implementation field | Class and library versions observed; implementation `name/version/revision/implementation_digest` not fully populated as a separate binding | Gen3 frozen config; independent review §Omission Risks | Future-only gap; not a reason to reopen T1 |
| Dtype | Yes | Yes | Yes | Raw/final embeddings `float32` | Gen3 embedding contract and execution record | Satisfied for T1 |
| Embedding normalization | Yes | Yes | Yes | L2; finite/nonzero; max norm error `3.137926363194765e-09` (limit `1e-5`) | Gen3 embedding contract and receipt | Satisfied for T1 |
| Result dimensions | Yes | Yes | Yes | Text and image each `[1,768]` | Gen3 embedding contract and receipt | Satisfied for T1 |
| Repeatability | Yes (output-contract smoke evidence) | Yes | Evidence required, but review says do not hash smoke outcomes/status into identity payload | Two evaluations; maximum absolute difference `0.0` (limit `1e-6`) | Gen3 embedding contract and execution record | T1 smoke criterion satisfied; evidence remains adjacent, not identity input |

## T1_REQUIRED_BUT_MISSING

`NONE` in the Gen3 certification evidence for the processor-binding field set enumerated by benchmark spec §3.1. In particular, the earlier audit's missing all-call-arguments, crop, preprocessing-code identity, and runtime detail are supplied in the Gen3 frozen config, exact-call contract, defaults disposition, and execution record.

The candidate register still contains the pre-Gen3 values `exact_processor_call_arguments.status=INCOMPLETE` and `preprocessing_code_identity.status=NOT_OBSERVED`; this diagnostic does not edit that register or promote the 224 candidate. It is a stale pointer/status relative to the later, separately durable Gen3 evidence, and a future admission package must reference the complete evidence if/when separately authorized.

## FUTURE_ONLY_MISSING

- No approved versioned closed payload/schema defining which processor/runtime fields enter `processor_binding_digest`, their types/null rules, or digest serialization.
- No `processor_binding_digest` value is defined or computed; no formula is supplied here.
- The future review requires the processor/tokenizer implementation identity fields (`name`, `version`, `revision`, `implementation_digest`) or an explicitly approved separate mandatory frozen runtime binding. Gen3 records classes and package/runtime versions but does not supply that distinct implementation-digest record.
- The independent review's recommendation is `APPROVE_WITH_AMENDMENTS`, not a T1 amendment. Its requested processor binding can therefore be a future identity prerequisite without retroactively making Gen3 fail the already-approved T1 evidence gate.

## MINIMUM_FUTURE_BINDING_PAYLOAD

A separately approved, versioned closed contract should specify at least:

1. Exact model and processor/tokenizer identities and immutable revisions; raw-weight, processor-asset, and image-preprocessing digests (with equality checks to their separately scoped manifest/semantic fields).
2. Configured and observed runtime processor/tokenizer classes; complete local load arguments, including `local_files_only` and `trust_remote_code`.
3. Complete text and image invocation contract: explicit kwargs plus a closed disposition for omitted library defaults and config-derived values; tokenizer config/max length/padding/truncation; image dimensions/resize/resample/crop/rescale/normalization/mean/std/RGB and layout behavior.
4. Preprocessing/invocation implementation identity and digest, including any repository-side normalization code that affects candidate vectors.
5. Candidate-affecting runtime/library identity. The contract must decide whether package/runtime versions and processor/tokenizer implementation digests are carried in this binding or in another separately mandatory frozen runtime binding; leave neither unbound.
6. Embedding method/output dimensions and dtype, and normalization algorithm/settings, linked to the exact candidate runtime.

The payload should distinguish binding inputs from supporting evidence. Repeatability results, smoke outcomes, evidence references/statuses, gate results, and verifier identity should remain evidence/gate fields rather than be mixed into the identity payload, consistent with the independent review. This list is a minimum design input only, not an authoritative digest recipe.

## RETROACTIVE_STATUS_IMPACT

`PROCESSOR_GATE_STATUS=STILL_VERIFIED`; do not reopen the historical T1 PROCESSOR_BINDING gate solely because the proposed future identity digest is absent. Gen3 directly records the details benchmark spec §3.1 calls for. The earlier closure's three process invocations were under its distinct one-rerun task bound; Gen3 is a later generation with its own reviewed one-process launch, and its receipt records one invocation/load. No evidence here erases the older task's historical limit finding.

`CANDIDATE_IDENTITY_PROCESSOR_BINDING=INCOMPLETE`; this is prospective and does not alter T1 certification. Overall 224 candidate status remains `B05_224_BENCHMARK_CANDIDATE_NOT_ADMITTED`; no model was run during this reconciliation and no admission, contract, or product state was changed.

## Problems

- `P-H3-B05-CANDIDATE-IDENTITY-PROCESSOR-RUNTIME-OMISSION`: remains open for future candidate identity until an owner-approved exact binding contract and required implementation/runtime identity evidence exist.
- `P-H3-B05-CANDIDATE-IDENTITY-CONSTRUCTION-UNSPECIFIED`: remains open; this task defines no candidate identity formula or digest.
- `P-H3-B05-224-PROCESSOR-BINDING-REGISTER-STALE`: candidate register retains pre-Gen3 `INCOMPLETE` / `NOT_OBSERVED` statuses and refs; do not silently rewrite it. Resolve only through separately authorized admission-evidence reconciliation.
- Existing independent blockers remain: current manifest/current-byte verification, source trust, license/use disposition, acquisition authority, and empty admitted candidate pool. They are not processor-gate failures.

## Durable handoff and synchronization

- Source certification branch/head: `origin/codex/h3-b05-224-processor-binding-certification-gen3-20261005@e58dc66c70e878f43bda18c3e6ab70b964d28a0d`.
- Diagnostic base: `integration/h3-a07-verified-adoption-20261005@6a006e7153011cb6aac925ff9f63a9edc22cdd37`.
- Start fetch completed; active branch equaled its upstream. `main` equaled `origin/main@9f95b25f93cf6e5011b966209d882bc0fb2e60e6`.
- Worktree contained pre-existing untracked artifacts; preserved. No product/contract paths were changed.
- Task-specific verification: receipt parsed with `python3 -m json.tool`; Gen3 harness SHA-256 and Git blob OID recomputed from the evidence blob and matched frozen-config values; task-report `git diff --check` passed. `bash scripts/verify-workspace.sh` returned 1 only for `local branch is not main`; all remaining checks passed, including high-confidence tracked-file secret scan (`zero matches`).
- Non-force durability: commit `1cd4f3cd` contains exactly the two authorized diagnostic files and is an ancestor of active execution branch tip `086074428f48c26f21148f41ca7bd86dd0fcb7e3`; after fetch, local and remote active branch SHAs were equal. Canonical `main` and `origin/main` both remained `9f95b25f93cf6e5011b966209d882bc0fb2e60e6`.

**Next action:** any use of this binding in candidate identity requires a separately approved contract amendment. If only refreshing the candidate-admission evidence refs/status is desired, that also requires its own exact authorized write scope; no admission may be inferred from this report.
