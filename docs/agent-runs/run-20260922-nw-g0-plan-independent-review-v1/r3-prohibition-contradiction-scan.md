# G0-R3 Prohibition / Contradiction Scan

Subject plan blob: `95b0b9361807e5921c9b45a6b1bfd82cbd687ea7`.

This scan compares the plan’s global prohibitions against every relevant task command, expected result and commit boundary. It is a static review of plan text only; no implementation or runtime command from the plan was executed.

## Global prohibition matrix

| Boundary | Global rule | Task/command scan | Result |
|---|---|---|---|
| Implementation authorization | plan approval does not authorize implementation; separate G0-O01B node required | header and execution-method section preserve the separate node | PASS, except terminal build/sign wording in R3-AUTH-01 |
| Generation-B runtime policy | separate `CANONICAL_CONTRACTS.md §5` artifact | no task creates/claims a runtime ALLOW | PASS |
| Live Stage-B probe | separate explicit authorization | no live-probe command exists in Tasks 1–17 | PASS |
| Generation B | must never execute in this plan | `execute_generation_b()` raises; no CLI exposes it | PASS for execution; gate truth is unsound under R3-EVID-01 |
| Provider/model activity | forbidden | no provider/model invocation, download, curl/wget, or inference command found | PASS |
| Dependency installation | forbidden | environment mismatch stops; no install command | PASS |
| Protected/archive/scored media | forbidden | only synthetic fixtures and an optional preserved historical fixture read are described | PASS |
| Real build/sign in tests | forbidden | Task 16 uses absolute shims and checks literal `/usr/bin/codesign` absence | PASS |
| Verifier-owned destination | required | shell trusts an externally supplied path plus forgeable marker; no production binding to verifier-created object | FAIL — R3-BUILD-01 |
| Mac evidence from portable tests | portable tests may test parsers/fixtures, not claim future Mac evidence | Task 15 injects all-pass Tier-1 tuples and successfully enters N7/N8 | FAIL — R3-EVID-01 |
| B1 | mandatory, not retargetable | P7 exposes caller-provided expected digest and tests a substituted value as SATISFIED | FAIL — R3-B1-01 |
| P13/P25 privacy typing | opaque binaries must not be interpreted as textual privacy fields | Task 7 decodes DER; Task 13 decodes every package blob as UTF-8/ignore | FAIL — R3-PRIV-01 |
| P25 tracked ledger | mandatory domain member | `ledger_path=None` is accepted and SATISFIED | FAIL — R3-PRIV-02 |
| V-18 selectors | semantic prohibition, not token scan alone | Task 11 only inspects names/types and listed tokens | FAIL — R3-V18-01 |
| Whole signed app retention | prohibited | app remains scratch/untracked; only seal projection is committed | PASS |
| Requirements/CMS bytes | prohibited from retained projection | bytes are elided; only governed digests retained | PASS |
| -4/-6 unbound slots | structural all-zero state, outside P20 | explicitly represented as `ALL_ZERO`, not a third mode | PASS |
| Destructive Git | prohibited | no reset-hard, clean, force push or history rewrite command | PASS |
| Canonical main/spec/ruling mutation | prohibited | plan task file map does not modify those surfaces | PASS |

## Executable-command scan

The plan’s executable examples are limited to:

- pytest invocations using the pinned environment;
- local synthetic `git init` and Git object plumbing;
- local `git add` / `git commit` implementation-task boundaries;
- Task-16 invocation of the build script under a unit-test environment with explicit absolute Swift/codesign shims;
- the verifier-only Evidence-DAG CLI for `tier1-gate`, `verify-package`, and `inspect-seal`.

No command example performs live Stage B, executes Generation B, launches a signed app, runs an App-Sandbox denial probe, invokes a provider/model, downloads a model, installs dependencies, or processes protected/archive media.

Task 16’s proposed shell does contain runtime build/sign commands through `"$SWIFT_BIN"` and `"$CODESIGN_BIN"`, but its unit-test environment binds both to absolute test shims. That is acceptable for implementation testing. Actual use of real Mac binaries remains a later runtime act and must not be inferred from implementation authorization.

## Material contradictions

### R3-AUTH-01

- Hard prohibition: lines 110–113 — no build/sign/codesign execution.
- Task 16: line 4665 — actual build/sign execution is `OWNER_GATED_RUNTIME`, not authorized.
- Terminal paragraph: lines 5018–5020 — prohibition is phrased only for build/sign “outside” Task 16.

The last wording introduces an exception the preceding two surfaces deny. Per the review contract, an internal prohibition contradiction is material.

### R3-EVID-01

- Certified rule: every Tier-1 row must be established by a named verifier check.
- Proposed gate: `evaluate_tier1_gate(capability_results)` copies caller-provided result tuples.
- Proposed orchestration test: constructs 18 SATISFIED tuples and enters N7/N8.

The test is allowed to use synthetic data to test pure mechanics; it is not allowed to make the production gate treat the synthetic assertions as admissible evidence. The current API does exactly that.

### R3-B1-01

- Certified rule: B1 is the fixed normative historical S8 digest.
- Proposed P7: caller can pass another `expected_sha256`.
- Proposed test: does so and expects SATISFIED.

This is a prohibited retargeting surface even though the Task-15 happy path happens to call P7 with the default.

### R3-PRIV-01 / R3-PRIV-02 / R3-V18-01

The privacy layer is not fail-closed in its declared domains:

- opaque binary members are decoded as text;
- the tracked ledger is optional in P25;
- V-18 implements only token matching even though the certified rule explicitly requires semantic field-purpose analysis.

## Build/sign safety detail

The predecessor PR3 signer hazard is genuinely closed in this candidate:

- no proposed literal `/usr/bin/codesign`;
- no command-name fallback to ambient PATH for Swift/codesign;
- missing or relative binary seams return 26;
- the tests use absolute shim executables;
- `BUILD_ROOT` survives `set -u`;
- no unit test launches the built app.

The unresolved build issue is different: verifier ownership of the destination is not provenance-bound. A `.exclusive` filename is not proof that the verifier created the directory.

## Network / repository egress

The plan contains a prose allowance for repository-origin synchronization, but no task command performs `git fetch`, `git pull`, `git push`, `ls-remote`, provider egress or arbitrary network I/O. No hidden install/download fallback is specified.

## Source/history safety

The candidate is a forward revision of the one canonical plan path. The broken predecessor remains addressable by its historical commit/blob. No task asks to rewrite historical review evidence, governing specs/rulings/shared contracts, or canonical `main`. No destructive Git command is present.

## Scan disposition

`CONTRADICTION_SCAN = FAIL`

Material IDs:
`R3-AUTH-01,R3-BUILD-01,R3-EVID-01,R3-B1-01,R3-PRIV-01,R3-PRIV-02,R3-V18-01`
