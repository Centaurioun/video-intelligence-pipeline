# Root-cause checkpoint: exact-interval preview failure

Status: `ROOT_CAUSE_CONFIRMED_BEFORE_IMPLEMENTATION`

## Scope and invariants

This debugging run is based on acceptance branch `c46344b5333f52e4cbfa4e924ec41a223c79bed9`. It does not alter the sealed REAL plan, placement, mapping, refinement, or ACCEPT decision:

- plan digest: `8d6211cd8be20a3fdec317c3bc351de639872201573b178f9575c46121cc5f6f`
- placement digest: `b14cd5a73649b1a8fbf5d0e011c86c35d32d7dbef010bbeda643072e7dc317be`
- mapping digest: `ae9e3f85309605b9db54876e7f6e059a6ff542e58a7d5d774e1f3b845a8fc802`
- source interval: `[35110,35120)` at `1/600`, stream `0`

Exactly one real-media diagnostic was authorized and executed. No alternate real-media command and no preview retry were executed.

## Real-source diagnostic

Source SHA-256 before and after was `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`.

The exact original production argv was:

```text
/opt/homebrew/bin/ffmpeg -v error -nostdin -i /Users/yusuf/Movies/kolaj-1-uzun.mp4 -map 0:0 -ss 35110/600 -to 35120/600 -c copy -f mp4 <temporary_output>
```

Observed result: return code `234`; stdout empty; temporary output absent; stderr exactly:

```text
Invalid duration for option ss: 35110/600
Error parsing options for output file .../temporary-output.mp4.
Error opening output files: Invalid argument
```

The path elision above is only for this memo's compact evidence; the complete bounded diagnostic is preserved in `debug-preview-render-failure-v1` and the lane evidence. The error occurs during option parsing, before demuxing, keyframe selection, stream-copy packet handling, or MP4 muxing.

## Synthetic reproduction and hypothesis disposition

H1 is **confirmed**. Generated local fixtures reproduced the same parser failure for literal rational `-ss 1/3` and `-to 7/3`, while decimal equivalents succeeded. FFmpeg 9.0.1 does not accept the typed `num/den` text emitted by the adapter in this option context.

H2 is **also independently confirmed as a second blocker for the existing command shape**, not as the cause of the observed return code. On generated CFR and VFR media, output-side `-ss/-to -c copy` either produced an empty/header-only MP4 or retained packet/keyframe material outside the requested non-keyframe interval. Therefore fixing only the syntax while retaining stream copy would not satisfy exact source-PTS semantics.

H3 is **observed only in synthetic controls after syntax is made valid**: output-side stream copy can return success with an empty MP4/header and no video stream. It is not reached by the real diagnostic, which fails earlier.

H4 remains **unresolved as an independent implementation concern**, because seek placement and stream-copy semantics are demonstrably unsuitable for arbitrary non-keyframe half-open intervals. It is not necessary to explain the observed parser failure.

H5 is **not supported as the primary cause**. The exact argv and executable identity were verified, and the same parser error was reproduced with generated media and the same ffmpeg version.

## Fix boundary

The smallest contract-preserving implementation must retain the authoritative source PTS interval and use a decode/trim path capable of selecting arbitrary PTS boundaries, then independently verify one video stream, output timebase, measured timing, and exact duration contract. Any changed ffmpeg argv/configuration invalidates the old authorization digest and requires a new review-only authorization. Bounded stderr diagnostics should retain the stable refusal code while exposing only capped, non-authoritative diagnostic detail.

No implementation change is authorized by this memo; TDD RED tests must be added and run before the fix.
