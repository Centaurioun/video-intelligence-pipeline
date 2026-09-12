# Issue #8 Final Certification — cert-final-policy

## Certification identity and preflight

- run_id: `run-20260912-issue8-dispatch-repair`
- lane_id: `cert-final-policy`
- task: final certification of purpose mapping, Gate-0 local-only boundary, T08 review-input authorization/exit partition, gate-owner equality, and policy ownership after the bounded follow-up
- repository_root: `/Users/yusuf/Repos/video-intelligence-pipeline-cert-final-policy`
- worktree_path: `/Users/yusuf/Repos/video-intelligence-pipeline-cert-final-policy`
- branch: `agent/run-20260912-issue8-dispatch-repair/cert-final-policy`
- base_sha: `5e09a6256c95b3280fa2124c087a3d834238f027`
- head_sha: `5e09a6256c95b3280fa2124c087a3d834238f027`
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/agent-runs/run-20260912-issue8-dispatch-repair/lanes/cert-final-policy.md`
- effective model/reasoning: `gpt-5.6-luna` / `medium` (Luna Medium)
- preflight: `PASS`; isolated assigned worktree/branch, expected SHA matched, clean starting tree.

## Read scope and checks

Reviewed `docs/INDEX.md`, `docs/implementation-spec-v1.1.1-erratum.md`,
`docs/implementation-spec-v1.1.md`,
`docs/plans/2026-09-12-gate0-implementation.md`,
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`,
`docs/architecture/CANONICAL_CONTRACTS.md`, the current Issue #8 ledger, and
the closeout audit. Ran targeted `rg` searches over the erratum/plan for
purpose, owner, T02, T08, review-input, gate-owner, and exit-contract terms.
Ran `bash scripts/verify-workspace.sh`; it reached all checks and reported the
three expected lane/workspace failures documented below.

## Findings

### Purpose mapping and policy ownership — PASS

The v1.1.1 overlay closes `PolicyUseContext.purpose` to
`DISCOVER`, `HASH`, `PROBE`, `PROCESS`, `CACHE_READ`, and `PROJECTION_READ`.
The explicit mapping makes T02 `DISCOVER`, `HASH`, and `PROBE` discovery
suboperations that map to `DISCOVER`; the other three operations map to
themselves. `require_allow` requires purpose agreement and rejects discovery
authorization for processing, cache reads, and projection reads. The plan
repeats the same mapping in the authority-precedence decision, policy
interface, T02, and T04 wording. No alternate policy/provider fallback is
introduced.

`policy_decisions.jsonl` is explicitly the sole serialized owner of every
`PolicyDecision`, including discovery decisions. Discovery authorization rows
carry only the scalar foreign key and cannot embed/copy a decision. The
follow-up T02 wording now includes the new policy row in the atomic publication
set before either discovery artifact; T04 appends a distinct processing
decision and does not own the policy artifact. The artifact-owner table and
erratum agree.

### Gate-0 local-only boundary — PASS

The plan remains planning-only and local-only. Its frozen launch boundary uses
`bwrap --unshare-net --die-with-parent`, read-only mounts, inherited child
isolation, no host/DNS/proxy/loopback exception, and exit 20 when the boundary
or attestation is unavailable. T04 requires fail-closed policy revalidation,
zero transmitted bytes on denied egress, and no provider/cloud fallback. The
erratum separately prohibits production implementation, tests/fixtures,
schemas, real media, model downloads, provider requests, cloud egress, and
later gates. These are specification constraints; runtime enforcement remains
`NOT_OBSERVED`.

### T08 authorized root and exit partition — PASS

The exact evaluate invocation has one required `--review-input <path>`.
The path must be an existing regular local file beneath
`config/gate0/default.json.review_input.authorized_root`; the root is copied
and digest-bound into `run_manifest.json`. Missing, repeated, extra,
unreadable, outside-root/normalized-outside-root, wrong-digest, and forbidden
gold/label/output-root forms are structural errors with exit 30. Only after
structural validity can policy denial return exit 20. The plan's T08 row and
verifier use the same invocation and partition, with no competing reviewer
input path.

### Gate-owner equality and T08 publication — PASS

The named study owner is
`config/gate0/default.json.policy.gate_owner_id`; the exact value is copied as
`gate_owner_id` into `run_manifest.json`, and T08 report validates equality
before publication. T08 owns `metrics.json`; only the `report` substage may
publish `gate_decision.md`, which is not a new architecture stage. Required
report inputs, the four allowed decision values, and the prohibition on
reviewer/ranker/policy/repeat mutation are explicit in both the erratum and
plan. The follow-up did not add a competing owner or artifact.

## Scope and verification boundary

No canonical files were edited. No production/runtime/test/fixture/schema,
media, model, provider, or network execution was performed. `verify-workspace`
failed only on the isolated non-`main` branch, pre-existing reference-pack
source/map integrity, and absent/not-ignored prototype `.env.local`; these are
workspace verifier conditions outside this lane's write authority and do not
invalidate the static certification. Runtime policy enforcement, bwrap
isolation, and T08 behavior remain `NOT_OBSERVED` by authorization.

## Verdict

`READY`

All requested final policy/ownership surfaces pass on the frozen follow-up
SHA. This is a static documentation certification only.
