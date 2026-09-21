# FVS ↔ Gate-3 assertion-level crosswalk

## Classification semantics

This crosswalk compares the newer canonical-main FVS evidence with the governing Gate-3 design/execution contract.

- `SATISFIES`: the FVS evidence directly fulfills the named assertion **for the bounded FVS run described here**.
- `PARTIALLY_INFORMS`: the evidence overlaps materially but covers only a subset, a different evidence profile, or a different certification identity.
- `DOES_NOT_SATISFY`: the evidence does not establish the named Gate-3 requirement.
- `NOT_APPLICABLE`: the executed FVS scenario does not exercise the requirement.

A `SATISFIES` row is **not** a Gate-3 promotion. Gate-3 candidate/run/suite identity and promotion authority remain separate.

## Architecture-level assertions

| Gate-3 assertion | FVS evidence | Class | Evidence discipline / consequence |
| --- | --- | --- | --- |
| Semantic/model retrieval must remain candidate evidence, not exact edit authority | `src/vip_fvs/refinement_adapter.py` projects retrieval as `MATCHED`, `semantic_seconds`, `binding_eligible=false`, then invokes Gate-3 validation/refinement | **SATISFIES** | FVS retrieval rank/score remains provenance; exact cut authority is re-measured |
| Exact edits use source-native PTS/timebase; no seconds × nominal FPS | Real-source FVS uses integer PTS `[35110,35120)`, stream 0, `1/600`; local preview trim uses source PTS | **SATISFIES** | `MEASURED` only for the named source/tool/run |
| Source bytes are immutable | v4 records identical source SHA/byte count before and after preview | **SATISFIES** | `MEASURED`; one bounded source/run |
| Human editorial decision precedes plan | owner `ACCEPT` is sealed before REAL plan; evidence class `EDITORIAL_INFERENCE` | **SATISFIES** | One decision only; does not constitute editorial QC |
| Technical QC and editorial QC are distinct | FVS TechnicalQC is explicit; its record leaves visual editorial suitability/audio unobserved | **SATISFIES** | Technical QC PASS cannot be upgraded to editorial QC |
| Production/export authority must not leak from preview | authorization/adapter/receipt require non-production scope and false production/export eligibility | **SATISFIES** | No production/export execution |
| Human screenshot / visual observation | repository reconciliation says an external screenshot, if referenced, is only `VISUALLY_OBSERVED`; no screenshot bytes are repository-attested | **DOES_NOT_SATISFY** | No repository-backed visual-QC claim |
| Audio observation | none | **DOES_NOT_SATISFY** | `AUDIO_OBSERVED` remains unavailable |
| Gate/maturity promotion | no promotion record; Gate-3 controller remains `M1_CONTRACTED` with M3 only evidence-supported | **DOES_NOT_SATISFY** | Owner/controller ruling remains separate |

## Canonical repair-register crosswalk

The FR identifiers are from `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`.

| ID | Gate-3 requirement | FVS overlap | Classification | Why this does / does not close the Gate-3 assertion |
| --- | --- | --- | --- | --- |
| FR-01 | Named-byte-bound C2 source authority | FVS re-hashes named bytes, calls Gate-3 `parse_iso_bmff_timing`, `refine`, and `is_binding_eligible`; v4 is source-digest and probe bound | **SATISFIES** | Directly demonstrates the requirement for the one bounded FVS refinement; not a Gate-3 certification/promotion record |
| FR-02 | Presentation-order source-frame, selected-stream, reorder safety | FVS binds stream 0 and source PTS; verifier is stream/timebase scoped | **PARTIALLY_INFORMS** | The real FVS path does not exercise the full source-frame ordinal/duplicate/reorder/edit-list matrix |
| FR-03 | Tail uncertainty/derivation | FVS verifier explicitly rejects terminal intervals with `STREAM_TAIL_NOT_SUPPORTED`; observed interval has a following measured PTS | **NOT_APPLICABLE** | The executed interval is not a stream-tail case; no tail closure is claimed |
| FR-04 | T10 mapping authority from verified round trip | REAL plan creates a digest-bound direct 1/1 source-PTS→timeline mapping; verifier checks interval/digests | **PARTIALLY_INFORMS** | FVS does not emit the full Gate-3 T10 sampled rendered mapping/residual attestation for this real preview |
| FR-05 | Constrained ingress + observation-group idempotency | FVS builds a Gate-3 candidate record and calls `gate3.ingress.validate_candidate` | **PARTIALLY_INFORMS** | Real run establishes the honest ingress path; it is not the complete Gate-3 M-8/idempotency adversarial campaign |
| FR-06 | Complete Gate-3 verifier attestation/provenance/self-check | FVS preview verifier is distinct from producer, re-reads source/output, re-derives sealed authority and rejects digest/stream/timebase/PTS mismatch | **PARTIALLY_INFORMS** | It uses the FVS `PreviewVerification` profile, not the frozen Gate-3 `verifier_attestation` + selected-candidate self-check package |
| FR-07 | Exact Gate-3 receipt candidate/run/suite/evidence binding | FVS preview receipt binds run/attempt, upstream lifecycle, plan/placement/mapping/auth, output bytes, verifier and QC | **PARTIALLY_INFORMS** | FVS receipt intentionally forbids Gate-3/M3/synthetic claims and does not derive Gate-3 selected-candidate suite completeness |
| FR-08 | Gate-3 run-manifest identity/digest inventory/durability | FVS has run/attempt identities and sealed artifacts | **DOES_NOT_SATISFY** | It does not substitute for the Gate-3 authoritative run manifest/module inventory/fresh-process package |
| FR-09 | Gate-3 resource consistency/whole-suite timing/lease/restart | FVS enforces timeout/output-size bounds, private staging cleanup, collision refusal and immutable publication | **PARTIALLY_INFORMS** | No Gate-3 whole-suite wall clock, heavy lease, stale-owner recovery, or RT-04 restart campaign is established |
| FR-10 | Normative Gate-3 Appendix-A schema/conformance set | FVS has separate `schemas/vip_fvs/**` and consumes some Gate-3 records | **DOES_NOT_SATISFY** | FVS schemas are not a replacement certification of the full Gate-3 normative schema set |
| FR-11 | Immutable/versioned plan chain and exact cross-links | FVS seals human ACCEPT → Gate-3 `EditPlanRevision` → placement/mapping with exact digest pins and false export eligibility | **PARTIALLY_INFORMS** | Strong evidence for one immutable revision and cross-links; no multi-revision/supersession campaign is exercised |
| FR-12 | Typed Match comparability | No post-refinement Match-comparability case is used by the real preview | **NOT_APPLICABLE** | No evidence added for this requirement |
| FR-13 | No-overlap construction invariant | FVS REAL plan contains one placement | **NOT_APPLICABLE** | A one-placement plan cannot challenge the same-track overlap invariant |
| FR-14 | Complete technical-QC verifier coverage | FVS TechnicalQC requires FVS verifier PASS, independence, one output stream, measured timing and non-production scope | **PARTIALLY_INFORMS** | Strong FVS technical-QC evidence, but not the Gate-3 FR-14 consumed-support/verifier-attestation profile |
| FR-15 | Rendered-output mapping, reverse round trip, full Task-36 chain | FVS produces and re-probes actual local preview bytes and binds plan/mapping digests | **PARTIALLY_INFORMS** | `PreviewArtifact.mapping_state` remains `NOT_OBSERVED`; no Gate-3 rendered-output mapping + reverse-resolution chain is established by v4 |

## Runtime-matrix crosswalk

| Runtime group | FVS contribution | Class | Remaining Gate-3 boundary |
| --- | --- | --- | --- |
| RT-01 source timing/local-tool agreement | One real source, selected stream/timebase/PTS, local FFmpeg/ffprobe technical evidence | **PARTIALLY_INFORMS** | Does not execute the required CFR/VFR/rational/non-zero-origin/duplicate/reorder/edit-list/multitrack synthetic matrix under Gate-3 certification identity |
| RT-02 adversarial authority attacks | Mainline FVS contains extensive malformed-digest, wrong-root, wrong-stream, timing, receipt and authority adversarial tests; historical certifiers recorded them green | **PARTIALLY_INFORMS** | Not the exact Gate-3 RT-02 attack matrix against the frozen selected SHA |
| RT-03 full synthetic Task-35/36 chain | FVS real chain spans retrieval → Gate-3 refinement → human ACCEPT → REAL plan → preview → FVS verifier → TechnicalQC → receipt | **PARTIALLY_INFORMS** | Different render/mapping/reverse/verifier/receipt profile; no Gate-3 Task-36 promotion consequence |
| RT-04 durability/resource/restart | FVS has sealed receipt revalidation, output-root containment, non-overwrite publication and generated-media lifecycle tests | **PARTIALLY_INFORMS** | Does not establish Gate-3 whole-suite resource ceilings, lease recovery or restart/idempotency campaign |

## Net effect

### Closed at the FVS assertion level

- local semantic retrieval can remain non-binding until deterministic refinement;
- one real source interval is source-native and measured;
- one real human ACCEPT is durably represented as `EDITORIAL_INFERENCE`;
- one REAL plan is pinned to that accepted refinement;
- one local real non-production preview is measured and source-immutable;
- FVS verifier/QC/receipt success is durably recorded and revalidated;
- production/export authority remains false.

### Not closed for Gate 3

- no Gate-3 maturity promotion;
- no protected/archive-media Gate-3 validation;
- no Gate-3 real editorial-QC evidence;
- no repository-attested visual or audio evidence;
- no production renderer/export authorization;
- no archive-wide claim;
- no replacement for the Gate-3 selected-candidate run/suite/receipt identity;
- no repair of historical F-1–F-5.
