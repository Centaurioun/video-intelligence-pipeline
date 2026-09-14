# Gate-3 Selected-Candidate Execution Contract

**Status:** BINDING EXECUTION CONTRACT under the owner authorization dated 2026-09-14  
**Selected base:** `b8af3378da7c9b84a07573f5c71ca03ae86f1087`  
**Candidate B implementation SHA:** `5a983d1487a879751b594fb59d53a317614d8092`  
**Final reconciliation SHA:** `79b8b5262d0aeee26944e651832eac31c7457765`  
**Selected branch:** `experiment/gate3-selected-candidate-v1`  
**Maturity at entry:** `M1_CONTRACTED`  
**Maximum maturity under current Gate-3 authorization:** `M3_SYNTHETIC_READY`

## 1. Mission

Produce one selected Gate-3 implementation by applying the final reconciliation to Candidate A, then independently certify the exact integrated SHA and run the bounded synthetic/local runtime matrix from a fresh validator epoch.

This contract is implementation authority, not architecture-discovery authority.

## 2. Frozen invariants

The following are not reopened:

- T1 half-open interval/tail rule;
- T2 `source_frame` = 0-based retained presentation-order ordinal, duplicates retained;
- T3 first PTS >= requested start, first PTS > requested end;
- T4 exact rational arithmetic, display round-half-even only;
- T5 duration=end-start, last-frame extent separate;
- T6 typed precision-token domains;
- T7 measured-span-primary VFR classification;
- T8 DTS evidence with B-frames or PTS!=DTS;
- T9 no refinement across PTS discontinuity;
- T10 sampled round-trip exactness/quantization rule;
- T11 exact-rational integer timeline ticks;
- semantic/model timestamps are candidates only;
- exact editing uses source-native PTS/timebase evidence;
- no seconds × nominal FPS for exact VFR frame positions;
- source media immutable;
- measurement-first/render-second;
- separate independent verifier;
- technical and editorial QC remain distinct;
- synthetic human structural testing does not create real editorial authority;
- no production eligibility from synthetic or merely REAL-scoped structural records.

## 3. Evidence discipline

Canonical evidence classes are exactly:

`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`.

`NOT_OBSERVED` is a state marker, not an evidence class.

No agent/model identity upgrades evidence.

## 4. Canonical repair register

### FR-01 — Named-byte-bound ordinary C2 source authority
**Severity:** BLOCKER  
**Affected:** `src/gate3/refinement.py`, `src/gate3/container.py`, `src/gate3/pts.py`, `src/gate3/evidence.py`, `src/gate3/verify.py`, refinement schema/tests.  
**Required result:** binding-eligible C2 source coordinates/digest/stream derive from named bytes or a verified persisted measurement artifact. Caller-provided tables alone cannot create authority.  
**Acceptance:** forged table/digest/stream against named bytes cannot bind; honest derivation can.

### FR-02 — Presentation-order source-frame, selected stream, reorder safety
**Severity:** BLOCKER  
**Affected:** `container.py`, `pts.py`, `ordinal.py`, `refinement.py`, `verify.py`, fixture generation/catalog, refinement schema/tests.  
**Required result:** source-PTS and source-frame are separate; source-frame is retained presentation ordinal; selected video stream is explicit; unsupported `ctts`, edit-list origin mapping, or ambiguous timing tracks fail closed unless deterministic support is implemented.  
**Acceptance:** duplicate PTS retain distinct ordinals; decode order cannot masquerade as source-frame; unsupported timing cannot become binding.

### FR-03 — Tail uncertainty and derivation state
**Severity:** MAJOR  
**Affected:** `temporal.py`, `refinement.py`, refinement schema/tests.  
**Required result:** explicit tail marker, measured derivation, uncertainty/assertion state and measurement references remain distinct from last-frame extent.  
**Acceptance:** tail records cannot silently upgrade to binding exactness without admissible measured end-boundary evidence.

### FR-04 — T10 mapping authority
**Severity:** BLOCKER  
**Affected:** `mapping.py`, mapping schema/tests, later render tests.  
**Required result:** exact/quantized/unverified status is computed from exact-rational transform eligibility and actual sampled round-trip evidence, not caller-declared residuals.  
**Acceptance:** forged zero residual cannot manufacture `exact`.

### FR-05 — Ingress constrained fields and observation-group idempotency
**Severity:** MAJOR  
**Affected:** `ingress.py`, ingress schema/tests.  
**Required result:** preserve A's canonical ingress model; include Stage-attempt idempotency identity in observation grouping; malformed scalar/container forms reject deterministically without exceptions.  
**Acceptance:** original M-8 attacks, bool endpoints, and list/dict enum-shaped inputs produce deterministic dispositions and never `TypeError`.

### FR-06 — Complete verifier attestation/provenance/self-check
**Severity:** BLOCKER  
**Affected:** `verify.py`, `evidence.py`, attestation schema, `scripts/verify-gate3.py`, verifier/evidence/contract tests.  
**Required result:** complete frozen verifier representation, attestation-bound independence, runtime/tool identity, named inputs, agreement/residual/tolerance, and canonical-contract blob self-check.  
**Acceptance:** same-path producer/verifier, missing/contradictory identities, wrong subject/digest/stream, missing runtime identity, or contract mismatch fail closed.

### FR-07 — Exact receipt candidate/run/suite/evidence binding
**Severity:** BLOCKER  
**Affected:** `receipt.py`, `scripts/make-gate3-receipt.py`, receipt tests.  
**Required result:** receipt consumes exact persisted run manifest for exact selected candidate/attempt and derives completeness/success from attributable evidence.  
**Acceptance:** wrong SHA, fake pass count, missing/mismatched manifest, absent measurement path, exact B2 wrong-byte attack, tampered strings/digests all block claimability.

### FR-08 — Run-manifest identity, digest inventory, persistence/staging
**Severity:** MAJOR  
**Affected:** `runmanifest.py`, `scripts/run-gate3-suite.sh`, run-manifest schema/tests.  
**Required result:** unique attempt identity, separate idempotency, complete load-bearing digest inventory, atomic persistence and durable evidence staging.  
**Acceptance:** repeated runs have distinct attempts; any load-bearing mutation changes/fails inventory; fresh process recomputes persisted manifest and resolves artifacts.

### FR-09 — Resource consistency, whole-suite timing, stale-lease recovery
**Severity:** MAJOR  
**Affected:** `lease.py`, `scripts/run-gate3-suite.sh`, `receipt.py`, resource/lease/suite tests.  
**Required result:** resource consistency is recomputed; authoritative timing covers whole suite including final phase; lease records ownership/attempt and bounded stale-owner recovery while preserving concurrency=1.  
**Acceptance:** inconsistent resource evidence blocks; ceiling violations become negative evidence; live lease blocks; dead stale owner recovers deterministically.

### FR-10 — Normative Appendix-A schema/conformance restoration
**Severity:** MAJOR  
**Affected:** `schemas/gate3/*.json`, `schema_subset.py`, schema/contract tests.  
**Required result:** required/optional fields, vocabularies, conditionals and record shapes match frozen authority including repaired record shapes.  
**Acceptance:** normative positive examples validate and required negative matrix fails deterministically; canonical contract blob is unchanged.

### FR-11 — Immutable/versioned plan chain and exact cross-links
**Severity:** MAJOR  
**Affected:** `plan.py`, `editorial.py`, `prerevision.py`, related schemas/tests.  
**Required result:** deep immutable/versioned records; binding-eligible refinement consumption; exact decision/refinement/source links; valid supersession identity; structural scope never implies production authorization.  
**Acceptance:** post-construction mutation cannot alter prior revision; mismatched links/supersession reject; no synthetic/REAL-scoped plan becomes production-export authorized.

### FR-12 — Typed Match comparability
**Severity:** MAJOR  
**Affected:** `relations.py`, relation tests, admissible mapping metadata.  
**Required result:** overlap/duplicate relations require same attributable coordinate space or validated mapping.  
**Acceptance:** numerically equal incompatible-domain intervals cannot become Match relations without proof.

### FR-13 — No-overlap construction invariant
**Severity:** MAJOR integration invariant  
**Affected:** `placement.py`, `plan.py`, placement/plan/E2E tests.  
**Required result:** same-track no-overlap is enforced by construction/validation, not an optional helper call.  
**Acceptance:** overlapping same-track placements cannot produce a valid plan.

### FR-14 — Complete technical-QC verifier coverage
**Severity:** MAJOR  
**Affected:** `qc.py`, `evidence.py`, verifier/QC schema/tests.  
**Required result:** every deterministic support item consumed for technical PASS is independently admissibly verified.  
**Acceptance:** one verified plus one unverified support cannot PASS; fully verified support can; synthetic editorial authority remains blocked.

### FR-15 — Rendered-output mapping, reverse round trip and full Task-36 chain
**Severity:** BLOCKER  
**Affected:** `render_adapter.py`, `mapping.py`, `placement.py`, `qc.py`, `receipt.py`, `test_render_roundtrip.py`, `test_m3_end_to_end.py`, related schemas.  
**Required result:** synthetic/non-production render emits attributable mapping and reverse resolution; full chain executes source refinement → decision → plan → placement → render → mapping → reverse mapping → verifier → technical QC → receipt.  
**Acceptance:** honest synthetic chain satisfies T10 and remains synthetic; wrong mapping/source/stream, incomplete verification/QC, or production leakage fail closed.

## 5. Candidate-B adoption matrix

| Contribution | Category | Constraint |
| --- | --- | --- |
| fail-closed `ctts` behavior | ADAPT | integrate refusal semantics/tests into canonical selected-stream path |
| fail-closed edit-list origin behavior | ADAPT | support only when deterministic mapping exists |
| ambiguous multi-timing-track fail-closed behavior | ADAPT | bind to explicit selected stream |
| B2 implementation as parallel authority | REJECT | do not introduce a second canonical B2 authority path |
| B2 adversarial matrix | TEST_ONLY | supplement A's stronger normative historical regression |
| naive-FPS-vs-enumerated-PTS discriminator | TEST_ONLY | fixture diagnostic only; nominal FPS never source truth |
| M-8 mutation battery | TEST_ONLY | extend with Cold list/dict enum cases |
| current B M-8 validator | REJECT | do not port unchanged |
| receipt digest/subject/observation/stream checks | ADAPT | place behind full attestation and exact run/candidate binding |
| report-level verifier independence logic | REJECT | independence remains attestation-bound |
| atomic run-manifest persistence | DIRECT | add digest-recompute coverage |
| durable-artifact-path helper | DIRECT | evidence only after authoritative runner consumes it |

## 6. Dependency constraints

- FR-01 precedes FR-02/03 and is foundational for FR-07/11/15.
- FR-02 precedes FR-04 and downstream source-attribution consumers.
- FR-04 precedes FR-12 and FR-15 mapping use.
- FR-06/08/09/10/14/15 precede final FR-07 claimability closure.
- FR-10 must reflect repaired record shapes from FR-03/04/06/08/11/14.
- FR-11 precedes FR-13.
- FR-06 and FR-10 precede FR-14.
- FR-01/02/04/06/07/11/13/14 precede FR-15.
- no target-Mac certification occurs before all static repair acceptance suites are green for the exact selected bytes.

## 7. Required orchestration mechanics

- one active Gate-3 writer controller;
- continuous READY frontier;
- aggressive separate-context subagents for independent work;
- exact base SHA and explicit scope in every child prompt;
- writer isolation via exclusive paths or temporary worktree;
- root-only selected-branch integration;
- durable lane memo before child handoff;
- fresh review of candidate SHAs;
- independent verification before acceptance;
- no child self-report accepted as proof;
- no artificial duplicate tasks to fill agent slots.

## 8. Test discipline

Every behavior-changing repair begins with an authority-derived failing test.

RED evidence must record:

- test name/command;
- exact base/candidate SHA;
- expected failure;
- observed failure reason.

GREEN evidence must record:

- exact candidate SHA;
- focused passing command;
- relevant regression command.

Unexpected failures invoke systematic debugging before fixes.

Tests may be prepared in parallel when they do not modify the same owned paths.

Tests must not be weakened merely to make Candidate A pass.

## 9. Selected-branch portable instruction files

Before implementation lanes are spawned, the selected branch receives the current execution-package versions of:

- `src/gate3/AGENTS.md`
- `tests/gate3/AGENTS.md`
- `schemas/gate3/AGENTS.md`
- this execution contract;
- the orchestration design;
- the selected-candidate implementation plan;
- the selected-candidate runtime-certification plan;
- execution authorization.

This is a documentation/bootstrap commit on top of `b8af3378da7c9b84a07573f5c71ca03ae86f1087` and is not itself evidence that any repair is complete.

## 10. Static-certification gate

Required before runtime:

- FR-01–FR-15 accepted/integrated;
- all focused repair suites green;
- full Gate-3 static/synthetic suite green;
- authoritative verifier/static checks green;
- three independent frozen-SHA certification surfaces acceptable;
- exact selected SHA frozen and recorded;
- durable manifest/receipt/provenance artifacts exist;
- no unauthorized files/scope changes.

## 11. Runtime matrix

### RT-01 — Source timing/local-tool agreement
Synthetic CFR/VFR/rational/non-zero-origin/duplicate-PTS/reorder/edit-list/multitrack probes. Supported facts must agree with in-repo oracle and local FFmpeg/ffprobe where used; unsupported cases fail closed.

### RT-02 — Authority/adversarial attacks
Wrong bytes with real wrong-byte digests, tampered VFR strings, invented digests, absent paths, malformed ingress, same/contradictory verifier identity, wrong subject/digest/stream/candidate/run/resource evidence. Honest chain passes; all attacks fail closed without exception.

### RT-03 — Full synthetic Task-35/36 chain
Execute fixture → refinement → synthetic decision → plan → placement → render → mapping → reverse resolution → verifier → technical QC → receipt. No real/production authority leaks.

### RT-04 — Durability/resource/restart
Fresh-process artifact readback, exact run/candidate binding, full wall-clock/disk/concurrency ceilings, stale-owner recovery, deterministic restart behavior. Run in isolation where resource measurement could be contaminated.

## 12. Runtime failure rule

The runtime certification root is read/execute/evidence only. On any load-bearing failure:

1. persist exact failure evidence;
2. mark the runtime group FAILED;
3. stop certification;
4. do not patch;
5. await a fresh authorized repair epoch.

## 13. Completion/non-claims

Static implementation completion does not promote maturity.

Runtime PASS does not by itself authorize M4, protected media, production export, provider use, or Gate promotion.

Any maturity change remains a separate evidence-based owner/controller ruling.
