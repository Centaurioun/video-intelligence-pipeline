# TASK PACKET V5 — Semantic-Space and Retrieval-Generation Identity Binding

**Packet ID:** `VIP-REAL-SOURCE-FVS-SEMANTIC-IDENTITY-V5-20260921`  
**Executor:** NEW Codex instance  
**Execution branch:** `integration/real-source-fvs-integration-v1`  
**Verified remote head before V5:** `f2480ddf13a0c7e6f779eaebc84f4edca5dd6a75`  
**Latest verified product head before V5:** `cf3ad5a5656c484fa300e3a1aec3d2e408ab103c`  
**Owner-approved design:** `20e7630b67901783a299b6f0168b3ac494caa0f6`  
**Owner-approved implementation plan:** `cc55653ecfe5130997c94561ecb352ea36200a7d`  
**V4 packet:** `d2bf9ffca0659eaa073b5b50751412d22368360b:docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/TASK_PACKET_V4_AUTH_EVIDENCE.md`  
**Canonical main observed:** `aed09ca6404c20609d6d14bd11e46e8392254fb9`

---

## 1. Disposition

V4 successfully closed the two V4 boundaries:

- exact owner authorization now executes before local model/runtime construction and owner operation scope is preserved;
- Gate-3 refinement evidence digest is recomputed and source-probe authority is cross-bound.

Independent post-V4 review found one final identity-binding inconsistency in the semantic retrieval provenance path.

Treat current state as:

`PARTIALLY_VERIFIED / V5_SEMANTIC_IDENTITY_BINDING_REQUIRED`

Do **not** authorize real media yet.

This is a narrow identity correction, not a new architecture/design task.

---

## 2. Verified defect A — owner `semantic_space_id` is required but never validated as the real semantic-space identity

The extended owner authorization requires a non-null `semantic_space_id`.

However:

- `require_prepare_authorization(...)` does not compare the owner value to the actual deterministic semantic-space ID;
- the post-runtime call to `require_prepare_authorization(...)` only passes model identity/revision/weights;
- the V4 final cert therefore overstates `POST_RUNTIME_SEMANTIC_SPACE_REVALIDATION=PASS`.

The repository already defines the canonical identity:

`persistent_local_index.model_space.semantic_space_id(space)`

which hashes the complete immutable `SemanticSpace`, including more than model revision/weights (for example processor/image/text preprocessing and embedding-space contract fields).

A different semantic space with the same model identity/revision/weights must not satisfy an authorization scoped to another semantic space.

---

## 3. Verified defect B — service compares `semantic_space_id` to `frozen_revision`

Current `src/vip_fvs/real_source_service.py::_validate_prepare_authorization` derives:

```
"semantic_space_id": str(
    getattr(semantic_space, "space_id",
            getattr(semantic_space, "frozen_revision", ""))
)
```

The runtime `SemanticSpace` dataclass has no `space_id` field.

Its canonical ID is produced by:

`persistent_local_index.model_space.semantic_space_id(semantic_space)`.

Therefore the current fallback compares owner `semantic_space_id` to the model frozen revision, not to semantic-space identity.

Current fixtures hide this by setting `semantic_space_id = frozen_revision`.

---

## 4. Verified defect C — ReviewBundle generation provenance writes revision aliases instead of actual retrieval generation/space IDs

The retrieval adapter already returns:

- `LocalSemanticResult.generation_id`
- `LocalSemanticResult.space_id`

where `space_id` comes from `build_generation_spec(semantic_space)` and `generation_id` is deterministically derived from semantic-space + sampling policy.

Current `prepare_real_source()` instead writes:

```
generation_id = semantic_space.frozen_revision
semantic_space_id = getattr(semantic_space, "space_id", generation_id)
```

Thus a ReviewBundle can record model revision strings where the approved design requires actual semantic-space/generation identities.

This weakens the dependency digest and stale detection for model/processor/semantic-space/index-generation changes.

Approved design §8 explicitly says ReviewBundle generation retains generation IDs and semantic-space ID and becomes stale if model/processor/semantic-space/generation/index identities change.

---

## 5. Required correction — use one canonical semantic identity end-to-end

Use existing repository identity functions. Do not invent a second identity scheme.

### 5.1 Canonical semantic-space ID

Use:

`persistent_local_index.model_space.semantic_space_id(space)`

for the actual semantic-space ID.

The same exact value must be used/validated at all relevant boundaries:

1. owner prepare authorization;
2. post-runtime semantic-space validation;
3. real-source service authorization defense-in-depth;
4. retrieval result `space_id`;
5. ReviewBundle `generation.semantic_space_id`.

### 5.2 Retrieval generation identity

For an actual retrieval result, ReviewBundle must use:

- `retrieved.generation_id`;
- `retrieved.space_id`.

Do not synthesize those values from model revision.

Before sealing the ReviewBundle, require:

`retrieved.space_id == semantic_space_id(request.runtime.semantic_space)`

and owner authorization `semantic_space_id` equals that same value.

Any mismatch is fail-closed.

### 5.3 Generation/index provenance

Retain the actual retrieval `generation_id` in ReviewBundle generation provenance.

If current `index_digest` is intentionally the approved root/scope identity rather than a generation-manifest digest, do not broaden this V5 into an index redesign. The V5 requirement is only that semantic-space ID and retrieval generation ID are genuine and consistent.

---

## 6. TDD — RED first

Before product edits, add focused failing tests.

At minimum:

1. construct two `SemanticSpace` values with the same model identity/revision/weights but a different processor/preprocessing contract; owner authorization for space A must not authorize runtime space B;

2. owner `semantic_space_id=frozen_revision` must fail unless that string coincidentally equals the true canonical semantic-space ID;

3. owner authorization with the true `semantic_space_id(space)` must pass the post-runtime validator;

4. service-level defense-in-depth must reject an authorization whose `semantic_space_id` differs from `semantic_space_id(request.runtime.semantic_space)`;

5. retrieval result `space_id` must equal the canonical runtime semantic-space ID or prepare fails;

6. ReviewBundle `generation.semantic_space_id` equals `retrieved.space_id`;

7. ReviewBundle `generation.generation_id` equals `retrieved.generation_id`;

8. changing only processor/image/text preprocessing identity changes semantic-space ID and therefore changes ReviewBundle dependency identity / produces stale-or-new dependencies rather than silently reusing the old semantic identity;

9. preserve the full generated prepare -> ACCEPT -> REAL plan -> preview -> verifier -> QC -> receipt integration GREEN without any Gate-3 authority monkeypatch.

Capture RED evidence before implementation.

---

## 7. Minimal implementation

### 7.1 Pre/post runtime authorization

The owner authorization artifact may continue to carry `semantic_space_id`.

Pre-runtime validation can validate the static model fields already available.

After `_real_runtime(args)` returns, compute:

`actual_space_id = semantic_space_id(runtime.semantic_space)`

and require:

`owner_authorization.semantic_space_id == actual_space_id`

before probe, retrieval, indexing or refinement proceeds.

Do not claim post-runtime semantic-space validation from model revision/weights equality alone.

### 7.2 Service defense-in-depth

Replace the `frozen_revision` fallback with the canonical semantic-space identity function.

Require the request authorization semantic-space ID to equal the canonical ID of `request.runtime.semantic_space`.

### 7.3 Retrieval result binding

After `retrieve_local_semantic(...)` returns, require:

- `retrieved.space_id == canonical_runtime_space_id`;
- `retrieved.generation_id` is a non-empty deterministic retrieval-generation identity.

Use those actual values in the ReviewBundle.

### 7.4 ReviewBundle provenance

Write:

```
generation["semantic_space_id"] = retrieved.space_id
generation["generation_id"] = retrieved.generation_id
```

Preserve the existing model identity/revision/weights/processor fields.

Do not alter the approved ReviewBundle schema shape.

---

## 8. Scope boundaries

Continue on:

`integration/real-source-fvs-integration-v1`

No real/developer/archive/protected media.

Do not access:

`/Users/yusuf/Movies/kolaj-1-uzun.mp4`.

No real preview.

No provider/cloud/network calls.

No model download/change.

No dependency installation.

No production export.

No Gate promotion.

No canonical-main merge/write.

No destructive Git.

Generated local fixtures only.

---

## 9. Verification

After GREEN:

- focused V5 semantic-identity tests;
- full `tests/vip_fvs`;
- full `tests/gate0`;
- persistent local-index tests;
- relevant Gate-3 authority/refinement/plan regressions;
- Gate-3 synthetic regression;
- `git diff --check`;
- repository secret/forbidden-artifact checks;
- clean worktree;
- normal push;
- fetch;
- exact local/remote equality.

Use the already available repository runtime. No dependency installation.

---

## 10. Fresh final review

Freeze one candidate product SHA.

Fresh independent review must explicitly verify:

- canonical semantic-space ID comes from the repository's existing `semantic_space_id(space)`;
- owner authorization is compared to the actual post-runtime semantic-space ID;
- service defense-in-depth uses the same canonical ID;
- retrieval `space_id` matches runtime space;
- ReviewBundle writes actual retrieval `space_id` and `generation_id`;
- no `frozen_revision` alias remains where semantic-space/generation identity is required;
- full generated vertical chain remains green;
- no real media/provider/model download/preview/production execution occurred.

Persist actual review memo paths.

---

## 11. Terminal condition

Return READY only when this identity chain is closed.

Success token:

`REAL_SOURCE_FVS_V5_SEMANTIC_IDENTITY_READY`

Terminal envelope:

```
REAL_SOURCE_FVS_V5_SEMANTIC_IDENTITY_DISPOSITION=READY
BRANCH=integration/real-source-fvs-integration-v1
HEAD=<sha>
REMOTE_HEAD=<sha>
LOCAL_REMOTE_EQUAL=YES
PRODUCT_HEAD=<sha>
OWNER_AUTH_CANONICAL_SEMANTIC_SPACE_ID=PASS
POST_RUNTIME_SEMANTIC_SPACE_ID_REVALIDATION=PASS
SERVICE_SEMANTIC_SPACE_ID_DEFENSE_IN_DEPTH=PASS
RETRIEVAL_SPACE_ID_MATCHES_RUNTIME=PASS
REVIEW_BUNDLE_ACTUAL_SPACE_ID=PASS
REVIEW_BUNDLE_ACTUAL_GENERATION_ID=PASS
NO_FROZEN_REVISION_ID_ALIAS=PASS
PREPARE_TO_PLAN_WITHOUT_MONKEYPATCH=PASS
FULL_GENERATED_FIXTURE_VERTICAL_CHAIN=PASS
REAL_PREVIEW_RECEIPT_SCOPE=LOCAL_REAL_NON_PRODUCTION_PREVIEW
REAL_PREVIEW_EXPORT_ELIGIBLE=NO
REAL_PREVIEW_PRODUCTION_ELIGIBLE=NO
VIP_FVS_TESTS=<summary>
GATE0_TESTS=<summary>
PERSISTENT_INDEX_TESTS=<summary>
GATE3_AUTHORITY_PLAN_REGRESSION=<summary>
GATE3_SYNTHETIC_REGRESSION=<summary>
FINAL_REVIEW_MEMOS=<actual committed paths>
REAL_MEDIA_SOURCE_ACCESSED=NO
REAL_MEDIA_PREVIEW_EXECUTED=NO
PROVIDER_NETWORK_ACTIVITY=NO_OBSERVED
MODEL_DOWNLOAD=NO
CANONICAL_MAIN_CHANGED=NO
NEXT_REQUIRED_OWNER_DECISION=Whether to authorize the exact developer-local real-source prepare acceptance run; preview remains separately unauthorized.
```

If blocked, push safe work and report the exact blocker.

Do not request or execute real-media authorization during V5.
