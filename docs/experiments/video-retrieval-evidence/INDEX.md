# Video Retrieval Evidence Registry

Chronological permanent record of alpha and post-alpha retrieval research. The registry preserves source results and their limitations; it does not convert owner acceptance into independent validation or change Gate decisions.

| Run | Status | Contents |
|---|---|---|
| [2026-11-15 Alpha first use](2026-11-15-alpha-first-use/README.md) | Historical, owner evaluation | Original 3 query result tables and JSON, per-query stderr, source archive digest. |
| [2026-11-15 Three-track study](2026-11-15-three-track/README.md) | Exploratory diagnostic, not independent benchmark validation | Y1/Y2/Y3 reports, six-cycle record, integrity audit, 54 predeclared query results and labels. |
| [Archive inventory and benchmark preparation](post-alpha-archive-inventory/README.md) | Preparation only; corpus selection provisional | Sanitized aggregate inventory and benchmark design; sensitive per-file mapping remains local. |
| [2026-11-15 Visual corpus triage](2026-11-15-corpus-triage/README.md) | Sparse-frame, PTS-attributed inspection; NOT a pairwise similarity or Gate validation study | 130 current videos, 390 sampled frames, 18 provisional candidates, session identities unresolved. |
| [2026-11-15 Source/session provenance resolution](2026-11-15-provenance-resolution/README.md) | Current archive revisions verified; session attribution NOT_OBSERVED | 130 distinct current MP4 revisions; 3 plausible capture series, no verified independent sessions; includes the dated Owner transcoding clarification. |

## Evidence and decision boundaries

The owner accepted the SigLIP2 Base single-video alpha tested at code SHA `addb7aa78ceb0a20582af286ef8824ca6022b20a`, on branch `alpha/siglip2-base-single-video-20261114`; the reported alpha documentation HEAD is `e9f793c97dd8cfb3a82587624441e5d4aba57ae1`. Owner acceptance is a product decision. Independent technical verification is a separate evidence claim and is not asserted by this registry import.

The accepted SigLIP2 Base tested code/documentation SHAs remain on the alpha branch and are not ancestors of observed current main; see [preparation and integration audit](post-alpha-archive-inventory/preparation-report.md). The 54-query three-track study is exploratory, on one video and one frozen index generation. It is not an independent multi-video benchmark. ADR-0002 and Gate dispositions remain unchanged. No archive indexing, benchmark run, model download, or Gate promotion is authorized here.
