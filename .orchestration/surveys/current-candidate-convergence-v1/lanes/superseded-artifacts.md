# Superseded and historical artifact survey

**Lane:** SUPERSEDED-ARTIFACTS  
**Base:** `72c71b7474968fa2dc88ecf9145489226a4cc986`  
**Ref refresh:** `git fetch --prune origin` completed before inspection.  
**Write scope:** this memo only. No historical artifact or branch was rewritten/deleted.

## Selection rule

Use current approved repository contracts and latest exact branch receipts/handoffs for frontier decisions. Older records remain provenance; their prior status was true at the cited time unless a later exact receipt supersedes it. Never infer acceptance, test success, execution, or authority from a branch name alone.

## Chapter-2A: newer planning family that changes the frontier

The origin refs named in the task were present at refresh. Their immutable tips and classifications are:

| Ref | Tip | Durable terminal evidence | Classification |
|---|---|---|---|
| `origin/planning/chapter2-empirical-program-20260925-v1/2a-anchor` | `e292e4ea966526a2ceec974454e26c40435f6f1f` | Prompt-series/decomposition documents | Planning anchor only; not a frozen protocol decision or empirical execution. |
| `origin/planning/chapter2-empirical-program-20260925-v1/2a-convergence` | `c97e172f342a341f3ceeec2cba37db022a00f52b` | `.orchestration/chapter2-empirical-program-20260925-v1/convergence/2a/handoff.json`, C01–C05 receipts, frozen protocol set and conflict ledger | `2A_FROZEN`, terminal convergence handoff. Zero blocking conflicts; 17 resolved, 3 explicit no-conflict checks, 6 deferred interfaces, 4 conditional prior-evidence items. Not execution, Gate promotion, or 2B binding. Next safe action is owner/coordinator review; `2B_FUTURE_BINDING_REQUIRED`. |
| `.../root-p-gate0-diagnostic-protocol` | `d8e189314736b282e2bcdb840273d1f7ad87989e` | `.orchestration/.../goals/root-p/handoff.json` and Stage 06 receipt | `READY_FOR_OWNER_COORDINATOR_2A_CONVERGENCE_REVIEW`; protocol candidate, not a completed convergence disposition. Scored execution `NONE`. |
| `.../root-q-gate1-benchmark-protocol` | `67f16630a750193949f74cb64033cf810fb628f6` | Root-Q handoff and Stage 06 receipt | `COMPLETE` protocol design; `BENCHMARK_NOT_RUN`, winner `NOT_OBSERVED`, scored execution `NONE`; prior Gate-0 evidence and scored Gate-1 authorization remain required. |
| `.../root-r-gate2-scale-protocol` | `8adf04772d40d6dd1087deb442b7cb5a2ff82f16` | Root-R handoff and Stage 06 receipt | `ROOT_R_TERMINAL_COMPLETE_PENDING_2A_CONVERGENCE`; no scored execution. Several Gate-2 choices remain conditional on prior evidence. |
| `.../root-s-gate3-validation-protocol` | `90a624ffb43b596a71c5dfdd60deb8838f384c69` | Root-S handoff and Stage 06 receipt | `ROOT_S_TERMINAL_COMPLETE_PENDING_2A_CONVERGENCE`; real technical-render QC execution `NOT_OBSERVED`, scored execution `NONE`; agreement/reliability interface selections remain open for convergence. |
| `.../root-t-cross-gate-methods` | `a7bcb67b37e238d5c1b2d21d9004074da13d65d5` | Root-T handoff and Stage 06 receipt | `COMPLETE` common-method defaults; not Gate-specific conflict adjudication, scored execution, or promotion. Its receipt explicitly says an empty Root-T conflict list is not evidence of no P/Q/R/S conflicts. |
| `origin/planning/chapter2-chatgpt-first-empirical-program-v1` | `29454868a4827d05da5618c0ee02050c02d60d1d` | Prompt manifests/reviews, including `2a-convergence/CONVERGENCE_PROMPT_MANIFEST.json` | Prompt and orchestration-source lineage. It is not itself the C05 terminal freeze; use the convergence branch's handoff and exact frozen blobs as the outcome evidence. |

Key immutable cross-check: convergence handoff seals Root P/Q/R/S/T terminal heads and their Stage-06 receipt blob IDs; names the frozen set blobs (`85ec2d69…`, `d8fb9d7b…`, `edbb817d…`); says no blocking conflicts and no empirical results; records owner-accepted immutable Root-O candidate as `NOT_OBSERVED`; and prohibits starting 2B before owner/coordinator review. Thus the completed 2A package is a material current planning frontier, but it does **not** authorize any Gate's scored execution. Root-P's branch-level status remains “ready for … review” even though convergence has consumed its pinned artifacts; do not silently treat that wording as owner acceptance of 2B.

## Root N / Root O: distinct lifecycle events, not interchangeable heads

- The exact Root-N branch `origin/execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator` is at `d9533a4f1998717984f5cb1e46e6259da54ec2ef`. Its durable handoff under `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/handoff.json` pins software candidate `458960a855800ff915a7ab26f7f511f6dcfbf557` and certified closeout-evidence commit `4227eb0434f022040b68f2dbb1b3a7bc145c5a58`; later branch descendants are evidence-only and must not relabel the tested software candidate. The handoff's `root_o_performed:false` describes the Root-N run and is a historical statement, not the current Root-O status.
- Root-O has a separate durable lifecycle. The `survey/ccv1-root-o` memo records its inspected chain and exact older cut points: cold review `df100616…`; remediation convergence `b0f8fdcb…`; final recertification v1 `19f96fe4…` (blocked on `PROB-ROOT-O-RECERT-001` against exact subject `79770e70…`); later authority-boundary remediation at `13e42a16…` was a repair candidate without a Root-O handoff/ledger proving closure. These are immutable historical snapshots, not an acceptance claim for the current ref.
- Do not rank Root-O candidate tips using that older survey alone: refreshed refs include later Root-O execution branches, and current convergence handoff still records owner acceptance as `NOT_OBSERVED`. Resolve the applicable current Root-O terminal receipt and owner disposition at convergence time before selecting an immutable Chapter-1 binding. Neither Root-N's passed environment-partitioned proof nor a Root-O repair branch name supplies that disposition.

## Old Gate-0 M3 and “immediate R1–R4” statements

`docs/project/01_CURRENT_STATE_AND_HANDOFF.md` and `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` retain long Gate-history sections. The Gate-0 `M3_SYNTHETIC_READY` and older “immediate frontier” statements (e.g. older architecture/evidence-semantics review or approval of a revised implementation plan) describe prior Gate state/authority at their recorded dates. They must not override the current top execution-epoch overlays in those files, the current Gate-0 receipt/authorization, or the newer Chapter-2A receipts above. M3 means synthetic readiness only, not real empirical outcome or Gate promotion.

The exact phrase `R1–R4` was not found in the current canonical project handoffs searched. A nearby potentially misleading planning instruction is `docs/superpowers/plans/2026-09-24-routine-development-prerequisite-recovery-policy.md` § “immediate R3 follow-up” (lines 401–412): it is a dated policy-promotion follow-up for a different root/task, not a current portfolio-wide R1–R4 execution queue. Keep any separately supplied R1–R4 list untrusted until its source revision, branch, and task identity are resolved. Do not infer that R1/R2/R3/R4 are open or current from labels alone.

The v1.0 Turkish design report `Video_Intelligence_Pipeline_Raporu_v1.0.md` is explicitly historical design evidence per `docs/INDEX.md` and `AGENTS.md`. Its provider models/prices, FPS, schema, storage, segmentation and product-stack proposals are not current approved facts or execution authority. It remains preserved; use the architecture/specification handoff named in the repository index for current decisions.

## Preserved and archived lineage

`docs/INDEX.md` identifies `archive/history/branch-preservation-v1` as the recovery source for prior planning history and experimental branches. `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` points to `.orchestration/maintenance/branch-hygiene-cleanup-v1/preservation-recovery.json` and warns against recreating deleted branches just because an old document names them. Treat archived/preserved refs as recoverable provenance, not active candidates, absent explicit current ref/receipt selection. The current ref listing also contains many legacy `agent/run-*`, `agent/root-m/*`, and archived Gate-0 refs; their presence does not alter the Chapter-2A classifications above.

## Bounded search/verification

Ran `git fetch --prune origin`; checked exact tips and handoff/stage receipt blobs for all eight requested Chapter-2A refs; inspected Root-N handoff and the existing Root-O survey; searched current project handoffs for old Gate-0 and R1–R4 wording. This is a branch/ref and document-state survey only. No tests, Gate execution, provider/model activity, protected media, or production work was performed.
