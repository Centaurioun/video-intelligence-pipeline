# Goal C lane: Git lineage and ancestry census

- Lane: `LINEAGE` (read-only survey; this report is the sole lane artifact)
- Survey base: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- Worktree branch: `survey/ccv1-lineage`
- Remote snapshot: fetched from `origin` with `git fetch --prune origin` during this survey (2026-09-27, Europe/Istanbul)
- Scope: Root I/J/K/L/M, Root N, Root-O variants, Gate-0 recovery, Gate 1/2/3, persistent-index, semantic/multi-source, editorial, and admin targets named in Goal C.

## Evidence boundary

`origin/main` resolved to the survey base SHA. Candidate refs below are reported as immutable Git refs/objects observed after fetch. A ref proves that a commit is reachable by that ref at fetch time; it does not prove that an agent, worktree, process, or task is live, accepted, or still being edited. No active writer worktree was inspected. Local worktree/process liveness is `NOT_OBSERVED`.

Commands used: `git status --short --branch`; `git rev-parse HEAD`; `git fetch --prune origin`; `git branch -a --verbose --no-abbrev`; `git for-each-ref --format='%(refname:short) %(objectname)' refs/remotes/origin`; `git rev-list --left-right --count origin/main <ref>`; and `git merge-base --is-ancestor <ref-a> <ref-b>`. Full SHAs are retained below.

## Mainline relation and named candidate refs

Every listed Goal C execution ref has `origin/main` as an ancestor (`origin/main...<ref>` left/right count begins with `0`). The count after the tab is the number of commits reachable from that ref and not from main.

| Candidate family / remote ref | Head SHA | Ahead of main | Lineage observation |
|---|---|---:|---|
| Root I runtime closure: `origin/execution/software-architecture-completion-20260925-v1/root-i-gate0-runtime-closure` | `9a71350365d94e296255991d9628aeaf213bf459` | 24 | Main ancestor; independent of Root J head by ancestry test |
| Root J Gate-1 framework: `origin/execution/software-architecture-completion-20260925-v1/root-j-gate1-framework-closure` | `5cc12163cb251b3fc0b48d5785f5690a1701342e` | 32 | Main ancestor; independent of Root I head by ancestry test |
| Root K semantic/multisource: `origin/execution/software-architecture-completion-20260925-v1/root-k-semantic-multisource-closure` | `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f` | 5 | Main ancestor; ancestor of Root L head |
| Root L Gate-2 reliability: `origin/execution/software-architecture-completion-20260925-v1/root-l-gate2-reliability-completion` | `10d496d723fcee601fe6e274e5325a3591fb74a9` | 27 | Main ancestor; descends from Root K; independent of Root M head |
| Root M editorial/render/QC: `origin/execution/software-architecture-completion-20260925-v1/root-m-editorial-render-qc-closure` | `b6265e3d758b7d66937852165f7432f78b22a170` | 52 | Main ancestor; ancestor of Root N head |
| Root N software torrent integrator: `origin/execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator` | `d9533a4f1998717984f5cb1e46e6259da54ec2ef` | 160 | Main ancestor; descends from Root M; independent of Root O cold-closer head |
| Root O cold closer: `origin/execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer` | `df100616ed292c4e0b546bbbb080ea26913749be` | 158 | Main ancestor; independent of Root N head |
| Root O final recertification: `origin/execution/software-architecture-completion-20260925-v1/root-o-final-recertification-v1` | `19f96fe41852ef1856e608c86107992ae54111e1` | 165 | Main ancestor; independent of cold-closer and convergence heads |
| Root O temporal successor remediation: `origin/execution/software-architecture-completion-20260925-v1/root-o-r1-temporal-successor-remediation` | `79770e70472b261b94dd53acaf0b13a4ba720a57` | 164 | Main ancestor; ref observed |
| Root O authority-boundary remediation: `origin/execution/software-architecture-completion-20260925-v1/root-o-recert-001-authority-boundary-remediation-v1` | `13e42a16aaae9ee117abd30059bf56079617695d` | 176 | Main ancestor; ref observed |
| Root O remediation convergence: `origin/execution/software-architecture-completion-20260925-v1/root-o-remediation-convergence-v1` | `b0f8fdcbad486a39278a91c13f39c01d8f9f7d65` | 165 | Main ancestor; independent of final-recertification head |
| Root O Gate-2 remediation: `origin/execution/software-architecture-completion-20260925-v1/root-o-remediation-gate2-001` | `59309b8ad5c1854fdd78320ec1c1f88c558f1a3e` | 162 | Main ancestor; ref observed |
| Root O VIP-FVS-012 remediation: `origin/execution/software-architecture-completion-20260925-v1/root-o-remediation-vipfvs-012` | `e3b9aeb961b0c466abb48c5ac3815b61205a3347` | 159 | Main ancestor; ref observed |
| Root O source-auth ordinal remediation: `origin/execution/software-architecture-completion-20260925-v1/root-o-source-auth-contract-ordinal-remediation` | `1fd7d53c3e9c2d75019c1e3a6d13a9d23746365d` | 157 | Main ancestor; ref observed |

Ancestry probes establish a partial order, not an implied total integration sequence: K→L and M→N passed `merge-base --is-ancestor`; I/J, J/K, L/M, N/O-cold, O-cold/final-recert, and final-recert/convergence returned neither-direction ancestry. The latter refs are diverged siblings or branches from a different parent point, not automatically cherry-pickable continuations. Further exact pairwise bases are `NOT_OBSERVED` in this lane.

## Other named target families

Observed remote refs at this fetched snapshot:

| Goal C target | Observed ref(s) and SHA | Classification |
|---|---|---|
| Gate-0 recovery | `origin/execution/execution-portfolio-20260924-v1/g0-rev18` `fbe5b0ca6670aae527ec2fa120eee929ca17ef4d`; `.../g0-rev18-recovery-v2` `84117b6892f9dfa8ec22cd16538c5cdb2f2971ca` | `MEASURED` ref/head existence; branch/tree task liveness not established |
| Gate-1 | `.../gate1-framework` `9b49e35a66d5bdea424eb12d3406bcabdb244773`; controller ref `origin/controller/gate1/portfolio-v1` `fdb39ea358cbf8690321df2790696669818d91d6`; legacy `origin/codex/gate1-task-03` `f01f3fa856cae06eb97c2dd28fe0f578a19cccbd`, `-04` `0ca1d3bcf55767e06ca3de81c191612960ae0065`, `-05` `fbfa35834f258b8c389377083e1850400ed4ec94`, `-06` `85190a20e15a96d4d581f710257004008081f61e` | `MEASURED` refs; no activity inference |
| Gate-2 | `.../gate2-reliability` `4feffa9c376b67f2380e5d391d736c184743c6ad`; `origin/controller/gate2/portfolio-v1` `2ff37268d032af7287fc1f685e0e76f5b7654d2d` | `MEASURED` refs; no activity inference |
| Semantic core / multi-source | `.../semantic-core` `c308fe2b8e2a942bbe995e454c044c284de1b1f4`; `.../multisource-operational-path` `6ce41c7a9204eadace99b552af2b384a78a2cafb`; Root K above | `MEASURED` refs; Root K→Root L ancestry is verified |
| Editorial | `.../editorial-pipeline` `332bce40bae94a636d32e02f82b8467d8ae41645`; `.../real-source-editorial-contract-closure` `3bd32ee2d4b61417ef5a401f1ba88e4004416c63`; Root M above | `MEASURED` refs; no claim of current worktree activity |
| Admin / workspace verifier | `.../workspace-verifier-authorization` `3af399056cf8015da70f69d850ac0688c2a85bb2` | `MEASURED` ref/head |
| Persistent-index | No remote ref name matching `persistent` or `index` was returned by the focused `git for-each-ref` query. Historical object/archival availability was not exhaustively searched in this lane. | Exact current candidate ref `NOT_OBSERVED`; absence from focused remote-ref query is not proof that no recoverable object exists |
| Gate-3 | No Goal C-specific Gate-3-named remote ref was present in the focused portfolio refs above. Several Gate-3-related changes are included in Root M/O scope by their ref subjects and handoff labels, but no single Gate-3 candidate identity was given in the target list. | Dedicated candidate identity `NOT_OBSERVED` |

The planning package reference supplied for Goal C is `01b5d31584143eaefbc2fc9fec7e36ebce8d7b53` (`origin/planning/remaining-work-portfolio-execution-package-v1`). It is a planning ref, not evidence that any target is live. The survey did not inspect its active writer worktrees.

## Missing refs and bounded conclusions

`git fetch --prune origin` succeeded and `git branch -a --verbose --no-abbrev` exposed remote-tracking refs plus local refs, some annotated `[gone]`. A `[gone]` marker means the corresponding upstream ref was not present after this fetch; it does not establish deletion of its objects or absence of a local worktree. Conversely, a remote-tracking ref's existence does not establish liveness. No force update, checkout of candidates, reflog expiry, object pruning, or worktree inspection was performed.

Candidate heads sharing `origin/main` ancestry are compatible with the mainline ancestor, but separate heads may be divergent from one another. The lineage facts alone do not authorize integration or establish acceptance. Missing exact identifiers, full ancestry relationships outside the tested pairs, persistent-index recoverability, local writer liveness, and unadvertised/unreachable objects remain `NOT_OBSERVED`.
