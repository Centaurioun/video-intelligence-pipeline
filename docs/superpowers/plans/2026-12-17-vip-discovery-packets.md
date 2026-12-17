# Discovery H3 packet register · 2026-12-17

Companion to the [plan](2026-12-17-vip-discovery-finish.md). Read its activation, resources and evidence rules first. IDs are local to VIP-FIN-26, never the old Atlas queue. H3 A11 belongs to H1 A, H2 A1. Empty boxes mean open acceptance, not missing implementation.

**Dependency key** — I independent, S soft build (green plus stable contract), B hard build (specific artifact present), V hard verify (accepted outcome). All listed predecessors required. Example: BA12,SB21 means A12 artifact plus B21 green. Release column is separate. H1/H2 inherit external edges of their children, never a chapter barrier.

**Path key** — bare Python modules under `src/vip_fvs/`, I/ and U/ under `tests/vip_fvs/integration/` and `tests/vip_fvs/unit/`, N/ under `apps/macos/VIPDesktop/Sources/`, T/ under `apps/macos/VIPDesktop/Tests/VIPDesktopTests/`. F11 under `apps/macos/VIPSandboxQualification/`. File references are inspection and test boundaries, not blanket write grants. Private records stay outside Git. See the plan for the handoff contract and launch template.

## H1 A · Reusable library

### H2 A1 Input and indexing

| H3 and owner | Needs | Release | Existing seam and tests | Procedure and exit evidence |
|---|---|---|---|---|
| A11 · Core | I | S | multi_source_index.py + I/test_multi_source_indexing.py | Start with two generated recordings and one duplicate at a different location. Trace source → member → sealed generation → reopen. Test changed revision and inconsistent stream. Record the actual supported producer and immutable member IDs. Never treat a path as identity. |
| A12 · Session | BA11 | S | personal_local_library_snapshot.py, personal_local_library_session.py + I/test_personal_local_library_snapshot.py | Publish a two-member snapshot, close, reopen and issue distinct queries. Count encoder/build calls. Require same generation and no second build, refuse stale members and incompatible profiles. Hand off a generated golden snapshot and identity expectations. |

### H2 A2 Ingest and operator status

| H3 and owner | Needs | Release | Existing seam and tests | Procedure and exit evidence |
|---|---|---|---|---|
| A21 · Ingest | SA11 | S | cli_multi_source.py, cli_personal_local_library.py + I/test_multi_source_operator.py, I/test_personal_local_library_cli.py | Map first-use choices through inspect, cost/coverage preview, consent, build and query. Test refusal without consent, progress and actionable interruption. Show which command produces members and which consumes them. If incompatible, return exact mismatch before proposing glue. |
| A22 · Core | VA12,VA21,VB12,VC11 | R | A11 + A21 routes, pilot_index.py, pilot_output_evidence.py | Witness first-use setup and import, from chosen source set through operator-confirmed scope and cost. With separate build release use only admitted inputs. Seal, independently inspect and admit outputs before retrieval. Reopen after process restart. Deliver one immutable generation ID, declared coverage, missing entries and cost receipt. If study and app formats differ, prove mapping or use separately approved derivations. Never conflate snapshots. |

## H1 B · Executable local search

### H2 B1 Runtime

| H3 and owner | Needs | Release | Existing seam and tests | Procedure and exit evidence |
|---|---|---|---|---|
| B11 · Runtime | I | S | eg2_model_loader.py, eg2_runtime.py, pilot_trust_config.py + U/test_eg2_candidate_identity.py | Compare D1/RUL-139 records and existing local vs pilot route requirements. Trace interpreter, processor, tokenizer, warning policy, issuer, egress, scratch, monitor and stop controls from source. Produce one route-specific gap list and resource envelope. No host probing. No reinstall on matching inventory. |
| B12 · Runtime | VB11 | M | eg2_runtime.py, pilot_execution.py + U/test_eg2_runtime.py | D3 under applicable release only. Revalidate actual identities and enforceable bounds before load. Exercise one bounded synthetic text/visual forward on selected profile. Record shape, finite outputs, backend, memory, elapsed, abort and teardown. Refusal or unproven controls block this route only. |

### H2 B2 Query behaviour

| H3 and owner | Needs | Release | Existing seam and tests | Procedure and exit evidence |
|---|---|---|---|---|
| B21 · Intent | I | S | terminology_catalog.py, multi_query.py + U/test_query_terminology.py, U/test_search_intelligence_surfaces.py | Probe accented French, Turkish spelling, ambiguous music vs dance and free description. Preserve original input and hard constraints, expose expansions and fallback when assistance unavailable. Use doubles only. Return frozen direct-query and assisted-query examples separately. |
| B22 · Search | BA12,SB21 | S | personal_local_library_search.py, video_retrieval.py + I/test_personal_local_library_search.py | Against A12 test no-match, wrong revision, duplicate hits and VFR windows. Require stable source/revision/stream, integer PTS range, rational timebase, profile and rank. Deliver sanitized expected results, tie and tolerance rule to study, MCP and desktop. No score-as-probability. |
| B23 · Search | VA22,VB22 | R | B22 route + pilot_retrieval.py, U/test_pilot_retrieval.py | Under read-only retrieval release run a non-scored smoke query twice and a negative control on the admitted generation. Exclude study queries and forbid tuning on held-out material. Verify actual identifiers, bounds, cost and no re-index. Output pinned session reference for live consumers. |

## H1 C · Demonstrated usefulness

### H2 C1 Study inputs

| H3 and owner | Needs | Release | Existing seam and tests | Procedure and exit evidence |
|---|---|---|---|---|
| C11 · Custodian | I | P | RUL-138 Track C, private source manifest | Prepare offline admission sheet. Owner names 5–10 representative videos, rights, operator, derivative/index, viewing and retention limits, expiry/revocation, grouping, resource ceiling. No file reads in planning. Fewer than five eligible → inconclusive. Return sanitized decision ID only. |
| C12 · Study | I | P | RUL-138 Track C, private protocol | Prepare independently. Deliver a protocol ready for joint freeze at C22. Specify 24–30 English intents before results, metadata fields and tie rules, sampling profile, no-match truth, blinded display, judges and practical thresholds. Include visual context, movement, paraphrase, ambiguity, negative controls. Keep related sources in one partition. Require independent approvals at C22. |

### H2 C2 Paired trial

| H3 and owner | Needs | Release | Existing seam and tests | Procedure and exit evidence |
|---|---|---|---|---|
| C21 · Evaluation | SB22 | S | retrieval_study_adapter.py, retrieval_study_run.py + U/test_retrieval_study_adapter.py, U/test_retrieval_study_run.py | Feed actual generated query results into PairResult → run_study. Test both-empty, missing arm, duplicate, partial judgments and wrong-run rejection. Validate blind presentation round trip and independent label recomputation. Identify the exact missing caller if generated outputs cannot reach the scorer. |
| C22 · Study | VB23,VC12,VC21 | R | C21 + B23 interfaces | RUL-130B only. Before seeing scored outputs, freeze C11 and C12 with independent approvals on source-specific truth and the B12 profile. Run paired arms once per declared pair, preserve failures. Seal rankings privately, randomize opaque IDs and prepare equal-opportunity views. Validate no arm leakage before release to judges. |
| C23 · Judges | VC22 | J | Private judgment forms and resolver | Two qualified humans work independently in parallel. Assess union of source videos equally and exact moment views separately. Freeze both original label sets before adjudicating disagreements. Never derive labels from model scores. Withheld disclosure pauses judging only. |
| C24 · Analyst | VC23 | J | C21 analysis, sanitized outcome record | Recompute fixed metrics and uncertainty. Report errors by intent and source, sensitivity and excluded counts. Deliver positive, negative or inconclusive decision against preregistration. For misses isolate one supported cause, repair in owning packet and require held-out confirmation before claiming improvement. |

## H1 D · Daily desktop use

### H2 D1 Library and inspection

| H3 and owner | Needs | Release | Existing seam and tests | Procedure and exit evidence |
|---|---|---|---|---|
| D11 · Library | I | S | media_catalog_projection.py, N/LibraryPageState.swift + U/test_media_catalog_projection.py, T/LibraryPageStateTests.swift | Use >50 generated rows with only match on page two, stale reply after clearing filter and missing index. Require global counts, reset paging, unknown distinct from zero, no source bytes. Reuse RUL-127 evidence where equivalent. |
| D12 · Preview | I | S | preview_cache.py, N/MediaImageCache.swift + U/test_preview_cache.py, T/MediaImageCacheTests.swift | Trace preview producer through admitted cache to contact sheet, filmstrip and hover. Test stale revision, prior hover, source offline and cache miss. Require bounded cached viewing, explicit missing state and no automatic deletion. Resolution alone cannot certify generation. |
| D13 · Selection | I | S | collections.py, source_playback_policy.py + U/test_media_window_collections.py, U/test_source_playback_policy.py | Save a generated WINDOW plus POINT, restart, resolve, remove and reopen. Require same source timing and reject swapped revision, ambiguous stream or unavailable original. Check failed refresh cannot re-enable removed item. |

### H2 D2 Mounted user journey

| H3 and owner | Needs | Release | Existing seam and tests | Procedure and exit evidence |
|---|---|---|---|---|
| D21 · Bridge | BB22,SD11,SD12,SD13 | S | bridge.py, desktop_workspace.py + I/test_media_daily_use_bridge.py, I/test_personal_local_bridge.py | Map catalog, hit, preview, save/reopen and seek through existing Bridge. Verify status and denial on missing authority. Pin request/response examples for Swift. Verify current ordinary startup composition separately from injected tests. Coordinate any shared handler change with E11. |
| D22 · Native | BD21,SA21 | S | N/VIPDesktopApp.swift, N/LibraryWorkspaceViews.swift, N/PersonalLocalDiscoveryViews.swift + T/MediaWorkspaceIntegrationTests.swift, T/PersonalLocalDiscoveryTests.swift | Walk actual Discover owner actions with generated doubles, including Index Manager, assistance settings, result → inspect → save → reopen → seek. Test stale response after switch. Check reachable actions, not just model methods. One Swift composition writer across all screens. |
| D23 · Native | VD22,VF12 | N | D22 app + Bridge consuming approved generated fixture | T10-B1 only on eligible host and separately released startup. Exercise actual mounted SOURCE and WINDOW, hover restoration, scroll, filter, cached/offline state, error recovery and clean exit. Record observed UI, process and state results including what was not observed. |
| D24 · Operator | VD23,VB23 | R | D23 + B23, private operator checklist | With playback, preview and selection retention rights, bind A22 first-use evidence to this setup and reopen without re-encoding. If first-use proof is missing, leave acceptance open. Replay the pinned B23 direct request. Seek two distinct hits, compare observed source PTS to permitted interval, save and re-open after restart. Verify missing disk and reattach. Capture first failure or witnessed acceptance per action. |

## H1 E · Independent AI and MCP

### H2 E1 Client integration

| H3 and owner | Needs | Release | Existing seam and tests | Procedure and exit evidence |
|---|---|---|---|---|
| E11 · MCP | I | S | mcp_server.py, mcp_tools.py + I/test_mcp_server.py, I/test_personal_local_mcp.py | Trace ordinary stdio startup with GUI closed and admitted generated session. Test bounded search, details, refusal, exit and no hidden build. Inventory actual tools versus Bridge-only actions. Return stable capability list, including limitations. |
| E12 · Parity | BE11,BB22 | S | I/test_mcp_shared_parity.py + B22 fixture | Compare direct and MCP requests on same snapshot, profile, original query and tie rules. Check source, revision, interval, ordering and missing-source state. Test stale handle denial, no private locators. AI rewrite is a separate trace. |

### H2 E2 Supported client

| H3 and owner | Needs | Release | Existing seam and tests | Procedure and exit evidence |
|---|---|---|---|---|
| E21 · Client | VE12,VB23 | R | E11 ordinary entrypoint, private client setup | With GUI closed, verify a supported client discovers the service, runs bounded direct and assisted requests, inspects cited results and handles unavailable assistance. Replay the same pinned B23 direct request. Compare ordered hit keys and native PTS with D24 during F24. Reproduce direct fallback locally. Require separate disclosure authority for external services. Log redacted setup and actual limitations. |

## H1 F · Reliable delivery

### H2 F1 Operation-specific isolation

| H3 and owner | Needs | Release | Existing seam and tests | Procedure and exit evidence |
|---|---|---|---|---|
| F11 · Qualification | I | Q | Qualification branch only, Sources/Harness/Stage2ExecutionHarness.swift, Stage2DarwinOperationalEffects.swift, Tests/Harness/Stage2ExecutionHarnessTests.swift | Resume verified local successor only. Close F38–41 in one review of deadlines, separate channels, aggregate cap, actual retained writer finalization and durable incomplete evidence. Compare frozen app/helper/control argv and event contracts. Check historical root isolation before any fresh inert tests. No expansion without a demonstrated blocker. |
| F12 · Qualification | VF11 | N | Qualification contract and T10-B0 evidence | Determine whether existing isolation and startup authority meet the actual native need. If relying on Stage 2, obtain an exact new release and record bounded observations and limits. Require additional applicable app-state and inherited Bridge proof before T10-B1. An alternative demonstrably adequate route may supersede the experiment by recorded decision. |

### H2 F2 Reliability and convergence

| H3 and owner | Needs | Release | Existing seam and tests | Procedure and exit evidence |
|---|---|---|---|---|
| F21 · Recovery | SA11 | S | multi_source_recovery.py, multi_source_lifecycle.py + I/test_multi_source_recovery.py, I/test_multi_source_lifecycle.py | Interrupt a generated build. Resume with unchanged, changed and disconnected sources. Require no partial generation served, reuse unchanged members and report skipped inputs. Record expected recovery counters. |
| F22 · Performance | VF21,VB23 | R | A22 + B23 routes, separate measured workload | First measure pilot latency, throughput, RSS/MPS, disk and resume. If separately cleared, increase in steps. Stop at first predeclared limit. Report observed hours and coverage, p50/p95 with n, cold/warm and worst-case recovery. No extrapolated guarantee. |
| F23 · Integrator | VD22,VE12,VC21,VF21 | S | Single convergence branch, affected tests only | Compare exact verified candidate deltas with engineering base. Resolve shared-file order and compare consumed contracts. Assemble only required product changes. Reuse no-change evidence. Run impacted cross-route tests on combined tree. Exclude qualification-only binaries, private fixtures and unrelated history. |
| F24 · Release | VF23,VD24,VE21,VC24,VF22 | L | Release candidate, operator instructions and acceptance record | Bind every runtime result to combined candidate or prove unchanged consumed inputs. Revalidate affected journeys. Rehearse clean install, restart, rollback preserving user data and client setup. Require C24 positive and D24/E21 direct parity for full acceptance. Obtain explicit Owner decision for measured scope. Record unsupported cases and remaining archive delta. Separate product PR and release decisions. |
