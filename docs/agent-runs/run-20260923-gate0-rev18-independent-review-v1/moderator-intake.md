# Gate-0 Revision-18 Successor Candidate — Moderator Intake

Date: 2026-09-23

## 1. Frozen review subject

Revision-18 proposed review subject:

- commit: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- identity: `REVISION 18 — RR17 FINAL SPECIFICATION-CLOSURE SUCCESSOR`

New ruling:

- path: `docs/gates/gate0/rulings/2026-09-23-rr17-final-specification-closure-design-ruling.md`
- blob: `97c8c7e0ebddad715bf1002a44d71720965735d9`

Author verification:

- path: `docs/agent-runs/run-20260923-gate0-rev18-remediation-v1/author-final-verification.md`
- blob: `0f45a10384bf95ee43145153ff284d27f7e91c27`

Later freeze-record commit:

- `9bcdc6cebc8bd4b84fc6cc16ff687a582a19fe69`
- path: `docs/agent-runs/run-20260923-gate0-rev18-remediation-v1/review-subject-freeze-record.md`
- blob: `4f73b6caa0b69a4b2d59738e40e2ed5560f470b4`

The freeze commit is metadata-only and is NOT the review subject.

## 2. Independent structural intake

The author branch resolves exactly to the freeze-record commit.

The proposed review subject is five commits ahead / zero behind Revision-17 subject
`dc861c25600335c5b23fc7b09ea4fec51ef34144`, with exact merge base equal to that subject.

Changed tracked paths through the review subject are limited to:

- the recovery Evidence-DAG specification;
- the new Revision-18 ruling;
- Revision-18 author-final-verification.

The subject-to-freeze delta adds only the freeze-record path.

Frozen implementation plan remains:

`827ad4e19f56812562dc93376a36f33204800a8d`.

Canonical main remains:

`12e3b199591511f46c9e885008ad69237f462fb7`.

Gate-0 controller remains:

`246bc4abadbc74a7ff0690cd45b7b606c5354bbc`.

## 3. Independent mechanical preflight

Mechanically derived from the frozen Revision-18 spec:

- Tier-1 adversarial-matrix data rows = **316**
- §3.3 adversarial-row echo = **316**
- numeric load-command policy rows = **54**
- accepted numeric commands = **43**
- unique accepted numeric values = **43**
- load-command structural-validator rows = **43**
- unique structural numeric values = **43**
- accepted values without a structure row = **0**
- structure rows without an accepted policy value = **0**
- Mach-O Header64 rows = **8**

Therefore the previously closed count/bijection surfaces remain mechanically coherent at intake.

These are intake observations, not independent certification.

## 4. Revision-17 predecessor review state

### RR17-1

- PASS
- head: `c4abb77e957de9fcedfb3f075d17a303fd63def9`
- memo blob: `8febd9b8c8aabc5e86f70e6803cd6a7ab677de70`

### RR17-2

- BLOCKED
- head: `970aed4566f291d3f4a5b4560af0d56f3b91b9b1`
- memo blob: `495050d1ac7f223322ebb0b82758f540f1dedd53`
- material:
  - `RR17-2-F01`
  - `RR17-2-F02`

### RR17-3

- PASS
- head: `0e953d185a5550aa5e7a2787b6d24a1a9dee3fa0`
- memo blob: `b47f7a42fbc3fa5c2785aa01d3463539c8a16f78`

Binding moderator convergence:

- commit: `159d36666bdd42b3bc02d299bf295b3840e67055`
- path: `docs/agent-runs/run-20260923-gate0-rev17-independent-review-v1/moderator-convergence-and-rev18-direction.md`
- blob: `deac5f778d8e0b7afa26aec8e3093056378cf046`

## 5. Visible Revision-18 remediation

The frozen candidate visibly introduces:

- `PATH_CANONICALIZATION_MAX_SYMLINK_HOPS_V1 = 32`;
- explicit precedence between repeated-path cycle and hop-limit failure;
- `M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(bytes)`;
- `MACHO_NATIVE_CONTAINER_PARSE_V1(bytes)`;
- explicit ordinary-file vs native-parser layering;
- Census A/B use of exactly one M1R wrapper;
- Domain-P consequences consistent with wrapper output.

These are candidate claims, not certification.

## 6. Governing architecture and current evidence state

Preserve:

- `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`
- `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`
- `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`

Current state remains:

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`

No implementation, profile-freeze measurement, venv provisioning, build/sign, Generation B, live Stage B, provider/model activity or protected-media activity is authorized.

## 7. Independent review portfolio

Two lanes are sufficient and should run concurrently.

### RR18-1 — authority / C² / mechanical-preservation reviewer

Review formal successor authority, canonical projection, owner bindings, candidate/pinned/future-controller separation, C², fresh mechanical counts, graph/predicate/code/reference closure, P19/P20, frozen plan, evidence/profile-freeze lifecycle and preservation of RR17-1/RR17-3 PASS surfaces.

### RR18-2 — resolver / classifier / stable-census reviewer

Review only the new closure surface:

- project-owned 32-hop termination;
- exact cycle/hop-limit precedence;
- host-limit independence;
- ordinary-file M1R classifier;
- native-parser entry contract;
- unlisted/rejected/supported magic layering;
- Census-A/B classifier equality;
- Domain-P consequence;
- preservation of stable-census/native-byte/non-retention semantics.

RR17-3 Header64/FAT/43-row command grammar need not be re-reviewed from first principles unless Revision 18 changed them or the new layering creates a direct contradiction.

All lanes review exactly:

`b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`

with required spec blob:

`21e651503bff6dc2b369ad45923d16a3af8adf1c`.

Each lane writes only its own memo.

No spec/ruling/plan/code/owner/moderator mutation; no runtime/profile measurement or execution activity.
