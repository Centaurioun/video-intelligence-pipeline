# Preview authorization v2 preflight (review-only)

`PREVIEW_AUTHORIZATION_STATUS=REVIEW_ONLY`

The candidate was instantiated and digested with the current
`vip_fvs.local_preview.PreviewAuthorization` implementation. It binds the
unchanged sealed plan, placement, mapping, ReviewBundle, human decision, source
revision, source SHA, and local tool identities to the new decode/trim/reencode
configuration.

- authorization ID: `preview-auth-real-source-fvs-20260921-v2`
- record digest: `c3c0ea9e3cc0f23b73b530f94f19e9482a63fc6d894364f5ca731736e29056e1`
- tool configuration digest: `76fce35f16e6d9786cc89dc9100d0ba71887b5f6d16d2eb34f5d94b32d4903cf`
- output root: `/Users/yusuf/.codex/video-intelligence-pipeline/real-source-fvs-acceptance-20260921-150cfa60/output/preview-real-v2`
- issued: `2026-09-21T18:07:30Z`
- expires: `2026-09-21T19:07:30Z`

The prior authorization digest is not reusable because its tool-configuration
preimage authorizes stream-copy plus rational `-ss/-to`; this candidate
authorizes the changed exact-PTS decode/reencode argv. No preview, render, or
export was executed while producing this candidate.

`REAL_PREVIEW_EXECUTED=NO`
