# VIP Stitch Loop operating handbook

Status: proposed governance documentation. This document grants no product execution, integration, deployment or Gate promotion authority. The [portfolio snapshot](VIP_PR_PORTFOLIO_20261225.md) records the observed PR heads and routing decisions. The [campaign ledger](https://github.com/Centaurioun/video-intelligence-pipeline/blob/952b7ff1c45e093ddba2e5593d40c04bfa02cb4c/docs/agent-runs/vip-stitch-campaign-01/DISPOSITIONS.md) preserves historical technical dispositions and evidence boundaries.

## Authority and attribution

The Owner grants authority. ChatGPT acts as Principal Architect within the Owner's stated scope. Stitch researches findings and can create bounded candidate PRs. Codex independently qualifies exact revisions and integrates only under explicit authority. Antigravity may provide separately attributed engineering work. A GitHub account name is not proof of who wrote a comment or authored a change.

Prefix technical communications with `VIP Principal Architect — ChatGPT`, `VIP Independent Qualification — Codex`, or `VIP Engineering Agent — Antigravity` as applicable. Stitch bot identity identifies its GitHub account. Record human Owner decisions separately from agent recommendations. Do not attribute comments to the Owner based on the account name.

## Loop operating model

The Owner reports five custom Loops and three shared skills. Automatically generated Loops sometimes acquired suitable skills automatically. The custom Loops initially had no attached skills, and Stitch subsequently reported binding the three shared skills to all five. These are reported observations; authenticated configuration readback remains separate evidence.

The reported initial limit was approximately five findings per Loop. Discovery should cover material problems without an arbitrary fixed count. Bound implementation by evidence, overlap, priority and dependencies. Preserve genuinely different alternatives. The first reported campaign produced 47 candidate PRs for 22 problems. Automatic PR creation is Owner-approved. Automatic merge and protection bypass are prohibited. New Loop or skill configuration changes require the appropriate separate authority.

## Labels

One primary workflow label per applicable PR. Labels route work and carry no integration authority.

| Label | Color | Meaning |
|---|---|---|
| `vip:triage` | fc22f4 | Current candidate requires review |
| `vip:compare` | 66330d | Compare with alternatives or integrated code |
| `vip:deferred` | fbca04 | Valuable or preserved, outside current execution |
| `vip:refine` | 1d76db | Targeted refinement required |
| `vip:verify` | 5319e7 | Independent qualification required |
| `vip:accepted` | 0e8a16 | Exact reviewed head eligible for separately authorized integration |
| `vip:integrated` | 006b40 | PR merged into the recorded target; scope is the PR only |
| `vip:blocked` | b60205 | Dependency, evidence or authority blocks progress |
| `vip:obsolete` | 6b7280 | Reviewed rejection or full supersession |

Technical labels use the relevant content and changed paths. Apply multiple only when materially relevant.

| Label | Color | Meaning |
|---|---|---|
| `area:retrieval` | 0052cc | Video search and ranking |
| `area:temporal` | 006b75 | Source timing, PTS and playback |
| `area:native` | 7057ff | macOS application and native interactions |
| `area:mcp` | 5319e7 | MCP tools and schemas |
| `area:performance` | d4c5f9 | Runtime and resource consumption |
| `area:persistence` | bfdadc | Storage, indexes and artifact durability |
| `area:trust` | b60205 | Authorization and integrity |
| `area:architecture` | c5def5 | Shared design and contracts |
| `area:testing` | c2e0c6 | Tests and independent qualification |
| `area:ci` | 0366d6 | CI and build workflows |
| `area:research` | fef2c0 | Research and evaluation |

| Supplementary label | Color | Meaning |
|---|---|---|
| `vip:rc03` | 8250df | RC03 target or material RC03 scope |
| `vip:alternative` | c5def5 | Alternative to a shared finding |
| `vip:stale-review` | d93f0b | Current head differs from recorded review |
| `vip:historical` | bfd4f2 | Historical record retained |
| `vip:partial-integration` | e99695 | Successor covers only part of the proposal |
| `vip:stitch` | 4285f4 | PR opened by the Stitch bot; enables the Stitch Research view |

Preserve standard GitHub labels. A merged PR establishes a merge into its recorded base, which may be an integration branch. It does not certify the entire product. Closed unmerged records retain their history and receive no automatic acceptance. Historical open branches remain preserved until specifically reviewed. A changed head invalidates prior acceptance. Record head, base, finding, evidence, successor coverage, remaining work and reconsideration conditions.

## Project views

Use the existing VIP Product Roadmap & Execution project. Its Status field is the shared workflow field. Keep existing Area and Evidence Status fields and historical records. Labels supply technical scope and PR routing. Do not equate a project status with technical acceptance.

- **02 · Roadmap & Milestones** retains roadmap and Gate context. Gate 3 remains parked and separately authorized.
- **06 · PR Management** shows open repository PRs.
- **07 · Stitch Research** shows bot-origin PRs through `vip:stitch`.
- **08 · RC03 Native Product** uses `vip:rc03`. RC03 integration is separate from main and installed runtime acceptance.
- **09 · Architecture & Reliability** selects architecture, trust or persistence labels.
- **04 · Reviews & Blockers** provides the qualification queue using In Review and Blocked statuses.
- **03 · Backlog & Ideas** retains deferred work using Backlog and Inbox.
- **10 · Completed Work** selects `vip:integrated`. Inspect the PR target and merge identity for coverage.
- **01 · Execution Board** and **05 · All Work** remain available for existing records.

Open PRs and merged PRs are included in the project snapshot. Closed unmerged PRs remain in GitHub and the portfolio register without being added as completed work. Existing project items and fields were preserved. View filters are saved using the GitHub Projects API. The project is private. There is no automatic PR ingestion or synchronization installed by this document.

## Feedback and six-cycle refinement

For an explicitly selected finding, use six cumulative cycles.

1. Scope the finding, authority, alternatives and no-change option.
2. Inspect the exact head, base, changed files and historical evidence.
3. Specify invariants, failure cases, compatibility and acceptance tests.
4. Request a bounded Stitch candidate with non-goals and a stop condition.
5. Independently review the new SHA and run permitted synthetic checks.
6. Record convergence, residual risks and the disposition. Stop if evidence or authority is insufficient.

These cycles describe the operating method. They do not claim six completed reviews for every PR. A feedback comment must name the agent, exact head/base, defect, governing contract, requested change, acceptance checks and stop condition. Request the successor SHA and limitations. Do not comment merely to classify, or trigger refinement on deferred work.

## Evidence and platform limitations

The portfolio snapshot is time-scoped. Its routing labels are triage decisions informed by public PR metadata, changed-file lists and the prior campaign ledger. They are not fresh full-code certifications. Historical and unreviewed cases remain subject to exact-head review. Recheck head and base before any future integration. Green CI or a bot report alone does not establish acceptance.

Label changes can coincide with bot activity. Compare before and after heads and timestamps before attributing causality. No causality is established by timing alone. CLI and MCP capability differences, delayed triggers, retries, and actual Loop configuration remain incompletely qualified. Do not expose credentials or protected source material in public PRs.

Preserve immutable source custody, integer PTS and rational timebase, evidence classes and NOT_OBSERVED states. Native, model, real archive and operational trust qualification require separate authority. No deployment, automatic merge, Gate promotion or product implementation is authorized here.
