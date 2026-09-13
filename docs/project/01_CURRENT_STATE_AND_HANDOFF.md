# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/Codex sessions  
**Update ownership:** independent reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Canonical anchor before this reconciliation refresh:** `main@aeb4cb964f22ebc57d9a2cf0657d5941e7a4359b`  
**Approved native-macOS design:** `design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`  
**Stage-A certification branch:** `certification/macos-stage-a-py314-post-remediation-20260913@95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`  
**Latest Stage-B evidence closure:** `implementation/macos-stage-b-evidence-closure-20260913@95ab12cd3d969a4b192ff6787f870dfe4b260eb8`  
**Latest Gate-0 diagnostic:** `diagnostic/stage-b-provider-probe-observability-20260913@865c55c30147eb5320a80b70344f6201f98332f8`  
**Latest reconciliation:** `docs/audits/2026-09-13-post-provider-probe-diagnostic-reconciliation.md`  
**Four-Gate bootstrap planning authority:** `planning/four-gate-portfolio-bootstrap-20260913@8b5f4990703dec8c939f4f18d4852887b8508af0`  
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

Provider-probe diagnostic terminal disposition:

`STAGE_B_PROVIDER_PROBE_DIAGNOSTIC_ARCHITECTURE_REVIEW_REQUIRED`

Accepted Gate-0 portfolio continuation base:

`GATE0_EXECUTION_BASE_SHA = 865c55c30147eb5320a80b70344f6201f98332f8`

Stage-B `CERTIFIED_CANDIDATE_SHA`:

`NOT_CREATED`

Issue #17:

`INACTIVE`

No Gate promotion has occurred. Stage-B NEEDS_WORK remains an execution-boundary evidence/observability state, not Gate-0 retrieval-quality evidence.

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

The latest signed evidence-closure run preserves measured native App Sandbox subclaims:

- Apple Development signing identity and strict signed-bundle verification PASS;
- `com.apple.security.app-sandbox=true`;
- no network client/server/inherit entitlements;
- inherited Python child execution observed inside App Sandbox;
- CPython `3.14.7` arm64 runtime/model/tool identities preserved;
- filesystem ALLOW and OS-denial evidence recorded;
- lifecycle normal completion observed with no orphan after cleanup;
- remote TCP: `APP_SANDBOX / DENIED / 0 bytes`;
- loopback TCP: `APP_SANDBOX / DENIED / 0 bytes`;
- DNS/UDP: `APP_SANDBOX / DENIED / 0 bytes`;
- proxy-shaped: `APP_SANDBOX / DENIED / 0 bytes`;
- provider-shaped: zero transmitted application bytes, but direct per-probe boundary/outcome remains `NOT_OBSERVED`.

These positive subclaims remain valid and should be reused rather than reimplemented.

---

## 5. Provider-Probe Diagnostic Result

Terminal diagnostic branch:

`diagnostic/stage-b-provider-probe-observability-20260913@865c55c30147eb5320a80b70344f6201f98332f8`

Terminal disposition:

`STAGE_B_PROVIDER_PROBE_DIAGNOSTIC_ARCHITECTURE_REVIEW_REQUIRED`

Verified root-cause interpretation:

- the provider-shaped path passes hostname `api.openai.com` to `socket.connect()`;
- name resolution/support-path failure occurs before a transport result can be deterministically attributed to that probe;
- Python surfaces ordinary resolver failure `errno=8`;
- PID-correlated macOS logs show App Sandbox denials in the signed child/resolver environment, but not with enough hostname/probe attribution to upgrade the provider-shaped receipt row;
- a DNS-independent numeric synthetic target yields direct generic remote-TCP denial only and is not semantically distinct from the already-working `remote_tcp` sentinel;
- therefore H2 is best supported and H3 requires explicit architecture/evidence-semantics review.

The fail-closed receipt/verifier behavior remains correct. `errno=8` must not be silently relabeled as `APP_SANDBOX / DENIED`.

### Scope incident

The diagnostic disclosed one unauthorized provider-transport incident: an inline host-side trace accidentally established a TCP connection to a resolved provider address. No application payload or credentials were sent. The incident was stopped immediately and did not mutate production code, entitlements, receipts/verifier semantics, model assets, or preservation refs. It remains part of the durable diagnostic record and does not authorize future provider transport.

Detailed reconciliation:

`docs/audits/2026-09-13-post-provider-probe-diagnostic-reconciliation.md`

---

## 6. Exact Immediate Next Actions

Two independent next surfaces now exist:

### Gate 0

Open a narrow architecture/evidence-semantics review. Decide explicitly whether Stage-B security authority truly requires hostname-specific direct denial evidence, or whether another evidence formulation can satisfy the intended no-egress property without silently weakening the contract. Do not implement remediation until that review is approved.

### Four-Gate portfolio bootstrap

The previous hard precondition is now satisfied: the provider-probe diagnostic is terminal and independently reconciled, and the Gate-0 continuation base is unambiguous.

Bootstrap authority:

`planning/four-gate-portfolio-bootstrap-20260913@8b5f4990703dec8c939f4f18d4852887b8508af0`

Executable entrypoint:

`docs/superpowers/plans/2026-09-13-four-gate-portfolio-bootstrap-entrypoint.md`

Plan blob:

`faca30007052246f08a2fc159afb660377f492db`

Entrypoint blob:

`27bf8d9fb255ce1ebc5c553ef0bf34687381dc69`

The bootstrap may now be executed by the admin-root Codex, subject to fresh runtime preflight and stale-base checks. Bootstrap creates control-plane worktrees/branches/state only and must stop before actual Gate implementation.

---

## 7. Current Authorization Boundary

Still prohibited without separate explicit authority:

- protected/archive media;
- held-out/scored Gate-0;
- Issue #17 activation;
- Gate promotion;
- MPS/CUDA;
- provider/cloud inference or provider transport beyond separately authorized harmless diagnostics;
- model download/change;
- Linux preservation mutation;
- Network Extension/system filtering;
- broad entitlement widening merely to force PASS;
- destructive cleanup;
- force push, hard reset, `git clean`, reflog destruction;
- private-key export or Apple-account/certificate mutation.

Four-Gate bootstrap authority is limited to the effects recorded in its planning branch/approval receipt.

---

## 8. Important `NOT_OBSERVED` Facts

Still not established:

- provider-shaped direct hostname-specific OS/App-Sandbox denial evidence;
- architecture decision on whether such hostname-specific evidence is truly required;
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
9. `docs/audits/2026-09-13-post-provider-probe-diagnostic-reconciliation.md`;
10. diagnostic branch `diagnostic/stage-b-provider-probe-observability-20260913@865c55c30147eb5320a80b70344f6201f98332f8`;
11. four-Gate planning authority when working on portfolio bootstrap.

Verify mutable/current claims against GitHub before acting.
