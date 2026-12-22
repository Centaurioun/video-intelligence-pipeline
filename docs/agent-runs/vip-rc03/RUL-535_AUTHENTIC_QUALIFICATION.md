# VIP-RUL-535 authentic RC03 qualification checkpoint

**Disposition: partial; operational qualification remains incomplete.** This record covers one isolated native RC03 session on 2026-12-22. It does not supersede historical evidence or qualify the installed RC02 application.

## Candidate and corpus

- Frozen candidate source: `c6abbb8d126436e42ae5703a14dafe1fc8a69f04`, tree `d3ff4625139ca830e91f6fd82d45f07378c7c8e5`, release `c6abbb8d1264-d3ff4625139c`.
- The frozen candidate executable identity remains the RUL-535 value. A private qualification copy was bound to its own version-matched workspace and ad-hoc re-signed after its workspace plist binding was changed. Its executable hash is therefore not presented as the frozen package hash. The frozen candidate and installed RC02 app were not modified.
- The isolated workspace opened the authenticated `ballet-samples` library, with 8 indexed sources and 77/77 windows. The eight admitted source identities and byte sizes were rechecked against the sample root and all matched. No semantic query, inference request, indexing, reindexing or production activation was issued.
- Selecting the separate `ballet` entry first showed 411/411 windows. It was not used as evidence for the authorized sample corpus.

## Native observations

- **Q01 — Startup: partial.** The private RC03 app opened against the authorized release and isolated workspace. The library selector displayed `ballet-samples` with 8 indexed and 77/77 windows after selecting it.
- **Q02 — Gallery: incomplete.** The Library page reported `0 of 0 registered sources` and `Source catalog unavailable.` No authentic thumbnail, source card or inspector content was available to inspect.
- **Q03 — Filmstrip: NOT_OBSERVED.** No source catalog was available.
- **Q04 — Contact Sheet: NOT_OBSERVED.** No source catalog was available.
- **Q05 — Research: NOT_OBSERVED.** A semantic query would exceed the authorized query budget of zero.
- **Q06 — Focus: NOT_OBSERVED.** No authentic result was available, and no semantic query was issued.
- **Q07 — Playback: NOT_OBSERVED.** No authentic result or source selection was available.
- **Q08 — Interaction safety: NOT_OBSERVED.** No rapid-selection or stale-response scenario was run.
- **Q09 — Presentation: partial.** Gallery, List, Filmstrip and Contact Sheet controls were visible; density was Comfortable, inspector on, appearance System. Responsive behavior and preference persistence were not tested.
- **Q10 — Figma: NOT_OBSERVED.** No candidate-bound comparison against the 30 registered frames was made in this session. No parity claim is made.
- **Q11 — Shutdown: partial.** Normal quit was requested. The private RC03 app and its desktop helper exited; no force signal was used. The model-owner startup/shutdown exception below prevents a clean-lifecycle pass.

No native screenshots were retained in this checkpoint. Accessibility observations are recorded here from the live native accessibility tree; they are not represented as screenshot evidence.

The private receipt is retained outside Git and is content-addressed by SHA-256 `9f35b6fafc1957186b47a2dc21eb5fded589a9349bc03fb51d1510d8206e61cb`.

## Model owner and backend limitation

The single authorized isolated owner lifetime was consumed by the candidate startup path. Its private owner log records local model construction and MPS memory samples (1,494,520,320 allocated bytes and 1,543,979,008 driver bytes at the logged sample). The `sample` label is the resource guard’s memory observation; no embedding/search request was sent. At idle shutdown the owner raised `IsADirectoryError` in `close_if_idle` while opening the isolated workspace’s `personal/attachments` directory as a writer-lock file. The directory and lock artifacts were preserved; no manual removal or lock bypass was attempted. No further isolated owner lifetime is authorized by RUL-535.

The UI’s `Source catalog unavailable` state is observed, but the specific bridge error causing that state was not captured. The owner shutdown exception is a concrete lifecycle defect in the isolated run; it is not asserted as the proven cause of the catalog failure.

The normal VIP MCP availability restoration attempt used the existing read-only `library_list` tool and returned `Transport closed`. No configuration was changed and no semantic query was issued. At the final process check there was no `vip_fvs.personal_delivery` owner, MCP or desktop process and no owner socket. Normal MCP restoration therefore remains pending a supported reconnect path.

## Preservation and limitations

- All eight admitted source identities matched their expected SHA-256 and byte size after qualification.
- Operational RC02 registry, jobs and collections hashes matched their recorded preflight baselines; its runtime pointer remained `releases/31695f19fe82-d34f7857bbe7`.
- Installed RC02 was not launched or modified. No unrelated client, Antigravity, original media, operational index, collection or preference was changed.
- Existing Python focused/full-suite discrepancy remains unresolved. No test suite was rerun.
- Private per-source identity and process details are retained only in the host-local qualification receipt; no source media, index artifact, screenshot, query or raw private receipt is committed.

**Next disposition required:** Architect to resolve the owner shutdown/workspace-lock issue and the supported MCP reconnection path before another owner lifetime or a renewed native walkthrough. Keep the RC03 Goal incomplete.
