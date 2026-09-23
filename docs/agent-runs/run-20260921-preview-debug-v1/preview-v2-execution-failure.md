# V2 real preview execution failure

Status: `REAL_SOURCE_FVS_NONPRODUCTION_PREVIEW_V2=BLOCKED`

The exact owner-approved v2 authorization was validated at product head
`aadf3f8dd9b756d97224f3f527cb65adefdcb60a`, then the existing `vip_fvs
preview-real` path was invoked once. The adapter failed closed with:

```text
RENDER_FAILED: output_state=missing_or_invalid
```

No usable temporary output, preview media, verifier evidence, TechnicalQC
evidence, or preview receipt was created. No retry or alternate real-media
command was executed.

Authorization digest: `c3c0ea9e3cc0f23b73b530f94f19e9482a63fc6d894364f5ca731736e29056e1`

The source remained unchanged; post-attempt SHA-256 was
`3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`.

The sealed plan, placement, mapping, source interval, and editorial decision
were not modified. Canonical `main` remains unchanged. A fresh owner-authorized
debugging turn is required before any further real-source operation.
