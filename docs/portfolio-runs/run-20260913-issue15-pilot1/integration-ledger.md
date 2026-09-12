# Portfolio integration ledger

| step | state | evidence |
|---|---|---|
| bootstrap/freeze | ACCEPTED | `manifest.md`, `backup-manifest.md` |
| bounded canary | ACCEPTED | Controller B receipt; single/two-controller synthetic measurements |
| Controller A milestone | ACCEPTED | candidate `f772fc41cdeb4ec19ff2a46a0f2362d31b7172e3`, receipt binding `228a21746e4b2bf0709c3f27fa916642f7def3ea` |
| Controller B milestone | ACCEPTED | candidate `94114153d88660e7054cf750ee30090cc3b66397`, receipt binding `1efcf1b0a3f18d7093484c4ffc517e68abd8589b` |
| deferred intake | ACCEPTED | exact reachability, path disjointness, frozen-base and contract checks |
| integration candidate | ACCEPTED | isolated branch head after deterministic A-then-B cherry-pick |
| three-lane certification | NEEDS_WORK | initial A/B/C and fresh A/B/C memos; fresh B blocker remains |
| closeout | NEEDS_WORK | `disposition.md`; no promotion to canonical main |

Canonical `main` remains untouched during all portfolio steps.
