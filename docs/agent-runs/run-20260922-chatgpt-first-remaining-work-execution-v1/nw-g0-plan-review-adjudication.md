# NW-G0-PLAN — Three-Reviewer Adjudication and Correction Freeze

**Status:** PLAN NEEDS ONE BOUNDED CORRECTION GENERATION  
**Author candidate:** `chatgpt/gate0-plan-revision-v1@1cf72c581286f3555a45b0ec2deda597d030ee42`  
**Frozen plan blob:** `95b0b9361807e5921c9b45a6b1bfd82cbd687ea7`  
**Gate-0 authority base:** `controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc`

## Independent review heads

- R1 spec/blocker/traceability: `review/nw-g0-plan-spec-v1@1eb09188b740a509599b97562429703977e47d93`
- R2 executability/TDD/interfaces: `review/nw-g0-plan-executability-v1@9aa4c3f6be2e2b9244c1021207ca6679d014e9f8`
- R3 authority/safety/environment: `review/nw-g0-plan-authority-v1@540f135f6b79dfe03dd866a57d0b02531334f526`

All three independently returned NEEDS_WORK. No reviewer authorized implementation or runtime execution.

## Adjudication

The 32 reviewer finding IDs are not 32 independent architecture failures. They collapse into ten load-bearing correction families. Current repository evidence supports handling all ten inside the existing certified Revision-7 design. No new design or owner architecture ruling is presently required.

### C1 — pre-N1 authority / generation identity
Covers: R1-B01.

The plan-local D2 choice incorrectly anchors generation ordinal to S7, which does not exist when the verifier-derived authority tuple must be frozen. Correct against Revision-7's current-evaluation-point semantics; remove caller/S7-selected ancestry.

### C2 — capture/envelope semantics
Covers: R1-B05, R2-B05.

P3b must include unique effective-root resolution plus declared-root/provenance-token coherence. P24 must reuse/execute governing C² rev-6/rev-9 envelope acceptance semantics, not presence checks.

### C3 — seal/build/N4a→N4b→N5 chain
Covers: R1-B02, R1-B03, R1-B08, R2-B02, R2-B03, R2-B04, R2-B12, R3-BUILD-01.

The corrected plan must define one verifier-owned handoff: verifier-issued destination → bounded build/sign handoff → N4b re-read/projection/seal B → post-N4b N5 extraction bound to B. P5a must prove parent/exact-additions/bytes; P5b must prove S10 forward identity home; P11 must bind bundle id and signing policy; forged marker/path handoff must fail.

### C4 — immutable B1 / S11 application record
Covers: R3-B1-01, part of R2-B08.

P7 must bind the normative B1 constant internally, not expose a retargetable expected digest. S11 must contain the required B1 application record and measured digest.

### C5 — privacy/projection semantic typing
Covers: R1-B07, R3-PRIV-01, R3-V18-01, plus Task-7 test defects in R1-B09/R2-B01.

Keep semantic forbidden classes authoritative; do not narrow them to a closed regex vocabulary. Use typed scan surfaces; opaque binary members are not UTF-8 privacy text. V-18 Class B must operate over declared field semantics/source/purpose/consumer, not token names alone. Repair unreachable Task-7 tests without widening the projection schema.

### C6 — exact reference closure P19
Covers: R1-B12.

Model all four Revision-7 §9.4 reference classes exactly. PATH_REFERENCE requires path existence plus blob comparison; authority design reference uses the exact six-field tuple with no substitute generic field.

### C7 — retention closure P20
Covers: R1-B04, R2-B06, R2-B07.

Derive the complete generation recorded-value domain from S8/S9/S11/S12/S10; do not accept caller-selected subsets. Keep -4/-6 outside P20. Mode A must satisfy the applicable retained-object arm including reachability. Mode B must derive from validated P12/seal evidence plus the retained measurement record. Repair the invalid test constructor.

### C8 — P25 tracked-ledger / privacy closure
Covers: R1-B06, R2-B09, R3-PRIV-02.

Assign one verifier/repository-derived tracked run-ledger identity, make it mandatory for P25, fail closed when absent/unresolvable, scan it in the typed domain, and record S13 forward-only as required.

### C9 — Tier-1 / row-21 / S11 verifier ownership
Covers: R1-B10, R2-B08, R2-B10, R2-B11, R3-EVID-01.

Production gate results must come from named verifier-owned machine checks, never caller-authored SATISFIED tuples. S11 must carry tier1_gate_state. Row 21 must be rederived from retained B/S13 evidence and be required for final Tier-1 gate truth. Synthetic/private injection may test pure aggregation only and must not drive production stage entry or tracked gate evidence.

### C10 — structural orchestration / N7 / CLI / TDD reachability
Covers: R1-B11, R2-B01, R2-B02, R2-B07, R2-B13, R3-AUTH-01, and remaining cross-task consequences.

Bind load-bearing EvidenceDagRun operations to governed stage/substage state. N7 package work must require internally derived Tier-1 reassertion plus P19/P20/P21. CLI read-only commands must have deterministic retained-evidence loading. Repair all statically unreachable GREEN tests. Remove contradictory Task-16 wording: the plan authorizes no actual build/sign execution; implementation authorization permits implementation/shim/static verification only, while actual build/sign remains later owner-gated runtime.

## Preserved independent PASS findings

Do not regress these:
- PB-1 recursive Git trees;
- 29-predicate cardinality/bijection framework as a counting/coverage surface;
- repaired synthetic CodeDirectory basic offsets/widths;
- content-SHA256 vs Git-object-id separation;
- P21 MDRT/additivity logic;
- Task/file/commit ownership;
- nominal 117-test arithmetic;
- real signer is unreachable from planned unit tests through literal/ambient codesign;
- BUILD_ROOT under set -u;
- no provider/model/live Stage-B/protected-media command;
- whole signed app remains unretained;
- Requirements/CMS bytes remain elided;
- -4/-6 remain all-zero structural state outside P20;
- no destructive Git/canonical-main/spec/ruling mutation.

## Correction policy

Return to the same NW-G0-PLAN author and its owned branch. One bounded correction generation may revise the single canonical plan path plus its author-run package.

The author must consume all three raw reviews, not this adjudication alone.

If a correction genuinely requires Revision-7 widening, STOP that item at `BLOCKED_ARCHITECTURE_OR_AUTHORITY`; do not improvise.

After correction, freeze one new exact plan blob. The same R1/R2/R3 reviewers receive targeted re-reviews of the delta and their own findings. Owner plan review remains blocked until the targeted reviews close all material findings.

Implementation remains unauthorized.
