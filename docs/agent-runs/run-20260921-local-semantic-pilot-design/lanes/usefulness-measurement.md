# Usefulness Measurement Lane Memo

## Identity and preflight

- run/lane: `run-20260921-local-semantic-pilot-design/usefulness-measurement`
- model/reasoning: VERIFIED EFFECTIVE `gpt-5.6-luna` / `medium`
- repository_root: `/Users/yusuf/Repos/vip-lane-usefulness-measurement`
- worktree_path: `/Users/yusuf/Repos/vip-lane-usefulness-measurement`
- branch: `agent/run-20260921-local-semantic-pilot-design/usefulness-measurement`
- base_sha: `f33080d6562b8d7ff0a3e72c712a8e7379d056ff`
- head_sha at preflight: `f33080d6562b8d7ff0a3e72c712a8e7379d056ff`
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/agent-runs/run-20260921-local-semantic-pilot-design/lanes/usefulness-measurement.md`

## Scope

Design a compact pilot-quality evaluation from historical spike evidence only. This memo does not select a model, define Gate-1 acceptance, claim exact temporal accuracy, or authorize a new real-media run.

## Evidence inspected

- `docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md`
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-real-media-and-320k-scale-reconciliation.md`
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-terminal-implementation.md`
- `docs/agent-runs/run-20260921-local-semantic-pilot-design/TASK_PACKET.md`
- `docs/INDEX.md`

Historical spike facts relevant to this lane:

- Seven fixed English queries were run unchanged; rough human-observed anchors were approximately Q1 3 s, Q2 57 s, Q3 134 s, Q4 157 s, Q5 174 s, Q6 204 s, and Q7 220 s.
- The corrected spike classified results as 5 `STRONG`, 2 `USEFUL`, 0 `WEAK`, 0 `MISS`. Q3/Q4 were useful because the anchor-nearest sample was Top-2 while a nearby same-scene result was Top-1.
- A later persistent-index reconciliation used a more permissive scene rubric and reported 7 `STRONG`; it explicitly says this is not a model-quality improvement and must not replace the earlier classification.
- Historical evidence explicitly disclaims held-out queries, multi-video recall, false-positive corpus, archive-scale validation, and exact edit-boundary claims.
- Synthetic red/blue retrieval establishes plumbing/orchestration only, not semantic quality.

No media, model, runtime, network, or provider operation was performed in this lane.

## Proposed compact pilot evaluation

### Fixed query set

Retain the seven spike queries verbatim for continuity:

1. `two young women taking a selfie inside a shopping mall`
2. `a line of ballet students standing in a dance studio`
3. `a group of dancers rehearsing together in front of mirrors`
4. `a male dance instructor leading a group dance rehearsal`
5. `three women taking a selfie outdoors in front of a historic castle and fountain`
6. `a large Gothic cathedral in a city square`
7. `a poster showing a male ballet dancer leaping through the air`

The pilot report should store query text, query-set version, generation identity, and result rows. Query wording must not be rewritten after seeing results. If a future pilot input cannot support these concepts, report `NOT_OBSERVED` or use a separately versioned query set; do not silently substitute queries.

### Human anchors and labels

For each query, an evaluator may record one or more rough scene anchors before inspecting ranked results. Anchors are approximate editorial observations in source-time coordinates, not measured PTS boundaries and not cut points. They are evaluation metadata only.

Evaluate Top-K (suggested K=5) against the anchor and visible scene content using a short label rubric:

- `STRONG`: at least one ranked candidate is clearly the requested scene/content and is close enough to be immediately useful for a human review; it need not be the exact anchor frame.
- `USEFUL`: requested content is present in the ranked set or a nearby same-scene result is evident, but the best candidate needs human inspection, a wider temporal search, or refinement.
- `WEAK`: related visual material or a plausible false positive appears, but the requested scene is not confidently surfaced.
- `MISS`: no candidate is relevant enough to guide review.
- `NOT_OBSERVED`: source/query/anchor or candidate inspection was unavailable; do not collapse missing observation into a miss.

Record rank of the best clearly relevant candidate and rank of the anchor-nearest candidate when distinguishable. Do not convert seconds into frames, infer boundaries from nominal FPS, or score a result solely by cosine magnitude. Candidate semantic timestamps remain retrieval evidence; the existing source-native measured-PTS refinement owns temporal precision.

### Useful aggregate evidence

Report counts and query-level rows rather than a single opaque score. A compact summary can include:

- observed-query denominator and counts of `STRONG`, `USEFUL`, `WEAK`, `MISS`, `NOT_OBSERVED`;
- `actionable-hit rate = (STRONG + USEFUL) / observed queries`;
- Top-1 and Top-5 relevant-hit counts, with ties and anchor-nearest rank retained;
- qualitative failure notes (wrong scene, nearby same scene, generic visual match, absent content);
- whether the result was handed to measured source-native refinement and whether refinement produced a valid candidate artifact.

Do not call this recall, precision, mAP, benchmark accuracy, or a Gate-1 score. The sample is intentionally small and scene-known. It is a pilot usefulness check and regression signal.

### Transparent synthetic/fake baseline

Keep a deterministic fake/synthetic baseline for plumbing regression only. The existing red/blue synthetic fixtures can answer whether index generation, query, ranking, provenance, and FVS handoff remain connected. Baseline reports must be explicitly marked `SYNTHETIC_PLUMBING_ONLY`; they cannot be compared numerically with real semantic quality labels. If useful, add a deliberately weak deterministic baseline (for example, fixed ordering or metadata-token match) only to demonstrate that the real path is not being credited for fixture construction; do not present it as a model competitor.

## Proceed criteria (pilot scope, not Gate-1)

Proceed to the next implementation slice when all of the following are true:

1. The fixed query set and query-set version are persisted with every report.
2. Each observed result has source identity, generation/model-space identity, candidate rank, semantic timestamp domain, and evidence label.
3. The synthetic baseline passes its existing plumbing/provenance checks and remains visibly separate from real-quality observations.
4. For an explicitly authorized developer-local pilot, at least 5 of 7 queries are `STRONG` or `USEFUL`, with no more than 1 `MISS`, and every non-strong result has a recorded explanation. This is a pragmatic proceed signal, not a claim of generalization or model superiority.
5. No result is represented as an exact edit boundary; successful candidates continue through the existing measured-PTS refinement and explicit editorial decision path.
6. Performance is reported as diagnostic stage timings (cold load, decode/sample, image embedding, query embedding, search, total RTF), but no threshold is promoted to Gate-2 or production SLA.

If fewer than 5 actionable hits occur, or if failures indicate preprocessing/model-space regressions, stop for diagnosis and preserve the report; do not compensate by rewriting queries, changing labels, selecting a new model, or broadening media authorization. A future rerun may use a fresh owner-authorized input and a versioned query set.

## Reconsideration triggers and non-claims

- The earlier 5/2/0/0 classification is historical evidence only; the later 7/0/0/0 rubric is retained as a documented rubric difference, not an improvement.
- No result supports an exact cut, frame, or edit-boundary claim.
- One known video does not establish cross-video generalization, archive-wide quality, false-positive rates, or Gate-1 winner selection.
- Absolute cosine values are diagnostic only; no fixed similarity threshold is proposed.
- Query-set leakage is a known limitation: anchors were selected from known visible scenes. A later study may add held-out queries or additional authorized media, but that is outside this pilot design.
- If human labels disagree, preserve both observations and adjudication rationale; do not silently overwrite the raw label.

## Commands/checks run

- Read-only `sed`/`rg` inspection of the paths listed above.
- Verified isolated branch and exact base SHA before writing.
- No model loading, media decode, network request, package installation, or product-code modification.

## Candidate changes

Only this lane memo is changed. It is intended for main-agent synthesis into the design spec; no product implementation is proposed here.

## Verdict

`COMPLETE`: use the historical seven-query set, rough anchors, explicit STRONG/USEFUL/WEAK/MISS/NOT_OBSERVED labels, query-level provenance, and a pragmatic 5/7 actionable proceed signal as a small pilot regression check. Keep synthetic baseline visibly separate and preserve the no-exact-boundary/no-Gate-1-competition boundary.

