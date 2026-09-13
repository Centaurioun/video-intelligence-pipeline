# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/Codex sessions  
**Update ownership:** independent reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Canonical anchor before this reconciliation refresh:** `main@e9914e06b9175e06e183b45b95ccb19ed4dff2c5`  
**Approved native-macOS design:** `design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`  
**Stage-A certification branch:** `certification/macos-stage-a-py314-post-remediation-20260913@95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`  
**Historical Stage-B blocked implementation:** `implementation/macos-stage-b-app-sandbox-feasibility-20260913@a8e012a67cbe8484d955bdf4bfd921233453f2df`  
**Signed Stage-B continuation:** `implementation/macos-stage-b-signed-continuation-20260913@5920844bcb1a32c774c8d12ae9cc439821c1e80a`  
**Current remediation plan:** `planning/macos-stage-b-evidence-closure-20260913@869e1e84931baf746b71d0ac791cea7c0341224c`  
**Latest reconciliation:** `docs/audits/2026-09-13-post-stage-b-signed-needs-work-reconciliation.md`  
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

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`

Latest Stage-B signed continuation closeout:

`5920844bcb1a32c774c8d12ae9cc439821c1e80a`

Substantive SHA reviewed by all three NEEDS_WORK certifiers:

`b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3`

Stage-B `CERTIFIED_CANDIDATE_SHA`:

`NOT_CREATED`

Issue #17:

`INACTIVE`

No Gate promotion has occurred. Stage-B NEEDS_WORK is an execution-boundary evidence-completeness state, not Gate-0 retrieval-quality evidence.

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

## 4. Signing Prerequisite

The earlier signing blocker is cleared.

Usable signing identity:

`Apple Development: yiseri@gmail.com (67CW4SFWPM)`

SHA-1:

`B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7`

Certificate SHA-256:

`94C1D4ED57421E3CA9F4BA861F0610A84E0E25EB9210D83631EA04FA86A8D1C2`

Team identifier:

`VF4LJB772J`

The signed continuation freshly revalidated this identity and used it successfully for the Stage-B app. Do not treat signing as the current blocker.

---

## 5. Measured Stage-B Positive Evidence

The signed continuation produced real synthetic App Sandbox evidence:

- signed arm64 `.app` with strict/deep codesign verification PASS;
- `com.apple.security.app-sandbox=true`;
- no `com.apple.security.network.client` entitlement;
- no `com.apple.security.network.server` entitlement;
- no `com.apple.security.inherit` entitlement;
- signed runner exit `0`;
- inherited Python child execution inside the App Sandbox boundary;
- CPython `3.14.7` arm64 identity and certified dependency lock preserved;
- frozen SigLIP revision/weights preserved;
- CPU-only finite non-zero image/text representations of dimension `768`;
- FFmpeg/ffprobe `9.0.1` arm64 preserved;
- source-native PTS `[0, 200, 400, 600]`, time base `1/1000`;
- immutable input/tool/model identities unchanged before/after;
- filesystem ALLOW: source/model/synthetic reads, runtime/tool execution, output read/write;
- filesystem DENY with OS permission failure (`errno=1`): source write, model-root write, synthetic-root write, deliberately non-entitled Desktop read.

These are valid measured subclaims and should be reused, not reimplemented.

---

## 6. Exact Stage-B NEEDS_WORK Gaps

All three independent certifiers reviewed exactly:

`b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3`

and returned `NEEDS_WORK`.

Mandatory evidence still missing at the required receipt/certification level:

- remote TCP denial probe;
- loopback TCP denial probe;
- DNS/UDP denial probe;
- proxy-shaped denial probe;
- provider-shaped denial probe;
- successful application-payload-byte accounting for all five probes;
- explicit lifecycle/no-orphan receipt;
- same-signed-app second execution and invariant comparison;
- schema-complete `stage-b-app-sandbox.v1` receipt;
- final Stage-B verifier PASS;
- final three-certifier PASS.

Verified code-level cause:

- the network probe module exists but is not called by the worker;
- the lifecycle controller exists but the real main launch path bypasses it;
- only a `stage-b-worker.v1` subreceipt is retained, while the final verifier expects the complete Stage-B contract;
- only one signed app run was retained.

These are bounded evidence-wiring/closure defects. They do not justify entitlement widening or architecture replacement.

---

## 7. Immediate Next Action

Use the remediation plan:

`planning/macos-stage-b-evidence-closure-20260913@869e1e84931baf746b71d0ac791cea7c0341224c`

Plan path/blob:

`docs/superpowers/plans/2026-09-13-macos-stage-b-evidence-closure.md` / `1acd19ea7596f2ea78f46fbbf4dd279bd376133f`

Start a new implementation branch from signed-continuation closeout `5920844...`.

Required sequence:

1. wire existing fixed network probes into the sandboxed worker;
2. route the real child launch through the existing lifecycle controller;
3. assemble the complete Stage-B receipt without synthesizing missing evidence;
4. build/sign once and run the identical signed app twice with fresh output roots and host sentinels;
5. verify both receipts and repeatability;
6. run full regression/review;
7. freeze one substantive candidate;
8. run three independent certifiers on exactly that SHA;
9. return exactly one Stage-B terminal disposition and stop.

If any forbidden network route succeeds, lifecycle leaves a child alive, repeatability differs, or verifier fails, preserve the evidence and return NEEDS_WORK; do not weaken the security contract.

---

## 8. Current Authorization Boundary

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
8. `docs/audits/2026-09-13-post-stage-a-certification-pass-reconciliation.md`;
9. `docs/audits/2026-09-13-post-stage-b-signing-blocker-reconciliation.md`;
10. `docs/audits/2026-09-13-stage-b-signing-prerequisite-cleared-reconciliation.md`;
11. `docs/audits/2026-09-13-post-stage-b-signed-needs-work-reconciliation.md`;
12. Stage-B evidence-closure plan `planning/macos-stage-b-evidence-closure-20260913@869e1e84931baf746b71d0ac791cea7c0341224c`;
13. signed continuation closeout `implementation/macos-stage-b-signed-continuation-20260913@5920844bcb1a32c774c8d12ae9cc439821c1e80a`.

Verify mutable/current claims against GitHub before acting.
