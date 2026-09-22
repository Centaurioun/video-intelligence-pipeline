# Lane E Targeted Re-Review — R1

## Scope

This memo re-reviews only the bounded correction from:

- original reviewed Lane-E head: `6ed62be28fd72931836dd42fd94281e988cb32a5`;
- corrected Lane-E head: `1e46352bc12cafd5745f48268e711d44b12171d1`.

It does **not** re-review Lanes A or C and does not reopen already-settled Lane-E findings outside E-B1/E-B2 except for a bounded regression check.

Immutable planning ref remains:
`c79452810718f114e3b21beed01756c602e41f27`.

At targeted-review start:

- canonical `main = 12e3b199591511f46c9e885008ad69237f462fb7`;
- review branch = `review/chatgpt-a-c-e-v1@014e0d9c7f6670bdc247406168a83179d48e994e`;
- Lane E = `chatgpt/cross-cutting-portable-v1@1e46352bc12cafd5745f48268e711d44b12171d1`.

No unexpected ref movement was observed.

## Exact correction delta

The exact diff
`6ed62be2... -> 1e46352b...`
is one commit ahead and changes only four Lane-E documentation files:

- modifies `codex-residual.md`;
- adds `ffmpeg-portable-provenance.md`;
- modifies `mac-verification-bundle-v1.md`;
- modifies `summary.md`.

No production source, test code, schema, plan, architecture file or canonical-main file is changed.

## E-B1 — FFmpeg portable replay provenance

### Verdict

**CLOSED**

`FFMPEG_REPLAY_PROVENANCE = ACCEPTED`.

### Historical/replay distinction

**VERIFIED.**

The correction does not reconstruct the original command trace from memory. It states explicitly that the original Lane-E exact argv/raw probe artifacts were not retained and labels the replacement evidence:

`BOUNDED_REPLAY`.

Evidence qualification is:

`CHATGPT_LINUX_SANDBOX / MEASURED`.

That is the correct provenance class for the correction.

### Durable replay contents

`ffmpeg-portable-provenance.md` durably records all fields required by E-B1:

- exact FFmpeg version strings for Debian 7.1.5 and uploaded Linux n9.0.2;
- exact ffprobe version strings for both toolsets;
- FFmpeg and ffprobe binary SHA-256 values;
- exact source-generation argv;
- exact source-probe argv;
- exact trim/re-encode argv for Debian 7.1.5;
- exact trim/re-encode argv for uploaded Linux n9.0.2;
- exact output-probe argv for both outputs;
- return codes;
- raw ffprobe JSON SHA-256 values;
- bounded extracted fields used in the conclusion;
- common generated-source SHA-256;
- source PTS list;
- source time base;
- source `duration_ts` and duration;
- source frame count;
- output frame count;
- first output PTS;
- output time base;
- frame duration used in the reasoning;
- output stream `duration_ts` and duration;
- explicit Linux evidence qualification.

### Independent R1 replay

R1 independently re-extracted the uploaded Linux GPL archive and verified:

- archive SHA-256:
  `0fdfc7026aa120390715a88f13aa367b583f91ca2d94808ab1a5ec381b10aacb`;
- exact 9.0.1 source archive SHA-256:
  `cf38e0e28c7e5605942c4a77755349b0145804a397af37eb1fb4c77cb237f635`;
- Debian FFmpeg SHA-256:
  `e8a8d46f5225f3062cec7c07fb145d58ae73c603cb740dcd5bad34bfb54e455a`;
- Debian ffprobe SHA-256:
  `cefc5f81c0b18429cdbf8fa5a89e1e9c759235e10f93f9b329ff1b2fdff26f46`;
- uploaded Linux FFmpeg SHA-256:
  `1e0dd2fad53e07cfff59edd0ecf7b332c80ea146983ddeddceb50990ff6c95d4`;
- uploaded Linux ffprobe SHA-256:
  `0eddabd2ffd9f5fbc624b5a42c01df30c728b1cbbf4e450e7d0e920ff732a348`.

The reported version strings also independently matched:

- `ffmpeg/ffprobe 7.1.5-0+deb13u1`;
- `ffmpeg/ffprobe n9.0.2-3-ga5923073bf-20260921`.

Using the same generated-media command shape, R1 independently reproduced the exact durable replay hashes:

- common source SHA-256:
  `53f88681f21cb3424586d2a5932c5971f4cd27deb1e75b7b8d2019194f341ec6`;
- source raw ffprobe JSON SHA-256:
  `74ce9b464d3c36e51285230a1e69ef23bc08bddfee549745d1d5a4e169771aa6`;
- Debian output raw ffprobe JSON SHA-256:
  `6cf9ab16c842ef5a33938e79afadd7efc9243ff7c619dd31edad08e8a2a3ddad`;
- n9.0.2 output raw ffprobe JSON SHA-256:
  `7bc08e41aaacadde72e2147826b9cdcf4e7f8eede5d8d2decb791b8f9af57667`.

The independently extracted values also match the correction:

- common source: 12 frames; PTS
  `0,10,20,30,40,50,60,70,80,90,100,110`;
  time base `1/600`;
  `duration_ts=120`;
- Debian 7.1.5 output: one frame, first PTS 0, time base `1/600`,
  frame duration 1 tick, stream `duration_ts=1`;
- uploaded Linux n9.0.2 output: one frame, first PTS 0, time base `1/600`,
  frame duration 10 ticks, stream `duration_ts=10`.

### Same-source requirement

**VERIFIED.**

Both compared trim/re-encode argv arrays reference the same path:
`common-source.mp4`.

The correction records that source's SHA-256, and R1 independently recreated the same source bytes with the same SHA-256. The 1-vs-10 comparison therefore uses byte-identical input media.

### Scientific scope

**VERIFIED.**

The durable correction supports only:

`FFMPEG_VERSION_SENSITIVE`.

It explicitly does **not** claim:

- exact FFmpeg 9.0.1 behavior;
- Homebrew/macOS behavior;
- which observed output is generally or semantically “correct”;
- broad source-frame correctness beyond this generated-media case.

The replay is generated-media-only and uses already-available local binaries. No real/private media, provider/model inference, model download, external runtime architecture or repository behavior change is introduced.

E-B1 is therefore closed.

## E-B2 — Mac verification bundle privacy/minimality

### Verdict

**CLOSED**

`MAC_BUNDLE_PRIVACY = ACCEPTED`.

### Hardware collection

**VERIFIED.**

The corrected bundle explicitly prohibits retaining raw
`system_profiler SPHardwareDataType` output.

Hardware collection is allowlist-based. If required, raw profiler JSON is ephemeral input only, and the retained record is restricted to load-bearing non-secret facts such as architecture, chip type, non-unique model class/name, memory and OS version.

The retained bundle explicitly excludes/redacts:

- serial number;
- hardware/platform UUID;
- provisioning UDID;
- equivalent unique device identifiers;
- unrelated hardware inventory.

The manifest must record that the raw profiler output was not retained and identify the allowlist/redaction.

### Filesystem evidence

**VERIFIED.**

Filesystem evidence is optional and only collected if E-M2 makes it load-bearing.

The retained fact is restricted to:

`stat -f '%T' <exact-test-location>`

for the exact test location.

The contract explicitly excludes volume UUIDs, device serials, unrelated mounts, full disk inventories and unnecessary filesystem metadata.

### Python environment

**VERIFIED.**

The corrected bundle replaces broad machine-wide `pip list` collection with the actual project interpreter and its load-bearing test facts:

- project Python version/executable;
- pytest version;
- additional packages only through an explicit package-name allowlist justified by the selected test.

This is appropriately bounded.

### Signing/App-Sandbox evidence

**VERIFIED.**

Gate-0 signing/App-Sandbox evidence is:

- optional;
- separately owner-authorized;
- governed by the Gate-0 privacy-reduced/derived evidence contract;
- excluded from generic raw verbose signing-identity retention.

The generic bundle explicitly excludes certificate common names/signing-authority display names, personal names, email fields, redundant human-readable signing identity, private signing keys/material and Keychain exports.

Transient raw signing command output may be used only if a separately authorized Gate-0 task needs it to derive approved evidence, and it remains local/ephemeral unless the exact governing contract authorizes retention.

### Manifest contract

**VERIFIED.**

For every retained artifact, `MANIFEST.json` must record:

- relative path;
- SHA-256 of retained bytes;
- command or source;
- exit code where applicable;
- sensitivity class;
- sanitization/redaction performed;
- exact target Git SHA;
- collection timestamp.

This closes the original generic-bundle provenance/privacy gap without turning the bundle into a general Mac dump.

E-B2 is therefore closed.

## Bounded regression check

The correction does not weaken the previously confirmed Lane-E facts:

- uploaded Linux binary remains labeled
  `n9.0.2-3-ga5923073bf-20260921`, not exact 9.0.1;
- exact 9.0.1 + libx264 source-build status remains limited to the prior NASM/x264-development discovery blockers;
- generated-media tests remain Mac-sensitive **as authored**, not intrinsically Mac-only;
- test-only explicit executable-path injection remains a proposal and is not implemented;
- repository pytest execution remains `NOT_OBSERVED`;
- Linux evidence remains Linux-qualified and is not promoted to macOS;
- stale `scripts/verify-workspace.sh` false-red finding remains explicitly preserved;
- the exact correction diff changes documentation only and introduces no production/test architecture change.

No new blocking regression was found.

## Final Lane-E verdict

**PASS_WITH_FINDINGS**

The original non-blocking findings remain informative:

- E-N1 stale workspace verifier false-red;
- E-N2 exact 9.0.1 build-boundary interpretation;
- E-N3 generated-media portability/test-only path-injection boundary;
- E-N4 false-GREEN seam audit;
- E-N5 workspace-verifier/current-main contradiction as previously recorded.

No new non-blocking finding is added by this targeted correction review.

## Six-cycle targeted check

1. **Factual accuracy:** exact correction diff and replay record inspected; R1 independently reproduced the replay identities, source hash, raw probe hashes and 1-vs-10 outputs.
2. **Consistency:** provenance, summary and Codex residual agree that this is a fresh bounded Linux replay, not historical recovery and not macOS evidence.
3. **Contract integrity:** correction changes only Lane-E documentation; Linux remains Linux-qualified and no new architecture is introduced.
4. **Experimental validity:** the 1-vs-10 observation is reconstructable from exact argv, binary hashes, return codes, raw probe hashes and bounded extracted fields, with one common source.
5. **Provenance/safety:** the Mac bundle is allowlist-based, excludes unique device/signing identity material by default and records sensitivity/sanitization per retained artifact.
6. **Handoff readiness:** Lane E may now enter portfolio synthesis at corrected head `1e46352b...`, with the existing non-blocking findings preserved.

## Synthesis ruling

`E_SYNTHESIS_READY = YES`.

This targeted closure does not assert macOS/Homebrew timing behavior, production FFmpeg semantics, real-media validation, model-runtime validity, Gate promotion or production/export authority.
