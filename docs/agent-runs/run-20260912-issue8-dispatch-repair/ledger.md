# Issue #8 — native dispatch repair and bounded certification

## Run envelope

- run_id: `run-20260912-issue8-dispatch-repair`
- governing task: GitHub Issue #8, `Centaurioun/video-intelligence-pipeline`
- authorization: documentation/specification/plan closeout only; no implementation execution
- required child policy: verified `gpt-5.6-luna` / `medium`
- start local SHA: `e5408f9eb5adf86df16415e5661686554757248c`
- observed origin/main: `e5408f9eb5adf86df16415e5661686554757248c`
- start sync: `SYNCED`
- pre-existing untracked state preserved: `.agents/`, `video-intelligence-pipeline-prompt.md`

## Dispatch correction

- Historical failure: Codex App `create_thread` rejected child dispatch arguments before any child existed.
- Current native mechanism under test: `collaboration.spawn_agent` with explicit `model="gpt-5.6-luna"`, `reasoning_effort="medium"`, `fork_turns="none"`.
- Canary: `PASS`; native child `/root/canary` completed in isolated worktree `agent/run-20260912-issue8-dispatch-repair/canary`.
- Canary base SHA: `e5408f9eb5adf86df16415e5661686554757248c`.
- Canary memo commit: `3c9bb6678db215cce6d7b1f6522212536dd37c4b`.
- Canary effective model/reasoning: `gpt-5.6-luna` / `medium` (reported in memo).
- Canary closure: `COMPLETED_INACTIVE`; no explicit close operation is exposed by the current collaboration tool surface.

## Required phases

1. One isolated native-spawn canary with durable lane memo and explicit closure.
2. Parallel Issue #8 review lanes from one frozen SHA.
3. One canonical documentation-only remediation if justified.
4. Deterministic/static verification.
5. Three fresh parallel certification lanes from the post-remediation SHA.
6. Final verification and canonical synchronization.

## Review wave

- frozen review base SHA: `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- dispatch mechanism: native `collaboration.spawn_agent` (not Codex App `create_thread`)
- lanes: `discovery-owner`, `envelope-cardinality`, `policy-serialization`, `authority-precedence`, `policy-purpose`, `t08-cli`, `repeat-cli`, `gate-decision`, `verifier-regression`, `scope-regression`, `implementer-ambiguity`, `docs-closeout`
- all lanes: `CLOSED`; each used an isolated worktree and one unique memo write path. Memos were verified and cherry-picked to `main` as documentation evidence.

## Review union and remediation disposition

- justified P0/P1 findings: stale embedded `discovery_policy_decision` alias prose; T02 publication/owner ambiguity; HASH/PROBE purpose contradiction; review-input root and exit partition ambiguity; missing serialized gate-owner binding; stale repeat changed-identity wording; stale closeout/index authority text.
- disposition: `INTEGRATED` in one documentation-only pass across the erratum, implementation plan, closeout audit, index, AGENTS.md, SUBAGENT_LANE_PROTOCOL.md, and repository-local `.codex/config.toml`.
- non-blocking note: scope-regression lane found no scope widening; its unavailable `.agents/` preflight script was recorded as `NOT_OBSERVED` in the lane memo.
- production/runtime/test/fixture/schema/media/provider work: `NOT_STARTED`.

## Certification wave

- post-remediation frozen SHA: `3c6b67baca22d829e614ec851b2014ddc470dbbb`
- lanes: `cert-interfaces`, `cert-policy`, `cert-process`
- dispatch: native `collaboration.spawn_agent`, explicit `gpt-5.6-luna` / `medium`, isolated worktrees
- state: `CLOSED`; `cert-policy` READY, `cert-interfaces` NEEDS_WORK (two documentation blockers), `cert-process` NEEDS_WORK (stale snapshot observations superseded by the follow-up pass). All memos preserved and children marked inactive.

## Bounded follow-up

- certification blockers integrated once: T02 atomic publication names the sole policy owner; T04 appends distinct processing rows without owning the policy artifact; closeout/index evidence refreshed.
- follow-up remediation generation: `1` (within the allowed bounded budget).
- next required step: one final fresh 3-lane certification wave from the new frozen SHA.
- final certification lanes: `cert-final-interfaces`, `cert-final-policy`, `cert-final-process`; state `CLOSED` from frozen SHA `5e09a6256c95b3280fa2124c087a3d834238f027`.
- final dispositions: `cert-final-interfaces=READY`, `cert-final-policy=READY`, `cert-final-process=READY_AFTER_AUDIT_REFRESH`; runtime enforcement remains `NOT_OBSERVED`.

## Final synchronization receipt

- pre-push canonical SHA: `6d3228183f5b5126ca96f5d30fa03732c7e39de6`
- fetched origin before push: `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- push: safe non-force fast-forward `13204e2..6d32281`
- post-push local SHA: `6d3228183f5b5126ca96f5d30fa03732c7e39de6`
- post-push origin/main SHA: `6d3228183f5b5126ca96f5d30fa03732c7e39de6`
- state: `SYNCED`; pushed-state verifier pending final receipt commit.
