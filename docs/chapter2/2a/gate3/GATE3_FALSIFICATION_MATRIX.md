# Gate 3 Falsification Matrix — Stage 06 Terminal Reconciliation

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** `root-s`  
**Stage:** `06-final-reconciliation-handoff`  
**Role:** interface-independent adversarial falsification of Gate-3 editorial/QC evidence paths  
**Chapter-1 interface dependency:** `NONE_FOR_FROZEN_CORE`

## Use rule

A row succeeds as a falsification control only when its false-pass path is impossible under the frozen protocol. A hit blocks the affected claim or requires a new attributable revision. A receipt, status flag, producer assertion, or machine-readable record may summarize evidence but never upgrades or replaces the primitive evidence required by the claim.

| ID | Attack surface | False-pass route | Adversarial probe | Evidence needed to survive | If falsified | Decision state |
| --- | --- | --- | --- | --- | --- | --- |
| G3-F01 | Semantic timestamp substitution | Candidate/model/provider seconds become an exact cut by relabeling, rounding, or nominal-rate arithmetic | Remove source-native PTS/timebase and ask whether exact boundary still passes | Exact source identity/revision/stream, presentation PTS, rational timebase, endpoint semantics, deterministic mapping | Exact claim `BLOCKED`; never infer frame identity from seconds × nominal FPS | `FROZEN_SCIENTIFIC_CORE` |
| G3-F02 | Self-certified technical QC / forged receipt | Producer/verifier writes PASS or internally consistent receipt without primitive evidence | Supply well-formed receipt whose cited measurement is missing, stale, mismatched, or incapable | Exact artifact/revision/stream, measurement identity, observed values/failure facts, required mapping | Technical claim blocked; receipt remains summary only | `FROZEN_SCIENTIFIC_CORE` |
| G3-F03 | Source/render aliasing | Same filename/path/label or apparent byte identity is treated as source/render role proof | Swap/alias source and render references while preserving friendly names | Immutable role-specific identities, revisions, lineage, plan/render relation, mapping where relevant | Positive disposition blocked until lineage is attributable | `FROZEN_SCIENTIFIC_CORE` |
| G3-F04 | Wrong stream identity | Valid timing/provenance from one stream validates another | Substitute another stream while retaining container/source identity | Exact relevant source/render stream plus stream-specific timing/mapping | Affected claim blocked | `FROZEN_SCIENTIFIC_CORE` |
| G3-F05 | Stale decision / revision | Earlier decision/plan/render/package review is reused after revision | Advance one lineage element without advancing review target and keep prior PASS | Immutable versions and explicit supersession/derivation lineage | New revision requires new validation; old evidence remains historical | `FROZEN_SCIENTIFIC_CORE` |
| G3-F06 | Reviewer identity leakage | Bias-relevant identity/prior score is exposed pre-rating while review remains labeled blinded | Reveal hidden provider/model/system/producer field before lock | Assignment identity, blinding state, exposure reason/timing | Cannot be represented as blinded; analysis eligibility follows frozen rule | `FROZEN_SCIENTIFIC_CORE` |
| G3-F07 | Forced judgment | Form forces substantive response despite uncertainty/abstention/not-applicable/not-observed/invalid package | Remove non-substantive states and require completion | Explicit non-substantive states and applicable reasons | Form/protocol invalid for positive use until repaired/versioned | `FROZEN_SCIENTIFIC_CORE` |
| G3-F08 | Evidence-class upgrade | Inference, machine measurement, missing field, or agreement statistic becomes a stronger/different class | Attempt conversion without a new qualifying evidence event | Original evidence plus genuinely new primitive evidence required by target class | Conversion refused; original class preserved | `FROZEN_SCIENTIFIC_CORE` |
| G3-F09 | Generated-media overclaim | Synthetic/generated rehearsal becomes real-population validation or readiness evidence | Replace real-population target with generated media while retaining favorable review | Authorized real validation evidence for any real-population claim | Real-population claim remains `NOT_OBSERVED` | `FROZEN_SCIENTIFIC_CORE` |
| G3-F10 | Outcome-selected review criteria | Criteria/definitions/exclusions/interpretation change after outcomes are visible but are reported as preregistered | Mutate criterion after outcome visibility and reuse same result | Rubric/protocol version frozen before outcomes; explicit new version for changes | Original-run claim invalid under mutated rule; analysis post-hoc or new run | `FROZEN_SCIENTIFIC_CORE` |
| G3-F11 | Human observation without human provenance | Machine/producer assertion is labeled visual/audio observation | Delete reviewer event/identity/modality/coverage while keeping observation label | Actual eligible human event bound to target revision, modality, construct, coverage | Modality becomes `NOT_OBSERVED`/not assessed | `FROZEN_SCIENTIFIC_CORE` |
| G3-F12 | Exact timing without presentation evidence | DTS/decode/packet/UI/matched/unmapped derivative coordinate passes as exact source authority | Remove source-native presentation evidence but retain alternative coordinates | Source-native presentation PTS/timebase for exact stream plus endpoints and deterministic mapping | Exact claim `BLOCKED` | `FROZEN_SCIENTIFIC_CORE` |

## Primitive-evidence non-substitution rules

Prohibited substitutions include: receipt/verifier/QC status → primitive `MEASURED`; machine/producer assertion → `VISUALLY_OBSERVED`/`AUDIO_OBSERVED`; editorial acceptance → sensory observation; human sensory observation → `MEASURED`; high agreement → stronger evidence class; generated/synthetic review → real-population validation; semantic/provider/display seconds → exact source-native boundary; later favorable revision → erasure of earlier evidence; and post-outcome criterion mutation → original preregistered criterion.

## Criteria/version falsification

Every future scored review event retains the exact rubric/protocol version governing it. Criteria changes after outcome visibility require a new immutable version and effective boundary. Old criteria and results remain auditable; new criteria cannot be retroactively described as the original preregistration.

## Interface-independence audit

The Stage-05 scan of Stage-04 Root-S protocol/rubric observed no frozen-core dependency on `src/**` paths, FFmpeg or ffprobe command lines, Python imports/commands, or concrete current API/class/function invocations. Exact executable bindings remain `DEFERRED_INTERFACE_BINDING` for Chapter 2B.

## Convergence finding

`S-T-IRR-01` remains open for 2A convergence: exact named inter-rater coefficient, ordinal weighting rule, uncertainty/interval procedure, small-sample behavior, and multiplicity treatment must be selected consistently with Root T before scored execution. Root S does not mutate sibling/common artifacts.

## Stage-05 adversarial answers

1. A forged or internally consistent receipt cannot replace the primitive evidence required by the claim.
2. An exact timing claim cannot survive without source-native presentation evidence for the exact stream/revision plus required mapping.
3. A reviewer criterion cannot change after seeing candidate quality and still be represented as the original preregistered criterion without a new version.

No protected/archive media, provider/model activity, model download, scored execution, production render/export, or Gate promotion occurred in producing this matrix.

## Stage-06 terminal reconciliation

The twelve Stage-05 attack controls remain unchanged and load-bearing. Final reconciliation found no Markdown/JSON disagreement requiring a scientific-core change and no new false-pass route that warrants weakening or replacing those controls.

Root-T terminal common-method references are handoff blob `cd2e480612b736ceaa02491b29d41d4d4807ca9e`, statistical-conventions blob `bd5752f48327dccbac30a582eda04f7fa19b455d`, and cross-gate preregistration/evidence-contract blob `08a092ea41767c68d5bf8f59978e6632c186c0e7`. They are read-only inputs here.

`S-T-IRR-01` remains `OPEN_FOR_2A_CONVERGENCE`. Root T leaves agreement measures Gate-specific when scientifically justified, while supplying a two-sided 95% interval default, dependence-aware inference, and strong familywise control with Holm as the fallback adjusted-p procedure when applicable. Root S still does **not** select the exact agreement coefficient, ordinal weighting, interval algorithm/small-sample behavior, or confirmatory multiplicity family in this stage. Those choices must be prospectively reconciled/versioned before scored execution; any scientifically necessary departure from a Root-T common default requires the common override/conflict record.

Terminal nonclaims remain explicit: real Gate-3 editorial validation, real protected/archive-media visual/audio observation, real technical/render QC execution, real-media inter-rater results, and production-readiness evidence are `NOT_OBSERVED`. Provider/model activity, model download, protected-media activity, scored execution, production render/export, Gate promotion, and canonical-main mutation are none.

Stage 06 is terminal Root-S work only. It does not execute 2A convergence or any later stage.
