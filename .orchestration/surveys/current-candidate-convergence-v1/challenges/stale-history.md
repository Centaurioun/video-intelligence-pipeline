# Goal C stale-history challenge

**Lane:** STALE-HISTORY challenge
**Base:** `4d0b01b075a47cb3b012b3af6a91d1ae3ac3961e`
**Ref refresh:** `git fetch --prune origin` succeeded; `origin/main` remains `72c71b7474968fa2dc88ecf9145489226a4cc986`.
**Scope:** challenge freshness and supersession claims for Root I–N/O, Gate-0 recovery, and Chapter-2A. No active writer worktree inspected.

## Result

No false *current remote-tip* claim was found in the first-wave lineage/superseded-artifact reports for the checked refs. The reports generally preserve the needed distinction between a branch's current evidence head and its immutable software/test subject. Several statements are explicitly historical and should remain read as such. The following exact checks support that result:

| Subject | Fresh fetched ref / exact evidence | Challenge disposition |
|---|---|---|
| Root I | `origin/execution/software-architecture-completion-20260925-v1/root-i-gate0-runtime-closure` = `9a71350365d94e296255991d9628aeaf213bf459`; tip commit is `docs(root-i): final closure durable handoff`. Its `goals/root-i/handoff.json` and `final-closure/FINAL_CLOSURE_STATE.json` are present on this exact tip. | The reported tip is current at fetch. Do not turn closure into absence of residual owner rulings: the same tip records `OWNER_RULING_REQUIRED`, including `V-REPEAT-001` and `F-SANDBOX-001`, and Root-I Problem records. “Closure” means its stated candidate/terminal condition, not that every residual has been resolved. |
| Root N | `origin/execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator` = `d9533a4f1998717984f5cb1e46e6259da54ec2ef`, tip commit `docs(root-n): finalize branch-resolved handoff head projection`. Handoff identifies tested software candidate `458960a855800ff915a7ab26f7f511f6dcfbf557`, certified closeout evidence `4227eb0434f022040b68f2dbb1b3a7bc145c5a58`, and says later evidence-only descendants do not relabel the tested candidate. | Current tip matches the report. `root_o_performed:false` is explicitly scoped to the Root-N run; it is not evidence about current Root-O status. |
| Root O | Refreshed remote `root-o-r1-temporal-successor-remediation` = `79770e70472b261b94dd53acaf0b13a4ba720a57`; `root-o-recert-001-authority-boundary-remediation-v1` = `13e42a16aaae9ee117abd30059bf56079617695d`. The latter descends from the former and its tip adds false-green reload guard tests; it has no Root-O-specific handoff/Problem ledger/verification receipt in the survey's checked path. | Superseded-artifact report correctly names `13e42a16…` as latest meaningful *remote candidate* and keeps it pending exact-head verification/independent recertification. The older `19f96fe4…` blocked recert subject and `79770e70…` repair are historical cut points, not current closure. Current owner acceptance remains `NOT_OBSERVED` in the 2A handoff. |
| Gate-0 recovery | `origin/execution/execution-portfolio-20260924-v1/g0-rev18` = `fbe5b0ca6670aae527ec2fa120eee929ca17ef4d`; `.../g0-rev18-recovery-v2` = `84117b6892f9dfa8ec22cd16538c5cdb2f2971ca`. | Tips match lineage report. The report properly describes these as observed refs and explicitly says branch/tree liveness is not established. They do not supersede current Gate-0 authority merely by existing. |
| Chapter 2A | `origin/planning/chapter2-empirical-program-20260925-v1/2a-anchor` = `e292e4ea966526a2ceec974454e26c40435f6f1f`; `.../2a-convergence` = `c97e172f342a341f3ceeec2cba37db022a00f52b`. | Tips match the survey. The convergence branch contains the terminal `handoff.json`, C01–C05 receipts and frozen set; it classifies 2A as `2A_FROZEN`, records no blocking conflicts/no empirical results, and keeps 2B behind owner/coordinator review. The convergence handoff names owner-accepted Root-O as `NOT_OBSERVED`; the older `root-p` ready-for-review wording is not a later acceptance. |

## Freshness caveats for integration

- Root-N's `current_evidence_head_resolution` intentionally resolves the evidence head with `git rev-parse origin/.../root-n...`; its fixed `software_integration_candidate_sha` remains `458960a…`. A consumer that substitutes the fetched branch tip for that tested candidate would create a false claim.
- A local, non-remote Root-O ref `refs/heads/execution/.../root-o-recert-001-authority-boundary-remediation-v1` resolved to `30ba5837a20885f262aff49338789b4b61a0be64` in this worktree, while the freshly fetched `origin/` ref remained `13e42a16…`. This local object is not evidence that the remote candidate or an accepted Root-O receipt advanced. The report's remote-ref qualifier is therefore material; re-fetch/re-resolve before a later convergence disposition.
- The reports' historical Gate-0/M3 and Root-O cut-point statements are not false when kept time- and subject-bound. Avoid copying them forward as present execution authorization, current candidate heads, or live task states.
- Root-I, Root-N, Gate-0, Root-O, and 2A remote tips above were unchanged by this audit; no evidence here establishes active worktree/process liveness.

## Method boundary

Compared first-wave statements with freshly fetched remote ref SHAs; read the Root-I/Root-N handoff artifacts from their exact tips; inspected Root-O ancestry and tip tree; and checked Chapter-2A anchor/convergence tips and convergence handoff classification. No product tests, provider/model activity, media access, branch mutation, or active writer inspection was performed. This is a freshness challenge, not recertification.
