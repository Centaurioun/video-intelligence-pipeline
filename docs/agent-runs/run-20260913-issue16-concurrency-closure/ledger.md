# Issue 16 orchestration ledger

- run: `run-20260913-issue16-concurrency-closure`
- frozen certification target will be recorded before the three certifier lanes
- required child model: `gpt-5.6-luna`, reasoning `medium`
- write policy: certifiers are isolated `REVIEW_ONLY` lanes; each owns one memo
- historical Issue #15 tree is read-only

## Main preflight

- synchronized canonical `main` / `origin/main`: `2a0ad6f8d7fa3f88921ae1cd18119a282aac1ff5`
- `PILOT_BASE_SHA`: `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`
- `CONTINUATION_BASE_SHA`: `da0eaa57e453a953bfdc2353288b1f032f875ba6`
- candidate pre-certification head: recorded by the main agent after this ledger commit

## Lane assignments

| lane | scope | memo | status |
|---|---|---|---|
| cert-a | authority, packet compliance, lineage | `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/certifiers/cert-a.md` | planned |
| cert-b | execute checked-in fixture; accounting, intervals, recovery | `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/certifiers/cert-b.md` | planned |
| cert-c | tests, static hygiene, forbidden side effects | `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/certifiers/cert-c.md` | planned |

No candidate writer is active. The main agent remains the sole integrator.
