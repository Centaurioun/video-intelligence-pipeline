# H3-F03 Evidence-to-Mechanism Prebuild Audit

**Task:** `H3-F03-EVIDENCE-TO-MECHANISM-PREBUILD-AUDIT`  
**Disposition:** `F03_PREBUILD_ORACLES_READY`  
**Scope:** read-only contract audit and deterministic verifier-oracle design; no Gate-2 workload was run.  
**Core:** `h3-f03-core-v1.0.0`, SHA-256 `426dffec0606b65f50dd73e1d90aa9c98cb90e68233db05ee45d6d7e2166e037` (matches `.orchestration/remaining-work/prompts/H3-F03/core.md`).  
**Canonical anchor observed:** `0f5b2c22965870578a4f57bd5fdcf84569c07a89` (`main == origin/main` at start).  
**HARD_BUILD dependency:** H3-F02. Its accepted `BUILD_GREEN` candidate head and receipt were not present in this checkout at audit time. This packet prepares future oracles; it does not satisfy or waive that dependency.

## Findings and authority boundary

The frozen F03 core requires bounded generated/synthetic evidence, exact preregistration and dependency binding, fail-closed BR-1..BR-9 decision logic, no infrastructure preselection, and explicit non-production output flags. The current project handoff records Gate 2 at `M3_SYNTHETIC_READY`, reliability/scale deficit `NOT_OBSERVED`, mechanism justified `NONE`, and M4 not authorized/ready. Historical Gate-2 synthetic readiness is not a current F03 workload outcome.

The canonical evidence envelope recognizes only `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is an availability/status marker and never an evidence class. F03 metric observations may be `MEASURED` only when produced by the current run against its bound workload/configuration and carrier. Historical values, preregistration metadata, and decision labels cannot be promoted to observations.

The source checkout contains no `src/gate2/`, `schemas/gate2/`, or `tests/gate2/` tree and no H3-F02 run receipt. A remote H3-F02 *prebuild audit* exists at `codex/h3-f02-workload-recovery-prebuild-audit-20261004@58f78abd1a34cef32d22518d639f37dffe60d002`; it is `F02_PREBUILD_ORACLES_READY`, has read-only audit artifacts, and does not contain F02 product/tests or an H3-F02 `BUILD_GREEN` receipt. That audit binds F01 candidate `cf8567cbbba321e79059b5e029e58c326dee9d01` while C04 and E05 remain `PLANNED`, so the F02 HARD_BUILD dependency remains unsatisfied. The historical Gate-2 controller contract was read from `origin/controller/gate2/portfolio-v1@2ff37268d032af7287fc1f685e0e76f5b7654d2d`, specifically its 2026-09-13 reliability measurement/fault-injection/recovery design §9.5/§9.7 and `src/gate2/decision.py`. It defines BR-1 no deficit, BR-2 invalid policy/identity, BR-3 invalid protocol, BR-4 unreproduced deficit, BR-5 ambiguous classification, BR-6 no mechanism mapped, BR-7 insufficient observability, BR-8 eligible for later evaluation, and BR-9 unmet precondition. Its C1-C7 causal classes are preserved below as historical oracle constraints; they are not assumed to be the current F02 API or a current runtime. Before implementation, reconcile the exact F02 `BUILD_GREEN` head, receipt, consumed interface, and candidate generation; mismatch against the frozen F03 core is `DIRTY_BY_CONTRACT_DELTA`.

## F02 future requirements

F02 must provide, or F03 must consume by immutable reference, deterministic typed representations for: workload identity and generated/synthetic scope; configuration identity; metric name and unit; bound and direction; repetition plan and completed-repetition identity; fault schedule; measurement carrier availability/coverage; evidence class; and immutable run/decision provenance. Bind the seed, exact dependency heads, manifest/generation/space identities, config, and ordered fault schedule into canonical digest bytes; derive an attempt identity from workload identity plus explicit positive attempt ordinal. Keep generated workload dimensions bounded by frozen integer limits. F03 must bind these to a freeze digest and exact F02 dependency candidate head. F02 must first reconcile its own exact F01, C04, and E05 consumed candidates; the prebuild audit reports C04/E05 as not yet bindable, so F03 must not treat their future interfaces as implemented. F02 `NOT_OBSERVED` values must remain statuses and must not be serialized as an evidence class or coerced to numeric zero.

The decision input must express validity separately from outcome. It must distinguish: pre-run preconditions and freeze verification; policy/identity validity; protocol validity; carrier availability; observation coverage; per-repetition measured values; bound-crossing state; reproducibility; mechanism-class attribution and mapping; and later-evaluation preconditions. No single boolean such as `deficit=true` can replace these dimensions.

## Deterministic disposition procedure

The verifier first validates the frozen envelope and exact identities, then protocol, then carrier/coverage, and only then evaluates measured outcomes. It classifies a crossing only from current `MEASURED` observations in the registered unit, direction, repetition set, and fault schedule. A crossing is reproduced only when the preregistered reproduction rule is satisfied by the required independent repetitions. A mechanism may be named as eligible for a separately authorized later comparison only after a valid reproduced crossing, unambiguous mechanism class, and explicit current mapping. Eligibility never adopts, instantiates, selects, schedules, or activates that mechanism.

The branch numbering follows the historical Gate-2 contract: BR-1 `NO_DEFICIT_OBSERVED`; BR-2 `RUN_INVALID_POLICY_OR_IDENTITY`; BR-3 `PROTOCOL_INVALID`; BR-4 `DEFICIT_NOT_REPRODUCED`; BR-5 `CLASSIFICATION_AMBIGUOUS`; BR-6 `NO_MECHANISM_MAPPED`; BR-7 `INSUFFICIENT_OBSERVABILITY`; BR-8 `MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION`; BR-9 `PRECONDITION_UNMET`. Evaluate BR-9 first at S0 (preconditions, authority, frozen digest), then policy/identity, protocol, observability, outcome/reproduction, classification, mapping, and BR-1. Within BR-7, distinguish a missing carrier from a coverage gap and from C7's contract-level inability to carry a fact known to be available. Emit secondary diagnostics without changing the primary disposition. The matrix defines I1-I10 and P1-P8 individually with predicates and required evidence, so BR-9 is implementable as a deterministic pre-run check rather than an undefined label.

Measurement execution must bind every value to its metric unit, direction/bound, workload/configuration identity, fault schedule, and repetition. Missing a required carrier or coverage does not produce a zero or a clean negative. Resource execution follows `resource-policy-v5`: HEAVY_CPU begins at lease 2, may calibrate to 3 when stable, and falls back to 1 for that resource class on failure; this is a resource constraint, not evidence for infrastructure choice. Current F03 dependencies must be exact and frozen before measurements.

The F03 core names the required cases but does not assign new BR numbers. This matrix preserves the historical BR numbering from the frozen Gate-2 design and maps each F03 case to those stable meanings. In particular, BR-9 is only the S0 pre-run stop; BR-8 is later-evaluation eligibility without execution authority. A future request to execute that comparison without separate authority and a fresh freeze returns BR-9 before measurement. This keeps the core's eligibility/adoption firewall intact while carrying forward the exact disposition contract.

## Causal deficit classes C1-C7

Carry the historical class definitions as explicit preregistered discrimination targets: C1 capacity (named resource crosses a bound); C2 latency (defined time unit crosses a deadline across repetitions, with resource bounds respected); C3 durability/data loss (a successful output is absent or unrebuildable after a preregistered interruption); C4 concurrency/consistency (executors interleave on one logical unit and diverge); C5 recovery time (counted work/time/attempts exceed a bound to reach a declared state); C6 failure amplification (one non-invalidating fault causes superlinear failure growth with an identical denominator); C7 observability (a fact is available but the artifact contract cannot carry it). Each class needs a positive synthetic case and a false-suggestion discriminator. Multiple classes surviving falsification resolve to BR-5; C7 terminates at BR-7 and never justifies a mechanism. C1-C7 names do not preselect any mechanism mapping. The exact historical class definitions, false-suggestion patterns, and errno=8/C1-vs-C7 discriminator are transcribed in `decision-matrix.json`.

## Mechanism firewall

Every mechanism record has `adoption: false` (and the verifier requires exact boolean false). No CLI argument, request field, environment variable, preset, or serialized observation may choose or activate ANN/vector DB, cache, queue, scheduler, daemon, distributed writer, proxy service, or other reliability infrastructure. Opaque mechanism-class and mapping identifiers can only come from the frozen, reviewed candidate mapping set. Unknown or caller-supplied mechanism identifiers fail closed as `NO_MAPPED_MECHANISM` or invalid protocol, according to whether the envelope is valid.

BR-8 `MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION` means only that one mapped mechanism may be evaluated later after explicit separate authority and a second preregistered simple-versus-candidate comparison. It does not imply selection, benchmark execution, adoption, production eligibility, or gate promotion. BR-9 `PRECONDITION_UNMET` is a distinct terminal disposition: no measurement or conclusion follows, eligibility is false, and repair plus a new freeze is required. Separate authority is not itself assumed or granted by BR-8.

## Historical Attempt-4 firewall

Attempt-4 reported historical synthetic 320k-row exact-search metadata+search medians of about 3,043.62 ms before and 47.69 ms after its behavior-preserving optimization; its reported fresh-process one-text times were 6.967 s and 3.126 s. These numbers are context/oracle constraints only. They may motivate a candidate metric definition or falsification case, but cannot populate a current F03 observation, repetition, carrier, bound result, or decision. The source reconciliation says no real user media, network, provider, or Gate promotion was involved. An accepted current observation must reference the current frozen workload/run identity, current configuration identity, current carrier artifact, current repetition, and current dependency head. A historical record submitted as any of those fields is rejected for identity/provenance mismatch. A historical zero/non-crossing cannot establish BR-1.

## Output safety

Every generated result and decision record must state:

- `scope: "generated_synthetic"`
- `production_eligible: false`
- `gate_promotion: false`
- `mechanism_adopted: false`

These constants are verifier-owned and are rejected if absent, changed, or overridden by input. This audit itself makes no current reliability/scale outcome, M4, production, or promotion claim.

## Verification status and next action

The matrix in `decision-matrix.json` is the normative prebuild oracle set for this audit. Independent review is recorded in `independent-review.md`. No product code, schema, configuration, test, workload, provider, or protected/archive media was accessed or changed. Tests were not run because the task is read-only contract preparation, not implementation.

**Next action:** after an exact H3-F02 `BUILD_GREEN` head and receipt are available, reconcile their consumed contract against this matrix and the frozen F03 core. If consistent, implementation may proceed only under the authorized F03 build contract and on newly frozen exact identities.
