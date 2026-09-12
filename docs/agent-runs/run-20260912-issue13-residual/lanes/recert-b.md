# Issue 13 fresh recertification lane B

- run/lane: `run-20260912-issue13-residual/recert-b`
- branch: `agent/run-20260912-issue13-residual/recert-b`
- candidate/base SHA: `ce42cdc8e9137963e8941b4fed0c0a5accfacbd7`
- write mode: `REVIEW_ONLY`
- effective model/reasoning: `gpt-5.6-luna / medium` (assigned contract; runtime metadata is not exposed in the shell)
- governing Goal/plan/amendment object checks: PASS
  - Goal blob: `4099164efb2ce5d56955079cccd714875fef16d2`
  - base-plan blob: `7db42f3cad4cf48c8ae957641e3769f556d95021`
  - Amendment 1 blob: `0e8db8d78aaaa05f1843753ee893a42032c7a921`

## Fresh checks

- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/pytest -q` — **168 passed**.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py --config --digests --schemas --artifact-count=13 --repeatability --repeat-comparison-closure --synthetic-only --deny-network --secrets --redaction --prohibited-artifacts --no-provider` — **PASS** for all requested checks.
- `git diff --check` — **PASS**.
- Direct `build_bwrap_argv()` / `validate_launch_policy()` probe — valid final argv returns the approved digests (`5034e67ec47676b9dcb85dfa9595cc91a2687a1bdea0f8a4d776f77a80e0fa8e`, `63640c6d0ca8685a3ddbcb059e493db50f90fa4da1f686756f98008b28bbd739`); mutations of `--unshare-net`, mount mode, mount order, `PYTHONPATH`, interpreter, CLI option, and config argv digest all reject with `SANDBOX_ATTESTATION`.

## Review findings

### Blocking: Amendment 1 required launcher evidence tests and explicit final binding are incomplete

The structural normalizer is now fail-closed and rejects the direct mutation classes above (`src/gate0/launcher_attestation.py:55-87`), but the repository tests contain only one structural-slot regression (`tests/gate0/unit/test_config.py:54-65`). Amendment 1 §9 requires mandatory RED/GREEN coverage for flag, mount mode, mount order, environment binding, interpreter invocation, CLI argument shape, exec-binding identity, and config-digest drift. Those cases are not represented as tests in the candidate. The direct probe is useful evidence but does not satisfy the required durable TDD/regression evidence surface.

There is also no injectable exec-seam test. Production `main()` does validate `final_argv` immediately before `os.execv(final_argv[0], list(final_argv))` (`src/gate0/launcher_attestation.py:158-165`), which is positive code evidence, but Amendment 1 §9.7 explicitly requires a test proving the exact validated final argv reaches the exec boundary.

Finally, `validate_launch_policy()` binds final observed digests to config (`:102-110`) but does not accept or compare the attestation object/value. `main()` builds the attestation from expected digests and separately validates the final argv against config (`:161-164`); equality is currently an indirect invariant, not the Amendment 1 §6.10 explicit final-observed-digest-to-attestation binding.

These are bounded Amendment 1 certification requirements, not host availability issues. Actual Linux `/usr/bin/bwrap` plus `/usr/bin/python3.11` execution remains `NOT_OBSERVED` and is permitted to remain so; fail-closed behavior is retained. No provider/cloud/network fallback, package change, source mutation, or forbidden artifact was observed.

## Verdict

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK`

The candidate is not certifiable for CERT-B until the required mutation/exec-binding regression tests and explicit final attestation digest binding are added, then rerun through the deterministic integrated verification.
