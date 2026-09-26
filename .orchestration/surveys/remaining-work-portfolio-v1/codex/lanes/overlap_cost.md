# Overlap cost and root partition survey

- Portfolio: `remaining-work-portfolio-v1`
- Goal: `codex-remaining-work-survey-v1`
- Lane: `overlap_cost`
- Base: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- Head: `72c71b7474968fa2dc88ecf9145489226a4cc986` (report-only change follows)
- Scope: read-only assessment of plausible root partitions; this file is the only write.
- Restriction: no independent ChatGPT survey paths inspected or relied upon.

## Question

For plausible remaining-work roots, where would same-file or cross-root overlap and semantic convergence cost arise, which contracts are truly shared, and which fronts can proceed concurrently versus requiring serialization?

## Inspected refs and files

Repository state and contracts at the stated base unless noted:

- `docs/INDEX.md` — reading order and source hierarchy.
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md` — Goal/root, shared-contract, rolling-frontier, and concurrency rules.
- `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md` — root isolation, anchor, and convergence constraints.
- `docs/portfolio/portfolio-v1/resource-policy-v4.yaml` — resource and execution constraints.
- `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` §§12, 15–18, 23 — proposed A–D root hypotheses and shared surface/convergence cautions.
- `.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/git_lineage.md` — Root-N/O lineage, exact candidate and Problem refs, observed at this base.
- `.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/gate0.md` — Gate-0 status and contract/path candidates.
- `.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/gate2.md` — Gate-2 status and evidence-first continuation implications.
- `.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/authority_handoff.md` — HEAD changes and authority boundaries.
- `git show --stat --oneline HEAD` — Root-G/H merge changed 13 paths, including `src/vip_fvs/real_plan.py`, `src/vip_fvs/real_source_service.py`, `scripts/verify-workspace.sh`, and related tests/specs.
- Handoffs named in `git_lineage.md`: Root-N tested candidate `458960a855800ff915a7ab26f7f511f6dcfbf557`; Root-O convergence candidate `d9cd3b5275715821e39465d1ec5bc7d1dd84723b`; Root-O recertification subject `79770e70472b261b94dd53acaf0b13a4ba720a57` and evidence tip `19f96fe41852ef1856e608c86107992ae54111e1`. Their summaries here are cited from the checked-in lane memo; this survey did not check out those refs.

## VERIFIED

- **Fact:** Current throughput policy permits concurrent roots only when dependency and ownership boundaries are real; each has an isolated branch/worktree and frozen shared-contract references. A fixed four-root count is not a reason to create artificial independence (`THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md` §§3–6; bootstrap handoff §12).
- **Fact:** Bootstrap hypotheses A–D are explicitly provisional. Handoff says shared-contract/path overlaps may require a different split; current main contains newer Root-G/H work in temporal/revision and source-authorization surfaces (bootstrap handoff §§12, 23; `authority_handoff.md`; HEAD stat).
- **Fact:** Root-G/H touched shared FVS authority surfaces `src/vip_fvs/real_plan.py`, `src/vip_fvs/real_source_service.py`, and `scripts/verify-workspace.sh`, with adjacent integration/unit tests. Those paths are current HEAD interfaces, not clean independent ownership domains (`authority_handoff.md`; HEAD stat).
- **Fact:** Gate-0 synthetic T00–T11 closure is recorded complete; no currently activated Gate-0 implementation shard is evidenced. Pilot-1 planning/authority resolution would precede any Pilot-1 execution (`gate0.md`).
- **Fact:** Gate-2 has synthetic readiness only; reliability/scale and a justified mechanism are `NOT_OBSERVED`. A future evidence-first workload definition and contract can be planned, but workload execution needs an accepted/authorized scope. Heavy local/FFmpeg/model-heavy execution is max-one absent new authority/measurement (`gate2.md`; resource policy v4).
- **Fact:** The checked-in lineage memo reports two unresolved Root-O Problems: `PROB-ROOT-O-RECERT-001` (direct service-call authorization bypass on the review subject) and `PROB-ROOT-O-012` (manifest/test amendment ordinal mismatch, status reported `BLOCKED_VERIFICATION`). Root-N candidate readiness is superseded by later blocked Root-O status (`git_lineage.md`).
- **Fact:** Policy requires explicit contract-delta handling if a root discovers a necessary shared-surface change; branch-local interpretations cannot silently become global contracts (`THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md` §6).

## Overlap and convergence assessment

| Plausible fronts | Same-file / shared-contract collision | Semantic convergence cost | Safe relation |
|---|---|---|---|
| Root-O bounded authorization repair and Root-O-012 repair | High: lineage identifies the same FVS service/authorization and manifest/test surface as load-bearing; exact paths need to be resolved from the authorized candidate before dispatch. | High: both affect one tested candidate and recertification evidence; a second candidate can invalidate first-fix evidence. | Serialize or assign one owner for the coupled repair batch. Do not launch until repair authority and current Problem status are resolved. |
| Root-G/H temporal/revision and workspace source authorization continuation | High: `real_plan.py`, `real_source_service.py`, workspace verifier and adjacent tests already changed at HEAD. | High: temporal binding, source identity/revision, and source authorization meet at real-source preparation; contract changes need consumers and compatibility tests together. | No duplicate root assignment. Any newly evidenced defect gets a narrow exclusive path owner or one combined root if changes cross these interfaces. |
| Gate-0 Rev18 and FVS/editorial pipeline work | Low direct source overlap on present evidence: Gate-0 has distinct `src/gate0/`, config, schema, and verifier candidates; FVS/editorial paths are separate. | Medium at policy level: both consume provenance, authorization, evidence-state, and temporal invariants, but no observed direct code dependency warrants merging them. | Technically separable only for a concrete authorized Gate-0 task. Current record shows none READY, so do not count as an active implementation root. |
| Semantic core/index lifecycle and multi-source archive/retrieval path | High likely overlap around indexing lifecycle, source identity/revision, provenance, result schemas/adapters, persistence/restart, and CLI/service boundaries. Exact current ownership map was not inspected in this lane. | Very high: independently designed schemas and lifecycle semantics would create adapter/replay/migration reconciliation. “Semantic core” is a component of the multi-source outcome, not proven independent product capability. | Treat as one product milestone with parallel internal nodes only after interface freeze and exclusive path allocation; do not create two sibling roots from the old B/C labels without evidence of separable packages/contracts. |
| Editorial/edit pipeline and multi-source retrieval | Moderate to high at candidate/evidence temporal contracts and source references; likely less same-file overlap for downstream edit-plan/render code, but exact current consumer map not observed. | High at semantic boundary: retrieval candidates, source-native measured refinement, human decision, versioned edit plan, and output provenance must preserve typed coordinate domains. | Soft dependency: retrieval/source evidence contract first; downstream editorial nodes may proceed against frozen interface/fixtures. Render/QC remains bounded non-production scope. |
| Gate-2 workload/scale evidence and product roots | Low code overlap during planning/fixture design; potentially high shared lifecycle/schema overlap if reliability mechanisms are implemented before a workload demonstrates need. | High risk of premature incompatible persistence/restart mechanisms or duplicate measurement. | Planning of workload targets may run independently. Execute a single baseline/fault workload under heavy-resource lease; implement mechanisms only after measured failure against declared targets. |

## Shared contracts that are actually evidenced

- **Fact:** Repository-wide invariants include source immutability; provider neutrality; assertion-level evidence classes; semantic timestamps as candidate evidence; source-native PTS/timebase for temporal refinement; source/revision, run/attempt/artifact provenance and policy identity (`authority_handoff.md`; AGENTS guidance; bootstrap handoff §4).
- **Fact:** For the recent FVS work, real-source authorization and temporal/revision binding converge on `src/vip_fvs/real_plan.py`, `src/vip_fvs/real_source_service.py`, and `scripts/verify-workspace.sh`, including their tests (`authority_handoff.md`; HEAD stat).
- **Fact:** Gate-0 surfaces likely to be shared within a Gate-0 change are `config/gate0/default.json`, `schemas/gate0/registry.json`, `src/gate0/contracts/`, `src/gate0/run_state.py`, `scripts/verify-gate0.py`, and 13-artifact closure tests (`gate0.md`). This is a bounded Gate-0 contract, not evidence of a direct dependency on FVS paths.
- **Inference:** Semantic and multi-source tracks would share product-facing source identity/revision, index lifecycle, provenance, retrieval result, and recovery contracts; editorial consumes candidate/evidence and temporal contracts. The current lane did not inspect implementation modules to confirm exact filenames/call graph, so this is a likely coupling map requiring a targeted code-DAG pass before ownership is frozen.
- **Recommendation:** Freeze the authority/provenance/typed-time invariants globally, then declare root-local API/schema ownership. For each new shared-surface need, record `UNPLANNED_SHARED_SURFACE`, consumers, compatibility impact, and affected tests as the throughput contract requires.

## Throughput and candidate-Goal implications

- **Inference:** The immediate software-architecture lineage is not a clean multi-root feature wave: a confirmed authorization bypass blocks the reviewed candidate, and the two reported Root-O problems may touch coupled surfaces. A single bounded repair milestone should own the shared FVS paths and produce one candidate/evidence lineage before any independent consumer root builds against it.
- **Recommendation:** First establish current authority, selected candidate SHA, exact failing paths, and whether both Problems remain open. If authorized, one FVS repair Goal can delegate disjoint diagnosis/tests only where exclusive paths permit, but should serialize edits to shared service/manifest/verifier contracts; then close/resolve Problems with a fresh focused verification candidate.
- **Inference:** After this repair frontier, the old B/C split is the largest expected semantic merge cost. Plan one multi-source semantic retrieval milestone with independent nodes (inventory/provenance, index lifecycle, retrieval adapter, restart/recovery) only after API/schema/owner decisions, rather than parallel roots each inventing overlapping contracts.
- **Recommendation:** Editorial generalization can follow the retrieval/candidate contract and may start fixture/design work in parallel; implementation against live shared temporal/evidence types should wait until those interfaces are frozen. Keep render/QC non-production and candidate timing distinct from frame-accurate/source-native coordinates.
- **Recommendation:** Gate-0 is not an implementation root based on present evidence. If Pilot-1 planning is selected, it is an authority/experiment planning dependency, not a way to revive completed T00–T11 implementation. Gate-2 workload-contract planning can be a separate soft-dependent planning front, but one measured workload should be serialized, and no mechanism root should be created before results justify it.
- **Inference:** The four-root shape in the old bootstrap is not supported by the current observed frontier. Root count should follow verified READY outcomes: likely one coupled FVS repair owner, plus independently bounded planning/contract work if authorized; remaining product Goals should follow actual gap and path inspection. This is an inference, not a dispatch instruction.

## PENDING / NOT_OBSERVED

- Current authorization to repair `PROB-ROOT-O-RECERT-001`; the lineage memo says repair was unauthorized at the time of its reviewed handoff.
- Current disposition of `PROB-ROOT-O-012` on any later candidate; the handoff summary reports it blocked, not its current state.
- Exact path list and candidate SHA for a newly authorized Root-O repair; this assessment intentionally did not check out sibling refs or inspect their source.
- Current call graph and exact module/file boundaries between semantic index core, multi-source retrieval, and editorial pipeline.
- Which of the hypothesized A–D milestone outcomes remain owner-authorized and READY after current integrations.
- Current portfolio-wide Problem Catalog beyond the two explicitly referenced Root-O IDs; no catalog was inspected in this lane.
- Independent ChatGPT survey findings/paths were not inspected or relied upon.

## Stale / superseded distinctions

- Root-N “candidate ready for Root-O” is historical readiness, superseded as a current state by the later Root-O blocked recertification record (`git_lineage.md`).
- Do not conflate Root-N tested candidate `458960a…`, Root-O convergence candidate `d9cd3b5…`, Root-O review subject `79770e7…`, and later evidence tip `19f96fe…`; they represent distinct roles (`git_lineage.md`).
- Bootstrap A–D are hypotheses, not assignments; newer Root-G/H changes make parts of prior source-authorization/temporal scopes stale as fresh root candidates (`authority_handoff.md`; bootstrap handoff §12).
- Gate-0 Issue-12 `NEEDS_WORK` is superseded by Issue-14 synthetic closure; Gate-2 synthetic readiness is not real-workload reliability evidence (`gate0.md`; `gate2.md`).

## Open Problem IDs

- `PROB-ROOT-O-RECERT-001` — reported confirmed and goal-blocking on the review subject; repair authorization remains NOT_OBSERVED.
- `PROB-ROOT-O-012` — reported `BLOCKED_VERIFICATION`; whether still open on a current candidate is NOT_OBSERVED.
- No additional portfolio Problem IDs are asserted by this lane.

## Follow-up questions

1. Is bounded repair of `PROB-ROOT-O-RECERT-001` now authorized, and what exact candidate/base and path set may it change?
2. Does `PROB-ROOT-O-012` remain open on the selected candidate, and can both findings be fixed in one coherent candidate without crossing the frozen Root-N/K interfaces?
3. Which current modules/files implement semantic indexing, multi-source retrieval, and editorial edit planning, and what APIs/schemas are already stable enough to freeze?
4. Is the next Gate-0 work explicitly Pilot-1 planning, or is Gate-0 outside the executable portfolio?
5. What accepted workflow, representative workload, capacity/recovery targets, and execution authorization should govern a Gate-2 evidence run?
6. Which candidate milestones are currently owner-authorized and READY after ROOT-G/H integration, and which are only planning hypotheses?

## Blocker

Survey lane: none. Candidate software-architecture repair: unresolved owner authorization and unresolved current Problem/candidate disposition. No execution recommendation here grants that authority.
