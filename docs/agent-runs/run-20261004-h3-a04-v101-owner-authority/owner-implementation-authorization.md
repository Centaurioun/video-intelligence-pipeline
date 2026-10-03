# H3-A04 v1.0.1 Owner Authority Rebind

**Record ID:** `OWNER-AUTHORIZATION-H3-A04-V1.0.1-2026-10-04`
**Effective:** 2026-10-04
**Machine-readable binding:** [owner-implementation-authorization.json](owner-implementation-authorization.json)

## Owner ruling

The owner explicitly approves core version `h3-a04-core-v1.0.1`, whose core
document SHA-256 is
`0adb9c9d15d038cb882a7e858cfacd3e8e1c1e972bb367a1481935c20881a463`, and
authorizes core activation, the exact H3-A04 authority rebind, H3-A04
implementation, and H3-A04 verification. This is a forward-only authority
transition for H3-A04 / successor Task 6.

The prior binding was `h3-a04-core-v1.0.0` with core document SHA-256
`39c408208c547b03c2b997310c573e748a2bf285b3fc24aa473d99b5eadf5eca` and
metadata SHA-256
`14f1b258b8ec855e0f803768be06a79e3e9d244abe9c4a75bf44b3fb7730e9a0`. The new
metadata SHA-256 is
`a2d7626337ead46ad09e7abeb01d181f16e5a3710a8f1443bf2ea75e268e0a73`.

## Exact candidate and write-domain change

The approved proposal is `H3-A04-AUTHORITY-REBIND-V1.0.1-PROPOSED-20261004`
from branch `codex/h3-a04-v101-core-proposal-20261003` at exact head
`556f5040c252c9a91a481c54f950cb515cf4db9f`. The proposal file is
`.orchestration/remaining-work/prompts/proposals/h3-a04-authority-rebind-v1.0.1-proposal.json`.

The only added write-domain paths are:

- `tests/gate0/unit/evidence_dag_fixtures.py`
- `tests/gate0/unit/evidence_dag_interface_manifest.py`

No paths are removed; no directories or globs are added. `behavior_change=false`
and `contract_change=false`. No other write-domain expansion is authorized.

## Continuing authority and exclusions

The existing owner authorization
`docs/agent-runs/run-20261003-gate0-successor-authority-v1/owner-implementation-authorization.json`
remains historical authority for the existing Gate-0 successor Tasks 4–12,
including their behavioral authorization and exclusions. It is not rewritten
or superseded by this record. This record changes only H3-A04's exact core
binding and the two-path write-domain delta above; the other successor tasks
and the existing H3-A04 behavioral authorization remain governed by the prior
record.

This record authorizes implementation and verification for H3-A04 under the
new binding, subject to the existing Tasks 4–12 behavior, contracts,
dependencies, acceptance criteria, resource constraints, evidence rules, and
exclusions. In addition, it does not authorize canonical-main integration,
protected/archive execution, provider or cloud use, model downloads, Gate
promotion, or any broader write-domain expansion.

Authorization to activate the core does not mean an activation or dispatch was
performed by this evidence-only task. Atlas activation, prompt-index changes,
and A04 dispatch are expressly not performed or authorized by this task.
Canonical-main integration is expressly unauthorized.

## Provenance and preservation

The proposed binding and exact write-domain delta are recorded in the proposal
branch/head above. The old and new core document and metadata hashes are bound
in the companion JSON record. The existing Tasks 4–12 authorization record is
preserved byte-for-byte; this record is additive and non-retroactive.
