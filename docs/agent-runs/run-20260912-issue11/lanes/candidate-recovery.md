# Candidate-recovery lane memo

## Run identity and scope

- Run: `run-20260912-issue11`
- Lane: `candidate-recovery`
- Branch: `agent/run-20260912-issue11/candidate-recovery`
- Frozen base: `a79df90cf12f6e448c1e30ee1eeb29684a37cdaf`
- Effective model: `gpt-5.6-luna`, reasoning `medium` (per dispatch)
- Mode: `REVIEW_ONLY`; no canonical code or candidate files were edited.
- Preserved candidate ref inspected: `codex/issue9-gate0` at
  `332532e8ed2882908919d6db8dcc97ae93144f6c`.

## Recovery finding

`RECOVERABLE_CANDIDATES_EXIST`, but the candidate is not accepted implementation.
The Issue #9 recovery ledger records the candidate as `PARKED`, explicitly because
T01 retained schema/FK/envelope/ID defects and the exact pytest evidence was
unavailable. The Issue #11 goal therefore correctly requires exact environment
bootstrap first, followed by selective recovery and remediation.

Candidate implementation history is reachable and intact:

| Area | Commit(s) | Exact role/evidence |
|---|---|---|
| T00 | `14f4e9e` (lane original), `d0d95a1` (candidate integrated form) | Configuration contract: default config, config schema/loader, golden config, focused config tests, verifier support. `T00-rereview` marked contract findings addressed but retained the pytest execution blocker. |
| T01 | `06776ef`, `fa1c7e2`, `970a3ad` | Initial artifact contracts, schema-validation fix round, and attempted field-level enforcement. `T01-finalreview` marked the final range `REJECTED`. |
| Candidate terminal evidence | `1dbf1d5`, `b8b432e`, `332532e` | Handoff/review/adjudication documentation; these do not convert the implementation into an accepted candidate. |

The Issue #9 ledger at `docs/agent-runs/run-20260912-issue9/ledger.md` records
the exact candidate head and the terminal verdict `PYTEST_ENVIRONMENT_BLOCKED`.
The recovery lanes also recorded that `pytest==8.3.3` and Python `3.11.9` were
not available offline; observed substitutes were Python `3.11.15` / pytest
`9.1.1` and Python `3.14.7` / pytest `9.1.1`. Those substitutes do not satisfy
the Issue #11 bootstrap authorization.

## T00 disposition

T00 is **recoverable but not previously canonically integrated**. The T00
re-review found the required ownership fields and nested closed-schema/loader
checks addressed, with no new implementation breakage in the reviewed range;
however, the required exact pytest command could not execute. Main may inspect
and selectively integrate T00 paths only after the exact environment is verified
and fresh TDD evidence is recorded. Do not cherry-pick the candidate as a whole:
its history is based before the current Issue #10/11 docs and includes deletion
of current authorization/goal/recovery documents when compared with `a79df90`.

## T01 disposition

T01 is **rejected/parked, not integrable as-is**. The final review identifies
load-bearing defects:

1. all 13 schemas remain generic payload envelopes rather than field-level
   typed/enum/finite-number/unknown-field contracts;
2. discovery policy FK/cardinality/scope/purpose validation remains an ad-hoc
   list comparison and does not inspect the candidate artifact graph;
3. required/optional field handling rejects normative optional fields and omits
   the erratum-required authorization-row policy ID;
4. envelope schema-version, timestamp, lowercase 64-hex digest, and payload
   binding checks are incomplete; and
5. schema ID regexes still conflict with the normative opaque-ID syntax.

The exact pytest RED/GREEN/REFACTOR record also remains absent. T01 must be
remediated under the Issue #11 contract and independently certified; no T02
resume is supported by this candidate.

## Authorized integration path set

After exact Python `3.11.9` plus locked dependencies are verified, the only
candidate implementation surfaces authorized for selective main-agent
integration are the Gate-0 local/synthetic paths named by Issue #11:

```text
config/gate0/**
requirements/gate0.lock
schemas/gate0/**
src/gate0/**
tests/gate0/**
scripts/verify-gate0.py
```

The candidate contains those paths, with the following concrete files in its
terminal tree: `config/gate0/default.json`; `requirements/gate0.lock`; 15
`schemas/gate0/*` files (including the registry and config schema);
`src/gate0/{canonical_json.py,config.py,identity.py}` plus
`src/gate0/contracts/{types.py,validator.py}`; four focused test files and two
golden fixtures under `tests/gate0`; and `scripts/verify-gate0.py`.

Do **not** integrate by cherry-picking the candidate range wholesale. Relative
to current base `a79df90`, that range also deletes current Issue #10/11
authorization and goal documents and prior recovery lane evidence. Historical
Issue #9 implementation/review docs may be retained only as evidence through
the current canonical ledger; they are not a replacement for the Issue #11
run ledger or fresh implementation receipts.

## Blockers and handoff

- Exact environment bootstrap is the gating blocker: no candidate acceptance or
  behavior-changing reconstruction is justified until Python `3.11.9` and the
  exact `requirements/gate0.lock` (including pytest `8.3.3`) are verified.
- T01 remains `REJECTED` and needs the bounded remediation/certification wave
  specified in `docs/goals/issue-11-bootstrap-and-t01-goal.md`.
- No real archive/media, provider/cloud, model download, or unrelated path is
  authorized by this recovery.

## Verdict

`RECOVERABLE_CANDIDATES_EXIST; T00 REVIEW-PASS-BUT-UNVERIFIED; T01 REJECTED/PARKED`

Main-agent disposition required: preserve candidate evidence, bootstrap the exact
environment, then selectively recover/remediate only the authorized path set.
