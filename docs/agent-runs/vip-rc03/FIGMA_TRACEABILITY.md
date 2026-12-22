# RC03 Figma traceability

The authoritative Figma connector returned metadata, prototype interactions and screenshot references for the 30 audit frames. Native observations below are partial and use a generated library. No frame has full visual parity clearance.

| Frame | Design state | RC03 evidence or deviation | Visual verdict |
|---|---|---|---|
| 15:335 | Library / visual gallery | Generated native Gallery shows selectable source cards, selected-source inspector with occurrence/revision identity, and the selected source's cached PTS/timebase sample. The work area now maintains a 420-point minimum height. The two-source generated fixture does not match the six-source Figma composition; metadata filters and the exact card proportions remain different. | Open |
| 15:466 | Library / filmstrip & contact sheet | Connected generated GUI showed two source rows with images and independently advancing horizontal pagination for 34-window and 12-window sources. Contact Sheet loaded Long-source from 32/34 to 34/34, then switched to Second-source at 12/12. Clicking Long-source PTS 131072..<262144 moved the shared inspector to that exact window; switching source reset the inspector to the new source's first window. Layout and six-source Figma composition parity remain open. | Open |
| 15:702 | Discover / visual ranked results | Native search and automatic thumbnails observed. Navigation and composition differ. | Open |
| 15:821 | Discover / grouped compact results | List display available. Group semantics unverified. | Open |
| 15:920 | Research / candidate & source context | Native Research now separates ranked query results, same-occurrence query matches and whole-source indexed samples; selected candidate inspector and exact source PTS/timebase observed. Composition still differs from Figma. | Open |
| 15:1095 | Focus / cached visual inspection | Figma node 15:1095 and its prototype interactions were read through MCP. Generated native Focus now shows an accessible Previous/Next control pair and chronological same-occurrence cached candidate strip. Next changed exact PTS 2097152..<2228224 to 2359296..<2490368 at 1/16384; selecting the first strip tile moved to 0..<131072 and Back preserved that result. Current native surface is still a sheet, and the generated windows are sparse query matches rather than a dense local-media sample sequence; full-frame layout parity remains open. | Open |
| 15:1163 | Library / hover scrub state | Native generated Contact Sheet hover changed the shared inspector from PTS 0..<131072 to 393216..<524288 and back, each at timebase 1/16384 with MATCHED evidence. The bridge recorded only the three initial/catalog-page `library_samples` requests, with no new request on hover. The 34-window generated source and revision were confirmed; full Figma layout parity remains open. | Open |
| 15:1303 | Library / light theme | Appearance preference available. Light-state capture pending. | Open |
| 15:1434 | Research / compact inspector closed | Frame-specific native witness pending. | Open |
| 15:1558 | State board / actions & archive lifecycle | Frame-specific native witness pending. | Open |
| 16:334 | Library / full contact sheet | Candidate native Contact Sheet loaded the selected generated source from 32 to 34 of 34 indexed windows via its bounded page control and displayed exact PTS/timebase labels. Explicit sample selection moved the shared inspector to the clicked window; switching to the second generated source displayed 12/12 windows and reset the inspector to that source's first window. Figma composition and exact frame parity remain open. | Open |
| 16:427 | Collections / retained candidates | In the generated workspace, created and reopened a collection, saved the selected search hit through the explicit Collection picker, and reopened its historical reference. The UI and bridge showed successful `collection_add_window`, occurrence `occ_d077b7d0de5856d7b0ca65faf2594e3e`, revision `rev_6be4ddea803a58fbb5c897fcdbfac4e3`, source SHA-256, stream 0 and exact PTS `2752512..<2883584` at `1/16384`. Restart persistence, historical playback, and Figma composition remain open. | Open |
| 16:508 | Index & System / archive lifecycle | Personal library job controls mounted. Generated cancellation pending. | Open |
| 16:609 | Settings / local and AI routes | Settings now groups persisted appearance/browsing preferences and reports registered-library count and selected index coverage from the connected generated bridge. Its generated harness has no runtime/current symlink, so the runtime label is honestly Unavailable; production pointer evidence and AI-route design comparison remain open. | Open |
| 17:457 | Research / selected candidate sample 42:22 | The connected generated Research result and whole-source sample grid were observed. A native pointer was placed over a visible cached sample, but no exact PTS change appeared in the inspector; Research hover remains unverified. | Open |
| 17:633 | Focus / selected candidate sample 42:22 | Generated Focus updates exact selected PTS/timebase through Previous/Next and strip-tile selection, then returns to the selected result. The illustrative Figma time 42:22 and exact visual state remain unverified; current fixture uses synthetic ranked windows and the Focus surface remains a sheet. | Open |
| 17:702 | Contact sheet / selected source sample 1:02:16 | Source isolation observed for generated sources. Hovering and explicit click selection of cached contact-sheet samples update the shared inspector's exact source PTS/timebase. The specific Figma timestamp 1:02:16 and frame composition remain unverified. | Open |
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
