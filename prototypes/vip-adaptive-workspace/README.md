# VIP UI-02 — isolated synthetic interaction prototype

Status: design-only browser prototype; not native VIP or real retrieval. Canonical design checkpoint `ce9bd14eda03dd69fab67f48211870e4f8fdd20f`, Figma v0.2 `2432183248610343945`, fixture-v1.1. The ZIP is a handoff artifact, not a Git commit or merge. No external source copied; no real archive, media, inference, provider, collection DB, editing, or deployment.

## Try it

Open `offline.html` in an existing browser with JavaScript enabled. It is self-contained and has a hash-based Content Security Policy that disallows network connections, remote assets, forms and media. Actual tested route: Playwright injects these exact bytes into an existing blank Chromium document; direct file-open and module-server navigation were not observed here. Refresh discards the in-memory session. The mock starts with six fixed hits for the frozen query `fouette dönüşleri`; a replay of this query or `fouetté turns` can return fixture hits. Other queries give a synthetic empty response, not real retrieval.

- Library: filter by `Stage`; choose S02 and inspect cached context.
- Discover: use Search mock, then Synthetic response controls to simulate completion/error/empty/stale response; group or flatten results. Choose Research to inspect, step samples, and return. H01 can be saved once; all originals and unsupported candidate actions stay denied.
- Layout, navigation, density, theme and focus are separate presentation axes. View Index & System for the independent source states, Settings for reduced motion and theme. Use the keyboard to navigate result cards and sample strips.

## Reproduce (no dependency installation)

From this directory with existing Node 22-compatible runtime:

```sh
node --test tests/state.test.mjs
node build-offline.mjs
```

If existing Python Playwright and Chromium are available on Linux:

```sh
python tests/browser_journeys.py /path/to/isolated/evidence
```

The harness uses `/usr/bin/chromium`; on another OS the local executor must select an already available Chromium executable and document that harness-only adaptation. Do not download a browser or install dependencies under this grant. No browser policy changes. The test uses `set_content` and no URL navigation. If policy and local permissions permit, the separate module route may be manually checked by `python3 -m http.server 8765 --bind 127.0.0.1 --directory .`; open loopback and stop only your own server. That route was blocked by administrator policy in the ChatGPT container and is NOT_OBSERVED, not a test pass.

Files: `index.html`, `styles.css`, `fixture.mjs`, `state.mjs`, `views.mjs`, `main.mjs`, `tests/state.test.mjs` implement the planned map. `build-offline.mjs`, `offline.html`, `tests/browser_journeys.py` are the bounded portable offline verification/delivery addendum. No dependencies, build tooling, CDN, remote fonts, images, actual video, decoder, filesystem runtime or application server.

## Verification and limits

Node v22.16.0: 18 passed, zero failed. Chromium 144.0.7559.96: 11 observed passes (J1-J8 plus responsive layout, first-six-card scan and sample/aspect regression); zero page requests, page errors or console errors. Scope: synthetic DOM only. No independent human user evaluation, real thumbnails, hover decoding, native accessibility, actual search latency, performance budgets, persistent storage, actual source identity/playback, or full native integration. Rendered samples are abstract blocks. UI uses system fonts instead of Figma Inter to avoid network/font dependencies. Conditional compare layout, full crop/hover and native behavior remain deferred. The repository's workspace verifier and full secret audit were NOT_RUN (no checkout or Gitleaks in this container). No product code pushed; local executor must verify before committing/publishing an isolated prototype branch. See evidence in the package and PR #346.
