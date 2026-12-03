# VIP-07 R3 EG2 Fine-Tuning Research Preparation Plan

> Protocol preparation only. No model/data acquisition, media processing, training, provider/cloud activity, checkpoint creation or adoption is authorized.

**Goal:** Prepare a leakage-controlled, rights-bounded fine-tuning experiment design that tests whether EG2 adaptation adds value over strong non-training controls.

**Architecture:** Define schema, concept/rating rubric, independent source/event/performer groups, rights gates, trainer/model compatibility and checkpoint provenance before acquisition. Specify bounded local experiment and held-out evaluation with a meaningful negative result path. Keep product baseline and any adapted generation separate.

**Tech Stack:** Existing EG2 cookbook/research pack, spike contracts and existing local tooling only if later approved and compatible. This plan does not select a new training framework.

**Spec:** Approved VIP-07 design §§9 and §11.

## Global Constraints

- Preparation only: no dataset/model acquisition, media processing, training, cloud or checkpoint adoption.
- Cookbook recipes are evidence to inspect, not proof of VIP trainer compatibility or reuse permission.
- R3 preparation is independent of P0/P3/R1 and product outcomes.
- Product adoption requires held-out comparison and representation compatibility.
- Never overwrite frozen EG2 baseline vectors/generation; preserve provenance.

## Review Focus

- Related source/event/performer crops across splits invalidate the experiment; freeze connected grouping before collection.
- Unknown rights/consent excludes data from future execution.
- Trainer objective/model family must support EG2 modality and processor; recipe text is not qualification.
- Checkpoint provenance binds source revision, code/config, seed, manifest, runtime and model identity.
- Small pilot may show feasibility only, not retrieval efficacy.

## Preparation Tasks

### Task 1: Define data and event schema

Specify stable source/revision, event/moment, performer/group, query/alias, modality, evidence class, human label/rater, rights/consent, split group, provenance and exclusion reason. Temporal fields use typed source-native PTS/timebase when exactness is claimed.

### Task 2: Define concept and human label rubric

Name concepts and permitted label values; separate visual observation from inference; require provenance for human gold; retain disagreement. AI-generated labels may be auxiliary only under future grant and may not be called human truth.

### Task 3: Define leakage controls and splits

Group connected source, event, performance and performer; keep adjacent crops/derivatives together. Freeze train/validation/test assignment before training and reserve test sources from query/treatment development. Document duplicate leakage audit.

### Task 4: Define controls and trainer compatibility gate

Compare frozen EG2 baseline, strongest query-side treatment, candidate coverage and available non-training controls. Specify model-family, input modality, objective/gradient path, processor and export compatibility checks. Reject unsupported recipes before any acquisition.

### Task 5: Define bounded experiment and stop plan

Specify local-only hardware/resource lease, sample/step and checkpoint ceilings, wall-time, failure recovery, data handling and stop criteria. Public documentation is not runtime proof. Any acquisition or installation beyond current authority requires separate grant.

### Task 6: Define provenance and adoption gate

Bind checkpoint to source/model revision, data-manifest digest, rights evidence, split digest, trainer code/config, seed, processor, runtime, metrics and acceptance. Keep new semantic space/generation separate; adoption needs independent held-out evidence and no regression under accepted criteria.

## Deliverable and Stops

Deliver schema, rubric, group-split specification, rights checklist, strong non-training controls, trainer-compatibility matrix, bounded local resource plan, stop rules and checkpoint record template. Mark unavailable inputs NOT_OBSERVED. Stop if rights or trainer path cannot be identified; record missing evidence without acquisition or processing.

**Not executed:** no model/data retrieval, media processing, training, inference or provider/cloud request was performed.
