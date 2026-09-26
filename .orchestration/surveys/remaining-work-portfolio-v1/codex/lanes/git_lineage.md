# Git lineage survey: preservation and live execution

## Question

Which Git refs and durable ledgers identify preserved historical lines versus the current software-architecture execution lineage, and what does that imply for remaining work and candidate Goals?

## Scope and method

Read-only inspection from base `72c71b7474968fa2dc88ecf9145489226a4cc986` (`main`, `origin/main`, and this survey branch). Inspected `git branch -avv --no-abbrev`, targeted ancestry/log queries, `docs/agent-runs/README.md`, and the exact ref-backed Root-N, Root-O remediation, and Root-O recertification handoffs listed below. No branches or refs were modified. Branch/worktree status output contains stale/missing-worktree annotations; those are not treated as current checkout verification.

## VERIFIED facts

- Canonical `main` and `origin/main` resolve to `72c71b7474968fa2dc88ecf9145489226a4cc986`; the survey branch starts at the same SHA. `origin/HEAD` points to `origin/main`.
- `origin/execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator` is `d9533a4f1998717984f5cb1e46e6259da54ec2ef`. Its handoff records the tested software candidate as `458960a855800ff915a7ab26f7f511f6dcfbf557`, canonical-main frozen at `72c71b...`, Root-N candidate ready for Root-O, and certification/evidence descendants distinct from that tested candidate. Root-N integration order is I → J → K → L → M.
- `origin/execution/software-architecture-completion-20260925-v1/root-o-remediation-convergence-v1` is `b0f8fdcbad486a39278a91c13f39c01d8f9f7d65`; its durable handoff identifies candidate `d9cd3b5275715821e39465d1ec5bc7d1dd84723b`, based on Root-N tested candidate `458960a...`, with merged repair inputs `a091e299...`, `4cc4f376...`, and `1fd7d53...`. It reports `PROB-ROOT-O-012`, `BLOCKED_VERIFICATION`, and no recertification started.
- `origin/execution/software-architecture-completion-20260925-v1/root-o-remediation-vipfvs-012` is `e3b9aeb961b0c466abb48c5ac3815b61205a3347`; its handoff also reports `PROB-ROOT-O-012` / `BLOCKED_VERIFICATION`, tied to a manifest/test amendment ordinal mismatch.
- Current terminal ref `origin/execution/software-architecture-completion-20260925-v1/root-o-final-recertification-v1` is `19f96fe41852ef1856e608c86107992ae54111e1`, descendant of canonical main. Its handoff says `ROOT_O_RECERT_BLOCKED_LOAD_BEARING_SOFTWARE_DEFECT`, review-only, candidate and canonical main unmodified, with primary confirmed Problem `PROB-ROOT-O-RECERT-001`. The finding concerns direct calls to exported `prepare_real_source` bypassing owner-envelope validation; repair was neither authorized nor attempted in that root.
- `origin/execution/software-architecture-completion-20260925-v1/root-o-r1-temporal-successor-remediation` is `79770e70472b261b94dd53acaf0b13a4ba720a57`, an ancestor of the recertification ref. The Root-O handoff marks that SHA as its review subject. The same branch name is also a parent/input in later repair convergence records; do not treat the SHA as the final recertification result.
- Earlier `origin/execution/execution-portfolio-20260924-v1` refs and `origin/controller/gate1/portfolio-v1`, `origin/controller/gate2/portfolio-v1` remain visible; the latter point to synthetic Gate-1/Gate-2 closure records. The Root-N handoff explicitly preserves canonical main as the base and separately identifies milestone candidate/closeout SHAs.
- Preservation refs visible locally include `preserve/run-20260921-local-semantic-real-pilot-canonical-main` (`83c298557ee787c06871e705810cd6ba4724eb4d`), `preserve/run-20260921-real-source-fvs-lane-commits` (`9a8a999e067b27b571e5403fac5fb1d60fa309d9`), and archive anchors `archive/linux-bwrap-pre-macos-pivot-20260913` (`e29af835563bee9a1ca759a2fbeb7d4f1d62f508`) and `archive/macos-native-pivot-base-20260913` (`755f5b2776921d02332fce55b2c1562dce982969`). These refs evidence preservation lines; their names alone do not establish current executability or acceptance.
- `docs/agent-runs/README.md` defines `docs/agent-runs/<run_id>/ledger.md` and lane memos as the durable coordination surface. Recent software completion state is carried by `.orchestration/software-architecture-completion-20260925-v1/goals/<root>/handoff.json` and associated machine-readable evidence, not by branch names alone.

## Inference and implications

- **Inference:** The live remaining-work lineage is Root-N integration candidate → bounded Root-O remediations → blocked Root-O cold recertification. Canonical main is still the frozen pre-integration base, so execution completion must not be described as canonical-main integration.
- **Inference:** The known product/shared-contract work is not safely represented by one “latest” ref. Root-N’s candidate SHA, repair convergence candidate SHA, and final review subject SHA serve distinct roles. A new Goal should name exact base, tested candidate, evidence head, and allowed paths/contracts separately.
- **Recommendation:** Any follow-on candidate Goal should first resolve the owner-authorized repair boundary for `PROB-ROOT-O-RECERT-001`, then reconcile whether `PROB-ROOT-O-012` remains independently open on the selected candidate. Re-certification should use a fresh exact candidate SHA and preserve the immutable Root-N/K interface constraints recorded in its handoff.
- **Recommendation:** Preserve/archive refs should remain evidence pointers unless a durable ledger explicitly promotes a specific commit into the active execution dependency graph.

## PENDING / NOT_OBSERVED

- Whether the owner has since authorized repair of `PROB-ROOT-O-RECERT-001`; the reviewed handoff explicitly says repair unauthorized at that review point.
- Whether `PROB-ROOT-O-012` is still open or was closed on a later uninspected ref. The reviewed remediation handoffs say blocked; do not infer closure from other branch tips.
- Whether local-only refs/worktrees with `[gone]`, `[ahead]`, or `[behind]` annotations have later durable dispositions; no admin cleanup or ref mutation was performed.
- Whether the preserved semantic pilot or pre-pivot archive refs are intended as active dependencies for any new Goal.

## Stale or superseded distinctions

- Root-N’s “candidate ready for Root-O” is superseded as the latest status by Root-O’s blocked recertification handoff; it remains the provenance of the tested integration candidate.
- `458960a...` is the certified Root-N software candidate, not the later repair candidate and not the recertification subject.
- `d9cd3b5...` is the Root-O remediation convergence candidate, while `19f96fe...` is a later evidence/review branch tip whose handoff names `79770e...` as the recertification subject. Do not conflate branch tip with tested product SHA.

## Inspected refs and files

Refs: `main`, `origin/main`, `origin/HEAD`, `planning/remaining-work-survey-codex-v1`, the Root-N and Root-O execution refs stated above, `origin/controller/gate1/portfolio-v1`, `origin/controller/gate2/portfolio-v1`, both `preserve/*` refs, and the two `archive/*` refs stated above.

Files: `docs/agent-runs/README.md`; `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/handoff.json` at Root-N ref; `.orchestration/software-architecture-completion-20260925-v1/goals/root-o-remediation-convergence-v1/handoff.json`; `.orchestration/software-architecture-completion-20260925-v1/goals/root-o-remediation-vipfvs-012/handoff.json`; `.orchestration/software-architecture-completion-20260925-v1/goals/root-o-final-recertification-v1/handoff.json`, `PROBLEMS.json`, and `FINDINGS.json`.

## Open Problems and follow-up questions

- `PROB-ROOT-O-RECERT-001` — confirmed, goal-blocking direct-service authorization bypass on the review subject; repair authorization and exact repair candidate are pending.
- `PROB-ROOT-O-012` — reported `BLOCKED_VERIFICATION` in two remediation handoffs; determine current disposition on the chosen candidate.
- Follow-up: identify the owner-approved bounded repair authority, then pin the candidate SHA and fresh recertification scope. Confirm whether any preserved lineage is a required dependency before scheduling it.

## Blocker

Lineage survey itself: none. Portfolio progression: blocked by unresolved owner authority/repair and the confirmed Root-O recertification defect; current Root-O handoff requires separately authorized bounded remediation followed by fresh recertification.
