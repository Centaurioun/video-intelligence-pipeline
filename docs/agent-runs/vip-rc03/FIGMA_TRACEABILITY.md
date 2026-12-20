# RC03 Figma traceability

The authoritative Figma connector returned metadata, prototype interactions and screenshot references for the 30 audit frames. Native observations below are partial and use a generated library. No frame has full visual parity clearance.

| Frame | Design state | RC03 evidence or deviation | Visual verdict |
|---|---|---|---|
| 15:335 | Library / visual gallery | Generated native Gallery shows selectable source cards, selected-source inspector with occurrence/revision identity, and the selected source's cached PTS/timebase sample. The work area now maintains a 420-point minimum height. The two-source generated fixture does not match the six-source Figma composition; metadata filters and the exact card proportions remain different. | Open |
| 15:466 | Library / filmstrip & contact sheet | Two native rows with images. Scroll independence needs multiple windows per source. | Open |
| 15:702 | Discover / visual ranked results | Native search and automatic thumbnails observed. Navigation and composition differ. | Open |
| 15:821 | Discover / grouped compact results | List display available. Group semantics unverified. | Open |
| 15:920 | Research / candidate & source context | Native Research now separates ranked query results, same-occurrence query matches and whole-source indexed samples; selected candidate inspector and exact source PTS/timebase observed. Composition still differs from Figma. | Open |
| 15:1095 | Focus / cached visual inspection | Native generated Focus opens the selected cached candidate with PTS/timebase and returns to the same query and selection. Figma sample navigation and stepping remain incomplete. | Open |
| 15:1163 | Library / hover scrub state | Native generated Contact Sheet hover changed the shared inspector from PTS 0..<131072 to 393216..<524288 and back, each at timebase 1/16384 with MATCHED evidence. The bridge recorded only the three initial/catalog-page `library_samples` requests, with no new request on hover. The 34-window generated source and revision were confirmed; full Figma layout parity remains open. | Open |
| 15:1303 | Library / light theme | Appearance preference available. Light-state capture pending. | Open |
| 15:1434 | Research / compact inspector closed | Frame-specific native witness pending. | Open |
| 15:1558 | State board / actions & archive lifecycle | Frame-specific native witness pending. | Open |
| 16:334 | Library / full contact sheet | Candidate native Contact Sheet loaded the selected generated source from 32 to 34 of 34 indexed windows via its bounded page control; the lazy grid displayed exact PTS/timebase labels. Hovering a cached grid item updated the shared inspector's exact PTS/timebase with no additional sample request. Inspector Filmstrip remains 32 of 34 and source-switch comparison remains open. | Open |
| 16:427 | Collections / retained candidates | In the generated workspace, created and reopened a collection, saved the selected search hit through the explicit Collection picker, and reopened its historical reference. The UI and bridge showed successful `collection_add_window`, occurrence `occ_d077b7d0de5856d7b0ca65faf2594e3e`, revision `rev_6be4ddea803a58fbb5c897fcdbfac4e3`, source SHA-256, stream 0 and exact PTS `2752512..<2883584` at `1/16384`. Restart persistence, historical playback, and Figma composition remain open. | Open |
| 16:508 | Index & System / archive lifecycle | Personal library job controls mounted. Generated cancellation pending. | Open |
| 16:609 | Settings / local and AI routes | Settings now groups persisted appearance/browsing preferences and reports registered-library count and selected index coverage from the connected generated bridge. Its generated harness has no runtime/current symlink, so the runtime label is honestly Unavailable; production pointer evidence and AI-route design comparison remain open. | Open |
| 17:457 | Research / selected candidate sample 42:22 | The connected generated Research result and whole-source sample grid were observed. A native pointer was placed over a visible cached sample, but no exact PTS change appeared in the inspector; Research hover remains unverified. | Open |
| 17:633 | Focus / selected candidate sample 42:22 | Native generated Focus opens and returns without losing the search result. Exact target sample and previous/next stepping remain outstanding. | Open |
| 17:702 | Contact sheet / selected source sample 1:02:16 | Source isolation observed for one generated source. Hovering a different cached contact-sheet sample updated the shared inspector's exact source PTS/timebase. The specific Figma timestamp 1:02:16 and click/selection behavior remain unverified. | Open |
| 17:796 | Research / retained reference (planned) | Frame-specific native witness pending. | Open |
| 19:519 | Research / expanded evidence | Frame-specific native witness pending. | Open |
| 19:727 | Source viewer / independently eligible scenario | Backend playback verified. Native PTS mapping refused the fixture edit list. | Open |
| 21:557 | Discover / ready and explicit route | Ready search UI and returned results observed. Design comparison pending. | Open |
| 21:710 | Discover / pending new query | Frame-specific native witness pending. | Open |
| 21:873 | Discover / completed with no hits | Frame-specific native witness pending. | Open |
| 21:1034 | Discover / runtime unavailable | Frame-specific native witness pending. | Open |
| 21:1195 | Discover / partial scope and preview states | Frame-specific native witness pending. | Open |
| 21:1320 | Research / minimum 900×620 | Minimum-size visual comparison pending. | Open |
| 23:677 | Discover / raw compact list | Frame-specific native witness pending. | Open |
| 23:776 | Discover / grouped gallery | Frame-specific native witness pending. | Open |
| 24:749 | Discover / terminal request failure | Frame-specific native witness pending. | Open |
| 24:814 | Research / minimum 900×620 next sample | Minimum-size interaction comparison pending. | Open |
