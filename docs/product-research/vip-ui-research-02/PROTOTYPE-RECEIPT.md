# VIP-UI-02 — T5/T6 synthetic interaction prototype receipt

**Status:** LOCAL_SYNTHETIC_PROTOTYPE_VERIFIED / REPOSITORY_PUBLICATION_HELD. T5/T6 evidence bounded to the exact offline artifact. No native/product implementation.
**Base:** design checkpoint ce9bd14eda03dd69fab67f48211870e4f8fdd20f; Figma file eHIFbQvyNcGJhKP4lXfD3Q, version 2432183248610343945; fixture-v1.1 additive to frozen fixture-v1. Original plan and design register retained.
**Owner:** lead inline. No agents or new engineering controller dispatched.

## 1. Artifact identity and custody
The lead built the prototype in a fresh scratch container, not an actual VIP checkout/worktree. The downloadable conversation attachment is `VIP-UI-02-synthetic-prototype.zip` (2,092,331 bytes; 40 members). It is NOT stored in GitHub; no Git candidate SHA exists for its code. The exact ZIP must be provided to the local executor; do not assume chat sandbox paths exist on the Owner's Mac.

- ZIP SHA256: f7aa8ccc5e6529e0adfa39f5f6d469d9ab08cc4ab7cacb2639263e894df54298
- Standalone `VIP-Adaptive-Workspace.html` / `prototypes/vip-adaptive-workspace/offline.html`, 61,575 bytes, SHA256 9bb27d3eac4e84cbd7e841b3e274e45a645a997aad8af686caa843d2940bc6cb
- MANIFEST.sha256 SHA256 3d739d273a55428fe20ea6d882e65eae173dc9fe3d43929e148d10fc43ff652c
- Final Node log SHA256 748d1d8b9355db5090cbde7fa4fc8b2525e1f454a321a0e71288ef0036fde754
- Final browser report SHA256 bd1b1e9e3eda888268617438b77e1ba2d17be57f5a9e5997080460dab2d9c5da

ZIP readback validated all manifest-member SHA256 values and archive CRCs. Exact source member hashes:
| Relative to prototypes/vip-adaptive-workspace/ | SHA256 |
|---|---|
| README.md | d10a1c433de727beffc7d6e7ed2217637f84b373891bc3887d678fa65087dad2 |
| build-offline.mjs | b37a7b48556ddd18dcff1556caedad92d5d2f4b8ca636a3f4b4264d30aff51c9 |
| fixture.mjs | 67db424ea5a39ba5f2e8d3e5500d8f47a986c3a7d412526de054d137db8940c2 |
| index.html | 6df1897195257769cec083cb19d5f23027b455c8ad7d6f814c82aa0ea93780c8 |
| main.mjs | 041fdb1742620935c3053348609f602742d72d2b4680cb24cdb89e363e3a4d26 |
| offline.html | 9bb27d3eac4e84cbd7e841b3e274e45a645a997aad8af686caa843d2940bc6cb |
| state.mjs | aec8aa53a314fd0a4e5dd28fd10a465c8b7c2faafc27009cc55070673e167ca8 |
| styles.css | def1007f34f2bb266b1498d579036ffe327e5e5e517e0a34a2a9b2183a5c7ef6 |
| tests/browser_journeys.py | 4dc0f9163ce141f96ccb90ab61a70cc56f4a82fa9dd3f5228a8b7808aab3bb7d |
| tests/state.test.mjs | 7acec782f80e858f587b055ed87e92053469d5a9171cd033ff93716b618b0d70 |
| views.mjs | 61aa14b7fa80cb64785fdd445e9c785bb038b605818347d7e495cce536cb68b6 |

## 2. Implementation boundary
Independent zero-dependency fixture-only browser UI. Frozen fixture and addendum reproduced and verified by length and deterministic FNV64 UTF-16 consistency fingerprints e4672f8b6456e058 / 3db95f6debd9406f (not security hashes). Shared reducer, immutable fixture, explicit local-mock/AI-unavailable modes, stable generation/rank/selection, source-group projection, separate local and coarse sample contexts, per-source sample restoration, deny-first capability actions, H01-only idempotent in-memory save, truthful coverage. No provider or actual inference. Frozen query/effective phrase replay only; arbitrary query yields mock empty, not fabricated semantic result. No package/CDN/network/media access. No external source copied. Offline bundle deterministically derived from four modules plus CSS with hash-based CSP blocking network, media, fonts, images and form submission. Build/test helpers use only local synthetic artifact files. No production implementation.

## 3. Actual verification
Node v22.16.0, Chromium 144.0.7559.96, existing Python Playwright. No installation. Ran `node --test tests/state.test.mjs` from prototype root: final process exit 0, 18/18 pass, 0 fail. Initial inert reducer RED: 14 failed, 3 passed (fixture and deny guards); first GREEN 17/17. Added regression RED failed as expected; final GREEN 18/18. Same-source H03 coarse-sample expectation changed from reset to P1 to intentional P2 restoration; local candidate samples still denied. 
Ran `node build-offline.mjs` and `python tests/browser_journeys.py <isolated-evidence-dir>` on exact final bytes: exit 0, J1–J8 and three additional cases 11/11 PASS_OBSERVED. 0 observed page requests, page errors and console errors. Actual browser DOM in memory via Playwright set_content, about:blank, no URL navigation. Local loopback navigation was rejected with ERR_BLOCKED_BY_ADMINISTRATOR; managed Chromium URLBlocklist wildcard observed; own server stopped, no policy change. Do not infer module HTTP server, direct file URL, native app, OS accessibility, performance or network containment qualification from this test. The extra standalone bundle was chosen for genuinely offline delivery/testing, not to access blocked network routes.

| Evidence case | Actual scope |
|---|---|
| J1 | Stage title filter -> S02/S05; offline source cached overview, no original |
| J2 | Frozen Turkish/effective query, loading G2, reject stale G1, replay six fixed hits |
| J3 | Source grouping and raw-rank round trip, selected H03 retained, ranked list |
| J4 | Source/coarse vs local sample selection; H01 coordinate retained; H03 approximate and denied |
| J5 | Save once, collection fixture point/identity, return to G1 and H01 |
| J6 | 50 shown, total unknown; stale/partial/missing sources, error/empty |
| J7 | Arrow focus in results/sample strips, Focus/inspector return, reduced motion/theme |
| J8 | Both semantic routes unavailable, explicit Library fallback and later mock restore |
| Layout audit | 1280×800, 1440×900, 1920×1080, 980×760, 760×800; no document-wide horizontal overflow for three main views; Library filter in Research |
| Viewport scan | First six cards visible above footer at 1440×900 |
| Sample/geometry | Aspect ratios 16:9, 4:3, 9:16; bounded tolerance 0.025; separate source/local context and restored selection at multiple widths |

Final screenshots in ZIP evidence/browser-release/, including J1-offline-source.png, J3-groups.png, J4-denied-window.png, J4-distinct-sample-context.png, J5-collection.png, J7-light-library.png, J8-no-fallback.png and layout-size variants. They are actual prototype renders, not source footage. Actual test logs preserved in package. No screenshot upload to repository in this turn.

## 4. T6 author audit and bounded correction
Manual comparison of rendered screens with selected Figma v0.2, not full Product Design plugin or independent human UX audit. Observed differences: actual native HTML controls/system fonts vs Inter; mock scenarios exposed separately; no real images. Repaired initial browser 8/10 (Library filter absent in Research and last card row below footer); rerun 10/10. Later actual rendered research view exposed incorrectly stretched media mat (~3.09 rather than 16/9) and source sample stepping not updating primary mock preview. Added reducer and browser regression; separated active scope and per-source restoration; aspect now fit against actual container, regression pass. Final capture still uses scroll for dense research and narrow views; not a visual identity final sign-off. Abstract samples have no actual cached frames. Hover scrub, crop, static compare implementation, native VoiceOver and real persistence unqualified/deferred. Full native performance and user preference not measured. No additional UI ideation necessary to close this prototype objective.

## 5. Publication hold
No local repository/worktree, repository verifier, Gitleaks, full project suite or independent reviewer available in this container. Bounded local credential pattern inspection passed, NOT full secret audit. Do not treat attachment as Git candidate or remote code publication; do not copy ZIP binaries/screenshots into main. The docs-only connector receipt is not a local push or certification. Next: local executor imports only manifested prototype source paths in a separately named isolated branch based on the exact design checkpoint, rechecks actual repository instructions and mandatory checks, then publishes draft PR if safe. No merge or native work authorized.
