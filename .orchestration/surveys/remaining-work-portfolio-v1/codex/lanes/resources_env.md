# Resource and environment survey

## Question

What current environment, dependency, resource-lease, heavy-execution, and deterministic verification constraints govern remaining work and candidate Goals?

## Exact refs/files inspected

- Checkout: `planning/remaining-work-survey-codex-v1`, HEAD/base `72c71b7474968fa2dc88ecf9145489226a4cc986`; only this report is written.
- `docs/portfolio/portfolio-v1/resource-policy-v4.yaml` (current machine-readable policy; schema 4).
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md` §§1, 7–9, 14–18, 22–24, 29 (execution-first, model routing, rolling frontier, heavy-resource separation, bounded remediation, deterministic handoffs).
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md` and `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md` (lane/environment constraints, checkpoint and verification expectations).
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md` (synchronization gates; relevant to deterministic verification and any future push).
- `docs/superpowers/plans/2026-09-24-routine-development-prerequisite-recovery-policy.md` and `docs/superpowers/specs/2026-09-24-routine-development-prerequisite-recovery-design.md` (recovery authority rationale and narrower-scope exceptions).
- `docs/superpowers/plans/2026-09-25-root-g-real-source-temporal-revision-closure-implementation-plan.md` (T00 environment preflight, required imports/tests, verification commands, no media/model/network restrictions).
- `docs/superpowers/plans/2026-09-25-root-h-workspace-source-authorization-implementation-plan.md` (stdlib-only verification path, optional pytest, no-network plan constraints).
- Historical execution evidence sampled for environment variation: `docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/lanes/verifier-qc.md`, `docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/task5-tests.md`, `docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/task4-review-fix.md`, and `docs/experiments/2026-09-21-local-semantic-real-pilot-report.md`.
- Cross-lane context only: `.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/authority_handoff.md` and `git_lineage.md`; no independent ChatGPT survey paths inspected.

## VERIFIED

- **Fact — current lightweight orchestration:** policy v4 specifies adaptive dependency-safe roots, isolated branches, no fixed child quota, and Codex requested family LUNA / medium with a concrete model resolved and frozen per Goal. Heavy work is separately controlled from logical agent concurrency (`resource-policy-v4.yaml` keys `root_writers`, `reasoning_subagents`, `codex`).
- **Fact — heavy capacity:** both `heavy_local_exec` and `ffmpeg_or_model_heavy_exec` use `SERIAL_OR_EXPLICIT_LEASE`; each allows at most one concurrent execution absent new measurement (`resource-policy-v4.yaml:40-46`). Logical parallel roots do not expand that limit (`THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md` §17). Do not schedule concurrent heavy local-model, FFmpeg, GPU/MPS, or equivalent work without a documented lease/measurement.
- **Fact — routine prerequisites:** a missing ordinary development/test prerequisite is ENABLE work, not a terminal blocker by default. Root owns continuity, child returns exact prerequisite failure, and recovery proceeds through current Goal environment, known project environments, compatible local/cache, serialized shared environment, Goal-local environment, permitted project-local install/sync, then retry (`resource-policy-v4.yaml:48-60`).
- **Fact — mutation/network boundary:** shared environment reads may coexist; shared mutation is serialized under ENV_ADMIN and workers may not directly mutate it (`resource-policy-v4.yaml:62-65`). Goal-local project/user environments may be created/repaired; environment artifacts are not committed (`:67-72`). Public package registry retrieval is authorized only for routine dev prerequisites. Provider/model activity, checkpoint downloads, protected-media retrieval, private-registry credentials, and unrelated network remain unauthorized (`:74-82`). System package managers, sudo, and Homebrew mutations are not automatically authorized (`:84-90`).
- **Fact — task-specific narrower boundaries:** Root G plan prohibits dependency download, media/model/provider/network execution and real-media execution for its bounded task (§Global Constraints); preflight asks to record the exact interpreter and environment recovery evidence (Task 0). Root H plan is stdlib-only and no-network; its test can run directly via Python, pytest optional. These narrower plans govern those tasks where applicable. Gate-0 Rev18 has an explicit narrower frozen no-install/no-download boundary per policy/design and AGENTS instructions.
- **Fact — TDD/environment distinction:** import, collection, or missing-tool failures are not behavioral RED. Test efficacy may be recovered after implementation, while chronological RED remains `NOT_OBSERVED` (`resource-policy-v4.yaml:92-95`; prerequisite recovery plan, Global Constraints). Environment enable work does not consume the product remediation generation budget (`:98-105`).
- **Fact — historical environment variability:** historical lanes report missing pytest/PIL in one environment, missing pytest in another, and unavailable pytest in another; other task records show a Python 3.14 project venv. These are historical lane-specific observations, not proof of the current Goal runtime (`verifier-qc.md`, `task5-tests.md`, `task4-review-fix.md`). The local semantic pilot report records a frozen model/MPS run for an authorized single file, but does not prove current machine capacity, broad quality, or egress denial (`2026-09-21-local-semantic-real-pilot-report.md:13,41`).
- **Fact — deterministic verification expectations:** execution protocols require focused tests, deterministic/static checks, secret/Git safety, and verification-before-completion; before a branch push run workspace verifier and secret audit, and synchronize/check remote state (protocols §§1, 12, 18–22; `MAIN_AGENT_SYNC_PROTOCOL.md`). Root G plan names focused and broader pytest commands plus `scripts/verify-workspace.sh`; Root H gives stdlib direct-run tests. These are prescribed entrypoints, not executed evidence in this survey.
- **Inference — unresolved resource availability:** policy provides ceilings and recovery authority, but inspected current artifacts do not establish active lease records, current GPU/MPS/CPU/memory availability, exact Goal Python interpreter/dependencies, or current shared-environment ownership. Existing historical runs cannot supply those live facts.

## PENDING / NOT_OBSERVED

- Current execution environment path, Python version/interpreter, installed dependency inventory, pytest/Pillow/NumPy availability, and whether a compatible cache/environment exists: **NOT_OBSERVED** (no runtime/import commands run in this survey).
- Current heavy-resource lease/occupancy, machine capacity measurement, and any authorized exception above concurrency 1: **NOT_OBSERVED**. No lease artifact was found among the specifically inspected policy/planning files; this is not proof none exists elsewhere.
- Current root Goal's exact deterministic test matrix and task-specific environment constraints beyond inspected Root G/H plans: **NOT_OBSERVED**; root must bind them to selected capability and latest handoff.
- Current verifier and secret-audit results at this HEAD: **NOT_OBSERVED**. Their required use before an authorized push does not mean they have been run.
- Whether current resource policy has changed remotely after the locally observed base: **NOT_OBSERVED** (no network/fetch was run by this lane).

## Stale / superseded / scope cautions

- `resource-policy-v3.yaml` is superseded by v4 for current ordinary-development process; preserve v3 as historical evidence. Older records that say pytest/dependency installation was unauthorized remain truthful for their then-authority/runtime and must not be rewritten as present-day policy.
- Older individual lane statements such as “no dependency installation was authorized” are historical execution scope, not a general current restriction. Conversely, current v4 routine prerequisite authority does not override a narrower Goal/Gate plan; notably Gate-0 Rev18 remains frozen no-install/no-download.
- Root G plan’s explicit no dependency download is narrower than general v4 for its specified execution, and Root H’s no-network, stdlib-only contract is likewise specific. Do not apply the general recovery ladder to expand those tasks.
- Historical local semantic model/MPS pilot is not a standing lease, current runtime measurement, archive permission, or cloud-egress proof.

## Remaining-work / shared-contract / dependency / parallelism / candidate-Goal implications

- **Recommendation:** at each candidate Goal start, resolve and record the interpreter/runtime, environment path, dependency availability, exact authorized recovery scope, and deterministic verification commands. If something routine is missing, root should follow v4 recovery; distinguish prerequisite repair from behavior RED.
- **Recommendation:** maintain a single ENV_ADMIN owner for any shared-environment mutation. Allow concurrent reads, but queue shared writes; use independent Goal-local environments when useful and within the narrower Goal contract.
- **Recommendation:** treat heavy execution as a separate serialized lane/lease from code/test concurrency. Keep at most one heavy local model/FFmpeg task active unless a current measurement and explicit lease support otherwise; schedule lightweight coding, synthetic fixtures, stdlib tests, static checks, and independent path-disjoint work in parallel where the dependency graph allows.
- **Inference:** candidate work involving real-source preview and semantic/local-model validation is likely to consume the same heavy execution resource; it should be a gated dependency edge and not overlap with another heavy job. This requires a current resource check before READY dispatch.
- **Recommendation:** freeze shared contracts before parallel implementation: current resource-policy v4, runtime/dependency lock or declared dependency contract (if any), verifier interfaces, temporal/source identity contracts, and Goal-local test entrypoints. A newly necessary lockfile/dependency/shared verifier change should be recorded as a contract delta with consumers and tests, not silently introduced by a lane.
- **Fact:** current policy authorizes no automatic provider calls, model/checkpoint acquisition, protected-media retrieval, production export, or Gate promotion. Any candidate Goal relying on those is not READY under this resource policy alone.
- **Recommendation:** deterministic acceptance should be capability-scoped: focused unit/integration/adversarial tests, relevant static/schema/artifact checks, workspace verifier, secret audit, `git diff --check`, and exact branch/remote comparison as applicable. Do not infer completion from a historical pass or from a clean merge alone.

## Open Problem IDs

- **NOT_OBSERVED:** no current machine-readable Problem catalog or current resource/environment Problem ID appeared in the inspected files. Historical pytest/PIL gaps are lane-specific observations, not automatically live Problems.
- Cross-lane lineage report records `PROB-ROOT-O-012` / `PROB-ROOT-O-RECERT-001` as software-verification/root-O issues; this survey did not inspect their full artifacts and cannot classify them as environment Problems. Resource survey itself identifies no confirmed current environment Problem.

## Blocker state

- **Blocker: none established in this read-only survey.** Runtime availability and any active heavy lease remain NOT_OBSERVED prerequisites for scheduling actual execution, not proven hard blockers.

## Follow-up questions

1. Which Goal-local/project environment and exact Python interpreter should be the continuity environment for the next execution Goal, and what dependencies are already present?
2. Is there a current lease/measurement ledger for CPU, GPU/MPS, local model, and FFmpeg execution, and who owns granting an explicit exception?
3. Which milestone’s deterministic acceptance matrix and verifier/secret-audit results should be frozen at its exact base before dispatch?
4. Are any current open Problems specifically tied to missing prerequisites or heavy-resource capacity, with durable IDs and root-cause state?
