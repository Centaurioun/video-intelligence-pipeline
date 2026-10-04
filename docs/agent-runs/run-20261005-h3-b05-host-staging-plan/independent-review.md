# Independent Review — H3-B05 Exact-Host Staging Plan

- Run: `run-20261005-h3-b05-host-staging-plan`
- Lane: `VERIFY-EXACT-HOST-STAGING-PLAN`
- Assigned base: `0f5b2c22965870578a4f57bd5fdcf84569c07a89`
- Exact candidate reviewed: `0f5149157d5dde0edec96b036209c3ae3f47deaa`
- Review mode: read-only document/evidence review; no host commands, tests, signing, launchd actions, or privilege operations.
- Requested model/reasoning: `gpt-6-luna` / `medium`; effective model metadata: `NOT_OBSERVED`.

## Disposition

**ACCEPT_WITH_LOW_SEVERITY_FOLLOW-UP.** The plan and three JSON artifacts form a coherent, fail-closed future staging plan. No blocker found against the requested review criteria. One low-severity coverage suggestion remains: add a wrong-EGID XPC case if EGID participates in the frozen caller policy.

## Findings

### LOW — No negative EGID case although peer EGID is collected

The staging plan and gate collect connection-derived EUID/EGID, but the adversarial matrix has a wrong-UID case and no corresponding correctly signed caller with an unexpected EGID. A signature check plus EUID check does not exercise rejection when the group credential differs. Add this case if the approved caller policy constrains EGID; otherwise record that EGID is evidence only and is not an authorization input. This is not a blocker for the nine required cases. The prior XPC audit at `d5a94d5a0c625579fac2cd9840a45a773dee85fc` raised the same point as LOW.

## Coverage and consistency checks

- The candidate matrix contains all nine required XPC cases: valid client, wrongly signed client, unsigned client, wrong UID, same-user untrusted executable, fake endpoint, copied user LaunchAgent, malformed request, and authority-field injection. It also explicitly covers stale PID/PID reuse. Matrix cases remain marked future/not run.
- Peer identity is fail-closed: signed code requirements are derived from the actual signed staging binaries and frozen before testing; client/server directions are both configured; message-bound code identity is required; PID is correlation-only; UID/GID, names, paths, Mach permissions, and endpoint names are not sole trust signals. This matches the documented API limits and caveats in the cited XPC/code-sign audit.
- Authority write coverage includes caller and service attempts against selectors/snapshots, revocations, deployment/plist/releases, plus bounded service writes under `run/`; before/after digest and metadata checks are specified. Denials are required to precede authority lookup, child creation, model/query construction, and protected-data release.
- The plan keeps account creation behind an explicit unresolved provisioner-selection gate. It requires exact-release evidence, an approved operation manifest/operator, disposable validation, managed unique UID/GID allocation, login/credential and SecureToken checks, group outcomes, and known recovery semantics. This correctly preserves the platform evidence's `NOT_OBSERVED` conclusions and does not infer a recipe from `dscl` or `sysadminctl` presence.
- Signing identity remains future owner-approved staging authority. The observed Apple Development identity is not treated as deployment approval. Designated requirements are to be inspected from the actual signed binaries, then frozen with hashes and signer facts; no guessed/copy-forward requirement is allowed.
- Environment scrubber requirements cover loader-before-entry risks and contaminated inherited state, including PATH, DYLD, Python/import/venv, model/cache, provider credential, config, HOME-derived, and repository-discovered variables. Plist environment variables are correctly treated as additive and insufficient alone.
- Model and host-trust states remain independent. No model download/load, provider call, cloud egress, protected archive access, or real query is authorized; any synthetic no-model stub is conditional on the approved architecture. `HOST_TRUST_STAGING_COMPLETE` does not imply `MODEL_ARTIFACT_ADMITTED`.
- Rollback map separates admission disable, bootout, plist removal, staged runtime removal, protected-state disposition, group removal, and last-step account removal. Protected authority state is preserved by default; generation/revocation loss is explicitly prohibited. Each action has its own authorization and stop conditions.
- No host mutation is performed or authorized by these artifacts. The plan says S0 is read-only and that each later state-changing stage needs separate owner authorization bound to exact plan/host/scope. The cited macOS evidence is framed as historical observation/documented capability, with effective search policy, live collisions, ACL/access, account provisioning, runtime groups, loader behavior, and XPC runtime behavior left for future validation.

## Evidence basis and limitations

Reviewed the candidate plan and `stage-gates.json`, `adversarial-matrix.json`, `rollback-map.json` at the exact candidate SHA. Compared claims and boundaries with the five assigned immutable evidence commits: provisioning security review (`d97ed96078ea5a9ff3f0bb2095be5227594b0b1c`), Phase A review (`2d138a1a19bd3ae68d0d7183294d6a3458143e8f`), Phase B/C packet review (`bee6a8dae9dfd7080a24696fe80f772b3677e382`), platform primitive evidence (`6de8a42edef75cc545056a690fd97962cdc65fe6`), and XPC/code-sign audit (`d5a94d5a0c625579fac2cd9840a45a773dee85fc`).

This is a document/evidence consistency review only. It does not validate the raw historical host transcripts or establish present host state, implementation correctness, or runtime behavior.

## Handoff

- Status: review complete; parent disposition requested.
- Open Problem: optional low-severity EGID negative-test coverage, conditional on EGID being an authorization input.
- Changed paths: `docs/agent-runs/run-20261005-h3-b05-host-staging-plan/independent-review.md` only.
- Candidate reviewed: `0f5149157d5dde0edec96b036209c3ae3f47deaa` (unchanged).

## Follow-up review — exact candidate `1e26f535fdc0ce98f24a7a0707c9c7db1cef4c80`

- Follow-up base: `0f5b2c22965870578a4f57bd5fdcf84569c07a89`.
- Delta reviewed against prior candidate `0f5149157d5dde0edec96b036209c3ae3f47deaa`.
- The matrix now includes `wrong-egid` at S10. It isolates EGID mismatch while EUID and code requirement match, requires rejection when EGID is in frozen caller policy, and requires an explicit pre-test evidence-only policy disposition otherwise. This resolves the prior LOW coverage finding without silently treating EGID as either an authorization input or irrelevant data.
- The plan's S10 exact-verification list now binds execution of the wrong-EGID case to the frozen caller policy and requires explicit evidence-only test disposition if EGID is not an authorization input. This agrees with the matrix oracle and S8's description of peer EUID/EGID as supplemental facts.
- All three JSON artifacts parse at the new candidate SHA. The delta changes only the adversarial matrix and plan; no conflicting stage-gate or rollback-map change was introduced.
- **Final disposition: ACCEPT. No remaining findings or blockers.** This closes the prior LOW finding. Review remains documentary only; no host commands or tests were run.
- Follow-up effective model metadata: `NOT_OBSERVED`.
- Follow-up changed paths: this memo only in the review lane. Candidate remains unchanged.
