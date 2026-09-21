# TASK PACKET V3 — Real-Source FVS Prepare→Plan Authority Integration

**Packet ID:** `VIP-REAL-SOURCE-FVS-PREPARE-PLAN-AUTHORITY-V3-20260921`  
**Executor:** existing Codex main orchestrator for the real-source FVS implementation  
**Execution branch:** `integration/real-source-fvs-integration-v1`  
**Verified remote head before V3:** `d7d5da59ba50d40b8a9b73a0492f06206c436720`  
**Latest verified product head before V3:** `9e5e9921f68e5ad233691aebc0d29122cc0fa2e5`  
**Owner-approved design:** `20e7630b67901783a299b6f0168b3ac494caa0f6`  
**Owner-approved implementation plan:** `cc55653ecfe5130997c94561ecb352ea36200a7d`  
**V2 residual packet:** `bbd0f5f659af607354e86b1c95f63d1d29cd17e0:docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/TASK_PACKET_V2_RESIDUAL.md`  
**Canonical main observed before V3:** `aed09ca6404c20609d6d14bd11e46e8392254fb9`

---

## 1. Disposition

The V2 residual verifier/QC work materially improved the preview tail, but independent post-run review found a more upstream integration defect that prevents the approved two-phase service from being considered functionally complete.

Treat current state as:

`PARTIALLY_VERIFIED / PREPARE_PLAN_AUTHORITY_REMEDIATION_REQUIRED`

Do **not** authorize real-source prepare yet.

This is not new architecture. The approved design and plan already specify the missing behavior. Use receiving-code-review, systematic-debugging, TDD, bounded remediation, fresh review, and verification-before-completion.

No real media is authorized.

---

## 2. Verified defect A — Task 3 bypasses the approved refinement adapter

Approved design §7 requires:

`refine_retrieval_candidate(...)`

to receive the named source path/revision/stream/integer PTS bounds and emit a `MEASURED`, `source_pts`, **binding-eligible** refinement only after byte-bound remeasurement and source immutability confirmation.

Approved plan Task 3 explicitly says to compose:

- `probe_real_source`
- real local retrieval
- `refine_retrieval_candidate`

Current `src/vip_fvs/real_source_service.py` does not call `refine_retrieval_candidate`.

Instead it constructs a simplified refinement dictionary directly from probe PTS:

```
{
  refinement_id,
  status="MEASURED",
  source_revision_id,
  selected_stream_index,
  source_pts_interval,
  timebase,
  attempt_id,
  evidence_artifact_ref=probe.canonical_probe_artifact_ref,
  evidence_digest=probe.probe_digest,
  evidence_class="MEASURED"
}
```

That ReviewBundle summary is useful review metadata, but it is not itself a Gate-3 binding refinement record.

It lacks the byte-bound Gate-3 refinement authority shape such as the production refinement attempt marker and binding-validation evidence required by `gate3.refinement.is_binding_eligible()`.

---

## 3. Verified defect B — Task 5 consumes the wrong refinement authority object

Current `src/vip_fvs/real_plan.py::build_real_edit_plan()` extracts:

`bundle.payload["refinement"]`

and calls:

`gate3.refinement.is_binding_eligible(ref)`

on that ReviewBundle summary.

Therefore the natural production path:

`prepare_real_source -> ReviewBundle -> ACCEPT -> build_real_edit_plan`

cannot establish Gate-3 binding eligibility from the object Task 3 currently persists.

The unit tests conceal this by monkeypatching:

`gate3.refinement.is_binding_eligible = lambda record: True`

See `tests/vip_fvs/unit/test_real_plan.py::_binding_fixture`.

The public preview generated-fixture integration test also does not prove the real prepare→plan handoff: it manually constructs a ReviewBundle and monkeypatches the binding predicate before `build_real_edit_plan()`.

A test-only bypass is not authority.

---

## 4. Verified defect C — prepare authorization is not the approved exact scoped authorization

Approved plan Task 3 specifies `RealSourceAuthorization` scoped to exact source revision/digest plus query/model/index/refinement policy.

Approved design §13 requires distinct, current decisions scoped to exact source revisions/artifact digests.

Current CLI `prepare-real` treats `--pilot-authorization` as an opaque value and constructs only reference strings.

Current `prepare_real_source()` effectively checks only that `request.authorization is not None`; it does not validate an exact current prepare authorization against:

- source revision;
- source SHA-256;
- selected stream where scoped;
- query digest;
- model identity/revision/weights;
- semantic/index scope;
- local-only/no-provider policy;
- expiry/revocation if the authorization contract carries them.

Do not run an owner-authorized real acceptance operation through an opaque string gate.

---

## 5. Verified defect D — dormant verifier tail fallback is too permissive

Normal current real prepare refuses a hit with no later measured PTS, so the unsafe branch is not normally reached.

However V2 verifier currently accepts a final measured PTS interval when there is no following PTS if merely:

`end > start`

This is weaker than the existing Gate-3 tail authority contract.

`src/gate3/refinement.py` requires a stream-tail end to be re-derived from measured container facts / `duration_ts`, with tail evidence and exact recomputed end equality.

A verifier must not admit a manually supplied or stale tail interval that the governing temporal contract would refuse.

Either:

1. explicitly refuse tail intervals in this FVS version, consistent with current prepare behavior; or
2. support them only by reusing the existing measured Gate-3 tail derivation and exact end-boundary evidence.

Do not retain arbitrary `end > start` fallback.

---

## 6. Required remediation architecture — use the approved seams, do not invent new ones

### 6.1 Task 3 must produce durable binding refinement evidence

Refactor `prepare_real_source()` to actually compose the approved `refine_retrieval_candidate()` boundary.

The semantic hit remains:

- `MATCHED`
- semantic locator only
- `binding_eligible=false`

The measured refinement must be produced by the real refinement adapter against the named source bytes and must satisfy the real Gate-3 binding predicate without monkeypatching.

Persist the authoritative measured refinement as a durable canonical artifact.

Preserve the ReviewBundle's approved compact refinement summary shape.

Use `refinement.evidence_artifact_ref` / `evidence_digest` to bind that summary to the full authoritative measured refinement artifact (or an equally strong approved representation), rather than treating the summary itself as the binding record.

The persisted full refinement must remain attributable to:

- exact source revision;
- exact source SHA;
- selected stream;
- exact source timebase;
- measured source PTS interval;
- source-native measurement evidence;
- attempt/tool identity;
- byte-bound validation.

### 6.2 Task 5 must resolve and validate the authoritative refinement

`build_real_edit_plan()` must not call the binding predicate on the compact ReviewBundle summary.

Instead it must:

1. load/resolve the authoritative refinement artifact pinned by the sealed ReviewBundle;
2. verify its digest against `refinement.evidence_digest`;
3. verify exact agreement between full refinement and ReviewBundle summary for source revision/SHA, stream, timebase, refinement identity and PTS interval;
4. run the real `gate3.refinement.is_binding_eligible()` predicate on the authoritative record with no monkeypatch;
5. refuse if named bytes/evidence are unavailable or no longer validate;
6. pin the authoritative binding refinement/evidence into the REAL EditPlanRevision;
7. preserve `export_eligible=false`.

No predicate override, monkeypatch, temporary assignment, or test-only compatibility seam may create production authority.

If current Gate-3 `EditPlanRevision` needs the full refinement shape, supply the full refinement shape.

### 6.3 Exact RealSourceAuthorization

Implement the already-approved Task-3 `RealSourceAuthorization` boundary or an equivalent existing repository contract if one already matches exactly.

It must be closed, canonical/digest-bound, current, and fail-closed.

At minimum bind the prepare operation to:

- authorization ID / policy identity;
- exact source revision ID;
- exact source SHA-256;
- allowed local source path or source identity where required;
- selected stream policy where applicable;
- exact query digest or query scope;
- model identity;
- model revision;
- weights digest;
- semantic-space identity;
- index identity/digest or explicitly authorized index root/generation;
- operation scopes needed for probe/retrieval/refinement;
- local-only / no provider-cloud execution;
- issued/expiry/revocation state where the chosen authorization schema supports time validity.

CLI must load and validate the artifact, not merely preserve its pathname as a string.

Authorization must be checked before semantic retrieval/model work and again before publishing the ReviewBundle.

Changed source/query/model/index scope must fail stale/refused.

Do not reuse preview authorization for prepare.

### 6.4 Tail behavior

For this version, prefer the smallest safe choice:

- if Task 3 continues to require a strictly following measured PTS, then explicitly refuse stream-tail intervals throughout real FVS plan/preview verification;

OR

- implement existing Gate-3 measured tail derivation exactly, using measured `duration_ts` / tail facts and exact recomputed end equality.

No arbitrary terminal `end > start` acceptance.

---

## 7. Mandatory RED tests before product edits

Write failing tests proving the current defects.

At minimum:

### Prepare/refinement
1. real prepare invokes the approved real refinement adapter;
2. prepare output persists a full authoritative measured refinement artifact;
3. the artifact passes real `gate3.refinement.is_binding_eligible()` without monkeypatching;
4. source mutation between probe/retrieval/refinement fails;
5. candidate remains MATCHED/non-binding while refinement is MEASURED/binding-eligible.

### Prepare→plan
6. generated source:
   `prepare_real_source -> sealed ReviewBundle -> ACCEPT -> build_real_edit_plan`
   succeeds **without monkeypatching** `is_binding_eligible`;
7. deleting/tampering the authoritative refinement artifact after prepare causes plan build to fail;
8. summary/full-refinement source revision, SHA, stream, timebase or PTS mismatch fails;
9. plan pins the exact authoritative refinement evidence digest.

### Authorization
10. missing authorization fails before retrieval/model work;
11. wrong source SHA/revision fails before retrieval;
12. wrong query scope fails;
13. wrong model revision/weights/semantic-space fails;
14. wrong/stale index scope fails;
15. expired/revoked authorization fails if supported by the chosen approved contract;
16. opaque pathname/string alone cannot create prepare authority.

### Tail
17. an unmeasured arbitrary last-PTS tail end is refused;
18. if tail support is retained, only the exact Gate-3 measured/recomputed tail end passes.

### Full generated-fixture vertical integration
19. exercise:
`generated byte-valid source -> prepare -> ReviewBundle -> ACCEPT -> REAL plan -> PreviewAuthorization -> preview -> independent verifier -> technical QC -> receipt`
without:
- monkeypatching `is_binding_eligible`;
- monkeypatching `_preview_real`;
- real/developer/archive media;
- provider/cloud;
- model download.

Injected deterministic semantic embeddings/retrieval are allowed only where they preserve the real authority path and do not bypass source refinement.

Use an existing repository-generated ISO-BMFF fixture/helper or create a deterministic local byte fixture adequate for Gate-3 real byte measurement. Do not require dependency installation.

Capture RED evidence before implementation.

---

## 8. Review the V2 stream cross-check while touching verifier

Also verify explicitly that the producer `PreviewArtifact.selected_stream_index` equals the independently derived sealed refinement/source-probe stream.

Independent derivation alone is not enough if the terminal receipt records the producer field.

A producer artifact that claims stream X while the sealed authority resolves stream Y must fail.

Add a focused adversarial test if absent.

---

## 9. Scope / prohibitions

Continue on:

`integration/real-source-fvs-integration-v1`

No real media.

Specifically do not access:

`/Users/yusuf/Movies/kolaj-1-uzun.mp4`

or any other developer/archive/protected media.

No real preview.

No provider/cloud/API calls.

No model download/change.

No dependency installation.

No production export.

No Gate promotion.

No canonical-main merge/write.

No destructive Git.

Generated local fixture media only.

---

## 10. Review and certification

After implementation, freeze a candidate product SHA.

Fresh independent review authority:

1. approved design `20e7630...`;
2. approved plan `cc55653...`;
3. V1 remediation packet;
4. V2 residual packet;
5. this V3 packet;
6. frozen candidate diff/code.

Reviewer must explicitly answer:

- Does Task 3 actually call/use the approved real refinement boundary?
- Is the persisted refinement byte-bound and Gate-3 binding-eligible without monkeypatch?
- Can an actual prepare-generated ReviewBundle flow into Task 5 without a test-only predicate override?
- Does Task 5 resolve the full authoritative refinement rather than treating the compact summary as binding authority?
- Is prepare authorization exact and scoped, not an opaque string?
- Does source/query/model/index mismatch fail closed?
- Is stream identity cross-checked producer vs independently derived authority?
- Is arbitrary tail-end fallback gone?
- Does the full generated-fixture prepare→decision→plan→preview chain pass without authority monkeypatches?
- Are production/export and real-media execution still absent?

Do not certify based on old PASS memos.

---

## 11. Verification matrix

Run freshly:

- all new focused RED/GREEN tests;
- full `tests/vip_fvs`;
- full `tests/gate0`;
- persistent local index tests;
- relevant full Gate-3 temporal/refinement/plan regressions, not only one smoke test;
- Gate-3 synthetic FVS regression;
- `git diff --check`;
- repository-appropriate secret/forbidden-artifact scan;
- clean worktree;
- remote/local equality after push.

No completion claim from a child lane is sufficient by itself.

---

## 12. Terminal condition

Return READY only when the real prepare output can naturally progress into the real plan without monkeypatched authority and the prepare authorization is exact/scoped.

Success token:

`REAL_SOURCE_FVS_PREPARE_PLAN_AUTHORITY_READY`

Terminal envelope:

```
REAL_SOURCE_FVS_PREPARE_PLAN_AUTHORITY_DISPOSITION=READY
BRANCH=integration/real-source-fvs-integration-v1
HEAD=<sha>
REMOTE_HEAD=<sha>
LOCAL_REMOTE_EQUAL=YES
PRODUCT_HEAD=<sha>
REAL_PREPARE_USES_REFINEMENT_ADAPTER=PASS
AUTHORITATIVE_REFINEMENT_PERSISTED=PASS
AUTHORITATIVE_REFINEMENT_BINDING_ELIGIBLE=PASS
PREPARE_TO_PLAN_WITHOUT_MONKEYPATCH=PASS
PLAN_PINS_AUTHORITATIVE_REFINEMENT=PASS
PREPARE_AUTHORIZATION_EXACT_SCOPED=PASS
SOURCE_SCOPE_VALIDATION=PASS
QUERY_SCOPE_VALIDATION=PASS
MODEL_SCOPE_VALIDATION=PASS
INDEX_SCOPE_VALIDATION=PASS
PRODUCER_STREAM_CROSSCHECK=PASS
STREAM_TAIL_AUTHORITY=PASS_OR_EXPLICITLY_UNSUPPORTED
FULL_GENERATED_FIXTURE_VERTICAL_CHAIN=PASS
REAL_PREVIEW_RECEIPT_SCOPE=LOCAL_REAL_NON_PRODUCTION_PREVIEW
REAL_PREVIEW_EXPORT_ELIGIBLE=NO
REAL_PREVIEW_PRODUCTION_ELIGIBLE=NO
VIP_FVS_TESTS=<summary>
GATE0_TESTS=<summary>
PERSISTENT_INDEX_TESTS=<summary>
GATE3_TEMPORAL_PLAN_REGRESSION=<summary>
GATE3_SYNTHETIC_REGRESSION=<summary>
REAL_MEDIA_SOURCE_ACCESSED=NO
REAL_MEDIA_PREVIEW_EXECUTED=NO
PROVIDER_NETWORK_ACTIVITY=NO_OBSERVED
MODEL_DOWNLOAD=NO
CANONICAL_MAIN_CHANGED=NO
NEXT_REQUIRED_OWNER_DECISION=Whether to authorize the exact developer-local real-source prepare acceptance run; preview remains separately unauthorized.
```

If blocked, push all safe work and return the exact blocker.

Do not request real-media authorization during this V3 Goal.
