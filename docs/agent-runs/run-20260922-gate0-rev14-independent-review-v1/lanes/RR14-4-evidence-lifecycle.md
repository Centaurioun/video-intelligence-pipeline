# RR14-4 — Independent Review: Evidence / Profile-Freeze Lifecycle

**Lane:** `RR14-4`  
**Role:** `EVIDENCE_PROFILE_FREEZE_LIFECYCLE`  
**Review mode:** independent, adversarial, review-only  
**Frozen review subject:** `0d7e093d3651ed6d8ea1ac241291c5e964792d35`  
**Frozen spec blob:** `71f20ebc9a20992396cd508d1ae555d991096b55`  
**Frozen Revision-14 ruling blob:** `1d7ec387334edd8878aef887d75233bb7456586e`

## 1. Scope and negative-execution record

This lane reviews only Revision 14's evidence lifecycle and authority separation. It does not review the
detailed Mach-O parser.

No implementation, remediation, profile-freeze measurement, host/runtime scan, `otool`, `file`,
Homebrew query, pip operation, dependency provisioning/install/download, build/sign, Generation B,
live Stage B, provider/model activity, network egress, protected/archive-media access, or Gate promotion
was executed or authorized by this lane.

The only tracked write owned by this lane is this memo.

## 2. Base and authority verification

`BASE_VERIFIED = YES`.

The review branch was created from exactly
`0d7e093d3651ed6d8ea1ac241291c5e964792d35`. Immediately before this memo was written, the branch
compared identical to that frozen subject: zero commits ahead/behind and zero changed files.

At that subject:

- `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
  resolves to `71f20ebc9a20992396cd508d1ae555d991096b55`;
- `docs/gates/gate0/rulings/2026-09-22-rr13-m1r-runtime-closure-remediation-design-ruling.md`
  resolves to `1d7ec387334edd8878aef887d75233bb7456586e`;
- the separately pinned M1R owner decision resolves at
  `e7c3bb00fe6133d709506ab441ea1489bc20eaa8` to blob
  `ccd39d7f31241514e50156a8a68a4d7765d079d2`.

The M1R owner decision is architecture/specification authority only and expressly records
`profile_freeze_measurement_authorized = false`, `generation_b_authorized = false`, and the other
execution authorities as false.

## 3. Verdict

**LANE_VERDICT = PASS.**

I found no material, nonblocking, or architecture-decision finding in this lane.

The central lifecycle is single-directional and authority-separated:

`NOT_OBSERVED`
→ separately owner-authorized future measurement
→ genuinely `MEASURED` token/count/digest
→ later narrow owner-approved seed-profile record
→ only then a usable owner-pinned baseline
→ event-time exact recomputation/equality
→ Generation-B eligibility may be evaluated together with all other prerequisites.

Revision 14 does not collapse any of those steps.

## 4. Target-by-target falsification

### A — `NOT_OBSERVED` discipline

**CLOSED.**

The frozen specification §2.4 states that no measured authoritative
`PYTHON_NATIVE_RUNTIME_CLOSURE_V1` digest/member count exists and therefore preserves exactly:

- `PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`;
- `GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

§5.1 explicitly says `NOT_OBSERVED` is an availability/status condition, not an evidence class.
§14.3 repeats that the design does not upgrade `NOT_OBSERVED` to an evidence class or runtime result.

I attempted to substitute the lock digest, historical Stage-A prose/path, synthetic closure fixture,
author verification, or reviewer static inspection for the M1R baseline. §12.2.1 explicitly forbids
inventing digest/count from the lock, Stage-A prose, or an old venv path; §14.2.1 says synthetic profiles
are fixtures only; author/reviewer records are review evidence, not profile measurement.

### B — future profile-freeze authority

**CLOSED.**

Specification §1.2 explicitly authorizes no profile-freeze measurement, host dependency/runtime scan,
Homebrew query, pip operation, dependency install, or execution activity. §2.4 requires a future
**separate explicit owner authorization** for the local profile-freeze operation.

The Revision-14 ruling repeats this separation and its formal record sets
`profile_freeze_measurement_authorized = false`.

The design specifies what a future measurement would mean; it does not authorize performing it.

### C — future measurement evidence

**CLOSED.**

The spec says a future profile-freeze operation yields `MEASURED` evidence **only if actually
performed**. No actual digest/member-count value is populated today.

Fresh static checks found:

- zero pre-populated 64-hex value on `python_native_closure_baseline_sha256`;
- zero pre-populated numeric value on `python_native_closure_baseline_member_count`;
- zero authorization-to-true statement for profile-freeze measurement.

The current S4 schema requires those two value fields to be absent while state is `NOT_OBSERVED`;
`null`, empty string, zero, or synthetic stand-ins are explicitly forbidden.

### D — later owner pinning

**CLOSED.**

Measurement does not become seed authority automatically. Specification §§2.4 and 12.2.1 require a
**later narrow owner-approved seed-profile record** to pin measured digest/count after the separately
authorized measurement.

The M1R owner decision states the same sequence and expressly rejects mutable/current runtime acceptance.

I attempted the following authority substitutions; all are disallowed:

- latest measurement automatically accepted: no such rule exists;
- controller accepts a current host profile: owner-pinned profile is required;
- runtime configuration supplies digest: producer/caller/runtime configuration is not authority;
- producer supplies digest/profile: S4 is a non-authoritative echo and conflicts fail P25;
- current M1R owner decision acts as wildcard approval: it expressly requires later owner approval.

### E — Generation-B blocked state

**CLOSED.**

Missing owner-pinned M1R baseline is a hard prerequisite in P25. P25 is
`MACHINE_REQUIRES_TIER1`; Tier-1 row 18 exercises it; P22 is the conjunction of prerequisite rows
1–18; and §14.2 states that Generation B must not execute until every gate row exists and verifies.
P23 checks that no machine-required predicate is left ungated.

Adversarial attempts:

- empty closure / zero-member **synthetic** profile → fixture capability only, no runtime authority;
- null digest → forbidden in `NOT_OBSERVED`;
- zero/empty placeholder digest/count → forbidden;
- omitted digest/count → correct only while state remains `NOT_OBSERVED`, which remains blocked;
- S4 claims measured → S4 is echo only; mismatch with verifier-derived truth fails P25;
- runtime policy says allow → runtime policy is a separate artifact and cannot supply baseline authority;
- producer supplies a profile → producer population/baseline selection is prohibited.

A genuinely measured zero-member closure could only matter after separate measurement authorization and
later owner pinning; that is not a bypass of the missing-baseline state.

### F — authority non-leakage

**CLOSED.**

Neither current design authority nor a future narrow profile-freeze authorization implies implementation,
plan execution, build/sign, Generation B, live Stage B, provider/model calls, network egress,
dependency installation/download, protected/archive-media access, or Gate promotion.

The ruling's formal fields independently encode all relevant current execution authorities as false.
Specification §2.5 also names profile-freeze measurement, owner approval, runtime policy, implementation
authorization, and execution authorization as distinct acts.

### G — synthetic capability versus runtime event evidence

**CLOSED.**

§14.2.1 is explicit: synthetic roots, manifests, baseline values, and native bytes test implementation
capability only. They create no authoritative M1R profile, profile-freeze measurement, host observation,
Generation-B/N4a/N5/S9 event evidence, or runtime authorization.

Tier-1 row 19 is phase-aware: pre-entry capability evidence may not be combined with or substituted for
generation-specific retained event evidence. Therefore a passing fixture cannot establish actual N4a,
signing, Generation B, or live Stage-B PASS.

### H — privacy / retention

**CLOSED.**

For M1R, the exact profile identity is the format token, member count, and SHA-256 of the exact canonical
serialization. The raw closure manifest, absolute roots, personal paths, and native file bytes are
transient derivation material and are not durable Gate-0 evidence merely by this contract.

For generated S1, the spec additionally excludes host source paths, Cellar source paths, personal paths,
raw parser output, closure-manifest rows, and raw graph bytes, and requires transient byte images to be
discarded after lawful materialization.

The existing P20 retention model remains exactly two modes for recorded generation evidence and does not
silently create a raw M1R-manifest retention obligation.

**Assessment:** format token + measured member count + measured digest is sufficient for the intended
future seed-profile *identity* because event-time eligibility must recompute the same closed serialization
and require exact token/count/digest equality. It is intentionally insufficient to reconstruct the
historical raw freeze manifest, and Revision 14 does not claim otherwise.

### I — later-audit honesty

**CLOSED.**

§10.3 permits later audit to read retained exact S1/S8 and evaluate retained provenance/results, but
explicitly forbids claiming physical re-observation of the historical host dependency graph, recreation
of that graph from the current host, or current `otool` output as proof of the historical event.

The N4a evidentiary-limit text makes the same distinction: recomputing a retained commitment against
retained contemporaneous evidence is not physical re-observation of the historical N4a event.

Thus privacy-minimal retention and later-audit honesty are compatible: audit can verify what was retained
and owner-pinned, but cannot reconstruct unretained historical host state.

### J — profile revision / drift

**CLOSED.**

Any M1R profile change requires a narrow owner-approved seed-profile revision. The exact event-time
profile is recomputed and compared to owner-pinned token/count/digest; insertion, removal, relocation,
replacement, or byte mutation fails.

No `latest measured`, `equivalent runtime`, controller-selected profile, producer-selected profile, or
runtime-policy override exists. For FFmpeg/FFprobe, mutable aliases are locators only and relink/upgrade
drift never updates authority. The M1R owner decision separately rejects mutable/current-runtime
acceptance.

### K — evidence-class boundaries

**CLOSED.**

Canonical repository evidence vocabulary defines exactly
`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and
`EDITORIAL_INFERENCE`, and states that `NOT_OBSERVED` is missing availability rather than a class.

Revision 14 uses `MEASURED` for technical measurements tied to actual measured subjects and keeps the
future M1R digest/count merely hypothetical until a measurement is actually performed. Later owner
approval of those values is an authority act; it does not upgrade or replace the technical measurement
class.

The ruling's `authority_evidence_class` field is an authority-provenance descriptor for the owner/design
record, not a reclassification of a runtime factual assertion. It is not used to convert owner approval
into `MEASURED` evidence.

## 5. Finding register

No finding met the threshold for a material blocker, nonblocking defect, or new architecture decision.

`MATERIAL_FINDINGS = NONE`  
`NONBLOCKING_FINDINGS = NONE`  
`ARCHITECTURE_DECISION_FINDINGS = NONE`

## 6. Review limits

This PASS is limited to Revision 14's evidence/profile-freeze lifecycle and authority separation.

It does not certify:

- the detailed Mach-O parser;
- implementation correctness;
- availability of an eligible host runtime;
- any actual native-closure baseline;
- any build/sign event;
- any Generation-B event;
- any live Stage-B result.

No runtime evidence is claimed by this lane.

## 7. Stable terminal state

The memo cannot embed its own introducing commit SHA or blob SHA without self-reference. Those two
forward identities are returned after commit verification in the terminal reviewer handoff.

```text
LANE=RR14-4
ROLE=EVIDENCE_PROFILE_FREEZE_LIFECYCLE
REVIEW_SUBJECT_SHA=0d7e093d3651ed6d8ea1ac241291c5e964792d35
REVIEW_SUBJECT_BLOB=71f20ebc9a20992396cd508d1ae555d991096b55
BRANCH=review/gate0-rev14-r4-evidence-lifecycle-v1
BASE_VERIFIED=YES
LANE_VERDICT=PASS
MATERIAL_FINDINGS=NONE
NONBLOCKING_FINDINGS=NONE
ARCHITECTURE_DECISION_FINDINGS=NONE
NOT_OBSERVED_DISCIPLINE_CLOSED=YES
PROFILE_FREEZE_AUTHORITY_SEPARATE=YES
FUTURE_MEASUREMENT_EVIDENCE_CLOSED=YES
LATER_OWNER_PINNING_REQUIRED=YES
GENERATION_B_BLOCKED_STATE_CLOSED=YES
AUTHORITY_NONLEAKAGE_CLOSED=YES
SYNTHETIC_EVENT_SEPARATION_CLOSED=YES
PRIVACY_RETENTION_CLOSED=YES
LATER_AUDIT_HONESTY_CLOSED=YES
PROFILE_DRIFT_FAIL_CLOSED=YES
EVIDENCE_CLASS_DISCIPLINE_CLOSED=YES
RUNTIME_EVIDENCE_CLAIMED=NO
MEMO_PATH=docs/agent-runs/run-20260922-gate0-rev14-independent-review-v1/lanes/RR14-4-evidence-lifecycle.md
SPEC_MUTATED=NO
RULING_MUTATED=NO
PLAN_MUTATED=NO
PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO
IMPLEMENTATION_AUTHORIZED=NO
GENERATION_B_EXECUTED=NO
LIVE_STAGE_B_EXECUTED=NO
```
