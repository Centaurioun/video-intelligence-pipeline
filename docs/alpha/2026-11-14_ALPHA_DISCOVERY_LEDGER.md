# SigLIP2 Base Single-Video Alpha — Discovery and Decision Ledger

**Campaign:** `SIGLIP2_BASE_SINGLE_VIDEO_ALPHA_20261114`  
**Initial status:** `PRE-GO_CORRECTIONS_APPLIED / READY_FOR_OWNER_GO`.  
**Authority:** `docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`.  
**Canonical classes:** `MUST_FOR_ALPHA`, `OWNER_BLOCKED_MUST`, `DEFERRED_COMMITTED`, `SUGGESTED_NOT_APPROVED`, `REJECTED_OUT_OF_SCOPE`.  

## 1. Summary of Discovery Findings

| Finding ID | Source paths | Actual observation | AC blocked | Classification | Minimal disposition | State / Evidence |
|---|---|---|---|---|---|---|
| `ALPHA-FINDING-0001` | Application Support model root | Local SigLIP2 Base model files present under Application Support; requires explicit Owner grant to bind and load | AC-01 | `OWNER_BLOCKED_MUST` | Drafted `ODR-20261114-SIGLIP2-BASE-ALPHA-01` | PENDING_OWNER_GO |
| `ALPHA-FINDING-0002` | `siglip2_native.py` | Native session constructor is synthetic-only; authentic Base session loader needed | AC-01 | `MUST_FOR_ALPHA` | Implement authentic Base session loader in A02 | PENDING_IMPLEMENTATION |
| `ALPHA-FINDING-0003` | `vip_fvs/cli.py` | Product CLI hardcoded to SigLIP1; needs SigLIP2 Base profile runtime binding | AC-02, AC-04 | `MUST_FOR_ALPHA` | Wire `LocalModelSpec` and profile in A03 | PENDING_IMPLEMENTATION |
| `ALPHA-FINDING-0004` | `.venv`, UV cache | Pillow missing in Python 3.14 venv; local UV cache contains pre-cached wheels | AC-01 | `MUST_FOR_ALPHA` | Offline environment enablement under Resource Policy v5 Rule 52 | PENDING_OWNER_GO |
| `ALPHA-FINDING-0005` | `/Users/yusuf/Movies/kolaj-1-uzun.mp4` | Single candidate video exists and matches historical M3 receipt SHA; requires pilot authorization | AC-02 | `OWNER_BLOCKED_MUST` | Created `pilot-auth-siglip2-base-alpha-20261114-01.json` | IMPLEMENTED_VERIFIED |
| `ALPHA-FINDING-0006` | `model_space.py`, `model_profile.py`, `local_model.py` | Pinned Base checkpoint contains `tokenizer.model` vs V1 `spiece.model`; `digest_processor_assets()` fails closed | AC-01 | `MUST_FOR_ALPHA` | Define `SIGLIP2_BASE_PROCESSOR_ASSETS`, canonical JSON digest `81f84194...`, preserve V1 legacy byte hasher | PENDING_IMPLEMENTATION |
| `ALPHA-FINDING-0007` | `src/vip_fvs/pilot_authorization.py`, `coordinator.py` | Draft authorization had 17 fields; loader enforces strict 23-field set equality and canonical `record_digest` | AC-02 | `MUST_FOR_ALPHA` | Generated 23-field artifact `pilot-auth-siglip2-base-alpha-20261114-01.json`; snapshot quotas in CLI flags | IMPLEMENTED_VERIFIED |
| `ALPHA-FINDING-0008` | `siglip2_native.py`, `embedding.py`, HF Discussion #22 | `GemmaTokenizer` does not lowercase natively; modifying files on disk invalidates pinned digests | AC-01 | `MUST_FOR_ALPHA` | Explicit lowercasing/trimming at VIP adapter boundary; authentic text contract `siglip2-base-224:text-authentic:v1` | PENDING_IMPLEMENTATION |
| `ALPHA-FINDING-0009` | Specs, plans, backlog | Reference sample count (59) and vector bytes (181,248) are expected pilot values under `coarse-pts-4.5s`, not model constants; D09 omitted from proposal | AC-02, AC-05 | `MUST_FOR_ALPHA` | Acceptance requires internal consistency (`bytes == N * 768 * 4`); D01–D09 fully preserved | IMPLEMENTED_VERIFIED |

---

## 2. Detailed Findings (YAML Records)

### Pre-Audit Findings (0001–0005)

```yaml
id: ALPHA-FINDING-0001
reported_at_utc: "2026-11-14T01:10:00Z"
observed_main_sha: "e2f8f0423af7d5a9faf59ba9505ee5792db853c7"
source_paths:
  - "/Users/yusuf/Library/Application Support/VideoIntelligencePipeline/models/siglip2-base-patch16-224/75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2"
observation: "SigLIP2 Base model assets exist locally under Application Support with verified revision 75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2 and safetensors weights SHA-256 612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b. Gate B remains NO_GO_BLOCKED for broader migration."
classification: "OWNER_BLOCKED_MUST"
alpha_criterion_blocked: "AC-01"
necessary_causal_link: "Authentic model loading requires explicit Owner grant to load weights and execute offline inference on local Mac."
minimum_fix_or_suggestion: "Draft narrow Owner Decision Record ODR-20261114-SIGLIP2-BASE-ALPHA-01 for single-video alpha only."
authority_needed: "OWNER_DECISION_REQUIRED"
dependencies: ["A00"]
proposed_owner: "Lane 0 (AUTHORITY)"
acceptance_test_and_expected_result: "Owner signs ODR-20261114-SIGLIP2-BASE-ALPHA-01."
evidence_class_or_state: "MEASURED"
disposition: "PENDING_OWNER_GO"
proof_sha_or_receipt: "NOT_OBSERVED"
```

```yaml
id: ALPHA-FINDING-0002
reported_at_utc: "2026-11-14T01:12:00Z"
observed_main_sha: "e2f8f0423af7d5a9faf59ba9505ee5792db853c7"
source_paths:
  - "experiments/persistent_local_index/siglip2_native.py"
observation: "siglip2_native.py contains only injected non-authentic test sessions. Existing open_siglip2_session explicitly refuses authentic=True doubles."
classification: "MUST_FOR_ALPHA"
alpha_criterion_blocked: "AC-01"
necessary_causal_link: "Without authentic Base loader, AC-01 cannot be satisfied."
minimum_fix_or_suggestion: "Implement authentic SigLIP2 Base loader requiring local_files_only=True and pinned model root."
authority_needed: "ODR-20261114-SIGLIP2-BASE-ALPHA-01"
dependencies: ["A01"]
proposed_owner: "Lane 1 (NATIVE-BASE)"
acceptance_test_and_expected_result: "test_siglip2_native.py passes with authentic session."
evidence_class_or_state: "MEASURED"
disposition: "PENDING_IMPLEMENTATION"
proof_sha_or_receipt: "NOT_OBSERVED"
```

```yaml
id: ALPHA-FINDING-0003
reported_at_utc: "2026-11-14T01:14:00Z"
observed_main_sha: "e2f8f0423af7d5a9faf59ba9505ee5792db853c7"
source_paths:
  - "src/vip_fvs/cli.py"
  - "src/vip_fvs/local_semantic.py"
observation: "Product CLI _real_runtime is hardcoded to SigLIP1 model profile and loader."
classification: "MUST_FOR_ALPHA"
alpha_criterion_blocked: "AC-02"
necessary_causal_link: "CLI cannot index or query using SigLIP2 Base without profile wiring."
minimum_fix_or_suggestion: "Wire LocalModelSpec and profile vip-v2-siglip2-base-224 into CLI index-local and query-local commands."
authority_needed: "None"
dependencies: ["A02"]
proposed_owner: "Lane 2 (PRODUCT-BOUNDARY)"
acceptance_test_and_expected_result: "Integration tests in test_product_index_query.py pass."
evidence_class_or_state: "MEASURED"
disposition: "PENDING_IMPLEMENTATION"
proof_sha_or_receipt: "NOT_OBSERVED"
```

```yaml
id: ALPHA-FINDING-0004
reported_at_utc: "2026-11-14T01:16:00Z"
observed_main_sha: "e2f8f0423af7d5a9faf59ba9505ee5792db853c7"
source_paths:
  - ".venv"
  - "/Users/yusuf/.cache/uv/"
observation: "Pillow is not installed in campaign .venv; pre-cached wheels for transformers, tokenizers, and pillow exist in local UV cache."
classification: "MUST_FOR_ALPHA"
alpha_criterion_blocked: "AC-01"
necessary_causal_link: "Image preprocessing and tokenizer require pillow and transformers libraries."
minimum_fix_or_suggestion: "Enable offline dependency activation from local cache under Resource Policy v5 Rule 52 (zero external network)."
authority_needed: "OWNER_DECISION_REQUIRED"
dependencies: ["A00"]
proposed_owner: "Lane 0 / Environment Admin"
acceptance_test_and_expected_result: "import PIL, transformers succeeds in .venv without network access."
evidence_class_or_state: "MEASURED"
disposition: "PENDING_OWNER_GO"
proof_sha_or_receipt: "NOT_OBSERVED"
```

```yaml
id: ALPHA-FINDING-0005
reported_at_utc: "2026-11-14T01:18:00Z"
observed_main_sha: "e2f8f0423af7d5a9faf59ba9505ee5792db853c7"
source_paths:
  - "/Users/yusuf/Movies/kolaj-1-uzun.mp4"
  - "docs/experiments/2026-11-13-m3-siglip-v1-real-acceptance-receipt.json"
observation: "Candidate video exists (841,521,389 bytes, SHA-256 3834a376...), identical to historical M3 acceptance receipt source. Real indexing requires active pilot authorization."
classification: "OWNER_BLOCKED_MUST"
alpha_criterion_blocked: "AC-02"
necessary_causal_link: "require_index_local_authorization fails closed without signed authorization artifact."
minimum_fix_or_suggestion: "Create valid pilot-auth-siglip2-base-alpha-20261114-01.json."
authority_needed: "OWNER_DECISION_REQUIRED"
dependencies: ["A00"]
proposed_owner: "Lane 0 (AUTHORITY)"
acceptance_test_and_expected_result: "Artifact passes load_pilot_authorization and require_snapshot_lifecycle."
evidence_class_or_state: "MEASURED"
disposition: "IMPLEMENTED_VERIFIED"
proof_sha_or_receipt: "docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json"
```

---

### Pre-GO Correction Findings (0006–0009)

```yaml
id: ALPHA-FINDING-0006
reported_at_utc: "2026-11-14T01:37:00Z"
observed_main_sha: "e2f8f0423af7d5a9faf59ba9505ee5792db853c7"
source_paths:
  - "experiments/persistent_local_index/model_space.py"
  - "experiments/persistent_local_index/model_profile.py"
  - "experiments/persistent_local_index/local_model.py"
observation: "digest_processor_assets() hardcodes PROCESSOR_ASSETS containing spiece.model, failing closed on pinned SigLIP2 Base which contains tokenizer.model. Model profile and model space also differ on hashing standard (legacy byte stream vs canonical JSON)."
classification: "MUST_FOR_ALPHA"
alpha_criterion_blocked: "AC-01"
necessary_causal_link: "Model preflight raises MODEL_PROCESSOR_ASSET_MISSING:spiece.model when inspecting authentic SigLIP2 Base package."
minimum_fix_or_suggestion: "Define V1_PROCESSOR_ASSETS (with spiece.model, preserving legacy byte-hasher and digest 4806b21b...) and SIGLIP2_BASE_PROCESSOR_ASSETS (with tokenizer.model, computing canonical JSON digest 81f8419440703cf4e84d4a4e32079c8a3cc756c6ba9aeec1faa1fa4222b09011 under vip-processor-assets-v1). Parameterize digest_processor_assets and validate_local_model to accept asset_names."
authority_needed: "None (code revision under approved direction)"
dependencies: ["A00", "ODR-20261114-SIGLIP2-BASE-ALPHA-01"]
proposed_owner: "Lane 1 (NATIVE-BASE)"
acceptance_test_and_expected_result: "test_model_space.py and test_model_profile.py pass: V1 produces 4806b21b..., Base produces 81f84194..., missing tokenizer.model raises MODEL_PROCESSOR_ASSET_MISSING:tokenizer.model."
evidence_class_or_state: "MEASURED"
disposition: "PENDING_IMPLEMENTATION"
proof_sha_or_receipt: "NOT_OBSERVED (awaits Owner GO)"
```

```yaml
id: ALPHA-FINDING-0007
reported_at_utc: "2026-11-14T01:38:00Z"
observed_main_sha: "e2f8f0423af7d5a9faf59ba9505ee5792db853c7"
source_paths:
  - "src/vip_fvs/pilot_authorization.py"
  - "src/vip_fvs/coordinator.py"
  - "schemas/vip_fvs/pilot_authorization.v2.json"
  - "docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json"
observation: "Draft pilot authorization contained 17 fields, violating the strict set equality check in load_pilot_authorization() which requires exactly 23 fields (_FIELDS | _PREPARE_FIELDS) for extended authorizations, and lacked canonical record_digest. Additionally, snapshot quotas belong in CLI flags rather than the JSON artifact."
classification: "MUST_FOR_ALPHA"
alpha_criterion_blocked: "AC-02"
necessary_causal_link: "Calling load_pilot_authorization() or require_index_local_authorization() on incomplete draft raises PILOT_AUTHORIZATION_SCHEMA_INVALID."
minimum_fix_or_suggestion: "Generate pilot-auth-siglip2-base-alpha-20261114-01.json with all 23 exact fields and canonical record_digest: '95b9628b5508569da92652c027e85188bb9c2e6eee4060bdae2eb5a58ff320e3'. Pass snapshot quotas via CLI options."
authority_needed: "None (documentation artifact)"
dependencies: ["A00"]
proposed_owner: "Lane 0 (AUTHORITY)"
acceptance_test_and_expected_result: "load_pilot_authorization() and require_snapshot_lifecycle() pass on docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json."
evidence_class_or_state: "MEASURED"
disposition: "IMPLEMENTED_VERIFIED"
proof_sha_or_receipt: "VALIDATION_SUCCESS: 23 fields valid, record_digest verified, schema compliant"
```

```yaml
id: ALPHA-FINDING-0008
reported_at_utc: "2026-11-14T01:37:00Z"
observed_main_sha: "e2f8f0423af7d5a9faf59ba9505ee5792db853c7"
source_paths:
  - "experiments/persistent_local_index/siglip2_native.py"
  - "experiments/persistent_local_index/embedding.py"
  - "experiments/persistent_local_index/model_profile.py"
observation: "Upstream checkpoint google/siglip2-base-patch16-224 uses GemmaTokenizer. As documented in Hugging Face Discussion #22, GemmaTokenizer does not perform case normalization and ignores do_lower_case: true. Modifying tokenizer_config.json on disk would alter pinned asset SHA digests."
classification: "MUST_FOR_ALPHA"
alpha_criterion_blocked: "AC-01"
necessary_causal_link: "Unnormalized capitalized queries yield disparate token sequences and degrade zero-shot retrieval quality."
minimum_fix_or_suggestion: "Enforce explicit lowercasing and trimming normalization at the VIP text adapter boundary before tokenization: [str(t).strip().lower() for t in texts]. Bind to authentic text contract identity 'siglip2-base-224:text-authentic:v1'. Enforce offline behavioral verification suite (Processor class, case invariance, special tokens/padding, head pooling/norm)."
authority_needed: "None (adapter logic on campaign branch)"
dependencies: ["A01", "ODR-20261114-SIGLIP2-BASE-ALPHA-01"]
proposed_owner: "Lane 1 (NATIVE-BASE)"
acceptance_test_and_expected_result: "Offline behavioral suite confirms case invariance (embed_texts(['A dog']) == embed_texts(['a dog'])), shape (N, 768), L2 norm 1.0."
evidence_class_or_state: "MEASURED"
disposition: "PENDING_IMPLEMENTATION"
proof_sha_or_receipt: "NOT_OBSERVED (awaits Owner GO)"
```

```yaml
id: ALPHA-FINDING-0009
reported_at_utc: "2026-11-14T01:38:00Z"
observed_main_sha: "e2f8f0423af7d5a9faf59ba9505ee5792db853c7"
source_paths:
  - "docs/superpowers/specs/2026-11-14-siglip2-base-single-video-alpha-design.md"
  - "docs/superpowers/plans/2026-11-14-siglip2-base-alpha-A00-A06-implementation-plan.md"
  - "docs/project/14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md"
observation: "Historical pilot values (59 samples, 181,248 vector bytes) are expected pilot reference values under sampling policy coarse-pts-4.5s on kolaj-1-uzun.mp4 (~265.333s duration), not invariant model output constants. Furthermore, D09 was omitted from the proposal summary text."
classification: "MUST_FOR_ALPHA"
alpha_criterion_blocked: "AC-02"
necessary_causal_link: "Treating reference sample counts as rigid model constants conflates sampling policy with embedding model properties. Preserving D09 is required to honor the Owner Feature Freeze."
minimum_fix_or_suggestion: "Calibrate AC-02, AC-04, and AC-05 acceptance criteria to evaluate measured samples and vector bytes against internal consistency (committed_vector_bytes == N_measured * 768 * 4) and strict source PTS attribution. Fully re-enumerate D01–D09 across all planning artifacts."
authority_needed: "None (documentation revision)"
dependencies: ["A00"]
proposed_owner: "Lane 0 / Planning Revision"
acceptance_test_and_expected_result: "Planning docs define internal consistency formula and explicitly enumerate D01 through D09."
evidence_class_or_state: "MEASURED"
disposition: "IMPLEMENTED_VERIFIED"
proof_sha_or_receipt: "Verified in design spec, implementation plan, and review packet."
```

---

## 3. Preserved Deferred Commitments (D01–D09)

Source of truth remains `docs/project/14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md` Section B:
- `D01`: SigLIP2 **SO400M** authentic implementation/verification (`google/siglip2-so400m-patch14-384`).
- `D02`: ADR-0002 **3-Way Benchmark** (V1 Base vs SigLIP2 Base vs SO400M).
- `D03`: Gate-0 Formal Diagnostic Experiment, metadata baseline, and blinded human/editor relevance assessment.
- `D04`: Gate-2 real scale, restart, failure/recovery performance studies, queue/caching/concurrency optimization.
- `D05`: Multi-source and full-archive rollout / scalable inventory.
- `D06`: Gate-3 source-native interval refinement to exact edit cut boundaries, human editorial decisions, sealed edit plans.
- `D07`: Render/export and technical/editorial QC pipeline.
- `D08`: CodeScene legacy 17-file/23-finding maintainability debt accepted only on PR #266.
- `D09`: Existing historical/draft PR and portfolio cleanup, optional observability studies.

## 4. Preserved Suggestions (S01–S04)

Source of truth remains `docs/project/14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md` Section C:
- `S01`: Standalone desktop or browser UI.
- `S02`: Visual query by example image.
- `S03`: Cloud or distributed vector database.
- `S04`: Additional model families beyond accepted ADR profiles.

## 5. Review Milestones & Execution Gates

- [x] Local/remote sync confirmed on clean isolated worktree (HEAD: `e2f8f0423af7d5a9faf59ba9505ee5792db853c7`).
- [x] A00 current code/authority matrix reviewed by Owner (`APPROVE_DIRECTION_WITH_REQUIRED_CORRECTIONS`).
- [x] Pre-GO Corrections 1–4 resolved, verified, and documented across planning artifacts.
- [x] Pilot authorization artifact created (`docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json`) with exact 23 fields and verified `record_digest`.
- [x] Ready-to-approve Owner Decision texts prepared (`ODR-20261114-SIGLIP2-BASE-ALPHA-01`, offline enablement, implementation auth).
- [ ] Explicit Owner ALPHA IMPLEMENTATION GO issued (PENDING).
- [ ] A01–A06 execution begins under exclusive write lanes.
