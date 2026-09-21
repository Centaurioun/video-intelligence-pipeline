# TASK PACKET V4 — Exact Pre-Runtime Authorization + Refinement Evidence Revalidation

**Packet ID:** `VIP-REAL-SOURCE-FVS-AUTH-EVIDENCE-V4-20260921`  
**Executor:** existing Codex main orchestrator  
**Execution branch:** `integration/real-source-fvs-integration-v1`  
**Verified remote head before V4:** `3c7582ff325115129ad58f7baf9e8da149417f69`  
**Latest verified product head before V4:** `e3aa68e9bce0002078a62ec3b37c5b735c2681ff`  
**Owner-approved design:** `20e7630b67901783a299b6f0168b3ac494caa0f6`  
**Owner-approved implementation plan:** `cc55653ecfe5130997c94561ecb352ea36200a7d`  
**V3 packet:** `e80ddcf18c3edcd4cc437c918cc3685a92ebab43:docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/TASK_PACKET_V3_PREPARE_PLAN_AUTHORITY.md`  
**Canonical main observed:** `aed09ca6404c20609d6d14bd11e46e8392254fb9`

---

## 1. Disposition

V3 materially restored the approved prepare -> authoritative refinement -> plan path and runtime tests now pass.

Independent post-run review nevertheless found two remaining load-bearing compliance defects.

Treat state as:

`PARTIALLY_VERIFIED / V4_AUTH_EVIDENCE_REMEDIATION_REQUIRED`

Do **not** authorize real media yet.

This is a bounded residual fix. No brainstorming or new architecture.

---

## 2. Defect A — owner authorization is not fully enforced before runtime/model use

Current `src/vip_fvs/cli.py::_prepare_real`:

1. loads the owner authorization artifact;
2. checks presence of extended fields;
3. immediately calls `_real_runtime(args)`;
4. only later passes a derived authorization mapping to `prepare_real_source()`.

This means a mismatched / expired / revoked / wrong-source / wrong-query / wrong-model owner authorization can cause local model runtime construction before the exact authorization is rejected.

The approved authorization boundary is explicitly pre-use / fail-closed.

### A.1 CLI-supplied model scope is not prevalidated

`_real_runtime(args)` uses CLI:

- model root;
- model identity;
- model revision;
- weights digest;
- device.

Before opening the runtime, the owner artifact must be checked against the exact model root/identity/revision/weights authorized for this operation.

No local model/session construction should happen first.

### A.2 source/query/index/output/revision scope must be checked pre-runtime

Before `_real_runtime`, validate:

- CLI source path equals authorized source path;
- current source SHA equals authorized SHA;
- CLI source revision equals authorized source revision;
- query digest equals authorized query digest;
- index root equals authorized index root;
- authorized index identity/digest matches the chosen semantics;
- output root equals authorized output root;
- local_only is exactly true;
- selected stream scope is exact when specified;
- authorization is not revoked;
- expiry is valid and current.

### A.3 owner operation scope is currently silently widened

Current `_prepare_real` constructs:

`"allowed_stages": ["probe", "retrieve", "refine"]`

instead of preserving/checking `owner_authorization.allowed_stages`.

The historical `PilotAuthorization` loader only requires legacy stages:

`decode, embed, index`.

Therefore an extended owner artifact that never granted `probe/retrieve/refine` can be transformed by product code into one that appears to grant them.

This violates exact scoped authorization.

For an extended real-source prepare authorization, require the owner artifact itself to include every prepare operation actually used.

At minimum require:

- decode
- embed
- index
- probe
- retrieve
- refine

or a stricter explicitly approved equivalent.

Never manufacture missing operation grants.

The derived request authorization must preserve the owner stage set, not replace it.

### A.4 do not silently ignore conflicting CLI authority arguments

Where `prepare-real` still accepts explicit CLI values also contained in the owner authorization (e.g. source revision/model values), reject mismatches.

Do not silently ignore a contradictory CLI value and substitute the owner value.

---

## 3. Defect B — loaded authoritative refinement evidence digest is trusted, not recomputed

Current `src/vip_fvs/real_plan.py::_load_authoritative_refinement` checks:

`record.get("evidence_digest") == summary.get("evidence_digest")`

and calls:

`gate3.refinement.is_binding_eligible(record)`.

But Gate-3 exposes the authoritative evidence-digest verification seam:

`gate3.authority.assert_evidence_digest(RECORD_KIND_REFINEMENT, record)`

which recomputes:

`sha256(canonical_json(evidence_projection(...)))`.

The plan boundary currently does not invoke it.

Therefore equality between two copied digest strings is accepted without proving that the loaded record still hashes to that evidence identity.

### B.1 required fix

When loading the full refinement artifact:

1. parse canonical/local record;
2. recompute Gate-3 refinement evidence digest using the existing Gate-3 authority function;
3. require recomputed digest == record.evidence_digest;
4. require recomputed digest == ReviewBundle summary.evidence_digest;
5. then require `is_binding_eligible(record)`;
6. then perform summary/full-record source/stream/timebase/interval identity checks.

Do not invent a second evidence digest algorithm.

### B.2 source-probe refs added after refinement digest must be cross-bound

V3 persists extra fields:

- `source_probe_artifact_ref`
- `source_probe_digest`

onto the full refinement artifact after Gate-3 creates `evidence_digest`.

These fields are later consumed by preview verification but are not necessarily part of the Gate-3 refinement evidence projection.

Before pinning the full refinement into a REAL plan, require them to equal the already sealed ReviewBundle source probe authority:

- bundle.payload.source.probe_artifact_ref (or the exact canonical probe ref used by the contract);
- bundle.payload.source.probe_digest.

Alternatively, do not trust those persisted extra fields at all: derive/overlay the source-probe ref/digest into the plan from the sealed ReviewBundle source authority after the Gate-3 refinement itself has been validated.

No independently editable duplicate locator/digest pair may silently override the sealed bundle's probe authority.

---

## 4. Documentation/certification evidence hygiene

The final V3 receipt says persisted PASS memos exist at:

- `lanes/certifier-a.md`
- `lanes/certifier-b.md`
- `lanes/certifier-c.md`

but those paths are not present in the verified final Git tree.

Do not rewrite history.

For V4, persist the actual fresh final-review memos under paths that really exist and record their exact filenames + candidate SHA in the V4 receipt/ledger.

This is evidence hygiene, not a product blocker by itself.

---

## 5. TDD — RED first

Before product edits, add focused failing tests.

### Pre-runtime authorization tests

Test `_prepare_real` or the closest pre-runtime seam with `_real_runtime` patched to raise if called.

Prove each invalid owner/CLI condition fails **before** runtime construction:

1. source path mismatch;
2. source SHA mismatch;
3. source revision mismatch;
4. query mismatch;
5. model root mismatch;
6. model identity mismatch;
7. model revision mismatch;
8. weights digest mismatch;
9. index-root / index-scope mismatch;
10. output-root mismatch;
11. local_only != true;
12. revoked authorization;
13. expired authorization;
14. malformed expiry;
15. selected-stream mismatch where both are explicit;
16. owner artifact lacks any required prepare operation stage.

Add a positive test proving a fully scoped exact owner artifact reaches runtime construction.

Assert derived request authorization preserves the owner `allowed_stages`; it must not synthesize grants.

### Evidence-digest tests

17. Take a valid generated authoritative refinement and alter an evidence-projection field that does not trivially fail source identity comparison. Leave the old `evidence_digest`. Plan build must fail with evidence-digest mismatch before accepting it.

18. A record whose `record.evidence_digest` and summary digest are changed together to the same forged scalar must still fail because recomputation disagrees.

19. Alter `source_probe_artifact_ref` or `source_probe_digest` in the persisted refinement while keeping the sealed ReviewBundle source probe unchanged. Plan build must fail or overwrite only from the sealed bundle authority according to the chosen minimal design.

20. Preserve the existing generated:
`prepare -> ReviewBundle -> ACCEPT -> REAL plan -> preview -> verifier -> QC -> receipt`
GREEN test without any Gate-3 authority monkeypatch.

---

## 6. Minimal implementation

### 6.1 Split pre-runtime authorization validation from runtime construction

Add the smallest helper necessary so `_prepare_real` can validate the owner authorization and CLI request **before** calling `_real_runtime`.

The helper must be side-effect-free with respect to model/session construction.

It may hash the explicitly authorized local source and inspect local paths/metadata required to validate scope.

Only after the exact owner scope passes may `_real_runtime` be called.

After runtime construction, perform a second validation of derived semantic-space/runtime identity before probe/retrieval/refinement.

This is defense in depth; the first check must still prevent unauthorized runtime construction.

### 6.2 Preserve owner operation scope

For extended prepare authorization, require actual owner stages required by the prepare path.

Do not replace them with a hard-coded stage list.

Pass the exact validated owner stage tuple/list into the request authorization.

### 6.3 Recompute Gate-3 evidence identity

Use:

`gate3.authority.assert_evidence_digest(RECORD_KIND_REFINEMENT, record)`

or the exact equivalent public Gate-3 authority API.

Do not duplicate canonicalization/evidence projection in VIP FVS.

A `Refusal` is failure.

### 6.4 Bind source-probe authority once

Ensure the plan's preview-verification probe ref/digest comes from the sealed ReviewBundle source authority or is proven equal to it.

No independently mutable duplicate probe authority.

---

## 7. Scope boundaries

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

## 8. Verification

After GREEN:

- focused V4 auth/evidence tests;
- full `tests/vip_fvs`;
- full `tests/gate0`;
- persistent-local-index tests;
- relevant Gate-3 authority/refinement/temporal/plan regressions;
- Gate-3 synthetic regression;
- `git diff --check`;
- repository secret/forbidden-artifact checks;
- clean worktree;
- normal push;
- fetch;
- exact local/remote equality.

No child/certifier PASS string is sufficient without repository evidence.

---

## 9. Fresh final certification

Freeze one candidate product SHA after tests.

Run fresh independent review focused on:

1. exact owner authorization pre-runtime;
2. no operation-scope widening;
3. current expiry/revocation;
4. exact source/query/model/index scope;
5. Gate-3 evidence digest recomputation;
6. source-probe ref/digest binding;
7. no regression in prepare -> plan -> preview chain.

Persist each final review memo under an actually committed path and name those paths in the receipt.

---

## 10. Terminal condition

Return READY only if both residual boundaries are closed.

Success token:

`REAL_SOURCE_FVS_V4_AUTH_EVIDENCE_READY`

Terminal envelope:

```
REAL_SOURCE_FVS_V4_AUTH_EVIDENCE_DISPOSITION=READY
BRANCH=integration/real-source-fvs-integration-v1
HEAD=<sha>
REMOTE_HEAD=<sha>
LOCAL_REMOTE_EQUAL=YES
PRODUCT_HEAD=<sha>
OWNER_AUTH_LOADED_AND_DIGEST_VERIFIED=PASS
PRE_RUNTIME_SOURCE_SCOPE=PASS
PRE_RUNTIME_QUERY_SCOPE=PASS
PRE_RUNTIME_MODEL_SCOPE=PASS
PRE_RUNTIME_INDEX_OUTPUT_SCOPE=PASS
PRE_RUNTIME_EXPIRY_REVOCATION=PASS
OWNER_OPERATION_SCOPE_PRESERVED=PASS
NO_SCOPE_WIDENING=PASS
POST_RUNTIME_SEMANTIC_SPACE_REVALIDATION=PASS
REFINEMENT_EVIDENCE_DIGEST_RECOMPUTED=PASS
REFINEMENT_EVIDENCE_DIGEST_PIN_MATCH=PASS
SOURCE_PROBE_AUTHORITY_CROSSBOUND=PASS
PREPARE_TO_PLAN_WITHOUT_MONKEYPATCH=PASS
FULL_GENERATED_FIXTURE_VERTICAL_CHAIN=PASS
REAL_PREVIEW_RECEIPT_SCOPE=LOCAL_REAL_NON_PRODUCTION_PREVIEW
REAL_PREVIEW_EXPORT_ELIGIBLE=NO
REAL_PREVIEW_PRODUCTION_ELIGIBLE=NO
VIP_FVS_TESTS=<summary>
GATE0_TESTS=<summary>
PERSISTENT_INDEX_TESTS=<summary>
GATE3_AUTHORITY_TEMPORAL_PLAN_REGRESSION=<summary>
GATE3_SYNTHETIC_REGRESSION=<summary>
FINAL_REVIEW_MEMOS=<committed paths>
REAL_MEDIA_SOURCE_ACCESSED=NO
REAL_MEDIA_PREVIEW_EXECUTED=NO
PROVIDER_NETWORK_ACTIVITY=NO_OBSERVED
MODEL_DOWNLOAD=NO
CANONICAL_MAIN_CHANGED=NO
NEXT_REQUIRED_OWNER_DECISION=Whether to authorize the exact developer-local real-source prepare acceptance run; preview remains separately unauthorized.
```

If blocked, push safe work and report the exact blocker.

Do not request real-media authorization during V4.
