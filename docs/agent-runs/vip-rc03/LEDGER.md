# RC03 execution ledger

RC03 uses Option C and starts from signed RC02 delivery commit `c02f53297f5e1d4714932e3d21eeccaeb795659b`, tree `8bae0104abe4c100c1a86424decd31a1170632ea`. The remote delivery branch advertised that commit, and PR #395 advertised audit head `86dc31e2b072c31515976e5c96a17f43467f4ca8`. Canonical main was observed at `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`.

- P0 custody: verified private Git bundle, staged and aggregate patches, status and untracked archive. Prior worktree remains in place. Read-only app signature verification passed. Active runtime pointer matches the frozen RC02 identity. Read-only SQLite counts show two libraries, two completed 77-window jobs, one completed 411-window job, one collection and one saved window reference. The prior rollback directory is present.
- P1 checkpoint `20d992ccd`: 14 focused Swift tests passed. Tests cover selecting personal-desktop from the bundle binding, ignoring inherited workspace/import overrides, and refusing a relative binding or development override. The RC02 application root is retained.
- Stage B recovery: prior native receipts exist in the private frozen RC02 candidate. The recorded external harness directory is absent at its original path. Requested the surviving harness location from the Principal Architect. Connected populated RC03 application-to-backend evidence is pending. P2–P5 await that evidence under the Architect’s RC03 kickoff ruling.

## P1 native connection witness

Under RUL-491, recovered the historical harness from the Antigravity Stage B execution transcript (source write and two subsequent edits). Preserved it in private custody. The RC03 harness uses explicit SYNTHETIC identity, normal decoder, index writer, finalization, publication and reader. The original harness remains archival because its synthetic controller used production identity.

A distinct signed Debug bundle used its own workspace binding and the personal-desktop argument. On native launch, the library picker listed Generated Media and status showed 2 of 2 indexed windows. A search produced two native result cards. The matching bridge receipts showed library_list OK, library_status COMPLETE and library_search OK with two hits at the same generation. Child stderr was empty. The isolated app and bridge were absent after Cmd-Q. The external harness, reproduction notes and checksums are retained in private candidate custody.

This witness covers populated-library connectivity and search. Preview, collection, playback and index lifecycle still need generated witnesses, and the shipped Release artifact has its own qualification gate.
