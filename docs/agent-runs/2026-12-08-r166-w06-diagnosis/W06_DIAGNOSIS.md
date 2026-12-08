# W06 Native Isolation Diagnosis

**Problem:** `VIP06-PROBLEM-W06-A-001 — Native launch isolation and operator attachment`
**Diagnostic scope:** static review of retained records and launch/path code only
**Disposition:** **OPEN — root cause unverified; safe native launch/attachment not established**

## Findings and evidence status

| Claim | Status | Evidence and limit |
|---|---|---|
| The task app and bridge were started through Launch Services without the lane environment; eager bridge initialization accessed the host's default collection database. | **REPORTED** (controller-reported historical observation) | The VIP-06 terminal handoff records this at [`VIP-06_TERMINAL_HANDOFF_2026-12-03.md`](../../project/VIP-06_TERMINAL_HANDOFF_2026-12-03.md#L71-L80), especially lines 73–80. This diagnosis did not reproduce or independently observe the event. |
| A persistent database modification occurred. | **NOT_OBSERVED** | The handoff says whether persistent modification occurred was not observed and that no collection rows or contents were inspected (lines 75–78). No database was accessed for this diagnosis. |
| The host preference timestamp cause, process-bound GUI attachment, and launch isolation were established. | **NOT_ESTABLISHED** | The handoff explicitly leaves these unestablished (line 77). |
| Task-owned processes were absent after containment. | **REPORTED** | The handoff records task-owned processes as absent after containment and unrelated pre-existing app/bridge processes as intentionally left alone (line 79). No process inventory was performed here. |
| Desktop code constructs bridge paths and passes a child environment. | **STATICALLY OBSERVED** | [`VIPDesktopApp.swift`](../../../apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L31-L85) derives collection DB, preview cache, and playback-policy paths from `settings.indexRoot`, supplies them as arguments, constructs a restricted child environment, and copies selected parent variables. Lines 266–296 create and launch a child `Process` with that configuration. This shows current source behavior, not the historical Launch Services configuration or environment. |
| The bridge rejects a missing collection DB argument and checks the resolved DB parent is within the configured index root. | **STATICALLY OBSERVED** | [`bridge.py`](../../../src/vip_fvs/bridge.py#L660-L672) checks absolute path, traversal/NUL, resolved parent containment, and no-follow file validation. [`bridge.py`](../../../src/vip_fvs/bridge.py#L691-L695) applies it during startup, and lines 841–842 require `--collections-db`. This check alone does not prove that the index root itself is temporary or isolated from host data. |
| The historical Launch Services path selected a particular index root, used the current bridge configuration, or reached the database through a specific fallback/symlink/alias. | **NOT_OBSERVED** | The retained handoff reports host-default access but does not identify the operative configuration or exact path resolution. No original incident packet or primary process/configuration trace was available in the reviewed repository records. Static current code cannot reconstruct historical runtime inputs. |
| A specific code defect caused the incident. | **INFERRED: NOT ESTABLISHED** | The mismatch between a reported Launch Services start without the lane environment and code that receives paths/environment through explicit launch configuration suggests a configuration/provenance boundary failure may be relevant. This is only a hypothesis; available evidence does not identify the cause. |

R164/R165 preserve the incident as an open readiness gap and require diagnosis before any later native probe; see [`GAP_MATRIX.md`](../2026-12-08-r164-completion-planning/GAP_MATRIX.md#L21-L21) and the bounded plan [`2026-12-08-vip-r165-w06-isolation.md`](../../superpowers/plans/2026-12-08-vip-r165-w06-isolation.md#L13-L25). The plan explicitly prohibits host DB access, launch/reproduction, GUI/MCP execution, and machine-state changes in this diagnostic packet. The VIP-06 handoff also states prior execution grants ended and a future native path needs separate authorization and proven startup-bound isolation.

## Diagnosis

The evidence supports a **reported unsafe startup outcome**, not a verified explanation of how it happened. Current source constructs the desktop bridge's collection database path from the configured index root and passes an explicit child environment. The retained incident report says the app was launched through Launch Services without the lane environment and the bridge accessed a host-default database. The historical settings, resolved paths, process identity, and primary trace needed to connect those facts are unavailable here. Therefore the underlying cause remains **NOT_ESTABLISHED**. Whether any persistent database or other host filesystem change occurred remains **NOT_OBSERVED**.

No safe GUI launch or reliable process-bound attachment is established. The W06 problem remains **OPEN**. This diagnosis provides no runtime qualification and no authorization to launch, inspect host state, or remediate.

## Minimum contract for a later synthetic isolation probe

This is a prerequisite contract for a **separately authorized** future probe; it does not authorize one.

1. Use newly generated synthetic fixtures only. Before process creation, designate one fresh temporary root and enumerate every writable path: collection DB, index/artifact roots, preview/cache paths, recovery journals, logs, temporary files, and application configuration/state locations.
2. Resolve each path to its canonical target before launch, reject symlinks/aliases or any target outside the designated root, and fail closed on missing, ambiguous, inherited, or unknown defaults. Do not rely on a lane environment variable alone as proof of isolation.
3. Bind the exact executable, app identity, bridge arguments, environment allowlist, temporary root, and fixture/config digests into a launch record. Capture the spawned process identity from the launcher and require the GUI attachment mechanism to bind to that exact process. Unknown or pre-existing app/bridge processes must not be attached to or terminated.
4. Make startup refusal observable and deterministic when any required path is absent, resolves outside the temporary root, or cannot be proven. Prove by startup receipts and before/after metadata/content digests of the **synthetic temporary artifacts** that writes remain within the root; never inspect or use the host collection DB as a comparison source.
5. After the separately authorized probe, confirm the exact child process exited and only then remove temporary artifacts within the designated root. Do not clean global preferences, caches, or unrelated process state.

**Immediate stop condition:** before launch or during the probe, stop on any host-default path resolution, out-of-root canonical target, symlink/alias that defeats containment, missing/ambiguous configuration, unexpected process identity, uncertain GUI attachment, evidence of persistent state outside the temporary root, or inability to prove the writable-path set. Preserve the diagnostic record and do not retry by another launch route.

## Work performed and limits

Reviewed retained repository documentation and current desktop/bridge source only. Did not access a host database, inspect collection contents, enumerate processes, launch or attach GUI/MCP, reproduce the historical procedure, mutate machine/app configuration, or run tests. The diagnosis is limited by the absence of primary incident traces and historical runtime configuration; those unknowns remain explicit rather than inferred as facts.
