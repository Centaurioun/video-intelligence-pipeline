# Independent Review — H3-E04 Preview Prebuild Audit

**Lane:** `H3-E04-PREVIEW-RENDER-SCOPED-LOCATOR-PREBUILD-AUDIT/REVIEW-001`

**Base:** `0f5b2c22965870578a4f57bd5fdcf84569c07a89`

**Reviewer:** GPT-6 Luna Medium, read-only

**Verdict:** Accept after minor revisions; revisions applied below.

## Strengths

- Correctly identifies the mutable source path being hashed separately and then reopened by both ffprobe and ffmpeg, leaving a mutate-and-restore race (`src/vip_fvs/local_preview.py:354-364, 394-402, 430-432`).
- Correctly limits `CORE_SUCCESSOR_NEEDED` to the scoped locator consumed-byte binding requirement, which is absent from the frozen E04 core's current before/after hash wording.
- Covers source timing, plan/source/tool digest checks, timeline/audio future oracles, output structure, and the unresolved H3-E03 hard dependency.
- Honors read-only scope; no media tools or tests were run.

## Issues and resolutions

1. **Core successor scope was too broad.** The initial draft listed authorization lineage and bounded subprocess capture as possible core deltas. The frozen core already requires sealed review/decision lineage and bounded timeout/output bytes. These are product implementation repairs. The final audit narrows the successor-core delta to consumed-byte binding only.
2. **Scope-oracle status needed clarity.** The initial `PARTIAL_CURRENT_ORACLE` label obscured that the existing single-placement path rejects non-preview authorization and production/export grants. The oracle map now records the current baseline as present and says to preserve it in the generalized path.

## Declined to judge

- Runtime correctness on media fixtures: out of scope because this audit explicitly forbids ffmpeg execution; source and test code were inspected statically.
- Actual mutation race reproduction: out of scope for this read-only prebuild audit; the race conclusion is based on the observed hash/path/reopen ordering.

## Assessment

**Ready to merge?** With the minor audit wording corrections applied.

The scoped contract requires a narrowly bounded successor-core clarification, while other identified gaps are already covered by the frozen E04 core and must be repaired during its future product implementation.
