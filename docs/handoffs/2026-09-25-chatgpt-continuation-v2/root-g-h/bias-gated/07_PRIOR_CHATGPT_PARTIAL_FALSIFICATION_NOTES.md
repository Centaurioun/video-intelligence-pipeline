# BIAS-GATED — Prior ChatGPT Partial Falsification Notes

DO NOT READ DURING PHASE 1.

These notes preserve the prior ChatGPT's incomplete review after receiving the Root-G and Root-H design reports. They are deliberately not a final ruling.

The fresh ChatGPT must independently reproduce or reject them after writing its own Phase-1 assessment.

## Root G — prior partial findings

### G-PRIOR-1 — Q1 contains an internal contradiction

The Root-G report says:

- exact decision.target_plan_revision == plan_revision is "always required";
- but later says a decision targeting revision 1 may authorize revision 2 as a carried-forward decision.

Those cannot both be true for the same newly supplied decision object in one build call.

Prior ChatGPT's tentative correction:
- a newly supplied decision used to construct revision N should target N exactly;
- older decisions may survive only through the prior-plan lineage if the revision model permits carrying them forward.

This was not fully adjudicated and must be independently checked against:
src/gate3/plan.py
src/vip_fvs/real_plan.py
human-decision contract
existing revision semantics.

### G-PRIOR-2 — D-PROV timebase "circularity" appears overstated

The Root-G report says no code path compares probe stream timebase with measured container media timescale and characterizes real_plan.py comparison as circular.

Prior ChatGPT found a materially different data flow:

src/vip_fvs/refinement_adapter.py:
- calls parse_iso_bmff_timing(source);
- builds Gate-3 PtsTable with TimeBase(1, measured["media_timescale"]);
- passes that table into Gate-3 refinement.

src/gate3/refinement.py:
- returned authoritative refinement record carries time_base derived from the PtsTable;
- binding validation also carries measured media_timescale.

src/vip_fvs/real_source_service.py:
- separately publishes summary timebase from ffprobe/probe timebase;
- currently checks authoritative interval/source/digest but does not appear to compare authoritative measured record timebase with the probe summary before publishing ReviewBundle.

src/vip_fvs/real_plan.py:
- loads the authoritative refinement artifact;
- compares record["time_base"] with summary["timebase"];
- therefore a probe-vs-container timebase mismatch should be detected at plan construction, not silently produce a valid plan.

Tentative implication:
- the actual D-PROV gap may be that real_source_service can publish an internally inconsistent review bundle that only fails later;
- Root G may need to compare the already-produced authoritative refinement record timebase against probe timebase before publishing;
- a second independent parse_iso_bmff_timing call inside Root G may be unnecessary duplicate measurement.

This must be independently verified before use.

### G-PRIOR-3 — packet-only PTS authority needs a more precise analysis

The service helper merges frame and packet PTS for candidate interval selection.

However refinement_adapter/Gate-3 independently remeasures the source bytes and binding eligibility requires endpoints to match the authoritative measured PTS table.

Therefore:
- a packet-only numeric tick not present in measured presentation PTS should fail downstream;
- a packet-sourced tick numerically equal to an actual measured presentation PTS can survive because the byte-measured authority independently confirms that coordinate.

Open question:
Does project authority require the service's pre-refinement selection itself to be frame-presentation-only, or is independent Gate-3 byte remeasurement sufficient to prevent packet evidence from becoming authority?

Do not assume either answer.

### G-PRIOR-4 — current owner-recorded ownership conflict remains binding

Root G correctly observed that historical Root-D lane files name only certain exact test paths.

But the 2026-09-25 additive root-expansion authority/task packet explicitly records a Root-D-vs-G tests/vip_fvs/** ownership conflict.

Prior ChatGPT treated the current owner-authorized expansion record as the controlling current governance layer.

Tentative result:
an exact-path owner amendment is still required before Root-G test writes, even if historical lane records were narrower.

Independently verify authority ordering.

## Root H — prior partial findings

### H-PRIOR-1 — absent new marker may not mean historical work was unauthorized

Root-H proposes a positive-proof rule in which missing implementation_authorized can cause B/C/E/F domains to be refused.

Potential problem:
some roots were historically owner-authorized under older authority shapes before the newer boolean existed.

A new verifier must not retroactively redefine truthful historical owner authorization merely because metadata schema evolved.

Fresh analysis should reconstruct:
- what exact artifact authorized B/C/D/E/F when they were launched;
- whether existing authority records can provide positive proof without adding a new boolean;
- whether additive normalization/amendment is needed.

### H-PRIOR-2 — named bootstrap ref plus pinned digest has a staleness tension

Root-H recommends:
- resolve a named bootstrap/admin ref locally;
- compare the manifest blob to a pinned digest.

But a named ref is intended to move when owner authority is amended, while a fixed digest intentionally does not.

If the ref moves legitimately:
- a fixed digest produces AUTHORITY_DIGEST_MISMATCH until verifier configuration/code also changes.

That may be desired fail-closed behavior, or it may recreate the stale-allowlist problem in another form.

Fresh analysis must define what exactly is pinned:
- authority schema?
- anchor record?
- current manifest snapshot?
- owner-selected admin commit supplied to verifier?
and how legitimate authority updates become visible without self-authorization.

### H-PRIOR-3 — AUTHORIZED_HISTORICAL may be unnecessary or contract-expanding

The proposed third verdict for terminal-root paths could be useful for provenance, but verify-workspace is fundamentally a pass/fail gate.

Questions:
- does a third verdict alter verifier contract unnecessarily?
- can historical-authorized paths simply count as authorized for existence while granting no current writer permission?
- is "authorization to exist in tracked main" distinct from "authorization to write now"?

Fresh analysis should separate those concepts.

### H-PRIOR-4 — embedded authorization table must remain projection only

Root-H says no new shared governance artifact is required but suggests a derived embedded table.

If the embedded table contains independently maintained authority facts, it recreates the stale hard-coded allowlist.

It is only safe if:
- mechanically derived from authority artifacts;
- no manually maintained path grants live in code;
- evidence identifies the exact authority preimage.

Fresh analysis should challenge whether embedding anything beyond parser/schema constants is necessary.

### H-PRIOR-5 — pre-portfolio vip_fvs authority gap is real owner/admin work

Root-H found current main files in src/vip_fvs/** that do not map cleanly to the newer portfolio authority records.

Do not let Root H self-authorize them.

Possible outcomes include:
- additive owner authority normalization;
- explicit historical integration-authority record;
- honest verifier failure until reconciliation.

The correct choice is owner/governance work, not a verifier implementation choice.

## Status of these notes

NOT FINAL.
NOT OWNER RULING.
NOT IMPLEMENTATION AUTHORITY.

They exist only so the fresh ChatGPT can compare its independent result against what the prior ChatGPT had begun to notice.
