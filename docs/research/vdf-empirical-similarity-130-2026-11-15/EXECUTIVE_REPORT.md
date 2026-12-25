# VIDEO INTELLIGENCE PIPELINE — VDF 130-VIDEO EMPIRICAL SIMILARITY & VISUAL EVIDENCE REPORT

**Execution date:** 2026-11-15  
**Repository package:** private research branch; no product source changes  
**Source corpus:** 130 MP4 files, 3,105,175,664 bytes, 6,466.177328 seconds (107.7696 minutes), HEVC; 130 unique SHA-256 digests. This matches the prior published aggregate count/bytes/duration; no public per-file historical digest crosswalk existed for one-to-one identity comparison.

## Decision

VDF is a useful offline visual/audio-neighbor discovery tool for this corpus, but the CLI exports groups rather than a complete pairwise score matrix. Lower classic thresholds cause a sharp group-membership surge; the 100% duration tolerance admits the full candidate set and changes clustering. DINOv2 finds a few groups, audio partial mode groups many files together, and visual partial mode reports approximate offsets. These are candidates for human review, not semantic relevance labels. **Do not implement or promote a VIP similarity index from this experiment alone.** Keep SigLIP semantic ranking and VDF relation evidence separate. The next step is a small, blinded human review of high-threshold AI / partial candidates and selected low-threshold classic/audio groups, followed by a labeled comparison against SigLIP.

## Execution and provenance

- VDF CLI `4.1.1+21ec967e2e108bb9a2f09f937be000fb1e2c3615`, arm64, SHA-256 `ffb77db8576e852bc965a8f89b8dc0969aed2dee84713d957db43cb8533ef1ba`; macOS Darwin 27 arm64 version/help execution succeeded. Code signature verification passed for an ad-hoc signature; no Team ID.
- Installed VDF version commit is an ancestor of current upstream `4ab0e821e941acebffefcc18484e9e1ca406e6cb`; upstream is six commits ahead. Measurements use the installed binary.
- FFmpeg/FFprobe 9.0.2. Machine preflight: 15 logical CPUs, 25,769,869,312 bytes RAM, ~210 GiB disk available. Peak RAM was not measured.
- Official VDF model `dinov2-small-int8.onnx`, SHA-256 `3afdc8bc63b50558d6e5770f5b799bb82455c2311183a2de43803f343a29d917`, 24,451,943 bytes. ONNX Runtime 1.23.2, arm64 macOS release; observed library SHA-256 `d306d2bc768540766c7ed8a1e0ff05d2870c77a934ebeee4a7bafa1b732ef299` (35,138,784 bytes each). Download URLs and checksums are in `preflight/binary-identities.json`; binaries remain private-local. Actual selected execution provider/backend is `NOT_OBSERVED`.
- One cached multi-frame classic scan fed all grayscale/pHash/combined thresholds; distinct caches were used for 1-frame sensitivity, audio, AI full and AI partial modes. All complete scans returned exit code 0. Recorded elapsed times: classic 7-sample 51.83 s; 1-sample 9.14 s; AI full 82.93 s; audio 79.84 s; AI partial 74.07 s.
- The run registry contains 117 comparison attempts: 114 valid native JSON/CSV/text exports across 38 logical result configurations, plus misdirected G format attempts and a recorded audio settings divergence. The separate full standard classic threshold matrix covers 84 native exports (4 profiles × 7 thresholds × 3 formats), all exit 0. See `data/complete-run-registry.json`, `data/exclusions.csv`, ; raw logs remain local-only.

## Classic threshold results

Each cell is `groups / distinct sources in groups`. Group membership is not a pairwise edge list.

| Threshold | Grayscale | pHash | Combined | Combined, relaxed duration |
|---|---:|---:|---:|---:|
| T100 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| T098 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| T096 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| T095 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| T090 | 3 / 6 | 0 / 0 | 3 / 6 | 3 / 7 |
| T085 | 17 / 43 | 0 / 0 | 17 / 43 | 18 / 64 |
| T080 | 21 / 107 | 0 / 0 | 21 / 107 | 12 / 116 |

No classical matches were reported at 100%, 98%, 96%, or 95%. At 90%, grayscale/combined found three two-item groups. At 85%, they found 17 groups containing 43 sources. At 80%, 21 groups contained 107 sources. Membership rose 2.49× from 85% to 80%; group-derived co-membership pair incidences rose 39→713, mostly because clusters grew. They must not be called 713 measured matches.

pHash reported zero groups through 80%. Combined group memberships equal grayscale throughout the standard matrix, and the combined output flags grayscale matches. Thus no pHash-only or combined-only detection was observed. That is a result for this build, settings, corpus and sampling strategy; it does not prove pHash cannot help on other material.

### AI full-video matching

| AI threshold | Groups | Distinct sources | Item memberships |
|---|---:|---:|---:|
| AI98 | 0 | 0 | 0 |
| AI94 | 0 | 0 | 0 |
| AI90 | 1 | 2 | 2 |
| AI85 | 2 | 4 | 4 |
| AI80 | 2 | 4 | 4 |

At 90%, two items in one group each carried 93.77784; at 85%, one additional two-item group carried 87.57518. `--percent=100` held classic matching to baseline while the AI-specific threshold changed. These are VDF scores, not calibrated probabilities or universally reported pair scores.

### Duration tolerance

The installed code applies the maximum configured item tolerance. The 20% setting makes **1,107/8,385** possible pairs duration-eligible. At 100%, **8,385/8,385** are eligible. For positive-duration media this relaxation admits all pairs. Relative to standard combined matching, relaxed group/membership counts were 3/7 at 90%, 18/64 at 85%, and 12/116 at 80%. At 80%, fewer groups contain more sources: group counts are not monotonic and grouping is not direct pair evidence. This is a broad candidate-discovery mode, not a suitable unqualified production acceptance rule.

### Audio and visual partial matching

- Audio with VDF visual confirmation enabled: six groups / 19 item memberships. This is VDF's one-frame verification gate, not human validation.
- A settings-only attempt intended as audio-only was overridden by CLI default `--partial-clip-require-visual=true`; six groups / 19 memberships therefore remain classified as a configuration divergence.
- A valid audio-only compare used explicit `--partial-clip-require-visual=false`: one group / 18 memberships. Item outputs carry partial-clip offsets in approximate seconds. This broad group likely reflects shared audio and is visually heterogeneous in midpoint context; it is not 153 observed pairwise matches.
- AI visual partial matching at hit threshold 89 returned four groups / ten memberships; item flags include `PartialClip, AiMatched`, with approximate offsets (examples include 25 seconds, 1:40, 2:07, and 2:51). The progress counter showed 127 candidates after the 130-file base scan; exact three exclusions and reasons were `NOT_OBSERVED`.

### Sampling and complete pair coverage

At combined T096, the 1-sample and 7-sample runs both produced zero groups. One operating point cannot establish that multi-frame sampling reduces false matches. The scan itself took 9.14 seconds with one sample and 51.83 seconds with seven. Cached classic/full-AI comparisons had a 0.02-second median per export. Audio comparisons with visual confirmation had a 40.07-second median (0.02–43.14 s); explicit audio-only comparisons had a 0.02-second median. These local cache timings are not scan costs or throughput guarantees.

There are exactly **8,385** unordered source pairs. The pair ledger contains all of them and records duration eligibility, run-specific group co-membership, and explicit `NOT_REPORTED` statuses for pairwise execution, decisions and scores when the CLI does not expose them. It does not manufacture zero scores for absent outputs. Pairwise group-derived co-membership totals are separately labeled and never described as direct match edges.

## Visual evidence

Some published context frames show identifiable people. They remain in this private package under the owner’s explicit authorization; access and redistribution limits are documented in `VISUAL_PRIVACY_AND_ACCESS.md`. Public source IDs derive from digest prefixes and the inventory includes full SHA-256 fingerprints, which permit known-file linkage; the path crosswalk remains local-only.

- Nine readable corpus overview sheets represent all 130 sources.
- 122 deduplicated group sheets link reported groups to source IDs and all applicable runs/thresholds. **102** low-threshold classic group sheets are indexed as human-review candidates; none is adjudicated.
- Each image uses an independently decoded FFmpeg context frame, tagged with source pseudonym and observed PTS time; these are not VDF thumbnails or asserted internal comparison frames. No VDF-native images were emitted in CLI JSON for these runs.
- A limited manual review of all nine overview sheets and representative group sheets found the images readable and exposed visually heterogeneous group contexts; it did not adjudicate every match or interval. See `analysis/VISUAL_REVIEW.md` and `visuals/metadata/visual-index.json`.

## VIP implications

Current VIP already has local SigLIP image embeddings associated with sampled frames and semantic retrieval. VDF adds distinct evidence types: classic visual-frame similarity, DINOv2 full-video matches, and audio/visual partial-clip groups with approximate offsets. No current measurement says these improve semantic query relevance. A versioned evidence table is feasible as a future proposal, but it must preserve source SHA IDs, method/build/config, run identity, threshold, and offset type, and store only explicit relationships. Keep method scores separate; no cosine/percentage blending. Full option assessment is in `analysis/VIP_DUAL_INDEX_FEASIBILITY.md`.

## Scale scenario

400 hours is about 222.7× this 107.77-minute corpus. Pure linear planning scenarios from observed scans are ~3.2 hours for seven-sample classic, ~34 minutes for one-sample classic, ~5.1 hours for AI full, ~4.9 hours for audio, and ~4.6 hours for AI partial. These are simple duration multiplications, not measurements or capacity guarantees; decode contention, camera formats, storage, cache warming, model runtime and memory may change scaling. The appropriate follow-up is a representative bounded pilot, not a full archive scan.

## Final recommendation

Keep VDF as an offline research/editorial candidate generator. Do not port the algorithms or change VIP code. Human-review a small set of AI full/partial, audio-only and classic 85/80 candidates, label relevance and visual distinctness, then compare those labels against current SigLIP retrieval. Any future relation index needs its own versioned contract and approval.

## Files and limitations

See `README.md`, `data/`, `configs/`, `visuals/`, `analysis/`, `preflight/`, and checksums. A PDF was not generated because a local PDF engine was unavailable. The package includes 13 tests for parsers, path pseudonymization, malformed/missing fields and pair coverage. Remaining `NOT_OBSERVED` items and manual-review limits are in `analysis/LIMITATIONS.md`.
