# REAL non-production preview execution — fail-closed record

- Authorization digest: `4a654f8d527a1c82aac8466d04beb68abc8026b18fc3c0271eab136a8bc25c82`
- Acceptance branch before execution: `d7c9453f8f145f620a0b45a082557cdcbc31b158`
- Plan digest: `8d6211cd8be20a3fdec317c3bc351de639872201573b178f9575c46121cc5f6f`
- Placement digest: `b14cd5a73649b1a8fbf5d0e011c86c35d32d7dbef010bbeda643072e7dc317be`
- Mapping digest: `ae9e3f85309605b9db54876e7f6e059a6ff542e58a7d5d774e1f3b845a8fc802`
- Exact production command: `vip_fvs.cli preview-real` with the sealed plan, authorization artifact, source, `/opt/homebrew/bin/ffprobe`, and `/opt/homebrew/bin/ffmpeg`.
- Exact interval passed to the production adapter: `35110/600` through `35120/600`, stream `0`.
- Result: `RENDER_FAILED`
- Verifier: not produced
- Technical QC: not produced
- Preview receipt: not produced
- Preview media: not produced
- Output namespace: created by the adapter but empty after fail-closed cleanup
- Source SHA-256 after the attempt: `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`

The adapter's production render argv is defined as input-local ffmpeg stream
copy with `-ss 35110/600 -to 35120/600 -c copy -f mp4`. The implementation
returns only the stable `RENDER_FAILED` code and discards ffmpeg stderr. The
captured authoritative probe evidence shows the requested interval is between
source keyframes at PTS `35090` and `35380`; this is diagnostic context only,
not permission to move, widen, pad, or regenerate the plan interval.

No retry, alternate ffmpeg argv, keyframe substitution, source change, plan
change, preview verifier, export, production action, provider/network call, or
model download was performed.
