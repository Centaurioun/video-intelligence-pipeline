# Issue #8 Fresh Certification — cert-policy

## Certification tuple

- Run: `run-20260912-issue8-dispatch-repair`
- Lane: `cert-policy`
- Mode: `REVIEW_ONLY`
- Branch: `agent/run-20260912-issue8-dispatch-repair/cert-policy`
- Expected base and observed HEAD: `3c6b67baca22d829e614ec851b2014ddc470dbbb`
- Allowed write path: this memo only
- Runtime, production, test, fixture, schema, media, model, and provider execution: `NOT_OBSERVED` / not performed

## Read scope

Reviewed the project reading order and the following current authority surfaces:

- `docs/implementation-spec-v1.1.1-erratum.md`
- `docs/implementation-spec-v1.1.md`
- `docs/plans/2026-09-12-gate0-implementation.md`
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`
- `docs/architecture/CANONICAL_CONTRACTS.md`
- `docs/audits/ISSUE8_GATE0_V1_1_1_ERRATUM_CLOSEOUT.md`

## Checks and evidence

### Purpose and authorization mapping — PASS

The erratum closes `PolicyUseContext` to the six purposes `DISCOVER`, `HASH`,
`PROBE`, `PROCESS`, `CACHE_READ`, and `PROJECTION_READ`, and defines the
operation-to-purpose mapping. `DISCOVER`, `HASH`, and `PROBE` are T02 discovery
suboperations and map to `DISCOVER`; the latter three map to themselves. The
erratum requires the decision purpose to agree with the context and rejects a
discovery decision for processing, cache-read, or projection-read.

The plan repeats this mapping and rejection boundary in its authority-precedence
decision (line 38), T02 card (line 93), normalized policy interface (line 264),
and T04 interface (lines 768–775). This is a single checker/authorization path;
no alternative policy path or provider fallback is authorized.

### Local-only policy boundary — PASS

The plan's global constraints state that Gate 0 is local-only, provider-neutral,
source-preserving, and planning-only (lines 15–24). Its frozen network contract
requires `bwrap --unshare-net --die-with-parent`, inherited child isolation,
read-only mounts, no host/DNS/proxy/loopback exception, and exit-20 blocking when
the boundary or attestation is unavailable (line 43). T04 additionally requires
fail-closed revalidation at stage, cache-read, and projection-read boundaries,
zero transmitted bytes for denied egress, and redacted joinable events (lines
103–107 and 768–780). The erratum independently prohibits cloud egress and
provider requests. Together these preserve the required local-only policy
boundary without authorizing an implementation or runtime claim.

### Review-input authorization root and exit partition — PASS

The erratum gives T08 one exact `evaluate --review-input <path>` invocation and
requires the option exactly once. The path must be an existing regular local
file beneath `config/gate0/default.json.review_input.authorized_root`; missing,
repeated, extra, unreadable, outside-root, or wrong-digest input is exit 30.
Only after structural validity does policy denial return exit 20. The root is
copied and digest-bound into the run manifest, and run-output/gold/label paths
are excluded.

The plan reproduces the same command, root, digest binding, path exclusions, and
exit partition in the T08 interface (lines 840–883), and uses the same exact
review-input form in its verifier command (line 888). No competing reviewer-input
path or repeat-command reviewer-input option is introduced.

### Gate-owner authority equality and publication ownership — PASS

The erratum makes T08 the owner of evaluation and `metrics.json`; only the
`report` substage publishes `gate_decision.md`. Authority is
`config/gate0/default.json.policy.gate_owner_id`, copied exactly into
`run_manifest.json`; report validates equality before publication. Required report
inputs and the four-value decision restriction are explicit, and reviewers,
rankers, policy, and repeat cannot publish or mutate the decision file.

The plan carries the same equality and ownership rules in its artifact-owner map
(line 47) and T08 interface (lines 833–883): `metrics.json` is T08-owned,
`report` is not a new architecture stage, the copied `gate_owner_id` must match,
and only report writes the declared decision artifact. This is consistent with
the plan's exact 13-file boundary and does not add a capability or persisted
artifact.

## Scope and regression assessment

No contradiction was found in the requested certification surfaces. The plan
explicitly gives the v1.1.1 overlay precedence only for discovery authorization,
policy ownership, cardinality/FK, purpose, CLI, and gate-decision wording; v1.1
remains authoritative elsewhere. The reviewed clauses do not authorize
production implementation, tests, fixtures, schemas, real-media execution,
model download, provider requests, cloud egress, or later gates.

## Verdict

`READY`

This is a static documentation certification only. Runtime enforcement,
schema execution, egress isolation, and reviewer-input behavior remain
`NOT_OBSERVED` until a separately approved implementation task.
