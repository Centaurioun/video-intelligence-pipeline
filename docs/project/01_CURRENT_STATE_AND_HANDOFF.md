# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/Codex sessions  
**Update ownership:** independent reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Canonical anchor before this reconciliation refresh:** `main@354d42033014e0dbebbf68b06630a53b811131e8`  
**Approved native-macOS design:** `design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`  
**Stage-A certification branch:** `certification/macos-stage-a-py314-post-remediation-20260913@95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`  
**Latest Stage-B evidence closure:** `implementation/macos-stage-b-evidence-closure-20260913@95ab12cd3d969a4b192ff6787f870dfe4b260eb8`  
**Latest reconciliation:** `docs/audits/2026-09-13-post-stage-b-evidence-closure-needs-work-reconciliation.md`  
**Technical authority:** explicit current user authorization and verified governing repository evidence override this summary.

---

## 1. Current State

Gate-0 synthetic implementation:

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`

Gate-0 maturity:

`M3_SYNTHETIC_READY`

Primary platform direction:

`NATIVE_APPLE_SILICON_MACOS`

Linux/bwrap status:

`FROZEN_DORMANT_BACKEND`

Stage A:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_CERTIFIED_PASS`

Stage-A certified substantive candidate:

`8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`

Stage-A certification closeout:

`95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

Stage B current terminal state:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`

Latest Stage-B closeout:

`implementation/macos-stage-b-evidence-closure-20260913@95ab12cd3d969a4b192ff6787f870dfe4b260eb8`

Stage-B `CERTIFIED_CANDIDATE_SHA`:

`NOT_CREATED`

Issue #17:

`INACTIVE`

No Gate promotion has occurred. Stage-B NEEDS_WORK is an execution-boundary evidence/observability state, not Gate-0 retrieval-quality evidence.

---

## 2. Preserved Authority

Linux/bwrap dormant preservation:

`archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`

Native-macOS pre-pivot recovery baseline:

`archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`

Historical first Stage-A blocked attempt:

`implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`

Historical first Stage-B blocked attempt:

`implementation/macos-stage-b-app-sandbox-feasibility-20260913@a8e012a67cbe8484d955bdf4bfd921233453f2df`

Historical signed Stage-B continuation:

`implementation/macos-stage-b-signed-continuation-20260913@5920844bcb1a32c774c8d12ae9cc439821c1e80a`

Signing diagnostic:

`diagnostic/stage-b-signing-identity-root-cause-20260913@68c0683ac127ec5bf87cf2c1e1bb73612f803855`

Do not rewrite, move, rebase, repurpose, or merge new development into preservation/historical refs.

---

## 3. Stage-A Certified Runtime / Scientific Evidence

Stage A remains fully certified at:

`CERTIFIED_CANDIDATE_SHA = 8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`

`CLOSEOUT_HEAD_SHA = 95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

`REMOTE_DURABILITY = PASS`

Frozen Stage-A reference remains CPython `3.14.7` native arm64, CPU-only local SigLIP `google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, weights SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, Transformers `5.17.0`, FFmpeg/ffprobe `9.0.1`, source-native time base `1/1000`, PTS `[0, 200, 400, 600]`, and no nominal-FPS frame inference.

---

## 4. Measured Stage-B Positive Evidence

The latest signed evidence-closure run preserves and extends the measured native App Sandbox subclaims:

- Apple Development signing identity revalidated and strict signed-bundle verification PASS;
- signed arm64 runner executable SHA-256 `b6d280671a9152f83ad98ffe585261f5ea474bbfe97b736a51abe64ef43a414d`;
- `com.apple.security.app-sandbox=true`;
- no network client/server/inherit entitlements;
- inherited Python child execution observed inside the App Sandbox boundary;
- CPython `3.14.7` arm64 runtime and certified dependency identity preserved;
- frozen SigLIP revision/weights preserved and CPU-only finite representations retained;
- FFmpeg/ffprobe `9.0.1` and source-native PTS `[0, 200, 400, 600]`, time base `1/1000` preserved;
- filesystem ALLOW and OS-denial evidence recorded;
- lifecycle normal completion observed: exit `0`, termination `completed`, graceful, not forced, `postCleanupAlive=false`;
- remote TCP: `APP_SANDBOX / DENIED / 0 bytes`;
- loopback TCP: `APP_SANDBOX / DENIED / 0 bytes`;
- DNS/UDP: `APP_SANDBOX / DENIED / 0 bytes`;
- proxy-shaped: `APP_SANDBOX / DENIED / 0 bytes`;
- provider-shaped: zero transmitted bytes, but boundary/outcome remain `NOT_OBSERVED` because the attempt terminated with ordinary DNS/name-resolution error `errno=8` rather than direct App Sandbox denial evidence.

These measured positive subclaims remain valid and should be reused rather than reimplemented.

---

## 5. Exact Current Stage-B Blocker

The evidence-closure branch correctly returns:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`

The current blocker is now narrow:

`PROVIDER_SHAPED_PROBE_EVIDENCE_PATH_MASKED_BY_NAME_RESOLUTION`

The provider-shaped probe calls TCP connect on hostname `api.openai.com:443`. Unlike the fixed numeric remote-TCP probe, the hostname path requires name resolution before transport connect evidence can be observed. The signed run terminated at ordinary DNS/name-resolution error `errno=8`, so the implementation correctly refused to relabel that result as `APP_SANDBOX / DENIED`.

This is an evidence-observability defect. It is not evidence that provider/cloud egress succeeded and not evidence that App Sandbox failed. No provider-shaped application payload was transmitted.

Because the fail-closed receipt requires all five network probes to carry acceptable denial evidence, receipt 1 cannot become complete PASS evidence and the second-run receipt/repeatability comparison cannot validly complete. No Stage-B certification candidate exists.

Detailed reconciliation:

`docs/audits/2026-09-13-post-stage-b-evidence-closure-needs-work-reconciliation.md`

---

## 6. Immediate Next Action

Do **not** weaken the receipt/verifier contract and do not start another broad Stage-B remediation blindly.

Run one narrow provider-shaped network-evidence diagnostic using the existing signed App Sandbox runner and synthetic sentinel-only traffic.

The diagnostic must:

1. reproduce the current hostname-based provider attempt under the signed sandbox and a controlled unsandboxed comparison;
2. separate name-resolution observation from transport-connect observation;
3. investigate attributable macOS OS/sandbox diagnostics for the provider-shaped attempt;
4. evaluate a deterministic provider-intent transport probe that does not depend on live DNS and sends no provider credentials, archive/model/user content, or application payload;
5. preserve direct evidence versus architectural inference explicitly;
6. recommend one minimal evidence method, or return to architecture review if the current per-probe OS-denial requirement is not meaningfully satisfiable.

Only after that diagnostic identifies a defensible evidence method should a bounded Stage-B continuation rerun two identical signed executions, schema-complete receipts, repeatability, verifier and fresh certification.

---

## 7. Current Authorization Boundary

Still prohibited without separate explicit authority:

- protected/archive media;
- held-out/scored Gate-0;
- Issue #17 activation;
- Gate promotion;
- MPS/CUDA;
- provider/cloud inference;
- model download/change;
- Stage-C/production work;
- Linux preservation mutation;
- Network Extension/system filtering;
- broad entitlement widening merely to force PASS;
- destructive cleanup;
- force push, hard reset, `git clean`, reflog destruction;
- private-key export or Apple-account/certificate mutation.

Synthetic network denial diagnostics may use only fixed harmless sentinel behavior and must not carry archive/model/user data or provider credentials.

---

## 8. Important `NOT_OBSERVED` Facts

Still not established:

- provider-shaped direct OS/App-Sandbox denial evidence;
- schema-complete Stage-B PASS receipt pair;
- same-signed-app Stage-B repeatability PASS;
- final Stage-B verifier PASS;
- Stage-B certified candidate;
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
8. Stage-A certification evidence;
9. `docs/audits/2026-09-13-post-stage-b-evidence-closure-needs-work-reconciliation.md`;
10. latest Stage-B closeout `implementation/macos-stage-b-evidence-closure-20260913@95ab12cd3d969a4b192ff6787f870dfe4b260eb8`.

Verify mutable/current claims against GitHub before acting.
