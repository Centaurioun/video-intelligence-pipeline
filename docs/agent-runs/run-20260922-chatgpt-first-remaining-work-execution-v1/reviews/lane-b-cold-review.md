# Lane B Cold Review — Gate-1 Preparation

## Verdict

**NEEDS_WORK**

The lane is substantively careful and preserves the Gate-1 hard dependency, but one durable evidence template violates the canonical evidence taxonomy. That defect is small to repair but load-bearing enough that B should not enter portfolio synthesis as an accepted lane until corrected.

## Authority and frozen identity

Verified directly:

- planning ref: `c79452810718f114e3b21beed01756c602e41f27`;
- frozen B head: `c3224e0c900ffba91a16cc3a59353b25a47c1ec1`;
- current main: `12e3b199591511f46c9e885008ad69237f462fb7`;
- current Gate-1 controller: `fdb39ea358cbf8690321df2790696669818d91d6`;
- certified synthetic candidate: `2db80cdc666ef28e00e078db53d107b00a2bd41c`;
- maturity: `M3_SYNTHETIC_READY`;
- real benchmark/model/provider/winner: `NOT_OBSERVED`.

Execution-time controller identity equals current controller identity.

## B1 — Current Gate-1 authority

**VERIFIED.**

The controller's `docs/gates/gate1/COORDINATOR_STATE.md` and `docs/gates/gate1/synthetic-readiness-receipt.md` support B's state reconstruction. The synthetic candidate is a certified protocol/harness candidate only. The receipt explicitly excludes real benchmark/model/provider/winner evidence and Gate promotion.

The synthetic fixture's `Hit@1` values are expressly fixture evidence, not a real outcome or future default.

## B2 — Exact Gate-0 prerequisite and FVS classification

**VERIFIED.**

The governing Gate-1 design requires a future accepted terminal validity-bearing Gate-0 result/receipt SHA for real Gate-1 execution. The continuation base `865c55c30147eb5320a80b70344f6201f98332f8` is explicitly ineligible.

B's `PARTIALLY_INFORMS` classification for mainline FVS is defensible because it is strictly bounded.

It informs:

- bounded local-real source identity/immutability plumbing;
- source-native measured PTS/timebase refinement;
- digest-bound evidence/receipt mechanics;
- feasibility context for one local semantic path.

It does **not** inform strongly enough to satisfy:

- Gate-0's diagnostic validity question;
- semantic retrieval versus the transparent metadata baseline;
- an accepted terminal Gate-0 result/receipt;
- any Gate-1 scored comparison;
- any representation/model/provider winner;
- Gate promotion or production readiness.

Therefore `PARTIALLY_INFORMS` is not a weakened form of `SATISFIES`; the hard prerequisite remains unsatisfied.

## B3 — Metric contract neutrality

**PASS.**

Reviewed `benchmark-readiness-audit.md` and `metric-contract.md`.

No material neutrality defect found:

- metric follows the preregistered research question/estimand, not the candidate;
- concrete real primary metric/threshold/uncertainty method remains `NOT_OBSERVED`;
- synthetic `Hit@K`/`Hit@1` is explicitly non-inheritable;
- there is no universal capability score or hidden quality+latency+cost composite;
- primary/secondary gating is explicit;
- provider-only/local-only attributes are not asymmetrically rewarded;
- arm fallback/substitution is prohibited;
- failed/omitted units remain in preregistered accounting;
- full denominators and minimum coverage rules are required;
- retry rules cannot mutate arms/thresholds/queries/sampling/metrics/budgets;
- dependence/grouping must be respected by the future uncertainty method;
- resource/operability criteria remain separate unless explicitly part of the estimand.

The contract remains falsifiable and comparison-specific.

## B4 — Evidence templates

### R2-B-01 — BLOCKING

Affected file:

`docs/agent-runs/run-20260922-chatgpt-b-gate1-v1/evidence-templates.md`

Two unexecuted templates serialize `evidence_class: NOT_OBSERVED`:

1. negative/failure record;
2. assertion-level evidence record.

The same document correctly states that `NOT_OBSERVED` is an availability/state marker, not an evidence class. The serialized field therefore contradicts the canonical taxonomy even though the prose is correct.

Minimal correction requested:

- use `state: NOT_OBSERVED` or equivalent state field;
- set `evidence_class` to null/omit it until observed;
- when populated, permit only `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, or `EDITORIAL_INFERENCE`.

No other future-result field was found to imply that a real run happened, a candidate won, a provider/model was selected, or Gate 1 promoted.

## B5 — Capability partition and owner burden

### R2-B-02 — NON-BLOCKING

Affected files:

- `node-register.md`;
- `codex-residual.md`.

The owner-required nodes are generally genuine authority/judgment nodes: first research question, corpus authority/access, human reviewers, exact real preregistration/execution scope, model/provider changes, and post-result broader-study/promotion-like decisions.

The Codex residual taxonomy is too coarse:

- **B-C01:** accepted Gate-0 receipt provenance can be verified repository-statically as `CHATGPT_NATIVE`; only binding that identity to an owner-local execution packet is local-runtime verification.
- **B-C06:** deterministic evaluation/report/verifier logic is `CHATGPT_PORTABLE_EXECUTABLE` when exact artifacts/snapshot are available; only dependencies on local-only artifacts/environment remain local.
- **B-C07:** evidence-package construction and static verification are principally `CHATGPT_NATIVE`/`CHATGPT_PORTABLE_EXECUTABLE`, with local facts consumed as inputs rather than making the whole node Mac-only.
- **B-C05:** provider execution still requires explicit owner authorization, credentials/policy and an executor able to access the provider; it is not intrinsically a macOS semantic fact.

Minimal correction: split these mixed nodes so F does not spend Codex allowance on repository-native/portable work.

## B6 — Controller/main divergence

**VERIFIED.**

Direct current comparison shows the Gate-1 controller branch is divergent relative to current main: 20 commits ahead and 75 behind. The certified Gate-1 synthetic implementation is not current-main authority.

B handles this correctly:

- it uses the frozen candidate/controller only as Gate-local evidence;
- it does not silently integrate it;
- it does not recommend bypassing controlled review/integration;
- its portable verification remains `NOT_OBSERVED`.

## Blockers

- `R2-B-01`.

## Non-blocking findings

- `R2-B-02`.

## Confirmed strengths

- exact current authority reconstruction;
- no winner/model/provider inference;
- hard Gate-0 prerequisite preserved;
- bounded and honest FVS interpretation;
- neutral/falsifiable metric contract;
- negative/failure preservation;
- no implicit integration recommendation;
- no Gate-promotion leakage.

## Evidence limitations

R2 did not execute a real Gate-1 benchmark or a fresh portable Gate-1 suite. Such evidence remains outside scope and `NOT_OBSERVED`. Historical Gate-local certification remains historical evidence only.

## Exact supporting refs/files

- `c79452810718f114e3b21beed01756c602e41f27:docs/superpowers/plans/2026-09-22-chatgpt-b-gate1-preparation-plan.md`
- `fdb39ea358cbf8690321df2790696669818d91d6:docs/gates/gate1/COORDINATOR_STATE.md`
- `fdb39ea358cbf8690321df2790696669818d91d6:docs/gates/gate1/synthetic-readiness-receipt.md`
- `fdb39ea358cbf8690321df2790696669818d91d6:docs/superpowers/specs/2026-09-13-gate1-representation-capability-benchmark-design.md`
- `c3224e0c900ffba91a16cc3a59353b25a47c1ec1:docs/agent-runs/run-20260922-chatgpt-b-gate1-v1/*`
- `12e3b199591511f46c9e885008ad69237f462fb7:docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md`
