# Codex Residual Goal Queue

This queue contains only evidence whose truth still depends on the owner's exact Mac/local runtime after the ChatGPT-first challenge. It is architecture/order, not executable prompts.

All Goals use the autonomous bounded remediation pattern:
preserve evidence → systematic-debugging → falsifiable root cause → RED coverage for behavior changes → smallest fix → review → verification → retry.
Three root-cause-confirmed failed remediation generations in one load-bearing area trigger architecture reconsideration rather than a fourth guess.

## CX-G0-MAC-PREFLIGHT

Prerequisites:
- reviewed/owner-approved corrected portfolio graph;
- NW-G0-PLAN complete;
- G0-O01 exact plan approval;
- G0-O01B explicit bounded implementation authorization;
- G0-P01 portable/static implementation verified.

Exact Mac reason:
- actual signed output and codesign-derived CodeDirectory/CDHash/entitlement identity where the authorized implementation/build-sign envelope requires them;
- exact owner-local runtime/tool/filesystem/read-scope prerequisites.

Explicit exclusion:
- no governed Stage-B/App-Sandbox filesystem/socket/network denial attempt belongs in this pre-runtime Goal.

Expected evidence:
- privacy-reduced, digest-bound Mac preflight package for safe local prerequisites and authorized signed-build identity;
- exact failures retained;
- Stage-B/App-Sandbox denial behavior remains NOT_OBSERVED here.

Stop:
- pre-runtime prerequisites are established or one exact technical/authority boundary is reached without crossing into governed Stage-B execution.

Owner boundaries:
- no model download/change, dependency install, entitlement/signing widening, provider/API call, runtime Stage-B attempt, or live probe without the corresponding explicit owner node.

## CX-G0-LIVE-STAGEB

Prerequisites:
- CX-G0-MAC-PREFLIGHT valid;
- G0-O02 effective runtime policy;
- G0-O03 explicit live-probe authorization;
- exact approved/authorized implementation candidate unchanged.

Exact Mac reason:
- actual signed App-Sandbox execution, attributable governed filesystem/socket/network denial observations, and live Stage-B attempt evidence are properties of the target Mac process/runtime.

Expected evidence:
- governed App-Sandbox denial observations;
- validity-bearing signed Stage-B attempt/result/receipt candidate;
- verifier and failure evidence;
- no automatic promotion.

Stop:
- valid terminal evidence package or bounded remediation/architecture stop.

## CX-X-MAC-TOOLCHAIN

Prerequisites:
- reviewed-graph approval;
- X-N02 test-only executable-path seam reviewed;
- exact Homebrew/macOS behavior is still load-bearing.

Exact Mac reason:
- exact Homebrew FFmpeg/ffprobe binary/build/link behavior and macOS local-preview/filesystem facts cannot be inferred from Linux.

Expected evidence:
- exact tool versions/hashes/build config;
- selected generated-media test results;
- minimal sanitized workspace/filesystem facts under Lane-E Mac bundle.

Stop:
- only the named Mac-specific claims are collected. Do not repeat portable suites that ChatGPT has already closed at the same SHA.

## CX-G1-LOCAL-BENCH

Prerequisites:
- accepted terminal Gate-0 receipt and G1-N01 provenance;
- G1-O01 scope;
- G1-N02 frozen preregistration;
- G1-O02 execution authorization.

Exact Mac/local reason:
- exact owner-local runtime/model identity, local source materialization, local arm inference and resource facts.

Expected evidence:
- local-arm measured outputs, digests, failures, coverage, timing/resources.

Stop:
- preregistered local arms complete/fail.

Provider rule:
- provider execution is not part of this Codex Goal by default;
- G1-N02A performs no-call capability/routing after authorization;
- only if that future routing factually selects an existing authorized executor class may a separate provider-execution Goal be instantiated;
- lack of ChatGPT provider capability never defaults the provider arm to Codex.

Post-local:
- G1-N02B must close every preregistered arm, including any required provider arm, before ChatGPT portable G1-P02 can run;
- evidence packaging returns to ChatGPT native G1-N03 and consumes the same closure.

## CX-G2-REAL-RELIABILITY

Prerequisites:
- accepted Gate-0 honest executable baseline;
- G2-O01 exact real workload;
- G2-N02 frozen preregistration;
- G2-N03B admission closure COMPLETE in a measurement-eligible mode;
- accepted exact runtime/workload/sandbox identity;
- effective dispatch-time ALLOW.

Executor qualification:
- this Codex/Mac Goal is valid only if the frozen executable study actually selects the owner's Mac/local environment;
- if another exact accepted environment is selected, do not dispatch this Goal; reconsider routing using only the existing executor classes while preserving exact identity, workload binding, units, sandbox identity, and provenance.

Exact local reason when Mac-selected:
- real wall time/RSS/CPU/filesystem behavior, honest B0 executability, deterministic interruption/restart/recovery observations, and load-bearing reruns are environment/workload bound.

Expected evidence:
- repeated distributions, fault/recovery evidence, exact identities, and raw measurement artifacts.

Stop:
- frozen study reaches a valid stop branch. No queue/cache/persistence/scheduler/etc adoption action is included.

Post-execution:
- deterministic disposition replay returns to ChatGPT portable G2-P02;
- package/provenance returns to ChatGPT native G2-N04.

## CX-G3-RESIDUAL-MEASURE

Prerequisites:
- G3-O01 residual reopening;
- G3-P01 ChatGPT TDD fixes for F-1/F-2/F-3/F-5 at one exact candidate.

Exact Mac reason:
- F-4 is a credible authoritative wall-clock/lease/resource measurement question; target-Mac certification can be included only where load-bearing.

Expected evidence:
- measured F-4 closure/non-closure and target-specific runtime facts.

Stop:
- F-4 is measured honestly; no promotion or protected-media campaign is implied.

## CX-G3-REAL-NONPROD

Prerequisites:
- G3-O03 exact protected/archive real-source envelope;
- governing design/plan/candidate required by that envelope.

Exact Mac/local reason:
- source-native local refine/render/output/QC against the exact authorized source/runtime is local evidence.

Expected evidence:
- immutable source identity, measured PTS/timebase, real local non-production output and technical-QC records.

Stop:
- authorized non-production real chain completes/fails.

Excluded:
- production/export;
- human editorial QC (owner node G3-O04);
- promotion.

## Not yet a Codex Goal

Production/export is not queued yet because no approved production design/plan or authorization exists. Provider execution is not assigned to Codex merely because it is external. Pure/static/portable tests, deterministic evaluation, evidence packaging, and repository provenance are explicitly excluded from Codex allowance.
