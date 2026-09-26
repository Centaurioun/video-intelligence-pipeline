# Alternative portfolio design survey

## Question

Does the current evidence support a broad multi-root product portfolio, or a smaller gated portfolio that resolves the live safety/correctness blocker first while keeping separately authorized, independent work available?

## Inspected refs and files

- Checkout: `planning/remaining-work-survey-codex-v1`, `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`; current HEAD equals the base. This lane observed an existing untracked `.orchestration/surveys/` tree and is adding only this report.
- Current process/authority: `docs/INDEX.md`; `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`; `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`; `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`; `docs/portfolio/portfolio-v1/resource-policy-v4.yaml`; `docs/superpowers/specs/2026-09-23-execution-portfolio-orchestration-design.md`.
- Current-state/lineage findings from sibling Codex survey memos: `.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/authority_handoff.md`, `git_lineage.md`, `root_o_state.md`, `gate0.md`, `gate1.md`, `gate2.md`, `gate3.md`, `vip_fvs.md`. These are treated as bounded lane evidence; their cited underlying refs were not independently re-opened for this alternative-design analysis. Independent ChatGPT survey paths were not inspected.
- Root-O references recorded in `root_o_state.md` and `git_lineage.md`: final recertification ref `19f96fe41852ef1856e608c86107992ae54111e1`; reviewed subject `79770e70472b261b94dd53acaf0b13a4ba720a57`; remediation convergence ref `b0f8fdcbad486a39278a91c13f39c01d8f9f7d65` with candidate `d9cd3b5275715821e39465d1ec5bc7d1dd84723b`; remediation attempt ref `30ba5837a20885f262aff49338789b4b61a0be64`; remote-only test delta `13e42a16aaae9ee117abd30059bf56079617695d`.
- Gate-1 and Gate-2 controller/receipt/plan refs and Gate-0/3 evidence are listed in their respective sibling memos. This report did not execute product tests, inspect media, fetch remotes, or validate unobserved ref updates.

## VERIFIED facts

- **Fact — execution process favors dependency-safe work, not a fixed root count.** Throughput protocol §§1–5 calls for BUILD/ENABLE/REPAIR, Goal-sized capabilities, exact bases and exclusive ownership, and dispatch only where the portfolio DAG permits. Resource policy v4 sets heavy local/FFmpeg execution to serial or explicit lease, max one absent new measurement.
- **Fact — Root-O has a load-bearing unresolved defect on the latest cited review subject.** The final recertification handoff at `19f96fe4...` records `PROB-ROOT-O-RECERT-001`: direct calls to exported `prepare_real_source` bypass owner-envelope validation. It is a review-only result, with no repair authorized in that recertification lane. The surveyed remediation attempt at `30ba5837...` is `BLOCKED_ENVIRONMENT`, reports no product/test candidate, and has behavioral RED `NOT_OBSERVED` because the required Python 3.11.9 runtime was unavailable under that task's narrower constraint.
- **Fact — a remote-only test delta is not an accepted candidate.** The local remediation handoff did not establish authorization or implementation status for the additional tests at `13e42a16...`; these must be reconciled before reuse. Root-O's prior `PROB-ROOT-O-012` convergence was blocked, while its later reviewed subject includes a temporal successor. Candidate, test evidence, and review subject are distinct SHAs.
- **Fact — there is no evidence for a broad Gate-led execution wave now.** Gate-0 T00–T11 is recorded as `M3_SYNTHETIC_READY`; Pilot 1 is not activated and its remaining activation path is authority-gated (gate0 memo). Gate-1 is `M3_SYNTHETIC_READY`, but real benchmark execution depends on an accepted Gate-0 terminal receipt, frozen preregistration, corpus/reviewer assignments and separate authorization (gate1 memo). Gate-2 is explicitly parked pending owner portfolio direction and its noted dependencies/decisions (gate2 memo). Gate-3 is `FUNCTIONAL_PROTOTYPE_COMPLETE — PARKED FOR OWNER PORTFOLIO DIRECTION`; no continuation authority is established (gate3 memo).
- **Fact — historical candidate blocks are stale as a schedule.** The 9/24 bootstrap handoff's pre-substantive status is superseded by later G/H merges at HEAD, and Root-N work is followed by Root-O remediation/recertification records. The repository's portfolio design itself says planning does not grant execution authority.
- **Fact — canonical-main integration and later-Gate promotion remain separate owner decisions.** Current protocols prohibit roots from mutating main; Root-O records do not authorize canonical-main integration or Gate promotion.

## PENDING / NOT_OBSERVED

- **Not observed:** current owner/controller ruling that authorizes or declines a bounded repair of `PROB-ROOT-O-RECERT-001` and resolves the runtime constraint for its task.
- **Not observed:** whether `13e42a16...` is authorized, what candidate its tests target, or whether its changes are durable/accepted.
- **Not observed:** the fresh live remote state, S0/S1 portfolio bootstrap completion, current portfolio manifest, and complete local branch/worktree dispositions; this lane did not fetch or administer refs.
- **Not observed:** independent verification or current-day test passes for the cited Gate/root candidates. Existing pass/failure statements are attributed to their records, not freshly reproduced here.
- **Not observed:** an authoritative shared Problem Catalog covering all gates. Use only named IDs in durable evidence; absence from inspected memos is not proof that no other Problems exist.
- **Not observed:** owner selection of any Gate-1 benchmark question, eligible data/corpus, reviewers, model/provider, or real-run authority.

## Stale or superseded evidence

- The early 9/24 handoff's no-substantive-work/bootstrap snapshot is stale against observed 9/25–26 Root G/H and Root-N/O lineage. It remains useful for authority boundaries, not current schedule state.
- Root-N's “ready for Root-O” candidate is superseded as the latest status by the Root-O blocked recertification state; it remains the tested integration provenance. Root-O convergence candidate `d9cd3b52...`, temporal successor `79770e70...`, and final review ref `19f96fe4...` represent different states and must not be collapsed into “latest candidate.”
- Historical Gate-0 Issue #12 needs-work findings are superseded by Issue #14 synthetic closure evidence; that evidence does not activate Pilot 1 or establish real-media readiness.
- Historical Gate-3 “no implementation” claims and initial plan-remediation states are superseded by the integrated prototype/FVS evidence. That later evidence does not reopen Gate-3 work or promote maturity.
- Older candidate A–D portfolio sketches, four-Gate topology, and review-wave expectations are not current executable task packets where current portfolio policy supersedes them.

## Alternative organization and implications

### Recommendation — gated two-track portfolio

Use a **serial safety/correctness track plus a small optional independent-preparation track**, rather than launching several broad product roots immediately.

1. **Track A: Root-O authorization-boundary closure (first executable milestone, conditional on authority).** Resolve the exact task-specific Python/runtime constraint and adjudicate `13e42a16...`; then bind one candidate SHA, own the `prepare_real_source` API and its CLI/reload paths under one writer, test the direct-service envelope and selected-stream binding, and run fresh verification/recertification on that exact candidate. This is the current load-bearing defect and touches shared authorization behavior, so splitting its implementation across roots would increase contract risk. Do not treat this recommendation as new repair authority.
2. **Track B: independent synthetic Gate-1 preparation (optional, only if the owner wants it).** Candidate work may prepare alternative preregistration questions/estimands or a corpus/reviewer procedure on disjoint artifacts. It must remain reversible and synthetic/desk-based, cannot choose the final scientific question or claim a real benchmark, and must not contend for heavy local runtime. It is not a dependency for Track A.
3. **Park broad Gate execution branches.** Do not schedule Gate-0 activation, real Gate-1 comparison, Gate-2 expansion, Gate-3 continuation, or canonical-main integration from this evidence alone. Each has an explicit authority, upstream receipt, owner-direction, or promotion boundary. Reconsider only on a specific new owner decision or a valid dependency artifact.

**Inference:** this structure reduces overlapping roots around shared authorization, temporal, verifier, and receipt surfaces while retaining real parallelism where outputs are disjoint. It also avoids using the Gate labels as a portfolio decomposition when current remaining work is governed by capability and authority dependencies.

### Dependency and parallelism shape

- The immediate Root-O sequence is a hard dependency chain: authority/runtime resolution → candidate/test-delta adjudication → single-owner repair → focused verification → fresh recertification. If the authority/runtime issue cannot be resolved, park this branch; do not label the environment absence as behavioral RED.
- Gate-1 **preparation** can be independent of Root-O only if it owns distinct files and uses no real corpus, provider, model request, or heavy execution. Gate-1 **real comparison** remains downstream of an accepted validity-bearing Gate-0 receipt plus owner-authorized frozen preregistration and assigned data/reviewer roles.
- No concurrent edits should target Root-O's VIP-FVS service/auth envelope, workspace verifier/source-authorization records, canonical temporal/provenance contracts, shared manifests, or schemas until an ownership map and contract freeze are explicit. Cross-cutting verifier, receipt, QC, and temporal changes should be one writer or intentionally sequenced.
- Heavy local or FFmpeg/model work is serial/max one absent a new accepted measurement. Logical worker concurrency does not raise this resource ceiling.
- Canonical-main observation, execution-branch durability, acceptance, and integration are separate states. A candidate can be verified on an authorized execution branch without implying main merge, Gate promotion, or production readiness.

### Candidate-Goal implications

- **Preferred next Goal, if authorized:** a bounded milestone for `PROB-ROOT-O-RECERT-001` that includes runtime/authority recovery, adjudication of the remote-only test delta, direct-service authorization-boundary repair, and fresh exact-candidate verification. Entry criteria: explicit task authority, exact base/candidate, sanctioned runtime path, exclusive paths, and durable Problem linkage. It should not include unrelated Gate-2, Gate-0 activation, or canonical-main integration work.
- **Optional separate Goal:** Gate-1 synthetic preregistration preparation, with deliverables limited to alternative question/estimand and corpus/reviewer protocol artifacts; specify that owner choice, real data authorization, and scored execution are out of scope.
- **Not current candidate Goals:** Gate-0 Pilot activation, Gate-1 real benchmark, Gate-2 continuation, Gate-3 hardening/promotion, or product integration to main. Their absence from this recommendation is a consequence of recorded boundaries, not evidence those capabilities are permanently unnecessary.

## Shared-contract implications

- **Fact:** the highest-risk shared surface is the real-source authorization envelope at the VIP-FVS service/API/CLI boundary. `PROB-ROOT-O-RECERT-001` specifically alleges exported-service bypass; fixing only a CLI path would not address the finding.
- **Fact:** Root-O's earlier remediation also involved source authorization records, amendment links, and temporal parsing, demonstrating that nearby policy/provenance surfaces have dependencies and frozen constraints.
- **Recommendation:** freeze exact contract/schema/manifest inputs for the repair; declare service entry points, direct and CLI callers, expiry/digest/stream binding, and test coverage in one ownership packet. Any necessary shared-surface expansion must be recorded as an explicit contract delta before coding.
- **Recommendation:** keep Gate-1 preparation out of canonical/shared schemas unless a concrete incompatibility is demonstrated and separately authorized.

## Open Problem IDs

- `PROB-ROOT-O-RECERT-001` — confirmed load-bearing direct-service authorization bypass; unresolved in the latest inspected recertification record.
- `PROB-ROOT-O-012` — prior VIP-FVS temporal parsing/alias issue; successor repair is present in the reviewed base, but final independent disposition/closure was not observed. Preserve as a dependency/question until the exact selected candidate's evidence closes it.
- `PROB-ROOT-O-001` — Gate-2 semantic workload validation issue; a repair candidate is present in convergence history, but final acceptance/closure was not observed because recertification did not start.
- `PROB-ROOT-O-002` — source-authorization link issue; accepted remediation/ratification is recorded, so do not schedule it as an open blocker absent contradictory newer evidence.
- `PROB-ROOT-O-007` — explicitly outside the cited remediation package; do not reopen under that authority.
- No Gate-specific stable Problem IDs were found in the inspected Gate memos for the remaining readiness/dependency conditions. Do not invent identifiers for them.

## Recommended follow-up questions

1. Does the owner authorize the bounded repair/remediation of `PROB-ROOT-O-RECERT-001`, and what task-specific runtime recovery is permitted?
2. Is `13e42a16...` an authorized continuation? If so, what exact candidate SHA and test contract does it bind to?
3. Should a separate Gate-1 synthetic preparation Goal be commissioned while Root-O is gated, or should all available capacity stay on currently executable product work?
4. What exact accepted Gate-0 receipt and owner-authorized preregistration would establish the Gate-1 real-comparison entry condition?
5. Which exact root candidate SHA, Problem dispositions, and verification evidence should control the next portfolio manifest, given the distinctions among `d9cd3b52...`, `79770e70...`, and `19f96fe4...`?

## Handoff

- `STATUS=COMPLETE` (read-only survey)
- `PORTFOLIO_ID=remaining-work-portfolio-v1`
- `GOAL_ID=codex-remaining-work-survey-v1`
- `LANE_ID=alternative_designs`
- `BRANCH=planning/remaining-work-survey-codex-v1`
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986` (no commit created)
- `CHANGED_PATHS=.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/alternative_designs.md` (only intended write)
- `CONTRACT_SHARED_SURFACE_DELTA=NONE` (survey only)
- `TESTS=NOT_RUN` (survey task)
- `OPEN_PROBLEM_IDS=PROB-ROOT-O-RECERT-001; PROB-ROOT-O-012; PROB-ROOT-O-001; PROB-ROOT-O-002 (closed by cited ratification; monitor only); PROB-ROOT-O-007 (deferred/out of scope)`
- `BLOCKER=NONE_FOR_SURVEY; future Root-O implementation is authority/runtime gated`
