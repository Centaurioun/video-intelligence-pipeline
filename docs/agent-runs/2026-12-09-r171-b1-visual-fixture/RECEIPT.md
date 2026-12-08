# R171-B1 Synthetic MCP Visual Fixture Receipt

## Scope

Changed only the test-owned stdio bootstrap and its integration test. The bootstrap
now accepts an optional visual RAG config and passes it to the existing
`_build_server` path. Ordinary startup remains visual-tool-disabled; the existing
injected search case remains present. The ordinary startup also asserts that
`inspect_visual_evidence` is absent when no visual configuration is supplied.

The stdio fixture uses the existing admitted synthetic P3 index and derives its
visual candidate from the actual `search_by_video` hit. A deterministic 8x8 PNG
is generated with the Python standard library. Its expected SHA256 is separately
frozen as `26660bd8ce9f697a4f5674cc5fa5577dd3bfc0ad6501572c745b172191f3a063`.
The existing signed native-PTS manifest contract binds that image to the
admitted generation, source revision, occurrence, stream, PTS and timebase.
The test requests inspection over MCP stdio, decodes returned image bytes, and
compares their digest with the frozen value. It also checks metadata-only
inspection and candidate-generation mismatch refusal.

## Verification and limits

- `python -m py_compile tests/vip_fvs/integration/test_mcp_video_reference_stdio.py tests/vip_fvs/integration/mcp_video_reference_stdio_bootstrap.py` — passed.
- `git diff --check` — passed.
- The initial system Python 3.14 attempt could not import pytest. Rerun in the existing Python 3.13.18 cached environment with `PYTHONPATH=src:experiments`: `1 passed in 1.66s`. Parent reran after adding the explicit ordinary-startup visual-tool absence assertion: `1 passed in 1.34s`; `py_compile` and `git diff --check` passed.
- The artifact-digest refusal is exercised by modifying only the generated synthetic artifact after the signed commitment is frozen; the server returns `VISUAL_EVIDENCE_DIGEST_MISMATCH`. The unauthorized disclosure case uses metadata-only server configuration and verifies `DISCLOSURE_NOT_AUTHORIZED` abstention with no image content.

No product code, dependency, model/provider, or media input was changed. At the
original R171 handoff this candidate had not been pushed or canonically
integrated. Following Architect ruling R175, the accepted technical candidate
was published on its execution branch at `9dde9203344d2ac878f7281cb93f4856e6fd12af`
(tree `90f4be038f26be57529903671e2e4a719dd3cac1`); it is not canonically
integrated.

## R175 custody clarification

- Independent review of `7c592882deea6073af9aacc8fef5e305450c1e48` returned
  READY for the synthetic stdio qualification scope. A read-only follow-up of
  final candidate `9dde9203344d2ac878f7281cb93f4856e6fd12af` preserved READY.
  The reviewer inspected the candidate and receipt and did not rerun tests; the
  parent-run focused test evidence above remains the test evidence.
- The prior `unknown_key` report for ancestor commit `73f912b0...` is historical
  and was not reproducible during R175 custody verification: local Git verified
  the full commit signature as valid, signed by
  `86323645+Centaurioun@users.noreply.github.com`. No commit history was
  rewritten. The identifier `9575219efef...` previously associated with the
  review is an R169 W06 tree object, not a B1 review commit.
- R175 accepted only synthetic qualification. Actual source-native frame
  extraction and visual observation remain `NOT_OBSERVED`; no such activity was
  performed under this receipt.
