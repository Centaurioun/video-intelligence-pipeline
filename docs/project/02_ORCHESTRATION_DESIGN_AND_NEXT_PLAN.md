# Video Intelligence Pipeline — Orchestration Design & Next Plan

**Document role:** condensed repository-level orientation to the current preferred orchestration and execution sequencing  
**Update frequency:** only after material orchestration/design changes  
**Last refreshed:** 2026-09-13  
**Execution authority:** none created by this document; current explicit user authorization controls  
**Latest Stage-B closeout:** `implementation/macos-stage-b-evidence-closure-20260913@95ab12cd3d969a4b192ff6787f870dfe4b260eb8`  
**Latest reconciliation:** `docs/audits/2026-09-13-post-stage-b-evidence-closure-needs-work-reconciliation.md`

---

## 1. Current Preferred Orchestration

The preferred orchestration remains **Hierarchical Continuous Parallelism** with rolling-frontier scheduling, exclusive writer ownership, immutable candidate/milestone SHAs, durable Git-backed ledgers/receipts, controller-only integration, stale-base detection, adaptive concurrency, and bounded remediation/certification.

Superpowers routing remains trigger-based: approved design → `writing-plans`; isolated implementation → `using-git-worktrees`; independent work → `dispatching-parallel-agents`; behavior change → `test-driven-development`; unexpected failure → `systematic-debugging`; received review findings → `receiving-code-review`; completion claims → `verification-before-completion`.

Stage-B architecture is not being reopened by default. The current task is a narrow observability/root-cause diagnostic before any further remediation.

---

## 2. Current Platform Architecture

The approved execution direction remains native Apple-Silicon macOS.

Governing design:

`design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`

```text
Gate-0 scientific core
        |
        +-- macos_native_dev_cpu_v1
        |      Stage A; CERTIFIED PASS
        |
        +-- macos_app_sandbox_v1
        |      Stage B; NEEDS_WORK on provider-probe evidence observability
        |
        +-- linux_bwrap_v1
               frozen dormant portability backend
```

Scientific invariants remain unchanged. Linux/bwrap remains frozen dormant.

---

## 3. Stage-A Certified PASS

Certified candidate:

`8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`

Certification closeout:

`95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

Stage-A evidence is unchanged. Gate-0 maturity remains `M3_SYNTHETIC_READY`.

---

## 4. Stage-B Current Result

Latest branch:

`implementation/macos-stage-b-evidence-closure-20260913@95ab12cd3d969a4b192ff6787f870dfe4b260eb8`

Terminal disposition:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`

Current reconciled subtype:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`

No `CERTIFIED_CANDIDATE_SHA` exists yet.

The latest signed run materially closed most previously missing evidence:

- signing/App Sandbox identity;
- inherited Python child boundary;
- runtime/model/tool identities;
- filesystem allow/deny evidence;
- lifecycle normal-completion evidence;
- remote TCP denial / zero bytes;
- loopback TCP denial / zero bytes;
- DNS/UDP denial / zero bytes;
- proxy-shaped denial / zero bytes.

The provider-shaped attempt transmitted zero bytes but returned ordinary DNS/name-resolution failure (`errno=8`), so it correctly remains `NOT_OBSERVED` rather than being upgraded to an App Sandbox denial.

Detailed reconciliation:

`docs/audits/2026-09-13-post-stage-b-evidence-closure-needs-work-reconciliation.md`

---

## 5. Root-Cause Interpretation

Current code implements the provider-shaped probe as a TCP connect to hostname:

`api.openai.com:443`

The hostname path requires name resolution before the transport connect can be observed. In the signed sandbox run, name resolution failed with ordinary DNS error before a direct transport-level App Sandbox denial was surfaced.

The fail-closed classifier is behaving correctly: only direct permission/sandbox denial is accepted as `APP_SANDBOX / DENIED`; ordinary DNS/refusal/timeout/route failures remain `NOT_OBSERVED`.

Therefore the current problem is not "network escape succeeded". It is:

`PROVIDER_SHAPED_PROBE_EVIDENCE_PATH_MASKED_BY_NAME_RESOLUTION`

Do not solve this by relabeling `errno=8`, widening entitlements, or weakening the verifier.

---

## 6. Exact Next Action

The next task is a narrow **provider-shaped network-evidence diagnostic**, not another broad Stage-B implementation wave.

Use `systematic-debugging` and preserve the existing signed runner/worker evidence.

Required diagnostic sequence:

```text
current signed Stage-B closeout 95ab12cd...
→ reproduce provider hostname path under signed sandbox
→ controlled unsandboxed comparison
→ separate name-resolution stage from transport-connect stage
→ inspect attributable macOS sandbox/OS denial diagnostics
→ evaluate deterministic provider-intent transport evidence without live DNS dependency
→ compare evidence strength and failure modes
→ choose one minimal defensible evidence method OR return to architecture review
→ stop
```

No receipt/verifier contract change is authorized during this diagnostic.

If the diagnostic identifies a direct OS-boundary evidence method, then plan one small continuation that reruns two identical signed executions, complete receipts, repeatability, verifier and fresh certification.

If the current provider-per-probe OS-denial requirement proves technically meaningless or unsatisfiable under the approved App Sandbox boundary, return to architecture review explicitly. Do not silently relax it.

---

## 7. Diagnostic Scope / Parallelism

The diagnostic is small enough that parallelism should be used only where genuinely independent. Useful parallel lanes may include:

1. provider probe data-flow/root-cause tracing;
2. macOS sandbox/unified-log evidence investigation;
3. deterministic DNS-independent provider-intent probe design;
4. independent contract/evidence review.

Use isolated worktrees or read-only lanes with exclusive ownership. Do not manufacture duplicate work.

No production remediation should be integrated until the diagnostic conclusion selects one evidence method.

---

## 8. Stage-B PASS Boundary Remains Unchanged

PASS still requires, among all measured subclaims:

- remote TCP OS-boundary denial;
- loopback TCP OS-boundary denial;
- DNS/UDP OS-boundary denial;
- proxy-shaped OS-boundary denial;
- provider-shaped evidence meeting the approved boundary standard;
- zero successful application payload bytes for denied probes;
- explicit lifecycle/no-orphan evidence;
- same-signed-app two-run repeatability;
- schema-complete receipt validation;
- final verifier PASS;
- fresh independent certification on one exact substantive SHA.

Do not infer missing evidence.

---

## 9. Preservation / Prohibited Scope

Preservation refs remain unchanged:

- `archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`;
- `archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`.

Still prohibited without separate explicit authority: protected/archive media; held-out/scored Gate-0; Issue #17; Gate promotion; MPS/CUDA; provider/cloud inference; model download/change; Linux preservation mutation; Network Extension/system filtering; entitlement widening merely to force PASS; destructive cleanup; force push; hard reset; `git clean`; reflog destruction; private-key export or Apple-account/certificate mutation.

Synthetic denial diagnostics may use fixed harmless sentinels only and must not carry archive/model/user data or provider credentials.

For exact current SHAs and state, read `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` first.
