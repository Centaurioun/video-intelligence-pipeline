# Remaining-Work DAG

## Portfolio conclusion

The project remains ChatGPT-first. The next executable program step is not Codex and not live Gate-0 execution.

Immediate program sequence:

PF-N01-F-COLD-REVIEW = COMPLETE at R3 review head 215556ae550272707243ea2f6954240a3d7858d8
→ PF-N01B-R3-TARGETED-REREVIEW
→ PF-O01-GRAPH-APPROVAL
→ then two dependency-safe ChatGPT Goals may proceed:

1. NW-G0-PLAN: G0-N01-PLAN-REVISION → G0-N02-PLAN-REVIEW.
2. NW-X-PORTABILITY: X-N01-WORKSPACE-VERIFIER + X-N02-FFMPEG-TEST-SEAM + X-P01-SAFE-PORTABLE-SUITES, followed by X-P02 where the seam is available.

NW-X-PORTABILITY is useful but not on the Gate-0/Gate-1 critical path. If an exact runnable snapshot is unavailable in a future ChatGPT sandbox, the execution state remains NOT_OBSERVED; the work is not reassigned to Codex merely for convenience.

## Critical path

PF-N01-F-COLD-REVIEW (completed R3 review of original F)
→ PF-N01B-R3-TARGETED-REREVIEW
→ PF-O01-GRAPH-APPROVAL
→ G0-N01-PLAN-REVISION
→ G0-N02-PLAN-REVIEW
→ G0-O01-PLAN-APPROVAL
→ G0-O01B-IMPLEMENTATION-AUTH
→ G0-P01-PORTABLE-IMPLEMENTATION
→ { G0-M01-MAC-PREFLIGHT || G0-O02-RUNTIME-POLICY }
→ G0-O03-LIVE-PROBE-AUTH
→ G0-M02-LIVE-PROBE
→ G0-N03-TERMINAL-RECON
→ G1-N01-UPSTREAM-PROVENANCE
→ Gate-1 real-study scope/preregistration/execution can un-park.

The braces denote dependency-safe overlap, not a new executor primitive: safe Mac-local preflight and runtime-policy preparation may proceed in parallel where their own authority permits. G0-O03 requires both. G0-M02 carries the actual governed App-Sandbox/Stage-B runtime observations and depends directly on G0-M01, G0-O02, and G0-O03, so no runtime observation can cross the policy/live-authorization boundary early.

Gate-0 plan approval and implementation authorization are two separately recorded owner decisions even if taken in one future owner interaction. Runtime policy, live-probe authorization, environment exceptions, and Gate promotion remain separate.

Gate-0 promotion is deliberately not inserted as an automatic prerequisite to Gate-1. Gate-1 requires an accepted terminal validity-bearing Gate-0 result/receipt identity; any Gate-0 promotion is a separate owner ruling.

## Parallel/non-serial fronts

- Gate 1 provider execution is not preassigned to ChatGPT or Codex. After exact preregistration and owner execution/provider authority, G1-N02A performs capability/routing only; G1-N02B blocks comparison until every preregistered arm has one valid terminal state.
- Gate 2 stays parked for real outcomes. Its preregistration candidate is useful evidence, but no real workload, deficit, or mechanism is selected. G2-N03B is a fail-closed admission closure; assessment alone cannot unlock measurement. DEP-4 bookkeeping reconciliation remains independent.
- Gate 3 does not depend on Gate 0 for its historical residual repair. One owner reopening decision could later unlock ChatGPT TDD fixes for F-1/F-2/F-3/F-5 while F-4 remains local-measurement work.
- Cross-cutting portability work can proceed independently after the reviewed graph is owner-approved.
- Protected/archive media, provider/API execution, model download/change, production/export, and Gate promotion remain hard owner boundaries.

## CHATGPT_NEXT_WAVE

### NW-G0-PLAN — highest priority / critical path

Scope:
- author one authoritative next full Gate-0 plan revision on the correct Gate-0 authority lineage;
- close PB-1..PB-12 without widening certified rev7;
- run deterministic plan-lint/static checks;
- freeze once;
- obtain a fresh clean plan review.

This is CHATGPT_NATIVE work. It must not be sent to Codex and it must not create a second quasi-authoritative plan copy on the main-based synthesis branch.

### NW-X-PORTABILITY — parallel, non-critical-path

Scope:
- repair the stale workspace-verifier source-boundary false-red with RED-GREEN TDD;
- add the bounded test-only explicit FFmpeg/ffprobe executable-path seam;
- run high-value exact-snapshot portable suites where materialization is available;
- preserve Linux/tool identities and FFMPEG_VERSION_SENSITIVE boundaries.

This is CHATGPT_PORTABLE_EXECUTABLE work. It should stop as NOT_OBSERVED if exact snapshot execution is unavailable rather than being relabeled Mac-only.

## Node register summary

| Node | Owner | Status | Primary executor | Dependencies | Task |
| --- | --- | --- | --- | --- | --- |
| F-C01-A-PREP | Gate 0 | COMPLETE | CHATGPT_NATIVE | NONE | Consume the independently reviewed Lane-A Gate-0 preparation package and its PB-1..PB-12 remediation packet. |
| F-C02-B-PREP | Gate 1 | COMPLETE | CHATGPT_NATIVE | NONE | Consume the corrected and re-reviewed Gate-1 preparation package with the native/portable/local capability split. |
| F-C03-C-PREP | Gate 2 | COMPLETE | CHATGPT_NATIVE | NONE | Consume Lane-C Gate-2 preparation while preserving C-N1 and C-N2. |
| F-C04-D-PREP | Gate 3 | COMPLETE | CHATGPT_NATIVE | NONE | Consume Lane-D Gate-3/FVS crosswalk and residual reassessment with the container.py dependency delta preserved. |
| F-C05-E-PORTABLE | Cross-cutting | COMPLETE | CHATGPT_NATIVE | NONE | Consume corrected Lane-E portability evidence including bounded FFmpeg replay and privacy-minimal Mac bundle. |
| F-C06-COLD-REVIEWS | Portfolio | COMPLETE | CHATGPT_NATIVE | F-C01-A-PREP, F-C02-B-PREP, F-C03-C-PREP, F-C04-D-PREP, F-C05-E-PORTABLE | Consume the controlling R1/R2 cold reviews including targeted B/E re-reviews. |
| PF-N01-F-COLD-REVIEW | Portfolio | COMPLETE | CHATGPT_NATIVE | F-C06-COLD-REVIEWS | Consume the completed independent R3 Sol/High cold review of original F head 73a65c5f3390ea39d8e0ce069f81f04d6a5d3978. |
| PF-N01B-R3-TARGETED-REREVIEW | Portfolio | READY | CHATGPT_NATIVE | PF-N01-F-COLD-REVIEW | Have the same independent R3 reviewer perform a targeted re-review of this bounded synthesis-correction generation only. |
| PF-O01-GRAPH-APPROVAL | Portfolio | BLOCKED | OWNER_REQUIRED | PF-N01B-R3-TARGETED-REREVIEW | Owner approves or revises the cold-reviewed remaining-work graph before residual execution/integration. |
| G0-N01-PLAN-REVISION | Gate 0 | BLOCKED | CHATGPT_NATIVE | PF-O01-GRAPH-APPROVAL, F-C01-A-PREP | Author the next complete authoritative Gate-0 evidence-DAG implementation-plan revision that closes PB-1..PB-12 without widening certified rev7. |
| G0-N02-PLAN-REVIEW | Gate 0 | BLOCKED | CHATGPT_NATIVE | G0-N01-PLAN-REVISION | Perform a fresh clean review of the single frozen revised Gate-0 plan. |
| G0-O01-PLAN-APPROVAL | Gate 0 | BLOCKED | OWNER_REQUIRED | G0-N02-PLAN-REVIEW | Approve or revise the exact cleanly reviewed Gate-0 implementation plan. |
| G0-O01B-IMPLEMENTATION-AUTH | Gate 0 | BLOCKED | OWNER_REQUIRED | G0-O01-PLAN-APPROVAL | Explicitly authorize execution of the exact owner-approved bounded Gate-0 implementation plan. |
| G0-P01-PORTABLE-IMPLEMENTATION | Gate 0 | BLOCKED | CHATGPT_PORTABLE_EXECUTABLE | G0-O01B-IMPLEMENTATION-AUTH | Implement and verify the environment-neutral/static portion of the owner-approved Gate-0 plan with TDD on an exact snapshot. |
| G0-M01-MAC-PREFLIGHT | Gate 0 | BLOCKED | CODEX_MAC_LOCAL_REQUIRED | G0-P01-PORTABLE-IMPLEMENTATION, G0-O01B-IMPLEMENTATION-AUTH | Collect safe target-Mac pre-runtime facts: read-only local environment/runtime/tool/filesystem prerequisites and, only inside explicit implementation/build-sign authorization, signed-build/codesign identity. Do not perform governed Stage-B/App-Sandbox denial attempts. |
| G0-O02-RUNTIME-POLICY | Gate 0 | BLOCKED | OWNER_REQUIRED | G0-O01B-IMPLEMENTATION-AUTH, G0-P01-PORTABLE-IMPLEMENTATION | Issue the exact Generation-B runtime policy decision required before Generation-B/live execution. |
| G0-O03-LIVE-PROBE-AUTH | Gate 0 | BLOCKED | OWNER_REQUIRED | G0-M01-MAC-PREFLIGHT, G0-O02-RUNTIME-POLICY | Explicitly authorize the live signed Stage-B/Generation-B probe. |
| G0-O05-ENV-EXCEPTION | Gate 0 | PARKED | OWNER_REQUIRED | G0-M01-MAC-PREFLIGHT | Authorize any model download/change, dependency installation, entitlement/signing widening, or comparable environment expansion only if proven necessary. |
| G0-M02-LIVE-PROBE | Gate 0 | BLOCKED | CODEX_MAC_LOCAL_REQUIRED | G0-M01-MAC-PREFLIGHT, G0-O02-RUNTIME-POLICY, G0-O03-LIVE-PROBE-AUTH | Execute the authorized signed Mac Stage-B probe, including attributable governed App-Sandbox filesystem/socket/network denial observations and Stage-B attempt behavior, and capture validity-bearing evidence. |
| G0-N03-TERMINAL-RECON | Gate 0 | BLOCKED | CHATGPT_NATIVE | G0-M02-LIVE-PROBE | Repository-statically reconcile and independently verify the exact terminal Gate-0 result/receipt identity and validity. |
| G0-O04-PROMOTION | Gate 0 | PARKED | OWNER_REQUIRED | G0-N03-TERMINAL-RECON | Decide any Gate-0 promotion after admissible Gate evidence exists. |
| G1-N01-UPSTREAM-PROVENANCE | Gate 1 | BLOCKED | CHATGPT_NATIVE | G0-N03-TERMINAL-RECON | Verify repository-statically that the supplied Gate-0 SHA is the accepted terminal validity-bearing result/receipt. |
| G1-O01-REAL-SCOPE | Gate 1 | BLOCKED | OWNER_REQUIRED | G1-N01-UPSTREAM-PROVENANCE | Select and authorize the first real comparison scope: question/estimand/changed axis, corpus authority/access, reviewers, and any model/provider intent. |
| G1-N02-PREREGISTRATION | Gate 1 | BLOCKED | CHATGPT_NATIVE | G1-O01-REAL-SCOPE | Build the exact real Gate-1 preregistration and evidence package from the owner-selected scope. |
| G1-O02-EXEC-AUTH | Gate 1 | BLOCKED | OWNER_REQUIRED | G1-N02-PREREGISTRATION | Approve the exact frozen real Gate-1 preregistration and execution envelope. |
| G1-N02A-PROVIDER-ROUTING | Gate 1 | BLOCKED | CHATGPT_NATIVE | G1-O02-EXEC-AUTH | After exact preregistration and execution authorization exist, inspect the actually available authorized provider-capable environment and route any required provider arm to an already-approved executor class; perform no provider call. |
| G1-M01-LOCAL-ARM | Gate 1 | BLOCKED | CODEX_MAC_LOCAL_REQUIRED | G1-O02-EXEC-AUTH | Bind exact local packet/runtime identities, materialize authorized corpus/query inputs, and execute authorized local arm(s) with resource evidence. |
| G1-N02B-ARM-CLOSURE | Gate 1 | BLOCKED | CHATGPT_NATIVE | G1-M01-LOCAL-ARM, G1-N02A-PROVIDER-ROUTING | Fail closed unless every arm named by the frozen Gate-1 preregistration has exactly one protocol-valid terminal state before deterministic comparison verification. |
| G1-P02-DETERMINISTIC-VERIFY | Gate 1 | BLOCKED | CHATGPT_PORTABLE_EXECUTABLE | G1-N02B-ARM-CLOSURE | Verify schemas/contracts/label firewall and deterministically replay ranking, evaluation, report, and verifier logic over frozen measured artifacts. |
| G1-N03-EVIDENCE-PACKAGE | Gate 1 | BLOCKED | CHATGPT_NATIVE | G1-P02-DETERMINISTIC-VERIFY, G1-N02B-ARM-CLOSURE | Assemble and repository-statically cross-check the durable comparison evidence package. |
| G1-O03-NEXT-DECISION | Gate 1 | PARKED | OWNER_REQUIRED | G1-N03-EVIDENCE-PACKAGE | Decide any broader-study or promotion-like next step from the measured comparison evidence. |
| G2-N01-DEP4-RECON | Gate 2 | PARKED | CHATGPT_NATIVE | PF-O01-GRAPH-APPROVAL | Reconcile the DEP-4 parked state token on the owning Gate-2/state-maintenance surface without changing the substantive dependency. |
| G2-O01-REAL-STUDY-SCOPE | Gate 2 | PARKED | OWNER_REQUIRED | G0-N03-TERMINAL-RECON | Authorize one exact bounded real Gate-2 workload and operation envelope. |
| G2-N02-REAL-PREREG | Gate 2 | PARKED | CHATGPT_NATIVE | G2-O01-REAL-STUDY-SCOPE | Concretize and freeze the Gate-2 real-study preregistration with experiment-local bounds and exact consumed upstream identities. |
| G2-N03-ADMISSION-ASSESS | Gate 2 | PARKED | CHATGPT_NATIVE | G2-N02-REAL-PREREG | Assess the exact future real-admission path against C-N2 and decide whether each needed semantic hardening is a bounded existing-interface fix or requires architecture/interface widening. |
| G2-N03B-ADMISSION-CLOSURE | Gate 2 | BLOCKED | CHATGPT_NATIVE | G2-N03-ADMISSION-ASSESS | Fail-closed real-admission closure over the exact assessed Gate-2 preregistration before any real measurement can become eligible. |
| G2-O02-ARCH-IF-WIDEN | Gate 2 | CANDIDATE_ONLY | OWNER_REQUIRED | G2-N03-ADMISSION-ASSESS | Approve any new architecture/interface required by the real-admission assessment. |
| G2-P01-ADMISSION-FIX | Gate 2 | CANDIDATE_ONLY | CHATGPT_PORTABLE_EXECUTABLE | G2-N03-ADMISSION-ASSESS | Implement any authorized bounded semantic real-admission fixes with TDD before the real study. |
| G2-M01-REAL-MEASUREMENTS | Gate 2 | PARKED | CODEX_MAC_LOCAL_REQUIRED | G2-N02-REAL-PREREG, G2-N03B-ADMISSION-CLOSURE | Execute the authorized real Gate-2 study in the exact frozen runtime/workload/sandbox environment. For the currently intended owner-Mac realization, use CODEX_MAC_LOCAL_REQUIRED only if the frozen executable study actually selects that environment; then verify honest B0 and collect deterministic interruption/restart/recovery and resource distributions. |
| G2-P02-DISPOSITION-REPLAY | Gate 2 | BLOCKED | CHATGPT_PORTABLE_EXECUTABLE | G2-M01-REAL-MEASUREMENTS | Deterministically replay classification/verifier logic over the frozen Mac-measured artifacts and emit the machine disposition. |
| G2-N04-EVIDENCE-PACKAGE | Gate 2 | BLOCKED | CHATGPT_NATIVE | G2-P02-DISPOSITION-REPLAY | Assemble the durable real-study evidence package and repository-static provenance check. |
| G2-O03-MECHANISM-EVAL | Gate 2 | PARKED | OWNER_REQUIRED | G2-N04-EVIDENCE-PACKAGE | Authorize later evaluation of one smallest named mechanism only if valid BR-8 is reached. |
| G2-O04-PROMOTION | Gate 2 | PARKED | OWNER_REQUIRED | G2-N04-EVIDENCE-PACKAGE | Decide any Gate-2 promotion after eligible evidence exists. |
| G3-O01-REOPEN-RESIDUAL | Gate 3 | PARKED | OWNER_REQUIRED | PF-O01-GRAPH-APPROVAL | Decide once whether to reopen a bounded residual-repair epoch for F-1..F-5. |
| G3-P01-REPAIR-F1F2F3F5 | Gate 3 | BLOCKED | CHATGPT_PORTABLE_EXECUTABLE | G3-O01-REOPEN-RESIDUAL | Use TDD to repair F-1, F-3, F-5 and any F-2 solution that stays within existing FR-15 semantics. |
| G3-P02-PORTABLE-CERT | Gate 3 | BLOCKED | CHATGPT_PORTABLE_EXECUTABLE | G3-P01-REPAIR-F1F2F3F5 | Run safe Gate-3/FVS synthetic/parser/refinement/receipt/QC/adversarial suites on the repaired exact candidate. |
| G3-M01-F4-TIMING | Gate 3 | BLOCKED | CODEX_MAC_LOCAL_REQUIRED | G3-P01-REPAIR-F1F2F3F5 | Measure the authoritative Gate-3 workload span on the exact Mac/local runtime to close or preserve F-4. |
| G3-N01-REPAIR-RECON | Gate 3 | BLOCKED | CHATGPT_NATIVE | G3-P02-PORTABLE-CERT, G3-M01-F4-TIMING | Independently reconcile the repaired residual package; preserve the current-main container.py provenance delta. |
| G3-O02-PROMOTION | Gate 3 | PARKED | OWNER_REQUIRED | G3-N01-REPAIR-RECON | Decide formal Gate-3 maturity/Gate promotion from an exact accepted evidence package. |
| G3-O03-REAL-SCOPE | Gate 3 | PARKED | OWNER_REQUIRED | NONE | Authorize any protected/archive real Gate-3 campaign and define exact source, allowed stages, retention, tooling, and non-production/production boundary. |
| G3-M02-REAL-NONPROD | Gate 3 | BLOCKED | CODEX_MAC_LOCAL_REQUIRED | G3-O03-REAL-SCOPE | Execute an authorized protected/archive non-production source-native refine/render/technical-QC chain on the controlled local environment. |
| G3-O04-EDITORIAL-QC | Gate 3 | PARKED | OWNER_REQUIRED | G3-M02-REAL-NONPROD | Define/perform the human editorial-QC decision and any visual/audio observation policy for an authorized real output. |
| G3-N02-REAL-EVIDENCE-PACKAGE | Gate 3 | BLOCKED | CHATGPT_NATIVE | G3-M02-REAL-NONPROD, G3-O04-EDITORIAL-QC | Assemble and statically verify the authorized real Gate-3 evidence package. |
| G3-O05-PRODUCTION | Gate 3 | PARKED | OWNER_REQUIRED | G3-N02-REAL-EVIDENCE-PACKAGE | Authorize production renderer/export only after governing design/plan and prerequisite evidence exist. |
| G3-M03-PRODUCTION | Gate 3 | PARKED | CODEX_MAC_LOCAL_REQUIRED | G3-O05-PRODUCTION | Execute production render/export and final technical validation only if later explicitly authorized and governed. |
| X-N01-WORKSPACE-VERIFIER | Cross-cutting | BLOCKED | CHATGPT_PORTABLE_EXECUTABLE | PF-O01-GRAPH-APPROVAL | Reconcile the stale generic workspace verifier source-boundary guard with current authorized src/gate3 and src/vip_fvs surfaces using RED-GREEN TDD; do not simply delete the guard. |
| X-N02-FFMPEG-TEST-SEAM | Cross-cutting | BLOCKED | CHATGPT_PORTABLE_EXECUTABLE | PF-O01-GRAPH-APPROVAL | Implement the bounded test-only explicit FFmpeg/ffprobe executable-path injection so generated-media tests can run against explicit identified binaries without a production abstraction. |
| X-P01-SAFE-PORTABLE-SUITES | Cross-cutting | BLOCKED | CHATGPT_PORTABLE_EXECUTABLE | PF-O01-GRAPH-APPROVAL | Run high-value pure Python/schema/parser/verifier Gate-0, Gate-3 and VIP-FVS suites at exact target commits when materializable. |
| X-P02-GENERATED-MEDIA-PORTABLE | Cross-cutting | BLOCKED | CHATGPT_PORTABLE_EXECUTABLE | X-N02-FFMPEG-TEST-SEAM | Run generated-media tests with explicit identified Linux FFmpeg/ffprobe binaries after the test-only seam. |
| X-M01-MAC-TOOLCHAIN | Cross-cutting | PARKED | CODEX_MAC_LOCAL_REQUIRED | X-N02-FFMPEG-TEST-SEAM | Collect exact Homebrew/macOS FFmpeg/ffprobe identity and run only load-bearing Mac-sensitive generated-media/workspace checks using the privacy-minimal bundle. |

Machine-readable conditional closure is defined in node-register.json schema v1.1. G1-N02B and G2-N03B may become COMPLETE only under their declared fail-closed closure rules; downstream nodes cannot treat prose-only caveats as satisfied dependencies.

The machine-readable source of these fields is node-register.json.

