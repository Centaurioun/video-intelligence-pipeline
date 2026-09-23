# T-compliance-watch lane memo

## Identity and preflight

```text
run_id=run-20260921-local-semantic-pilot-implementation
lane_id=T-compliance-watch
task=review-only compliance checklist for seven grouped Gate-0 plan units
model_reasoning=VERIFIED EFFECTIVE gpt-5.6-luna/medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/T-compliance-watch
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/T-compliance-watch
branch=agent/run-20260921-local-semantic-pilot-implementation/T-compliance-watch
base_sha=9e421c36f6fca144dd839a87843182a83e74c6d6
head_sha=9e421c36f6fca144dd839a87843182a83e74c6d6
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/T-compliance-watch.md
```

Preflight result: PASS. The observed branch, worktree, and starting SHA match
the assigned lane contract; `git diff --name-only base...HEAD` was empty before
this memo was created. No canonical source, test, schema, fixture, or ledger
file was modified.

## Review basis and limits

Read in the prescribed order: `docs/INDEX.md`,
`docs/plans/2026-09-12-gate0-implementation.md`,
`docs/implementation-spec-v1.1.md`, and
`docs/implementation-spec-v1.1.1-erratum.md`, with the subagent lane protocol
as the write/acceptance contract. This is a static compliance watch, not an
implementation or runtime certification. Tests and verifier commands were not
executed in this review-only lane; runtime, media, model, and provider state
remain `NOT_OBSERVED` unless independently evidenced by the integrator.

## Seven-unit compliance checklist

The seven units below are review groupings only. The normative plan remains the
individual T00–T11 cards and its exact matrix commands.

| Unit | Plan cards and owned surfaces | Required test/verifier evidence | Authority and boundary watch |
|---|---|---|---|
| 1. Configuration, identity, contracts | T00–T01: `src/gate0/config.py`, `identity.py`, `canonical_json.py`, `contracts/{types,validator}.py`; `config/gate0/default.json`; `schemas/gate0/config.json`, registry and 13 result schemas; `tests/gate0/unit/test_{config,identity,canonical_json,schemas}.py`; config/artifact goldens | T00/T01 matrix rows; `python scripts/verify-gate0.py --config --digests --schemas --foreign-keys --artifact-count=13` | Config is the sole control input and is not a 14th result. Exactly 13 persisted result artifacts are fixed. Unknown fields, digest/FK scope, finite numbers, and artifact ownership are closed; no second verifier or policy control path. |
| 2. Discovery, authorization, split, labels | T02–T03: `inventory.py`, `policy.py`, `stages/{prepare,inventory}.py`, `split.py`, `labels.py`; inventory/labels goldens; inventory and split-label tests | T02/T03 matrix rows; `--inventory --source-immutable --selected-stream`; `--split --labels` | v1.1.1 erratum overrides only the discovery/policy interface. `policy_decisions.jsonl` is the sole serialized owner of every `PolicyDecision`; T02 creates one discovery decision per inventory attempt, and authorization rows/envelopes carry only its scalar ID. HASH/PROBE map to DISCOVER. T03 freezes relation edges and source-disjoint splits; it must not create `window_judgments.jsonl`, expose gold to rank, or mutate source. |
| 3. Preflight and egress | T04: `egress.py`, `stages/preflight.py`, `scripts/gate0-run.sh`; `tests/gate0/integration/test_preflight_egress.py`; policy test golden | T04 matrix row; `python scripts/verify-gate0.py --deny-network --no-provider --secrets` | Processing/cache/projection uses require a distinct revision-bound processing decision; discovery authorization alone never permits them. Deny-by-default child DNS/proxy/provider/loopback attempts must be redacted, joinable, and zero transmitted bytes. bwrap absence is a deterministic denial, not a fallback. |
| 4. Temporal extraction and media safety | T05: `temporal.py`, `adapters/decoder.py`, `stages/extract.py`; media tests and seven-entry catalog (`cfr_4s`, `vfr_nonunit`, `vfr_negative`, `duplicate_pts`, `missing_pts`, `tie_oracle`, `boundary_end`) | `python -m pytest tests/gate0/media -q`; `--sampling --target-conservation --selected-stream` | T02 owns resolved stream selection; T05 cannot infer/change it. Rational cross-multiplication and decoded presentation order, not float/FPS arithmetic, define selection. Equal PTS requires decoder ordinal then bytewise source-frame identity; missing tie evidence is a named failure. No semantic timestamp may be promoted to frame-accurate cut. |
| 5. Representations and ranking | T06–T07: `arms/{metadata,semantic}.py`, `adapters/embedding.py`, `stages/embed.py`, `ranking.py`, `stages/rank.py`; arms/ranking tests and goldens | T06/T07 matrix rows; `--representations --no-provider`; `--ranking --determinism` | Only transparent metadata plus one development-selected offline text-to-image arm are in scope. No labels/transcripts/generated metadata or cloud fallback. Rank uses exact local cosine and the frozen total tie tuple; failed vectors remain status rows, gold/judgment inputs are unread by rank, and `representation_id` is the sole representation join. |
| 6. Evaluation, review, and decision | T08: `evaluation.py`, `stages/{evaluate,report}.py`, T08-owned post-ranking judgments; `tests/gate0/unit/test_metrics_decision.py`; judgments/metrics goldens | T08 matrix row; `--metrics --decision-precedence --judgment-owner=T08 --review-input=tests/gate0/fixtures/golden/judgments.json` | Judgments are created only after ranking and are blinded, two-reviewer, digest/path/policy checked. T08 alone owns `metrics.json`; report alone publishes `gate_decision.md`. Gate authority is `config/gate0/default.json.policy.gate_owner_id`, copied and equality-checked in `run_manifest.json`. Decision precedence is fixed; thresholds are diagnostic, not an SLA. |
| 7. Lifecycle, replay, verifier, acceptance | T09–T11: `failure.py`, `repeat.py`, `stages/lifecycle.py`, `cli.py`, `scripts/verify-gate0.py`, `tests/gate0/{unit/{test_failure_retention,test_rollback},integration/{test_cli_repeatability,test_verifier,test_synthetic_acceptance}}`, `docs/gate0/implementation-receipt.md` | T09/T10 matrix rows; T11 full matrix plus `bash scripts/verify-workspace.sh`; `--synthetic-only --deny-network --schemas --foreign-keys --artifact-count=13 --secrets --redaction --prohibited-artifacts --no-provider` | Attempts are immutable; only one unchanged transient retry; rollback is idempotent and source-preserving. Replay compares identity-bearing outputs and exact scores/vectors, while host/runtime/timing may differ. T11 adds no runtime artifact and permits only checked-in synthetic/tiny smoke fixtures; no real archive, model download, provider call, cloud egress, later gate, or production capability. |

## Static observations

- All named implementation and test paths in the seven-unit map exist at the
  frozen SHA. This confirms path presence only, not behavior.
- `schemas/gate0/` contains 14 JSON files: the expected separate T00 control
  schema plus the 13 result schemas. This is compliant with the plan’s
  “exactly 13 persisted result artifacts” rule; a verifier must not mistake
  the control schema for a runtime result.
- The plan explicitly says the v1.1.1 erratum is a narrow overlay. Any change
  outside discovery authorization, policy ownership, envelope cardinality/FK,
  purpose, CLI, and gate-decision wording requires a new versioned
  specification/plan review.
- The source tree and receipt are present, but their presence does not prove
  that synthetic acceptance, no-egress, source immutability, exact schemas, or
  repeatability has passed. Those claims remain `NOT_OBSERVED` here.

## Findings and disposition recommendation

No blocking compliance defect was established by this static review. The main
integrator should accept this memo as a checklist/authority-boundary aid only,
then independently run the exact plan matrix and inspect produced artifacts.
Do not promote any runtime or gate status from this lane’s path-presence checks.

## Durable evidence

Candidate files changed: this memo only. The memo must be committed on the lane
branch before handoff; the main agent must verify its commit and record an
explicit lane disposition in the shared ledger.

Final verdict: `COMPLETE_REVIEW_ONLY`; authority boundaries are explicitly
mapped, seven grouped units cover T00–T11, and no runtime certification is
claimed.
