# Freshness and authority challenge

- `PORTFOLIO_ID=remaining-work-portfolio-v1`
- `GOAL_ID=codex-remaining-work-survey-v1`
- `CHALLENGE_ID=freshness_authority`
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986` (memo-only working-tree addition)
- `STATUS=COMPLETE_READ_ONLY`
- `BLOCKER=NONE_FOR_CHALLENGE; LIVE_REMOTE_FRESHNESS_NOT_OBSERVED`

## Question

Do the first-wave reports accurately distinguish stale handoffs from the latest Root-O state and current repair authority, especially around `PROB-ROOT-O-RECERT-001`?

## Checked evidence

- Read `docs/INDEX.md` and all first-wave Codex lane reports under `codex/lanes/`.
- Confirmed this checkout is exactly the specified base. The local branch `execution/.../root-o-recert-001-authority-boundary-remediation-v1` points to `30ba5837`; its local `origin/...` remote-tracking ref points to `13e42a16`. The refs were inspected as recorded locally; no fetch or live remote check was done.
- Read the Root-O handoffs and `PROBLEMS.json` at `19f96fe4`, plus blocked remediation handoff and evidence at `30ba5837`.
- Compared `30ba5837` and `13e42a16`: their merge base is `79770e70`. The remote-tracking tip is a separate 11-commit series from that base, while local `30ba` is a separate documentation-only blocker record. `13e42a16` changes 17 paths, including `src/vip_fvs/{cli.py,pilot_authorization.py,real_source_service.py}` and ten test paths; it is not merely a three-test-file delta. Its commit log runs from `ee07970a` through `13e42a16` and includes implementation commits such as `e933d54c` (service entry validation) and `4531372f` (publication revalidation). No Root-O handoff, `PROBLEMS.json`, repair-evidence record, or recertification result exists at `13e42a16` under the path used by the blocked local branch.
- Inspected `src/vip_fvs/real_source_service.py` and `pilot_authorization.py` at `13e42a16`; static source now loads authorization artifacts and pins the record digest at service entry. This is implementation evidence only, not proof of test passage or closure.
- Read the exact RECERT-001 plan/design from planning refs (`aaea88de` and `d3e908c4`) and the Root-O remediation package authorization at `6f954a59`.

## VERIFIED challenges

1. **The statement that `13e42a16` is only a remote test delta is materially stale/incomplete.** The locally recorded `origin` ref contains an 11-commit implementation-and-test series, changing service, CLI, authorization parser, and tests across 17 paths. The report's uncertainty about whether it contains a product candidate is still appropriate as a disposition claim, but its scope description understates the recorded content. Because no live fetch was permitted, “origin” here means the local remote-tracking ref, not a verified current server tip.

2. **The latest available Root-O code state cannot be called either repaired or still unrepaired from the terminal handoff alone.** `19f96fe4` proves the bypass on subject `79770e70` and explicitly records no repair. `30ba5837` proves a blocked no-candidate attempt on its own branch. The locally recorded `13e42a16` descends from `79770e70`, carries apparent boundary-repair code, and lacks a corresponding terminal handoff/test/recertification record. Thus the code state advanced in one ref while its acceptance status remains `NOT_OBSERVED`; the lane reports should name both facts and not collapse them into one “latest status.”

3. **The RECERT-001 implementation authority is not established by the older Root-O package authorization.** That package authorizes R1/R2/R3 and preauthorizes convergence/fresh-recertification *design*; it separately denies downloads/install and several other actions. The exact RECERT-001 implementation plan says it is not execution authority and requires a current owner/admin grant naming exact base, branch/root/goal, write paths, and TDD/remediation authority. The plan labels the bootstrap grant as historical only. No such RECERT-001 implementation grant or disposition was found in the inspected durable refs. Therefore the code commits at `13e42a16` are not, by themselves, evidence that this separately scoped implementation was authorized.

4. **The environment blocker has narrower task provenance than the general resource policy.** `30ba5837` accurately records that its launcher required Python 3.11.9 and forbade substitution or installation; the plan also explicitly excludes dependency installation. This supports `BLOCKED_ENVIRONMENT` for that attempt, but does not establish an enduring blocker for a later, differently authorized task. General v4 prerequisite recovery does not erase that specific plan constraint.

5. **Root-O IDs must remain separately tracked.** `PROB-ROOT-O-RECERT-001` is confirmed against `79770e70`; `PROB-ROOT-O-012` was reported `BLOCKED_VERIFICATION` on the convergence record. Neither was dispositioned by the latest available `13e42a16` tree. Do not infer that the series closes either ID.

## Corrections and remaining uncertainty

- Replace “remote-only test delta” with: “local remote-tracking ref `origin/...` points to `13e42a16`, an 11-commit/17-path implementation-and-test series based on `79770e70`; the survey did not fetch, execute its tests, or find a terminal handoff/recertification record at that ref.”
- Replace any unqualified “latest Root-O status is blocked” with the split state above: review subject blocked at `79770e70`; local attempt blocked without candidate at `30ba5837`; later recorded code candidate at `13e42a16` without verified acceptance/disposition.
- **Fact:** the RECERT-001 design and plan explicitly do not authorize implementation. **Fact:** the separate Root-O package authorization does not name this RECERT-001 product remediation among its authorized R1/R2/R3 tasks. **Not observed:** any subsequent owner/admin authorization that covers the implementation series.
- **Not observed:** whether local `origin/...` still matches the live remote, whether `13e42a16` was owner-authorized, whether its focused tests passed, whether it resolves the complete finding, or whether a later recertification/Problem disposition exists.
- No test suite, media, provider, network, or runtime was used in this challenge.

## Dependency and portfolio implications

- Root-O continuation should depend on authority/disposition reconciliation first, then a candidate-bound test/verification record for the implementation ref, then fresh recertification on that exact candidate. Do not schedule from the stale `30ba` evidence alone or treat the existing implementation series as accepted work.
- Preserve `PROB-ROOT-O-RECERT-001` and `PROB-ROOT-O-012` as distinct until a durable record closes or supersedes each on a named candidate.
- This freshness challenge creates no new Problem ID and does not grant repair, recertification, remote synchronization, or integration authority.

## Open Problem IDs and blocker

- Existing unresolved IDs in inspected records: `PROB-ROOT-O-RECERT-001`, `PROB-ROOT-O-012` (current status at `13e42a16`: `NOT_OBSERVED`).
- New IDs opened: none.
- Challenge blocker: none. Live remote state and any later authority/disposition remain unobserved because this lane was read-only and did not fetch.
