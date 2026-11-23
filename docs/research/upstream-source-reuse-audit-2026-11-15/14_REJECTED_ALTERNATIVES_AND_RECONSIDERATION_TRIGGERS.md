# Rejected alternatives, reconsideration triggers, licensing and security

| Candidate rejected/deferred | Basis | Reconsider only when |
|---|---|---|
| VDF as permanent canonical source/deduping truth | VDF path/size/mtime and run-scoped groups, matched/rounded offsets; VIP digest/PTS authority stronger | Never without a wholly revised, explicitly approved canonical provenance contract; normal route remains **no** |
| VDF delete/move/quality-best batch actions | Originals immutable; ambiguity high and deletion irreversible | Separate explicit media policy/Owner approval; not part of relation evidence adapter |
| Rewriting VIP inventory/search/QC using VDF | Different objectives, programming/runtime mismatch, high opportunity cost | Concrete measured defect in current VIP subsystem and verified replacement superiority |
| Importing VDF C# core files | [AGPLv3](https://github.com/0x90d/videoduplicatefinder/blob/4ab0e821e941acebffefcc18484e9e1ca406e6cb/LICENSE), copying into VIP code risks obligations/interface coupling | Technical benchmark demonstrates external interface insufficient, explicit legal/distribution review approves |
| Treating VDF audio fingerprint as performance identity | Same soundtrack can occur across distinct ballet recordings | Paired visual/human evidence and benchmark precision support a typed *audio-derived* relation, never unreviewed equality |
| Running VDF on 130 real ballet samples now | No authorized scan; stated set has no trim positives | Owner supplies rights and explicit scoped media execution permission, with known gold labels and immutable inventory |
| New dedup graph immediately | No proven current single-video alpha deficit; 11/14 Owner freeze | Representative archive workload demonstrates material re-encode/trim retrieval harm; Owner approves design |
| Vector DB replacement / Qdrant/LanceDB now | Existing mmap+SQLite exact search working in code; no measured current deficit requiring infra | Gate2 filtered query latency/recovery or cross-modal query capability measured and tested vs optimized exact baseline |
| VDF AI matching/model downloads silently | Offline/scope and source boundary; runtime/model SHA requirements | Owner authorizes exact model/runtime assets and verifies model license/digest + local execution |
| Provider demos or Google browser app wholesale | key injection, cloud egress, older SDK, inaccurate temporal contracts | Provider-neutral secure adapter and clear rights/consent authority approved |
| Unlicensed examples code copy | License grant absent in multiple project histories | Exact repository LICENSE/NOTICE and distribution compatibility inspected, legal grant confirmed |
| OTIO replaces edit plan | No source-native rational provenance authority in OTIO schema as canonical VIP contract | Future need for NLE exchange; implement only derived adapter |
| Full UI/front-end before CLI alpha | Explicit one-video CLI finish line | Owner accepts alpha, requests UI milestone |
| “same dance action” auto merges source families | Similar choreography is editorially useful hard negative | Never based on semantics alone; actual same-footage evidence + human review |

## Licensing discipline (research first; permission second)

- **VDF:** original [GNU AGPL v3](https://github.com/0x90d/videoduplicatefinder/blob/4ab0e821e941acebffefcc18484e9e1ca406e6cb/LICENSE) code. Algorithm descriptions and API-level comparison may be researched. **Verbatim** source import or adaptation creates a licensing/legal analysis requirement, including attribution and potential copyleft/network/distribution obligations. The exact obligations depend on how the product is packaged/deployed; do not claim a CLI interface automatically resolves all obligations.
- **Recurser:** September source note includes a declared MIT `LICENSE.md`; notices/third-party assets still require checking. [Ref](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/reference-pack/recurser/NOTES.md).
- **TwelveLabs video embedding evaluation framework:** MIT `LICENSE` preserved in VIP curated reference pack; benchmark datasets/weights and third-party components have separate terms. [Ref](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/reference-pack/video_embeddings_evaluation_framework/NOTES.md).
- **video2reel, Indexing-Tooling, crop-seek, creator-discovery and various provider demos:** September inspected notes report absent or unverified source license. **Do not copy** until an actual grant is observed. Code on GitHub is not inherently available for relicense/reuse.
- **Google prototype:** Owner-imported project, but code provenance, provider API terms, snippets/assets and runtime key handling must still be verified for any production transfer.

Distinguish: **independent reimplementation** of public abstract behavior vs **adaptation** with copyrightable expression vs **verbatim incorporation** vs **external tool use under its own terms**. Record exact source revisions and notices for each, and seek specialized legal advice for unclear AGPL/distribution conditions.

## Threat controls

Read-only source access, allowlisted commands and flags, no shell injection into filename arguments, no archive deletion/move, no automatic network/model install, no unapproved provider egress, no filenames/person IDs/model weights in published research, no dependence on VDF’s absolute path identity, and no raw protected evidence frames/performer images. Public commit refs do not authorize media processing.

## Branch / evidence authority

No changes to source code, canonical main, PR #269, Gate disposition or historical decisions. New docs are **proposals** on a separate branch; final adoption requires its own Owner design decision and implementation plan under the Superpowers method.