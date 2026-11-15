# Codex Execution Brief — VDF 130-Video Empirical Similarity and Visual Evidence

**Status:** OWNER-AUTHORIZED EXPERIMENT DESIGN; actual local execution **NOT_OBSERVED** at this handoff.
**Prepared:** 2026-11-15. **Related continuity:** [ChatGPT handoff](2026-11-15_CHATGPT_HANDOFF_POST_ALPHA_VDF_CONTINUITY.md).
**Canonical repository:** https://github.com/Centaurioun/video-intelligence-pipeline (private).
**Experiment scope:** local, non-destructive empirical exploration with full shareable data and derived visual comparisons. No VIP application-source changes or Gate promotions.

## 1. Owner's practical hypothesis

The Owner used Video Duplicate Finder previously for thousands of clips, with manual similarity settings at and below roughly 85%; below 85% many apparent false/irrelevant matches appeared. The current 130 ballet recordings are **distinct** but visually very similar in some choreography, camera positions, clothing and studio settings. The Owner wants to see **actual** VDF group scores, matching frames, and algorithm/threshold transitions, not merely another source audit.

Do not equate (a) byte-identical files, (b) alternative transcoded revisions of the same capture, (c) overlapping footage, (d) highly similar but independently recorded performances, (e) shared session and (f) shared soundtrack. Do not delete/canonicalize footage.

## 2. Executables and inputs

- Owner's VDF CLI: **/Users/yusuf/Repos/videoduplicatefinder-CLI/vdf-cli**.
- Related local files: VDF.Core.pdb, vdf-cli.dSYM, libMonoPosixHelper.dylib in that directory.
- Original upstream: https://github.com/0x90d/videoduplicatefinder (audit pinned original master at 4ab0e821e941acebffefcc18484e9e1ca406e6cb on 2026-11-15).
- 130-video archive: **/Users/yusuf/Movies/ballet** (Owner supplies local permission for read-only VDF and FFprobe/FFmpeg).
- Historical inventory: 130 MP4s, 3,105,175,664 bytes and 6,466.177328 seconds; re-verify current source identities before use.
- No extra video set is needed to begin this bounded empirical experiment.
- Suggested local output root: **/Users/yusuf/Desktop/VIP_VDF_Empirical_Similarity_20261115/**.

## 3. Explicit authority and limits

Owner approves reading the 130 videos, FFprobe/FFmpeg decode for analysis, VDF scans and settings, threshold comparisons, local native/AI/audio/visual partial-matching modes where actually supported, official VDF-related model/runtime dependency downloads where required, local cache/database, JSON/CSV/TXT export, detailed result visualization and **upload of derived dancer/performer images** to the PRIVATE VIP GitHub repository.

Do not upload whole original videos, keys, private environment values, credential/config files, source path crosswalk or raw absolute local paths. Do not change/archive-delete/overwrite videos, do not ship recordings to cloud AI providers, do not disable system security, do not force-push/clean/reset, do not alter VIP application code, do not auto-merge PRs or promote Gates. Verify repository privacy and actual public status before publishing. Private Git history is durable: later file deletion is not retroactive erasure.

## 4. Methodology

Use Superpowers **brainstorming** to choose a technically sound, least-redundant design based on the installed CLI, **writing-plans** for the executable run matrix, **systematic-debugging** for failures, **TDD** for any parsing/reporting code and **verification-before-completion** for final claims. Where genuinely independent, use subagents for CLI/settings audit, scoring/output extraction, visual comparison/audit and independent repository publication verification, with exclusive writer ownership.

Conduct six refinement passes: (1) measurement completeness; (2) threshold/algorithm comparability; (3) adversarial visual inspection; (4) VIP reuse feasibility; (5) scale/cost; (6) final minimal recommendation. Record initial view, challenged assumption, evidence, revised conclusion and unknowns.

## 5. Mandatory preflight

Before writing a comparison dataset:
- Check actual vdf-cli --help/version/subcommands and installed binary SHA-256/architecture, macOS runtime compatibility, FFmpeg/FFprobe versions and actual supported settings; **do not assume upstream features exist in installed CLI**.
- Verify 130 sources, byte hashes, FFprobe geometry, original immutability, disk/RAM and workspace state.
- Isolate VDF DB/cache/AI model assets per compatible matching profile; never reuse incompatible caches or allow concurrent DB writers.
- Document any download URL/version/checksum and exact network access; don't silently choose untrusted sources.
- Determine whether one scan per compatible feature set followed by multiple compare thresholds suffices; avoid redundant 7x feature extraction when cache reuse is valid.

## 6. Primary threshold grid

Execute, as technically valid, independent threshold runs **T100=100%, T098=98%, T096=96%, T095=95%, T090=90%, T085=85%, T080=80%**.

Keep run configurations immutable and record the actual algorithm, effective threshold, sample count, duration tolerance, eligible pair count, score field meaning, compare versus scan invocation, and warnings/errors. Do not silently substitute an algorithm or infer a score for a pair never measured. Extra discriminating thresholds are allowed as separately labeled diagnostics; never replace the primary grid.

## 7. Profiles / controlled experiments

- **A Grayscale:** Classic grayscale comparison, all 7 thresholds.
- **B pHash:** Perceptual hash comparison, all 7; preserve hash/matching flags.
- **C Combined:** Grayscale + pHash where supported; record whether accepted via either/both, not misrepresent union as joint score.
- **D Relaxed duration:** Compare nominal 20% policy with a verified setting admitting ~1-minute versus ~2-minute distinct but visually similar clips, using fixed visual settings and 7 thresholds. Record eligibility separately from match.
- **E Local AI full-video:** If supported and official dependencies obtainable, use a separately identified threshold grid (suggest 98/94/90/85/80); record exact model/backend/checkpoint and keep AI percentages separate from classic scores.
- **F Audio partial:** Record audio fingerprint, matched offsets, audio-language/no-audio exclusions and false-looking same-song matches, if supported.
- **G Visual partial:** Record dense sample/offset/jitter and frame/clip consistency settings, if supported; offsets are candidate evidence, not exact edit cuts.
- **Sampling sensitivity:** Distinguish VDF's actual comparison samples from GUI display thumbnail count/size. Compare default sample count with a bounded 5–9-position profile if supported, using separate compatible caches. Do not assert unsupported thumbnail knobs.

For every unsupported mode mark **UNSUPPORTED_BY_INSTALLED_CLI**, blocked download **BLOCKED_DEPENDENCY**, or not run **NOT_EXECUTED** with evidence. Never fabricate files or PASS results.

## 8. Preserve ALL obtainable data

For every real run save:
1. Native JSON and CSV output **if supported**; native TXT as well if available.
2. Normalized JSON/CSV mirrors if required, marked **DERIVED_EXPORT** (not native).
3. Complete effective settings/configuration, binary/model hashes, command, elapsed and resource cost, stdout/stderr, missing values, failure/refusal status and SHA256SUMS.
4. ALL VDF fields actually present: group ID, group membership, similarity, format/codec, size, duration, fps, resolution, bitrate, audio info, partial offsets, flags and any new fields. **Never invent unsupported fields.**
5. Repeatable source pseudonyms and a PRIVATE LOCAL crosswalk to full paths (excluded from Git); retain raw path-bearing outputs locally.
6. All measured numerical score records and separate coverage ledger, not merely aggregate groups.

There are **130 × 129 / 2 = 8,385** possible unordered source pairs. VDF may filter eligible pairs or only export grouped matches. For each pair track eligibility/computed/reported status where observed; missing scores are **NOT_MEASURED/NOT_REPORTED** rather than 0%. A VDF duplicate group does not necessarily prove every implied pair was directly compared. Diagnostics may attempt fuller pairwise output but must label non-native calculations separately.

Export a master run registry, master match records, pair coverage, threshold transitions, algorithm comparisons, duration-sensitivity, resource observations, errors and exclusions as both JSON and CSV where useful. Verify exported equivalent datasets reconcile.

## 9. Required visual evidence (private GitHub allowed)

This is an explicit deliverable. First inspect actual CLI preview/export support. Keep native VDF images labeled **VDF_NATIVE**; if unavailable generate **INDEPENDENT_PTS_ATTRIBUTED** video comparison sheets with FFmpeg, preserving source-native integer PTS/timebase.

Create:
- All-130-video readable contact sheets.
- Group overview for every distinct reported group.
- Pairwise comparison sheets for genuine, unambiguously reported pairs.
- Threshold-entry/transition comparison for 100/98/96/95/90/85/80.
- Grayscale-only / pHash-only / BOTH / AI-only / duration-only / partial match galleries.
- Highly similar distinct-recording examples and apparent false positives.
- A visual evidence index linking each image to algorithm, effective threshold, source aliases, reported score, actual compared frame identity when known, and illustrative context PTS where different.

Use preferably **1600–2400 px wide** readable pair sheets when practical, preserve aspect ratio, and distinguish screenshots of frames VDF actually compared from separately sampled context frames. Preserve VDF-native screenshots where available, but no fabricated difference overlays or timestamps. Deduplicate shared gallery images across threshold runs while preserving references.

Upload these derivatives and numerical evidence to a **new private-repo research branch/PR**; no source video files, private source mapping, credentials, checkpoint binaries or unrelated untracked files. If Git size limits block assets, identify exact blocker and present a repository-native solution instead of silently omitting data. Do not enable Git LFS/external cloud without separate policy confirmation.

## 10. Scientific analysis questions

- How do group counts, distinct reported video pairs, eligible pairs and temporal windows vary with threshold, sampling and algorithm?
- What specifically changes at 98→96, 96→95, 95→90, 90→85 and 85→80? Do apparent false-positive matches accelerate?
- Are reported high similarities meaningful for distinct ballet sessions/performances? Distinguish studio, music, costume, pose and camera context.
- Does relaxed duration admit new legitimate comparisons previously excluded by a 20% filter? Does it introduce invalid temporal alignment?
- Are audio-only shared-song relationships conflated with same-footage relations?
- Are scores calibrated across grayscale/pHash/AI? (assume NOT unless proven).
- Is the output a complete pairwise score matrix? (do not assume).
- Could results support a useful **separate visual-neighbor relationship index** beside VIP's semantic moment index?
- Should VDF remain external, should an evidence importer be used, should selected algorithms be adapted to Python, or should existing SigLIP2 embeddings handle video-video similarity? Compare these as proposals, do not implement.
- Never blindly fuse VDF percentages with cosine semantic relevance, or upgrade VDF offset to exact cut boundary.
- Avoid claims of precision/recall without independent labeled ground truth; use explicit human uncertainty.

## 11. Publication and artifacts

Suggested GitHub folder:
**docs/research/vdf-empirical-similarity-130-2026-11-15/**

Suggested local folder:
**/Users/yusuf/Desktop/VIP_VDF_Empirical_Similarity_20261115/**

Produce an executive report, optional PDF, six-cycle ledger, all native and derived JSON/CSV, per-run configs/logs, version/threshold and resource matrices, image galleries, independent review notes, manifest, checksum list, and reproducible runbook. Optionally ZIP the full local package, but GitHub should contain everything shareable needed for a fresh chat to inspect without asking Owner to upload a ZIP.

Create a new isolated branch and PR; preserve unrelated local worktrees and open PR #271/#272. Do not re-open the already integrated #269/#270 registry conflict. Perform complete local file checks, source immutability verification, all dataset/visual index checks, staged privacy and secret scan, remote commit readback and honest CI report. Stop without merging or modifying production code.

## 12. Final report contract

Return: VDF version and SHA; source and profile/threshold counts; completed/skipped/unsupported runs; per-algorithm numerical results and pair coverage; visual links; high-similarity distinct ballet examples; duration/AI/audio/partial findings; runtime/resource costs; six-cycle revisions; independent review disposition; GitHub branch/PR/head/checksums; remaining NOT_OBSERVED; precise dual-index feasibility conclusions; minimal next recommendation. Label all claims VERIFIED, MEASURED, OWNER_REPORTED, NOT_OBSERVED, BLOCKED or PROPOSED as appropriate.

**Do the real experiment under current authorization; don't stop at another generic theoretical audit.**
