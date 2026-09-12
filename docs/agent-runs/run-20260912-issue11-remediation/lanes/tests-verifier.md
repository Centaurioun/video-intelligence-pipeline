# Tests/verifier remediation lane

## Handoff

- run/lane: `run-20260912-issue11-remediation` / `tests-verifier`
- branch: `agent/run-20260912-issue11-remediation/tests-verifier`
- base: `c4aa220ba1b56e976771059d725f7ffedc963410`
- model: VERIFIED `gpt-5.6-luna` / `medium`
- write scope: `tests/gate0/**`, `scripts/verify-gate0.py`, this memo

## Work performed

Added focused contract oracles for identity/digest finite-number and boundary
behavior, canonical JSON/JSONL UTF-8/LF behavior, exact 13-artifact registry
closure, recursive closed-schema declarations, artifact-count rejection, and
executable verifier wiring. Added a tiny deterministic golden metadata fixture
listing all 13 owners and named negative cases. Extended the verifier CLI with
`--schemas`, `--foreign-keys`, and `--artifact-count` structural gates while
preserving the T00 `--config --digests` path.

## TDD evidence

Authoritative command attempted with exact local environment and `PYTHONPATH=src`:

```text
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_identity.py tests/gate0/unit/test_canonical_json.py tests/gate0/unit/test_schemas.py -q
```

Observed intended pre-interface RED is currently blocked at collection because
the frozen base has no `gate0.identity`, `gate0.canonical_json`, or
`gate0.contracts` implementation (`ModuleNotFoundError`). This is the correct
cross-lane contract failure, not a claimed GREEN. Rerun the identical command
after production interfaces land; verifier command is:

```text
python scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13
```

No network, provider, media, model, or dependency operation was performed.

## Disposition

`CANDIDATE_LOCAL`: tests/verifier changes ready for parent integration; GREEN
and verifier acceptance remain pending cross-lane production interfaces and
registry schemas.

## Identity-test correction (follow-up)

Integrated review identified that the original identity test treated the seed
as the opaque-ID suffix. Corrected `test_identity.py` to test the frozen
authority: `opaque_id(kind, seed)` deterministically hashes the canonical seed
and returns a valid kind-prefixed ID, while `validate_opaque_id` independently
accepts legal syntax (`revision_a-b`, `run_1_extra`) and rejects uppercase,
path-like, Unicode, empty, and overlength values.

The exact focused command was rerun with the available envelope-lane source
interface. Identity collection proceeded; the command then stopped on unrelated
cross-lane missing symbols (`canonical_json_bytes` and
`gate0.contracts.validator`). No GREEN claim is made for the full suite until
the canonical integrated implementation provides those interfaces.

## Markdown schema-oracle correction (follow-up)

Integrated focused testing exposed a schema-oracle defect: the parametrized
test attempted `json.loads` on the `gate_decision.md` owner. The frozen contract
defines that owner as normalized UTF-8 Markdown, not JSON. Added a branch that
requires nonempty UTF-8 bytes, rejects CRLF/CR, and requires exact trailing
whitespace normalization (`text == text.rstrip() + "\\n"`); the other 12
artifact owners retain JSON closed-schema/property/required checks.

The pre-fix integrated result was `34 passed, 1 failed` at the Markdown
`JSONDecodeError`. On this lane's frozen checkout the production interfaces
were not present, so the literal focused command still stops at collection;
the fix is committed for rerun on the integrated branch.
