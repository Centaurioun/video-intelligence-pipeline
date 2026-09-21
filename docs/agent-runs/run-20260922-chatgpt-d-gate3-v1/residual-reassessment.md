# Gate-3 residual reassessment against newer FVS evidence

## Method

Residual identifiers are taken from the current Gate-3 controller state and the accepted functional reconciliation.

A residual is not closed because a newer subsystem demonstrates a better pattern. Closure requires either:

1. the same affected assertion/code path to be repaired and verified; or
2. governing authority to explicitly supersede that path/requirement.

The current-main blob comparison proves that the principal F-1–F-5 implementation files are byte-identical to the accepted functional code at `1eddef9e...`.

## F-1 through F-7

| ID | Historical finding | New FVS overlap | Current status | Ruling |
| --- | --- | --- | --- | --- |
| F-1 | Functional harness exit gate does not consume `verification_verdict`; it gates on check presence + attestation AGREE | FVS success receipt requires verifier PASS and TechnicalQC PASS; preview verification is fail-closed | **UNCHANGED** | `functional_prototype.py` blob is unchanged. Stronger FVS orchestration does not repair the historical harness |
| F-2 | Decodable Gate-3 prototype MP4 is digest-staged but not semantically bound to its mapping/QC chain | FVS preview output bytes are bound to plan/placement/mapping/auth digests and success receipt revalidation | **PARTIALLY_INFORMED, residual UNCHANGED** | FVS closes its own preview-artifact binding, but Gate-3 prototype media still has the original envelope-vs-media semantic split; FVS `mapping_state` is also `NOT_OBSERVED` |
| F-3 | Gate-3 prototype feeds literal `PASS` QC check labels | FVS TechnicalQC derives status from independent preview verification/output measurements | **PARTIALLY_INFORMED, residual UNCHANGED** | `functional_prototype.py` and `qc.py` blobs are unchanged; FVS provides a better separate profile, not a repair |
| F-4 | Gate-3 chain lease records implausible ~6e-05 s wall clock because lease wraps a near-no-op | FVS preview records timeout/output limits and lifecycle behavior, not the Gate-3 suite lease timing | **UNCHANGED** | `lease.py` and harness usage are unchanged; no new credible Gate-3 whole-chain wall-clock measurement |
| F-5 | `render_adapter.py` contradiction precheck is inclusive and per-segment cross-product | FVS preview uses a different adapter and does not execute this precheck | **UNCHANGED** | `render_adapter.py` blob is unchanged; current main still contains the inclusive precheck while actual resolution is half-open |
| F-6 | Historical handoff digest/provenance documentation defect | No material FVS overlap | **CLOSED / CORRECTED HISTORICALLY** | Controller state already marks it corrected; do not reopen |
| F-7 | No local owner “functional-prototype completion brief” was found; finish line came from execution contract + handoff | Current owner approved the 2026-09-22 Lane-D preparation plan/design | **UNCHANGED as historical provenance gap** | The new portfolio authorization governs this lane; it is not a retroactive 2026-09-15 functional-prototype brief |

## Additional state boundaries affected by FVS

### Generic real-source evidence

Historical Gate-3 state says real-media validation was not observed in the Gate-3 functional epoch. The newer FVS milestone **does add real-source evidence**:

- one bounded local real source;
- Gate-3-backed deterministic source refinement;
- one real human ACCEPT;
- one REAL plan;
- one non-production real preview with technical verifier/QC/receipt PASS.

This is **PARTIALLY_INFORMING evidence for the broader Gate-3 real-outcome frontier**, not a Gate-3 real/protected-media campaign. The Gate-3 controller's formal maturity/promotion state therefore remains unchanged until an authorized reconciliation/promotion ruling says otherwise.

### Protected/archive media

**UNCHANGED / NOT_OBSERVED.** No protected/archive source was authorized or executed by this lane or by the evidence used here.

### Real human editorial QC

**UNCHANGED / NOT_OBSERVED.** The human ACCEPT is an editorial decision (`EDITORIAL_INFERENCE`) before the plan. It is not visual/editorial QC of the rendered preview.

### Visual/audio evidence

- Preview screenshot: repository only records that an externally referenced screenshot would be `VISUALLY_OBSERVED`; no screenshot bytes are repository-attested here.
- Audio: `AUDIO_OBSERVED` is not present.

### Production/export

**UNCHANGED / unauthorized.** FVS explicitly carries `production_eligible=false` and `export_eligible=false`.

## Repair decision for this lane

No behavior-changing repair is performed.

Reason: the user authorized preparation, crosswalk, residual reassessment and safe candidate work where behavior is already authorized, but instructed not to reopen unrelated deferred work. F-1–F-5 remain historical residuals whose implementation repair would be a distinct repair epoch. The newer FVS path does not create an honest basis to smuggle those repairs into this preparation branch.

Accordingly TDD was loaded as required by Superpowers but no behavior-changing patch was triggered.
