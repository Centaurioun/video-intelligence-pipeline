# Inventory, Source Identity, and Archive Operational Path Survey

**Status:** COMPLETE — read-only survey, except this lane report
**PORTFOLIO_ID:** `remaining-work-portfolio-v1`
**GOAL_ID:** `codex-remaining-work-survey-v1`
**LANE_ID:** `inventory_archive`
**Branch/worktree:** `planning/remaining-work-survey-codex-v1` / `/Users/yusuf/.codex/worktrees/remaining-work-survey-codex-v1/video-intelligence-pipeline`
**BASE_SHA:** `72c71b7474968fa2dc88ecf9145489226a4cc986`
**HEAD_SHA:** `72c71b7474968fa2dc88ecf9145489226a4cc986` (report-only change not committed)
**Requested executor:** `gpt-6-luna`, reasoning `medium`; effective runtime metadata was not available to this lane.
**Question:** What multi-source inventory/source-identity and archive operational capability exists at this base, what remains, and what are the authorized implementation boundaries?

## Inspected refs/files

- `docs/INDEX.md`; `docs/project/00_PROJECT_CHARTER.md`; current overlays in `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` and `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` (Candidate C, lines 486–495).
- `docs/architecture/CANONICAL_CONTRACTS.md` (identity graph, §1; policy/authorization distinction, §5); `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` (scope, required artifacts, and prohibited dependencies); `docs/architecture/SUBAGENT_LANE_PROTOCOL.md` (read-only lane and handoff contract).
- `src/gate0/inventory.py`; `src/gate0/stages/inventory.py`; `src/vip_fvs/source_adapter.py`; `src/vip_fvs/real_source_probe.py`; `src/vip_fvs/real_source_service.py`; `src/vip_fvs/cli.py`; `src/vip_fvs/coordinator.py` (targeted symbol/path searches only).
- `tests/gate0/integration/test_inventory_policy.py`, `tests/gate0/fixtures/semantic-closure/source_manifest.json`, `tests/vip_fvs/unit/test_source_adapter.py`, and `tests/vip_fvs/integration/test_real_source_prepare.py` were identified by file listing/search; their test bodies were not needed for this inventory survey.
- `reference-pack/manifest.yaml`, `reference-pack/README.md`, and `reference-pack/sage/NOTES.md` for source-pack scope/provenance examples; no external project was opened.
- `docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/ledger.md`; `docs/agent-runs/run-20260921-real-source-fvs-mainline-integration-v1/accepted-path-manifest.json` and `docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/lanes/provenance-evidence.md` for bounded FVS disposition and authorization boundary.

## Findings

### VERIFIED

- **Fact — intended mission:** the charter describes `source/archive → deterministic inventory and provenance → semantic useful-moment retrieval → source-native temporal refinement …`. It requires immutable source media and says paths, provider/Drive IDs, filenames, vector IDs, and match-group IDs are locators, not canonical content identity (`docs/project/00_PROJECT_CHARTER.md`, §§1–2; `docs/architecture/CANONICAL_CONTRACTS.md`, §1).
- **Fact — identity contract exists:** canonical identity distinguishes occurrence/custody, immutable source revision and byte digest, derived artifacts, attempts, and policy decisions. A content digest proves byte equality only, not ownership, consent, lineage, or preferred-source status. Source occurrence and revision remain distinct even when byte content matches (`docs/architecture/CANONICAL_CONTRACTS.md`, §1).
- **Fact — Gate-0 inventory can represent multiple occurrences/revisions:** `build_inventory` accepts a sequence of `SourceOccurrence`, rejects empty/duplicate revision IDs, applies a discovery decision scoped to the ordered revision tuple, then opens each locator to read/hash bytes and produces source/discovery records, stream references, and revision refs (`src/gate0/inventory.py`, `build_inventory`). It receives already-selected occurrences; this is not evidence of a directory crawler, archive catalog, or robust filesystem walk. Inventory publication is staged via `src/gate0/stages/inventory.py`.
- **Fact — FVS source adapter is one-file-at-a-time:** `inventory_source(...)` validates one local path and one in-scope logical revision, hashes it, delegates to Gate-0 inventory, and creates a source binding. Its docstring explicitly limits access to hashing/inventory and says it does not copy, rewrite, canonicalize, or delete source bytes (`src/vip_fvs/source_adapter.py`, `inventory_source`).
- **Fact — measured source probe is also single-source:** `probe_real_source(...)` requires one local file, explicit executable path, revision ID, policy identity, and output run directory; it refuses URL/protocol locators, hashes source before/after, invokes ffprobe with argv/shell disabled, and captures stream/frame/packet evidence (`src/vip_fvs/real_source_probe.py`). This is a preparation/probe seam, not a multi-source operational service.
- **Fact — current Candidate C is only a hypothesis:** the Codex bootstrap handoff explicitly lists “Multi-source archive / retrieval operational path” and names inventory/provenance, multi-source indexing, incremental update, restart/resume, and product-facing natural-language retrieval as candidate concerns, while keeping semantic output candidate evidence until source-native refinement (`docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md`, lines 486–495). It says candidates must be revalidated against current repository before root assignment.
- **Fact — Gate 0 does not authorize archive operations:** Gate 0 is a bounded retrieval diagnostic; it excludes full-archive indexing and Drive materialization and requires owner-approved corpus/policy. Discovery authorization is distinct from processing authorization; the former permits only local read-only discovery, hashing, and technical probing (`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`, §§1, 3, 8; `docs/architecture/CANONICAL_CONTRACTS.md`, §5).
- **Fact — authority remains narrow:** the current handoff says protected/archive execution, provider/cloud activity, model downloads, production render/export, and Gate promotion remain unauthorized; bounded prior local-real FVS/preview evidence does not establish archive-wide quality or scale (`docs/project/01_CURRENT_STATE_AND_HANDOFF.md`, current-state overlay and lines 237–246, 282; `docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/lanes/provenance-evidence.md`, lines 88–100).
- **Fact — local source pack is research provenance, not archive inventory:** `reference-pack/manifest.yaml` records curated third-party repositories and revisions; it says nothing about the performing-arts media corpus. `reference-pack/README.md` calls the pack evidence, not a vendored dependency or architecture endorsement.

### PENDING / NOT_OBSERVED

- **Fact — NOT_OBSERVED:** no authorized archive root, directory manifest, source census, archive size/cardinality, storage/custody map, file-system enumeration behavior, source permission roster, or production-like multi-source run was observed in this bounded documentation/code survey. I did not inspect, stat, hash, open, decode, or otherwise access any media.
- **Fact — NOT_OBSERVED:** no demonstrated deterministic multi-source discovery/walk, incremental change detector, cross-run reconciliation, durable resume/restart, concurrent mutation handling, or multi-source index lifecycle was found in the inspected source seams. `build_inventory` handles a supplied collection but does not itself discover it.
- **Fact — NOT_OBSERVED:** no archive operational path tying archive location/authorization to occurrence enumeration, discovery decisions, revisions, retention, semantic indexing, and restartable runs was evidenced. The current user-facing real-source path is a one-file local preview path.
- **Inference:** because inventory currently consumes explicit occurrences but authorization needs occurrence/locator scopes before content reads, a future multi-source contract must explicitly order path discovery, scope approval, hashing/probing, and processing policy. The exact legal/policy order is not established here; do not silently assume permission to traverse an archive root.

### Stale or superseded evidence

- **Fact:** `Video_Intelligence_Pipeline_Raporu_v1.0.md` is expressly historical design evidence and its provider/price/FPS/schema/vector-store/product-stack claims are not settled (repo `AGENTS.md` §§1, 12). Do not derive a current archive mechanism from that report.
- **Fact:** older Gate-0 authorization documents cover bounded local/synthetic implementation and fixtures, not real archive processing. Their synthetic implementation state does not supersede the present explicit protected/archive-media boundary (`docs/plans/2026-09-12-gate0-implementation.md`, lines 24, 147; current handoff overlay).
- **Fact:** reference-pack entries and old provider-oriented project snapshots are source research only. They do not authorize reuse, provider adoption, archive access, or deployment.

## Remaining-work, shared-contract, dependency, and parallelism implications

- **Recommendation:** treat Candidate C as a fresh, separately bounded BUILD/ENABLE Goal only after its allowed corpus/root, discovery authority, processing authority, and acceptance evidence are concretely specified. Start with synthetic/generated fixtures and explicit temporary roots; any protected/archive media run requires separate explicit authorization. Do not combine that authorization with ordinary code implementation by implication.
- **Recommendation:** first define deterministic multi-source discovery semantics: stable occurrence IDs independent of paths, logical revision IDs separate from content hashes, byte-level duplicate relations without source demotion/deletion, sorted/portable manifests, symlink/path-escape policy, unreadable/unstable-file accounting, and revalidation before hash/probe. Keep all findings and exclusions explicit; never auto-canonicalize or skip matches.
- **Inference:** the main shared surface is the identity/policy and artifact contract (`schemas/gate0/source_manifest.json`, canonical source identity, FVS `SourceBinding`/`ReviewBundle`, persistent-index membership). Candidate B (semantic-core/index lifecycle) and Candidate C (archive source inventory/orchestration) are coupled at these surfaces; separate only if one owner freezes the producer-consumer contract first. Path-level parallelism may exist in separate synthetic fixture/test tooling, but same manifest schema or lifecycle APIs must have a single owner.
- **Recommendation:** dependency sequence: (1) current-head revalidation of existing inventory/source/index interfaces; (2) multi-source occurrence/revision manifest and discovery-policy contract; (3) deterministic synthetic enumerator and reconciliation tests; (4) source-preserving index build/update and idempotent restart behavior; (5) natural-language retrieval over the accepted index boundary; (6) separately authorized bounded local corpus pilot, with archive-wide claims still gated by representative sampling and owner authorization.
- **Fact:** the repository’s docs call Candidate C an initial hypothesis, not an approved frozen execution packet. It should be revalidated against the present base before assignment (`docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md`, lines 486–495).
- **Inference:** this lane’s code/docs review supports a substantive future multi-source Goal; it does not prove that Candidate B can be safely detached today. Current source adapter/probe interfaces are file-scoped and do not themselves satisfy Candidate C’s update/resume lifecycle.

## Open Problem IDs

- No stable open Problem ID for multi-source inventory/archive operations was observed in the scoped current files. This is a bounded negative finding, not proof that no portfolio-level Problem Catalog exists.
- No new Problem ID is proposed by this read-only lane. Candidate gap: deterministic discovery and multi-source lifecycle are unimplemented/unverified; record a durable Problem only if the portfolio owner declares this gap load-bearing.

## Follow-up questions for portfolio owner

1. What exact local roots/custody contexts and source classes may a first bounded multi-source synthetic or local pilot discover? Is protected/archive material excluded from all runs until separately authorized?
2. What establishes locator/occurrence discovery authority before bytes are opened, and what later processing decision is required for hashing/probing versus embeddings/index/cache retention?
3. Which source identity/reconciliation rules are already owner-approved for path relocation, duplicate bytes across custody contexts, replaced files at a stable path, symlinks, and unreadable/unstable files?
4. Should multi-source orchestration/index lifecycle (Candidate C) share one root with semantic-core/index productization (Candidate B), or should a producer-consumer manifest contract be frozen first and ownership split afterward?
5. What concrete bounded acceptance target (fixture count, restart point, change cases, determinism, and no-source-mutation evidence) should precede any request for real archive authority?

## Lane handoff

- **STATUS:** `SURVEY_COMPLETE` (report-only; no media access)
- **BASE_SHA / HEAD_SHA:** `72c71b7474968fa2dc88ecf9145489226a4cc986` / `72c71b7474968fa2dc88ecf9145489226a4cc986`
- **CHANGED_PATHS:** `.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/inventory_archive.md` only
- **FINDINGS:** code supports structured identity and supplied multi-occurrence inventory; the FVS source/probe path is one-file scoped. No current archive root or operational multi-source/restart path was observed. Protected/archive execution stays outside authority.
- **OPEN_PROBLEM_IDS:** none observed for this lane; see bounded negative statement above.
- **BLOCKER:** none for this read-only survey; no archive-level authority or pilot was sought.
- **Verification performed:** `git status --short --branch`, `git rev-parse HEAD`, targeted file listing/search and primary document/source reads. No tests run; no media accessed; no network/provider/model/cloud action. The sole write was this assigned report.
