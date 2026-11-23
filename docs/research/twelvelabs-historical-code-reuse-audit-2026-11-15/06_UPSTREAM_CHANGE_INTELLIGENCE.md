# Upstream change intelligence since original design — original upstream, not fork assumptions

**Observation:** 2026-11-15 original public upstream branch heads queried via GitHub API; all fourteen compared with the exact `reference-pack/manifest.yaml` historical SHA. **Thirteen show identical current branch HEAD; one shows 3 commits.** This is not a claim that dependencies, hosted provider APIs, binaries or releases are unchanged.

| Upstream original | 2026-09-11 observed pin | 2026-11-15 original HEAD | Delta |
|---|---|---|---|
| `twelvelabs-io/multi-modal-video-search` | `9f6dc2e` | `9f6dc2e` | 0 |
| `twelvelabs-io/video-embeddings-evaluation-framework` | `4efffd3` | `4efffd3` | 0 |
| `twelvelabs-io/twelve-labs-claude-code-plugin` | `c9d4936` | `c9d4936` | 0 |
| `twelvelabs-io/tl-marengo-bedrock-s3` | `b30fdf7` | `b30fdf7` | 0 |
| `Hrishikesh332/Twelve-Labs-Content-Recommendation` | `3747cf1` | `3747cf1` | 0 |
| `Hrishikesh332/Twelve-Labs-Content-Intelligence` | `21f5fa5` | `21f5fa5` | 0 |
| **`Hrishikesh332/TwelveLabs-Video-DeepResearch`** | **`07efb1f`** | **`793901a`** | **3 ahead, 0 behind** |
| `Hrishikesh332/video2reel` | `08ec169` | `08ec169` | 0 |
| `Hrishikesh332/Indexing-Tooling` | `9bff310` | `9bff310` | 0 |
| `aahilshaikh-twlbs/SAGE` | `fe6facc` | `fe6facc` | 0 |
| `mrnkim/crop-seek` | `b57bdbc` | `b57bdbc` | 0 |
| `mrnkim/creator-discovery` | `80a61f8` | `80a61f8` | 0 |
| `mrnkim/brand-integration-assistant-public` | `88431c9` | `88431c9` | 0 |
| `aahilshaikh-twlbs/Recurser` | `9cda1a2` | `9cda1a2` | 0 |

Full immutable hashes/URLs: [registry](upstream-register.json). The five recorded Centaurioun fork default heads (`video2reel`, `Indexing-Tooling`, `Twelve-Labs-Content-Recommendation`, `Twelve-Labs-Content-Intelligence`, `SAGE`) also equal their originals at observation. Do not confuse the VDF historical gap (35 commits, analyzed in PR #271) with these.

## The three verified DeepResearch commits

[Exact upstream three-commit compare](https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch/compare/07efb1f0c267caa050b5470ca49b60aae9eb1f95...793901a1b071c976bb2da4090bcdceac9e6ff6e0) reports 3 ahead and **12 modified files**, including `backend/service/sonar_service.py`, `backend/service/twelvelabs_service.py`, `backend/routes/api_routes.py`, `backend/requirements.txt`, README, `www.videoresearch.app/app/page.tsx` and lockfiles. At current [`sonar_service.py::deep_research`](https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch/blob/793901a1b071c976bb2da4090bcdceac9e6ff6e0/backend/service/sonar_service.py#L50), the client now calls Perplexity Agent API `https://api.perplexity.ai/v1/agent` with a web_search tool, validates completion state and maps results into legacy shape. [`twelvelabs_service.py::analyze_video`](https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch/blob/793901a1b071c976bb2da4090bcdceac9e6ff6e0/backend/service/twelvelabs_service.py#L78) now uses a Pegasus 1.5 asset-aware path.

**Impact on VIP:** not a rationale to start external web/media research, but concrete evidence of provider SDK/request format drift and why a frozen provider-neutral contract is necessary. No claims of better video accuracy, lower latency or improved citation truth; no live tests.

## Other upstream risks despite unchanged SHA

- **SDK/API drift:** TwelveLabs, Bedrock, Pinecone, Perplexity and Gemini can change while examples remain frozen. Current code may not work with current API.
- **Security/dependencies:** demo app defaults, transient keys, npm transitive packages and credentials need fresh independent review. Old branch HEAD proves no new fixes, not safety.
- **Maintained releases:** no full tag/release/binary checksum audit was performed for these fourteen. Source HEAD equality is the strongest *verified* status, not release freshness.
- **Original upstream identity:** all links are to original repos, not any Centaurioun forks; avoid treating a fork state as upstream history.

**No integration promotion:** change intelligence establishes what changed, not what should be imported.
