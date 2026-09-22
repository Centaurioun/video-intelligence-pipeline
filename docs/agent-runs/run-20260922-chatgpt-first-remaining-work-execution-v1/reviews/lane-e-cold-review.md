# Lane E Cold Review — Cross-Cutting Portable Verification

## Verdict

**NEEDS_WORK**

Frozen subject:
`chatgpt/cross-cutting-portable-v1@6ed62be28fd72931836dd42fd94281e988cb32a5`.

The lane is strong on environment labeling, portability boundaries and false-GREEN analysis, but its portable FFmpeg measurement is not durably reproducible to the planning contract and its proposed Mac bundle is not yet sufficiently privacy-minimal.

## Blocking findings

### E-B1 — FFmpeg measurement lacks exact durable command/result provenance

The immutable Lane-E plan requires portable execution to preserve exact commands and results.

`docs/agent-runs/run-20260922-chatgpt-e-portable-v1/test-results.md` records:

- the test *shape*;
- source/output PTS/timebase summaries;
- version-qualified `duration_ts` results;
- configure command fragments for the 9.0.1 build attempt.

It does **not** persist the exact executed FFmpeg/ffprobe argv for the behavioral comparison, nor the bounded raw ffprobe JSON (or hashes + artifact refs for those exact outputs). No separate command/result log exists in the frozen Lane-E run directory.

That is a provenance/reproducibility defect in the lane package even though the scientific observation itself is independently reproducible.

#### R1 independent replay

R1 verified the uploaded identities:

- `ffmpeg-9.0.1.tar.xz` SHA-256
  `cf38e0e28c7e5605942c4a77755349b0145804a397af37eb1fb4c77cb237f635`;
- uploaded Linux binary archive SHA-256
  `0fdfc7026aa120390715a88f13aa367b583f91ca2d94808ab1a5ec381b10aacb`;
- Debian FFmpeg 7.1.5 binary SHA-256
  `e8a8d46f5225f3062cec7c07fb145d58ae73c603cb740dcd5bad34bfb54e455a`;
- uploaded Linux FFmpeg reports
  `n9.0.2-3-ga5923073bf-20260921`,
  binary SHA-256
  `1e0dd2fad53e07cfff59edd0ecf7b332c80ea146983ddeddceb50990ff6c95d4`.

R1 then replayed the checked-in argv shape from
`tests/vip_fvs/integration/test_exact_interval_generated_media.py@12e3b199...`:

- generate 12 frames at 60 fps;
- encode libx264;
- set video track timescale 600;
- source PTS observed as `0,10,20,...,110`, source time base `1/600`, source `duration_ts=120`;
- trim half-open source PTS `[10,20)` with
  `trim=start_pts=10:end_pts=20,setpts=PTS-STARTPTS`;
- re-encode libx264 with `-fps_mode passthrough` and timescale 600;
- probe `-show_streams -show_frames`.

Results:

| Binary | Output frames | First PTS | time_base | frame duration | stream duration_ts |
|---|---:|---:|---|---:|---:|
| Debian 7.1.5 | 1 | 0 | 1/600 | 1 | 1 |
| Linux n9.0.2 | 1 | 0 | 1/600 | 10 | 10 |

R1 additionally used the **same n9.0.2-generated source file** as input to both trim/re-encode binaries; the 1-vs-10 result persisted. That rules out the source PTS schedule as the cause of the observed difference.

The supported conclusion is therefore exactly:

`FFMPEG_VERSION_SENSITIVE`.

It does **not** establish:

- which version is semantically preferable;
- exact FFmpeg 9.0.1 behavior;
- Homebrew/macOS 9.0.1 behavior;
- source-frame correctness beyond the measured one-frame/PTS shape.

#### Required bounded remediation

Add a small durable command/result evidence file to Lane E containing:

1. exact binary identities/hashes;
2. exact argv arrays for generation, trim/re-encode and probe;
3. return codes;
4. bounded raw probe JSON or its digest plus a committed bounded extraction;
5. the derived summary already present in `test-results.md`.

No code change or broad rerun is required to close this finding.

### E-B2 — Mac bundle is not sufficiently sanitized/minimal

`mac-verification-bundle-v1.md` proposes raw:

`system_profiler SPHardwareDataType`.

That command can expose unique device identifiers such as Mac serial number, hardware UUID and provisioning/UDID information. Those identifiers are not required to establish the Mac-local facts relevant to this lane.

The optional Gate-0 block also proposes raw:

`codesign -dv --verbose=4 <authorized-binary>`

which may expose human-readable signing-authority identity. Gate-0's certified evidence-DAG privacy rules deliberately avoid retaining human-readable certificate common names, personal names, email addresses and redundant identity fields.

The bundle's general exclusions do not specifically neutralize these command outputs before inclusion, so the proposed collection is not yet safely minimal.

#### Required bounded remediation

- Replace raw hardware dump retention with an allowlisted summary containing only load-bearing fields, e.g. architecture/chip/model class/memory/OS version as needed.
- Explicitly strip serial number, hardware UUID, provisioning UDID and equivalent unique device identifiers.
- If filesystem type is load-bearing for E-M2, collect only a minimal filesystem-type fact for the exact test location; do not retain volume UUIDs.
- For separately authorized Gate-0 signing evidence, use the governing privacy-reduced/derived evidence contract. Do not place raw human-readable signing-authority output into the generic bundle by default.
- Keep signing evidence optional and separately authorization-gated.

## Non-blocking findings

### E-N1 — uploaded Linux binary identity is correctly labeled

**VERIFIED.**

The uploaded GPL binary is not exact 9.0.1. It reports:

`n9.0.2-3-ga5923073bf-20260921`.

Lane E consistently distinguishes it from the exact 9.0.1 source archive and from Homebrew/macOS.

### E-N2 — exact 9.0.1 source-build interpretation is correct

**VERIFIED.**

R1 independently configured the exact source archive:

`./configure --enable-gpl --enable-libx264`

and observed failure because NASM is unavailable.

R1 then used:

`./configure --disable-x86asm --enable-gpl --enable-libx264`

and observed:

`ERROR: x264 not found using pkg-config`.

The repository's exact-interval question is libx264-dependent. Proceeding with a codec-poor build would not answer that question; Lane E was scientifically justified in stopping rather than installing broad dependencies or reporting a non-equivalent build.

### E-N3 — generated-media surfaces are Mac-sensitive as authored, not intrinsically Mac-only

**VERIFIED.**

At canonical main:

- `tests/vip_fvs/integration/test_exact_interval_generated_media.py`;
- `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py`

hardcode `/opt/homebrew/bin/ffmpeg` and `/opt/homebrew/bin/ffprobe`.

The underlying generated-media scenarios are portable when run against explicit identified binaries. Exact tool identity remains load-bearing because R1 confirms FFmpeg-version-sensitive timing behavior.

Lane E's proposed Strategy B — a **test-only** explicit executable-path fixture/environment seam with retained binary identity — is bounded. It does not require a new production interface:

- the exact-interval test directly invokes subprocesses and can parameterize its test constants;
- `LocalPreviewAdapter` already accepts explicit `ffprobe_executable` and `ffmpeg_executable` paths.

Lane E correctly rejects a generalized production tool abstraction as unnecessary new architecture.

### E-N4 — false-GREEN seam audit is materially correct

**VERIFIED.**

- `test_real_source_probe_boundaries.py` monkeypatches
  `vip_fvs.real_source_probe.subprocess.run`; it verifies argv/refusal/persistence logic, not real ffprobe startup/JSON/OS interaction.
- `test_real_preview_verifier_qc.py` can inject probe runners; those paths verify verifier logic, not real ffprobe behavior.
- `tests/vip_fvs/unit/test_local_preview.py` uses an in-memory runner; it cannot establish real FFmpeg, temp-file or filesystem semantics.
- `test_local_preview_real_tools_generated.py` provides real-tool/generated-media coverage but manually supplies source-probe evidence and therefore only partially closes the real-source probe seam.
- receipt success validation recomputes referenced artifact/output bytes; the inspected digest-mismatch paths are not trust-the-claimed-digest false greens.

No additional load-bearing mock seam was found that contradicts Lane E's stated residual. The important distinction remains that mock tests prove logic at their seam, while real-tool evidence is separately required where tool/filesystem behavior is claimed.

### E-N5 — workspace verifier is stale/false-red on current main

**VERIFIED.**

`scripts/verify-workspace.sh@12e3b199...` contains a source boundary that permits only:

- `src/README.md`;
- `src/gate0/**`.

Canonical main at the same SHA contains authorized:

- `src/gate3/**`;
- `src/vip_fvs/**`.

Therefore current main can fail this legacy check independent of product validity. The correct response is to preserve its failure as verifier evidence and reconcile the verifier under separate testable authority — not delete the guard and not reinterpret the failure as a product defect.

## Portable classification review

The broad partition is sound:

- pure Python/schema/record/digest/refinement/verifier logic is portable;
- synthetic App-Sandbox-shaped logic is portable **only as synthetic logic**;
- actual codesign/App Sandbox is Mac-local;
- Apple MPS/local model execution is runtime/model sensitive;
- real/private/archive media remains separately authorization-sensitive.

Exact repository execution in Lane E remains `NOT_OBSERVED` because the exact snapshot was not materialized. That is an execution-availability limitation, not proof that the portable tests need Codex.

## Confirmed strengths

- Exact archive/binary hashes are recorded and R1 independently confirmed them.
- Linux evidence is never promoted to macOS evidence.
- No repository test PASS is claimed from an ad-hoc partial tree.
- The lane refuses a broad dependency-install path.
- The stale workspace verifier is recognized as a false-red seam.
- The proposed path injection stays test-only and preserves explicit tool identity.
- Real/private media, provider/model inference, model download and Gate promotion remain out of scope.

## Evidence limitations

- Exact repository pytest execution is `NOT_OBSERVED`.
- FFmpeg 9.0.1 binary behavior is `NOT_OBSERVED`.
- Homebrew/macOS behavior is `NOT_OBSERVED`.
- Real/private media and model-runtime evidence are `NOT_OBSERVED`.
- Lane E's FFmpeg standalone results need E-B1 remediation before they are sufficiently durable for synthesis provenance.

## Exact reviewed lane files

At `6ed62be28fd72931836dd42fd94281e988cb32a5`:

- `docs/agent-runs/run-20260922-chatgpt-e-portable-v1/environment.md`
- `.../test-surface-map.md`
- `.../test-results.md`
- `.../candidate-improvements.md`
- `.../mac-verification-bundle-v1.md`
- `.../codex-residual.md`
- `.../summary.md`

Current-main code/test surfaces additionally inspected:

- `tests/vip_fvs/integration/test_exact_interval_generated_media.py`
- `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py`
- `tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py`
- `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py`
- `tests/vip_fvs/unit/test_local_preview.py`
- `tests/vip_fvs/unit/test_real_preview_receipt.py`
- `src/vip_fvs/local_preview.py`
- `scripts/verify-workspace.sh`.

## Synthesis ruling

Lane E is **not safe for accepted portfolio synthesis yet**.

After E-B1 and E-B2 are boundedly corrected on the original Lane-E lineage, freeze the corrected head and cold-review that correction. No production code change is required by these two blockers.
