# RC03 execution ledger

RC03 uses Option C and starts from signed RC02 delivery commit `c02f53297f5e1d4714932e3d21eeccaeb795659b`, tree `8bae0104abe4c100c1a86424decd31a1170632ea`. The remote delivery branch advertised that commit, and PR #395 advertised audit head `86dc31e2b072c31515976e5c96a17f43467f4ca8`. Canonical main was observed at `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`.

- P0 custody: verified private Git bundle, staged and aggregate patches, status and untracked archive. Prior worktree remains in place. Read-only app signature verification passed. Active runtime pointer matches the frozen RC02 identity. Read-only SQLite counts show two libraries, two completed 77-window jobs, one completed 411-window job, one collection and one saved window reference. The prior rollback directory is present.
- P1 checkpoint `20d992ccd`: 14 focused Swift tests passed. Tests cover selecting personal-desktop from the bundle binding, ignoring inherited workspace/import overrides, and refusing a relative binding or development override. The RC02 application root is retained.
- Stage B recovery: prior native receipts exist in the private frozen RC02 candidate. The recorded external harness directory is absent at its original path. Requested the surviving harness location from the Principal Architect. Connected populated RC03 application-to-backend evidence is pending. P2–P5 await that evidence under the Architect’s RC03 kickoff ruling.

## P1 native connection witness

Under RUL-491, recovered the historical harness from the Antigravity Stage B execution transcript (source write and two subsequent edits). Preserved it in private custody. The RC03 harness uses explicit SYNTHETIC identity, normal decoder, index writer, finalization, publication and reader. The original harness remains archival because its synthetic controller used production identity.

A distinct signed Debug bundle used its own workspace binding and the personal-desktop argument. On native launch, the library picker listed Generated Media and status showed 2 of 2 indexed windows. A search produced two native result cards. The matching bridge receipts showed library_list OK, library_status COMPLETE and library_search OK with two hits at the same generation. Child stderr was empty. The isolated app and bridge were absent after Cmd-Q. The external harness, reproduction notes and checksums are retained in private candidate custody.

This witness covers populated-library connectivity and search. Preview, collection, playback and index lifecycle still need generated witnesses, and the shipped Release artifact has its own qualification gate.

## P2 and initial P3 witness

RUL-492 accepted the populated-library milestone and released P2. The preview port is signed at `a1b3a1af1`. Full Swift regression executed 383 tests with seven skips and zero failures. The generated Debug GUI rendered two extracted thumbnails after search without a card click. The bridge recorded two successful manifest and image pairs. The external adapter admits only the explicit synthetic generation and revalidates its source revisions. The preview extraction and response implementation come from RC03.

Initial P3 adds the bounded source window contract and a native source browser on the RC02 root. The catalog projects filenames and index status from the authenticated publication inventory. Generated stdio checks returned a distinct sample page for each of two sources and rejected a stale generation. Native interaction listed both generated filenames and selected Portrait.mp4, showing its sole indexed window and exact PTS/timebase. Three focused Python tests and 159 focused Swift tests passed, and the candidate built. This is the source browsing foundation. Per-source media filmstrips, full Contact Sheet and lifecycle witnesses remain in progress.

The next P3 slice presents an independent horizontal Filmstrip per indexed source and a selected-source lazy Contact Sheet. Both use bounded pages and the existing preview scheduler and cache. Focused Swift checks passed (26 tests). The generated native app displayed separate scrolling rows with extracted images for Portrait.mp4 and Wide.mp4. Selecting Wide.mp4 in Contact Sheet displayed only its one indexed window and image. The current two-window fixture does not establish multi-page interaction coverage or Figma parity.

## Integrated navigation checkpoint

Discover and Library now use one personal-library session and one bounded preview scheduler. Library exposes source cards, Filmstrip and Contact Sheet. Collections mounts the existing collection browser and authorized seek actions. Index & System exposes personal-library job controls. Settings shows the bundle-bound workspace and current runtime pointer rather than historical development inputs. Focus enlarges a cached candidate image and returns to the same search results. Native generated search and Focus were observed. The full Swift suite executed 383 tests with seven skips and no failures.

Generated playback reached the verified backend and returned OK, then the native player refused the timing map. A local AVFoundation probe found that the generated MP4 track's source segment starts at 1024/12288 while its target starts at zero and the backend response requested relative PTS zero. The current strict segment helper does not map offsets below source start. No mapping guard was relaxed. A verified mapping contract for edit-list and stream-relative coordinates remains necessary before claiming this playback witness.

## Draft delivery and regression checkpoint

Draft PR #396 targets `antigravity/vip-rc02-product-delivery`. Release build at signed source commit `f2a4ed7d4b3721ee93b8896337dd32a3afb0ee29`, tree `e82a80f3c297d5b6977407bd2c22b8f74a616d97`, completed. Its executable is retained privately with SHA-256 `903e4081d0758a147463ce1112798dd75bebc0942cf78cf9a3e690f5d7ec74ee`. A targeted binary scan found no prior fixture route strings or external harness filename. This is an executable checkpoint. Complete Release app and runtime provenance and the independent freeze review remain open.

Python baseline versus RC03 used the same interpreter, suite, import mode and short temporary-root form. RC03 reported 2,767 passed, 99 failed, one skipped and one xfailed. All 99 failing test IDs match RC02. The multisets of pytest exception/assertion diagnostic lines also match after normalizing the isolated temporary-root suffix. The suite remains red through those baseline failures.

Figma connector returned all 30 screenshot assets, retained privately, plus canvas metadata and prototype interaction data. The traceability register makes no frame parity claim without a full comparison. Native visual differences include the tab placement, workspace and inspector proportions, and the composition and controls of Research and Focus.

A separate generated playback control encoded with zero-based AVFoundation source and target segments. The unchanged playback path returned OK and the native AVPlayer appeared in playing state with an eight-second duration. The prior edit-list fixture remains preserved as a negative case. Playback acceptance is bounded to the verified zero-based control; broader timing compatibility still requires qualification.

## Stage B generated integration continuation

Using the existing `vip-eg2-v2-mcp-py313` Python 3.13.18 / pytest 8.3.3 environment and generated-only workspace, the private qualification harness now connects the actual candidate `LibraryManagement`, `BridgeServer`, preview service, and `CollectionStore`. The added synthetic verifier checks an explicitly `SYNTHETIC` sealed generation, exact manifest and row/window identity, source occurrence/revision/digest, and exact PTS/timebase; it does not fabricate production authorization. MCP `library_list`, `library_status` (`COMPLETE`), and `library_search` (two hits) passed. An actual JSONL bridge sequence created a persistent collection, added one verified window reference, listed it, closed/reopened the SQLite store, and read back the same generation-bound reference.

Native app evidence on the same isolated generated fixture: Discover search returned two candidates and automatic preview images; Library showed both source filenames and indexed-window counts; Collections created and listed a collection, saved a selected VIDEO_WINDOW from Discover, and displayed the persisted reference after navigating to Collections. Child bridge log records collection list/create/detail/reference-list/add operations as `OK`. Displayed provenance includes occurrence ID, source revision ID, SHA-256, stream index, PTS interval, rational timebase and MATCHED evidence class.

This generated witness closes the prior connected-populated-library and collection-storage gap for the exercised fixture. It does not establish multi-page Contact Sheet coverage, VFR offset playback, cancellation/retry, MCP parity beyond list/status/search, all NQ01–NQ11, 30-frame visual parity, complete Release provenance, independent review, or installed-product acceptance. Keep the separate edit-list playback failure open. Exact private receipt and log digests are in the private recovery directory; no generated media, database, screenshot, private index, or host detail is committed.
