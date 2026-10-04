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

The source checkout contains no `src/gate2/`, `schemas/gate2/`, or `tests/gate2/` tree and no H3-F02 run receipt. Therefore this audit gives exact decision semantics and verifier acceptance/rejection oracles, but does not certify compatibility with an unavailable F02 implementation surface. Before any F03 implementation dispatch, reconcile the exact F02 `BUILD_GREEN` head, receipt, consumed interface, and candidate generation; mismatch against the frozen F03 core is `DIRTY_BY_CONTRACT_DELTA`.

## F02 future requirements

F02 must provide, or F03 must consume by immutable reference, deterministic typed representations for: workload identity and generated/synthetic scope; configuration identity; metric name and unit; bound and direction; repetition plan and completed-repetition identity; fault schedule; measurement carrier availability/coverage; evidence class; and immutable run/decision provenance. F03 must bind these to a freeze digest and exact F02 dependency candidate head. F02 `NOT_OBSERVED` values must remain statuses and must not be serialized as an evidence class or coerced to numeric zero.

The decision input must express validity separately from outcome. It must distinguish: protocol validity; policy/identity validity; carrier availability; observation coverage; per-repetition measured values; bound-crossing state; reproducibility; mechanism-class attribution and mapping; and later-evaluation preconditions. No single boolean such as `deficit=true` can replace these dimensions.

## Deterministic disposition procedure

The verifier first validates the frozen envelope and exact identities, then protocol, then carrier/coverage, and only then evaluates measured outcomes. It classifies a crossing only from current `MEASURED` observations in the registered unit, direction, repetition set, and fault schedule. A crossing is reproduced only when the preregistered reproduction rule is satisfied by the required independent repetitions. A mechanism may be named as eligible for a separately authorized later comparison only after a valid reproduced crossing, unambiguous mechanism class, and explicit current mapping. Eligibility never adopts, instantiates, selects, schedules, or activates that mechanism.

If multiple defects coexist, return the first branch in this precedence order: invalid policy/identity; invalid protocol; missing carrier; insufficient observability; unreproduced crossing; ambiguous class; no mapped mechanism; unmet later-evaluation precondition; mechanism-eligible-later; clean BR-1. Emit secondary diagnostics as non-decision metadata without changing the primary disposition. This ordering prevents invalid provenance or absent measurements from being masked by a favorable or adverse numeric result.

## Mechanism firewall

Every mechanism record has `adoption: false` (and the verifier requires exact boolean false). No CLI argument, request field, environment variable, preset, or serialized observation may choose or activate ANN/vector DB, cache, queue, scheduler, daemon, distributed writer, proxy service, or other reliability infrastructure. Opaque mechanism-class and mapping identifiers can only come from the frozen, reviewed candidate mapping set. Unknown or caller-supplied mechanism identifiers fail closed as `NO_MAPPED_MECHANISM` or invalid protocol, according to whether the envelope is valid.

`MECHANISM_ELIGIBLE_LATER` means only that an identified mechanism class is eligible to be considered in a separately authorized comparison. It does not imply a selected candidate, benchmark execution, adoption, production eligibility, or gate promotion. The unmet-precondition leaf preserves the candidate class reference but withholds eligibility until its stated condition is met under new authority.

## Historical Attempt-4 firewall

Attempt-4's reported synthetic 320k-row measurements and before/after figures are historical context and oracle constraints only. They may motivate a candidate metric definition or falsification case, but cannot populate a current F03 observation, repetition, carrier, bound result, or decision. An accepted current observation must reference the current frozen workload/run identity, current configuration identity, current carrier artifact, current repetition, and current dependency head. A historical record submitted as any of those fields is rejected for identity/provenance mismatch. A historical zero/non-crossing cannot establish BR-1.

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
