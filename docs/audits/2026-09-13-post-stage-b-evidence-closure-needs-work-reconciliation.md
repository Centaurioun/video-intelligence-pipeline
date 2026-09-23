# Post-Stage-B Evidence-Closure NEEDS_WORK Reconciliation

**Date:** 2026-09-13  
**Role:** independent reconciliation of `implementation/macos-stage-b-evidence-closure-20260913`  
**Remote closeout head:** `95ab12cd3d969a4b192ff6787f870dfe4b260eb8`  
**Controller-reported disposition:** `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`

## 1. Independently verified terminal state

The Stage-B evidence-closure branch is remotely durable at `95ab12cd3d969a4b192ff6787f870dfe4b260eb8`. No `CERTIFIED_CANDIDATE_SHA` was issued.

The committed receipt and audit preserve the fail-closed result rather than upgrading incomplete network evidence.

Measured positive Stage-B evidence now includes:

- Apple Development signing identity and strict signed-bundle verification;
- `com.apple.security.app-sandbox=true`;
- no network client/server/inherit entitlements;
- native CPython 3.14.7 arm64 Stage-A runtime identity;
- frozen local SigLIP model identity and CPU-only finite representations;
- FFmpeg/ffprobe 9.0.1 and source-native PTS/time-base evidence;
- filesystem allow and OS-denial observations;
- explicit child inheritance `APP_SANDBOX`;
- normal child lifecycle completion with no forced cleanup and `postCleanupAlive=false`;
- remote TCP App-Sandbox denial with zero transmitted bytes;
- loopback TCP App-Sandbox denial with zero transmitted bytes;
- DNS/UDP App-Sandbox denial with zero transmitted bytes;
- proxy-shaped App-Sandbox denial with zero transmitted bytes.

The provider-shaped probe remains unresolved:

- `boundary=NOT_OBSERVED`;
- `outcome=NOT_OBSERVED`;
- `transmitted_bytes=0`;
- `errno=8` ordinary DNS/name-resolution failure.

Because the top-level receipt requires all five network probes to contain positive OS-boundary denial evidence, receipt assembly/verifier correctly fail closed and same-signed-app repeatability cannot reach a verified pair-comparison state.

## 2. Root-cause evidence

The provider-shaped probe is implemented as a TCP connect to hostname `api.openai.com:443`.

The TCP helper passes the hostname directly to `socket.connect`. Unlike the fixed numeric-address remote TCP probe, this path requires name resolution before a transport connect can be observed. In the signed run, that provider-shaped path terminated with ordinary DNS/name-resolution error `errno=8` rather than an `EPERM`/`EACCES` App Sandbox socket denial.

The implementation deliberately maps only permission-denial evidence to `APP_SANDBOX / DENIED`; ordinary DNS/refusal/timeout/route failures remain `NOT_OBSERVED`. That classification is correct and must not be weakened.

Current evidence therefore supports this narrower diagnosis:

`PROVIDER_SHAPED_PROBE_EVIDENCE_PATH_MASKED_BY_NAME_RESOLUTION`

This is an evidence-instrumentation/observability problem at the provider-shaped probe seam. It is **not** evidence that provider/cloud egress succeeded, and it is **not** evidence that the App Sandbox architecture failed. Four independent network classes already produced measured App-Sandbox denials and no application payload was transmitted by the provider-shaped attempt.

## 3. Review findings versus final bounded remediation

The initial four review memos correctly returned `NEEDS_WORK` at an earlier candidate and identified controller metadata, lifecycle, receipt-shape, repeatability-projection, and provenance defects in addition to missing network closure.

The final evidence-closure audit records bounded remediation of the controller metadata, child evidence, venv propagation, and run-variant comparison issues. The terminal branch nevertheless remains `NEEDS_WORK` because the provider-shaped probe cannot be upgraded from ordinary DNS failure to measured OS-boundary denial, so receipt 1 cannot become schema-complete PASS evidence and receipt 2/repeatability certification cannot validly complete.

Do not reinterpret the earlier reviewer memos as final PASS memos; no Stage-B certification candidate exists yet.

## 4. Independent disposition

Current reconciled Stage-B state:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`

Stage A remains certified PASS. Gate-0 maturity remains `M3_SYNTHETIC_READY`. Issue #17 remains inactive. No Gate promotion has occurred.

## 5. Required next action — diagnostic before fix

Do not immediately change the receipt contract or weaken the five-probe PASS rule.

Run one narrow provider-shaped network-evidence diagnostic using the existing signed App Sandbox runner and synthetic sentinel-only traffic. The diagnostic must determine where the provider-shaped path is blocked and what evidence can be attributed to the OS boundary.

At minimum it should:

1. reproduce the current hostname-based provider-shaped attempt under the signed sandbox and a controlled unsandboxed comparison;
2. separately observe name-resolution and transport-connect stages so DNS failure cannot mask the transport boundary;
3. investigate whether attributable macOS sandbox-denial evidence can be captured from OS diagnostics/logging for the provider-shaped attempt;
4. evaluate a deterministic provider-intent transport probe that does not depend on live DNS, without sending provider credentials, archive/model/user content, or application payload;
5. preserve the distinction between direct OS-boundary evidence and architectural inference;
6. recommend one minimal evidence method, or return to architecture review if the current per-probe requirement is not meaningfully satisfiable.

No receipt/verifier relaxation should occur during the diagnostic. No Network Extension, system filtering, entitlement widening, protected media, provider inference, model change, MPS/CUDA, scored Gate-0, Issue #17, or Gate promotion is authorized.

## 6. After the diagnostic

Only if the diagnostic establishes a defensible direct evidence method should a bounded Stage-B remediation continuation be planned/executed. That continuation would rerun the identical signed app twice, assemble schema-complete receipts, run repeatability and verifier checks, freeze one substantive candidate, and dispatch fresh independent certifiers.

Until then:

`CERTIFIED_CANDIDATE_SHA = NOT_CREATED`

`STAGE_B = NEEDS_WORK`
