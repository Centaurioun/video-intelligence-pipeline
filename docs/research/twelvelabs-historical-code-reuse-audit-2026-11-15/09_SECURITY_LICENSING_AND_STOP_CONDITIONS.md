# Security, licensing, external-source boundaries and explicit non-adoption

## Licensing after technical relevance

| Upstream group | Historical license evidence | Safe research outcome |
|---|---|---|
| `twelvelabs-io/video-embeddings-evaluation-framework` | MIT source license; 10 selected snapshots preserved | Metric definitions can inform independent evaluation; source copy/adaptation still requires notices and artifact/dataset/model-term review |
| `twelvelabs-io/twelve-labs-claude-code-plugin` | MIT source license; 12 selected snapshots | Study command/hook lifecycle; actual launched npm MCP runtime is separate code/dependency |
| `aahilshaikh-twlbs/Recurser` | MIT `LICENSE.md`; 12 selected snapshots, sensitive files omitted | UI/status concept; backend source excluded in Phase0 because credential-shaped literals |
| Remaining non-VDF demos | Historical source license absent or not independently established; SAGE README MIT statement only partially verified | No verbatim or adapted source-copy decision now; record original repository and version first |
| Vendor SaaS/SDKs | Not a source-license substitute | Terms, data retention, access, billed cost, API/usage restrictions separately required |

No source license need be used to suppress a **technical research candidate**, but no publicly visible demo code is automatically free to copy/redistribute.

## Concrete unsafe patterns observed in source / historical security evidence

- **Content Recommendation:** Qdrant `recreate_collection` guarded by opt-in is still destructive to target collection; app defaults nonexistent temporal bounds `start=0,end=30`.
- **Content Intelligence:** on invalid provider response can replace parsing failure with benign moderation-shaped fallback; cannot silently represent as verified outcome.
- **Multi-Modal Search:** provider-owned `video_id,start_time` key is insufficient as universal canonical cross-modality window join; S3 manipulation and cloud storage/egress are architecture-specific.
- **SAGE:** browser/state/cloud upload and in-memory embedding task maps do not satisfy private archive durability; a two-video similarity interval is not exact footage identity.
- **video2reel:** MoviePy and nominal 30 fps render cannot be used to select source VFR frame by guessed seconds.
- **Indexing-Tooling:** yt-dlp/cookie/certificate workarounds and `delete_file` routines; original media immutability would be violated if copied as ingestion.
- **Crop & Seek:** external URL fetch proxy can create SSRF/unbounded downloads; use opt-in bound fetch only.
- **Creator Discovery and Brand Integration Assistant:** vector IDs based on title+ordinal collide; provider offsets are semantic; Brand source has credential-returning/destructive reset patterns per pinned independent audit; must not transfer.
- **Google prototype:** [browser key exposure](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/prototypes/google-video-analyzer/vite.config.ts#L14) separate existing traceability.
- **Recurser:** credential-shaped files intentionally excluded from curated sources; a scoring threshold is not trusted QC.

## Rights and authorization boundaries

**Allowed here:** reading GitHub repos, comparing source/historical refs, publishing safe docs-only PR, source-map and benchmark plans.

**Not authorized:** actual protected ballet archive use or any new video/media benchmark, source/media mutation, downloading models, installing dependency stacks, provider/S3/Perplexity/Gemini calls, production promotion, Gate disposition changes, code import, source rewrite or editing/export. Source paths, credentials, images of performers and private media metadata do not belong in public research artifacts.

## Stop condition

After safe documentation PR publication and independent SHA/file verification, stop. Owner approval required for independent next experiment/design and any actual feature work. Superpowers implementation planning is **not triggered** by this documentation-only audit.
