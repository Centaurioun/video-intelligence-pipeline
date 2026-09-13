# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/Codex sessions  
**Update ownership:** independent reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Canonical anchor before this reconciliation refresh:** `main@6cf94200d116b85e5e0c56242f5ee8759ab14c98`  
**Approved native-macOS design:** `design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`  
**Stage-A certification branch:** `certification/macos-stage-a-py314-post-remediation-20260913@95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`  
**Stage-B implementation branch:** `implementation/macos-stage-b-app-sandbox-feasibility-20260913@a8e012a67cbe8484d955bdf4bfd921233453f2df`  
**Latest reconciliation:** `docs/audits/2026-09-13-post-stage-b-signing-blocker-reconciliation.md`  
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

Stage A:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_CERTIFIED_PASS`

Stage-A certified substantive candidate:

`8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`

Stage-A certification closeout:

`95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

Stage B:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_BLOCKED`

Exact Stage-B blocker:

`BLOCKED_STAGE_B_STABLE_SIGNING_IDENTITY`

Prepared real Gate-0 Goal / Issue #17:

`INACTIVE`

No Gate promotion has occurred. Stage-A PASS is an execution-platform feasibility milestone; Stage-B BLOCKED is a signing prerequisite state, not Gate-0 retrieval-quality evidence.

---

## 2. Preserved Authority

Linux/bwrap dormant preservation:

`archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`

Native-macOS pre-pivot recovery baseline:

`archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`

Historical first Stage-A blocked attempt:

`implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`

These preservation refs remain unchanged. Do not rewrite, move, rebase, repurpose, or merge new macOS development into them.

---

## 3. Stage-A Certified Runtime / Scientific Evidence

Stage A remains fully certified at:

`CERTIFIED_CANDIDATE_SHA = 8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`

Certification closeout:

`CLOSEOUT_HEAD_SHA = 95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

`REMOTE_DURABILITY = PASS`

The frozen Stage-A reference remains CPython `3.14.7` native arm64, CPU-only local SigLIP `google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, weights SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, Transformers `5.17.0`, FFmpeg/ffprobe `9.0.1`, source-native time base `1/1000`, PTS `[0, 200, 400, 600]`, and no nominal-FPS frame inference.

No later Stage-B state changes Stage-A certification.

---

## 4. Stage-B Preserved Implementation

Governing design:

`design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`

Published plan:

`planning/macos-stage-b-app-sandbox-feasibility-20260913@549314cae82f4559e37ba64d8a7299b7907444e6`

Plan path/blob:

`docs/superpowers/plans/2026-09-13-native-macos-gate0-stage-b-app-sandbox-feasibility.md` / `97189b7322edd4de03ea5a61adad50e330460691`

Implementation branch/base:

`implementation/macos-stage-b-app-sandbox-feasibility-20260913@a8e012a67cbe8484d955bdf4bfd921233453f2df`

from:

`95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

Run ID:

`run-20260913-macos-stage-b-app-sandbox-feasibility`

Shared receipt contract:

`033ef0370e1367d8736007712ff2a3814f09c9a8`

Latest substantive implementation candidate before documentation closeout:

`f571a0c5b69ee99eab214b902d7c38fed3ff6311`

Closeout head:

`a8e012a67cbe8484d955bdf4bfd921233453f2df`

`REMOTE_DURABILITY = PASS`

No Stage-B `CERTIFIED_CANDIDATE_SHA` exists because execution was blocked before a signed App Sandbox run and before the three-certifier wave.

Preserved implementation includes the Foundation-only SwiftPM runner, deterministic attestation, lifecycle controller, narrow entitlement renderer/build-sign wrapper, Python Stage-A child worker and filesystem probes, five fixed network-denial probes, fail-closed receipt contract/verifier, run ledger, receipt, audit, and lane evidence.

Recorded pre-signing verification includes SwiftPM `8 passed`, full Gate-0 suite `227 passed`, Python compilation, shell syntax, `pip check`, and `git diff --check` passing. These are implementation/static evidence only, not App Sandbox feasibility PASS evidence.

---

## 5. Exact Stage-B Blocker

The execution host had no valid code-signing identity:

`security find-identity -p codesigning -v`

returned zero valid identities.

Therefore the build wrapper failed closed before signing or App-Sandboxed execution. No ad-hoc signature was misrepresented as final evidence.

Root-cause classification:

`NO_VALID_APPLE_DEVELOPMENT_SIGNING_IDENTITY_ON_HOST`

A valid local `Apple Development` signing identity must be established through user-controlled Apple/Xcode account management before the Stage-B experiment can resume.

Repository execution authority does not authorize creating/revoking Apple account certificates, changing developer-team membership, signing into an Apple account, or acquiring credentials on the user's behalf.

---

## 6. Stage-B `NOT_OBSERVED` State

Because signing was unavailable, all real boundary results remain `NOT_OBSERVED`:

- signed `.app` identity;
- actual App Sandbox entitlement enforcement;
- designated requirement;
- inherited sandbox behavior for Python / FFmpeg / ffprobe children;
- filesystem boundary allow/deny behavior;
- remote TCP denial;
- loopback TCP denial;
- DNS/UDP denial;
- proxy-shaped denial;
- provider-shaped denial;
- FFmpeg/ffprobe execution inside App Sandbox;
- same-signed-app two-run repeatability;
- final Stage-B verifier;
- final three-certifier closure.

Do not upgrade any of these to measured evidence until a signed continuation run actually observes them.

---

## 7. Immediate Next Action

Do **not** regenerate Stage-B implementation.

First satisfy the external prerequisite:

1. establish a valid local `Apple Development` signing identity using Apple/Xcode account management;
2. verify locally that `security find-identity -p codesigning -v` reports the identity;
3. resume Stage-B from the preserved implementation lineage at `a8e012a67cbe8484d955bdf4bfd921233453f2df` (or a fresh continuation branch based on that exact closeout);
4. revalidate Stage-A/model/tool/preservation identities;
5. build/sign the real App Sandbox bundle;
6. run the filesystem/network/child/lifecycle synthetic probes;
7. run same-signed-app repeatability and the Stage-B verifier;
8. freeze one substantive certification candidate and run three independent certifiers;
9. produce exactly one new Stage-B terminal disposition and stop.

Do not begin protected/archive media, held-out/scored Gate-0, Issue #17, MPS, or Gate promotion.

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
- destructive cleanup;
- force push, hard reset, `git clean`, reflog destruction;
- Apple-account credential handling or certificate/account mutation performed merely from repository authority.

The previously authorized Stage-B synthetic feasibility work may resume only after the stable local signing prerequisite exists and is independently observed.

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
10. Stage-B plan at `planning/macos-stage-b-app-sandbox-feasibility-20260913@549314cae82f4559e37ba64d8a7299b7907444e6`;
11. Stage-B implementation closeout `implementation/macos-stage-b-app-sandbox-feasibility-20260913@a8e012a67cbe8484d955bdf4bfd921233453f2df`.

Verify mutable/current claims against GitHub before acting.
