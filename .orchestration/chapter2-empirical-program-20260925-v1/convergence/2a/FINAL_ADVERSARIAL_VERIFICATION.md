# Chapter 2A Convergence — C05 Final Adversarial Verification

**Program:** `chapter2-empirical-program-20260925-v1`  
**Phase:** `2A_CONVERGENCE`  
**Stage:** `C05 — adversarial-verification-terminal-freeze`  
**Assigned branch:** `planning/chapter2-empirical-program-20260925-v1/2a-convergence`  
**Frozen convergence start:** `e292e4ea966526a2ceec974454e26c40435f6f1f`  
**C05 prompt blob:** `8aff97b4730014c6650d3dc59b17be5ab2e22374` — verified exact  
**Pre-C05 remote head:** `2642651481cc7cca312d6d72af6427a45a9be551`  
**Canonical main observed before C05 write:** `72c71b7474968fa2dc88ecf9145489226a4cc986`

## 1. Prerequisite and authority verification

- The convergence branch descends from the frozen convergence start with merge base exactly `e292e4ea966526a2ceec974454e26c40435f6f1f`; pre-C05 compare state was ahead by 8, behind by 0.
- C04 receipt `.orchestration/chapter2-empirical-program-20260925-v1/convergence/2a/stages/C04-frozen-protocol-set-composition.json@b57f80ec48712b7e6126a102b00002f2f33007fe` parsed and reported `status=COMPLETE`.
- The binding design, orchestration plan, and convergence decomposition were re-identified by exact blobs:
  - `bf6f1aa3d1a90c2470d896877d02dcedc4399ff1`
  - `50fda6c9870591238fd9131deb7bef1f8e3753fa`
  - `1ca7a5909e44d3d13e26a61ae635873b3e53ec6a`
- Before C05 write, all changed paths from the frozen convergence start were confined to the two convergence-owned path families. No `src/**`, Chapter-1 product `schemas/**`/`tests/**`, root-owned Gate/common path, or canonical-main change was present.

## 2. Sealed-root readback

Fresh GitHub readback matched every sealed terminal head, handoff blob, Stage-06 receipt blob/status, and terminal artifact blob pinned by the convergence manifest.

| Root | Terminal head | Handoff blob | Stage-06 status | Terminal artifacts |
| --- | --- | --- | --- | --- |
| P | `d8e189314736b282e2bcdb840273d1f7ad87989e` | `dd37d1327948dda13ee701921f6f9352b4558e56` | `COMPLETE` | 3/3 blobs match |
| Q | `67f16630a750193949f74cb64033cf810fb628f6` | `9f2f32feec549cf7558f513a07a6a7f3caf31ad4` | `COMPLETE` | 3/3 blobs match |
| R | `8adf04772d40d6dd1087deb442b7cb5a2ff82f16` | `f0ed052a63d6b57b8af6ccff1342ad15a9e3d67b` | `COMPLETE` | 3/3 blobs match |
| S | `90a624ffb43b596a71c5dfdd60deb8838f384c69` | `e244a7fdc7270abdbb91582d0d74d7578b0ba6d3` | `COMPLETE` | 3/3 blobs match |
| T | `a7bcb67b37e238d5c1b2d21d9004074da13d65d5` | `cd2e480612b736ceaa02491b29d41d4d4807ca9e` | `COMPLETE` | 4/4 blobs match |

No sealed-input drift was observed.

## 3. Adversarial attacks and outcomes

| Attack | Outcome |
| --- | --- |
| Hidden denominator shrinkage | **PASS.** Gate 0 keeps the 24-positive-query denominator; Gate 1 keeps eligible attempted failures in accounting; Gate 2 separates numerical estimand denominators from durable lineage and forbids survivor-only evidence; Gate 3 does not convert missing human observation into a favorable/negative observation. |
| Missing-attempt erasure | **PASS.** Run/attempt lineage is append-preserving; failed, aborted, interrupted, retry, recovery, and unavailable-result states remain attributable. |
| Pseudo-replication | **PASS.** Candidate rows/frames/windows, retries, repeated same-reviewer ratings, and adjudications are not promoted to independent samples. |
| Multiplicity drift | **PASS.** Gate 0 remains one-primary/no-rescue; Gate 1 uses prospective family `m` and simultaneous control; Gate 2 retains Root-T defaults unless prospectively overridden; Gate 3 agreement families remain prospective. |
| Outcome-selected analysis | **PASS.** Load-bearing analysis/missingness/threshold changes after outcome visibility require new version/identity and cannot be backdated. |
| Evidence-class upgrade | **PASS.** The five canonical evidence classes remain unchanged and distinct. |
| `NOT_OBSERVED` misuse | **PASS.** It remains an availability/state marker, never negative evidence, zero, a missingness disposition, or an evidence class. |
| Semantic/model timestamp promotion | **PASS.** Semantic/model/provider timing remains candidate evidence only; exact Gate-3 temporal authority remains source-native PTS/timebase/frame mapping, with VFR `seconds × nominal FPS` prohibited. |
| Synthetic-to-real upgrade | **PASS.** Synthetic/generated fixtures remain non-real and cannot establish real observation, production failure, editorial validation, or production readiness. |
| Authority leakage | **PASS.** No provider/model call, model download, protected/archive-media access, scored execution, production render/export, Gate promotion, Chapter-1 product write, canonical-main mutation, or 2B start is authorized or implied. |
| Prior-Gate conditional laundering | **PASS.** Four conditional resolutions remain operationally `UNSATISFIED`. |
| Interface-binding leakage | **PASS.** Six resolved interface items remain `UNBOUND_FOR_2A` and explicitly deferred to Chapter 2B/O binding. |

### Highest-risk statistical attack: Gate-0 residual dependence

The Gate-0 primary query-ID bootstrap differs from Root T's common dependence-aware default. The divergence is not silent: `C03-OVERRIDE-P-CONV-01` preserves the sealed Root-P primary analysis and requires a pre-outcome provenance relation graph plus descriptive leave-one-dependence-component-out influence sensitivity. Unknown relation evidence remains `NOT_OBSERVED`; the sensitivity cannot alter the 24-query denominator, replace the primary interval, or rescue/fail the primary decision. Any future decision-bearing change to dependence treatment requires a new applicable Gate-0 protocol/analysis version.

No 2A empirical source/query relation graph exists, so the actual magnitude of residual cross-query dependence is not upgraded from `NOT_OBSERVED`.

## 4. C05 convergence-owned repair

One machine-readable convergence defect was found.

**Defect:** the final `C03-OVERRIDE-P-CONV-01` record preserved the scientific rule and several legacy-equivalent fields, but it did not project every named minimum provenance key required by the Root-T terminal handoff. The missing named fields included the conflict category, immutable Root-T/Gate references, and append-only convergence resolution authority.

**Root cause:** C03/C04 preserved the override semantics but projected them into a custom/legacy field set rather than the complete Root-T minimum-record vocabulary.

**Repair:** `C05-REPAIR-01-OVERRIDE-PROVENANCE-PROJECTION` adds the missing machine-readable provenance keys to the convergence-owned conflict ledger only. It does not change Root-P science, Root-T science, the Gate-0 estimand/denominator/bootstrap, the override disposition, or any sealed root artifact.

Pre-repair ledger blob: `452a99990111d1120d7cab2f7d19a2cd97b0e3d4`  
Terminal repaired ledger blob: `d8fb9d7ba1b1990bdf2d8774d14d8acd5db4e551`  
Terminal protocol manifest blob: `edbb817db275b7d86f4c44359208b548057272d8`

The post-repair minimum-record validator reports zero missing Root-T override keys.

## 5. Conflict closure

Terminal conflict accounting remains:

- blocking conflicts: **0**
- resolved conflict/check rows: **17**
- explicit no-conflict checks: **3**
- resolved deferred-interface items: **6**, all operationally `UNBOUND_FOR_2A`
- resolved prior-evidence conditionals: **4**, all operationally `UNSATISFIED`

Every conflict/check row remains in an allowed final convergence state.

## 6. Chapter-1/O and 2B boundary

The binding design requires an immutable Root-O software candidate plus explicit owner/coordinator acceptance before 2B bootstrap. C05 observed no repository evidence establishing that owner-accepted immutable Root-O binding. The acceptance state is therefore retained as `NOT_OBSERVED`, not inferred positively from absence.

Terminal Chapter-2 state is:

- `2A_FROZEN`
- `2B_FUTURE_BINDING_REQUIRED`

C05 does not start 2B and does not create any 2B branch.

## 7. Marker and interface-independence scan

The pre-C05 convergence diff contained no merge-conflict markers and no unresolved `TODO`/`TBD`/`FIXME`/placeholder markers. API/CLI/schema terminology was confined to deferred-binding descriptions or provenance/path metadata; no final executable Chapter-1 interface was frozen by convergence.

## 8. Activity and authority statement

- root history rewritten: **NO**
- provider/model activity: **NONE**
- model download: **NONE**
- protected/archive-media activity: **NONE**
- scored empirical execution: **NONE**
- production render/export: **NONE**
- Gate promotion: **NONE**
- Chapter 2B started: **NO**
- canonical main mutated: **NO**
- force push used: **NO**

The terminal commit SHA is intentionally not embedded in this file because the file participates in that commit. The exact remote convergence head is to be reported externally after the non-force branch update and GitHub readback.
