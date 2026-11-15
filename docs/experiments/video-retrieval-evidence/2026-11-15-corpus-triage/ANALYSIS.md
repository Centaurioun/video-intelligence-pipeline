# Visual corpus triage and benchmark sample freeze preparation

## Scope and decision

Run `2026-11-15-visual-triage-01` inspected exactly three sparse frames at 20%, 50%, and 80% of each of the 130 already-inventoried videos. The source videos were read only. FFmpeg framehash output recorded source stream PTS/timebase for each extracted frame; no nominal-FPS-derived frame indices were used. Extraction produced 390 attributed frames with 0 recorded failures.

The Owner explicitly confirms that all 130 are distinct recordings and none is a shortened, trimmed, or re-exported version of another. This is Owner-supplied corpus evidence; it is not independent verification of the underlying recording-session graph. Prior exact content hash comparison found no byte-identical pairs. These findings do not classify visually similar files as duplicates.

The contact sheets were reviewed visually. They show varied indoor studio/class footage, repeated-looking ballet class compositions and poses, piano/interview or room context, corridors and exterior establishing views, and differences in framing, lighting and crowding. These are qualitative, sparse-frame observations; they do not establish full-video content, performance/event identity, or labels for every clip. Similar-looking but distinct recordings should be retained as intentional hard-negative candidates after pairwise human curation.

## Three separate relationships

| Relationship | Finding | Confidence / limitation |
|---|---|---|
| Source duplication | Owner says no trimmed/re-exported duplicates; prior exact-hash scan found zero byte-identical files. | High for owner assertion; transformed/partial duplicate scan was not repeated and is not necessary absent contrary evidence. |
| Shared recording session | Unknown for the collection; technical/file metadata does not reliably establish session groups in the current sanitized evidence. | NOT_OBSERVED; neither visual resemblance nor file count proves shared provenance. |
| Semantic/visual similarity | Contact sheets visibly contain similar ballet settings, movement, framing and poses across distinct recordings. | Qualitative; no pairwise score or exhaustive visual confusability adjudication. Preserve candidates as hard negatives, never treat similarity as shared provenance. |

The local 18-video candidate nomination (`gate1-candidate-nomination-LOCAL-ONLY.csv`) is an 18-item provisional pool, not a frozen evaluation corpus. The local pair matrix is an explicit relation-status matrix, not a computed visual similarity matrix. Every pair preserves these distinct status fields and marks visual pairwise rating `NOT_PAIRWISE_RATED`. It is local-only because it maps aliases for the private archive.

## Gate 0 corpus eligibility

The 130-file inventory totals 107.77 minutes, within the frozen 60–120 minute duration range. It does **not** currently establish at least three recording sessions and six source revisions, as required by [the Gate 0 contract](../../../architecture/GATE_0_EXPERIMENT_CONTRACT.md). The available probe records establish technical stream facts, not the required provenance cardinalities. Therefore no Gate 0 eligible subset can be nominated yet: `BLOCKED_PREREQUISITE`. This is not a negative retrieval result and does not change any prior Gate disposition.

The Gate 0 contract's 10–15 minute development subset and held-out evaluation requirements remain separate from Gate 1. Candidate files cannot be allocated until session/source-revision identities are recorded and groups are disjoint. Gate 0 additionally requires frozen queries, independent human labels and other contract controls; this triage satisfies none of those execution prerequisites.

## Gate 1 sample design

A preferred 18-video shape (6 development, 12 holdout) is a planning target only. The current visual review supports diversity strata for later curation: studio/stage context, solo/group, bright/dim, close/distant, camera position/movement, simple/crowded views, duration and technical format. It also supports deliberately retaining visually similar but distinct recordings as hard negatives. However, identities for shared event/session/source families are not verified; therefore an **18-video provisional nomination** is retained in the local-only selection CSV, but there is no defensible dev/holdout split and **no sample freeze is proposed**. Its 18 aliases were selected from sparse contact-sheet observations to cover broad scene variation and visually confusable class footage; each label remains `EDITORIAL_INFERENCE`, and all allocations remain `UNASSIGNED_PENDING_PROVENANCE`. The local candidate list is not part of the public registry because file-level identities and visual labels are sensitive and provisional.

Do not make visual similarity a leakage edge. First obtain provenance for recording occurrence/session and source revision; then allocate complete established families to one partition. Unknown relationships must remain flagged and be resolved or explicitly excluded from independent holdout claims. The exploratory 54-query alpha study remains exploratory, not independent validation.

## Remaining decisions and evidence gaps

1. Obtain a source/session/revision provenance mapping or Owner review that identifies independent recording sessions and source revisions without relying on filename similarity alone. Keep the mapping local.
2. Have a human inspect the full selected source videos (not only three sparse frames) and curate recording-session links, broad visual strata and hard-negative pairs.
3. Decide whether child/young performers in local images may be used in evaluation; no images were published. Apply the existing media/privacy policy before any visual evidence sharing.
4. Once the provenance graph is stable, nominate Gate 0's compliant media subset and a Gate 1 6/12 split separately, then freeze IDs, queries and judgments under the applicable contracts.

## Six-cycle refinement record

1. **Objective and evidence integrity:** reused the 130-file inventory; captured at most three frames/video with native PTS/timebase; preserved the Owner's distinct-recording assertion and historical alpha evidence.
2. **Architecture and prior-work reuse:** Gate 0 and ADR-0002 remain governing; triage is not a model benchmark.
3. **Dependency-safe partitioning:** technical inventory and local visual triage completed; no Gate partition manufactured before session/revision identities.
4. **Adversarial methodology:** treated sparse-frame resemblance as confusability signal only; did not infer provenance from appearance or filenames.
5. **Security, scope and authorization:** source media and per-file identifiers/images remain local; no models, indexing, or product code touched.
6. **Delivery and readiness:** evidence packet is reviewable; Gate 0 is blocked on prerequisites and Gate 1 sample freeze awaits provenance review.

Rejected alternative: select 18 by visual diversity alone and assign 6/12. Reconsider only after source/session family disjointness is independently evidenced.
