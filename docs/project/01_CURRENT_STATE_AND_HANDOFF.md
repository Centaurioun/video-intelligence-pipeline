# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/Codex sessions  
**Update ownership:** independent reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Canonical anchor before this reconciliation refresh:** `main@35992559047f019da63e31a4e85a13e5c7b0358d`  
**Approved native-macOS design:** `design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`  
**Current Stage-A planning authority:** `planning/native-macos-gate0-execution-20260913@046b835b1ec538047433fc6cd6d93fe0c4105f95`  
**Latest Stage-A continuation evidence:** `implementation/macos-stage-a-py314-continuation-20260913@62ef071584dc65d08b6b54fe12a249689acae77d`  
**Latest reconciliation:** `docs/audits/2026-09-13-post-stage-a-py314-pass-reconciliation.md`  
**Technical authority:** explicit current user authorization and verified governing repository evidence override this summary.

---

## 1. Current State

Gate-0 synthetic implementation:

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`

Gate-0 maturity:

`M3_SYNTHETIC_READY`

Current primary platform direction:

`NATIVE_APPLE_SILICON_MACOS`

Approved staged execution architecture:

`STAGE_A_NATIVE_UNSANDBOXED_SYNTHETIC_CPU -> STAGE_B_MINIMAL_APP_SANDBOX_FEASIBILITY -> LATER_SCORED_PROTECTED_ACTIVATION`

Linux/bwrap status:

`FROZEN_DORMANT_BACKEND`

Latest controller Stage-A terminal disposition:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_PASS`

Independent reconciliation state:

`STAGE_A_TECHNICAL_PASS_EVIDENCE_ESTABLISHED_CERTIFICATION_LINEAGE_CLOSURE_REQUIRED`

Stage B:

`NOT_STARTED`

Prepared real Gate-0 Goal / Issue #17:

`INACTIVE`

No Gate promotion has occurred. The remaining Stage-A issue is certification-lineage closure, not a runtime/scientific feasibility blocker.

---

## 2. Preserved Authority

Frozen canonical pre-pivot anchor:

`805e1e555185c3bde97e7a2cfe2b8efd31718465`

Frozen planning/acquisition anchor:

`fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`

Linux/bwrap dormant preservation:

`archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`

Native-macOS pre-pivot recovery baseline:

`archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`

Historical first Stage-A blocked attempt:

`implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`

Its disposition remains historically true:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_BLOCKED / BLOCKED_NATIVE_PYTHON_3119`

The later continuation does not rewrite that event.

---

## 3. Approved Native-macOS Runtime Amendment

Approved design branch/head:

`design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`

Stage-A Python 3.14 planning authority:

`planning/native-macos-gate0-execution-20260913@046b835b1ec538047433fc6cd6d93fe0c4105f95`

Runtime amendment:

`docs/superpowers/specs/2026-09-13-native-macos-stage-a-python314-runtime-amendment.md`

Runtime amendment blob:

`5e60d34573df4def3b1603c9c3bcbee5737a34d8`

Continuation-plan amendment:

`docs/superpowers/plans/2026-09-13-native-macos-stage-a-python314-continuation-amendment.md`

Plan amendment blob:

`1c5a8444629740f57a9c002710582c6ec564cb0e`

The exact CPython 3.11.9 constraint was retired for Stage A after a separate diagnostic established that it was an over-specific acquisition constraint, not a scientific Gate-0 requirement. The frozen Stage-A continuation runtime is CPython 3.14.7/native arm64 from the existing Homebrew `python@3.14` lineage.

---

## 4. Independently Verified Stage-A Technical Evidence

Continuation branch:

`implementation/macos-stage-a-py314-continuation-20260913@62ef071584dc65d08b6b54fe12a249689acae77d`

Run ID:

`run-20260913-macos-stage-a-py314-continuation`

Verified closeout artifact blobs:

- runtime receipt: `74a837a2aa70b1d563681157c327800057a83893`
- feasibility receipt: `5a678528bbf5fcf38be3e94e29895e22f9116672`
- verification audit: `6661f3dd94c0c10fb43180bc412c6389e622998c`
- run ledger: `5046d5656513cd19d6b01364694aa3ab633f1273`

### Runtime / lock

Verified continuation evidence records:

- requested interpreter `/opt/homebrew/bin/python3`;
- resolved interpreter `/opt/homebrew/Cellar/python@3.14/3.14.7/Frameworks/Python.framework/Versions/3.14/bin/python3.14`;
- CPython `3.14.7`, native `arm64`, `macosx-26.0-arm64`;
- resolved executable SHA-256 `87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634`;
- Homebrew `python@3.14 3.14.7` provenance;
- complete 41-distribution binary-only hash-pinned lock, digest `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`;
- `protobuf==7.36.1`, wheel SHA-256 `3cf2ee25d006cee57294a1196ea43b37feb78e0dcd1e8af5c1aeddb777655aca`;
- clean `pip check`.

### Frozen SigLIP / representations

Frozen model remains:

`google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

Primary weights SHA-256:

`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`

The continuation records all eight frozen bundle assets verified and unchanged, local/offline CPU-only loading, `transformers==5.17.0`, explicit `.pooler_output` extraction, and finite non-zero image/text vectors of dimension 768.

Authoritative vector digests:

- image: `ebc1b4bcd02b11a163de4d27febfd5f3d031eea39cbb6f9f40ccac694e1dd6ae`
- text: `d7f2f70b6c6b4121c70eb2fe1e5b9cf9a13eacaeec92549f18e648114a10717e`

Two clean-process receipts compare equal.

### Native temporal/tool evidence

FFmpeg/ffprobe 9.0.1 were measured as arm64 with digests:

- FFmpeg: `9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1`
- FFprobe: `0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605`

Synthetic source-native oracle:

- stream index `0`;
- time base `1/1000`;
- PTS `[0, 200, 400, 600]`.

No nominal-FPS frame identity is used.

### Verification / resources

The committed continuation audit records:

- focused continuation tests: `188 passed`;
- preserved historical Gate-0 baseline: `202 passed`;
- both required platform-neutral verifier commands: exit `0`;
- `git diff --check`: PASS;
- tracked-secret scan: PASS;
- wall/resource observations including process/child `ru_maxrss`, `hw.memsize`, `vm_stat`, and `vm.swapusage`;
- simultaneous combined peak: `NOT_OBSERVED`.

The verifier-document conflict from the first blocked attempt is resolved by the fresh continuation evidence.

---

## 5. Certification-Lineage Closure Still Required

Controller-reported:

`CERTIFIED_CANDIDATE_SHA = ddc60fd146a6a7230f408d5d79ba209dcd21076f`

Independent Git history shows substantive production remediation after that candidate:

`8bbb1288ce2670bb2ad757f5e3e7d9b96b295428` — `fix: capture Stage-A resource and preprocessing evidence`

This commit changes `src/gate0/feasibility/macos_stage_a.py` to add the exact resource/preprocessing evidence that the initial runtime/evidence certification requested.

Final closeout:

`62ef071584dc65d08b6b54fe12a249689acae77d`

is documentation-only relative to `8bbb1288...`, and the final ledger/audit state that certification findings passed after remediation. However, durable evidence does not bind three final certifier memos to exactly `8bbb1288...`, and the reported `CERTIFIED_CANDIDATE_SHA` still points to the pre-remediation candidate.

Per `STATE_MAINTENANCE_PROTOCOL.md`, this must be closed before independent reconciliation promotes Stage A to fully certified PASS.

This is a bookkeeping/certification-lineage issue, not a negative technical Stage-A result.

---

## 6. Immediate Next Action

Do **not** begin Stage B yet.

Run one narrow **post-remediation Stage-A certification closure** only:

1. freeze `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428` as the exact certification candidate;
2. fresh-run the required Stage-A verification against that exact SHA;
3. run/persist the three certification scopes against exactly that SHA;
4. if all pass, bind `CERTIFIED_CANDIDATE_SHA` to `8bbb1288...` in new closeout evidence;
5. commit only certification/closeout documentation after the candidate;
6. push normally and verify remote durability;
7. stop.

If a certifier finds a substantive defect, return `NEEDS_WORK` instead of silently remediating beyond the separately bounded certification closure.

Only after independent verification of that closure should Stage-B minimal App Sandbox feasibility planning begin.

---

## 7. Current Authorization Boundary

The Stage-A technical continuation has terminated. Current canonical state does not itself authorize Stage-B implementation/execution, protected/archive access, scored Gate-0, Issue #17 activation, Gate promotion, MPS, provider/cloud inference, model/revision changes, destructive cleanup, or preservation mutation.

The next bounded action is certification-lineage closure only.

---

## 8. Important `NOT_OBSERVED` Facts

Still `NOT_OBSERVED` / not established:

- true simultaneous combined Stage-A memory peak;
- Stage-B App Sandbox execution-boundary feasibility;
- OS-enforced macOS network-denial behavior for the real Python/PyTorch/FFmpeg child stack;
- protected/archive-media behavior;
- scored Gate-0 retrieval outcome;
- Issue #17 execution;
- archive-scale/production behavior.

---

## 9. Fresh-Session Rule

Read, in order:

1. `AGENTS.md`;
2. `docs/INDEX.md`;
3. `docs/project/00_PROJECT_CHARTER.md`;
4. this file;
5. `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
6. `docs/project/STATE_MAINTENANCE_PROTOCOL.md`;
7. approved native-macOS design;
8. Stage-A Python 3.14 runtime/plan amendments on `planning/native-macos-gate0-execution-20260913`;
9. `docs/audits/2026-09-13-post-stage-a-py314-pass-reconciliation.md`;
10. Stage-A continuation receipts/audit/ledger at `implementation/macos-stage-a-py314-continuation-20260913@62ef071584dc65d08b6b54fe12a249689acae77d`;
11. preservation and acquisition evidence when relevant.

Verify mutable/current claims against GitHub before acting.
