# Staleness and Reverification Register

**Information state:** `SNAPSHOT` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`

## Purpose

Prevent a future agent from treating pre-completion preparation as final implementation truth.

The current V1 project is still evolving. Therefore every mutable fact is assigned a refresh rule.

## Categories

### FROZEN_DECISION

Reverify only if a newer explicit user decision or governing repository decision supersedes it.

Examples:

- ADR-0002 candidate sequence;
- source-media immutability;
- semantic timestamps are candidate evidence only;
- source-native PTS/timebase authority;
- three-way benchmark before full-archive winner-driven indexing.

### STRUCTURAL_EXPECTATION

Likely durable architecture but still inspect after V1 completion.

Examples:

- semantic-space identity should bind model/provenance fields;
- incompatible spaces fail closed;
- model migration should remain isolated from temporal/edit/QC semantics.

### SNAPSHOT

Observed at a specific repository SHA and expected to drift.

Examples:

- file paths;
- symbol names;
- constants;
- dependency versions;
- test file locations;
- duplicate runtime-construction call sites.

### OFFICIAL_EXTERNAL

True of the referenced upstream source when captured, but must be checked again before operational use.

Examples:

- Hugging Face repository file inventory;
- Transformers SigLIP2 preprocessing docs;
- model config fields;
- PyTorch MPS behavior/documentation.

## Reverification Table

| Item | Current state | Source | Refresh trigger | Future action |
|---|---|---|---|---|
| ADR-0002 sequence | FROZEN_DECISION | ADR-0002 | explicit superseding decision only | preserve |
| V1 completion SHA | NOT_OBSERVED | future repo | V1 completion | freeze exact SHA/tag |
| V1 model/revision/digests | SNAPSHOT | current V1 evidence | V1 completion | compare to final candidate |
| `EMBEDDING_DIM = 768` | SNAPSHOT | current code | V1 completion | search final code |
| `768 * 4` write-side constants | SNAPSHOT | current indexer/storage/tests | V1 completion | search final code |
| `SiglipModel/SiglipProcessor` loader | SNAPSHOT | V1 adapter | V1 completion | inspect final runtime |
| V1 `PROCESSOR_ASSETS` list | SNAPSHOT | model_space.py | V1 completion | inspect final list |
| V1 text contract shorthand | SNAPSHOT | model_space.py | V1 completion | inspect final contract |
| query search dimension-aware behavior | SNAPSHOT | search.py | V1 completion | rerun code audit/tests |
| V2 Base exact revision/hash | NOT_OBSERVED | future acquisition | authorized acquisition | freeze exact values |
| V2 So400m exact revision/hash | NOT_OBSERVED | future acquisition | authorized acquisition | freeze exact values |
| SigLIP2 Base upstream file inventory | OFFICIAL_EXTERNAL | HF repo | before acquisition | re-fetch |
| SigLIP2 text preprocessing defaults | OFFICIAL_EXTERNAL | Transformers docs | before implementation | re-fetch exact docs/version |
| So400m config geometry | OFFICIAL_EXTERNAL | HF config | before acquisition | re-fetch exact revision/config |
| PyTorch MPS API/behavior | OFFICIAL_EXTERNAL | PyTorch docs | runtime freeze | verify selected torch version |
| exact future Python version | NOT_OBSERVED | future runtime | migration activation | freeze receipt |
| exact future Transformers version | NOT_OBSERVED | future runtime | migration activation | freeze receipt |
| exact future PyTorch version | NOT_OBSERVED | future runtime | migration activation | freeze receipt |
| full 400h indexing duration | NOT_OBSERVED | future measurement | separately authorized run | measure, do not infer |
| candidate winner | NOT_OBSERVED | three-way benchmark | benchmark completion | decide using frozen rules |

## Automatic Stale Conditions

Treat a preparation artifact as stale if any of these occur after it was captured:

- canonical V1 code path renamed/moved;
- model/runtime abstraction introduced;
- embedding dimension handling changes;
- processor digest implementation changes;
- dependency management changes;
- authorization boundary changes;
- benchmark decision is superseded;
- official model repository changes materially.

Stale does not mean incorrect history. It means not safe as current execution input until refreshed.

## Refresh Priority

At V1 completion refresh in this order:

1. authority decisions;
2. completion SHA and V1 reproducibility identity;
3. code/symbol migration surface;
4. hard-coded assumptions;
5. dependency/runtime state;
6. external model contracts;
7. test/acceptance mapping;
8. runbooks/handoffs;
9. benchmark preparation.

This ordering prevents later documents from being refreshed against already-stale lower-level facts.

## Provenance Rule

When updating a snapshot, retain the previous capture in Git history.

Do not rewrite old dates/SHAs to make an old snapshot appear current.
