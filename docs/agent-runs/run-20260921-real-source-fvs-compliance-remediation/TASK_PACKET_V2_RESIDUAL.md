# TASK PACKET V2 — Real-Source FVS Residual Verification/QC Compliance

**Packet ID:** `VIP-REAL-SOURCE-FVS-COMPLIANCE-REMEDIATION-V2-20260921`  
**Executor:** existing Codex main orchestrator for the real-source FVS remediation  
**Execution branch:** `integration/real-source-fvs-integration-v1`  
**Verified remote branch head before V2:** `7ef15cc52f3df9e44147a596807b4c7e7eb93c1f`  
**Verified latest product-code head:** `c516de64fc7f9e60a972b15b104d1599e1d5a1fd`  
**Owner-approved design:** `20e7630b67901783a299b6f0168b3ac494caa0f6`  
**Owner-approved implementation plan:** `cc55653ecfe5130997c94561ecb352ea36200a7d`  
**V1 remediation packet:** `docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/TASK_PACKET.md` on `control/real-source-fvs-compliance-remediation-v1`  
**Canonical main observed:** `aed09ca6404c20609d6d14bd11e46e8392254fb9`

---

## 1. Disposition

The first remediation materially restored the missing preview tail, but independent post-remediation review found a residual compliance defect.

Treat current state as:

`PARTIALLY_VERIFIED / RESIDUAL_REMEDIATION_REQUIRED`

Do **not** treat the prior `REAL_SOURCE_FVS_REMEDIATION_DISPOSITION=READY` as terminal completion.

This is not a new architecture problem. Do not brainstorm or rewrite the approved spec/plan. Apply receiving-code-review + systematic-debugging + TDD + bounded remediation + fresh review + verification-before-completion.

No real media is authorized.

---

## 2. Verified residual defects

At product head `c516de64...`:

### A. Verifier uses self-referential expectations for source authority

`src/vip_fvs/cli.py::_preview_real` passes:

- `expected_stream_index=artifact.selected_stream_index`
- `expected_timebase=(artifact.source_timebase_num, artifact.source_timebase_den)`
- `measured_source_pts=artifact.measured_source_pts`

to `verify_preview(...)`.

Those values originate from the producer-side `PreviewArtifact`. Comparing the artifact to values taken from the same artifact is not independent re-derivation.

`src/vip_fvs/real_preview_verifier.py` re-reads source/output bytes and independently probes the preview output, but it does not independently derive all load-bearing source authority from sealed plan/refinement/evidence + source measurement:

- source revision is not independently cross-checked against the sealed plan/refinement and authorization;
- selected source stream is not independently derived from the sealed plan/refinement and source probe;
- source timebase is not independently derived from the sealed plan/refinement and source probe;
- source PTS interval membership is checked against producer-supplied `artifact.measured_source_pts`, not by independently re-reading the pinned source-native PTS evidence;
- the current `end_pts - 1 in measured_source_pts` rule must not be assumed correct for sparse/VFR presentation PTS. Tail/membership semantics must follow the existing measured refinement contract, not integer-tick adjacency.

This does not satisfy the approved spec §12 / V1 packet requirement that the real verifier independently re-derive source SHA, selected stream, measured PTS membership/tail rules, producer/verifier separation, and evidence digests.

### B. QC is narrower than the V1 packet

`src/vip_fvs/real_preview_qc.py` currently checks verifier PASS, producer/verifier independence, non-production flags, and exactly one observed output video stream.

The V1 packet additionally requires fail-closed handling of measurable output timing/duration contradictions and digest/authority contradictions. Current QC has no independently measured output timing/duration boundary and receives insufficient evidence to test those conditions directly.

Do not invent editorial/visual/audio QC. The missing work is technical MEASURED QC only.

### C. Remediation tests do not prove the full public preview chain

The new public CLI test monkeypatches `_preview_real`; it proves parsing/dispatch isolation but not the full generated-fixture path:

`sealed RealPlanArtifacts -> exact PreviewAuthorization -> LocalPreviewAdapter -> independent verifier -> technical QC -> real preview receipt`.

The V1 packet explicitly required that integrated chain using generated fixture media only.

### D. Lifecycle receipt provenance needs exact revalidation

The preview receipt records ReviewBundle and HumanDecision digests from `PreviewAuthorization`, but the preview path does not independently load/revalidate those referenced sealed artifacts before issuing a terminal preview receipt.

Close this without redesigning the CLI surface broadly. Prefer using the existing authorization refs plus existing ReviewBundle/HumanDecision loaders, or another equally narrow mechanism that proves the receipt's recorded lifecycle digests correspond to the sealed upstream artifacts. Do not use placeholder refs for a terminal SUCCEEDED receipt.

---

## 3. Required remediation

### 3.1 Real verifier: make source authority genuinely independent

Refactor the verifier/CLI boundary so the verifier receives independent authority inputs, not expectations copied out of `PreviewArtifact`.

At minimum it must independently re-derive/check:

1. source bytes -> byte count + SHA-256;
2. source revision -> exact match between authorization and sealed plan/refinement identity;
3. selected source stream -> from sealed plan/refinement, then independently confirm against source ffprobe evidence;
4. exact source timebase -> from sealed plan/refinement, independently confirm against source ffprobe evidence;
5. source PTS interval -> derive from sealed plan/refinement;
6. PTS membership/tail semantics -> independently re-read the pinned source-native PTS evidence artifact and validate using the repository's actual refinement semantics;
7. pinned refinement evidence digest -> recompute and compare to the sealed plan/refinement pin;
8. plan / placement / mapping digests -> recompute from sealed `RealPlanArtifacts`, then compare artifact + authorization bindings;
9. preview authorization digest -> recompute/validate the closed authorization record;
10. preview output bytes/SHA -> independently re-read;
11. source before/after immutability evidence;
12. producer/verifier separation;
13. tool/config bindings.

Do not use nominal FPS or `seconds * fps`.

Do not treat `artifact.measured_source_pts` as verifier authority.

The verifier may preserve producer observations for comparison, but its PASS must stand on independently loaded/recomputed evidence.

### 3.2 Technical QC: measure real technical output facts

Extend focused real-preview QC so PASS requires verifier PASS and independently measured output facts sufficient to reject at least:

- unreadable/empty preview;
- output digest or byte-count contradiction;
- no selected video stream / ambiguous video stream;
- output timebase contradiction;
- output timing/duration contradiction outside the explicitly permitted bounds derived from the approved source PTS interval + exact timebase;
- source mutation;
- plan/placement/mapping/authorization contradiction;
- verifier disagreement.

All QC claims are `MEASURED`.

No visual, audio, editorial, production-readiness, or export-readiness claim.

### 3.3 Lifecycle provenance at receipt time

Before a `SUCCEEDED` real-preview receipt is built:

- resolve the authorization's exact ReviewBundle ref and HumanDecision ref;
- load them with existing sealed-artifact loaders;
- recompute/validate their canonical digests;
- require equality to the authorization digests;
- require their source/refinement/decision lineage to agree with the sealed `RealPlanArtifacts`;
- fail stale/quarantined on any contradiction;
- do not silently repair refs/digests.

If the existing persisted plan already carries an equally strong canonical upstream binding that can be independently verified, reuse it instead of broad schema redesign. But a terminal receipt must not accept arbitrary lifecycle digests merely because they were typed into an authorization JSON.

### 3.4 Full generated-fixture integration test

Add a test that does **not** monkeypatch `_preview_real`.

Using generated/synthetic local fixture media only and injected/local test ffprobe/ffmpeg seams as appropriate, exercise the real public command through:

`sealed ReviewBundle + ACCEPT HumanDecision + sealed RealPlanArtifacts + exact PreviewAuthorization -> LocalPreviewAdapter -> independent verifier -> technical QC -> real-preview receipt`.

The test must prove durable readback and receipt cross-links.

No historical real pilot source. No developer/archive/protected media.

---

## 4. Mandatory RED tests before product changes

Add failing tests proving the current defects, including:

- verifier rejects a PreviewArtifact whose producer fields are internally consistent but contradict the sealed plan's source revision;
- verifier rejects artifact stream/timebase values that match themselves but contradict independently probed source + sealed refinement;
- verifier rejects producer-supplied PTS membership when the pinned evidence file does not support the interval;
- sparse/VFR PTS case proving no `end_pts - 1` integer-adjacency assumption;
- verifier rejects a tampered pinned evidence artifact / evidence-digest mismatch;
- QC rejects output duration/timing contradiction while stream count remains one;
- QC rejects authority/digest contradiction even when preview bytes themselves hash correctly;
- receipt cannot SUCCEED when ReviewBundle or HumanDecision refs/digests do not resolve to the sealed upstream artifacts;
- full public `preview-real` generated-fixture integration succeeds without monkeypatching `_preview_real`;
- production/export eligibility stays false; visual/audio remain NOT_OBSERVED.

Use TDD. Capture RED before implementation.

---

## 5. Scope / prohibitions

Continue on the SAME execution branch:

`integration/real-source-fvs-integration-v1`

Do not restart Tasks 1–6.

No:
- real/developer/archive/protected media;
- `/Users/yusuf/Movies/kolaj-1-uzun.mp4`;
- real preview;
- provider/cloud/network calls;
- model download/change;
- dependency installation;
- production export;
- Gate promotion;
- canonical-main write/merge;
- destructive Git.

Generated fixture media only.

Preserve synthetic Gate-3 isolation.

---

## 6. Review and verification

After implementation, request fresh independent review against only:

1. approved spec `20e7630...`;
2. approved plan `cc55653...`;
3. V1 packet;
4. this V2 residual packet;
5. frozen candidate product SHA.

The reviewer must specifically answer whether source revision, stream, timebase, and PTS membership are independently re-derived rather than copied from the producer artifact.

Run freshly:

- focused new RED/GREEN tests;
- full `tests/vip_fvs`;
- `tests/gate0`;
- persistent local index tests;
- focused Gate-3 synthetic regression;
- `git diff --check`;
- clean/remote-equality checks.

Record any pre-existing unrelated verifier/workspace failures separately; do not hide them or misclassify them as product PASS.

---

## 7. Terminal condition

Return READY only if the residual independent-verifier/QC/integration gap is closed.

Use:

`REAL_SOURCE_FVS_RESIDUAL_REMEDIATION_READY`

Terminal envelope:

```
REAL_SOURCE_FVS_RESIDUAL_REMEDIATION_DISPOSITION=READY
BRANCH=integration/real-source-fvs-integration-v1
HEAD=<sha>
REMOTE_HEAD=<sha>
LOCAL_REMOTE_EQUAL=YES
PRODUCT_HEAD=<sha>
SOURCE_AUTHORITY_INDEPENDENT_REDERIVATION=PASS
SOURCE_REVISION_BINDING=PASS
SOURCE_STREAM_REDERIVATION=PASS
SOURCE_TIMEBASE_REDERIVATION=PASS
SOURCE_PTS_EVIDENCE_REDERIVATION=PASS
PINNED_EVIDENCE_DIGEST_REDERIVATION=PASS
REAL_PREVIEW_TECHNICAL_QC_TIMING=PASS
UPSTREAM_LIFECYCLE_DIGEST_REVALIDATION=PASS
FULL_PUBLIC_PREVIEW_GENERATED_FIXTURE_INTEGRATION=PASS
REAL_PREVIEW_RECEIPT=PASS
REAL_PREVIEW_RECEIPT_SCOPE=LOCAL_REAL_NON_PRODUCTION_PREVIEW
REAL_PREVIEW_EXPORT_ELIGIBLE=NO
REAL_PREVIEW_PRODUCTION_ELIGIBLE=NO
SYNTHETIC_GATE3_PATH_ISOLATED=PASS
VIP_FVS_TESTS=<summary>
GATE0_TESTS=<summary>
PERSISTENT_INDEX_TESTS=<summary>
GATE3_SYNTHETIC_REGRESSION=<summary>
REAL_MEDIA_SOURCE_ACCESSED=NO
REAL_MEDIA_PREVIEW_EXECUTED=NO
PROVIDER_NETWORK_ACTIVITY=NO_OBSERVED
MODEL_DOWNLOAD=NO
CANONICAL_MAIN_CHANGED=NO
NEXT_REQUIRED_OWNER_DECISION=Whether to authorize an exact developer-local real-source prepare acceptance run; real preview remains separately unauthorized.
```

If blocked, push safe work and return the exact blocker.